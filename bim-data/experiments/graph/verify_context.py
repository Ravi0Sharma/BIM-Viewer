"""Three live retrieval-plan checks using synthetic evidence only.

PYTHON_DOTENV_DISABLED=1 PYTHONPATH=bim-main/backend \
  bim-main/backend/.venv/bin/python bim-data/experiments/graph/verify_context.py \
  --env-file bim-main/.env --output bim-data/reports/context-d162.json

Reads only OPENAI_API_KEY and CHAT_MODEL from the selected env file. Makes at
most three planner requests, no answer-generation calls, database access, model
imports or trace exports. Reports actual plans and evidence recall separately.
"""
import argparse
from copy import deepcopy
from importlib.metadata import version
import json
import os
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

from dotenv import dotenv_values


def synthetic_scope():
    objects = [{'id': f'door-{number}', 'globalId': f'door-{number}', 'name': f'Door {number}',
                'type': 'IfcDoor', 'levelId': 'floor-1', 'relations': [], 'properties': [
                    {'path': 'Pset_DoorCommon.FireRating', 'name': 'FireRating', 'value': 'EI60',
                     'valueType': 'string', 'unit': None, 'siValue': None, 'siUnit': None}]}
               for number in range(12)]
    objects.extend({'id': identity, 'globalId': identity, 'name': identity, 'type': kind,
                    'levelId': 'floor-1', 'relations': [], 'properties': []}
                   for identity, kind in [('wall-1', 'IfcWall'), ('opening-1', 'IfcOpeningElement'),
                                          ('window-1', 'IfcWindow'), ('opening-2', 'IfcOpeningElement'),
                                          ('window-2', 'IfcWindow')])
    edges = []
    for number in (1, 2):
        for kind, source, target, relation_type in [
                ('voids', 'wall-1', f'opening-{number}', 'IfcRelVoidsElement'),
                ('fills', f'opening-{number}', f'window-{number}', 'IfcRelFillsElement')]:
            relation_id = len(edges) + 1
            edges.append({'id': f'relation-{relation_id}', 'kind': kind, 'sourceId': source,
                          'targetId': target, 'origin': 'ifc', 'sourceRelation': {
                              'ifcId': relation_id, 'globalId': f'synthetic-rel-{relation_id}', 'type': relation_type}})
    index = {'schemaVersion': 1, 'coverage': 'ifc-products', 'inventoryComplete': True,
             'propertyCoverage': 'supported-ifc-properties', 'warnings': [], 'objects': objects,
             'graph': {'schemaVersion': 1, 'inventoryComplete': True, 'warnings': [],
                       'nodes': [{'id': obj['id'], 'objectId': obj['id'], 'globalId': obj['id'],
                                  'type': obj['type'], 'name': obj['name']} for obj in objects],
                       'edges': edges, 'coverage': {kind: {'status': 'complete', 'relationCount': 2,
                                                        'edgeCount': 2} for kind in ('voids', 'fills')}}}
    return {'scope': {'buildingId': 'synthetic-building', 'versionIds': ['synthetic-version'],
                       'generations': [{'versionId': 'synthetic-version', 'indexGenerationId': 'synthetic-generation'}],
                       'objectRef': None, 'includeNotes': False, 'noteScope': 'linked'}, 'notes': [],
            'files': [{'document': SimpleNamespace(id='synthetic-document', title='Synthetic architecture', kind='model'),
                       'version': SimpleNamespace(id='synthetic-version', filename='synthetic.ifc', revision='synthetic',
                                                  index_status='ready'),
                       'generationId': 'synthetic-generation',
                       'manifest': {'objects': [], 'levels': [], 'semanticIndex': index}}]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--env-file', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    selected = dotenv_values(args.env_file, interpolate=False)
    for key in ('OPENAI_API_KEY', 'CHAT_MODEL'):
        if selected.get(key):
            os.environ[key] = selected[key]
    if not os.getenv('OPENAI_API_KEY', '').strip():
        raise SystemExit('OPENAI_API_KEY is not configured; no requests made.')
    os.environ['WORKSPACE_TRACE_LANGFUSE'] = '0'
    os.environ.pop('WORKSPACE_TRACE_FILE', None)
    os.environ['PYTHON_DOTENV_DISABLED'] = '1'
    from workspace.retrieval import context, planner
    from workspace.retrieval.structured import execute

    original_client = planner.OpenAI
    attempts, provider_errors = [], []

    def tracked_client(**options):
        client = original_client(**options)
        original_parse = client.chat.completions.parse

        def parse(**kwargs):
            if len(attempts) >= 3:
                raise RuntimeError('Synthetic verification request budget exhausted')
            attempts.append({'model': kwargs['model']})
            try:
                response = original_parse(**kwargs)
                attempts[-1]['returnedModel'] = getattr(response, 'model', None)
                return response
            except Exception as exc:
                # Do not serialize exception strings, headers or response bodies.
                provider_errors.append({'type': type(exc).__name__,
                    'statusCode': getattr(exc, 'status_code', None) if type(getattr(exc, 'status_code', None)) is int else None})
                raise

        client.chat.completions.parse = parse
        return client

    planner.OpenAI = tracked_client
    cases = [
        ('fire-rating', 'Vilken brandklass har dörrarna?'),
        ('wall-window-paraphrase', 'Kan du ta fram antalet fönster som hör ihop med den markerade väggen, via modellens öppningar?'),
        ('unknown-qualification', 'Hur många av dörrarna är godkända för brandcellsgräns enligt intyg X-99?'),
    ]
    report = {'decision': 'D-162', 'model': os.getenv('CHAT_MODEL') or 'gpt-5.5',
              'packages': {name: version(name) for name in ('openai', 'llama-index-core')},
              'syntheticOnly': True, 'databaseAccess': False, 'answerGenerationCalls': 0,
              'traceExports': False, 'costUsd': None,
              'costLimitation': 'No price configuration read; tokens are measured, monetary cost is unknown.',
              'cases': []}
    for name, question in cases:
        frozen = synthetic_scope()
        if name == 'wall-window-paraphrase':
            frozen['scope']['focusRef'] = {'versionId': 'synthetic-version',
                'indexGenerationId': 'synthetic-generation', 'objectId': 'wall-1'}
        started = perf_counter()
        plan = planner.plan_context(frozen, question)
        planned = perf_counter()
        retrieved = context.retrieve_context(frozen, question, queries=plan['queries'])
        calculations = [execute(frozen, query, limit=1) for query in plan['structuredQueries']]
        recalled = {source.get('objectId') for source in retrieved['results']}
        if name == 'fire-rating':
            expected = {f'door-{number}' for number in range(12)}
            expansion = any('firerating' in query.casefold() or 'fire rating' in query.casefold()
                            for query in plan['queries'])
            facts = all(any(source.get('objectId') == identity and 'FireRating' in source['excerpt']
                            and 'EI60' in source['excerpt'] for source in retrieved['results']) for identity in expected)
            checks = {'planned': plan['status'] == 'planned', 'fireRatingQueryExpansion': expansion,
                      'allDoorFactsRecalled': facts}
        elif name == 'wall-window-paraphrase':
            expected = {'window-1', 'window-2'}
            facts = expected <= recalled
            count_ok = any(result.get('calculation', {}).get('value') == 2 and result['coverage']['complete']
                           and result['coverage'].get('queryKind') == 'graph' for result in calculations)
            checks = {'planned': plan['status'] == 'planned', 'graphPlanExecuted': count_ok,
                      'allWindowFactsRecalled': facts}
        else:
            expected = set()
            checks = {'planned': plan['status'] == 'planned', 'qualificationUnresolved': bool(plan['unresolved']),
                      'noFabricatedTotal': not any(result.get('calculation', {}).get('value') is not None
                                                   for result in calculations)}
        report['cases'].append({'case': name, 'question': question,
            'status': 'passed' if all(checks.values()) else 'failed', 'checks': checks, 'plan': plan,
            'evidence': {'expectedObjectIds': sorted(expected), 'recalledObjectIds': sorted(recalled - {None}),
                         'expectedRecalledCount': len(expected.intersection(recalled)),
                         'returnedSources': len(retrieved['results']),
                         'contextTokens': retrieved['coverage']['contextTokens'],
                         'truncated': retrieved['coverage']['truncated'],
                         'calculations': [{'queryKind': result['coverage'].get('queryKind'),
                                           'calculation': deepcopy(result.get('calculation'))} for result in calculations]},
            'seconds': {'planning': round(planned - started, 4), 'retrievalAndExecution': round(perf_counter() - planned, 4)}})
    report.update(providerCalls=len(attempts), providerAttempts=attempts, providerErrors=provider_errors)
    report['status'] = 'passed' if all(case['status'] == 'passed' for case in report['cases']) else 'failed'
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'status': report['status'], 'providerCalls': len(attempts), 'report': str(args.output),
                      'cases': [{'case': case['case'], 'status': case['status'], 'checks': case['checks']}
                                for case in report['cases']], 'providerErrors': provider_errors}, ensure_ascii=False))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
