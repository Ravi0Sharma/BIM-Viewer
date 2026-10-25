"""Durable local/PostgreSQL queue. Run: python -m workspace.cli.worker [--once]."""
from pathlib import Path
import argparse
import threading
import time

from sqlalchemy import select
from sqlalchemy.exc import InterfaceError, OperationalError, TimeoutError as DatabaseTimeout

from workspace.analysis import jobs as analysis_jobs
from workspace.core.db import Database
from workspace.core.db import Generation
from workspace.core.db import Version
from workspace.core.entities import required
from workspace.jobs import indexing, queue as job_queue

RETRY_MAX_SECONDS = 30
HEALTH_STALE_SECONDS = 90
DATABASE_ERRORS = (InterfaceError, OperationalError, DatabaseTimeout)


class WorkerHealth:
    """Process-local progress, refreshed by polling and active-job heartbeats."""
    def __init__(self):
        self.progress = ('starting', time.monotonic())

    def record(self, status):
        self.progress = (status, time.monotonic())

    def status(self):
        status, checked = self.progress
        return 'stale' if time.monotonic() - checked > HEALTH_STALE_SECONDS else status


def process_next(database, health=None):
    claimed = job_queue.claim(database)
    if health:
        health.record('ok')
    if not claimed:
        return False
    job_id, token = claimed
    stopped = threading.Event()
    pulse = threading.Thread(target=job_queue.heartbeat, args=(database, job_id, token, stopped, health), daemon=True)
    pulse.start()
    try:
        with database.transaction() as session:
            job_type = job_queue.owns(session, job_id, token).type
        if job_type in ('pdf-index', 'model-conversion'):
            indexing.process_version(database, job_id, token)
        else:
            analysis_jobs.process_analysis(database, job_id, token)
    except job_queue.LostLease:
        pass
    except DATABASE_ERRORS:
        # Commit may have succeeded despite a lost response. Let the queue read
        # durable state and recover the lease; never overwrite success or cancel.
        raise
    except Exception as error:
        with database.transaction() as session:
            try:
                job = job_queue.owns(session, job_id, token)
            except job_queue.LostLease:
                pass
            else:
                job.status, job.step, job.error = 'failed', 'failed', str(error)[:2000]
                job.claim_token, job.lease_until = None, None
                if job.type in ('pdf-index', 'model-conversion'):
                    version = required(session, Version, job.payload['versionId'])
                    if version.active_job_id == job.id:
                        version.index_status = 'failed'
                        if not version.generation_id:
                            version.status = 'failed'
                for generation in session.scalars(select(Generation).where(Generation.version_id == job.payload.get('versionId'), Generation.status == 'running')):
                    if generation.config.get('jobId') == job_id:
                        generation.status = 'failed'
    finally:
        stopped.set()
        pulse.join(timeout=1)
    return True


def process_pending(database, maximum=100):
    count = 0
    while count < maximum and process_next(database):
        count += 1
    return count


def run_loop(database, stopped, health=None):
    health = health or WorkerHealth()
    delay = 1
    try:
        while not stopped.is_set():
            try:
                processed = process_next(database, health)
            except Exception as error:
                health.record('retrying')
                # Do not log DB URLs, query parameters or document contents.
                job_queue.logger.warning('Worker iteration failed (%s); retrying in %s seconds', type(error).__name__, delay)
                stopped.wait(delay)
                delay = min(delay * 2, RETRY_MAX_SECONDS)
            else:
                delay = 1
                if not processed:
                    stopped.wait(1)
    finally:
        health.record('stopped')


def main():
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parents[3] / '.env')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='Process queued jobs then exit')
    args = parser.parse_args()
    database = Database()
    database.migrate()
    try:
        if args.once:
            print(f'Processed {process_pending(database)} job(s)')
        else:
            run_loop(database, threading.Event())
    except KeyboardInterrupt:
        pass
    finally:
        from workspace.core.observability import shutdown_langfuse
        shutdown_langfuse()
        database.engine.dispose()
