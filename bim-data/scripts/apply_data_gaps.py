"""Apply/review OCR reindexing and separate Dental MEP exports in the local profile.

Idempotent by saved job IDs and exact original hashes. Does not repair, replace,
delete, accept proposals or modify any original. Back up the database first.
"""
import argparse
import json
from pathlib import Path

import httpx

from recover_dental_mep import FILES, REVISION, ROOT, obtain

REPORT = ROOT / 'reports/data-gaps-workspace.json'


def save(report):
    temporary = REPORT.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    temporary.replace(REPORT)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--base-url', default='http://127.0.0.1:8000')
    args = parser.parse_args()
    imports = json.loads((ROOT / 'reports/workspace-import.json').read_text())
    report = json.loads(REPORT.read_text()) if REPORT.exists() else {
        'baseUrl': args.base_url, 'date': '2026-10-23', 'ocr': [], 'dental': []}
    if report['baseUrl'] != args.base_url or imports['base_url'] != args.base_url:
        raise ValueError('Import/report belongs to a different server')
    with httpx.Client(base_url=args.base_url, timeout=1800) as client:
        def get(path):
            response = client.get('/api/v1' + path)
            response.raise_for_status()
            return response.json()
        for file in imports['files']:
            if file['source_id'] != 'se-skr' and not file['relative_path'].endswith('malung_salen_2017.pdf'):
                continue
            workspace = get(f"/buildings/{file['building_id']}/workspace")
            document = next(d for d in workspace['documents'] if d['id'] == file['document_id'])
            version = next(v for v in document['versions'] if v['id'] == file['version_id'])
            if version['sha256'] != file['sha256']:
                raise ValueError('OCR original hash differs from registered original')
            entry = next((r for r in report['ocr'] if r['versionId'] == version['id']), None)
            if entry is None:
                entry = {'versionId': version['id'], 'documentId': document['id'], 'buildingId': file['building_id'],
                         'sha256': version['sha256'], 'generationAtFirstObservation': version['indexGenerationId'],
                         'relativePath': file['relative_path']}
                report['ocr'].append(entry)
            entry['originalImportGenerationId'] = (file.get('job') or {}).get('result', {}).get('indexGenerationId')
            pages = get(f"/document-versions/{version['id']}/pages")
            if not entry.get('jobId') and pages and all(p.get('textSource') == 'ocr' for p in pages):
                completed = next((job for job in workspace['jobs'] if job['status'] == 'succeeded'
                    and (job.get('result') or {}).get('indexGenerationId') == version['indexGenerationId']), None)
                if completed:
                    entry['jobId'] = completed['id']
            if args.apply and not entry.get('jobId') and version['indexStatus'] not in ('queued', 'running'):
                response = client.post(f"/api/v1/document-versions/{version['id']}/reindex")
                response.raise_for_status()
                entry['jobId'] = response.json()['jobId']
                save(report)
            if entry.get('jobId'):
                job = get(f"/jobs/{entry['jobId']}")
                entry['job'] = job
                pages = get(f"/document-versions/{version['id']}/pages")
                entry['ocrPages'] = [p['page'] for p in pages if p.get('textSource') == 'ocr']
                entry['pagesWithoutText'] = [p['page'] for p in pages if p.get('textStatus') == 'no-text']
                if job['status'] == 'succeeded':
                    question = 'VENTILATION' if file['source_id'] == 'se-ovk' else 'VITSIPPAN'
                    response = client.post(f"/api/v1/buildings/{file['building_id']}/search", json={
                        'versionIds': [version['id']], 'question': question, 'includeNotes': False})
                    response.raise_for_status()
                    entry['search'] = {'question': question, **response.json()}
                    if args.apply and 'OCR saknas' in document['title'] and len(entry['ocrPages']) == len(pages):
                        response = client.patch(f"/api/v1/documents/{document['id']}", json={
                            'entityRevision': document['entityRevision'], 'title': document['title'].replace('skannad, OCR saknas', 'skannad, OCR')})
                        response.raise_for_status()
        building_id = imports['buildings']['dental_clinic']['id']
        workspace = get(f'/buildings/{building_id}/workspace')
        for row in FILES:
            path, url = obtain(row)
            found = next(((doc, version) for doc in workspace['models'] for version in doc['versions']
                          if version['sha256'] == row['sha256']), None)
            entry = next((r for r in report['dental'] if r['sha256'] == row['sha256']), None)
            if not entry:
                entry = {'filename': row['name'], 'sha256': row['sha256'], 'sourceUrl': url,
                         'sourceRevision': REVISION, 'buildingId': building_id, 'title': row['title']}
                report['dental'].append(entry)
            if not found and args.apply and not entry.get('versionId'):
                with path.open('rb') as stream:
                    response = client.post(f'/api/v1/buildings/{building_id}/models',
                        data={'title': row['title'], 'discipline': row['discipline'], 'revision': 'buildingSMART ' + REVISION[:12]},
                        files={'file': (row['name'], stream, 'application/octet-stream')})
                response.raise_for_status()
                value = response.json()
                entry.update(documentId=value['document']['id'], versionId=value['versionId'], jobId=value['jobId'])
                save(report)
            elif found:
                document, version = found
                previous_generation = entry.get('indexGenerationId')
                entry.update(documentId=document['id'], versionId=version['id'], status=version['status'],
                             indexGenerationId=version['indexGenerationId'])
                if version['status'] == 'ready' and (previous_generation != version['indexGenerationId']
                        or not entry.get('sourceProvenance')):
                    manifest = get(f"/model-versions/{version['id']}/manifest?generationId={version['indexGenerationId']}")
                    entry.update(objectCount=len(manifest['objects']), boundsMetresYUp=manifest['bounds'],
                                 warnings=manifest.get('warnings', []), sourceProvenance=manifest.get('sourceProvenance'))
                    entry.pop('parserProvenance', None)
            if entry.get('jobId'):
                entry['job'] = get(f"/jobs/{entry['jobId']}")
        if report.get('analysisJobId'):
            analysis = get(f"/jobs/{report['analysisJobId']}")
            report['analysisStatus'] = analysis['status']
            report['analysisError'] = analysis.get('error')
            if analysis['status'] == 'succeeded':
                (ROOT / 'reports/model-analysis-digitalhub.json').write_text(
                    json.dumps(analysis, ensure_ascii=False, indent=2) + '\n')
        save(report)
    print(json.dumps({'ocr': [(r['versionId'], r.get('job', {}).get('status'), len(r.get('ocrPages', []))) for r in report['ocr']],
                      'dental': [(r['filename'], r.get('job', {}).get('status', r.get('status'))) for r in report['dental']]}, ensure_ascii=False))


if __name__ == '__main__':
    main()
