"""Issue continuity across exact revisions, incomplete runs, and chat replay."""
from copy import deepcopy
import json

import pytest

from test_model_analysis_jobs import client, enqueue
from workspace.core.db import Document, Generation, Job, Version
from workspace.jobs.runner import process_next
from workspace.models.finding_identity import finding_key


def engine(monkeypatch, *, found=True, checked=True, distance=.2, tolerance=.002):
    def run(kind, path, output):
        request = json.loads(path.read_text())
        identity = request['inputs'][0]
        sources = [{k: identity[k] for k in ('documentId', 'versionId', 'indexGenerationId')}
                   | {'kind': 'model', 'objectId': object_id} for object_id in ('a', 'b')]
        finding = {'title': 'Skärning', 'description': 'Granska skärning', 'sources': sources,
                   'method': 'ifcopenshell-triangle-intersection', 'classification': 'protrusion',
                   'points': [[0, 0, 0], [.2, 0, 0]], 'distanceMetres': distance}
        return {'method': 'ifcopenshell-triangle-intersection-and-pipe-ports-v1',
                'engineVersion': 'test-engine', 'coordinateFrame': 'ifc-engineering-y-up', 'units': 'metres', 'axes': 'Y_UP',
                'parameters': {'toleranceMetres': tolerance, 'mode': 'all'},
                'coverage': {'complete': checked, 'models': [{k: identity[k] for k in ('documentId', 'versionId', 'indexGenerationId')}]},
                'summary': {'truncated': False}, 'findings': [finding] if found else [],
                'rechecks': [{'findingKey': t['findingKey'], 'checked': checked, 'findings': [finding] if found else []}
                            for t in request.get('recheckTargets', []) if t['findingKey']]}
    monkeypatch.setattr('workspace.cli.processing.run_bounded', run)


def accept(client, monkeypatch):
    engine(monkeypatch)
    job_id = enqueue(client).json()['id']
    assert process_next(client.app.state.database)
    proposal = client.get(f'/api/v1/analysis-jobs/{job_id}/proposals').json()[0]
    response = client.post(f"/api/v1/proposals/{proposal['id']}/accept", json={'entityRevision': 1})
    assert response.status_code == 200, response.text
    return response.json()['issueId'], job_id


def revision(client, *, version_id='v2', generation='g2', objects=('a', 'b')):
    with client.app.state.database.transaction() as session:
        old = session.get(Version, 'v1')
        manifest = {'objects': [{'id': object_id} for object_id in objects]}
        if version_id != 'v1':
            session.add(Version(id=version_id, document_id='model', sequence=2, revision='B', filename='test.ifc',
                                sha256=old.sha256, blob_path=old.blob_path, status='ready', index_status='ready',
                                generation_id=generation, manifest=manifest))
            session.flush()
        else:
            old.generation_id, old.manifest = generation, manifest
        session.add(Generation(id=generation, version_id=version_id, status='ready', config={'manifest': manifest}))
        session.get(Document, 'model').current_version_id = version_id


def issue(client, issue_id):
    response = client.get(f'/api/v1/issues/{issue_id}')
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.parametrize('options,status', [
    ({}, 'persists'), ({'distance': .3}, 'reassess'), ({'found': False}, 'resolved'),
    ({'found': False, 'checked': False}, 'not_checked'), ({'found': False, 'tolerance': .01}, 'reassess'),
])
def test_same_issue_new_evidence_and_four_distinct_statuses(client, monkeypatch, options, status):
    issue_id, original_job = accept(client, monkeypatch)
    original = issue(client, issue_id)
    revision(client)
    assert issue(client, issue_id)['recheck']['status'] == 'reassess'
    response = client.post(f'/api/v1/issues/{issue_id}/rechecks')
    assert response.status_code == 202, response.text
    new_job = response.json()['id']
    engine(monkeypatch, **options)
    assert process_next(client.app.state.database)
    updated = issue(client, issue_id)
    assert updated['recheck']['status'] == status, updated['recheck']
    history = updated['recheck']['history']
    assert [h['jobId'] for h in history] == [original_job, new_job]
    assert history[0]['sources'][0]['versionId'] == 'v1'
    if status != 'not_checked':
        assert history[1]['sources'][0]['versionId'] == 'v2'
    assert updated['id'] == original['id'] and updated['entityRevision'] == original['entityRevision']
    assert updated['location'] == original['location'] and updated['status'] == 'open'
    assert updated['sources'] == original['sources']
    assert client.get(f'/api/v1/analysis-jobs/{new_job}/proposals').json() == []
    assert len(client.get('/api/v1/buildings/building/issues').json()) == 1
    assert issue(client, issue_id)['recheck']['history'] == history


@pytest.mark.parametrize('terminal', ['failed', 'cancelled'])
def test_failed_or_cancelled_runs_never_resolve_and_keep_prior_evidence(client, monkeypatch, terminal):
    issue_id, _ = accept(client, monkeypatch)
    job = client.post(f'/api/v1/issues/{issue_id}/rechecks').json()['id']
    if terminal == 'cancelled':
        client.post(f'/api/v1/jobs/{job}/cancel')
    else:
        def fail(*args):
            raise RuntimeError('Synthetic timeout')
        monkeypatch.setattr('workspace.cli.processing.run_bounded', fail)
        process_next(client.app.state.database)
    result = issue(client, issue_id)['recheck']
    assert result['status'] == 'not_checked'
    assert result['history'][-1]['jobStatus'] == terminal
    assert result['history'][0]['findings']


def test_old_run_cannot_certify_new_generation_and_sources_stay_frozen(client, monkeypatch):
    issue_id, _ = accept(client, monkeypatch)
    job = client.post(f'/api/v1/issues/{issue_id}/rechecks').json()['id']
    revision(client, version_id='v1')
    engine(monkeypatch, found=False)
    process_next(client.app.state.database)
    recheck = issue(client, issue_id)['recheck']
    assert recheck['status'] == 'reassess'
    assert recheck['history'][-1]['status'] == 'resolved'
    assert recheck['history'][-1]['sources'][0]['indexGenerationId'] == 'g1'
    with client.app.state.database.transaction() as session:
        assert session.get(Job, job).payload['sourceSnapshots'] == [{'versionId': 'v1', 'generationId': 'g1'}]


def test_missing_pair_proof_never_treats_zero_findings_as_fixed(client, monkeypatch):
    issue_id, _ = accept(client, monkeypatch)
    client.post(f'/api/v1/issues/{issue_id}/rechecks')
    monkeypatch.setattr('workspace.cli.processing.run_bounded', lambda *args: {
        'method': 'older-engine', 'findings': [], 'coverage': {'complete': True}})
    process_next(client.app.state.database)
    assert issue(client, issue_id)['recheck']['status'] == 'not_checked'


def test_chat_reads_recheck_and_replay_preserves_answer(client, monkeypatch):
    import openai
    issue_id, _ = accept(client, monkeypatch)
    client.post(f'/api/v1/issues/{issue_id}/rechecks')
    engine(monkeypatch, found=False)
    process_next(client.app.state.database)
    monkeypatch.setattr(openai, 'OpenAI', lambda **kwargs: pytest.fail('Recheck answer must use saved evidence'))
    conversation = client.post('/api/v1/buildings/building/conversations', json={}).json()['id']
    endpoint = f'/api/v1/conversations/{conversation}/messages/stream'
    body = {'message': 'Är problemet löst?', 'requestId': 'recheck-question', 'issueId': issue_id, 'versionIds': []}
    response = client.post(endpoint, json=body)
    assert response.status_code == 200, response.text
    messages = client.get(f'/api/v1/conversations/{conversation}/messages').json()
    saved = messages[-1]
    assert saved['mode'] == 'records'
    assert saved['content'].startswith('Åtgärdat.')
    assert saved['issueContext']['recheck']['history'][-1]['status'] == 'resolved'
    revision(client)
    assert client.post(endpoint, json=body).status_code == 200
    assert client.get(f'/api/v1/conversations/{conversation}/messages').json()[-1]['content'] == saved['content']
    assert client.post(endpoint, json={**body, 'requestId': 'new-question'}).status_code == 200
    assert client.get(f'/api/v1/conversations/{conversation}/messages').json()[-1]['content'].startswith('Behöver ombedömas.')


def test_older_port_finding_requires_review_without_guessing_identity(client, monkeypatch):
    issue_id, job_id = accept(client, monkeypatch)
    with client.app.state.database.transaction() as session:
        job = session.get(Job, job_id)
        result = deepcopy(job.result)
        result['analysis']['findings'][0]['method'] = 'ifc-connected-port-origins'
        job.result = result
    result = issue(client, issue_id)['recheck']
    assert result['status'] == 'reassess' and not result['canRecheck']
    assert client.post(f'/api/v1/issues/{issue_id}/rechecks').status_code == 409


def test_identity_is_revision_independent_but_not_model_or_port_independent():
    finding = {'method': 'ifc-connected-port-origins', 'portIds': ['p1', 'p2'],
               'sources': [{'documentId': 'model', 'versionId': 'v1', 'objectId': object_id} for object_id in ('a', 'b')]}
    changed = deepcopy(finding)
    changed['sources'].reverse()
    for source in changed['sources']:
        source['versionId'] = 'v2'
    assert finding_key(finding) == finding_key(changed)
    changed['portIds'] = ['p3', 'p4']
    assert finding_key(finding) != finding_key(changed)
    changed = deepcopy(finding)
    changed['sources'][0]['documentId'] = 'other-model'
    assert finding_key(finding) != finding_key(changed)
