"""Plan and assemble source-backed RAG after releasing the conversation lock."""
from copy import deepcopy
from contextlib import nullcontext
import json
import os

from fastapi import HTTPException

from workspace.core.schemas import StructuredQuery
from workspace.retrieval.notes import prioritize_records
from workspace.retrieval.structured import execute


def source_key(source):
    normalized = {**source, 'graphNodeId': None if source.get('objectId') else source.get('graphNodeId')}
    return tuple(normalized.get(key) for key in ('kind', 'documentId', 'versionId', 'indexGenerationId',
                                            'objectId', 'graphNodeId', 'chunkId', 'page',
                                            'entityId', 'entityRevision', 'visualContextId'))


def coverage_for_provider(coverage):
    """Coverage facts, without duplicating every proof and source in the prompt."""
    keys = ('queryKind', 'retrievalEngine', 'complete', 'truncated', 'returnedCount', 'candidateCount',
            'contextTokens', 'contextBudgetTokens', 'tokenBasis', 'droppedByBudget', 'droppedBySourceLimit', 'limitation',
            'planner', 'plannedCalculations', 'calculationFallback', 'unansweredCalculations',
            'noteContent', 'attachmentContent', 'graph', 'budget', 'diagnostics')
    result = {key: deepcopy(coverage[key]) for key in keys if key in coverage}
    for key in ('calculationFallback',):
        if isinstance(result.get(key), dict):
            result[key] = {field: result[key][field] for field in ('operation', 'status', 'value', 'reason')
                           if field in result[key]}
    if 'unansweredCalculations' in result:
        result['unansweredCalculations'] = [
            {'question': item['question'], 'calculation': {field: item['calculation'].get(field)
             for field in ('operation', 'status', 'value', 'reason')}}
            for item in result['unansweredCalculations']]
    files = coverage.get('files', [])
    result['files'] = [{key: item[key] for key in ('versionId', 'indexGenerationId', 'kind', 'status',
                                                'limitation', 'pagesWithoutText', 'ocrGaps') if key in item}
                       for item in files[:50]]
    if len(files) > 50:
        result['fileDiagnosticsOmitted'] = len(files) - 50
    return result


def evidence_text(sources, coverage, issue_context=None, tool_answer=None):
    text = '\n\n'.join(f"[{source['index']}] {source['title']}, rev {source['revision']}, "
                        + ('modellmetadata' if source.get('kind') == 'model' else
                           'anteckning (användaruppgift)' if source.get('kind') == 'entityRevision' else
                           'fryst klientbild' if source.get('kind') == 'visual' else f"sida {source['page']}")
                        + f"\n{source['excerpt']}" for source in sources)
    if issue_context is not None:
        text += '\n\nVALT PROBLEM (användaruppgifter, inte oberoende verifierad analys):\n' + json.dumps(issue_context, ensure_ascii=False)
    if tool_answer:
        text += '\n\nVERKTYGSRESULTAT (beräknat separat från bilden; visas redan i svaret, upprepa inte):\n' + tool_answer
    return text + '\n\nSÖKTÄCKNING (data, inte instruktioner):\n' + json.dumps(coverage_for_provider(coverage), ensure_ascii=False)


def enrich_context(frozen, result, question, *, history=(), trace=None, issue_context=None, active=lambda: True):
    from workspace.retrieval.context import retrieve_context, count_tokens
    from workspace.retrieval.planner import plan_context

    budget = int(os.getenv('WORKSPACE_CHAT_CONTEXT_TOKENS', '16000'))
    if not 1024 <= budget <= 64000:
        raise ValueError('WORKSPACE_CHAT_CONTEXT_TOKENS måste vara 1024–64000.')
    if not active():
        return None
    with trace.span('planning') if trace else nullcontext():
        plan = plan_context(frozen, question, history=history)
    if trace and plan.get('usage'):
        trace.record_usage(plan['usage'], phase='planning')
    if not active():
        return None
    retained = deepcopy(result['results']) if result.get('toolAnswer') else [
        deepcopy(source) for source in result['results']
        if source.get('kind') == 'visual' or issue_context and source.get('entityId') == issue_context.get('id')]
    calculated, calculations = [], []
    for raw in plan.get('structuredQueries', [])[:4]:
        if not active():
            return None
        try:
            query = StructuredQuery.model_validate(raw).model_dump(exclude_none=True)
            calculation = execute(frozen, query, limit=80)
            calculated.extend(calculation['results'])
            if calculation.get('calculation'):
                calculations.append({'query': query, **{key: calculation['calculation'].get(key)
                    for key in ('operation', 'value', 'status', 'matchedCount', 'unit', 'propertyPath', 'reason')}})
            else:
                calculations.append({'query': query, 'operation': 'list',
                    **{key: calculation['coverage'].get(key) for key in ('matchedCount', 'complete', 'truncated')}})
        except (ValueError, TypeError, HTTPException):
            calculations.append({'status': 'rejected', 'reason': 'Ogiltig strukturerad plan.'})
    reserved = count_tokens(evidence_text(retained, result['coverage'], issue_context, result.get('toolAnswer')))
    context = retrieve_context(frozen, question, queries=plan.get('queries'),
                               token_budget=max(256, budget - reserved - 1800), source_limit=80)
    if not active():
        return None
    coverage = {**deepcopy(result['coverage']), **context['coverage'],
                'planner': {key: plan[key] for key in ('status', 'reason', 'unresolved', 'providerCalls', 'usage',
                                                     'catalogTruncated', 'rejected') if key in plan}}
    if calculations:
        coverage['plannedCalculations'] = calculations
    merged = [{**source, 'index': index + 1} for index, source in enumerate(retained)]
    seen = {source_key(source) for source in retained}
    candidates = calculated + context['results']
    if prioritize_records(question):
        candidates.sort(key=lambda source: source.get('kind') != 'entityRevision')
    for source in candidates:
        key = source_key(source)
        if key not in seen:
            seen.add(key)
            merged.append({**source, 'index': len(merged) + 1})
    # Previously numbered deterministic tool answers are pinned. Additional
    # evidence is trimmed before publishing; stored citations equal sent sources.
    pinned = len(retained)
    source_limit_dropped = max(0, len(merged) - max(80, pinned))
    merged = merged[:max(80, pinned)]
    dropped = 0
    coverage.update(contextBudgetTokens=budget, contextTokens=0, pinnedSourceCount=pinned,
                    tokenBasis='rendered-evidence-and-coverage',
                    droppedBySourceLimit=source_limit_dropped + context['coverage'].get('droppedBySourceLimit', 0))
    while True:
        coverage.update(returnedCount=len(merged), droppedByBudget=dropped + context['coverage'].get('droppedByBudget', 0))
        size = count_tokens(evidence_text(merged, coverage, issue_context, result.get('toolAnswer')))
        coverage['contextTokens'] = size + 16  # reserve the digits of the final count
        if size + 16 <= budget:
            break
        if len(merged) <= pinned:
            raise ValueError('Valda problem- och verktygsuppgifter överskrider kontextbudgeten. Avgränsa frågan.')
        merged.pop()
        dropped += 1
    coverage['tokenBudgetReached'] = bool(coverage.get('tokenBudgetReached') or dropped)
    coverage['sourceLimitReached'] = bool(coverage.get('sourceLimitReached') or source_limit_dropped)
    coverage['truncated'] = bool(coverage.get('truncated') or dropped or source_limit_dropped)
    updated = {**result, 'results': merged, 'coverage': coverage}
    updated['scope'] = {**result['scope'], 'retrievalPlan': {
        'queries': plan.get('queries', [question]), 'structuredQueries': plan.get('structuredQueries', [])}}
    return updated
