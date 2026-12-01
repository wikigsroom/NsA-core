"""Backup exercises real SQLite/read-back; no deployment or physical device."""
import io
import json
from pathlib import Path
import secrets
import sys
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'devtools'))
from hall_backup import backup, restore_extract, encrypt_stream, decrypt_stream, CHUNK
from hall_ops import load_environment, preflight, provision_admin


def test_encrypted_backup_round_trip_preserves_database_and_signing_state(system, tmp_path):
    platform, _, _ = system
    key = tmp_path / 'escrow.key'; key.write_bytes(secrets.token_bytes(32))
    output = tmp_path / 'catalogue.nsa-backup'
    result = backup(platform.settings, output, key)
    assert result['bytes'] > 0 and b'SQLite format 3' not in output.read_bytes()
    restored = tmp_path / 'isolated-restore'
    assert restore_extract(output, restored, key)['production_modified'] is False
    assert (restored / 'private/service-secret.bin').read_bytes() == platform.settings.secret
    assert (restored / 'private/signing-key.pem').read_bytes() == platform.settings.signing_key.read_bytes()
    assert json.loads((restored / 'backup-manifest.json').read_text())['database_kind'] == 'sqlite'
    with pytest.raises(ValueError): backup(platform.settings, output, key)
    with pytest.raises(ValueError): restore_extract(output, restored, key)


@pytest.mark.parametrize('damage', ['truncate', 'flip', 'append', 'wrong-key'])
def test_corrupt_backup_never_publishes_partial_restore(system, tmp_path, damage):
    platform, _, _ = system
    key = tmp_path / 'key'; key.write_bytes(secrets.token_bytes(32))
    original = tmp_path / 'original.backup'; backup(platform.settings, original, key)
    raw = bytearray(original.read_bytes())
    if damage == 'truncate': raw = raw[:-16]
    elif damage == 'flip': raw[-20] ^= 1
    elif damage == 'append': raw += b'extra'
    else: key.write_bytes(secrets.token_bytes(32))
    broken = tmp_path / 'broken.backup'; broken.write_bytes(raw)
    target = tmp_path / 'restore-target'
    with pytest.raises(Exception): restore_extract(broken, target, key)
    assert not target.exists() and original.exists()


def test_backup_stream_spans_multiple_authenticated_chunks():
    data = b'a' * CHUNK + b'b' * 100
    key = secrets.token_bytes(32); encrypted, restored = io.BytesIO(), io.BytesIO()
    encrypt_stream(io.BytesIO(data), encrypted, key)
    decrypt_stream(io.BytesIO(encrypted.getvalue()), restored, key)
    assert restored.getvalue() == data


def test_environment_file_is_data_and_offline_plan_is_not_deployment_acceptance(system, tmp_path, monkeypatch):
    platform, _, _ = system
    path = tmp_path / 'private.env'; path.write_text('NSA_API_PORT=8080\nNSA_KEY_ID=\'production-content-v1\'\n', encoding='utf-8')
    monkeypatch.setenv('NSA_API_PORT', '0'); monkeypatch.setenv('NSA_KEY_ID', 'old')
    load_environment(path)
    import os
    assert os.environ['NSA_API_PORT'] == '8080' and os.environ['NSA_KEY_ID'] == 'production-content-v1'
    assert preflight(platform.settings, online=False)['ready'] is False
    path.write_text('PATH=dangerous\n', encoding='utf-8')
    with pytest.raises(ValueError): load_environment(path)


def test_initial_admin_bootstrap_is_audited_and_cannot_replace_existing_admin(system):
    from catalog.db import Audit, Record
    from sqlalchemy import select
    platform, _, _ = system
    result = provision_admin(platform.settings, 'oidc-initial-operator', 'Initial host bootstrap before public service startup.')
    assert result['local_login_created'] is False
    with platform.sessions() as db:
        assert db.get(Record, ('roles', 'oidc-initial-operator')).data()['roles'] == ['admin']
        audit = db.scalar(select(Audit).where(Audit.action == 'provisionInitialAdmin'))
        assert audit.target == 'oidc-initial-operator' and audit.actor == 'host-bootstrap'
    with pytest.raises(ValueError): provision_admin(platform.settings, 'other-operator', 'Attempting another host bootstrap must be rejected.')
    with platform.sessions() as db: assert db.get(Record, ('roles', 'other-operator')) is None


def test_concurrent_first_admin_bootstrap_creates_exactly_one_assignment(system):
    from concurrent.futures import ThreadPoolExecutor
    from catalog.db import rows
    platform, _, _ = system
    def attempt(subject):
        try: return provision_admin(platform.settings, subject, 'Concurrent synthetic bootstrap fixture.')['state']
        except ValueError: return 'rejected'
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(attempt, ['oidc-a', 'oidc-b'])) == ['provisioned', 'rejected']
    with platform.sessions() as db: assert len([r for r in rows(db, 'roles') if 'admin' in r.data()['roles']]) == 1
