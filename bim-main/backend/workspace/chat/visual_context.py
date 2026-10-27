"""Immutable client captures. Identity is checked; pixels are client evidence."""
from datetime import datetime
import base64
import binascii
import hashlib
import json
import struct

from fastapi import HTTPException
from sqlalchemy import select
import pymupdf

from workspace.core import entities as entity_store
from workspace.core import references as source_refs
from workspace.core.blobstore import blobs
from workspace.core.db import Building
from workspace.core.db import Entity
from workspace.core.db import Generation
from workspace.core.db import Page
from workspace.core.db import Version
from workspace.documents import geometry as drawing_geometry
from workspace.models.generations import model_generation
from workspace.models.index import semantic_index
from workspace.retrieval import scope as scope_store

MAX_BYTES = 6 * 1024 * 1024
MAX_METADATA_BYTES = 32 * 1024 * 1024
MAX_PIXELS = 16_000_000


def required(session, identity, building_id=None):
    row = entity_store.entity(session, identity, 'visualContext')
    if building_id is not None and row.building_id != building_id:
        raise HTTPException(404, 'Visual context not found in building')
    return row


def public(row):
    return {'id': row.id, 'buildingId': row.building_id,
            **{key: value for key, value in row.data.items() if key != 'blobPath'}}


def provider_metadata(context):
    """Keep exact visibility in storage without filling the prompt with hidden IDs."""
    filters = dict(context.get('filters', {}))
    hidden = filters.get('hiddenObjectIds')
    if isinstance(hidden, list):
        filters.pop('hiddenObjectIds')
        filters['hiddenObjectCount'] = len(hidden)
        filters['hiddenObjectIdsOmitted'] = True
    return {**context, 'filters': filters}


def create(session, database, building_id, body):
    entity_store.required(session, Building, building_id)
    data = body.model_dump(exclude={'imageDataUrl'}, exclude_none=True)
    try:
        timestamp = datetime.fromisoformat(body.capturedAt.replace('Z', '+00:00'))
        if timestamp.tzinfo is None:
            raise ValueError()
    except ValueError:
        raise HTTPException(422, 'capturedAt requires an ISO timestamp with timezone')
    if len(json.dumps(data).encode()) > MAX_METADATA_BYTES:
        raise HTTPException(422, 'Bildens metadata överskrider 32 MiB')
    prefix = 'data:image/png;base64,'
    if not body.imageDataUrl.startswith(prefix):
        raise HTTPException(422, 'Capture requires a PNG data URL')
    try:
        raw = base64.b64decode(body.imageDataUrl[len(prefix):], validate=True)
    except (ValueError, binascii.Error):
        raise HTTPException(422, 'Invalid capture base64')
    if len(raw) > MAX_BYTES:
        raise HTTPException(413, 'Capture exceeds 6 MiB')
    if len(raw) < 24 or raw[:8] != b'\x89PNG\r\n\x1a\n' or raw[12:16] != b'IHDR':
        raise HTTPException(422, 'Invalid PNG capture')
    width, height = struct.unpack('>II', raw[16:24])
    if not width or not height or width > 8192 or height > 8192 or width * height > MAX_PIXELS:
        raise HTTPException(422, 'Capture exceeds image dimension or pixel limit')
    try:
        pixmap = pymupdf.Pixmap(raw)
        if (pixmap.width, pixmap.height) != (width, height):
            raise ValueError()
    except Exception:
        raise HTTPException(422, 'PNG capture could not be decoded')
    for model in body.models:
        version = source_refs.scoped_version(session, model.versionId, building_id, model=True)
        model_generation(session, version, model.indexGenerationId, viewer=True)
    if body.camera:
        source_refs.validate_location(session, building_id, {'kind': 'model', 'modelVersionId': body.models[0].versionId,
            'indexGenerationId': body.models[0].indexGenerationId,
            'point': [0, 0, 0], 'camera': body.camera.model_dump(include={'eye', 'look', 'up'})})
    if body.selectedObject:
        reference = body.selectedObject
        match = next((model for model in body.models if model.versionId == reference.versionId), None)
        if match is None or reference.indexGenerationId != match.indexGenerationId:
            raise HTTPException(422, 'Selected object must match a rendered model generation')
        version = source_refs.scoped_version(session, reference.versionId, building_id, model=True)
        _, manifest = model_generation(session, version, reference.indexGenerationId)
        if not any(item['id'] == reference.objectId for item in semantic_index(manifest)['objects']):
            raise HTTPException(422, 'Selected object is absent from capture generation')
    if body.drawing:
        drawing = body.drawing
        version = source_refs.scoped_version(session, drawing.versionId, building_id, model=False)
        drawing_geometry.page_for(session, version.id, drawing.page)
        if drawing.indexGenerationId:
            generation = entity_store.required(session, Generation, drawing.indexGenerationId)
            if generation.version_id != version.id or generation.status != 'ready':
                raise HTTPException(422, 'Drawing generation does not match ready version')
        metadata = session.scalar(select(Page).where(Page.version_id == version.id, Page.number == drawing.page))
        if metadata is None:
            raise HTTPException(422, 'Drawing page metadata is unavailable')
        x, y, w, h = drawing.crop
        if min(x, y) < 0 or min(w, h) <= 0 or x+w > metadata.metadata_json['width']+.01 or y+h > metadata.metadata_json['height']+.01:
            raise HTTPException(422, 'Drawing crop is outside the physical page')
    checksum = hashlib.sha256(raw).hexdigest()
    data['image'] = {'sha256': checksum, 'mimeType': 'image/png', 'width': width, 'height': height, 'byteSize': len(raw)}
    data['provenance'] = 'client-capture'
    digest = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    key = 'visual:' + body.captureId
    existing = session.scalar(select(Entity).where(Entity.kind == 'visualContext', Entity.building_id == building_id,
                                                  Entity.request_key == key))
    if existing:
        if existing.request_hash != digest:
            raise HTTPException(409, 'captureId was reused with different content')
        return public(existing)
    row = Entity(kind='visualContext', building_id=building_id, request_key=key, request_hash=digest, data={})
    session.add(row)
    session.flush()
    store = blobs(database)
    blob_path = f'captures/{row.id}/{checksum}.png'
    path = store._path(blob_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    store.publish(blob_path)
    data['blobPath'] = blob_path
    data['image']['url'] = f'/api/v1/visual-context/{row.id}/image'
    row.data = data
    return public(row)


def bind_scope(session, building_id, context, version_ids, object_ref):
    """Bind every pictured model to its own immutable generation, including retry."""
    selected = scope_store.chat_scope(session, building_id, version_ids)
    pictured = {item['versionId']: item['indexGenerationId'] for item in context.get('models', [])}
    if context.get('drawing'):
        drawing = context['drawing']
        pictured[drawing['versionId']] = drawing.get('indexGenerationId')
    if version_ids is None:
        pictured_documents = {session.get(Version, version_id).document_id for version_id in pictured}
        selected = [version_id for version_id in selected if session.get(Version, version_id).document_id not in pictured_documents]
        selected += list(pictured)
    if not set(pictured).issubset(selected):
        raise HTTPException(422, 'Capture contains files outside the chat scope')
    if object_ref:
        if any(version_id != object_ref['versionId'] for version_id in pictured if version_id in {item['versionId'] for item in context.get('models', [])}):
            raise HTTPException(422, 'Object scope excludes rendered models; remove the object filter')
        capture_generation = pictured.get(object_ref['versionId'])
        if capture_generation and object_ref.get('indexGenerationId') not in (None, capture_generation):
            raise HTTPException(422, 'Object generation conflicts with capture')
        object_ref = {**object_ref, **({'indexGenerationId': capture_generation} if capture_generation else {})}
    return selected, pictured, object_ref


def source(context, index):
    label = 'Fryst modellvy' if context['kind'] == 'model' else f"Ritning · sida {context['drawing']['page']}"
    return {'kind': 'visual', 'visualContextId': context['id'], 'index': index, 'title': label,
            'revision': 'capture', 'excerpt': 'Klientbild av synligt utsnitt. Visuella observationer bevisar inte geometrisk kollision eller fullständig täckning.'}


def provider_image(session, database, context_id, building_id):
    row = required(session, context_id, building_id)
    path = blobs(database).path(row.data['blobPath'], row.data['image']['sha256'])
    return 'data:image/png;base64,' + base64.b64encode(path.read_bytes()).decode('ascii')
