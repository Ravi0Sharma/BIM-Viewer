"""Hämta endast urvalet i AGENT_BIM_DATA.md, utan konto eller token."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, unquote, urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
PROJECTS = ("digital_hub", "sixty5", "dental_clinic", "duplex")
REPO = "sylvainHellin/ifc-bench"
DAY = "2026-10-22"
FIELDS = "source_id,project_id,document_id,version_id,relative_path,original_filename,source_url,revision,format,discipline,size_bytes,sha256,downloaded_at,download_status,validation_status,rights_status,synthetic,notes".split(",")
SKR = "https://skr.se/byggandeochbostaderplanering/exempelritningarforbygglov.9178.html"
ZENODO = "https://zenodo.org/api/records/15829603"
SWEDISH = [
    ("se-skr", "source.html", SKR),
    ("se-skr", "nybyggnad_plan.pdf", "https://skr.se/download/18.1adb2f31199a3373631acf12/1759926341294/Planritningar%20nybyggnad%20av%20enbostadshus.pdf"),
    ("se-skr", "nybyggnad_fasad.pdf", "https://skr.se/download/18.1adb2f31199a3373631acf15/1759926341514/Fasadritningar%20nybyggnad%20av%20enbostadshus.pdf"),
    ("se-skr", "nybyggnad_sektion.pdf", "https://skr.se/download/18.1adb2f31199a3373631acf10/1759926341153/Sektionsritning%20nybyggnad%20av%20enbostadshus.pdf"),
    ("se-skr", "tillbyggnad_plan.pdf", "https://skr.se/download/18.1adb2f31199a3373631acf11/1759926341213/Planritningar%20tillbyggnad%20av%20enbostadshus.pdf"),
    ("se-ovk", "stenhamraskolan_hus_b_2020.pdf", "https://www.ekero.se/download/18.72401a4217531a60b6cb10b/1603109709216/Stenhamraskolan%20%28600B0%29%20byggnad%20B%202020.pdf"),
    ("se-ovk", "malung_salen_2017.pdf", "https://malung-salen.se/download/18.2dadfe8818388f183fc942e/1664787119806/OVK%202017.pdf"),
]


def now():
    return datetime.now(timezone.utc).isoformat()


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    tmp.replace(path)


def digest(path, algorithm="sha256"):
    h = hashlib.new(algorithm)
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def log(**result):
    result["at"] = now()
    dest = ROOT / "reports/download-results.jsonl"
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(result, ensure_ascii=False) + "\n")
    print(result.get("status"), result.get("relative_path", result.get("source_id")), result.get("error", ""), flush=True)


def check_type(path, fmt):
    with path.open("rb") as stream:
        head = stream.read(4096).lstrip(b"\xef\xbb\xbf \r\n\t")
    if not head:
        raise ValueError("Tom fil")
    if fmt in {"ifc", "pdf", "csv", "png"} and (head.lower().startswith((b"<!doctype html", b"<html")) or b"git-lfs.github.com/spec" in head):
        raise ValueError("HTML eller LFS-pekare i stället för original")
    if fmt == "ifc" and not head.startswith(b"ISO-10303-21;"):
        raise ValueError("IFC STEP-signatur saknas")
    if fmt == "pdf" and not head.startswith(b"%PDF-"):
        raise ValueError("PDF-signatur saknas")
    if fmt == "png" and not head.startswith(b"\x89PNG"):
        raise ValueError("PNG-signatur saknas")


def fetch(url, target, fmt, expected_size=None, checksum=None):
    """Två försök totalt; skriv aldrig ofullständigt svar som original."""
    target.parent.mkdir(parents=True, exist_ok=True)
    for attempt in (1, 2):
        tmp = target.with_name(target.name + ".part")
        try:
            req = Request(url, headers={"User-Agent": "BIM-MVP-data/1.0", "Accept-Encoding": "identity"})
            with urlopen(req, timeout=90) as response, tmp.open("wb") as out:
                length = response.headers.get("Content-Length")
                shutil.copyfileobj(response, out, 1024 * 1024)
            size = tmp.stat().st_size
            if length and size != int(length):
                raise ValueError(f"Content-Length {length}, hämtat {size}")
            if expected_size is not None and size != expected_size:
                raise ValueError(f"Källstorlek {expected_size}, hämtat {size}")
            check_type(tmp, fmt)
            if checksum:
                algorithm, value = checksum.split(":", 1)
                if digest(tmp, algorithm) != value:
                    raise ValueError("Publicerad checksumma avviker")
            tmp.replace(target)
            return
        except Exception as exc:
            tmp.unlink(missing_ok=True)
            log(source_url=url, status="attempt_failed", attempt=attempt, error=f"{type(exc).__name__}: {exc}")
            if attempt == 2 or getattr(exc, "code", None) in (401, 403, 404):
                raise
            time.sleep(1)


def make_item(source_id, project, version, relative, url, size=None, checksum=None):
    name = Path(relative).name
    fmt = Path(name).suffix.lstrip(".").lower() or "txt"
    return dict(source_id=source_id, project_id=project, document_id=f"{project or source_id}:{Path(name).stem}",
                version_id=version, relative_path=relative, original_filename=unquote(Path(urlparse(url).path).name),
                source_url=url, revision=version, format=fmt, discipline=Path(name).stem if fmt == "ifc" else "",
                expected_size=size, expected_checksum=checksum, rights_status="pending", synthetic="false")


def prepare():
    lock = ROOT / "sources.json"
    if lock.exists():
        return json.loads(lock.read_text(encoding="utf-8"))
    # Registret finns före all stor hämtning, även om inventeringen avbryts.
    data = {"created_at": now(), "client_date": DAY, "selection": list(PROJECTS), "sources": [], "planned_files": [], "metadata_errors": []}
    publishers = {"digital_hub": "RWTH-E3D", "sixty5": "buildingSMART community / ursprungsmodell enligt modellkort", "dental_clinic": "enligt modellkort", "duplex": "enligt modellkort"}
    purposes = {"digital_hub": "A/V/VS, objektval och samläsning", "sixty5": "Flera plan, discipliner och storleks-/mobilprov", "dental_clinic": "Rum, dörrar och komplexa installationer", "duplex": "Snabb import, navigation och generaliseringstest"}
    for p in PROJECTS:
        data["sources"].append(dict(source_id=p, publisher=publishers[p], country=None, language=None,
            source=f"https://huggingface.co/datasets/{REPO}/tree/main/projects/{p}",
            original_source={"digital_hub": "https://github.com/RWTH-E3D/DigitalHub", "sixty5": "https://github.com/buildingsmart-community/Community-Sample-Test-Files"}.get(p),
            distribution_mirror=True, revision=None, accessed_at=None, retrieved_at=None,
            rights_status="pending", rights_evidence=None, purpose=purposes[p], limitations="Inga belagda svenska ritnings-, skade- eller revisionspar."))
    for sid, pub, url, purpose, rights in [
        ("ifc-bench", "Sylvain Hellin et al.", f"https://huggingface.co/datasets/{REPO}", "Originalfrågor, referenssvar, split och distributionsmetadata", "CC BY 4.0"),
        ("se-skr", "Sveriges Kommuner och Regioner", SKR, "PDF-markering, kalibrering och mätning", "pending"),
        ("se-ltu", "Spett, Gamez, Luciani; Luleå tekniska universitet", ZENODO, "Objektets skick och informationsruta", "pending"),
        ("se-ovk", "Ekerö kommun; Malung-Sälens kommun", [x[2] for x in SWEDISH if x[0] == "se-ovk"], "Svensk dokumentchatt och exakt sidkälla", "public_access_only")]:
        data["sources"].append(dict(source_id=sid, publisher=pub, country=None if sid == "ifc-bench" else "Sverige", language="en" if sid in ("se-ltu", "ifc-bench") else "sv", source=url,
            original_source=url, distribution_mirror=False, revision="15829603" if sid == "se-ltu" else DAY, accessed_at=None,
            retrieved_at=None, rights_status=rights, rights_evidence=None, purpose=purpose, limitations="Separat underlag; ingen koppling till huvudbyggnaderna."))
    save_json(lock, data)
    from huggingface_hub import HfApi
    try:
        info = None
        for attempt in (1, 2):
            try:
                info = HfApi(token=False).dataset_info(REPO, revision="main", files_metadata=True)
                break
            except Exception:
                if attempt == 2:
                    raise
        data["ifc_bench_revision"] = info.sha
        data["accessed_at"] = now()
        special = {"README.md", "LICENSE", "docs/CHANGELOG.md", "questions/ifc-bench-v2.csv", "questions/eval-split-hellin2026.csv"}
        for entry in info.siblings:
            name = entry.rfilename
            project = next((p for p in PROJECTS if name.startswith(f"projects/{p}/") and name.count("/") == 2), "")
            if name not in special and not (project and (name.endswith((".ifc", ".png", ".jpg", ".jpeg")) or Path(name).name in ("model_card.md", "license.txt"))):
                continue
            lfs = entry.lfs
            checksum = f"sha256:{lfs.sha256}" if lfs else None
            data["planned_files"].append(make_item(project or "ifc-bench", project, info.sha,
                f"raw/ifc-bench/{info.sha}/{name}", f"https://huggingface.co/datasets/{REPO}/resolve/{info.sha}/{quote(name)}", entry.size, checksum))
        for s in data["sources"]:
            if s["source_id"] in (*PROJECTS, "ifc-bench"):
                s.update(revision=info.sha, accessed_at=now())
    except Exception as exc:
        data["metadata_errors"].append(dict(source_id="ifc-bench", source_url=f"https://huggingface.co/api/datasets/{REPO}", error=f"{type(exc).__name__}: {exc}", at=now()))
    save_json(lock, data)
    for sid, name, url in SWEDISH:
        data["planned_files"].append(make_item(sid, "", DAY, f"raw/{sid}/{DAY}/{name}", url))
    try:
        target = ROOT / "raw/se-ltu/15829603/record.json"
        fetch(ZENODO, target, "json")
        metadata = json.loads(target.read_text(encoding="utf-8"))
        data["planned_files"].append(make_item("se-ltu", "", "15829603", str(target.relative_to(ROOT)), ZENODO))
        for entry in metadata["files"]:
            if Path(entry["key"]).name != entry["key"]:
                raise ValueError("Osäkert filnamn i Zenodo-lista")
            item = make_item("se-ltu", "", "15829603", f"raw/se-ltu/15829603/{entry['key']}", entry["links"]["self"], entry["size"], entry["checksum"])
            item["original_filename"] = entry["key"]
            data["planned_files"].append(item)
        for s in data["sources"]:
            if s["source_id"] == "se-ltu":
                s.update(rights_status=metadata["metadata"].get("license", {}).get("id", "public_access_only"), rights_evidence="raw/se-ltu/15829603/record.json: metadata.license", accessed_at=now())
    except Exception as exc:
        data["metadata_errors"].append(dict(source_id="se-ltu", source_url=ZENODO, error=f"{type(exc).__name__}: {exc}", at=now()))
    data["disk_free_bytes_before_download"] = shutil.disk_usage(ROOT).free
    data["known_planned_bytes"] = sum(x.get("expected_size") or 0 for x in data["planned_files"])
    save_json(lock, data)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="Kontrollera register/hash och skippa allt komplett; ingen nätåtkomst")
    args = parser.parse_args()
    os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"
    os.environ["HF_HOME"] = str(ROOT / ".cache/huggingface")
    data = json.loads((ROOT / "sources.json").read_text()) if args.offline else prepare()
    previous = {}
    manifest = ROOT / "manifest.csv"
    if manifest.exists():
        previous = {r["relative_path"]: r for r in csv.DictReader(manifest.open(encoding="utf-8"))}
    pending_hf = []
    for item in data["planned_files"]:
        target = ROOT / item["relative_path"]
        old = previous.get(item["relative_path"], {})
        if target.exists() and old.get("sha256") and old["sha256"] != digest(target):
            # Ett ändrat original får inte nå snapshot_download, som annars
            # kan ersätta det innan avvikelsen har rapporterats.
            continue
        if target.exists() and old.get("sha256") == digest(target):
            continue
        if item["source_id"] in PROJECTS or item["source_id"] == "ifc-bench":
            pending_hf.append(item)
    if pending_hf and not args.offline:
        if data["known_planned_bytes"] * 2 > shutil.disk_usage(ROOT).free:
            raise RuntimeError("För lite ledigt utrymme för original och bearbetning")
        from huggingface_hub import snapshot_download
        revision = data["ifc_bench_revision"]
        prefix = f"raw/ifc-bench/{revision}/"
        for attempt in (1, 2):
            try:
                snapshot_download(repo_id=REPO, repo_type="dataset", revision=revision,
                    allow_patterns=[x["relative_path"].removeprefix(prefix) for x in pending_hf],
                    local_dir=str(ROOT / prefix), token=False, max_workers=4)
                break
            except Exception as exc:
                log(source_id="ifc-bench", status="snapshot_failed", attempt=attempt, error=f"{type(exc).__name__}: {exc}")
                if attempt == 2:
                    break
        save_json(ROOT / prefix / "_snapshot.json", dict(repo=REPO, revision=revision, retrieved_at=now(), projects=PROJECTS,
                  allow_patterns=[x["relative_path"].removeprefix(prefix) for x in pending_hf]))
    rows = []
    for item in data["planned_files"]:
        target = ROOT / item["relative_path"]
        row = {k: item.get(k, "") for k in FIELDS}
        old = previous.get(item["relative_path"], {})
        try:
            if target.exists() and old.get("sha256") and old["sha256"] != digest(target):
                raise ValueError("Befintligt original har ändrats; ersätts inte automatiskt")
            complete = target.exists() and old.get("sha256") == digest(target)
            if not target.exists() and item["source_id"] not in (*PROJECTS, "ifc-bench") and not args.offline:
                fetch(item["source_url"], target, item["format"], item["expected_size"], item["expected_checksum"])
            if not target.exists():
                raise FileNotFoundError("Original saknas" + ("; offline" if args.offline else " efter hämtning"))
            check_type(target, item["format"])
            if item.get("expected_size") is not None and target.stat().st_size != item["expected_size"]:
                raise ValueError("Storlek avviker från publicerad metadata")
            checksum = item.get("expected_checksum")
            if checksum:
                algorithm, expected = checksum.split(":", 1)
                if digest(target, algorithm) != expected:
                    raise ValueError("Checksumma avviker från publicerad metadata")
            row.update(size_bytes=target.stat().st_size, sha256=digest(target), downloaded_at=old.get("downloaded_at") or now(),
                download_status="complete", validation_status=old.get("validation_status") or "signature_ok", rights_status=old.get("rights_status") or "pending",
                discipline=old.get("discipline", item.get("discipline", "")),
                notes=("publicerad " + checksum.split(":")[0] + " matchar") if checksum else "Endast lokal SHA-256; ingen publicerad checksumma")
            log(relative_path=item["relative_path"], source_url=item["source_url"], status="skipped_verified" if complete else "complete", sha256=row["sha256"])
        except Exception as exc:
            row.update(download_status="failed", validation_status="not_checked", notes=f"{type(exc).__name__}: {exc}")
            log(relative_path=item["relative_path"], source_url=item["source_url"], status="failed", error=row["notes"])
        rows.append(row)
    with manifest.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(r for r in rows if r["download_status"] == "complete")
    for s in data["sources"]:
        if any(r["source_id"] == s["source_id"] and r["download_status"] == "complete" for r in rows):
            s["retrieved_at"] = s.get("retrieved_at") or now()
    save_json(ROOT / "sources.json", data)
    save_json(ROOT / "reports/latest-download.json", {"at": now(), "files": len(rows), "complete": sum(r["download_status"] == "complete" for r in rows), "failed": [r for r in rows if r["download_status"] != "complete"], "offline": args.offline})


if __name__ == "__main__":
    main()
