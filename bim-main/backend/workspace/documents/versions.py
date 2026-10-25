"""Workspace documents versions."""
import hashlib
import os

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import defer

from workspace.core import entities as entity_store
from workspace.core.db import Document
from workspace.core.db import Version
from workspace.core.db import uid
from workspace.jobs import queue as job_queue


def version_json(row):
    return {'id': row.id, 'documentId': row.document_id, 'revision': row.revision, 'sequence': row.sequence,
            'filename': row.filename, 'sha256': row.sha256, 'pageCount': row.page_count,
            'status': row.status, 'indexStatus': row.index_status, 'indexGenerationId': row.generation_id,
            'createdAt': row.created_at}


def document_json(session, row):
    versions = session.scalars(select(Version).options(defer(Version.manifest)).where(Version.document_id == row.id).order_by(Version.sequence)).all()
    return {'id': row.id, 'title': row.title, 'kind': row.kind, 'discipline': row.discipline,
            'levelId': row.level_id, 'currentVersionId': row.current_version_id, 'entityRevision': row.entity_revision,
            'planPages': [entity_store.serialize(link) for link in entity_store.entities(session, row.building_id, 'planPage', row.id)],
            'versions': [version_json(v) for v in versions]}


async def store_upload(database, upload, publish=True):
    """Stream an original into a fresh immutable path; never replace by filename."""
    blob_id = uid()
    folder = database.root / 'blobs' / blob_id[:2]
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / blob_id
    digest = hashlib.sha256()
    total = 0
    limit = int(os.getenv('WORKSPACE_MAX_UPLOAD_MB', '100')) * 1024 * 1024
    try:
        with path.open('xb') as target:
            while chunk := await upload.read(1024 * 1024):
                total += len(chunk)
                if total > limit:
                    raise HTTPException(413, 'File exceeds configured upload limit')
                digest.update(chunk)
                target.write(chunk)
            target.flush()
            os.fsync(target.fileno())
        if not total:
            raise HTTPException(422, 'Empty file')
        if publish:
            from workspace.core.blobstore import blobs
            blobs(database).publish(str(path.relative_to(database.root)))
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    return str(path.relative_to(database.root)), digest.hexdigest(), total


def add_version(session, document, filename, blob_path, digest, revision=''):
    # Acquiring the document write lock serializes sequence allocation on both DBs.
    session.execute(update(Document).where(Document.id == document.id).values(entity_revision=Document.entity_revision + 1))
    from sqlalchemy import func
    sequence = (session.scalar(select(func.max(Version.sequence)).where(Version.document_id == document.id)) or 0) + 1
    version = Version(document_id=document.id, sequence=sequence, revision=revision or f'R{sequence}',
                      filename=filename, blob_path=blob_path, sha256=digest)
    session.add(version)
    session.flush()
    job = job_queue.queue_job(session, document.building_id, 'model-conversion' if document.kind == 'model' else 'pdf-index', {'versionId': version.id})
    version.active_job_id = job.id
    return version, job
