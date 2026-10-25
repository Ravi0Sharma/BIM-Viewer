"""Workspace documents pdf_extract."""
from pathlib import Path
import math
import os
import re

"""Physical-page PDF text, with local OCR for pages lacking native text."""


PARSER = 'pymupdf-text-ocr-v2'
MAX_OCR_PIXELS = 25_000_000


def ocr_settings():
    from workspace.documents.pdf_engine import fitz
    language = os.getenv('WORKSPACE_OCR_LANGUAGE', 'swe+eng')
    if not re.fullmatch(r'[a-zA-Z0-9_]+(?:\+[a-zA-Z0-9_]+)*', language):
        raise ValueError('WORKSPACE_OCR_LANGUAGE must contain Tesseract language codes')
    dpi = max(72, min(600, int(os.getenv('WORKSPACE_OCR_DPI', '300'))))
    settings = {'engine': 'tesseract', 'language': language, 'dpi': dpi}
    if os.getenv('WORKSPACE_PDF_OCR', '1') != '1':
        return settings, None, 'disabled'
    try:
        directory = Path(fitz.get_tessdata())
        if not all((directory / f'{code}.traineddata').is_file() for code in language.split('+')):
            return settings, None, 'unavailable'
    except (RuntimeError, OSError):
        return settings, None, 'unavailable'
    return settings, str(directory), None


def ocr_page(page, settings, tessdata, unavailable):
    metadata = dict(settings)
    if unavailable:
        return '', {**metadata, 'status': unavailable, 'reason': 'disabled' if unavailable == 'disabled' else 'language-data-unavailable'}
    # Bound raster memory independently of the outer conversion time limit.
    area = page.rect.width * page.rect.height
    dpi = min(settings['dpi'], int(72 * math.sqrt(MAX_OCR_PIXELS / max(area, 1))))
    metadata['dpi'] = dpi
    if dpi < 72:
        return '', {**metadata, 'status': 'unavailable', 'reason': 'page-too-large'}
    try:
        textpage = page.get_textpage_ocr(language=settings['language'], dpi=dpi, full=True, tessdata=tessdata)
        text = page.get_text('text', textpage=textpage).strip()
    except Exception:
        # A page failure must not hide usable native text on other pages.
        # Do not persist local paths or native-engine source snippets in metadata.
        return '', {**metadata, 'status': 'failed', 'reason': 'ocr-failed'}
    return text, {**metadata, 'status': 'ready' if text else 'no-text'}


def extract_pdf(path):
    from workspace.documents.pdf_engine import fitz
    pages, chunks = [], []
    settings = None
    with fitz.open(path) as pdf:
        if pdf.needs_pass:
            raise ValueError('Password-protected PDF is not supported')
        if len(pdf) > 10000:
            raise ValueError('PDF exceeds 10000 page limit')
        for number, page in enumerate(pdf, 1):
            rotation = page.rotation
            # Normalize only this in-memory page. Never rewrite the original.
            page.set_rotation(0)
            box, rectangle = page.cropbox, page.rect
            unit_type, unit_value = pdf.xref_get_key(page.xref, 'UserUnit')
            user_unit = float(unit_value) if unit_type in ('int', 'real', 'float') else 1.0
            if not math.isfinite(user_unit) or user_unit <= 0:
                raise ValueError('PDF has an invalid UserUnit')
            metadata = {'page': number, 'width': rectangle.width, 'height': rectangle.height,
                        'rotation': rotation, 'cropBox': list(box), 'userUnit': user_unit,
                        'pdfToPage': list(page.transformation_matrix), 'coordinateSpace': 'pymupdf-unrotated-top-left-points'}
            text = page.get_text('text').strip()
            metadata['textSource'] = 'native' if text else 'none'
            metadata['ocr'] = {'status': 'not-needed'}
            if not text:
                if settings is None:
                    settings = ocr_settings()
                # OCR sees the displayed orientation, while stored geometry stays
                # in the existing unrotated coordinate contract.
                page.set_rotation(rotation)
                text, metadata['ocr'] = ocr_page(page, *settings)
                if text:
                    metadata['textSource'] = 'ocr'
            metadata['textStatus'] = 'ready' if text else 'no-text'
            pages.append(metadata)
            for start in range(0, len(text), 1200):
                part = text[start:start + 1400]
                if part.strip():
                    chunks.append((number, part))
    if not pages:
        raise ValueError('PDF contains no pages')
    return pages, chunks
