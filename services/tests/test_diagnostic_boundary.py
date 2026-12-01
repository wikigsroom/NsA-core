import io
import json
import time
import zipfile
import pytest
from catalog.crypto import digest
from catalog.db import Record
from catalog.diagnostics import verify_diagnostic
from test_distribution import bootstrap, call
from test_security_distribution_round import operator


def archive(report=None, name='diagnostic.json', extra=False):
    result = io.BytesIO()
    if report is None: report = {'app_version': '0.2.0-candidate', 'capability': {'api_level': 31, 'abi': 'arm64-v8a'}, 'transfers': [{'state': 'system_paused', 'bytes': '42', 'failures': 0}]}
    with zipfile.ZipFile(result, 'w') as zip:
        zip.writestr(name, json.dumps(report))
        if extra: zip.writestr('private-save.dat', 'not allowed')
    return result.getvalue()


@pytest.mark.parametrize('raw', [b'not a zip', archive(name='../diagnostic.json'), archive(extra=True), archive({'app_version': '0.2.0', 'capability': {'api_level': 31, 'abi': 'arm64-v8a'}, 'transfers': [], 'access_token': 'synthetic'})])
def test_diagnostic_rejects_extra_files_paths_and_unsupported_private_fields(raw):
    with pytest.raises(Exception): verify_diagnostic(raw)


def test_diagnostic_is_readable_only_through_assigned_ticket_and_retention_does_not_extend(system):
    platform, client, tokens = system
    player = bootstrap(platform, client, False)
    raw = archive(); sha = digest(raw)
    grant = call(client, player, '/v1/diagnostic-uploads', {'bytes': str(len(raw)), 'sha256': sha, 'content_type': 'application/zip', 'consent_version': '1', 'consented_at': '2026-12-01T00:00:00Z'}).json()
    assert client.put(grant['upload_url'], content=raw).is_success
    complete = '/v1/diagnostic-uploads/' + grant['upload_id'] + '/complete'
    assert call(client, player, complete, {'sha256': sha}).is_success
    with platform.sessions() as db: before = db.get(Record, ('diagnostic', grant['upload_id'])).data()['retention_until']
    assert call(client, player, complete, {'sha256': sha}).is_success
    with platform.sessions() as db: assert db.get(Record, ('diagnostic', grant['upload_id'])).data()['retention_until'] == before
    feedback = call(client, player, '/v1/feedback', {'category': 'other', 'description': 'A synthetic supported diagnostic attachment.', 'game_id': 'one-game', 'diagnostic_upload_id': grant['upload_id']}).json()
    path = '/admin/v1/feedback/' + feedback['ticket_id'] + '/diagnostic'
    assigned = operator(platform, 'diag-support', ['oncall'], game_ids=['one-game'])
    foreign = operator(platform, 'other-support', ['oncall'], game_ids=['another-game'])
    assert call(client, foreign, path).status_code == 403
    access = call(client, assigned, path)
    assert access.is_success and client.get(access.json()['download_url']).content == raw
    assert call(client, tokens['viewer'], path).status_code == 403
