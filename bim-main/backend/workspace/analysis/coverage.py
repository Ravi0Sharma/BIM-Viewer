"""Receipts for the exact indexed text considered by a report analysis."""

REPORT_BATCH_BLOCKS = 40
REPORT_SEGMENT_CHARACTERS = 1800
REPORT_SEGMENT_OVERLAP = 200
REPORT_CONCURRENCY = 3
MAX_REPORT_FINDINGS = 50
MAX_LOCAL_FINDINGS = 100
MAX_LOCAL_FINDINGS_PER_BLOCK = 5


def build_report_coverage(sources, documents, reviewed_characters, method, findings_truncated):
    """No mutable current-generation lookup; all inputs belong to the job snapshot."""
    if len(sources) != len(reviewed_characters):
        raise ValueError('Analysens täckningskvitto saknar källblock.')
    ai = method == 'openai-structured-review'
    pages_by_version = {}
    for source, reviewed in zip(sources, reviewed_characters):
        total = len(source['excerpt'])
        if not 0 <= reviewed <= total:
            raise ValueError('Analysens täckningskvitto har ogiltigt teckenantal.')
        reference = {key: value for key, value in source.items() if key != 'excerpt'}
        reference['excerpt'] = source['excerpt'][:160]
        pages_by_version.setdefault(source['versionId'], {}).setdefault(source['page'], []).append({
            'source': reference, 'totalCharacters': total, 'reviewedCharacters': reviewed,
            'reviewedExcerpt': source['excerpt'][:reviewed] if ai else None,
            'omittedPreview': source['excerpt'][reviewed:reviewed + 160]})
    receipts = []
    for document in documents:
        metadata = {page['page']: page for page in document['pages']}
        block_pages = pages_by_version.get(document['versionId'], {})
        numbers = sorted(set(range(1, document['totalPages'] + 1)) | set(metadata) | set(block_pages))
        pages = []
        for number in numbers:
            blocks = block_pages.get(number, [])
            total = sum(block['totalCharacters'] for block in blocks)
            reviewed = sum(block['reviewedCharacters'] for block in blocks)
            page_metadata = metadata.get(number, {})
            source = {key: document[key] for key in ('documentId', 'versionId', 'indexGenerationId', 'title', 'revision')}
            source['page'] = number
            if page_metadata.get('textSource'):
                source['textSource'] = page_metadata['textSource']
            pages.append({'page': number, 'source': source, 'blocks': blocks,
                          'totalBlocks': len(blocks),
                          'reviewedBlocks': sum(block['reviewedCharacters'] > 0 for block in blocks),
                          'totalCharacters': total, 'reviewedCharacters': reviewed,
                          'status': 'no-text' if not total else 'omitted' if not reviewed else 'reviewed' if reviewed == total else 'partial',
                          'textSource': page_metadata.get('textSource'), 'ocr': page_metadata.get('ocr')})
        receipt = {key: document[key] for key in ('documentId', 'versionId', 'indexGenerationId', 'title', 'revision', 'extractionMetadataKnown')}
        receipt.update(totalPages=len(pages), pages=pages)
        for key in ('totalBlocks', 'reviewedBlocks', 'totalCharacters', 'reviewedCharacters'):
            receipt[key] = sum(page[key] for page in pages)
        receipts.append(receipt)
    total = sum(len(source['excerpt']) for source in sources)
    reviewed = sum(reviewed_characters)
    reviewed_blocks = sum(length > 0 for length in reviewed_characters)
    complete = bool(receipts) and all(document['extractionMetadataKnown'] and document['pages']
        and all(page['status'] == 'reviewed' for page in document['pages']) for document in receipts)
    limitations = [
        'Täckningen gäller indexerade textutdrag, inte en visuell granskning av hela rapporten. Bilder, tabellstruktur och text som extraktionen missat kan saknas.',
        'Teckenantalen avser källblock med möjligt textöverlapp, inte unika tecken i originalet.',
        'Inga fynd betyder inte att rapporten eller byggnaden är felfri.',
    ]
    if ai:
        limitations.append(f'All indexerad text analyseras i delar med högst {REPORT_BATCH_BLOCKS} textsegment. Långa block delas med {REPORT_SEGMENT_OVERLAP} teckens överlapp; inget block utelämnas på grund av längd. Delarna granskas separat, utan en övergripande jämförelse mellan samtliga delar.')
    else:
        limitations.append(f'Lokal nyckelordssökning utan AI. Högst {MAX_LOCAL_FINDINGS_PER_BLOCK} matchande rader per block och {MAX_LOCAL_FINDINGS} förslag totalt; detta är ingen semantisk rapportgranskning.')
    if any(not document['extractionMetadataKnown'] for document in receipts):
        limitations.append('Äldre generation saknar fullständiga extraktionsmetadata. Extraktionens täckning är okänd.')
    if any(page['status'] == 'no-text' for document in receipts for page in document['pages']):
        limitations.append('Sidor utan indexerad text har inte textgranskats. De kan vara tomma eller innehålla text/bilder som inte kunde extraheras.')
    if any(page['textSource'] == 'ocr' for document in receipts for page in document['pages']):
        limitations.append('OCR-text ingår och kan innehålla felläsningar. Kontrollera originalet.')
    if findings_truncated:
        limitations.append('Fyndgränsen nådd; fler fynd kan ha utelämnats.')
    return {'method': method, 'coverage': {
        'totalBlocks': len(sources), 'reviewedBlocks': reviewed_blocks,
        'omittedBlocks': len(sources) - reviewed_blocks,
        'truncatedBlocks': sum(0 < length < len(source['excerpt']) for source, length in zip(sources, reviewed_characters)),
        'totalCharacters': total, 'reviewedCharacters': reviewed, 'omittedCharacters': total - reviewed,
        'complete': complete, 'documents': receipts,
    }, 'limits': {'maxBlocks': None, 'maxCharactersPerBlock': None,
                  'maxFindings': None if ai else MAX_LOCAL_FINDINGS,
                  'maxFindingsPerBlock': None if ai else MAX_LOCAL_FINDINGS_PER_BLOCK,
                  **({'maxBlocksPerBatch': REPORT_BATCH_BLOCKS,
                      'maxCharactersPerSegment': REPORT_SEGMENT_CHARACTERS,
                      'maxFindingsPerBatch': MAX_REPORT_FINDINGS,
                      'maxConcurrentBatches': REPORT_CONCURRENCY} if ai else {})},
        'findingsTruncated': findings_truncated, 'limitations': limitations}
