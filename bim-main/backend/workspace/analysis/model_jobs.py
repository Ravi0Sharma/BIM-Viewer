"""Frozen IFC analysis jobs; geometry runs outside the publication transaction."""
import json

from sqlalchemy import select

from workspace.core import entities as entity_store
from workspace.core import references as source_refs
from workspace.analysis.placement import analysis_location
from workspace.core.blobstore import blobs
from workspace.core.db import Document
from workspace.core.db import Entity
from workspace.models.generations import model_generation


def process_model_analysis(database, job_id, token):
    from workspace.core.observability import RequestTrace

    # Carry the chat request correlation into the existing worker lifecycle.
    with database.transaction() as session:
        from workspace.jobs.queue import owns
        job = owns(session, job_id, token)
        parent = job.payload.get('traceId')
    trace = RequestTrace(job_id=job_id, parent_trace_id=parent, workflow='model-analysis')
    status = 'failed'
    try:
        with trace.span('tool'):
            result = _process_model_analysis(database, job_id, token)
        status = 'completed'
        return result
    finally:
        trace.finish(status)


def _process_model_analysis(database, job_id, token):
    from workspace.jobs.queue import owns
    from workspace.cli.processing import run_bounded

    inputs = []
    with database.transaction() as session:
        job = owns(session, job_id, token)
        building_id, parameters = job.building_id, dict(job.payload['parameters'])
        for snapshot in job.payload['sourceSnapshots']:
            version = source_refs.scoped_version(session, snapshot['versionId'], building_id, model=True)
            document = entity_store.required(session, Document, version.document_id)
            generation, manifest = model_generation(session, version, snapshot['generationId'])
            inputs.append({'path': str(blobs(database).path(version.blob_path, version.sha256)),
                           'sha256': version.sha256, 'documentId': document.id, 'versionId': version.id,
                           'indexGenerationId': generation.id, 'title': document.title,
                           'revision': version.revision, 'filename': version.filename,
                           'manifest': {'objects': [{'id': obj['id']} for obj in manifest.get('objects', [])]}})
    output = database.root / 'analysis' / job_id / token
    output.mkdir(parents=True, exist_ok=True)
    request = output / 'request.json'
    request.write_text(json.dumps({'inputs': inputs, 'parameters': parameters}, ensure_ascii=False))
    analysis = run_bounded('model-analysis', request, output)
    # Do not trust an analysis result to attach evidence outside the frozen scope.
    allowed = {(item['versionId'], item['indexGenerationId']): item for item in inputs}
    findings = analysis.get('findings', [])
    if len(findings) > parameters['maxFindings']:
        raise ValueError('Analysen överskred den frysta fyndgränsen.')
    with database.transaction() as session:
        job = owns(session, job_id, token)
        proposals = []
        for index, finding in enumerate(findings):
            sources = finding.get('sources', [])
            if not sources:
                raise ValueError('Analysfynd saknar objektkällor.')
            for source in sources:
                original = allowed.get((source.get('versionId'), source.get('indexGenerationId')))
                if source.get('kind') != 'model' or not original or source.get('documentId') != original['documentId']:
                    raise ValueError('Analyskälla ligger utanför det frysta urvalet.')
            source_refs.validate_sources(session, building_id, sources)
            key = f'{job.id}:{index}'
            existing = session.scalar(select(Entity).where(Entity.building_id == building_id,
                Entity.kind == 'proposal', Entity.request_key == key))
            if existing:
                proposals.append(existing.id)
                continue
            location = analysis_location(session, building_id, finding)
            proposal = Entity(building_id=building_id, kind='proposal', parent_id=job.id, request_key=key,
                data={**finding, 'location': location, 'status': 'pending', 'placementStatus': 'placed' if location else 'unplaced',
                      'issueId': None, 'proposalType': 'issue'})
            session.add(proposal)
            session.flush()
            proposals.append(proposal.id)
        job.status, job.step = 'succeeded', 'review-ready'
        job.result = {'proposalIds': proposals, 'method': analysis['method'], 'analysis': analysis,
                      'note': 'Geometriska observationer. Granska avsikt, samordning och täckning före godkännande.'}
        job.claim_token, job.lease_until = None, None
