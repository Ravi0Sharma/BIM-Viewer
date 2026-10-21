"""Synthetic model evidence; no IFC conversion, live jobs or external services."""
from copy import deepcopy
import hashlib
import json

from fastapi import HTTPException
import pytest
from sqlalchemy import event, select

from workspace.db import Building, Database, Document, Generation, Job, Version
from workspace.model_generations import model_generation
from workspace.service import add_version, queue_job, validate_location
from workspace.worker import claim, process_next, process_version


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

    monkeypatch.setattr('workspace.processing.run_bounded', convert)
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
    from workspace.intelligence import publish_draft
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
    from workspace.schemas import Location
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
