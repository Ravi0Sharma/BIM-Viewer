"""Oberoende geometristickprov för DigitalHubs lagrade längdenhet."""
import json
from pathlib import Path

import ifcopenshell
import ifcopenshell.geom
import numpy as np

from download_data import ROOT, save_json

revision = json.loads((ROOT / "sources.json").read_text())["ifc_bench_revision"]
results = []
for name, kind in (("heating", "IfcPipeSegment"), ("plumbing", "IfcPipeSegment"), ("ventilation", "IfcDuctSegment")):
    folder = ROOT / "processed/ifc/digital_hub"
    rows = [json.loads(line) for line in (folder / f"{name}.objects.jsonl").open()]
    scale = json.loads((folder / f"{name}.json").read_text())["length_unit_to_metres"]
    candidates = sorted((r for r in rows if r["type"] == kind), key=lambda r: r["properties"].get("Abmessungen", {}).get("Länge", 0), reverse=True)[:3]
    model = ifcopenshell.open(str(ROOT / "raw/ifc-bench" / revision / "projects/digital_hub" / f"{name}.ifc"))
    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)
    settings.set("convert-back-units", False)
    for row in candidates:
        entity = model.by_guid(row["global_id"])
        shape = ifcopenshell.geom.create_shape(settings, entity)
        vertices = np.array(shape.geometry.verts).reshape((-1, 3))
        centred = vertices - vertices.mean(axis=0)
        _, _, axes = np.linalg.svd(centred, full_matrices=False)
        projection = centred @ axes[0]
        length = float(projection.max() - projection.min())
        stored = row["properties"]["Abmessungen"]["Länge"]
        expected = stored * scale
        error = abs(length - expected) / expected
        results.append(dict(model=name, global_id=row["global_id"], property_path="Abmessungen.Länge", stored_value=stored,
            length_unit_to_metres=scale, stored_metres=expected, geometry_axis_length_metres=length, relative_error=error,
            status="sample_consistent" if error < .01 else "needs_review",
            method="Längsta tre raka segment: första PCA-axelns spann på world-geometri i meter; 1 % tolerans, inte total geometrisk mängdning."))
save_json(ROOT / "reports/length-unit-evidence.json", results)
print(json.dumps({"samples": len(results), "consistent": sum(r["status"] == "sample_consistent" for r in results), "max_relative_error": max(r["relative_error"] for r in results)}))
if any(r["status"] != "sample_consistent" for r in results):
    raise SystemExit(1)
