"""Correlation, concurrent usage isolation and safe remote readback for U17."""
import json
import threading
from types import SimpleNamespace

import pytest

from workspace.core import observability as obs
from workspace.analysis import schemas
from workspace.analysis.report import analyze_report
from helpers import FakeOpenAI, pdf, work
from test_report_coverage import indexed_document, extracted_page, fake_cloud


def test_concurrent_responses_have_separate_usage_and_shared_sdk_parent(monkeypatch):
    import langfuse
    import httpx
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
    exporter = InMemorySpanExporter()
    sdk = langfuse.Langfuse
    monkeypatch.setenv('WORKSPACE_TRACE_LANGFUSE', '1')
    monkeypatch.setenv('LANGFUSE_PUBLIC_KEY', 'pk-lf-concurrent-test')
    monkeypatch.setenv('LANGFUSE_SECRET_KEY', 'sk-lf-fixture')
    monkeypatch.setenv('LANGFUSE_BASE_URL', 'https://langfuse.invalid')
    monkeypatch.setattr(obs, '_client', None)
    monkeypatch.setattr(obs, '_tracer_provider', None)
    monkeypatch.setattr(langfuse, 'Langfuse', lambda **kwargs: sdk(
        span_exporter=exporter, httpx_client=httpx.Client(transport=httpx.MockTransport(
            lambda request: httpx.Response(200, json={}))), **kwargs))
    barrier = threading.Barrier(3)
    def parse(**kwargs):
        text = json.loads(kwargs['input'][0]['content'][0]['text'])[0]['text']
        n = int(text.split('-')[-1]) + 100
        barrier.wait(timeout=5)
        return SimpleNamespace(output_parsed=schemas.Findings(findings=[]), status='completed',
            usage=SimpleNamespace(input_tokens=n, output_tokens=5, total_tokens=n + 5,
                                  input_tokens_details=SimpleNamespace(cached_tokens=10)))
    try:
        with obs.RequestTrace(workflow='analysis-request') as root:
            root_context = root.context
        with obs.RequestTrace(workflow='report-analysis', trace_context=root_context) as worker:
            worker_context = worker.context
            analyze_report([{'excerpt': f'PRIVATE-{i}'} for i in range(81)],
                           client=SimpleNamespace(responses=SimpleNamespace(parse=parse)), trace=worker)
        obs.langfuse_client().flush()
        spans = list(exporter.get_finished_spans())
        assert {f'{s.context.trace_id:032x}' for s in spans} == {root.trace_id}
        batches = [s for s in spans if s.name == 'workspace-report-batch']
        assert len(batches) == 3
        assert {f'{s.parent.span_id:016x}' for s in batches} == {worker_context['parent_span_id']}
        generations = [s for s in spans if s.name == 'generation']
        assert {s.parent.span_id for s in generations} == {s.context.span_id for s in batches}
        usages = [json.loads(s.attributes['langfuse.observation.usage_details']) for s in generations]
        assert sorted(u['input'] for u in usages) == [90, 130, 170]
        assert all(u['input_cached_tokens'] == 10 and u['output'] == 5 for u in usages)
        assert 'PRIVATE' not in json.dumps([dict(s.attributes) for s in spans])
    finally:
        obs.shutdown_langfuse()


def test_job_request_retry_failure_and_success_keep_trace_identity(client, monkeypatch, tmp_path):
    uploaded = indexed_document(client, monkeypatch, [(1, 'PRIVATE spricka')], [extracted_page(1)])
    output = tmp_path / 'trace.jsonl'
    monkeypatch.setenv('WORKSPACE_TRACE_FILE', str(output))
    response = client.post('/api/v1/buildings/demo-building/analysis-jobs',
        json={'type': 'report', 'versionIds': [uploaded['versionId']]})
    trace_id = response.headers['x-trace-id']
    assert response.json()['traceId'] == trace_id
    job_id = response.json()['jobId']
    monkeypatch.delenv('OPENAI_API_KEY')
    work(client)
    failed = client.get('/api/v1/jobs/' + job_id).json()
    assert failed['status'] == 'failed'
    assert failed['result']['traceId'] == trace_id
    fake_cloud(monkeypatch)
    assert client.post('/api/v1/jobs/' + job_id + '/retry').status_code == 200
    work(client)
    saved = client.get('/api/v1/jobs/' + job_id).json()
    assert saved['status'] == 'succeeded'
    assert saved['result']['traceId'] == trace_id
    assert [a['attempt'] for a in saved['result']['traceAttempts']] == [1, 2]
    records = [json.loads(line) for line in output.read_text().splitlines()]
    assert {r['trace_id'] for r in records} == {trace_id}
    workers = [r for r in records if r['metadata']['workflow'] == 'report-analysis']
    assert [r['metadata']['status'] for r in workers] == ['failed', 'completed']
    assert any(s['name'] == 'persist' for s in workers[-1]['spans'])
    assert all(r['cost'] is None for r in records)
    assert 'PRIVATE' not in output.read_text()


def test_drawing_responses_usage_and_incomplete_result(monkeypatch, tmp_path):
    from workspace.analysis.drawing import drawing_definition
    source = tmp_path / 'drawing.pdf'
    source.write_bytes(pdf())
    client = FakeOpenAI()
    response = client.parse(text_format=schemas.DrawingReadout)
    response.usage = {'input_tokens': 100, 'output_tokens': 20, 'total_tokens': 120,
                      'input_tokens_details': {'cached_tokens': 40}}
    client.responses.parse = lambda **kwargs: response
    with obs.RequestTrace(workflow='drawing-to-model') as trace:
        drawing_definition(source, 'v', 1, {}, .05, client=client, trace=trace)
    assert trace.record['usage'] == {'input': 60, 'input_cached_tokens': 40, 'output': 20, 'total': 120}
    assert trace.record['cost'] is None
    response.status = 'incomplete'
    with pytest.raises(ValueError):
        drawing_definition(source, 'v', 1, {}, .05, client=client)


def test_readback_does_not_treat_trace_zero_as_known_generation_cost(monkeypatch):
    remote = SimpleNamespace(meta=SimpleNamespace(cursor=None), data=[SimpleNamespace(
        type='GENERATION', id='b'*16, usage_details={}, cost_details={})])
    monkeypatch.setattr(obs, 'langfuse_client', lambda: SimpleNamespace(
        api=SimpleNamespace(observations=SimpleNamespace(get_many=lambda **kwargs: remote)),
        get_trace_url=lambda **kwargs: 'https://langfuse.invalid/trace'))
    report = obs.verify_trace('a'*32)
    assert report['generations'][0] == {'observation_id': 'b'*16, 'usage': None, 'cost': None, 'cost_known': False}
    remote.data[0].cost_details = {'total': 0}
    assert obs.verify_trace('a'*32)['generations'][0]['cost_known'] is True


def test_scores_can_target_distinct_job_attempts(monkeypatch):
    scores = []
    monkeypatch.setattr(obs, 'langfuse_client', lambda: SimpleNamespace(create_score=lambda **kw: scores.append(kw)))
    obs.score_trace('a'*32, correctness=1, observation_id='b'*16)
    obs.score_trace('a'*32, correctness=0, observation_id='c'*16)
    assert scores[0]['score_id'] != scores[1]['score_id']
    assert scores[0]['observation_id'] == 'b'*16
    with pytest.raises(ValueError):
        obs.score_trace('a'*32, correctness=1, observation_id='PRIVATE')
