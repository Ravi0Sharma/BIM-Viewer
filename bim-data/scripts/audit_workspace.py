"""Verifiera faktisk lokal import, original-/artefakthash och kvarvarande demo."""
import hashlib
import json
from pathlib import Path

import httpx
import psycopg
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parents[1]
STORAGE = ROOT.parent / "bim-main/.runtime/app/workspace"


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def stored_path(key):
    path = (STORAGE / key).resolve()
    if not path.is_relative_to(STORAGE.resolve()):
        raise ValueError("Lagringssökväg utanför arbetsytan")
    return path


def main():
    imported = json.loads((ROOT / "reports/workspace-import.json").read_text())
    cleanup = json.loads((ROOT / "reports/browser-cleanup.json").read_text())
    expected = {r["version_id"]: r for r in imported["files"]}
    with httpx.Client(base_url=imported["base_url"], timeout=60) as client:
        response = client.get("/api/v1/buildings")
        response.raise_for_status()
        buildings = response.json()
        response = client.get("/api/v1/capabilities")
        response.raise_for_status()
        capabilities = response.json()
    with psycopg.connect("host=127.0.0.1 port=55432 user=rs dbname=bim_workspace", row_factory=dict_row) as connection:
        files = connection.execute("""
            select v.id, v.status, v.index_status, v.sha256, v.blob_path, v.page_count, d.title, d.kind,
                   v.manifest::jsonb->>'artifactPath' as artifact_path,
                   v.manifest::jsonb->>'artifactSha256' as artifact_sha256,
                   coalesce(jsonb_array_length(v.manifest::jsonb->'objects'), 0) as rendered_objects,
                   coalesce(v.manifest::jsonb->'warnings', '[]'::jsonb) as warnings
            from workspace_versions v join workspace_documents d on d.id=v.document_id
            where v.id=any(%s) order by d.title
        """, (list(expected),)).fetchall()
        no_text_pages = connection.execute("""
            select count(*) as count from workspace_pages
            where version_id=any(%s) and metadata_json::jsonb->>'textStatus'='no-text'
        """, (list(expected),)).fetchone()["count"]
        demo_models = connection.execute("""
            select count(*) as count from workspace_versions v
            join workspace_documents d on d.id=v.document_id
            where d.archived=0 and (v.revision='DEMO' or v.manifest::jsonb->>'isDemo'='true' or v.manifest::jsonb->>'demo'='true')
        """).fetchone()["count"]
    checks = []
    results = []
    for row in files:
        original_ok = row["sha256"] == expected[row["id"]]["sha256"] == sha256(stored_path(row["blob_path"]))
        artifact_ok = None
        if row["status"] == "ready" and row["kind"] == "model":
            artifact_ok = bool(row["artifact_path"] and sha256(stored_path(row["artifact_path"])) == row["artifact_sha256"])
        results.append(dict(version_id=row["id"], title=row["title"], status=row["status"], index_status=row["index_status"], kind=row["kind"], original_hash_ok=original_ok,
            artifact_hash_ok=artifact_ok, rendered_objects=row["rendered_objects"], page_count=row["page_count"], warnings=row["warnings"]))
    removed = {b["id"] for b in cleanup["selected"]}
    checks.append(dict(check="Gamla testbyggnader och demomodeller saknas", passed=not removed.intersection(b["id"] for b in buildings) and demo_models == 0))
    checks.append(dict(check="Samtliga importversioner finns", passed=len(files) == len(expected)))
    checks.append(dict(check="Alla originalhashar matchar", passed=all(r["original_hash_ok"] for r in results)))
    checks.append(dict(check="Alla importer färdigbearbetade", passed=all(r["status"] == "ready" and r["index_status"] == "ready" for r in results)))
    checks.append(dict(check="Alla färdiga modellartefakter matchar", passed=all(r["artifact_hash_ok"] is True for r in results if r["kind"] == "model")))
    checks.append(dict(check="Lokalt källutdragsläge och demo avstängt", passed=capabilities["aiMode"] == "sources" and capabilities["devEndpoints"] is False))
    restored = json.loads((ROOT / "reports/cleanup-restore-check.json").read_text())
    checks.append(dict(check="Verklig återställningskopia provad", passed=restored["passed"]))
    result = dict(passed=all(c["passed"] for c in checks), checks=checks, buildings=buildings, files=results,
        pdf_pages=sum(r["page_count"] for r in results if r["kind"] != "model"), no_text_pages=no_text_pages,
        geometry_warnings=sum(len(r["warnings"]) for r in results), capabilities=capabilities,
        note="Ready och matchande hash är inte intyg om komplett geometri, samordning, OCR, mobilprestanda eller full BIM-sökning. D-059:s lexikala modellmetadataåtkomst verifieras separat.")
    (ROOT / "reports/workspace-audit.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    lines = ["# Kontrollerad import i Byggblick", "", f"{len(buildings)} källarbetsytor; {len(files)} kontrollerade original. {result['pdf_pages']} PDF-sidor, {no_text_pages} utan sökbar text.", ""]
    lines += [f"- {'Godkänd' if c['passed'] else 'Återstår/fel'}: {c['check']}" for c in checks]
    lines += ["", "## Geometri", "", "| Modell | Renderade objekt | Varningar |", "| --- | ---: | ---: |"]
    lines += [f"| {r['title']} | {r['rendered_objects']} | {len(r['warnings'])} |" for r in results if r["kind"] == "model"]
    lines += ["", "Varningarnas exakta GlobalId/fel och filernas integritetsresultat finns i [JSON-rapporten](workspace-audit.json). DigitalHubs MapConversion-varningar anger att ingen CRS-projektion tillämpas; övriga formvarningar behöver bedömas per objekt. Ett färdigt modellresultat garanterar inte att alla representationer kan trianguleras."]
    (ROOT / "reports/workspace-audit.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"passed": result["passed"], "files": len(files), "ready": sum(r["status"] == "ready" for r in results), "warnings": result["geometry_warnings"]}, ensure_ascii=False))
    if not result["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
