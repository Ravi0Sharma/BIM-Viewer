"""IFC -> xeokit mesh JSON. Geometry is metres, Y-up, in one shared frame.

IfcOpenShell applies IFC placements and converts source length units once. The
only additional transform is (x, y, z) -> (x, z, -y). No independent model origin
is subtracted: discipline files with matching IFC placements remain aligned.
IfcMapConversion/CRS reprojection is deliberately not inferred here.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any
import json
import math

from workspace.models.index import build_ifc_index
from workspace.models.parser import open_ifc

IDENTITY = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]
SOURCE_TO_VIEWER = [1, 0, 0, 0, 0, 0, -1, 0, 0, 1, 0, 0, 0, 0, 0, 1]


def _normals(positions: list[float], indices: list[int]) -> list[float]:
    normals = [0.0] * len(positions)
    for i in range(0, len(indices), 3):
        a, b, c = (indices[i + j] * 3 for j in range(3))
        u = [positions[b + j] - positions[a + j] for j in range(3)]
        v = [positions[c + j] - positions[a + j] for j in range(3)]
        n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
        for vertex in (a, b, c):
            for axis in range(3):
                normals[vertex + axis] += n[axis]
    for i in range(0, len(normals), 3):
        length = math.sqrt(sum(value * value for value in normals[i:i + 3]))
        if length:
            normals[i:i + 3] = [value / length for value in normals[i:i + 3]]
    return normals


def _safe_json(value: Any) -> Any:
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {str(key): _safe_json(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_safe_json(item) for item in value]
    return str(value)


def _write(output_dir: str | Path, objects: list[dict], levels: list[dict], warnings: list[str], **extra: Any) -> dict:
    if not objects:
        raise ValueError("IFC-filen saknar läsbar triangulerad 3D-geometri.")
    bounds = [math.inf, math.inf, math.inf, -math.inf, -math.inf, -math.inf]
    for obj in objects:
        for i in range(0, len(obj["positions"]), 3):
            for axis in range(3):
                value = obj["positions"][i + axis]
                if not math.isfinite(value):
                    raise ValueError("Modellgeometrin innehåller ogiltiga koordinater.")
                bounds[axis] = min(bounds[axis], value)
                bounds[axis + 3] = max(bounds[axis + 3], value)
    metadata = {"schemaVersion": 1, "format": "mesh-json", "units": "metres", "axes": "Y_UP",
                "origin": [0, 0, 0], "modelToBuilding": IDENTITY, "sourceToViewer": SOURCE_TO_VIEWER,
                "coordinateFrame": "ifc-engineering-y-up", "bounds": bounds,
                "levels": levels, "warnings": warnings, **extra}
    artifact = {**metadata, "objects": objects}
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    artifact_path = target / "model.mesh.json"
    temporary = target / "model.mesh.json.tmp"
    temporary.write_text(json.dumps(artifact, ensure_ascii=False, allow_nan=False, separators=(",", ":")), encoding="utf-8")
    temporary.replace(artifact_path)
    return {**metadata, "artifactPath": artifact_path.name,
            "objects": [{key: value for key, value in obj.items()
                         if key not in {"positions", "normals", "indices", "matrix", "color", "opacity"}}
                        for obj in objects]}


def convert_model(source_path: str | Path, output_dir: str | Path) -> dict:
    """Convert a real IFC; fail explicitly when no usable mesh can be produced."""
    import ifcopenshell
    import ifcopenshell.geom
    import ifcopenshell.util.element
    import ifcopenshell.util.shape
    import ifcopenshell.util.unit
    import numpy as np

    source = Path(source_path)
    if not source.is_file():
        raise FileNotFoundError(source)
    model, source_provenance = open_ifc(source)
    settings = ifcopenshell.geom.settings()
    # Local geometry lets the iterator reuse repeated IFC representations.
    # Apply each instance's metre-based placement below, then rotate Y-up once.
    settings.set("use-world-coords", False)
    settings.set("convert-back-units", False)
    settings.set("apply-default-materials", True)
    unit_scale = ifcopenshell.util.unit.calculate_unit_scale(model)
    levels = [{"id": item.GlobalId, "name": item.Name or "Våningsplan",
               "elevation": float(item.Elevation or 0) * unit_scale}
              for item in model.by_type("IfcBuildingStorey")]
    objects: list[dict] = []
    warnings: list[str] = []
    products = [p for p in model.by_type("IfcProduct") if getattr(p, "Representation", None)]
    seen: set[int] = set()

    def append_shape(shape):
        product = model.by_id(shape.id)
        seen.add(product.id())
        try:
            geometry = shape.geometry
            raw = geometry.verts
            indices = list(geometry.faces)
            if len(raw) < 9 or not indices:
                warnings.append(f"{product.GlobalId} ({product.is_a()}): Ingen triangulerad 3D-geometri.")
                return
            placement = ifcopenshell.util.shape.get_shape_matrix(shape)
            world = np.asarray(raw).reshape(-1, 3) @ placement[:3, :3].T + placement[:3, 3]
            viewer = world[:, [0, 2, 1]].copy()
            viewer[:, 2] *= -1
            positions = viewer.ravel().tolist()
            container = ifcopenshell.util.element.get_container(product)
            while container and not container.is_a("IfcBuildingStorey"):
                container = ifcopenshell.util.element.get_aggregate(container)
            color = [0.72, 0.77, 0.78]
            opacity = 1.0
            materials = geometry.materials
            if materials:
                material = materials[0]
                diffuse = getattr(material, "diffuse", None)
                if diffuse is not None:
                    color = [max(0.0, min(1.0, float(diffuse.r()))),
                             max(0.0, min(1.0, float(diffuse.g()))),
                             max(0.0, min(1.0, float(diffuse.b())))]
                transparency = getattr(material, "transparency", 0.0)
                if transparency is not None and math.isfinite(float(transparency)):
                    opacity = max(0.05, min(1.0, 1.0 - float(transparency)))
            objects.append({"id": product.GlobalId, "globalId": product.GlobalId,
                            "name": product.Name or product.is_a(), "type": product.is_a(),
                            "levelId": container.GlobalId if container else None,
                            "properties": _safe_json(ifcopenshell.util.element.get_psets(product)),
                            "positions": positions, "normals": _normals(positions, indices),
                            "indices": indices, "matrix": IDENTITY, "color": color, "opacity": opacity})
        except Exception as exc:
            warnings.append(f"{product.GlobalId} ({product.is_a()}): {str(exc)[:300]}")
    if products:
        iterator = ifcopenshell.geom.iterator(settings, model, 2, include=products)
        if iterator.initialize():
            while True:
                append_shape(iterator.get())
                if not iterator.next():
                    break
        for product in products:
            if product.id() not in seen:
                warnings.append(f"{product.GlobalId} ({product.is_a()}): Ingen läsbar triangulerad 3D-geometri från IFC-iteratorn.")
    if model.schema != "IFC2X3" and model.by_type("IfcMapConversion"):
        warnings.append("IFC MapConversion finns. Ingen CRS-projektion har applicerats; gemensam IFC engineering frame används.")
    index = build_ifc_index(model)
    manifest = _write(output_dir, objects, levels, warnings, sourceSchema=model.schema,
                      sourceLengthUnitToMetres=unit_scale, converter="ifcopenshell-iterator-mesh-v2",
                      sourceProvenance=source_provenance)
    # Semantic data belongs to the immutable generation manifest, not the large
    # geometry download. Products without geometry remain searchable here.
    return {**manifest, "semanticIndex": index}


def create_demo_model(output_dir: str | Path) -> dict:
    """Explicit synthetic building for the opt-in demo, never an IFC import result."""
    objects: list[dict] = []

    def box(identity: str, name: str, center: list[float], size: list[float], color: list[float], kind: str = "IfcWall") -> None:
        positions = [value for x, y, z in [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
                                           (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]
                     for value in (center[0] + x * size[0] / 2, center[1] + y * size[1] / 2, center[2] + z * size[2] / 2)]
        indices = [0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7, 0, 1, 5, 0, 5, 4,
                   3, 7, 6, 3, 6, 2, 0, 4, 7, 0, 7, 3, 1, 2, 6, 1, 6, 5]
        objects.append({"id": identity, "name": name, "type": kind, "levelId": "demo-level-0",
                        "properties": {"Demo": {"Source": "Syntetisk demomodell", "Disciplin": "Arkitektur"}},
                        "positions": positions, "indices": indices, "normals": _normals(positions, indices),
                        "matrix": IDENTITY, "color": color, "opacity": 1})

    box("demo-slab", "Bottenplatta", [0, -.15, 0], [22, .3, 13], [.77, .77, .72], "IfcSlab")
    for i, x in enumerate([-10, -3, 4, 10]):
        box(f"demo-wall-{i}", f"Vägg {i + 1}", [x, 1.6, -1.5], [.22, 3.2, 9], [.84, .86, .85])
    box("demo-wall-north", "Yttervägg norr", [0, 1.6, -6], [20, 3.2, .22], [.85, .86, .84])
    for i, x in enumerate([-7, 0, 7]):
        box(f"demo-unit-{i}", f"Teknikenhet {i + 1}", [x, .9, -3.5], [2, 1.8, 2], [.68, .74, .77], "IfcBuildingElementProxy")
    # Triangulated cylindrical drainage pipe, running along x.
    positions = []
    for x in (-10.0, 10.0):
        for i in range(16):
            angle = i * math.tau / 16
            positions.extend([x, .35 + .13 * math.cos(angle), 4 + .13 * math.sin(angle)])
    indices = []
    for i in range(16):
        j = (i + 1) % 16
        indices.extend([i, j, i + 16, j, j + 16, i + 16])
    objects.append({"id": "demo-drain-01", "name": "Avloppsledning D-01", "type": "IfcPipeSegment",
                    "levelId": "demo-level-0", "properties": {"Demo": {"Source": "Syntetisk demomodell", "Disciplin": "VS/VA"}},
                    "positions": positions, "indices": indices, "normals": _normals(positions, indices),
                    "matrix": IDENTITY, "color": [.13, .48, .65], "opacity": 1})
    return _write(output_dir, objects, [{"id": "demo-level-0", "name": "Entréplan", "elevation": 0}], [],
                  demo=True, converter="synthetic-demo-v1")
