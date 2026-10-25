"""Preserve the metadata scorer while relocating shared lexical helpers."""
from types import SimpleNamespace

from workspace.retrieval.lexical import model_results


def test_model_metadata_ranking_keeps_object_and_summary_evidence():
    document = SimpleNamespace(id='model', title='Arkitektur')
    version = SimpleNamespace(id='v1', filename='model.ifc', revision='A', generation_id='g1')
    manifest = {'bounds': [0, 0, 0, 2, 2, 2], 'levels': [], 'objects': [
        {'id': 'door', 'name': 'Dörr', 'type': 'IfcDoor', 'bounds': [0, 0, 0, 2, 2, 2],
         'properties': {'Typ': 'Dörr'}}]}
    results = model_results(document, version, {'dörr', 'modellöversikt'}, 6, manifest=manifest)
    sources = [source for _, source in results]
    door = next(source for source in sources if source.get('objectId') == 'door')
    summary = next(source for source in sources if not source.get('objectId'))
    assert 'Dörr' in door['excerpt'] and door['point'] == [1, 1, 1]
    assert 'Modellöversikt' in summary['excerpt']
    assert all(source['versionId'] == 'v1' and source['indexGenerationId'] == 'g1' for source in sources)
