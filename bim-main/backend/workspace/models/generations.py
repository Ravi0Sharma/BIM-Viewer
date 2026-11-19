"""Resolve immutable model evidence independently of the current version pointer."""
from collections import OrderedDict
from copy import deepcopy
from threading import RLock
import json

from fastapi import HTTPException
from sqlalchemy import case, func, select, text
from sqlalchemy.orm import defer

from workspace.core.db import Document
from workspace.core.db import Generation
from workspace.core.db import Version


class ViewerManifestCache:
    """Small app-owned cache for immutable ready mesh generations only."""
    def __init__(self):
        self._entries = OrderedDict()
        self._bytes = 0
        self._lock = RLock()

    def get(self, key):
        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                return None
            self._entries.move_to_end(key)
            return deepcopy(entry[0])

    def put(self, key, manifest):
        size = len(json.dumps(manifest, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
        if size > 256 * 1024:
            return
        with self._lock:
            previous = self._entries.pop(key, None)
            if previous:
                self._bytes -= previous[1]
            self._entries[key] = (deepcopy(manifest), size)
            self._bytes += size
            while len(self._entries) > 64 or self._bytes > 8 * 1024 * 1024:
                _, (_, removed_size) = self._entries.popitem(last=False)
                self._bytes -= removed_size


def _viewer_manifest(session, model, identity, *, nested=False):
    """Project before driver JSON decoding; keep unknown manifest metadata."""
    column = model.config if nested else model.manifest
    if session.get_bind().dialect.name == 'postgresql':
        # Do not cast the whole document to JSONB: a large semantic array can
        # exceed PostgreSQL's 256 MiB JSONB container limit before filtering.
        # Table/column names come only from the two mapped models above.
        payload = "config -> 'manifest'" if nested else 'manifest'
        statement = text(f"""
            WITH viewer_manifest_source AS MATERIALIZED (
                SELECT {payload} AS manifest FROM {model.__tablename__} WHERE id = :identity
            ), viewer_manifest_format AS MATERIALIZED (
                SELECT manifest ->> 'format' AS format FROM viewer_manifest_source
            )
            SELECT json_object_agg(entry.key, entry.value) FILTER (
                       WHERE entry.key <> 'semanticIndex'
                         AND (entry.key <> 'objects' OR
                              format.format IS DISTINCT FROM 'mesh-json')),
                   coalesce(bool_or(entry.key = 'semanticIndex'), false)
              FROM viewer_manifest_source AS source, viewer_manifest_format AS format,
                   LATERAL json_each(CASE WHEN json_typeof(source.manifest) = 'object'
                                         THEN source.manifest ELSE '{{}}'::json END) AS entry
        """).bindparams(identity=identity)
    else:
        prefix = '$.manifest' if nested else '$'
        semantic_path = prefix + '.semanticIndex'
        objects_path = case((func.json_extract(column, prefix + '.format') == 'mesh-json', prefix + '.objects'),
                            else_=semantic_path)
        compact = func.json_remove(column, semantic_path, objects_path)
        if nested:
            compact = func.json_extract(compact, prefix)
        statement = select(compact, func.json_type(column, semantic_path).is_not(None)).where(model.id == identity)
    compact, had_semantic_index = session.execute(statement).one()
    if isinstance(compact, str):
        compact = json.loads(compact)
    # A manifest containing only an omitted index was still a preserved manifest.
    present = bool(compact) or bool(had_semantic_index)
    compact = compact or {}
    if compact and compact.get('format') == 'mesh-json':
        compact['objects'] = []
    return present, compact


def freeze_current_model_generation(session, version):
    """Bind a legacy manifest only to its known current generation, never older ones."""
    if not version.generation_id or not version.manifest:
        return
    generation = session.get(Generation, version.generation_id)
    if (generation and generation.version_id == version.id and generation.status == 'ready'
            and not generation.config.get('manifest')):
        generation.config = {**generation.config, 'manifest': deepcopy(version.manifest)}


def model_generation(session, version, generation_id=None, *, viewer=False, viewer_cache=None, read_only=False):
    """Return (generation, manifest); callers validate the version's building scope."""
    document = session.get(Document, version.document_id)
    if not document or document.kind != 'model':
        raise HTTPException(404, 'Model version not found')
    selected_id = generation_id if generation_id is not None else version.generation_id
    generation = session.get(Generation, selected_id, options=[defer(Generation.config)] if viewer else []) if selected_id else None
    if not generation or generation.version_id != version.id:
        raise HTTPException(404, 'Model generation not found in version')
    if generation.status != 'ready':
        raise HTTPException(409, 'Model generation is not ready')
    cache_key = (session.get_bind(), version.id, generation.id)
    if viewer and viewer_cache is not None:
        cached = viewer_cache.get(cache_key)
        if cached is not None:
            return generation, cached
    preserved = False
    if viewer:
        present, manifest = _viewer_manifest(session, Generation, generation.id, nested=True)
        preserved = present
        if not present and generation.id == version.generation_id:
            present, manifest = _viewer_manifest(session, Version, version.id)
    else:
        manifest = generation.config.get('manifest')
        if not manifest and generation.id == version.generation_id:
            # Existing installations can prove only this current association.
            manifest = version.manifest
        present = bool(manifest)
    if not present:
        raise HTTPException(409, 'Model generation has no preserved manifest')
    # Rendering reads mesh object metadata from the geometry stream. Avoid
    # copying/sending the server's semantic index and a second object inventory.
    # XKT still needs the manifest inventory to map its rendered object IDs.
    omitted = {'semanticIndex'} if viewer else set()
    if viewer and manifest.get('format') == 'mesh-json':
        omitted.add('objects')
    result = {key: value for key, value in manifest.items() if key not in omitted}
    # Retrieval only reads nested data from the pinned, immutable generation.
    if not read_only:
        result = deepcopy(result)
    if 'objects' in omitted:
        result['objects'] = []
    result['indexGenerationId'] = generation.id
    result['artifactUrl'] = f'/api/v1/model-versions/{version.id}/artifact?generationId={generation.id}'
    if viewer and preserved and viewer_cache is not None and result.get('format') == 'mesh-json':
        viewer_cache.put(cache_key, result)
    return generation, result
