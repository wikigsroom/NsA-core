"""Measured evidence applies to one declared APK and execution combination."""
from __future__ import annotations
import re
from .crypto import canonical, digest
from .db import related_rows

SHA = re.compile(r'[0-9a-f]{64}')
CAPABILITY_KEYS = ('api_level', 'abi', 'gpu_family', 'gpu_driver_digest', 'page_size_bytes')
OPTIONAL_CAPABILITY_KEYS = ('ram_bytes', 'vulkan_api', 'features')


def capability_scope(capability):
    """Default exact applicability; absence never means an unrestricted wildcard."""
    result = {key: capability.get(key) for key in (*CAPABILITY_KEYS, *OPTIONAL_CAPABILITY_KEYS)}
    if result['features'] is not None:
        result['features'] = sorted(set(result['features']))
    return result


def admission_metadata(manifest):
    return {key: manifest[key] for key in ('runtime', 'minimum_capability', 'required_app_version_code')}


def public_evidence(row):
    data = row.data()
    names = ('evidence_id', 'result', 'duration_seconds', 'target_fps', 'average_fps', 'frame_p95_ms',
             'low1_fps', 'game_speed_ratio', 'input_modes_tested', 'input_passed', 'save_reload_passed', 'scene_plan_id', 'scene_description', 'app_version_code')
    from datetime import datetime, timezone
    return {**{key: data[key] for key in names if key in data},
            'recorded_at': datetime.fromtimestamp(row.created, timezone.utc).isoformat().replace('+00:00', 'Z'),
            'applicability': 'exact_declared_capability_v1', 'capability': {key: value for key, value in data['capability'].items()
                if key in ('api_level', 'abi', 'gpu_family', 'page_size_bytes', 'ram_bytes', 'vulkan_api', 'features')}}


def runtime_fingerprint(manifest):
    return digest(canonical(manifest['runtime']))


def validate_verified_identity(body, manifest):
    runtime = manifest['runtime']
    if (not SHA.fullmatch(body.get('app_build_id', '')) or not SHA.fullmatch(body.get('runtime_registry_sha256', ''))
            or type(body.get('app_version_code')) is not int or body['app_version_code'] < manifest['required_app_version_code']
            or body.get('runtime_slot_id') != runtime['runtime_slot_id']
            or body.get('driver_id') not in runtime['approved_driver_ids']
            or not SHA.fullmatch(body.get('driver_digest', ''))):
        raise ValueError('Verified evidence requires the exact APK, registry and approved execution identity')


def evidence_for(db, release, manifest, capability, app_version, app_build_id, registry_sha, bindings):
    if not capability or not SHA.fullmatch(app_build_id or '') or not SHA.fullmatch(registry_sha or ''):
        return None
    runtime = manifest['runtime']
    selected = [item for item in bindings if item.get('runtime_slot_id') == runtime['runtime_slot_id']
                and item.get('driver_id') in runtime['approved_driver_ids']]
    if len(selected) != 1 or not SHA.fullmatch(selected[0].get('driver_digest', '')):
        return None
    binding = selected[0]
    experimental = None
    for row in related_rows(db, 'evidence', release.identity):
        data = row.data()
        if (data.get('app_build_id') == app_build_id and data.get('app_version_code') == app_version
                and data.get('runtime_registry_sha256') == registry_sha
                and data.get('runtime_slot_id') == runtime['runtime_slot_id']
                and data.get('runtime_fingerprint') == runtime_fingerprint(manifest)
                and data.get('driver_id') == binding['driver_id'] and data.get('driver_digest') == binding['driver_digest']
                and all(data['capability'].get(k) is not None for k in CAPABILITY_KEYS)
                and capability_scope(data['capability']) == capability_scope(capability)):
            if data['result'] == 'verified':
                return row
            if data['result'] == 'experimental' and experimental is None:
                experimental = row
    return experimental
