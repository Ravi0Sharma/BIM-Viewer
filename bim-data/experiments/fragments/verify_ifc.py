"""Independent IFC GUID inventory and sampled world geometry; no database access.

Run with bim-main/backend/.venv/bin/python. Geometry uses create_shape with world
coordinates, independently of the application's local-geometry iterator.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "bim-data"
DEFAULT_OUTPUT = ROOT / ".runtime/fragments/expected.json"
KEYS = ["digital_hub-arc", "digital_hub-plumbing", "sixty5-arc",
        "sixty5-plumbing", "sixty5-ventilation"]
# Inspected @thatopen/fragments 3.6.0 importer element table, not IFC validity.
EXCLUDED_TYPES = {"IfcOpeningElement", "IfcDistributionPort"}


def read_report(name):
    return json.loads((DATA / "reports" / name).read_text())


def model_truth(key):
    import ifcopenshell
    import ifcopenshell.geom
    import ifcopenshell.util.unit
    import numpy as np

    started = time.monotonic()
    row = next(r for r in read_report("workspace-import.json")["files"]
               if f'{r["source_id"]}-{Path(r["relative_path"]).stem}' == key)
    path = DATA / row["relative_path"]
    with path.open("rb") as handle:
        digest = hashlib.file_digest(handle, "sha256").hexdigest()
    if digest != row["sha256"]:
        raise ValueError(f"Original hash mismatch: {key}")
    model = ifcopenshell.open(str(path))
    products = model.by_type("IfcProduct")
    represented = sorted((p for p in products if getattr(p, "Representation", None)),
                         key=lambda p: p.GlobalId)
    by_type = {}
    for product in represented:
        by_type.setdefault(product.is_a(), []).append(product.GlobalId)
    guids = [p.GlobalId for p in represented]
    if len(guids) != len(set(guids)):
        raise ValueError(f"Duplicate represented-product GUIDs: {key}")
    eligible = [p for p in represented if p.is_a() not in EXCLUDED_TYPES]
    # Type variety first, then evenly spaced selections in GUID order. This is
    # a bounded sample, never a full-model triangulation or completeness proof.
    preferred = ["IfcWall", "IfcWallStandardCase", "IfcSlab", "IfcDoor", "IfcWindow",
                 "IfcPipeSegment", "IfcPipeFitting", "IfcDuctSegment", "IfcDuctFitting"]
    candidates = []
    for kind in preferred:
        group = [p for p in eligible if p.is_a() == kind]
        if group:
            candidates.append(group[len(group) // 2])
    if eligible:
        candidates.extend(eligible[round(i * (len(eligible) - 1) / 15)] for i in range(16))
    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)
    settings.set("convert-back-units", False)
    samples, failures, attempted = [], [], set()
    for product in candidates:
        if product.id() in attempted:
            continue
        attempted.add(product.id())
        try:
            shape = ifcopenshell.geom.create_shape(settings, product)
            xyz = np.asarray(shape.geometry.verts).reshape(-1, 3)
            if len(xyz) < 3 or not shape.geometry.faces:
                raise ValueError("No triangulated geometry")
            viewer = xyz[:, [0, 2, 1]].copy()
            viewer[:, 2] *= -1
            bounds = np.concatenate((viewer.min(axis=0), viewer.max(axis=0))).tolist()
            if not all(np.isfinite(bounds)):
                raise ValueError("Non-finite geometry")
            samples.append({"guid": product.GlobalId, "expressId": product.id(),
                            "type": product.is_a(), "bounds": bounds,
                            "vertices": len(xyz), "triangles": len(shape.geometry.faces) // 3})
        except Exception as exc:
            failures.append({"guid": product.GlobalId, "type": product.is_a(),
                             "error": str(exc)[:300]})
        if len(samples) == 8 or len(attempted) == 16:
            break
    history = next(r for r in read_report("chat-real-models.json")["models"]
                   if r["versionId"] == row["version_id"])
    current = next(r for r in read_report("all-index-verification.json")["models"]
                   if r["versionId"] == row["version_id"])
    return {"key": key, "sourceId": row["source_id"], "discipline": path.stem,
            "title": row["title"], "path": str(path.relative_to(ROOT)), "sha256": digest,
            "versionId": row["version_id"], "generationId": current["generationId"],
            "generationSource": "bim-data/reports/all-index-verification.json (2026-10-23 snapshot)",
            "schema": model.schema, "lengthUnitToMetres": ifcopenshell.util.unit.calculate_unit_scale(model),
            "allProductCount": len(products), "allProductsByType": dict(Counter(p.is_a() for p in products)),
            "representedCount": len(represented), "representedGuids": guids,
            "representedByType": by_type, "eligibleGuids": [p.GlobalId for p in eligible],
            "importerExclusions": {kind: by_type.get(kind, []) for kind in sorted(EXCLUDED_TYPES)},
            "gridGuids": by_type.get("IfcGrid", []),
            "eligibleCount": len(eligible), "samples": samples, "sampleFailures": failures,
            "sampleAttempts": len(attempted), "historicalConvertedCount": history["convertedObjects"],
            "historicalConvertedCountSource": "bim-data/reports/chat-real-models.json (2026-10-22)",
            "representedMinusHistoricalConvertedCount": len(represented) - history["convertedObjects"],
            "seconds": round(time.monotonic() - started, 3)}


def compare(expected, actual, tolerance):
    rows = []
    for observed in actual["models"]:
        truth = next(m for m in expected["models"] if m["key"] == observed["key"])
        guids = observed["guids"]
        got = set(guids)
        represented = set(truth["representedGuids"])
        eligible = set(truth["eligibleGuids"])
        observed_samples = {s["guid"]: s for s in observed.get("samples", [])}
        identity_checks = {field: observed.get(field) == truth.get(field)
                           for field in ("versionId", "generationId")}
        identity_checks["originalSha256"] = observed.get("originalSha256") == truth.get("sha256")
        bounds = []
        for sample in truth["samples"]:
            item = observed_samples.get(sample["guid"])
            delta = (max(abs(a - b) for a, b in zip(sample["bounds"], item["bounds"]))
                     if item and len(item.get("bounds", [])) == 6 else None)
            bounds.append({"guid": sample["guid"], "maxDeltaMetres": delta,
                           "passed": delta is not None and delta <= tolerance})
        missing, extra = sorted(eligible - got), sorted(got - represented)
        rows.append({"key": truth["key"], "observedCount": len(guids),
                     "identityChecks": identity_checks,
                     "duplicateGuids": sorted(g for g, n in Counter(guids).items() if n > 1),
                     "missingEligibleGuids": missing, "extraUnknownGuids": extra,
                     "includedExcludedGuids": sorted(got & (represented - eligible)),
                     "sampleBounds": bounds,
                     "passed": not missing and not extra and len(got) == len(guids)
                     and all(identity_checks.values())
                     and len(bounds) > 0 and all(b["passed"] for b in bounds)})
    return {"toleranceMetres": tolerance, "models": rows,
            "unobservedModels": sorted({m["key"] for m in expected["models"]} - {m["key"] for m in rows}),
            "passed": bool(rows) and all(m["passed"] for m in rows),
            "limitation": "Represented eligibility does not prove triangulability; missing items require investigation."}


def diagnose_missing(expected, identity_path):
    """Triangulate at most eight missing identities, leaving the full mesh untouched."""
    import ifcopenshell
    import ifcopenshell.geom
    import numpy as np

    key = identity_path.name.removesuffix(".frag.identity.json")
    truth = next(m for m in expected["models"] if m["key"] == key)
    identity = json.loads(identity_path.read_text())
    geometry_ids = set(identity["geometryLocalIds"])
    got = {r["guid"] for r in identity["guidItems"] if r["localId"] in geometry_ids}
    missing = sorted(set(truth["eligibleGuids"]) - got)
    model = ifcopenshell.open(str(ROOT / truth["path"]))
    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)
    settings.set("convert-back-units", False)
    diagnosis = []
    for guid in missing[:8]:
        product = model.by_guid(guid)
        row = {"guid": guid, "type": product.is_a()}
        try:
            shape = ifcopenshell.geom.create_shape(settings, product)
            xyz = np.asarray(shape.geometry.verts).reshape(-1, 3)
            row.update(vertices=len(xyz), triangles=len(shape.geometry.faces) // 3)
            if len(xyz):
                xyz = xyz[:, [0, 2, 1]].copy()
                xyz[:, 2] *= -1
                row["bounds"] = np.concatenate((xyz.min(axis=0), xyz.max(axis=0))).tolist()
        except Exception as exc:
            row["error"] = str(exc)[:300]
        diagnosis.append(row)
    truth["fragmentsMissingDiagnosis"] = diagnosis
    truth["fragmentsMissingDiagnosisSource"] = str(identity_path)
    truth["fragmentsMissingDiagnosisRemaining"] = max(0, len(missing) - len(diagnosis))
    return expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--model", action="append", choices=KEYS)
    parser.add_argument("--compare", type=Path, help="Browser JSON: models[{key,guids,samples:[{guid,bounds}]}]")
    parser.add_argument("--comparison-output", type=Path)
    parser.add_argument("--diagnose-identity", type=Path, help="Independently triangulate up to eight missing eligible sidecar GUIDs")
    parser.add_argument("--tolerance", type=float, default=0.01)
    parser.add_argument("--child", choices=KEYS, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.child:
        print(json.dumps(model_truth(args.child), allow_nan=False))
        return
    if args.diagnose_identity:
        result = diagnose_missing(json.loads(args.output.read_text()), args.diagnose_identity)
        target = args.output
    elif args.compare:
        result = compare(json.loads(args.output.read_text()), json.loads(args.compare.read_text()), args.tolerance)
        target = args.comparison_output or args.compare.with_name(args.compare.stem + "-comparison.json")
    else:
        result = {"createdAt": datetime.now(timezone.utc).isoformat(),
                  "coordinateFrame": "ifc-engineering-y-up", "units": "metres",
                  "sourceToViewer": "(x,y,z) -> (x,z,-y); no recentering or CRS projection",
                  "exclusionSource": "@thatopen/fragments 3.6.0 importer source: IfcOpeningElement and IfcDistributionPort absent; IfcSpace included. IfcGrid remains eligible; separate grid data does not prove absence of triangulated geometry.",
                  "limitation": "Full represented GUID inventory; only up to eight independently triangulated samples per model. IfcOpenShell is a reference pipeline, not certified physical truth; boolean disagreements need source review. Eligible GUIDs may lack renderable triangles. Historical converter count is not current live inventory.",
                  "models": []}
        for key in args.model or KEYS:
            # Native IFC allocations are released by process exit before next model.
            child = subprocess.run([sys.executable, __file__, "--child", key], text=True,
                                   capture_output=True, check=True)
            row = json.loads(child.stdout)
            result["models"].append(row)
            print(json.dumps({k: row[k] for k in ("key", "representedCount", "eligibleCount", "seconds")}), flush=True)
        target = args.output
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    print(target)
    if args.compare and not result["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
