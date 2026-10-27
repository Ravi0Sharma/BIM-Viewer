"""Synthetic data builders shared by backend tests."""
import json
from types import SimpleNamespace

import pymupdf as fitz

from workspace.core.db import Document
from workspace.core.db import Generation
from workspace.core.db import Version


class FakeOpenAI:
    """Offline SDK double; individual tests override it for provider behavior."""
    def __init__(self, **kwargs):
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.stream))
        self.responses = SimpleNamespace(parse=self.parse)

    def stream(self, **kwargs):
        text = kwargs['messages'][0]['content'].split('KÄLLUNDERLAG:\n', 1)[1]
        return FakeStream(text)

    def parse(self, **kwargs):
        from workspace.analysis.schemas import Findings, Finding, DrawingReadout
        if kwargs['text_format'] is Findings:
            blocks = json.loads(kwargs['input'][0]['content'][0]['text'])
            parsed = Findings(findings=[Finding(sourceIndex=block['sourceIndex'], quote=block['text'],
                title=block['text'][:100], description='Syntetiskt leverantörssvar') for block in blocks])
        else:
            parsed = DrawingReadout(segments=[{'start': a, 'end': b, 'widthMetres': .15}
                for a, b in [([.125, 1/6], [.625, 1/6]), ([.625, 1/6], [.625, 2/3]),
                             ([.625, 2/3], [.125, 2/3]), ([.125, 2/3], [.125, 1/6])]],
                observations=['Syntetiskt leverantörssvar; inga PDF-linjer klassificeras i provet.'])
        return SimpleNamespace(status='completed', output_parsed=parsed)

    def close(self):
        pass


class FakeStream:
    def __init__(self, text):
        self.text = text

    def __iter__(self):
        yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=self.text), finish_reason='stop')])

    def close(self):
        pass


def pdf(text='Brist: Spricka i vagg. Atgard behovs.', blank=False):
    document = fitz.open()
    page = document.new_page(width=500, height=600)
    page.insert_text((30, 40), text)
    if blank:
        document.new_page(width=700, height=300)
    data = document.tobytes()
    document.close()
    return data


def upload(client, content=None, building='demo-building', document_id=None):
    path = f'/api/v1/documents/{document_id}/versions' if document_id else f'/api/v1/buildings/{building}/documents'
    response = client.post(path, files={'file': ('same.pdf', content if content is not None else pdf(), 'application/pdf')}, data={'title': 'Rapport', 'kind': 'report'} if not document_id else {})
    assert response.status_code == 202, response.text
    return response.json()


def work(client):
    response = client.post('/api/v1/jobs/process-pending')
    assert response.status_code == 200, response.text


def issue_payload(version_id=None, document_id=None, key='request-1'):
    return {'title': 'Spricka', 'description': 'Kontrollera', 'createRequestId': key,
            'location': {'kind': 'drawing', 'versionId': version_id, 'page': 1, 'point': [50, 60]} if version_id else None,
            'sources': [{'documentId': document_id, 'versionId': version_id, 'page': 1}] if version_id else []}


def stored_model(client, building='demo-building', document_id=None, level_count=2, ready=True, archived=False):
    """Persist conversion metadata without requiring native IFC processing."""
    with client.app.state.database.transaction() as session:
        document = session.get(Document, document_id) if document_id else Document(
            building_id=building, title='Arkitektur', kind='model', archived=int(archived))
        session.add(document)
        session.flush()
        sequence = document.current_sequence + 1
        version = Version(document_id=document.id, sequence=sequence, revision=f'M{sequence}',
                          filename='architecture.ifc', sha256='a' * 64, blob_path='test/model.ifc',
                          status='ready' if ready else 'processing', index_status='ready' if ready else 'running',
                          manifest={'bounds': [0, 0, -10, 10, 6, 0],
                                    'levels': [{'id': f'level-{i}', 'name': f'Plan {i}', 'elevation': i * 3} for i in range(level_count)],
                                    'objects': [{'id': 'wall-a', 'name': 'Brandvägg', 'type': 'IfcWall', 'levelId': 'level-0',
                                                 'bounds': [1, 0, -2, 3, 3, 0], 'properties': {'Pset_WallCommon': {'FireRating': 'EI60'}}},
                                                {'id': 'window-a', 'name': 'Fönster', 'type': 'IfcWindow', 'levelId': 'level-1', 'properties': {}}]})
        session.add(version)
        session.flush()
        if ready:
            generation = Generation(version_id=version.id, status='ready', config={'manifest': version.manifest, 'parser': 'test-model'})
            session.add(generation)
            session.flush()
            version.generation_id = generation.id
        document.current_version_id, document.current_sequence = version.id, sequence
        return document.id, version.id
