"""Workspace jobs indexing."""
from copy import deepcopy

from sqlalchemy import select, update

from workspace.core.db import Chunk
from workspace.core.db import Document
from workspace.core.db import Generation
from workspace.core.db import Page
from workspace.core.db import Version
from workspace.core.db import uid
from workspace.documents.pdf_extract import PARSER as PDF_PARSER
from workspace.core.entities import required
from workspace.jobs import queue as job_queue
from workspace.models.generations import freeze_current_model_generation


def process_version(database, job_id, token):
    generation_id = uid()
    with database.transaction() as session:
        job = job_queue.owns(session, job_id, token)
        version = required(session, Version, job.payload['versionId'])
        document = required(session, Document, version.document_id)
        from workspace.core.blobstore import blobs
        version_id, source_path, model = version.id, blobs(database).path(version.blob_path, version.sha256), document.kind == 'model'
        if model:
            freeze_current_model_generation(session, version)
        if version.active_job_id == job.id:
            if not version.generation_id:
                version.status = 'processing'
            version.index_status = 'running'
        session.add(Generation(id=generation_id, version_id=version.id, config={'parser': 'ifcopenshell-mesh-v1' if model else PDF_PARSER, 'retrieval': 'local-lexical-v1', 'jobId': job.id}))
    manifest = None
    from workspace.cli.processing import run_bounded
    output_dir = database.root / 'artifacts' / version_id / generation_id
    if model:
        manifest = run_bounded('model', source_path, output_dir)
        artifact = (output_dir / manifest['artifactPath']).resolve()
        if not artifact.is_relative_to(output_dir.resolve()) or not artifact.is_file():
            raise ValueError('Converter returned an invalid artifact path')
        import hashlib
        with artifact.open('rb') as content:
            artifact_hash = hashlib.file_digest(content, 'sha256').hexdigest()
        artifact_key = str(artifact.relative_to(database.root))
        blobs(database).publish(artifact_key)
        manifest = {**manifest, 'artifactPath': artifact_key, 'artifactSha256': artifact_hash,
                    'artifactUrl': f'/api/v1/model-versions/{version_id}/artifact?generationId={generation_id}',
                    'indexGenerationId': generation_id}
        pages, chunks = [], []
    else:
        extracted = run_bounded('pdf', source_path, output_dir)
        pages, chunks = extracted['pages'], extracted['chunks']
    with database.transaction() as session:
        job = job_queue.owns(session, job_id, token)
        version = required(session, Version, version_id)
        generation = required(session, Generation, generation_id)
        if manifest:
            generation.config = {**generation.config, 'parser': manifest['converter'], 'manifest': deepcopy(manifest)}
        if not model:
            # Extraction results belong to the generation, unlike page geometry.
            generation.config = {**generation.config, 'pages': deepcopy(pages)}
        for page, content in chunks:
            session.add(Chunk(generation_id=generation_id, version_id=version_id, page=page, content=content))
        # Keep the first page geometry snapshot; extraction provenance is per generation.
        if not session.scalar(select(Page.id).where(Page.version_id == version_id).limit(1)):
            for metadata in pages:
                session.add(Page(version_id=version_id, number=metadata['page'], metadata_json=metadata))
        generation.status = 'ready'
        if version.active_job_id == job.id:
            version.status, version.index_status = 'ready', 'ready'
            version.page_count = len(pages)
            version.generation_id = generation_id
            if manifest:
                version.manifest = manifest
            # V2 finishing after V3 never regresses the current pointer.
            session.execute(update(Document).where(Document.id == version.document_id, Document.current_sequence < version.sequence)
                            .values(current_sequence=version.sequence, current_version_id=version.id))
        job.status, job.step = 'succeeded', 'published'
        job.result = {'versionId': version_id, 'indexGenerationId': generation_id, 'pageCount': len(pages), 'chunks': len(chunks)}
        job.lease_until, job.claim_token = None, None
