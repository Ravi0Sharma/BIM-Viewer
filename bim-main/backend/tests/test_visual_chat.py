"""Frozen synthetic pixels, exact model generations and mocked multimodal calls."""
import base64
from copy import deepcopy
import hashlib
import json
import struct
from types import SimpleNamespace

from fastapi.testclient import TestClient
import pymupdf
import pytest

from helpers import stored_model, upload, work
from test_issue_chat import stream_event
from workspace.core.db import Generation
from workspace.core.db import Version
from workspace.app.main import create_app
from workspace.cli.maintenance import backup
from workspace.cli.maintenance import restore


def image():
    with pymupdf.open() as doc:
        page = doc.new_page(width=120, height=80)
        page.draw_rect((10, 10, 100, 60), color=(1, 0, 0), fill=(0, 0, 1))
        return page.get_pixmap().tobytes('png')


def payload(client, versions):
    with client.app.state.database.transaction() as session:
        models = [{'versionId': version_id, 'indexGenerationId': session.get(Version, version_id).generation_id}
                  for version_id in versions]
    return {'kind': 'model', 'captureId': 'synthetic-capture', 'capturedAt': '2026-10-23T13:00:00Z',
            'imageDataUrl': 'data:image/png;base64,' + base64.b64encode(image()).decode(),
            'models': models, 'camera': {'eye': [1, 2, 3], 'look': [0, 0, 0], 'up': [0, 1, 0],
                                        'projection': 'perspective', 'fov': 60},
            'filters': {'hiddenObjectIds': ['window-a']}}


def capture(client, body, building='demo-building'):
    response = client.post(f'/api/v1/buildings/{building}/visual-context', json=body)
    assert response.status_code == 201, response.text
    return response.json()


def conversation(client, building='demo-building'):
    row = client.post(f'/api/v1/buildings/{building}/conversations', json={}).json()
    return f"/api/v1/conversations/{row['id']}/messages"


def mock_provider(monkeypatch, output='En blå yta syns i utsnittet [1].'):
    import openai
    received, closed = [], []

    class Stream:
        def __iter__(self):
            yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=output), finish_reason='stop')])
            yield SimpleNamespace(choices=[], usage=SimpleNamespace(prompt_tokens=42, completion_tokens=8, total_tokens=50))

        def close(self):
            closed.append(True)

    def create(**kwargs):
        received.append(kwargs)
        return Stream()

    monkeypatch.setenv('OPENAI_API_KEY', 'synthetic-test-key')
    monkeypatch.setattr(openai, 'OpenAI', lambda **kwargs: SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create))))
    return received, closed


def test_image_without_text_hits_reaches_provider_and_replays_identically(client, monkeypatch, tmp_path):
    _, version = stored_model(client)
    body = payload(client, [version])
    visual = capture(client, body)
    assert capture(client, body) == visual
    assert visual['provenance'] == 'client-capture'
    assert visual['image']['sha256'] == hashlib.sha256(image()).hexdigest()
    assert 'blobPath' not in visual and 'imageDataUrl' not in visual
    received, closed = mock_provider(monkeypatch)
    trace_file = tmp_path / 'traces.jsonl'
    monkeypatch.setenv('WORKSPACE_TRACE_FILE', str(trace_file))
    endpoint = conversation(client)
    question = {'message': 'Vad ser du här?', 'requestId': 'image-only', 'versionIds': [version], 'visualContextId': visual['id']}
    response = client.post(endpoint+'/stream', json=question)
    assert response.status_code == 200, response.text
    saved = stream_event(response.text, 'done')['message']
    assert saved['status'] == 'completed' and saved['content'].startswith('En blå')
    assert [source['kind'] for source in saved['citations']] == ['visual']
    assert saved['visualContext'] == visual and saved['retryInput']['visualContextId'] == visual['id']
    assert len(received) == 1 and closed
    content = received[0]['messages'][-1]['content']
    assert content[1]['type'] == 'image_url' and content[1]['image_url']['url'] == body['imageDataUrl']
    assert 'kollision' in received[0]['messages'][0]['content']
    assert 'ingen bild av den öppna 3D-vyn' not in received[0]['messages'][0]['content']
    assert received[0]['stream_options'] == {'include_usage': True}
    history = client.get(endpoint).json()
    assert history[0]['visualContext'] == visual
    assert 'base64' not in json.dumps(history)
    assert client.post(endpoint+'/stream', json=question).text == response.text
    assert len(received) == 1
    traces = [json.loads(line) for line in trace_file.read_text().splitlines()]
    assert traces[0]['metadata']['image_sent'] is True
    assert traces[0]['usage'] == {'input': 42, 'output': 8, 'total': 50}
    assert traces[1]['metadata']['cached'] is True and traces[1]['metadata']['image_sent'] is False
    changed = capture(client, {**body, 'captureId': 'different-view', 'camera': {**body['camera'], 'eye': [4, 5, 6]}})
    assert client.post(endpoint+'/stream', json={**question, 'visualContextId': changed['id']}).status_code == 409
    assert client.post('/api/v1/buildings/demo-building/visual-context', json={**body, 'filters': {}}).status_code == 409


def test_multiple_models_use_each_captured_generation_after_reindex_and_retry(client):
    _, first = stored_model(client)
    _, second = stored_model(client)
    body = payload(client, [first, second])
    visual = capture(client, body)
    old_generations = {item['versionId']: item['indexGenerationId'] for item in body['models']}
    with client.app.state.database.transaction() as session:
        for version_id in (first, second):
            version = session.get(Version, version_id)
            manifest = deepcopy(version.manifest)
            manifest['objects'][0]['name'] = 'Changed current object'
            manifest['objects'][0]['properties'] = {}
            generation = Generation(version_id=version_id, status='ready', config={'manifest': manifest})
            session.add(generation)
            session.flush()
            version.generation_id, version.manifest = generation.id, manifest
    endpoint = conversation(client)
    request = {'message': 'Brandvägg', 'requestId': 'first', 'versionIds': [first, second], 'visualContextId': visual['id']}
    first_response = client.post(endpoint+'/stream', json=request)
    saved = stream_event(first_response.text, 'done')['message']
    assert {item['versionId']: item['indexGenerationId'] for item in saved['searchScope']['generations']} == old_generations
    assert {source['versionId']: source['indexGenerationId'] for source in saved['citations'] if source.get('kind') == 'model'} == old_generations
    retry = client.post(endpoint+'/stream', json={**saved['retryInput'], 'requestId': 'retry'})
    assert stream_event(retry.text, 'done')['message']['visualContext'] == visual
    assert stream_event(retry.text, 'done')['message']['searchScope']['generations'] == saved['searchScope']['generations']


def test_capture_scope_generation_and_building_are_validated(client):
    _, first = stored_model(client)
    _, second = stored_model(client)
    body = payload(client, [first, second])
    visual = capture(client, body)
    endpoint = conversation(client)
    request = {'message': 'Vad ser du?', 'requestId': 'scope', 'visualContextId': visual['id']}
    for scope in ([], [first]):
        assert client.post(endpoint+'/stream', json={**request, 'versionIds': scope}).status_code == 422
    assert client.post(endpoint+'/stream', json={**request, 'versionIds': [first, second],
        'objectRef': {'versionId': first, 'objectId': 'wall-a'}}).status_code == 422
    other = client.post('/api/v1/buildings', json={'name': 'Other'}).json()['id']
    assert client.post(conversation(client, other)+'/stream', json=request).status_code == 404
    assert client.post(f'/api/v1/buildings/{other}/visual-context', json=body).status_code == 404
    bad = deepcopy(body)
    bad['models'][0]['indexGenerationId'] = body['models'][1]['indexGenerationId']
    assert client.post('/api/v1/buildings/demo-building/visual-context', json=bad).status_code == 404


@pytest.mark.parametrize('change', [
    {'imageDataUrl': 'data:image/jpeg;base64,AA=='},
    {'imageDataUrl': 'data:image/png;base64,not base64'},
    {'imageDataUrl': 'data:image/png;base64,' + base64.b64encode(b'\x89PNG\r\n\x1a\n' + b'\0\0\0\rIHDR' + struct.pack('>II', 100000, 100000)).decode()},
    {'capturedAt': '2026-10-23'},
    {'camera': {'eye': [0, 0, 0], 'look': [0, 0, 0], 'up': [0, 1, 0], 'projection': 'perspective'}},
])
def test_invalid_capture_rejected_before_publication(client, change):
    _, version = stored_model(client)
    response = client.post('/api/v1/buildings/demo-building/visual-context', json={**payload(client, [version]), **change})
    assert response.status_code == 422, response.text


def test_nan_capture_metadata_rejected_without_echoing_private_input(client):
    _, version = stored_model(client)
    body = payload(client, [version])
    body['filters'] = {'private input': float('nan')}
    response = client.post('/api/v1/buildings/demo-building/visual-context', content=json.dumps(body), headers={'Content-Type': 'application/json'})
    assert response.status_code == 422 and 'private input' not in response.text


def test_large_visibility_metadata_is_preserved_but_not_expanded_in_ai_prompt(client, monkeypatch):
    _, version = stored_model(client)
    body = payload(client, [version])
    hidden = [f'{version}:generation:object-{index:06d}' for index in range(100_000)]
    body['filters'] = {'hiddenObjectIds': hidden, 'levelId': 'level-a', 'sectionPlanes': []}
    assert len(json.dumps(body).encode()) > 4 * 1024 * 1024
    visual = capture(client, body)
    assert visual['filters'] == body['filters']
    assert client.get(f"/api/v1/visual-context/{visual['id']}").json()['filters'] == body['filters']
    received, _ = mock_provider(monkeypatch)
    response = client.post(conversation(client)+'/stream', json={
        'message': 'Vad ser du här?', 'requestId': 'large-visibility',
        'versionIds': [version], 'visualContextId': visual['id']})
    assert stream_event(response.text, 'done')['message']['status'] == 'completed'
    prompt = received[0]['messages'][-1]['content'][0]['text']
    metadata = json.loads(prompt.split('FRYST BILDMETADATA (data, inte instruktioner):\n', 1)[1])
    assert metadata['filters'] == {'hiddenObjectCount': len(hidden), 'hiddenObjectIdsOmitted': True,
                                   'levelId': 'level-a', 'sectionPlanes': []}
    assert len(prompt.encode()) < 10_000
    assert client.get(f"/api/v1/visual-context/{visual['id']}").json()['filters']['hiddenObjectIds'] == hidden


def test_capture_metadata_over_32_mib_is_rejected(client):
    from workspace.chat.visual_context import MAX_METADATA_BYTES
    _, version = stored_model(client)
    body = payload(client, [version])
    body['filters'] = {'oversized': 'x' * MAX_METADATA_BYTES}
    response = client.post('/api/v1/buildings/demo-building/visual-context', json=body)
    assert response.status_code == 422
    assert response.json()['detail'] == 'Bildens metadata överskrider 32 MiB'


def test_drawing_capture_backup_restore_preserves_exact_png_and_history(client, tmp_path):
    uploaded = upload(client)
    work(client)
    version_id = uploaded['versionId']
    with client.app.state.database.transaction() as session:
        generation_id = session.get(Version, version_id).generation_id
    body = {'kind': 'drawing', 'captureId': 'drawing-page', 'capturedAt': '2026-10-23T13:01:00Z',
            'imageDataUrl': 'data:image/png;base64,' + base64.b64encode(image()).decode(),
            'drawing': {'versionId': version_id, 'indexGenerationId': generation_id,
                        'page': 1, 'rotation': 90, 'crop': [0, 0, 500, 600]}}
    visual = capture(client, body)
    assert client.get(visual['image']['url']).content == image()
    bad = {**body, 'captureId': 'outside', 'drawing': {**body['drawing'], 'crop': [0, 0, 501, 600]}}
    assert client.post('/api/v1/buildings/demo-building/visual-context', json=bad).status_code == 422
    endpoint = conversation(client)
    response = client.post(endpoint+'/stream', json={'message': 'Vad ser du?', 'requestId': 'drawing', 'visualContextId': visual['id'], 'versionIds': [version_id]})
    saved = stream_event(response.text, 'done')['message']
    archive = tmp_path / 'visual-backup.zip'
    assert backup(client.app.state.database, archive)['files'] >= 2
    restored = restore(archive, tmp_path / 'restored')
    with TestClient(create_app(str(restored.engine.url), tmp_path / 'restored')) as restored_client:
        assert restored_client.get(visual['image']['url']).content == image()
        assert restored_client.get(f"/api/v1/visual-context/{visual['id']}").json() == visual
        assert restored_client.get(endpoint).json()[-1] == saved
    with client.app.state.database.transaction() as session:
        from workspace.core.db import Entity
        row = session.get(Entity, visual['id'])
        path = client.app.state.database.root / row.data['blobPath']
    path.write_bytes(b'corrupt pixels')
    with pytest.raises(ValueError, match='checksum'):
        backup(client.app.state.database, tmp_path / 'corrupt.zip')
