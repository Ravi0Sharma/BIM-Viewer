from types import SimpleNamespace
import json
import threading

import pytest

from workspace.analysis.schemas import Findings
from workspace.analysis.schemas import Finding
from workspace.analysis.report import analyze_report
from workspace.analysis.drawing import drawing_definition
from workspace.analysis.drawing import build_drawing_preview
from workspace.analysis.schemas import DrawingDefinition


class FakeResponses:
    def __init__(self, parsed):
        self.parsed = parsed
        self.calls = []

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(output_parsed=self.parsed(kwargs) if callable(self.parsed) else self.parsed)


def submitted_blocks(kwargs):
    return json.loads(kwargs['input'][0]['content'][0]['text'])


def test_report_requires_literal_source_evidence():
    source = {'excerpt': 'Spricka i vägg vid rum 12.', 'versionId': 'v1', 'page': 2}
    responses = FakeResponses(Findings(findings=[Finding(sourceIndex=1, quote='Spricka i vägg', title='Spricka', description='Granska sprickan.')]))
    result = analyze_report([source], SimpleNamespace(responses=responses))
    assert result['findings'][0]['sources'][0]['versionId'] == 'v1'
    assert result['findings'][0]['location'] is None
    assert result['reviewedCharacters'] == [len(source['excerpt'])]
    responses.parsed = Findings(findings=[Finding(sourceIndex=1, quote='Dold ledning saknas', title='Fel', description='Fel')])
    with pytest.raises(ValueError, match='beläggas'):
        analyze_report([source], SimpleNamespace(responses=responses))


def test_report_batches_cover_all_sources_and_long_block_tails():
    sources = [{'excerpt': 'x' * 1801, 'versionId': f'v{i}', 'page': 1} for i in range(41)]
    responses = FakeResponses(Findings(findings=[]))
    result = analyze_report(sources, SimpleNamespace(responses=responses))
    batches = [submitted_blocks(call) for call in responses.calls]
    assert len(batches) == 3
    assert all(0 < len(batch) <= 40 for batch in batches)
    assert sum(len(batch) for batch in batches) == 82
    assert all(0 < len(block['text']) <= 1800 for batch in batches for block in batch)
    assert result == {'findings': [], 'reviewedCharacters': [1801] * 41,
                      'findingsTruncated': False, 'batches': {'total': 3, 'completed': 3}}


def test_report_analyzes_quote_after_long_source_prefix():
    source = {'excerpt': 'x' * 1800 + ' Spricka dold i bortklippt text.', 'versionId': 'v1', 'page': 1}
    def late_finding(kwargs):
        findings = [Finding(sourceIndex=block['sourceIndex'], quote='Spricka dold', title='Spricka',
                            description='Kontrollera') for block in submitted_blocks(kwargs)
                    if 'Spricka dold' in block['text']]
        return Findings(findings=findings)
    responses = FakeResponses(late_finding)
    result = analyze_report([source], SimpleNamespace(responses=responses))
    assert result['findings'][0]['sources'][0]['excerpt'] == 'Spricka dold'
    assert result['reviewedCharacters'] == [len(source['excerpt'])]


def test_long_source_segments_preserve_all_text_with_documented_overlap():
    text = ''.join(chr(0x4000 + index) for index in range(5000))
    responses = FakeResponses(Findings(findings=[]))
    result = analyze_report([{'excerpt': text}], SimpleNamespace(responses=responses))
    segments = [block['text'] for block in submitted_blocks(responses.calls[0])]
    assert len(segments) == 3
    assert all(segments[index - 1][-200:] == segments[index][:200] for index in range(1, len(segments)))
    assert segments[0] + ''.join(segment[200:] for segment in segments[1:]) == text
    assert result['reviewedCharacters'] == [5000]


def test_report_rejects_quote_found_only_in_another_segment_of_same_source():
    source = {'excerpt': 'x' * 1800 + ' Spricka dold i senare segment.', 'versionId': 'v1', 'page': 1}
    responses = FakeResponses(Findings(findings=[Finding(sourceIndex=1, quote='Spricka dold',
        title='Spricka', description='Kontrollera')]))
    with pytest.raises(ValueError, match='beläggas'):
        analyze_report([source], SimpleNamespace(responses=responses))


def test_report_rejects_source_index_belonging_to_another_batch():
    sources = [{'excerpt': 'Spricka', 'versionId': f'v{i}', 'page': 1} for i in range(41)]
    def wrong_reference(kwargs):
        if len(submitted_blocks(kwargs)) == 1:
            return Findings(findings=[Finding(sourceIndex=40, quote='Spricka', title='Fel', description='Fel')])
        return Findings(findings=[])
    with pytest.raises(ValueError, match='okänd källa'):
        analyze_report(sources, SimpleNamespace(responses=FakeResponses(wrong_reference)))


def test_empty_report_does_not_call_provider():
    responses = FakeResponses(Findings(findings=[]))
    result = analyze_report([], SimpleNamespace(responses=responses))
    assert result == {'findings': [], 'reviewedCharacters': [], 'findingsTruncated': False,
                      'batches': {'total': 0, 'completed': 0}}
    assert responses.calls == []


def test_report_finding_cap_is_explicit():
    quotes = [f'Spricka {i:02}' for i in range(51)]
    responses = FakeResponses(Findings(findings=[Finding(sourceIndex=1, quote=quote,
        title=quote, description='Kontrollera') for quote in quotes]))
    result = analyze_report([{'excerpt': '\n'.join(quotes)}], SimpleNamespace(responses=responses))
    assert len(result['findings']) == 50
    assert result['findingsTruncated'] is True


def test_report_can_return_more_than_fifty_findings_across_batches():
    sources = [{'excerpt': f'Spricka {i:02}', 'versionId': 'v', 'indexGenerationId': 'g', 'page': i + 1}
               for i in range(81)]
    def findings_for_batch(kwargs):
        return Findings(findings=[Finding(sourceIndex=block['sourceIndex'], quote=block['text'],
            title=block['text'], description='Kontrollera') for block in submitted_blocks(kwargs)])
    result = analyze_report(sources, SimpleNamespace(responses=FakeResponses(findings_for_batch)))
    assert len(result['findings']) == 81
    assert result['findingsTruncated'] is False


def test_report_limits_concurrent_provider_calls_and_reports_progress_on_caller_thread():
    lock, release, initial_wave = threading.Lock(), threading.Event(), threading.Event()
    state = {'active': 0, 'peak': 0, 'calls': 0}
    outcomes, progress_calls = [], []
    def respond(kwargs):
        with lock:
            state['active'] += 1
            state['peak'] = max(state['peak'], state['active'])
            state['calls'] += 1
            if state['active'] == 3:
                initial_wave.set()
        try:
            assert release.wait(5), 'Concurrent calls did not reach the configured wave'
            return Findings(findings=[])
        finally:
            with lock:
                state['active'] -= 1
    def run():
        try:
            outcomes.append(analyze_report([{'excerpt': f'Block {i}'} for i in range(161)],
                SimpleNamespace(responses=FakeResponses(respond)),
                progress=lambda done, total: progress_calls.append((done, total, threading.get_ident()))))
        except Exception as error:
            outcomes.append(error)
    caller = threading.Thread(target=run)
    caller.start()
    try:
        assert initial_wave.wait(5), 'Expected three concurrent provider calls'
        assert state['calls'] == state['peak'] == 3
    finally:
        release.set()
        caller.join(10)
    assert not caller.is_alive()
    assert len(outcomes) == 1 and isinstance(outcomes[0], dict), outcomes
    assert state['calls'] == 5 and state['peak'] == 3
    assert progress_calls[0][:2] == (0, 5)
    assert progress_calls[-1][:2] == (5, 5)
    assert all(thread_id == caller.ident for _, _, thread_id in progress_calls)


def test_report_cancellation_stops_refilling_provider_batches():
    responses = FakeResponses(Findings(findings=[]))
    def progress(done, total):
        if done:
            raise RuntimeError('Cancelled by caller')
    with pytest.raises(RuntimeError, match='Cancelled by caller'):
        analyze_report([{'excerpt': f'Block {i}'} for i in range(241)],
                       SimpleNamespace(responses=responses), progress=progress)
    assert 1 <= len(responses.calls) <= 3


def test_duplicate_quotes_deduplicate_in_input_order_without_merging_pages():
    second_finished = threading.Event()
    sources = [{'excerpt': f'{i}: Spricka vägg', 'versionId': 'v', 'indexGenerationId': 'g',
                'page': 2 if i == 80 else 1, 'chunkId': str(i)} for i in range(81)]
    def findings_for_batch(kwargs):
        text = submitted_blocks(kwargs)[0]['text']
        index = int(text.split(':')[0])
        if index == 0:
            assert second_finished.wait(5)
        elif index == 40:
            second_finished.set()
        return Findings(findings=[Finding(sourceIndex=1, quote='Spricka vägg' if index == 0 else 'SPRICKA   VÄGG',
            title='Spricka', description='Kontrollera')])
    result = analyze_report(sources, SimpleNamespace(responses=FakeResponses(findings_for_batch)))
    assert [finding['sources'][0]['chunkId'] for finding in result['findings']] == ['0', '80']
    assert [finding['sources'][0]['page'] for finding in result['findings']] == [1, 2]


def test_dedup_keeps_distinct_findings_and_generations_for_same_quote():
    def findings_for_sources(kwargs):
        return Findings(findings=[Finding(sourceIndex=block['sourceIndex'], quote='Spricka',
            title=title, description='Kontrollera') for block in submitted_blocks(kwargs)
            for title in ('Spricka vid dörr', 'Spricka vid fönster')])
    sources = [{'excerpt': 'Spricka', 'versionId': 'v', 'indexGenerationId': generation, 'page': 1}
               for generation in ('g1', 'g2')]
    result = analyze_report(sources, SimpleNamespace(responses=FakeResponses(findings_for_sources)))
    assert len(result['findings']) == 4
    assert {(finding['sources'][0]['indexGenerationId'], finding['title']) for finding in result['findings']} == {
        (generation, title) for generation in ('g1', 'g2') for title in ('Spricka vid dörr', 'Spricka vid fönster')}


@pytest.mark.parametrize('status', ['incomplete', 'failed'])
def test_report_rejects_unfinished_provider_response_even_with_parsed_findings(status):
    responses = SimpleNamespace(parse=lambda **kwargs: SimpleNamespace(
        status=status, output_parsed=Findings(findings=[])))
    with pytest.raises(ValueError, match='validerbart'):
        analyze_report([{'excerpt': 'Rapporttext'}], SimpleNamespace(responses=responses))


def test_drawing_proof_uses_actual_pdf_vectors_and_known_scale(tmp_path, monkeypatch):
    import fitz
    monkeypatch.setenv('WORKSPACE_AI_MODE', 'sources')
    path = tmp_path / 'plan.pdf'
    with fitz.open() as pdf:
        page = pdf.new_page(width=400, height=300)
        page.draw_rect(fitz.Rect(50, 50, 250, 200))
        pdf.save(path)
    definition = drawing_definition(path, 'source-A', 1, {}, .05, 3)
    assert definition['method'] == 'pdf-vector-trace'
    assert len(definition['segments']) == 4
    manifest = build_drawing_preview(definition, tmp_path / 'preview')
    assert manifest['provisional'] is True
    assert manifest['sourceVersionId'] == 'source-A'
    mesh = json.loads((tmp_path / 'preview' / manifest['artifactPath']).read_text())
    assert len(mesh['objects']) == 4
    assert max(mesh['objects'][0]['positions'][1::3]) == 3
    assert abs(mesh['bounds'][3] - mesh['bounds'][0] - 10.15) < .001


def test_invalid_generated_geometry_cannot_be_published():
    with pytest.raises(ValueError):
        DrawingDefinition(versionId='a', page=1, width=300, height=300,
                          metresPerPoint=.1, heightMetres=3, method='pdf-vector-trace', observations=[],
                          segments=[{'start':[0, 0], 'end':[400, 0], 'widthMetres':.15}]).checked()
