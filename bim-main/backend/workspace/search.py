"""Lexical project search with immutable evidence frozen before ranking."""
from copy import deepcopy
import re
from types import SimpleNamespace

from fastapi import HTTPException
from sqlalchemy import select

from .db import Building, Chunk, Document, Entity, EntityRevision, Page, Version, now
from .model_generations import model_generation
from . import service as D
from .chat_evidence import issue_request, note_source


_QUESTION_WORDS = frozenset({
    'att', 'av', 'de', 'den', 'det', 'du', 'en', 'ett', 'för', 'har', 'hur',
    'jag', 'kan', 'med', 'och', 'om', 'på', 'ser', 'som', 'till', 'vad',
    'var', 'vilka', 'är',
})
_PIPE_WORDS = frozenset({
    'rör', 'röret', 'rören', 'rörledning', 'rörledningen', 'rörledningar',
    'rörledningarna',
})


def _query_terms(question):
    terms = set(re.findall(r'[\wÅÄÖåäö-]{2,}', question.lower())) - _QUESTION_WORDS
    # An explicitly capitalized property token differs from the pronoun "du".
    if 'DU' in re.findall(r'[\wÅÄÖåäö-]{2,}', question):
        terms.add('du')
    # Swedish pipe questions must also find IFC types in non-Swedish models.
    if terms.intersection(_PIPE_WORDS):
        terms.update({'ifcpipesegment', 'ifcpipefitting'})
    return terms


def _note_versions(snapshot):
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


def freeze_scope(session, building_id, version_ids, object_ref=None, include_notes=True, note_scope='linked'):
    """Read current heads once; subsequent ranking uses only these immutable copies."""
    D.required(session, Building, building_id)
    explicit_empty = version_ids == []
    selected = D.chat_scope(session, building_id, version_ids)
    if object_ref and object_ref['versionId'] not in selected:
        raise HTTPException(422, 'Selected object must belong to the explicit version scope')
    if object_ref:
        D.scoped_version(session, object_ref['versionId'], building_id, model=True)
    files = []
    generations = []
    for version_id in selected:
        version = D.required(session, Version, version_id)
        document = D.required(session, Document, version.document_id)
        if object_ref and document.kind == 'model' and version_id != object_ref['versionId']:
            continue
        manifest, generation_id = None, version.generation_id
        if document.kind == 'model':
            requested_generation = object_ref.get('indexGenerationId') if object_ref else None
            generation, manifest = model_generation(session, version, requested_generation)
            generation_id = generation.id
            if object_ref and not any(obj['id'] == object_ref['objectId'] for obj in manifest.get('objects', [])):
                raise HTTPException(404, 'Object not found in model generation')
        chunks = [] if document.kind == 'model' or not generation_id else [
            {'id': chunk.id, 'page': chunk.page, 'content': chunk.content}
            for chunk in session.scalars(select(Chunk).where(Chunk.generation_id == generation_id,
                                                            Chunk.version_id == version_id))]
        pages = [] if document.kind == 'model' else [deepcopy(page.metadata_json) for page in
            session.scalars(select(Page).where(Page.version_id == version_id).order_by(Page.number))]
        frozen_version = SimpleNamespace(id=version.id, filename=version.filename, revision=version.revision,
                                         generation_id=generation_id, manifest=manifest,
                                         status=version.status, index_status=version.index_status)
        frozen_document = SimpleNamespace(id=document.id, title=document.title, kind=document.kind)
        files.append({'version': frozen_version, 'document': frozen_document, 'manifest': manifest,
                      'generationId': generation_id, 'chunks': chunks, 'pages': pages})
        generations.append({'versionId': version_id, 'indexGenerationId': generation_id})
    # Join the current head and its preserved revision in one statement. Do not
    # reread mutable Entity.data while ranking, and never resurrect a deleted head.
    notes = []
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
            elif note_scope != 'project' and not _note_versions(snapshot).intersection(selected):
                continue
            note = {'entityId': revision.entity_id, 'entityRevision': revision.entity_revision,
                    'entityKind': revision.kind, 'snapshot': snapshot}
            location = snapshot.get('location') or {}
            place_version = session.get(Version, location.get('modelVersionId') or location.get('versionId')) if location else None
            place_document = session.get(Document, place_version.document_id) if place_version else None
            place_files = [{'version': place_version, 'document': place_document}] if place_document and place_document.building_id == building_id else []
            note['locationLabel'] = note_source(note, place_files)['locationLabel']
            notes.append(note)
    return {'scope': {'buildingId': building_id, 'versionIds': selected, 'generations': generations,
                      'objectRef': deepcopy(object_ref), 'includeNotes': include_notes, 'noteScope': note_scope,
                      'entityRevisions': [{k: note[k] for k in ('entityId', 'entityRevision', 'entityKind')}
                                          for note in notes] if include_notes else [], 'frozenAt': now()},
            'files': files, 'notes': notes}


def rank_frozen(frozen, question, limit=6):
    if issue_request(question):
        issues = [note for note in frozen['notes'] if note['entityKind'] == 'issue'] if frozen['scope']['includeNotes'] else []
        issues.sort(key=lambda note: (note['snapshot'].get('title', '').casefold(), note['entityId']))
        sources = [dict(note_source(note, frozen['files']), buildingId=frozen['scope']['buildingId'], index=index + 1)
                   for index, note in enumerate(issues[:limit])]
        return {'scope': frozen['scope'], 'results': sources,
                'coverage': {'queryKind': 'issues', 'issueCount': len(issues), 'files': [],
                             'noteCount': len(frozen['notes']) if frozen['scope']['includeNotes'] else 0,
                             'noteContent': 'Användaruppgifter, inte oberoende verifierad analys.',
                             'attachmentContent': 'Innehåll i filbilagor är ännu inte indexerat.'}}
    terms = _query_terms(question)
    results, coverage = [], []
    scope, object_ref = frozen['scope'], frozen['scope']['objectRef']
    linked_versions = set().union(*(_note_versions(note['snapshot']) for note in frozen['notes'])) if frozen['notes'] else set()
    for item in frozen['files']:
        version, document = item['version'], item['document']
        if document.kind == 'model':
            results.extend(D._model_results(document, version, terms, limit, manifest=item['manifest'],
                object_id=object_ref['objectId'] if object_ref else None, generation_id=item['generationId']))
            coverage.append({'versionId': version.id, 'kind': 'model', 'status': 'manifest-only',
                             'indexStatus': version.index_status,
                             'limitation': 'Endast konverterad modellmetadata; full IFC-semantik ingår inte.'})
            continue
        coverage.append({'versionId': version.id, 'kind': document.kind,
                         'status': 'text-only' if item['generationId'] else 'index-unavailable',
                         'indexStatus': version.index_status,
                         'pagesWithoutText': [page['page'] for page in item['pages'] if page.get('textStatus') == 'no-text']})
        if object_ref and version.id not in linked_versions:
            continue
        for chunk in item['chunks']:
            score = D._lexical_score(chunk['content'], terms)
            if score:
                results.append((score, {'documentId': document.id, 'versionId': version.id,
                    'indexGenerationId': item['generationId'], 'chunkId': chunk['id'], 'page': chunk['page'],
                    'excerpt': chunk['content'][:1200], 'filename': version.filename, 'title': document.title,
                    'revision': version.revision}))
    if scope['includeNotes']:
        for note in frozen['notes']:
            snapshot = note['snapshot']
            title = snapshot.get('title') or 'PDF-kommentar'
            text = '\n'.join(filter(None, [title, snapshot.get('description'), snapshot.get('text'),
                'Status: ' + {'open': 'Öppet', 'in_progress': 'Pågår', 'resolved': 'Åtgärdat'}.get(snapshot.get('status'), '')]))
            score = D._lexical_score(text, terms) + (1 if object_ref else 0)
            if score:
                results.append((score, {'kind': 'entityRevision', 'buildingId': scope['buildingId'],
                    **{key: note[key] for key in ('entityId', 'entityRevision', 'entityKind')},
                    'title': title, 'revision': str(note['entityRevision']), 'excerpt': text[:1800],
                    'provenance': 'user-record', 'sourceVersionId': (snapshot.get('location') or {}).get('modelVersionId') or (snapshot.get('location') or {}).get('versionId') or snapshot.get('versionId'),
                    'sourceObjectId': (snapshot.get('location') or {}).get('objectId')}))
    results.sort(key=lambda pair: (-pair[0], pair[1].get('versionId', ''), pair[1].get('entityId', ''),
                                  pair[1].get('page', 0), pair[1].get('chunkId', pair[1].get('objectId', ''))))
    return {'scope': scope, 'results': [{**source, 'index': index + 1} for index, (_, source) in enumerate(results[:limit])],
            'coverage': {'files': coverage, 'noteCount': len(frozen['notes']) if scope['includeNotes'] else 0,
                         'noteContent': 'Användaruppgifter, inte oberoende verifierad analys.',
                         'attachmentContent': 'Innehåll i filbilagor är ännu inte indexerat.'}}


def search(session, building_id, version_ids, question, limit=6, object_ref=None, include_notes=True, note_scope='linked'):
    frozen = freeze_scope(session, building_id, version_ids, object_ref, include_notes, note_scope)
    return rank_frozen(frozen, question, limit)
