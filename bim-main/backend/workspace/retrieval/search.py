"""Workspace retrieval search."""
import re

from workspace.models.index import semantic_index
from workspace.retrieval import lexical, scope as scope_store
from workspace.retrieval.notes import contextual_note_scope, issue_overview, issue_request, issue_statuses, local_object_request, note_source, object_line
from workspace.retrieval.structured import VOCABULARY, execute, infer_query, semantic_model_results


def retrieve(session, building_id, version_ids, question, limit=6, **options):
    return search(session, building_id, version_ids, question, limit=limit, **options)['results']


_QUESTION_WORDS = frozenset({
    'att', 'av', 'de', 'den', 'det', 'du', 'en', 'ett', 'för', 'har', 'hur',
    'jag', 'kan', 'med', 'och', 'om', 'på', 'ser', 'som', 'till', 'vad',
    'var', 'vilka', 'är', 'finns', 'många',
    'how', 'many', 'what', 'which', 'the', 'are', 'there', 'and', 'with', 'of',
})
# Any form of a building noun also finds its other forms and the IFC classes,
# so Swedish questions reach non-Swedish models and inflected note text.
_EXPANSIONS = {word: frozenset(words.split()) | {kind.casefold() for kind in kinds}
               for kinds, words in VOCABULARY if kinds for word in words.split()}


def _query_terms(question):
    terms = set(re.findall(r'[\wÅÄÖåäö-]{2,}', question.lower())) - _QUESTION_WORDS
    # An explicitly capitalized property token differs from the pronoun "du".
    if 'DU' in re.findall(r'[\wÅÄÖåäö-]{2,}', question):
        terms.add('du')
    terms.update(*(_EXPANSIONS[word] for word in terms.intersection(_EXPANSIONS)))
    return terms


def _structured_result(frozen, query, limit):
    result = execute(frozen, query, limit)
    # Calculations cover their matches before this independent citation cap.
    coverage = result['coverage']
    coverage.update(resultLimit=limit, returnedCount=len(result['results']),
                    truncated=len(result['results']) < coverage.get('matchedCount', 0))
    return result


def rank_frozen(frozen, question, limit=6, structured_query=None, *, calculation_fallback=False):
    if structured_query is not None:
        return _structured_result(frozen, structured_query, limit)
    if issue_request(question):
        issues = [note for note in frozen['notes'] if note['entityKind'] == 'issue'] if frozen['scope']['includeNotes'] else []
        issue_focus = frozen['scope'].get('focusRef') if local_object_request(question) else None
        if issue_focus:
            issues = [note for note in issues if scope_store._about_object(note['snapshot'], issue_focus)]
        statuses = issue_statuses(question)
        if statuses is not None:
            issues = [note for note in issues if note['snapshot'].get('status') in statuses]
        issues.sort(key=lambda note: (note['snapshot'].get('title', '').casefold(), note['entityId']))
        sources = [dict(note_source(note, frozen['files']), buildingId=frozen['scope']['buildingId'], index=index + 1)
                   for index, note in enumerate(issues[:limit])]
        return {'scope': frozen['scope'], 'results': sources,
                'coverage': {'queryKind': 'issues', 'issueCount': len(issues), 'issueStatuses': statuses, 'files': [],
                             **({'issueFocusRef': issue_focus} if issue_focus else {}),
                             'resultLimit': limit, 'returnedCount': len(sources), 'truncated': len(issues) > limit,
                             'noteCount': len(frozen['notes']) if frozen['scope']['includeNotes'] else 0,
                             'noteContent': 'Användaruppgifter, inte oberoende verifierad analys.',
                             'attachmentContent': 'Innehåll i filbilagor är ännu inte indexerat.'}}
    inferred = infer_query(question, frozen['scope'].get('objectRef') or frozen['scope'].get('focusRef'))
    failed_calculation = None
    if inferred is not None:
        result = _structured_result(frozen, inferred, limit)
        if not calculation_fallback or inferred.get('material') or result['calculation']['value'] is not None:
            return result
        failed_calculation = result['calculation']
    return rank_passages(frozen, question, limit, failed_calculation=failed_calculation)


def rank_passages(frozen, question, limit=6, *, failed_calculation=None):
    """Retrieve evidence without interpreting the question as a calculation again."""
    terms = _query_terms(question)
    results, coverage = [], []
    scope, object_ref = frozen['scope'], frozen['scope']['objectRef']
    linked_versions = set().union(*(scope_store.note_versions(note['snapshot']) for note in frozen['notes'])) if frozen['notes'] else set()
    for item in frozen['files']:
        version, document = item['version'], item['document']
        if document.kind == 'model':
            # One extra candidate distinguishes truncation from exactly limit matches.
            results.extend(semantic_model_results(item, terms, limit + 1,
                object_id=object_ref['objectId'] if object_ref else None))
            index = semantic_index(item['manifest'])
            coverage.append({'versionId': version.id, 'kind': 'model', 'status': index['coverage'],
                             'indexStatus': version.index_status,
                             'limitation': ('Sökningen omfattar bara de objekt som finns i modellvyn.'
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
            page_scores[chunk['page']] = max(page_scores.get(chunk['page'], 0), lexical.lexical_score(chunk['content'], terms))
        for chunk in item['chunks']:
            score = lexical.lexical_score(chunk['content'], terms) or page_scores[chunk['page']] / 2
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
                'Status: ' + {'open': 'Öppet', 'in_progress': 'Pågår', 'resolved': 'Åtgärdat'}.get(snapshot.get('status'), ''),
                object_line(note)]))
            score = lexical.lexical_score(text, terms) + (1 if object_ref else 0)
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
                         **({'queryKind': 'rag', 'calculationFallback': failed_calculation}
                            if failed_calculation is not None else {}),
                         'truncated': len(results) > limit, 'noteCount': len(frozen['notes']) if scope['includeNotes'] else 0,
                         'noteContent': 'Användaruppgifter, inte oberoende verifierad analys.',
                         'attachmentContent': 'Innehåll i filbilagor är ännu inte indexerat.'}}


def search(session, building_id, version_ids, question, limit=6, object_ref=None, include_notes=True, note_scope='linked', structured_query=None, generation_map=None, *, calculation_fallback=False, focus_ref=None, frozen_out=None):
    if structured_query and structured_query.get('graph'):
        from fastapi import HTTPException
        seed = structured_query['graph']['startRef']
        if (generation_map or {}).get(seed['versionId'], seed['indexGenerationId']) != seed['indexGenerationId']:
            raise HTTPException(422, 'Graph start conflicts with frozen generation')
        if object_ref and any(object_ref.get(key) is not None and object_ref[key] != seed.get(key)
                              for key in ('versionId', 'indexGenerationId', 'objectId')):
            raise HTTPException(422, 'Graph start conflicts with selected object')
        generation_map = {**(generation_map or {}), seed['versionId']: seed['indexGenerationId']}
    if note_scope == 'auto':
        note_scope = contextual_note_scope(question, object_ref)
    frozen = scope_store.freeze_scope(session, building_id, version_ids, object_ref, include_notes, note_scope, generation_map,
                                      **({'focus_ref': focus_ref} if focus_ref else {}))
    if frozen_out is not None:
        frozen_out.append(frozen)
    from workspace.retrieval.explore import explore, infer_exploration
    plan = structured_query.get('graph', {}) if structured_query is not None else infer_exploration(question)
    if plan.get('mode') == 'impact':
        from workspace.documents.plan_pages import confirmed_pages
        frozen['scope']['planPages'] = confirmed_pages(session, building_id, frozen['files'])
    if plan.get('mode'):
        return explore(frozen, plan, limit)
    result = rank_frozen(frozen, question, limit, structured_query, calculation_fallback=calculation_fallback)
    if result['coverage'].get('queryKind') == 'issues' and issue_overview(question) == 'causes':
        from workspace.retrieval.issue_details import add_issue_details
        from workspace.retrieval.answers import issue_answer
        result['coverage']['explainIssues'] = True
        add_issue_details(session, frozen, result)
        result['toolAnswer'] = issue_answer(result)
    return result
