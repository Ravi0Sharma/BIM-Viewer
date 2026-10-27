"""Workspace issues HTTP routes."""
from pathlib import Path
import hashlib
import json

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, Response
from fastapi.responses import FileResponse
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from workspace.core import schemas as S
from workspace.core.blobstore import blobs
from workspace.core.db import Building
from workspace.core.db import Entity
from workspace.core.db import Version
from .dependencies import get_database
from workspace.core import entities as entity_store
from workspace.core import references as source_refs
from workspace.documents import geometry as drawing_geometry, versions as document_versions
from workspace.issues import service as issue_service

router = APIRouter()


@router.get('/buildings/{building_id}/issues')
def list_issues(building_id: str, db=Depends(get_database)):
    with db.transaction() as session:
        entity_store.required(session, Building, building_id)
        return [issue_service.issue_json(session, e) for e in entity_store.entities(session, building_id, 'issue')]


@router.post('/buildings/{building_id}/issues', status_code=201)
def create_issue(building_id: str, body: S.IssueInput, db=Depends(get_database)):
    try:
        with db.transaction() as session:
            return issue_service.issue_json(session, issue_service.create_issue(session, building_id, body.model_dump()))
    except IntegrityError:
        # Concurrent retry of the same request key: compare again after rollback.
        with db.transaction() as session:
            return issue_service.issue_json(session, issue_service.create_issue(session, building_id, body.model_dump()))


@router.get('/issues/{issue_id}')
def get_issue(issue_id: str, db=Depends(get_database)):
    with db.transaction() as session:
        return issue_service.issue_json(session, entity_store.entity(session, issue_id, 'issue'))


@router.post('/issues/{issue_id}/rechecks', status_code=202)
def recheck_issue(issue_id: str, response: Response, db=Depends(get_database)):
    from workspace.issues.rechecks import baselines, issue_recheck
    from .jobs import analysis_job
    with db.transaction() as session:
        issue = entity_store.entity(session, issue_id, 'issue')
        summary = issue_recheck(session, issue)
        if not summary or not summary['canRecheck']:
            raise HTTPException(409, 'Spårbart modellfynd och färdiga aktuella modellrevisioner krävs för återkontroll.')
        target = next(t for t in baselines(session, issue.building_id) if t['issueId'] == issue.id)
        body = S.AnalysisInput(type='model-analysis',
                               versionIds=[item['versionId'] for item in summary['currentVersions']],
                               parameters=target['parameters'])
        building_id = issue.building_id
    return analysis_job(building_id, body, response, db)


@router.get('/buildings/{building_id}/entities/{entity_id}/revisions')
def entity_revisions(building_id: str, entity_id: str, db=Depends(get_database)):
    from workspace.core.db import EntityRevision
    from workspace.core.history import revision_json
    with db.transaction() as session:
        entity_store.required(session, Building, building_id)
        rows = session.scalars(select(EntityRevision).where(EntityRevision.building_id == building_id,
                                                            EntityRevision.entity_id == entity_id)
                               .order_by(EntityRevision.entity_revision)).all()
        if not rows:
            raise HTTPException(404, 'Entity history not found in building')
        return [revision_json(row) for row in rows]


@router.get('/buildings/{building_id}/entities/{entity_id}/revisions/{revision}')
def entity_revision(building_id: str, entity_id: str, revision: int, db=Depends(get_database)):
    from workspace.core.history import revision_json
    from workspace.core.history import scoped_revision
    with db.transaction() as session:
        return revision_json(scoped_revision(session, building_id, entity_id, revision))


@router.get('/buildings/{building_id}/entities/{entity_id}/revisions/{revision}/attachments/{attachment_id}/file')
def revision_attachment_file(building_id: str, entity_id: str, revision: int, attachment_id: str, db=Depends(get_database)):
    from workspace.core.history import scoped_revision
    with db.transaction() as session:
        saved = scoped_revision(session, building_id, entity_id, revision)
        attachment = next((item for item in saved.snapshot.get('attachments', []) if item['id'] == attachment_id), None)
        if attachment is None:
            raise HTTPException(404, 'Attachment not found in entity revision')
        if attachment['kind'] == 'documentVersionReference':
            version = source_refs.scoped_version(session, attachment['versionId'], building_id, model=False)
            path, filename = blobs(db).path(version.blob_path, version.sha256), version.filename
        else:
            path, filename = blobs(db).path(attachment['blobPath'], attachment.get('sha256')), attachment['filename']
    if not path.is_file():
        raise HTTPException(404, 'Historical attachment file is missing')
    return FileResponse(path, filename=filename)


@router.patch('/issues/{issue_id}')
def patch_issue(issue_id: str, body: S.IssuePatch, db=Depends(get_database)):
    with db.transaction() as session:
        row = entity_store.entity(session, issue_id, 'issue')
        patch = body.model_dump(exclude_unset=True)
        revision = patch.pop('entityRevision')
        source_refs.validate_location(session, row.building_id, patch.get('location'))
        if 'location' in patch:
            patch['analysisPlacementDisabled'] = True
        if 'sources' in patch:
            source_refs.validate_sources(session, row.building_id, patch['sources'])
        return issue_service.issue_json(session, entity_store.mutate(session, row, revision, patch))


@router.delete('/issues/{issue_id}')
def delete_issue(issue_id: str, entityRevision: int = Query(ge=1), db=Depends(get_database)):
    from workspace.core.history import ensure_baseline
    from workspace.core.history import lock_revision
    from workspace.core.history import record_revision
    with db.transaction() as session:
        row = entity_store.entity(session, issue_id, 'issue')
        if row.entity_revision != entityRevision:
            raise HTTPException(409, 'Stale entityRevision')
        lock_revision(session, row, entityRevision)
        ensure_baseline(session, row)
        record_revision(session, row, 'deleted', revision=entityRevision + 1)
        for attachment in entity_store.entities(session, kind='attachment', parent_id=row.id):
            session.delete(attachment)
        deleted = session.execute(__import__('sqlalchemy').delete(Entity).where(Entity.id == row.id, Entity.entity_revision == entityRevision))
        if deleted.rowcount != 1:
            raise HTTPException(409, 'Stale entityRevision')
        return {'ok': True}


@router.post('/issues/{issue_id}/document-attachments', status_code=201)
def reference_attachment(issue_id: str, body: S.AttachmentReference, db=Depends(get_database)):
    from workspace.core.history import ensure_baseline
    from workspace.core.history import reject_retired_request
    with db.transaction() as session:
        session.execute(update(Entity).where(Entity.id == issue_id).values(entity_revision=Entity.entity_revision))
        issue = entity_store.entity(session, issue_id, 'issue')
        version = source_refs.scoped_version(session, body.versionId, issue.building_id, model=False)
        if body.page:
            drawing_geometry.page_for(session, version.id, body.page)
        key = f'reference:{issue.id}:{body.requestId}' if body.requestId else f'{issue.id}:{version.id}:{body.page or "all"}'
        digest = hashlib.sha256(json.dumps([version.id, body.page]).encode()).hexdigest()
        existing = session.scalar(select(Entity).where(Entity.kind == 'attachment', Entity.building_id == issue.building_id, Entity.request_key == key))
        if existing:
            if body.requestId and existing.request_hash == digest:
                return entity_store.serialize(existing)
            raise HTTPException(409, 'Document revision reference exists or requestId was reused with different content')
        if any(attachment.data.get('kind') == 'documentVersionReference'
               and attachment.data.get('versionId') == version.id and attachment.data.get('page') == body.page
               for attachment in entity_store.entities(session, kind='attachment', parent_id=issue.id)):
            raise HTTPException(409, 'Document revision reference already exists')
        reject_retired_request(session, issue.building_id, 'attachment', key, issue.id)
        ensure_baseline(session, issue)
        row = Entity(kind='attachment', building_id=issue.building_id, parent_id=issue.id, request_key=key, request_hash=digest,
                     data={'kind': 'documentVersionReference', 'versionId': version.id, 'documentId': version.document_id,
                           'page': body.page, 'filename': version.filename, 'status': 'ready'})
        session.add(row)
        session.flush()
        entity_store.mutate(session, issue, issue.entity_revision, {}, operation='attachment_added')
        return entity_store.serialize(row)


@router.post('/issues/{issue_id}/attachments', status_code=201)
async def upload_attachment(issue_id: str, file: UploadFile = File(...), requestId: str = Form(''), db=Depends(get_database)):
    from workspace.core.history import ensure_baseline
    from workspace.core.history import reject_retired_request
    if len(requestId) > 100:
        raise HTTPException(422, 'requestId must be at most 100 characters')
    with db.transaction() as session:
        building_id = entity_store.entity(session, issue_id, 'issue').building_id
    # Hash before publication, so a lost-response retry creates no extra blob.
    path, digest, size = await document_versions.store_upload(db, file, publish=False)
    filename = Path((file.filename or 'bilaga').replace('\\', '/')).name
    key = f'upload:{issue_id}:{requestId}' if requestId else None
    request_hash = hashlib.sha256(json.dumps([filename, digest, size]).encode()).hexdigest()
    try:
        with db.transaction() as session:
            session.execute(update(Entity).where(Entity.id == issue_id).values(entity_revision=Entity.entity_revision))
            issue = entity_store.entity(session, issue_id, 'issue')
            existing = session.scalar(select(Entity).where(Entity.kind == 'attachment', Entity.building_id == building_id, Entity.request_key == key)) if key else None
            if existing:
                if existing.request_hash != request_hash:
                    raise HTTPException(409, 'requestId was reused with different attachment content')
                result = entity_store.serialize(existing)
            else:
                reject_retired_request(session, building_id, 'attachment', key, issue_id)
                ensure_baseline(session, issue)
                blobs(db).publish(path)
                row = Entity(kind='attachment', building_id=building_id, parent_id=issue_id,
                             request_key=key, request_hash=request_hash,
                             data={'kind': 'uploadedBlob', 'filename': filename, 'blobPath': path,
                                   'sha256': digest, 'size': size, 'status': 'ready'})
                session.add(row)
                session.flush()
                entity_store.mutate(session, issue, issue.entity_revision, {}, operation='attachment_added')
                result = entity_store.serialize(row)
        if existing:
            (db.root / path).unlink(missing_ok=True)
        return result
    except BaseException:
        (db.root / path).unlink(missing_ok=True)
        raise


@router.get('/attachments/{attachment_id}/file')
def attachment_file(attachment_id: str, db=Depends(get_database)):
    with db.transaction() as session:
        row = entity_store.entity(session, attachment_id, 'attachment')
        if row.data['kind'] == 'documentVersionReference':
            version = entity_store.required(session, Version, row.data['versionId'])
            path, filename = blobs(db).path(version.blob_path, version.sha256), version.filename
        else:
            path, filename = blobs(db).path(row.data['blobPath'], row.data.get('sha256')), row.data['filename']
    if not path.is_file():
        raise HTTPException(404, 'Attachment file is missing')
    return FileResponse(path, filename=filename)


@router.delete('/attachments/{attachment_id}')
def remove_attachment(attachment_id: str, entityRevision: int = Query(ge=1), db=Depends(get_database)):
    from workspace.core.history import ensure_baseline
    with db.transaction() as session:
        row = entity_store.entity(session, attachment_id, 'attachment')
        session.execute(update(Entity).where(Entity.id == row.parent_id).values(entity_revision=Entity.entity_revision))
        issue = entity_store.entity(session, row.parent_id, 'issue')
        if row.entity_revision != entityRevision:
            raise HTTPException(409, 'Stale entityRevision')
        ensure_baseline(session, issue)
        deleted = session.execute(__import__('sqlalchemy').delete(Entity).where(Entity.id == row.id, Entity.entity_revision == entityRevision))
        if deleted.rowcount != 1:
            raise HTTPException(409, 'Stale entityRevision')
        entity_store.mutate(session, issue, issue.entity_revision, {}, operation='attachment_removed')
        return {'ok': True}
