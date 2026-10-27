from copy import deepcopy

from helpers import issue_payload, stored_model
from workspace.core.db import Generation, Version


def test_saved_view_freezes_all_generations_and_rejects_cross_version_mapping(client):
    _, anchor = stored_model(client)
    _, other = stored_model(client)
    with client.app.state.database.transaction() as session:
        generations = {vid: session.get(Version, vid).generation_id for vid in [anchor, other]}
    body = {**issue_payload(key='frozen-view'), 'location': {
        'kind': 'model', 'modelVersionId': anchor, 'objectId': 'wall-a', 'point': [2, 1, -1],
        'indexGenerationId': generations[anchor], 'visibleModelVersionIds': [anchor, other],
        'modelGenerations': deepcopy(generations),
    }}
    saved = client.post('/api/v1/buildings/demo-building/issues', json=body)
    assert saved.status_code == 201, saved.text
    assert saved.json()['location']['modelGenerations'] == generations
    with client.app.state.database.transaction() as session:
        for vid in [anchor, other]:
            version = session.get(Version, vid)
            generation = Generation(version_id=vid, status='ready', config={'manifest': deepcopy(version.manifest)})
            session.add(generation)
            session.flush()
            version.generation_id = generation.id
    replay = client.post('/api/v1/buildings/demo-building/issues', json=body)
    assert replay.status_code == 201
    assert replay.json()['id'] == saved.json()['id']
    assert replay.json()['location'] == saved.json()['location']
    body['createRequestId'] = 'wrong-map'
    body['location']['modelGenerations'][other] = generations[anchor]
    assert client.post('/api/v1/buildings/demo-building/issues', json=body).status_code == 404
    body['location']['modelGenerations'] = {anchor: generations[other]}
    assert client.post('/api/v1/buildings/demo-building/issues', json=body).status_code == 422


def test_legacy_create_retry_keeps_original_generation_map(client):
    _, anchor = stored_model(client)
    body = {**issue_payload(key='legacy-view'), 'location': {
        'kind': 'model', 'modelVersionId': anchor, 'objectId': 'wall-a', 'point': [2, 1, -1],
    }}
    saved = client.post('/api/v1/buildings/demo-building/issues', json=body)
    assert saved.status_code == 201, saved.text
    location = saved.json()['location']
    assert location['modelGenerations'] == {anchor: location['indexGenerationId']}
    assert client.post('/api/v1/buildings/demo-building/issues', json=body).json()['location'] == location
