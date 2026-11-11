"""Traversal proof, work limits and chat behavior, independent of citation caps."""
from copy import deepcopy

import pytest
from fastapi import HTTPException

from test_graph_api import relation_model, persist_index
from test_issue_chat import stream_event
from test_structured_search import file, frozen
from test_visual_chat import conversation, mock_provider
from helpers import stored_model
from workspace.models.index import build_ifc_index
from workspace.retrieval import graph
from workspace.retrieval.structured import execute, infer_query


@pytest.fixture
def graph_scope():
    model, wall, windows = relation_model()
    index = build_ifc_index(model)
    item = file(index['objects'])
    item['manifest']['semanticIndex'] = index
    reference = {'versionId': 'v1', 'indexGenerationId': 'g1', 'objectId': wall}
    return frozen(item, reference=reference), windows


def query(scope):
    return infer_query('Hur många fönster har väggen?', scope['scope']['objectRef'])


def test_duplicate_edges_do_not_duplicate_endpoints_and_proofs_are_frozen(graph_scope):
    scope, windows = graph_scope
    original = deepcopy(scope)
    index = scope['files'][0]['manifest']['semanticIndex']['graph']
    index['edges'] += deepcopy(index['edges'])
    result = execute(scope, query(scope), limit=1)
    assert result['calculation']['value'] == len(windows) == 2
    assert result['coverage']['truncated'] is True
    assert result['coverage']['complete'] is True
    result['results'][0]['graphPath']['edges'][0]['kind'] = 'changed'
    assert all(edge['kind'] != 'changed' for edge in index['edges'])
    assert scope['scope'] == original['scope']


def test_incoming_path_and_cycles_end_at_requested_depth(graph_scope):
    scope, _ = graph_scope
    plan = query(scope)
    plan['objectTypes'] = ['IfcWall']
    plan['graph']['steps'] = [{'kind': 'voids', 'direction': 'out'}, {'kind': 'voids', 'direction': 'in'}]
    result = execute(scope, plan)
    assert result['calculation']['value'] == 1
    assert result['results'][0]['objectId'] == scope['scope']['objectRef']['objectId']


@pytest.mark.parametrize('fault', ['missing-target', 'missing-family', 'partial-family', 'ambiguous-inventory'])
def test_incomplete_graph_never_returns_a_verified_zero(graph_scope, fault):
    scope, _ = graph_scope
    index = scope['files'][0]['manifest']['semanticIndex']['graph']
    if fault == 'missing-target':
        next(edge for edge in index['edges'] if edge['kind'] == 'fills')['targetId'] = 'absent'
    elif fault == 'missing-family':
        del index['coverage']['fills']
    elif fault == 'partial-family':
        index['coverage']['fills']['status'] = 'partial'
    else:
        index['inventoryComplete'] = False
    result = execute(scope, query(scope))
    assert result['calculation']['value'] is None
    assert not result['coverage']['complete']


@pytest.mark.parametrize('constant', ['MAX_GRAPH_RECORDS', 'MAX_TRAVERSAL_EDGES'])
def test_work_limit_returns_unknown_and_no_intermediate_objects(graph_scope, monkeypatch, constant):
    scope, _ = graph_scope
    monkeypatch.setattr(graph, constant, 1)
    result = execute(scope, query(scope))
    assert result['calculation']['value'] is None
    assert result['coverage']['workLimitReached'] is True
    assert result['results'] == []


def test_natural_wall_question_rejects_a_selected_window(graph_scope):
    scope, windows = graph_scope
    scope['scope']['objectRef']['objectId'] = windows[0]
    with pytest.raises(HTTPException) as error:
        execute(scope, query(scope))
    assert error.value.status_code == 422


def test_context_node_has_model_source_without_invalid_product_id(graph_scope):
    scope, _ = graph_scope
    index = scope['files'][0]['manifest']['semanticIndex']['graph']
    seed = scope['scope']['objectRef']['objectId']
    index['nodes'].append({'id': 'type-node', 'ifcId': 10000, 'name': 'Wall type', 'type': 'IfcWallType'})
    index['edges'].append({'id': 'type-edge', 'kind': 'type', 'sourceId': seed, 'targetId': 'type-node',
                           'origin': 'ifc', 'sourceRelation': {'ifcId': 10001, 'type': 'IfcRelDefinesByType'}})
    plan = query(scope)
    plan['objectTypes'] = ['IfcWallType']
    plan['graph']['steps'] = [{'kind': 'type', 'direction': 'out'}]
    result = execute(scope, plan)
    assert result['calculation']['value'] == 1
    source = result['results'][0]
    assert 'objectId' not in source
    assert source['renderable'] is False and source['graphNodeId'] == 'type-node'


@pytest.mark.parametrize('mixed', [False, True])
@pytest.mark.parametrize('legacy', [False, True])
def test_chat_saves_graph_proofs_and_preserves_missing_capability_for_provider(client, monkeypatch, mixed, legacy):
    model, wall, _ = relation_model()
    _, version = stored_model(client)
    index = build_ifc_index(model)
    if legacy:
        index.pop('graph')
    generation = persist_index(client, version, index)
    received, _ = mock_provider(monkeypatch, 'Underlag för frågan saknas.' if legacy else 'En öppning är en modellerad utsparing.')
    endpoint = conversation(client)
    body = {'message': 'Hur många fönster har väggen?' + (' Vad betyder öppning?' if mixed else ''),
            'requestId': 'graph-chat', 'versionIds': [version],
            'objectRef': {'versionId': version, 'objectId': wall, 'indexGenerationId': generation}}
    response = client.post(endpoint + '/stream', json=body)
    assert response.status_code == 200, response.text
    saved = stream_event(response.text, 'done')['message']
    assert saved['status'] == 'completed'
    if legacy:
        assert received
        assert 'Relationsgraf saknas' in received[0]['messages'][0]['content']
        assert saved['calculation'] is None
    else:
        assert '2 st' in saved['content']
        assert any(source.get('graphPath') for source in saved['citations'])
        assert len(received) == int(mixed)
    replay = client.post(endpoint + '/stream', json=body)
    assert stream_event(replay.text, 'done')['message'] == saved
    assert len(received) == int(legacy or mixed)


def test_qualified_wall_question_is_not_silently_broadened(graph_scope):
    scope, _ = graph_scope
    assert infer_query('Hur många fönster har väggen på plan 2?', scope['scope']['objectRef']).get('clarification')


def test_mixed_graph_and_inventory_never_claims_zero_pipes_on_selected_wall(client, monkeypatch):
    model, wall, _ = relation_model()
    _, version = stored_model(client)
    generation = persist_index(client, version, build_ifc_index(model))
    received, _ = mock_provider(monkeypatch, 'Rörantal för hela modellen kräver separat modellurval.')
    response = client.post(conversation(client) + '/stream', json={
        'message': 'Hur många fönster har väggen och hur många rör finns?',
        'requestId': 'mixed-graph-inventory', 'versionIds': [version],
        'objectRef': {'versionId': version, 'indexGenerationId': generation, 'objectId': wall}})
    assert response.status_code == 200, response.text
    saved = stream_event(response.text, 'done')['message']
    assert saved['toolResults'][0]['calculation']['value'] == 2
    assert saved['toolResults'][1]['calculation']['value'] is None
    assert '2 st' in saved['content'] and '0 st' not in saved['content']
    assert 'ställ den andra antalfrågan separat' in received[0]['messages'][0]['content']
