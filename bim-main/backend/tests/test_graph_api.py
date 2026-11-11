"""Generation-bound relation paths through the public search API."""
from copy import deepcopy

import ifcopenshell
import pytest

from helpers import stored_model
from workspace.core.db import Generation, Version
from workspace.models.index import build_ifc_index


def relation_model():
    model = ifcopenshell.file(schema='IFC4')

    def entity(kind, name):
        return model.create_entity(kind, GlobalId=ifcopenshell.guid.new(), Name=name)

    wall = entity('IfcWall', 'Selected wall')
    windows = []
    for number, kind in enumerate(['IfcWindow', 'IfcWindow', 'IfcDoor']):
        opening = entity('IfcOpeningElement', f'Opening {number}')
        filling = entity(kind, f'Filling {number}')
        model.create_entity('IfcRelVoidsElement', GlobalId=ifcopenshell.guid.new(),
                            RelatingBuildingElement=wall, RelatedOpeningElement=opening)
        model.create_entity('IfcRelFillsElement', GlobalId=ifcopenshell.guid.new(),
                            RelatingOpeningElement=opening, RelatedBuildingElement=filling)
        if kind == 'IfcWindow':
            windows.append(filling.GlobalId)
    entity('IfcWindow', 'Unrelated window')
    return model, wall.GlobalId, windows


def persist_index(client, version_id, index, *, new_generation=False):
    with client.app.state.database.transaction() as session:
        version = session.get(Version, version_id)
        manifest = deepcopy(version.manifest)
        manifest['semanticIndex'] = deepcopy(index)
        if new_generation:
            generation = Generation(version_id=version_id, status='ready', config={'manifest': manifest})
            session.add(generation)
            session.flush()
            version.generation_id = generation.id
        else:
            session.get(Generation, version.generation_id).config = {'manifest': manifest}
        version.manifest = manifest
        return version.generation_id


@pytest.fixture
def graph_model(client):
    model, wall_id, windows = relation_model()
    _, version_id = stored_model(client)
    generation_id = persist_index(client, version_id, build_ifc_index(model))
    return {'model': model, 'versionId': version_id, 'indexGenerationId': generation_id,
            'objectId': wall_id, 'windows': windows}


def graph_query(model, *, count=True):
    query = {'graph': {'startRef': {key: model[key] for key in
                                  ('versionId', 'indexGenerationId', 'objectId')},
                       'steps': [{'kind': 'voids', 'direction': 'out'},
                                 {'kind': 'fills', 'direction': 'out'}]},
             'objectTypes': ['IfcWindow']}
    if count:
        query['aggregate'] = {'operation': 'count'}
    return query


def request(client, model, query=None, **body):
    return client.post('/api/v1/buildings/demo-building/search', json={
        'question': 'Relation query', 'versionIds': [model['versionId']],
        'structuredQuery': graph_query(model) if query is None else query, **body})


def test_graph_count_filters_endpoints_and_counts_before_citation_limit(client, graph_model):
    response = request(client, graph_model, limit=1)
    assert response.status_code == 200, response.text
    result = response.json()
    assert result['calculation']['value'] == 2
    assert result['calculation']['status'] == 'complete'
    assert result['coverage']['complete'] is True
    assert len(result['results']) == 1
    assert result['results'][0]['objectId'] in graph_model['windows']
    assert result['results'][0]['indexGenerationId'] == graph_model['indexGenerationId']
    proof = result['results'][0]['graphPath']
    assert proof['indexGenerationId'] == graph_model['indexGenerationId']
    assert [edge['sourceRelation']['type'] for edge in proof['edges']] == [
        'IfcRelVoidsElement', 'IfcRelFillsElement']
    for edge in proof['edges']:
        original = graph_model['model'].by_id(edge['sourceRelation']['ifcId'])
        assert original.GlobalId == edge['sourceRelation']['globalId']
        assert edge['origin'] == 'ifc'
    assert '2 st' in result['calculationAnswer']


def test_graph_list_and_direction_are_distinct_from_start_object_filter(client, graph_model):
    query = graph_query(graph_model, count=False)
    response = request(client, graph_model, query)
    assert response.status_code == 200, response.text
    assert {row['objectId'] for row in response.json()['results']} == set(graph_model['windows'])
    assert 'calculation' not in response.json()
    query['graph']['steps'][0]['direction'] = 'in'
    response = request(client, graph_model, query)
    assert response.status_code == 200, response.text
    assert response.json()['results'] == []
    assert response.json()['coverage']['complete'] is True


def test_graph_start_pins_historical_generation_after_new_head(client, graph_model):
    before = request(client, graph_model).json()
    model = graph_model['model']
    for relation in list(model.by_type('IfcRelFillsElement')):
        model.remove(relation)
    latest = persist_index(client, graph_model['versionId'], build_ifc_index(model), new_generation=True)
    response = request(client, graph_model)
    assert response.status_code == 200, response.text
    result = response.json()
    assert result['calculation']['value'] == before['calculation']['value'] == 2
    assert {row['indexGenerationId'] for row in result['results']} == {graph_model['indexGenerationId']}
    current = request(client, {**graph_model, 'indexGenerationId': latest})
    assert current.status_code == 200, current.text
    assert current.json()['calculation']['value'] == 0
    assert current.json()['coverage']['complete'] is True


def test_matching_ids_in_another_selected_model_do_not_merge_graphs(client, graph_model):
    _, other_version = stored_model(client)
    persist_index(client, other_version, build_ifc_index(graph_model['model']))
    response = request(client, graph_model, versionIds=[graph_model['versionId'], other_version])
    assert response.status_code == 200, response.text
    result = response.json()
    assert result['calculation']['value'] == 2
    assert {row['versionId'] for row in result['results']} == {graph_model['versionId']}
    assert {row['indexGenerationId'] for row in result['results']} == {graph_model['indexGenerationId']}


def test_legacy_index_without_graph_is_unknown_not_zero(client, graph_model):
    index = build_ifc_index(graph_model['model'])
    index.pop('graph', None)
    persist_index(client, graph_model['versionId'], index)
    response = request(client, graph_model)
    assert response.status_code == 200, response.text
    result = response.json()
    assert result['calculation']['value'] is None
    assert result['calculation']['status'] != 'complete'
    assert result['coverage']['complete'] is False


@pytest.mark.parametrize('empty', [True, False])
def test_graph_start_must_belong_to_explicit_version_scope(client, graph_model, empty):
    _, other_version = stored_model(client)
    response = request(client, graph_model, versionIds=[] if empty else [other_version])
    assert response.status_code == 422, response.text


def test_missing_graph_seed_returns_not_found(client, graph_model):
    response = request(client, {**graph_model, 'objectId': 'missing-object'})
    assert response.status_code == 404, response.text


def test_graph_does_not_read_foreign_generation(client, graph_model):
    _, other_version = stored_model(client)
    with client.app.state.database.transaction() as session:
        other_generation = session.get(Version, other_version).generation_id
    response = request(client, {**graph_model, 'indexGenerationId': other_generation})
    assert response.status_code == 404, response.text


def test_conflicting_explicit_object_filter_is_rejected(client, graph_model):
    response = request(client, graph_model, objectRef={
        'versionId': graph_model['versionId'], 'indexGenerationId': graph_model['indexGenerationId'],
        'objectId': graph_model['windows'][0]})
    assert response.status_code == 422, response.text


@pytest.mark.parametrize('extra', [
    {'levelId': 'level-0'},
    {'properties': [{'path': 'Pset.X', 'operator': 'exists'}]},
    {'relations': [{'kind': 'group'}]},
    {'aggregate': {'operation': 'sum', 'propertyPath': 'Pset.Length'}},
])
def test_unsupported_graph_filter_combinations_are_rejected(client, graph_model, extra):
    response = request(client, graph_model, {**graph_query(graph_model), **extra})
    assert response.status_code == 422, response.text


@pytest.mark.parametrize('steps', [
    [],
    [{'kind': 'voids', 'direction': 'out'}] * 5,
    [{'kind': 'invented', 'direction': 'out'}],
    [{'kind': 'voids', 'direction': 'both'}],
])
def test_invalid_graph_path_is_rejected(client, graph_model, steps):
    query = graph_query(graph_model)
    query['graph']['steps'] = steps
    response = request(client, graph_model, query)
    assert response.status_code == 422, response.text


def test_graph_start_requires_explicit_generation(client, graph_model):
    query = graph_query(graph_model)
    del query['graph']['startRef']['indexGenerationId']
    response = request(client, graph_model, query)
    assert response.status_code == 422, response.text
