"""Small synthetic CAT-05 HTTP probe; no physical gameplay or deployed service."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import json
import sys
import uuid

ROOT = Path(__file__).resolve().parents[5]
sys.path[:0] = [str(ROOT), str(ROOT / 'services'), str(ROOT / 'services/tests')]
import pytest
from conftest import system as system_fixture
from test_distribution import bootstrap, call, release, upload


def main():
    report_dir = Path(__file__).resolve().parent
    work = report_dir / ('cat05-synthetic-' + uuid.uuid4().hex[:12])
    work.mkdir()
    patch = pytest.MonkeyPatch()
    fixture = system_fixture.__wrapped__(work, patch)
    platform, client, tokens = system = next(fixture)
    report = {'kind': 'synthetic_host_http', 'source_revision': '138ec6abf22c541649f1af2a0102c1f5a7e4bcd0', 'work': str(work.relative_to(ROOT)), 'results': {}}
    try:
        manifest, _ = release(system, work)
        token = bootstrap(platform, client, True)
        cap = {'api_level': 31, 'abi': 'arm64-v8a', 'gpu_family': 'synthetic-adreno',
               'gpu_driver_digest': 'e' * 64, 'page_size_bytes': 4096,
               'ram_bytes': '8589934592', 'vulkan_api': '1.3.0', 'features': ['shaderInt64']}
        body = {'app_version_code': 1, 'app_build_id': 'a' * 64, 'runtime_registry_sha256': 'd' * 64,
                'release_ids': ['test-release'], 'capability': cap,
                'runtime_bindings': [{'runtime_slot_id': 'test-slot', 'driver_id': 'system', 'driver_digest': 'e' * 64}]}
        artifact = upload(client, tokens['editor'], b'Synthetic CAT-05 branch probe. Not physical evidence.', 'evidence')
        base = {'release_id': 'test-release', 'app_build_id': 'a' * 64, 'app_version_code': 1,
                'runtime_registry_sha256': 'd' * 64, 'runtime_slot_id': 'test-slot', 'driver_id': 'system',
                'driver_digest': 'e' * 64, 'capability': cap, 'duration_seconds': 1800,
                'evidence_object_ids': [artifact['object_id']], 'save_reload_passed': True, 'input_passed': True,
                'average_fps': 30, 'frame_p95_ms': 34, 'low1_fps': 29, 'game_speed_ratio': 1,
                'target_fps': 30, 'scene_plan_id': 'synthetic-cat05-plan', 'scene_plan_sha256': 'c' * 64}

        def evaluate(value=body):
            response = call(client, token, '/v1/compatibility/evaluate', value)
            assert response.is_success, response.text
            return response.json()['evaluations'][0]['compatibility']

        report['results']['no_evidence'] = evaluate()
        experimental = {**base, 'evidence_id': 'cat05-experimental', 'result': 'experimental'}
        response = call(client, tokens['editor'], '/admin/v1/compatibility-evidence', experimental)
        assert response.is_success, response.text
        report['results']['exact_experimental_evidence'] = evaluate()
        verified = {**base, 'evidence_id': 'cat05-verified', 'result': 'verified'}
        response = call(client, tokens['editor'], '/admin/v1/compatibility-evidence', verified)
        assert response.is_success, response.text
        report['results']['exact_verified_evidence'] = evaluate()
        for name, change in {'different_apk': {'app_build_id': 'f' * 64},
                             'different_registry': {'runtime_registry_sha256': 'f' * 64},
                             'different_version_code': {'app_version_code': 2},
                             'missing_execution_binding': {'runtime_bindings': []},
                             'different_driver': {'runtime_bindings': [{'runtime_slot_id': 'test-slot', 'driver_id': 'system', 'driver_digest': 'f' * 64}]}}.items():
            report['results'][name] = evaluate({**body, **change})
        for name, change in {'different_ram': {'ram_bytes': '4294967296'},
                             'different_vulkan': {'vulkan_api': '1.1.0'},
                             'different_features': {'features': []},
                             'different_os': {'api_level': 32},
                             'below_minimum_api': {'api_level': 30}}.items():
            report['results'][name] = evaluate({**body, 'capability': {**cap, **change}})
        failed = {**base, 'evidence_id': 'cat05-later-failed', 'result': 'failed', 'save_reload_passed': False, 'input_passed': False}
        response = call(client, tokens['editor'], '/admin/v1/compatibility-evidence', failed)
        assert response.is_success, response.text
        report['results']['after_later_exact_failed_evidence'] = evaluate()
        report['results']['player_evidence_get_status'] = call(client, token, '/admin/v1/compatibility-evidence/cat05-verified').status_code
        report['results']['player_detail_keys'] = sorted(call(client, token, '/v1/games/test-game').json().keys())
        public = bootstrap(platform, client, False)
        report['results']['public_internal_catalogue'] = call(client, public, '/v1/catalogue').json()['items']
        report['results']['public_internal_evaluations'] = call(client, public, '/v1/compatibility/evaluate', body).json()['evaluations']
        current = call(client, tokens['editor'], '/admin/v1/releases/test-release').json()
        response = call(client, tokens['editor'], '/admin/v1/releases/test-release/block',
                        {'expected_revision': current['revision'], 'reason': 'Synthetic compatibility-cache withdrawal control.'})
        assert response.is_success, response.text
        report['results']['blocked_detail_status'] = call(client, token, '/v1/games/test-game').status_code
        report['results']['blocked_evaluations'] = call(client, token, '/v1/compatibility/evaluate', body).json()['evaluations']
    finally:
        try:
            next(fixture)
        except StopIteration:
            pass
        patch.undo()
    output = report_dir / 'cat05-probe-result.json'
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
