"""Compare direct IFC relationship evidence with the in-memory graph query.

Run from the repository root with the backend environment and PYTHONPATH set:
  PYTHON_DOTENV_DISABLED=1 PYTHONPATH=bim-main/backend \
    bim-main/backend/.venv/bin/python bim-data/experiments/graph/verify_original.py \
    --arc path/to/arc.ifc --hvac path/to/hvac.ifc --output /tmp/graph-check.json

No application database, import, mesh conversion, network or AI is used.
Originals are only read. A report is written even when a comparison fails.
"""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import platform
from time import perf_counter
from types import SimpleNamespace

import ifcopenshell

from workspace.models.index import build_ifc_index
from workspace.retrieval.structured import execute


def identity(entity):
    return {'ifcId': entity.id(), 'globalId': getattr(entity, 'GlobalId', None),
            'type': entity.is_a()}


def checksum(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def wall_case(model):
    """Independent facit: join the original void/fill records by STEP identity."""
    fillings = defaultdict(list)
    for relation in model.by_type('IfcRelFillsElement'):
        filling = relation.RelatedBuildingElement
        if filling is not None and filling.is_a('IfcWindow'):
            fillings[relation.RelatingOpeningElement.id()].append((relation, filling))
    walls = defaultdict(lambda: defaultdict(list))
    for relation in model.by_type('IfcRelVoidsElement'):
        wall, opening = relation.RelatingBuildingElement, relation.RelatedOpeningElement
        if wall is None or not wall.is_a('IfcWall') or opening is None:
            continue
        for fill, window in fillings[opening.id()]:
            walls[wall.id()][window.id()].append([relation, fill])
    if not walls:
        raise ValueError('Original has no wall-to-window relationship chain')
    wall_id = min(walls, key=lambda key: (-len(walls[key]), key))
    return model.by_id(wall_id), walls[wall_id], [
        {'kind': 'voids', 'direction': 'out'}, {'kind': 'fills', 'direction': 'out'}], ['IfcWindow', 'IfcWindowStandardCase']


def port_case(model):
    """Independent facit: explicit port ownership, without flow inference."""
    ports = defaultdict(lambda: defaultdict(list))
    for relation in model.by_type('IfcRelConnectsPortToElement'):
        if relation.RelatingPort is not None and relation.RelatedElement is not None:
            ports[relation.RelatingPort.id()][relation.RelatedElement.id()].append([relation])
    if not ports:
        raise ValueError('Original has no explicit port-to-element relation')
    port_id = min(ports)
    return model.by_id(port_id), ports[port_id], [{'kind': 'portOf', 'direction': 'out'}], []


def verify(path, case_name, choose_case):
    started = perf_counter()
    digest = checksum(path)
    model = ifcopenshell.open(str(path))
    original_loaded = perf_counter()
    seed, expected, steps, types = choose_case(model)
    index = build_ifc_index(model)
    indexed = perf_counter()
    version_id, generation_id = f'fixture:{digest}:version', f'fixture:{digest}:graph-v1'
    manifest = {'semanticIndex': index, 'objects': [], 'levels': []}
    frozen = {'scope': {'buildingId': 'original-probe', 'versionIds': [version_id],
                        'generations': [{'versionId': version_id, 'indexGenerationId': generation_id}],
                        'objectRef': None, 'includeNotes': False, 'noteScope': 'linked'},
              'files': [{'document': SimpleNamespace(id=f'fixture:{digest}:document', kind='model', title=path.name),
                         'version': SimpleNamespace(id=version_id, filename=path.name, revision='original'),
                         'generationId': generation_id, 'manifest': manifest}], 'notes': []}
    query = {'graph': {'startRef': {'versionId': version_id, 'indexGenerationId': generation_id,
                                   'objectId': seed.GlobalId}, 'steps': steps},
             'objectTypes': types, 'aggregate': {'operation': 'count'}}
    all_matches = []
    result = execute(frozen, query, limit=1, matches_out=all_matches)
    queried = perf_counter()
    expected_ids = {model.by_id(step_id).GlobalId for step_id in expected}
    actual_ids = {obj['id'] for _, obj in all_matches}
    proof_checks = []
    for source in result['results']:
        endpoint = model.by_guid(source['objectId'])
        proof = source['graphPath']
        actual_chain = [edge['sourceRelation']['ifcId'] for edge in proof['edges']]
        expected_chains = [[relation.id() for relation in chain] for chain in expected[endpoint.id()]]
        source_metadata_valid = all(
            model.by_id(edge['sourceRelation']['ifcId']).is_a() == edge['sourceRelation']['type']
            and model.by_id(edge['sourceRelation']['ifcId']).GlobalId == edge['sourceRelation']['globalId']
            and edge['origin'] == 'ifc' for edge in proof['edges'])
        proof_checks.append({'endpoint': identity(endpoint), 'relationStepIds': actual_chain,
                             'matchesOriginal': actual_chain in expected_chains and source_metadata_valid,
                             'generationMatches': proof['indexGenerationId'] == generation_id})
    checks = {'countMatches': result['calculation']['value'] == len(expected),
              'complete': result['calculation']['status'] == 'complete' and result['coverage']['complete'],
              'allEndpointIdentitiesMatch': actual_ids == expected_ids,
              'citationLimitRespected': len(result['results']) == min(1, len(expected)),
              'citationChainsMatchOriginal': bool(proof_checks) and all(
                  proof['matchesOriginal'] and proof['generationMatches'] for proof in proof_checks)}
    graph = index['graph']
    return {'case': case_name, 'status': 'passed' if all(checks.values()) else 'failed',
            'original': {'path': str(path), 'sha256': digest, 'bytes': path.stat().st_size, 'schema': model.schema},
            'seed': identity(seed), 'expectedCount': len(expected),
            'expectedEndpoints': [{'endpoint': identity(model.by_id(endpoint)),
                'chains': [[identity(relation) for relation in chain] for chain in chains]}
                for endpoint, chains in sorted(expected.items())],
            'query': query, 'actualCount': result['calculation']['value'],
            'matchedCount': result['coverage']['matchedCount'], 'returnedCount': len(result['results']),
            'citationProofs': proof_checks, 'checks': checks,
            'index': {'products': len(index['objects']), 'graphNodes': len(graph['nodes']),
                      'graphEdges': len(graph['edges']), 'inventoryComplete': graph['inventoryComplete'],
                      'familyCoverage': graph['coverage'], 'graphWarningCount': len(graph['warnings']),
                      'semanticWarningCount': len(index['warnings'])},
            'seconds': {'readAndHash': round(original_loaded - started, 6),
                        'facitAndIndex': round(indexed - original_loaded, 6),
                        'query': round(queried - indexed, 6)},
            'limitation': 'One local diagnostic run, not a performance benchmark or physical-completeness claim.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--arc', type=Path, required=True)
    parser.add_argument('--hvac', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    cases = [(args.arc, 'wall-openings-windows', wall_case)]
    if args.hvac:
        cases.append((args.hvac, 'port-owner', port_case))
    report = {'decision': 'D-161', 'environment': {'python': platform.python_version(),
              'ifcopenshell': ifcopenshell.version},
              'method': 'Direct original IfcRel join compared with structured.execute over a fresh in-memory index.',
              'databaseAccess': False, 'originalsModified': False, 'aiCalls': 0, 'cases': []}
    for path, name, chooser in cases:
        try:
            report['cases'].append(verify(path, name, chooser))
        except Exception as exc:
            report['cases'].append({'case': name, 'status': 'failed', 'path': str(path),
                                     'error': f'{type(exc).__name__}: {exc}'})
    report['status'] = 'passed' if all(case['status'] == 'passed' for case in report['cases']) else 'failed'
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'status': report['status'], 'report': str(args.output),
                      'cases': [{'case': case['case'], 'status': case['status'],
                                 'count': case.get('actualCount'), 'error': case.get('error')}
                                for case in report['cases']]}, ensure_ascii=False))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
