"""OPT-57–91 host regressions. Synthetic objects are not device acceptance."""
from copy import deepcopy
from dataclasses import replace
from io import BytesIO
import socket
import ssl
import time
import uuid
from urllib.error import URLError

from PIL import Image
import pytest
from sqlalchemy import select
from catalog.auth import Actor
from catalog.approvals import require_release_approval, effective_release_state
from catalog.crypto import canonical, digest, token_hash
from catalog.db import Record, change, create, normalize_search, migrate_schema
from catalog.media import inspect_image, MAX_BYTES
from catalog.operations_health import probe
from test_distribution import call, release, upload, bootstrap
from test_consistent_recovery_round import review_again, evidence_fixture


def test_preblock_unlinked_evidence_cannot_restore_even_with_same_second_timestamp(system, tmp_path):
    platform, client, tokens = system
    evidence_fixture(system, tmp_path, 'experimental')
    with platform.sessions.begin() as db:
        row = db.get(Record, ('release', 'test-release'))
        data = row.data(); data['evidence_ids'] = []; change(db, row, row.revision, data)
    row = call(client, tokens['editor'], '/admin/v1/releases/test-release').json()
    blocked = call(client, tokens['editor'], '/admin/v1/releases/test-release/block', {'expected_revision': row['revision'], 'reason': 'Block after unlinking old synthetic evidence.'})
    assert blocked.is_success, blocked.text
    with platform.sessions() as db:
        assert 'fixture-experimental' not in db.get(Record, ('release', 'test-release')).data()['blocked_evidence_ids']
    reviewed = call(client, tokens['reviewer'], '/admin/v1/releases/test-release/reviews', {'expected_revision': blocked.json()['revision'], 'verdict': 'approve', 'reason': 'Select an old unlinked evidence row to challenge restoration.', 'evidence_ids': ['fixture-experimental']})
    assert reviewed.is_success, reviewed.text
    denied = call(client, tokens['editor'], '/admin/v1/releases/test-release/unblock', {'expected_revision': reviewed.json()['revision'], 'reason': 'Old evidence was recorded before the block.'})
    assert denied.status_code == 403
    with platform.sessions() as db:
        with pytest.raises(PermissionError): require_release_approval(db, db.get(Record, ('release', 'test-release')), restoration=True)
    old = None
    with platform.sessions() as db: old = db.get(Record, ('evidence', 'fixture-experimental')).data()
    fresh = {k: v for k, v in old.items() if k not in ('runtime_fingerprint', 'recorded_release_revision')}
    fresh['evidence_id'] = 'genuinely-new-after-block'
    recorded = call(client, tokens['editor'], '/admin/v1/compatibility-evidence', fresh)
    assert recorded.is_success, recorded.text
    reviewed = review_again(client, tokens)
    restored = call(client, tokens['editor'], '/admin/v1/releases/test-release/unblock', {'expected_revision': reviewed['revision'], 'reason': 'Restore only with newly registered applicable evidence.'})
    assert restored.is_success, restored.text
    with platform.sessions() as db:
        row = db.get(Record, ('release', 'test-release'))
        assert effective_release_state(row) == 'published'
        assert require_release_approval(db, row, restoration=True)


def test_unlist_cannot_clear_block_and_legacy_bypass_remains_blocked_for_policy_and_grants(system, tmp_path):
    platform, client, tokens = system; manifest, _ = release(system, tmp_path)
    token = bootstrap(platform, client, True)
    row = call(client, tokens['editor'], '/admin/v1/releases/test-release').json()
    blocked = call(client, tokens['editor'], '/admin/v1/releases/test-release/block', {'expected_revision': row['revision'], 'reason': 'Synthetic emergency block must survive ordinary unlisting.'}).json()
    denied = call(client, tokens['editor'], '/admin/v1/releases/test-release/unlist', {'expected_revision': blocked['revision'], 'reason': 'Unlisting must not restore a serious block.'})
    assert denied.status_code == 409
    with platform.sessions.begin() as db:
        row = db.get(Record, ('release', 'test-release'))
        # Simulate an already persisted legacy bypass, not a new allowed write.
        row.state = 'unlisted'
    with platform.sessions() as db:
        row = db.get(Record, ('release', 'test-release'))
        assert effective_release_state(row) == 'blocked'
        assert not platform.held_grant(db, row, Actor('installation-test', set(), {'internal_content'}, True))
    policy = call(client, token, '/v1/policies')
    assert policy.is_success
    import base64, json
    data = json.loads(base64.b64decode(policy.json()['payload_base64']))
    assert next(item for item in data['releases'] if item['release_id'] == 'test-release')['state'] == 'blocked'


def test_limitations_declaration_is_explicit_and_invalidates_bound_approval(system, tmp_path):
    platform, client, tokens = system; release(system, tmp_path)
    with platform.sessions.begin() as db:
        row = db.get(Record, ('game', 'test-game')); data = row.data(); data.pop('limitations_declared'); change(db, row, row.revision, data)
    current = call(client, tokens['reviewer'], '/admin/v1/releases/test-release').json()
    denied = call(client, tokens['reviewer'], '/admin/v1/releases/test-release/reviews', {'expected_revision': current['revision'], 'verdict': 'approve', 'reason': 'An absent declaration cannot be interpreted as no known limitations.', 'evidence_ids': []})
    assert denied.status_code == 403
    with platform.sessions() as db:
        with pytest.raises(PermissionError): require_release_approval(db, db.get(Record, ('release', 'test-release')))


def test_body_role_assignment_preserves_opaque_oidc_subject_and_revision(system):
    platform, client, tokens = system
    with platform.sessions.begin() as db:
        row = db.get(Record, ('dev_admin', token_hash(tokens['editor'])))
        change(db, row, row.revision, {**row.data(), 'roles': ['admin']})
    subject = 'https://id.example.test/Staff/甲 A#team?member=42'
    query = call(client, tokens['editor'], '/admin/v1/role-assignments', {'subject_id': subject}).json()
    assert query['subject_id'] == subject and query['revision'] == 0
    body = {'subject_id': subject, 'expected_revision': 0, 'reason': 'Independently assign an opaque identity to a limited role.', 'roles': ['viewer'], 'all_games': False, 'game_ids': [], 'artifact_ids': []}
    assigned = call(client, tokens['editor'], '/admin/v1/role-assignments', body, method='PUT')
    assert assigned.is_success, assigned.text
    assert call(client, tokens['editor'], '/admin/v1/role-assignments', {'subject_id': subject}).json()['revision'] == 1
    assert call(client, tokens['editor'], '/admin/v1/role-assignments', body, method='PUT').status_code == 409
    assert call(client, tokens['editor'], '/admin/v1/role-assignments', {**body, 'subject_id': 'editor'}, method='PUT').status_code == 403


def test_nfkc_alias_query_and_projection_rebuild(system, tmp_path):
    platform, client, tokens = system; release(system, tmp_path)
    with platform.sessions.begin() as db:
        game = db.get(Record, ('game', 'test-game'))
        change(db, game, game.revision, {**game.data(), 'aliases': ['ＦＩＦＴＥＥＮ', 'Straße']})
        # A projection created by an old normalizer is rebuilt by migration.
        game.search_text = 'old-projection'
        marker = db.get(Record, ('schema', 'catalogue-projection')); marker.payload = '{"version":3}'
    migrate_schema(platform.engine)
    token = bootstrap(platform, client, True)
    for query in (' ｆｉｆｔｅｅｎ ', ' STRASSE '):
        result = call(client, token, '/v1/catalogue?q=' + __import__('urllib.parse', fromlist=['quote']).quote(query))
        assert result.is_success, result.text
        assert [item['game_id'] for item in result.json()['items']] == ['test-game']
    assert normalize_search(' ＦＯＯ Straße ') == 'foo strasse'


def raster(format='PNG', size=(16, 16)):
    out = BytesIO(); Image.new('RGB', size, 'blue').save(out, format); return out.getvalue()


def test_raster_admission_rejects_wrong_format_truncation_dimensions_and_budget():
    assert inspect_image(raster())['width'] == 16
    for raw in (b'<svg/>', raster()[:24], raster(size=(4097, 1)), b'x' * (MAX_BYTES + 1)):
        with pytest.raises(Exception): inspect_image(raw)


def test_controlled_cover_and_screenshot_delivery_cannot_admit_arbitrary_url(system, tmp_path):
    platform, client, tokens = system; release(system, tmp_path)
    cover = upload(client, tokens['editor'], raster(), 'cover')
    screenshot = upload(client, tokens['editor'], raster('JPEG'), 'screenshot')
    game = call(client, tokens['editor'], '/admin/v1/games/test-game').json()
    changed = call(client, tokens['editor'], '/admin/v1/games/test-game', {'expected_revision': game['revision'], 'reason': 'Admit bounded controlled image objects.', 'changes': {'cover_object_id': cover['object_id'], 'screenshot_object_ids': [screenshot['object_id']]}}, method='PATCH')
    assert changed.is_success, changed.text
    denied = call(client, tokens['editor'], '/admin/v1/games/test-game', {'expected_revision': changed.json()['revision'], 'reason': 'Private URLs must never enter public image delivery.', 'changes': {'cover_url': 'https://127.0.0.1/private.png'}}, method='PATCH')
    assert denied.status_code == 422
    token = bootstrap(platform, client, True)
    detail = call(client, token, '/v1/games/test-game').json()
    response = client.get(detail['game']['cover_url']); assert response.status_code == 200 and response.headers['content-type'].startswith('image/png')
    response = client.get(detail['screenshots'][0]); assert response.status_code == 200 and response.headers['content-type'].startswith('image/jpeg')


def test_feedback_replay_with_same_attachment_body_survives_response_loss_window(system, monkeypatch):
    platform, client, _ = system; token = bootstrap(platform, client, False)
    key = uuid.uuid4().hex; body = {'category': 'other', 'description': '😀' * 10}
    first = call(client, token, '/v1/feedback', body, key=key)
    assert first.is_success, first.text
    with platform.sessions.begin() as db:
        ticket = db.get(Record, ('feedback', first.json()['ticket_id']))
        row = db.get(Record, ('idempotency', digest(canonical([ticket.owner, '/v1/feedback', key]))))
        assert row.data()['expires'] - time.time() > 23 * 3600
    second = call(client, token, '/v1/feedback', body, key=key)
    assert second.json()['ticket_id'] == first.json()['ticket_id']
    assert call(client, token, '/v1/feedback', {**body, 'description': '😀' * 9}).status_code == 422
    assert call(client, token, '/v1/feedback', {**body, 'description': '😀' * 2000}).is_success


@pytest.mark.parametrize('error,stage', [(URLError(socket.gaierror('private host')), 'dns'), (ssl.SSLError('private TLS detail'), 'tls'), (TimeoutError('private URL'), 'timeout')])
def test_probe_safe_failure_stage_has_no_exception_or_address(system, error, stage):
    platform, client, tokens = system
    obj = upload(client, tokens['editor'], b'probe-object', 'health_probe')
    platform.settings = replace(platform.settings, delivery_probe_object_id=obj['object_id'])
    def fail(*_): raise error
    result = probe(platform, fail)
    assert result['failure_stage'] == stage and result['code'] == 'DELIVERY_PROBE_FAILED'
    assert 'private' not in str(result)


def test_additional_client_record_contracts_preserve_unknown_cleanup_and_unvalidated_export():
    from catalog.contracts import validate
    receipt = {'cleanup_schema': 1, 'operation': 'temporary', 'game_id': '', 'completed_at': 1,
        'complete': False, 'deleted_bytes': '3', 'remaining_bytes': None,
        'measurement': 'file_bytes; filesystem availability is reported separately', 'available_bytes': '100',
        'entries': [], 'entry_count': 0, 'entries_truncated': False, 'notes': ['Unknown materials retained'], 'error_code': 'IO_WRITE_FAILED'}
    validate(receipt, 'client-state.schema.json#/$defs/CleanupReceipt')
    validate({'preservation_schema': 1, 'validation': 'unvalidated_recovery_copy', 'ordinary_save_import': False, 'files': []}, 'client-state.schema.json#/$defs/PreservationManifest')
    with pytest.raises(Exception): validate({**receipt, 'remaining_bytes': -1}, 'client-state.schema.json#/$defs/CleanupReceipt')


@pytest.mark.parametrize('game_visible', [True, False])
def test_isolated_signer_approval_uses_only_record_kinds_in_actual_sql_read_policy(system, tmp_path, game_visible):
    from pathlib import Path
    import re
    from signing.main import approved_payload
    platform, _, _ = system; manifest, _ = release(system, tmp_path)
    sql = (Path(__file__).resolve().parents[1] / 'signing/postgresql-boundary.sql').read_text(encoding='utf-8')
    policy = re.search(r'CREATE POLICY nsa_signer_read.*?USING \(kind IN \(([^)]+)\)\)', sql, re.S).group(1)
    allowed = set(re.findall(r"'([^']+)'", policy))
    assert not allowed.intersection({'roles', 'dev_admin', 'feedback', 'diagnostic', 'artifact'})
    if not game_visible: allowed.discard('game')
    with platform.sessions() as db:
        class PolicyFilteredSession:
            # This is a host contract check of the real SQL allowlist, not a
            # claim that a PostgreSQL role has been provisioned or exercised.
            def get(self, entity, key):
                assert entity is Record
                return db.get(entity, key) if key[0] in allowed else None
        if game_visible: assert approved_payload(PolicyFilteredSession(), 'release', 'test-release') == manifest
        else:
            with pytest.raises(PermissionError): approved_payload(PolicyFilteredSession(), 'release', 'test-release')


@pytest.mark.parametrize('declaration', [None, False, 1, 'true'])
def test_legacy_non_boolean_or_missing_declaration_cannot_receive_affirmative_approval(system, tmp_path, declaration):
    from catalog.approvals import approval_record
    platform, _, _ = system; release(system, tmp_path)
    with platform.sessions.begin() as db:
        game = db.get(Record, ('game', 'test-game')); data = game.data(); data['limitations_declared'] = declaration
        change(db, game, game.revision, data)
        with pytest.raises(PermissionError): approval_record(db, db.get(Record, ('release', 'test-release')), 'independent-reviewer', 'approve')
