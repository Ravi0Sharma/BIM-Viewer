"""Kontrollera leveransens relationer, dataproveniens och lokala dokumentlänkar."""
import csv
import json
import re
from pathlib import Path
from urllib.parse import unquote

from download_data import ROOT, PROJECTS, digest, save_json


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


data = json.loads((ROOT / "sources.json").read_text())
manifest = read_csv(ROOT / "manifest.csv")
summary = json.loads((ROOT / "reports/validation-summary.json").read_text())
checks = []


def check(name, passed):
    checks.append({"check": name, "passed": bool(passed)})


check("Urval och full SHA", set(data["selection"]) == set(PROJECTS) and re.fullmatch(r"[0-9a-f]{40}", data["ifc_bench_revision"]))
check("Alla planerade original finns i manifestet", {r["relative_path"] for r in manifest} == {r["relative_path"] for r in data["planned_files"]})
check("Unika manifestvägar", len({r["relative_path"] for r in manifest}) == len(manifest))
check("Alla original stämmer i storlek/hash", all((ROOT / r["relative_path"]).stat().st_size == int(r["size_bytes"]) and digest(ROOT / r["relative_path"]) == r["sha256"] for r in manifest))
check("Registrerade käll-ID och rättigheter", all(r["source_id"] in {s["source_id"] for s in data["sources"]} and r["rights_status"] not in ("", "pending") for r in manifest))
actual_ifc = [p for p in (ROOT / "raw/ifc-bench").rglob("*.ifc")]
check("Endast tillåtna IFC-Bench-projekt", all(p.parent.name in PROJECTS and p.parent.parent.name == "projects" for p in actual_ifc))
check("Alla IFC har parse-resultat eller konkret fel", summary["ifc_files"] + sum(f["relative_path"].endswith(".ifc") for f in summary["failures"]) == sum(r["format"] == "ifc" for r in manifest))
base = ROOT / "raw/ifc-bench" / data["ifc_bench_revision"]
original = {r["id"]: r for r in read_csv(base / "questions/ifc-bench-v2.csv")}
selected = read_csv(ROOT / "processed/qa/selected_questions.csv")
check("Aktiva frågor exakt filtrerade, ID och originalfält bevarade", {r["id"] for r in selected} == {id for id, r in original.items() if r["project"] in PROJECTS} and all(all(r[key] == original[r["id"]][key] for key in original[r["id"]]) for r in selected))
check("Aktiva modellreferenser finns", all((ROOT / r["model_relative_path"]).is_file() for r in selected))
check("Projektholdout", all((r["our_split"] == "holdout") == (r["project"] == "duplex") for r in selected))
study = json.loads((ROOT / "processed/qa/ab/study.json").read_text())
check("A/B-fråge-/manifest-/granskningshash låsta", all(digest(ROOT / p) == study[k] for k, p in (
    ("questions_sha256", "processed/qa/ab/questions.jsonl"), ("manifest_sha256", "manifest.csv"), ("references_sha256", "processed/qa/reviewed_answers.csv"))))
cases = [json.loads(line) for line in (ROOT / "processed/qa/ab/questions.jsonl").read_text().splitlines()]
check("Körfrågor utan facit", all(not set(c) & {"ground_truth", "reference_answer", "answer", "expected"} for c in cases))
check("Alla A/B-frågor unika och räknade", len({c["case_id"] for c in cases}) == len(cases) == study["case_count"])
scales = json.loads((ROOT / "reports/skr-scale-checks.json").read_text())
check("Alla SKR-sidor har godkänt måttprov", len(scales) == sum(p["pages"] for p in summary["pdfs"] if "/se-skr/" in p["relative_path"]) and all(s["status"] == "verified_dimension_sample" for s in scales))
lengths = json.loads((ROOT / "reports/length-unit-evidence.json").read_text())
check("Längdenheter stöds av geometristickprov", len(lengths) == 9 and all(r["status"] == "sample_consistent" for r in lengths))
log = (ROOT / "reports/skip-check.log").read_text()
check("Offline skippade alla original", len([line for line in log.splitlines() if line.startswith("skipped_verified ")]) == len(manifest) and "failed" not in log)
check("Åtta scriptregressioner godkända", "Ran 8 tests" in (ROOT / "reports/script-tests.log").read_text() and "\nOK\n" in (ROOT / "reports/script-tests.log").read_text())

files = [ROOT / "README.md", ROOT / "ATTRIBUTION.md", *list((ROOT / "docs").rglob("*.md")), ROOT / "reports/validation-summary.md", ROOT / "reports/blocked-and-skipped.md"]
files += [ROOT.parent / "docs" / name for name in ("README.md", "decisions.md", "traceability.md", "dependencies.md", "development.md", "gotchas.md", "verification.md")]
files += [ROOT.parent / "AGENT_BIM_DATA.md"]
broken = []
links = 0
for file in files:
    content = re.sub(r"```.*?```", "", file.read_text(), flags=re.S)
    for match in re.finditer(r"\[[^\]]+\]\((<[^>]+>|[^)\n]+)\)", content):
        target = match.group(1).strip("<>")
        if re.match(r"[a-zA-Z]+:", target) or target.startswith("#"):
            continue
        local = unquote(target.split("#", 1)[0])
        if local:
            links += 1
            if not (file.parent / local).exists():
                broken.append({"file": str(file.relative_to(ROOT.parent)), "target": target})
check("Lokala dokumentlänkar finns", not broken)
decisions = (ROOT.parent / "docs/decisions.md").read_text()
check("Unikt leveransbeslut", len(re.findall(r"^\*\*D-053\s", decisions, re.M)) == 1)
result = dict(checks=checks, passed=sum(c["passed"] for c in checks), total=len(checks), local_links_checked=links, broken_links=broken,
    note="Känt IFC-parserfel är korrekt redovisat; godkända leveranskontroller innebär inte att alla filer/appkrav fungerar.")
save_json(ROOT / "reports/delivery-checks.json", result)
print(json.dumps(result, ensure_ascii=False))
if not all(c["passed"] for c in checks):
    raise SystemExit(1)
