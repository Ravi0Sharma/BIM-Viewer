"""Workspace issues service."""
import hashlib
import json

from fastapi import HTTPException
from sqlalchemy import select, update

from workspace.core import entities as entity_store
from workspace.core import references as source_refs
from workspace.core.db import Building
from workspace.core.db import Entity


def issue_json(session, row):
    from workspace.analysis.placement import legacy_issue_location
    from workspace.issues.rechecks import issue_recheck
    return {**entity_store.serialize(row), 'analysisLocation': legacy_issue_location(session, row),
            'recheck': issue_recheck(session, row),
            'attachments': [entity_store.serialize(a) for a in entity_store.entities(session, kind='attachment', parent_id=row.id)]}


def create_issue(session, building_id, data):
    # Serialize request-key lookup with creation and its journal publication.
    # Otherwise a concurrent create can publish history after our lookup and be
    # mistaken for a retired request before the uniqueness retry is reached.
    session.execute(update(Building).where(Building.id == building_id).values(name=Building.name))
    entity_store.required(session, Building, building_id)
    key = data['createRequestId']
    from copy import deepcopy
    request_data = deepcopy(data)
    if request_data.get('location') and not request_data['location'].get('modelGenerations'):
        request_data['location'].pop('modelGenerations', None)
    if request_data.get('location') and request_data['location'].get('indexGenerationId') is None:
        request_data['location'].pop('indexGenerationId', None)
    canonical = json.dumps(request_data, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)
    digest = hashlib.sha256(canonical.encode()).hexdigest()
    existing = session.scalar(select(Entity).where(Entity.building_id == building_id, Entity.kind == 'issue', Entity.request_key == key))
    if existing:
        if existing.request_hash != digest:
            raise HTTPException(409, 'createRequestId was already used with different content')
        return existing
    data = deepcopy(data)
    source_refs.validate_location(session, building_id, data.get('location'))
    source_refs.validate_sources(session, building_id, data.get('sources', []))
    from workspace.core.history import reject_retired_request
    reject_retired_request(session, building_id, 'issue', key)
    row = Entity(building_id=building_id, kind='issue', request_key=key, request_hash=digest, data=data)
    session.add(row)
    session.flush()
    from workspace.core.history import record_revision
    record_revision(session, row, 'created')
    return row
