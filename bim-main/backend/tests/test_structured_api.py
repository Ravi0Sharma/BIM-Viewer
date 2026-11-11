"""Full-scope arithmetic through search/SSE, with isolated model snapshots."""
from copy import deepcopy
import hashlib
import json

import pytest

from workspace.core.db import Generation
from workspace.core.db import Version

from workspace.core.schemas import MessageInput
from helpers import stored_model, issue_payload, upload, work
from workspace.core import entities as entity_store


def indexed_model(client, count=14):
    document_id, version_id = stored_model(client)
    with client.app.state.database.transaction() as session:
        version = session.get(Version, version_id)
        manifest = deepcopy(version.manifest)
        manifest['semanticIndex'] = {'schemaVersion': 1, 'coverage': 'ifc-products',
            'propertyCoverage': 'supported-ifc-properties', 'warnings': [], 'objects': [
                {'id': f'pipe-{i:03}', 'globalId': f'pipe-{i:03}', 'name': f'Rör {i}',
                 'type': 'IfcPipeSegment', 'levelId': 'level-0',
                 'properties': [{'path': 'Qto_PipeSegmentBaseQuantities.Length', 'name': 'Length',
                                 'value': 1000, 'valueType': 'number', 'unit': 'mm', 'siValue': 1, 'siUnit': 'm'}],
                 'relations': [{'kind': 'group', 'targetId': 'system-1', 'targetName': 'Värme', 'targetType': 'IfcSystem'}]}
                for i in range(count)]}
        version.manifest = manifest
        session.get(Generation, version.generation_id).config = {'manifest': manifest}
        return document_id, version_id, version.generation_id


def search(client, **body):
    response = client.post('/api/v1/buildings/demo-building/search', json={'question': 'Sök', **body})
    assert response.status_code == 200, response.text
    return response.json()


def conversation(client):
    created = client.post('/api/v1/buildings/demo-building/conversations', json={}).json()
    return f"/api/v1/conversations/{created['id']}/messages"


def test_count_and_sum_use_entire_scope_before_citation_limit(client):
    _, first, _ = indexed_model(client, 14)
    _, second, _ = indexed_model(client, 9)
    result = search(client, question='Hur många rör finns?', versionIds=[first, second, first], limit=1)
    assert result['calculation']['value'] == 23
    assert result['calculation']['status'] == 'complete'
    assert len(result['results']) == 1
    assert '23 st' in result['calculationAnswer']
    query = {'objectTypes': ['IfcPipeSegment'], 'aggregate': {
        'operation': 'sum', 'propertyPath': 'Qto_PipeSegmentBaseQuantities.Length'}}
    result = search(client, versionIds=[first, second], structuredQuery=query, limit=1)
    assert result['calculation']['value'] == 23
    assert result['calculation']['unit'] == 'm'
    assert result['calculation']['includedCount'] == 23


def test_filters_relations_and_object_scope_apply_before_count(client):
    _, version_id, _ = indexed_model(client)
    query = {'objectTypes': ['IfcPipeSegment'], 'levelId': 'level-0',
             'properties': [{'path': 'Qto_PipeSegmentBaseQuantities.Length', 'operator': 'gte', 'value': 1000, 'unit': 'mm'}],
             'relations': [{'kind': 'group', 'targetName': 'Värme'}], 'aggregate': {'operation': 'count'}}
    result = search(client, versionIds=[version_id], structuredQuery=query,
                    objectRef={'versionId': version_id, 'objectId': 'pipe-000'})
    assert result['calculation']['value'] == 1
    assert result['results'][0]['renderable'] is False
    query['relations'][0]['targetName'] = 'Kyla'
    assert search(client, versionIds=[version_id], structuredQuery=query)['calculation']['value'] == 0


def test_partial_empty_and_document_scope_are_not_full_building_totals(client):
    _, version_id = stored_model(client)
    partial = search(client, question='Hur många väggar finns?', versionIds=[version_id])
    assert partial['calculation']['value'] == 1
    assert partial['calculation']['status'] == 'partial'
    assert 'Ofullständigt' in partial['calculationAnswer']
    empty = search(client, question='Hur många väggar finns?', versionIds=[])
    assert empty['calculation']['value'] is None
    assert empty['calculation']['status'] == 'empty-scope'
    document = upload(client)
    work(client)
    result = search(client, question='Hur många väggar finns?', versionIds=[document['versionId']])
    assert result['calculation']['status'] == 'no-models'


def test_calculation_is_local_frozen_and_replay_does_not_reread_generation(client, monkeypatch):
    import openai
    _, version_id, generation_id = indexed_model(client)
    monkeypatch.setattr(openai, 'OpenAI', lambda **kwargs: pytest.fail('Calculation must not call AI'))
    endpoint = conversation(client)
    body = {'message': 'Hur många rör finns?', 'requestId': 'count-replay', 'versionIds': [version_id]}
    assert client.post(endpoint + '/stream', json=body).status_code == 200
    answer = client.get(endpoint).json()[-1]
    assert answer['mode'] == 'calculation' and answer['status'] == 'completed'
    assert answer['calculation']['value'] == 14 and len(answer['citations']) == 6
    assert answer['generationIds'] == [generation_id]
    with client.app.state.database.transaction() as session:
        version = session.get(Version, version_id)
        manifest = deepcopy(version.manifest)
        manifest['semanticIndex']['objects'] = []
        generation = Generation(version_id=version_id, status='ready', config={'manifest': manifest})
        session.add(generation)
        session.flush()
        version.generation_id, version.manifest = generation.id, manifest
    assert client.post(endpoint + '/stream', json=body).status_code == 200
    replay = client.get(endpoint).json()[-1]
    assert replay['content'] == answer['content'] and replay['calculation'] == answer['calculation']
    assert search(client, question=body['message'], versionIds=[version_id])['calculation']['value'] == 0


def test_unsupported_qualified_count_cannot_silently_count_all_pipes(client, monkeypatch):
    from test_visual_chat import mock_provider
    _, version_id, _ = indexed_model(client)
    received, _ = mock_provider(monkeypatch, 'Utdraget visar rörlängder men inget verifierat antal över 2 m [1].')
    endpoint = conversation(client)
    client.post(endpoint + '/stream', json={'message': 'Hur många rör är längre än 2 m?',
                                          'requestId': 'qualified', 'versionIds': [version_id]})
    answer = client.get(endpoint).json()[-1]
    assert answer['calculation'] is None and answer['citations']
    assert answer['searchCoverage']['calculationFallback']['status'] == 'unsupported'
    assert answer['searchCoverage']['calculationFallback']['value'] is None
    assert received[0]['messages'][-1]['content'] == 'Hur många rör är längre än 2 m?'


def test_semantic_only_source_can_be_saved_but_cannot_be_a_geometric_anchor(client):
    document_id, version_id, generation_id = indexed_model(client)
    source = {'kind': 'model', 'documentId': document_id, 'versionId': version_id,
              'indexGenerationId': generation_id, 'objectId': 'pipe-000', 'renderable': True}
    response = client.post('/api/v1/buildings/demo-building/issues', json={**issue_payload(key='semantic-source'), 'sources': [source]})
    assert response.status_code == 201, response.text
    assert response.json()['sources'][0]['renderable'] is False
    response = client.post('/api/v1/buildings/demo-building/issues', json={**issue_payload(key='semantic-location'),
        'location': {'kind': 'model', 'modelVersionId': version_id, 'indexGenerationId': generation_id,
                     'objectId': 'pipe-000', 'point': [0, 0, 0]}})
    assert response.status_code == 422


def test_new_query_field_keeps_previous_message_hash_replay(client):
    _, version_id, _ = indexed_model(client)
    endpoint = conversation(client)
    body = {'message': 'Hur många rör finns?', 'requestId': 'previous-hash', 'versionIds': [version_id]}
    client.post(endpoint + '/stream', json=body)
    with client.app.state.database.transaction() as session:
        assistant = next(row for row in entity_store.entities(session, kind='message', parent_id=endpoint.split('/')[-2]) if row.data['role'] == 'assistant')
        # Reconstruct the actual older schema, before query and visual fields.
        previous = MessageInput(**body).model_dump(exclude={'focusRef', 'structuredQuery', 'visualContextId'})
        assistant.request_hash = hashlib.sha256(json.dumps(previous, sort_keys=True).encode()).hexdigest()
    assert client.post(endpoint + '/stream', json=body).status_code == 200
    assert client.post(endpoint + '/stream', json={**body, 'structuredQuery': {}}).status_code == 409


def test_explicit_query_controls_chat_even_when_text_looks_like_issue_request(client):
    _, version_id, _ = indexed_model(client)
    issue = client.post('/api/v1/buildings/demo-building/issues', json=issue_payload(key='query-issue')).json()
    endpoint = conversation(client)
    for number, question in enumerate(['Vilka ärenden finns?', 'Visa rör']):
        response = client.post(endpoint + '/stream', json={'message': question, 'requestId': f'explicit-{number}',
            'versionIds': [version_id], 'issueId': issue['id'], 'structuredQuery': {'objectTypes': ['IfcPipeSegment']}})
        assert response.status_code == 200
        answer = client.get(endpoint).json()[-1]
        assert answer['status'] == 'completed'
        assert answer['searchCoverage']['queryKind'] == 'structured'
        assert any(source.get('objectId') for source in answer['citations'])


@pytest.mark.parametrize('query', [
    {'aggregate': {'operation': 'sum'}},
    {'aggregate': {'operation': 'execute'}},
    {'properties': [{'path': 'Pset.X', 'operator': 'gt', 'value': 'hello'}]},
    {'properties': [{'path': 'Pset.X', 'operator': 'eq'}]},
    {'relations': [{'kind': 'invented'}]},
    {'properties': [{'path': 'Pset.X', 'operator': 'eq', 'value': True, 'unit': 'm'}]},
    {'properties': [{'path': 'Pset.X', 'operator': 'exists', 'unit': 'm'}]},
])
def test_structured_query_validation(client, query):
    assert client.post('/api/v1/buildings/demo-building/search', json={
        'question': 'x', 'versionIds': [], 'structuredQuery': query}).status_code == 422
