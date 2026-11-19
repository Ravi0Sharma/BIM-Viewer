"""Workspace retrieval scope."""
from copy import deepcopy
from types import SimpleNamespace

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import defer

from workspace.core import entities as entity_store
from workspace.core.db import Building
from workspace.core.db import Chunk
from workspace.core.db import Document
from workspace.core.db import Entity
from workspace.core.db import Generation
from workspace.core.db import Page
from workspace.core.db import Version
from workspace.core.db import now
from workspace.core.db import EntityRevision
from workspace.models.generations import model_generation
from workspace.models.index import semantic_index
from workspace.retrieval.notes import note_source
from workspace.retrieval.structured import level_names


def _selected_versions(session, building_id, version_ids):
    """Validate metadata together, without decoding the duplicate current manifest."""
    query = (select(Version, Document).join(Document, Document.id == Version.document_id)
             .options(defer(Version.manifest)).where(Document.building_id == building_id, Document.archived == 0))
    if version_ids is None:
        return session.execute(query.join(Generation, Generation.id == Version.generation_id).where(
            Document.current_version_id == Version.id, Version.status == 'ready',
            Generation.version_id == Version.id, Generation.status == 'ready').order_by(Document.id)).all()
    ids = list(dict.fromkeys(version_ids))
    selected = {v.id: (v, doc) for v, doc in session.execute(query.where(Version.id.in_(ids)))}
    if len(selected) != len(ids):
        raise HTTPException(404, 'Version not found in active building content')
    return [selected[key] for key in ids]


def chat_scope(session, building_id, version_ids):
    return [version.id for version, _ in _selected_versions(session, building_id, version_ids)]


def note_versions(snapshot):
    location = snapshot.get('location') or {}
    versions = {value for value in (snapshot.get('versionId'), location.get('versionId'),
                                    location.get('modelVersionId')) if value}
    for source in snapshot.get('sources', []) + snapshot.get('attachments', []):
        if source.get('versionId'):
            versions.add(source['versionId'])
    return versions


def _about_object(snapshot, reference):
    location = snapshot.get('location') or {}
    if (location.get('kind') == 'model' and location.get('modelVersionId') == reference['versionId']
            and location.get('objectId') == reference['objectId']):
        return True
    return any(source.get('kind') == 'model' and source.get('versionId') == reference['versionId']
               and source.get('objectId') == reference['objectId'] for source in snapshot.get('sources', []))


def freeze_scope(session, building_id, version_ids, object_ref=None, include_notes=True, note_scope='linked', generation_map=None, *, focus_ref=None):
    """Read current heads once; subsequent ranking uses only these immutable copies."""
    entity_store.required(session, Building, building_id)
    explicit_empty = version_ids == []
    versions = _selected_versions(session, building_id, version_ids)
    selected = [version.id for version, _ in versions]
    if focus_ref and object_ref:
        raise HTTPException(422, 'Choose object focus or strict object scope')
    if focus_ref:
        if focus_ref['versionId'] not in selected:
            raise HTTPException(422, 'Focused object must belong to the explicit version scope')
        pinned = focus_ref.get('indexGenerationId')
        if pinned and (generation_map or {}).get(focus_ref['versionId'], pinned) != pinned:
            raise HTTPException(422, 'Object focus conflicts with frozen generation')
    if object_ref and object_ref['versionId'] not in selected:
        raise HTTPException(422, 'Selected object must belong to the explicit version scope')
    reference = focus_ref or object_ref
    files = []
    generations = []
    for version, document in versions:
        version_id = version.id
        if reference and reference['versionId'] == version_id and document.kind != 'model':
            raise HTTPException(422, 'Incorrect version kind')
        if object_ref and document.kind == 'model' and version_id != object_ref['versionId']:
            continue
        manifest, generation_id = None, (generation_map or {}).get(version_id, version.generation_id)
        if document.kind == 'model':
            requested_generation = (generation_map or {}).get(version_id) or (object_ref.get('indexGenerationId') if object_ref else None)
            if focus_ref and version_id == focus_ref['versionId']:
                requested_generation = focus_ref.get('indexGenerationId') or requested_generation
            generation, manifest = model_generation(session, version, requested_generation, read_only=True)
            generation_id = generation.id
            if object_ref and not any(obj['id'] == object_ref['objectId'] for obj in semantic_index(manifest)['objects']):
                raise HTTPException(404, 'Object not found in model generation')
            if focus_ref and version_id == focus_ref['versionId']:
                matches = [obj for obj in semantic_index(manifest)['objects'] if obj['id'] == focus_ref['objectId']]
                if not matches:
                    raise HTTPException(404, 'Focused object not found in model generation')
                if len(matches) != 1:
                    raise HTTPException(422, 'Focused object identity is ambiguous')
                focus_ref = {**focus_ref, 'indexGenerationId': generation_id}
        elif generation_id:
            generation = entity_store.required(session, Generation, generation_id)
            if generation.version_id != version_id or generation.status != 'ready':
                raise HTTPException(422, 'Search generation does not match ready version')
        chunks = [] if document.kind == 'model' or not generation_id else [
            {'id': chunk.id, 'page': chunk.page, 'content': chunk.content}
            for chunk in session.scalars(select(Chunk).where(Chunk.generation_id == generation_id,
                                                            Chunk.version_id == version_id))]
        pages = [] if document.kind == 'model' else [deepcopy(page.metadata_json) for page in
            session.scalars(select(Page).where(Page.version_id == version_id).order_by(Page.number))]
        if document.kind != 'model' and generation_id:
            generation = session.get(Generation, generation_id)
            if generation and 'pages' in generation.config:
                pages = deepcopy(generation.config['pages'])
        frozen_version = SimpleNamespace(id=version.id, filename=version.filename, revision=version.revision,
                                         generation_id=generation_id, manifest=manifest,
                                         status=version.status, index_status=version.index_status)
        frozen_document = SimpleNamespace(id=document.id, title=document.title, kind=document.kind)
        files.append({'version': frozen_version, 'document': frozen_document, 'manifest': manifest,
                      'generationId': generation_id, 'chunks': chunks, 'pages': pages})
        generations.append({'versionId': version_id, 'indexGenerationId': generation_id})
    # Join the current head and its preserved revision in one statement. Do not
    # reread mutable Entity.data while ranking, and never resurrect a deleted head.
    notes, indexed = [], {}
    if not explicit_empty and (include_notes or object_ref):
        query = select(EntityRevision).join(Entity, (Entity.id == EntityRevision.entity_id)
            & (Entity.entity_revision == EntityRevision.entity_revision)).where(
                Entity.building_id == building_id, EntityRevision.building_id == building_id,
                Entity.kind.in_(['issue', 'annotation']), EntityRevision.operation != 'deleted')
        for revision in session.scalars(query):
            snapshot = deepcopy(revision.snapshot)
            if object_ref:
                if not _about_object(snapshot, object_ref):
                    continue
            elif note_scope != 'project' and not note_versions(snapshot).intersection(selected):
                continue
            note = {'entityId': revision.entity_id, 'entityRevision': revision.entity_revision,
                    'entityKind': revision.kind, 'snapshot': snapshot}
            location = snapshot.get('location') or {}
            place_id = location.get('modelVersionId') or location.get('versionId') or snapshot.get('versionId')
            place_version = session.get(Version, place_id, options=[defer(Version.manifest)]) if place_id else None
            place_document = session.get(Document, place_version.document_id) if place_version else None
            place_files = [{'version': place_version, 'document': place_document}] if place_document and place_document.building_id == building_id else []
            note['locationLabel'] = note_source(note, place_files)['locationLabel']
            # Join the anchored object's indexed facts from the frozen model revision,
            # so records can be found and discussed by object type and storey.
            anchors = [(location.get('modelVersionId'), location.get('objectId'))] + [
                (source.get('versionId'), source.get('objectId')) for source in snapshot.get('sources', [])
                if source.get('kind') == 'model']
            anchor_version, anchor_object = next((pair for pair in anchors if all(pair)), (None, None))
            model = next((item for item in files if item['manifest'] is not None
                          and item['version'].id == anchor_version), None)
            if model:
                if anchor_version not in indexed:
                    rows = indexed[anchor_version] = {}
                    for obj in semantic_index(model['manifest'])['objects']:
                        rows[obj['id']] = None if obj['id'] in rows else obj  # ambiguous identity gets no label
                linked = indexed[anchor_version].get(anchor_object)
                if linked:
                    note['object'] = {'name': linked.get('name') or linked['id'], 'type': linked.get('type'),
                                      'level': level_names(model).get(linked.get('levelId'))}
            notes.append(note)
    return {'scope': {'buildingId': building_id, 'versionIds': selected, 'generations': generations,
                      'files': [{'versionId': item['version'].id, 'title': item['document'].title,
                                 'revision': item['version'].revision, 'kind': item['document'].kind}
                                for item in files],
                      'objectRef': deepcopy(object_ref), 'includeNotes': include_notes, 'noteScope': note_scope,
                      **({'focusRef': deepcopy(focus_ref)} if focus_ref else {}),
                      'entityRevisions': [{k: note[k] for k in ('entityId', 'entityRevision', 'entityKind')}
                                          for note in notes] if include_notes else [], 'frozenAt': now()},
            'files': files, 'notes': notes}
