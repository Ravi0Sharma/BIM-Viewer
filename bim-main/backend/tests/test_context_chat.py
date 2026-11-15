"""Real retrieval through chat; only planning and answer generation are mocked."""
from copy import deepcopy

import pytest

from helpers import issue_payload, pdf, stored_model, upload, work
from test_graph_api import persist_index
from test_issue_chat import stream_event
from test_visual_chat import conversation, mock_provider
from workspace.core.db import Version


def fire_index(count=12, value='EI60', prefix='fire'):
    return {'schemaVersion': 1, 'coverage': 'ifc-products', 'inventoryComplete': True,
            'propertyCoverage': 'supported-ifc-properties', 'warnings': [], 'objects': [
                {'id': f'{prefix}-{number:02}', 'globalId': f'{prefix}-{number:02}',
                 'name': f'Door {number}', 'type': 'IfcDoor', 'levelId': 'level-0',
                 'properties': [{'path': 'Pset_DoorCommon.FireRating', 'name': 'FireRating',
                                 'value': f'{value} compartment-{number:02}', 'valueType': 'string',
                                 'unit': None, 'siValue': None, 'siUnit': None}], 'relations': []}
                for number in range(count)]}


def fire_model(client, count=12, value='EI60', prefix='fire'):
    _, version = stored_model(client)
    generation = persist_index(client, version, fire_index(count, value, prefix))
    return version, generation


def plan_stub(monkeypatch, queries=None, on_plan=None):
    calls = []

    def plan(frozen, question, *args, **kwargs):
        calls.append({'frozen': deepcopy(frozen), 'question': question})
        if on_plan:
            on_plan(frozen)
        return {'queries': queries or [question, 'FireRating', 'EI60'], 'structuredQueries': [],
                'catalogTruncated': False, 'rejected': []}

    monkeypatch.setattr('workspace.retrieval.planner.plan_context', plan)
    return calls


def post_chat(client, endpoint, **body):
    response = client.post(endpoint + '/stream', json={
        'message': 'Vilken brandklass har dörrarna?', 'requestId': 'context-test', **body})
    assert response.status_code == 200, response.text
    saved = stream_event(response.text, 'done')['message']
    assert saved['status'] == 'completed', saved
    return saved, response.text


def test_real_retriever_puts_more_than_six_relevant_objects_and_values_in_provider_prompt(client, monkeypatch):
    version, generation = fire_model(client)
    calls = plan_stub(monkeypatch)
    received, _ = mock_provider(monkeypatch, 'Dörrarnas brandklass framgår av underlaget [1].')
    saved, stream = post_chat(client, conversation(client), versionIds=[version], includeNotes=False)
    expected = {f'fire-{number:02}' for number in range(12)}
    sources = [source for source in saved['citations'] if source.get('objectId') in expected]
    assert {source['objectId'] for source in sources} == expected
    assert all(source['indexGenerationId'] == generation for source in sources)
    assert len(calls) == len(received) == 1
    prompt = received[0]['messages'][0]['content']
    assert 'FireRating' in prompt and 'EI60' in prompt
    assert all(f'compartment-{number:02}' in prompt for number in range(12))
    assert stream_event(stream, 'citations')['citations'] == saved['citations']
    from workspace.chat.context import evidence_text
    from workspace.retrieval.context import count_tokens
    coverage = saved['searchCoverage']
    assert coverage['tokenBasis'] == 'rendered-evidence-and-coverage'
    assert coverage['planner']['catalogTruncated'] is False and coverage['planner']['rejected'] == []
    assert count_tokens(evidence_text(saved['citations'], coverage)) <= coverage['contextTokens'] <= coverage['contextBudgetTokens']


def test_focus_preserves_other_selected_models_documents_and_notes_but_excludes_unselected_files(client, monkeypatch):
    _, anchor = stored_model(client)
    other, _ = fire_model(client, count=1, value='EI90')
    excluded, _ = fire_model(client, count=1, value='EXCLUDED_SECRET')
    document = upload(client, pdf('FireRating DOCUMENT_ALLOWED EI30.'))
    work(client)
    issue = client.post('/api/v1/buildings/demo-building/issues', json={
        **issue_payload(key='context-note'), 'title': 'FireRating NOTE_ALLOWED EI120',
        'sources': [{'kind': 'model', 'documentId': _model_document(client, other),
                     'versionId': other, 'indexGenerationId': _generation(client, other)}]}).json()
    assert issue.get('id'), issue
    calls = plan_stub(monkeypatch)
    received, _ = mock_provider(monkeypatch, 'Underlagen anger olika brandklasser.')
    saved, _ = post_chat(client, conversation(client), versionIds=[anchor, other, document['versionId']],
                         focusRef={'versionId': anchor, 'indexGenerationId': _generation(client, anchor),
                                   'objectId': 'wall-a'})
    assert {item['version'].id for item in calls[0]['frozen']['files']} == {anchor, other, document['versionId']}
    assert saved['searchScope']['focusRef']['objectId'] == 'wall-a'
    assert not saved['searchScope'].get('objectRef')
    assert any(source.get('versionId') == other for source in saved['citations'])
    assert any(source.get('versionId') == document['versionId'] for source in saved['citations'])
    assert any(source.get('entityId') == issue['id'] for source in saved['citations'])
    prompt = received[0]['messages'][0]['content']
    assert 'DOCUMENT_ALLOWED' in prompt and 'NOTE_ALLOWED' in prompt and 'EI90' in prompt
    assert 'EXCLUDED_SECRET' not in prompt and excluded not in prompt


def _generation(client, version):
    with client.app.state.database.transaction() as session:
        return session.get(Version, version).generation_id


def _model_document(client, version):
    with client.app.state.database.transaction() as session:
        return session.get(Version, version).document_id


def test_legacy_object_filter_stays_strict_and_notes_false_never_enters_answer(client, monkeypatch):
    version, generation = fire_model(client, count=2)
    other, _ = fire_model(client, count=1, value='OTHER_MODEL_SECRET')
    client.post('/api/v1/buildings/demo-building/issues', json={
        **issue_payload(key='excluded-note'), 'title': 'FireRating NOTE_SECRET',
        'sources': [{'kind': 'model', 'documentId': _model_document(client, version),
                     'versionId': version, 'indexGenerationId': generation, 'objectId': 'fire-00'}]})
    calls = plan_stub(monkeypatch)
    received, _ = mock_provider(monkeypatch, 'Valt objekts brandklass finns i underlaget.')
    saved, _ = post_chat(client, conversation(client), versionIds=[version, other], includeNotes=False,
                         objectRef={'versionId': version, 'indexGenerationId': generation, 'objectId': 'fire-00'})
    assert {source.get('objectId') for source in saved['citations'] if source.get('objectId')} == {'fire-00'}
    assert all(source.get('versionId') != other for source in saved['citations'])
    prompt = received[0]['messages'][0]['content']
    assert 'OTHER_MODEL_SECRET' not in prompt and 'NOTE_SECRET' not in prompt
    assert not calls[0]['frozen']['scope']['includeNotes']
    assert not calls[0]['frozen']['scope']['entityRevisions']


def test_new_head_during_planning_does_not_replace_frozen_evidence_and_replay_does_not_replan(client, monkeypatch):
    version, generation = fire_model(client, count=1, value='OLD_EI60')

    def publish_new_head(frozen):
        assert frozen['files'][0]['generationId'] == generation
        persist_index(client, version, fire_index(1, 'NEW_SECRET_EI90'), new_generation=True)

    calls = plan_stub(monkeypatch, on_plan=publish_new_head)
    received, _ = mock_provider(monkeypatch, 'Den frysta brandklassen visas [1].')
    endpoint = conversation(client)
    saved, _ = post_chat(client, endpoint, versionIds=[version], includeNotes=False)
    assert _generation(client, version) != generation
    assert saved['citations']
    assert all(source.get('indexGenerationId') == generation for source in saved['citations'])
    prompt = received[0]['messages'][0]['content']
    assert 'OLD_EI60' in prompt and 'NEW_SECRET_EI90' not in prompt
    replay, _ = post_chat(client, endpoint, versionIds=[version], includeNotes=False)
    assert replay == saved and len(calls) == len(received) == 1


def test_note_revision_frozen_before_planning_survives_edit_and_delete(client, monkeypatch):
    version, generation = fire_model(client, count=1)
    response = client.post('/api/v1/buildings/demo-building/issues', json={
        **issue_payload(key='frozen-note'), 'title': 'FireRating OLD_NOTE_EI60',
        'sources': [{'kind': 'model', 'documentId': _model_document(client, version),
                     'versionId': version, 'indexGenerationId': generation}]})
    assert response.status_code == 201, response.text
    issue = response.json()

    def replace_note(frozen):
        assert any(note['entityId'] == issue['id'] and note['entityRevision'] == 1 for note in frozen['notes'])
        assert client.patch(f"/api/v1/issues/{issue['id']}", json={
            'entityRevision': 1, 'title': 'FireRating NEW_NOTE_SECRET'}).status_code == 200
        assert client.delete(f"/api/v1/issues/{issue['id']}?entityRevision=2").status_code == 200

    plan_stub(monkeypatch, on_plan=replace_note)
    received, _ = mock_provider(monkeypatch, 'Den sparade anteckningen beskriver brandklassen.')
    saved, _ = post_chat(client, conversation(client), versionIds=[version])
    source = next(source for source in saved['citations'] if source.get('entityId') == issue['id'])
    assert source['entityRevision'] == 1
    prompt = received[0]['messages'][0]['content']
    assert 'OLD_NOTE_EI60' in prompt and 'NEW_NOTE_SECRET' not in prompt


def test_deterministic_count_does_not_call_context_planner_or_answer_provider(client, monkeypatch):
    version, _ = fire_model(client)

    def forbidden(*args, **kwargs):
        pytest.fail('Deterministic count must not invoke the context planner')

    monkeypatch.setattr('workspace.retrieval.planner.plan_context', forbidden)
    received, _ = mock_provider(monkeypatch, 'Must not be generated')
    saved, _ = post_chat(client, conversation(client), message='Hur många dörrar finns?', versionIds=[version])
    assert saved['calculation']['value'] == 12
    assert saved['calculation']['status'] == 'complete'
    assert '12 st' in saved['content'] and not received


def test_explicit_empty_scope_has_no_context_sources(client, monkeypatch):
    fire_model(client, count=1, value='OUTSIDE_EMPTY_SCOPE')
    calls = plan_stub(monkeypatch)
    received, _ = mock_provider(monkeypatch, 'Inget underlag valdes.')
    saved, _ = post_chat(client, conversation(client), versionIds=[], includeNotes=False)
    assert saved['citations'] == [] and saved['searchScope']['versionIds'] == []
    assert all(not call['frozen']['files'] for call in calls)
    assert 'OUTSIDE_EMPTY_SCOPE' not in received[0]['messages'][0]['content']


def test_cancel_during_planning_keeps_terminal_state_and_prevents_answer_provider(client, monkeypatch):
    version, _ = fire_model(client)
    endpoint = conversation(client)
    before_cancel = []

    def cancel(frozen):
        current = client.get(endpoint).json()[-1]
        assert current['role'] == 'assistant' and current['status'] == 'streaming'
        before_cancel.append(current)
        stopped = client.post(f"/api/v1/messages/{current['id']}/cancel")
        assert stopped.status_code == 200 and stopped.json()['status'] == 'interrupted'

    calls = plan_stub(monkeypatch, on_plan=cancel)
    received, _ = mock_provider(monkeypatch, 'Must not answer after cancellation')
    response = client.post(endpoint + '/stream', json={
        'message': 'Vilken brandklass har dörrarna?', 'requestId': 'cancel-context', 'versionIds': [version]})
    assert response.status_code == 200, response.text
    saved = stream_event(response.text, 'done')['message']
    assert saved['status'] == 'interrupted' and saved['content'] == ''
    assert saved['citations'] == before_cancel[0]['citations']
    assert len(calls) == 1 and not received


@pytest.mark.parametrize('fault,status', [
    ('outside-files', 422), ('empty-files', 422), ('foreign-generation', 404), ('missing-object', 404),
])
def test_invalid_focus_is_rejected_before_planning_or_answer_generation(client, monkeypatch, fault, status):
    version, generation = fire_model(client, count=1)
    other, other_generation = fire_model(client, count=1)
    reference = {'versionId': version, 'indexGenerationId': generation, 'objectId': 'fire-00'}
    versions = [version]
    if fault == 'outside-files':
        versions = [other]
    elif fault == 'empty-files':
        versions = []
    elif fault == 'foreign-generation':
        reference['indexGenerationId'] = other_generation
    else:
        reference['objectId'] = 'missing'
    calls = plan_stub(monkeypatch)
    received, _ = mock_provider(monkeypatch, 'Must not generate rejected scope')
    response = client.post(conversation(client) + '/stream', json={
        'message': 'Vilken brandklass har objektet?', 'requestId': 'invalid-focus',
        'versionIds': versions, 'focusRef': reference})
    assert response.status_code == status, response.text
    assert not calls and not received


def test_explicit_local_issue_question_does_not_list_every_issue_in_focused_model(client, monkeypatch):
    _, version = stored_model(client)
    issues = []
    for identity in ('wall-a', 'window-a'):
        response = client.post('/api/v1/buildings/demo-building/issues', json={
            **issue_payload(key=f'local-{identity}'), 'title': f'Problem för {identity}',
            'location': {'kind': 'model', 'modelVersionId': version, 'objectId': identity, 'point': [2, 1, -1]}})
        assert response.status_code == 201, response.text
        issues.append(response.json())
    plan_stub(monkeypatch)
    mock_provider(monkeypatch, 'Rapporterade problem för valt objekt.')
    saved, _ = post_chat(client, conversation(client), versionIds=[version],
                         message='Vilka rapporterade problem gäller detta objekt?',
                         focusRef={'versionId': version, 'objectId': 'wall-a',
                                   'indexGenerationId': _generation(client, version)})
    assert {source.get('entityId') for source in saved['citations'] if source.get('kind') == 'entityRevision'} == {
        issues[0]['id']}
    assert 'valt objekt: 1' in saved['content']
    general, _ = post_chat(client, conversation(client), versionIds=[version],
                           message='Visa alla rapporterade problem.',
                           focusRef={'versionId': version, 'objectId': 'wall-a',
                                     'indexGenerationId': _generation(client, version)})
    assert {source['entityId'] for source in general['citations']} == {issue['id'] for issue in issues}


def test_question_about_notes_sends_every_scoped_record_with_object_facts_and_annotation_page(client, monkeypatch):
    _, version = stored_model(client)
    issue = client.post('/api/v1/buildings/demo-building/issues', json={
        **issue_payload(key='discuss'), 'title': 'Går trögt',
        'location': {'kind': 'model', 'modelVersionId': version, 'objectId': 'wall-a', 'point': [2, 1, -1]}})
    assert issue.status_code == 201, issue.text
    report = upload(client)
    work(client)
    note = client.post(f"/api/v1/document-versions/{report['versionId']}/pages/1/annotations", json={
        'type': 'comment', 'geometry': {'points': [[20, 20]]}, 'text': 'Fuktfläck'})
    assert note.status_code == 201, note.text
    plan_stub(monkeypatch, queries=['Sammanfatta anteckningarna'])
    received, _ = mock_provider(monkeypatch, 'Två anteckningar är sparade.')
    saved, _ = post_chat(client, conversation(client), versionIds=[version, report['versionId']],
                         message='Sammanfatta anteckningarna', noteScope='auto')
    # Neither record shares a word with the question; both lead the evidence.
    assert {source.get('entityId') for source in saved['citations'][:2]} == {issue.json()['id'], note.json()['id']}
    assert saved['searchScope']['noteScope'] == 'project'
    prompt = received[0]['messages'][0]['content']
    assert 'Kopplat objekt: Brandvägg (IfcWall), våningsplan Plan 0' in prompt
    assert 'Fuktfläck' in prompt and 'Plats: Dokument · Rapport · rev ' in prompt and ' · sida 1' in prompt
    assert 'Ej placerat' not in prompt


def test_storey_list_is_answered_without_ai_with_breakdown_names_and_more_citations(client, monkeypatch):
    version, _ = fire_model(client)

    def forbidden(*args, **kwargs):
        pytest.fail('A storey list is deterministic and must not invoke the context planner')

    monkeypatch.setattr('workspace.retrieval.planner.plan_context', forbidden)
    received, _ = mock_provider(monkeypatch, 'Must not be generated')
    saved, _ = post_chat(client, conversation(client), message='Lista alla dörrar på plan 0', versionIds=[version])
    assert saved['mode'] == 'calculation' and saved['calculation']['value'] == 12 and not received
    assert 'Per våningsplan: Plan 0: 12.' in saved['content']
    assert '- Door 0 (IfcDoor, Plan 0) · Arkitektur [1]' in saved['content']
    # A list shows every match up to the record-list limit; a count keeps six examples.
    assert len(saved['citations']) == 12
    counted, _ = post_chat(client, conversation(client), message='How many doors are there?', versionIds=[version])
    assert counted['calculation']['value'] == 12 and len(counted['citations']) == 6
    assert 'Matchande objekt (visar 6 av 12):' in counted['content']
    empty, _ = post_chat(client, conversation(client), message='Hur många dörrar finns på plan 1?', versionIds=[version])
    assert empty['calculation']['value'] == 0 and not received
