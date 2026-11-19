"""Small deterministic BIM tool router. No generated SQL, Python or free-form tools."""
from copy import deepcopy
from dataclasses import dataclass
from typing import Literal
import hashlib
import re

from sqlalchemy import select

from workspace.core.db import Job
from workspace.jobs import queue as job_queue
from workspace.retrieval.answers import calculation_answer, plain
from workspace.retrieval.notes import contextual_note_scope, issue_request
from workspace.retrieval.scope import freeze_scope
from workspace.retrieval.search import rank_frozen, rank_passages, search
from workspace.retrieval.structured import execute, infer_query
from workspace.core.schemas import AnalysisParameters


@dataclass(frozen=True)
class ToolCall:
    kind: Literal['ifc-query', 'model-levels', 'model-analysis']
    question: str
    query: dict | None = None


@dataclass(frozen=True)
class ToolPlan:
    calls: tuple[ToolCall, ...]
    remainder: str


def plan_tools(question, object_ref=None):
    """Only split explicit clauses. Qualifiers remain attached to their count."""
    parts = re.split(r'[?;]+\s*|\s+och\s+(?=(?:hur många|räkna|antal|vad|ser|kolliderar|kontrollera|starta)\b)',
                     question.strip(), flags=re.I)
    parts = [part.strip(' .!') for part in parts if part.strip(' .!')]
    if len(parts) > 4:
        return ToolPlan((), question)
    calls, remainder = [], []
    for part in parts:
        normalized = part.casefold()
        if re.fullmatch(r'(?:hur många |antal )våningar(?: finns(?: det)?)?(?: i valda modeller| i valt underlag)?', normalized):
            calls.append(ToolCall('model-levels', part))
        elif re.fullmatch(r'(?:starta |kör |gör )?(?:en )?(?:geometrikontroll|kollisionskontroll)(?: av (?:alla )?(?:valda modeller|valt underlag))?', normalized):
            calls.append(ToolCall('model-analysis', part))
        else:
            # Preserve retrieval's issue routing before generic count detection.
            query = None if issue_request(part) else infer_query(part, object_ref)
            # Unsupported counts need their own result too; they must not
            # swallow a separate text/visual question in the remainder.
            if query:
                calls.append(ToolCall('ifc-query', part, query))
            else:
                remainder.append(part)
    # Preserve normal calculation behavior and its established coverage contract.
    if len(calls) == 1 and calls[0].kind == 'ifc-query' and not remainder:
        return ToolPlan((), question)
    return ToolPlan(tuple(calls), ' och '.join(remainder))


def _levels(frozen):
    sources, counts = [], []
    for item in frozen['files']:
        if item['document'].kind != 'model':
            continue
        manifest = item.get('manifest') or {}
        levels = manifest.get('levels')
        count = len({row['id'] for row in levels}) if item.get('generationId') and isinstance(levels, list) else None
        counts.append({'versionId': item['version'].id, 'indexGenerationId': item['generationId'], 'count': count})
        text = (f"Registrerade IFC-våningsplan: {count}." if count is not None else 'Uppgift om IFC-våningsplan saknas.')
        sources.append({'kind': 'model', 'documentId': item['document'].id, 'versionId': item['version'].id,
                        'indexGenerationId': item['generationId'], 'filename': item['version'].filename,
                        'title': item['document'].title, 'revision': item['version'].revision, 'excerpt': text})
    return counts, sources


def _geometry_job(session, building_id, frozen, request_key, trace_id, trace_context=None):
    """Caller holds its conversation write lock, as stream_message does."""
    models = [item for item in frozen['files'] if item['document'].kind == 'model']
    if frozen['scope'].get('objectRef'):
        return {'status': 'unsupported', 'reason': 'Objekturval kräver en kontroll av exakt objektpar. Helmodellkontroll kan inte verifiera paret.'}
    if not models:
        return {'status': 'unavailable', 'reason': 'Ingen modell finns i valt underlag för geometrikontroll.'}
    if len(models) > 20:
        return {'status': 'unavailable', 'reason': 'Välj högst 20 modeller för geometrikontroll.'}
    if not request_key:
        return {'status': 'unavailable', 'reason': 'Geometrikontroll kräver en beständig request-identitet.'}
    if any(not item['version'].filename.casefold().endswith('.ifc') or
           (item.get('manifest') or {}).get('provisional') for item in models):
        return {'status': 'unavailable', 'reason': 'Geometrikontroll kräver importerade IFC-original, inte preliminära modeller.'}
    key = hashlib.sha256(request_key.encode()).hexdigest()
    existing = session.scalar(select(Job).where(Job.building_id == building_id, Job.type == 'model-analysis',
                                              Job.payload['chatRequestKey'].as_string() == key))
    if existing is None:
        snapshots = [{'versionId': item['version'].id, 'generationId': item['generationId']} for item in models]
        payload = {'type': 'model-analysis', 'versionIds': [row['versionId'] for row in snapshots],
                   'sourceSnapshots': snapshots, 'parameters': AnalysisParameters().model_dump(),
                   'chatRequestKey': key, 'traceId': trace_id, 'traceContext': trace_context}
        existing = job_queue.queue_job(session, building_id, 'model-analysis', payload)
    # The standard job/proposal UI owns progress, cancellation and review.
    return {'status': existing.status, 'jobId': existing.id,
            'sourceSnapshots': deepcopy(existing.payload['sourceSnapshots']),
            'reason': 'Geometrisk helmodellkontroll. Granska jobbets täckning och fynd; ingen verifiering av ett utpekat objektpar eller projekteringsfel.'}


def search_with_tools(session, building_id, version_ids, question, limit=6, object_ref=None,
                      include_notes=True, note_scope='linked', structured_query=None,
                      generation_map=None, request_key=None, trace_id=None, trace_context=None,
                      focus_ref=None, frozen_out=None):
    plan = plan_tools(question, object_ref or focus_ref) if structured_query is None else ToolPlan((), question)
    if not plan.calls:
        return search(session, building_id, version_ids, question, limit=limit, object_ref=object_ref,
                      include_notes=include_notes, note_scope=note_scope, structured_query=structured_query,
                      generation_map=generation_map, calculation_fallback=True, focus_ref=focus_ref, frozen_out=frozen_out)
    # A supplied API objectRef is an explicit scope. The UI separates a clicked
    # visual-context object from a calculation scope before submitting the request.
    calculation_ref = object_ref
    if note_scope == 'auto':
        note_scope = contextual_note_scope(question, calculation_ref)
    frozen = freeze_scope(session, building_id, version_ids, calculation_ref, include_notes, note_scope,
                          generation_map=generation_map, **({'focus_ref': focus_ref} if focus_ref else {}))
    if frozen_out is not None:
        frozen_out.append(frozen)
    has_graph = any(call.query and call.query.get('graph') for call in plan.calls)
    calculations, blocked_inventory = [], False
    for call in plan.calls:
        query = call.query
        if has_graph and object_ref and query and not query.get('graph'):
            blocked_inventory = True
            query = {'clarification':
                     'Frågan kombinerar väggrelationer med en annan antalfråga. Objekturvalet har bevarats; '
                     'ställ den andra antalfrågan separat med ett modellurval för ett helmodellantal.'}
        calculations.append(execute(frozen, query, limit) if call.kind == 'ifc-query' else None)
    # Unanswered clauses join retrieval and the provider question. Keep failed
    # tool diagnostics, but never emit their canned clarification as an answer.
    def needs_retrieval(calculation):
        return (calculation is not None and calculation['calculation']['value'] is None
                and calculation['coverage'].get('queryKind') != 'material')

    remaining = [call.question for call, calculation in zip(plan.calls, calculations) if needs_retrieval(calculation)]
    if plan.remainder:
        remaining.append(plan.remainder)
    remaining_question = '? '.join(remaining)
    result = (rank_passages(frozen, remaining_question, limit) if blocked_inventory else
              rank_frozen(frozen, remaining_question, limit, calculation_fallback=True)) if remaining_question else {
        'scope': frozen['scope'], 'results': [], 'coverage': {'files': [], 'truncated': False}}
    answers, tools = [], []
    for call, calculation in zip(plan.calls, calculations):
        if call.kind == 'ifc-query':
            tools.append({'kind': call.kind, 'calculation': calculation['calculation'], 'coverage': calculation['coverage']})
            if needs_retrieval(calculation):
                continue
            offset = len(result['results'])
            calculation['results'] = [{**source, 'index': offset + index + 1}
                                      for index, source in enumerate(calculation['results'])]
            result['results'].extend(calculation['results'])
            answers.append(call.question + ':\n' + calculation_answer(calculation))
        elif call.kind == 'model-levels':
            if object_ref:
                answers.append('Våningsantal kräver ett modellurval. Det uttryckliga objekturvalet har bevarats; välj modellurval för att räkna registrerade IFC-våningsplan.')
                tools.append({'kind': call.kind, 'status': 'unsupported', 'models': []})
                continue
            counts, sources = _levels(frozen)
            lines = []
            for item, source in zip(counts, sources):
                source['index'] = len(result['results']) + 1
                result['results'].append(source)
                lines.append(f"{plain(source['title'])}: {item['count'] if item['count'] is not None else 'okänt'} IFC-våningsplan [{source['index']}].")
            answers.append(call.question + ':\n' + ('\n'.join(lines) if lines else 'Ingen modell finns i valt underlag.') +
                           '\nAntalen gäller varje modellrevision. De är inte ett deduplicerat våningsantal för byggnaden.')
            tools.append({'kind': call.kind, 'status': 'metadata-only' if counts and all(row['count'] is not None for row in counts) else 'partial', 'models': counts})
        else:
            # Never broaden an explicit object scope through an earlier count.
            geometry_scope = {**frozen, 'scope': {**frozen['scope'], 'objectRef': object_ref}}
            job = _geometry_job(session, building_id, geometry_scope, request_key, trace_id, trace_context)
            answers.append(('Geometrikontroll: jobb ' + job['jobId'] + ' (' + job['status'] + ').\n' if job.get('jobId') else '') + job['reason'])
            tools.append({'kind': call.kind, **job})
    if remaining_question:
        result['remainingQuestion'] = remaining_question
    result['toolAnswer'] = '\n\n'.join(answers)
    result['toolResults'] = tools
    result['coverage'].update(queryKind='mixed', returnedCount=len(result['results']), resultLimit=limit * (len(plan.calls) + 1),
                              toolCount=len(tools), calculationObjectRef=calculation_ref)
    failures = [{'question': call.question, 'calculation': calculation['calculation'],
                 'coverage': calculation['coverage']}
                for call, calculation in zip(plan.calls, calculations)
                if needs_retrieval(calculation)]
    if failures:
        result['coverage']['unansweredCalculations'] = failures
    return result
