"""Durable report receipts describe submitted text, including absent evidence."""
from copy import deepcopy
import json
from types import SimpleNamespace

from workspace.cli import processing as processing
from workspace.core.db import Generation
from workspace.core.db import Version
from workspace.jobs.queue import claim
from workspace.analysis.jobs import process_analysis
from workspace.jobs.runner import process_next
from workspace.jobs.indexing import process_version
from test_intelligence import FakeResponses
from helpers import upload, work
from workspace.analysis import provider as analysis_provider
from workspace.analysis import schemas as analysis_schemas


def extracted_page(number, source='native'):
    return {'page': number, 'width': 500, 'height': 600,
            'textStatus': 'no-text' if source == 'none' else 'ready',
            'textSource': source,
            'ocr': {'status': 'unavailable' if source == 'none' else 'ready' if source == 'ocr' else 'not-needed'}}


def indexed_document(client, monkeypatch, chunks, pages):
    output = {'pages': pages, 'chunks': chunks}
    monkeypatch.setattr(processing, 'run_bounded', lambda *args: deepcopy(output))
    uploaded = upload(client)
    work(client)
    return uploaded


def queue_report(client, version_ids):
    response = client.post('/api/v1/buildings/demo-building/analysis-jobs',
                           json={'type': 'report', 'versionIds': version_ids})
    assert response.status_code == 202, response.text
    return response.json()


def fake_cloud(monkeypatch, parsed=None):
    responses = FakeResponses(parsed or analysis_schemas.Findings(findings=[]))
    monkeypatch.setattr(analysis_provider, 'cloud_enabled', lambda: True)
    monkeypatch.setattr(analysis_provider, '_client', lambda: SimpleNamespace(responses=responses))
    return responses


def test_cloud_receipt_covers_long_reports_and_preserves_no_text_pages_with_zero_findings(client, monkeypatch):
    first_chunks = [(1, 'x' * 1901)] + [(page, f'Block {page}') for page in range(2, 42)]
    first = indexed_document(client, monkeypatch, first_chunks,
        [extracted_page(page, 'ocr' if page == 2 else 'none' if page == 42 else 'native')
         for page in range(1, 43)])
    second = indexed_document(client, monkeypatch, [(1, 'Entire later document omitted')], [extracted_page(1)])
    responses = fake_cloud(monkeypatch)
    job = queue_report(client, [first['versionId'], second['versionId']])
    work(client)
    saved = client.get('/api/v1/jobs/' + job['id']).json()
    assert saved['status'] == 'succeeded'
    assert saved['result']['proposalIds'] == []
    receipt = saved['result']['reportAnalysis']
    coverage = receipt['coverage']
    assert receipt['method'] == 'openai-structured-review'
    assert receipt['findingsTruncated'] is False
    assert receipt['limits']['maxBlocks'] is None
    assert receipt['limits']['maxCharactersPerBlock'] is None
    assert receipt['limits']['maxCharactersPerSegment'] == 1800
    assert receipt['limits']['maxBlocksPerBatch'] == 40
    assert receipt['limits']['maxConcurrentBatches'] == 3
    assert receipt['batches'] == {'total': 2, 'completed': 2}
    assert receipt['limitations']
    assert coverage['totalBlocks'] == 42
    assert coverage['reviewedBlocks'] == 42
    assert coverage['omittedBlocks'] == 0
    assert coverage['truncatedBlocks'] == 0
    sent = [json.loads(call['input'][0]['content'][0]['text']) for call in responses.calls]
    assert len(sent) == 2 and all(len(batch) <= 40 for batch in sent)
    assert coverage['reviewedCharacters'] == coverage['totalCharacters']
    assert coverage['totalCharacters'] == sum(len(text) for _, text in first_chunks) + len('Entire later document omitted')
    assert coverage['omittedCharacters'] == coverage['totalCharacters'] - coverage['reviewedCharacters']
    assert coverage['complete'] is False
    a, b = coverage['documents']
    assert a['versionId'] == first['versionId'] and a['totalPages'] == 42
    assert a['pages'][0]['status'] == 'reviewed'
    assert a['pages'][0]['reviewedCharacters'] == 1901
    assert a['pages'][0]['blocks'][0]['reviewedExcerpt'] == 'x' * 1901
    assert a['pages'][0]['blocks'][0]['omittedPreview'] == ''
    assert a['pages'][0]['blocks'][0]['source']['excerpt'] == 'x' * 160
    assert a['pages'][1]['status'] == 'reviewed'
    assert a['pages'][1]['textSource'] == 'ocr'
    assert a['pages'][1]['source']['textSource'] == 'ocr'
    assert a['pages'][40]['status'] == 'reviewed'
    assert a['pages'][41]['status'] == 'no-text'
    assert a['pages'][41]['ocr']['status'] == 'unavailable'
    assert b['versionId'] == second['versionId']
    assert b['reviewedBlocks'] == 1 and b['pages'][0]['status'] == 'reviewed'
    assert b['pages'][0]['blocks'][0]['reviewedExcerpt'] == 'Entire later document omitted'
    assert b['pages'][0]['blocks'][0]['omittedPreview'] == ''
    workspace_jobs = client.get('/api/v1/buildings/demo-building/workspace').json()['jobs']
    listed_jobs = client.get('/api/v1/buildings/demo-building/jobs').json()
    for jobs in (workspace_jobs, listed_jobs):
        summary = next(item for item in jobs if item['id'] == job['id'])['result']['reportAnalysis']
        assert summary['detailsOmitted'] is True
        assert summary['coverage']['documents'] == []
        assert summary['coverage']['reviewedCharacters'] == coverage['reviewedCharacters']
        assert 'reviewedExcerpt' not in json.dumps(summary)
    # Summarizing polling responses must not mutate the saved detailed receipt.
    assert client.get('/api/v1/jobs/' + job['id']).json()['result']['reportAnalysis'] == receipt


def test_receipt_uses_queued_generation_extraction_after_reindex(client, monkeypatch):
    uploaded = indexed_document(client, monkeypatch, [(1, 'Native old text')],
                                 [extracted_page(1), extracted_page(2, 'none')])
    database = client.app.state.database
    with database.transaction() as session:
        old_generation = session.get(Version, uploaded['versionId']).generation_id
    job = queue_report(client, [uploaded['versionId']])
    reindex = client.post('/api/v1/document-versions/' + uploaded['versionId'] + '/reindex').json()
    analysis_claim = claim(database)
    reindex_claim = claim(database)
    assert analysis_claim[0] == job['id'] and reindex_claim[0] == reindex['jobId']
    monkeypatch.setattr(processing, 'run_bounded', lambda *args: {
        'pages': [extracted_page(1), extracted_page(2, 'ocr')],
        'chunks': [(1, 'New native text'), (2, 'New OCR content')]})
    process_version(database, *reindex_claim)
    fake_cloud(monkeypatch)
    process_analysis(database, *analysis_claim)
    coverage = client.get('/api/v1/jobs/' + job['id']).json()['result']['reportAnalysis']['coverage']
    assert coverage['documents'][0]['indexGenerationId'] == old_generation
    assert coverage['documents'][0]['pages'][1]['status'] == 'no-text'
    assert coverage['totalBlocks'] == 1 and coverage['complete'] is False
    with database.transaction() as session:
        assert session.get(Version, uploaded['versionId']).generation_id != old_generation


def test_missing_generation_page_metadata_does_not_claim_complete_review(client, monkeypatch):
    uploaded = indexed_document(client, monkeypatch, [(1, 'Old extracted text')], [extracted_page(1)])
    with client.app.state.database.transaction() as session:
        version = session.get(Version, uploaded['versionId'])
        generation = session.get(Generation, version.generation_id)
        generation.config = {key: value for key, value in generation.config.items() if key != 'pages'}
    fake_cloud(monkeypatch)
    job = queue_report(client, [uploaded['versionId']])
    work(client)
    receipt = client.get('/api/v1/jobs/' + job['id']).json()['result']['reportAnalysis']
    assert receipt['coverage']['reviewedBlocks'] == 1
    assert receipt['coverage']['complete'] is False
    assert receipt['limitations']


def test_local_keyword_receipt_exposes_finding_caps_without_claiming_ai_review(client, monkeypatch):
    text = '\n'.join(f'Brist {line}' for line in range(6))
    uploaded = indexed_document(client, monkeypatch, [(page, text) for page in range(1, 22)],
                                 [extracted_page(page) for page in range(1, 22)])
    job = queue_report(client, [uploaded['versionId']])
    work(client)
    result = client.get('/api/v1/jobs/' + job['id']).json()['result']
    receipt = result['reportAnalysis']
    assert len(result['proposalIds']) == 100
    assert receipt['method'] == 'local-keyword-review'
    assert receipt['findingsTruncated'] is True
    assert receipt['limits']['maxFindings'] == 100
    assert receipt['limits']['maxFindingsPerBlock'] == 5
    assert receipt['coverage']['reviewedCharacters'] == len(text) * 21
    assert receipt['coverage']['reviewedBlocks'] == 21
    assert receipt['limitations']


def test_all_indexed_text_receipt_retains_limits_with_zero_findings(client, monkeypatch):
    uploaded = indexed_document(client, monkeypatch, [(1, 'All available native text')], [extracted_page(1)])
    fake_cloud(monkeypatch)
    job = queue_report(client, [uploaded['versionId']])
    work(client)
    receipt = client.get('/api/v1/jobs/' + job['id']).json()['result']['reportAnalysis']
    assert receipt['coverage']['complete'] is True
    assert receipt['coverage']['omittedBlocks'] == 0
    assert receipt['coverage']['truncatedBlocks'] == 0
    assert receipt['coverage']['omittedCharacters'] == 0
    assert receipt['limitations']


def test_textless_report_persists_receipt_without_provider_call(client, monkeypatch):
    uploaded = indexed_document(client, monkeypatch, [], [extracted_page(1, 'none')])
    responses = fake_cloud(monkeypatch)
    job = queue_report(client, [uploaded['versionId']])
    work(client)
    saved = client.get('/api/v1/jobs/' + job['id']).json()
    assert saved['status'] == 'succeeded'
    assert saved['result']['proposalIds'] == []
    coverage = saved['result']['reportAnalysis']['coverage']
    assert coverage['complete'] is False
    assert coverage['totalCharacters'] == coverage['reviewedCharacters'] == 0
    assert coverage['totalBlocks'] == coverage['reviewedBlocks'] == 0
    assert coverage['documents'][0]['pages'][0]['status'] == 'no-text'
    assert responses.calls == []


def test_provider_failure_does_not_publish_success_receipt(client, monkeypatch):
    uploaded = indexed_document(client, monkeypatch, [(1, 'Brist')], [extracted_page(1)])
    fake_cloud(monkeypatch)
    def fail(**kwargs):
        raise RuntimeError('Provider unavailable')
    monkeypatch.setattr(analysis_provider, '_client', lambda: SimpleNamespace(responses=SimpleNamespace(parse=fail)))
    job = queue_report(client, [uploaded['versionId']])
    work(client)
    saved = client.get('/api/v1/jobs/' + job['id']).json()
    assert saved['status'] == 'failed'
    assert 'reportAnalysis' not in saved['result']
    assert saved['result']['reportProgress'] == {'completedBatches': 0, 'totalBatches': 1}
    assert client.get('/api/v1/analysis-jobs/' + job['id'] + '/proposals').json() == []


def test_failed_batch_publishes_no_partial_findings_and_retry_keeps_frozen_sources(client, monkeypatch):
    uploaded = indexed_document(client, monkeypatch,
        [(page, f'Brist {page}') for page in range(1, 42)],
        [extracted_page(page) for page in range(1, 42)])
    database = client.app.state.database
    with database.transaction() as session:
        original_generation = session.get(Version, uploaded['versionId']).generation_id
    responses = fake_cloud(monkeypatch)
    def findings_or_failure(kwargs):
        blocks = json.loads(kwargs['input'][0]['content'][0]['text'])
        if blocks[0]['text'] == 'Brist 41':
            raise RuntimeError('Second batch unavailable')
        return analysis_schemas.Findings(findings=[analysis_schemas.Finding(sourceIndex=block['sourceIndex'],
            quote=block['text'], title=block['text'], description='Kontrollera') for block in blocks])
    responses.parsed = findings_or_failure
    job = queue_report(client, [uploaded['versionId']])
    work(client)
    failed = client.get('/api/v1/jobs/' + job['id']).json()
    assert failed['status'] == 'failed'
    assert 'del 2 av 2' in failed['error']
    assert 'reportAnalysis' not in failed['result']
    assert failed['result']['reportProgress']['totalBatches'] == 2
    assert failed['result']['reportProgress']['completedBatches'] < 2
    assert client.get('/api/v1/analysis-jobs/' + job['id'] + '/proposals').json() == []
    monkeypatch.setattr(processing, 'run_bounded', lambda *args: {
        'pages': [extracted_page(1)], 'chunks': [(1, 'Different new index text')]})
    assert client.post('/api/v1/document-versions/' + uploaded['versionId'] + '/reindex').status_code == 202
    work(client)
    with database.transaction() as session:
        assert session.get(Version, uploaded['versionId']).generation_id != original_generation
    def findings_for_retry(kwargs):
        blocks = json.loads(kwargs['input'][0]['content'][0]['text'])
        return analysis_schemas.Findings(findings=[analysis_schemas.Finding(sourceIndex=block['sourceIndex'],
            quote=block['text'], title=block['text'], description='Kontrollera') for block in blocks])
    responses.parsed = findings_for_retry
    assert client.post('/api/v1/jobs/' + job['id'] + '/retry').status_code == 200
    work(client)
    completed = client.get('/api/v1/jobs/' + job['id']).json()
    assert completed['status'] == 'succeeded'
    receipt = completed['result']['reportAnalysis']
    assert receipt['batches'] == {'total': 2, 'completed': 2}
    assert receipt['coverage']['documents'][0]['indexGenerationId'] == original_generation
    assert receipt['coverage']['totalBlocks'] == 41
    proposals = client.get('/api/v1/analysis-jobs/' + job['id'] + '/proposals').json()
    assert len(proposals) == 41
    assert all(proposal['sources'][0]['indexGenerationId'] == original_generation for proposal in proposals)


def test_cancellation_during_provider_call_cannot_publish_receipt_or_proposals(client, monkeypatch):
    uploaded = indexed_document(client, monkeypatch, [(1, 'Brist')], [extracted_page(1)])
    job = queue_report(client, [uploaded['versionId']])
    fake_cloud(monkeypatch)
    def cancel(**kwargs):
        assert client.post('/api/v1/jobs/' + job['id'] + '/cancel').json()['status'] == 'cancelled'
        return SimpleNamespace(output_parsed=analysis_schemas.Findings(findings=[]))
    monkeypatch.setattr(analysis_provider, '_client', lambda: SimpleNamespace(responses=SimpleNamespace(parse=cancel)))
    assert process_next(client.app.state.database)
    saved = client.get('/api/v1/jobs/' + job['id']).json()
    assert saved['status'] == 'cancelled'
    assert 'reportAnalysis' not in saved['result']
    assert client.get('/api/v1/analysis-jobs/' + job['id'] + '/proposals').json() == []
