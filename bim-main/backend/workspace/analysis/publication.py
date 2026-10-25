"""Workspace analysis publication."""
from __future__ import annotations

from copy import deepcopy

from workspace.analysis import drawing


def publish_draft(database, session, building_id, title, definition, document_id=None):
    """Every geometry edit creates a fresh immutable, hidden preview version."""
    import hashlib
    from workspace.core.blobstore import blobs
    from workspace.core.db import Document
    from workspace.core.db import Generation
    from workspace.core.db import Version
    from workspace.core.db import uid
    from workspace.core.entities import required
    document = required(session, Document, document_id) if document_id else Document(
        building_id=building_id, title=title, kind='model', discipline='Förslag', archived=1)
    if not document_id:
        session.add(document)
        session.flush()
    version_id, generation_id = uid(), uid()
    output = database.root / 'artifacts' / version_id / generation_id
    manifest = drawing.build_drawing_preview(definition, output)
    artifact = output / manifest['artifactPath']
    key = str(artifact.relative_to(database.root))
    with artifact.open('rb') as content:
        checksum = hashlib.file_digest(content, 'sha256').hexdigest()
    blobs(database).publish(key)
    manifest = {**manifest, 'artifactPath': key, 'artifactSha256': checksum,
                'artifactUrl': f'/api/v1/model-versions/{version_id}/artifact?generationId={generation_id}',
                'indexGenerationId': generation_id,
                'sourceDefinition': definition}
    sequence = document.current_sequence + 1
    version = Version(id=version_id, document_id=document.id, sequence=sequence,
                      revision=f'Förslag {sequence}', filename='schematic.mesh.json', sha256=checksum,
                      blob_path=key, status='ready', index_status='ready', manifest=manifest)
    session.add(version)
    session.flush()
    session.add(Generation(id=generation_id, version_id=version.id, status='ready',
                           config={'parser': definition['method'], 'manifest': deepcopy(manifest)}))
    session.flush()
    version.generation_id = generation_id
    document.current_version_id, document.current_sequence = version.id, sequence
    return document.id, version.id
