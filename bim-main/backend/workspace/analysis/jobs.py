"""Workspace analysis jobs."""
from copy import deepcopy
import re

from sqlalchemy import select

from workspace.core.db import Chunk
from workspace.core.db import Document
from workspace.core.db import Entity
from workspace.core.db import Generation
from workspace.core.db import Version
from workspace.core.entities import required
from workspace.jobs import queue as job_queue


def process_analysis(database, job_id, token):
    with database.transaction() as session:
        model_analysis = job_queue.owns(session, job_id, token).type == 'model-analysis'
    if model_analysis:
        from workspace.analysis.model_jobs import process_model_analysis
        return process_model_analysis(database, job_id, token)
    from workspace.analysis.report import analyze_report
    from workspace.analysis.drawing import drawing_definition
    from workspace.analysis.publication import publish_draft
    from workspace.analysis.coverage import build_report_coverage
    from workspace.analysis.coverage import MAX_LOCAL_FINDINGS
    from workspace.analysis.coverage import MAX_LOCAL_FINDINGS_PER_BLOCK
    from workspace.core.blobstore import blobs
    with database.transaction() as session:
        job = job_queue.owns(session, job_id, token)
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
                current = job_queue.owns(session, job_id, token)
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
        job = job_queue.owns(session, job_id, token)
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
