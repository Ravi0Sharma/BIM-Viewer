"""Version-bound, human-confirmed plan-page links use isolated synthetic PDFs."""
from concurrent.futures import ThreadPoolExecutor
import threading

import pytest
from sqlalchemy import delete, select

from workspace.core.db import Document
from workspace.core.db import Entity
from workspace.core.db import EntityRevision
from workspace.core.db import Page
from workspace.core.db import Version
from workspace.cli.maintenance import backup
from workspace.cli.maintenance import restore
from helpers import pdf, upload, work


def endpoint(document, page=1, building='demo-building'):
    return (f"/api/v1/buildings/{building}/documents/{document['document']['id']}"
            f"/versions/{document['versionId']}/plan-pages/{page}")


def payload(revision=0, levels=None):
    return {'entityRevision': revision, 'levelIds': levels or ['plan1'], 'confirmed': True}


def history(client, link):
    response = client.get(f"/api/v1/buildings/demo-building/entities/{link['id']}/revisions")
    assert response.status_code == 200, response.text
    return response.json()


def test_exact_page_links_keep_history_and_never_transfer_to_new_file_revision(client, tmp_path):
    original = upload(client, pdf('Original A', blank=True))
    work(client)
    path = endpoint(original, 2)
    assert client.get(path).json() is None
    saved = client.put(path, json=payload(levels=['plan1', 'plan2']))
    assert saved.status_code == 200, saved.text
    saved = saved.json()
    assert saved['page'] == 2 and saved['versionId'] == original['versionId']
    assert saved['confirmed'] is True and saved['confirmedAt']
    assert saved['levelIds'] == ['plan1', 'plan2'] and saved['entityRevision'] == 1
    revised = upload(client, pdf('New B'), document_id=original['document']['id'])
    work(client)
    assert client.get(endpoint(revised)).json() is None
    document = client.get('/api/v1/buildings/demo-building/workspace').json()['documents'][0]
    assert document['currentVersionId'] == revised['versionId']
    assert document['kind'] == 'report' and document['levelId'] is None
    assert document['planPages'] == [saved]
    assert client.get(endpoint(revised, 2)).status_code == 422
    changed = client.put(path, json=payload(1, ['plan2'])).json()
    assert changed['entityRevision'] == 2
    removed = client.delete(path, params={'entityRevision': 2})
    assert removed.status_code == 200, removed.text
    removed = removed.json()
    assert removed['confirmed'] is False and removed['levelIds'] == []
    assert removed['confirmedAt'] is None and removed['entityRevision'] == 3
    assert client.get(path).json() == removed
    assert client.put(path, json=payload()).status_code == 409
    assert client.delete(path, params={'entityRevision': 2}).status_code == 409
    relinked = client.put(path, json=payload(3)).json()
    assert relinked['id'] == saved['id'] and relinked['entityRevision'] == 4
    snapshots = history(client, saved)
    assert [row['operation'] for row in snapshots] == ['created', 'updated', 'unlinked', 'updated']
    assert snapshots[0]['snapshot']['levelIds'] == ['plan1', 'plan2']
    assert snapshots[2]['snapshot']['confirmed'] is False
    assert all(row['snapshot']['versionId'] == original['versionId'] for row in snapshots)
    # Reindexing the same immutable PDF cannot change the confirmed page identity.
    assert client.post(f"/api/v1/document-versions/{original['versionId']}/reindex").status_code == 202
    work(client)
    assert client.get(path).json() == relinked
    archive = tmp_path / 'plans.zip'
    backup(client.app.state.database, archive)
    restored = restore(archive, tmp_path / 'restored-plans')
    with restored.transaction() as session:
        head = session.get(Entity, saved['id'])
        assert head.kind == 'planPage' and head.entity_revision == 4
        assert head.data['versionId'] == original['versionId'] and head.data['page'] == 2
        rows = session.scalars(select(EntityRevision).where(EntityRevision.entity_id == head.id)
                               .order_by(EntityRevision.entity_revision)).all()
        assert [row.snapshot['levelIds'] for row in rows] == [['plan1', 'plan2'], ['plan2'], [], ['plan1']]


def test_plan_page_requires_explicit_confirmation_registered_levels_and_revision(client):
    document = upload(client)
    work(client)
    path = endpoint(document)
    invalid = [
        {'entityRevision': 0, 'levelIds': ['plan1']},
        {**payload(), 'confirmed': False}, {**payload(), 'confirmed': 1},
        {**payload(), 'confirmed': 'true'}, {**payload(), 'levelIds': []},
        {**payload(), 'levelIds': ['plan1', 'plan1']}, {**payload(), 'levelIds': ['unknown']},
        {**payload(), 'levelIds': [1]}, {**payload(), 'entityRevision': True},
        {**payload(), 'entityRevision': '0'}, {**payload(), 'entityRevision': -1},
        {**payload(), 'versionId': 'another-version'}, {**payload(), 'page': 2},
    ]
    for body in invalid:
        response = client.put(path, json=body)
        assert response.status_code == 422, (body, response.text)
    assert client.put(path, json=payload(1)).status_code == 409
    assert client.get(path).json() is None
    assert client.put(path, json=payload()).status_code == 200
    assert client.put(path, json=payload()).status_code == 409
    assert client.put(path, json=payload(2)).status_code == 409
    with client.app.state.database.transaction() as session:
        assert len(session.scalars(select(EntityRevision).where(EntityRevision.kind == 'planPage')).all()) == 1


def test_plan_page_validates_building_document_ready_pdf_and_real_page(client):
    first = upload(client)
    assert client.put(endpoint(first), json=payload()).status_code == 409
    work(client)
    other_building = client.post('/api/v1/buildings', json={'name': 'Other', 'levels': [{'id': 'other-plan'}]}).json()['id']
    second = upload(client, building=other_building)
    work(client)
    assert client.put(endpoint(first, building=other_building), json=payload()).status_code == 404
    assert client.get(endpoint(first, building=other_building)).status_code == 404
    mismatch = endpoint(first).replace(first['versionId'], second['versionId'])
    assert client.put(mismatch, json=payload()).status_code == 404
    assert client.put(endpoint(second, building=other_building), json=payload()).status_code == 422
    assert client.put(endpoint(second, building=other_building), json=payload(levels=['other-plan'])).status_code == 200
    for page in (0, -1, 2):
        assert client.put(endpoint(first, page), json=payload()).status_code == 422
    assert client.put(endpoint(first, 'true'), json=payload()).status_code == 422
    db = client.app.state.database
    with db.transaction() as session:
        document = session.get(Document, first['document']['id'])
        document.kind = 'model'
    assert client.put(endpoint(first), json=payload()).status_code == 422
    with db.transaction() as session:
        document = session.get(Document, first['document']['id'])
        document.kind = 'drawing'
        document.archived = 1
    assert client.put(endpoint(first), json=payload()).status_code == 409
    with db.transaction() as session:
        session.get(Document, first['document']['id']).archived = 0
        session.execute(delete(Page).where(Page.version_id == first['versionId']))
    assert client.put(endpoint(first), json=payload()).status_code == 422


def test_competing_plan_page_creates_and_edits_allow_one_winner(client):
    document = upload(client)
    work(client)
    path = endpoint(document)

    def compete(revision):
        barrier = threading.Barrier(2)

        def save(level):
            barrier.wait(timeout=5)
            return client.put(path, json=payload(revision, [level]))

        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = list(pool.map(save, ['plan1', 'plan2']))
        assert sorted(response.status_code for response in responses) == [200, 409]
        return next(response.json() for response in responses if response.status_code == 200)

    first = compete(0)
    second = compete(1)
    assert first['id'] == second['id'] and second['entityRevision'] == 2
    assert [row['entityRevision'] for row in history(client, first)] == [1, 2]
    assert client.delete(path, params={'entityRevision': 2}).status_code == 200
    assert client.put(path, json=payload(1)).status_code == 409
    assert client.put(path, json=payload(0)).status_code == 409
    assert client.get(path).json()['confirmed'] is False


def test_plan_page_head_and_history_roll_back_together(client, monkeypatch):
    from workspace.core import history as H
    document = upload(client)
    work(client)
    path = endpoint(document)
    saved = client.put(path, json=payload()).json()
    original_record = H.record_revision

    def fail_after_snapshot(*args, **kwargs):
        original_record(*args, **kwargs)
        raise RuntimeError('synthetic history failure')

    with monkeypatch.context() as patch:
        patch.setattr(H, 'record_revision', fail_after_snapshot)
        with pytest.raises(RuntimeError, match='synthetic history failure'):
            client.put(path, json=payload(1, ['plan2']))
        with pytest.raises(RuntimeError, match='synthetic history failure'):
            client.delete(path, params={'entityRevision': 1})
    assert client.get(path).json() == saved
    assert len(history(client, saved)) == 1
