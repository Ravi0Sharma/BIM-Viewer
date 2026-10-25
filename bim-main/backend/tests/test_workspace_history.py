"""History, deletion, races and explicit upgrades use isolated synthetic workspaces."""
import hashlib
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import select, update

from workspace.core.db import Database
from workspace.core.db import Document
from workspace.core.db import Entity
from workspace.core.db import EntityRevision
from workspace.core.db import Generation
from workspace.core.db import SchemaVersion
from workspace.core.db import Version
from workspace.cli.maintenance import backup
from workspace.cli.maintenance import restore
from helpers import issue_payload, upload, work


def history(client, entity_id, building='demo-building'):
    response = client.get(f'/api/v1/buildings/{building}/entities/{entity_id}/revisions')
    assert response.status_code == 200, response.text
    return response.json()


def test_issue_snapshots_keep_deleted_attachments_and_reject_stale_or_retired_requests(client, tmp_path):
    payload = issue_payload(key='history-create')
    issue = client.post('/api/v1/buildings/demo-building/issues', json=payload).json()
    issue_id = issue['id']
    assert client.post('/api/v1/buildings/demo-building/issues', json=payload).json()['id'] == issue_id
    assert len(history(client, issue_id)) == 1
    edited = client.patch(f'/api/v1/issues/{issue_id}', json={'entityRevision': 1, 'description': 'Changed'}).json()
    assert edited['entityRevision'] == 2
    assert client.patch(f'/api/v1/issues/{issue_id}', json={'entityRevision': 1, 'status': 'resolved'}).status_code == 409
    attachment_path = f'/api/v1/issues/{issue_id}/attachments'
    attachment_body = {'files': {'file': ('evidence.txt', b'immutable historical attachment')}, 'data': {'requestId': 'upload-1'}}
    attached = client.post(attachment_path, **attachment_body).json()
    assert client.post(attachment_path, **attachment_body).json()['id'] == attached['id']
    revisions = history(client, issue_id)
    assert [row['entityRevision'] for row in revisions] == [1, 2, 3]
    assert revisions[0]['snapshot']['description'] == payload['description']
    saved_attachment = revisions[-1]['snapshot']['attachments'][0]
    assert 'blobPath' not in saved_attachment and '_requestKey' not in saved_attachment
    assert client.get(saved_attachment['url']).content == b'immutable historical attachment'
    assert client.delete(f"/api/v1/attachments/{attached['id']}?entityRevision=2").status_code == 409
    assert len(history(client, issue_id)) == 3
    assert client.delete(f"/api/v1/attachments/{attached['id']}?entityRevision=1").status_code == 200
    assert client.post(attachment_path, **attachment_body).status_code == 409
    assert history(client, issue_id)[-1]['snapshot']['attachments'] == []
    assert client.delete(f'/api/v1/issues/{issue_id}?entityRevision=4').status_code == 200
    assert client.get(f'/api/v1/issues/{issue_id}').status_code == 404
    assert client.post('/api/v1/buildings/demo-building/issues', json=payload).status_code == 409
    revisions = history(client, issue_id)
    assert [row['entityRevision'] for row in revisions] == [1, 2, 3, 4, 5]
    assert revisions[-1]['operation'] == 'deleted'
    assert client.get(saved_attachment['url']).content == b'immutable historical attachment'
    other = client.post('/api/v1/buildings', json={'name': 'Other'}).json()['id']
    assert client.get(f'/api/v1/buildings/{other}/entities/{issue_id}/revisions/3').status_code == 404
    assert client.get(saved_attachment['url'].replace('demo-building', other)).status_code == 404
    archive = tmp_path / 'history.zip'
    assert backup(client.app.state.database, archive)['files'] == 1
    restored = restore(archive, tmp_path / 'history-restored')
    with restored.transaction() as session:
        saved = session.scalar(select(EntityRevision).where(EntityRevision.entity_id == issue_id,
                                                            EntityRevision.entity_revision == 3))
        raw = saved.snapshot['attachments'][0]
        assert (restored.root / raw['blobPath']).read_bytes() == b'immutable historical attachment'


def test_annotation_history_survives_delete_and_retired_create_retry(client):
    document = upload(client)
    work(client)
    endpoint = f"/api/v1/document-versions/{document['versionId']}/pages/1/annotations"
    body = {'clientId': 'annotation-1', 'type': 'comment', 'text': 'Original note', 'geometry': {'points': [[20, 30]]}}
    created = client.post(endpoint, json=body).json()
    assert client.post(endpoint, json=body).json()['id'] == created['id']
    changed = client.patch(f"/api/v1/annotations/{created['id']}", json={**body, 'entityRevision': 1, 'text': 'New note'})
    assert changed.status_code == 200, changed.text
    assert client.delete(f"/api/v1/annotations/{created['id']}?entityRevision=1").status_code == 409
    assert client.delete(f"/api/v1/annotations/{created['id']}?entityRevision=2").status_code == 200
    assert client.post(endpoint, json=body).status_code == 409
    snapshots = history(client, created['id'])
    assert [row['operation'] for row in snapshots] == ['created', 'updated', 'deleted']
    assert snapshots[0]['snapshot']['text'] == 'Original note'
    assert snapshots[-1]['snapshot']['text'] == 'New note'
    assert snapshots[-1]['snapshot']['versionId'] == document['versionId']


def test_concurrent_annotation_create_retries_return_one_entity_and_snapshot(client):
    import threading
    document = upload(client)
    work(client)
    endpoint = f"/api/v1/document-versions/{document['versionId']}/pages/1/annotations"
    body = {'clientId': 'concurrent-note', 'type': 'comment', 'text': 'One shared request',
            'geometry': {'points': [[20, 30]]}}
    barrier = threading.Barrier(2)

    def create(_):
        barrier.wait(timeout=5)
        return client.post(endpoint, json=body)

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(create, range(2)))
    assert [response.status_code for response in responses] == [201, 201]
    assert responses[0].json()['id'] == responses[1].json()['id']
    snapshots = history(client, responses[0].json()['id'])
    assert len(snapshots) == 1 and snapshots[0]['operation'] == 'created'


def test_document_attachment_requests_are_idempotent_and_can_be_relinked_with_new_intent(client):
    document = upload(client)
    other_document = upload(client)
    work(client)
    issue = client.post('/api/v1/buildings/demo-building/issues', json=issue_payload()).json()
    endpoint = f"/api/v1/issues/{issue['id']}/document-attachments"
    body = {'versionId': document['versionId'], 'page': 1, 'requestId': 'link-1'}
    attached = client.post(endpoint, json=body).json()
    assert client.post(endpoint, json=body).json()['id'] == attached['id']
    assert client.post(endpoint, json={**body, 'requestId': 'duplicate-link'}).status_code == 409
    assert client.post(endpoint, json={**body, 'versionId': other_document['versionId']}).status_code == 409
    assert len(history(client, issue['id'])) == 2
    url = history(client, issue['id'])[-1]['snapshot']['attachments'][0]['url']
    assert client.delete(f"/api/v1/attachments/{attached['id']}?entityRevision=1").status_code == 200
    assert client.post(endpoint, json=body).status_code == 409
    assert client.post(endpoint, json={**body, 'requestId': 'link-2'}).status_code == 201
    assert client.get(url).content == client.get(f"/api/v1/document-versions/{document['versionId']}/file").content
    assert [row['entityRevision'] for row in history(client, issue['id'])] == [1, 2, 3, 4]


def test_failed_transaction_and_competing_edits_leave_one_committed_revision(client, monkeypatch):
    from workspace.core import history as H
    issue = client.post('/api/v1/buildings/demo-building/issues', json=issue_payload()).json()
    real_record = H.record_revision

    def fail_after_snapshot(*args, **kwargs):
        real_record(*args, **kwargs)
        raise RuntimeError('synthetic failure after snapshot')

    with monkeypatch.context() as patch:
        patch.setattr(H, 'record_revision', fail_after_snapshot)
        with pytest.raises(RuntimeError, match='synthetic failure'):
            client.patch(f"/api/v1/issues/{issue['id']}", json={'entityRevision': 1, 'title': 'Rolled back'})
    assert client.get(f"/api/v1/issues/{issue['id']}").json()['title'] == issue['title']
    assert len(history(client, issue['id'])) == 1
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda title: client.patch(f"/api/v1/issues/{issue['id']}", json={'entityRevision': 1, 'title': title}), ['A', 'B']))
    assert sorted(response.status_code for response in responses) == [200, 409]
    assert [row['entityRevision'] for row in history(client, issue['id'])] == [1, 2]


def legacy_database(tmp_path):
    db = Database(f'sqlite:///{tmp_path / "legacy.db"}', tmp_path / 'legacy')
    db.migrate(seed_demo=True)
    content = b'legacy attachment'
    blob_path = db.root / 'blobs' / 'legacy'
    blob_path.parent.mkdir()
    blob_path.write_bytes(content)
    with db.transaction() as session:
        session.add(Entity(id='old-issue', kind='issue', building_id='demo-building', entity_revision=4,
                           created_at='2020-01-02T00:00:00+00:00', data={'title': 'Only known current text', 'description': '', 'status': 'open', 'sources': []}))
        session.add(Entity(id='old-attachment', kind='attachment', building_id='demo-building', parent_id='old-issue',
                           data={'kind': 'uploadedBlob', 'filename': 'legacy.txt', 'blobPath': 'blobs/legacy', 'sha256': hashlib.sha256(content).hexdigest()}))
        session.add(Document(id='legacy-model', building_id='demo-building', kind='model', title='Legacy model'))
        session.flush()
        session.add_all([Version(id='legacy-preview', document_id='legacy-model', sequence=1, revision='A', filename='model.ifc',
                                 blob_path='blobs/legacy', sha256=hashlib.sha256(content).hexdigest(), status='ready', manifest={'objects': []}),
                         Version(id='legacy-converted', document_id='legacy-model', sequence=2, revision='B', filename='model.ifc',
                                 blob_path='blobs/legacy', sha256=hashlib.sha256(content).hexdigest(), status='ready', manifest={'objects': []})])
        session.flush()
        session.add(Generation(id='known-current', version_id='legacy-converted', status='ready', config={'parser': 'old'}))
        session.get(Version, 'legacy-converted').generation_id = 'known-current'
        session.execute(update(SchemaVersion).values(version=1))
    EntityRevision.__table__.drop(db.engine)
    return db


def test_explicit_upgrade_marks_current_baseline_without_inventing_older_revisions(tmp_path):
    db = legacy_database(tmp_path)
    with pytest.raises(RuntimeError, match='upgrade required'):
        db.migrate()
    result = db.upgrade()
    assert result['baselines'] == 1
    db.migrate()
    assert db.upgrade()['baselines'] == 0
    with db.transaction() as session:
        rows = session.scalars(select(EntityRevision)).all()
        assert len(rows) == 1 and rows[0].entity_revision == 4 and rows[0].operation == 'baseline'
        assert rows[0].recorded_at != rows[0].snapshot['createdAt'] and rows[0].snapshot['createdAt'].startswith('2020')
        assert rows[0].snapshot['attachments'][0]['blobPath'] == 'blobs/legacy'
        preview = session.get(Version, 'legacy-preview')
        generation = session.get(Generation, preview.generation_id)
        assert generation.config['parser'] == 'legacy-manifest-baseline'
        assert generation.config['baselineRecordedAt']
        assert session.get(Generation, 'known-current').config['manifest'] == {'objects': []}


def test_old_backup_restores_into_new_schema_and_keeps_original_unchanged(tmp_path):
    old = legacy_database(tmp_path)
    archive = tmp_path / 'old-backup.zip'
    backup(old, archive)
    restored = restore(archive, tmp_path / 'upgraded-copy')
    restored.migrate()
    with restored.transaction() as session:
        assert session.get(SchemaVersion, 2) is not None
        assert session.scalar(select(EntityRevision)).operation == 'baseline'
    with old.transaction() as session:
        assert session.get(SchemaVersion, 1) is not None
    assert (restored.root / 'blobs/legacy').read_bytes() == b'legacy attachment'


def test_backup_keeps_superseded_model_generation_artifacts(tmp_path):
    db = Database(f'sqlite:///{tmp_path / "model.db"}', tmp_path / 'models')
    db.migrate(seed_demo=True)
    manifests = []
    for filename in ('original', 'old-mesh', 'new-mesh'):
        path = db.root / 'blobs' / filename
        path.parent.mkdir(exist_ok=True)
        content = filename.encode()
        path.write_bytes(content)
        manifests.append({'artifactPath': f'blobs/{filename}', 'artifactSha256': hashlib.sha256(content).hexdigest()})
    with db.transaction() as session:
        session.add(Document(id='model', building_id='demo-building', kind='model', title='Model'))
        session.flush()
        session.add(Version(id='v', document_id='model', sequence=1, revision='A', filename='same.ifc',
                            blob_path='blobs/original', sha256=manifests[0]['artifactSha256'], manifest=manifests[2]))
        session.flush()
        session.add_all([Generation(id='old', version_id='v', status='ready', config={'manifest': manifests[1]}),
                         Generation(id='new', version_id='v', status='ready', config={'manifest': manifests[2]})])
    archive = tmp_path / 'generations.zip'
    assert backup(db, archive)['files'] == 3
    restored = restore(archive, tmp_path / 'model-restored')
    with restored.transaction() as session:
        old = session.get(Generation, 'old').config['manifest']
        assert (restored.root / old['artifactPath']).read_bytes() == b'old-mesh'
