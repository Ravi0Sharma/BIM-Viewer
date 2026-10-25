from copy import deepcopy

import pytest
from sqlalchemy import select

from workspace.chat import tools as chat_tools
from workspace.core.db import Building
from workspace.core.db import Database
from workspace.core.db import Job
from test_structured_search import file, frozen, obj


@pytest.fixture
def model_scope(monkeypatch):
    item = file([obj(str(number), kind='IfcPipeSegment') for number in range(12)])
    item['manifest']['levels'] = [{'id': 'l1'}, {'id': 'l2'}, {'id': 'l3'}]
    scope = frozen(item)
    def freeze(*args, **kwargs):
        assert kwargs.get('generation_map') == {'v1': 'g1'}
        result = deepcopy(scope)
        result['scope']['objectRef'] = args[3]
        return result
    monkeypatch.setattr(chat_tools, 'freeze_scope', freeze)
    return scope


def ask(question, session=None, **kwargs):
    return chat_tools.search_with_tools(session, 'building', ['v1'], question,
        generation_map={'v1': 'g1'}, request_key='conversation:request', trace_id='trace', **kwargs)


def test_mixed_count_preserves_visual_clause_and_full_inventory(model_scope):
    result = ask('Hur många rör finns och ser du problem med rören?')
    assert result['remainingQuestion'] == 'ser du problem med rören'
    assert result['toolResults'][0]['calculation']['value'] == 12
    assert result['scope']['objectRef'] is None
    assert '12 st' in result['toolAnswer']
    assert 'calculation' not in result
    indices = [source['index'] for source in result['results']]
    assert indices == list(range(1, len(indices) + 1))


def test_explicit_object_scope_is_preserved_for_mixed_inventory(model_scope):
    reference = {'versionId': 'v1', 'objectId': '0'}
    result = ask('Hur många rör finns och ser du problem med rören?', object_ref=reference)
    assert result['toolResults'][0]['calculation']['value'] == 1
    assert result['scope']['objectRef'] == reference


def test_floor_counts_are_per_revision_and_unknown_is_not_zero(model_scope):
    result = ask('Hur många våningar finns och ser du problem med rören?')
    assert result['toolResults'][0]['models'][0]['count'] == 3
    assert 'inte ett deduplicerat' in result['toolAnswer']
    model_scope['files'][0]['manifest'].pop('levels')
    result = ask('Hur många våningar finns?')
    assert result['toolResults'][0]['models'][0]['count'] is None
    assert result['toolResults'][0]['status'] == 'partial'


def test_unversioned_floor_metadata_cannot_claim_zero(model_scope):
    model_scope['files'][0]['generationId'] = None
    model_scope['files'][0]['manifest']['levels'] = []
    result = ask('Hur många våningar finns?')
    assert result['toolResults'][0]['models'][0]['count'] is None


def test_qualified_counts_never_become_unqualified_totals():
    plan = chat_tools.plan_tools('Hur många rör med diameter över 50 mm finns och ser du problem här?')
    assert plan.calls == ()
    assert 'diameter över 50 mm' in plan.remainder
    assert chat_tools.plan_tools('Hur många rör finns?').calls == ()


def test_two_count_clauses_both_execute_and_keep_independent_citations(model_scope):
    result = ask('Hur många rör finns och hur många dörrar finns?')
    assert [tool['calculation']['value'] for tool in result['toolResults']] == [12, 0]
    assert 'remainingQuestion' not in result


def test_geometry_jobs_are_frozen_idempotent_and_refuse_selected_pair(model_scope, tmp_path):
    database = Database('sqlite:///:memory:', tmp_path)
    database.migrate()
    with database.transaction() as session:
        session.add(Building(id='building', name='Fixture', levels=[]))
        session.flush()
        first = ask('Starta geometrikontroll av valda modeller', session)
        second = ask('Starta geometrikontroll av valda modeller', session)
        job = session.scalar(select(Job))
        assert first['toolResults'][0]['jobId'] == second['toolResults'][0]['jobId'] == job.id
        assert job.payload['sourceSnapshots'] == [{'versionId': 'v1', 'generationId': 'g1'}]
        assert job.payload['traceId'] == 'trace'
        assert 'conversation:request' not in str(job.payload)
        assert len(list(session.scalars(select(Job)))) == 1
        denied = ask('Starta geometrikontroll', session, object_ref={'versionId': 'v1', 'objectId': '0'})
        assert denied['toolResults'][0]['status'] == 'unsupported'
        assert len(list(session.scalars(select(Job)))) == 1
    database.engine.dispose()


def test_explicit_empty_scope_cannot_queue_geometry(model_scope):
    model_scope['files'] = []
    result = ask('Starta geometrikontroll')
    assert result['toolResults'][0]['status'] == 'unavailable'
    assert 'Ingen modell' in result['toolAnswer']
