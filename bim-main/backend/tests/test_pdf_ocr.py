"""OCR provenance, failure coverage, and immutable PDF generations."""
from copy import deepcopy
import hashlib

import pytest

from workspace.documents import pdf_extract as pdf_extract
from workspace.cli import processing as processing
from workspace.core.db import Generation
from workspace.core.db import Version
from workspace.documents.pdf_engine import fitz
from helpers import pdf, upload, work


def raster_pdf():
    with fitz.open() as original:
        page = original.new_page(width=500, height=300)
        page.insert_text((30, 70), 'VENTILATION MALUNG 2017', fontsize=22)
        image = page.get_pixmap(dpi=180).tobytes('png')
    with fitz.open() as scanned:
        page = scanned.new_page(width=500, height=300)
        page.insert_image(page.rect, stream=image)
        return scanned.tobytes()


def test_only_textless_pages_use_ocr_with_physical_page_provenance(tmp_path, monkeypatch):
    path = tmp_path / 'mixed.pdf'
    path.write_bytes(pdf('Native original text', blank=True))
    original_hash = hashlib.sha256(path.read_bytes()).hexdigest()
    calls = []
    monkeypatch.setattr(pdf_extract, 'ocr_settings', lambda: ({'engine': 'tesseract', 'language': 'swe+eng', 'dpi': 300}, '/unused', None))

    def recognize(page, *settings):
        calls.append(page.number)
        return 'Avvikelse på skannad sida', {'engine': 'tesseract', 'status': 'ready', 'language': 'swe+eng', 'dpi': 300}

    monkeypatch.setattr(pdf_extract, 'ocr_page', recognize)
    pages, chunks = pdf_extract.extract_pdf(path)
    assert calls == [1]
    assert [page['textSource'] for page in pages] == ['native', 'ocr']
    assert chunks == [(1, 'Native original text'), (2, 'Avvikelse på skannad sida')]
    assert pages[1]['ocr']['language'] == 'swe+eng'
    assert hashlib.sha256(path.read_bytes()).hexdigest() == original_hash


@pytest.mark.parametrize('status', ['disabled', 'unavailable'])
def test_unavailable_ocr_keeps_no_text_explicit(tmp_path, monkeypatch, status):
    path = tmp_path / 'missing.pdf'
    path.write_bytes(raster_pdf())
    monkeypatch.setattr(pdf_extract, 'ocr_settings', lambda: ({'engine': 'tesseract', 'language': 'swe+eng', 'dpi': 300}, None, status))
    pages, chunks = pdf_extract.extract_pdf(path)
    assert chunks == []
    assert pages[0]['textStatus'] == 'no-text'
    assert pages[0]['textSource'] == 'none'
    assert pages[0]['ocr']['status'] == status


def test_ocr_failure_does_not_invent_text_or_leak_native_error(tmp_path, monkeypatch):
    path = tmp_path / 'failure.pdf'
    path.write_bytes(pdf(blank=True))
    monkeypatch.setattr(pdf_extract, 'ocr_settings', lambda: ({'engine': 'tesseract', 'language': 'eng', 'dpi': 300}, '/unused', None))

    def fail(*args, **kwargs):
        raise RuntimeError('/private/source.pdf SENSITIVE SNIPPET')

    monkeypatch.setattr(fitz.Page, 'get_textpage_ocr', fail)
    pages, chunks = pdf_extract.extract_pdf(path)
    assert len(chunks) == 1 and chunks[0][0] == 1
    assert pages[1]['ocr']['status'] == 'failed'
    assert pages[1]['textStatus'] == 'no-text'
    assert 'SENSITIVE' not in str(pages)


def test_ocr_raster_pixel_budget_and_missing_language(tmp_path, monkeypatch):
    (tmp_path / 'eng.traineddata').write_bytes(b'fixture')
    monkeypatch.setenv('TESSDATA_PREFIX', str(tmp_path))
    monkeypatch.setenv('WORKSPACE_OCR_LANGUAGE', 'swe+eng')
    assert pdf_extract.ocr_settings()[2] == 'unavailable'
    with fitz.open() as document:
        page = document.new_page(width=100_000, height=100_000)
        text, ocr = pdf_extract.ocr_page(page, {'dpi': 300, 'language': 'eng'}, str(tmp_path), None)
    assert not text and ocr['reason'] == 'page-too-large'


def test_reindex_preserves_extraction_metadata_per_generation(client, monkeypatch):
    first = {'page': 1, 'width': 500, 'height': 300, 'textStatus': 'no-text', 'textSource': 'none',
             'ocr': {'status': 'disabled'}}
    output = {'pages': [first], 'chunks': []}
    monkeypatch.setattr(processing, 'run_bounded', lambda *args: deepcopy(output))
    document = upload(client, raster_pdf())
    work(client)
    database = client.app.state.database
    with database.transaction() as session:
        old_generation = session.get(Version, document['versionId']).generation_id
    output = {'pages': [{**first, 'textStatus': 'ready', 'textSource': 'ocr', 'ocr': {'status': 'ready'}}],
              'chunks': [(1, 'VENTILATION MALUNG 2017')]}
    assert client.post(f"/api/v1/document-versions/{document['versionId']}/reindex").status_code == 202
    work(client)
    with database.transaction() as session:
        version = session.get(Version, document['versionId'])
        assert version.generation_id != old_generation
        assert session.get(Generation, old_generation).config['pages'][0]['textSource'] == 'none'
        current = session.get(Generation, version.generation_id)
        assert current.config['pages'][0]['textSource'] == 'ocr'
        assert current.config['parser'] == pdf_extract.PARSER
    result = client.post('/api/v1/buildings/demo-building/search', json={
        'question': 'VENTILATION', 'versionIds': [document['versionId']]}).json()
    assert result['results'][0]['page'] == 1
    assert result['results'][0]['indexGenerationId'] == version.generation_id
    assert result['results'][0]['textSource'] == 'ocr'
    assert result['coverage']['files'][0]['pagesWithoutText'] == []
    assert result['coverage']['files'][0]['ocrPages'] == [1]


def test_real_local_ocr_indexes_raster_pdf(client):
    if pdf_extract.ocr_settings()[2]:
        pytest.skip('Install swe+eng Tesseract language data to exercise the native OCR engine')
    original = raster_pdf()
    document = upload(client, original)
    work(client)
    result = client.post('/api/v1/buildings/demo-building/search', json={
        'question': 'VENTILATION', 'versionIds': [document['versionId']]}).json()
    assert result['results'] and 'VENTILATION' in result['results'][0]['excerpt']
    assert result['results'][0]['page'] == 1
    assert result['results'][0]['textSource'] == 'ocr'
    with client.app.state.database.transaction() as session:
        version = session.get(Version, document['versionId'])
        assert session.get(Generation, version.generation_id).config['pages'][0]['textSource'] == 'ocr'
    assert client.get(f"/api/v1/document-versions/{document['versionId']}/file").content == original
