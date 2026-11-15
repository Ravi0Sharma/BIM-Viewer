"""Whole-set review membership, historical evidence, ambiguity and building boundaries."""
from copy import deepcopy

from workspace.core.db import Document, Generation, Version
from helpers import stored_model

ROOT = '/api/v1/buildings/demo-building/object-reviews'
PATH = 'Pset_DoorCommon.FireRating'


def doors(client, count=205, warnings=None, building='demo-building'):
    document, version_id = stored_model(client, building=building, level_count=3)
    with client.app.state.database.transaction() as session:
        version = session.get(Version, version_id)
        manifest = deepcopy(version.manifest)
        objects = [{'id': f'door-{i:03}', 'name': f'Dörr {i}', 'type': 'IfcDoor', 'levelId': 'level-2',
                    'properties': [], 'relations': []} for i in range(count)]
        # A real present value must not match missing; null and whitespace do.
        objects.extend([{**objects[0], 'id': 'present', 'properties': [{'path': PATH, 'value': 'EI60'}]},
                        {**objects[0], 'id': 'null', 'properties': [{'path': PATH, 'value': None}]},
                        {**objects[0], 'id': 'blank', 'properties': [{'path': PATH, 'value': '  '}]},
                        {**objects[0], 'id': 'ambiguous', 'properties': [{'path': PATH, 'value': None}, {'path': PATH, 'value': 'EI30'}]},
                        {**objects[0], 'id': 'other-floor', 'levelId': 'level-1'}])
        manifest['semanticIndex'] = {'schemaVersion': 1, 'coverage': 'ifc-products', 'inventoryComplete': True,
            'propertyCoverage': 'supported-ifc-properties', 'warnings': warnings or [], 'objects': objects}
        manifest['objects'] = [{**objects[0], 'bounds': [0, 0, 0, 1, 2, 1]}]
        version.manifest = manifest
        session.get(Generation, version.generation_id).config = {'manifest': manifest}
        return document, version_id, version.generation_id


def prepare(client, versions, **body):
    response = client.post(ROOT, json={'question': 'Visa dörrar på plan 2 som saknar brandklass', 'versionIds': versions, **body})
    assert response.status_code == 201, response.text
    return response.json()


def test_full_membership_pagination_save_and_original_generation(client):
    document, version, generation = doors(client)
    review = prepare(client, [version])
    assert review['count'] == 207
    assert len(review['rows']) == 100
    assert review['query']['modelLevels'] == [{'versionId': version, 'indexGenerationId': generation, 'levelId': 'level-2'}]
    assert review['query']['properties'] == [{'path': PATH, 'operator': 'missing'}]
    endpoint = ROOT + '/' + review['id']
    members = client.get(endpoint + '/members').json()
    assert len(members) == review['count']
    pages = [client.get(endpoint, params={'offset': offset}).json()['rows'] for offset in (0, 100, 200)]
    assert [row['objectId'] for page in pages for row in page] == [member['objectId'] for member in members]
    assert 'present' not in {member['objectId'] for member in members}
    assert 'ambiguous' not in {member['objectId'] for member in members}
    assert 'other-floor' not in {member['objectId'] for member in members}
    assert sum(row['renderable'] for page in pages for row in page) == 1
    assert client.get(ROOT).json() == []
    saved = client.patch(endpoint, json={'title': 'Brandklass plan 2', 'entityRevision': 1})
    assert saved.status_code == 200
    assert client.get(ROOT).json()[0]['id'] == review['id']
    assert client.patch(endpoint, json={'title': 'Stale', 'entityRevision': 1}).status_code == 409
    # A new current generation cannot rewrite saved membership or object evidence.
    with client.app.state.database.transaction() as session:
        row = session.get(Version, version)
        manifest = deepcopy(row.manifest)
        manifest['semanticIndex']['objects'] = []
        replacement = Generation(version_id=version, status='ready', config={'manifest': manifest})
        session.add(replacement); session.flush()
        row.generation_id = replacement.id; row.manifest = manifest
        session.get(Document, document).archived = 1
    assert client.get(endpoint + '/members').json() == members
    detail = client.get(endpoint + '/objects/0').json()
    assert detail['indexGenerationId'] == generation
    assert detail['properties'] == [{'path': PATH, 'value': '  '}]
    assert client.get(endpoint).json()['title'] == 'Brandklass plan 2'


def test_ambiguous_floor_keeps_other_filters_and_requires_choice(client):
    _, first, generation = doors(client, count=2)
    _, second, _ = doors(client, count=3)
    review = prepare(client, [first, second])
    assert review['clarification'] and review['count'] == 0
    assert review['query']['properties'][0]['operator'] == 'missing'
    assert client.patch(ROOT + '/' + review['id'], json={'title': 'Cannot save', 'entityRevision': 1}).status_code == 422
    query = {**review['query'], 'modelLevels': [{'versionId': first, 'indexGenerationId': generation, 'levelId': 'level-2'}]}
    clarified = prepare(client, [first, second], query=query)
    assert clarified['count'] == 4
    assert {row['versionId'] for row in clarified['rows']} == {first}
    query['modelLevels'][0]['indexGenerationId'] = 'not-a-generation'
    assert client.post(ROOT, json={'question': 'x', 'versionIds': [first], 'query': query}).status_code == 422


def test_unknown_property_coverage_is_not_a_verified_missing_value(client):
    _, version, _ = doors(client, count=1, warnings=['Extraction gap'])
    review = prepare(client, [version])
    assert not review['coverage']['complete']
    assert all(row['assessment'].startswith('Ej avgörbart') for row in review['rows'])


def test_empty_scope_unsupported_text_and_building_boundaries(client):
    assert prepare(client, [], question='Visa dörrar')['count'] == 0
    _, version, _ = doors(client, count=1)
    unsupported = prepare(client, [version], question='Visa dörrar men ignorera röda installationer')
    assert unsupported['clarification'] and not unsupported['rows']
    other = client.post('/api/v1/buildings', json={'name': 'Other'}).json()['id']
    review = prepare(client, [version])
    other_path = f"/api/v1/buildings/{other}/object-reviews/{review['id']}"
    for suffix in ('', '/members', '/objects/0'):
        assert client.get(other_path + suffix).status_code == 404
    assert client.patch(other_path, json={'title': 'No', 'entityRevision': 1}).status_code == 404
    assert client.post(f'/api/v1/buildings/{other}/object-reviews', json={'question': 'Visa dörrar', 'versionIds': [version]}).status_code in (404, 422)
    assert client.post(ROOT, json={'question': 'Visa dörrar', 'versionIds': [version], 'generations': {}}).status_code == 422


def test_edit_and_object_scope_stay_frozen_and_do_not_rewrite_saved_review(client):
    _, version, generation = doors(client, count=1)
    _, second, _ = doors(client, count=2)
    review = prepare(client, [version, second], question='Visa dörrar', objectRef={'versionId': version, 'indexGenerationId': generation, 'objectId': 'door-000'})
    assert review['count'] == 1
    assert review['scope']['versionIds'] == [version]
    changed = prepare(client, review['scope']['versionIds'], question=review['question'],
                      objectRef=review['scope']['objectRef'], generations={version: generation},
                      query={'properties': [{'path': PATH, 'operator': 'exists'}]})
    assert changed['count'] == 0 and changed['id'] != review['id']
    assert client.get(ROOT + '/' + review['id']).json()['count'] == 1


def test_storey_name_binds_to_the_only_model_holding_matching_objects(client):
    _, first, generation = doors(client, count=2)
    _, other = stored_model(client, level_count=3)  # has its own "Plan 2", but no doors
    review = prepare(client, [first, other], question='Visa dörrar på plan 2')
    assert not review['clarification'] and review['count'] == 6
    assert review['query']['modelLevels'] == [{'versionId': first, 'indexGenerationId': generation, 'levelId': 'level-2'}]
    assert 'levelName' not in review['query']
    unknown = prepare(client, [first], question='Visa dörrar på plan 9')
    assert unknown['clarification'] and unknown['count'] == 0 and 'levelName' not in unknown['query']
