"""Export six bounded IfcOpenShell meshes for a Fragments bridge feasibility test.

Run using bim-main/backend/.venv/bin/python; no app/database writes.
"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import time

import ifcopenshell
import ifcopenshell.geom
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / ".runtime/fragments"
expected = json.loads((OUT / "expected.json").read_text())
targets = {"sixty5-arc": [326744, 320954, 322884, 325788, 114012], "digital_hub-plumbing": [122902]}
meshes = []
started = time.monotonic()
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)
settings.set("convert-back-units", False)
for key, ids in targets.items():
    truth = next(m for m in expected["models"] if m["key"] == key)
    path = ROOT / truth["path"]
    with path.open("rb") as handle:
        digest = hashlib.file_digest(handle, "sha256").hexdigest()
    if digest != truth["sha256"]:
        raise ValueError(f"Source hash mismatch: {key}")
    model = ifcopenshell.open(str(path))
    for express_id in ids:
        product = model.by_id(express_id)
        shape = ifcopenshell.geom.create_shape(settings, product)
        xyz = np.asarray(shape.geometry.verts, dtype=np.float64).reshape(-1, 3)
        indices = np.asarray(shape.geometry.faces, dtype=np.uint32)
        if len(xyz) < 3 or len(indices) < 3:
            raise ValueError(f"No triangles: {key} #{express_id}")
        world = xyz[:, [0, 2, 1]].copy()
        world[:, 2] *= -1
        bounds = np.concatenate((world.min(axis=0), world.max(axis=0)))
        center = (bounds[:3] + bounds[3:]) / 2
        meshes.append({
            "sourceKey": key, "sourcePath": truth["path"], "originalSha256": digest,
            "versionId": truth["versionId"], "generationId": truth["generationId"],
            "guid": product.GlobalId, "expressId": express_id, "category": product.is_a().upper(),
            "name": product.Name, "bounds": bounds.tolist(), "center": center.tolist(),
            "positions": (world - center).reshape(-1).tolist(), "indices": indices.tolist(),
            "vertexCount": len(world), "triangleCount": len(indices) // 3,
            "worldPositionSha256": hashlib.sha256(world.tobytes()).hexdigest(),
            "triangleIndexSha256": hashlib.sha256(indices.tobytes()).hexdigest(),
        })
    del model
mesh_path = OUT / "bridge-meshes.json"
mesh_path.write_text(json.dumps({"items": meshes}))
report = {
    "createdAt": datetime.now(timezone.utc).isoformat(), "seconds": time.monotonic() - started,
    "ifcopenshellVersion": ifcopenshell.version, "coordinateFrame": "IFC engineering Y-up metres; (x,y,z)->(x,z,-y)",
    "method": "Six create_shape(use-world-coords=true) meshes, local positions centered before Float32 conversion; no web-ifc geometry.",
    "items": [{k: v for k, v in row.items() if k not in {"positions", "indices"}} for row in meshes],
}
(OUT / "bridge-expected.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps({"items": len(meshes), "seconds": report["seconds"], "meshBytes": mesh_path.stat().st_size}))
