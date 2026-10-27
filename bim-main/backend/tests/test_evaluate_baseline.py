"""Evaluation integrity: no gold upload, silent case loss or invented scores."""
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from workspace.cli import evaluate_baseline as E


def save(path, value):
    path.write_text(json.dumps(value))
    return path


def suite(tmp_path, monkeypatch):
    monkeypatch.setattr(E, 'ROOT', tmp_path)
    raw = tmp_path / 'bim-data/raw'
    raw.mkdir(parents=True)
    original = raw / 'a.ifc'
    original.write_text('original')
    directory = tmp_path / 'suite'
    directory.mkdir()
    questions = save(directory / 'questions.json', [dict(case_id='a', sources=['model'], question='How many?')])
    gold = save(directory / 'gold.json', [dict(case_id='a', expected='SECRET ANSWER')])
    study = {'sources': {'model': {'path': str(original.relative_to(tmp_path)), 'sha256': E.digest(original),
                                   'bytes': original.stat().st_size, 'project': 'building'}},
             'images': {}, 'questions_sha256': E.digest(questions), 'gold_sha256': E.digest(gold)}
    save(directory / 'study.json', study)
    return directory, original


def test_suite_rejects_changed_original_gold_and_nonraw_import(tmp_path, monkeypatch):
    directory, original = suite(tmp_path, monkeypatch)
    study, questions = E.locked_suite(directory)
    assert 'SECRET ANSWER' not in json.dumps((study, questions))
    original.write_text('changed')
    with pytest.raises(ValueError, match='Original changed'):
        E.locked_suite(directory)
    original.write_text('original')
    study['sources']['model']['path'] = 'suite/gold.json'
    save(directory / 'study.json', study)
    with pytest.raises(ValueError, match='Only raw'):
        E.locked_suite(directory)
    (directory / 'gold.json').write_text('[]')
    with pytest.raises(ValueError, match='gold changed'):
        E.locked_suite(directory)


def report_and_review(tmp_path, status='completed'):
    questions = save(tmp_path / 'questions.json', [{'case_id': 'a'}])
    study = save(tmp_path / 'study.json', {'questions_sha256': E.digest(questions)})
    result = save(tmp_path / 'results.json', {'suite': 'test', 'study_sha256': E.digest(study), 'kind': 'live',
        'metadata': {}, 'cases': [{'case_id': 'a', 'category': 'count', 'status': status,
                                  'latency_ms': 100, 'cost': None}]})
    review = {'results_sha256': E.digest(result), 'reviewer': 'reviewer', 'method': 'read original',
              'cases': [dict(case_id='a', evidence='Original GUID and answer inspected',
                             correctness=1, source_support=0.5, completeness=0)]}
    return result, save(tmp_path / 'review.json', review)


@pytest.mark.parametrize('mutation', ['hash', 'missing', 'duplicate', 'bool', 'unreviewed', 'evidence'])
def test_reviews_must_be_complete_bound_and_explicit(tmp_path, mutation):
    result, review_file = report_and_review(tmp_path)
    review = E.read(review_file)
    if mutation == 'hash':
        review['results_sha256'] = 'other'
    elif mutation == 'missing':
        review['cases'] = []
    elif mutation == 'duplicate':
        review['cases'] *= 2
    elif mutation == 'evidence':
        review['cases'][0]['evidence'] = ''
    else:
        review['cases'][0]['correctness'] = True if mutation == 'bool' else None
    save(review_file, review)
    with pytest.raises(ValueError):
        E.reviewed(result, review_file)


def test_failures_stay_in_denominator_unknown_cost_is_not_zero(tmp_path):
    result, review = report_and_review(tmp_path, 'failed')
    with pytest.raises(ValueError, match='score zero'):
        E.reviewed(result, review)
    grades = E.read(review)
    grades['cases'][0].update({d: 0 for d in E.DIMENSIONS})
    save(review, grades)
    _, rows, grades = E.reviewed(result, review)
    summary = E.metrics(rows, grades)
    assert summary['n'] == 1 and summary['correctness'] == 0
    assert summary['cost']['total_usd'] is None and summary['cost']['unknown_n'] == 1


def test_compare_requires_same_locked_study_and_keeps_dimensions(tmp_path):
    a, review_a = report_and_review(tmp_path)
    other = tmp_path / 'b'
    other.mkdir()
    b, review_b = report_and_review(other)
    args = SimpleNamespace(a=a, b=b, review_a=review_a, review_b=review_b,
                           output=tmp_path / 'comparison.json', change='repeatability')
    E.compare(args)
    comparison = E.read(args.output)
    assert comparison['pairs'][0]['delta'] == {d: 0 for d in E.DIMENSIONS}
    with pytest.raises(FileExistsError):
        E.compare(args)
    changed = E.read(b)
    changed['study_sha256'] = 'different'
    save(b, changed)
    review = E.read(review_b)
    review['results_sha256'] = E.digest(b)
    save(review_b, review)
    with pytest.raises(ValueError, match='locked study'):
        E.compare(args)


def test_same_missing_case_cannot_disappear_from_both_results_and_review(tmp_path):
    result, review_file = report_and_review(tmp_path)
    report = E.read(result)
    report['cases'] = []
    save(result, report)
    review = E.read(review_file)
    review.update(cases=[], results_sha256=E.digest(result))
    save(review_file, review)
    with pytest.raises(ValueError, match='case IDs'):
        E.reviewed(result, review_file)


def test_missing_sse_completion_is_error():
    with pytest.raises(ValueError, match='incomplete'):
        E.done_message('event: token\ndata: {"token":"partial"}\n\n')
    assert E.done_message('event: done\r\ndata: {"message":{"status":"failed"}}\r\n\r\n')['status'] == 'failed'


def test_retrieval_only_does_not_create_conversation_or_call_provider():
    calls = []

    class Client:
        def post(self, url, json):
            calls.append((url, json))
            return SimpleNamespace(raise_for_status=lambda: None, json=lambda: {'results': []})

    row = E.run_case(Client(), {'case_id': 'x', 'category': 'missing', 'sources': [],
        'project': 'b', 'question': 'How many?'}, {}, {}, {'b': 'b-id'}, False)
    assert row['status'] == 'retrieval-only' and row['answer'] is None
    assert calls == [('/api/v1/buildings/b-id/search',
                      {'question': 'How many?', 'versionIds': [], 'includeNotes': False})]
    assert row['latency_ms'] >= 0


def test_configuration_does_not_load_private_database_or_trace(tmp_path, monkeypatch):
    for key in ('OPENAI_API_KEY', 'CHAT_MODEL'):
        monkeypatch.delenv(key, raising=False)
    env = tmp_path / '.env'
    env.write_text('OPENAI_API_KEY=test-key\nCHAT_MODEL=test-model\nDATABASE_URL=private\n'
                   'WORKSPACE_TRACE_FILE=/private/log\nWORKSPACE_TRACE_LANGFUSE=1\n')
    # Restore process environment after configure, including its newly added keys.
    with monkeypatch.context() as context:
        context.setattr(E.os, 'environ', E.os.environ.copy())
        E.configure(tmp_path, True, env)
        assert E.os.environ['DATABASE_URL'] == ''
        assert E.os.environ['WORKSPACE_TRACE_LANGFUSE'] == '0'
        assert E.os.environ['WORKSPACE_TRACE_FILE'] == str(tmp_path / 'traces.jsonl')
        assert E.os.environ['CHAT_MODEL'] == 'test-model'
