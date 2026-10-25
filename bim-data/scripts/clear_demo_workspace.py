"""Rensa endast verifierade lokala demo-/testbyggnader efter kontrollerad backup."""
import argparse
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT.parent / "bim-main/backend"
sys.path.insert(0, str(BACKEND))

from sqlalchemy import delete, select
from workspace.core.db import Building
from workspace.core.db import Chunk
from workspace.core.db import Database
from workspace.core.db import Document
from workspace.core.db import Entity
from workspace.core.db import Generation
from workspace.core.db import Job
from workspace.core.db import Page
from workspace.core.db import SchemaVersion
from workspace.core.db import Version
from workspace.cli.maintenance import backup


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    database = Database("postgresql+psycopg://rs@127.0.0.1:55432/bim_workspace", ROOT.parent / "bim-main/.runtime/app")
    with database.transaction() as session:
        if args.apply and set(session.scalars(select(SchemaVersion.version))) != {1}:
            raise RuntimeError("Engångsrensningen gäller endast schema 1; bevarad revisionshistorik får inte raderas")
        buildings = session.scalars(select(Building)).all()
        selected = [b for b in buildings if b.id == "demo-building" or re.fullmatch(r"(?:Helprov|Viewport verification|Visarfel|Sidutkast) \d{13}", b.name)]
        ids = [b.id for b in selected]
        retained = [{"id": b.id, "name": b.name} for b in buildings if b.id not in ids]
        active = session.scalars(select(Job).where(Job.building_id.in_(ids), Job.status.in_(["running", "queued"]))).all()
        if active:
            raise RuntimeError("Demojobb pågår; ingen rensning utförd")
        documents = session.scalars(select(Document).where(Document.building_id.in_(ids))).all()
        doc_ids = [d.id for d in documents]
        version_ids = list(session.scalars(select(Version.id).where(Version.document_id.in_(doc_ids))))
        report = {"selected": [{"id": b.id, "name": b.name} for b in selected], "retained": retained,
                  "documents": len(documents), "versions": len(version_ids), "applied": False}
    if args.apply and ids:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        folder = ROOT.parent / "bim-main/.runtime/backups" / ("before-real-data-" + timestamp)
        folder.mkdir(parents=True)
        archive = folder / "workspace.zip"
        result = backup(database, archive)
        report.update(backup=str(archive), backup_result=result)
        # Även orefererade testartefakter bevaras före fysisk städning.
        shutil.copytree(database.root, folder / "storage", ignore=shutil.ignore_patterns("*.db-shm", "*.db-wal"))
        with database.transaction() as session:
            for table, condition in (
                (Entity, Entity.building_id.in_(ids)), (Job, Job.building_id.in_(ids)),
                (Chunk, Chunk.version_id.in_(version_ids)), (Page, Page.version_id.in_(version_ids)),
                (Generation, Generation.version_id.in_(version_ids)), (Version, Version.id.in_(version_ids)),
                (Document, Document.id.in_(doc_ids)), (Building, Building.id.in_(ids)),
            ):
                session.execute(delete(table).where(condition))
            any_versions = session.scalar(select(Version.id).limit(1))
            any_entities = session.scalar(select(Entity.id).limit(1))
        if not any_versions and not any_entities:
            for name in ("blobs", "artifacts"):
                path = database.root / name
                if path.exists():
                    shutil.rmtree(path)
        report["applied"] = True
    # A later dry-run/no-op must not erase the applied backup/provenance record.
    target = ROOT / "reports" / ("browser-cleanup.json" if report["applied"] else "browser-cleanup-plan.json")
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"selected": len(ids), "retained": len(retained), "documents": len(doc_ids), "applied": report["applied"], "backup": report.get("backup")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
