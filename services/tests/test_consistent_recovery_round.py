"""Synthetic control-plane and evidence fixtures; not gameplay/deployment evidence."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import uuid

import pytest
from sqlalchemy import select
from catalog.approvals import require_release_approval
from catalog.crypto import canonical, digest, token_hash
from catalog.db import Audit, Record, change
from catalog.contracts import validate
from test_distribution import bootstrap, call, release, upload
from test_isolated_signer_and_evidence_tools import performance_inputs
import hall_perf


def review_again(client, tokens, release_id='test-release'):
    current = call(client, tokens['reviewer'], '/admin/v1/releases/' + release_id).json()
    response = call(client, tokens['reviewer'], '/admin/v1/releases/' + release_id + '/reviews',
        {'expected_revision': current['revision'], 'verdict': 'approve', 'reason': 'Independently inspect the current exact committed facts.', 'evidence_ids': current['evidence_ids']})
    assert response.is_success, response.text
    return response.json()


@pytest.mark.parametrize('condition', ['missing', 'rejected', 'changed_manifest', 'changed_rights'])
def test_shared_approval_resolver_rejects_inconsistent_committed_facts(system, tmp_path, condition):
    platform, _, _ = system
    release(system, tmp_path)
    with platform.sessions.begin() as db:
        row = db.get(Record, ('release', 'test-release'))
        assert require_release_approval(db, row)['verdict'] == 'approve'
        if condition in ('missing', 'rejected'):
            data = deepcopy(row.data())
            if condition == 'missing': data.pop('approval')
            else: data['approval']['verdict'] = 'reject'
            change(db, row, row.revision, data)
        elif condition == 'changed_manifest':
            manifest = db.get(Record, ('manifest', row.identity))
            change(db, manifest, manifest.revision, {**manifest.data(), 'game_version': 'changed-fixture'})
        else:
            rights = db.get(Record, ('rights', row.data()['rights_record_id']))
            change(db, rights, rights.revision, rights.data())
        with pytest.raises(PermissionError): require_release_approval(db, row)


@pytest.mark.parametrize('opaque_subjects', [False, True])
def test_block_restoration_remains_blocked_until_independent_review_and_publication(system, tmp_path, opaque_subjects):
    platform, client, tokens = system
    release(system, tmp_path)
    if opaque_subjects:
        with platform.sessions.begin() as db:
            for role in ('editor', 'reviewer'):
                row = db.get(Record, ('dev_admin', token_hash(tokens[role])))
                change(db, row, row.revision, {**row.data(), 'subject': 'urn:fixture:Staff-' + role.title()})
    current = call(client, tokens['editor'], '/admin/v1/releases/test-release').json()
    blocked = call(client, tokens['editor'], '/admin/v1/releases/test-release/block',
        {'expected_revision': current['revision'], 'reason': 'Controlled block for the recovery approval regression.'})
    assert blocked.is_success, blocked.text
    blocked_view = call(client, tokens['editor'], '/admin/v1/releases/test-release').json()
    validate(blocked_view, 'domain.schema.json#/$defs/AdminReleaseView')
    denied = call(client, tokens['editor'], '/admin/v1/releases/test-release/unblock',
        {'expected_revision': blocked.json()['revision'], 'reason': 'Restoration requires a new independent decision.'})
    assert denied.status_code == 403
    evidence = upload(client, tokens['editor'], b'Synthetic restoration inspection fixture, not gameplay.', 'evidence')
    recorded = call(client, tokens['editor'], '/admin/v1/compatibility-evidence', {
        'evidence_id': 'fresh-restoration', 'release_id': 'test-release', 'app_build_id': 'a' * 64,
        'app_version_code': 1, 'runtime_registry_sha256': 'd' * 64, 'runtime_slot_id': 'test-slot',
        'driver_id': 'system', 'driver_digest': 'e' * 64, 'capability': {'api_level': 31, 'abi': 'arm64-v8a'},
        'duration_seconds': 60, 'result': 'experimental', 'evidence_object_ids': [evidence['object_id']],
        'save_reload_passed': False, 'input_passed': False})
    assert recorded.is_success, recorded.text
    reviewed = review_again(client, tokens)
    assert reviewed['state'] == 'blocked'
    reviewed_view = call(client, tokens['reviewer'], '/admin/v1/releases/test-release').json()
    validate(reviewed_view, 'domain.schema.json#/$defs/AdminReleaseView')
    validate(reviewed_view['approval'], 'domain.schema.json#/$defs/ReleaseApproval')
    restored = call(client, tokens['editor'], '/admin/v1/releases/test-release/unblock',
        {'expected_revision': reviewed['revision'], 'reason': 'Restore after the independent exact-fact review.'})
    assert restored.is_success, restored.text
    with platform.sessions() as db:
        row = db.get(Record, ('release', 'test-release'))
        assert row.state == 'published' and require_release_approval(db, row)['scope'] == 'restoration'


def evidence_fixture(system, tmp_path, result):
    platform, client, tokens = system
    release(system, tmp_path)
    obj = upload(client, tokens['editor'], b'Synthetic measured-state fixture; not gameplay.', 'evidence')
    capability = {'api_level': 31, 'abi': 'arm64-v8a', 'gpu_family': 'synthetic-adreno', 'gpu_driver_digest': 'e' * 64,
        'page_size_bytes': 4096, 'ram_bytes': '8589934592', 'vulkan_api': '1.3.0', 'features': ['shaderInt64', 'samplerAnisotropy']}
    evidence = {'evidence_id': 'fixture-' + result, 'release_id': 'test-release', 'app_build_id': 'a' * 64,
        'app_version_code': 1, 'runtime_registry_sha256': 'd' * 64, 'runtime_slot_id': 'test-slot', 'driver_id': 'system',
        'driver_digest': 'e' * 64, 'capability': capability, 'duration_seconds': 1800, 'result': result,
        'evidence_object_ids': [obj['object_id']], 'save_reload_passed': True, 'input_passed': True,
        'average_fps': 30, 'frame_p95_ms': 34, 'low1_fps': 29, 'game_speed_ratio': 1, 'target_fps': 30,
        'scene_plan_id': 'synthetic-plan', 'scene_plan_sha256': 'c' * 64, 'scene_description': 'Synthetic constant-rate sample for branch validation.'}
    made = call(client, tokens['editor'], '/admin/v1/compatibility-evidence', evidence)
    assert made.is_success, made.text
    body = {'app_version_code': 1, 'app_build_id': 'a' * 64, 'runtime_registry_sha256': 'd' * 64,
        'release_ids': ['test-release'], 'capability': capability,
        'runtime_bindings': [{'runtime_slot_id': 'test-slot', 'driver_id': 'system', 'driver_digest': 'e' * 64}]}
    return bootstrap(platform, client, True), body


@pytest.mark.parametrize('result', ['verified', 'experimental'])
def test_matching_state_and_redacted_player_evidence_share_declared_scope(system, tmp_path, result):
    _, client, _ = system
    token, body = evidence_fixture(system, tmp_path, result)
    def evaluate(value):
        response = call(client, token, '/v1/compatibility/evaluate', value)
        assert response.is_success, response.text
        validate(response.json(), 'domain.schema.json#/$defs/CompatibilityResponse')
        return response.json()['evaluations'][0]['compatibility']
    current = evaluate(body)
    assert current['status'] == result
    summary = current['evidence_summary']
    assert summary['recorded_at'] and summary['duration_seconds'] == 1800 and summary['scene_description']
    assert 'evidence_object_ids' not in summary and 'app_build_id' not in summary
    assert 'gpu_driver_digest' not in summary['capability']
    for change in ({'ram_bytes': '4294967296'}, {'vulkan_api': '1.2.0'}, {'features': []}):
        assert evaluate({**body, 'capability': {**body['capability'], **change}})['status'] == 'unverified'
    assert evaluate({**body, 'capability': {**body['capability'], 'features': list(reversed(body['capability']['features']))}})['status'] == result


def test_conflicting_observation_is_discarded_without_rolling_back_another_valid_event(system, tmp_path):
    platform, client, _ = system
    release(system, tmp_path)
    token = bootstrap(platform, client, True)
    event = {'event_id': uuid.uuid4().hex, 'attempt_id': uuid.uuid4().hex, 'game_id': 'test-game', 'release_id': 'test-release',
        'category': 'transfer', 'outcome': 'started', 'app_version_code': 5, 'app_build_id': 'a' * 64,
        'device_bucket': '31-32:adreno:6to8:4k', 'occurred_at': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')}
    submit = lambda events: call(client, token, '/v1/observations', {'consent': True, 'consent_version': 'usage-v1', 'events': events})
    assert submit([event]).json()['accepted'] == 1
    fresh = {**event, 'event_id': uuid.uuid4().hex, 'category': 'hash', 'outcome': 'succeeded'}
    response = submit([fresh, {**event, 'outcome': 'failed'}])
    assert response.is_success, response.text
    assert response.json()['accepted'] == response.json()['discarded'] == 1
    assert submit([event, fresh]).json()['duplicates'] == 2


def test_failed_owned_renewal_retains_server_trusted_release_dimension(system, tmp_path):
    platform, client, tokens = system
    manifest, _ = release(system, tmp_path)
    token = bootstrap(platform, client, True)
    context = call(client, token, '/v1/compatibility/evaluate', {'app_version_code': 1, 'runtime_registry_sha256': 'd' * 64,
        'release_ids': ['test-release'], 'capability': {'api_level': 31, 'abi': 'arm64-v8a'}}).json()
    made = call(client, token, '/v1/download-sessions', {'release_id': 'test-release', 'manifest_sha256': digest(canonical(manifest)),
        'object_id': manifest['archive']['object_id'], 'app_version_code': 1, 'runtime_registry_sha256': 'd' * 64,
        'capability_context_id': context['capability_context_id'], 'experimental_acknowledged': True})
    assert made.is_success, made.text
    current = call(client, tokens['editor'], '/admin/v1/releases/test-release').json()
    assert call(client, tokens['editor'], '/admin/v1/releases/test-release/block',
        {'expected_revision': current['revision'], 'reason': 'Controlled stop before renewal attribution verification.'}).is_success
    grant = made.json()
    assert call(client, token, '/v1/download-sessions/' + grant['download_session_id'] + '/renew',
        {'object_id': grant['object_id'], 'manifest_sha256': grant['manifest_sha256']}).status_code == 403
    from catalog.db import OperationalCounter
    with platform.sessions() as db:
        rows = db.scalars(select(OperationalCounter).where(OperationalCounter.category == 'url_renewal', OperationalCounter.outcome == 'failed')).all()
        assert len(rows) == 1 and rows[0].release_id == 'test-release'


def test_evidence_archive_replays_same_inputs_even_if_original_changes_after_snapshot(tmp_path, monkeypatch):
    inputs = performance_inputs(tmp_path)
    before = inputs[2].read_bytes()
    real = hall_perf._assemble_snapshot
    def changed_original(*args):
        inputs[2].write_text('timestamp_ns,presented,source\n', encoding='utf-8')
        return real(*args)
    monkeypatch.setattr(hall_perf, '_assemble_snapshot', changed_original)
    bundle = tmp_path / 'bundle'
    report = hall_perf.assemble(*inputs, bundle)
    assert (bundle / 'frames.csv').read_bytes() == before
    assert report['performance_thresholds_passed'] and report['acceptance'] == 'pending_human_review'
    monkeypatch.setattr(hall_perf, '_assemble_snapshot', real)
    replay = hall_perf.assemble(*(bundle / name for name in ['frozen-plan.json', 'capture.json', 'frames.csv', 'logic.csv', 'thermal.csv']), tmp_path / 'replay')
    assert report['windows'] == replay['windows']
    retained = next(a for a in report['artifacts'] if a['path'] == 'frames.csv')
    assert retained['sha256'] == hashlib.sha256(before).hexdigest()


def test_failed_snapshot_never_publishes_a_partial_evidence_directory(tmp_path):
    inputs = performance_inputs(tmp_path)
    inputs[2].unlink()
    output = tmp_path / 'incomplete'
    with pytest.raises(FileNotFoundError): hall_perf.assemble(*inputs, output)
    assert not output.exists() and not (tmp_path / 'incomplete.publish-lock').exists()
    assert not list(tmp_path.glob('.nsa-perf-*'))


def test_release_audit_preserves_actual_before_after_revisions_without_private_body(system, tmp_path):
    platform, client, tokens = system
    release(system, tmp_path)
    before = call(client, tokens['editor'], '/admin/v1/releases/test-release').json()['revision']
    response = call(client, tokens['editor'], '/admin/v1/releases/test-release/block',
        {'expected_revision': before, 'reason': 'Controlled revision audit fixture.'})
    assert response.is_success, response.text
    with platform.sessions() as db:
        audit = db.scalars(select(Audit).where(Audit.action == 'blockRelease', Audit.target == 'test-release')).one()
        payload = json.loads(audit.payload)
        assert payload['before_revision'] == before
        assert payload['after_revisions'] == [{'kind': 'release', 'revision': response.json()['revision']}]
        assert payload['reason'] == 'Controlled revision audit fixture.'
        assert set(payload) == {'reason', 'expected_revision', 'before_revision', 'before_revisions', 'after_revisions'}


def test_private_ready_adapter_is_explicit_and_does_not_impersonate_canonical_record():
    from jsonschema import ValidationError
    marker = {'release_id': 'fixture-ready', 'manifest_sha256': 'a' * 64, 'file_count': 2}
    validate(marker, 'local-records.schema.json#/$defs/AndroidReadyMarker')
    with pytest.raises(ValidationError): validate(marker, 'local-records.schema.json#/$defs/ReadyMarker')
    with pytest.raises(ValidationError):
        validate({**marker, 'file_count': 0}, 'local-records.schema.json#/$defs/AndroidReadyMarker')
