"""Workspace schema v2 and SQLAlchemy transactions (SQLite development/PostgreSQL)."""
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import os
import uuid

from sqlalchemy import JSON, ForeignKey, Integer, String, Text, UniqueConstraint, create_engine, event, inspect, select, update
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from sqlalchemy.pool import StaticPool


def uid():
    return str(uuid.uuid4())


def now():
    return datetime.now(timezone.utc).isoformat()


class Base(DeclarativeBase):
    pass


class SchemaVersion(Base):
    __tablename__ = 'workspace_schema_version'
    version: Mapped[int] = mapped_column(Integer, primary_key=True)


class Building(Base):
    __tablename__ = 'workspace_buildings'
    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(300))
    levels: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[str] = mapped_column(String(40), default=now)


class Document(Base):
    __tablename__ = 'workspace_documents'
    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=uid)
    building_id: Mapped[str] = mapped_column(ForeignKey('workspace_buildings.id'), index=True)
    title: Mapped[str] = mapped_column(String(300))
    kind: Mapped[str] = mapped_column(String(30))
    discipline: Mapped[str] = mapped_column(String(100), default='')
    level_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    current_version_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    current_sequence: Mapped[int] = mapped_column(Integer, default=0)
    entity_revision: Mapped[int] = mapped_column(Integer, default=1)
    archived: Mapped[int] = mapped_column(Integer, default=0)


class Version(Base):
    __tablename__ = 'workspace_versions'
    __table_args__ = (UniqueConstraint('document_id', 'sequence'),)
    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=uid)
    document_id: Mapped[str] = mapped_column(ForeignKey('workspace_documents.id'), index=True)
    sequence: Mapped[int] = mapped_column(Integer)
    revision: Mapped[str] = mapped_column(String(100))
    filename: Mapped[str] = mapped_column(String(300))
    sha256: Mapped[str] = mapped_column(String(64))
    blob_path: Mapped[str] = mapped_column(Text)
    page_count: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(30), default='uploaded')
    index_status: Mapped[str] = mapped_column(String(30), default='queued')
    generation_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    active_job_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    manifest: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[str] = mapped_column(String(40), default=now)


class Generation(Base):
    __tablename__ = 'workspace_generations'
    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=uid)
    version_id: Mapped[str] = mapped_column(ForeignKey('workspace_versions.id'), index=True)
    config: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(30), default='running')
    created_at: Mapped[str] = mapped_column(String(40), default=now)


class Page(Base):
    __tablename__ = 'workspace_pages'
    __table_args__ = (UniqueConstraint('version_id', 'number'),)
    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=uid)
    version_id: Mapped[str] = mapped_column(ForeignKey('workspace_versions.id'), index=True)
    number: Mapped[int] = mapped_column(Integer)
    metadata_json: Mapped[dict] = mapped_column(JSON)


class Chunk(Base):
    __tablename__ = 'workspace_chunks'
    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=uid)
    generation_id: Mapped[str] = mapped_column(ForeignKey('workspace_generations.id'), index=True)
    version_id: Mapped[str] = mapped_column(ForeignKey('workspace_versions.id'), index=True)
    page: Mapped[int] = mapped_column(Integer)
    content: Mapped[str] = mapped_column(Text)


class Entity(Base):
    """Versioned JSON aggregates; server owns kind, relationships and revision."""
    __tablename__ = 'workspace_entities'
    __table_args__ = (UniqueConstraint('building_id', 'kind', 'request_key'),)
    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=uid)
    building_id: Mapped[str] = mapped_column(ForeignKey('workspace_buildings.id'), index=True)
    kind: Mapped[str] = mapped_column(String(40), index=True)
    parent_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    request_key: Mapped[str | None] = mapped_column(String(300), nullable=True)
    request_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    entity_revision: Mapped[int] = mapped_column(Integer, default=1)
    data: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[str] = mapped_column(String(40), default=now)


class EntityRevision(Base):
    """Immutable evidence; entity_id deliberately survives deletion of the current row."""
    __tablename__ = 'workspace_entity_revisions'
    __table_args__ = (UniqueConstraint('entity_id', 'entity_revision'),)
    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=uid)
    building_id: Mapped[str] = mapped_column(ForeignKey('workspace_buildings.id'), index=True)
    entity_id: Mapped[str] = mapped_column(String(64), index=True)
    kind: Mapped[str] = mapped_column(String(40), index=True)
    entity_revision: Mapped[int] = mapped_column(Integer)
    operation: Mapped[str] = mapped_column(String(40))
    snapshot: Mapped[dict] = mapped_column(JSON)
    recorded_at: Mapped[str] = mapped_column(String(40), default=now)


class Job(Base):
    __tablename__ = 'workspace_jobs'
    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=uid)
    building_id: Mapped[str] = mapped_column(ForeignKey('workspace_buildings.id'), index=True)
    type: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(30), default='queued', index=True)
    step: Mapped[str] = mapped_column(String(100), default='queued')
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    payload: Mapped[dict] = mapped_column(JSON)
    result: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    claim_token: Mapped[str | None] = mapped_column(String(64), nullable=True)
    lease_until: Mapped[str | None] = mapped_column(String(40), nullable=True)
    created_at: Mapped[str] = mapped_column(String(40), default=now)


class Database:
    def __init__(self, url=None, root=None):
        self.root = Path(root or os.getenv('PERSIST_DIR') or Path(__file__).parents[2] / '.workspace-data') / 'workspace'
        self.root.mkdir(parents=True, exist_ok=True)
        url = url or os.getenv('DATABASE_URL') or f'sqlite:///{self.root / "workspace.db"}'
        if url.startswith('postgres://'):
            url = url.replace('postgres://', 'postgresql+psycopg://', 1)
        elif url.startswith('postgresql://'):
            url = url.replace('postgresql://', 'postgresql+psycopg://', 1)
        options = {'connect_args': {'check_same_thread': False, 'timeout': 30}} if url.startswith('sqlite') else {'pool_pre_ping': True}
        if url in ('sqlite://', 'sqlite:///:memory:'):
            options['poolclass'] = StaticPool
        self.engine = create_engine(url, **options)
        if url.startswith('sqlite'):
            @event.listens_for(self.engine, 'connect')
            def sqlite_pragmas(connection, _):
                connection.execute('PRAGMA foreign_keys=ON')
                connection.execute('PRAGMA busy_timeout=30000')
        self.sessions = sessionmaker(self.engine, expire_on_commit=False)

    def migrate(self, *, seed_demo=False):
        # Check before create_all: starting a new app must not partially upgrade v1.
        if inspect(self.engine).has_table(SchemaVersion.__tablename__):
            with self.engine.connect() as connection:
                versions = set(connection.scalars(select(SchemaVersion.version)))
            if versions and versions != {2}:
                raise RuntimeError('Workspace schema upgrade required; run python -m workspace.cli.maintenance upgrade explicitly.')
        Base.metadata.create_all(self.engine)
        with self.transaction() as session:
            versions = session.query(SchemaVersion).all()
            if versions and {row.version for row in versions} != {2}:
                raise RuntimeError('Unsupported workspace schema; run the matching explicit migration.')
            if not versions:
                session.add(SchemaVersion(version=2))
            if seed_demo and not session.get(Building, 'demo-building'):
                session.add(Building(id='demo-building', name='Byggnad A', levels=[{'id': 'plan1', 'name': 'Plan 1', 'elevation': 0}, {'id': 'plan2', 'name': 'Plan 2', 'elevation': 3.5}]))

    def upgrade(self):
        """Explicit, additive v1 -> v2 upgrade. Run with application writers stopped."""
        if not inspect(self.engine).has_table(SchemaVersion.__tablename__):
            raise RuntimeError('No workspace schema exists to upgrade')
        with self.engine.connect() as connection:
            versions = set(connection.scalars(select(SchemaVersion.version)))
        if versions == {2}:
            return {'schemaVersion': 2, 'baselines': 0}
        if versions != {1}:
            raise RuntimeError('Unsupported workspace schema for upgrade')
        EntityRevision.__table__.create(self.engine, checkfirst=True)
        from workspace.core.history import ensure_baseline
        from workspace.models.generations import freeze_current_model_generation
        from copy import deepcopy
        with self.transaction() as session:
            # Lock the schema row on both SQLite and PostgreSQL.
            session.execute(update(SchemaVersion).where(SchemaVersion.version == 1).values(version=1))
            count = 0
            for row in session.scalars(select(Entity).where(Entity.kind.in_(('issue', 'annotation')))):
                if ensure_baseline(session, row):
                    count += 1
            model_versions = session.scalars(select(Version).join(Document, Version.document_id == Document.id)
                                             .where(Document.kind == 'model', Version.status == 'ready'))
            for version in model_versions:
                if version.manifest and not version.generation_id:
                    generation = Generation(version_id=version.id, status='ready',
                                            config={'parser': 'legacy-manifest-baseline',
                                                    'baselineRecordedAt': now(), 'manifest': deepcopy(version.manifest)})
                    session.add(generation)
                    session.flush()
                    version.generation_id = generation.id
                else:
                    freeze_current_model_generation(session, version)
            session.execute(update(SchemaVersion).where(SchemaVersion.version == 1).values(version=2))
        return {'schemaVersion': 2, 'baselines': count}

    @contextmanager
    def transaction(self):
        with self.sessions() as session:
            with session.begin():
                yield session
