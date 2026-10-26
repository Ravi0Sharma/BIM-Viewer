"""Fault injection against the real queue and an isolated PDF import."""
from contextlib import contextmanager
import threading
import time

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, select
from sqlalchemy.exc import OperationalError


from workspace.core.db import Chunk
from workspace.core.db import Document
from workspace.core.db import Generation
from workspace.core.db import Job
from workspace.core.db import Version
from workspace.app.main import create_app
from helpers import upload
from workspace.jobs import indexing
from workspace.jobs import queue as job_queue
from workspace.jobs import runner


def database_error():
    return OperationalError('SELECT private_data', {}, RuntimeError('temporary outage'))


def wait_until(predicate, timeout=10):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.01)
    pytest.fail('Worker did not reach expected state')


@pytest.mark.parametrize('failure_point', ['claim', 'processing', 'publication', 'failure-record'])
def test_import_recovers_without_restarting_worker(client, monkeypatch, failure_point):
    uploaded = upload(client)
    db = client.app.state.database
    original_transaction = db.transaction
    original_process = indexing.process_version
    broken = threading.Event()
    failed_once = False

    def expire_lease():
        # Avoid waiting 120 real seconds; exercise the same queue recovery path.
        with original_transaction() as session:
            job = session.get(Job, uploaded['jobId'])
            if job.status == 'running':
                job.lease_until = '2000-01-01T00:00:00+00:00'

    @contextmanager
    def transaction():
        nonlocal failed_once
        if broken.is_set() and not failed_once:
            failed_once = True
            expire_lease()
            raise database_error()
        with original_transaction() as session:
            yield session

    def process(database, job_id, token):
        if not failed_once:
            if failure_point == 'processing':
                broken.set()
            elif failure_point == 'failure-record':
                broken.set()
                raise ValueError('Simulated parser failure before DB outage')
        return original_process(database, job_id, token)

    if failure_point == 'claim':
        broken.set()
    elif failure_point == 'publication':
        from workspace.cli import processing as processing
        original_bounded = processing.run_bounded

        def bounded(*args, **kwargs):
            result = original_bounded(*args, **kwargs)
            if not failed_once:
                broken.set()
            return result

        monkeypatch.setattr(processing, 'run_bounded', bounded)
    monkeypatch.setattr(db, 'transaction', transaction)
    monkeypatch.setattr(indexing, 'process_version', process)
    health, stop = runner.WorkerHealth(), threading.Event()
    thread = threading.Thread(target=runner.run_loop, args=(db, stop, health))
    client.app.state.worker = thread
    client.app.state.worker_health = health
    thread.start()

    def succeeded():
        with original_transaction() as session:
            return session.get(Job, uploaded['jobId']).status == 'succeeded'

    try:
        wait_until(lambda: health.status() == 'retrying')
        assert thread.is_alive()
        response = client.get('/status')
        assert response.status_code == 503
        assert response.json()['worker'] == 'retrying'
        wait_until(succeeded, timeout=20)
        assert thread.is_alive()
        assert client.get('/status').status_code == 200
        with original_transaction() as session:
            job = session.get(Job, uploaded['jobId'])
            assert job.attempts == (1 if failure_point == 'claim' else 2)
            version = session.get(Version, uploaded['versionId'])
            assert version.status == version.index_status == 'ready'
            assert session.get(Document, version.document_id).current_version_id == version.id
            assert session.scalar(select(Chunk).where(Chunk.generation_id == version.generation_id))
    finally:
        stop.set()
        thread.join(timeout=5)
    assert not thread.is_alive()


def test_ambiguous_commit_does_not_publish_twice(client, monkeypatch):
    uploaded = upload(client)
    db = client.app.state.database
    original = indexing.process_version

    def committed_then_disconnected(*args):
        original(*args)
        raise database_error()

    monkeypatch.setattr(indexing, 'process_version', committed_then_disconnected)
    with pytest.raises(OperationalError):
        runner.process_next(db)
    assert runner.process_next(db) is False
    with db.transaction() as session:
        assert session.get(Job, uploaded['jobId']).status == 'succeeded'
        assert len(session.scalars(select(Generation).where(Generation.version_id == uploaded['versionId'])).all()) == 1


def test_retry_backoff_caps_resets_and_honours_stop(monkeypatch):
    outcomes = iter([database_error()] * 7 + [False, database_error()])
    delays = []
    stop = threading.Event()
    health = runner.WorkerHealth()

    def process(*args):
        result = next(outcomes)
        if isinstance(result, Exception):
            raise result
        return result

    def wait(delay):
        delays.append(delay)
        if len(delays) == 9:
            stop.set()
        return stop.is_set()

    monkeypatch.setattr(runner, 'process_next', process)
    monkeypatch.setattr(stop, 'wait', wait)
    runner.run_loop(None, stop, health)
    assert delays == [1, 2, 4, 8, 16, 30, 30, 1, 1]
    assert health.status() == 'stopped'


@pytest.mark.parametrize('expired', [False, True])
def test_heartbeat_recovers_but_never_revives_expired_lease(client, monkeypatch, expired):
    uploaded = upload(client)
    db = client.app.state.database
    job_id, token = job_queue.claim(db)
    with db.transaction() as session:
        job = session.get(Job, job_id)
        if expired:
            job.lease_until = '2000-01-01T00:00:00+00:00'
        before = job.lease_until
    original = db.transaction
    attempts = 0

    @contextmanager
    def transaction():
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise database_error()
        with original() as session:
            yield session

    stop, health = threading.Event(), runner.WorkerHealth()
    waits = iter([False, False, True])
    monkeypatch.setattr(stop, 'wait', lambda _: next(waits))
    monkeypatch.setattr(db, 'transaction', transaction)
    job_queue.heartbeat(db, job_id, token, stop, health)
    assert attempts == 2
    with original() as session:
        after = session.get(Job, uploaded['jobId']).lease_until
    assert (after == before) if expired else (after > before)
    assert health.status() == ('retrying' if expired else 'ok')


def test_health_reports_database_dead_worker_and_stale_progress(client, monkeypatch):
    assert client.get('/status').json()['worker'] == 'external'
    db = client.app.state.database
    with monkeypatch.context() as patch:
        patch.setattr(db, 'transaction', lambda: (_ for _ in ()).throw(database_error()))
        response = client.get('/status')
        assert response.status_code == 503
        assert response.json()['database'] == 'unavailable'
        assert 'private_data' not in response.text
    health = runner.WorkerHealth()
    health.record('ok')
    client.app.state.worker_health = health
    client.app.state.worker = threading.Thread()
    assert client.get('/status').json()['worker'] == 'stopped'
    assert client.get('/status').status_code == 503
    monkeypatch.setattr(client.app.state.worker, 'is_alive', lambda: True)
    assert client.get('/status').status_code == 200
    health.progress = ('ok', time.monotonic() - runner.HEALTH_STALE_SECONDS - 1)
    response = client.get('/status')
    assert response.status_code == 503 and response.json()['worker'] == 'stale'
    health.record('ok')
    assert client.get('/status').status_code == 200


@pytest.mark.parametrize('setting', ['5', 'true', '', ' 1 '])
def test_invalid_worker_setting_stops_startup_before_database(tmp_path, monkeypatch, setting):
    monkeypatch.setenv('WORKSPACE_RUN_WORKER', setting)

    def unexpected_database(*args, **kwargs):
        pytest.fail('Invalid worker configuration must not open the database')

    monkeypatch.setattr('workspace.app.main.Database', unexpected_database)
    app = create_app(f'sqlite:///{tmp_path / "test.db"}', tmp_path)
    with pytest.raises(ValueError, match='WORKSPACE_RUN_WORKER must be 1 .* or 0'):
        with TestClient(app):
            pytest.fail('API startup must reject invalid worker configuration')


@pytest.mark.parametrize('setting', ['0', None])
def test_disabled_or_unset_worker_uses_external_mode(tmp_path, monkeypatch, setting):
    if setting is None:
        monkeypatch.delenv('WORKSPACE_RUN_WORKER', raising=False)
    else:
        monkeypatch.setenv('WORKSPACE_RUN_WORKER', setting)
    monkeypatch.setenv('SITE_PASSWORD', '')
    app = create_app(f'sqlite:///{tmp_path / "test.db"}', tmp_path)
    with TestClient(app) as client:
        assert app.state.worker is None
        assert client.get('/status').json()['worker'] == 'external'


def test_embedded_worker_lifecycle_and_interruptible_retry(tmp_path, monkeypatch):
    monkeypatch.setenv('WORKSPACE_RUN_WORKER', '1')
    monkeypatch.setenv('SITE_PASSWORD', '')
    retrying = threading.Event()

    def broken_claim(database):
        retrying.set()
        raise database_error()

    monkeypatch.setattr(job_queue, 'claim', broken_claim)
    app = create_app(f'sqlite:///{tmp_path / "test.db"}', tmp_path)
    with TestClient(app) as running:
        assert retrying.wait(5)
        wait_until(lambda: app.state.worker_health.status() == 'retrying')
        assert running.get('/status').status_code == 503
        thread = app.state.worker
        assert thread.is_alive()
    assert not thread.is_alive()
    assert app.state.worker_health.status() == 'stopped'


def test_processing_error_does_not_overwrite_cancel(client, monkeypatch):
    uploaded = upload(client)
    db = client.app.state.database

    def cancelled_then_failed(database, job_id, token):
        response = client.post(f'/api/v1/jobs/{job_id}/cancel')
        assert response.status_code == 200
        raise ValueError('Parser failed after cancellation')

    monkeypatch.setattr(indexing, 'process_version', cancelled_then_failed)
    assert runner.process_next(db)
    with db.transaction() as session:
        assert session.get(Job, uploaded['jobId']).status == 'cancelled'


def test_heartbeat_checks_expiry_after_waiting_for_lock(client, monkeypatch):
    upload(client)
    db = client.app.state.database
    job_id, token = job_queue.claim(db)
    with db.transaction() as session:
        before = session.get(Job, job_id).lease_until
    clock = [job_queue.now()]
    monkeypatch.setattr(job_queue, 'now', lambda: clock[0])

    def lock_wait_finished(connection, cursor, statement, parameters, context, many):
        # Simulate the lease expiring while the heartbeat SQL waits for its lock.
        clock[0] = '2999-01-01T00:00:00+00:00'

    stop = threading.Event()
    waits = iter([False, True])
    monkeypatch.setattr(stop, 'wait', lambda _: next(waits))
    event.listen(db.engine, 'before_cursor_execute', lock_wait_finished)
    try:
        job_queue.heartbeat(db, job_id, token, stop)
    finally:
        event.remove(db.engine, 'before_cursor_execute', lock_wait_finished)
    with db.transaction() as session:
        assert session.get(Job, job_id).lease_until == before
