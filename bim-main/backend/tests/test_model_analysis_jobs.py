"""Queue/scope/publication tests; native geometry is tested separately."""
from copy import deepcopy
import hashlib
import json

from fastapi.testclient import TestClient
import pytest

from workspace.core.db import Building
from workspace.core.db import Document
from workspace.core.db import Generation
from workspace.core.db import Job
from workspace.core.db import Version
from workspace.app.main import create_app
from workspace.jobs.runner import process_next


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('WORKSPACE_RUN_WORKER', '0')
    monkeypatch.setenv('WORKSPACE_S3_BUCKET', '')
    monkeypatch.setenv('SITE_PASSWORD', '')
    with TestClient(create_app(f'sqlite:///{tmp_path / "analysis.db"}', tmp_path)) as client:
        db = client.app.state.database
        original = db.root / 'blobs/test.ifc'
        original.parent.mkdir(parents=True, exist_ok=True)
        original.write_bytes(b'Synthetic original, native engine mocked in queue tests')
        manifest = {'objects': [{'id': 'a'}, {'id': 'b'}]}
        with db.transaction() as session:
            session.add(Building(id='building', name='Analysis fixture', levels=[]))
            session.flush()
            session.add(Document(id='model', building_id='building', kind='model', title='IFC', current_version_id='v1'))
            session.flush()
            session.add(Version(id='v1', document_id='model', sequence=1, revision='A', filename='test.ifc',
                sha256=hashlib.sha256(original.read_bytes()).hexdigest(), blob_path='blobs/test.ifc',
                status='ready', index_status='ready', generation_id='g1', manifest=manifest))
            session.flush()
            session.add(Generation(id='g1', version_id='v1', status='ready', config={'manifest': manifest}))
        yield client


def enqueue(client, **changes):
    return client.post('/api/v1/buildings/building/analysis-jobs', json={
        'versionIds': ['v1'], 'type': 'model-analysis', **changes})


def fake_engine(monkeypatch, callback=None):
    def run(kind, source, output):
        assert kind == 'model-analysis'
        request = json.loads(source.read_text())
        item = request['inputs'][0]
        assert item['indexGenerationId'] == 'g1'
        assert [obj['id'] for obj in item['manifest']['objects']] == ['a', 'b']
        sources = [{key: item[key] for key in ('documentId', 'versionId', 'indexGenerationId')}
                   | {'kind': 'model', 'objectId': object_id, 'excerpt': 'Synthetic clash'} for object_id in ('a', 'b')]
        result = {'method': 'synthetic-engine', 'coverage': {'complete': True}, 'summary': {'clashCount': 1},
                  'findings': [{'title': 'Overlap', 'description': 'Review intended intersection', 'sources': sources}]}
        if callback:
            callback(result)
        return result
    monkeypatch.setattr('workspace.cli.processing.run_bounded', run)


def test_frozen_generation_survives_reindex_and_proposal_acceptance(client, monkeypatch):
    response = enqueue(client)
    assert response.status_code == 202, response.text
    job_id = response.json()['id']
    db = client.app.state.database
    with db.transaction() as session:
        manifest = {'objects': [{'id': 'changed'}]}
        session.add(Generation(id='g2', version_id='v1', status='ready', config={'manifest': manifest}))
        version = session.get(Version, 'v1')
        version.generation_id, version.manifest = 'g2', manifest
    fake_engine(monkeypatch)
    assert process_next(db)
    result = client.get(f'/api/v1/jobs/{job_id}').json()
    assert result['status'] == 'succeeded', result
    proposals = client.get(f'/api/v1/analysis-jobs/{job_id}/proposals').json()
    assert len(proposals) == 1 and proposals[0]['location'] is None
    assert {s['objectId'] for s in proposals[0]['sources']} == {'a', 'b'}
    assert {s['indexGenerationId'] for s in proposals[0]['sources']} == {'g1'}
    accepted = client.post(f"/api/v1/proposals/{proposals[0]['id']}/accept", json={'entityRevision': proposals[0]['entityRevision']})
    assert accepted.status_code == 200, accepted.text
    issues = client.get('/api/v1/buildings/building/workspace').json()['issues']
    assert len(issues) == 1 and issues[0]['location'] is None
    assert issues[0]['sources'][0]['indexGenerationId'] == 'g1'


@pytest.mark.parametrize('body,status', [
    ({'versionIds': []}, 422), ({'versionIds': ['v1', 'v1']}, 422),
    ({'versionIds': ['foreign']}, 404), ({'parameters': {'toleranceMetres': -1}}, 422),
    ({'parameters': {'toleranceMetres': 0.2}}, 422), ({'parameters': {'maxFindings': 101}}, 422),
    ({'type': 'report'}, 422),
])
def test_model_job_validates_scope_and_parameters(client, body, status):
    assert enqueue(client, **body).status_code == status


@pytest.mark.parametrize('action', ['cancel', 'foreign-source', 'unknown-object', 'too-many'])
def test_bad_or_cancelled_result_never_publishes_proposals(client, monkeypatch, action):
    job_id = enqueue(client, parameters={'maxFindings': 1}).json()['id']
    def change(result):
        if action == 'cancel':
            with client.app.state.database.transaction() as session:
                job = session.get(Job, job_id)
                job.status, job.claim_token, job.lease_until = 'cancelled', None, None
        elif action == 'foreign-source':
            result['findings'][0]['sources'][0]['versionId'] = 'foreign'
        elif action == 'unknown-object':
            result['findings'][0]['sources'][0]['objectId'] = 'absent'
        else:
            result['findings'].append(deepcopy(result['findings'][0]))
    fake_engine(monkeypatch, change)
    assert process_next(client.app.state.database)
    assert client.get(f'/api/v1/jobs/{job_id}').json()['status'] == ('cancelled' if action == 'cancel' else 'failed')
    assert client.get(f'/api/v1/analysis-jobs/{job_id}/proposals').json() == []


def measured_finding(result):
    result['findings'][0].update(method='ifc-connected-port-origins',
                                 points=[[1000001.25, 4.5, -20.25], [1000001.26, 4.5, -20.25]])


def test_measured_finding_places_and_accepts_exact_generation(client, monkeypatch):
    job_id = enqueue(client).json()['id']
    fake_engine(monkeypatch, measured_finding)
    assert process_next(client.app.state.database)
    proposal = client.get(f'/api/v1/analysis-jobs/{job_id}/proposals').json()[0]
    location = proposal['location']
    assert location == {'kind': 'model', 'modelVersionId': 'v1', 'indexGenerationId': 'g1',
                        'objectId': 'a', 'point': [1000001.25, 4.5, -20.25],
                        'visibleModelVersionIds': ['v1'], 'modelGenerations': {'v1': 'g1'}, 'filters': {}}
    accepted = client.post(f"/api/v1/proposals/{proposal['id']}/accept", json={'entityRevision': 1})
    assert accepted.status_code == 200, accepted.text
    issue = client.get(f"/api/v1/issues/{accepted.json()['issueId']}").json()
    assert issue['location'] == location
    assert issue['analysisLocation'] is None
    assert client.post(f"/api/v1/proposals/{proposal['id']}/accept", json={'entityRevision': 1}).status_code == 200


@pytest.mark.parametrize('change', ['missing-point', 'bad-point', 'unknown-method', 'no-generation', 'non-rendered'])
def test_analysis_placement_does_not_guess(client, change):
    from workspace.analysis.placement import analysis_location
    from workspace.core.db import Version
    finding = {'method': 'ifcopenshell-triangle-intersection', 'points': [[1, 2, 3]],
               'sources': [{'kind': 'model', 'documentId': 'model', 'versionId': 'v1',
                            'indexGenerationId': 'g1', 'objectId': 'a'}]}
    if change == 'missing-point':
        finding['points'] = []
    elif change == 'bad-point':
        finding['points'] = [[1, float('nan'), 3]]
    elif change == 'unknown-method':
        finding['method'] = 'report-text'
    elif change == 'no-generation':
        finding['sources'][0].pop('indexGenerationId')
    with client.app.state.database.transaction() as session:
        if change == 'non-rendered':
            generation = session.get(Generation, 'g1')
            generation.config = {'manifest': {'objects': []}}
            session.get(Version, 'v1').manifest = {'objects': []}
        assert analysis_location(session, 'building', finding) is None


def test_legacy_proposals_and_issues_resolve_without_rewriting_history(client, monkeypatch):
    from workspace.core.db import Entity
    job_id = enqueue(client).json()['id']
    fake_engine(monkeypatch, measured_finding)
    db = client.app.state.database
    assert process_next(db)
    proposal = client.get(f'/api/v1/analysis-jobs/{job_id}/proposals').json()[0]
    # Reproduce the old producer/acceptance: measured points, no saved location.
    with db.transaction() as session:
        row = session.get(Entity, proposal['id'])
        row.data = {**row.data, 'location': None, 'placementStatus': 'unplaced'}
    assert client.get('/api/v1/buildings/building/proposals').json()[0]['location'] == proposal['location']
    accepted = client.post(f"/api/v1/proposals/{proposal['id']}/accept", json={'entityRevision': 1}).json()
    issue_id = accepted['issueId']
    with db.transaction() as session:
        row = session.get(Entity, issue_id)
        row.data = {**row.data, 'location': None}
        row = session.get(Entity, proposal['id'])
        row.data = {**row.data, 'location': None}
        # Latest generation must never replace the source's saved generation.
        session.add(Generation(id='g2', version_id='v1', status='ready', config={'manifest': {'objects': []}}))
        session.get(Version, 'v1').generation_id = 'g2'
    issue = client.get(f'/api/v1/issues/{issue_id}').json()
    assert issue['location'] is None and issue['analysisLocation'] == proposal['location']
    with db.transaction() as session:
        assert session.get(Entity, issue_id).data['location'] is None
        assert session.get(Entity, issue_id).entity_revision == 1
    cleared = client.patch(f'/api/v1/issues/{issue_id}', json={'entityRevision': 1, 'location': None})
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()['analysisLocation'] is None


def test_explicit_unplaced_correction_is_preserved(client, monkeypatch):
    job_id = enqueue(client).json()['id']
    fake_engine(monkeypatch, measured_finding)
    assert process_next(client.app.state.database)
    proposal = client.get(f'/api/v1/analysis-jobs/{job_id}/proposals').json()[0]
    response = client.patch(f"/api/v1/proposals/{proposal['id']}", json={'entityRevision': 1, 'location': None})
    assert response.status_code == 200, response.text
    assert client.get('/api/v1/buildings/building/proposals').json()[0]['location'] is None
    accepted = client.post(f"/api/v1/proposals/{proposal['id']}/accept", json={'entityRevision': 2}).json()
    issue = client.get(f"/api/v1/issues/{accepted['issueId']}").json()
    assert issue['location'] is None and issue['analysisLocation'] is None
