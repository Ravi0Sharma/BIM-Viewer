"""Immutable snapshots of user-authored evidence, independent of the current row."""
from copy import deepcopy

from fastapi import HTTPException
from sqlalchemy import select, update

from workspace.core.db import Entity
from workspace.core.db import EntityRevision


TRACKED_KINDS = ('issue', 'annotation', 'planPage')


def lock_revision(session, row, revision):
    result = session.execute(update(Entity).where(Entity.id == row.id, Entity.entity_revision == revision)
                             .values(entity_revision=revision).execution_options(synchronize_session=False))
    if result.rowcount != 1:
        raise HTTPException(409, 'Stale entityRevision')
    session.refresh(row)


def reject_retired_request(session, building_id, kind, key, parent_id=None):
    """A delayed create/upload retry must not resurrect deleted evidence."""
    if not key:
        return
    query = select(EntityRevision).where(EntityRevision.building_id == building_id,
                                          EntityRevision.kind == ('issue' if kind == 'attachment' else kind))
    if kind != 'attachment':
        query = query.where(EntityRevision.operation == 'deleted')
    elif parent_id:
        query = query.where(EntityRevision.entity_id == parent_id)
    rows = session.scalars(query)
    for saved in rows:
        candidates = saved.snapshot.get('attachments', []) if kind == 'attachment' else [saved.snapshot]
        if any(item.get('_requestKey') == key for item in candidates):
            raise HTTPException(409, 'This request belongs to previously removed evidence; use a new request ID')


def snapshot_entity(session, row, revision=None):
    data = deepcopy(row.data)
    data.update(id=row.id, kind=row.kind, entityRevision=revision or row.entity_revision,
                createdAt=row.created_at, _requestKey=row.request_key, _requestHash=row.request_hash)
    if row.kind == 'issue':
        attachments = session.scalars(select(Entity).where(Entity.kind == 'attachment', Entity.parent_id == row.id)
                                      .order_by(Entity.created_at, Entity.id))
        data['attachments'] = [{**deepcopy(attachment.data), 'id': attachment.id,
                                'entityRevision': attachment.entity_revision, 'createdAt': attachment.created_at,
                                '_requestKey': attachment.request_key, '_requestHash': attachment.request_hash}
                               for attachment in attachments]
    return data


def record_revision(session, row, operation='updated', revision=None):
    if row.kind not in TRACKED_KINDS:
        return None
    session.flush()
    result = EntityRevision(building_id=row.building_id, entity_id=row.id, kind=row.kind,
                            entity_revision=revision or row.entity_revision, operation=operation,
                            snapshot=snapshot_entity(session, row, revision))
    session.add(result)
    session.flush()
    return result


def ensure_baseline(session, row):
    if row.kind not in TRACKED_KINDS:
        return None
    existing = session.scalar(select(EntityRevision.id).where(EntityRevision.entity_id == row.id,
                                                              EntityRevision.entity_revision == row.entity_revision))
    return None if existing else record_revision(session, row, 'baseline')


def scoped_revision(session, building_id, entity_id, revision):
    result = session.scalar(select(EntityRevision).where(EntityRevision.building_id == building_id,
                                                         EntityRevision.entity_id == entity_id,
                                                         EntityRevision.entity_revision == revision))
    if result is None:
        raise HTTPException(404, 'Entity revision not found in building')
    return result


def revision_json(row):
    data = deepcopy(row.snapshot)
    data.pop('_requestKey', None)
    data.pop('_requestHash', None)
    for attachment in data.get('attachments', []):
        attachment.pop('blobPath', None)
        attachment.pop('_requestKey', None)
        attachment.pop('_requestHash', None)
        attachment['url'] = (f'/api/v1/buildings/{row.building_id}/entities/{row.entity_id}'
                             f'/revisions/{row.entity_revision}/attachments/{attachment["id"]}/file')
    return {'buildingId': row.building_id, 'entityId': row.entity_id, 'entityKind': row.kind,
            'entityRevision': row.entity_revision, 'operation': row.operation,
            'recordedAt': row.recorded_at, 'snapshot': data}
