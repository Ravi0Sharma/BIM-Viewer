from sqlalchemy import select

from workspace.core.db import Building
from workspace.core.db import Database
from workspace.core import db as db_module


def test_default_storage_root_stays_under_backend_after_package_move(tmp_path, monkeypatch):
    monkeypatch.delenv('PERSIST_DIR', raising=False)
    monkeypatch.setattr(db_module, '__file__', str(tmp_path / 'backend/workspace/core/db.py'))
    db = Database('sqlite:///:memory:')
    try:
        assert db.root == tmp_path / 'backend/.workspace-data/workspace'
        assert db.root.is_dir()
    finally:
        db.engine.dispose()


def test_normal_migration_stays_empty_after_restart(tmp_path):
    db = Database(f'sqlite:///{tmp_path / "workspace.db"}', tmp_path)
    db.migrate()
    db.migrate()
    with db.transaction() as session:
        assert list(session.scalars(select(Building))) == []


def test_demo_requires_explicit_seed_and_is_not_recreated(tmp_path):
    db = Database(f'sqlite:///{tmp_path / "workspace.db"}', tmp_path)
    db.migrate(seed_demo=True)
    db.migrate(seed_demo=True)
    with db.transaction() as session:
        assert len(list(session.scalars(select(Building)))) == 1
        session.delete(session.get(Building, 'demo-building'))
    db.migrate()
    with db.transaction() as session:
        assert list(session.scalars(select(Building))) == []
