import hashlib
import io
from pathlib import Path
import zipfile

import pytest
from fastapi.testclient import TestClient

from workspace.core.blobstore import BlobStore
from workspace.core.db import Database
from workspace.core.db import Document
from workspace.core.db import Version
from workspace.cli.maintenance import backup
from workspace.cli.maintenance import restore


@pytest.mark.parametrize('relative_root', [False, True])
def test_backup_restore_preserves_version_bytes_and_rejects_existing_target(tmp_path, monkeypatch, relative_root):
    monkeypatch.setenv('WORKSPACE_S3_BUCKET', '')
    db = Database(f'sqlite:///{tmp_path / "source.db"}', tmp_path / 'source')
    db.migrate(seed_demo=True)
    path = db.root / 'blobs' / 'original'
    path.parent.mkdir()
    content = b'original immutable source'
    path.write_bytes(content)
    with db.transaction() as session:
        doc = Document(id='d', building_id='demo-building', title='Original', kind='report')
        session.add(doc)
        session.flush()
        session.add(Version(id='v', document_id=doc.id, sequence=1, revision='A', filename='same.pdf',
                            sha256=hashlib.sha256(content).hexdigest(), blob_path='blobs/original'))
    archive = tmp_path / 'backup.zip'
    assert backup(db, archive)['files'] == 1
    monkeypatch.chdir(tmp_path)
    root = Path('restored') if relative_root else tmp_path / 'restored'
    # Restore must not inherit the source database URL from the server environment.
    monkeypatch.setenv('DATABASE_URL', str(db.engine.url))
    restored = restore(archive, root)
    with restored.transaction() as session:
        assert session.get(Version, 'v').revision == 'A'
    assert (restored.root / 'blobs' / 'original').read_bytes() == content
    restored.engine.dispose()
    # Ordinary startup receives only the restored storage root, with no DB override.
    monkeypatch.setenv('PERSIST_DIR', str(root))
    monkeypatch.setenv('DATABASE_URL', '')
    monkeypatch.setenv('WORKSPACE_RUN_WORKER', '0')
    monkeypatch.setenv('WORKSPACE_AI_MODE', 'sources')
    monkeypatch.setenv('SITE_PASSWORD', '')
    from workspace.app.main import create_app
    with TestClient(create_app()) as client:
        response = client.get('/api/v1/buildings')
        assert response.status_code == 200
        assert [building['id'] for building in response.json()] == ['demo-building']
        response = client.get('/api/v1/buildings/demo-building/workspace')
        assert response.status_code == 200
        assert response.json()['documents'][0]['id'] == 'd'
        assert BlobStore(client.app.state.database.root).path('blobs/original').read_bytes() == content
    with pytest.raises(ValueError, match='empty'):
        restore(archive, root)
    with pytest.raises(ValueError, match='exists'):
        backup(db, archive)


def test_blobstore_fetches_shared_object_without_a_shared_local_disk(tmp_path):
    class MemoryS3:
        objects = {}
        def put_object(self, **kwargs):
            self.objects[kwargs['Key']] = kwargs['Body'].read()
        def download_file(self, bucket, key, filename):
            from pathlib import Path
            Path(filename).write_bytes(self.objects[key])
    remote = MemoryS3()
    writer = BlobStore(tmp_path / 'writer', remote, 'test-bucket')
    path = writer._path('blobs/a')
    path.parent.mkdir(parents=True)
    path.write_bytes(b'shared original')
    writer.publish('blobs/a')
    reader = BlobStore(tmp_path / 'reader', remote, 'test-bucket')
    assert reader.path('blobs/a', hashlib.sha256(b'shared original').hexdigest()).read_bytes() == b'shared original'
    with pytest.raises(ValueError, match='checksum'):
        reader.path('blobs/a', 'incorrect')
    with pytest.raises(ValueError):
        reader.path('../escape')


def test_backup_rejects_corrupted_version_bytes_and_restore_requires_all_references(tmp_path):
    import json
    from workspace.core.db import Entity
    db = Database(f'sqlite:///{tmp_path / "source.db"}', tmp_path / 'source')
    db.migrate(seed_demo=True)
    path = db.root / 'blobs' / 'source'
    path.parent.mkdir()
    original = b'expected immutable source'
    path.write_bytes(original)
    with db.transaction() as session:
        doc = Document(id='d', building_id='demo-building', title='Original', kind='report')
        session.add(doc)
        session.flush()
        session.add(Version(id='v', document_id=doc.id, sequence=1, revision='A', filename='source.pdf',
                            sha256=hashlib.sha256(original).hexdigest(), blob_path='blobs/source'))
        # A user-supplied JSON property named blobPath is not a storage reference.
        session.add(Entity(kind='annotation', building_id='demo-building', data={'geometry': {'blobPath': 'not-a-real-blob'}}))
    path.write_bytes(b'corrupted storage bytes')
    with pytest.raises(ValueError, match='checksum'):
        backup(db, tmp_path / 'corrupt.zip')
    assert not (tmp_path / 'corrupt.zip').exists()
    path.write_bytes(original)
    archive = tmp_path / 'valid.zip'
    assert backup(db, archive)['files'] == 1
    with zipfile.ZipFile(archive) as source:
        manifest = json.loads(source.read('manifest.json'))
    manifest['files'] = {}
    incomplete = tmp_path / 'incomplete.zip'
    with zipfile.ZipFile(incomplete, 'w') as target:
        target.writestr('manifest.json', json.dumps(manifest))
    with pytest.raises(ValueError, match='references'):
        restore(incomplete, tmp_path / 'must-stay-absent')
    assert not (tmp_path / 'must-stay-absent').exists()


def test_restore_rejects_blob_checksum_that_disagrees_with_version_metadata(tmp_path):
    import json
    from workspace.core.db import Base
    tables = {table.name: [] for table in Base.metadata.sorted_tables}
    tables['workspace_versions'] = [{'blob_path': 'blobs/original', 'sha256': hashlib.sha256(b'original').hexdigest()}]
    altered = b'altered payload'
    manifest = {'format': 'bim-workspace-backup-v1', 'tables': tables,
                'files': {'blobs/original': hashlib.sha256(altered).hexdigest()}}
    archive = tmp_path / 'altered.zip'
    with zipfile.ZipFile(archive, 'w') as target:
        target.writestr('manifest.json', json.dumps(manifest))
        target.writestr('blobs/blobs/original', altered)
    with pytest.raises(ValueError, match='version metadata'):
        restore(archive, tmp_path / 'must-stay-absent')
    assert not (tmp_path / 'must-stay-absent').exists()
