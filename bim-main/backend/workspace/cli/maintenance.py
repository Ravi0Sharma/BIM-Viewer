"""Consistent workspace backup/restore. Does not open or modify legacy ffu.db.

python -m workspace.cli.maintenance backup archive.zip
python -m workspace.cli.maintenance restore archive.zip --root /new/empty/path
"""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

from sqlalchemy import inspect, select

from workspace.core.blobstore import BlobStore
from workspace.core.db import Base
from workspace.core.db import Database


def _referenced_blobs(tables):
    """Collect only storage fields owned by the schema, never arbitrary user JSON."""
    references = {}
    def add(key, checksum=None):
        if not isinstance(key, str) or not key:
            raise ValueError('Invalid blob reference in workspace data')
        if checksum is not None and (not isinstance(checksum, str) or len(checksum) != 64 or any(c not in '0123456789abcdef' for c in checksum)):
            raise ValueError('Invalid blob checksum in workspace data')
        if key in references and references[key] and checksum and references[key] != checksum:
            raise ValueError('Conflicting checksums for one immutable blob')
        references[key] = checksum or references.get(key)
    for row in tables.get('workspace_versions', []):
        add(row['blob_path'], row['sha256'])
        manifest = row.get('manifest') or {}
        if manifest.get('artifactPath'):
            add(manifest['artifactPath'], manifest.get('artifactSha256'))
    for row in tables.get('workspace_entities', []):
        if row['kind'] == 'attachment' and row['data'].get('kind') == 'uploadedBlob':
            add(row['data']['blobPath'], row['data'].get('sha256'))
        if row['kind'] == 'visualContext':
            add(row['data']['blobPath'], row['data']['image']['sha256'])
    for row in tables.get('workspace_generations', []):
        manifest = row['config'].get('manifest') or {}
        if manifest.get('artifactPath'):
            add(manifest['artifactPath'], manifest.get('artifactSha256'))
    for row in tables.get('workspace_entity_revisions', []):
        if row['kind'] == 'issue':
            for attachment in row['snapshot'].get('attachments', []):
                if attachment.get('kind') == 'uploadedBlob':
                    add(attachment['blobPath'], attachment.get('sha256'))
    return references


def backup(database, destination):
    destination = Path(destination)
    if destination.exists():
        raise ValueError('Backup target already exists')
    store = BlobStore(database.root)
    tables = {}
    with database.engine.connect() as connection:
        if connection.dialect.name == 'postgresql':
            connection = connection.execution_options(isolation_level='REPEATABLE READ')
        with connection.begin():
            if connection.dialect.name == 'sqlite':
                connection.exec_driver_sql('BEGIN')
            existing_tables = set(inspect(connection).get_table_names())
            for table in Base.metadata.sorted_tables:
                if table.name not in existing_tables:
                    if table.name == 'workspace_entity_revisions':
                        continue  # A read-only v1 backup remains possible before upgrade.
                    raise ValueError('Workspace schema is incomplete')
                tables[table.name] = [dict(row) for row in connection.execute(select(table)).mappings()]
    references = _referenced_blobs(tables)
    keys = sorted(references)
    manifest = {'format': 'bim-workspace-backup-v1', 'tables': tables, 'files': {}}
    # Read/check all referenced objects before creating a successful archive.
    paths = {}
    for key in keys:
        path = store.path(key, references[key])
        with path.open('rb') as content:
            manifest['files'][key] = hashlib.file_digest(content, 'sha256').hexdigest()
        paths[key] = path
    try:
        with zipfile.ZipFile(destination, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
            for key, path in paths.items():
                archive.write(path, 'blobs/' + key)
            archive.writestr('manifest.json', json.dumps(manifest, ensure_ascii=False, allow_nan=False))
    except BaseException:
        destination.unlink(missing_ok=True)
        raise
    return {'tables': len(tables), 'files': len(keys)}


def restore(source, root, database_url=None):
    root = Path(root)
    if root.exists() and any(root.iterdir()):
        raise ValueError('Restore requires a new empty directory')
    with zipfile.ZipFile(source) as archive:
        manifest = json.loads(archive.read('manifest.json'))
        if manifest.get('format') != 'bim-workspace-backup-v1':
            raise ValueError('Unsupported backup format')
        expected_tables = {table.name for table in Base.metadata.sorted_tables}
        legacy_tables = expected_tables - {'workspace_entity_revisions'}
        legacy = (set(manifest['tables']) in (legacy_tables, expected_tables)
                  and manifest['tables'].get('workspace_schema_version') == [{'version': 1}])
        if set(manifest['tables']) != expected_tables and not legacy:
            raise ValueError('Backup schema does not match this application')
        references = _referenced_blobs(manifest['tables'])
        if set(manifest['files']) != set(references):
            raise ValueError('Backup files do not match the database blob references')
        store = BlobStore(root / 'workspace', bucket='')
        # Validate every member before touching database state or extracting.
        for key, checksum in manifest['files'].items():
            store._path(key)
            if references[key] is not None and references[key] != checksum:
                raise ValueError('Backup checksum does not match the version metadata')
            if hashlib.sha256(archive.read('blobs/' + key)).hexdigest() != checksum:
                raise ValueError('Backup file checksum mismatch')
        root.mkdir(parents=True, exist_ok=True)
        # Match ordinary startup while keeping the source DATABASE_URL out of restore.
        database = Database(database_url or f'sqlite:///{store.root / "workspace.db"}', root)
        Base.metadata.create_all(database.engine)
        with database.engine.begin() as connection:
            if any(connection.execute(select(table).limit(1)).first() for table in Base.metadata.sorted_tables):
                raise ValueError('Restore database must be empty')
            for table in Base.metadata.sorted_tables:
                rows = manifest['tables'].get(table.name, [])
                if rows:
                    connection.execute(table.insert(), rows)
            for key in manifest['files']:
                path = store._path(key)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(archive.read('blobs/' + key))
        if legacy:
            database.upgrade()
        return database


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=['backup', 'restore', 'upgrade'])
    parser.add_argument('archive', nargs='?')
    parser.add_argument('--root', help='New empty restoration root')
    parser.add_argument('--database-url', help='Optional empty restoration database; prefer environment in automation')
    args = parser.parse_args()
    if args.operation == 'upgrade':
        print(json.dumps(Database(args.database_url).upgrade()))
    elif args.operation == 'backup':
        if not args.archive:
            parser.error('backup requires archive')
        print(json.dumps(backup(Database(), args.archive)))
    else:
        if not args.archive:
            parser.error('restore requires archive')
        if not args.root:
            parser.error('restore requires --root')
        restore(args.archive, args.root, args.database_url)
        print('Restored into the new directory; original storage unchanged.')


if __name__ == '__main__':
    main()
