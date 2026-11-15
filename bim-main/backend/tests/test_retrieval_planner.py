"""Planner provider doubles exercise schema and frozen-catalog validation."""
from copy import deepcopy
import json
from types import SimpleNamespace

import pytest

from workspace.retrieval import planner


@pytest.fixture
def frozen():
    reference = {'versionId': 'model-v', 'indexGenerationId': 'model-g', 'objectId': 'wall'}
    return {'scope': {'versionIds': ['model-v'], 'focusRef': reference, 'objectRef': None,
                       'includeNotes': True}, 'notes': [], 'files': [{
        'version': SimpleNamespace(id='model-v'),
        'document': SimpleNamespace(kind='model', title='Arkitektur'), 'generationId': 'model-g',
        'manifest': {'semanticIndex': {'schemaVersion': 1, 'objects': [
            {'id': 'wall', 'name': 'Wall A', 'type': 'IfcWall', 'levelId': 'level-1',
             'properties': [{'path': 'Pset_WallCommon.FireRating', 'value': 'EI60'}],
             'relations': [{'kind': 'type', 'targetId': 'type-a', 'targetName': 'Fire wall', 'targetType': 'IfcWallType'}]},
            {'id': 'window', 'type': 'IfcWindow', 'properties': [], 'relations': []}],
            'graph': {'coverage': {'voids': {'status': 'complete'}, 'fills': {'status': 'complete'}},
                      'nodes': [{'id': 'wall', 'objectId': 'wall', 'globalId': 'wall', 'name': 'Wall A', 'type': 'IfcWall'},
                                {'id': 'window', 'objectId': 'window', 'globalId': 'window', 'name': 'Window A', 'type': 'IfcWindow'}]}}}}]}


def provider(monkeypatch, plan=None, *, fail=False, finish='stop', refusal=None):
    calls = []

    class Client:
        def __init__(self, **kwargs):
            self.chat = SimpleNamespace(completions=SimpleNamespace(parse=self.parse))

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def parse(self, **kwargs):
            calls.append(kwargs)
            if fail:
                raise RuntimeError('private-api-key must never be returned')
            return SimpleNamespace(choices=[SimpleNamespace(finish_reason=finish, message=SimpleNamespace(
                parsed=plan or {'queries': [], 'structuredQueries': [], 'unresolved': []}, refusal=refusal))],
                usage=SimpleNamespace(prompt_tokens=30, completion_tokens=10, total_tokens=40))

    monkeypatch.setattr(planner, 'OpenAI', Client)
    return calls


def graph_query(frozen):
    return {'objectTypes': ['IfcWindow'], 'aggregate': {'operation': 'count'}, 'graph': {
        'startRef': deepcopy(frozen['scope']['focusRef']),
        'steps': [{'kind': 'voids', 'direction': 'out'}, {'kind': 'fills', 'direction': 'out'}]}}


def test_exact_catalog_properties_history_and_focus_reach_planner(monkeypatch, frozen):
    query = {'objectTypes': ['IfcWall'], 'properties': [
        {'path': 'Pset_WallCommon.FireRating', 'operator': 'eq', 'value': 'EI60'}], 'aggregate': {'operation': 'count'}}
    calls = provider(monkeypatch, {'queries': ['brandklass EI60', 'fire rating'],
                                  'structuredQueries': [query, graph_query(frozen)], 'unresolved': []})
    history = [{'role': 'user', 'content': f'Fråga {number}'} for number in range(7)]
    history.append({'role': 'assistant', 'content': 'PRIVATE OLD ANSWER'})
    result = planner.plan_context(frozen, 'Vad gäller för väggen?', history=history)
    assert result['status'] == 'planned' and len(result['structuredQueries']) == 2
    assert result['queries'] == ['Vad gäller för väggen?', 'brandklass EI60', 'fire rating']
    payload = json.loads(calls[0]['messages'][1]['content'])
    assert payload['previousUserQuestions'] == ['Fråga 3', 'Fråga 4', 'Fråga 5', 'Fråga 6']
    assert 'PRIVATE OLD ANSWER' not in json.dumps(calls, default=str)
    assert 'Pset_WallCommon.FireRating' in payload['catalog'][0]['properties']
    assert payload['catalog'][0]['starts'][0]['objectId'] == 'wall'
    assert calls[0]['response_format'] is planner.RetrievalPlan
    assert result['usage'] == {'prompt_tokens': 30, 'completion_tokens': 10, 'total_tokens': 40}


def test_empty_scope_never_calls_provider(monkeypatch, frozen):
    calls = provider(monkeypatch)
    frozen['scope']['versionIds'] = []
    assert planner.plan_context(frozen, 'Fråga')['reason'] == 'empty-scope'
    assert not calls


@pytest.mark.parametrize('change', [
    {'objectTypes': ['IfcInvented']},
    {'levelId': 'foreign-level'},
    {'properties': [{'path': 'Pset_Secret.X', 'operator': 'exists'}]},
    {'aggregate': {'operation': 'sum', 'propertyPath': 'Invented.Length'}},
    {'relations': [{'kind': 'group', 'targetId': 'foreign-system'}]},
])
def test_unknown_catalog_fields_are_unresolved_not_executed(monkeypatch, frozen, change):
    calls = provider(monkeypatch, {'queries': ['underlag'], 'structuredQueries': [change], 'unresolved': []})
    result = planner.plan_context(frozen, 'Fråga')
    assert len(calls) == 1 and result['status'] == 'planned'
    assert result['structuredQueries'] == [] and result['unresolved'] and result['rejected']


@pytest.mark.parametrize('field,value', [('versionId', 'foreign-v'), ('indexGenerationId', 'new-head'), ('objectId', 'window')])
def test_graph_start_must_be_exact_catalog_candidate(monkeypatch, frozen, field, value):
    query = graph_query(frozen)
    query['graph']['startRef'][field] = value
    provider(monkeypatch, {'queries': [], 'structuredQueries': [query], 'unresolved': []})
    result = planner.plan_context(frozen, 'Fråga')
    assert result['structuredQueries'] == []
    assert result['rejected'] == ['graph-start-outside-catalog']


def test_named_graph_start_requires_unique_original_identity_and_name(monkeypatch, frozen):
    query = graph_query(frozen)
    frozen['scope']['focusRef'] = None
    provider(monkeypatch, {'queries': [], 'structuredQueries': [query], 'unresolved': []})
    assert len(planner.plan_context(frozen, 'Vilken typ har Wall A?')['structuredQueries']) == 1
    nodes = frozen['files'][0]['manifest']['semanticIndex']['graph']['nodes']
    nodes.append({'id': 'another', 'objectId': 'another', 'globalId': 'another', 'name': 'Wall A', 'type': 'IfcWall'})
    assert planner.plan_context(frozen, 'Vilken typ har Wall A?')['structuredQueries'] == []


def test_same_named_object_in_two_files_is_not_an_unambiguous_start(monkeypatch, frozen):
    query = graph_query(frozen)
    frozen['scope']['focusRef'] = None
    other = deepcopy(frozen['files'][0])
    other['version'].id, other['generationId'] = 'other-v', 'other-g'
    frozen['files'].append(other)
    frozen['scope']['versionIds'].append('other-v')
    provider(monkeypatch, {'queries': [], 'structuredQueries': [query], 'unresolved': []})
    assert planner.plan_context(frozen, 'Vilken typ har Wall A?')['structuredQueries'] == []


def test_nonproduct_graph_class_cannot_be_counted_as_product_inventory(monkeypatch, frozen):
    frozen['files'][0]['manifest']['semanticIndex']['graph']['nodes'].append(
        {'id': 'type-a', 'name': 'Wall type', 'type': 'IfcWallType'})
    provider(monkeypatch, {'queries': [], 'structuredQueries': [
        {'objectTypes': ['IfcWallType'], 'aggregate': {'operation': 'count'}}], 'unresolved': []})
    result = planner.plan_context(frozen, 'Hur många typer?')
    assert result['structuredQueries'] == [] and result['rejected'] == ['class-outside-catalog']


@pytest.mark.parametrize('plan', [
    {'queries': ['x'] * 5, 'structuredQueries': [], 'unresolved': []},
    {'queries': ['x'], 'structuredQueries': [{}] * 5, 'unresolved': []},
    {'queries': [], 'structuredQueries': [], 'unresolved': [], 'sql': 'SELECT *'},
    {'queries': [], 'structuredQueries': [{'graph': {'startRef': {'versionId': 'v', 'objectId': 'x'}, 'steps': []}}], 'unresolved': []},
])
def test_provider_plan_schema_limits_fail_closed(monkeypatch, frozen, plan):
    provider(monkeypatch, plan)
    result = planner.plan_context(frozen, 'Originalfrågan')
    assert result['status'] == 'failed' and result['reason'] == 'invalid-plan'
    assert result['queries'] == ['Originalfrågan'] and result['structuredQueries'] == []


def test_provider_errors_are_safe_and_original_query_survives(monkeypatch, frozen):
    provider(monkeypatch, fail=True)
    result = planner.plan_context(frozen, 'Originalfrågan')
    assert result['reason'] == 'planner-unavailable' and result['status'] == 'failed'
    assert 'private-api-key' not in json.dumps(result)
    assert result['queries'] == ['Originalfrågan']


@pytest.mark.parametrize('kwargs', [{'finish': 'length'}, {'refusal': 'Refused'}])
def test_incomplete_or_refused_provider_plan_is_not_used(monkeypatch, frozen, kwargs):
    provider(monkeypatch, **kwargs)
    assert planner.plan_context(frozen, 'Fråga')['reason'] == 'provider-incomplete'


def test_catalog_is_bounded_and_does_not_send_property_values(monkeypatch, frozen):
    obj = frozen['files'][0]['manifest']['semanticIndex']['objects'][0]
    obj['properties'] = [{'path': f'Pset_{number}.' + 'X' * 300, 'value': 'PRIVATE PROPERTY VALUE'} for number in range(1000)]
    calls = provider(monkeypatch)
    result = planner.plan_context(frozen, 'Fråga')
    payload = json.loads(calls[0]['messages'][1]['content'])
    assert len(json.dumps(payload['catalog'], ensure_ascii=False)) <= planner.CATALOG_CHARS
    assert payload['catalog'] and result['catalogTruncated'] is True
    assert 'PRIVATE PROPERTY VALUE' not in json.dumps(calls, default=str)


def test_planner_usage_is_sent_to_supplied_trace(monkeypatch, frozen):
    provider(monkeypatch)
    usage = []
    planner.plan_context(frozen, 'Fråga', trace=SimpleNamespace(record_usage=usage.append))
    assert usage[0].total_tokens == 40


def test_storey_names_reach_planner_so_a_named_storey_maps_to_its_exact_id(monkeypatch, frozen):
    frozen['files'][0]['manifest']['levels'] = [{'id': 'level-1', 'name': 'Plan 2', 'elevation': 3}]
    query = {'objectTypes': ['IfcWall'], 'levelId': 'level-1', 'aggregate': {'operation': 'count'}}
    calls = provider(monkeypatch, {'queries': [], 'structuredQueries': [query], 'unresolved': []})
    result = planner.plan_context(frozen, 'Hur många väggar med brandklass finns på plan 2?')
    payload = json.loads(calls[0]['messages'][1]['content'])
    assert payload['catalog'][0]['levels'] == [{'id': 'level-1', 'name': 'Plan 2'}]
    assert [row['levelId'] for row in result['structuredQueries']] == ['level-1'] and not result['rejected']
