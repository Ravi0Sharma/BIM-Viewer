"""Structured model and lexical document search over frozen evidence."""
from copy import deepcopy
import re
from types import SimpleNamespace

from fastapi import HTTPException
from sqlalchemy import select

from .db import Building, Chunk, Document, Entity, EntityRevision, Generation, Page, Version, now
from .model_generations import model_generation
from .model_index import semantic_index
from .structured_search import execute, infer_query, semantic_model_results
from . import service as D
from .chat_evidence import contextual_note_scope, issue_request, issue_statuses, note_source


_QUESTION_WORDS = frozenset({
    'att', 'av', 'de', 'den', 'det', 'du', 'en', 'ett', 'för', 'har', 'hur',
    'jag', 'kan', 'med', 'och', 'om', 'på', 'ser', 'som', 'till', 'vad',
    'var', 'vilka', 'är', 'finns', 'många',
})
_PIPE_WORDS = frozenset({
    'rör', 'röret', 'rören', 'rörledning', 'rörledningen', 'rörledningar',
    'rörledningarna',
})
_BUILDING_WORDS = {
    'ifcdoor': {'dörr', 'dörren', 'dörrar', 'dörrarna'},
    'ifcwindow': {'fönster', 'fönstret', 'fönstren', 'fönsterna'},
    'ifcspace': {'rum', 'rummet', 'rummen'},
    'ifcwall': {'vägg', 'väggen', 'väggar', 'väggarna'},
}


def _query_terms(question):
    terms = set(re.findall(r'[\wÅÄÖåäö-]{2,}', question.lower())) - _QUESTION_WORDS
    # An explicitly capitalized property token differs from the pronoun "du".
    if 'DU' in re.findall(r'[\wÅÄÖåäö-]{2,}', question):
        terms.add('du')
    # Swedish pipe questions must also find IFC types in non-Swedish models.
    if terms.intersection(_PIPE_WORDS):
        terms.update({'rör', 'ifcpipesegment', 'ifcpipefitting'})
    for ifc_type, words in _BUILDING_WORDS.items():
        if terms.intersection(words):
            terms.add(ifc_type)
            if ifc_type == 'ifcwall':
                terms.add('ifcwallstandardcase')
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


def freeze_scope(session, building_id, version_ids, object_ref=None, include_notes=True, note_scope='linked', generation_map=None):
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
        manifest, generation_id = None, (generation_map or {}).get(version_id, version.generation_id)
        if document.kind == 'model':
            requested_generation = (generation_map or {}).get(version_id) or (object_ref.get('indexGenerationId') if object_ref else None)
            generation, manifest = model_generation(session, version, requested_generation)
            generation_id = generation.id
            if object_ref and not any(obj['id'] == object_ref['objectId'] for obj in semantic_index(manifest)['objects']):
                raise HTTPException(404, 'Object not found in model generation')
        elif generation_id:
            generation = D.required(session, Generation, generation_id)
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
                      'files': [{'versionId': item['version'].id, 'title': item['document'].title,
                                 'revision': item['version'].revision, 'kind': item['document'].kind}
                                for item in files],
                      'objectRef': deepcopy(object_ref), 'includeNotes': include_notes, 'noteScope': note_scope,
                      'entityRevisions': [{k: note[k] for k in ('entityId', 'entityRevision', 'entityKind')}
                                          for note in notes] if include_notes else [], 'frozenAt': now()},
            'files': files, 'notes': notes}


def _structured_result(frozen, query, limit):
    result = execute(frozen, query, limit)
    # Calculations cover their matches before this independent citation cap.
    coverage = result['coverage']
    coverage.update(resultLimit=limit, returnedCount=len(result['results']),
                    truncated=len(result['results']) < coverage.get('matchedCount', 0))
    return result


def rank_frozen(frozen, question, limit=6, structured_query=None):
    if structured_query is not None:
        return _structured_result(frozen, structured_query, limit)
    if issue_request(question):
        issues = [note for note in frozen['notes'] if note['entityKind'] == 'issue'] if frozen['scope']['includeNotes'] else []
        statuses = issue_statuses(question)
        if statuses is not None:
            issues = [note for note in issues if note['snapshot'].get('status') in statuses]
        issues.sort(key=lambda note: (note['snapshot'].get('title', '').casefold(), note['entityId']))
        sources = [dict(note_source(note, frozen['files']), buildingId=frozen['scope']['buildingId'], index=index + 1)
                   for index, note in enumerate(issues[:limit])]
        return {'scope': frozen['scope'], 'results': sources,
                'coverage': {'queryKind': 'issues', 'issueCount': len(issues), 'issueStatuses': statuses, 'files': [],
                             'resultLimit': limit, 'returnedCount': len(sources), 'truncated': len(issues) > limit,
                             'noteCount': len(frozen['notes']) if frozen['scope']['includeNotes'] else 0,
                             'noteContent': 'Användaruppgifter, inte oberoende verifierad analys.',
                             'attachmentContent': 'Innehåll i filbilagor är ännu inte indexerat.'}}
    inferred = infer_query(question)
    if inferred is not None:
        return _structured_result(frozen, inferred, limit)
    terms = _query_terms(question)
    results, coverage = [], []
    scope, object_ref = frozen['scope'], frozen['scope']['objectRef']
    linked_versions = set().union(*(_note_versions(note['snapshot']) for note in frozen['notes'])) if frozen['notes'] else set()
    for item in frozen['files']:
        version, document = item['version'], item['document']
        if document.kind == 'model':
            # One extra candidate distinguishes truncation from exactly limit matches.
            results.extend(semantic_model_results(item, terms, limit + 1,
                object_id=object_ref['objectId'] if object_ref else None))
            index = semantic_index(item['manifest'])
            coverage.append({'versionId': version.id, 'kind': 'model', 'status': index['coverage'],
                             'indexStatus': version.index_status,
                             'limitation': ('Endast konverterad modellmetadata; indexera IFC-originalet för full produktinventering.'
                                            if index['coverage'] == 'manifest-only' else 'IFC-produkter och stödda egenskaper/relationer; ingen geometrisk felanalys.')})
            continue
        coverage.append({'versionId': version.id, 'kind': document.kind,
                         'status': 'text-only' if item['generationId'] else 'index-unavailable',
                         'indexStatus': version.index_status,
                         'ocrPages': [page['page'] for page in item['pages'] if page.get('textSource') == 'ocr'],
                         'ocrGaps': [{'page': page['page'], **page['ocr']} for page in item['pages']
                                     if page.get('ocr', {}).get('status') in ('unavailable', 'failed', 'disabled', 'no-text')],
                         'pagesWithoutText': [page['page'] for page in item['pages'] if page.get('textStatus') == 'no-text']})
        if object_ref and version.id not in linked_versions:
            continue
        # A heading can match in one chunk while its finding continues in the
        # next. Keep context from that physical page under the same result limit.
        page_scores = {}
        page_metadata = {page['page']: page for page in item['pages']}
        for chunk in item['chunks']:
            page_scores[chunk['page']] = max(page_scores.get(chunk['page'], 0), D._lexical_score(chunk['content'], terms))
        for chunk in item['chunks']:
            score = D._lexical_score(chunk['content'], terms) or page_scores[chunk['page']] / 2
            if score:
                results.append((score, {'documentId': document.id, 'versionId': version.id,
                    'indexGenerationId': item['generationId'], 'chunkId': chunk['id'], 'page': chunk['page'],
                    'excerpt': chunk['content'], 'filename': version.filename, 'title': document.title,
                    'revision': version.revision,
                    'textSource': page_metadata.get(chunk['page'], {}).get('textSource', 'native')}))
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
            'coverage': {'files': coverage, 'resultLimit': limit, 'returnedCount': min(len(results), limit),
                         'truncated': len(results) > limit, 'noteCount': len(frozen['notes']) if scope['includeNotes'] else 0,
                         'noteContent': 'Användaruppgifter, inte oberoende verifierad analys.',
                         'attachmentContent': 'Innehåll i filbilagor är ännu inte indexerat.'}}


def search(session, building_id, version_ids, question, limit=6, object_ref=None, include_notes=True, note_scope='linked', structured_query=None, generation_map=None):
    if note_scope == 'auto':
        note_scope = contextual_note_scope(question, object_ref)
    frozen = freeze_scope(session, building_id, version_ids, object_ref, include_notes, note_scope, generation_map)
    return rank_frozen(frozen, question, limit, structured_query)
