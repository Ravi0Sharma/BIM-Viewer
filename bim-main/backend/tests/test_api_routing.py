"""Shared route registration must preserve per-application dependencies."""
from fastapi.testclient import TestClient
from sqlalchemy import select

from workspace.core.db import Building
from workspace.core.db import Database
from workspace.app.main import create_app
from workspace.app.main import get_database


def test_shared_routers_keep_app_databases_separate(tmp_path, monkeypatch):
    monkeypatch.setenv('SITE_PASSWORD', '')
    monkeypatch.setenv('WORKSPACE_RUN_WORKER', '0')
    first_app = create_app(f'sqlite:///{tmp_path / "first.db"}', tmp_path / 'first')
    second_app = create_app(f'sqlite:///{tmp_path / "second.db"}', tmp_path / 'second')
    with TestClient(first_app) as first, TestClient(second_app) as second:
        created = first.post('/api/v1/buildings', json={'name': 'Första byggnaden'})
        assert created.status_code == 201
        assert first.get('/api/v1/buildings').json() == [created.json()]
        assert second.get('/api/v1/buildings').json() == []
        assert second.get(f'/api/v1/buildings/{created.json()["id"]}/workspace').status_code == 404
        assert first.get(f'/api/v1/buildings/{created.json()["id"]}/workspace').status_code == 200


def test_legacy_database_override_reaches_extracted_routes(tmp_path, monkeypatch):
    monkeypatch.setenv('SITE_PASSWORD', '')
    monkeypatch.setenv('WORKSPACE_RUN_WORKER', '0')
    database = Database(f'sqlite:///{tmp_path / "override.db"}', tmp_path / 'override')
    database.migrate()
    app = create_app(f'sqlite:///{tmp_path / "application.db"}', tmp_path / 'application')
    app.dependency_overrides[get_database] = lambda: database
    try:
        with TestClient(app) as client:
            created = client.post('/api/v1/buildings', json={'name': 'Override-byggnaden'})
            assert created.status_code == 201
            assert client.get('/api/v1/buildings').json() == [created.json()]
            with app.state.database.transaction() as session:
                assert list(session.scalars(select(Building))) == []
            with database.transaction() as session:
                assert session.get(Building, created.json()['id']).name == 'Override-byggnaden'
    finally:
        database.engine.dispose()
