"""Synthetic model evidence; no IFC conversion, live jobs or external services."""
from copy import deepcopy
import hashlib
import json

from fastapi import HTTPException
import pytest
from sqlalchemy import event, inspect, select
from sqlalchemy.orm import defer

from workspace.core.db import Building
from workspace.core.db import Database
from workspace.core.db import Document
from workspace.core.db import Generation
from workspace.core.db import Job
from workspace.core.db import Version
from workspace.models.generations import ViewerManifestCache
from workspace.models.generations import model_generation
from workspace.documents.versions import add_version
from workspace.jobs.queue import queue_job
from workspace.core.references import validate_location
from workspace.jobs.queue import claim
from workspace.jobs.runner import process_next
from workspace.jobs.indexing import process_version


@pytest.fixture
def database(tmp_path, monkeypatch):
    monkeypatch.setenv('WORKSPACE_S3_BUCKET', '')
    db = Database(f'sqlite:///{tmp_path / "model-generations.db"}', tmp_path)
    db.migrate()
    with db.transaction() as session:
        session.add(Building(id='building', name='Synthetic', levels=[]))
    yield db
    db.engine.dispose()


def upload(database, document_id=None):
    source = database.root / 'blobs' / 'original.ifc'
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_bytes(b'Synthetic IFC original, never parsed')
    with database.transaction() as session:
        document = session.get(Document, document_id) if document_id else Document(
            building_id='building', title='Synthetic model', kind='model')
        session.add(document)
        session.flush()
        version, job = add_version(session, document, 'original.ifc', 'blobs/original.ifc',
                                   hashlib.sha256(source.read_bytes()).hexdigest())
        return document.id, version.id, job.id


def reindex(database, version_id):
    with database.transaction() as session:
        version = session.get(Version, version_id)
        job = queue_job(session, 'building', 'model-conversion', {'versionId': version_id})
        version.active_job_id = job.id
        return job.id


def converter(monkeypatch, before_return=None):
    calls = []

    def convert(kind, source, output):
        assert kind == 'model'
        calls.append(output.name)
        output.mkdir(parents=True, exist_ok=True)
        (output / 'mesh.json').write_text(json.dumps({'generation': output.name}))
        result = {'converter': 'synthetic-v1', 'artifactPath': 'mesh.json',
                  'bounds': [0, 0, 0, 1, 1, 1], 'objects': [{'id': 'same-guid', 'name': output.name}]}
        if before_return:
            before_return(len(calls))
        return result

    monkeypatch.setattr('workspace.cli.processing.run_bounded', convert)
    return calls


def current(database, version_id):
    with database.transaction() as session:
        version = session.get(Version, version_id)
        return version.generation_id, deepcopy(version.manifest)


def test_reindex_preserves_exact_generation_and_artifact(database, monkeypatch):
    converter(monkeypatch)
    _, version_id, _ = upload(database)
    original = (database.root / 'blobs/original.ifc').read_bytes()
    assert process_next(database)
    first_id, first_manifest = current(database, version_id)
    first_bytes = (database.root / first_manifest['artifactPath']).read_bytes()
    reindex(database, version_id)
    assert process_next(database)
    second_id, second_manifest = current(database, version_id)
    assert second_id != first_id
    assert second_manifest['artifactPath'] != first_manifest['artifactPath']
    assert (database.root / first_manifest['artifactPath']).read_bytes() == first_bytes
    assert (database.root / 'blobs/original.ifc').read_bytes() == original
    with database.transaction() as session:
        version = session.get(Version, version_id)
        generation, manifest = model_generation(session, version, first_id)
        assert generation.config['manifest'] == first_manifest
        assert manifest['objects'][0]['name'] == first_id
        assert manifest['indexGenerationId'] == first_id
        assert manifest['artifactUrl'].endswith('?generationId=' + first_id)
        manifest['objects'][0]['name'] = 'caller edit'
        assert model_generation(session, version, first_id)[1]['objects'][0]['name'] == first_id
        assert model_generation(session, version)[0].id == second_id


@pytest.mark.parametrize('format', ['mesh-json', 'xkt'])
def test_viewer_manifest_is_small_and_generation_bound(database, monkeypatch, format):
    from fastapi.testclient import TestClient
    from workspace.app.main import create_app
    from workspace.app.main import get_database

    monkeypatch.setenv('SITE_PASSWORD', '')
    converter(monkeypatch)
    _, version_id, _ = upload(database)
    assert process_next(database)
    first_id, manifest = current(database, version_id)
    manifest = {**manifest, 'format': format, 'levels': [{'id': 'floor-A', 'name': 'First'}],
                'semanticIndex': {'objects': [{'id': 'semantic-only', 'properties': 'x' * 10000}]}}
    with database.transaction() as session:
        generation = session.get(Generation, first_id)
        generation.config = {**generation.config, 'manifest': manifest}
    reindex(database, version_id)
    assert process_next(database)
    app = create_app()
    app.dependency_overrides[get_database] = lambda: database
    client = TestClient(app)  # Fixture database; no app startup or live worker.
    url = f'/api/v1/model-versions/{version_id}/manifest'
    response = client.get(url, params={'generationId': first_id, 'view': 'viewer'})
    assert response.status_code == 200
    compact = response.json()
    assert 'semanticIndex' not in compact and 'artifactPath' not in compact
    assert compact['objects'] == ([] if format == 'mesh-json' else manifest['objects'])
    assert compact['levels'] == manifest['levels']
    assert compact['bounds'] == manifest['bounds']
    assert compact['indexGenerationId'] == first_id
    assert compact['artifactUrl'].endswith('?generationId=' + first_id)
    full = client.get(url, params={'generationId': first_id}).json()
    assert full['semanticIndex'] == manifest['semanticIndex']
    assert full['objects'] == manifest['objects']
    assert client.get(compact['artifactUrl']).content == (database.root / manifest['artifactPath']).read_bytes()
    assert client.get(url, params={'generationId': 'missing', 'view': 'viewer'}).status_code == 404
    assert client.get(url, params={'view': 'typo'}).status_code == 422
    with database.transaction() as session:
        assert session.get(Generation, first_id).config['manifest'] == manifest


def test_model_lists_do_not_read_large_manifest_column(database, monkeypatch):
    from fastapi.testclient import TestClient
    from workspace.app.main import create_app
    from workspace.app.main import get_database

    monkeypatch.setenv('SITE_PASSWORD', '')
    converter(monkeypatch)
    document_id, version_id, _ = upload(database)
    assert process_next(database)
    app = create_app()
    app.dependency_overrides[get_database] = lambda: database
    statements = []

    def record(connection, cursor, statement, parameters, context, many):
        statements.append(statement)

    event.listen(database.engine, 'before_cursor_execute', record)
    try:
        client = TestClient(app)
        workspace = client.get('/api/v1/buildings/building/workspace')
        versions = client.get(f'/api/v1/models/{document_id}/versions')
        assert workspace.status_code == versions.status_code == 200
        assert workspace.json()['models'][0]['versions'][0]['id'] == version_id
        assert versions.json()[0]['id'] == version_id
        assert all('workspace_versions.manifest' not in sql for sql in statements)
    finally:
        event.remove(database.engine, 'before_cursor_execute', record)


@pytest.mark.parametrize('fallback', [False, True])
def test_viewer_projection_never_materializes_large_json_columns(database, monkeypatch, fallback):
    converter(monkeypatch)
    _, version_id, _ = upload(database)
    assert process_next(database)
    generation_id, original = current(database, version_id)
    manifest = {**original, 'format': 'mesh-json', 'objects': [{'id': 'rendered'}],
                'semanticIndex': {'objects': [{'properties': 'bulk' * 10000}]},
                'futureMetadata': {'nested': [None, True, {'value': 7}]}}
    with database.transaction() as session:
        version = session.get(Version, version_id)
        generation = session.get(Generation, generation_id)
        version.manifest = manifest
        generation.config = {} if fallback else {'manifest': manifest}
    with database.transaction() as session:
        version = session.scalar(select(Version).options(defer(Version.manifest, raiseload=True))
                                 .where(Version.id == version_id))
        generation, compact = model_generation(session, version, viewer=True)
        assert 'manifest' in inspect(version).unloaded
        assert 'config' in inspect(generation).unloaded
        assert compact['futureMetadata'] == manifest['futureMetadata']
        assert compact['objects'] == [] and 'semanticIndex' not in compact
        assert compact['indexGenerationId'] == generation_id


def test_projection_keeps_missing_legacy_and_omitted_only_manifest_distinct(database, monkeypatch):
    converter(monkeypatch)
    _, version_id, _ = upload(database)
    assert process_next(database)
    generation_id, _ = current(database, version_id)
    with database.transaction() as session:
        session.get(Generation, generation_id).config = {'manifest': {'semanticIndex': None}}
        session.get(Version, version_id).manifest = {'legacyOnly': True}
        session.add(Generation(id='unknown-viewer-past', version_id=version_id, status='ready', config={}))
    with database.transaction() as session:
        version = session.scalar(select(Version).options(defer(Version.manifest, raiseload=True))
                                 .where(Version.id == version_id))
        assert 'legacyOnly' not in model_generation(session, version, viewer=True)[1]
        with pytest.raises(HTTPException) as error:
            model_generation(session, version, 'unknown-viewer-past', viewer=True)
        assert error.value.status_code == 409


def test_ready_generation_cache_reuses_projection_but_keeps_validation(database, monkeypatch):
    converter(monkeypatch)
    _, version_id, _ = upload(database)
    assert process_next(database)
    generation_id, manifest = current(database, version_id)
    with database.transaction() as session:
        session.get(Generation, generation_id).config = {'manifest': {**manifest, 'format': 'mesh-json'}}
    cache = ViewerManifestCache()
    statements = []

    def record(connection, cursor, statement, parameters, context, many):
        statements.append(statement)

    def resolve():
        with database.transaction() as session:
            version = session.scalar(select(Version).options(defer(Version.manifest, raiseload=True))
                                     .where(Version.id == version_id))
            return model_generation(session, version, viewer=True, viewer_cache=cache)[1]

    event.listen(database.engine, 'before_cursor_execute', record)
    try:
        first = resolve()
        first['bounds'][0] = 999
        second = resolve()
        assert second['bounds'][0] == manifest['bounds'][0]
        assert sum('json_remove' in statement for statement in statements) == 1
        with database.transaction() as session:
            session.get(Generation, generation_id).status = 'failed'
        with pytest.raises(HTTPException) as error:
            resolve()
        assert error.value.status_code == 409
    finally:
        event.remove(database.engine, 'before_cursor_execute', record)


@pytest.mark.parametrize('fallback,format', [(True, 'mesh-json'), (False, 'xkt')])
def test_viewer_cache_excludes_mutable_legacy_and_xkt(database, monkeypatch, fallback, format):
    converter(monkeypatch)
    _, version_id, _ = upload(database)
    assert process_next(database)
    generation_id, manifest = current(database, version_id)
    with database.transaction() as session:
        session.get(Version, version_id).manifest = {**manifest, 'format': format}
        session.get(Generation, generation_id).config = {} if fallback else {'manifest': {**manifest, 'format': format}}
    cache = ViewerManifestCache()
    for value in [1, 2]:
        with database.transaction() as session:
            if fallback:
                version = session.get(Version, version_id)
                version.manifest = {**version.manifest, 'legacyValue': value}
            else:
                generation = session.get(Generation, generation_id)
                generation.config = {'manifest': {**generation.config['manifest'], 'xktValue': value}}
        with database.transaction() as session:
            version = session.scalar(select(Version).options(defer(Version.manifest, raiseload=True))
                                     .where(Version.id == version_id))
            result = model_generation(session, version, viewer=True, viewer_cache=cache)[1]
            assert result['legacyValue' if fallback else 'xktValue'] == value
    assert not cache._entries


def test_viewer_cache_bounds_and_database_identity(database, tmp_path):
    cache = ViewerManifestCache()
    other = Database(f'sqlite:///{tmp_path / "other-cache.db"}', tmp_path / 'other')
    other.migrate()
    try:
        for db, label in [(database, 'first'), (other, 'second')]:
            with db.transaction() as session:
                if db is other:
                    session.add(Building(id='building', name='Synthetic', levels=[]))
                    session.flush()
                session.add(Document(id='same-document', building_id='building', title='Synthetic', kind='model'))
                session.flush()
                session.add(Version(id='same-version', document_id='same-document', sequence=1, revision='A',
                                    filename='a.ifc', sha256='synthetic', blob_path='synthetic', generation_id='same-generation'))
                session.flush()
                session.add(Generation(id='same-generation', version_id='same-version', status='ready',
                                       config={'manifest': {'format': 'mesh-json', 'label': label}}))
            with db.transaction() as session:
                version = session.get(Version, 'same-version')
                assert model_generation(session, version, viewer=True, viewer_cache=cache)[1]['label'] == label
        cache.put('oversize', {'text': 'x' * (256 * 1024)})
        assert cache.get('oversize') is None
        for index in range(80):
            cache.put(index, {'text': 'small'})
        assert len(cache._entries) == 64 and cache.get(0) is None
        for index in range(80):
            cache.put(index, {'text': 'x' * (200 * 1024)})
        assert len(cache._entries) <= 64 and cache._bytes <= 8 * 1024 * 1024
    finally:
        other.engine.dispose()


def test_late_generation_keeps_its_snapshot_without_replacing_current(database, monkeypatch):
    converter(monkeypatch)
    _, version_id, _ = upload(database)
    assert process_next(database)
    old_job_id = reindex(database, version_id)
    old_claim = claim(database)
    new_job_id = reindex(database, version_id)
    new_claim = claim(database)
    assert old_claim[0] == old_job_id and new_claim[0] == new_job_id
    process_version(database, *new_claim)
    latest_id, latest_manifest = current(database, version_id)
    process_version(database, *old_claim)
    assert current(database, version_id) == (latest_id, latest_manifest)
    with database.transaction() as session:
        old_generation_id = session.get(Job, old_job_id).result['indexGenerationId']
        assert old_generation_id != latest_id
        generation, manifest = model_generation(session, session.get(Version, version_id), old_generation_id)
        assert generation.status == 'ready'
        assert manifest['objects'][0]['name'] == old_generation_id
        assert (database.root / manifest['artifactPath']).is_file()


@pytest.mark.parametrize('outcome', ['failure', 'cancel', 'rollback'])
def test_unsuccessful_reindex_retains_previous_ready_evidence(database, monkeypatch, outcome):
    converter(monkeypatch)
    _, version_id, _ = upload(database)
    assert process_next(database)
    first_id, first_manifest = current(database, version_id)
    job_id = reindex(database, version_id)

    def fail_or_cancel(_):
        if outcome == 'failure':
            raise ValueError('Synthetic converter failure')
        if outcome == 'cancel':
            with database.transaction() as session:
                job = session.get(Job, job_id)
                job.status, job.claim_token, job.lease_until = 'cancelled', None, None

    converter(monkeypatch, fail_or_cancel)
    if outcome == 'rollback':
        def reject_publication(connection, cursor, statement, parameters, context, many):
            if statement.startswith('UPDATE workspace_generations') and 'ready' in parameters:
                raise RuntimeError('Synthetic publication rollback')
        event.listen(database.engine, 'before_cursor_execute', reject_publication)
    try:
        assert process_next(database)
    finally:
        if outcome == 'rollback' and event.contains(database.engine, 'before_cursor_execute', reject_publication):
            event.remove(database.engine, 'before_cursor_execute', reject_publication)
    assert current(database, version_id) == (first_id, first_manifest)
    with database.transaction() as session:
        version = session.get(Version, version_id)
        assert model_generation(session, version, first_id)[1]['artifactPath'] == first_manifest['artifactPath']
        assert session.get(Job, job_id).status == ('cancelled' if outcome == 'cancel' else 'failed')
        generations = session.scalars(select(Generation).where(Generation.version_id == version_id)).all()
        assert len(generations) == 2
        unpublished = next(row for row in generations if row.id != first_id)
        assert unpublished.status != 'ready'
        assert not unpublished.config.get('manifest')
        with pytest.raises(HTTPException) as error:
            model_generation(session, version, unpublished.id)
        assert error.value.status_code == 409


def test_only_known_current_legacy_manifest_is_frozen(database, monkeypatch):
    converter(monkeypatch)
    _, version_id, _ = upload(database)
    assert process_next(database)
    first_id, first_manifest = current(database, version_id)
    with database.transaction() as session:
        first = session.get(Generation, first_id)
        first.config = {key: value for key, value in first.config.items() if key != 'manifest'}
        session.add(Generation(id='unknown-past', version_id=version_id, status='ready', config={}))
    reindex(database, version_id)
    assert process_next(database)
    with database.transaction() as session:
        version = session.get(Version, version_id)
        assert model_generation(session, version, first_id)[1]['objects'] == first_manifest['objects']
        assert session.get(Generation, 'unknown-past').config == {}
        with pytest.raises(HTTPException) as error:
            model_generation(session, version, 'unknown-past')
        assert error.value.status_code == 409


def test_generation_cannot_be_reused_for_another_version(database, monkeypatch):
    converter(monkeypatch)
    document_id, first_version_id, _ = upload(database)
    assert process_next(database)
    first_generation_id, _ = current(database, first_version_id)
    _, other_version_id, _ = upload(database, document_id)
    assert process_next(database)
    with database.transaction() as session:
        version = session.get(Version, other_version_id)
        with pytest.raises(HTTPException) as error:
            model_generation(session, version, first_generation_id)
        assert error.value.status_code == 404
        with pytest.raises(HTTPException) as missing:
            model_generation(session, version, 'missing-generation')
        assert missing.value.status_code == 404


def test_drawing_preview_also_publishes_a_frozen_generation(database):
    from workspace.analysis.publication import publish_draft
    definition = {'versionId': 'source-A', 'page': 1, 'width': 300, 'height': 300,
                  'metresPerPoint': .1, 'heightMetres': 3, 'method': 'pdf-vector-trace',
                  'observations': [], 'segments': [{'start': [10, 10], 'end': [100, 10], 'widthMetres': .15}]}
    with database.transaction() as session:
        document_id, first_id = publish_draft(database, session, 'building', 'Synthetic preview', definition)
    first_generation_id, first_manifest = current(database, first_id)
    assert first_generation_id
    with database.transaction() as session:
        _, second_id = publish_draft(database, session, 'building', 'Synthetic preview',
                                     {**definition, 'heightMetres': 4}, document_id)
        generation, manifest = model_generation(session, session.get(Version, first_id))
        assert generation.id == first_generation_id
        assert generation.config['manifest'] == first_manifest
        assert manifest['sourceDefinition']['heightMetres'] == 3
        assert session.get(Version, second_id).generation_id != first_generation_id


def test_location_checks_the_explicit_generation_instead_of_current_geometry(database, monkeypatch):
    from workspace.core.schemas import Location
    converter(monkeypatch)
    _, version_id, _ = upload(database)
    assert process_next(database)
    first_generation_id, first_manifest = current(database, version_id)
    _, other_version_id, _ = upload(database)
    assert process_next(database)
    other_generation_id, _ = current(database, other_version_id)
    location = Location(kind='model', modelVersionId=version_id, indexGenerationId=first_generation_id,
                        objectId='same-guid', point=[.5, .5, .5]).model_dump()
    with database.transaction() as session:
        version = session.get(Version, version_id)
        changed = {**deepcopy(first_manifest), 'objects': []}
        second = Generation(version_id=version_id, status='ready', config={'manifest': changed})
        session.add(second)
        session.flush()
        version.generation_id, version.manifest = second.id, changed
        validate_location(session, 'building', location)
        with pytest.raises(HTTPException) as no_generation:
            validate_location(session, 'building', {**location, 'indexGenerationId': None})
        assert no_generation.value.status_code == 422
        with pytest.raises(HTTPException) as wrong_generation:
            validate_location(session, 'building', {**location, 'indexGenerationId': other_generation_id})
        assert wrong_generation.value.status_code == 404
        with pytest.raises(HTTPException) as wrong_version:
            validate_location(session, 'building', {**location, 'modelVersionId': other_version_id})
        assert wrong_version.value.status_code == 404
        with pytest.raises(HTTPException) as wrong_building:
            validate_location(session, 'foreign', location)
        assert wrong_building.value.status_code == 404
