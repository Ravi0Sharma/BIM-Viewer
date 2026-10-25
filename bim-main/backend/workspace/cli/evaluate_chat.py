"""Offline synthetic regression evaluation. No database, network or production writes.

Run: python -m workspace.cli.evaluate_chat [--output /new/path/report.json]
This evaluates deterministic inventory/routing only, never vision quality.
"""
import argparse
import json
from pathlib import Path
import statistics
import time
from types import SimpleNamespace

from workspace.chat.tools import plan_tools
from workspace.retrieval.structured import execute
from workspace.retrieval.structured import infer_query


def _fixture():
    objects = [{'id': str(number), 'globalId': str(number), 'name': 'Synthetic pipe',
                'type': 'IfcPipeSegment', 'properties': [], 'relations': []} for number in range(12)]
    item = {'version': SimpleNamespace(id='fixture-v1', filename='synthetic.ifc', revision='A'),
            'document': SimpleNamespace(id='fixture-model', title='Synthetic model', kind='model'),
            'generationId': 'fixture-g1', 'manifest': {'objects': [], 'levels': [],
                'semanticIndex': {'schemaVersion': 1, 'coverage': 'ifc-products', 'inventoryComplete': True,
                                  'propertyCoverage': 'supported-ifc-properties', 'warnings': [], 'objects': objects}}}
    return {'scope': {'versionIds': ['fixture-v1'], 'objectRef': None}, 'files': [item], 'notes': []}


def evaluate():
    frozen = _fixture()
    cases = [
        ('count-before-source-limit', 12, lambda: execute(frozen, infer_query('Hur många rör finns?'), limit=2)['calculation']['value']),
        ('zero-is-not-missing', 0, lambda: execute(frozen, infer_query('Hur många dörrar finns?'))['calculation']['value']),
        ('empty-selection-is-unknown', None, lambda: execute({'scope': {'versionIds': []}, 'files': []}, infer_query('Hur många rör finns?'))['calculation']['value']),
        ('mixed-preserves-visual-question', 'ser du problem med rören', lambda: plan_tools('Hur många rör finns och ser du problem med rören?').remainder),
        ('qualified-count-needs-clarification', True, lambda: bool(infer_query('Hur många rör över 50 mm finns?').get('clarification'))),
        ('explicit-geometry-tool', 'model-analysis', lambda: plan_tools('Starta geometrikontroll av valda modeller').calls[0].kind),
    ]
    results = []
    for identity, expected, run in cases:
        start = time.perf_counter()
        try:
            actual = run()
            passed = actual == expected
        except Exception:
            actual, passed = 'evaluation-error', False
        results.append({'case': identity, 'passed': passed, 'expected': expected, 'actual': actual,
                        'duration_ms': round((time.perf_counter() - start) * 1000, 3)})
    durations = sorted(case['duration_ms'] for case in results)
    return {'suite': 'synthetic-deterministic-chat-smoke-v1', 'cases': results,
            'passed': sum(case['passed'] for case in results), 'total': len(results),
            'latency_ms': {'p50': statistics.median(durations), 'p95': durations[-1]},
            'usage': None, 'cost': None,
            'limitations': ['Synthetic routing and IFC-index counts only.',
                            'No vision, live provider, real geometry or production latency evaluation.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    report = evaluate()
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        # Never overwrite a previous comparison/baseline result.
        with args.output.open('x', encoding='utf-8') as target:
            target.write(rendered + '\n')
    print(rendered)
    return 0 if report['passed'] == report['total'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
