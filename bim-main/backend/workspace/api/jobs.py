"""Workspace jobs HTTP routes."""
import os

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select, update

from workspace.core import schemas as S
from workspace.core.db import Building
from workspace.core.db import Document
from workspace.core.db import Entity
from workspace.core.db import Job
from workspace.core.db import Version
from .dependencies import get_database
from workspace.core import entities as entity_store
from workspace.core import references as source_refs
from workspace.analysis import proposals
from workspace.documents import geometry as drawing_geometry
from workspace.issues import service as issue_service
from workspace.jobs import queue as job_queue, status as job_status
from workspace.jobs.queue import MAX_ATTEMPTS
from workspace.jobs.runner import process_pending

router = APIRouter()


@router.get('/buildings/{building_id}/jobs')
def list_jobs(building_id: str, db=Depends(get_database)):
    with db.transaction() as session:
        entity_store.required(session, Building, building_id)
        return [job_status.job_json(j, report_details=False) for j in session.scalars(select(Job).where(Job.building_id == building_id).order_by(Job.created_at.desc()).limit(100))]


@router.get('/jobs/{job_id}')
def get_job(job_id: str, db=Depends(get_database)):
    with db.transaction() as session:
        return job_status.job_json(entity_store.required(session, Job, job_id))


@router.post('/jobs/{job_id}/retry')
def retry_job(job_id: str, db=Depends(get_database)):
    with db.transaction() as session:
        row = entity_store.required(session, Job, job_id)
        if row.status != 'failed' or row.attempts >= MAX_ATTEMPTS:
            raise HTTPException(409, 'Only failed jobs below attempt limit can be retried')
        row.status, row.step, row.error = 'queued', 'queued', None
        if row.type in ('pdf-index', 'model-conversion'):
            version = entity_store.required(session, Version, row.payload['versionId'])
            if version.active_job_id != row.id:
                raise HTTPException(409, 'A newer processing job exists for this version')
            version.index_status = 'queued'
        return job_status.job_json(row)


@router.post('/jobs/{job_id}/cancel')
def cancel_job(job_id: str, db=Depends(get_database)):
    with db.transaction() as session:
        # Serialize with publication; a completed job stays completed.
        session.execute(update(Job).where(Job.id == job_id).values(attempts=Job.attempts))
        row = entity_store.required(session, Job, job_id)
        if row.status in ('queued', 'running'):
            row.status, row.step, row.claim_token, row.lease_until = 'cancelled', 'cancelled', None, None
            if row.type in ('pdf-index', 'model-conversion'):
                version = entity_store.required(session, Version, row.payload['versionId'])
                if version.active_job_id == row.id:
                    version.index_status = 'failed'
                    if not version.generation_id:
                        version.status = 'failed'
        return job_status.job_json(row)


@router.post('/document-versions/{version_id}/reindex', status_code=202)
def reindex(version_id: str, db=Depends(get_database)):
    with db.transaction() as session:
        version = entity_store.required(session, Version, version_id)
        doc = entity_store.required(session, Document, version.document_id)
        job = job_queue.queue_job(session, doc.building_id, 'model-conversion' if doc.kind == 'model' else 'pdf-index', {'versionId': version_id})
        version.active_job_id, version.index_status = job.id, 'queued'
        return {'versionId': version.id, 'jobId': job.id}


@router.post('/jobs/process-pending')
def run_pending(db=Depends(get_database)):
    if os.getenv('WORKSPACE_ENABLE_DEV_ENDPOINTS') != '1':
        raise HTTPException(404, 'Development endpoints are disabled')
    return {'processed': process_pending(db, 100)}


@router.post('/buildings/{building_id}/analysis-jobs', status_code=202)
def analysis_job(building_id: str, body: S.AnalysisInput, response: Response, db=Depends(get_database)):
    from workspace.core.observability import RequestTrace
    with RequestTrace(workflow='analysis-request', building_id=building_id) as trace:
        response.headers['X-Trace-Id'] = trace.trace_id
        with trace.span('persist'):
            return _queue_analysis(building_id, body, db, trace)


def _queue_analysis(building_id, body, db, trace):
    with db.transaction() as session:
        entity_store.required(session, Building, building_id)
        snapshots = []
        if len(set(body.versionIds)) != len(body.versionIds):
            raise HTTPException(422, 'Välj varje revision endast en gång.')
        for version_id in body.versionIds:
            version = source_refs.scoped_version(session, version_id, building_id, model=body.type == 'model-analysis')
            if not version.generation_id:
                raise HTTPException(409, 'Alla underlag måste vara indexerade före analys.')
            if body.type == 'model-analysis':
                from workspace.models.generations import model_generation
                _, manifest = model_generation(session, version)
                if not version.filename.lower().endswith('.ifc') or manifest.get('provisional'):
                    raise HTTPException(422, 'Geometrisk analys kräver en importerad IFC-originalfil.')
            snapshots.append({'versionId': version.id, 'generationId': version.generation_id})
        payload = body.model_dump() | {'sourceSnapshots': snapshots, 'traceId': trace.trace_id, 'traceContext': trace.context}
        if body.type == 'drawing-to-model':
            if len(body.versionIds) != 1:
                raise HTTPException(422, 'Välj exakt en kalibrerad ritningsrevision för modellprovet.')
            version, doc = drawing_geometry.page_for(session, body.versionIds[0], body.parameters.page)
            calibration = session.scalar(select(Entity).where(Entity.kind == 'calibration', Entity.parent_id == f'{version.id}:{body.parameters.page}'))
            if not calibration:
                raise HTTPException(409, 'Kalibrera källsidans skala före modellprovet.')
            payload['calibration'] = {**calibration.data, 'entityRevision': calibration.entity_revision}
        job = job_queue.queue_job(session, building_id, 'report-analysis' if body.type == 'report' else body.type, payload)
        trace.set_metadata(job_id=job.id)
        return {**job_status.job_json(job), 'jobId': job.id, 'traceId': trace.trace_id}


@router.get('/analysis-jobs/{job_id}/proposals')
def list_proposals(job_id: str, db=Depends(get_database)):
    with db.transaction() as session:
        entity_store.required(session, Job, job_id)
        return [proposals.proposal_json(session, e) for e in entity_store.entities(session, kind='proposal', parent_id=job_id)]


@router.get('/buildings/{building_id}/proposals')
def building_proposals(building_id: str, db=Depends(get_database)):
    with db.transaction() as session:
        entity_store.required(session, Building, building_id)
        return [proposals.proposal_json(session, e) for e in entity_store.entities(session, building_id, 'proposal')]


@router.patch('/proposals/{proposal_id}')
def patch_proposal(proposal_id: str, body: S.ProposalPatch, db=Depends(get_database)):
    with db.transaction() as session:
        session.execute(update(Entity).where(Entity.id == proposal_id).values(entity_revision=Entity.entity_revision))
        row = entity_store.entity(session, proposal_id, 'proposal')
        if row.data['status'] != 'pending':
            raise HTTPException(409, 'Only pending proposals can be corrected')
        patch = body.model_dump(exclude_unset=True)
        revision = patch.pop('entityRevision')
        if row.entity_revision != revision:
            raise HTTPException(409, 'Stale entityRevision')
        if 'modelDefinition' in patch:
            from workspace.analysis.schemas import DrawingDefinition
            from workspace.analysis.publication import publish_draft
            if row.data.get('proposalType') != 'model' or patch['modelDefinition'] is None:
                raise HTTPException(422, 'Only model proposals accept geometry edits')
            try:
                definition = DrawingDefinition.model_validate(patch['modelDefinition']).checked().model_dump()
            except ValueError as error:
                raise HTTPException(422, 'Invalid model definition') from error
            previous = row.data['modelDefinition']
            for field in ('versionId', 'page', 'width', 'height', 'metresPerPoint', 'method', 'observations'):
                if definition[field] != previous[field]:
                    raise HTTPException(422, 'Source, calibration and provenance cannot be changed in a proposal')
            _, preview_id = publish_draft(db, session, row.building_id, row.data['title'], definition, row.data['previewModelDocumentId'])
            patch['modelDefinition'], patch['previewModelVersionId'] = definition, preview_id
        if 'location' in patch:
            source_refs.validate_location(session, row.building_id, patch['location'])
            patch['placementStatus'] = 'placed' if patch['location'] else 'unplaced'
            patch['placementReviewed'] = True
        return entity_store.serialize(entity_store.mutate(session, row, revision, patch))


@router.post('/proposals/{proposal_id}/accept')
def accept_proposal(proposal_id: str, body: S.RevisionInput, db=Depends(get_database)):
    with db.transaction() as session:
        # Serialize decision and resulting issue/model publication together.
        session.execute(update(Entity).where(Entity.id == proposal_id).values(entity_revision=Entity.entity_revision))
        row = entity_store.entity(session, proposal_id, 'proposal')
        if row.data['status'] == 'accepted':
            # Retry acknowledges the exact revision used at acceptance only.
            if row.data.get('acceptedFromRevision') != body.entityRevision:
                raise HTTPException(409, 'Stale entityRevision')
            return entity_store.serialize(row)
        if row.data['status'] != 'pending':
            raise HTTPException(409, 'Proposal has already been rejected')
        if row.entity_revision != body.entityRevision:
            raise HTTPException(409, 'Stale entityRevision')
        if row.data.get('proposalType') == 'model':
            document = entity_store.required(session, Document, row.data['previewModelDocumentId'])
            document.archived, document.title = 0, row.data['title']
            document.entity_revision += 1
            entity_store.mutate(session, row, body.entityRevision, {'status': 'accepted', 'modelVersionId': row.data['previewModelVersionId'], 'acceptedFromRevision': body.entityRevision})
            return entity_store.serialize(row)
        from workspace.analysis.placement import proposal_location
        location = proposal_location(session, row)
        data = {'title': row.data['title'], 'description': row.data['description'], 'status': 'open',
                'location': location, 'sources': row.data['sources'], 'createRequestId': f'proposal:{row.id}'}
        issue = issue_service.create_issue(session, row.building_id, data)
        entity_store.mutate(session, row, body.entityRevision, {'status': 'accepted', 'issueId': issue.id,
                 'location': location, 'placementStatus': 'placed' if location else 'unplaced',
                 'acceptedFromRevision': body.entityRevision})
        return entity_store.serialize(row)


@router.post('/proposals/{proposal_id}/reject')
def reject_proposal(proposal_id: str, body: S.RevisionInput, db=Depends(get_database)):
    with db.transaction() as session:
        row = entity_store.entity(session, proposal_id, 'proposal')
        if row.data['status'] != 'pending':
            raise HTTPException(409, 'Only pending proposals can be rejected')
        return entity_store.serialize(entity_store.mutate(session, row, body.entityRevision, {'status': 'rejected'}))
