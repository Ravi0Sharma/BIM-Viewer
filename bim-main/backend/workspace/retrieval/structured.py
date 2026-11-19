"""Query generation-bound BIM records; aggregate before limiting citations."""
from copy import deepcopy
import math
import re

from fastapi import HTTPException

from workspace.models import bounds as model_bounds
from workspace.models.index import semantic_index
from workspace.retrieval import lexical

# One Swedish/English noun table feeds counts, lists, reviews and lexical type expansion.
# Generic IFC flow types are deliberately absent: they are not automatically pipes or ducts.
VOCABULARY = (
    (('IfcDoor', 'IfcDoorStandardCase'), 'dörr dörren dörrar dörrarna door doors'),
    (('IfcWindow', 'IfcWindowStandardCase'), 'fönster fönstret fönstren fönsterna window windows'),
    (('IfcSpace',), 'rum rummet rummen utrymme utrymmet utrymmen room rooms space spaces'),
    (('IfcWall', 'IfcWallStandardCase', 'IfcWallElementedCase'), 'vägg väggen väggar väggarna wall walls'),
    (('IfcPipeSegment', 'IfcPipeFitting'),
     'rör röret rören rörledning rörledningen rörledningar rörledningarna pipe pipes'),
    (('IfcDuctSegment', 'IfcDuctFitting'),
     'kanal kanalen kanaler kanalerna ventilationskanal ventilationskanaler duct ducts'),
    (('IfcSlab', 'IfcSlabStandardCase', 'IfcSlabElementedCase'), 'bjälklag bjälklaget bjälklagen slab slabs'),
    (('IfcColumn', 'IfcColumnStandardCase'), 'pelare pelaren pelarna column columns'),
    (('IfcBeam', 'IfcBeamStandardCase'), 'balk balken balkar balkarna beam beams'),
    (('IfcStair',), 'trappa trappan trappor trapporna stair stairs'),
    (('IfcRoof',), 'tak taket taken roof roofs'),
    (('IfcRailing',), 'räcke räcket räcken räckena railing railings'),
    (('IfcFurnishingElement', 'IfcFurniture'), 'möbel möbeln möbler möblerna furniture'),
    ((), 'objekt objektet objekten object objects'),
)
_TYPES = {word: list(kinds) for kinds, words in VOCABULARY for word in words.split()}
_COUNT = r'(?:hur många |räkna (?:alla )?|antal (?:av )?|how many |count (?:all )?|number of )'
_LIST = r'(?:(?:lista|visa|vilka|list|show|which) (?:alla |all )?)'
_LEVEL_WORD = r'(?:plan|våningsplan|våningen|våning|level|floor|storey)'
# Explicit filter units convert to the same canonical units as the IFC index.
_UNITS = {
    '1': ('1', 1), 'st': ('1', 1),
    'm': ('m', 1), 'cm': ('m', .01), 'mm': ('m', .001),
    'm2': ('m2', 1), 'cm2': ('m2', .0001), 'mm2': ('m2', .000001),
    'm3': ('m3', 1), 'cm3': ('m3', .000001), 'mm3': ('m3', .000000001),
    'l': ('m3', .001), 'kg': ('kg', 1), 'g': ('kg', .001),
    's': ('s', 1), 'min': ('s', 60), 'h': ('s', 3600),
    'Pa': ('Pa', 1), 'kPa': ('Pa', 1000), 'MPa': ('Pa', 1000000), 'mPa': ('Pa', .001),
}
_UNITS.update({symbol: (symbol, 1) for symbol in
               ('A', 'K', 'mol', 'cd', 'rad', 'sr', 'Hz', 'N', 'J', 'W', 'C', 'V', 'F',
                'ohm', 'S', 'Wb', 'T', 'H', 'lm', 'lx', 'Bq', 'Gy', 'Sv')})


def _unit(value):
    # SI prefixes and symbols are case-sensitive: MPa and mPa differ by 1e9.
    return _UNITS.get(value.replace('²', '2').replace('³', '3'))


def _number(value):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def _fold(value):
    return str(value).casefold()


def _properties(obj, path):
    return [prop for prop in obj.get('properties', []) if _fold(prop.get('path', '')) == _fold(path)]


def _property_matches(obj, condition):
    values = _properties(obj, condition['path'])
    operator = condition.get('operator', 'eq')
    if operator == 'exists':
        return bool(values)
    if operator == 'missing':
        return not values or len(values) == 1 and (values[0].get('value') is None
            or isinstance(values[0].get('value'), str) and not values[0]['value'].strip())
    # A repeated path cannot be treated as one unambiguous object property.
    if len(values) != 1:
        return False
    prop, expected = values[0], condition.get('value')
    actual = prop.get('value')
    if condition.get('unit'):
        unit = _unit(condition['unit'])
        if not unit or not _number(expected) or not _number(prop.get('siValue')) or prop.get('siUnit') != unit[0]:
            return False
        actual, expected = prop['siValue'], expected * unit[1]
    elif _number(expected):
        # Unitless query thresholds are SI. Unknown source units never become SI
        # merely because the property's raw value happens to be numeric.
        if not _number(prop.get('siValue')) or not prop.get('siUnit'):
            return False
        actual = prop['siValue']
    if operator in ('gt', 'gte', 'lt', 'lte'):
        if not _number(actual) or not _number(expected):
            return False
        return {'gt': actual > expected, 'gte': actual >= expected,
                'lt': actual < expected, 'lte': actual <= expected}[operator]
    if operator not in ('eq', 'ne'):
        return False
    # Python's True == 1 is not IFC typed equality.
    equal = (isinstance(actual, bool) == isinstance(expected, bool)
             and (_fold(actual) == _fold(expected) if isinstance(actual, str) and isinstance(expected, str)
                  else actual == expected))
    return equal if operator == 'eq' else not equal


def _matches(obj, query):
    if query.get('objectTypes') and _fold(obj.get('type')) not in {_fold(kind) for kind in query['objectTypes']}:
        return False
    if 'levelId' in query and obj.get('levelId') != query['levelId']:
        return False
    if not all(_property_matches(obj, condition) for condition in query.get('properties', [])):
        return False
    return all(any(all((relation.get(key) == value if key == 'targetId'
                        else _fold(relation.get(key, '')) == _fold(value)) for key, value in condition.items()
                       if value is not None) for relation in obj.get('relations', []))
               for condition in query.get('relations', []))


def level_names(item):
    return {level['id']: level.get('name') or level['id']
            for level in (item.get('manifest') or {}).get('levels', []) or []}


def _level_key(name):
    text = re.sub('^' + _LEVEL_WORD + r'\s*', '', str(name).casefold().strip()).strip()
    return str(int(text)) if text.isdigit() else text  # "Plan 02" is storey "2"


def resolve_level(frozen, query):
    """Bind a storey name to exact model levels. A name never merges storeys:
    several models may share it only while one of them holds the matching objects."""
    wanted = _level_key(query['levelName'])
    rest = {key: value for key, value in query.items() if key != 'levelName'}
    named, used, elsewhere = [], [], False
    for item in frozen['files']:
        if item['document'].kind != 'model':
            continue
        ids = {identity for identity, name in level_names(item).items() if _level_key(name) == wanted}
        objects = semantic_index(item.get('manifest') or {})['objects']
        if not ids:
            # E.g. doors on "Second Floor" while only another discipline has a "Level 2".
            elsewhere = elsewhere or any(_matches(obj, rest) for obj in objects)
            continue
        levels = [{'versionId': item['version'].id, 'indexGenerationId': item['generationId'], 'levelId': identity}
                  for identity in sorted(ids)]
        named.extend(levels)
        if any(obj.get('levelId') in ids and _matches(obj, rest) for obj in objects):
            used.append(levels)
    if not named:
        return {'clarification': 'Våningsplanet finns inte med det namnet i valda modeller.'}
    if len(used) > 1 or any(len(levels) > 1 for levels in used):
        return {'clarification': 'Våningsnamnet finns i flera modeller eller våningsplan med matchande objekt. '
                                 'Välj modell eller exakt våningsplan.'}
    if not used and elsewhere:
        return {'clarification': 'Modellen med de efterfrågade objekten har inget våningsplan med det namnet.'}
    # Every model holding such objects has the named storey without them: a real zero.
    return {**rest, 'modelLevels': used[0] if used else named}


def _by_level(matched):
    """Storey breakdown of a full-scope count, kept per model revision, lowest storey first."""
    rows, order = {}, {}
    for item, obj in matched:
        key = (item['version'].id, item['generationId'], obj.get('levelId'))
        if key not in rows:
            level = next((row for row in (item.get('manifest') or {}).get('levels', []) or []
                          if row['id'] == key[2]), None)
            elevation = (level or {}).get('elevation')
            order[key] = (item['document'].title, key[0], key[1] or '', level is None,
                          elevation if _number(elevation) else 0, str(key[2]))
            rows[key] = {'versionId': key[0], 'indexGenerationId': key[1], 'levelId': key[2],
                         'title': item['document'].title,
                         'level': (level.get('name') or level['id']) if level else key[2], 'count': 0}
        rows[key]['count'] += 1
    return [rows[key] for key in sorted(rows, key=order.get)]


def _source(item, obj, excerpt=None, geometry_by_id=None, query=None):
    version, document = item['version'], item['document']
    manifest = item.get('manifest') or {}
    levels = level_names(item)
    if geometry_by_id is None:
        geometry_by_id = {row['id']: row for row in manifest.get('objects', [])}
    geometry = geometry_by_id.get(obj['id'])
    lines = [f"Objekt: {obj.get('name') or obj['id']}", f"IFC-typ: {obj.get('type') or 'okänd'}",
             f"Objekt-ID: {obj['id']}", f"Våningsplan: {levels.get(obj.get('levelId'), obj.get('levelId') or 'okänt')}"]
    preferred = {_fold(row['path']) for row in (query or {}).get('properties', [])}
    aggregate = (query or {}).get('aggregate') or {}
    if aggregate.get('propertyPath'):
        preferred.add(_fold(aggregate['propertyPath']))
    properties = sorted(obj.get('properties', []), key=lambda row: _fold(row['path']) not in preferred)
    lines.extend(f"{prop['path']}: {prop.get('value')} {prop.get('unit') or ''}".rstrip()
                 for prop in properties[:12])
    lines.extend(f"Relation {rel.get('kind')}: {rel.get('targetName') or rel.get('targetId')} ({rel.get('targetType') or ''})"
                 for rel in obj.get('relations', [])[:8])
    source = {'kind': 'model', 'documentId': document.id, 'versionId': version.id,
              'indexGenerationId': item['generationId'], 'filename': version.filename,
              'title': document.title, 'revision': version.revision, 'objectId': obj['id'],
              'renderable': geometry is not None, 'excerpt': (excerpt or '\n'.join(lines))[:1800]}
    point = model_bounds.center(geometry.get('bounds')) if geometry else None
    if point is not None:
        source['point'] = point
    return source


def _summary(item, index):
    manifest, document = item.get('manifest') or {}, item['document']
    counts = {}
    for obj in index['objects']:
        kind = obj.get('type') or 'Okänd objekttyp'
        counts[kind] = counts.get(kind, 0) + 1
    lines = [f'Modellöversikt: {document.title}.']
    if manifest.get('demo') or manifest.get('isDemo'):
        lines.append('Syntetisk demomodell.')
    if manifest.get('provisional'):
        lines.append('Preliminär modell, inte verifierad relationshandling.')
    if 'levels' in manifest:
        lines.append(f"Antal registrerade IFC-våningsplan (våningar) i modellen: {len(manifest['levels'] or [])}. Detta är modellens metadata, inte ett verifierat totalantal för byggnaden.")
    else:
        lines.append('Uppgift om våningsplan saknas i modellmetadata.')
    lines.append(f"Antal indexerade modellobjekt: {len(index['objects'])}.")
    lines.append(f"Antal objekt med konverterad geometri: {len(manifest.get('objects', []))}.")
    if index['coverage'] == 'manifest-only':
        lines.append('Begränsat till äldre konverterad modellmetadata; full IFC-täckning saknas.')
    lines.extend(f'Objekttyp {kind}: {count}.' for kind, count in sorted(counts.items()))
    lines.extend(f"Våningsplan: {level.get('name') or level['id']}; höjd: {level.get('elevation', 'okänd')} m."
                 for level in manifest.get('levels', []) or [])
    version = item['version']
    source = {'kind': 'model', 'documentId': document.id, 'versionId': version.id,
              'indexGenerationId': item['generationId'], 'filename': version.filename,
              'title': document.title, 'revision': version.revision, 'excerpt': '\n'.join(lines)[:2400]}
    point = model_bounds.center(manifest.get('bounds'))
    if point is not None:
        source['point'] = point
    return source


def semantic_model_results(item, terms, limit, object_id=None):
    """Rank typed fields, property values and relation targets, never serialized JSON."""
    index = semantic_index(item.get('manifest') or {})
    results = []
    geometry_by_id = {row['id']: row for row in (item.get('manifest') or {}).get('objects', [])}
    levels = {row['id']: row.get('name') or row['id'] for row in (item.get('manifest') or {}).get('levels', []) or []}
    for obj in index['objects']:
        if object_id is not None and obj['id'] != object_id:
            continue
        fields = [obj.get('id'), obj.get('globalId'), obj.get('name'), obj.get('type'), levels.get(obj.get('levelId'))]
        score = lexical.lexical_score(' '.join(str(value) for value in fields if value is not None), terms)
        matching = []
        for prop in obj.get('properties', []):
            line = f"{prop['path']}: {prop.get('value')} {prop.get('unit') or ''}".rstrip()
            weight = lexical.lexical_score(line, terms)
            score += weight
            matching.append((weight, line))
        for relation in obj.get('relations', []):
            line = 'Relation: ' + ' '.join(str(value) for value in relation.values() if value is not None)
            weight = lexical.lexical_score(line, terms)
            score += weight
            matching.append((weight, line))
        score += 1 if object_id is not None else 0
        if score:
            source = _source(item, obj, geometry_by_id=geometry_by_id)
            heading = '\n'.join(source['excerpt'].splitlines()[:4])
            matching.sort(key=lambda pair: -pair[0])
            source['excerpt'] = (heading + '\n' + '\n'.join(line for weight, line in matching[:12]
                                                           if weight or object_id is not None))[:1800]
            results.append((score, source))
    results.sort(key=lambda pair: (-pair[0], pair[1]['objectId']))
    results = results[:limit]
    summary = _summary(item, index)
    summary_score = lexical.lexical_score(summary['excerpt'], terms)
    if summary_score and object_id is None:
        results.append((max(summary_score, results[0][0] + 1 if results else 0), summary))
    return results


def execute(frozen, query, limit=6, *, matches_out=None):
    """All matches are evaluated before the independent citation limit is applied."""
    if query.get('material'):
        from workspace.retrieval.materials import execute as execute_material
        return execute_material(frozen, query, limit)
    if query.get('graph'):
        from workspace.retrieval.graph import execute as execute_graph
        return execute_graph(frozen, query, limit, matches_out=matches_out)
    if 'levelName' in query:
        query = resolve_level(frozen, query)
    scope = deepcopy(frozen['scope'])
    scope['structuredQuery'] = deepcopy(query)
    for condition in query.get('properties', []):
        if condition.get('unit') and not _unit(condition['unit']):
            raise HTTPException(422, f"Unsupported filter unit: {condition['unit']}")
    if query.get('clarification'):
        return {'scope': scope, 'results': [], 'coverage': {'queryKind': 'structured', 'files': [], 'complete': False,
                                                         'truncated': False, 'resultLimit': limit, 'returnedCount': 0},
                'calculation': {'operation': 'unsupported', 'status': 'unsupported', 'value': None,
                                'matchedCount': 0, 'unit': None, 'reason': query['clarification']}}
    matched, seen, files = [], set(), []
    reference = scope.get('objectRef')
    for item in frozen['files']:
        version, document = item['version'], item['document']
        if document.kind != 'model':
            files.append({'versionId': version.id, 'kind': document.kind, 'status': 'not-applicable',
                          'limitation': 'Dokumenttext ingår inte i modellberäkningen.'})
            continue
        index = semantic_index(item.get('manifest') or {})
        selected_levels = query.get('modelLevels')
        indexed_count, match_count, unknown_count = 0, 0, 0
        for obj in index['objects']:
            identity = (version.id, item['generationId'], obj['id'])
            if identity in seen:
                continue
            seen.add(identity)
            if reference and (version.id != reference['versionId'] or obj['id'] != reference['objectId']
                              or (reference.get('indexGenerationId') or item['generationId']) != item['generationId']):
                continue
            indexed_count += 1
            for condition in query.get('properties', []):
                properties = _properties(obj, condition['path'])
                ambiguous = len(properties) > 1 and condition.get('operator', 'eq') != 'exists'
                numeric_unknown = (_number(condition.get('value')) and properties
                    and (not _number(properties[0].get('siValue')) or not properties[0].get('siUnit')
                         or (condition.get('unit') and properties[0].get('siUnit') != _unit(condition['unit'])[0])))
                if ambiguous or numeric_unknown:
                    unknown_count += 1
                    break
            level_match = selected_levels is None or any(
                level['versionId'] == version.id and level['indexGenerationId'] == item['generationId']
                and level['levelId'] == obj.get('levelId') for level in selected_levels)
            if level_match and _matches(obj, query):
                matched.append((item, obj))
                match_count += 1
        files.append({'versionId': version.id, 'indexGenerationId': item['generationId'], 'kind': 'model',
                      'status': index['coverage'], 'indexedCount': indexed_count, 'matchedCount': match_count,
                      'inventoryComplete': index.get('inventoryComplete', index['coverage'] == 'ifc-products'),
                      'propertyCoverage': index.get('propertyCoverage', 'unknown'),
                      'warnings': deepcopy(index.get('warnings', [])), 'filterUnknownCount': unknown_count})
    matched.sort(key=lambda pair: (pair[0]['version'].id, pair[0]['generationId'] or '', pair[1]['id']))
    if matches_out is not None:
        matches_out.extend(matched)
    models = [row for row in files if row['kind'] == 'model']
    # Extraction warnings concern properties/relations/levels, while the product
    # inventory remains usable for an unqualified type count.
    detailed = bool(query.get('properties') or query.get('relations') or 'levelId' in query or 'modelLevels' in query
                    or (query.get('aggregate') or {}).get('operation') == 'sum')
    complete = bool(models) and all(row['status'] == 'ifc-products' and row.get('inventoryComplete') for row in files)
    if detailed and any(row.get('warnings') or row.get('filterUnknownCount')
                        or row.get('propertyCoverage') != 'supported-ifc-properties' for row in models):
        complete = False
    coverage = {'queryKind': 'structured', 'files': files, 'matchedCount': len(matched),
                'returnedCount': min(max(limit, 0), len(matched)), 'complete': complete,
                'resultLimit': limit, 'truncated': len(matched) > max(limit, 0),
                'identity': 'version-generation-object',
                'limitation': 'Varje objekt räknas per vald filversion och indexgeneration; inget deduplicerat byggnadsantal.'}
    # Names let a deterministic answer list objects readably; identity stays in the citation.
    result = {'scope': scope, 'results': [dict(_source(item, obj, query=query), index=number + 1,
                                               objectName=obj.get('name') or obj['id'], objectType=obj.get('type'),
                                               levelName=level_names(item).get(obj.get('levelId')))
                                          for number, (item, obj) in enumerate(matched[:max(limit, 0)])],
              'coverage': coverage}
    aggregate = query.get('aggregate')
    if not aggregate:
        return result
    operation = aggregate['operation']
    calculation = {'operation': operation, 'matchedCount': len(matched), 'value': len(matched),
                   'unit': 'st', 'missingCount': 0, 'incompatibleCount': 0, 'ambiguousCount': 0,
                   'includedCount': len(matched), 'status': 'complete' if complete else 'partial',
                   'scope': deepcopy(scope), 'coverage': deepcopy(files)}
    if not models:
        calculation.update(value=None, unit=None, status='empty-scope' if not scope.get('versionIds') else 'no-models')
    elif operation == 'sum':
        path = aggregate['propertyPath']
        calculation['propertyPath'] = path
        values, units = [], set()
        for _, obj in matched:
            properties = _properties(obj, path)
            if not properties:
                calculation['missingCount'] += 1
            elif len(properties) != 1:
                calculation['ambiguousCount'] += 1
            elif not _number(properties[0].get('siValue')) or not properties[0].get('siUnit'):
                calculation['incompatibleCount'] += 1
            else:
                values.append(properties[0]['siValue'])
                units.add(properties[0]['siUnit'])
        if len(units) > 1:
            calculation['incompatibleCount'] += len(values)
            values = []
        try:
            total = math.fsum(values) if values else (0 if not matched else None)
        except OverflowError:
            total = math.inf
        if total is not None and not math.isfinite(total):
            total = None
            calculation['incompatibleCount'] += len(values)
            values = []
        calculation.update(value=total, unit=next(iter(units)) if len(units) == 1 else None,
                           includedCount=len(values))
        if any(calculation[key] for key in ('missingCount', 'incompatibleCount', 'ambiguousCount')):
            calculation['status'] = 'partial' if values else 'unsupported'
        if len(units) > 1:
            calculation['reason'] = 'Egenskapen har olika dimensioner/enheter. Ingen summa beräknades.'
    elif operation != 'count':
        raise ValueError('Unsupported aggregate operation')
    else:
        calculation['byLevel'] = _by_level(matched)
    result['calculation'] = calculation
    return result


def list_request(question):
    """A listing phrase earns more citations; it never changes the selection."""
    return bool(re.match(_LIST, question.casefold().strip()))


def infer_query(question, reference=None):
    """Only consume a complete, unqualified grammar; never drop remaining words."""
    from workspace.retrieval.graph import infer_query as infer_graph
    graph_query = infer_graph(question, reference)
    if graph_query:
        return graph_query
    text = re.sub(r'\s+', ' ', question.casefold().strip().rstrip('?.!')).strip()
    from workspace.retrieval.materials import infer as infer_material
    material = infer_material(text)
    if material:
        return material
    exists, selected = r'(?: finns(?: det)?| are there| are)?', r'(?: i valt underlag| i valda modeller)?'
    suffix = exists + selected
    # A list is the same full-scope selection as a count; only the citation limit differs.
    count = re.fullmatch('(?:' + _COUNT + '|' + _LIST + r')([\wåäö]+)' + exists
                         + r'(?: (?:på|i|on|at) ' + _LEVEL_WORD + r' ([\wåäö.-]+))?' + selected, text)
    if count:
        noun, level = count.groups()
        kinds = _TYPES.get(noun)
        if kinds is not None or re.fullmatch(r'ifc[a-z0-9_]+', noun):
            return {'objectTypes': kinds if kinds is not None else [noun], 'aggregate': {'operation': 'count'},
                    **({'levelName': level} if level else {})}
    total = re.fullmatch(r'(?:summera |vad är summan av )([\w]+(?:\.[\w]+)+) för (?:alla )?([\wåäö]+)' + suffix, text)
    if total:
        path, noun = total.groups()
        kinds = _TYPES.get(noun)
        if kinds is not None or re.fullmatch(r'ifc[a-z0-9_]+', noun):
            return {'objectTypes': kinds if kinds is not None else [noun],
                    'aggregate': {'operation': 'sum', 'propertyPath': path}}
    if re.search(r'\bhur många\b|\bräkna\b|\bantal(?:et)?\b|\bsummera\b|\bsumman\b|\btotal(?:a|t)?\b|\bsammanlagd(?:a)?\b', text):
        return {'clarification': 'Frågan saknar en entydig strukturerad beräkning.'}
    return None
