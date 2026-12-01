"""Regressions for confirmed authorization, durable replay and update defects."""
import base64
from dataclasses import replace
import secrets
import time
import uuid
import pytest
from catalog.app import Platform
from catalog.auth import Actor
from catalog.artifact_access import require_artifact_read, require_reference_access
from catalog.config import https_endpoint
from catalog.crypto import canonical, digest, token_hash
from catalog.db import Record, change, create, rows
from catalog.receipts import ReceiptCipher, migrate_receipts
from test_distribution import bootstrap, call, upload
from test_credentials import enroll


def operator(platform, name, roles, **scope):
    token = secrets.token_urlsafe(48)
    with platform.sessions.begin() as db:
        create(db, 'dev_admin', token_hash(token), {'subject': name, 'roles': roles, 'all_games': False, **scope}, state='active')
    return token


def test_raw_private_artifacts_need_role_and_assigned_scope(system):
    platform, client, tokens = system
    rights = upload(client, tokens['editor'], b'private rights material', 'rights_document')
    path = '/admin/v1/artifacts/' + rights['object_id'] + '/access'
    support = operator(platform, 'support-only', ['support'], all_games=True)
    reviewer = operator(platform, 'scoped-reviewer', ['reviewer'], game_ids=['allowed-game'])
    assert call(client, tokens['viewer'], path).status_code == 403
    assert call(client, support, path).status_code == 403
    assert call(client, reviewer, path).status_code == 403  # no association yet
    with platform.sessions.begin() as db:
        create(db, 'rights', 'review-association', {'game_id': 'allowed-game', 'material_object_ids': [rights['object_id']]})
    grant = call(client, reviewer, path)
    assert grant.is_success and client.get(grant.json()['download_url']).content == b'private rights material'
    foreign = operator(platform, 'other-reviewer', ['reviewer'], game_ids=['other-game'])
    assert call(client, foreign, path).status_code == 403


def test_reference_write_cannot_launder_a_guessed_object_scope(system):
    platform, client, tokens = system
    content = upload(client, tokens['editor'], b'private content', 'content_archive')
    with platform.sessions() as db:
        actor = Actor('another-editor', {'editor'}, set(), game_ids={'mine'})
        with pytest.raises(PermissionError):
            require_reference_access(db, actor, {'game_id': 'mine', 'asset_object_ids': [content['object_id']]})
        actor.artifact_ids.add(content['object_id'])
        require_reference_access(db, actor, {'asset_object_ids': [content['object_id']]})


def test_bootstrap_response_is_encrypted_at_rest_and_exactly_replayed(system):
    platform, client, _ = system
    result, body, key = enroll(platform, client)
    with platform.sessions() as db:
        receipt = rows(db, 'idempotency')[0]
        assert result['access_token'] not in receipt.payload and result['refresh_token'] not in receipt.payload
        assert 'access_token' not in receipt.payload
        saved = receipt.data()
        assert 580 < saved['expires'] - time.time() <= 600
        assert platform.receipts.open(receipt.identity, saved['response']) == result
    assert client.post('/v1/bootstrap', json=body, headers={'Idempotency-Key': key}).json() == result


def test_receipt_cipher_rejects_cross_record_replay_and_tampering():
    cipher = ReceiptCipher(b'x' * 64)
    sealed = cipher.seal('a' * 64, {'access_token': 'not-a-real-token'})
    with pytest.raises(ValueError): cipher.open('b' * 64, sealed)
    raw = bytearray(base64.b64decode(sealed['payload'])); raw[-1] ^= 1
    with pytest.raises(ValueError): cipher.open('a' * 64, {**sealed, 'payload': base64.b64encode(raw).decode()})


def test_explicit_legacy_receipt_migration_keeps_rotation_window_and_payload(system):
    platform, _, _ = system
    expiry = int(time.time()) + 86400
    with platform.sessions.begin() as db:
        create(db, 'idempotency', 'legacy', {'digest': 'a' * 64, 'status': 200, 'expires': expiry, 'response': {'refresh_token': 'synthetic'}})
    assert migrate_receipts(platform.sessions, platform.receipts) == 1
    assert migrate_receipts(platform.sessions, platform.receipts) == 0
    with platform.sessions() as db:
        receipt = db.get(Record, ('idempotency', 'legacy'))
        assert receipt.data()['expires'] == expiry
        assert platform.receipts.open('legacy', receipt.data()['response']) == {'refresh_token': 'synthetic'}
        assert 'synthetic' not in receipt.payload


@pytest.mark.parametrize('value', ['http://service.test', 'https://name:credential@service.test', 'https://service.test?token=sensitive',
    'https://service.test/#secret', 'https://localhost', 'https://127.0.0.1', 'https://[::1]', 'https://169.254.169.254',
    'https://service.test:99999', 'https://service.test\\@other.test', 'https://bad host.test'])
def test_production_endpoints_fail_closed_without_echoing_input(value):
    with pytest.raises(RuntimeError) as error: https_endpoint(value, 'NSA_ENDPOINT', production=True)
    assert value not in str(error.value) and 'credential' not in str(error.value) and 'sensitive' not in str(error.value)


def test_key_revocation_is_audited_signed_and_sticky(system):
    platform, client, _ = system
    admin = operator(platform, 'key-admin', ['admin'])
    player = bootstrap(platform, client, False)
    request = {'reason': 'Retire the previous content signing root after the trust rollout.'}
    active = call(client, admin, '/admin/v1/signing-keys/' + platform.settings.key_id + '/revoke', request)
    assert active.status_code == 409
    first = call(client, player, '/v1/release-policies').json()
    response = call(client, admin, '/admin/v1/signing-keys/retired-content-v1/revoke', request)
    assert response.is_success, response.text
    second = call(client, player, '/v1/release-policies').json()
    policy = __import__('json').loads(base64.b64decode(second['payload_base64']))
    assert policy['revoked_key_ids'] == ['retired-content-v1']
    assert second['payload_sha256'] != first['payload_sha256']
    assert call(client, player, '/v1/release-policies').json() == second
    with pytest.raises(RuntimeError): Platform(replace(platform.settings, key_id='retired-content-v1'))


def test_app_update_is_monotonic_filtered_and_download_bound_to_selected_version(system):
    platform, client, tokens = system
    apk = upload(client, tokens['editor'], b'synthetic APK bytes for protocol tests only', 'app_apk')
    def metadata(version):
        return {'update_schema': 1, 'application_id': 'org.nsa.hall', 'version_code': version, 'version_name': '0.' + str(version),
                'min_api': 31, 'abis': ['arm64-v8a'], 'apk': apk, 'signing_certificate_sha256': 'c' * 64,
                'release_notes': 'Protocol fixture, not a playable app', 'published_at': '2026-12-01T00:00:00Z'}
    assert call(client, tokens['editor'], '/admin/v1/app-updates', {'reason': 'Publish protocol fixture version three.', 'metadata': metadata(3)}).is_success
    assert call(client, tokens['editor'], '/admin/v1/app-updates', {'reason': 'Attempt an older fixture after version three.', 'metadata': metadata(2)}).status_code == 409
    player = bootstrap(platform, client, False)
    assert call(client, player, '/v1/app-update').status_code == 422
    assert call(client, player, '/v1/app-update?app_version_code=3').status_code == 204
    assert call(client, player, '/v1/app-update?app_version_code=1&api_level=30').status_code == 204
    assert call(client, player, '/v1/app-update?app_version_code=1&application_id=other.app').status_code == 204
    selected = call(client, player, '/v1/app-update?app_version_code=1').json()
    assert __import__('json').loads(base64.b64decode(selected['payload_base64']))['version_code'] == 3
    assert call(client, player, '/v1/app-update/download?app_version_code=1&version_code=2').status_code == 204
    grant = call(client, player, '/v1/app-update/download?app_version_code=1&version_code=3').json()
    assert grant['object_id'] == apk['object_id']


def test_feedback_and_diagnostics_are_restricted_to_support_scope(system):
    platform, client, tokens = system
    support = operator(platform, 'assigned-oncall', ['oncall'], game_ids=['one-game'])
    with platform.sessions.begin() as db:
        for game in ['one-game', 'another-game']:
            create(db, 'feedback', 'ticket-' + game, {'ticket_id': 'ticket-' + game, 'game_id': game, 'description': 'Synthetic feedback fixture.'}, state='open')
    assert call(client, tokens['viewer'], '/admin/v1/feedback').status_code == 403
    response = call(client, support, '/admin/v1/feedback').json()
    assert [item['ticket_id'] for item in response['items']] == ['ticket-one-game']


def test_normative_role_route_enforces_contract_and_scopes_before_replay(system):
    platform, client, tokens = system
    admin = operator(platform, 'role-admin', ['admin'])
    body = {'expected_revision': 0, 'reason': 'Assign an independent reviewer to one explicit game.', 'roles': ['reviewer'], 'game_ids': ['allowed-game'], 'artifact_ids': [], 'all_games': False}
    result = call(client, admin, '/admin/v1/principals/new-reviewer/roles', body, method='PUT')
    assert result.is_success, result.text
    assert call(client, admin, '/admin/v1/principals/role-admin/roles', body, method='PUT').status_code == 403
    assert call(client, tokens['viewer'], '/admin/v1/health-summary').status_code == 403
    assert call(client, tokens['viewer'], '/admin/v1/releases').status_code == 403
    builder = operator(platform, 'canonical-builder', ['builder'])
    assert call(client, builder, '/admin/v1/me').json()['roles'] == ['builder']
    assert call(client, builder, '/admin/v1/health-summary').status_code == 403
    assert call(client, tokens['viewer'], '/admin/v1/me').status_code == 403
