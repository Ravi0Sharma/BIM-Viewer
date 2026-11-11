"""Replay the read-only Dental ARC retrieval check, without AI or database access.

PYTHON_DOTENV_DISABLED=1 PYTHONPATH=bim-main/backend \
  bim-main/backend/.venv/bin/python bim-data/experiments/graph/verify_dental_context.py \
  --output bim-data/reports/context-d162-dental.json

The IFC original supplies the expected window identities independently of the
retriever's graph. The report retains actual returned sources and path evidence.
No claim about answer quality or the complete chat prompt budget follows.
"""
import argparse
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import socket
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[3]
ORIGINAL = Path('bim-data/raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/dental_clinic/arc.ifc')
ORIGINAL_SHA256 = 'b90fe57b8aa9329d762a564770e697d4f7357677484e3a78ede4ab6d2163c0c0'
WALL_ID = '3LbNSBzHHBSuzhUUvuwAbw'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    os.environ['PYTHON_DOTENV_DISABLED'] = '1'

    def no_network(*args, **kwargs):
        raise RuntimeError('This verification must not access the network')

    socket.socket.connect = no_network
    import ifcopenshell
    from workspace.models.index import build_ifc_index
    from workspace.retrieval.context import retrieve_context

    source_hash = hashlib.sha256((ROOT / ORIGINAL).read_bytes()).hexdigest()
    if source_hash != ORIGINAL_SHA256:
        raise ValueError('Dental original checksum differs from the locked fixture')
    model = ifcopenshell.open(str(ROOT / ORIGINAL))
    opening_ids = {relation.RelatedOpeningElement.id()
                   for relation in model.by_type('IfcRelVoidsElement')
                   if relation.RelatingBuildingElement.GlobalId == WALL_ID}
    expected = {relation.RelatedBuildingElement.GlobalId
                for relation in model.by_type('IfcRelFillsElement')
                if relation.RelatingOpeningElement.id() in opening_ids
                and relation.RelatedBuildingElement.is_a('IfcWindow')}
    index = build_ifc_index(model)
    item = {'document': SimpleNamespace(id='arc', title='ARC', kind='model'),
            'version': SimpleNamespace(id='v1', filename='arc.ifc', revision='1', index_status='ready'),
            'generationId': 'g1', 'manifest': {'objects': [], 'semanticIndex': index}}
    frozen = {'scope': {'buildingId': 'b', 'versionIds': ['v1'],
                       'generations': [{'versionId': 'v1', 'indexGenerationId': 'g1'}],
                       'focusRef': {'versionId': 'v1', 'indexGenerationId': 'g1', 'objectId': WALL_ID},
                       'includeNotes': False}, 'files': [item], 'notes': []}
    question = 'Beskriv väggens fönster och material'
    queries = ['IfcWindow', 'material']
    result = retrieve_context(frozen, question, queries=queries, token_budget=16000, source_limit=80)
    recalled = {source.get('objectId') for source in result['results']}
    window_sources = [source for source in result['results'] if source.get('objectId') in expected]

    def correct_path(source):
        proof = source.get('graphPath') or {}
        edges = proof.get('edges', [])
        if (proof.get('startNodeId') != WALL_ID or proof.get('endNodeId') != source['objectId']
                or [edge.get('kind') for edge in edges] != ['voids', 'fills']
                or [edge.get('direction') for edge in edges] != ['out', 'out']):
            return False
        void, fill = [model.by_id(edge['sourceRelation']['ifcId']) for edge in edges]
        return (void.is_a('IfcRelVoidsElement') and fill.is_a('IfcRelFillsElement')
                and void.RelatingBuildingElement.GlobalId == WALL_ID
                and void.RelatedOpeningElement == fill.RelatingOpeningElement
                and fill.RelatedBuildingElement.GlobalId == source['objectId'])

    checks = {'lockedOriginal': source_hash == ORIGINAL_SHA256,
              'expectedElevenWindows': len(expected) == 11,
              'allExpectedWindowsRecalled': expected <= recalled,
              'allRecalledWindowPathsMatchOriginal': bool(window_sources) and all(map(correct_path, window_sources)),
              'sourceTokenBudgetRespected': result['coverage']['contextTokens'] <= 16000}
    code_paths = ['bim-main/backend/workspace/retrieval/context.py',
                  'bim-main/backend/workspace/models/index.py',
                  'bim-main/backend/workspace/models/graph.py']
    report = {'decision': 'D-162', 'status': 'passed' if all(checks.values()) else 'failed',
              'original': {'path': str(ORIGINAL), 'sha256': source_hash, 'schema': model.schema},
              'wallId': WALL_ID, 'question': question, 'queries': queries,
              'packages': {name: version(name) for name in ('ifcopenshell', 'llama-index-core', 'tiktoken')},
              'codeSha256': {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in code_paths},
              'networkBlocked': True, 'databaseAccess': False, 'providerCalls': 0,
              'scopeNote': 'v1/g1/b are isolated in-memory labels, not production identifiers.',
              'checks': checks, 'expectedWindowIds': sorted(expected),
              'recalledExpectedWindowIds': sorted(expected.intersection(recalled)),
              'correctWindowPathCount': sum(map(correct_path, window_sources)),
              'returnedSources': len(result['results']), 'contextTokens': result['coverage']['contextTokens'],
              'limitation': 'Read-only retriever evidence, not an AI answer or the complete chat composition budget.',
              'retrieval': result}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({key: report[key] for key in ('status', 'checks', 'correctWindowPathCount',
                                                  'returnedSources', 'contextTokens')}, ensure_ascii=False))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
