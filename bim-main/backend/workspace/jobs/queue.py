"""Workspace jobs queue."""
from datetime import datetime, timedelta, timezone
import logging

from sqlalchemy import select, update

from workspace.core.db import Job
from workspace.core.db import Version
from workspace.core.db import now
from workspace.core.db import uid


def queue_job(session, building_id, job_type, payload):
    if job_type == 'model-analysis':
        from workspace.issues.rechecks import freeze_targets
        payload = {**payload, 'recheckTargets': freeze_targets(session, building_id, payload)}
    job = Job(building_id=building_id, type=job_type, payload=payload)
    session.add(job)
    session.flush()
    return job


LEASE_SECONDS = 120
MAX_ATTEMPTS = 3
HEARTBEAT_SECONDS = 20
logger = logging.getLogger('workspace.worker')


def claim(database):
    with database.transaction() as session:
        timestamp = now()
        if session.bind.dialect.name == 'sqlite':
            # SQLite ignores FOR UPDATE; take its writer lock before observing
            # leases, so a stale recovery read cannot undo a fresh heartbeat.
            session.execute(update(Job).where(Job.status == 'running', Job.lease_until < timestamp).values(attempts=Job.attempts))
        # Lease recovery is in this queue, never a second independent retry system.
        expired = session.scalars(select(Job).where(Job.status == 'running', Job.lease_until < timestamp).with_for_update(skip_locked=True)).all()
        for job in expired:
            job.status = 'queued' if job.attempts < MAX_ATTEMPTS else 'failed'
            job.step = 'recovered' if job.status == 'queued' else 'attempt-limit'
            job.error = 'Worker lease expired; recovered' if job.status == 'queued' else 'Worker repeatedly lost its lease'
            job.claim_token = None
            job.lease_until = None
            if job.status == 'failed' and job.type in ('pdf-index', 'model-conversion'):
                version = session.get(Version, job.payload.get('versionId'))
                if version and version.active_job_id == job.id:
                    version.index_status = 'failed'
                    if not version.generation_id:
                        version.status = 'failed'
        session.flush()
        job = session.scalar(select(Job).where(Job.status == 'queued', Job.attempts < MAX_ATTEMPTS).order_by(Job.created_at, Job.id).with_for_update(skip_locked=True).limit(1))
        if not job:
            return None
        token = uid()
        lease = (datetime.now(timezone.utc) + timedelta(seconds=LEASE_SECONDS)).isoformat()
        result = session.execute(update(Job).where(Job.id == job.id, Job.status == 'queued').values(
            status='running', step='processing', attempts=Job.attempts+1, claim_token=token, lease_until=lease,
            error=None).execution_options(synchronize_session=False))
        return (job.id, token) if result.rowcount == 1 else None


def owns(session, job_id, token):
    if session.bind.dialect.name == 'sqlite':
        # Serializes ownership check and publication with cancel/lease changes.
        session.execute(update(Job).where(Job.id == job_id).values(attempts=Job.attempts))
    job = session.scalar(select(Job).where(Job.id == job_id).with_for_update())
    if not job or job.status != 'running' or job.claim_token != token or not job.lease_until or job.lease_until <= now():
        raise LostLease('Worker no longer owns this job')
    return job


class LostLease(RuntimeError):
    pass


def heartbeat(database, job_id, token, stopped, health=None):
    while not stopped.wait(HEARTBEAT_SECONDS):
        try:
            with database.transaction() as session:
                job = owns(session, job_id, token)
                job.lease_until = (datetime.now(timezone.utc) + timedelta(seconds=LEASE_SECONDS)).isoformat()
            if health:
                health.record('ok')
        except LostLease:
            return
        except Exception:
            if health:
                health.record('retrying')
            logger.warning('Worker heartbeat failed; retrying in %s seconds', HEARTBEAT_SECONDS)
