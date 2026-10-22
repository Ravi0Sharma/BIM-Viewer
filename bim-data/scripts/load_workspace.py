"""Importera verifierade original till lokala Byggblick, med separata källprojekt."""
import argparse
import csv
import json
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports/workspace-import.json"
PROJECT_NAMES = {
    "digital_hub": "01 · DigitalHub — arkitektur, ventilation och VS",
    "duplex": "02 · Duplex — liten referensmodell",
    "skr-new": "03 · SKR — nybyggnad, ritningsexempel",
    "skr-extension": "04 · SKR — tillbyggnad, ritningsexempel",
    "ovk-ekero": "05 · Stenhamraskolan — OVK 2020",
    "ovk-malung": "06 · Malung-Sälen — OVK 2017, skannad",
    "dental_clinic": "08 · Dental Clinic — rum och dörrar",
    "sixty5": "09 · Sixty5 — stort flerbostadsprojekt",
}
DISCIPLINES = {"Architecture": "A", "Structural": "K", "MEP-Ventilation": "V", "Ventilation": "V", "MEP-Heating": "VS", "MEP-Plumbing": "VS", "Plumbing": "VS", "Electrical": "E", "Facade": "Fasad", "Kitchen": "Kök", "MEP": "MEP"}
LABELS = {"arc": "Arkitektur", "str": "Konstruktion", "mep": "Installationer", "heating": "Värme", "plumbing": "Vatten och avlopp", "ventilation": "Ventilation", "electrical": "El", "facade": "Fasad", "kitchen": "Kök",
          "nybyggnad_plan": "Nybyggnad — entréplan och övre plan", "nybyggnad_fasad": "Nybyggnad — fasader", "nybyggnad_sektion": "Nybyggnad — sektion A–A", "tillbyggnad_plan": "Tillbyggnad — entréplan och takterrass",
          "stenhamraskolan_hus_b_2020": "OVK — Stenhamraskolan hus B, 2020", "malung_salen_2017": "OVK — Malung-Sälen, 2017 (skannad, OCR saknas)"}


def save(report):
    tmp = REPORT.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    tmp.replace(REPORT)


def group_for(row):
    sid = row["source_id"]
    stem = Path(row["relative_path"]).stem
    if sid in ("digital_hub", "duplex", "dental_clinic", "sixty5"):
        return sid, PROJECT_NAMES[sid]
    if sid == "se-skr":
        key = "skr-extension" if stem.startswith("tillbyggnad") else "skr-new"
        return key, PROJECT_NAMES[key]
    if sid == "se-ovk":
        key = "ovk-ekero" if stem.startswith("stenhamra") else "ovk-malung"
        return key, PROJECT_NAMES[key]
    if sid == "se-ltu":
        return "ltu:" + stem, "07 · LTU — " + stem + " (enskild byggnadsdel)"
    raise ValueError(sid)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--status", action="store_true", help="Uppdatera importstatus utan nya uppladdningar")
    args = parser.parse_args()
    report = json.loads(REPORT.read_text()) if REPORT.exists() else {"base_url": args.base_url, "buildings": {}, "files": [], "skipped": [], "started_at": time.time()}
    if report["base_url"] != args.base_url:
        raise ValueError("Rapporten tillhör en annan server")
    with httpx.Client(base_url=args.base_url, timeout=1800) as client:
        client.get("/status").raise_for_status()
        if not args.status:
            rows = list(csv.DictReader((ROOT / "manifest.csv").open(encoding="utf-8")))
            selected = []
            for row in rows:
                if row["format"] not in ("ifc", "pdf"):
                    continue
                if row["validation_status"] == "failed" or row["validation_status"] == "parsed_property_definition":
                    report["skipped"].append({"relative_path": row["relative_path"], "reason": row["validation_status"]})
                    continue
                selected.append(row)
            # Små kompletta användningsfall först, stora discipliner sist.
            order = {"digital_hub": 0, "duplex": 1, "se-skr": 2, "se-ovk": 3, "se-ltu": 4, "dental_clinic": 5, "sixty5": 6}
            selected.sort(key=lambda r: (order[r["source_id"]], Path(r["relative_path"]).name != "arc.ifc", int(r["size_bytes"])))
            for row in selected:
                if any(f["relative_path"] == row["relative_path"] and f["sha256"] == row["sha256"] for f in report["files"]):
                    continue
                group, name = group_for(row)
                if group not in report["buildings"]:
                    response = client.post("/api/v1/buildings", json={"name": name, "levels": []})
                    response.raise_for_status()
                    report["buildings"][group] = response.json()
                    save(report)
                building_id = report["buildings"][group]["id"]
                path = ROOT / row["relative_path"]
                label = LABELS.get(path.stem, path.stem)
                if row["source_id"] == "sixty5" and path.stem == "plumbing":
                    label = "Rör/VS"
                if row["source_id"] in ("digital_hub", "duplex", "dental_clinic", "sixty5"):
                    label = row["source_id"].replace("_", " ").title() + " — " + label
                is_model = row["format"] == "ifc"
                form = {"title": label, "revision": "IFC-Bench " + row["revision"][:12] if row["project_id"] else row["revision"],
                        "discipline": DISCIPLINES.get(row["discipline"], "Återbruk" if row["source_id"] == "se-ltu" else "A" if row["source_id"] == "se-skr" else "V")}
                if not is_model:
                    form["kind"] = "drawing" if row["source_id"] == "se-skr" else "report"
                with path.open("rb") as stream:
                    response = client.post(f"/api/v1/buildings/{building_id}/{'models' if is_model else 'documents'}", data=form,
                        files={"file": (path.name, stream, "application/octet-stream" if is_model else "application/pdf")})
                response.raise_for_status()
                result = response.json()
                report["files"].append({"relative_path": row["relative_path"], "sha256": row["sha256"], "source_id": row["source_id"], "building_id": building_id,
                    "title": label, "document_id": result["document"]["id"], "version_id": result["versionId"], "job_id": result["jobId"], "status": "queued"})
                save(report)
                print("UPLOADED", label, flush=True)
        for group, building in report["buildings"].items():
            response = client.get(f"/api/v1/buildings/{building['id']}/workspace")
            response.raise_for_status()
            workspace = response.json()
            versions = {v["id"]: v for d in workspace["models"] + workspace["documents"] for v in d["versions"]}
            jobs = {j["id"]: j for j in workspace["jobs"]}
            for file in report["files"]:
                if file["building_id"] == building["id"]:
                    version = versions[file["version_id"]]
                    file["job"] = jobs.get(file["job_id"])
                    file["version_status"] = version["status"]
                    file["index_status"] = version["indexStatus"]
                    job_status = (file["job"] or {}).get("status")
                    file["status"] = {"queued": "queued", "running": "processing"}.get(job_status, version["status"])
                    file["imported_sha256"] = version["sha256"]
                    if version["sha256"] != file["sha256"]:
                        raise ValueError("Importerad originalhash avviker")
        report["updated_at"] = time.time()
        save(report)
        lines = ["# Import till Byggblick", "", f"{len(report['files'])} original i {len(report['buildings'])} källseparerade arbetsytor. Ursprunglig SHA-256 matchar appens versionshash för samtliga kontrollerade filer.", "", "| Underlag | Status |", "| --- | --- |"]
        for file in report["files"]:
            lines.append(f"| {file['title']} | {file['status']} |")
        lines += ["", "## Överhoppat", ""]
        lines += [f"- `{s['relative_path']}`: {s['reason']}" for s in report["skipped"]]
        lines += ["", "Detaljer, källvägar, byggnads-/dokument-/versions-ID och jobbfel finns i [JSON-rapporten](workspace-import.json). Uppladdat och färdigkonverterat är skilda tillstånd."]
        (ROOT / "reports/workspace-import.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(json.dumps({"buildings": len(report["buildings"]), "files": len(report["files"]), "statuses": {s: sum(f["status"] == s for f in report["files"]) for s in sorted({f["status"] for f in report["files"]})}}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
