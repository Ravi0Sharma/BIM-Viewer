"""Semantic backfill preserves immutable geometry and rejects stale publication."""
from copy import deepcopy

import pytest
from sqlalchemy import select, update

from workspace.core.db import Document
from workspace.core.db import Generation
from workspace.core.db import SchemaVersion
from workspace.core.db import Version
from workspace.cli.index_models import index_models
from workspace.models.generations import model_generation
from workspace.models.graph import RELATION_KINDS
from workspace.jobs.runner import process_next
from test_model_generations import database, converter, current, reindex, upload


def semantic_extractor(monkeypatch, before_return=None):
    calls = []

    def extract(path):
        calls.append(path)
        assert path.read_bytes() == b'Synthetic IFC original, never parsed'
        if before_return:
            before_return()
        return {'schemaVersion': 1, 'coverage': 'ifc-products',
                'objects': [{'id': 'same-guid', 'type': 'IfcWall'},
                            {'id': 'no-mesh', 'type': 'IfcDoor'}], 'warnings': [],
                'graph': {'schemaVersion': 1, 'nodes': [], 'edges': [],
                          'coverage': {kind: {'status': 'complete'} for kind in RELATION_KINDS}}}

    monkeypatch.setattr('workspace.cli.index_models._extract', extract)
    return calls


def test_dry_run_is_read_only_and_apply_preserves_original_generation_and_mesh(database, monkeypatch):
    converter(monkeypatch)
    document_id, version_id, _ = upload(database)
    assert process_next(database)
    first_id, first_manifest = current(database, version_id)
    mesh = database.root / first_manifest['artifactPath']
    mesh_before = mesh.read_bytes()
    calls = semantic_extractor(monkeypatch)
    planned = index_models(database, building_id='building')
    assert planned['applied'] is False
    assert planned['versions'][0]['status'] == 'eligible'
    assert calls == [] and current(database, version_id) == (first_id, first_manifest)
    with database.transaction() as session:
        first_config = deepcopy(session.get(Generation, first_id).config)
    applied = index_models(database, version_ids=[version_id], apply=True)
    assert applied['versions'][0]['status'] == 'indexed'
    second_id, second_manifest = current(database, version_id)
    assert second_id != first_id and len(calls) == 1
    assert second_manifest['artifactPath'] == first_manifest['artifactPath']
    assert second_manifest['artifactSha256'] == first_manifest['artifactSha256']
    assert second_manifest['objects'] == first_manifest['objects']
    assert len(second_manifest['semanticIndex']['objects']) == 2
    assert mesh.read_bytes() == mesh_before
    with database.transaction() as session:
        assert session.get(Generation, first_id).config == first_config
        assert model_generation(session, session.get(Version, version_id), first_id)[1]['objects'] == first_manifest['objects']
        assert session.get(Document, document_id).current_version_id == version_id
        assert len(session.scalars(select(Generation).where(Generation.version_id == version_id)).all()) == 2
    repeated = index_models(database, version_ids=[version_id], apply=True)
    assert repeated['versions'][0]['status'] == 'already-indexed' and len(calls) == 1


def test_scope_is_current_by_default_and_explicit_selection_is_validated_before_work(database, monkeypatch):
    converter(monkeypatch)
    document_id, old_version, _ = upload(database)
    assert process_next(database)
    _, new_version, _ = upload(database, document_id)
    assert process_next(database)
    calls = semantic_extractor(monkeypatch)
    assert [item['versionId'] for item in index_models(database)['versions']] == [new_version]
    with pytest.raises(ValueError, match='outside the building'):
        index_models(database, version_ids=[old_version, 'missing'], apply=True)
    with pytest.raises(ValueError, match='outside the building'):
        index_models(database, version_ids=[new_version], building_id='foreign', apply=True)
    assert calls == []
    result = index_models(database, version_ids=[old_version], apply=True)
    assert result['versions'][0]['status'] == 'indexed'
    with database.transaction() as session:
        assert session.get(Document, document_id).current_version_id == new_version


def test_queued_conversion_blocks_backfill_and_new_job_during_extraction_wins(database, monkeypatch):
    converter(monkeypatch)
    _, version_id, _ = upload(database)
    assert process_next(database)
    before = current(database, version_id)
    calls = semantic_extractor(monkeypatch, lambda: reindex(database, version_id))
    result = index_models(database, version_ids=[version_id], apply=True)
    assert result['versions'][0]['status'] == 'changed-during-indexing'
    assert current(database, version_id) == before
    assert len(calls) == 1
    busy = index_models(database, version_ids=[version_id], apply=True)
    assert busy['versions'][0]['status'] == 'busy' and len(calls) == 1
    with database.transaction() as session:
        assert len(session.scalars(select(Generation).where(Generation.version_id == version_id)).all()) == 1


def test_new_generation_during_extraction_is_not_replaced(database, monkeypatch):
    converter(monkeypatch)
    _, version_id, _ = upload(database)
    assert process_next(database)
    later = []

    def publish_newer():
        reindex(database, version_id)
        assert process_next(database)
        later.append(current(database, version_id))

    semantic_extractor(monkeypatch, publish_newer)
    result = index_models(database, version_ids=[version_id], apply=True)
    assert result['versions'][0]['status'] == 'changed-during-indexing'
    assert current(database, version_id) == later[0]


def test_bad_source_or_extractor_keeps_previous_generation(database, monkeypatch):
    converter(monkeypatch)
    _, version_id, _ = upload(database)
    assert process_next(database)
    before = current(database, version_id)
    calls = semantic_extractor(monkeypatch)
    source = database.root / 'blobs/original.ifc'
    source.write_bytes(b'corrupt source')
    with pytest.raises(ValueError, match='checksum'):
        index_models(database, version_ids=[version_id], apply=True)
    assert calls == [] and current(database, version_id) == before
    source.write_bytes(b'Synthetic IFC original, never parsed')
    monkeypatch.setattr('workspace.cli.index_models._extract', lambda _: {})
    with pytest.raises(ValueError, match='invalid semantic index'):
        index_models(database, version_ids=[version_id], apply=True)
    assert current(database, version_id) == before


def test_legacy_manifest_is_frozen_before_publishing_new_head(database, monkeypatch):
    converter(monkeypatch)
    _, version_id, _ = upload(database)
    assert process_next(database)
    first_id, first_manifest = current(database, version_id)
    with database.transaction() as session:
        session.get(Generation, first_id).config = {'parser': 'legacy-model'}
    semantic_extractor(monkeypatch)
    assert index_models(database, version_ids=[version_id], apply=True)['versions'][0]['status'] == 'indexed'
    with database.transaction() as session:
        assert session.get(Generation, first_id).config['manifest'] == first_manifest


def test_corrupt_mesh_prevents_new_ready_generation(database, monkeypatch):
    converter(monkeypatch)
    _, version_id, _ = upload(database)
    assert process_next(database)
    before = current(database, version_id)
    calls = semantic_extractor(monkeypatch)
    (database.root / before[1]['artifactPath']).write_bytes(b'corrupt mesh')
    with pytest.raises(ValueError, match='checksum'):
        index_models(database, version_ids=[version_id], apply=True)
    assert calls == [] and current(database, version_id) == before


def test_requires_schema_two_without_implicit_migration(database):
    with database.transaction() as session:
        session.execute(update(SchemaVersion).values(version=1))
    with pytest.raises(ValueError, match='upgrade explicitly'):
        index_models(database, apply=True)
    with database.transaction() as session:
        assert set(session.scalars(select(SchemaVersion.version))) == {1}


def test_semantic_index_without_graph_is_upgraded_without_changing_old_generation(database, monkeypatch):
    converter(monkeypatch)
    _, version_id, _ = upload(database)
    assert process_next(database)
    original_id, manifest = current(database, version_id)
    manifest['semanticIndex'] = {'schemaVersion': 1, 'coverage': 'ifc-products', 'objects': []}
    with database.transaction() as session:
        session.get(Version, version_id).manifest = deepcopy(manifest)
        generation = session.get(Generation, original_id)
        generation.config = {**generation.config, 'manifest': deepcopy(manifest)}
    calls = semantic_extractor(monkeypatch)
    assert index_models(database, version_ids=[version_id])['versions'][0]['status'] == 'eligible'
    assert not calls
    assert index_models(database, version_ids=[version_id], apply=True)['versions'][0]['status'] == 'indexed'
    with database.transaction() as session:
        assert session.get(Generation, original_id).config['manifest'] == manifest
    assert current(database, version_id)[0] != original_id
    assert index_models(database, version_ids=[version_id], apply=True)['versions'][0]['status'] == 'already-indexed'
    assert len(calls) == 1
