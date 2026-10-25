"""Inventory totals use complete frozen selections, independent of top citations."""
from copy import deepcopy
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from workspace.retrieval.structured import execute
from workspace.retrieval.structured import infer_query
from workspace.retrieval.structured import semantic_model_results


def property_row(value, unit='m', path='Qto.Length', scale=1):
    return {'path': path, 'name': path.rsplit('.', 1)[-1], 'value': value,
            'valueType': 'number', 'unit': unit,
            'siValue': value * scale if unit is not None else None,
            'siUnit': 'm' if unit == 'mm' else unit}


def obj(identity, kind='IfcDoor', properties=None, level='level-1', relations=None):
    return {'id': identity, 'globalId': identity, 'name': 'Neutral name', 'type': kind,
            'levelId': level, 'properties': properties or [], 'relations': relations or []}


def file(objects, version='v1', generation='g1', coverage='ifc-products', kind='model'):
    return {'version': SimpleNamespace(id=version, filename='model.ifc', revision='R1', index_status='ready'),
            'document': SimpleNamespace(id='doc-' + version, title='Test model', kind=kind),
            'generationId': generation, 'manifest': {'objects': [], 'levels': [],
                'semanticIndex': {'schemaVersion': 1, 'coverage': coverage,
                                  'propertyCoverage': 'supported-ifc-properties', 'warnings': [], 'objects': objects}}}


def frozen(*files, reference=None):
    return {'scope': {'buildingId': 'building', 'versionIds': list(dict.fromkeys(row['version'].id for row in files)),
                      'generations': [{'versionId': row['version'].id, 'indexGenerationId': row['generationId']} for row in files],
                      'objectRef': reference, 'includeNotes': False, 'frozenAt': '2026-10-23T00:00:00Z'},
            'files': list(files), 'notes': []}


COUNT = {'aggregate': {'operation': 'count'}}
SUM = {'aggregate': {'operation': 'sum', 'propertyPath': 'Qto.Length'}}


def test_count_is_full_scope_before_limit_and_identity_does_not_collapse_files():
    objects = [obj(str(number)) for number in range(50)]
    first = file(objects + [deepcopy(objects[0])])
    second = file([obj('0')], version='v2', generation='g2')
    result = execute(frozen(first, first, second), COUNT, limit=3)
    assert result['calculation']['value'] == 51
    assert result['calculation']['matchedCount'] == 51
    assert result['calculation']['status'] == 'complete'
    assert len(result['results']) == 3
    assert result['coverage']['identity'] == 'version-generation-object'
    assert result['results'][0]['indexGenerationId'] == 'g1'


def test_different_generations_and_selected_object_remain_separate():
    first, second = file([obj('same')]), file([obj('same')], generation='g2')
    assert execute(frozen(first, second), COUNT)['calculation']['value'] == 2
    reference = {'versionId': 'v1', 'indexGenerationId': 'g1', 'objectId': 'same'}
    result = execute(frozen(first, second, reference=reference), COUNT)
    assert result['calculation']['value'] == 1
    assert result['results'][0]['indexGenerationId'] == 'g1'
    reference['indexGenerationId'] = None
    assert execute(frozen(first, reference=reference), COUNT)['calculation']['value'] == 1


def test_types_are_or_and_other_filters_are_all_required_with_si_comparisons():
    relation = {'kind': 'material', 'targetId': 'steel', 'targetName': 'Steel', 'targetType': 'IfcMaterial'}
    source = frozen(file([
        obj('match', properties=[property_row(2000, 'mm', scale=.001)], relations=[relation]),
        obj('short', properties=[property_row(.5)], relations=[relation]),
        obj('other-level', properties=[property_row(2)], level='level-2', relations=[relation]),
        obj('no-relation', properties=[property_row(2)]),
        obj('wrong-type', kind='IfcWall', properties=[property_row(2)], relations=[relation]),
    ]))
    query = {'objectTypes': ['IfcDoor', 'IfcWindow'], 'levelId': 'level-1',
             'properties': [{'path': 'Qto.Length', 'operator': 'gte', 'value': 1500, 'unit': 'mm'}],
             'relations': [{'kind': 'material', 'targetName': 'steel'}], **COUNT}
    result = execute(source, query)
    assert result['calculation']['value'] == 1
    assert result['results'][0]['objectId'] == 'match'


def test_property_predicates_are_typed_and_paths_unambiguous():
    boolean = {'path': 'Pset.Flag', 'value': True, 'siValue': None, 'siUnit': None}
    source = frozen(file([obj('bool', properties=[boolean]), obj('duplicate', properties=[property_row(2), property_row(3)])]))
    assert execute(source, {'properties': [{'path': 'Pset.Flag', 'operator': 'eq', 'value': 1}], **COUNT})['calculation']['value'] == 0
    assert execute(source, {'properties': [{'path': 'Pset.Flag', 'operator': 'eq', 'value': True}], **COUNT})['calculation']['value'] == 1
    assert execute(source, {'properties': [{'path': 'Qto.Length', 'operator': 'gt', 'value': 1}], **COUNT})['calculation']['value'] == 0
    assert execute(source, {'properties': [{'path': 'Qto.Length', 'operator': 'exists'}], **COUNT})['calculation']['value'] == 1


def test_relation_ids_preserve_case_sensitive_identity():
    source = frozen(file([obj('door', relations=[{'kind': 'group', 'targetId': 'Abc', 'targetName': 'System'}])]))
    assert execute(source, {'relations': [{'kind': 'group', 'targetId': 'abc'}], **COUNT})['calculation']['value'] == 0
    assert execute(source, {'relations': [{'kind': 'GROUP', 'targetId': 'Abc'}], **COUNT})['calculation']['value'] == 1


def test_unknown_unit_numeric_filters_do_not_compare_raw_values_to_si():
    source = frozen(file([obj('unknown', properties=[property_row(2000, None)]),
                          obj('known', properties=[property_row(2000, 'mm', scale=.001)])]))
    result = execute(source, {'properties': [{'path': 'Qto.Length', 'operator': 'gt', 'value': 1}], **COUNT})
    assert [row['objectId'] for row in result['results']] == ['known']
    assert result['calculation']['status'] == 'partial'
    assert result['coverage']['files'][0]['filterUnknownCount'] == 1


def test_query_units_are_case_sensitive_and_incompatible_dimensions_are_partial():
    source = frozen(file([obj('pressure', properties=[property_row(1, 'Pa')])]))
    low = {'properties': [{'path': 'Qto.Length', 'operator': 'gt', 'value': 1, 'unit': 'mPa'}], **COUNT}
    high = deepcopy(low)
    high['properties'][0]['unit'] = 'MPa'
    assert execute(source, low)['calculation']['value'] == 1
    assert execute(source, high)['calculation']['value'] == 0
    high['properties'][0]['unit'] = 'mm'
    assert execute(source, high)['calculation']['status'] == 'partial'
    high['properties'][0]['unit'] = 'typo'
    with pytest.raises(HTTPException) as error:
        execute(source, high)
    assert error.value.status_code == 422


def test_duplicate_string_property_is_not_a_complete_negative_match():
    row = {'path': 'Pset.FireRating', 'value': 'EI60', 'siValue': None, 'siUnit': None}
    result = execute(frozen(file([obj('door', properties=[row, deepcopy(row)])])),
                     {'properties': [{'path': 'Pset.FireRating', 'value': 'EI60'}], **COUNT})
    assert result['calculation']['status'] == 'partial'
    assert result['calculation']['value'] == 0


def test_extraction_warnings_make_property_relation_and_sum_results_partial():
    item = file([obj('door', properties=[property_row(2)])])
    item['manifest']['semanticIndex']['warnings'] = ['Some properties could not be read']
    assert execute(frozen(item), COUNT)['calculation']['status'] == 'complete'
    filtered = execute(frozen(item), {'properties': [{'path': 'Qto.Unknown', 'operator': 'exists'}], **COUNT})
    assert filtered['calculation']['status'] == 'partial' and filtered['calculation']['value'] == 0
    assert filtered['coverage']['files'][0]['warnings']
    assert execute(frozen(item), SUM)['calculation']['status'] == 'partial'
    item['manifest']['semanticIndex']['inventoryComplete'] = False
    assert execute(frozen(item), COUNT)['calculation']['status'] == 'partial'


def test_aggregate_property_is_in_citation_even_after_many_other_properties():
    properties = [property_row(i, path=f'Other.Value{i}') for i in range(20)] + [property_row(42)]
    result = execute(frozen(file([obj('door', properties=properties)])), SUM)
    assert 'Qto.Length: 42 m' in result['results'][0]['excerpt']


def test_sum_normalizes_units_over_every_match_before_limit():
    source = frozen(file([obj(str(i), properties=[property_row(1500, 'mm', scale=.001)]) for i in range(20)]),
                    file([obj('other', properties=[property_row(2)])], version='v2', generation='g2'))
    result = execute(source, SUM, limit=1)
    assert result['calculation']['value'] == 32
    assert result['calculation']['unit'] == 'm'
    assert result['calculation']['matchedCount'] == result['calculation']['includedCount'] == 21
    assert result['calculation']['status'] == 'complete'
    assert len(result['results']) == 1


def test_sum_reports_missing_unknown_and_ambiguous_values_as_partial():
    source = frozen(file([obj('valid', properties=[property_row(2)]), obj('missing'),
                          obj('unknown', properties=[property_row(9, None)]),
                          obj('ambiguous', properties=[property_row(1), property_row(2)])]))
    result = execute(source, SUM)['calculation']
    assert result['value'] == 2 and result['status'] == 'partial'
    assert result['includedCount'] == result['missingCount'] == result['incompatibleCount'] == result['ambiguousCount'] == 1
    assert result['matchedCount'] == 4


def test_sum_never_mixes_dimensions_or_accepts_boolean_and_nonfinite():
    mixed = execute(frozen(file([obj('length', properties=[property_row(2)]),
                                obj('area', properties=[property_row(3, 'm2')])])), SUM)['calculation']
    assert mixed['value'] is None and mixed['unit'] is None
    assert mixed['incompatibleCount'] == 2 and mixed['status'] == 'unsupported'
    invalid = [dict(property_row(1), siValue=value) for value in (True, float('nan'), float('inf'))]
    result = execute(frozen(file([obj(str(i), properties=[prop]) for i, prop in enumerate(invalid)])), SUM)['calculation']
    assert result['value'] is None and result['incompatibleCount'] == 3


def test_sum_overflow_is_a_safe_unsupported_result():
    source = frozen(file([obj('a', properties=[property_row(1e308)]), obj('b', properties=[property_row(1e308)])]))
    result = execute(source, SUM)['calculation']
    assert result['value'] is None and result['status'] == 'unsupported'
    assert result['incompatibleCount'] == 2


def test_legacy_and_selected_pdf_coverage_are_explicit_and_no_model_is_not_zero():
    legacy = file([])
    legacy['manifest'] = {'objects': [{'id': 'door', 'type': 'IfcDoor', 'properties': {'Qto': {'Length': 5}}}]}
    count = execute(frozen(legacy), COUNT)
    assert count['calculation']['value'] == 1 and count['calculation']['status'] == 'partial'
    assert count['coverage']['files'][0]['status'] == 'manifest-only'
    assert execute(frozen(legacy), SUM)['calculation']['value'] is None
    pdf = file([], version='pdf', generation='pdf-generation', kind='drawing')
    assert execute(frozen(file([obj('door')]), pdf), COUNT)['calculation']['status'] == 'partial'
    no_models = execute(frozen(pdf), COUNT)['calculation']
    assert no_models['status'] == 'no-models' and no_models['value'] is None
    empty = execute(frozen(), COUNT)['calculation']
    assert empty['status'] == 'empty-scope' and empty['value'] is None
    zero = execute(frozen(file([])), COUNT)['calculation']
    assert zero['status'] == 'complete' and zero['value'] == 0


def test_query_scope_is_copied_and_geometryless_citations_are_marked():
    source, query = frozen(file([obj('door')])), deepcopy(COUNT)
    result = execute(source, query)
    assert result['results'][0]['renderable'] is False
    assert 'point' not in result['results'][0]
    query['aggregate']['operation'] = 'sum'
    source['scope']['versionIds'].clear()
    assert result['scope']['structuredQuery']['aggregate']['operation'] == 'count'
    assert result['calculation']['scope']['versionIds'] == ['v1']


def test_semantic_search_indexes_properties_units_relations_and_rendered_ids():
    item = file([obj('door', properties=[property_row(2)], relations=[{
        'kind': 'material', 'targetName': 'Unique steel', 'targetId': 'material', 'targetType': 'IfcMaterial'}])])
    item['manifest']['objects'] = [{'id': 'door', 'bounds': [0, 0, 0, 2, 4, 6]}]
    result = semantic_model_results(item, {'unique'}, 6)
    assert result[0][1]['objectId'] == 'door'
    assert result[0][1]['renderable'] is True and result[0][1]['point'] == [1, 2, 3]
    assert 'Unique steel' in result[0][1]['excerpt']
    assert semantic_model_results(item, {'qto'}, 6)[0][1]['objectId'] == 'door'


@pytest.mark.parametrize('question,types', [('Hur många dörrar finns?', ['IfcDoor', 'IfcDoorStandardCase']),
    ('Räkna alla väggar.', ['IfcWall', 'IfcWallStandardCase', 'IfcWallElementedCase']), ('Antal objekt', []),
    ('Hur många IfcBeam finns det i valt underlag?', ['ifcbeam'])])
def test_infer_count_consumes_complete_supported_question(question, types):
    assert infer_query(question) == {'objectTypes': types, 'aggregate': {'operation': 'count'}}


@pytest.mark.parametrize('question', ['Hur många dörrar på plan 2?', 'Hur många dörrar är inte öppna?',
    'Hur många dörrar och fönster finns?', 'Räkna dörrar större än 2 m',
    'Vad är den totala rörlängden?', 'Summera längden för rören'])
def test_infer_unknown_qualifiers_require_clarification_instead_of_wrong_totals(question):
    query = infer_query(question)
    assert query and 'clarification' in query
    result = execute(frozen(file([obj('door')])), query)
    assert result['results'] == [] and result['calculation']['value'] is None
    assert result['calculation']['status'] == 'unsupported'


def test_infer_explicit_property_sum_and_regular_search():
    assert infer_query('Summera Qto_WallBaseQuantities.NetVolume för alla väggar') == {
        'objectTypes': ['IfcWall', 'IfcWallStandardCase', 'IfcWallElementedCase'],
        'aggregate': {'operation': 'sum', 'propertyPath': 'qto_wallbasequantities.netvolume'}}
    assert infer_query('Visa dörren med brandklass EI60') is None


def test_swedish_nouns_count_ifc_subtypes_but_explicit_ifc_type_stays_exact():
    source = frozen(file([obj('base'), obj('subtype', kind='IfcDoorStandardCase')]))
    assert execute(source, infer_query('Hur många dörrar finns?'))['calculation']['value'] == 2
    assert execute(source, infer_query('Hur många IfcDoor finns?'))['calculation']['value'] == 1
