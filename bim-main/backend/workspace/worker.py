"""Durable local/PostgreSQL queue. Run: python -m workspace.worker [--once]."""
import argparse
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
import re
import threading
import time

from sqlalchemy import select, update

from .db import Building, Chunk, Database, Document, Entity, Generation, Job, Page, Version, now, uid
from .model_generations import freeze_current_model_generation
from .service import required

LEASE_SECONDS = 120
MAX_ATTEMPTS = 3


def claim(database):
    with database.transaction() as session:
        timestamp = now()
        if session.bind.dialect.name == 'sqlite':
            # SQLite ignores FOR UPDATE; take its writer lock before observing
            # leases, so a stale recovery read cannot undo a fresh heartbeat.
            session.execute(update(Job).where(Job.status == 'running', Job.lease_until < timestamp).values(attempts=Job.attempts))
        # Lease recovery is in this queue, never a second independent retry system.
        expired = session.scalars(select(Job).where(Job.status == 'running', Job.lease_until < timestamp).with_for_update(skip_locked=True)).all()
        for job in expired:
            job.status = 'queued' if job.attempts < MAX_ATTEMPTS else 'failed'
            job.step = 'recovered' if job.status == 'queued' else 'attempt-limit'
            job.error = 'Worker lease expired; recovered' if job.status == 'queued' else 'Worker repeatedly lost its lease'
            job.claim_token = None
            job.lease_until = None
            if job.status == 'failed' and job.type in ('pdf-index', 'model-conversion'):
                version = session.get(Version, job.payload.get('versionId'))
                if version and version.active_job_id == job.id:
                    version.index_status = 'failed'
                    if not version.generation_id:
                        version.status = 'failed'
        session.flush()
        job = session.scalar(select(Job).where(Job.status == 'queued', Job.attempts < MAX_ATTEMPTS).order_by(Job.created_at, Job.id).with_for_update(skip_locked=True).limit(1))
        if not job:
            return None
        token = uid()
        lease = (datetime.now(timezone.utc) + timedelta(seconds=LEASE_SECONDS)).isoformat()
        result = session.execute(update(Job).where(Job.id == job.id, Job.status == 'queued').values(
            status='running', step='processing', attempts=Job.attempts+1, claim_token=token, lease_until=lease,
            error=None).execution_options(synchronize_session=False))
        return (job.id, token) if result.rowcount == 1 else None


def owns(session, job_id, token):
    if session.bind.dialect.name == 'sqlite':
        # Serializes ownership check and publication with cancel/lease changes.
        session.execute(update(Job).where(Job.id == job_id).values(attempts=Job.attempts))
    job = session.scalar(select(Job).where(Job.id == job_id).with_for_update())
    if not job or job.status != 'running' or job.claim_token != token or not job.lease_until or job.lease_until <= now():
        raise LostLease('Worker no longer owns this job')
    return job


class LostLease(RuntimeError):
    pass


def heartbeat(database, job_id, token, stopped):
    while not stopped.wait(20):
        try:
            with database.transaction() as session:
                result = session.execute(update(Job).where(Job.id == job_id, Job.claim_token == token, Job.status == 'running').values(
                    lease_until=(datetime.now(timezone.utc) + timedelta(seconds=LEASE_SECONDS)).isoformat()))
                if result.rowcount != 1:
                    return
        except Exception:
            # Publication still checks the claim token. A lost DB connection cannot publish stale data.
            return


def extract_pdf(path):
    from .pdf_engine import fitz
    pages = []
    chunks = []
    with fitz.open(path) as pdf:
        if pdf.needs_pass:
            raise ValueError('Password-protected PDF is not supported')
        if len(pdf) > 10000:
            raise ValueError('PDF exceeds 10000 page limit')
        for number, page in enumerate(pdf, 1):
            rotation = page.rotation
            # PyMuPDF's rotated transformation matrix omits CropBox/UserUnit.
            # Normalize only this in-memory page; original bytes are never saved.
            page.set_rotation(0)
            box = page.cropbox
            rectangle = page.rect
            unit_type, unit_value = pdf.xref_get_key(page.xref, 'UserUnit')
            user_unit = float(unit_value) if unit_type in ('int', 'real', 'float') else 1.0
            if not __import__('math').isfinite(user_unit) or user_unit <= 0:
                raise ValueError('PDF has an invalid UserUnit')
            metadata = {'page': number, 'width': rectangle.width, 'height': rectangle.height,
                        'rotation': rotation, 'cropBox': list(box), 'userUnit': user_unit,
                        'pdfToPage': list(page.transformation_matrix), 'coordinateSpace': 'pymupdf-unrotated-top-left-points'}
            text = page.get_text('text').strip()
            metadata['textStatus'] = 'ready' if text else 'no-text'
            pages.append(metadata)
            for start in range(0, len(text), 1200):
                part = text[start:start+1400]
                if part.strip():
                    chunks.append((number, part))
    if not pages:
        raise ValueError('PDF contains no pages')
    return pages, chunks


def process_version(database, job_id, token):
    generation_id = uid()
    with database.transaction() as session:
        job = owns(session, job_id, token)
        version = required(session, Version, job.payload['versionId'])
        document = required(session, Document, version.document_id)
        from .blobstore import blobs
        version_id, source_path, model = version.id, blobs(database).path(version.blob_path, version.sha256), document.kind == 'model'
        if model:
            freeze_current_model_generation(session, version)
        if version.active_job_id == job.id:
            if not version.generation_id:
                version.status = 'processing'
            version.index_status = 'running'
        session.add(Generation(id=generation_id, version_id=version.id, config={'parser': 'ifcopenshell-mesh-v1' if model else 'pymupdf-text-v1', 'retrieval': 'local-lexical-v1', 'jobId': job.id}))
    manifest = None
    from .processing import run_bounded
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
        job = owns(session, job_id, token)
        version = required(session, Version, version_id)
        generation = required(session, Generation, generation_id)
        if manifest:
            generation.config = {**generation.config, 'parser': manifest['converter'], 'manifest': deepcopy(manifest)}
        for page, content in chunks:
            session.add(Chunk(generation_id=generation_id, version_id=version_id, page=page, content=content))
        # Immutable source has immutable page metadata; a new generation adds chunks only.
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


def process_analysis(database, job_id, token):
    from .intelligence import analyze_report, drawing_definition, publish_draft
    from .blobstore import blobs
    with database.transaction() as session:
        job = owns(session, job_id, token)
        building_id, job_type, payload = job.building_id, job.type, dict(job.payload)
        sources = []
        for snapshot in payload.get('sourceSnapshots', []):
            version = required(session, Version, snapshot['versionId'])
            for chunk in session.scalars(select(Chunk).where(Chunk.generation_id == snapshot['generationId']).order_by(Chunk.page, Chunk.id)):
                sources.append({'documentId': version.document_id, 'versionId': version.id,
                                'indexGenerationId': snapshot['generationId'], 'chunkId': chunk.id,
                                'page': chunk.page, 'excerpt': chunk.content})
        if job_type == 'drawing-to-model':
            version = required(session, Version, payload['versionIds'][0])
            source_path = blobs(database).path(version.blob_path, version.sha256)
            source_document_id = version.document_id
    # Network/geometry work stays outside DB transactions and keeps its lease.
    if job_type == 'drawing-to-model':
        parameters = payload['parameters']
        definition = drawing_definition(source_path, payload['versionIds'][0], parameters['page'], {},
                                        payload['calibration']['metresPerPoint'], parameters['heightMetres'])
        source = {'documentId': source_document_id, 'versionId': definition['versionId'], 'page': definition['page']}
        findings = [{'title': 'Schematisk modell från ritning',
                     'description': 'Granska segment, skala och höjd. Detta är ett preliminärt geometriförslag.',
                     'sources': [source], 'location': None, 'method': definition['method'],
                     'proposalType': 'model', 'modelDefinition': definition,
                     'calibrationSnapshot': payload['calibration']}]
        method = definition['method']
    else:
        findings = analyze_report(sources)
        method = 'openai-structured-review'
        if findings is None:
            method = 'local-keyword-review'
            findings = []
            pattern = re.compile(r'\b(fel|brist|skada|läck|åtgärd|atgard|spricka|avvik|defekt|saknas|risk)', re.I)
            for source in sources:
                for line in [line.strip() for line in source['excerpt'].splitlines() if pattern.search(line)][:5]:
                    if len(findings) >= 100:
                        break
                    findings.append({'title': line[:180], 'description': line, 'sources': [{**source, 'excerpt': line[:1200]}],
                                     'location': None, 'method': method, 'proposalType': 'issue'})
    with database.transaction() as session:
        job = owns(session, job_id, token)
        proposals = []
        for index, finding in enumerate(findings):
            key = f'{job.id}:{index}'
            existing = session.scalar(select(Entity).where(Entity.building_id == building_id, Entity.kind == 'proposal', Entity.request_key == key))
            if existing:
                proposals.append(existing.id)
                continue
            data = {**finding, 'status': 'pending', 'placementStatus': 'unplaced', 'issueId': None}
            if finding.get('proposalType') == 'model':
                doc_id, version_id = publish_draft(database, session, building_id, finding['title'], finding['modelDefinition'])
                data.update(previewModelDocumentId=doc_id, previewModelVersionId=version_id)
            proposal = Entity(building_id=building_id, kind='proposal', parent_id=job.id, request_key=key, data=data)
            session.add(proposal)
            session.flush()
            proposals.append(proposal.id)
        job.status, job.step = 'succeeded', 'review-ready'
        job.result = {'proposalIds': proposals, 'method': method, 'note': 'Granska källor och förslag före godkännande.'}
        job.claim_token, job.lease_until = None, None


def process_next(database):
    claimed = claim(database)
    if not claimed:
        return False
    job_id, token = claimed
    stopped = threading.Event()
    pulse = threading.Thread(target=heartbeat, args=(database, job_id, token, stopped), daemon=True)
    pulse.start()
    try:
        with database.transaction() as session:
            job_type = owns(session, job_id, token).type
        if job_type in ('pdf-index', 'model-conversion'):
            process_version(database, job_id, token)
        else:
            process_analysis(database, job_id, token)
    except LostLease:
        pass
    except Exception as error:
        with database.transaction() as session:
            job = session.get(Job, job_id)
            if job and job.status == 'running' and job.claim_token == token:
                job.status, job.step, job.error = 'failed', 'failed', str(error)[:2000]
                job.claim_token, job.lease_until = None, None
                if job.type in ('pdf-index', 'model-conversion'):
                    version = required(session, Version, job.payload['versionId'])
                    if version.active_job_id == job.id:
                        version.index_status = 'failed'
                        if not version.generation_id:
                            version.status = 'failed'
                for generation in session.scalars(select(Generation).where(Generation.version_id == job.payload.get('versionId'), Generation.status == 'running')):
                    if generation.config.get('jobId') == job_id:
                        generation.status = 'failed'
    finally:
        stopped.set()
        pulse.join(timeout=1)
    return True


def process_pending(database, maximum=100):
    count = 0
    while count < maximum and process_next(database):
        count += 1
    return count


def run_loop(database, stopped):
    while not stopped.is_set():
        if not process_next(database):
            stopped.wait(1)


def main():
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parents[2] / '.env')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='Process queued jobs then exit')
    args = parser.parse_args()
    database = Database()
    database.migrate()
    if args.once:
        print(f'Processed {process_pending(database)} job(s)')
    else:
        try:
            run_loop(database, threading.Event())
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
