"""IFC source fixtures verify relation direction, provenance and coverage."""
import ifcopenshell
import ifcopenshell.guid
import pytest

from workspace.models.graph import build_ifc_graph, current_graph
from workspace.models.index import build_ifc_index


def root(model, kind, **attributes):
    return model.create_entity(kind, GlobalId=ifcopenshell.guid.new(), **attributes)


@pytest.mark.parametrize('schema', ['IFC2X3', 'IFC4'])
def test_explicit_opening_chain_keeps_all_products_and_relation_evidence(schema):
    model = ifcopenshell.file(schema=schema)
    wall = root(model, 'IfcWall', Name='Wall')
    opening = root(model, 'IfcOpeningElement')
    window = root(model, 'IfcWindow')
    empty_opening = root(model, 'IfcOpeningElement')
    void = root(model, 'IfcRelVoidsElement', RelatingBuildingElement=wall, RelatedOpeningElement=opening)
    fill = root(model, 'IfcRelFillsElement', RelatingOpeningElement=opening, RelatedBuildingElement=window)
    root(model, 'IfcRelVoidsElement', RelatingBuildingElement=wall, RelatedOpeningElement=empty_opening)
    graph = build_ifc_index(model)['graph']
    assert current_graph(graph)
    assert graph['ifcSchema'] == schema
    assert graph['inventoryComplete'] and not graph['warnings']
    assert {node['id'] for node in graph['nodes']} == {obj.GlobalId for obj in model.by_type('IfcProduct')}
    assert all(node['objectId'] == node['id'] for node in graph['nodes'])
    assert [(edge['sourceId'], edge['targetId']) for edge in graph['edges'] if edge['kind'] == 'fills'] == [
        (opening.GlobalId, window.GlobalId)]
    evidence = next(edge for edge in graph['edges'] if edge['sourceRelation']['ifcId'] == void.id())
    assert evidence['sourceId'] == wall.GlobalId and evidence['targetId'] == opening.GlobalId
    assert evidence['origin'] == 'ifc'
    assert evidence['sourceRelation'] == {'ifcId': void.id(), 'globalId': void.GlobalId, 'type': 'IfcRelVoidsElement'}
    assert graph['coverage']['voids'] == {'status': 'complete', 'relationCount': 2, 'edgeCount': 2}
    assert graph['coverage']['fills'] == {'status': 'complete', 'relationCount': 1, 'edgeCount': 1}
    assert next(edge for edge in graph['edges'] if edge['kind'] == 'fills')['sourceRelation']['ifcId'] == fill.id()


@pytest.mark.parametrize('schema', ['IFC2X3', 'IFC4'])
def test_direct_containment_parts_types_systems_materials_and_ports_stay_distinct(schema):
    model = ifcopenshell.file(schema=schema)
    project = root(model, 'IfcProject')
    floor = root(model, 'IfcBuildingStorey')
    assembly = root(model, 'IfcElementAssembly')
    part = root(model, 'IfcBuildingElementProxy')
    kind = root(model, 'IfcBuildingElementProxyType')
    system = root(model, 'IfcSystem')
    port_a, port_b = [root(model, 'IfcDistributionPort', FlowDirection=flow) for flow in ('SOURCE', 'SINK')]
    material = model.create_entity('IfcMaterial', Name='Concrete')
    layer = model.create_entity('IfcMaterialLayer', Material=material, LayerThickness=0.2)
    layers = model.create_entity('IfcMaterialLayerSet', MaterialLayers=[layer], LayerSetName='Wall layers')
    root(model, 'IfcRelAggregates', RelatingObject=project, RelatedObjects=[floor])
    root(model, 'IfcRelAggregates', RelatingObject=assembly, RelatedObjects=[part])
    root(model, 'IfcRelContainedInSpatialStructure', RelatingStructure=floor, RelatedElements=[assembly])
    root(model, 'IfcRelDefinesByType', RelatingType=kind, RelatedObjects=[part])
    root(model, 'IfcRelAssignsToGroup', RelatingGroup=system, RelatedObjects=[part])
    root(model, 'IfcRelAssociatesMaterial', RelatingMaterial=layers, RelatedObjects=[kind])
    root(model, 'IfcRelConnectsPortToElement', RelatingPort=port_a, RelatedElement=part)
    root(model, 'IfcRelConnectsPorts', RelatingPort=port_a, RelatedPort=port_b)
    root(model, 'IfcRelNests', RelatingObject=assembly, RelatedObjects=[port_b, port_a])
    graph = build_ifc_graph(model)
    edges = {(edge['kind'], edge['sourceId'], edge['targetId']) for edge in graph['edges']}
    assert ('containedIn', assembly.GlobalId, floor.GlobalId) in edges
    assert ('containedIn', part.GlobalId, floor.GlobalId) not in edges  # no inferred shortcut
    assert ('aggregatedIn', part.GlobalId, assembly.GlobalId) in edges
    assert ('type', part.GlobalId, kind.GlobalId) in edges
    assert ('group', part.GlobalId, system.GlobalId) in edges
    assert ('material', kind.GlobalId, f'ifc:{layers.id()}') in edges
    assert not any(edge['targetId'] == f'ifc:{material.id()}' for edge in graph['edges'])
    assert ('portOf', port_a.GlobalId, part.GlobalId) in edges
    assert ('connectedTo', port_a.GlobalId, port_b.GlobalId) in edges
    nesting = [edge for edge in graph['edges'] if edge['kind'] == 'nestedIn']
    assert [edge.get('ordinal') for edge in nesting] == ([None, None] if schema == 'IFC2X3' else [0, 1])
    assert {node['id'] for node in graph['nodes']} >= {project.GlobalId, system.GlobalId, kind.GlobalId}
    assert next(node for node in graph['nodes'] if node['id'] == port_a.GlobalId)['flowDirection'] == 'SOURCE'


def test_spatial_reference_element_connection_and_space_boundary_are_separate_edges():
    model = ifcopenshell.file(schema='IFC4')
    room = root(model, 'IfcSpace')
    wall, other = [root(model, 'IfcWall') for _ in range(2)]
    root(model, 'IfcRelReferencedInSpatialStructure', RelatingStructure=room, RelatedElements=[wall])
    root(model, 'IfcRelConnectsElements', RelatingElement=wall, RelatedElement=other)
    boundary = root(model, 'IfcRelSpaceBoundary', RelatingSpace=room, RelatedBuildingElement=wall,
                    PhysicalOrVirtualBoundary='PHYSICAL', InternalOrExternalBoundary='INTERNAL')
    graph = build_ifc_graph(model)
    assert {(edge['kind'], edge['sourceId'], edge['targetId']) for edge in graph['edges']} == {
        ('referencedIn', wall.GlobalId, room.GlobalId), ('connectedTo', wall.GlobalId, other.GlobalId),
        ('boundsSpace', room.GlobalId, wall.GlobalId)}
    assert next(edge for edge in graph['edges'] if edge['kind'] == 'boundsSpace')['sourceRelation']['ifcId'] == boundary.id()


def test_duplicate_and_missing_guids_never_merge_nodes_or_produce_ambiguous_citations():
    model = ifcopenshell.file(schema='IFC4')
    wall = root(model, 'IfcWall')
    duplicate = model.create_entity('IfcWall', GlobalId=wall.GlobalId)
    missing = model.create_entity('IfcWall')
    root(model, 'IfcRelAggregates', RelatingObject=wall, RelatedObjects=[duplicate, missing])
    graph = build_ifc_graph(model)
    assert not graph['inventoryComplete']
    assert len(graph['nodes']) == 3 and len(graph['warnings']) == 3
    nodes = {node['ifcId']: node for node in graph['nodes']}
    assert nodes[wall.id()]['id'] == f'ifc:{wall.id()}'
    assert nodes[duplicate.id()]['id'] == f'ifc:{duplicate.id()}'
    assert nodes[wall.id()]['objectId'] is None and nodes[duplicate.id()]['objectId'] is None
    assert nodes[missing.id()]['objectId'] == f'ifc-product:{missing.id()}'
    assert len({edge['sourceId'] for edge in graph['edges']}) == 2


def test_missing_endpoint_reports_partial_family_and_does_not_hide_valid_relations():
    model = ifcopenshell.file(schema='IFC4')
    wall = root(model, 'IfcWall')
    opening = root(model, 'IfcOpeningElement')
    root(model, 'IfcRelVoidsElement', RelatingBuildingElement=wall, RelatedOpeningElement=opening)
    bad = root(model, 'IfcRelVoidsElement', RelatingBuildingElement=wall)
    graph = build_ifc_graph(model)
    assert graph['coverage']['voids'] == {'status': 'partial', 'relationCount': 2, 'edgeCount': 1}
    assert graph['coverage']['fills']['status'] == 'complete'
    assert f'#{bad.id()}' in graph['warnings'][0]
    assert current_graph(graph)  # Re-running cannot repair a missing original endpoint.
    assert not current_graph({'schemaVersion': 1, 'nodes': [], 'edges': []})
