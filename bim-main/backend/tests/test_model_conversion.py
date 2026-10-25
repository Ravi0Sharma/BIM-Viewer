"""Real IFC fixture: unit conversion, placement, identity and triangulation."""
import json
import math
import tempfile
import unittest
from pathlib import Path

import ifcopenshell
import ifcopenshell.api
import numpy as np

from workspace.models.conversion import IDENTITY
from workspace.models.conversion import convert_model
from workspace.models.conversion import create_demo_model


def make_ifc(path: Path, offset_metres=100.0):
    model = ifcopenshell.api.run("project.create_file", version="IFC4")
    project = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcProject", name="Converter test")
    # Explicit millimetres: geometry API consumes metres, IFC stores mm.
    length_unit = ifcopenshell.api.run("unit.add_si_unit", model, unit_type="LENGTHUNIT", prefix="MILLI")
    ifcopenshell.api.run("unit.assign_unit", model, units=[length_unit])
    context = ifcopenshell.api.run("context.add_context", model, context_type="Model")
    body = ifcopenshell.api.run("context.add_context", model, context_type="Model", context_identifier="Body", target_view="MODEL_VIEW", parent=context)
    site = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcSite", name="Site")
    building = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcBuilding", name="Building")
    level = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcBuildingStorey", name="Level 1")
    level.Elevation = 3000.0
    for parent, child in [(project, site), (site, building), (building, level)]:
        ifcopenshell.api.run("aggregate.assign_object", model, products=[child], relating_object=parent)
    wall = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcWall", name="Known 4m wall")
    ifcopenshell.api.run("spatial.assign_container", model, products=[wall], relating_structure=level)
    representation = ifcopenshell.api.run("geometry.add_wall_representation", model, context=body, length=4.0, height=3.0, thickness=0.2)
    ifcopenshell.api.run("geometry.assign_representation", model, product=wall, representation=representation)
    placement = np.eye(4); placement[:3, 3] = [offset_metres, 20, 3]
    ifcopenshell.api.run("geometry.edit_object_placement", model, product=wall, matrix=placement, is_si=True)
    pset = ifcopenshell.api.run("pset.add_pset", model, product=wall, name="Pset_Test")
    ifcopenshell.api.run("pset.edit_pset", model, pset=pset, properties={"Reference": "A-01"})
    model.write(str(path))
    return wall.GlobalId, level.GlobalId


class ModelConversionTests(unittest.TestCase):
    def test_real_ifc_mm_placement_guid_level_and_properties(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            guid, level_id = make_ifc(root / "source.ifc")
            manifest = convert_model(root / "source.ifc", root / "output")
            artifact = json.loads((root / "output" / manifest["artifactPath"]).read_text())
            self.assertEqual(manifest["format"], "mesh-json")
            self.assertEqual(manifest["schemaVersion"], 1)
            self.assertEqual(manifest["units"], "metres")
            self.assertEqual(manifest["axes"], "Y_UP")
            self.assertEqual(manifest["origin"], [0, 0, 0])
            self.assertEqual(manifest["modelToBuilding"], IDENTITY)
            self.assertEqual(manifest["sourceLengthUnitToMetres"], 0.001)
            self.assertEqual(len(artifact["objects"]), 1)
            obj = artifact["objects"][0]
            self.assertEqual(obj["id"], guid)
            self.assertEqual(obj["levelId"], level_id)
            self.assertEqual(obj["type"], "IfcWall")
            self.assertEqual(obj["properties"]["Pset_Test"]["Reference"], "A-01")
            self.assertEqual(manifest["levels"][0]["elevation"], 3)
            # Transformed once: x=100..104, y=3..6, z=-20.2..-20 metres.
            for actual, expected in zip(manifest["bounds"], [100, 3, -20.2, 104, 6, -20]):
                self.assertAlmostEqual(actual, expected, places=6)
            self.assertEqual(len(obj["positions"]), len(obj["normals"]))
            self.assertEqual(len(obj["indices"]) % 3, 0)
            self.assertTrue(all(math.isfinite(value) for value in obj["positions"] + obj["normals"]))
            self.assertTrue(all(0 <= index < len(obj["positions"]) // 3 for index in obj["indices"]))
            self.assertNotIn("positions", manifest["objects"][0])
            self.assertFalse(manifest["warnings"])

    def test_separate_disciplines_keep_shared_world_frame(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            make_ifc(root / "a.ifc", offset_metres=1_000_000)
            make_ifc(root / "b.ifc", offset_metres=1_000_010)
            a = convert_model(root / "a.ifc", root / "a")
            b = convert_model(root / "b.ifc", root / "b")
            self.assertAlmostEqual(b["bounds"][0] - a["bounds"][0], 10)
            self.assertEqual(a["origin"], b["origin"])

    def test_reused_geometry_keeps_rotated_instance_placements(self):
        import ifcopenshell.geom

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            guid, level_id = make_ifc(root / "source.ifc")
            model = ifcopenshell.open(str(root / "source.ifc"))
            first = model.by_guid(guid)
            representation = first.Representation.Representations[0]
            first.Representation.Representations = [ifcopenshell.api.run("geometry.map_representation", model, representation=representation)]
            second = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcWall", name="Rotated instance")
            ifcopenshell.api.run("spatial.assign_container", model, products=[second], relating_structure=model.by_guid(level_id))
            mapped = ifcopenshell.api.run("geometry.map_representation", model, representation=representation)
            ifcopenshell.api.run("geometry.assign_representation", model, product=second, representation=mapped)
            placement = np.eye(4)
            placement[:3, :3] = [[0, -1, 0], [1, 0, 0], [0, 0, 1]]
            placement[:3, 3] = [1_000_010, -50, 6]
            ifcopenshell.api.run("geometry.edit_object_placement", model, product=second, matrix=placement, is_si=True)
            self.assertEqual(first.Representation.Representations[0].Items[0].MappingSource, mapped.Items[0].MappingSource)
            model.write(str(root / "source.ifc"))
            # Independent engine reference: placed world coordinates, no iterator.
            settings = ifcopenshell.geom.settings()
            settings.set("use-world-coords", True)
            expected = {}
            for product in (first, second):
                shape = ifcopenshell.geom.create_shape(settings, product)
                raw = shape.geometry.verts
                expected[product.GlobalId] = sorted(tuple(round(v, 6) for v in (raw[i], raw[i + 2], -raw[i + 1])) for i in range(0, len(raw), 3))
            manifest = convert_model(root / "source.ifc", root / "out")
            artifact = json.loads((root / "out" / manifest["artifactPath"]).read_text())
            self.assertEqual(len(artifact["objects"]), 2)
            for obj in artifact["objects"]:
                positions = obj["positions"]
                actual = sorted(tuple(round(v, 6) for v in positions[i:i + 3]) for i in range(0, len(positions), 3))
                self.assertEqual(actual, expected[obj["id"]])
                self.assertEqual(obj["levelId"], level_id)
            self.assertFalse(manifest["warnings"])

    def test_empty_ifc_is_not_published_as_ready_mesh(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            model = ifcopenshell.file(schema="IFC4"); model.write(str(root / "empty.ifc"))
            with self.assertRaisesRegex(ValueError, "saknar läsbar"):
                convert_model(root / "empty.ifc", root / "output")
            self.assertFalse((root / "output" / "model.mesh.json").exists())

    def test_opt_in_demo_has_real_mesh_and_is_labelled_demo(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = create_demo_model(directory)
            artifact = json.loads((Path(directory) / manifest["artifactPath"]).read_text())
            self.assertTrue(manifest["demo"])
            self.assertGreater(len(artifact["objects"]), 5)
            self.assertTrue(any(obj["type"] == "IfcPipeSegment" for obj in artifact["objects"]))


if __name__ == "__main__":
    unittest.main()
