"""Search scopes and frozen evidence against temporary synthetic workspaces."""
from copy import deepcopy
import hashlib
import json

from workspace.core.db import Document
from workspace.core.db import Generation
from workspace.core.db import Version

from workspace.retrieval.scope import freeze_scope
from workspace.retrieval.search import rank_frozen
from helpers import issue_payload, pdf, stored_model, upload, work
from workspace.core import entities as entity_store


def search(client, **body):
    response = client.post('/api/v1/buildings/demo-building/search', json={'question': 'unikpumpnotering', **body})
    assert response.status_code == 200, response.text
    return response.json()


def object_issue(client, version_id, key='object-note'):
    body = {**issue_payload(key=key), 'title': 'unikpumpnotering', 'description': 'Kontroll av pumpen',
            'location': {'kind': 'model', 'modelVersionId': version_id, 'objectId': 'wall-a', 'point': [2, 1, -1]}}
    response = client.post('/api/v1/buildings/demo-building/issues', json=body)
    assert response.status_code == 201, response.text
    return response.json()


def pipe_model(client):
    _, version_id = stored_model(client)
    with client.app.state.database.transaction() as session:
        version = session.get(Version, version_id)
        manifest = deepcopy(version.manifest)
        manifest['objects'] = [
            {'id': f'wc-{index}', 'name': 'WC UP-Spülkasten Betätigung vorne:35 x 60cm',
             'type': 'IfcSanitaryTerminal', 'properties': {'HLS': {'Anschlusswert DU': 0.0025}}}
            for index in range(6)
        ] + [
            {'id': 'sink', 'name': 'Waschtisch:60 x 60cm', 'type': 'IfcSanitaryTerminal',
             'properties': {'HLS': {'Anschlusswert DU': 0.0005}}},
            {'id': 'pipe-a', 'name': 'Abwasser Rohr', 'type': 'IfcPipeSegment'},
            {'id': 'pipe-b', 'name': 'Trinkwasser Rohr', 'type': 'IfcPipeSegment'},
            {'id': 'fitting', 'name': 'Rohrbogen', 'type': 'IfcPipeFitting'},
        ]
        version.manifest = manifest
        session.get(Generation, version.generation_id).config = {'manifest': manifest}
    return version_id


def test_swedish_pipe_question_finds_ifc_pipes_without_du_sanitary_noise(client):
    version_id = pipe_model(client)
    for question in ['ser du problemet med rören', 'rör', 'röret', 'rörledning',
                     'rörledningen', 'rörledningar', 'rörledningarna']:
        result = search(client, versionIds=[version_id], question=question)
        assert {source['objectId'] for source in result['results'] if 'objectId' in source} == {
            'pipe-a', 'pipe-b', 'fitting'}
        assert result['results'][0]['excerpt'].startswith('Modellöversikt:')
        assert result['coverage']['files'][0]['status'] == 'manifest-only'
    assert search(client, versionIds=[version_id], question='ser du det med')['results'] == []
    technical = search(client, versionIds=[version_id], question='DU')
    assert technical['results'] and all('IfcSanitaryTerminal' in source['excerpt'] for source in technical['results'])


def test_pipe_question_keeps_pdf_and_note_matches(client):
    document = upload(client, pdf('Kontroll av rören: lackage vid skarv.'))
    work(client)
    body = {'clientId': 'pipe-comment', 'type': 'comment', 'text': 'Kontrollera rören vid skarven',
            'geometry': {'points': [[20, 30]]}}
    note = client.post(f"/api/v1/document-versions/{document['versionId']}/pages/1/annotations", json=body).json()
    result = search(client, versionIds=[document['versionId']], question='ser du problemet med rören')
    assert any(source.get('page') == 1 and 'rören' in source['excerpt'] for source in result['results'])
    assert any(source.get('entityId') == note['id'] for source in result['results'])


def test_swedish_building_words_find_non_swedish_ifc_objects(client):
    _, version_id = stored_model(client)
    kinds = ['IfcDoor', 'IfcWindow', 'IfcSpace', 'IfcWall', 'IfcWallStandardCase']
    with client.app.state.database.transaction() as session:
        version = session.get(Version, version_id)
        manifest = deepcopy(version.manifest)
        manifest['objects'] = [{'id': kind, 'name': 'Nederlandse naam', 'type': kind} for kind in kinds]
        version.manifest = manifest
        session.get(Generation, version.generation_id).config = {'manifest': manifest}
    for noun, kind in zip(['dörrar', 'fönster', 'rum', 'väggar'], kinds):
        result = search(client, versionIds=[version_id], question=f'Hur många {noun} finns?')
        expected = {'IfcWall', 'IfcWallStandardCase'} if kind == 'IfcWall' else {kind}
        assert result['calculation']['value'] == len(expected)
        assert result['calculation']['status'] == 'partial'  # Legacy manifest is not a full IFC inventory.
        assert {source['objectId'] for source in result['results'] if 'objectId' in source} == expected
    assert search(client, versionIds=[version_id], question='dörrhandtag')['results'] == []


def test_pipe_inflection_finds_legacy_model_summary_without_reclassifying_generic_flows(client):
    model_id, version_id = stored_model(client)
    with client.app.state.database.transaction() as session:
        session.get(Document, model_id).title = 'Sixty5 — Rör/VS'
        version = session.get(Version, version_id)
        manifest = deepcopy(version.manifest)
        manifest['objects'] = [{'id': 'flow', 'name': 'Leiding', 'type': 'IfcFlowSegment'}]
        version.manifest = manifest
        session.get(Generation, version.generation_id).config = {'manifest': manifest}
    result = search(client, versionIds=[version_id], question='Ser du problemet med rören?')
    assert len(result['results']) == 1
    assert 'Objekttyp IfcFlowSegment: 1.' in result['results'][0]['excerpt']
    assert 'IfcPipeSegment' not in result['results'][0]['excerpt']


def test_pdf_heading_keeps_finding_across_chunk_boundary_on_same_physical_page(client):
    from workspace.documents.pdf_engine import fitz
    pdf = fitz.open()
    page = pdf.new_page(width=500, height=700)
    finding = '1.4 Flodesbrist i sal B173: skall atgardas.'
    page.insert_text((30, 35), '\n'.join(['Anmärkningar'] + ['Kontroll av installation enligt ritning.'] * 36 + [finding]), fontsize=10)
    pdf.new_page().insert_text((30, 35), 'Annan sida utan efterfragad rubrik.')
    document = upload(client, pdf.tobytes())
    pdf.close()
    work(client)
    result = search(client, versionIds=[document['versionId']], question='Vilka anmärkningar finns?')
    assert len(result['results']) >= 2
    assert all(s['page'] == 1 and s['chunkId'] for s in result['results'])
    assert any(finding in s['excerpt'] for s in result['results'])
    assert search(client, versionIds=[document['versionId']], question='finns många')['results'] == []


def test_object_notes_project_notes_empty_scope_and_wrong_object_kind(client):
    _, version_id = stored_model(client)
    _, other_version = stored_model(client)
    note = object_issue(client, version_id)
    other_note = object_issue(client, other_version, 'other-object-note')
    unplaced = client.post('/api/v1/buildings/demo-building/issues', json={**issue_payload(key='unplaced'), 'title': 'unikpumpnotering'}).json()
    reference = {'versionId': version_id, 'objectId': 'wall-a'}
    result = search(client, versionIds=[version_id], objectRef=reference)
    notes = [source for source in result['results'] if source.get('kind') == 'entityRevision']
    assert [source['entityId'] for source in notes] == [note['id']]
    assert result['scope']['entityRevisions'] == [{'entityId': note['id'], 'entityRevision': 1, 'entityKind': 'issue'}]
    stopwords = search(client, versionIds=[version_id], objectRef=reference, question='ser du det med')
    assert {source['objectId'] for source in stopwords['results'] if 'objectId' in source} == {'wall-a'}
    assert {source['entityId'] for source in stopwords['results'] if 'entityId' in source} == {note['id']}
    assert not any(source.get('entityId') == unplaced['id'] for source in search(client, versionIds=[version_id])['results'])
    project = search(client, noteScope='project')
    assert {source['entityId'] for source in project['results'] if source.get('kind') == 'entityRevision'} == {note['id'], unplaced['id'], other_note['id']}
    assert search(client, versionIds=[], noteScope='project')['results'] == []
    assert not any(source.get('kind') == 'entityRevision' for source in search(client, versionIds=[version_id], includeNotes=False)['results'])
    document = upload(client)
    work(client)
    wrong = client.post('/api/v1/buildings/demo-building/search', json={'question': 'x', 'versionIds': [document['versionId']], 'objectRef': {'versionId': document['versionId'], 'objectId': 'wall-a'}})
    assert wrong.status_code == 422
    missing = client.post('/api/v1/buildings/demo-building/search', json={'question': 'x', 'versionIds': [version_id], 'objectRef': {'versionId': version_id, 'objectId': 'absent'}})
    assert missing.status_code == 404


def test_note_citation_and_chat_replay_survive_edit_delete_and_new_model_generation(client):
    model_id, version_id = stored_model(client)
    note = object_issue(client, version_id)
    conversation = client.post('/api/v1/buildings/demo-building/conversations', json={}).json()
    endpoint = f"/api/v1/conversations/{conversation['id']}/messages/stream"
    body = {'message': 'unikpumpnotering', 'requestId': 'frozen-answer', 'versionIds': [version_id], 'issueId': note['id']}
    assert client.post(endpoint, json=body).status_code == 200
    answer = client.get(f"/api/v1/conversations/{conversation['id']}/messages").json()[-1]
    citation = next(source for source in answer['citations'] if source.get('kind') == 'entityRevision')
    stored_source = {key: citation[key] for key in ('kind', 'buildingId', 'entityId', 'entityRevision', 'entityKind', 'excerpt')}
    cited_issue = client.post('/api/v1/buildings/demo-building/issues', json={**issue_payload(key='cites-note'), 'sources': [stored_source]})
    assert cited_issue.status_code == 201, cited_issue.text
    assert 'anteckning' in answer['content'] and answer['searchScope']['entityRevisions']
    assert client.patch(f"/api/v1/issues/{note['id']}", json={'entityRevision': 1, 'title': 'Replaced', 'status': 'resolved'}).status_code == 200
    assert client.delete(f"/api/v1/issues/{note['id']}?entityRevision=2").status_code == 200
    assert not any(source.get('entityId') == note['id'] for source in search(client, versionIds=[version_id])['results'])
    saved = client.get(f"/api/v1/buildings/demo-building/entities/{note['id']}/revisions/1")
    assert saved.status_code == 200 and saved.json()['snapshot']['title'] == 'unikpumpnotering'
    stored_model(client, document_id=model_id)
    assert client.post(endpoint, json=body).status_code == 200
    replay = client.get(f"/api/v1/conversations/{conversation['id']}/messages").json()[-1]
    assert replay['citations'] == answer['citations'] and replay['content'] == answer['content']
    other = client.post('/api/v1/buildings', json={'name': 'Foreign'}).json()['id']
    assert client.get(f"/api/v1/buildings/{other}/entities/{note['id']}/revisions/1").status_code == 404
    assert client.post(f'/api/v1/buildings/{other}/issues', json={**issue_payload(key='foreign-ref'), 'sources': [stored_source]}).status_code == 404


def test_freeze_before_ranking_keeps_note_metadata_and_manifest(client):
    model_id, version_id = stored_model(client)
    note = object_issue(client, version_id)
    with client.app.state.database.transaction() as session:
        frozen = freeze_scope(session, 'demo-building', [version_id], {'versionId': version_id, 'objectId': 'wall-a'})
        version = session.get(Version, version_id)
        old_generation = version.generation_id
        manifest = deepcopy(version.manifest)
        manifest['objects'][0]['name'] = 'REPLACED MODEL'
        generation = Generation(version_id=version_id, status='ready', config={'manifest': manifest})
        session.add(generation)
        session.flush()
        version.generation_id, version.manifest, version.revision = generation.id, manifest, 'REPLACED REVISION'
        session.get(Document, model_id).title = 'REPLACED TITLE'
        entity_store.mutate(session, entity_store.entity(session, note['id']), 1, {'title': 'REPLACED NOTE'})
        ranked = rank_frozen(frozen, 'unikpumpnotering Brandvägg')
        assert 'REPLACED' not in json.dumps(ranked, ensure_ascii=False)
        model_source = next(source for source in ranked['results'] if source.get('kind') == 'model')
        assert model_source['indexGenerationId'] == old_generation
        assert next(source for source in ranked['results'] if source.get('kind') == 'entityRevision')['entityRevision'] == 1


def test_pdf_comments_are_searchable_and_no_text_coverage_is_explicit(client):
    document = upload(client, pdf(blank=True))
    work(client)
    body = {'clientId': 'search-comment', 'type': 'comment', 'text': 'unikpumpnotering', 'geometry': {'points': [[20, 30]]}}
    created = client.post(f"/api/v1/document-versions/{document['versionId']}/pages/1/annotations", json=body).json()
    result = search(client, versionIds=[document['versionId']])
    source = next(source for source in result['results'] if source.get('kind') == 'entityRevision')
    assert source['entityKind'] == 'annotation' and source['entityId'] == created['id'] and source['sourceVersionId'] == document['versionId']
    assert result['coverage']['files'][0]['pagesWithoutText'] == [2]
    pending = upload(client, b'%PDF broken')
    work(client)
    failed = search(client, versionIds=[pending['versionId']])
    assert failed['results'] == []
    assert failed['coverage']['files'][0]['status'] == 'index-unavailable'
    assert failed['coverage']['files'][0]['indexStatus'] == 'failed'


def test_old_generation_sources_validate_and_default_search_survives_reindex_failure(client):
    document_id, version_id = stored_model(client)
    old = search(client, versionIds=[version_id], question='Brandvägg')['results'][0]
    with client.app.state.database.transaction() as session:
        version = session.get(Version, version_id)
        old_generation = version.generation_id
        changed = deepcopy(version.manifest)
        changed['objects'] = []
        new_generation = Generation(version_id=version_id, status='ready', config={'manifest': changed})
        session.add(new_generation)
        session.flush()
        version.manifest, version.generation_id, version.index_status = changed, new_generation.id, 'failed'
    assert version_id in search(client, question='våningar')['scope']['versionIds']
    historical = search(client, versionIds=[version_id], objectRef={'versionId': version_id, 'objectId': 'wall-a', 'indexGenerationId': old_generation}, question='Brandvägg')
    assert historical['results'][0]['indexGenerationId'] == old_generation
    manifest = client.get(f'/api/v1/model-versions/{version_id}/manifest?generationId={old_generation}')
    assert manifest.status_code == 200 and manifest.json()['objects'][0]['id'] == 'wall-a'
    stored_source = {key: old[key] for key in ('kind', 'documentId', 'versionId', 'objectId', 'indexGenerationId', 'point', 'excerpt') if key in old}
    created = client.post('/api/v1/buildings/demo-building/issues', json={**issue_payload(key='model-source'), 'sources': [stored_source]})
    assert created.status_code == 201, created.text
    _, wrong_version = stored_model(client)
    invalid = {**stored_source, 'versionId': wrong_version, 'documentId': document_id}
    assert client.post('/api/v1/buildings/demo-building/issues', json={**issue_payload(key='invalid-model-source'), 'sources': [invalid]}).status_code in (404, 422)


def test_legacy_message_hash_replays_without_retrieving_new_evidence(client):
    document = upload(client)
    work(client)
    conversation = client.post('/api/v1/buildings/demo-building/conversations', json={}).json()
    endpoint = f"/api/v1/conversations/{conversation['id']}/messages/stream"
    body = {'message': 'Spricka', 'requestId': 'legacy-hash', 'versionIds': [document['versionId']], 'issueId': None}
    assert client.post(endpoint, json=body).status_code == 200
    with client.app.state.database.transaction() as session:
        assistant = next(row for row in entity_store.entities(session, kind='message', parent_id=conversation['id']) if row.data['role'] == 'assistant')
        assistant.request_hash = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    assert client.post(endpoint, json=body).status_code == 200
    assert client.post(endpoint, json={**body, 'includeNotes': False}).status_code == 409


def test_previous_assistant_excerpts_do_not_bypass_new_empty_scope(client, monkeypatch):
    from types import SimpleNamespace
    import openai
    document = upload(client, pdf('hemlig SCOPE_PRIVATE_FACT'))
    work(client)
    conversation = client.post('/api/v1/buildings/demo-building/conversations', json={}).json()
    endpoint = f"/api/v1/conversations/{conversation['id']}/messages/stream"
    assert client.post(endpoint, json={'message': 'hemlig', 'requestId': 'old-scope', 'versionIds': [document['versionId']]}).status_code == 200
    assert 'SCOPE_PRIVATE_FACT' in client.get(f"/api/v1/conversations/{conversation['id']}/messages").json()[-1]['content']
    calls = []

    class FakeStream:
        def __iter__(self):
            return iter([SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content='Underlaget räcker inte.'))])])

        def close(self):
            pass

    def complete(**kwargs):
        calls.append(kwargs)
        return FakeStream()

    monkeypatch.setattr(openai, 'OpenAI', lambda **kwargs: SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=complete))))
    monkeypatch.setenv('OPENAI_API_KEY', 'fake-local-test')
    assert client.post(endpoint, json={'message': 'Vad vet du nu?', 'requestId': 'empty-scope', 'versionIds': [], 'includeNotes': False}).status_code == 200
    assert len(calls) == 1
    assert 'SCOPE_PRIVATE_FACT' not in json.dumps(calls, ensure_ascii=False)
    assert all(message['role'] != 'assistant' for message in calls[0]['messages'])
    saved = client.get(f"/api/v1/conversations/{conversation['id']}/messages").json()[-1]
    assert saved['citations'] == [] and saved['searchScope']['versionIds'] == []


def test_coverage_detects_model_candidate_limit_without_claiming_total_count(client):
    version_id = pipe_model(client)
    limited = search(client, versionIds=[version_id], question='DU', limit=6)
    assert len(limited['results']) == limited['coverage']['returnedCount'] == 6
    assert limited['coverage']['resultLimit'] == 6
    assert limited['coverage']['truncated'] is True
    all_matches = search(client, versionIds=[version_id], question='DU', limit=7)
    assert len(all_matches['results']) == all_matches['coverage']['returnedCount'] == 7
    assert all_matches['coverage']['truncated'] is False
    assert 'totalCount' not in all_matches['coverage']


def test_coverage_counts_scoped_issue_list_before_limit(client):
    _, version_id = stored_model(client)
    object_issue(client, version_id, 'coverage-a')
    object_issue(client, version_id, 'coverage-b')
    limited = search(client, versionIds=[version_id], question='Vilka ärenden finns?', limit=1)
    assert limited['coverage']['issueCount'] == 2
    assert limited['coverage']['returnedCount'] == limited['coverage']['resultLimit'] == 1
    assert limited['coverage']['truncated'] is True
    complete_list = search(client, versionIds=[version_id], question='Vilka ärenden finns?', limit=2)
    assert complete_list['coverage']['returnedCount'] == 2
    assert complete_list['coverage']['truncated'] is False
    empty = search(client, versionIds=[], question='Unikträff')
    assert empty['scope']['files'] == []
    assert empty['coverage']['returnedCount'] == 0
    assert empty['coverage']['truncated'] is False


def test_structured_coverage_caps_only_citations_not_calculation(client):
    version_id = pipe_model(client)
    result = search(client, versionIds=[version_id], question='Hur många objekt finns?', limit=1)
    assert result['calculation']['value'] == 10
    assert result['coverage']['matchedCount'] == 10
    assert result['coverage']['resultLimit'] == result['coverage']['returnedCount'] == 1
    assert result['coverage']['truncated'] is True
    unsupported = search(client, versionIds=[version_id], question='Hur många objekt är röda?', limit=1)
    assert unsupported['coverage']['returnedCount'] == 0
    assert unsupported['coverage']['truncated'] is False
