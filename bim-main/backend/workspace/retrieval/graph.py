"""Bounded, source-backed paths within one frozen IFC generation."""
from collections import defaultdict
from copy import deepcopy
import re

from fastapi import HTTPException

from workspace.models.index import semantic_index

MAX_GRAPH_RECORDS = 500_000
MAX_TRAVERSAL_EDGES = 100_000


def infer_query(question, reference):
    """Recognize complete wall/filling questions; never discard qualifiers."""
    text = re.sub(r'\s+', ' ', question.casefold().strip().rstrip('?.!')).strip()
    match = re.fullmatch(
        r'(?:hur många (fönster|dörrar) (?:har|finns (?:i|på)) (?:den |den här |den valda |valda )?väggen'
        r'|(?:räkna|antal) (fönster|dörrar) (?:i|på) (?:den |den här |den valda |valda )?väggen)', text)
    if not match or not reference:
        return None
    noun = match.group(1) or match.group(2)
    return {'objectTypes': ['IfcWindow', 'IfcWindowStandardCase'] if noun == 'fönster'
            else ['IfcDoor', 'IfcDoorStandardCase'], 'aggregate': {'operation': 'count'},
            'startObjectTypes': ['IfcWall', 'IfcWallStandardCase', 'IfcWallElementedCase'],
            'graph': {'startRef': deepcopy(reference), 'steps': [
                {'kind': 'voids', 'direction': 'out'}, {'kind': 'fills', 'direction': 'out'}]}}


def execute(frozen, query, limit=6, *, matches_out=None):
    from workspace.retrieval.structured import _source

    scope = deepcopy(frozen['scope'])
    scope['structuredQuery'] = deepcopy(query)
    plan = query['graph']
    seed = deepcopy(plan['startRef'])
    if not seed.get('indexGenerationId'):
        seed['indexGenerationId'] = next((row['indexGenerationId'] for row in scope['generations']
                                          if row['versionId'] == seed['versionId']), None)
    scope['structuredQuery']['graph']['startRef'] = deepcopy(seed)
    selected = scope.get('objectRef')
    if selected and any(selected.get(key) is not None and selected[key] != seed.get(key)
                        for key in ('versionId', 'indexGenerationId', 'objectId')):
        raise HTTPException(422, 'Graph start conflicts with selected object')
    items = [item for item in frozen['files'] if item['document'].kind == 'model'
             and item['version'].id == seed['versionId']
             and item['generationId'] == seed['indexGenerationId']]
    if not items:
        raise HTTPException(422, 'Graph start must belong to the frozen version and generation scope')
    item = items[0]
    index = semantic_index(item.get('manifest') or {})
    graph = index.get('graph') or {}
    complete, reason, paths, nodes = False, '', {}, {}
    family_coverage = graph.get('coverage', {})
    work, capped = 0, False
    if graph.get('schemaVersion') != 1:
        reason = 'Relationsgraf saknas för denna generation. Indexera IFC-originalet till en ny generation.'
    elif len(graph.get('nodes', [])) + len(graph.get('edges', [])) > MAX_GRAPH_RECORDS:
        reason, capped = 'Grafen överskrider frågans arbetsgräns.', True
    else:
        node_rows = graph.get('nodes', [])
        nodes = {node['id']: node for node in node_rows}
        starts = [node for node in node_rows if node.get('objectId') == seed['objectId']
                  or node.get('globalId') == seed['objectId'] or node['id'] == seed['objectId']]
        if not starts:
            raise HTTPException(404, 'Graph start object not found in model generation')
        if len(starts) != 1:
            raise HTTPException(422, 'Graph start object identity is ambiguous')
        if query.get('startObjectTypes') and starts[0]['type'] not in query['startObjectTypes']:
            raise HTTPException(422, 'Välj en vägg för att räkna väggens fönster eller dörrar.')
        complete = (graph.get('inventoryComplete') is True and len(nodes) == len(node_rows)
                    and all(family_coverage.get(step['kind'], {}).get('status') == 'complete'
                            for step in plan['steps']))
        adjacency = defaultdict(list)
        needed = {step['kind'] for step in plan['steps']}
        for edge in graph.get('edges', []):
            if edge['kind'] not in needed:
                continue
            if (edge.get('sourceId') not in nodes or edge.get('targetId') not in nodes
                    or edge.get('origin') != 'ifc' or not edge.get('sourceRelation')):
                complete = False
                continue
            adjacency[(edge['sourceId'], edge['kind'], 'out')].append((edge['targetId'], edge))
            adjacency[(edge['targetId'], edge['kind'], 'in')].append((edge['sourceId'], edge))
        paths = {starts[0]['id']: []}
        for step in plan['steps']:
            following = {}
            for identity, path in paths.items():
                for target, edge in adjacency[(identity, step['kind'], step.get('direction', 'out'))]:
                    work += 1
                    if work > MAX_TRAVERSAL_EDGES:
                        capped = True
                        break
                    if target not in following:
                        following[target] = path + [{**deepcopy(edge), 'direction': step.get('direction', 'out')}]
                if capped:
                    break
            paths = following
            if capped:
                paths = {}  # Intermediate nodes are not valid endpoints.
                break
        if capped:
            complete, reason = False, 'Grafvandringen nådde arbetsgränsen; totalantal är okänt.'
        elif not complete:
            reason = 'Grafens identiteter eller efterfrågade relationsfamiljer är ofullständiga; totalantal är okänt.'
    types = {kind.casefold() for kind in query.get('objectTypes', [])}
    endpoints = sorted(identity for identity in paths if not types or nodes[identity]['type'].casefold() in types)
    products = {obj['id']: obj for obj in index['objects']}
    sources, evidence = [], []
    for identity in endpoints[:max(0, limit)]:
        node = nodes[identity]
        product = products.get(node.get('objectId'))
        source = _source(item, product or {**node, 'properties': [], 'relations': []})
        if product is None:
            source.pop('objectId', None)
            source['renderable'] = False
        proof = {'versionId': item['version'].id, 'indexGenerationId': item['generationId'],
                 'startNodeId': paths[identity][0]['sourceId'] if paths[identity][0]['direction'] == 'out'
                 else paths[identity][0]['targetId'], 'endNodeId': identity, 'edges': paths[identity]}
        source.update(index=len(sources) + 1, graphNodeId=identity, graphPath=proof)
        chain = ' → '.join(f"{edge['kind']} (#{edge['sourceRelation']['ifcId']})" for edge in paths[identity])
        source['excerpt'] = (f"IFC-relationsväg från {seed['objectId']}: {chain}.\n" + source['excerpt'])[:2400]
        sources.append(source)
        evidence.append(proof)
    if matches_out is not None:
        matches_out.extend((item, products[nodes[identity]['objectId']]) for identity in endpoints
                           if nodes[identity].get('objectId') in products)
    file_coverage = {'versionId': item['version'].id, 'indexGenerationId': item['generationId'],
                     'kind': 'model', 'status': 'graph' if graph else 'graph-unavailable',
                     'families': {kind: deepcopy(family_coverage.get(kind)) for kind in
                                  dict.fromkeys(step['kind'] for step in plan['steps'])}}
    coverage = {'queryKind': 'graph', 'files': [file_coverage], 'complete': complete,
                'matchedCount': len(endpoints), 'returnedCount': len(sources), 'resultLimit': limit,
                'truncated': len(endpoints) > len(sources), 'workLimitReached': capped,
                'traversedEdges': work, 'identity': 'version-generation-node', 'paths': evidence,
                'limitation': reason or 'Explicit exporterade IFC-relationer; ingen garanti om fysisk fullständighet eller försörjning.'}
    result = {'scope': scope, 'results': sources, 'coverage': coverage}
    if query.get('aggregate'):
        result['calculation'] = {'operation': 'count', 'value': len(endpoints) if complete else None,
                                 'matchedCount': len(endpoints), 'includedCount': len(endpoints), 'unit': 'st',
                                 'status': 'complete' if complete else 'partial', 'reason': coverage['limitation'],
                                 'scope': deepcopy(scope), 'coverage': [file_coverage]}
    return result
