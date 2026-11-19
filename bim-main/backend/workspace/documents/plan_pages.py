"""Human-confirmed floor plans bind one physical PDF page to registered levels."""
from fastapi import HTTPException
from sqlalchemy import select, update

from workspace.core import entities as entity_store
from workspace.core.db import Building
from workspace.core.db import Document
from workspace.core.db import Entity
from workspace.core.db import Page
from workspace.core.db import Version
from workspace.core.db import now
from workspace.documents import geometry as drawing_geometry


def target(session, building_id, document_id, version_id, page, *, writing=False):
    if writing:
        # Lock before reading: SQLite ignores FOR UPDATE. This also serializes
        # creation with other page writes, version uploads and document archive.
        session.execute(update(Document).where(Document.id == document_id, Document.building_id == building_id)
                        .values(entity_revision=Document.entity_revision))
    building = entity_store.required(session, Building, building_id)
    document = entity_store.required(session, Document, document_id)
    if document.building_id != building_id:
        raise HTTPException(404, 'Document not found in building')
    version = entity_store.required(session, Version, version_id)
    if version.document_id != document.id:
        raise HTTPException(404, 'Version not found in document')
    if document.kind == 'model':
        raise HTTPException(422, 'Plan pages require a PDF document')
    if writing and (document.archived or version.status != 'ready'):
        raise HTTPException(409, 'Plan pages require an unarchived, ready document version')
    drawing_geometry.page_for(session, version.id, page)
    if not session.scalar(select(Page.id).where(Page.version_id == version.id, Page.number == page)):
        raise HTTPException(422, 'Page metadata is not ready')
    return building


def current(session, building_id, version_id, page):
    return session.scalar(select(Entity).where(Entity.building_id == building_id, Entity.kind == 'planPage',
                                                Entity.request_key == f'{version_id}:{page}'))


def confirmed_pages(session, building_id, files):
    """Freeze only confirmed heads for physical pages in this exact selection."""
    pages = {(item['document'].id, item['version'].id, page['page'])
             for item in files if item['document'].kind != 'model' and item['version'].status == 'ready'
             for page in item['pages']}
    if not pages:
        return []
    registered = {level.get('id') for level in entity_store.required(session, Building, building_id).levels
                  if isinstance(level, dict) and level.get('id')}
    result = []
    for row in session.scalars(select(Entity).where(Entity.building_id == building_id,
                                                   Entity.kind == 'planPage').order_by(Entity.id)):
        data = row.data
        levels = [key for key in data.get('levelIds', []) if key in registered]
        if (levels and data.get('confirmed') is True and data.get('buildingId') == building_id
                and (row.parent_id, data['versionId'], data['page']) in pages
                and data['documentId'] == row.parent_id):
            result.append({'entityId': row.id, 'entityRevision': row.entity_revision, 'levelIds': levels,
                           'documentId': row.parent_id, 'versionId': data['versionId'], 'page': data['page']})
    return result


def save(session, building_id, document_id, version_id, page, body):
    building = target(session, building_id, document_id, version_id, page, writing=True)
    registered = {level.get('id') for level in building.levels if isinstance(level, dict)}
    if any(level_id not in registered for level_id in body.levelIds):
        raise HTTPException(422, 'Unknown building level')
    row = current(session, building_id, version_id, page)
    data = {'buildingId': building_id, 'documentId': document_id, 'versionId': version_id, 'page': page,
            'levelIds': list(body.levelIds), 'confirmed': True, 'confirmedAt': now()}
    if row:
        return entity_store.mutate(session, row, body.entityRevision, data)
    if body.entityRevision != 0:
        raise HTTPException(409, 'Stale entityRevision; reload before saving')
    row = Entity(building_id=building_id, kind='planPage', parent_id=document_id,
                 request_key=f'{version_id}:{page}', data=data)
    session.add(row)
    from workspace.core.history import record_revision
    record_revision(session, row, 'created')
    return row


def remove(session, building_id, document_id, version_id, page, revision):
    target(session, building_id, document_id, version_id, page, writing=True)
    row = current(session, building_id, version_id, page)
    if row is None:
        raise HTTPException(404, 'Plan page link not found')
    # Keep the head and its revision token. Delayed creates cannot resurrect it.
    return entity_store.mutate(session, row, revision, {'levelIds': [], 'confirmed': False, 'confirmedAt': None}, operation='unlinked')
