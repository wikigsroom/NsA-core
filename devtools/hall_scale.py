"""Measure synthetic host index/query scale; never claims phone or production acceptance."""
from __future__ import annotations
import argparse
import gc
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import tracemalloc

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'services'))
from catalog.index_store import IndexStore
from catalog.db import Record, connect, migrate_schema, projection
from catalog.catalogue_query import materialize, page_entries, frozen_summary
from catalog.auth import Actor
from sqlalchemy import insert, event


def peak_rss():
    if sys.platform == 'win32':
        import ctypes
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_ = [('cb', wintypes.DWORD), ('faults', wintypes.DWORD)] + [(name, ctypes.c_size_t) for name in
                ('peak_working_set', 'working_set', 'peak_paged', 'paged', 'peak_nonpaged', 'nonpaged', 'pagefile', 'peak_pagefile')]
        counters = Counters(); counters.cb = ctypes.sizeof(counters)
        function = ctypes.WinDLL('psapi').GetProcessMemoryInfo
        function.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
        if not function(wintypes.HANDLE(-1), ctypes.byref(counters), counters.cb): raise OSError('Process memory sample failed')
        return counters.peak_working_set
    import resource
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return value if sys.platform == 'darwin' else value * 1024


def measure_index(work, count):
    path = work / 'files.json'
    with IndexStore('files', work) as store:
        for n in range(count): store.append({'path': f'RomFS/folder/{n:08}.bin', 'bytes': '1', 'sha256': 'a' * 64, 'role': 'resource'})
        store.finish({'index_schema': 1, 'release_id': 'synthetic-scale', 'file_count': count, 'unpacked_bytes': str(count)})
        store.write(path)
    gc.collect(); tracemalloc.start(); start = time.perf_counter()
    with IndexStore.from_path(path, 'files') as store:
        assert store.rows == count and store.find(f'RomFS/folder/{count-1:08}.bin') == (1, 'a' * 64)
    elapsed = time.perf_counter() - start
    _, peak = tracemalloc.get_traced_memory(); tracemalloc.stop()
    class Stop(Exception): pass
    checkpoints = 0
    def stop():
        nonlocal checkpoints
        checkpoints += 1
        if checkpoints == 3: raise Stop()
    began = time.perf_counter()
    try: IndexStore.from_path(path, 'files', stop)
    except Stop: pass
    else: raise AssertionError('Synthetic cancellation was not observed')
    return {'kind': 'file_index', 'entries': count, 'index_bytes': path.stat().st_size, 'elapsed_ms': round(elapsed * 1000, 2),
            'python_heap_peak_bytes': peak, 'process_peak_working_set_bytes': peak_rss(),
            'cancellation_checkpoint_entries_max': 128, 'cancel_after_256_entries_elapsed_ms': round((time.perf_counter() - began) * 1000, 2),
            'abandoned_cache_directories': len(list(work.glob('nsa-index-*')))}


def measure_catalogue(work, count):
    engine, sessions = connect('sqlite:///' + (work / 'catalogue.db').as_posix()); migrate_schema(engine)
    with engine.begin() as db:
        batch = []
        def append(kind, identity, data, state='published'):
            batch.append({'kind': kind, 'identity': identity, 'payload': json.dumps(data), 'state': state,
                'owner': 'synthetic', 'revision': 1, 'created': 1, 'updated': 1, **projection(kind, identity, data)})
        for n in range(count):
            game, release, rights = f'game-{n:08}', f'release-{n:08}', f'rights-{n:08}'
            append('game', game, {'game_id': game, 'name': game, 'genre': 'puzzle'})
            append('rights', rights, {'valid_from': '2026-01-01T00:00:00Z'}, 'approved')
            append('release', release, {'game_id': game, 'release_id': release, 'channel': 'official', 'rights_record_id': rights})
            append('manifest', release, {'required_app_version_code': 1, 'archive': {'bytes': '1'}})
            if len(batch) >= 400: db.execute(insert(Record), batch); batch.clear()
        if batch: db.execute(insert(Record), batch)
    calls = []
    def observe(*_): calls.append(True)
    event.listen(engine, 'before_cursor_execute', observe)
    gc.collect(); tracemalloc.start(); start = time.perf_counter()
    try:
        with sessions.begin() as db:
            assert materialize(db, 'synthetic-snapshot', Actor('synthetic-player', set(), set()), '', '', '2026-12-02T00:00:00Z') == count
            build_ms = (time.perf_counter() - start) * 1000; build_queries = len(calls); calls.clear()
            page_start = time.perf_counter()
            page = [frozen_summary(row, '2026-12-02T00:00:00Z', lambda _: '2026-12-02T00:00:00Z') for row in page_entries(db, 'synthetic-snapshot', 0, 24)]
            assert len(page) == min(24, count)
            page_ms = (time.perf_counter() - page_start) * 1000; page_queries = len(calls)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop(); event.remove(engine, 'before_cursor_execute', observe); engine.dispose()
    return {'kind': 'catalogue_sqlite_primitives', 'games': count, 'snapshot_elapsed_ms': round(build_ms, 2), 'snapshot_queries': build_queries,
        'page_elapsed_ms': round(page_ms, 2), 'page_queries': page_queries, 'page_items': len(page), 'python_heap_peak_bytes': peak,
        'process_peak_working_set_bytes': peak_rss()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'output/hall/optimization-2026-12-02/host-scale.json')
    parser.add_argument('--case', choices=['index', 'catalogue']); parser.add_argument('--count', type=int)
    args = parser.parse_args(); args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.case:
        with tempfile.TemporaryDirectory(prefix='scale-', dir=args.output.parent) as temporary:
            result = (measure_index if args.case == 'index' else measure_catalogue)(Path(temporary), args.count)
        print(json.dumps(result)); return
    results = []
    for kind, count in [('index', 1000), ('index', 40000), ('catalogue', 100), ('catalogue', 5000)]:
        result = subprocess.check_output([sys.executable, str(Path(__file__).resolve()), '--case', kind, '--count', str(count), '--output', str(args.output)], cwd=ROOT, text=True)
        results.append(json.loads(result))
    report = {'schema': 1, 'source_revision': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        'working_tree_dirty': bool(subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT, text=True).strip()),
        'measurement_environment': {'python': sys.version.split()[0], 'platform': sys.platform, 'timing_includes_tracemalloc': True},
        'scope': 'Synthetic native-host primitives; excludes Android memory, HTTP/network latency, PostgreSQL deployment and >10 GiB real packages.', 'results': results}
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8'); print(json.dumps(report, indent=2))


if __name__ == '__main__': main()
