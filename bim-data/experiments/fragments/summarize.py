"""Collect isolated converter results; does not read or write the app database."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ARTIFACTS = ROOT / ".runtime/fragments"
EXPERIMENT = ROOT / "bim-data/experiments/fragments"
KEYS = ["digital_hub-arc", "digital_hub-plumbing", "sixty5-arc", "sixty5-plumbing", "sixty5-ventilation"]
expected = {m["key"]: m for m in json.loads((ARTIFACTS / "expected.json").read_text())["models"]}
models = []
for key in KEYS:
    artifact = ARTIFACTS / f"{key}.frag"
    result = json.loads(Path(f"{artifact}.conversion.json").read_text())
    result["key"] = key
    result["input"] = str(Path(result["input"]).relative_to(ROOT))
    result["output"] = str(artifact.relative_to(ROOT))
    result["identityPath"] = f"{result['output']}.identity.json"
    result["logPath"] = str((EXPERIMENT / ".runtime" / f"{key}.log").relative_to(ROOT))
    result["diagnosticLogLines"] = [line for line in (ROOT / result["logPath"]).read_text().splitlines() if not line.startswith("{")]
    identity = json.loads(Path(f"{artifact}.identity.json").read_text())
    geometry_ids = set(identity["geometryLocalIds"])
    geometry_guids = {entry["guid"] for entry in identity["guidItems"] if entry["localId"] in geometry_ids}
    facit = expected[key]
    result["identityComparison"] = {
        "source": ".runtime/fragments/expected.json",
        "sourceSha256Matches": facit["sha256"] == result["inputSha256"],
        "representedIfcProducts": facit["representedCount"],
        "eligibleIfcProducts": len(facit["eligibleGuids"]),
        "geometryGuidCount": len(geometry_guids),
        "missingEligibleGuids": sorted(set(facit["eligibleGuids"]) - geometry_guids),
        "geometryGuidsOutsideEligible": sorted(geometry_guids - set(facit["eligibleGuids"])),
        "excludedRepresentedCountsByType": {kind: len(guids) for kind, guids in facit["importerExclusions"].items()},
        "missingGeometryDiagnosis": facit.get("fragmentsMissingDiagnosis", []),
    }
    models.append(result)

report = {
    "createdAt": datetime.now(timezone.utc).isoformat(),
    "scope": "Isolated local Node IFC-to-Fragments conversion, five original IFC files; no production integration or database writes.",
    "versions": models[0]["versions"],
    "versionSource": "Live npm registry metadata and exact installed package metadata, 2026-10-23; package-lock.json pins dependencies.",
    "converter": "bim-data/experiments/fragments/convert.mjs",
    "converterSha256": hashlib.sha256((EXPERIMENT / "convert.mjs").read_bytes()).hexdigest(),
    "packageLock": "bim-data/experiments/fragments/package-lock.json",
    "packageLockSha256": hashlib.sha256((EXPERIMENT / "package-lock.json").read_bytes()).hexdigest(),
    "method": {
        "execution": "One conversion process at a time on the target Mac; ordinary host load, one measured final conversion per file.",
        "conversionSeconds": "performance.now around importer.process: IFC parse, geometry, default attributes/relations, FlatBuffers and deflate. Excludes source hash, output write, inflate/identity inspection.",
        "cache": "Input SHA-256 is read immediately before timing, warming filesystem cache; these are not disk-cold timings.",
        "conversionPeakRssBytes": "Node resourceUsage.maxRSS times 1024, process-lifetime high water up to conversion completion, including imports/setup. Not JS heap or browser/GPU memory.",
        "processPeakRssBytes": "Process high water after artifact inflate and identity inspection.",
        "bytes": "All byte counts are bytes; decimal MB and binary GiB must be derived explicitly.",
        "properties": "Importer default semantic attributes/relations included; size is not geometry-only.",
        "coordinateFrame": "web-ifc Y-up with COORDINATE_TO_ORIGIN true; per-file coordination transform retained in fragment. Federation requires restoring common world coordinates.",
    },
    "libraryDefaultsVerifiedFromInstalledSource": {
        "geometryProcessSettings": {"threshold": 3000, "precision": 1000000, "normalPrecision": 10000000, "planePrecision": 1000, "faceThreshold": 0.6, "forceTransparentSpaces": True},
        "replaceStoreyElevation": True, "replaceSiteElevation": True,
        "doubleSidedMaterials": False, "includeMaterialProperties": False,
        "includeUniqueAttributes": False, "includeRelationNames": False,
    },
    "limitations": [
        "Conversion success does not establish full geometry correctness or production migration compatibility.",
        "Default importer exclusions differ from the current app: represented openings and distribution ports are excluded; spaces are included. Grid behavior depends on available triangulated geometry.",
        "Sixty5 architecture has five 10 mm walls independently triangulated by IfcOpenShell but absent from the converted geometry; two further wall records have zero IfcOpenShell triangles. Focused web-ifc diagnosis is separate.",
        "Browser load time, render memory, raycast, world bounds and repeated disposal must be assessed separately.",
    ],
    "sources": [
        "https://registry.npmjs.org/@thatopen%2ffragments/latest",
        "https://github.com/ThatOpen/engine_fragment/blob/main/packages/fragments/src/Importers/IfcImporter/node-example.ts",
        "https://github.com/ThatOpen/engine_fragment",
    ],
    "models": models,
}
target = ROOT / "bim-data/reports/fragments-conversion.json"
target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
print(str(target.relative_to(ROOT)))
for model in models:
    print(model["key"], model["status"], round(model["conversionSeconds"], 3), model["outputBytes"], model["fragment"]["geometryItemCount"], len(model["identityComparison"]["missingEligibleGuids"]))
