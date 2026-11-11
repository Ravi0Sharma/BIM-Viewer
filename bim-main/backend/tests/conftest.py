"""Disable optional native runtime telemetry before PDF fixtures import it."""
import os

from fastapi.testclient import TestClient
import pytest

from workspace.core.db import Base
from workspace.core.db import Database


@pytest.fixture(autouse=True)
def isolate_trace_exports(monkeypatch):
    """A developer's enabled .env must not export tests or append their trace file."""
    monkeypatch.setenv('WORKSPACE_TRACE_LANGFUSE', '0')
    monkeypatch.delenv('WORKSPACE_TRACE_FILE', raising=False)


try:
    import onnxruntime
    onnxruntime.disable_telemetry_events()
except ImportError:
    pass


@pytest.fixture
def client(tmp_path, monkeypatch):
    import openai
    from workspace.retrieval import planner
    from helpers import FakeOpenAI
    monkeypatch.setattr(openai, 'OpenAI', FakeOpenAI)
    # HTTP fixtures exercise the real retrievers without making planning calls.
    # Planner-specific tests use explicit SDK doubles; integration tests can
    # replace this plan to exercise expansion and structured tools.
    monkeypatch.setattr(planner, 'plan_context', lambda frozen, question, **kwargs: {
        'queries': [question], 'structuredQueries': [], 'unresolved': [],
        'status': 'test-double', 'providerCalls': 0})
    monkeypatch.setenv('WORKSPACE_S3_BUCKET', '')
    monkeypatch.setenv('WORKSPACE_ENABLE_DEV_ENDPOINTS', '1')
    monkeypatch.setenv('WORKSPACE_RUN_WORKER', '0')
    monkeypatch.setenv('SITE_PASSWORD', '')
    monkeypatch.setenv('OPENAI_API_KEY', 'synthetic-fake-key')
    from workspace.app.main import create_app
    test_url = os.getenv('WORKSPACE_TEST_DATABASE_URL')
    if test_url:
        from sqlalchemy.engine import make_url
        if not (make_url(test_url).database or '').endswith('_test'):
            raise RuntimeError('WORKSPACE_TEST_DATABASE_URL must point to a dedicated *_test database')
        reset = Database(test_url, tmp_path)
        Base.metadata.drop_all(reset.engine)
        reset.engine.dispose()
    fixture_database = Database(test_url or f'sqlite:///{tmp_path / "test.db"}', tmp_path)
    fixture_database.migrate(seed_demo=True)
    fixture_database.engine.dispose()
    app = create_app(test_url or f'sqlite:///{tmp_path / "test.db"}', tmp_path)
    with TestClient(app) as client:
        yield client
