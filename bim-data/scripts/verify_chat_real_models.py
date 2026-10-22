"""Read-only IFC/source/search checks. No chat records or external AI calls."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import gc
import hashlib
import json
from pathlib import Path
import time

import httpx
import ifcopenshell

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', default='http://127.0.0.1:8000')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    imported = json.loads((ROOT / 'reports/workspace-import.json').read_text())
    rows = [row for row in imported['files'] if row['source_id'] in
            ('digital_hub', 'dental_clinic', 'sixty5') and row['relative_path'].endswith('.ifc')]
    report = {'createdAt': datetime.now(timezone.utc).isoformat(), 'models': [], 'scopeChecks': []}
    with httpx.Client(base_url=args.base_url, timeout=180) as client:
        for row in rows:
            started = time.monotonic()
            path = ROOT / row['relative_path']
            with path.open('rb') as source:
                digest = hashlib.file_digest(source, 'sha256').hexdigest()
            versions = client.get('/api/v1/models/' + row['document_id'] + '/versions').raise_for_status().json()
            version = next(v for v in versions if v['id'] == row['version_id'])
            manifest = client.get('/api/v1/model-versions/' + row['version_id'] + '/manifest').raise_for_status().json()
            original = ifcopenshell.open(str(path))
            raw = {obj.GlobalId: obj.is_a() for obj in original.by_type('IfcProduct')}
            levels = {level.GlobalId for level in original.by_type('IfcBuildingStorey')}
            counts = Counter(obj['type'] for obj in manifest['objects'])
            checks = {
                'originalHash': digest == row['sha256'] == version['sha256'],
                'objectIdsAndTypes': all(raw.get(obj['id']) == obj['type'] for obj in manifest['objects']),
                'levelIds': levels == {level['id'] for level in manifest['levels']},
            }
            # Exact IFC type keeps this check independent of Swedish alias rules.
            kind = 'IfcDoor' if counts['IfcDoor'] else counts.most_common(1)[0][0]
            questions = ['Hur många registrerade IFC-våningsplan finns i modellen?',
                         'Hur många dörrar finns?' if kind == 'IfcDoor' else f'Hur många {kind} finns?']
            searches = []
            for question in questions:
                query_started = time.monotonic()
                result = client.post('/api/v1/buildings/' + row['building_id'] + '/search', json={
                    'question': question, 'versionIds': [row['version_id']], 'includeNotes': False}).raise_for_status().json()
                summaries = [s for s in result['results'] if s.get('kind') == 'model' and not s.get('objectId')]
                expected = f'i modellen: {len(levels)}.' if question == questions[0] else f'Objekttyp {kind}: {counts[kind]}.'
                passed = (any(expected in s['excerpt'] for s in summaries)
                          and all(s.get('versionId') == row['version_id']
                                  and s.get('indexGenerationId') == manifest['indexGenerationId'] for s in result['results']))
                searches.append({'question': question, 'passed': passed, 'expected': expected,
                                 'seconds': round(time.monotonic() - query_started, 2)})
            record = {'title': row['title'], 'versionId': row['version_id'], 'checks': checks,
                      'convertedObjects': len(manifest['objects']), 'originalProducts': len(raw),
                      'levels': len(levels), 'convertedTypes': dict(counts), 'searches': searches,
                      'seconds': round(time.monotonic() - started, 2)}
            record['passed'] = all(checks.values()) and all(s['passed'] for s in searches)
            report['models'].append(record)
            print(json.dumps({'title': row['title'], 'passed': record['passed']}, ensure_ascii=False), flush=True)
            del original, raw, manifest
            gc.collect()
        for building in dict.fromkeys(row['building_id'] for row in rows):
            empty = client.post('/api/v1/buildings/' + building + '/search', json={
                'question': 'Vilka rapporterade problem finns?', 'versionIds': [], 'noteScope': 'auto'}).raise_for_status().json()
            foreign = next(row['version_id'] for row in rows if row['building_id'] != building)
            cross = client.post('/api/v1/buildings/' + building + '/search', json={'question': 'våningar', 'versionIds': [foreign]})
            report['scopeChecks'].append({'buildingId': building, 'empty': empty['results'] == [], 'foreignRejected': cross.status_code == 404})
    report['passed'] = (len(report['models']) == 13 and all(m['passed'] for m in report['models'])
                        and all(s['empty'] and s['foreignRejected'] for s in report['scopeChecks']))
    report['limitation'] = 'GUID/type/count evidence only. No proof of complete geometry, physical defects, coordination or AI answer quality.'
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    if not report['passed']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
