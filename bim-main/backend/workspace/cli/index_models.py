"""Index original IFC semantics without rebuilding or replacing mesh artifacts.

python -m workspace.cli.index_models --building BUILDING_ID
python -m workspace.cli.index_models --version VERSION_ID --apply

The default is a read-only inventory of current model versions. --apply publishes
one new immutable generation per eligible version; existing generations remain.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path

from sqlalchemy import select, update

from workspace.core.blobstore import blobs
from workspace.core.db import Database
from workspace.core.db import Document
from workspace.core.db import Generation
from workspace.core.db import Job
from workspace.core.db import SchemaVersion
from workspace.core.db import Version
from workspace.core.db import uid
from workspace.models.generations import freeze_current_model_generation
from workspace.models.generations import model_generation
from workspace.models.graph import current_graph


def _state(session, version):
    if version.status != 'ready' or not version.generation_id:
        return 'not-ready'
    active = session.get(Job, version.active_job_id) if version.active_job_id else None
    if version.index_status in ('queued', 'running') or active and active.status in ('queued', 'running'):
        return 'busy'
    _, manifest = model_generation(session, version)
    if not version.filename.lower().endswith('.ifc') or manifest.get('demo') or manifest.get('provisional'):
        return 'not-ifc'
    index = manifest.get('semanticIndex')
    if (isinstance(index, dict) and index.get('schemaVersion') == 1
            and index.get('coverage') == 'ifc-products' and isinstance(index.get('objects'), list)
            and index.get('materialVersion') == 1 and current_graph(index.get('graph'))):
        return 'already-indexed'
    return 'eligible'


def _extract(source_path):
    import ifcopenshell
    from workspace.models.index import build_ifc_index
    return build_ifc_index(ifcopenshell.open(str(source_path)))


def index_version(database, version_id):
    """Extract outside the transaction, then publish only against the same head."""
    with database.transaction() as session:
        version = session.get(Version, version_id)
        document = session.get(Document, version.document_id) if version else None
        if not document or document.kind != 'model':
            raise ValueError('Model version not found')
        status = _state(session, version)
        if status != 'eligible':
            return {'versionId': version_id, 'status': status}
        _, manifest = model_generation(session, version)
        baseline = (version.generation_id, version.active_job_id, version.index_status)
        source_key, checksum = version.blob_path, version.sha256
    store = blobs(database)
    source = store.path(source_key, checksum)
    if not manifest.get('artifactPath') or not manifest.get('artifactSha256'):
        raise ValueError('Model generation has no checksummed mesh artifact')
    store.path(manifest['artifactPath'], manifest['artifactSha256'])
    index = _extract(source)
    if (not isinstance(index, dict) or index.get('schemaVersion') != 1
            or index.get('coverage') != 'ifc-products' or not isinstance(index.get('objects'), list)
            or index.get('materialVersion') != 1 or not current_graph(index.get('graph'))):
        raise ValueError('IFC extractor returned an invalid semantic index')
    generation_id = uid()
    manifest = {**manifest, 'semanticIndex': index, 'indexGenerationId': generation_id,
                'artifactUrl': f'/api/v1/model-versions/{version_id}/artifact?generationId={generation_id}'}
    with database.transaction() as session:
        # Acquire the same version row lock as worker publication, on both SQLite
        # and PostgreSQL. A newly queued or published conversion wins this race.
        session.execute(update(Version).where(Version.id == version_id)
                        .values(generation_id=Version.generation_id))
        version = session.get(Version, version_id)
        if (not version or version.status != 'ready'
                or (version.generation_id, version.active_job_id, version.index_status) != baseline
                or _state(session, version) != 'eligible'):
            return {'versionId': version_id, 'status': 'changed-during-indexing'}
        freeze_current_model_generation(session, version)
        session.add(Generation(id=generation_id, version_id=version_id, status='ready',
            config={'parser': 'ifc-semantics-v1', 'retrieval': 'structured-ifc-v1',
                    'graph': 'ifc-relations-v1',
                    'sourceGenerationId': baseline[0], 'manifest': deepcopy(manifest)}))
        session.flush()
        version.generation_id, version.manifest, version.index_status = generation_id, manifest, 'ready'
    return {'versionId': version_id, 'status': 'indexed', 'indexGenerationId': generation_id,
            'sourceGenerationId': baseline[0], 'objectCount': len(index['objects'])}


def index_models(database, *, version_ids=None, building_id=None, apply=False):
    """Validate selection first; default to current, active model revisions only."""
    requested = list(dict.fromkeys(version_ids)) if version_ids is not None else None
    with database.transaction() as session:
        if set(session.scalars(select(SchemaVersion.version))) != {2}:
            raise ValueError('Semantic indexing requires workspace schema 2; upgrade explicitly first')
        query = select(Version, Document).join(Document, Version.document_id == Document.id)
        query = query.where(Document.kind == 'model', Document.archived == 0)
        if building_id is not None:
            query = query.where(Document.building_id == building_id)
        query = query.where(Version.id.in_(requested)) if requested is not None else query.where(
            Document.current_version_id == Version.id)
        rows = session.execute(query.order_by(Document.id, Version.sequence)).all()
        if requested is not None and {version.id for version, _ in rows} != set(requested):
            raise ValueError('Selected model version is missing, archived or outside the building')
        inventory = [{'versionId': version.id, 'documentId': document.id,
                      'buildingId': document.building_id, 'title': document.title,
                      'status': _state(session, version)} for version, document in rows]
    if apply:
        for item in inventory:
            if item['status'] == 'eligible':
                item.update(index_version(database, item['versionId']))
    return {'applied': apply, 'versions': inventory}


def main():
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parents[3] / '.env')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--building', help='Limit to one building')
    parser.add_argument('--version', action='append', help='Exact version; repeat for multiple versions')
    parser.add_argument('--apply', action='store_true', help='Publish new semantic generations')
    args = parser.parse_args()
    database = Database()
    try:
        result = index_models(database, version_ids=args.version, building_id=args.building, apply=args.apply)
        print(json.dumps(result, ensure_ascii=False))
    finally:
        database.engine.dispose()


if __name__ == '__main__':
    main()
