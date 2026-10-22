"""Synthetic fixtures only. No legacy files or external AI calls."""
import json
import os
from pathlib import Path
import threading

import pymupdf as fitz
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update

from workspace.db import Base, Chunk, Database, Document, Entity, Generation, Job, Version
from workspace.main import create_app
from workspace.worker import claim, process_next, process_pending, process_version


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('WORKSPACE_AI_MODE', 'sources')
    monkeypatch.setenv('WORKSPACE_S3_BUCKET', '')
    monkeypatch.setenv('WORKSPACE_ENABLE_DEV_ENDPOINTS', '1')
    monkeypatch.setenv('WORKSPACE_RUN_WORKER', '0')
    monkeypatch.setenv('SITE_PASSWORD', '')
    monkeypatch.delenv('OPENAI_API_KEY', raising=False)
    test_url = os.getenv('WORKSPACE_TEST_DATABASE_URL')
    if test_url:
        from sqlalchemy.engine import make_url
        if not (make_url(test_url).database or '').endswith('_test'):
            raise RuntimeError('WORKSPACE_TEST_DATABASE_URL must point to a dedicated *_test database')
        reset = Database(test_url, tmp_path)
        Base.metadata.drop_all(reset.engine)
        reset.engine.dispose()
    fixture_database = Database(test_url or f'sqlite:///{tmp_path / "test.db"}', tmp_path)
    fixture_database.migrate(seed_demo=True)
    fixture_database.engine.dispose()
    app = create_app(test_url or f'sqlite:///{tmp_path / "test.db"}', tmp_path)
    with TestClient(app) as client:
        yield client


def pdf(text='Brist: Spricka i vagg. Atgard behovs.', blank=False):
    document = fitz.open()
    page = document.new_page(width=500, height=600)
    page.insert_text((30, 40), text)
    if blank:
        document.new_page(width=700, height=300)
    data = document.tobytes()
    document.close()
    return data


def upload(client, content=None, building='demo-building', document_id=None):
    path = f'/api/v1/documents/{document_id}/versions' if document_id else f'/api/v1/buildings/{building}/documents'
    response = client.post(path, files={'file': ('same.pdf', content if content is not None else pdf(), 'application/pdf')}, data={'title': 'Rapport', 'kind': 'report'} if not document_id else {})
    assert response.status_code == 202, response.text
    return response.json()


def work(client):
    response = client.post('/api/v1/jobs/process-pending')
    assert response.status_code == 200, response.text


def issue_payload(version_id=None, document_id=None, key='request-1'):
    return {'title': 'Spricka', 'description': 'Kontrollera', 'createRequestId': key,
            'location': {'kind': 'drawing', 'versionId': version_id, 'page': 1, 'point': [50, 60]} if version_id else None,
            'sources': [{'documentId': document_id, 'versionId': version_id, 'page': 1}] if version_id else []}


def test_immutable_versions_failed_import_and_exact_source(client):
    a_bytes = pdf('Revision A: Spricka i vagg', blank=True)
    a = upload(client, a_bytes)
    work(client)
    b = upload(client, b'%PDF broken file', document_id=a['document']['id'])
    work(client)
    assert client.get(f"/api/v1/jobs/{b['jobId']}").json()['status'] == 'failed'
    workspace = client.get('/api/v1/buildings/demo-building/workspace').json()
    assert workspace['documents'][0]['currentVersionId'] == a['versionId']
    assert client.get(f"/api/v1/document-versions/{a['versionId']}/file").content == a_bytes
    pages = client.get(f"/api/v1/document-versions/{a['versionId']}/pages").json()
    assert len(pages) == 2 and pages[1]['textStatus'] == 'no-text'
    assert pages[0]['width'] == 500 and pages[0]['height'] == 600
    assert len(pages[0]['pdfToPage']) == 6
    conversation = client.post('/api/v1/buildings/demo-building/conversations', json={}).json()
    stream = client.post(f"/api/v1/conversations/{conversation['id']}/messages/stream", json={'message': 'Spricka', 'requestId': 'chat-1', 'versionIds': [a['versionId']]}).text
    assert 'event: citations' in stream and a['versionId'] in stream
    assert 'Lokala' in stream and 'event: done' in stream
    messages = client.get(f"/api/v1/conversations/{conversation['id']}/messages").json()
    assert messages[1]['citations'][0]['versionId'] == a['versionId']
    assert messages[1]['status'] == 'completed'
    # Reindex retains old chunks/citations and exact original bytes.
    old_chunk = messages[1]['citations'][0]['chunkId']
    client.post(f"/api/v1/document-versions/{a['versionId']}/reindex")
    work(client)
    with client.app.state.database.transaction() as session:
        assert session.get(Chunk, old_chunk) is not None
        assert len(session.scalars(select(Generation).where(Generation.version_id == a['versionId'])).all()) == 2
    assert client.post(f"/api/v1/messages/{messages[1]['id']}/cancel").json()['status'] == 'completed'


def test_out_of_order_worker_publication(client):
    a = upload(client)
    work(client)
    b = upload(client, pdf('Revision B'), document_id=a['document']['id'])
    c = upload(client, pdf('Revision C'), document_id=a['document']['id'])
    db = client.app.state.database
    # Claim B then finish C before B, simulating independent workers.
    claimed_b = claim(db)
    claimed_c = claim(db)
    assert claimed_b[0] == b['jobId'] and claimed_c[0] == c['jobId']
    process_version(db, *claimed_c)
    process_version(db, *claimed_b)
    with db.transaction() as session:
        assert session.get(Document, a['document']['id']).current_version_id == c['versionId']


def test_issue_retry_stale_edits_nonfinite_and_scope(client):
    a = upload(client)
    work(client)
    payload = issue_payload(a['versionId'], a['document']['id'])
    first = client.post('/api/v1/buildings/demo-building/issues', json=payload)
    assert first.status_code == 201, first.text
    again = client.post('/api/v1/buildings/demo-building/issues', json=payload)
    assert again.json()['id'] == first.json()['id']
    assert client.post('/api/v1/buildings/demo-building/issues', json={**payload, 'title': 'Changed'}).status_code == 409
    issue_id = first.json()['id']
    saved = client.patch(f'/api/v1/issues/{issue_id}', json={'entityRevision': 1, 'status': 'resolved'})
    assert saved.status_code == 200
    assert client.patch(f'/api/v1/issues/{issue_id}', json={'entityRevision': 1, 'title': 'Stale'}).status_code == 409
    bad = json.dumps({**payload, 'createRequestId': 'nan', 'location': {**payload['location'], 'point': [float('nan'), 50]}})
    response = client.post('/api/v1/buildings/demo-building/issues', content=bad, headers={'Content-Type': 'application/json'})
    assert response.status_code == 422
    another = client.post('/api/v1/buildings', json={'name': 'Other', 'levels': []}).json()
    cross = client.post(f"/api/v1/buildings/{another['id']}/issues", json={**payload, 'createRequestId': 'cross'})
    assert cross.status_code == 404
    conversation = client.post(f"/api/v1/buildings/{another['id']}/conversations", json={}).json()
    assert client.post(f"/api/v1/conversations/{conversation['id']}/messages/stream", json={'message': 'Spricka', 'requestId': 'x', 'versionIds': [a['versionId']]}).status_code == 404


def test_calibration_measurement_and_alignment(client):
    a = upload(client)
    work(client)
    prefix = f"/api/v1/document-versions/{a['versionId']}/pages/1"
    measurement = {'type': 'length', 'points': [[0, 0], [100, 0]]}
    assert client.post(prefix+'/measurements', json=measurement).status_code == 422
    invalid = {'points': [[0, 0], [0, 0]], 'realLength': 10, 'unit': 'm'}
    assert client.put(prefix+'/calibration', json=invalid).status_code == 422
    cal = client.put(prefix+'/calibration', json={**invalid, 'points': [[0, 0], [100, 0]]})
    assert cal.status_code == 200, cal.text
    length = client.post(prefix+'/measurements', json=measurement).json()
    assert length['value'] == 10 and length['unit'] == 'm'
    area = client.post(prefix+'/measurements', json={'type': 'area', 'points': [[0, 0], [100, 0], [100, 100], [0, 100]]}).json()
    assert area['value'] == pytest.approx(100)
    perimeter = client.post(prefix+'/measurements', json={'type': 'perimeter', 'points': [[0, 0], [100, 0], [100, 100], [0, 100]]}).json()
    assert perimeter['value'] == 40
    new_cal = client.put(prefix+'/calibration', json={'points': [[0, 0], [100, 0]], 'realLength': 20, 'unit': 'm', 'entityRevision': 1})
    assert new_cal.json()['entityRevision'] == 2
    assert all(m['needsRecalculation'] for m in client.get(prefix+'/measurements').json())
    assert client.post(prefix+'/measurements', json={**measurement, 'calibrationRevision': 1}).status_code == 409
    annotation = client.post(prefix+'/annotations', json={'type': 'rectangle', 'geometry': {'points': [[20, 20], [40, 40]]}})
    assert annotation.status_code == 201
    assert client.patch('/api/v1/annotations/'+annotation.json()['id'], json={'type': 'rectangle', 'geometry': {'points': [[20, 20], [50, 50]]}, 'entityRevision': 1}).status_code == 200
    assert client.delete('/api/v1/annotations/'+annotation.json()['id']+'?entityRevision=1').status_code == 409
    align = {'baseVersionId': a['versionId'], 'overlayVersionId': a['versionId'], 'basePage': 1, 'overlayPage': 1,
             'basePoints': [[10, 10], [110, 10]], 'overlayPoints': [[0, 0], [50, 0]]}
    saved = client.post('/api/v1/revision-alignments', json=align)
    assert saved.status_code == 201
    assert saved.json()['transform'] == {'translation': [10, 10], 'rotation': 0, 'scale': 2}
    assert client.post('/api/v1/revision-alignments', json={**align, 'basePoints': [[0, 0], [0, 0]]}).status_code == 422


def test_attachments_and_proposals_idempotent_accept(client):
    a = upload(client)
    work(client)
    issue = client.post('/api/v1/buildings/demo-building/issues', json=issue_payload()).json()
    path = f"/api/v1/issues/{issue['id']}/document-attachments"
    reference = client.post(path, json={'versionId': a['versionId']})
    assert reference.status_code == 201
    assert client.post(path, json={'versionId': a['versionId']}).status_code == 409
    attached = client.post(f"/api/v1/issues/{issue['id']}/attachments", files={'file': ('photo.txt', b'synthetic attachment')})
    assert attached.status_code == 201
    assert client.get('/api/v1/attachments/'+attached.json()['id']+'/file').content == b'synthetic attachment'
    job = client.post('/api/v1/buildings/demo-building/analysis-jobs', json={'versionIds': [a['versionId']], 'type': 'report'}).json()
    work(client)
    proposals = client.get(f"/api/v1/analysis-jobs/{job['id']}/proposals").json()
    assert proposals and proposals[0]['location'] is None and proposals[0]['sources'][0]['versionId'] == a['versionId']
    proposal_id = proposals[0]['id']
    patched = client.patch(f'/api/v1/proposals/{proposal_id}', json={'entityRevision': 1, 'title': 'Granskad spricka'}).json()
    assert client.post(f'/api/v1/proposals/{proposal_id}/accept', json={'entityRevision': 1}).status_code == 409
    accepted = client.post(f'/api/v1/proposals/{proposal_id}/accept', json={'entityRevision': patched['entityRevision']})
    retried = client.post(f'/api/v1/proposals/{proposal_id}/accept', json={'entityRevision': patched['entityRevision']})
    assert accepted.status_code == 200, accepted.text
    assert retried.json()['issueId'] == accepted.json()['issueId']
    assert client.get('/api/v1/issues/'+accepted.json()['issueId']).json()['title'] == 'Granskad spricka'
    uncalibrated = client.post('/api/v1/buildings/demo-building/analysis-jobs', json={'versionIds': [a['versionId']], 'type': 'drawing-to-model'})
    assert uncalibrated.status_code == 409
    assert 'Kalibrera' in uncalibrated.json()['detail']


def test_lease_recovery_cancellation_and_attempt_limit(client):
    a = upload(client)
    db = client.app.state.database
    old_id, old_token = claim(db)
    with db.transaction() as session:
        job = session.get(Job, old_id)
        job.lease_until = '2000-01-01T00:00:00+00:00'
    from workspace.worker import LostLease
    with pytest.raises(LostLease):
        process_version(db, old_id, old_token)
    new_id, new_token = claim(db)
    assert old_id == new_id and old_token != new_token
    from workspace.worker import LostLease
    with pytest.raises(LostLease):
        process_version(db, old_id, old_token)
    client.post(f'/api/v1/jobs/{new_id}/cancel')
    with pytest.raises(LostLease):
        process_version(db, new_id, new_token)
    with db.transaction() as session:
        job = session.get(Job, old_id)
        assert job.status == 'cancelled'
        version = session.get(Version, a['versionId'])
        assert version.status == 'failed' and version.index_status == 'failed'
        job.status, job.attempts = 'running', 3
        job.claim_token = 'expired-claim'
        job.lease_until = '2000-01-01T00:00:00+00:00'
        version.status, version.index_status = 'processing', 'running'
    assert claim(db) is None
    with db.transaction() as session:
        job, version = session.get(Job, old_id), session.get(Version, a['versionId'])
        assert job.status == 'failed' and version.status == 'failed' and version.index_status == 'failed'
    assert client.post(f'/api/v1/jobs/{old_id}/retry').status_code == 409


def test_demo_is_explicit_and_auth_gate(client, monkeypatch):
    assert not client.get('/api/v1/buildings/demo-building/workspace').json()['models']
    demo = client.post('/api/v1/buildings/demo-building/demo-seed')
    assert demo.status_code == 201, demo.text
    work(client)
    manifest = client.get('/api/v1/model-versions/'+demo.json()['modelVersionId']+'/manifest').json()
    assert manifest['isDemo'] is True and manifest['objects']
    mesh = client.get(manifest['artifactUrl']).json()
    assert mesh['objects'][0]['positions']
    assert client.post('/api/v1/buildings/demo-building/demo-seed').json()['created'] is False
    monkeypatch.setenv('SITE_PASSWORD', 'test-only')
    assert client.get('/api/v1/buildings').status_code == 401
    assert client.post('/auth/login', json={'password': 'wrong'}).status_code == 401
    assert client.post('/auth/login', json={'password': 'test-only'}).status_code == 200
    assert client.get('/api/v1/buildings').status_code == 200
    client.post('/auth/logout')
    assert client.get('/api/v1/buildings').status_code == 401


def test_annotation_lost_ack_retry_and_stale_content(client):
    a = upload(client)
    work(client)
    endpoint = f"/api/v1/document-versions/{a['versionId']}/pages/1/annotations"
    data = {'clientId': 'stable-client-id', 'type': 'freehand', 'geometry': {'points': [[10, 20], [20, 30]]}}
    first = client.post(endpoint, json=data)
    retry = client.post(endpoint, json=data)
    assert first.status_code == 201 and first.json()['id'] == retry.json()['id']
    assert len(client.get(endpoint).json()) == 1
    assert client.post(endpoint, json={**data, 'text': 'Changed after first save'}).status_code == 409
    assert client.patch('/api/v1/issues/missing', json={'entityRevision': 1, 'title': None}).status_code == 422


def test_stream_cancel_cannot_be_reopened_by_late_write(client, monkeypatch):
    import workspace.service as service
    a = upload(client)
    work(client)
    conversation = client.post('/api/v1/buildings/demo-building/conversations', json={}).json()
    waiting, release = threading.Event(), threading.Event()
    mutation = service.mutate
    captured = {}
    def delayed(session, row, revision, patch):
        if 'content' in patch and 'status' not in patch and not waiting.is_set():
            captured['id'] = row.id
            waiting.set()
            if not release.wait(5):
                raise RuntimeError('Test barrier expired')
        return mutation(session, row, revision, patch)
    monkeypatch.setattr(service, 'mutate', delayed)
    response = {}
    def send():
        response['stream'] = client.post(f"/api/v1/conversations/{conversation['id']}/messages/stream", json={'message': 'Spricka', 'requestId': 'cancel-race', 'versionIds': [a['versionId']]})
    worker = threading.Thread(target=send)
    worker.start()
    assert waiting.wait(5)
    cancelled = client.post('/api/v1/messages/'+captured['id']+'/cancel')
    release.set()
    worker.join(timeout=5)
    assert not worker.is_alive()
    assert cancelled.json()['status'] == 'interrupted'
    saved = client.get(f"/api/v1/conversations/{conversation['id']}/messages").json()[-1]
    assert saved['status'] == 'interrupted' and saved['content'] == ''
    assert '"status": "interrupted"' in response['stream'].text


def test_pdf_crop_rotation_and_userunit_use_one_unrotated_frame(tmp_path):
    from workspace.worker import extract_pdf
    document = fitz.open()
    page = document.new_page(width=500, height=600)
    page.set_cropbox(fitz.Rect(50, 50, 450, 550))
    page.set_rotation(90)
    document.xref_set_key(page.xref, 'UserUnit', '2')
    original = document.tobytes()
    document.close()
    path = tmp_path / 'rotated-cropped-scaled.pdf'
    path.write_bytes(original)
    pages, _ = extract_pdf(path)
    metadata = pages[0]
    assert metadata['rotation'] == 90
    assert metadata['userUnit'] == 2
    assert metadata['width'] == 800 and metadata['height'] == 1000
    assert metadata['pdfToPage'] == [2, 0, 0, -2, -100, 1100]
    a, b, c, d, e, f = metadata['pdfToPage']
    assert [a*50+c*550+e, b*50+d*550+f] == [0, 0]
    assert [a*450+c*50+e, b*450+d*50+f] == [800, 1000]
    assert path.read_bytes() == original


def test_manual_alignment_accepts_negative_translation_without_fake_anchors(client):
    a = upload(client)
    work(client)
    body = {'baseVersionId': a['versionId'], 'overlayVersionId': a['versionId'], 'basePage': 1, 'overlayPage': 1,
            'transform': {'translation': [-100, 25], 'rotation': 0.3, 'scale': 1.2}}
    saved = client.post('/api/v1/revision-alignments', json=body)
    assert saved.status_code == 201, saved.text
    assert saved.json()['transform'] == body['transform']
    assert 'basePoints' not in saved.json()
    assert client.post('/api/v1/revision-alignments', json={**body, 'transform': {**body['transform'], 'scale': 0}}).status_code == 422


def test_concurrent_lost_ack_retries_create_one_issue(client):
    barrier = threading.Barrier(2)
    results, failures = [], []
    payload = issue_payload(key='concurrent-key')
    def create():
        try:
            barrier.wait(timeout=3)
            results.append(client.post('/api/v1/buildings/demo-building/issues', json=payload))
        except BaseException as error:
            failures.append(error)
    threads = [threading.Thread(target=create) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=5)
    assert not failures and not any(thread.is_alive() for thread in threads)
    assert len(results) == 2
    assert all(response.status_code == 201 for response in results)
    assert results[0].json()['id'] == results[1].json()['id']
    assert len(client.get('/api/v1/buildings/demo-building/issues').json()) == 1


def test_attachment_retry_returns_same_blob_and_rejects_changed_request(client):
    issue = client.post('/api/v1/buildings/demo-building/issues', json=issue_payload()).json()
    url = f"/api/v1/issues/{issue['id']}/attachments"
    form = {'requestId': 'frozen-file-request'}
    first = client.post(url, data=form, files={'file': ('capture.png', b'synthetic frozen capture')})
    retry = client.post(url, data=form, files={'file': ('capture.png', b'synthetic frozen capture')})
    assert first.status_code == 201 and first.json()['id'] == retry.json()['id']
    changed = client.post(url, data=form, files={'file': ('capture.png', b'different capture')})
    assert changed.status_code == 409
    attachments = client.get('/api/v1/issues/'+issue['id']).json()['attachments']
    assert len(attachments) == 1
    files = [p for p in (client.app.state.database.root / 'blobs').rglob('*') if p.is_file()]
    assert len(files) == 1
    assert client.get('/api/v1/attachments/'+first.json()['id']+'/file').content == b'synthetic frozen capture'


def test_calibrated_drawing_proposal_edit_accept_preserves_sources_and_old_mesh(client):
    document = fitz.open()
    page = document.new_page(width=500, height=600)
    page.draw_rect(fitz.Rect(50, 50, 250, 200))
    page.insert_text((50, 300), 'Synthetic plan for reconstruction review')
    original = document.tobytes()
    document.close()
    a = upload(client, original)
    work(client)
    page_url = f"/api/v1/document-versions/{a['versionId']}/pages/1"
    assert client.put(page_url+'/calibration', json={'points': [[0, 0], [100, 0]], 'realLength': 10, 'unit': 'm'}).status_code == 200
    requested = client.post('/api/v1/buildings/demo-building/analysis-jobs', json={
        'versionIds': [a['versionId']], 'type': 'drawing-to-model', 'parameters': {'page': 1, 'heightMetres': 3}})
    assert requested.status_code == 202, requested.text
    # A changed page scale after enqueue does not alter the frozen request.
    client.put(page_url+'/calibration', json={'points': [[0, 0], [100, 0]], 'realLength': 20, 'unit': 'm', 'entityRevision': 1})
    work(client)
    job = client.get('/api/v1/jobs/'+requested.json()['id']).json()
    assert job['status'] == 'succeeded', job
    proposals = client.get('/api/v1/analysis-jobs/'+job['id']+'/proposals').json()
    assert len(proposals) == 1
    proposal = proposals[0]
    assert proposal['proposalType'] == 'model' and proposal['status'] == 'pending'
    definition = proposal['modelDefinition']
    assert definition['metresPerPoint'] == pytest.approx(.1)
    assert definition['heightMetres'] == 3 and definition['versionId'] == a['versionId']
    assert proposal['method'] == 'pdf-vector-trace'
    assert not client.get('/api/v1/buildings/demo-building/workspace').json()['models']
    old_version = proposal['previewModelVersionId']
    old_mesh = client.get(f'/api/v1/model-versions/{old_version}/artifact').content
    assert json.loads(old_mesh)['provisional'] is True
    # Provenance cannot be reassigned even to a syntactically valid ID.
    forged = client.patch('/api/v1/proposals/'+proposal['id'], json={
        'entityRevision': 1, 'modelDefinition': {**definition, 'versionId': 'another-building-version'}})
    assert forged.status_code == 422
    edited_definition = {**definition, 'heightMetres': 4}
    edited = client.patch('/api/v1/proposals/'+proposal['id'], json={'entityRevision': 1, 'modelDefinition': edited_definition})
    assert edited.status_code == 200, edited.text
    updated = edited.json()
    assert updated['previewModelVersionId'] != old_version
    assert client.get(f'/api/v1/model-versions/{old_version}/artifact').content == old_mesh
    current_mesh = client.get('/api/v1/model-versions/'+updated['previewModelVersionId']+'/artifact').json()
    assert max(current_mesh['objects'][0]['positions'][1::3]) == 4
    accept_url = '/api/v1/proposals/'+proposal['id']+'/accept'
    assert client.post(accept_url, json={'entityRevision': 1}).status_code == 409
    accepted = client.post(accept_url, json={'entityRevision': updated['entityRevision']})
    retry = client.post(accept_url, json={'entityRevision': updated['entityRevision']})
    assert accepted.status_code == 200 and retry.json()['modelVersionId'] == accepted.json()['modelVersionId']
    workspace = client.get('/api/v1/buildings/demo-building/workspace').json()
    assert len(workspace['models']) == 1
    assert workspace['models'][0]['currentVersionId'] == updated['previewModelVersionId']
    assert len(workspace['models'][0]['versions']) == 2
    assert client.get(f"/api/v1/document-versions/{a['versionId']}/file").content == original
    other = client.post('/api/v1/buildings', json={'name': 'Other scope'}).json()
    assert client.post(f"/api/v1/buildings/{other['id']}/analysis-jobs", json={'versionIds': [a['versionId']], 'type': 'drawing-to-model'}).status_code == 404


def test_simultaneous_proposal_accepts_are_idempotent(client):
    a = upload(client)
    work(client)
    job = client.post('/api/v1/buildings/demo-building/analysis-jobs', json={'versionIds': [a['versionId']], 'type': 'report'}).json()
    work(client)
    proposal = client.get('/api/v1/analysis-jobs/'+job['id']+'/proposals').json()[0]
    barrier = threading.Barrier(2)
    results, failures = [], []
    def accept():
        try:
            barrier.wait(timeout=3)
            results.append(client.post('/api/v1/proposals/'+proposal['id']+'/accept', json={'entityRevision': proposal['entityRevision']}))
        except BaseException as error:
            failures.append(error)
    threads = [threading.Thread(target=accept) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=5)
    assert not failures and not any(thread.is_alive() for thread in threads)
    assert len(results) == 2 and all(response.status_code == 200 for response in results), [r.text for r in results]
    assert results[0].json()['issueId'] == results[1].json()['issueId']
    assert len(client.get('/api/v1/buildings/demo-building/issues').json()) == 1


def test_publication_finishes_before_waiting_cancel_without_terminal_regression(client, monkeypatch):
    import workspace.worker as worker_module
    from sqlalchemy import event
    a = upload(client)
    db = client.app.state.database
    job_id, token = claim(db)
    publication_locked, cancel_attempted, release = threading.Event(), threading.Event(), threading.Event()
    owns = worker_module.owns
    calls = {'value': 0}
    failures, results = [], []
    def pause_publication(session, owned_job_id, owned_token):
        row = owns(session, owned_job_id, owned_token)
        if owned_job_id == job_id and threading.current_thread().name == 'test-publisher':
            calls['value'] += 1
            if calls['value'] == 2:
                publication_locked.set()
                if not release.wait(5):
                    raise RuntimeError('Test publication barrier expired')
        return row
    def observe_cancel(conn, cursor, statement, parameters, context, many):
        if publication_locked.is_set() and 'UPDATE workspace_jobs SET attempts' in statement and threading.current_thread().name != 'test-publisher':
            cancel_attempted.set()
    monkeypatch.setattr(worker_module, 'owns', pause_publication)
    event.listen(db.engine, 'before_cursor_execute', observe_cancel)
    def publish():
        try:
            process_version(db, job_id, token)
        except BaseException as error:
            failures.append(error)
    def cancel():
        try:
            results.append(client.post('/api/v1/jobs/'+job_id+'/cancel'))
        except BaseException as error:
            failures.append(error)
    publishing = threading.Thread(target=publish, name='test-publisher')
    cancelling = threading.Thread(target=cancel)
    try:
        publishing.start()
        assert publication_locked.wait(5)
        cancelling.start()
        assert cancel_attempted.wait(5)
    finally:
        release.set()
        publishing.join(timeout=5)
        if cancelling.ident:
            cancelling.join(timeout=5)
        event.remove(db.engine, 'before_cursor_execute', observe_cancel)
    assert not failures and not publishing.is_alive() and not cancelling.is_alive()
    assert results[0].status_code == 200 and results[0].json()['status'] == 'succeeded'
    with db.transaction() as session:
        assert session.get(Version, a['versionId']).status == 'ready'


def test_report_job_uses_enqueued_generation_after_reindex(client):
    from workspace.worker import process_analysis
    a = upload(client)
    work(client)
    db = client.app.state.database
    with db.transaction() as session:
        old_generation = session.get(Version, a['versionId']).generation_id
    analysis = client.post('/api/v1/buildings/demo-building/analysis-jobs', json={'versionIds': [a['versionId']], 'type': 'report'}).json()
    reindex = client.post('/api/v1/document-versions/'+a['versionId']+'/reindex').json()
    analysis_claim = claim(db)
    reindex_claim = claim(db)
    assert analysis_claim[0] == analysis['id'] and reindex_claim[0] == reindex['jobId']
    process_version(db, *reindex_claim)
    process_analysis(db, *analysis_claim)
    proposals = client.get('/api/v1/analysis-jobs/'+analysis['id']+'/proposals').json()
    assert proposals and proposals[0]['sources'][0]['indexGenerationId'] == old_generation
    with db.transaction() as session:
        assert session.get(Version, a['versionId']).generation_id != old_generation
        assert session.get(Chunk, proposals[0]['sources'][0]['chunkId']) is not None


def test_simultaneous_identical_stream_requests_never_duplicate_or_error(client):
    conversation = client.post('/api/v1/buildings/demo-building/conversations', json={}).json()
    endpoint = f"/api/v1/conversations/{conversation['id']}/messages/stream"
    barrier = threading.Barrier(2)
    results, failures = [], []
    def send():
        try:
            barrier.wait(timeout=3)
            results.append(client.post(endpoint, json={'message': 'Fråga', 'requestId': 'same-stream-request', 'versionIds': []}))
        except BaseException as error:
            failures.append(error)
    threads = [threading.Thread(target=send) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=5)
    assert not failures and not any(thread.is_alive() for thread in threads)
    assert len(results) == 2 and any(r.status_code == 200 for r in results)
    assert all(r.status_code in (200, 409) for r in results), [r.text for r in results]
    messages = client.get(f"/api/v1/conversations/{conversation['id']}/messages").json()
    assert len(messages) == 2 and messages[-1]['status'] == 'completed'


def test_issue_chat_context_and_scope_are_frozen_and_explicit_versions_win(client, monkeypatch):
    import workspace.service as service
    from types import SimpleNamespace
    a = upload(client, pdf('Spricka ALPHA endast i A'))
    b = upload(client, pdf('Spricka BETA endast i B'))
    work(client)
    issue_data = issue_payload(a['versionId'], a['document']['id'], key='issue-context')
    issue_data['description'] = 'Användarens ursprungliga iakttagelse'
    issue_data['sources'][0]['excerpt'] = 'TEXT_OUTSIDE_EXPLICIT_SCOPE'
    issue = client.post('/api/v1/buildings/demo-building/issues', json=issue_data).json()
    client.post(f"/api/v1/issues/{issue['id']}/attachments", files={'file': ('extra.txt', b'ATTACHMENT_MUST_NOT_BECOME_CHAT_TEXT')})
    issue = client.get(f"/api/v1/issues/{issue['id']}").json()
    conversation = client.post('/api/v1/buildings/demo-building/conversations', json={}).json()
    endpoint = f"/api/v1/conversations/{conversation['id']}/messages/stream"
    waiting, release = threading.Event(), threading.Event()
    mutation = service.mutate
    def pause_first_token(session, row, revision, patch):
        if 'content' in patch and 'status' not in patch and not waiting.is_set():
            waiting.set()
            if not release.wait(5):
                raise RuntimeError('Test context barrier expired')
        return mutation(session, row, revision, patch)
    monkeypatch.setattr(service, 'mutate', pause_first_token)
    responses = {}
    def send():
        responses['first'] = client.post(endpoint, json={'message': 'Spricka', 'requestId': 'issue-context-first', 'issueId': issue['id']})
    thread = threading.Thread(target=send)
    thread.start()
    try:
        assert waiting.wait(5)
        patched = client.patch('/api/v1/issues/'+issue['id'], json={'entityRevision': issue['entityRevision'], 'description': 'Senare ändrad iakttagelse'})
        assert patched.status_code == 200
    finally:
        release.set()
        thread.join(timeout=5)
    assert not thread.is_alive() and responses['first'].status_code == 200
    first = client.get(f"/api/v1/conversations/{conversation['id']}/messages").json()[-1]
    assert first['issueContext']['entityRevision'] == 2
    assert first['issueContext']['description'] == 'Användarens ursprungliga iakttagelse'
    assert first['issueContext']['location']['versionId'] == a['versionId']
    assert set(first['versionIds']) == {a['versionId'], b['versionId']}
    assert {source['versionId'] for source in first['citations'] if source.get('kind') != 'entityRevision'} == {a['versionId'], b['versionId']}
    assert any(source.get('entityId') == issue['id'] and source.get('entityRevision') == 2 for source in first['citations'])
    assert 'Användarens ursprungliga iakttagelse' in first['content']
    assert 'Senare ändrad' not in first['content'] and 'ATTACHMENT_MUST' not in first['content']
    # Exercise the real prompt assembly with a fake client, never a network call.
    import openai
    calls = []
    class FakeStream:
        def __iter__(self):
            return iter([SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content='Mockat svar'), finish_reason='stop')])])
        def close(self):
            pass
    def create(**kwargs):
        calls.append(kwargs)
        return FakeStream()
    fake = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    monkeypatch.setattr(openai, 'OpenAI', lambda **kwargs: fake)
    monkeypatch.setenv('WORKSPACE_AI_MODE', 'openai')
    monkeypatch.setenv('OPENAI_API_KEY', 'test-only-no-network')
    second = client.post(endpoint, json={'message': 'Spricka', 'requestId': 'issue-context-second', 'issueId': issue['id'], 'versionIds': [b['versionId']]})
    assert second.status_code == 200 and calls
    saved = client.get(f"/api/v1/conversations/{conversation['id']}/messages").json()[-1]
    assert saved['issueContext']['entityRevision'] == 3 and saved['versionIds'] == [b['versionId']]
    assert all(source['versionId'] == b['versionId'] for source in saved['citations'] if source.get('kind') != 'entityRevision')
    assert any(source.get('entityId') == issue['id'] and source['entityRevision'] == 3 for source in saved['citations'])
    prompt = calls[0]['messages'][0]['content']
    assert 'Senare ändrad iakttagelse' in prompt and 'VALT PROBLEM' in prompt
    assert 'BETA' in prompt and 'TEXT_OUTSIDE_EXPLICIT_SCOPE' not in prompt
    assert 'ATTACHMENT_MUST_NOT_BECOME_CHAT_TEXT' not in prompt


def test_demo_for_new_building_without_levels_allows_next_revision(client):
    building = client.post('/api/v1/buildings', json={'name': 'New empty building'}).json()
    demo = client.post(f"/api/v1/buildings/{building['id']}/demo-seed")
    assert demo.status_code == 201, demo.text
    workspace = client.get(f"/api/v1/buildings/{building['id']}/workspace").json()
    document = workspace['documents'][0]
    assert document['levelId'] is None and workspace['models'][0]['levelId'] is None
    next_revision = client.post(f"/api/v1/documents/{document['id']}/versions", files={'file': ('revision-B.pdf', pdf('Revision B'))})
    assert next_revision.status_code == 202, next_revision.text


def stored_model(client, building='demo-building', document_id=None, level_count=2, ready=True, archived=False):
    """Persist conversion metadata without requiring native IFC processing."""
    with client.app.state.database.transaction() as session:
        document = session.get(Document, document_id) if document_id else Document(
            building_id=building, title='Arkitektur', kind='model', archived=int(archived))
        session.add(document)
        session.flush()
        sequence = document.current_sequence + 1
        version = Version(document_id=document.id, sequence=sequence, revision=f'M{sequence}',
                          filename='architecture.ifc', sha256='a' * 64, blob_path='test/model.ifc',
                          status='ready' if ready else 'processing', index_status='ready' if ready else 'running',
                          manifest={'bounds': [0, 0, -10, 10, 6, 0],
                                    'levels': [{'id': f'level-{i}', 'name': f'Plan {i}', 'elevation': i * 3} for i in range(level_count)],
                                    'objects': [{'id': 'wall-a', 'name': 'Brandvägg', 'type': 'IfcWall', 'levelId': 'level-0',
                                                 'bounds': [1, 0, -2, 3, 3, 0], 'properties': {'Pset_WallCommon': {'FireRating': 'EI60'}}},
                                                {'id': 'window-a', 'name': 'Fönster', 'type': 'IfcWindow', 'levelId': 'level-1', 'properties': {}}]})
        session.add(version)
        session.flush()
        if ready:
            generation = Generation(version_id=version.id, status='ready', config={'manifest': version.manifest, 'parser': 'test-model'})
            session.add(generation)
            session.flush()
            version.generation_id = generation.id
        document.current_version_id, document.current_sequence = version.id, sequence
        return document.id, version.id


def test_chat_all_content_and_explicit_mixed_scopes(client):
    report = upload(client, pdf('Spricka i rapporten'))
    work(client)
    _, model_id = stored_model(client)
    _, pending_id = stored_model(client, ready=False)
    _, archived_id = stored_model(client, archived=True)
    conversation = client.post('/api/v1/buildings/demo-building/conversations', json={}).json()
    endpoint = f"/api/v1/conversations/{conversation['id']}/messages/stream"

    def ask(request_id, **scope):
        response = client.post(endpoint, json={'message': 'Spricka våningar FireRating', 'requestId': request_id, **scope})
        assert response.status_code == 200, response.text
        return client.get(f"/api/v1/conversations/{conversation['id']}/messages").json()[-1]

    # No viewer/tab information reaches the server: an unopened model is still searchable.
    all_content = ask('all-content')
    assert set(all_content['versionIds']) == {report['versionId'], model_id}
    assert pending_id not in all_content['versionIds'] and archived_id not in all_content['versionIds']
    assert {source['versionId'] for source in all_content['citations']} == {report['versionId'], model_id}
    assert 'sida 1' in all_content['content'] and 'Modellmetadata' in all_content['content']
    assert all(all_content['generationIds'])
    model_sources = [source for source in all_content['citations'] if source.get('kind') == 'model']
    overview = next(source for source in model_sources if 'objectId' not in source)
    assert overview['point'] == [5, 3, -5]
    assert 'Antal registrerade IFC-våningsplan (våningar) i modellen: 2.' in overview['excerpt']
    assert 'Antal objekt med konverterad geometri: 2.' in overview['excerpt']
    assert 'Objekttyp IfcWall: 1.' in overview['excerpt']
    obj = next(source for source in model_sources if source.get('objectId') == 'wall-a')
    assert obj['point'] == [2, 1.5, -1] and 'FireRating: EI60' in obj['excerpt']
    assert all('page' not in source and 'chunkId' not in source for source in model_sources)

    pdf_only = ask('pdf-only', versionIds=[report['versionId']])
    assert pdf_only['citations'] and all(source['versionId'] == report['versionId'] for source in pdf_only['citations'])
    model_only = ask('model-only', versionIds=[model_id])
    assert model_only['citations'] and all(source.get('kind') == 'model' for source in model_only['citations'])
    explicit_mixed = ask('mixed', versionIds=[model_id, report['versionId'], model_id])
    assert explicit_mixed['versionIds'] == [model_id, report['versionId']]
    assert {source['versionId'] for source in explicit_mixed['citations']} == {model_id, report['versionId']}
    empty = ask('none', versionIds=[])
    assert empty['versionIds'] == [] and empty['citations'] == []
    assert 'Inga matchande källutdrag' in empty['content']
    assert client.post(endpoint, json={'message': 'våningar', 'requestId': 'archived', 'versionIds': [archived_id]}).status_code == 404


def test_chat_model_floor_question_foreign_scope_and_exact_revision_replay(client):
    document_id, original_id = stored_model(client)
    conversation = client.post('/api/v1/buildings/demo-building/conversations', json={}).json()
    endpoint = f"/api/v1/conversations/{conversation['id']}/messages/stream"
    body = {'message': 'Visa modellens våningar', 'requestId': 'original-model', 'versionIds': [original_id]}
    response = client.post(endpoint, json=body)
    assert response.status_code == 200, response.text
    original = client.get(f"/api/v1/conversations/{conversation['id']}/messages").json()[-1]
    assert original['citations'] and 'i modellen: 2.' in original['content']
    assert original['citations'][0]['revision'] == 'M1'
    _, newer_id = stored_model(client, document_id=document_id, level_count=3)
    current = client.post(endpoint, json={'message': body['message'], 'requestId': 'current-model'})
    assert current.status_code == 200
    latest = client.get(f"/api/v1/conversations/{conversation['id']}/messages").json()[-1]
    assert latest['versionIds'] == [newer_id] and 'i modellen: 3.' in latest['content']
    assert latest['citations'][0]['versionId'] == newer_id
    # Old exact revisions remain explicitly selectable, even after a newer publication.
    assert client.post(endpoint, json={**body, 'requestId': 'old-model-again'}).status_code == 200
    old_again = client.get(f"/api/v1/conversations/{conversation['id']}/messages").json()[-1]
    assert old_again['citations'] == original['citations']
    with client.app.state.database.transaction() as session:
        session.get(Document, document_id).archived = 1
    replay = client.post(endpoint, json=body)
    assert replay.status_code == 200 and 'i modellen: 2.' in replay.text
    assert 'i modellen: 3.' not in replay.text
    messages = client.get(f"/api/v1/conversations/{conversation['id']}/messages").json()
    assert len(messages) == 6 and messages[1] == original
    foreign = client.post('/api/v1/buildings', json={'name': 'Other'}).json()
    _, foreign_version = stored_model(client, building=foreign['id'])
    assert client.post(endpoint, json={**body, 'requestId': 'foreign-model', 'versionIds': [foreign_version]}).status_code == 404


def test_chat_model_metadata_reaches_openai_without_pdf_pages(client, monkeypatch):
    import openai
    from types import SimpleNamespace
    report = upload(client, pdf('Spricka i rapporten'))
    work(client)
    _, model_id = stored_model(client)
    prompts = []

    class FakeStream:
        def __iter__(self):
            return iter([SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content='Mockat svar [1]'), finish_reason='stop')])])

        def close(self):
            pass

    def create(**kwargs):
        prompts.append(kwargs['messages'][0]['content'])
        return FakeStream()

    monkeypatch.setattr(openai, 'OpenAI', lambda **kwargs: SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create))))
    monkeypatch.setenv('WORKSPACE_AI_MODE', 'openai')
    monkeypatch.setenv('OPENAI_API_KEY', 'test-only-no-network')
    conversation = client.post('/api/v1/buildings/demo-building/conversations', json={}).json()
    endpoint = f"/api/v1/conversations/{conversation['id']}/messages/stream"
    response = client.post(endpoint, json={'message': 'Spricka våningar FireRating', 'requestId': 'mixed-prompt',
                                          'versionIds': [report['versionId'], model_id]})
    assert response.status_code == 200, response.text
    message = client.get(f"/api/v1/conversations/{conversation['id']}/messages").json()[-1]
    assert message['status'] == 'completed' and message['content'] == 'Mockat svar [1]'
    assert prompts and 'modellmetadata' in prompts[0] and 'sida 1' in prompts[0]
    assert 'i modellen: 2.' in prompts[0] and 'FireRating: EI60' in prompts[0]
    assert any(source.get('kind') == 'model' for source in message['citations'])
