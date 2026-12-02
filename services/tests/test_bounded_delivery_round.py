"""Host regressions for bounded package I/O, projection migration and retention."""
import builtins
import copy
import hashlib
import io
import json
from pathlib import Path
import sqlite3
import struct
import sys
import time
from types import SimpleNamespace
import zipfile
import pytest
from sqlalchemy import event, select
from catalog.auth import Actor
from catalog.catalogue_query import materialize, page_entries, frozen_summary, admin_scope
from catalog.contracts import validate
from catalog.crypto import canonical
from catalog.db import Record, Audit, change, connect, create, migrate_schema
from catalog.index_store import IndexStore, integer, reap_indexes
from catalog.maintenance_health import summary
from catalog.package_rules import CHUNK, MAX_LONG, safe_path
from catalog.packages import verify_archive
from catalog.zip_budget import preflight_zip
from content_tools.package import package
import worker.main as worker
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'devtools'))
from hall_backup import encrypt_stream, decrypt_stream, restore_extract


def spec():
    return {'game_id': 'bounded-game', 'release_id': 'bounded-release', 'game_version': '1.0', 'channel': 'official', 'required_app_version_code': 3,
        'runtime': {'runtime_api_version': 1, 'runtime_slot_id': 'bounded-slot', 'profile_digest': 'a' * 64, 'module_build_ids': ['b' * 64],
                    'shader_chain_id': 'bounded-chain', 'shader_bundle_version': 1, 'approved_driver_ids': ['system']},
        'save': {'compatibility_group': 'bounded-save', 'compatible_previous_releases': [], 'backup_before_upgrade': True},
        'offline_permitted': True, 'minimum_capability': {'api_level': 31, 'abi': 'arm64-v8a'}}


def entry(path='RomFS/data', size='1'):
    return {'path': path, 'bytes': size, 'sha256': 'a' * 64, 'role': 'resource'}


def index(items):
    return {'index_schema': 1, 'release_id': 'bounded-release', 'file_count': len(items),
            'unpacked_bytes': str(sum(int(i['bytes']) for i in items)), 'files': items}


@pytest.mark.parametrize('items', [
    [entry('a'), entry('a/b')], [entry('a/b'), entry('a')], [entry('RomFS/I'), entry('RomFS/ı')],
    [entry('RomFS/\x85bad')], [entry('RomFS/NUL.txt')], [entry('RomFS/trailing ')],
    [entry('libfake.SO')], [entry(size=str(MAX_LONG + 1))],
])
def test_producer_and_stream_consumer_reject_the_same_invalid_indexes(tmp_path, items):
    data = index(items); source = tmp_path / 'files.json'; source.write_bytes(canonical(data))
    with pytest.raises(ValueError): IndexStore.from_data(data, 'files', tmp_path)
    with pytest.raises(ValueError): IndexStore.from_path(source, 'files')


@pytest.mark.parametrize('raw', [b'{"index_schema":1,"index_schema":1}', b'{"files":[],}', b'{"files":[]}{"next":1}',
    b'{"files":[{"path":"' + b'x' * 9000 + b'"}]}'])
def test_stream_json_rejects_duplicates_trailing_data_and_unbounded_tokens(tmp_path, raw):
    path = tmp_path / 'bad.json'; path.write_bytes(raw)
    with pytest.raises(ValueError): IndexStore.from_path(path, 'files')
    assert not list(tmp_path.glob('nsa-index-*'))


def test_integer_semantics_and_exclusive_serialization(tmp_path):
    assert integer(1.0, 10) == 1
    for bad in (True, float('inf'), 1.1, 10**1000):
        with pytest.raises(ValueError): integer(bad, 10)
    path = tmp_path / 'existing.json'; path.write_bytes(b'keep')
    with IndexStore.from_data(index([entry()]), 'files', tmp_path) as store:
        with pytest.raises(FileExistsError): store.write(path)
    assert path.read_bytes() == b'keep'


def test_large_index_streams_lookups_and_honors_cancellation(tmp_path):
    path = tmp_path / 'large.json'
    with IndexStore('files', tmp_path) as store:
        for number in range(2000): store.append(entry(f'RomFS/{number:05}.bin'))
        store.finish({'index_schema': 1, 'release_id': 'bounded-release', 'file_count': 2000, 'unpacked_bytes': '2000'})
        store.write(path)
    calls = []
    with IndexStore.from_path(path, 'files', lambda: calls.append(True)) as store:
        assert store.rows == 2000 and store.find('RomFS/01999.bin') == (1, 'a' * 64)
    assert len(calls) >= 15
    class Stop(Exception): pass
    def stop(): raise Stop()
    with pytest.raises(Stop): IndexStore.from_path(path, 'files', stop)
    assert not list(tmp_path.glob('nsa-index-*'))


def test_cache_reaper_never_deletes_an_active_verifier(tmp_path):
    with IndexStore('files', tmp_path) as store:
        cache = Path(store.temporary.name)
        reap_indexes(tmp_path, time.time() + 172800)
        assert cache.is_dir()
    abandoned = tmp_path / 'nsa-index-abandoned'; abandoned.mkdir(); (abandoned / 'lease').write_bytes(b'1'); (abandoned / 'index.sqlite').write_bytes(b'partial')
    reap_indexes(tmp_path, time.time() + 172800)
    assert not abandoned.exists()


def test_worker_reads_fixed_buffers_for_a_multi_chunk_archive(tmp_path, monkeypatch):
    source = tmp_path / 'source'; source.mkdir()
    with (source / 'large.bin').open('wb') as stream:
        for _ in range(10): stream.write(b'x' * 1024**2)
    folder = tmp_path / 'package'; manifest = package(source, folder, spec())
    sizes = []
    class Guard:
        def __init__(self, stream): self.stream = stream
        def __enter__(self): return self
        def __exit__(self, *args): self.stream.close()
        def read(self, size=-1):
            assert 0 <= size <= 1024**2
            sizes.append(size); return self.stream.read(size)
        def tell(self): return self.stream.tell()
    monkeypatch.setattr('catalog.packages.open', lambda *args, **kwargs: Guard(builtins.open(*args, **kwargs)), raising=False)
    with IndexStore.from_path(folder / 'bounded-release-files.json', 'files') as files, IndexStore.from_path(folder / 'bounded-release-chunks.json', 'chunks') as chunks:
        assert verify_archive(folder / 'bounded-release-archive.zip', manifest, files, chunks)['archive_verified']
    assert max(sizes) == 1024**2 and len(sizes) > 10


@pytest.mark.parametrize('mutation', ['huge', 'short-nonfinal', 'wrong-offset', 'wrong-summary'])
def test_chunk_geometry_is_rejected_before_archive_reads(tmp_path, mutation):
    chunks = {'index_schema': 1, 'object_id': 'archive', 'bytes': str(CHUNK + 1), 'chunk_size_bytes': str(CHUNK),
              'chunks': [{'index': 0, 'offset_bytes': '0', 'length_bytes': str(CHUNK), 'sha256': 'a' * 64},
                         {'index': 1, 'offset_bytes': str(CHUNK), 'length_bytes': '1', 'sha256': 'b' * 64}]}
    if mutation == 'huge': chunks['chunks'][0]['length_bytes'] = str(2**40)
    if mutation == 'short-nonfinal': chunks['chunks'][0]['length_bytes'] = str(CHUNK - 1)
    if mutation == 'wrong-offset': chunks['chunks'][1]['offset_bytes'] = '0'
    if mutation == 'wrong-summary': chunks['bytes'] = str(CHUNK)
    with pytest.raises(ValueError): IndexStore.from_data(chunks, 'chunks', tmp_path)


def test_zip_directory_budget_and_classic_65535_boundary(tmp_path):
    path = tmp_path / 'many.zip'
    # Write metadata directly: no ZipFile allocation is needed to test its preflight.
    with path.open('wb') as stream:
        for number in range(65535):
            name = str(number).encode()
            stream.write(struct.pack('<4s6H3L5H2L', b'PK\x01\x02', 20, 20, 0, 0, 0, 0, 0, 0, 0, len(name), 0, 0, 0, 0, 0, 0)); stream.write(name)
        size = stream.tell()
        stream.write(struct.pack('<4s4H2LH', b'PK\x05\x06', 0, 0, 65535, 65535, size, 0, 0))
    assert preflight_zip(path)['entries'] == 65535
    with pytest.raises(ValueError, match='budget'): preflight_zip(path, maximum_entries=100)
    with pytest.raises(ValueError, match='budget'): preflight_zip(path, maximum_directory=100)


def test_legacy_projection_migration_preserves_authoritative_bytes_and_revision(tmp_path):
    path = tmp_path / 'old.db'
    payload = '{ "game_id": "retained", "name": "Original", "genre": "puzzle" }'
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE records(kind VARCHAR(40) NOT NULL,identity VARCHAR(160) NOT NULL,revision INTEGER NOT NULL,state VARCHAR(40) NOT NULL,owner VARCHAR(200) NOT NULL,payload TEXT NOT NULL,created BIGINT NOT NULL,updated BIGINT NOT NULL,PRIMARY KEY(kind,identity))')
        db.execute('INSERT INTO records VALUES(?,?,?,?,?,?,?,?)', ('game', 'retained', 7, 'draft', 'owner', payload, 10, 20))
    engine, sessions = connect('sqlite:///' + path.as_posix())
    try:
        migrate_schema(engine); migrate_schema(engine)
        with sessions() as db:
            row = db.get(Record, ('game', 'retained'))
            assert (row.payload, row.revision, row.updated) == (payload, 7, 20)
            assert row.game_key == 'retained' and row.search_text == 'original'
            change(db, row, 7, {**row.data(), 'name': 'Changed'})
            assert row.search_text == 'changed' and row.revision == 8
    finally: engine.dispose()


def seed_catalogue(db, count=100):
    for n in range(count):
        game, release = f'game-{n:05}', f'release-{n:05}'
        create(db, 'game', game, {'game_id': game, 'name': game, 'genre': 'puzzle'})
        create(db, 'rights', 'rights-' + game, {'game_id': game, 'valid_from': '2026-01-01T08:00:00+08:00'}, state='approved')
        create(db, 'release', release, {'game_id': game, 'release_id': release, 'channel': 'official', 'rights_record_id': 'rights-' + game, 'build_id': 'build-' + game}, state='published')
        create(db, 'manifest', release, {'required_app_version_code': 1, 'archive': {'bytes': '100'},
            'runtime': {'runtime_api_version': 1, 'runtime_slot_id': 'synthetic-slot', 'profile_digest': 'a' * 64,
                'module_build_ids': ['b' * 64], 'shader_chain_id': 'synthetic-chain', 'shader_bundle_version': 1, 'approved_driver_ids': ['system']},
            'minimum_capability': {'api_level': 31, 'abi': 'arm64-v8a'}})


def test_snapshot_is_frozen_with_bounded_page_queries_and_scoped_admin(system):
    platform, _, _ = system
    with platform.sessions.begin() as db:
        seed_catalogue(db)
        actor = Actor('player', set(), set())
        assert materialize(db, 'snapshot', actor, '', '', '2026-12-02T00:00:00Z') == 100
        game = db.get(Record, ('game', 'game-00000')); change(db, game, game.revision, {**game.data(), 'name': 'Changed'})
        calls = []
        def observe(*args): calls.append(True)
        event.listen(db.bind, 'before_cursor_execute', observe)
        try:
            page = page_entries(db, 'snapshot', 0, 24)
            summaries = [frozen_summary(row, '2026-12-02T00:00:00Z', lambda t: '2026-12-02T00:00:00Z') for row in page]
        finally: event.remove(db.bind, 'before_cursor_execute', observe)
        assert len(summaries) == 24 and len(calls) == 1
        assert all(item['name'] == item['game_id'] for item in summaries)
        frozen = page_entries(db, 'snapshot', 0, 100)
        assert next(json.loads(item.game_payload)['name'] for item in frozen if item.release_id == 'release-00000') == 'game-00000'
        create(db, 'build', 'build-game-00000', {})
        create(db, 'evidence', 'proof', {'release_id': 'release-00000'})
        create(db, 'operation', 'op', {'target_id': 'build-game-00000'})
        scoped = Actor('scoped', {'viewer'}, set(), game_ids={'game-00000'})
        result = list(db.scalars(select(Record).where(Record.kind.in_(['build', 'evidence', 'operation']), admin_scope(db, scoped))))
        assert {r.identity for r in result} == {'build-game-00000', 'proof', 'op'}


def test_retention_failure_is_separate_from_heartbeat_and_next_success_is_audited(system, monkeypatch, caplog):
    platform, client, tokens = system
    original = worker._maintenance
    def failure(_): raise OSError('private/path/with/secret')
    monkeypatch.setattr(worker, '_maintenance', failure)
    with pytest.raises(OSError): worker.maintenance(platform)
    with platform.sessions() as db:
        state = summary(db)
        assert state['status'] == 'degraded' and state['consecutive_failures'] == 1 and state['last_success_epoch'] == 0
        validate(state, 'domain.schema.json#/$defs/HealthSummary/properties/retention')
    assert 'private/path' not in caplog.text
    monkeypatch.setattr(worker, '_maintenance', original)
    worker.maintenance(platform)
    with platform.sessions() as db:
        assert summary(db)['status'] == 'healthy' and summary(db)['consecutive_failures'] == 0
        actions = [row.action for row in db.scalars(select(Audit))]
        assert actions.count('retention_attempt') == 2 and actions.count('retention_policy_changed') == 1


def test_encrypted_restore_rejects_expansion_budget_without_creating_destination(tmp_path):
    plain = io.BytesIO()
    with zipfile.ZipFile(plain, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('database.dump', b'0' * 1024**2)
    key = tmp_path / 'key'; key.write_bytes(b'k' * 32)
    encrypted = tmp_path / 'backup';
    with encrypted.open('wb') as stream: encrypt_stream(io.BytesIO(plain.getvalue()), stream, key.read_bytes())
    destination = tmp_path / 'isolated'
    with pytest.raises(ValueError, match='budget'): restore_extract(encrypted, destination, key, maximum_unpacked=1024)
    assert not destination.exists() and not list(tmp_path.glob('restore-*'))
    output = io.BytesIO()
    with pytest.raises(ValueError, match='budget'): decrypt_stream(io.BytesIO(encrypted.read_bytes()), output, key.read_bytes(), maximum_bytes=1)
    assert not output.getvalue()


def test_late_local_diagnostic_upload_cannot_recreate_expired_bytes(system):
    import asyncio
    import httpx
    from test_distribution import bootstrap, call
    platform, client, _ = system
    token = bootstrap(platform, client, False); raw = b'synthetic-expiring-upload'
    response = call(client, token, '/v1/diagnostic-uploads', {'bytes': str(len(raw)), 'sha256': hashlib.sha256(raw).hexdigest(),
        'content_type': 'application/zip', 'consent_version': '1', 'consented_at': '2026-12-02T00:00:00Z'})
    assert response.is_success, response.text
    grant = response.json(); upload_id = grant['upload_id']
    def expire():
        with platform.sessions.begin() as db:
            row = db.get(Record, ('diagnostic', upload_id)); change(db, row, row.revision, {**row.data(), 'expires': int(time.time()) - 1})
        worker.maintenance(platform)
    async def stream():
        yield raw[:5]
        await asyncio.to_thread(expire)
        yield raw[5:]
    async def upload():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=client.app), base_url='https://testserver') as connection:
            return await connection.put(grant['upload_url'], content=stream())
    result = asyncio.run(upload())
    assert result.status_code == 403
    assert not platform.objects.path(upload_id).exists()
    assert not list((platform.settings.local_root / 'objects').glob('incoming-*'))
    with platform.sessions() as db: assert db.get(Record, ('diagnostic', upload_id)).state == 'expired'


def test_retention_policy_audit_preserves_old_and_new_values(system):
    from dataclasses import replace
    platform, _, _ = system
    worker.maintenance(platform)
    platform.settings = replace(platform.settings, diagnostic_retention_days=14)
    worker.maintenance(platform)
    with platform.sessions() as db:
        changes = [json.loads(row.payload) for row in db.scalars(select(Audit).where(Audit.action == 'retention_policy_changed'))]
        latest = next(row for row in changes if row['previous_policy'] is not None)
        assert latest['previous_policy']['diagnostic_retention_days'] == 30
        assert latest['policy']['diagnostic_retention_days'] == 14


def test_new_private_owner_and_public_session_diagnostic_contracts():
    validate({'owner_schema': 1, 'operation_id': 'operation', 'staging': 'import-operation'}, 'local-records.schema.json')
    trace = {'trace_schema': 1, 'session_id': 'session', 'core_revision': 'a' * 40, 'phases': [
        {'phase': 'interactive', 'observed_at': '2026-12-02T00:00:00Z', 'runtime_elapsed_ms': '123', 'seq': '4'}]}
    validate(trace, 'operations-extension.schema.json#/$defs/SessionDiagnostic')
    with pytest.raises(Exception): validate({**trace, 'nonce': 'forbidden'}, 'operations-extension.schema.json#/$defs/SessionDiagnostic')
