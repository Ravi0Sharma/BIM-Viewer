"""Source-backed paths and network inventories in a frozen building selection."""
from collections import Counter, defaultdict, deque
from copy import deepcopy
import re

from fastapi import HTTPException

from workspace.core.paths import simple_paths
from workspace.models.graph import RELATION_KINDS
from workspace.models.index import semantic_index
from workspace.retrieval.answers import plain
from workspace.retrieval.graph import MAX_GRAPH_RECORDS, MAX_TRAVERSAL_EDGES, MISSING_CONNECTIONS
from workspace.retrieval.impact import flow_label, related_sources
from workspace.retrieval.notes import graph_note, object_notes
from workspace.retrieval.structured import _source

_NETWORK_MODES = {'networkNotes', 'connections', 'impact'}
_NETWORK = {'connectedTo', 'portOf', 'nestedIn'}
_LABELS = {'impact': 'Möjlig påverkan', 'paths': 'Relationsvägar', 'notes': 'Kopplade anteckningar',
           'networkNotes': 'Anteckningar längs nätet', 'connections': 'Anslutna objekt',
           'shared': 'Problem som gäller samma objekt'}
_EMPTY = {'impact': 'Jag hittade inga anslutna objekt eller kopplade källor.',
          'paths': 'Jag hittade ingen koppling mellan objekten.',
          'notes': 'Jag hittade inga anteckningar på objektet eller på kopplade objekt.',
          'networkNotes': 'Jag hittade inga anteckningar längs de anslutningar jag kunde följa.',
          'connections': 'Jag hittade inga anslutna objekt i modellen.',
          'shared': 'Inga problem i urvalet är kopplade till samma objekt.'}


def infer_exploration(question):
    text = ' '.join(question.split()).rstrip('?.!').strip()
    match = re.fullmatch(
        r'(?:(?:visa|lista|hitta) )?(?:(?:alla|vilka) )?vägar (?:finns |kopplar )?'
        r'(?:(?:mellan |från )?(?:objekt )?([\w$:-]{1,300}) (?:och |till )(?:objekt )?|till (?:objekt )?)'
        r'([\w$:-]{1,300})', text, re.I)
    if match:
        return {'mode': 'paths', 'startId': match[1], 'targetId': match[2]}
    note = re.fullmatch(r'(?:visa )?(?:alla )?vägar till (?:anteckning|ärende) ([\w-]{1,100})', text, re.I)
    if note:
        return {'mode': 'paths', 'targetId': 'note:' + note[1]}
    if re.fullmatch(r'vilka problem (?:har gemensamma beroenden|delar (?:samma )?objekt)', text, re.I):
        return {'mode': 'shared'}
    if re.fullmatch(r'vad (?:kan )?påverkas om (?:röret|objektet|(?:detta|det här) (?:rör|objekt)) går sönder'
                    r'(?:[?.!] *vilka problem och ritningar hör dit)?|vilka problem och ritningar hör (?:dit|till (?:röret|objektet))', text, re.I):
        return {'mode': 'impact'}
    if re.fullmatch(r'visa (?:alla )?(?:anslutna objekt|anslutningar)|vad är anslutet till '
                    r'(?:detta|det här) (?:rör|objekt)', text, re.I):
        return {'mode': 'connections'}
    match = re.fullmatch(r'(?:(?:vilka|visa|lista|hitta) )?(?:alla )?(?:anteckningar|notes)'
                         r'(?: finns)? (?:längs|i|på|för) (?:hela )?'
                         r'(rörsystemet|nätet|rörnätet|anslutna objekt|kopplade objekt|relaterade objekt|grafen)', text, re.I)
    if match:
        return {'mode': 'notes' if match[1].casefold() in ('kopplade objekt', 'relaterade objekt', 'grafen')
                else 'networkNotes'}
    return {}


def _resolve(nodes, identity, *, allow_name=False):
    matches = [node for node in nodes if identity in (node['id'], node.get('objectId'), node.get('globalId'))]
    if not matches and allow_name:
        matches = [node for node in nodes if (node.get('name') or '').casefold() == identity.casefold()]
    if len(matches) != 1:
        raise HTTPException(422, 'Objektet saknas eller är tvetydigt. Ange ett unikt objekt-ID i samma modell.')
    return matches[0]['id']


def _adjacency(graph, nodes, mode, warnings):
    adjacency = defaultdict(list)
    kinds = _NETWORK if mode in _NETWORK_MODES else RELATION_KINDS
    if not graph.get('inventoryComplete') or any(
            graph.get('coverage', {}).get(kind, {}).get('status') != 'complete' for kind in kinds):
        warnings.add('En del av modellens kopplingar kunde inte kontrolleras.')
    for edge in graph['edges']:
        if edge.get('kind') not in kinds:
            continue
        a, b = edge.get('sourceId'), edge.get('targetId')
        if a not in nodes or b not in nodes or edge.get('origin') != 'ifc' or not (
                isinstance(edge.get('sourceRelation'), dict) and edge['sourceRelation'].get('ifcId')):
            warnings.add('En del av modellens kopplingar kunde inte kontrolleras.')
            continue
        if kinds == _NETWORK and edge['kind'] in ('nestedIn', 'portOf') and nodes[a]['type'] != 'IfcDistributionPort':
            if edge['kind'] == 'portOf':
                warnings.add('En portkoppling kunde inte bekräftas.')
            continue
        adjacency[a].append((b, (edge, 'out')))
        adjacency[b].append((a, (edge, 'in')))
    return adjacency


def _reachable(adjacency, start, depth, coverage):
    """One predecessor per discovered node, in breadth-first order."""
    queue, parents = deque([(start, 0)]), {start: None}
    while queue:
        identity, distance = queue.popleft()
        for other, edge in adjacency.get(identity, ()):
            if coverage['traversedEdges'] >= MAX_TRAVERSAL_EDGES:
                coverage['workLimitReached'] = True
                return parents
            coverage['traversedEdges'] += 1
            if other in parents:
                continue
            if depth is not None and distance >= depth:
                coverage['graphDepthReached'] = True
                continue
            parents[other] = (identity, edge)
            queue.append((other, distance + 1))
    return parents


def _proof(parents, identity):
    path = []
    while parents[identity]:
        identity, edge = parents[identity]
        path.append(edge)
    return path[::-1]


def _line(nodes, start, path):
    parts = [nodes[start].get('name') or start]
    for edge in path:
        other = edge['targetId'] if edge['direction'] == 'out' else edge['sourceId']
        parts.append(nodes[other].get('name') or other)
    return ' → '.join(parts)


def _shared_issues(frozen, models, focus, limit, coverage, results, lines, warnings):
    """Compare saved issue anchors directly. No IFC traversal is required."""
    compared, unverified = set(), set()
    for item in models:
        coverage['files'].append({'versionId': item['version'].id, 'indexGenerationId': item['generationId'],
                                  'kind': 'model', 'status': 'object-links'})
        links = object_notes(frozen, item, focus=focus, unverified=unverified)
        if not links:
            continue
        objects = {}
        for obj in semantic_index(item['manifest'])['objects']:
            if obj['id'] in links:
                objects[obj['id']] = None if obj['id'] in objects else obj
        for key, notes in sorted(links.items()):
            issues = [note for note in notes if note['entityKind'] == 'issue']
            obj = objects.get(key)
            if not obj:
                unverified.update(note['entityId'] for note in issues)
                continue
            compared.update(note['entityId'] for note in issues)
            if len(issues) < 2:
                continue
            coverage['matchedCount'] += len(issues)
            if len(results) >= limit:
                coverage['truncated'] = True
                continue
            label = plain(obj.get('name') or key)
            if len(models) > 1:
                label += ' · ' + plain(item['document'].title)
            lines.append(f"**{label}**")
            for note in sorted(issues, key=lambda row: row['entityId']):
                if len(results) >= limit:
                    coverage['truncated'] = True
                    break
                source = graph_note(frozen, item, note, key, obj, [])
                source['index'] = len(results) + 1
                results.append(source)
                status = ' · ' + plain(source['statusLabel']) if source['statusLabel'] else ''
                lines.append(f"- {plain(source['title'])}{status} [{source['index']}]")
    coverage.update(comparedIssueCount=len(compared), unverifiedIssueCount=len(unverified))
    if unverified:
        if not compared:
            count = len(unverified)
            if count == 1:
                warnings.add('Jag hittade ett problem, men kan inte bekräfta vilket objekt det gäller i den valda modellen.')
            else:
                warnings.add(f'Jag hittade {count} problem, men kan inte avgöra om de gäller samma objekt i den valda modellversionen.')
        elif results:
            warnings.add('Jag kunde inte bekräfta alla objektkopplingar. Fler problem kan höra ihop.')
        else:
            warnings.add('Jag kunde inte jämföra alla problem. Ingen gemensam koppling kunde bekräftas.')


def explore(frozen, plan, limit):
    mode, depth = plan['mode'], plan.get('maxDepth')
    if depth is None and mode not in _NETWORK_MODES:
        depth = 12
    note_target = (plan.get('targetId') or '').startswith('note:')
    needs_notes = mode in ('notes', 'networkNotes', 'shared') or note_target
    scope = deepcopy(frozen['scope'])
    ref = plan.get('startRef') or scope.get('focusRef') or scope.get('objectRef')
    start_id = plan.get('startId') or (ref or {}).get('objectId')
    scope['structuredQuery'] = {'graph': {**plan, 'maxDepth': depth}}
    coverage = {'queryKind': 'graph', 'graphMode': mode, 'files': [], 'maxDepth': depth,
                'traversedEdges': 0, 'workLimitReached': False, 'graphDepthReached': False,
                'resultLimit': limit, 'truncated': False, 'complete': True, 'matchedCount': 0}
    results, lines, warnings = [], [], set()
    coverage['noteCount'] = len(scope.get('entityRevisions', []))

    def cite(source, label, prefix=''):
        source.update(index=len(results) + 1, buildingId=scope['buildingId'])
        source['excerpt'] = label + '\n' + source['excerpt'] if label != source['excerpt'] else label
        results.append(source)
        lines.append(f"- {prefix}{plain(label)} [{source['index']}]")

    def finish(warning=None):
        if warning:
            warnings.add(warning)
        if coverage['workLimitReached'] or coverage['graphDepthReached']:
            warnings.add('Jag kunde bara följa en del av kopplingarna. Det kan finnas fler träffar.')
        if coverage['truncated']:
            warnings.add('Visar bara den första träffen. Det finns fler.' if limit == 1 else f'Visar de första {limit} träffarna. Det finns fler.')
        if scope.get('objectRef') and (needs_notes or mode == 'impact') and mode != 'shared':
            warnings.add('Sökningen omfattar bara anteckningar på det valda objektet.')
        detail = ' '.join(sorted(warnings))
        coverage.update(complete=not detail, returnedCount=len(results), limitation=detail)
        if results:
            lines.insert(0, '**' + _LABELS[mode] + '**')
            if mode in _NETWORK_MODES:
                count = coverage['matchedCount']
                prefix = 'Minst ' if coverage['workLimitReached'] or coverage['graphDepthReached'] else ''
                noun = ('anteckning' if count == 1 else 'anteckningar') if mode == 'networkNotes' else (
                    'anslutet objekt' if count == 1 else 'anslutna objekt')
                lines.insert(1, f'{prefix}{count} {noun}.')
        elif not detail:
            if mode == 'shared' and coverage['comparedIssueCount'] < 2:
                lines.append('Jag hittade bara ett problem kopplat till ett objekt i urvalet.' if coverage['comparedIssueCount']
                             else 'Jag hittade inga problem kopplade till objekt i urvalet.')
            elif note_target:
                lines.append('Jag hittade ingen koppling mellan objektet och anteckningen.')
            else:
                lines.append(_EMPTY[mode])
        if detail:
            lines.append(detail)
        return {'scope': scope, 'results': results, 'coverage': coverage, 'toolAnswer': '\n\n'.join(lines)}

    if needs_notes and not scope.get('includeNotes'):
        return finish('Anteckningar ingår inte i den här sökningen.')
    if mode != 'shared' and not start_id:
        return finish('Markera ett objekt i modellen för att följa dess kopplingar.')
    models = [item for item in frozen['files'] if item['document'].kind == 'model'
              and (not ref or item['version'].id == ref['versionId'] and
                   item['generationId'] == (ref.get('indexGenerationId') or item['generationId']))]
    if not models and plan.get('startRef'):
        raise HTTPException(422, 'Välj ett objekt i den aktuella modellversionen.')
    if mode == 'shared':
        if not models:
            return finish('Välj en modell för att jämföra vilka objekt problemen gäller.')
        _shared_issues(frozen, models, start_id, limit, coverage, results, lines, warnings)
        return finish()
    if len(models) != 1:
        return finish('Välj en modell och ett startobjekt.')
    for item in models:
        index = semantic_index(item['manifest'])
        graph = index.get('graph') or {}
        version, generation = item['version'].id, item['generationId']
        coverage['files'].append({'versionId': version, 'indexGenerationId': generation, 'kind': 'model',
                                  'status': 'graph' if graph.get('schemaVersion') == 1 else 'graph-unavailable'})
        if graph.get('schemaVersion') != 1 or not all(isinstance(graph.get(key), list) for key in ('nodes', 'edges')):
            warnings.add(MISSING_CONNECTIONS)
            continue
        rows, edges = graph['nodes'], graph['edges']
        if len(rows) + len(edges) > MAX_GRAPH_RECORDS:
            return finish('Jag kunde inte kontrollera alla kopplingar i den här modellen.')
        nodes = {node['id']: node for node in rows}
        if len(nodes) != len(rows):
            warnings.add('Det går inte att skilja vissa objekt åt i den här modellen.')
            continue
        counts = Counter(node.get('objectId') for node in rows)
        product_counts = Counter(obj['id'] for obj in index['objects'])
        products = {obj['id']: obj for obj in index['objects']
                    if counts[obj['id']] == product_counts[obj['id']] == 1}
        unverified = set()
        links = object_notes(frozen, item, unverified=unverified) if needs_notes or mode == 'impact' else {}
        if unverified:
            coverage['unverifiedNoteCount'] = len(unverified)
            warnings.add('Äldre eller okända objektkopplingar kunde inte bekräftas i vald modellgeneration.')
        if any(key not in products for key in links):
            warnings.add('Vissa anteckningar kunde inte kopplas till ett unikt objekt.')
        start = _resolve(rows, start_id, allow_name=bool(plan.get('startId'))) if start_id else None
        if scope.get('objectRef') and start != _resolve(rows, scope['objectRef']['objectId']):
            raise HTTPException(422, 'Startobjektet strider mot objektfiltret.')
        adjacency = _adjacency(graph, nodes, mode, warnings)
        target = None
        if note_target:
            # Keep annotation keys disjoint from IFC IDs, including malformed GUIDs.
            target = ('note', plan['targetId'])
            found = False
            for row in rows:
                if row.get('objectId') not in products:
                    continue
                for note in links.get(row['objectId'], []):
                    note_id = 'note:' + note['entityId']
                    if plan['targetId'] in (note_id, f"{note_id}:{note['entityRevision']}"):
                        found = True
                        adjacency[row['id']].append((target, (row['id'], note)))
            if not found:
                return finish('Ingen objektkoppling för anteckningen hittades i urvalet.')
        elif mode == 'paths':
            target = _resolve(rows, plan['targetId'], allow_name=True)
        if target and start == target:
            return finish('Välj två olika objekt.')
        if target:
            walk = ((target, path) for path in simple_paths(adjacency, start, target, depth + int(note_target),
                                                           MAX_TRAVERSAL_EDGES, coverage))
        else:
            parents = _reachable(adjacency, start, depth, coverage)
            walk = ((identity, None) for identity in parents)
        geometry = {row['id']: row for row in item['manifest'].get('objects', [])}
        if mode == 'impact':
            if not scope.get('includeNotes'):
                warnings.add('Anteckningar ingår inte i den här sökningen.')
            issues = {}
            for identity in parents:
                key = nodes[identity].get('objectId')
                if key in products:
                    for note in links.get(key, []):
                        if note['entityKind'] == 'issue':
                            issues.setdefault(note['entityId'], (identity, note))
            coverage['issueCount'] = len(issues)
            # Even a remote issue must be visible before nearby components fill the list.
            cited = []
            # Leave space for a component when context sources are numerous.
            context_limit = limit
            if limit > 1 and any(key != start and nodes[key]['type'] != 'IfcDistributionPort'
                                 and nodes[key].get('objectId') in products for key in parents):
                context_limit -= 1
            for identity, note in issues.values():
                if len(results) >= context_limit:
                    coverage['truncated'] = True
                    break
                steps = [dict(edge, direction=d) for edge, d in _proof(parents, identity)]
                source = graph_note(frozen, item, note, start, nodes[identity], steps)
                cite(source, source['title'] + ' vid ' + (nodes[identity].get('name') or identity), 'Problem · ')
                cited.append((note, source))
            product = products.get(nodes[start].get('objectId'))
            for source, label, via in related_sources(frozen, item, start, product, cited, warnings):
                if len(results) >= context_limit:
                    coverage['truncated'] = True
                    break
                cite(source, label, f'Via ärende [{via}] · ' if via else 'På valt våningsplan · ')
                if not any(row['versionId'] == source['versionId'] for row in coverage['files']):
                    coverage['files'].append({'versionId': source['versionId'], 'indexGenerationId': source['indexGenerationId'],
                                              'kind': source.get('kind', 'document'), 'status': 'reference'})
            if results:
                lines.append('Ärenden och plansidor visar sammanhang. De bevisar ingen fysisk anslutning.')
            elif len(parents) > 1 and not warnings and not coverage['workLimitReached'] and not coverage['graphDepthReached']:
                lines.append('Jag hittade inga kopplade problem eller ritningar i urvalet.')
        seen_notes = set()
        for identity, path in walk:
            if note_target:
                identity, record = path.pop()
            node = nodes[identity]
            obj = products.get(node.get('objectId'))
            if mode in ('connections', 'impact'):
                if identity == start or node['type'] == 'IfcDistributionPort':
                    continue
                if not obj:
                    warnings.add('Vissa anslutna objekt saknar ett unikt objekt-ID.')
                    continue
            if note_target:
                records = [record]
            elif needs_notes:
                records = links.get(obj['id'], []) if obj else []
            else:
                records = [None]
            for note in records:
                if note and not note_target:
                    if note['entityId'] in seen_notes:
                        continue
                    seen_notes.add(note['entityId'])
                coverage['matchedCount'] += 1
                if len(results) >= limit:
                    coverage['truncated'] = True
                    if target:
                        return finish()
                    continue
                if path is None:
                    path = _proof(parents, identity)
                steps = [dict(edge, direction=direction) for edge, direction in path]
                label = _line(nodes, start, steps) if target else node.get('name') or identity
                if note:
                    source = graph_note(frozen, item, note, start, node, steps)
                    label = source['title'] + ' · ' + label
                else:
                    source = _source(item, obj or node, geometry_by_id=geometry)
                    if not obj:
                        source.pop('objectId', None)
                        source['renderable'] = False
                    source.update(graphNodeId=identity, graphPath={'versionId': version, 'indexGenerationId': generation,
                                  'startNodeId': start, 'endNodeId': identity, 'edges': steps})
                    if mode == 'impact':
                        source['flowDirection'] = flow_label(nodes, steps)
                        label += ' · ' + node['type'] + ' · ' + source['flowDirection']
                cite(source, label)
        if mode == 'impact' and results:
            lines.append('Anslutningarna visar möjlig påverkan. Inget avbrott är bekräftat. '
                         'Kontrollera flödesriktning, ventillägen och alternativ matning på plats.')
    return finish()
