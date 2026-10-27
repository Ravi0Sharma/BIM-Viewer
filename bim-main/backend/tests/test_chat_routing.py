"""Mixed questions retain each result through streaming, persistence and replay."""
import pytest

from helpers import issue_payload, pdf, stored_model, upload, work
from test_issue_chat import stream_event
from test_structured_api import indexed_model
from test_visual_chat import capture, conversation, mock_provider, payload


def test_empty_scope_mixed_geometry_answers_once_and_replays(client, monkeypatch):
    received, _ = mock_provider(monkeypatch, 'Rapportens ventilationsuppgifter saknas i det valda underlaget.')
    endpoint = conversation(client)
    request = {'message': 'Starta geometrikontroll; Vad säger rapporten om ventilation?',
               'requestId': 'empty-mixed', 'versionIds': [], 'includeNotes': False}
    response = client.post(endpoint + '/stream', json=request)
    assert response.status_code == 200, response.text
    saved = stream_event(response.text, 'done')['message']
    tool_answer = 'Ingen modell finns i valt underlag för geometrikontroll.'
    assert saved['content'].count(tool_answer) == 1
    assert 'Rapportens ventilationsuppgifter saknas' in saved['content']
    assert saved['status'] == 'completed'
    assert saved['mode'] == 'openai'
    assert saved['citations'] == [] and saved['searchScope']['versionIds'] == []
    assert saved['toolResults'][0]['status'] == 'unavailable'
    assert len(received) == 1
    assert received[0]['messages'][-1]['content'] == 'Vad säger rapporten om ventilation'
    assert client.get(endpoint).json()[-1]['content'] == saved['content']
    replay = client.post(endpoint + '/stream', json=request)
    assert stream_event(replay.text, 'done')['message'] == saved
    assert stream_event(replay.text, 'token')['token'] == saved['content']


@pytest.mark.parametrize('prefix', ['', 'Starta geometrikontroll; '])
def test_unknown_count_preserves_remaining_question_without_sources(client, monkeypatch, prefix):
    received, _ = mock_provider(monkeypatch, 'Elmodellens antal saknar underlag. Brandklass beskriver brandmotstånd i allmänhet.')
    response = client.post(conversation(client) + '/stream', json={
        'message': prefix + 'Hur många objekt finns i elmodellen? Vad betyder brandklass?',
        'requestId': 'unknown-mixed', 'versionIds': [], 'includeNotes': False})
    saved = stream_event(response.text, 'done')['message']
    assert saved['status'] == 'completed'
    assert 'Elmodellens antal saknar underlag' in saved['content']
    assert len(received) == 1
    assert 'Hur många objekt finns i elmodellen? Vad betyder brandklass' == received[0]['messages'][-1]['content']
    assert saved['calculation'] is None


@pytest.mark.parametrize('visual', [False, True])
@pytest.mark.parametrize('valid_citation', [False, True])
def test_mixed_provider_only_answers_remainder(client, monkeypatch, visual, valid_citation):
    _, version, _ = indexed_model(client)
    received, _ = mock_provider(monkeypatch, 'Rörens metadata [1].' if valid_citation else 'Fel källa [999].')
    request = {'message': 'Hur många rör finns? Hur många objekt finns i elmodellen? Vad säger rörens metadata?',
               'requestId': 'provider-mixed', 'versionIds': [version]}
    if visual:
        request['visualContextId'] = capture(client, payload(client, [version]))['id']
    endpoint = conversation(client)
    response = client.post(endpoint + '/stream', json=request)
    saved = stream_event(response.text, 'done')['message']
    assert saved['status'] == 'completed'
    assert saved['content'].count('Antal objekt: 14 st.') == 1
    assert 'En enkel antalfråga' not in saved['content']
    assert len(received) == 1
    content = received[0]['messages'][-1]['content']
    text = content[0]['text'] if visual else content
    assert text.startswith('Hur många objekt finns i elmodellen? Vad säger rörens metadata')
    assert 'Hur många rör finns' not in text
    if valid_citation:
        assert saved['content'].endswith('Rörens metadata [1].')
    else:
        assert saved['citationValidation'] == 'fallback'
        assert '[999]' not in saved['content']
    assert client.get(endpoint).json()[-1]['content'] == saved['content']
    replay = client.post(endpoint + '/stream', json=request)
    assert stream_event(replay.text, 'done')['message'] == saved
    assert stream_event(replay.text, 'token')['token'] == saved['content']
    assert len(received) == 1


@pytest.mark.parametrize('question', [
    'hur många delar har alla el sektion totlat',
    'Hur många objekt finns i elmodellen?',
    'Hur många rör med diameter över 50 mm finns?',
])
def test_unknown_counts_reach_ai_even_without_sources(client, monkeypatch, question):
    received, _ = mock_provider(monkeypatch, 'Modellunderlag saknas för att avgöra antalet i ditt urval.')
    response = client.post(conversation(client) + '/stream', json={
        'message': question, 'requestId': 'unsupported', 'versionIds': []})
    saved = stream_event(response.text, 'done')['message']
    assert saved['status'] == 'completed'
    assert saved['calculation'] is None and saved['mode'] == 'openai'
    assert saved['searchCoverage']['calculationFallback']['status'] == 'unsupported'
    assert saved['searchCoverage']['calculationFallback']['value'] is None
    assert saved['content'] == 'Modellunderlag saknas för att avgöra antalet i ditt urval.'
    assert received[0]['messages'][-1]['content'] == question


def test_mixed_issue_count_keeps_issue_retrieval(client, monkeypatch):
    issue = client.post('/api/v1/buildings/demo-building/issues', json=issue_payload()).json()
    received, _ = mock_provider(monkeypatch, 'Ett öppet ärende [1].')
    response = client.post(conversation(client) + '/stream', json={
        'message': 'Geometrikontroll? Hur många öppna ärenden finns?',
        'requestId': 'mixed-issues', 'noteScope': 'project'})
    saved = stream_event(response.text, 'done')['message']
    assert saved['status'] == 'completed'
    assert len(saved['toolResults']) == 1
    assert saved['searchCoverage']['issueCount'] == 1
    assert saved['citations'][0]['entityId'] == issue['id']
    assert saved['content'].endswith('Ett öppet ärende [1].')
    assert received[0]['messages'][-1]['content'] == 'Hur många öppna ärenden finns'


def test_reported_window_question_sends_image_and_keeps_frozen_object_scope(client, monkeypatch):
    _, version = stored_model(client)
    visual = capture(client, payload(client, [version]))
    received, _ = mock_provider(monkeypatch, 'Fönstren behöver bedömas i det frysta utsnittet [1].')
    endpoint = conversation(client)
    question = 'hur många fönster ha vägen'
    request = {'message': question, 'requestId': 'window-image', 'versionIds': [version],
               'visualContextId': visual['id'], 'objectRef': {'versionId': version, 'objectId': 'wall-a'}}
    saved = stream_event(client.post(endpoint + '/stream', json=request).text, 'done')['message']
    assert saved['status'] == 'completed' and saved['mode'] == 'openai'
    assert saved['calculation'] is None
    assert saved['searchScope']['objectRef']['objectId'] == 'wall-a'
    assert saved['searchScope']['generations'] == visual['models']
    assert all(source.get('objectId') == 'wall-a' for source in saved['citations'] if source.get('kind') == 'model')
    content = received[0]['messages'][-1]['content']
    assert content[0]['text'].startswith(question)
    assert content[1]['type'] == 'image_url'
    assert 'En enkel antalfråga' not in saved['content']
    assert stream_event(client.post(endpoint + '/stream', json=request).text, 'done')['message'] == saved
    assert len(received) == 1


@pytest.mark.parametrize('question', ['Hur många fönster finns?', 'Hur många fönster har norra väggen?'])
def test_count_without_model_retrieves_pdf_before_ai(client, monkeypatch, question):
    included = upload(client, pdf('Norra väggen har tre fönster.'))
    excluded = upload(client, pdf('Hemlig vägg har nittionio fönster.'))
    work(client)
    received, _ = mock_provider(monkeypatch, 'Enligt rapporten har norra väggen tre fönster [1].')
    saved = stream_event(client.post(conversation(client) + '/stream', json={
        'message': question, 'requestId': 'pdf-count', 'versionIds': [included['versionId']],
        'includeNotes': False}).text, 'done')['message']
    assert saved['status'] == 'completed' and saved['mode'] == 'openai'
    assert saved['calculation'] is None
    assert saved['citations'] and all(source['versionId'] == included['versionId'] for source in saved['citations'])
    assert all(source.get('page') == 1 and source.get('indexGenerationId') for source in saved['citations'])
    prompt = received[0]['messages'][0]['content']
    assert 'Norra väggen har tre fönster' in prompt
    assert 'Hemlig' not in prompt and excluded['versionId'] not in prompt


def test_rag_missing_key_is_failure_not_canned_answer(client, monkeypatch):
    monkeypatch.delenv('OPENAI_API_KEY', raising=False)
    saved = stream_event(client.post(conversation(client) + '/stream', json={
        'message': 'hur många fönster ha vägen', 'requestId': 'missing-key', 'versionIds': []}
    ).text, 'done')['message']
    assert saved['status'] == 'failed'
    assert 'OPENAI_API_KEY saknas' in saved['error']
    assert saved['content'] == ''
