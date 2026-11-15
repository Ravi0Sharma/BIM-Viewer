"""Frozen evidence fusion, graph expansion and offline context budgeting."""
from copy import deepcopy
import json
import subprocess
import sys

import pytest

from workspace.retrieval import context
from test_structured_search import file, frozen, obj


def document(version='pdf', generation='pg', text='Ventilation behöver kontroll.'):
    item = file([], version=version, generation=generation, kind='document')
    item.update(chunks=[{'id': 'chunk-' + version, 'page': 2, 'content': text}],
                pages=[{'page': 2, 'textSource': 'ocr'}, {'page': 3, 'textStatus': 'no-text',
                        'ocr': {'status': 'failed', 'reason': 'Unreadable'}}])
    return item


def graph_model():
    wall, opening, window = [obj(name, kind) for name, kind in (
        ('wall', 'IfcWall'), ('opening', 'IfcOpeningElement'), ('window', 'IfcWindow'))]
    item = file([wall, opening, window])
    nodes = [{'id': row['id'], 'objectId': row['id'], 'type': row['type'], 'name': row['id']} for row in (wall, opening, window)]
    nodes += [{'id': 'type-node', 'type': 'IfcWindowType', 'name': 'Brandklass EI60'}]
    edges = [{'id': kind, 'kind': kind, 'sourceId': source, 'targetId': target,
              'origin': 'ifc', 'sourceRelation': {'ifcId': index + 1, 'type': 'IfcRelTest'}}
             for index, (kind, source, target) in enumerate([
                 ('voids', 'wall', 'opening'), ('fills', 'opening', 'window'), ('type', 'wall', 'type-node')])]
    item['manifest']['semanticIndex']['graph'] = {'schemaVersion': 1, 'nodes': nodes, 'edges': edges,
        'inventoryComplete': True, 'coverage': {edge['kind']: {'status': 'complete'} for edge in edges}}
    return item


def test_more_than_six_sources_and_identical_text_remain_distinct_between_generations():
    items = [document(str(index), text='Ventilation exakt samma text.') for index in range(12)]
    items.append(document('0', generation='other', text='Ventilation exakt samma text.'))
    result = context.retrieve_context(frozen(*items), 'Ventilation')
    assert len(result['results']) == 13
    assert len({(row['versionId'], row['indexGenerationId'], row['chunkId']) for row in result['results']}) == 13
    assert [row['index'] for row in result['results']] == list(range(1, 14))
    assert result['coverage']['retrievalEngine'] == 'llamaindex'
    assert result['coverage']['complete'] is False and 'calculation' not in result


def test_all_properties_and_relations_are_ranked_before_excerpt_budgeting():
    properties = [{'path': f'Pset.Filler{i}', 'value': f'Neutral {i}'} for i in range(30)]
    properties.append({'path': 'Pset.Brandklass', 'value': 'REI120'})
    relations = [{'kind': 'group', 'targetName': f'Neutral grupp {i}', 'targetId': str(i)} for i in range(16)]
    relations.append({'kind': 'material', 'targetName': 'Titanium', 'targetId': 'titanium'})
    data = frozen(file([obj('wall', properties=properties, relations=relations)]))
    data['scope']['focusRef'] = {'versionId': 'v1', 'objectId': 'wall'}
    result = context.retrieve_context(data, 'Brandklass', queries=['Titanium'])
    source = next(row for row in result['results'] if row.get('objectId') == 'wall')
    assert 'Pset.Brandklass: REI120' in source['excerpt'] and 'Titanium' in source['excerpt']
    assert 'Pset.Filler29' in source['excerpt'] and 'Neutral grupp 15' in source['excerpt']
    assert result['coverage']['queryCount'] == 2


def test_focus_expands_only_frozen_graph_with_real_paths_and_context_node_identity():
    item = graph_model()
    data = frozen(item, file([obj('other', 'IfcPipeSegment')], version='v2', generation='g2'))
    data['scope']['focusRef'] = {'versionId': 'v1', 'indexGenerationId': 'g1', 'objectId': 'wall'}
    before = deepcopy(data)
    result = context.retrieve_context(data, 'Vad finns här?', queries=['IfcPipeSegment'])
    window = next(row for row in result['results'] if row.get('objectId') == 'window')
    assert window['graphPath']['startNodeId'] == 'wall'
    assert [edge['kind'] for edge in window['graphPath']['edges']] == ['voids', 'fills']
    assert [edge['sourceRelation']['ifcId'] for edge in window['graphPath']['edges']] == [1, 2]
    assert window['graphPath']['indexGenerationId'] == 'g1'
    type_node = next(row for row in result['results'] if row.get('graphNodeId') == 'type-node')
    assert 'objectId' not in type_node and type_node['renderable'] is False
    assert any(row.get('objectId') == 'other' for row in result['results'])
    assert data == before


def test_strict_object_scope_does_not_expand_to_graph_neighbours_other_models_or_unlinked_pdf():
    data = frozen(graph_model(), document(), file([obj('other')], version='other'), reference={
        'versionId': 'v1', 'indexGenerationId': 'g1', 'objectId': 'wall'})
    data['scope']['includeNotes'] = True
    data['notes'] = [{'entityId': 'unlinked', 'entityRevision': 2, 'entityKind': 'issue',
                      'snapshot': {'title': 'Ventilation', 'location': {'kind': 'model', 'modelVersionId': 'v1', 'objectId': 'window'}}}]
    result = context.retrieve_context(data, 'Ventilation IfcWindow IfcDoor')
    assert {row.get('objectId') for row in result['results']} == {'wall'}
    assert all(not row.get('graphPath') for row in result['results'])


def test_strict_scope_retains_explicitly_linked_pdf_and_note_revision():
    data = frozen(graph_model(), document(), reference={'versionId': 'v1', 'objectId': 'wall', 'indexGenerationId': 'g1'})
    data['scope']['includeNotes'] = True
    data['notes'] = [{'entityId': 'issue', 'entityRevision': 7, 'entityKind': 'issue', 'snapshot': {
        'title': 'Ventilation vid väggen', 'location': {'kind': 'model', 'modelVersionId': 'v1', 'objectId': 'wall'},
        'sources': [{'versionId': 'pdf', 'page': 2}]}}]
    result = context.retrieve_context(data, 'Ventilation')
    assert any(row.get('chunkId') == 'chunk-pdf' for row in result['results'])
    assert any(row.get('entityId') == 'issue' and row['entityRevision'] == 7 for row in result['results'])


def test_ocr_provenance_and_gaps_are_kept():
    result = context.retrieve_context(frozen(document()), 'Ventilation')
    assert result['results'][0]['textSource'] == 'ocr'
    coverage = result['coverage']['files'][0]
    assert coverage['ocrPages'] == [2] and coverage['pagesWithoutText'] == [3]
    assert coverage['ocrGaps'] == [{'page': 3, 'status': 'failed', 'reason': 'Unreadable'}]


def test_token_budget_measures_sources_including_metadata_and_reports_truncation():
    data = frozen(*(document(str(i), text='Ventilation ' + 'åäö ' * 4000) for i in range(4)))
    result = context.retrieve_context(data, 'Ventilation', token_budget=600)
    cost = sum(context.count_tokens(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(',', ':')))
               for row in result['results'])
    assert 0 < cost <= 600
    assert result['coverage']['contextTokens'] == cost
    assert result['coverage']['truncated'] and result['coverage']['tokenBudgetReached']
    assert result['coverage']['droppedByBudget'] == len(data['files']) - len(result['results'])
    assert result['coverage']['droppedBySourceLimit'] == 0
    assert any(row.get('contextTruncated') for row in result['results'])
    assert all('\ufffd' not in row['excerpt'] for row in result['results'])


def test_source_work_and_candidate_limits_are_explicit(monkeypatch):
    data = frozen(*(document(str(i)) for i in range(10)))
    result = context.retrieve_context(data, 'Ventilation', source_limit=3)
    assert len(result['results']) == 3 and result['coverage']['sourceLimitReached']
    assert result['coverage']['droppedBySourceLimit'] == 7 and result['coverage']['droppedByBudget'] == 0
    monkeypatch.setattr(context, 'CANDIDATE_LIMIT', 2)
    result = context.retrieve_context(data, 'Ventilation')
    assert len(result['results']) <= 2 and result['coverage']['diagnostics']['candidateLimitReached']
    monkeypatch.setattr(context, 'MAX_SCAN_RECORDS', 1)
    result = context.retrieve_context(data, 'Ventilation')
    assert result['coverage']['diagnostics']['workLimitReached'] and result['coverage']['truncated']


def test_invalid_graph_edges_are_not_evidence():
    item = graph_model()
    graph = item['manifest']['semanticIndex']['graph']
    graph['edges'][1]['targetId'] = 'outside-snapshot'
    data = frozen(item)
    data['scope']['focusRef'] = {'versionId': 'v1', 'objectId': 'wall'}
    result = context.retrieve_context(data, 'Vad finns här?')
    assert result['coverage']['diagnostics']['invalidGraphEdges'] == 1
    assert not any(row.get('objectId') == 'window' for row in result['results'])


def test_focus_neighbourhood_precedes_unrelated_work_when_scan_budget_is_small(monkeypatch):
    data = frozen(file([obj(str(i)) for i in range(100)], version='large'), graph_model())
    data['scope']['focusRef'] = {'versionId': 'v1', 'indexGenerationId': 'g1', 'objectId': 'wall'}
    monkeypatch.setattr(context, 'MAX_SCAN_RECORDS', 40)
    result = context.retrieve_context(data, 'Vad finns här?')
    assert any(row.get('objectId') == 'window' and row.get('graphPath') for row in result['results'])
    assert result['coverage']['diagnostics']['workLimitReached']


def test_specific_opening_path_ranks_ahead_of_unrelated_windows_on_same_storey():
    item = graph_model()
    graph = item['manifest']['semanticIndex']['graph']
    graph['nodes'].append({'id': 'floor', 'name': 'Same floor', 'type': 'IfcBuildingStorey'})
    unrelated = [obj('a-window-' + str(index), 'IfcWindow') for index in range(30)]
    item['manifest']['semanticIndex']['objects'].extend(unrelated)
    graph['nodes'].extend({'id': row['id'], 'objectId': row['id'], 'name': row['id'], 'type': row['type']} for row in unrelated)
    for index, identity in enumerate(['wall', 'window'] + [row['id'] for row in unrelated]):
        graph['edges'].insert(0, {'id': 'contain-' + identity, 'kind': 'containedIn', 'sourceId': identity,
            'targetId': 'floor', 'origin': 'ifc', 'sourceRelation': {'ifcId': 100 + index, 'type': 'IfcRelContainedInSpatialStructure'}})
    data = frozen(item)
    data['scope']['focusRef'] = {'versionId': 'v1', 'objectId': 'wall'}
    result = context.retrieve_context(data, 'IfcWindow', token_budget=2500)
    relevant = next(row for row in result['results'] if row.get('objectId') == 'window')
    assert [edge['kind'] for edge in relevant['graphPath']['edges']] == ['voids', 'fills']
    assert all(relevant['index'] < row['index'] for row in result['results'] if row.get('objectId', '').startswith('a-window-'))


def test_empty_queries_and_zero_budget_are_empty_and_inputs_are_validated():
    assert context.retrieve_context(frozen(document()), '')['results'] == []
    assert context.retrieve_context(frozen(document()), 'Ventilation', token_budget=0)['results'] == []
    assert context.retrieve_context(frozen(document()), 'Ventilation', source_limit=0)['results'] == []
    with pytest.raises(ValueError):
        context.retrieve_context(frozen(), 'test', token_budget=-1)


def test_import_and_tokenization_need_no_network_or_provider_key(tmp_path):
    script = """
import os, socket
os.environ['OPENAI_API_KEY'] = ''
os.environ['TIKTOKEN_CACHE_DIR'] = '/nonexistent-workspace-tokenizer-cache'
def denied(*args, **kwargs):
    raise AssertionError('Retrieval attempted network access')
socket.socket.connect = denied
from workspace.retrieval.context import count_tokens, retrieve_context
assert count_tokens('Väggens fönster') > 0
assert retrieve_context({'scope': {}, 'files': [], 'notes': []}, 'test')['results'] == []
"""
    result = subprocess.run([sys.executable, '-c', script], capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr


def record(identity, title, linked=None):
    return {'entityId': identity, 'entityRevision': 1, 'entityKind': 'issue',
            'snapshot': {'title': title, 'status': 'open',
                         'location': {'kind': 'model', 'modelVersionId': 'v1', 'objectId': identity}},
            **({'object': linked} if linked else {})}


def test_question_about_saved_records_ranks_them_first_without_shared_words():
    data = frozen(file([obj(f'door-{number:02}') for number in range(30)]))
    data['scope']['includeNotes'] = True
    data['notes'] = [record('crack', 'Spricka i karm'),
                     record('stiff', 'Går trögt', {'name': 'Ytterdörr', 'type': 'IfcDoor', 'level': 'Plan 2'})]
    result = context.retrieve_context(data, 'Vilka problem gäller dörrarna?', source_limit=10)
    # The record anchored to a door matches the question's object type; the other
    # record shares no word with the question and is still part of the discussion.
    assert [row.get('entityId') for row in result['results'][:2]] == ['stiff', 'crack']
    assert 'Kopplat objekt: Ytterdörr (IfcDoor), våningsplan Plan 2' in result['results'][0]['excerpt']
    assert sum('objectId' in row for row in result['results']) == 8  # other evidence fills the rest
    # Without a record word only real matches enter, and nothing is promoted.
    plain = context.retrieve_context(data, 'Brandklass för dörrarna', source_limit=40)
    assert [row['entityId'] for row in plain['results'] if row.get('entityId')] == ['stiff']
    assert plain['results'][0].get('entityId') is None


def test_object_evidence_names_the_storey_and_keeps_its_exact_id():
    item = file([obj('door', level='level-2'), obj('loose', level='level-9')])
    item['manifest']['levels'] = [{'id': 'level-2', 'name': 'Plan 2'}]
    result = context.retrieve_context(frozen(item), 'IfcDoor')
    excerpts = {row['objectId']: row['excerpt'] for row in result['results'] if row.get('objectId')}
    assert 'Våningsplan: Plan 2 (level-2)' in excerpts['door']
    assert 'Våningsplan: level-9' in excerpts['loose']
