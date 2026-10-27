"""Synthetic chat restart, cross-instance liveness and late producer fencing."""
from datetime import datetime, timedelta, timezone
import subprocess
import sys
import threading
from types import SimpleNamespace

from fastapi.testclient import TestClient

from workspace.core.db import Entity
from workspace.app.main import create_app
from helpers import stored_model


def endpoint(client):
    conversation = client.post('/api/v1/buildings/demo-building/conversations', json={}).json()
    return f"/api/v1/conversations/{conversation['id']}/messages"


def expire(client, message_id, *, legacy=False):
    with client.app.state.database.transaction() as session:
        row = session.get(Entity, message_id)
        data = {**row.data, 'status': 'streaming'}
        if legacy:
            data.pop('streamLeaseUntil', None)
        else:
            data['streamLeaseUntil'] = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
        row.data = data


def test_hard_process_exit_preserves_partial_answer_and_restart_can_retry(tmp_path, monkeypatch):
    from test_visual_chat import mock_provider
    mock_provider(monkeypatch, 'Syntetiskt svar utan källor. ' * 10)
    monkeypatch.setenv('WORKSPACE_RUN_WORKER', '0')
    monkeypatch.setenv('SITE_PASSWORD', '')
    monkeypatch.setenv('WORKSPACE_S3_BUCKET', '')
    database_url = f'sqlite:///{tmp_path / "restart.sqlite"}'
    script = '''
import asyncio, os, sys
from types import SimpleNamespace
import openai
class Stream:
    def __iter__(self):
        yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content='Syntetiskt svar utan källor. ' * 10), finish_reason='stop')])
    def close(self):
        pass
openai.OpenAI = lambda **kwargs: SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=lambda **kwargs: Stream())))
from workspace.core.db import Database, Entity
from workspace.app.main import create_app
from workspace.core.schemas import MessageInput
db = Database(sys.argv[2], sys.argv[1])
db.migrate(seed_demo=True)
with db.transaction() as session:
    session.add(Entity(id='crash-conversation', kind='conversation', building_id='demo-building', data={'title': 'Crash'}))
app = create_app(sys.argv[2], sys.argv[1])
def routes(router):
    for route in router.routes:
        if hasattr(route, 'original_router'):
            yield from routes(route.original_router)
        else:
            yield route
route = next(r for r in routes(app) if getattr(r, 'path', '').endswith('/conversations/{conversation_id}/messages/stream'))
response = route.endpoint('crash-conversation', MessageInput(message='Fråga', requestId='crash-request', versionIds=[]), db)
async def crash():
    await response.body_iterator.__anext__()  # citations
    await response.body_iterator.__anext__()  # first committed token
    os._exit(23)  # no generator finally/lifespan cleanup
asyncio.run(crash())
'''
    process = subprocess.run([sys.executable, '-c', script, str(tmp_path), database_url],
                             capture_output=True, text=True, timeout=15)
    assert process.returncode == 23, process.stderr
    url = '/api/v1/conversations/crash-conversation/messages'
    with TestClient(create_app(database_url, tmp_path)) as restarted:
        messages = restarted.get(url).json()
        saved = messages[-1]
        assert len(messages) == 2 and saved['status'] == 'streaming'
        assert saved['content'] and len(saved['content']) == 100
        # Explicit cancel+new request works immediately, before the old lease
        # expires, without falsely cancelling live streams in another process.
        stopped = restarted.post(f"/api/v1/messages/{saved['id']}/cancel").json()
        assert stopped['status'] == 'interrupted' and stopped['content'] == saved['content']
        response = restarted.post(url + '/stream', json={**saved['retryInput'], 'requestId': 'retry'})
        assert response.status_code == 200
        retried = restarted.get(url).json()
        assert len(retried) == 4 and retried[-1]['status'] == 'completed'
        assert retried[1]['id'] == saved['id'] and retried[1]['content'] == saved['content']


def test_startup_recovers_expired_and_legacy_without_changing_history(client):
    url = endpoint(client)
    requests = []
    for key in ('expired', 'legacy', 'completed'):
        body = {'message': key, 'requestId': key, 'versionIds': []}
        assert client.post(url + '/stream', json=body).status_code == 200
        requests.append(body)
    before = client.get(url).json()
    expire(client, before[1]['id'])
    expire(client, before[3]['id'], legacy=True)
    database = client.app.state.database
    with TestClient(create_app(database.engine.url.render_as_string(hide_password=False), database.root.parent)) as restarted:
        after = restarted.get(url).json()
        assert after[1]['status'] == after[3]['status'] == 'interrupted'
        assert after[1]['incompleteReason'] == after[3]['incompleteReason'] == 'stream-abandoned'
        for index in (1, 3):
            for field in ('id', 'content', 'citations', 'searchScope', 'searchCoverage', 'retryInput'):
                assert after[index][field] == before[index][field]
        assert after[0] == before[0] and after[2] == before[2] and after[4:] == before[4:]
        # Same request ID is a replay of the preserved terminal result.
        replay = restarted.post(url + '/stream', json=requests[0])
        assert replay.status_code == 200 and '"status": "interrupted"' in replay.text
        assert len(restarted.get(url).json()) == 6


def test_read_and_identical_request_recover_expired_messages(client):
    url = endpoint(client)
    body = {'message': 'Fråga', 'requestId': 'expired', 'versionIds': []}
    client.post(url + '/stream', json=body)
    message = client.get(url).json()[-1]
    expire(client, message['id'])
    response = client.post(url + '/stream', json=body)
    assert response.status_code == 200 and '"status": "interrupted"' in response.text
    expire(client, message['id'])
    assert client.get(url).json()[-1]['status'] == 'interrupted'


def test_other_app_start_preserves_live_stream_and_expiry_fences_late_text(client, monkeypatch):
    import openai
    _, version = stored_model(client)
    ready, release = threading.Event(), threading.Event()
    closed, results = [], []

    class Stream:
        def __iter__(self):
            yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content='Brandvägg'))])
            ready.set()
            assert release.wait(10)
            yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=' [1]'), finish_reason='stop')])

        def close(self):
            closed.append(True)

    monkeypatch.setenv('OPENAI_API_KEY', 'synthetic-fake-key')
    monkeypatch.setattr(openai, 'OpenAI', lambda **kwargs: SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=lambda **kwargs: Stream()))))
    url = endpoint(client)
    body = {'message': 'Brandvägg', 'requestId': 'active', 'versionIds': [version]}
    producer = threading.Thread(target=lambda: results.append(client.post(url + '/stream', json=body)))
    producer.start()
    try:
        assert ready.wait(5)
        database = client.app.state.database
        with TestClient(create_app(database.engine.url.render_as_string(hide_password=False), database.root.parent)) as second:
            message = second.get(url).json()[-1]
            assert message['status'] == 'streaming'
            assert second.post(url + '/stream', json=body).status_code == 409
            expire(client, message['id'])
            recovered = second.get(url).json()[-1]
            assert recovered['status'] == 'interrupted'
    finally:
        release.set()
        producer.join(10)
    assert not producer.is_alive() and closed
    saved = client.get(url).json()[-1]
    assert saved['status'] == 'interrupted' and saved['content'] == ''
    assert results[0].status_code == 200 and 'event: token' not in results[0].text


def test_retry_input_distinguishes_implicit_scope_from_explicit_empty(client):
    url = endpoint(client)
    for key, scope in (('implicit', {}), ('empty', {'versionIds': []})):
        body = {'requestId': key, 'message': 'Fråga', 'noteScope': 'project', **scope}
        assert client.post(url + '/stream', json=body).status_code == 200
        saved = client.get(url).json()[-1]['retryInput']
        assert 'requestId' not in saved
        assert ('versionIds' in saved) == (key == 'empty')
        assert saved['message'] == 'Fråga' and saved['noteScope'] == 'project'


def test_producer_renews_valid_lease_but_cannot_revive_expired_lease(client):
    from workspace.chat.recovery import stream_message
    url = endpoint(client)
    client.post(url + '/stream', json={'message': 'Fråga', 'requestId': 'lease', 'versionIds': []})
    message_id = client.get(url).json()[-1]['id']
    database = client.app.state.database
    with database.transaction() as session:
        row = session.get(Entity, message_id)
        soon = (datetime.now(timezone.utc) + timedelta(seconds=30)).isoformat()
        row.data = {**row.data, 'status': 'streaming', 'streamLeaseUntil': soon}
    with database.transaction() as session:
        row = stream_message(session, message_id)
        assert row.data['status'] == 'streaming' and row.data['streamLeaseUntil'] > soon
        revision, renewed = row.entity_revision, row.data['streamLeaseUntil']
    with database.transaction() as session:
        row = stream_message(session, message_id)
        assert row.entity_revision == revision and row.data['streamLeaseUntil'] == renewed
    expire(client, message_id)
    with database.transaction() as session:
        row = stream_message(session, message_id)
        assert row.data['status'] == 'interrupted' and row.data['streamLeaseUntil'] < renewed
