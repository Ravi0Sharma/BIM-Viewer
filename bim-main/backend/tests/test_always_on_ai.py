"""AI is the only provider path; no mode flag or silent local analysis."""
import pytest

from helpers import stored_model
from test_issue_chat import ask


@pytest.mark.parametrize('legacy_mode', [None, 'sources', 'openai', 'invalid'])
def test_chat_uses_ai_regardless_of_legacy_mode(client, monkeypatch, legacy_mode):
    import openai
    from helpers import FakeOpenAI
    calls = []

    def provider(**kwargs):
        calls.append(kwargs)
        return FakeOpenAI(**kwargs)

    if legacy_mode is None:
        monkeypatch.delenv('WORKSPACE_AI_MODE', raising=False)
    else:
        monkeypatch.setenv('WORKSPACE_AI_MODE', legacy_mode)
    monkeypatch.setattr(openai, 'OpenAI', provider)
    _, version = stored_model(client)
    answer, _ = ask(client, 'Brandvägg', versionIds=[version])
    assert answer['status'] == 'completed' and answer['mode'] == 'openai'
    assert len(calls) == 1
    capabilities = client.get('/api/v1/capabilities').json()
    assert 'aiMode' not in capabilities
    assert capabilities['reportAnalysis'] == 'openai-structured-review'


def test_missing_key_is_a_chat_error_and_retry_works_after_configuration(client, monkeypatch):
    _, version = stored_model(client)
    monkeypatch.delenv('OPENAI_API_KEY')
    answer, stream = ask(client, 'Brandvägg', versionIds=[version])
    assert answer['status'] == 'failed' and answer['content'] == ''
    assert 'OPENAI_API_KEY' in answer['error'] and 'event: error' in stream
    monkeypatch.setenv('OPENAI_API_KEY', 'synthetic-fake-key')
    retried, _ = ask(client, 'Brandvägg', versionIds=[version])
    assert retried['status'] == 'completed' and retried['mode'] == 'openai'


def test_drawing_missing_key_does_not_trace_pdf_vectors(tmp_path, monkeypatch):
    import pymupdf as fitz
    from workspace.analysis.drawing import drawing_definition
    monkeypatch.delenv('OPENAI_API_KEY', raising=False)
    path = tmp_path / 'plan.pdf'
    with fitz.open() as pdf:
        page = pdf.new_page()
        page.draw_rect(fitz.Rect(50, 50, 250, 200))
        pdf.save(path)
    with pytest.raises(RuntimeError, match='OPENAI_API_KEY'):
        drawing_definition(path, 'source', 1, {}, .05)
