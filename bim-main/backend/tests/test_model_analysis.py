"""Real IFC geometry: positive clashes, negative boxes, units and pipe facts."""
from pathlib import Path

import ifcopenshell
import ifcopenshell.api
import numpy as np
import pytest

from workspace.models.analysis import analyze_models


def model_fixture(path, *, prefix="MILLI"):
    model = ifcopenshell.api.run("project.create_file", version="IFC4")
    ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcProject", name="Analysis fixture")
    unit = ifcopenshell.api.run("unit.add_si_unit", model, unit_type="LENGTHUNIT", prefix=prefix)
    ifcopenshell.api.run("unit.assign_unit", model, units=[unit])
    parent = ifcopenshell.api.run("context.add_context", model, context_type="Model")
    body = ifcopenshell.api.run("context.add_context", model, context_type="Model", context_identifier="Body", target_view="MODEL_VIEW", parent=parent)
    return model, body


def element(model, body, *, x=100, y=20, z=3, angle=0, kind="IfcWall", name="Testobjekt"):
    product = ifcopenshell.api.run("root.create_entity", model, ifc_class=kind, name=name)
    representation = ifcopenshell.api.run("geometry.add_wall_representation", model, context=body, length=4., height=3., thickness=.2)
    ifcopenshell.api.run("geometry.assign_representation", model, product=product, representation=representation)
    placement = np.eye(4)
    cosine, sine = np.cos(angle), np.sin(angle)
    placement[:3, :3] = [[cosine, -sine, 0], [sine, cosine, 0], [0, 0, 1]]
    placement[:3, 3] = [x, y, z]
    ifcopenshell.api.run("geometry.edit_object_placement", model, product=product, matrix=placement, is_si=True)
    return product


def input_for(path, model, *, suffix="1", ids=None):
    model.write(str(path))
    return {"path": str(path), "documentId": f"doc-{suffix}", "versionId": f"version-{suffix}",
            "indexGenerationId": f"generation-{suffix}", "title": path.name, "revision": 1,
            "manifest": {"objects": [{"id": guid} for guid in (ids if ids is not None else [p.GlobalId for p in model.by_type("IfcElement")])]}}


def port(model, product, xyz):
    item = ifcopenshell.api.run("system.add_port", model, element=product)
    placement = np.eye(4)
    placement[:3, 3] = xyz
    ifcopenshell.api.run("geometry.edit_object_placement", model, product=item, matrix=placement, is_si=True)
    return item


def test_crossing_rotated_elements_use_meter_world_and_exact_sources(tmp_path):
    model, body = model_fixture(tmp_path / "test.ifc")
    a = element(model, body, x=1_000_000)
    b = element(model, body, x=1_000_002, y=19, z=4, angle=np.pi / 2)
    identity = input_for(tmp_path / "test.ifc", model)
    result = analyze_models([identity])
    assert result["summary"]["clashCount"] == 1
    assert result["coverage"]["complete"]
    assert result["coverage"]["analyzedProducts"] == 2
    assert result["coverage"]["models"][0]["sourceLengthUnitToMetres"] == .001
    finding = result["findings"][0]
    assert {source["objectId"] for source in finding["sources"]} == {a.GlobalId, b.GlobalId}
    assert all(source["versionId"] == "version-1" and source["indexGenerationId"] == "generation-1" for source in finding["sources"])
    assert finding["distanceMetres"] == pytest.approx(.2)
    assert finding["location"] is None
    assert all(999_999 < point[0] < 1_000_005 and 4 <= point[1] <= 6 and -21 < point[2] < -19 for point in finding["points"])
    assert str(tmp_path) not in str(result)


def test_overlapping_bounding_boxes_are_not_collisions(tmp_path):
    model, body = model_fixture(tmp_path / "test.ifc")
    element(model, body, angle=np.pi / 4)
    element(model, body, y=21, angle=np.pi / 4)
    result = analyze_models([input_for(tmp_path / "test.ifc", model)])
    assert result["summary"]["findingCount"] == 0
    assert result["coverage"]["clashPairsChecked"] == 1


def test_separate_models_disambiguate_same_step_ids_and_guids(tmp_path):
    first, body = model_fixture(tmp_path / "a.ifc")
    a = element(first, body)
    second, body = model_fixture(tmp_path / "b.ifc", prefix=None)
    b = element(second, body, x=102, y=19, z=4, angle=np.pi / 2)
    b.GlobalId = a.GlobalId
    result = analyze_models([input_for(tmp_path / "a.ifc", first), input_for(tmp_path / "b.ifc", second, suffix="2")])
    assert result["summary"]["clashCount"] == 1
    assert {s["versionId"] for s in result["findings"][0]["sources"]} == {"version-1", "version-2"}
    assert {s["objectId"] for s in result["findings"][0]["sources"]} == {a.GlobalId}


def test_unrenderable_and_missing_geometry_are_counted_not_cited(tmp_path):
    model, body = model_fixture(tmp_path / "test.ifc")
    a = element(model, body)
    element(model, body, x=102, y=19, z=4, angle=np.pi / 2)
    absent = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcPipeSegment")
    result = analyze_models([input_for(tmp_path / "test.ifc", model, ids=[a.GlobalId, absent.GlobalId])])
    assert not result["findings"]
    assert not result["coverage"]["complete"]
    assert result["coverage"]["models"][0]["excludedFromManifest"] == 1
    assert result["coverage"]["models"][0]["missingGeometry"] == 1


def test_pipe_ports_measure_gradient_and_check_declared_connection(tmp_path):
    model, body = model_fixture(tmp_path / "pipes.ifc")
    a = element(model, body, kind="IfcPipeSegment")
    b = element(model, body, x=110, kind="IfcPipeSegment")
    # IFC coordinates are mm; the API receives metres. Chord is 4 m with
    # 40 mm height change, regardless of broad shape bounds of test bodies.
    port(model, a, [100, 20, 3])
    end_a = port(model, a, [104, 20, 3.04])
    start_b = port(model, b, [104.05, 20, 3.04])
    port(model, b, [108.05, 20, 3.04])
    ifcopenshell.api.run("system.connect_port", model, port1=end_a, port2=start_b)
    result = analyze_models([input_for(tmp_path / "pipes.ifc", model)], {"mode": "pipe"})
    assert result["summary"]["pipeCount"] == 2
    assert result["summary"]["portGapCount"] == 1
    assert result["summary"]["clashCount"] == 0
    assert result["coverage"]["portConnectionsChecked"] == 1
    assert result["coverage"]["models"][0]["unconnectedPipePorts"] == 2
    measurement = next(item for item in result["pipeMeasurements"] if item["source"]["objectId"] == a.GlobalId)
    assert measurement["absoluteSlopePercent"] == pytest.approx(1)
    assert measurement["flowDirectionKnown"] is False
    assert measurement["method"] == "ifc-port-origins"
    assert result["findings"][0]["distanceMetres"] == pytest.approx(.05)
    assert result["findings"][0]["classification"] == "port-placement-gap"
    assert len(result["findings"][0]["sources"]) == 2


def test_flat_pipe_missing_ports_is_not_reported_as_fault(tmp_path):
    model, body = model_fixture(tmp_path / "pipes.ifc")
    element(model, body, kind="IfcPipeSegment")
    # A generic flow object named "rör" still has no confirmed pipe type.
    element(model, body, x=110, kind="IfcFlowSegment", name="rör")
    result = analyze_models([input_for(tmp_path / "pipes.ifc", model)], {"mode": "pipe"})
    assert result["summary"]["pipeCount"] == 1
    assert result["summary"]["findingCount"] == 0
    assert result["pipeMeasurements"] == []


def test_caps_report_incomplete_coverage_and_truncated_findings(tmp_path, monkeypatch):
    model, body = model_fixture(tmp_path / "test.ifc")
    element(model, body)
    element(model, body, x=102, y=19, z=4, angle=np.pi / 2)
    element(model, body, x=103, y=19, z=4, angle=np.pi / 2)
    identity = input_for(tmp_path / "test.ifc", model)
    result = analyze_models([identity], {"maxFindings": 1})
    assert result["summary"]["clashCount"] == 2
    assert len(result["findings"]) == 1
    assert result["summary"]["truncated"]
    monkeypatch.setattr('workspace.models.analysis.MAX_PRODUCTS', 1)
    result = analyze_models([identity])
    assert not result["coverage"]["complete"]
    assert result["coverage"]["models"][0]["geometryLimitSkipped"] == 2


@pytest.mark.parametrize("parameters", [{"toleranceMetres": float("nan")}, {"toleranceMetres": -1}, {"maxFindings": 0}, {"mode": "unknown"}])
def test_rejects_invalid_parameters(parameters):
    with pytest.raises(ValueError):
        analyze_models([], parameters)


def test_recheck_proves_exact_pair_even_when_general_findings_are_truncated(tmp_path):
    from workspace.models.finding_identity import finding_key
    model, body = model_fixture(tmp_path / 'revision.ifc')
    a = element(model, body)
    b = element(model, body, x=102, y=19, z=4, angle=np.pi / 2)
    element(model, body, x=103, y=19, z=4, angle=np.pi / 2)
    original = analyze_models([input_for(tmp_path / 'revision.ifc', model)])
    finding = original['findings'][-1]
    target = {'findingKey': finding_key(finding), 'finding': finding}
    result = analyze_models([input_for(tmp_path / 'revision.ifc', model)], {'maxFindings': 1}, [target])
    assert result['summary']['truncated']
    assert result['rechecks'][0]['checked']
    assert len(result['rechecks'][0]['findings']) == 1
    # Move the exact involved crossing element, retaining its GUID.
    involved = {source['objectId'] for source in finding['sources']}
    moved = next(product for product in model.by_type('IfcElement') if product.GlobalId in involved and product != a)
    placement = np.eye(4)
    placement[:3, 3] = [200, 20, 3]
    ifcopenshell.api.run('geometry.edit_object_placement', model, product=moved, matrix=placement, is_si=True)
    identity = input_for(tmp_path / 'revision.ifc', model)
    identity.update(versionId='revision-b', indexGenerationId='generation-b')
    fixed = analyze_models([identity], recheck_targets=[target])
    assert fixed['rechecks'] == [{'findingKey': target['findingKey'], 'checked': True, 'findings': [],
                                  'reason': 'Exakt objektpar kontrollerat.'}]
    missing = analyze_models([input_for(tmp_path / 'revision.ifc', model, ids=[a.GlobalId])], recheck_targets=[target])
    assert not missing['rechecks'][0]['checked']
    assert not missing['rechecks'][0]['findings']


def test_removed_pipe_relation_is_not_a_successful_recheck(tmp_path):
    from workspace.models.finding_identity import finding_key
    model, body = model_fixture(tmp_path / 'pipes.ifc')
    a = element(model, body, kind='IfcPipeSegment')
    b = element(model, body, kind='IfcPipeSegment', x=110)
    first, second = port(model, a, [100, 20, 3]), port(model, b, [110, 20, 3])
    ifcopenshell.api.run('system.connect_port', model, port1=first, port2=second)
    original = analyze_models([input_for(tmp_path / 'pipes.ifc', model)])
    finding = next(f for f in original['findings'] if f['method'] == 'ifc-connected-port-origins')
    target = {'findingKey': finding_key(finding), 'finding': finding}
    placement = np.eye(4)
    placement[:3, 3] = [100, 20, 3]
    ifcopenshell.api.run('geometry.edit_object_placement', model, product=second, matrix=placement, is_si=True)
    fixed = analyze_models([input_for(tmp_path / 'pipes.ifc', model)], recheck_targets=[target])
    assert fixed['rechecks'][0]['checked'] and not fixed['rechecks'][0]['findings']
    for relation in list(model.by_type('IfcRelConnectsPorts')):
        model.remove(relation)
    missing = analyze_models([input_for(tmp_path / 'pipes.ifc', model)], recheck_targets=[target])
    assert not missing['rechecks'][0]['checked'] and not missing['rechecks'][0]['findings']
