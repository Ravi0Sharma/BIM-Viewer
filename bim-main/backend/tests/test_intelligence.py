from types import SimpleNamespace
import json

import pytest

from workspace.intelligence import (Findings, Finding, analyze_report, drawing_definition,
                                    build_drawing_preview, DrawingDefinition)


class FakeResponses:
    def __init__(self, parsed):
        self.parsed = parsed
        self.calls = []

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(output_parsed=self.parsed)


def test_report_requires_literal_source_evidence():
    source = {'excerpt': 'Spricka i vägg vid rum 12.', 'versionId': 'v1', 'page': 2}
    responses = FakeResponses(Findings(findings=[Finding(sourceIndex=1, quote='Spricka i vägg', title='Spricka', description='Granska sprickan.')]))
    result = analyze_report([source], SimpleNamespace(responses=responses))
    assert result[0]['sources'][0]['versionId'] == 'v1'
    assert result[0]['location'] is None
    responses.parsed = Findings(findings=[Finding(sourceIndex=1, quote='Dold ledning saknas', title='Fel', description='Fel')])
    with pytest.raises(ValueError, match='beläggas'):
        analyze_report([source], SimpleNamespace(responses=responses))


def test_drawing_proof_uses_actual_pdf_vectors_and_known_scale(tmp_path, monkeypatch):
    import fitz
    monkeypatch.setenv('WORKSPACE_AI_MODE', 'sources')
    path = tmp_path / 'plan.pdf'
    with fitz.open() as pdf:
        page = pdf.new_page(width=400, height=300)
        page.draw_rect(fitz.Rect(50, 50, 250, 200))
        pdf.save(path)
    definition = drawing_definition(path, 'source-A', 1, {}, .05, 3)
    assert definition['method'] == 'pdf-vector-trace'
    assert len(definition['segments']) == 4
    manifest = build_drawing_preview(definition, tmp_path / 'preview')
    assert manifest['provisional'] is True
    assert manifest['sourceVersionId'] == 'source-A'
    mesh = json.loads((tmp_path / 'preview' / manifest['artifactPath']).read_text())
    assert len(mesh['objects']) == 4
    assert max(mesh['objects'][0]['positions'][1::3]) == 3
    assert abs(mesh['bounds'][3] - mesh['bounds'][0] - 10.15) < .001


def test_invalid_generated_geometry_cannot_be_published():
    with pytest.raises(ValueError):
        DrawingDefinition(versionId='a', page=1, width=300, height=300,
                          metresPerPoint=.1, heightMetres=3, method='pdf-vector-trace', observations=[],
                          segments=[{'start':[0, 0], 'end':[400, 0], 'widthMetres':.15}]).checked()
