"""Measured evidence applies to one declared APK and execution combination."""
from __future__ import annotations
import re
from .crypto import canonical, digest
from .db import related_rows

SHA = re.compile(r'[0-9a-f]{64}')
CAPABILITY_KEYS = ('api_level', 'abi', 'gpu_family', 'gpu_driver_digest', 'page_size_bytes')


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
    for row in related_rows(db, 'evidence', release.identity):
        data = row.data()
        if (data.get('app_build_id') == app_build_id and data.get('app_version_code') == app_version
                and data.get('runtime_registry_sha256') == registry_sha
                and data.get('runtime_slot_id') == runtime['runtime_slot_id']
                and data.get('runtime_fingerprint') == runtime_fingerprint(manifest)
                and data.get('driver_id') == binding['driver_id'] and data.get('driver_digest') == binding['driver_digest']
                and all(data['capability'].get(k) is not None and data['capability'].get(k) == capability.get(k) for k in CAPABILITY_KEYS)):
            if data['result'] == 'verified':
                return row
    return None
