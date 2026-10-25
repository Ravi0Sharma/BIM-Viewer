"""Workspace documents HTTP routes."""
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select, update
from sqlalchemy.orm import defer

from workspace.core import schemas as S
from workspace.core.blobstore import blobs
from workspace.core.db import Building
from workspace.core.db import Chunk
from workspace.core.db import Document
from workspace.core.db import Generation
from workspace.core.db import Page
from workspace.core.db import Version
from .dependencies import get_database
from workspace.core import entities as entity_store
from workspace.documents import geometry as drawing_geometry, versions as document_versions

router = APIRouter()


async def upload_document(db, building_id, file, title, kind, discipline, level_id, revision, document_id=None):
    name = Path((file.filename or 'upload').replace('\\', '/')).name[:300]
    extension = Path(name).suffix.lower()
    if (kind == 'model' and extension != '.ifc') or (kind != 'model' and extension != '.pdf'):
        raise HTTPException(422, 'Upload .ifc for a model or .pdf for a document')
    with db.transaction() as session:
        building = entity_store.required(session, Building, building_id)
        if level_id and level_id not in {l['id'] for l in building.levels}:
            raise HTTPException(422, 'Unknown level')
    path, digest, size = await document_versions.store_upload(db, file)
    try:
        with db.transaction() as session:
            if document_id:
                document = entity_store.required(session, Document, document_id)
            else:
                document = Document(building_id=building_id, title=(title or name)[:300], kind=kind,
                                    discipline=discipline, level_id=level_id or None)
                session.add(document)
                session.flush()
            version, job = document_versions.add_version(session, document, name, path, digest, revision)
            session.flush()
            session.refresh(document)
            return {'document': document_versions.document_json(session, document), 'version': document_versions.version_json(version), 'versionId': version.id, 'jobId': job.id}
    except BaseException:
        (db.root / path).unlink(missing_ok=True)
        raise


@router.post('/buildings/{building_id}/documents', status_code=202)
async def create_document(building_id: str, file: UploadFile = File(...), title: str = Form(''), kind: str = Form('document'),
                          discipline: str = Form(''), levelId: str = Form(''), revision: str = Form(''), db=Depends(get_database)):
    if kind not in ('drawing', 'report', 'document'):
        raise HTTPException(422, 'Invalid document kind')
    return await upload_document(db, building_id, file, title, kind, discipline, levelId, revision)


@router.post('/buildings/{building_id}/models', status_code=202)
async def create_model(building_id: str, file: UploadFile = File(...), title: str = Form(''), discipline: str = Form('A'),
                       levelId: str = Form(''), revision: str = Form(''), db=Depends(get_database)):
    return await upload_document(db, building_id, file, title, 'model', discipline, levelId, revision)


@router.post('/documents/{document_id}/versions', status_code=202)
@router.post('/models/{document_id}/versions', status_code=202)
async def create_version(document_id: str, file: UploadFile = File(...), revision: str = Form(''), db=Depends(get_database)):
    with db.transaction() as session:
        document = entity_store.required(session, Document, document_id)
        values = document.building_id, document.title, document.kind, document.discipline, document.level_id
    return await upload_document(db, values[0], file, values[1], values[2], values[3], values[4], revision, document_id)


@router.get('/documents/{document_id}/versions')
@router.get('/models/{document_id}/versions')
def list_versions(document_id: str, db=Depends(get_database)):
    with db.transaction() as session:
        entity_store.required(session, Document, document_id)
        return [document_versions.version_json(v) for v in session.scalars(select(Version).options(defer(Version.manifest)).where(Version.document_id == document_id).order_by(Version.sequence))]


@router.patch('/documents/{document_id}')
def patch_document(document_id: str, body: S.DocumentPatch, db=Depends(get_database)):
    with db.transaction() as session:
        row = entity_store.required(session, Document, document_id)
        patch = body.model_dump(exclude_unset=True)
        revision = patch.pop('entityRevision')
        if patch.get('levelId'):
            building = entity_store.required(session, Building, row.building_id)
            if patch['levelId'] not in {l['id'] for l in building.levels}:
                raise HTTPException(422, 'Unknown level')
        values = {({'levelId': 'level_id'}.get(k, k)): v for k, v in patch.items()}
        updated = session.execute(update(Document).where(Document.id == row.id, Document.entity_revision == revision).values(**values, entity_revision=revision+1))
        if updated.rowcount != 1:
            raise HTTPException(409, 'Stale entityRevision')
        session.refresh(row)
        return document_versions.document_json(session, row)


@router.delete('/documents/{document_id}')
def archive_document(document_id: str, entityRevision: int = Query(ge=1), db=Depends(get_database)):
    with db.transaction() as session:
        entity_store.required(session, Document, document_id)
        result = session.execute(update(Document).where(Document.id == document_id, Document.entity_revision == entityRevision).values(archived=1, entity_revision=entityRevision+1))
        if result.rowcount != 1:
            raise HTTPException(409, 'Stale entityRevision')
        return {'ok': True}


@router.get('/document-versions/{version_id}/file')
@router.get('/model-versions/{version_id}/file')
def version_file(version_id: str, db=Depends(get_database)):
    with db.transaction() as session:
        version = entity_store.required(session, Version, version_id)
        path, filename = blobs(db).path(version.blob_path, version.sha256), version.filename
    if not path.is_file():
        raise HTTPException(404, 'Original file is missing')
    return FileResponse(path, filename=filename)


@router.get('/buildings/{building_id}/documents/{document_id}/versions/{version_id}/plan-pages/{page}')
def get_plan_page(building_id: str, document_id: str, version_id: str, page: int, db=Depends(get_database)):
    from workspace.documents import plan_pages as plan_pages
    with db.transaction() as session:
        plan_pages.target(session, building_id, document_id, version_id, page)
        row = plan_pages.current(session, building_id, version_id, page)
        return entity_store.serialize(row) if row else None


@router.put('/buildings/{building_id}/documents/{document_id}/versions/{version_id}/plan-pages/{page}')
def put_plan_page(building_id: str, document_id: str, version_id: str, page: int,
                  body: S.PlanPageInput, db=Depends(get_database)):
    from workspace.documents import plan_pages as plan_pages
    with db.transaction() as session:
        return entity_store.serialize(plan_pages.save(session, building_id, document_id, version_id, page, body))


@router.delete('/buildings/{building_id}/documents/{document_id}/versions/{version_id}/plan-pages/{page}')
def delete_plan_page(building_id: str, document_id: str, version_id: str, page: int,
                     entityRevision: int = Query(ge=1), db=Depends(get_database)):
    from workspace.documents import plan_pages as plan_pages
    with db.transaction() as session:
        return entity_store.serialize(plan_pages.remove(session, building_id, document_id, version_id, page, entityRevision))


@router.get('/document-versions/{version_id}/pages')
def version_pages(version_id: str, db=Depends(get_database)):
    with db.transaction() as session:
        version = entity_store.required(session, Version, version_id)
        generation = session.get(Generation, version.generation_id) if version.generation_id else None
        if generation and 'pages' in generation.config:
            return generation.config['pages']
        return [p.metadata_json for p in session.scalars(select(Page).where(Page.version_id == version_id).order_by(Page.number))]


@router.get('/document-versions/{version_id}/pages/{page}/text')
def page_text(version_id: str, page: int, db=Depends(get_database)):
    with db.transaction() as session:
        version, _ = drawing_geometry.page_for(session, version_id, page)
        chunks = session.scalars(select(Chunk).where(Chunk.version_id == version_id, Chunk.generation_id == version.generation_id, Chunk.page == page)).all()
        return {'versionId': version_id, 'page': page, 'text': '\n'.join(c.content for c in chunks), 'indexGenerationId': version.generation_id}


@router.get('/model-versions/{version_id}/manifest')
def model_manifest(version_id: str, request: Request, generationId: str | None = None,
                   view: Literal['full', 'viewer'] = 'full', db=Depends(get_database)):
    from workspace.models.generations import model_generation
    with db.transaction() as session:
        version = session.scalar(select(Version).options(defer(Version.manifest)).where(Version.id == version_id))
        if version is None:
            raise HTTPException(404, 'Version not found')
        _, manifest = model_generation(session, version, generationId, viewer=view == 'viewer',
                                       viewer_cache=request.app.state.viewer_manifests)
        return {k: v for k, v in manifest.items() if k != 'artifactPath'} | {'versionId': version.id}


@router.get('/model-versions/{version_id}/artifact')
def model_artifact(version_id: str, request: Request, generationId: str | None = None, db=Depends(get_database)):
    from workspace.models.generations import model_generation
    with db.transaction() as session:
        version = session.scalar(select(Version).options(defer(Version.manifest)).where(Version.id == version_id))
        if version is None:
            raise HTTPException(404, 'Version not found')
        _, manifest = model_generation(session, version, generationId, viewer=True,
                                       viewer_cache=request.app.state.viewer_manifests)
        path = blobs(db).path(manifest['artifactPath'], manifest.get('artifactSha256'))
    if not path.is_file():
        raise HTTPException(404, 'Artifact is missing')
    return FileResponse(path, media_type='application/json')
