"""Evidence for issue overviews, limited to returned revisions and their anchors."""
from collections import Counter
from itertools import combinations
import math
import re

from workspace.issues.rechecks import baselines
from workspace.models.index import semantic_index
from workspace.retrieval.explore import _adjacency, _proof, _reachable
from workspace.retrieval.graph import MAX_GRAPH_RECORDS
from workspace.retrieval.notes import object_notes


def _references(record):
    return {(s.get('documentId'), s.get('versionId'), s.get('indexGenerationId'), s.get('objectId'))
            for s in record.get('sources', []) if s.get('kind') == 'model'}


def _observation(snapshot, finding):
    # An edited report must not silently acquire the original wording or measurements.
    refs = _references(finding)
    if (not refs or not all(all(ref) for ref in refs) or refs != _references(snapshot)
            or not finding.get('description') or snapshot.get('description') != finding['description']):
        return None
    if finding.get('method') == 'ifc-connected-port-origins':
        distance = finding.get('distanceMetres')
        if isinstance(distance, (int, float)) and math.isfinite(distance) and distance > 0:
            mm = format(distance * 1000, '.1f').removesuffix('.0').replace('.', ',')
            if mm == '0':
                mm = 'mindre än 0,1'
            return ('Avstånd mellan röranslutningar',
                    f'Vid modellkontrollen låg anslutningspunkterna {mm} mm från varandra. '
                    'Kontrollera placeringen. Avståndet visar inte att röret läcker.')
    if finding.get('method') == 'ifcopenshell-triangle-intersection':
        if finding.get('classification') == 'collision':
            return ('Ytor möts', 'Kontrollera om objekten ska ligga mot varandra.')
        classes = set(re.findall(r'\bIfc\w+', finding['description']))
        if 'IfcPipeSegment' in classes and classes.intersection({'IfcWall', 'IfcWallStandardCase'}):
            return ('Rör genom vägg', 'Vid modellkontrollen skar röret genom väggen. Kontrollera om en genomföring är planerad.')
        return ('Överlappande modellobjekt', 'Kontrollera om skärningen är en avsiktlig anslutning.')
    return None


def _related_issues(frozen, sources):
    """Report one shared object or direct connection per pair, never a causal inference."""
    pairs = {}
    work = {'traversedEdges': 0, 'workLimitReached': False}
    for item in frozen['files']:
        if item['document'].kind != 'model':
            continue
        links = object_notes(frozen, item)
        anchors = {key: [sources[n['entityId']]['index'] for n in notes if n['entityId'] in sources]
                   for key, notes in links.items()}
        anchors = {key: ids for key, ids in anchors.items() if ids}
        if len({i for ids in anchors.values() for i in ids}) < 2:
            continue
        index = semantic_index(item['manifest'])
        products = Counter(obj['id'] for obj in index['objects'] if obj['id'] in anchors)
        anchors = {key: ids for key, ids in anchors.items() if products[key] == 1}
        model = {'versionId': item['version'].id, 'indexGenerationId': item['generationId']}
        # Same-object evidence is valid even for models without an IFC graph.
        for key, ids in anchors.items():
            for pair in combinations(sorted(ids), 2):
                pairs[pair] = {**model, 'issues': list(pair), 'startNodeId': key, 'endNodeId': key, 'edges': []}
        graph = index.get('graph') or {}
        if len(anchors) < 2 or graph.get('schemaVersion') != 1 or not graph.get('edges'):
            continue
        rows = graph.get('nodes', [])
        if len(rows) + len(graph['edges']) > MAX_GRAPH_RECORDS:
            continue
        nodes = {node['id']: node for node in rows}
        if len(nodes) != len(rows):
            continue
        counts = Counter(node.get('objectId') for node in rows)
        starts = {n['id']: anchors[key] for n in rows if (key := n.get('objectId')) in anchors
                  and counts[key] == 1}
        adjacency = _adjacency(graph, nodes, 'connections', set())
        for start, ids in starts.items():
            parents = _reachable(adjacency, start, 3, work)
            for end in parents:
                if end == start or end not in starts:
                    continue
                path = _proof(parents, end)
                # One direct connection or an element → port → port → element chain.
                if not (len(path) == 1 and path[0][0]['kind'] == 'connectedTo' or
                        len(path) == 3 and path[1][0]['kind'] == 'connectedTo'
                        and path[0][0]['kind'] in ('portOf', 'nestedIn') and path[0][1] == 'in'
                        and path[2][0]['kind'] in ('portOf', 'nestedIn') and path[2][1] == 'out'):
                    continue
                for a in ids:
                    for b in starts[end]:
                        if a == b:
                            continue
                        pair = tuple(sorted((a, b)))
                        if pair not in pairs or len(path) < len(pairs[pair]['edges']):
                            pairs[pair] = {**model, 'issues': list(pair),
                                           'startNodeId': start, 'endNodeId': end,
                                           'edges': [dict(edge, direction=d) for edge, d in path]}
            if work['workLimitReached']:
                break
        if work['workLimitReached']:
            break
    ordered = sorted(pairs.values(), key=lambda row: (len(row['edges']), row['issues']))
    return ordered[:5], work['workLimitReached'] or len(ordered) > 5


def add_issue_details(session, frozen, result):
    sources = {row['entityId']: row for row in result['results']}
    if not sources:
        return
    snapshots = {note['entityId']: note['snapshot'] for note in frozen['notes'] if note['entityId'] in sources}
    if any(_references(snapshot) for snapshot in snapshots.values()):
        for original in baselines(session, frozen['scope']['buildingId']):
            key = original['issueId']
            if key not in sources:
                continue
            observation = _observation(snapshots[key], original['finding'])
            if observation:
                sources[key].update(summaryTitle=observation[0], observation=observation[1],
                                    analysisJobId=original['baselineJobId'])
    for key, source in sources.items():
        description = ' '.join((snapshots[key].get('description') or '').split())
        if not source.get('observation') and description and description.casefold() != source['title'].strip().casefold():
            source['reportedDetail'] = description[:300] + ('…' if len(description) > 300 else '')
    if len(sources) > 1:
        paths, limited = _related_issues(frozen, sources)
        result['coverage'].update(issuePaths=paths, issuePathsLimited=limited)
