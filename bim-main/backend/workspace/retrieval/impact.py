"""Issue and plan references provide context. They never extend the IFC network."""
from workspace.models.index import semantic_index
from workspace.retrieval.structured import _source


def flow_label(nodes, steps):
    """Classify only the displayed route, using complementary ports at every crossing."""
    directions = set()
    for step in steps:
        if step['kind'] != 'connectedTo':
            continue
        a, b = nodes[step['sourceId']], nodes[step['targetId']]
        if step['direction'] == 'in':
            a, b = b, a
        if a['type'] != 'IfcDistributionPort' or b['type'] != 'IfcDistributionPort':
            return 'okänd flödesriktning'
        directions.add((a.get('flowDirection'), b.get('flowDirection')))
    if directions == {('SOURCE', 'SINK')}:
        return 'nedströms enligt portarna'
    if directions == {('SINK', 'SOURCE')}:
        return 'uppströms enligt portarna'
    return 'okänd flödesriktning'


def _anchors(snapshot):
    location = snapshot.get('location') or {}
    if location.get('kind') == 'drawing':
        yield location
    if location.get('kind') == 'model':
        yield {**location, 'versionId': location['modelVersionId']}
    yield from snapshot.get('sources', [])


def related_sources(frozen, model, start, product, issues, warnings):
    """Follow one explicit record hop. Keep the IFC proof on the cited issue."""
    scope = frozen['scope']
    files = {item['version'].id: item for item in frozen['files']}
    plans = {(row['versionId'], row['page']): row for row in scope.get('planPages', [])}
    objects, geometry, seen = {}, {}, set()
    for note, citation in issues:
        for anchor in _anchors(note['snapshot']):
            version = anchor.get('versionId')
            key = anchor.get('objectId') if anchor.get('kind') == 'model' else anchor.get('page')
            if not key or version == model['version'].id or (version, key) in seen:
                continue
            item = files.get(version)
            if (not item or not item['generationId'] or item['version'].status != 'ready'
                    or anchor.get('documentId', item['document'].id) != item['document'].id
                    or (anchor.get('indexGenerationId') and anchor['indexGenerationId'] != item['generationId'])):
                warnings.add('En ärendekälla saknas i det valda underlaget eller gäller en annan revision.')
                continue
            if anchor.get('kind') == 'model':
                if item['document'].kind != 'model' or not anchor.get('indexGenerationId'):
                    warnings.add('En modellkoppling i ärendet kunde inte bekräftas.')
                    continue
                if version not in objects:
                    rows = objects[version] = {}
                    for obj in semantic_index(item['manifest'])['objects']:
                        rows[obj['id']] = None if obj['id'] in rows else obj
                    geometry[version] = {obj['id']: obj for obj in item['manifest'].get('objects', [])}
                obj = objects[version].get(key)
                if not obj:
                    warnings.add('En modellkoppling i ärendet saknar ett unikt objekt.')
                    continue
                source = _source(item, obj, geometry_by_id=geometry[version])
                label = f"{item['document'].title} · {obj.get('name') or key}"
                end = f'object:{version}:{item["generationId"]}:{key}'
            else:
                source = _page(item, key, plans.get((version, key)))
                if not source:
                    warnings.add('En angiven PDF-sida kunde inte bekräftas.')
                    continue
                label = source['excerpt']
                end = f'page:{version}:{key}'
            seen.add((version, key))
            edge = {'kind': 'issueReference', 'origin': 'user-record', 'direction': 'out',
                    'sourceId': citation['graphNodeId'], 'targetId': end, 'entityId': note['entityId'],
                    'entityRevision': note['entityRevision'], 'versionId': version,
                    'indexGenerationId': item['generationId'], 'documentId': item['document'].id,
                    **({'objectId': key} if anchor.get('kind') == 'model' else {'page': key})}
            path = citation['graphPath']
            source.update(graphNodeId=end, graphPath={**path, 'endNodeId': end, 'edges': [*path['edges'], edge]})
            yield source, label, citation['index']

    level = (product or {}).get('levelId')
    for (version, page), plan in plans.items():
        if level not in plan['levelIds'] or (version, page) in seen:
            continue
        source = _page(files[version], page, plan)
        if source:
            end = f'page:{version}:{page}'
            edge = {'kind': 'planForLevel', 'origin': 'user-record', 'direction': 'out',
                    'sourceId': start, 'targetId': end, 'levelId': level, **plan}
            source.update(graphNodeId=end, graphPath={'versionId': model['version'].id,
                          'indexGenerationId': model['generationId'], 'startNodeId': start,
                          'endNodeId': end, 'edges': [edge]})
            yield source, source['excerpt'], None


def _page(item, page, plan):
    version, document = item['version'], item['document']
    if not item['generationId'] or not any(row['page'] == page for row in item['pages']):
        return None
    label = f'{document.title} · rev {version.revision} · sida {page}'
    if plan:
        label += ' · bekräftad plansida för ' + ', '.join(plan['levelIds'])
    return {'versionId': version.id, 'indexGenerationId': item['generationId'], 'page': page,
            'documentId': document.id, 'filename': version.filename, 'revision': version.revision,
            'title': document.title, 'excerpt': label, **({'planPage': plan} if plan else {})}
