import hashlib
import sqlite3

from sqlalchemy import select
from workspace.core.db import Database
from workspace.core.db import Entity
from workspace.core.db import Version
from workspace.cli.legacy_import import import_legacy


def test_legacy_import_readonly_dry_run_copy_idempotence_and_missing(tmp_path):
    source = tmp_path / 'ffu.db'
    files = tmp_path / 'old-data'
    files.mkdir()
    original = b'%PDF original bytes kept verbatim'
    (files / 'same.pdf').write_bytes(original)
    with sqlite3.connect(source) as connection:
        connection.execute('CREATE TABLE documents(id INTEGER PRIMARY KEY, filename TEXT, page_count INTEGER)')
        connection.executemany('INSERT INTO documents VALUES(?,?,?)', [(1, 'same.pdf', 1), (2, 'missing.pdf', 5)])
    before = source.read_bytes()
    dry_run = import_legacy(None, source, files)
    assert dry_run['dryRun'] and dry_run['available'] == 1 and dry_run['missing'] == 1
    db = Database(f'sqlite:///{tmp_path / "new.db"}', tmp_path / 'new')
    db.migrate(seed_demo=True)
    assert import_legacy(db, source, files, apply=True)['imported'] == 1
    assert import_legacy(db, source, files, apply=True)['alreadyImported'] == 1
    with db.transaction() as session:
        version = session.scalar(select(Version))
        assert version.sha256 == hashlib.sha256(original).hexdigest()
        assert (db.root / version.blob_path).read_bytes() == original
        mapping = session.scalar(select(Entity).where(Entity.kind == 'legacyImport'))
        assert mapping.data['legacyDocumentId'] == 1 and mapping.data['versionId'] == version.id
    assert source.read_bytes() == before
    assert (files / 'same.pdf').read_bytes() == original
