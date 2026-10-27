"""Workspace references."""
import math

from fastapi import HTTPException

from workspace.core import entities as entity_store
from workspace.core.db import Chunk
from workspace.core.db import Document
from workspace.core.db import Generation
from workspace.core.db import Version
from workspace.documents import geometry as drawing_geometry
from workspace.core.schemas import finite


def scoped_version(session, version_id, building_id, model=None):
    version = entity_store.required(session, Version, version_id)
    document = entity_store.required(session, Document, version.document_id)
    if document.building_id != building_id:
        raise HTTPException(404, 'Version not found in building')
    if model is not None and (document.kind == 'model') != model:
        raise HTTPException(422, 'Incorrect version kind')
    return version


def validate_location(session, building_id, location):
    if location is None:
        return
    finite(location)
    if location['kind'] == 'drawing':
        version = scoped_version(session, location['versionId'], building_id, model=False)
        drawing_geometry.page_for(session, version.id, location['page'])
        drawing_geometry.validate_points(session, version.id, location['page'], [location['point']])
    else:
        version = scoped_version(session, location['modelVersionId'], building_id, model=True)
        if version.status != 'ready' or not version.manifest:
            raise HTTPException(409, 'Model must be ready before storing a location')
        from workspace.models.generations import model_generation
        generation, manifest = model_generation(session, version, location.get('indexGenerationId'))
        location['indexGenerationId'] = generation.id
        required = set(location.get('visibleModelVersionIds', [])) | {version.id}
        generations = location.get('modelGenerations', {})
        if set(generations) - required:
            raise HTTPException(422, 'Generation map contains a model outside the saved view')
        if generations.get(version.id, generation.id) != generation.id:
            raise HTTPException(422, 'Anchor generation differs from the saved view')
        # Freeze every visible model, including legacy callers that omit the map.
        frozen = {version.id: generation.id}
        for visible in required - {version.id}:
            visible_version = scoped_version(session, visible, building_id, model=True)
            visible_generation, _ = model_generation(session, visible_version, generations.get(visible))
            frozen[visible] = visible_generation.id
        location['modelGenerations'] = frozen
        if location.get('objectId'):
            ids = {obj['id'] for obj in manifest.get('objects', [])}
            if location['objectId'] not in ids:
                raise HTTPException(422, 'Object is not in model version')
        camera = location.get('camera')
        if camera:
            distance = math.dist(camera['eye'], camera['look'])
            up_length = math.sqrt(sum(v * v for v in camera['up']))
            direction = [camera['look'][i] - camera['eye'][i] for i in range(3)]
            up = camera['up']
            cross = [direction[1]*up[2]-direction[2]*up[1], direction[2]*up[0]-direction[0]*up[2], direction[0]*up[1]-direction[1]*up[0]]
            if distance < 1e-9 or up_length < 1e-9 or math.sqrt(sum(v*v for v in cross)) < 1e-9:
                raise HTTPException(422, 'Camera requires distinct eye/look and a nonparallel, nonzero up vector')


def validate_sources(session, building_id, sources):
    for source in sources:
        if source.get('kind') == 'visual':
            from workspace.chat.visual_context import required as visual_context
            visual_context(session, source['visualContextId'], building_id)
            continue
        if source.get('kind') == 'entityRevision':
            from workspace.core.history import scoped_revision
            if source['buildingId'] != building_id:
                raise HTTPException(404, 'Source not found in building')
            revision = scoped_revision(session, building_id, source['entityId'], source['entityRevision'])
            if revision.kind != source['entityKind']:
                raise HTTPException(422, 'Source entity kind does not match revision')
            continue
        if source.get('kind') == 'model':
            from workspace.models.generations import model_generation
            version = scoped_version(session, source['versionId'], building_id, model=True)
            if version.document_id != source['documentId']:
                raise HTTPException(422, 'Source model and version do not match')
            if not source.get('indexGenerationId'):
                raise HTTPException(422, 'New model sources require an exact indexGenerationId')
            _, manifest = model_generation(session, version, source['indexGenerationId'])
            from workspace.models.index import semantic_index
            if source.get('objectId') and not any(obj['id'] == source['objectId'] for obj in semantic_index(manifest)['objects']):
                raise HTTPException(422, 'Source object is not in model generation')
            if source.get('objectId'):
                source['renderable'] = any(obj['id'] == source['objectId'] for obj in manifest.get('objects', []))
                if not source['renderable']:
                    source.pop('point', None)
            continue
        version = scoped_version(session, source['versionId'], building_id, model=False)
        if version.document_id != source['documentId']:
            raise HTTPException(422, 'Source document and version do not match')
        drawing_geometry.page_for(session, version.id, source['page'])
        if source.get('indexGenerationId'):
            generation = entity_store.required(session, Generation, source['indexGenerationId'])
            if generation.version_id != version.id or generation.status != 'ready':
                raise HTTPException(422, 'Source generation does not match a ready version index')
        if source.get('chunkId'):
            chunk = entity_store.required(session, Chunk, source['chunkId'])
            if chunk.version_id != version.id or chunk.page != source['page']:
                raise HTTPException(422, 'Source chunk does not match version/page')
            if source.get('indexGenerationId') and source['indexGenerationId'] != chunk.generation_id:
                raise HTTPException(422, 'Source generation does not match chunk')
