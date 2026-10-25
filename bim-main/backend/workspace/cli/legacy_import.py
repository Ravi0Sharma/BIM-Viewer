"""Read-only legacy inventory; --apply copies originals and queues fresh indexes.

python -m workspace.cli.legacy_import --database /old/ffu.db --files /old/data
No historical revisions or unverified legacy embeddings are invented/imported.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3

from sqlalchemy import select

from workspace.core.blobstore import blobs
from workspace.core.db import Building
from workspace.core.db import Database
from workspace.core.db import Document
from workspace.core.db import Entity
from workspace.core.db import uid
from workspace.documents.versions import add_version
from workspace.core.entities import required


def inventory(database_path, files):
    database_path, files = Path(database_path).resolve(strict=True), Path(files).resolve(strict=True)
    with sqlite3.connect(database_path.as_uri() + '?mode=ro', uri=True) as source:
        source.execute('BEGIN')
        records = source.execute('SELECT id, filename, page_count FROM documents ORDER BY id').fetchall()
    result = []
    for legacy_id, filename, pages in records:
        candidate = (files / filename).resolve()
        valid = candidate.is_relative_to(files) and candidate.is_file() and candidate.suffix.lower() == '.pdf'
        digest = None
        if valid:
            with candidate.open('rb') as content:
                digest = hashlib.file_digest(content, 'sha256').hexdigest()
        result.append({'legacyDocumentId': legacy_id, 'filename': filename, 'reportedPages': pages,
                       'path': str(candidate) if valid else None, 'sha256': digest,
                       'status': 'available' if valid else 'missing-or-invalid'})
    return result


def import_legacy(database, source_database, files, building_id='demo-building', apply=False):
    records = inventory(source_database, files)
    source_id = hashlib.sha256(str(Path(source_database).resolve()).encode()).hexdigest()
    imported, skipped, missing = 0, 0, 0
    if not apply:
        return {'dryRun': True, 'documents': len(records), 'available': sum(row['status'] == 'available' for row in records),
                'missing': sum(row['status'] != 'available' for row in records), 'indexes': 'Rebuilt from original bytes; legacy embeddings are not reused.'}
    for record in records:
        if record['status'] != 'available':
            missing += 1
            continue
        key = f"{source_id}:{record['legacyDocumentId']}:{record['sha256']}"
        with database.transaction() as session:
            required(session, Building, building_id)
            existing = session.scalar(select(Entity).where(Entity.kind == 'legacyImport', Entity.building_id == building_id, Entity.request_key == key))
            if existing:
                skipped += 1
                continue
            blob_id = uid()
            path = database.root / 'blobs' / blob_id[:2] / blob_id
            path.parent.mkdir(parents=True, exist_ok=True)
            try:
                with Path(record['path']).open('rb') as source, path.open('xb') as target:
                    shutil.copyfileobj(source, target)
                with path.open('rb') as content:
                    digest = hashlib.file_digest(content, 'sha256').hexdigest()
                if digest != record['sha256']:
                    raise ValueError('Legacy source changed during copying; retry under write stop')
                blob_key = str(path.relative_to(database.root))
                blobs(database).publish(blob_key)
                document = Document(building_id=building_id, title=record['filename'], kind='document')
                session.add(document)
                session.flush()
                version, _ = add_version(session, document, record['filename'], blob_key, digest, 'Importerad')
                session.add(Entity(building_id=building_id, kind='legacyImport', request_key=key,
                                   data={'legacyDatabaseId': source_id, 'legacyDocumentId': record['legacyDocumentId'],
                                         'versionId': version.id, 'sha256': digest,
                                         'note': 'Endast tillgängligt original. Tidigare överskrivna revisioner är okända.'}))
            except BaseException:
                path.unlink(missing_ok=True)
                raise
        imported += 1
    return {'dryRun': False, 'imported': imported, 'alreadyImported': skipped, 'missing': missing}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', required=True, help='Read-only source ffu.db')
    parser.add_argument('--files', required=True, help='Source original PDF directory')
    parser.add_argument('--building', default='demo-building')
    parser.add_argument('--apply', action='store_true', help='Copy into configured workspace; default is inventory only')
    args = parser.parse_args()
    if args.apply:
        database = Database()
        database.migrate()
    else:
        database = None
    print(json.dumps(import_legacy(database, args.database, args.files, args.building, args.apply), ensure_ascii=False))


if __name__ == '__main__':
    main()
