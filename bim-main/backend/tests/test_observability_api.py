import json
from types import SimpleNamespace

import pytest

from helpers import stored_model
from test_visual_chat import capture, conversation, mock_provider, payload
from test_issue_chat import stream_event


def test_enabled_broken_export_keeps_cached_answer_and_trace_header(client, monkeypatch, tmp_path):
    from workspace.core import observability as observability
    monkeypatch.setenv('WORKSPACE_TRACE_LANGFUSE', '0')
    output = tmp_path / 'traces.jsonl'
    monkeypatch.setenv('WORKSPACE_TRACE_FILE', str(output))
    path = conversation(client) + '/stream'
    body = {'message': 'saknat underlag', 'requestId': 'export-failure', 'versionIds': []}
    first = client.post(path, json=body)
    def broken_export():
        raise RuntimeError('PRIVATE SDK HEADERS')
    monkeypatch.setenv('WORKSPACE_TRACE_LANGFUSE', '1')
    monkeypatch.setattr(observability, 'langfuse_client', broken_export)
    replay = client.post(path, json=body)
    assert stream_event(first.text, 'done') == stream_event(replay.text, 'done')
    traces = [json.loads(line) for line in output.read_text().splitlines()]
    assert first.headers['x-trace-id'] == traces[0]['trace_id']
    assert replay.headers['x-trace-id'] == traces[1]['trace_id']
    assert traces[0]['trace_id'] != traces[1]['trace_id']
    assert traces[1]['metadata']['cached'] is True
    assert traces[1]['usage'] is None
    assert not any(span['name'] == 'generation' for span in traces[1]['spans'])
    assert 'PRIVATE' not in output.read_text()


@pytest.mark.parametrize('failure', ['create', 'stream'])
def test_provider_failure_marks_failed_generation_and_keeps_usage_unknown(client, monkeypatch, tmp_path, failure):
    import openai
    _, version = stored_model(client)
    visual = capture(client, payload(client, [version]))
    mock_provider(monkeypatch)
    monkeypatch.delenv('WORKSPACE_TRACE_LANGFUSE', raising=False)
    output = tmp_path / 'trace.jsonl'
    monkeypatch.setenv('WORKSPACE_TRACE_FILE', str(output))
    class BrokenStream:
        def __iter__(self):
            yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content='provider partial'), finish_reason=None)])
            raise TimeoutError('private-provider-body')
        def close(self):
            pass
    def create(**kwargs):
        if failure == 'create':
            raise TimeoutError('private-provider-body')
        return BrokenStream()
    monkeypatch.setattr(openai, 'OpenAI', lambda **kwargs: SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create))))
    response = client.post(conversation(client) + '/stream', json={
        'message': 'Vad ser du?', 'requestId': 'failure', 'versionIds': [version], 'visualContextId': visual['id']})
    assert stream_event(response.text, 'done')['message']['status'] == 'failed'
    trace = json.loads(output.read_text())
    assert trace['metadata']['status'] == 'failed'
    assert next(span for span in trace['spans'] if span['name'] == 'generation')['status'] == 'failed'
    assert trace['usage'] is None and trace['cost'] is None
    assert 'user_first_token' not in trace['marks_ms']
    assert ('provider_first_token' in trace['marks_ms']) == (failure == 'stream')
    assert 'private-provider-body' not in output.read_text()


def test_generation_span_excludes_validation_and_prices_reported_usage(client, monkeypatch, tmp_path):
    _, version = stored_model(client)
    visual = capture(client, payload(client, [version]))
    mock_provider(monkeypatch)
    monkeypatch.delenv('WORKSPACE_TRACE_LANGFUSE', raising=False)
    monkeypatch.setenv('CHAT_MODEL', 'fixture-model')
    monkeypatch.setenv('WORKSPACE_TRACE_PRICE_MODEL', 'fixture-model')
    monkeypatch.setenv('WORKSPACE_TRACE_PRICE_VERSION', 'fixture-2026')
    monkeypatch.setenv('WORKSPACE_TRACE_PRICE_INPUT_USD_PER_MILLION', '2')
    monkeypatch.setenv('WORKSPACE_TRACE_PRICE_OUTPUT_USD_PER_MILLION', '4')
    output = tmp_path / 'trace.jsonl'
    monkeypatch.setenv('WORKSPACE_TRACE_FILE', str(output))
    response = client.post(conversation(client) + '/stream', json={
        'message': 'Vad ser du?', 'requestId': 'success', 'versionIds': [version], 'visualContextId': visual['id']})
    assert stream_event(response.text, 'done')['message']['status'] == 'completed'
    trace = json.loads(output.read_text())
    generation = next(span for span in trace['spans'] if span['name'] == 'generation')
    validation = next(span for span in trace['spans'] if span['name'] == 'citation-validation')
    assert generation['start_ms'] + generation['duration_ms'] <= validation['start_ms'] + .001
    assert trace['cost']['total'] == pytest.approx(.000116)
    assert trace['marks_ms']['provider_first_token'] <= trace['marks_ms']['user_first_token']
