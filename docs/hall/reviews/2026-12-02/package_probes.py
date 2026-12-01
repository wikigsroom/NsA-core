"""Bounded host probes for the 2026-12-02 review; no network or device access."""
from __future__ import annotations

import argparse
import builtins
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch
import zipfile

ROOT = Path.cwd().resolve()
if not (ROOT / 'services/catalog/packages.py').is_file():
    raise SystemExit('Run from the NsA-core checkout root')
sys.path.insert(0, str(ROOT / 'services'))
from catalog.contracts import validate
from catalog.crypto import canonical
from catalog.packages import verify_archive

CHUNK = 8 * 1024 * 1024
SPEC = {
    'game_id': 'review-game', 'release_id': 'review-release', 'game_version': '1.0',
    'channel': 'internal', 'required_app_version_code': 1,
    'runtime': {'runtime_api_version': 1, 'runtime_slot_id': 'review-slot',
                'profile_digest': 'a' * 64, 'module_build_ids': ['b' * 64],
                'shader_chain_id': 'review-chain', 'shader_bundle_version': 1,
                'approved_driver_ids': ['system']},
    'save': {'compatibility_group': 'review-save', 'compatible_previous_releases': [],
             'backup_before_upgrade': True},
    'offline_permitted': True, 'minimum_capability': {'api_level': 31, 'abi': 'arm64-v8a'},
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def reference(value, name):
    raw = canonical(value)
    return {'object_id': name, 'bytes': str(len(raw)), 'sha256': sha(raw)}


def fixture(folder, label, entries):
    archive_path = folder / (label + '.zip')
    with zipfile.ZipFile(archive_path, 'w', compression=zipfile.ZIP_STORED) as archive:
        for name, raw in entries:
            archive.writestr(name, raw)
    archive_raw = archive_path.read_bytes()
    files = [{'path': name, 'bytes': str(len(raw)), 'sha256': sha(raw), 'role': 'resource'}
             for name, raw in entries]
    index = {'index_schema': 1, 'release_id': SPEC['release_id'], 'file_count': len(files),
             'unpacked_bytes': str(sum(len(raw) for _, raw in entries)), 'files': files}
    chunks = {'index_schema': 1, 'object_id': 'review-archive', 'bytes': str(len(archive_raw)),
              'chunk_size_bytes': str(CHUNK), 'chunks': [
                  {'index': i, 'offset_bytes': str(offset), 'length_bytes': str(len(raw)), 'sha256': sha(raw)}
                  for i, offset in enumerate(range(0, len(archive_raw), CHUNK))
                  for raw in [archive_raw[offset:offset + CHUNK]]
              ]}
    manifest = {**deepcopy(SPEC), 'manifest_schema': 1, 'created_at': '2026-12-02T00:00:00Z',
                'archive': {'object_id': 'review-archive', 'bytes': str(len(archive_raw)), 'sha256': sha(archive_raw)},
                'file_index': reference(index, 'review-files'), 'chunk_index': reference(chunks, 'review-chunks'),
                'unpacked_bytes': index['unpacked_bytes'], 'working_bytes': '0',
                'chunk_size_bytes': str(CHUNK), 'file_count': len(files)}
    return archive_path, manifest, index, chunks


def run(report):
    out = ROOT / 'output/review-20261202'
    out.mkdir(parents=True, exist_ok=True)
    observations = []
    with tempfile.TemporaryDirectory(prefix='bounded-packages-', dir=out) as temporary:
        folder = Path(temporary).resolve()
        assert folder.is_relative_to(out.resolve())
        for label, entries in (
            ('baseline', [('data.txt', b'review-only')]),
            ('iso_control_path', [('a\x01.txt', b'review-only')]),
            ('parent_file_collision', [('data', b'a'), ('data/config.txt', b'b')]),
        ):
            path, manifest, index, chunks = fixture(folder, label, entries)
            observations.append({'case': label, 'layer': 'catalog.packages.verify_archive',
                                 'result': verify_archive(path, manifest, index, chunks)})
        path, manifest, index, chunks = fixture(folder, 'index_summary', [('data.txt', b'review-only')])
        for field, value in (('file_count', 2), ('unpacked_bytes', '999')):
            changed, bound = deepcopy(index), deepcopy(manifest)
            changed[field] = value
            bound['file_index'] = reference(changed, 'review-files')
            observations.append({'case': 'index_' + field + '_mismatch', 'declared': value,
                                 'result': verify_archive(path, bound, changed, chunks)})

        path, manifest, index, chunks = fixture(folder, 'large_chunk', [('data.bin', b'x' * (9 * 1024 * 1024))])
        chunks['chunks'] = [{'index': 0, 'offset_bytes': '0', 'length_bytes': manifest['archive']['bytes'],
                             'sha256': manifest['archive']['sha256']}]
        manifest['chunk_index'] = reference(chunks, 'review-chunks')
        for value, schema in ((manifest, 'release-manifest.schema.json'), (index, 'file-index.schema.json'),
                              (chunks, 'chunk-index.schema.json')):
            validate(value, schema)
        requested = []
        original_open = builtins.open

        class ObservedReader(io.BufferedReader):
            def read(self, size=-1):
                requested.append(size)
                return super().read(size)

        def observed_open(file, mode='r', *args, **kwargs):
            if Path(file) == path and mode == 'rb':
                return ObservedReader(original_open(file, mode, buffering=0))
            return original_open(file, mode, *args, **kwargs)

        with patch('catalog.packages.open', observed_open, create=True):
            result = verify_archive(path, manifest, index, chunks)
        observations.append({'case': 'single_chunk_larger_than_8MiB', 'schema_accepted': True,
                             'read_requests_bytes': requested, 'actual_archive_bytes': int(manifest['archive']['bytes']),
                             'result': result})
    record = {'review_schema': 1, 'date': '2026-12-02', 'timezone': 'Asia/Taipei',
              'source_revision': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
              'python': sys.version.split()[0], 'observations': observations,
              'limits': ['Synthetic data only; largest ZIP is approximately 9 MiB.',
                         'Direct verifier probes, not end-to-end worker publication or Android execution.',
                         'No OOM, latency or real-device acceptance result is inferred.',
                         'No game inputs, credentials, network, USB or virtualization used.']}
    report.write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(record, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', required=True, type=Path)
    run(parser.parse_args().report)
