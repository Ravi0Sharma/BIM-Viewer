"""Locked real-source chat evaluation in a NEW isolated SQLite installation.

run requires --live for provider calls; otherwise only retrieval is measured.
Only allowlisted originals are uploaded. Gold is never sent to the application.
Run directories are exclusive; failed/incomplete answers remain in results.
"""
import argparse
import base64
from collections import Counter
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version as package_version
import json
import math
import os
from pathlib import Path
import platform
import statistics
import time
import zipfile


ROOT = Path(__file__).resolve().parents[4]
DEFAULT_SUITE = ROOT / 'bim-data/evaluation/u06/v1'
DIMENSIONS = ('correctness', 'source_support', 'completeness')


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write(path, value):
    with Path(path).open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def locked_suite(directory):
    study = read(directory / 'study.json')
    for name in ('questions', 'gold'):
        if digest(directory / f'{name}.json') != study[f'{name}_sha256']:
            raise ValueError(f'{name} changed: create a new suite revision')
    questions = read(directory / 'questions.json')
    ids = [case['case_id'] for case in questions]
    if not ids or len(ids) != len(set(ids)):
        raise ValueError('Case IDs must be unique and nonempty')
    gold_ids = [case['case_id'] for case in read(directory / 'gold.json')]
    if len(gold_ids) != len(set(gold_ids)) or set(gold_ids) != set(ids):
        raise ValueError('Gold must cover exactly the locked case IDs')
    # Only original IFC/PDF under raw/ can enter the import loop.
    raw = (ROOT / 'bim-data/raw').resolve()
    for source in study['sources'].values():
        path = (ROOT / source['path']).resolve()
        if not path.is_relative_to(raw) or path.suffix.lower() not in ('.ifc', '.pdf'):
            raise ValueError('Only raw IFC/PDF originals may be indexed')
        if digest(path) != source['sha256'] or path.stat().st_size != source['bytes']:
            raise ValueError(f'Original changed: {source["path"]}')
    for item in study['images'].values():
        if digest(ROOT / item['path']) != item['sha256']:
            raise ValueError('Frozen image changed')
        if item['source'] not in study['sources']:
            raise ValueError('Image has no locked original')
    for case in questions:
        if not set(case['sources']) <= study['sources'].keys():
            raise ValueError('Unknown case source')
        projects = {study['sources'][key]['project'] for key in case['sources']}
        if len(projects) > 1 or (not projects and not case.get('project')):
            raise ValueError('Cases must select one explicit building')
        if case.get('image') and study['images'][case['image']]['source'] not in case['sources']:
            raise ValueError('Image outside selected sources')
    return study, questions


def configure(directory, live, env_file=None):
    # Read only provider/OCR settings, never private DB, storage or trace targets.
    allowed = ('OPENAI_API_KEY', 'CHAT_MODEL', 'TESSDATA_PREFIX', 'WORKSPACE_OCR_LANGUAGE')
    if env_file:
        from dotenv import dotenv_values
        values = dotenv_values(env_file)
        for key in allowed:
            if key not in os.environ and values.get(key):
                os.environ[key] = values[key]
    os.environ.update(PYTHON_DOTENV_DISABLED='1', DATABASE_URL='',
                      PERSIST_DIR=str(directory / 'installation'), SITE_PASSWORD='',
                      WORKSPACE_RUN_WORKER='0', WORKSPACE_S3_BUCKET='',
                      WORKSPACE_TRACE_LANGFUSE='0', WORKSPACE_ENABLE_DEV_ENDPOINTS='0',
                      WORKSPACE_TRACE_FILE=str(directory / 'traces.jsonl'),
                      WORKSPACE_PDF_OCR='1', WORKSPACE_OCR_DPI='300',
                      WORKSPACE_JOB_TIMEOUT_SECONDS='300')
    if live and not os.getenv('OPENAI_API_KEY', '').strip():
        raise ValueError('--live requires OPENAI_API_KEY (or --env-file)')


def snapshot(directory):
    backend = ROOT / 'bim-main/backend'
    paths = sorted((backend / 'workspace').rglob('*.py'))
    paths += sorted(backend.glob('requirements*.txt'))
    hashes = {str(p.relative_to(backend)): digest(p) for p in paths}
    with zipfile.ZipFile(directory / 'code.zip', 'x', zipfile.ZIP_DEFLATED) as archive:
        for path in paths:
            archive.write(path, path.relative_to(backend))
    return {'files': hashes, 'sha256': hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest(),
            'archive_sha256': digest(directory / 'code.zip'),
            'packages': {name: package_version(name) for name in
                         ('ifcopenshell', 'PyMuPDF', 'openai', 'sqlalchemy', 'fastapi', 'httpx', 'pydantic')},
            'python': platform.python_version(), 'machine': platform.platform(),
            'model': os.getenv('CHAT_MODEL') or 'gpt-5.5',
            'pricing': {key: value for key, value in os.environ.items()
                        if key in ('WORKSPACE_TRACE_PRICE_MODEL', 'WORKSPACE_TRACE_PRICE_VERSION',
                                   'WORKSPACE_TRACE_PRICE_INPUT_USD_PER_MILLION',
                                   'WORKSPACE_TRACE_PRICE_OUTPUT_USD_PER_MILLION',
                                   'WORKSPACE_TRACE_PRICE_CACHED_INPUT_USD_PER_MILLION')},
            'ocr_language': os.getenv('WORKSPACE_OCR_LANGUAGE', 'swe+eng'),
            'ocr_dpi': 300, 'source_limit': 6, 'concurrency': 1,
            'cache': 'fresh installation, sequential cases; no conversation reuse',
            'prompt': 'Exact prompt/settings in archived workspace/chat/workflow.py',
            'timing': 'in-process ASGI request to completed response; excludes browser/network/render and import'}


def response_json(response):
    response.raise_for_status()
    return response.json()


def import_sources(client, study):
    from workspace.core.db import Version, Generation, Job
    from workspace.jobs.runner import process_pending
    buildings, imported = {}, {}
    for key, source in study['sources'].items():
        project = source['project']
        if project not in buildings:
            buildings[project] = response_json(client.post('/api/v1/buildings', json={'name': project}))['id']
        building = buildings[project]
        route = 'models' if source['kind'] == 'model' else 'documents'
        started = time.perf_counter()
        path = ROOT / source['path']
        with path.open('rb') as stream:
            uploaded = response_json(client.post(f'/api/v1/buildings/{building}/{route}',
                data={'title': path.name, 'revision': source['revision'], 'kind': source['kind']},
                files={'file': (path.name, stream)}))
        process_pending(client.app.state.database)
        with client.app.state.database.transaction() as session:
            v = session.get(Version, uploaded['versionId'])
            if v.status != 'ready' or v.sha256 != source['sha256']:
                job = session.get(Job, uploaded['jobId'])
                raise ValueError(f'Import failed: {key}: {job.error}')
            generation = session.get(Generation, v.generation_id)
            config = generation.config
            write(client.app.state.database.root.parent / f'index-{key}.json', config)
            imported[key] = {'buildingId': building, 'versionId': v.id,
                             'generationId': v.generation_id, 'sha256': v.sha256,
                             'index_sha256': hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest(),
                             'import_ms': (time.perf_counter() - started) * 1000}
        print(f'Imported {key}', flush=True)
    return buildings, imported


def done_message(text):
    for block in text.replace('\r\n', '\n').split('\n\n'):
        lines = block.splitlines()
        if 'event: done' in lines:
            data = '\n'.join(line[6:] for line in lines if line.startswith('data: '))
            return json.loads(data)['message']
    raise ValueError('SSE ended without done; response is incomplete')


def run_case(client, case, study, imported, buildings, live):
    project = case.get('project') or study['sources'][case['sources'][0]]['project']
    building = buildings[project]
    versions = [imported[key]['versionId'] for key in case['sources']]
    body = {'message': case['question'], 'versionIds': versions, 'includeNotes': False,
            'requestId': case['case_id']}
    record = {'case_id': case['case_id'], 'category': case['category'],
              'question': case['question'], 'sources': case['sources'], 'request': body,
              'status': 'not-run', 'answer': None, 'usage': None, 'cost': None,
              'latency_ms': None, 'trace': None, 'review': None}
    started = None
    try:
        if not live:
            started = time.perf_counter()
            record['retrieval'] = response_json(client.post(f'/api/v1/buildings/{building}/search', json={
                'question': case['question'], 'versionIds': versions, 'includeNotes': False}))
            record['status'] = 'retrieval-only'
            return record
        if case.get('image'):
            image = study['images'][case['image']]
            source = imported[image['source']]
            visual = response_json(client.post(f'/api/v1/buildings/{building}/visual-context', json={
                'kind': 'drawing', 'captureId': case['case_id'],
                'capturedAt': datetime.now(timezone.utc).isoformat(),
                'imageDataUrl': 'data:image/png;base64,' + base64.b64encode((ROOT / image['path']).read_bytes()).decode(),
                'drawing': {'versionId': source['versionId'], 'indexGenerationId': source['generationId'],
                            'page': image['page'], 'crop': image['crop'], 'rotation': image['rotation']}}))
            body['visualContextId'] = visual['id']
            record['image_sha256'] = image['sha256']
        conversation = response_json(client.post(f'/api/v1/buildings/{building}/conversations', json={}))
        started = time.perf_counter()
        response = client.post(f'/api/v1/conversations/{conversation["id"]}/messages/stream', json=body)
        response.raise_for_status()
        message = done_message(response.text)
        record.update(status=message['status'], answer=message['content'], message=message,
                      trace_id=response.headers.get('x-trace-id'))
    except Exception as error:
        # Class only: HTTP/provider exceptions may contain sensitive request data.
        record.update(status='failed', error_type=type(error).__name__)
    finally:
        if started is not None:
            record['latency_ms'] = (time.perf_counter() - started) * 1000
    return record


def run(args):
    study, questions = locked_suite(args.suite)
    args.output.mkdir(parents=True, exist_ok=False)
    configure(args.output, args.live, args.env_file)
    metadata = snapshot(args.output)
    write(args.output / 'study.json', study)
    write(args.output / 'questions.json', questions)
    write(args.output / 'metadata.json', metadata)
    from fastapi.testclient import TestClient
    from workspace.app.main import create_app
    installation = args.output / 'installation'
    app = create_app(f'sqlite:///{installation / "evaluation.db"}', installation)
    report = {'suite': study['suite'], 'study_sha256': digest(args.suite / 'study.json'),
              'variant': args.variant, 'kind': 'live' if args.live else 'retrieval-only',
              'created_at': datetime.now(timezone.utc).isoformat(), 'metadata': metadata,
              'cases': [], 'status': 'running'}
    try:
        with TestClient(app) as client:
            buildings, imported = import_sources(client, study)
            report['imports'] = imported
            with (args.output / 'cases.jsonl').open('x', encoding='utf-8') as log:
                for case in questions:
                    row = run_case(client, case, study, imported, buildings, args.live)
                    trace_file = args.output / 'traces.jsonl'
                    if row.get('trace_id') and trace_file.exists():
                        traces = [json.loads(line) for line in trace_file.read_text().splitlines()]
                        trace = next((t for t in traces if t['trace_id'] == row['trace_id']), None)
                        if trace:
                            row.update(trace=trace, usage=trace['usage'], cost=trace['cost'])
                    report['cases'].append(row)
                    log.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + '\n')
                    log.flush()
                    print(f'{case["case_id"]}: {row["status"]}', flush=True)
        report['status'] = 'recorded'
    except Exception as error:
        report.update(status='blocked', error_type=type(error).__name__)
        print(f'Evaluation blocked: {type(error).__name__}', flush=True)
    finally:
        recorded = {row['case_id'] for row in report['cases']}
        for case in questions:
            if case['case_id'] not in recorded:
                report['cases'].append({'case_id': case['case_id'], 'category': case['category'],
                    'status': 'blocked', 'answer': None, 'latency_ms': None,
                    'usage': None, 'cost': None, 'review': None})
        write(args.output / 'results.json', report)
        write(args.output / 'review-template.json', {'results_sha256': digest(args.output / 'results.json'),
            'reviewer': '', 'method': '', 'cases': [dict(case_id=q['case_id'], evidence='',
                **{key: None for key in DIMENSIONS}) for q in questions]})
    if report['status'] != 'recorded':
        return 1
    return 2 if args.live and any(row['status'] != 'completed' for row in report['cases']) else 0


def reviewed(report_path, review_path):
    report, review = read(report_path), read(review_path)
    study_path = Path(report_path).parent / 'study.json'
    questions_path = Path(report_path).parent / 'questions.json'
    if digest(study_path) != report['study_sha256'] or digest(questions_path) != read(study_path)['questions_sha256']:
        raise ValueError('Run study/questions no longer match the locked study')
    expected_ids = {case['case_id'] for case in read(questions_path)}
    if review['results_sha256'] != digest(report_path) or not review.get('reviewer') or not review.get('method'):
        raise ValueError('Review needs exact result hash, reviewer and method')
    rows = {r['case_id']: r for r in report['cases']}
    grades = {r['case_id']: r for r in review['cases']}
    if (len(rows) != len(report['cases']) or len(grades) != len(review['cases'])
            or rows.keys() != grades.keys() or rows.keys() != expected_ids):
        raise ValueError('Missing/duplicate/foreign case IDs')
    if report['kind'] != 'live':
        raise ValueError('Retrieval-only runs cannot stand in for AI answer evaluation')
    for key, row in rows.items():
        grade = grades[key]
        if not grade['evidence'].strip():
            raise ValueError('Every grade requires original/source/answer evidence')
        for dimension in DIMENSIONS:
            score = grade[dimension]
            if type(score) not in (int, float) or score not in (0, 0.5, 1):
                raise ValueError('Grades must be explicit 0/0.5/1, never missing or bool')
            if row['status'] != 'completed' and score != 0:
                raise ValueError('Failed, blocked and incomplete cases score zero, never disappear')
        latency = row['latency_ms']
        if latency is not None and (type(latency) not in (int, float) or not math.isfinite(latency) or latency < 0):
            raise ValueError('Invalid latency')
    return report, rows, grades


def metrics(rows, grades):
    times = sorted(row['latency_ms'] for row in rows.values() if row['latency_ms'] is not None)
    costs = [row['cost']['total'] for row in rows.values() if row.get('cost') is not None]
    return {'n': len(rows), 'status': dict(Counter(row['status'] for row in rows.values())),
            **{d: statistics.mean(grades[key][d] for key in rows) for d in DIMENSIONS},
            'latency_ms': {'n': len(times), 'p50': statistics.median(times) if times else None,
                           'p95': times[math.ceil(len(times) * .95) - 1] if times else None},
            'cost': {'known_n': len(costs), 'unknown_n': len(rows) - len(costs),
                     'total_usd': sum(costs) if len(costs) == len(rows) else None,
                     'known_subtotal_usd': sum(costs) if costs else None}}


def grouped_metrics(rows, grades):
    return {category: metrics({key: row for key, row in rows.items() if row['category'] == category}, grades)
            for category in sorted({row['category'] for row in rows.values()})}


def summarize(args):
    report, rows, grades = reviewed(args.results, args.review)
    result = {'suite': report['suite'], 'results_sha256': digest(args.results),
              'review_sha256': digest(args.review), 'overall': metrics(rows, grades),
              'by_category': grouped_metrics(rows, grades),
              'limitations': 'Manual single-reviewer pilot; no combined quality score or general product approval.'}
    write(args.output, result)
    print(json.dumps(result['overall'], indent=2))
    return 0


def compare(args):
    a, rows_a, grades_a = reviewed(args.a, args.review_a)
    b, rows_b, grades_b = reviewed(args.b, args.review_b)
    if a['study_sha256'] != b['study_sha256'] or rows_a.keys() != rows_b.keys():
        raise ValueError('A/B requires the same locked study and all paired cases')
    result = {'suite': a['suite'], 'comparison': args.change,
              'a_sha256': digest(args.a), 'b_sha256': digest(args.b),
              'a': metrics(rows_a, grades_a), 'b': metrics(rows_b, grades_b),
              'by_category': {'a': grouped_metrics(rows_a, grades_a), 'b': grouped_metrics(rows_b, grades_b)},
              'metadata_differences': {k: {'a': a['metadata'].get(k), 'b': b['metadata'].get(k)}
                    for k in a['metadata'].keys() | b['metadata'].keys()
                    if a['metadata'].get(k) != b['metadata'].get(k)},
              'pairs': [{ 'case_id': key, 'category': rows_a[key]['category'],
                         'delta': {d: grades_b[key][d] - grades_a[key][d] for d in DIMENSIONS}}
                        for key in rows_a],
              'limitations': 'Descriptive pilot; manual evidence required. No combined score, significance or browser latency claim.'}
    write(args.output, result)
    print(json.dumps({k: result[k] for k in ('a', 'b')}, ensure_ascii=False, indent=2))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    check = sub.add_parser('check')
    check.add_argument('--suite', type=Path, default=DEFAULT_SUITE)
    run_parser = sub.add_parser('run')
    run_parser.add_argument('--suite', type=Path, default=DEFAULT_SUITE)
    run_parser.add_argument('--output', type=Path, required=True)
    run_parser.add_argument('--variant', required=True)
    run_parser.add_argument('--live', action='store_true')
    run_parser.add_argument('--env-file', type=Path)
    summary = sub.add_parser('summarize')
    for name in ('results', 'review', 'output'):
        summary.add_argument('--' + name, type=Path, required=True)
    comparison = sub.add_parser('compare')
    for name in ('a', 'b', 'review-a', 'review-b', 'output'):
        comparison.add_argument('--' + name, type=Path, required=True)
    comparison.add_argument('--change', required=True, help='Declare the intended A/B change')
    args = parser.parse_args()
    if args.command == 'check':
        _, questions = locked_suite(args.suite)
        print(f'Locked originals, images and separate gold: {len(questions)} cases')
        return 0
    if args.command == 'run':
        args.output = args.output.resolve()
        return run(args)
    if args.command == 'summarize':
        return summarize(args)
    return compare(args)


if __name__ == '__main__':
    raise SystemExit(main())
