"""Resolve immutable model evidence independently of the current version pointer."""
from copy import deepcopy

from fastapi import HTTPException

from .db import Document, Generation


def freeze_current_model_generation(session, version):
    """Bind a legacy manifest only to its known current generation, never older ones."""
    if not version.generation_id or not version.manifest:
        return
    generation = session.get(Generation, version.generation_id)
    if (generation and generation.version_id == version.id and generation.status == 'ready'
            and not generation.config.get('manifest')):
        generation.config = {**generation.config, 'manifest': deepcopy(version.manifest)}


def model_generation(session, version, generation_id=None):
    """Return (generation, manifest); callers validate the version's building scope."""
    document = session.get(Document, version.document_id)
    if not document or document.kind != 'model':
        raise HTTPException(404, 'Model version not found')
    selected_id = generation_id if generation_id is not None else version.generation_id
    generation = session.get(Generation, selected_id) if selected_id else None
    if not generation or generation.version_id != version.id:
        raise HTTPException(404, 'Model generation not found in version')
    if generation.status != 'ready':
        raise HTTPException(409, 'Model generation is not ready')
    manifest = generation.config.get('manifest')
    if not manifest and generation.id == version.generation_id:
        # Existing installations can prove only this current association.
        manifest = version.manifest
    if not manifest:
        raise HTTPException(409, 'Model generation has no preserved manifest')
    result = deepcopy(manifest)
    result['indexGenerationId'] = generation.id
    result['artifactUrl'] = f'/api/v1/model-versions/{version.id}/artifact?generationId={generation.id}'
    return generation, result
