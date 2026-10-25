"""Real IFC entities test semantic coverage, inheritance and verified units."""
import copy
import json
from pathlib import Path

import ifcopenshell
import ifcopenshell.api
import pytest

from workspace.models.conversion import convert_model
from workspace.models.index import build_ifc_index
from workspace.models.index import semantic_index


def create_model():
    model = ifcopenshell.api.run("project.create_file", version="IFC4")
    project = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcProject", name="Semantic fixture")
    length = ifcopenshell.api.run("unit.add_si_unit", model, unit_type="LENGTHUNIT", prefix="MILLI")
    area = ifcopenshell.api.run("unit.add_si_unit", model, unit_type="AREAUNIT", prefix="MILLI")
    volume = ifcopenshell.api.run("unit.add_si_unit", model, unit_type="VOLUMEUNIT", prefix="MILLI")
    mass = ifcopenshell.api.run("unit.add_si_unit", model, unit_type="MASSUNIT", prefix="KILO")
    ifcopenshell.api.run("unit.assign_unit", model, units=[length, area, volume, mass])
    level = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcBuildingStorey", name="Entréplan")
    ifcopenshell.api.run("aggregate.assign_object", model, products=[level], relating_object=project)
    pipe = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcPipeSegment", name="Geometryless pipe")
    ifcopenshell.api.run("spatial.assign_container", model, products=[pipe], relating_structure=level)
    return model, pipe, level


def add_properties(model, product, name, values):
    pset = ifcopenshell.api.run("pset.add_pset", model, product=product, name=name)
    pset.HasProperties = [model.create_entity("IfcPropertySingleValue", Name=key,
                                            NominalValue=model.create_entity(kind, value), Unit=unit)
                          for key, kind, value, unit in values]
    return pset


def indexed(index, product):
    return next(obj for obj in index["objects"] if obj["id"] == product.GlobalId)


def test_geometryless_inventory_inherited_properties_and_relationships():
    model, pipe, level = create_model()
    pipe_type = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcPipeSegmentType", name="Copper DN 50")
    ifcopenshell.api.run("type.assign_type", model, related_objects=[pipe], relating_type=pipe_type)
    add_properties(model, pipe_type, "Pset_Pipe", [("Reference", "IfcLabel", "Inherited", None),
                                                  ("Diameter", "IfcLengthMeasure", 50.0, None)])
    add_properties(model, pipe, "Pset_Pipe", [("Reference", "IfcLabel", "Occurrence", None)])
    system = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcDistributionSystem", name="Heating")
    ifcopenshell.api.run("group.assign_group", model, products=[pipe], group=system)
    material = ifcopenshell.api.run("material.add_material", model, name="Copper")
    ifcopenshell.api.run("material.assign_material", model, products=[pipe_type], type="IfcMaterial", material=material)
    part = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcBuildingElementProxy", name="Pipe part")
    ifcopenshell.api.run("aggregate.assign_object", model, products=[part], relating_object=pipe)
    result = build_ifc_index(model)
    assert len(result["objects"]) == len(model.by_type("IfcProduct")) == 3
    assert result["coverage"] == "ifc-products"
    assert result["warnings"] == []
    obj = indexed(result, pipe)
    assert obj["hasRepresentation"] is False
    assert obj["levelId"] == level.GlobalId
    props = {row["path"]: row for row in obj["properties"]}
    assert props["Pset_Pipe.Reference"]["value"] == "Occurrence"
    assert props["Pset_Pipe.Diameter"]["siValue"] == pytest.approx(0.05)
    assert not any(row["path"].endswith(".id") for row in obj["properties"])
    assert {(row["kind"], row["targetName"]) for row in obj["relations"]} == {
        ("containedIn", "Entréplan"), ("type", "Copper DN 50"), ("group", "Heating"), ("material", "Copper")}
    assert any(row["kind"] == "aggregatedIn" and row["targetId"] == pipe.GlobalId
               for row in indexed(result, part)["relations"])
    assert indexed(result, part)["levelId"] == level.GlobalId


def test_project_explicit_conversion_units_and_untyped_values():
    model, pipe, _ = create_model()
    cm = ifcopenshell.api.run("unit.add_si_unit", model, unit_type="LENGTHUNIT", prefix="CENTI")
    foot = ifcopenshell.api.run("unit.add_conversion_based_unit", model, name="foot")
    unknown = model.create_entity("IfcContextDependentUnit",
                                 Dimensions=model.create_entity("IfcDimensionalExponents", 1, 0, 0, 0, 0, 0, 0),
                                 UnitType="LENGTHUNIT", Name="custom-span")
    add_properties(model, pipe, "Pset_Measures", [
        ("Length", "IfcLengthMeasure", 2500.0, None),
        ("ExplicitLength", "IfcLengthMeasure", 250.0, cm),
        ("ImperialLength", "IfcLengthMeasure", 10.0, foot),
        ("Area", "IfcAreaMeasure", 2_000_000.0, None),
        ("Volume", "IfcVolumeMeasure", 3_000_000_000.0, None),
        ("Mass", "IfcMassMeasure", 8.0, None),
        ("Ratio", "IfcRatioMeasure", 0.4, None),
        ("ArbitraryNumber", "IfcReal", 17.0, None),
        ("NumericText", "IfcLabel", "17", None),
        ("UnknownLength", "IfcLengthMeasure", 7.0, unknown),
        ("Enabled", "IfcBoolean", True, None),
    ])
    qto = ifcopenshell.api.run("pset.add_qto", model, product=pipe, name="Qto_PipeBaseQuantities")
    qto.Quantities = [model.create_entity("IfcQuantityLength", Name="Length", Unit=cm, LengthValue=200.0),
                      model.create_entity("IfcQuantityCount", Name="Parts", CountValue=3)]
    result = build_ifc_index(model)
    assert result["warnings"] == []
    props = {row["path"]: row for row in indexed(result, pipe)["properties"]}
    for name, value, unit in [("Length", 2.5, "m"), ("ExplicitLength", 2.5, "m"),
                              ("ImperialLength", 3.048, "m"), ("Area", 2.0, "m2"),
                              ("Volume", 3.0, "m3"), ("Mass", 8.0, "kg"), ("Ratio", 0.4, "1")]:
        prop = props[f"Pset_Measures.{name}"]
        assert prop["siValue"] == pytest.approx(value)
        assert prop["siUnit"] == unit
    assert props["Pset_Measures.Length"]["unit"] == "mm"
    assert props["Pset_Measures.ExplicitLength"]["unit"] == "cm"
    assert props["Pset_Measures.UnknownLength"]["unit"] == "custom-span"
    assert props["Pset_Measures.UnknownLength"]["siValue"] is None
    assert props["Pset_Measures.ArbitraryNumber"]["unit"] is None
    assert props["Pset_Measures.ArbitraryNumber"]["siValue"] is None
    assert props["Pset_Measures.NumericText"]["valueType"] == "string"
    assert props["Pset_Measures.Enabled"]["valueType"] == "boolean"
    assert props["Qto_PipeBaseQuantities.Length"]["siValue"] == 2.0
    assert props["Qto_PipeBaseQuantities.Parts"]["siUnit"] == "1"


def test_missing_project_units_are_not_assumed_metres_and_offsets_not_guessed():
    model, pipe, _ = create_model()
    model.by_type("IfcProject")[0].UnitsInContext = None
    celsius = ifcopenshell.api.run("unit.add_si_unit", model, unit_type="THERMODYNAMICTEMPERATUREUNIT")
    celsius.Name = "DEGREE_CELSIUS"
    add_properties(model, pipe, "Pset_Test", [("Length", "IfcLengthMeasure", 3.0, None),
                                            ("Temperature", "IfcThermodynamicTemperatureMeasure", 20.0, celsius)])
    props = {row["name"]: row for row in indexed(build_ifc_index(model), pipe)["properties"]}
    assert props["Length"]["unit"] is None
    assert props["Length"]["siValue"] is None
    assert props["Temperature"]["unit"] == "DEGREE_CELSIUS"
    assert props["Temperature"]["siValue"] is None


def test_duplicate_occurrence_paths_remain_ambiguous_and_list_override_is_complete():
    model, pipe, _ = create_model()
    pipe_type = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcPipeSegmentType", name="Type")
    ifcopenshell.api.run("type.assign_type", model, related_objects=[pipe], relating_type=pipe_type)
    type_pset = add_properties(model, pipe_type, "Pset_Test", [])
    type_pset.HasProperties = [model.create_entity("IfcPropertyListValue", Name="Sizes", ListValues=[
        model.create_entity("IfcLengthMeasure", 100.0), model.create_entity("IfcLengthMeasure", 200.0)])]
    pset = add_properties(model, pipe, "Pset_Test", [("Length", "IfcLengthMeasure", 1000.0, None),
                                                   ("Length", "IfcLengthMeasure", 2000.0, None)])
    pset.HasProperties = list(pset.HasProperties) + [model.create_entity("IfcPropertyListValue", Name="Sizes", ListValues=[
        model.create_entity("IfcLengthMeasure", 300.0)])]
    index = build_ifc_index(model)
    properties = indexed(index, pipe)["properties"]
    assert [row["siValue"] for row in properties if row["path"] == "Pset_Test.Length"] == [1.0, 2.0]
    assert [row["siValue"] for row in properties if row["path"].startswith("Pset_Test.Sizes")] == [0.3]
    assert any("duplicate property Pset_Test.Length" in warning for warning in index["warnings"])


def test_identical_duplicate_properties_are_unambiguous_and_predefined_sets_have_units():
    model, pipe, _ = create_model()
    add_properties(model, pipe, "Pset_Test", [("Length", "IfcLengthMeasure", 1000.0, None),
                                             ("Length", "IfcLengthMeasure", 1000.0, None)])
    definition = model.create_entity("IfcDoorLiningProperties", GlobalId=ifcopenshell.guid.new(),
                                     LiningDepth=150.0, LiningThickness=20.0)
    model.create_entity("IfcRelDefinesByProperties", GlobalId=ifcopenshell.guid.new(),
                        RelatedObjects=[pipe], RelatingPropertyDefinition=definition)
    index = build_ifc_index(model)
    assert index["warnings"] == []
    properties = indexed(index, pipe)["properties"]
    assert len([row for row in properties if row["path"] == "Pset_Test.Length"]) == 1
    assert next(row for row in properties if row["path"] == "IfcDoorLiningProperties.LiningDepth")["siValue"] == 0.15


def test_missing_or_duplicate_global_id_warns_and_keeps_inventory():
    model, pipe, _ = create_model()
    duplicate = model.create_entity("IfcPipeSegment", GlobalId=pipe.GlobalId, Name="Duplicate")
    missing = model.create_entity("IfcPipeSegment", Name="Missing identity")
    index = build_ifc_index(model)
    assert len(index["objects"]) == len(model.by_type("IfcProduct"))
    assert len(index["warnings"]) == 2
    assert index["inventoryComplete"] is False
    assert any(obj["id"] == f"ifc-product:{missing.id()}" and obj["globalId"] is None for obj in index["objects"])
    assert sum(obj["id"] == duplicate.GlobalId for obj in index["objects"]) == 2


def test_legacy_fallback_is_typed_read_only_and_never_infers_units():
    manifest = {"units": "metres", "levels": [{"id": "l1", "name": "Plan 1"}], "objects": [
        {"id": "a", "name": "Pipe", "type": "IfcPipeSegment", "levelId": "l1",
         "properties": {"Pset": {"id": 123, "Length": 1500, "Active": True, "Text": "1500"}}}]}
    before = copy.deepcopy(manifest)
    index = semantic_index(manifest)
    assert manifest == before
    assert index["coverage"] == "manifest-only"
    props = {row["path"]: row for row in index["objects"][0]["properties"]}
    assert set(props) == {"Pset.Length", "Pset.Active", "Pset.Text"}
    assert props["Pset.Length"]["valueType"] == "number"
    assert props["Pset.Length"]["unit"] is None
    assert props["Pset.Length"]["siValue"] is None
    assert props["Pset.Active"]["valueType"] == "boolean"
    assert props["Pset.Text"]["valueType"] == "string"
    assert index["objects"][0]["relations"][0]["targetName"] == "Plan 1"
    assert semantic_index({"semanticIndex": index}) is index
    assert semantic_index({"levels": None, "objects": None})["objects"] == []


def test_import_stores_semantics_in_manifest_only(tmp_path: Path):
    from test_model_conversion import make_ifc

    source = tmp_path / "source.ifc"
    wall_id, _ = make_ifc(source)
    model = ifcopenshell.open(str(source))
    pipe = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcPipeSegment", name="No geometry")
    model.write(str(source))
    manifest = convert_model(source, tmp_path / "output")
    artifact = json.loads((tmp_path / "output" / manifest["artifactPath"]).read_text())
    assert "semanticIndex" not in artifact
    assert [obj["id"] for obj in manifest["objects"]] == [wall_id]
    assert indexed(manifest["semanticIndex"], pipe)["hasRepresentation"] is False
    assert len(manifest["semanticIndex"]["objects"]) == len(model.by_type("IfcProduct"))
    assert manifest["semanticIndex"]["warnings"] == []
