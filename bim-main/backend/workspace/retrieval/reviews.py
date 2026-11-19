"""Immutable review membership; table and viewer consume the same evaluated set."""
from copy import deepcopy
import re

from fastapi import HTTPException

from workspace.core import entities
from workspace.core.db import Entity, Version, Document
from workspace.models.index import semantic_index
from workspace.retrieval.scope import chat_scope, freeze_scope
from workspace.retrieval.structured import _TYPES, execute, infer_query, resolve_level


def catalog(frozen):
    models, levels, kinds, paths = [], [], set(), set()
    for item in frozen['files']:
        if item['document'].kind != 'model':
            continue
        version, document = item['version'], item['document']
        ref = {'versionId': version.id, 'indexGenerationId': item['generationId']}
        models.append({**ref, 'documentId': document.id, 'title': document.title,
                       'revision': version.revision, 'filename': version.filename})
        levels.extend({**ref, 'levelId': level['id'], 'name': level.get('name') or level['id'],
                       'modelTitle': document.title} for level in item['manifest'].get('levels', []) or [])
        for obj in semantic_index(item['manifest'])['objects']:
            kinds.add(obj.get('type') or '')
            paths.update(prop['path'] for prop in obj.get('properties', []))
    return {'models': models, 'levels': levels, 'objectTypes': sorted(kinds - {''}), 'propertyPaths': sorted(paths)}


def infer_review(question, options):
    """Small complete grammar. Unsupported words require explicit filter editing."""
    simple = infer_query(question)
    if simple and simple.get('material'):
        return {}, 'Materialmängder visas i chatten eller via Sök. Granskningsfiltren saknar materialskikt.'
    if simple and not simple.get('clarification'):
        return {key: value for key, value in simple.items() if key != 'aggregate'}, None
    text = re.sub(r'\s+', ' ', question.strip().rstrip('?.!'))
    match = re.fullmatch(r'(?:visa|hitta|granska) (?:alla )?([\wåäö]+)'
                        r'(?: på (?:plan|våning) ([\wåäö-]+))?'
                        r'(?: som saknar ([\wåäö.]+))?', text, re.I)
    if not match:
        return {}, 'Frågan kunde inte översättas säkert. Välj och tillämpa filter nedan.'
    noun, floor, missing = match.groups()
    kinds = _TYPES.get(noun.casefold())
    if kinds is None and noun.casefold().startswith('ifc'):
        kinds = [kind for kind in options['objectTypes'] if kind.casefold() == noun.casefold()]
    if kinds is None or kinds == [] and noun.casefold() not in ('objekt', 'objekten'):
        return {}, 'Objekttypen är okänd. Välj IFC-typ nedan.'
    query = {'objectTypes': kinds}
    clarification = None
    if missing:
        path = 'Pset_DoorCommon.FireRating' if missing.casefold() == 'brandklass' and kinds == _TYPES['dörrar'] else missing
        query['properties'] = [{'path': path, 'operator': 'missing'}]
        if '.' not in path:
            clarification = 'Ange egenskapens fullständiga sökväg, exempelvis Pset_DoorCommon.FireRating.'
    if floor:
        query['levelName'] = floor  # bound to exact model levels by prepare
    return query, clarification


def prepare(session, building_id, body):
    generations = body.generations
    if generations is not None and (body.versionIds is None or set(generations) != set(body.versionIds)
                                    or any(not value for value in generations.values())):
        raise HTTPException(422, 'Frysta generationer måste täcka exakt de valda filrevisionerna.')
    selected = chat_scope(session, building_id, body.versionIds)
    selected_models = [id for id in selected if entities.required(session, Document,
        entities.required(session, Version, id).document_id).kind == 'model']
    frozen = freeze_scope(session, building_id, selected_models,
                          object_ref=body.objectRef.model_dump(exclude_none=True) if body.objectRef else None,
                          include_notes=False, generation_map=generations)
    frozen['scope']['versionIds'] = [item['version'].id for item in frozen['files']]
    options = catalog(frozen)
    query, clarification = (body.query.model_dump(exclude_none=True), None) if body.query is not None else infer_review(body.question, options)
    query.pop('aggregate', None)
    if 'levelName' in query:
        # Same storey binding as chat, so a reviewed answer shows the counted objects.
        resolved = resolve_level(frozen, query)
        query.pop('levelName')
        if resolved.get('clarification'):
            clarification = 'Våningen är okänd eller finns i flera modeller. Välj exakta modellvåningar nedan.'
        else:
            query = resolved
    if 'modelLevels' in query:
        available = {(row['versionId'], row['indexGenerationId'], row['levelId']) for row in options['levels']}
        if any((row['versionId'], row['indexGenerationId'], row['levelId']) not in available for row in query['modelLevels']):
            raise HTTPException(422, 'Våningsfiltret tillhör inte det frysta modellurvalet.')
    matches = []
    result = execute(frozen, query, limit=0, matches_out=matches) if not clarification else {'coverage': {'complete': False, 'files': []}}
    rows = []
    geometry = {item['version'].id: {obj['id'] for obj in item['manifest'].get('objects', [])}
                for item in frozen['files'] if item['document'].kind == 'model'}
    levels = {(level['versionId'], level['levelId']): level['name'] for level in options['levels']}
    coverage = {item['versionId']: item for item in result['coverage']['files']}
    for item, obj in matches:
        version = item['version']
        info = coverage[version.id]
        missing = any(prop['operator'] == 'missing' for prop in query.get('properties', []))
        uncertain = info['status'] != 'ifc-products' or not info['inventoryComplete'] or bool(info['warnings']) or info['propertyCoverage'] != 'supported-ifc-properties'
        rows.append({'versionId': version.id, 'indexGenerationId': item['generationId'], 'objectId': obj['id'],
                     'name': obj.get('name') or obj['id'], 'type': obj.get('type') or 'Okänd',
                     'level': levels.get((version.id, obj.get('levelId')), 'Okänd våning'),
                     'renderable': obj['id'] in geometry[version.id],
                     'assessment': 'Ej avgörbart: begränsat index' if uncertain else
                         'Saknas eller är tomt i indexet' if missing else 'Matchar filter'})
    row = Entity(kind='object-review', building_id=building_id, data={
        'question': body.question, 'title': None, 'query': query, 'clarification': clarification,
        'scope': frozen['scope'], 'options': options, 'coverage': result['coverage'], 'rows': rows,
        'count': len(rows)})
    session.add(row)
    session.flush()
    return row


def required_review(session, building_id, review_id):
    row = entities.entity(session, review_id, 'object-review')
    if row.building_id != building_id:
        raise HTTPException(404, 'Granskningen finns inte i byggnaden.')
    return row


def page(row, offset=0, limit=100):
    data = {key: value for key, value in entities.serialize(row).items() if key != 'rows'}
    return {**data, 'offset': offset, 'rows': row.data['rows'][offset:offset + limit]}


def details(session, row, index):
    if index >= len(row.data['rows']):
        raise HTTPException(404, 'Objektet finns inte i granskningen.')
    ref = row.data['rows'][index]
    from workspace.core.db import Version
    from workspace.models.generations import model_generation
    version = entities.required(session, Version, ref['versionId'])
    _, manifest = model_generation(session, version, ref['indexGenerationId'])
    obj = next((obj for obj in semantic_index(manifest)['objects'] if obj['id'] == ref['objectId']), None)
    if obj is None:
        raise HTTPException(404, 'Objektets frysta underlag saknas.')
    return {**ref, 'properties': deepcopy(obj.get('properties', [])), 'relations': deepcopy(obj.get('relations', []))}
