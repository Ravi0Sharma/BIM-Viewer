"""Reported issues, explicit scopes, preserved sources, and unsafe provider citations."""
from types import SimpleNamespace
import json
import pytest

from test_workspace import client, stored_model, issue_payload


def create_issue(client, version, key, title):
    body = {**issue_payload(key=key), 'title': title,
            'location': {'kind': 'model', 'modelVersionId': version, 'objectId': 'wall-a', 'point': [2, 1, -1]}}
    response = client.post('/api/v1/buildings/demo-building/issues', json=body)
    assert response.status_code == 201, response.text
    return response.json()


def ask(client, question, **scope):
    conversation = client.post('/api/v1/buildings/demo-building/conversations', json={}).json()
    endpoint = f"/api/v1/conversations/{conversation['id']}/messages/stream"
    response = client.post(endpoint, json={'message': question, 'requestId': 'question', **scope})
    assert response.status_code == 200, response.text
    return client.get(f"/api/v1/conversations/{conversation['id']}/messages").json()[-1], response.text


def test_reported_issues_are_listed_without_keyword_matches_and_scoped(client, monkeypatch):
    _, architecture = stored_model(client)
    _, ventilation = stored_model(client)
    first = create_issue(client, architecture, 'a', 'test')
    second = create_issue(client, ventilation, 'v', 'spricka')
    monkeypatch.setenv('WORKSPACE_AI_MODE', 'openai')
    import openai
    monkeypatch.setattr(openai, 'OpenAI', lambda **kwargs: pytest.fail('Record listing must not call AI'))
    for question in ('jag rapporterad ett problem ser du det', 'vilka raporterad problem ser du?', 'Vilka rapporterade problem finns?'):
        answer, _ = ask(client, question, versionIds=[architecture], noteScope='project')
        assert answer['mode'] == 'records' and answer['status'] == 'completed'
        assert {s['entityId'] for s in answer['citations']} == {first['id'], second['id']}
        assert 'test' in answer['content'] and 'spricka' in answer['content']
        assert 'byggnaden: 2' in answer['content']
    linked, _ = ask(client, 'Vilka rapporterade problem finns?', versionIds=[architecture])
    assert [s['entityId'] for s in linked['citations']] == [first['id']]
    assert 'valda underlag: 1' in linked['content']
    for scope in ({'versionIds': [], 'noteScope': 'project'}, {'versionIds': [architecture], 'includeNotes': False}):
        empty, _ = ask(client, 'Vilka rapporterade problem finns?', **scope)
        assert empty['citations'] == [] and '[1]' not in empty['content']
    historical = linked['citations'][0]
    assert client.patch(f"/api/v1/issues/{first['id']}", json={'entityRevision': 1, 'title': 'ändrad'}).status_code == 200
    assert client.delete(f"/api/v1/issues/{first['id']}?entityRevision=2").status_code == 200
    snapshot = client.get(f"/api/v1/buildings/demo-building/entities/{first['id']}/revisions/{historical['entityRevision']}").json()
    assert snapshot['snapshot']['title'] == 'test'


def test_selected_issue_has_a_revision_source_for_followups(client):
    _, version = stored_model(client)
    issue = create_issue(client, version, 'chosen', 'Skarv vid pelaren')
    answer, _ = ask(client, 'ser du det?', versionIds=[], includeNotes=False, issueId=issue['id'])
    assert len(answer['citations']) == 1
    source = answer['citations'][0]
    assert (source['entityId'], source['entityRevision'], source['index']) == (issue['id'], 1, 1)
    assert 'Skarv vid pelaren' in answer['content']


@pytest.mark.parametrize('bad', ['Påhittat fel [999]', 'Påhittat fel [1](https://example.com/#source-1)'])
def test_invalid_provider_citations_never_reach_tokens_or_saved_answer(client, monkeypatch, bad):
    _, version = stored_model(client)
    import openai
    closed = []

    class Stream:
        def __iter__(self):
            yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=bad[:8]))])
            yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=bad[8:]))])

        def close(self):
            closed.append(True)

    monkeypatch.setenv('WORKSPACE_AI_MODE', 'openai')
    monkeypatch.setenv('OPENAI_API_KEY', 'synthetic-fake-key')
    monkeypatch.setattr(openai, 'OpenAI', lambda **kwargs: SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=lambda **kwargs: Stream()))))
    answer, stream = ask(client, 'Brandvägg', versionIds=[version])
    assert answer['mode'] == 'sources' and answer['citationValidation'] == 'fallback'
    assert 'Påhittat fel' not in answer['content'] and 'Påhittat' not in stream and '[999]' not in stream
    assert 'källutdragen' in answer['content'] and '[1]' in answer['content'] and closed


def test_empty_evidence_never_uses_dialogue_as_a_report_or_citation(client, monkeypatch):
    import openai
    monkeypatch.setenv('WORKSPACE_AI_MODE', 'openai')
    monkeypatch.setattr(openai, 'OpenAI', lambda **kwargs: pytest.fail('Empty evidence must not call AI'))
    answer, stream = ask(client, 'Finns felet jag nämnde?', versionIds=[])
    assert answer['citations'] == [] and '[1]' not in stream
    assert answer['citationValidation'] == 'no-support'
    assert 'Det betyder inte att rapporterade problem saknas' in answer['content']


def test_cancel_during_provider_buffer_discards_all_text_and_closes_stream(client, monkeypatch):
    import threading
    import openai
    _, version = stored_model(client)
    ready, release = threading.Event(), threading.Event()
    closed = []

    class Stream:
        def __iter__(self):
            yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content='Unvalidated text'))])
            ready.set()
            assert release.wait(5)
            yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=' [999]'))])

        def close(self):
            closed.append(True)

    monkeypatch.setenv('WORKSPACE_AI_MODE', 'openai')
    monkeypatch.setenv('OPENAI_API_KEY', 'synthetic-fake-key')
    monkeypatch.setattr(openai, 'OpenAI', lambda **kwargs: SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=lambda **kwargs: Stream()))))
    conversation = client.post('/api/v1/buildings/demo-building/conversations', json={}).json()
    result = {}
    def send():
        result['response'] = client.post(f"/api/v1/conversations/{conversation['id']}/messages/stream", json={
            'message': 'Brandvägg', 'requestId': 'buffer-cancel', 'versionIds': [version]})
    thread = threading.Thread(target=send)
    thread.start()
    try:
        assert ready.wait(5)
        message = client.get(f"/api/v1/conversations/{conversation['id']}/messages").json()[-1]
        assert client.post(f"/api/v1/messages/{message['id']}/cancel").json()['status'] == 'interrupted'
    finally:
        release.set()
        thread.join(5)
    assert not thread.is_alive() and closed
    saved = client.get(f"/api/v1/conversations/{conversation['id']}/messages").json()[-1]
    assert saved['status'] == 'interrupted' and saved['content'] == ''
    assert 'Unvalidated' not in result['response'].text


def test_list_truncation_is_explicit_and_object_scope_is_not_broadened(client):
    _, version = stored_model(client)
    issue = create_issue(client, version, 'object', 'Objektärende')
    client.post('/api/v1/buildings/demo-building/issues', json=issue_payload(key='unplaced'))
    response = client.post('/api/v1/buildings/demo-building/search', json={
        'question': 'Vilka rapporterade problem finns?', 'noteScope': 'project', 'limit': 1})
    result = response.json()
    assert result['coverage']['issueCount'] == 2 and len(result['results']) == 1
    answer, _ = ask(client, 'Vilka rapporterade problem finns?', versionIds=[version], noteScope='project',
                    objectRef={'versionId': version, 'objectId': 'wall-a'})
    assert [s['entityId'] for s in answer['citations']] == [issue['id']]
    assert 'valt objekt: 1' in answer['content']
