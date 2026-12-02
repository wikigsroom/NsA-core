"""Durable facts. Mutations use revision compare-and-swap, including SQLite development."""
from __future__ import annotations
import json
import time
import unicodedata
from datetime import datetime, timezone
from sqlalchemy import BigInteger, Integer, String, Text, Index, create_engine, event, select, update, inspect, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

class Base(DeclarativeBase):
    pass

class Record(Base):
    __tablename__ = 'records'
    kind: Mapped[str] = mapped_column(String(40), primary_key=True)
    identity: Mapped[str] = mapped_column(String(160), primary_key=True)
    revision: Mapped[int] = mapped_column(Integer, default=1)
    state: Mapped[str] = mapped_column(String(40), default='draft', index=True)
    owner: Mapped[str] = mapped_column(String(200), default='')
    payload: Mapped[str] = mapped_column(Text, default='{}')
    created: Mapped[int] = mapped_column(BigInteger, default=lambda: int(time.time()))
    updated: Mapped[int] = mapped_column(BigInteger, default=lambda: int(time.time()))
    game_key: Mapped[str] = mapped_column(String(160), default='', server_default='')
    related_key: Mapped[str] = mapped_column(String(160), default='', server_default='')
    build_key: Mapped[str] = mapped_column(String(160), default='', server_default='')
    visibility: Mapped[str] = mapped_column(String(40), default='', server_default='')
    search_text: Mapped[str] = mapped_column(Text, default='', server_default='')
    genre: Mapped[str] = mapped_column(String(40), default='', server_default='')
    valid_from: Mapped[str] = mapped_column(String(40), default='', server_default='')
    valid_until: Mapped[str] = mapped_column(String(40), default='9999', server_default='9999')
    expires_at: Mapped[int] = mapped_column(BigInteger, default=0, server_default='0')
    regions_key: Mapped[str] = mapped_column(Text, default='', server_default='')
    __table_args__ = (
        Index('ix_records_kind_game_state', 'kind', 'game_key', 'state', 'created', 'identity'),
        Index('ix_records_kind_related', 'kind', 'related_key'),
        Index('ix_records_kind_build', 'kind', 'build_key'),
        Index('ix_records_kind_created', 'kind', 'created', 'identity'),
        Index('ix_records_kind_expiry', 'kind', 'expires_at'),
    )

    def data(self) -> dict:
        return json.loads(self.payload)

class Audit(Base):
    __tablename__ = 'audit'
    identity: Mapped[str] = mapped_column(String(40), primary_key=True)
    actor: Mapped[str] = mapped_column(String(200), index=True)
    action: Mapped[str] = mapped_column(String(120))
    target: Mapped[str] = mapped_column(String(200))
    request_id: Mapped[str] = mapped_column(String(50))
    occurred: Mapped[int] = mapped_column(BigInteger, index=True)
    payload: Mapped[str] = mapped_column(Text)

class CatalogueEntry(Base):
    __tablename__ = 'catalogue_entries'
    snapshot_id: Mapped[str] = mapped_column(String(160), primary_key=True)
    ordinal: Mapped[int] = mapped_column(Integer, primary_key=True)
    release_id: Mapped[str] = mapped_column(String(160))
    game_payload: Mapped[str] = mapped_column(Text)
    release_payload: Mapped[str] = mapped_column(Text)
    manifest_payload: Mapped[str] = mapped_column(Text)
    release_updated: Mapped[int] = mapped_column(BigInteger)
    evidence_id: Mapped[str | None] = mapped_column(String(160), nullable=True)


class OperationalCounter(Base):
    __tablename__ = 'operational_counters'
    minute: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    category: Mapped[str] = mapped_column(String(32), primary_key=True)
    outcome: Mapped[str] = mapped_column(String(24), primary_key=True)
    release_id: Mapped[str] = mapped_column(String(160), primary_key=True, default='')
    app_version: Mapped[str] = mapped_column(String(24), primary_key=True, default='')
    device_bucket: Mapped[str] = mapped_column(String(80), primary_key=True, default='')
    source: Mapped[str] = mapped_column(String(24), primary_key=True)
    count: Mapped[int] = mapped_column(BigInteger, default=0)

class Conflict(Exception):
    pass

def connect(url: str):
    engine = create_engine(url, pool_pre_ping=True, connect_args={'check_same_thread': False, 'timeout': 30} if url.startswith('sqlite') else {})
    if url.startswith('sqlite'):
        @event.listens_for(engine, 'connect')
        def configure(connection, _):
            connection.execute('PRAGMA journal_mode=WAL')
            connection.execute('PRAGMA foreign_keys=ON')
            connection.execute('PRAGMA busy_timeout=30000')
    return engine, sessionmaker(bind=engine, expire_on_commit=False)

def create(db, kind: str, identity: str, payload: dict, owner='', state='draft') -> Record:
    if db.get(Record, (kind, identity)):
        raise Conflict('Identity already exists')
    row = Record(kind=kind, identity=identity, payload=json.dumps(payload, separators=(',', ':')), owner=owner, state=state, revision=1, **projection(kind, identity, payload))
    db.add(row)
    db.flush()
    bump_catalogue(db, kind)
    return row

def change(db, row: Record, expected: int, data: dict, state: str | None = None) -> Record:
    if row.kind == 'release' and row.state == 'blocked' and state == 'unlisted':
        raise Conflict('A serious block requires independent restoration approval before unlisting')
    now = int(time.time())
    result = db.execute(update(Record).where(Record.kind == row.kind, Record.identity == row.identity, Record.revision == expected).values(
        payload=json.dumps(data, separators=(',', ':')), revision=expected + 1, state=state or row.state, updated=now,
        **projection(row.kind, row.identity, data)), execution_options={'synchronize_session': False})
    if result.rowcount != 1:
        raise Conflict('Revision changed; reload before retrying')
    db.expire(row)
    db.refresh(row)
    bump_catalogue(db, row.kind)
    return row


def bump_catalogue(db, kind):
    if kind not in {'game', 'release', 'manifest', 'rights', 'evidence'}:
        return
    from sqlalchemy.dialects.sqlite import insert as sqlite_insert
    from sqlalchemy.dialects.postgresql import insert as postgres_insert
    insert = postgres_insert if db.bind.dialect.name == 'postgresql' else sqlite_insert
    db.execute(insert(Record).values(kind='catalogue_generation', identity='global', payload='{}', state='active', revision=1)
               .on_conflict_do_update(index_elements=['kind', 'identity'], set_={'revision': Record.revision + 1}))

def rows(db, kind: str):
    return list(db.scalars(select(Record).where(Record.kind == kind).order_by(Record.created.desc(), Record.identity)))

def related_rows(db, kind, key):
    return list(db.scalars(select(Record).where(Record.kind == kind, Record.related_key == key).order_by(Record.created.desc(), Record.identity)))

def utc_bound(value, default):
    if value is None: return default
    return datetime.fromisoformat(value.replace('Z', '+00:00')).astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')

def normalize_search(value):
    return unicodedata.normalize('NFKC', value).casefold().strip()


def projection(kind, identity, data):
    from .regions import region_key
    expires = data.get('retention_until', data.get('expires', 0))
    if kind == 'worker_heartbeat': expires = data.get('observed_at', 0) + 90
    if kind == 'operation': expires = data.get('lease_until', 0)
    if not isinstance(expires, (int, float)) or not -(2**63) < expires < 2**63: raise ValueError('Invalid expiry timestamp')
    return {'game_key': identity if kind == 'game' else data.get('game_id', ''),
            'related_key': data.get('rights_record_id', '') if kind == 'release' else data.get('release_id', '') if kind in ('evidence', 'download', 'observation') else data.get('target_id', '') if kind == 'operation' else data.get('diagnostic_upload_id', '') if kind == 'feedback' else data.get('scope_key', '') if kind == 'catalogue_snapshot' else '',
            'build_key': data.get('build_id', '') if kind == 'release' else str(data.get('catalogue_generation', '')) if kind == 'catalogue_snapshot' else data.get('metadata', {}).get('apk', {}).get('object_id', '') if kind == 'app_update_candidate' else str(data.get('app_version_code', '')) if kind == 'evidence' else str(data.get('version_code', '')) if kind == 'app_update' else '',
            'visibility': data.get('result', '') if kind == 'evidence' else data.get('channel', ''), 'genre': data.get('genre', '') if kind == 'game' else '',
            'search_text': normalize_search(' '.join([data.get('name', ''), *data.get('aliases', [])])) if kind == 'game' else '',
            'valid_from': utc_bound(data.get('valid_from'), ''), 'valid_until': utc_bound(data.get('valid_until'), '9999'), 'expires_at': int(expires),
            'regions_key': region_key(data.get('regions', [])) if kind == 'rights' else ''}

def migrate_schema(engine):
    """Additive projection migration; immutable payloads and revisions are preserved."""
    Base.metadata.create_all(engine)
    fields = {'game_key': "VARCHAR(160) NOT NULL DEFAULT ''", 'related_key': "VARCHAR(160) NOT NULL DEFAULT ''",
              'build_key': "VARCHAR(160) NOT NULL DEFAULT ''",
              'visibility': "VARCHAR(40) NOT NULL DEFAULT ''", 'search_text': "TEXT NOT NULL DEFAULT ''", 'genre': "VARCHAR(40) NOT NULL DEFAULT ''",
              'valid_from': "VARCHAR(40) NOT NULL DEFAULT ''", 'valid_until': "VARCHAR(40) NOT NULL DEFAULT '9999'", 'expires_at': 'BIGINT NOT NULL DEFAULT 0',
              'regions_key': "TEXT NOT NULL DEFAULT ''"}
    with engine.begin() as connection:
        if engine.dialect.name == 'postgresql': connection.execute(text('SELECT pg_advisory_xact_lock(793115831)'))
        existing = {c['name'] for c in inspect(connection).get_columns('records')}
        changed = any(name not in existing for name in fields)
        for name, definition in fields.items():
            if name not in existing: connection.execute(text('ALTER TABLE records ADD COLUMN ' + name + ' ' + definition))
        marker = connection.execute(select(Record.payload).where(Record.kind == 'schema', Record.identity == 'catalogue-projection')).scalar()
        backfill = changed or marker is None or json.loads(marker).get('version') != 4
        if backfill:
            records = connection.execute(select(Record.kind, Record.identity, Record.payload)).yield_per(100)
            for kind, identity, payload in records:
                connection.execute(update(Record).where(Record.kind == kind, Record.identity == identity).values(**projection(kind, identity, json.loads(payload))))
            if marker is None:
                connection.execute(Record.__table__.insert().values(kind='schema', identity='catalogue-projection', payload='{"version":4}', state='active'))
            else:
                connection.execute(update(Record).where(Record.kind == 'schema', Record.identity == 'catalogue-projection').values(payload='{"version":4}'))
        if connection.execute(select(Record.identity).where(Record.kind == 'catalogue_generation', Record.identity == 'global')).scalar() is None:
            connection.execute(Record.__table__.insert().values(kind='catalogue_generation', identity='global', payload='{}', state='active'))
        elif backfill:
            connection.execute(update(Record).where(Record.kind == 'catalogue_generation', Record.identity == 'global').values(revision=Record.revision + 1))
        for index in Record.__table__.indexes: index.create(connection, checkfirst=True)

def require_schema(engine):
    if not {'game_key', 'related_key', 'build_key', 'visibility', 'search_text', 'genre', 'valid_from', 'valid_until', 'expires_at', 'regions_key'}.issubset({c['name'] for c in inspect(engine).get_columns('records')}) or not inspect(engine).has_table('catalogue_entries') or not inspect(engine).has_table('operational_counters'):
        raise RuntimeError('Run the additive catalogue migration before starting this service version')
    with engine.connect() as connection:
        marker = connection.execute(select(Record.payload).where(Record.kind == 'schema', Record.identity == 'catalogue-projection')).scalar()
        if marker is None or json.loads(marker).get('version') != 4:
            raise RuntimeError('Run the version-4 catalogue projection backfill before starting')
