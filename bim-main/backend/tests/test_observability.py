import json
import sys
from types import SimpleNamespace

import pytest

from workspace.core.observability import RequestTrace
from workspace.core import observability as observability


@pytest.fixture(autouse=True)
def tracing_environment(monkeypatch, isolate_trace_exports):
    monkeypatch.delenv('WORKSPACE_TRACE_LANGFUSE', raising=False)
    monkeypatch.delenv('WORKSPACE_TRACE_FILE', raising=False)
    monkeypatch.setattr(observability, '_client', None)
    monkeypatch.setattr(observability, '_tracer_provider', None)


def enable_langfuse(monkeypatch):
    monkeypatch.setenv('WORKSPACE_TRACE_LANGFUSE', '1')
    monkeypatch.setenv('LANGFUSE_PUBLIC_KEY', 'pk-lf-fixture')
    monkeypatch.setenv('LANGFUSE_SECRET_KEY', 'sk-lf-fixture')
    monkeypatch.setenv('LANGFUSE_BASE_URL', 'https://langfuse.invalid')


def test_timings_keep_provider_and_user_wait_separate_and_usage_unknown(tmp_path, monkeypatch):
    current = [10.0]
    output = tmp_path / 'trace.jsonl'
    monkeypatch.setenv('WORKSPACE_TRACE_FILE', str(output))
    trace = RequestTrace(clock=lambda: current[0], request_id='request-secret', prompt='PRIVATE', image='PRIVATE')
    with trace.span('retrieval'):
        current[0] += .2
    with trace.span('generation'):
        current[0] += .3
        trace.mark('provider_first_token')
        current[0] += .4
    with trace.span('citation-validation'):
        current[0] += .1
    trace.mark('user_first_token')
    current[0] += .1
    record = trace.finish('completed')
    assert record['marks_ms'] == {'provider_first_token': 500, 'user_first_token': 1000}
    assert record['total_ms'] == 1100
    assert [span['duration_ms'] for span in record['spans']] == [200, 700, 100]
    assert record['usage'] is None and record['cost'] is None
    assert json.loads(output.read_text()) == record
    assert 'PRIVATE' not in output.read_text() and 'request-secret' not in output.read_text()
    trace.finish('failed')
    assert len(output.read_text().splitlines()) == 1


def test_usage_retains_reported_zero_and_discards_unreported_fields():
    trace = RequestTrace()
    trace.record_usage(None)
    assert trace.record['usage'] is None
    trace.record_usage({'prompt_tokens': 100, 'completion_tokens': 0, 'api_key': 'PRIVATE'})
    assert trace.record['usage'] == {'input': 100, 'output': 0}
    trace.record_usage({'prompt_tokens': True, 'completion_tokens': -1, 'total_tokens': None})
    assert trace.record['usage'] == {'input': 100, 'output': 0}


def test_export_failures_preserve_result_and_hide_exception_contents(tmp_path, monkeypatch, caplog):
    enable_langfuse(monkeypatch)
    monkeypatch.setenv('WORKSPACE_TRACE_FILE', str(tmp_path / 'absent' / 'trace.jsonl'))
    def fail(**kwargs):
        raise RuntimeError('PRIVATE KEY OR PROMPT')
    monkeypatch.setitem(sys.modules, 'langfuse', SimpleNamespace(Langfuse=fail))
    trace = RequestTrace(api_key='PRIVATE KEY OR PROMPT')
    with pytest.raises(ValueError, match='application error'):
        with trace.span('generation'):
            raise ValueError('application error')
    result = trace.finish('failed')
    assert result['metadata']['status'] == 'failed'
    assert result['spans'][0]['status'] == 'failed'
    assert 'PRIVATE' not in caplog.text


def test_optional_langfuse_v4_observations_are_ended_with_safe_usage(monkeypatch):
    events = []
    class Observation:
        def start_observation(self, **kwargs):
            events.append(('start', kwargs))
            return Observation()
        def update(self, **kwargs):
            events.append(('update', kwargs))
        def end(self):
            events.append(('end', {}))
    enable_langfuse(monkeypatch)
    monkeypatch.setattr(observability, '_client', Observation())
    trace = RequestTrace(message_id='private-id', prompt='PRIVATE', route='openai', model_id='fixture-model')
    with trace.span('generation'):
        trace.record_usage(SimpleNamespace(prompt_tokens=10, completion_tokens=5, total_tokens=15))
    trace.finish()
    assert events[1] == ('start', {'name': 'generation', 'as_type': 'generation', 'model': 'fixture-model'})
    assert ('update', {'usage_details': {'input': 10, 'output': 5, 'total': 15}}) in events
    assert sum(event[0] == 'end' for event in events) == 2
    assert 'PRIVATE' not in json.dumps(events) and 'private-id' not in json.dumps(events)


def test_cost_requires_matching_explicit_price_version_and_actual_usage(monkeypatch):
    monkeypatch.setenv('WORKSPACE_TRACE_PRICE_MODEL', 'fixture-model')
    monkeypatch.setenv('WORKSPACE_TRACE_PRICE_VERSION', 'fixture-2026-10')
    monkeypatch.setenv('WORKSPACE_TRACE_PRICE_INPUT_USD_PER_MILLION', '2')
    monkeypatch.setenv('WORKSPACE_TRACE_PRICE_OUTPUT_USD_PER_MILLION', '4')
    trace = RequestTrace(model_id='fixture-model')
    assert trace.record['cost'] is None
    trace.record_usage({'prompt_tokens': 1000, 'completion_tokens': 500})
    assert trace.record['cost']['total'] == .004
    assert trace.record['cost']['pricing_version'] == 'fixture-2026-10'
    other = RequestTrace(model_id='another-model')
    other.record_usage({'prompt_tokens': 1000, 'completion_tokens': 500})
    assert other.record['cost'] is None
    missing = RequestTrace(model_id='fixture-model')
    missing.record_usage({'prompt_tokens': 1000})
    assert missing.record['cost'] is None
    monkeypatch.setenv('WORKSPACE_TRACE_PRICE_INPUT_USD_PER_MILLION', 'NaN')
    missing.record_usage({'prompt_tokens': 1000, 'completion_tokens': 500})
    assert missing.record['cost'] is None


def test_worker_parent_correlation_accepts_only_generated_trace_id():
    trace = RequestTrace(parent_trace_id='a' * 32)
    assert trace.record['metadata']['parent_trace_id'] == 'a' * 32
    assert 'parent_trace_id' not in RequestTrace(parent_trace_id='PRIVATE').record['metadata']


def test_disabled_tracing_never_loads_sdk_or_initializes_on_shutdown(monkeypatch):
    def fail(**kwargs):
        pytest.fail('Disabled tracing must not initialize the SDK')
    monkeypatch.setitem(sys.modules, 'langfuse', SimpleNamespace(Langfuse=fail))
    assert observability.langfuse_client() is None
    with RequestTrace().span('retrieval'):
        pass
    observability.shutdown_langfuse()


def test_observations_end_even_if_metadata_updates_fail(monkeypatch, caplog):
    enable_langfuse(monkeypatch)
    ended = []
    class Broken:
        def start_observation(self, **kwargs):
            return self
        def update(self, **kwargs):
            raise RuntimeError('PRIVATE')
        def end(self):
            ended.append(True)
        def shutdown(self):
            raise RuntimeError('PRIVATE')
    monkeypatch.setattr(observability, '_client', Broken())
    trace = RequestTrace()
    with trace.span('retrieval'):
        pass
    trace.finish()
    observability.shutdown_langfuse()
    assert len(ended) == 2 and observability._client is None
    assert 'PRIVATE' not in caplog.text


def test_reviewed_scores_validate_before_export_and_reuse_score_identity(monkeypatch):
    enable_langfuse(monkeypatch)
    scores = []
    monkeypatch.setattr(observability, '_client', SimpleNamespace(create_score=lambda **kw: scores.append(kw)))
    for value in (-1, 2, float('nan'), float('inf'), True, 'PRIVATE'):
        with pytest.raises(ValueError):
            observability.score_trace('a' * 32, correctness=value)
    with pytest.raises(ValueError):
        observability.score_trace('PRIVATE', correctness=1)
    with pytest.raises(ValueError):
        observability.score_trace('a' * 32)
    assert not scores
    observability.score_trace('a' * 32, correctness=1, source_support=0)
    observability.score_trace('a' * 32, correctness=.5)
    assert scores[0]['score_id'] == scores[2]['score_id']
    assert scores[0]['score_id'] != scores[1]['score_id']
    assert scores[0]['metadata'] == {'method': 'operator-reviewed'}


def test_real_sdk_exports_nested_spans_model_usage_timings_and_no_content(monkeypatch):
    langfuse = pytest.importorskip('langfuse')
    import httpx
    from opentelemetry import trace as otel_trace
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
    enable_langfuse(monkeypatch)
    exporter = InMemorySpanExporter()
    sdk_class = langfuse.Langfuse
    global_provider = otel_trace.get_tracer_provider()
    def create(**kwargs):
        return sdk_class(public_key='pk-lf-real-sdk-test', secret_key='sk-lf-fixture',
            base_url='https://langfuse.invalid', span_exporter=exporter, **kwargs,
            httpx_client=httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json={}))))
    monkeypatch.setattr(langfuse, 'Langfuse', create)
    client = observability.langfuse_client()
    assert observability.langfuse_client() is client
    provider = observability._tracer_provider
    assert provider is not global_provider and otel_trace.get_tracer_provider() is global_provider
    with provider.get_tracer('unrelated-library').start_as_current_span('PRIVATE-UNRELATED-SPAN'):
        pass
    trace = RequestTrace(request_id='PRIVATE-ID', prompt='PRIVATE-PROMPT', image='PRIVATE-IMAGE', model_id='fixture-model')
    with trace.span('retrieval'):
        pass
    with trace.span('generation'):
        trace.mark('provider_first_token')
        trace.record_usage({'prompt_tokens': 42, 'completion_tokens': 8, 'total_tokens': 50})
    trace.mark('user_first_token')
    trace.finish('incomplete')
    client.flush()
    spans = {span.name: span for span in exporter.get_finished_spans()}
    assert set(spans) == {'workspace-chat', 'retrieval', 'generation'}
    root = spans['workspace-chat']
    assert f'{root.context.trace_id:032x}' == trace.trace_id
    assert spans['generation'].parent.span_id == root.context.span_id
    assert spans['retrieval'].parent.span_id == root.context.span_id
    serialized = json.dumps({name: dict(span.attributes) for name, span in spans.items()})
    assert 'fixture-model' in serialized
    assert 'PRIVATE' not in serialized and 'sk-lf-fixture' not in serialized
    generation = spans['generation'].attributes
    assert json.loads(generation['langfuse.observation.usage_details']) == {'input': 42, 'output': 8, 'total': 50}
    assert 'langfuse.observation.completion_start_time' in generation
    assert root.attributes['langfuse.observation.level'] == 'WARNING'
    assert json.loads(root.attributes['langfuse.observation.metadata.marks_ms'])['user_first_token'] >= 0
    observability.shutdown_langfuse()
    assert observability._client is None and observability._tracer_provider is None


def test_cached_input_uses_exclusive_buckets_and_requires_its_own_rate(monkeypatch):
    monkeypatch.setenv('WORKSPACE_TRACE_PRICE_MODEL', 'fixture-model')
    monkeypatch.setenv('WORKSPACE_TRACE_PRICE_VERSION', 'fixture-2026')
    monkeypatch.setenv('WORKSPACE_TRACE_PRICE_INPUT_USD_PER_MILLION', '2')
    monkeypatch.setenv('WORKSPACE_TRACE_PRICE_OUTPUT_USD_PER_MILLION', '4')
    monkeypatch.delenv('WORKSPACE_TRACE_PRICE_CACHED_INPUT_USD_PER_MILLION', raising=False)
    trace = RequestTrace(model_id='fixture-model')
    usage = {'prompt_tokens': 1000, 'completion_tokens': 500, 'total_tokens': 1500,
             'prompt_tokens_details': {'cached_tokens': 800, 'PRIVATE': 'PRIVATE'}}
    trace.record_usage(usage)
    assert trace.record['usage'] == {'input': 200, 'input_cached_tokens': 800, 'output': 500, 'total': 1500}
    assert trace.record['cost'] is None
    monkeypatch.setenv('WORKSPACE_TRACE_PRICE_CACHED_INPUT_USD_PER_MILLION', '.5')
    trace.record_usage(usage)
    assert trace.record['cost']['total'] == pytest.approx(.0028)
    assert 'PRIVATE' not in json.dumps(trace.finish())


def test_operator_cli_checks_authentication_and_drains_queue(monkeypatch, capsys):
    enable_langfuse(monkeypatch)
    calls = []
    monkeypatch.setattr(observability, '_client', SimpleNamespace(auth_check=lambda: True,
        shutdown=lambda: calls.append('shutdown')))
    monkeypatch.setattr(sys, 'argv', ['observability', 'check'])
    assert observability.main() == 0
    assert 'authentication OK' in capsys.readouterr().out
    assert calls == ['shutdown']


def test_operator_cli_reports_failure_without_sdk_error_text(monkeypatch, capsys):
    enable_langfuse(monkeypatch)
    def fail():
        raise RuntimeError('PRIVATE KEY OR HEADERS')
    monkeypatch.setattr(observability, '_client', SimpleNamespace(auth_check=fail, shutdown=lambda: None))
    monkeypatch.setattr(sys, 'argv', ['observability', 'check'])
    assert observability.main() == 1
    assert 'PRIVATE' not in capsys.readouterr().out


def test_worker_records_completion_with_chat_parent(tmp_path, monkeypatch):
    from workspace.analysis import model_jobs as model_analysis_jobs
    from workspace.core.db import Building
    from workspace.core.db import Database
    from workspace.core.db import Job
    from workspace.jobs.queue import claim

    output = tmp_path / 'worker-traces.jsonl'
    monkeypatch.setenv('WORKSPACE_TRACE_FILE', str(output))
    database = Database('sqlite:///:memory:', tmp_path)
    database.migrate()
    with database.transaction() as session:
        session.add(Building(id='b', name='Synthetic', levels=[]))
        session.flush()
        job = Job(building_id='b', type='model-analysis', payload={'traceId': 'a' * 32})
        session.add(job)
        session.flush()
        job_id = job.id
    claimed_id, token = claim(database)
    assert claimed_id == job_id
    monkeypatch.setattr(model_analysis_jobs, '_process_model_analysis', lambda *args: 'synthetic-result')
    assert model_analysis_jobs.process_model_analysis(database, job_id, token) == 'synthetic-result'
    trace = json.loads(output.read_text())
    assert trace['metadata']['parent_trace_id'] == 'a' * 32
    assert trace['metadata']['workflow'] == 'model-analysis'
    assert trace['metadata']['status'] == 'completed'
    assert trace['spans'][0]['name'] == 'tool'
    database.engine.dispose()
