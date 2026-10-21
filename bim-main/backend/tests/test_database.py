from sqlalchemy import select

from workspace.db import Building, Database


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
