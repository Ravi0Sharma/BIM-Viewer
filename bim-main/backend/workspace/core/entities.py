"""Workspace entities."""
from fastapi import HTTPException
from sqlalchemy import select, update

from workspace.core.db import Entity
from workspace.core.schemas import finite


def required(session, cls, object_id):
    row = session.get(cls, object_id)
    if row is None:
        raise HTTPException(404, f'{cls.__name__} not found')
    return row


def entity(session, object_id, kind=None):
    row = required(session, Entity, object_id)
    if kind and row.kind != kind:
        raise HTTPException(404, f'{kind} not found')
    return row


def entities(session, building_id=None, kind=None, parent_id=None):
    query = select(Entity).order_by(Entity.created_at, Entity.id)
    if building_id is not None:
        query = query.where(Entity.building_id == building_id)
    if kind is not None:
        query = query.where(Entity.kind == kind)
    if parent_id is not None:
        query = query.where(Entity.parent_id == parent_id)
    return session.scalars(query).all()


def serialize(row):
    data = {**row.data, 'id': row.id, 'entityRevision': row.entity_revision, 'createdAt': row.created_at}
    if row.kind == 'attachment':
        data.pop('blobPath', None)
    return data


def mutate(session, row, revision, patch, operation='updated'):
    if revision != row.entity_revision:
        raise HTTPException(409, 'Stale entityRevision; reload before saving')
    from workspace.core.history import TRACKED_KINDS
    from workspace.core.history import ensure_baseline
    from workspace.core.history import lock_revision
    from workspace.core.history import record_revision
    if row.kind in TRACKED_KINDS:
        lock_revision(session, row, revision)
    ensure_baseline(session, row)
    data = {**row.data, **patch}
    finite(data)
    result = session.execute(update(Entity).where(Entity.id == row.id, Entity.entity_revision == revision)
                             .values(data=data, entity_revision=revision+1).execution_options(synchronize_session=False))
    if result.rowcount != 1:
        raise HTTPException(409, 'Concurrent change; reload before saving')
    session.expire(row)
    session.refresh(row)
    record_revision(session, row, operation)
    return row
