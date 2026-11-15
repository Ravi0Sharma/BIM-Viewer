"""Reported issues, explicit scopes, preserved sources, and unsafe provider citations."""
from types import SimpleNamespace
import json
import pytest

from helpers import stored_model, issue_payload
from workspace.core.db import Version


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
            yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=bad[8:]), finish_reason='stop')])

        def close(self):
            closed.append(True)

    monkeypatch.setenv('OPENAI_API_KEY', 'synthetic-fake-key')
    monkeypatch.setattr(openai, 'OpenAI', lambda **kwargs: SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=lambda **kwargs: Stream()))))
    answer, stream = ask(client, 'Brandvägg', versionIds=[version])
    assert answer['mode'] == 'sources' and answer['citationValidation'] == 'fallback'
    assert 'Påhittat fel' not in answer['content'] and 'Påhittat' not in stream and '[999]' not in stream
    assert 'källutdragen' in answer['content'] and '[1]' in answer['content'] and closed


def test_empty_evidence_never_uses_dialogue_as_a_report_or_citation(client, monkeypatch):
    from test_visual_chat import mock_provider
    received, _ = mock_provider(monkeypatch, 'Jag saknar underlag för att verifiera det nämnda felet.')
    answer, stream = ask(client, 'Finns felet jag nämnde?', versionIds=[])
    assert answer['citations'] == [] and '[1]' not in stream
    assert answer['mode'] == 'openai'
    assert len(received) == 1
    assert 'Dialogen är samtalskontext' in received[0]['messages'][0]['content']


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


def test_automatic_issue_context_uses_question_and_preserves_explicit_limits(client):
    _, architecture = stored_model(client)
    _, ventilation = stored_model(client)
    first = create_issue(client, architecture, 'auto-a', 'test')
    second = create_issue(client, ventilation, 'auto-v', 'spricka')
    endpoint = '/api/v1/buildings/demo-building/search'
    for question in ('Vilka rapporterade problem finns?', 'vilka raporterad problem ser du?'):
        result = client.post(endpoint, json={
            'question': question, 'versionIds': [architecture], 'noteScope': 'auto'}).json()
        assert result['scope']['noteScope'] == 'project'
        assert {s['entityId'] for s in result['results']} == {first['id'], second['id']}
    for question in ('Vilka rapporterade problem finns i den här ritningen?',
                     'Visa ärenden i modellen', 'Vilka ärenden finns i valda underlag?',
                     'Vilka rapporterade problem finns i den aktuella ritningen?'):
        answer, _ = ask(client, question, versionIds=[architecture], noteScope='auto')
        assert answer['searchScope']['noteScope'] == 'linked'
        assert [s['entityId'] for s in answer['citations']] == [first['id']]
    answer, _ = ask(client, 'Vilka rapporterade problem finns?', versionIds=[architecture], noteScope='auto')
    assert 'byggnaden: 2' in answer['content']
    object_result = client.post(endpoint, json={
        'question': 'Vilka rapporterade problem finns?', 'versionIds': [architecture],
        'noteScope': 'auto', 'objectRef': {'versionId': architecture, 'objectId': 'wall-a'}}).json()
    assert object_result['scope']['noteScope'] == 'linked'
    assert [s['entityId'] for s in object_result['results']] == [first['id']]
    empty = client.post(endpoint, json={
        'question': 'Vilka rapporterade problem finns?', 'versionIds': [], 'noteScope': 'auto'}).json()
    assert empty['results'] == []


def test_issue_list_respects_requested_status_before_count_and_limit(client, monkeypatch):
    _, version = stored_model(client)
    opened = create_issue(client, version, 'status-open', 'Öppen skada')
    progressing = create_issue(client, version, 'status-progress', 'Arbete')
    resolved = create_issue(client, version, 'status-resolved', 'Avhjälpt')
    for issue, status in ((progressing, 'in_progress'), (resolved, 'resolved')):
        assert client.patch(f"/api/v1/issues/{issue['id']}", json={'entityRevision': 1, 'status': status}).status_code == 200
    import openai
    monkeypatch.setattr(openai, 'OpenAI', lambda **kwargs: pytest.fail('Status lists must not call AI'))
    cases = [('Vilka öppna ärenden finns?', {opened['id']}),
             ('Visa pågående ärenden', {progressing['id']}),
             ('Vilka rapporterade problem är åtgärdade?', {resolved['id']}),
             ('Visa öppna och pågående ärenden', {opened['id'], progressing['id']}),
             ('Vilka ärenden är inte åtgärdade?', {opened['id'], progressing['id']}),
             ('Visa ärenden som inte är öppna', {progressing['id'], resolved['id']})]
    for question, expected in cases:
        answer, _ = ask(client, question, versionIds=[version], noteScope='auto')
        assert answer['mode'] == 'records'
        assert {s['entityId'] for s in answer['citations']} == expected
        result = client.post('/api/v1/buildings/demo-building/search', json={
            'question': question, 'versionIds': [version], 'noteScope': 'auto', 'limit': 1}).json()
        assert result['coverage']['issueCount'] == len(expected)
        assert len(result['results']) == 1 and result['results'][0]['entityId'] in expected


def stream_event(response, name):
    block = next(block for block in response.split('\n\n') if block.startswith(f'event: {name}\n'))
    return json.loads(block.split('\ndata: ', 1)[1])


def test_stream_evidence_metadata_is_frozen_and_replayed(client):
    from workspace.core.db import Document
    model_id, version = stored_model(client)
    issue = create_issue(client, version, 'metadata', 'Ursprunglig anteckning')
    conversation = client.post('/api/v1/buildings/demo-building/conversations', json={}).json()
    endpoint = f"/api/v1/conversations/{conversation['id']}/messages/stream"
    body = {'message': 'Brandvägg', 'requestId': 'metadata', 'versionIds': [version], 'issueId': issue['id']}
    first = client.post(endpoint, json=body)
    metadata = stream_event(first.text, 'citations')
    saved = stream_event(first.text, 'done')['message']
    for field in ('searchScope', 'searchCoverage', 'mode', 'issueContext'):
        assert metadata[field] == saved[field]
    assert metadata['searchScope']['files'] == [{
        'versionId': version, 'title': 'Arkitektur', 'revision': 'M1', 'kind': 'model'}]
    with client.app.state.database.transaction() as session:
        session.get(Document, model_id).title = 'Ändrad modelltitel'
    assert client.patch(f"/api/v1/issues/{issue['id']}", json={'entityRevision': 1, 'title': 'Ändrad anteckning'}).status_code == 200
    replay = client.post(endpoint, json=body)
    assert stream_event(replay.text, 'citations') == metadata
    assert stream_event(replay.text, 'done')['message'] == saved


def test_selected_issue_is_pinned_without_reinstating_the_old_six_source_limit(client):
    _, version = stored_model(client)
    for index in range(6):
        create_issue(client, version, f'coverage-{index}', f'Unikträff {index}')
    selected = create_issue(client, version, 'selected-coverage', 'Särskilt valt problem')
    answer, _ = ask(client, 'Unikträff', versionIds=[version], issueId=selected['id'])
    assert answer['citations'][0]['entityId'] == selected['id']
    assert len(answer['citations']) == 7
    assert answer['searchCoverage']['returnedCount'] == 7
    assert answer['searchCoverage']['resultLimit'] == 80
    assert answer['searchCoverage']['truncated'] is False
    empty, _ = ask(client, 'Unikträff', versionIds=[], issueId=selected['id'])
    assert empty['searchCoverage']['returnedCount'] == 1
    assert empty['searchCoverage']['truncated'] is False


@pytest.mark.parametrize(('finish_reason', 'reason', 'provider_text'), [
    ('stop', None, 'Del av svaret [1].'), ('length', 'length', 'Del av svaret [1].'),
    ('content_filter', 'content_filter', 'Del av svaret [1].'),
    (None, 'stream-ended', 'Del av svaret [1].'),
    ('tool_calls', 'unexpected-finish', 'Del av svaret [1].'),
    ('stop', 'empty-response', ''),
])
def test_provider_finish_is_distinct_from_completed_transport(client, monkeypatch, finish_reason, reason, provider_text):
    import openai
    _, version = stored_model(client)
    closed, prompts = [], []

    class Stream:
        def __iter__(self):
            yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=provider_text), finish_reason=None)])
            if finish_reason is not None:
                yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=None), finish_reason=finish_reason)])

        def close(self):
            closed.append(True)

    def create(**kwargs):
        prompts.append(kwargs['messages'][0]['content'])
        return Stream()

    monkeypatch.setenv('OPENAI_API_KEY', 'synthetic-fake-key')
    monkeypatch.setattr(openai, 'OpenAI', lambda **kwargs: SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create))))
    answer, stream = ask(client, 'Brandvägg', versionIds=[version])
    assert answer['status'] == ('incomplete' if reason else 'completed')
    assert answer.get('incompleteReason') == reason
    assert answer['content'] == provider_text
    assert stream_event(stream, 'done')['message'] == answer
    assert closed
    assert 'ingen bild av den öppna 3D-vyn' in prompts[0]
    assert 'begränsat sökurval' in prompts[0]


def test_records_are_found_by_the_type_of_their_anchored_object(client):
    document, version = stored_model(client)
    placed = create_issue(client, version, 'joined', 'Går trögt')
    with client.app.state.database.transaction() as session:
        generation = session.get(Version, version).generation_id
    cited = client.post('/api/v1/buildings/demo-building/issues', json={
        **issue_payload(key='cited'), 'title': 'Saknar plats',
        'sources': [{'kind': 'model', 'documentId': document, 'versionId': version,
                     'indexGenerationId': generation, 'objectId': 'window-a'}]})
    assert cited.status_code == 201, cited.text

    def records(question):
        result = client.post('/api/v1/buildings/demo-building/search', json={
            'question': question, 'versionIds': [version], 'noteScope': 'auto', 'limit': 20}).json()
        # A general question about saved records covers the building, like a reported-issue list.
        assert result['scope']['noteScope'] == 'project'
        return {row['entityId']: row['excerpt'] for row in result['results'] if row.get('kind') == 'entityRevision'}

    walls = records('Vilka anteckningar gäller väggar?')
    assert set(walls) == {placed['id']}
    assert 'Kopplat objekt: Brandvägg (IfcWall), våningsplan Plan 0' in walls[placed['id']]
    # Without a model location the first cited model object is the anchor.
    windows = records('Vilka anteckningar gäller fönster?')
    assert set(windows) == {cited.json()['id']}
    assert 'Kopplat objekt: Fönster (IfcWindow), våningsplan Plan 1' in windows[cited.json()['id']]
