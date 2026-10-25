"""Verifiera Dental-korruption och hämta utgivarens separata MEP-discipliner.

Originalet repareras inte: 655 360 byte saknar belagt innehåll. Ersättnings-
disciplinerna är andra exporter av samma klinik, med egen revision och SHA.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import sys
import time
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "bim-main/backend"))
from workspace.models.parser import open_ifc

REVISION = "7ddf57a201f88a0c213d5322b02ed15e94a60a40"
UPSTREAM = "https://github.com/buildingsmart-community/Community-Sample-Test-Files"
SOURCE_FOLDER = "IFC%202.3.0.1%20(IFC%202x3)/Medical-Dental%20Clinic"
ORIGINAL = "raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/dental_clinic/mep.ifc"
ORIGINAL_SHA256 = "72bdbfeb104d044bcd1ae644f9a5c6e72fd7750c2fd15fe98de2c53a04850e8d"
FILES = [
    {"name": "Clinic_Electrical.ifc", "title": "Dental Clinic — El (buildingSMART)", "discipline": "E",
     "size": 6800204, "sha256": "70c436de1f1e8a860acfba61b68da1c9243d18dcbbddb98b88b550a642d95d32"},
    {"name": "Clinic_HVAC.ifc", "title": "Dental Clinic — Ventilation (buildingSMART)", "discipline": "V",
     "size": 26914597, "sha256": "39c88a79f48fbe56da86afb0fb3ebd188f8930df3df7dbfbd9ecaa535aaeab9b"},
    {"name": "Clinic_Plumbing.ifc", "title": "Dental Clinic — VS (buildingSMART)", "discipline": "VS",
     "size": 55834520, "sha256": "e662a8d0273694b745a313fc18ee8d4916db03453caa8f9d00d4d80b62bb6e23"},
]


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify(path, row):
    if path.stat().st_size != row["size"] or digest(path) != row["sha256"]:
        raise ValueError(f"Storlek/hash avviker från låst upstream: {path}")


def obtain(row, download=False):
    path = ROOT / "raw/buildingsmart-dental" / REVISION / row["name"]
    url = f"https://media.githubusercontent.com/media/buildingsmart-community/Community-Sample-Test-Files/{REVISION}/{SOURCE_FOLDER}/{row['name']}"
    if not path.exists():
        if not download:
            raise FileNotFoundError(f"{path}: kör med --download för att hämta låst original")
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".ifc.part")
        try:
            with urlopen(url, timeout=180) as source, temporary.open("wb") as target:
                shutil.copyfileobj(source, target)
            verify(temporary, row)
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)
    verify(path, row)
    return path, url


def inspect(path, convert=False):
    import ifcopenshell.geom
    import ifcopenshell.util.element
    import ifcopenshell.util.placement
    import ifcopenshell.util.unit
    import numpy as np

    started = time.monotonic()
    model, provenance = open_ifc(path)
    scale = ifcopenshell.util.unit.calculate_unit_scale(model)
    products = model.by_type("IfcProduct")
    geometric = [p for p in products if getattr(p, "Representation", None)]
    samples = []
    errors = []
    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)
    indices = sorted(set(round(i * (len(geometric) - 1) / 23) for i in range(24))) if geometric else []
    for index in indices:
        product = geometric[index]
        try:
            shape = ifcopenshell.geom.create_shape(settings, product)
            vertices = np.asarray(shape.geometry.verts).reshape(-1, 3)
            samples.append({"guid": product.GlobalId, "type": product.is_a(),
                            "boundsMetresZUp": [*vertices.min(axis=0).tolist(), *vertices.max(axis=0).tolist()],
                            "triangles": len(shape.geometry.faces) // 3})
        except Exception as exc:
            errors.append({"guid": product.GlobalId, "error": str(exc)[:300]})
    result = {"sourceProvenance": provenance, "schema": model.schema, "lengthUnitToMetres": scale,
              "projectIds": [p.GlobalId for p in model.by_type("IfcProject")],
              "buildingIds": [p.GlobalId for p in model.by_type("IfcBuilding")],
              "productCount": len(products), "representedProductCount": len(geometric),
              "productClasses": dict(Counter(p.is_a() for p in products)),
              "levels": [{"guid": p.GlobalId, "name": p.Name, "elevationMetres": float(p.Elevation or 0) * scale}
                         for p in model.by_type("IfcBuildingStorey")],
              "sampleGeometry": samples, "sampleErrors": errors}
    if samples:
        bounds = np.array([sample["boundsMetresZUp"] for sample in samples])
        result["sampleBoundsMetresZUp"] = [*bounds[:, :3].min(axis=0).tolist(), *bounds[:, 3:].max(axis=0).tolist()]
    del model
    if convert:
        from workspace.models.conversion import convert_model
        output = ROOT / "processed/ifc/dental-recovery" / path.stem
        manifest = convert_model(path, output)
        (output / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        result["conversion"] = {"objectCount": len(manifest["objects"]), "boundsMetresYUp": manifest["bounds"],
                                "warnings": manifest["warnings"], "artifact": str((output / manifest["artifactPath"]).relative_to(ROOT)),
                                "artifactSha256": digest(output / manifest["artifactPath"]),
                                "converter": manifest["converter"]}
    result["seconds"] = round(time.monotonic() - started, 2)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", help="Hämta endast saknade låsta original")
    parser.add_argument("--convert", action="store_true", help="Verifiera också hela appens meshkonvertering")
    parser.add_argument("--output", type=Path, default=ROOT / "reports/dental-mep-recovery.json")
    args = parser.parse_args()
    original = ROOT / ORIGINAL
    if digest(original) != ORIGINAL_SHA256:
        raise ValueError("Dental MEP-originalet har ändrats; utred ny källversion separat")
    raw = original.read_bytes()
    assert raw[7340032:7995392] == b"\0" * 655360 and raw.count(b"\0") == 655360
    try:
        open_ifc(original)
    except ValueError as exc:
        original_error = str(exc)
    else:
        raise ValueError("Korrupt original accepterades oväntat av parsern")
    report = {"status": "separate_source_exports_not_byte_repair", "checkedDate": "2026-10-23",
              "original": {"path": ORIGINAL, "sha256": ORIGINAL_SHA256, "size": len(raw),
                           "error": original_error, "nulRangeStart": 7340032, "nulRangeEndExclusive": 7995392,
                           "nulByteCount": 655360, "lastCompleteEntity": 73828, "nextCompleteEntity": 81428},
              "source": {"url": f"{UPSTREAM}/tree/{REVISION}/{SOURCE_FOLDER}", "revision": REVISION,
                         "attribution": "BSI (2020) Medical-Dental Test Files, buildingSMART International",
                         "license": "CC BY 4.0", "licenseEvidence": f"{UPSTREAM}/blob/{REVISION}/{SOURCE_FOLDER}/README.md"},
              "limitations": ["Andra exporter av samma klinik; inte identisk IFC-Bench-revision eller rekonstruerat MEP-original.",
                              "Utgivaren beskriver disciplinmodellerna som simulerade konsultmodeller kring en verklig anonymiserad klinik; inte verifierade relationshandlingar.",
                              "Gemensamma koordinater/enheter och provgeometri kontrolleras numeriskt; ingen visuell federationsverifiering.",
                              "Källans IFC-geometri bevisar inte projekteringskvalitet, byggd lösning eller fullständigt MEP-innehåll."],
              "models": []}
    del raw
    for row in FILES:
        path, url = obtain(row, args.download)
        report["models"].append({**row, "relativePath": str(path.relative_to(ROOT)), "downloadUrl": url,
                                 **inspect(path, args.convert)})
        print(json.dumps({"file": row["name"], "products": report["models"][-1]["productCount"],
                          "seconds": report["models"][-1]["seconds"]}), flush=True)
    report["existingReferences"] = []
    for name in ("arc.ifc", "str.ifc"):
        path = original.with_name(name)
        report["existingReferences"].append({"relativePath": str(path.relative_to(ROOT)), **inspect(path)})
    assert digest(original) == ORIGINAL_SHA256
    report["originalPreserved"] = True
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Rapport: {args.output}", flush=True)


if __name__ == "__main__":
    main()
