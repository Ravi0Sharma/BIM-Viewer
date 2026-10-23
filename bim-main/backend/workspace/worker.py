"""Durable local/PostgreSQL queue. Run: python -m workspace.worker [--once]."""
import argparse
import logging
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
import re
import threading
import time

from sqlalchemy import select, update
from sqlalchemy.exc import InterfaceError, OperationalError, TimeoutError as DatabaseTimeout

from .db import Building, Chunk, Database, Document, Entity, Generation, Job, Page, Version, now, uid
from .model_generations import freeze_current_model_generation
from .pdf_extract import PARSER as PDF_PARSER, extract_pdf
from .service import required

LEASE_SECONDS = 120
MAX_ATTEMPTS = 3
HEARTBEAT_SECONDS = 20
RETRY_MAX_SECONDS = 30
HEALTH_STALE_SECONDS = 90
DATABASE_ERRORS = (InterfaceError, OperationalError, DatabaseTimeout)
logger = logging.getLogger(__name__)


class WorkerHealth:
    """Process-local progress, refreshed by polling and active-job heartbeats."""
    def __init__(self):
        self.progress = ('starting', time.monotonic())

    def record(self, status):
        self.progress = (status, time.monotonic())

    def status(self):
        status, checked = self.progress
        return 'stale' if time.monotonic() - checked > HEALTH_STALE_SECONDS else status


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


def heartbeat(database, job_id, token, stopped, health=None):
    while not stopped.wait(HEARTBEAT_SECONDS):
        try:
            with database.transaction() as session:
                job = owns(session, job_id, token)
                job.lease_until = (datetime.now(timezone.utc) + timedelta(seconds=LEASE_SECONDS)).isoformat()
            if health:
                health.record('ok')
        except LostLease:
            return
        except Exception:
            if health:
                health.record('retrying')
            logger.warning('Worker heartbeat failed; retrying in %s seconds', HEARTBEAT_SECONDS)
            # Never revive an expired lease. Publication still checks ownership.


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
        session.add(Generation(id=generation_id, version_id=version.id, config={'parser': 'ifcopenshell-mesh-v1' if model else PDF_PARSER, 'retrieval': 'local-lexical-v1', 'jobId': job.id}))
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


def process_analysis(database, job_id, token):
    with database.transaction() as session:
        model_analysis = owns(session, job_id, token).type == 'model-analysis'
    if model_analysis:
        from .model_analysis_jobs import process_model_analysis
        return process_model_analysis(database, job_id, token)
    from .intelligence import analyze_report, drawing_definition, publish_draft
    from .report_coverage import build_report_coverage, MAX_LOCAL_FINDINGS, MAX_LOCAL_FINDINGS_PER_BLOCK
    from .blobstore import blobs
    with database.transaction() as session:
        job = owns(session, job_id, token)
        building_id, job_type, payload = job.building_id, job.type, dict(job.payload)
        sources, documents = [], []
        for snapshot in payload.get('sourceSnapshots', []):
            version = required(session, Version, snapshot['versionId'])
            generation = required(session, Generation, snapshot['generationId'])
            if generation.version_id != version.id:
                raise ValueError('Analysens generation tillhör en annan revision.')
            document = required(session, Document, version.document_id)
            pages = deepcopy(generation.config.get('pages', []))
            known_pages = {page['page'] for page in pages}
            documents.append({'documentId': document.id, 'versionId': version.id,
                              'indexGenerationId': generation.id, 'title': document.title,
                              'revision': version.revision, 'totalPages': version.page_count, 'pages': pages,
                              'extractionMetadataKnown': set(range(1, version.page_count + 1)).issubset(known_pages)
                              and 'pages' in generation.config})
            for chunk in session.scalars(select(Chunk).where(Chunk.generation_id == snapshot['generationId'],
                                                            Chunk.version_id == version.id).order_by(Chunk.page, Chunk.id)):
                sources.append({'documentId': version.document_id, 'versionId': version.id,
                                'indexGenerationId': snapshot['generationId'], 'chunkId': chunk.id,
                                'page': chunk.page, 'excerpt': chunk.content})
        if job_type == 'drawing-to-model':
            version = required(session, Version, payload['versionIds'][0])
            source_path = blobs(database).path(version.blob_path, version.sha256)
            source_document_id = version.document_id
    # Network/geometry work stays outside DB transactions and keeps its lease.
    report_analysis = None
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
        def report_progress(completed, total):
            with database.transaction() as session:
                current = owns(session, job_id, token)
                progress = {'completedBatches': completed, 'totalBatches': total}
                if (current.result or {}).get('reportProgress') != progress:
                    current.result = {**(current.result or {}), 'reportProgress': progress}
                    current.step = f'report-analysis:{completed}/{total}'

        analysis = analyze_report(sources, progress=report_progress)
        method = 'openai-structured-review'
        if analysis is None:
            method = 'local-keyword-review'
            findings = []
            findings_truncated = False
            reviewed_characters = [len(source['excerpt']) for source in sources]
            pattern = re.compile(r'\b(fel|brist|skada|läck|åtgärd|atgard|spricka|avvik|defekt|saknas|risk)', re.I)
            for source in sources:
                matches = [line.strip() for line in source['excerpt'].splitlines() if pattern.search(line)]
                findings_truncated |= len(matches) > MAX_LOCAL_FINDINGS_PER_BLOCK
                selected = matches[:MAX_LOCAL_FINDINGS_PER_BLOCK]
                remaining = MAX_LOCAL_FINDINGS - len(findings)
                findings_truncated |= len(selected) > remaining
                for line in selected[:remaining]:
                    findings.append({'title': line[:180], 'description': line, 'sources': [{**source, 'excerpt': line[:1200]}],
                                     'location': None, 'method': method, 'proposalType': 'issue'})
        else:
            findings = analysis['findings']
            reviewed_characters = analysis['reviewedCharacters']
            findings_truncated = analysis['findingsTruncated']
        report_analysis = build_report_coverage(sources, documents, reviewed_characters, method, findings_truncated)
        if analysis is not None:
            report_analysis['batches'] = analysis['batches']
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
        if report_analysis is not None:
            job.result = {**job.result, 'reportAnalysis': report_analysis}
        job.claim_token, job.lease_until = None, None


def process_next(database, health=None):
    claimed = claim(database)
    if health:
        health.record('ok')
    if not claimed:
        return False
    job_id, token = claimed
    stopped = threading.Event()
    pulse = threading.Thread(target=heartbeat, args=(database, job_id, token, stopped, health), daemon=True)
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
    except DATABASE_ERRORS:
        # Commit may have succeeded despite a lost response. Let the queue read
        # durable state and recover the lease; never overwrite success or cancel.
        raise
    except Exception as error:
        with database.transaction() as session:
            try:
                job = owns(session, job_id, token)
            except LostLease:
                pass
            else:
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


def run_loop(database, stopped, health=None):
    health = health or WorkerHealth()
    delay = 1
    try:
        while not stopped.is_set():
            try:
                processed = process_next(database, health)
            except Exception as error:
                health.record('retrying')
                # Do not log DB URLs, query parameters or document contents.
                logger.warning('Worker iteration failed (%s); retrying in %s seconds', type(error).__name__, delay)
                stopped.wait(delay)
                delay = min(delay * 2, RETRY_MAX_SECONDS)
            else:
                delay = 1
                if not processed:
                    stopped.wait(1)
    finally:
        health.record('stopped')


def main():
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parents[2] / '.env')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='Process queued jobs then exit')
    args = parser.parse_args()
    database = Database()
    database.migrate()
    try:
        if args.once:
            print(f'Processed {process_pending(database)} job(s)')
        else:
            run_loop(database, threading.Event())
    except KeyboardInterrupt:
        pass
    finally:
        from .observability import shutdown_langfuse
        shutdown_langfuse()
        database.engine.dispose()


if __name__ == '__main__':
    main()
