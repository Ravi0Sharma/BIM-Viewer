"""Explicit IFC relationships, local to one immutable model generation.

Edge direction follows the mapping below, never hydraulic flow or causality.
Only declared relationships are extracted; old flattened semantic relations are
not evidence for this graph. STEP ids resolve missing or ambiguous GlobalIds.
"""
from collections import Counter


SCHEMA_VERSION = 1
# IFC class, graph kind, source attribute, target attribute, source is a list.
_RELATIONS = (
    ('IfcRelContainedInSpatialStructure', 'containedIn', 'RelatedElements', 'RelatingStructure', True),
    ('IfcRelAggregates', 'aggregatedIn', 'RelatedObjects', 'RelatingObject', True),
    ('IfcRelNests', 'nestedIn', 'RelatedObjects', 'RelatingObject', True),
    ('IfcRelReferencedInSpatialStructure', 'referencedIn', 'RelatedElements', 'RelatingStructure', True),
    ('IfcRelDefinesByType', 'type', 'RelatedObjects', 'RelatingType', True),
    ('IfcRelAssignsToGroup', 'group', 'RelatedObjects', 'RelatingGroup', True),
    ('IfcRelAssociatesMaterial', 'material', 'RelatedObjects', 'RelatingMaterial', True),
    ('IfcRelVoidsElement', 'voids', 'RelatingBuildingElement', 'RelatedOpeningElement', False),
    ('IfcRelFillsElement', 'fills', 'RelatingOpeningElement', 'RelatedBuildingElement', False),
    ('IfcRelConnectsPortToElement', 'portOf', 'RelatingPort', 'RelatedElement', False),
    ('IfcRelConnectsPorts', 'connectedTo', 'RelatingPort', 'RelatedPort', False),
    ('IfcRelConnectsElements', 'connectedTo', 'RelatingElement', 'RelatedElement', False),
    ('IfcRelSpaceBoundary', 'boundsSpace', 'RelatingSpace', 'RelatedBuildingElement', False),
)
RELATION_KINDS = frozenset(row[1] for row in _RELATIONS)


def current_graph(graph):
    """Recognize the extraction capability, including an honestly partial index."""
    return (isinstance(graph, dict) and graph.get('schemaVersion') == SCHEMA_VERSION
            and isinstance(graph.get('nodes'), list) and isinstance(graph.get('edges'), list)
            and isinstance(graph.get('coverage'), dict)
            and all(isinstance(graph['coverage'].get(kind), dict)
                    and graph['coverage'][kind].get('status') in ('complete', 'partial')
                    for kind in RELATION_KINDS))


def build_ifc_graph(model):
    """Extract products and relationship endpoints without geometry or inference."""
    roots = model.by_type('IfcRoot')
    identities = Counter(root.GlobalId for root in roots if root.GlobalId)
    nodes, edges, warnings = {}, [], []
    inventory_complete = True
    coverage = {kind: {'status': 'complete', 'relationCount': 0, 'edgeCount': 0}
                for kind in sorted(RELATION_KINDS)}

    def node(entity):
        nonlocal inventory_complete
        step_id = entity.id()
        if step_id in nodes:
            return nodes[step_id]['id']
        global_id = getattr(entity, 'GlobalId', None)
        ambiguous = bool(global_id and identities[global_id] > 1)
        identity = global_id if global_id and not ambiguous else f'ifc:{step_id}'
        if entity.is_a('IfcRoot') and (not global_id or ambiguous):
            inventory_complete = False
            warnings.append(f'#{step_id}: missing or duplicate GlobalId; using STEP identity')
        result = {'id': identity, 'ifcId': step_id, 'globalId': global_id,
                  'type': entity.is_a(),
                  'name': getattr(entity, 'Name', None) or getattr(entity, 'LayerSetName', None) or entity.is_a()}
        if entity.is_a('IfcProduct'):
            # Existing citations address semantic product ids. A duplicate GUID
            # cannot safely identify either product through that older contract.
            result['objectId'] = None if ambiguous else global_id or f'ifc-product:{step_id}'
        if entity.is_a('IfcDistributionPort'):
            result['flowDirection'] = getattr(entity, 'FlowDirection', None)
        nodes[step_id] = result
        return identity

    for entity in model.by_type('IfcProduct') + model.by_type('IfcProject'):
        node(entity)

    mappings = {row[0]: row for row in _RELATIONS}
    for relation in model.by_type('IfcRelationship'):
        mapping = mappings.get(relation.is_a())
        if mapping is None:
            mapping = next((row for row in _RELATIONS if relation.is_a(row[0])), None)
        if mapping is None:
            continue
        _, kind, source_attribute, target_attribute, many = mapping
        counts = coverage[kind]
        counts['relationCount'] += 1
        try:
            source = getattr(relation, source_attribute)
            sources = source if many else (source,)
            target = getattr(relation, target_attribute)
            if not sources or target is None or any(item is None for item in sources):
                raise ValueError('missing endpoint')
            target_id = node(target)
            for ordinal, source in enumerate(sources):
                edge = {'id': f'ifc:{relation.id()}:{kind}:{source.id()}:{target.id()}:{ordinal}',
                        'kind': kind, 'sourceId': node(source), 'targetId': target_id,
                        'origin': 'ifc',
                        'sourceRelation': {'ifcId': relation.id(),
                                           'globalId': getattr(relation, 'GlobalId', None),
                                           'type': relation.is_a()}}
                # IFC4 nesting is ordered. IFC2X3 RelatedObjects is a SET.
                if kind == 'nestedIn' and model.schema != 'IFC2X3':
                    edge['ordinal'] = ordinal
                edges.append(edge)
                counts['edgeCount'] += 1
        except Exception as exc:
            counts['status'] = 'partial'
            warnings.append(f'#{relation.id()} {relation.is_a()}: {str(exc)[:200]}')

    return {'schemaVersion': SCHEMA_VERSION, 'ifcSchema': model.schema,
            'inventoryComplete': inventory_complete,
            'nodes': sorted(nodes.values(), key=lambda item: item['ifcId']),
            'edges': edges, 'coverage': coverage, 'warnings': warnings}
