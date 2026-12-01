"""Bounded host-only observations of the production catalogue HTTP path.

Uses synthetic database records (not the content publication workflow). Does not
read private content, contact an external service, run a device or use a browser.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch
import uuid


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--repository', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--source-revision', required=True)
    args = parser.parse_args()
    repository = args.repository.resolve()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(repository / 'services'))
    from fastapi.testclient import TestClient
    from sqlalchemy import func, select, text
    from catalog.app import create_app
    from catalog.config import Settings
    from catalog.db import CatalogueEntry, Record, create

    with patch.dict(os.environ, {'NSA_MODE': 'test', 'NSA_LOCAL_ROOT': str(output / 'service'),
                                'NSA_DATABASE_URL': 'sqlite:///' + (output / 'probe.sqlite').as_posix(),
                                'NSA_SIGNING_KEY': str(output / 'service' / 'test-key.pem'),
                                'NSA_SERVICE_SECRET': 'review-only-synthetic-secret-32-bytes', 'NSA_KEY_ID': 'review-test',
                                'NSA_OIDC_ISSUER': '', 'NSA_OIDC_AUDIENCE': '', 'NSA_OIDC_JWKS_URL': '',
                                'NSA_S3_BUCKET': '', 'NSA_S3_ENDPOINT': '',
                                'NSA_PUBLIC_URL': 'https://testserver'}):
        app = create_app(Settings.load())
    platform = app.state.platform
    with platform.sessions.begin() as db:
        for number in range(100):
            game, release = f'probe-game-{number:03}', f'probe-release-{number:03}'
            create(db, 'game', game, {'game_id': game, 'name': game, 'genre': 'puzzle'})
            create(db, 'rights', 'rights-' + game, {'game_id': game, 'regions': ['JP'],
                   'valid_from': '2026-01-01T00:00:00Z'}, state='approved')
            create(db, 'release', release, {'game_id': game, 'release_id': release,
                   'channel': 'official', 'rights_record_id': 'rights-' + game,
                   'build_id': 'build-' + game}, state='published')
            create(db, 'manifest', release, {'required_app_version_code': 1, 'archive': {'bytes': '100'}})
    observations = []
    with TestClient(app, base_url='https://testserver') as client:
        bootstrap = client.post('/v1/bootstrap', headers={'Idempotency-Key': uuid.uuid4().hex}, json={
            'app_version_code': 1, 'installation_nonce': uuid.uuid4().hex,
            'locale': 'en-US', 'channel': 'official'})
        bootstrap.raise_for_status()
        # Keep this credential in memory only; the evidence never includes it.
        headers = {'Authorization': 'Bearer ' + bootstrap.json()['access_token']}
        for number in range(10):
            began = time.perf_counter()
            response = client.get('/v1/catalogue', params={'limit': 24}, headers=headers)
            elapsed = (time.perf_counter() - began) * 1000
            response.raise_for_status()
            page = response.json()
            with platform.sessions() as db:
                snapshots = db.scalar(select(func.count()).select_from(Record).where(Record.kind == 'catalogue_snapshot'))
                entries = db.scalar(select(func.count()).select_from(CatalogueEntry))
                size = db.execute(text('PRAGMA page_count')).scalar() * db.execute(text('PRAGMA page_size')).scalar()
            observations.append({'first_page_request': number + 1, 'http_status': response.status_code,
                                 'returned_items': len(page['items']), 'snapshots': snapshots,
                                 'snapshot_entries': entries, 'sqlite_logical_bytes': size,
                                 'elapsed_ms': round(elapsed, 3)})
    result = {
        'source_revision': args.source_revision,
        'environment': 'Native Windows; test-mode ASGI TestClient; SQLite; no external network or device',
        'synthetic_record_count': 100, 'first_page_requests': 10, 'page_limit': 24,
        'configured_rights_regions': ['JP'], 'bootstrap_locale': 'en-US',
        'region_note': 'The locale is not a verified location. This demonstrates that no country context was required; it does not demonstrate delivery to a known out-of-region user.',
        'observations': observations,
        'limits': [
            'Synthetic published rows were inserted directly; this is not proof of the full rights review / publication / download workflow.',
            'Ten sequential requests are below the existing authenticated limit of 120 requests per minute.',
            'No concurrency, production PostgreSQL, load test, process RSS, OOM or service-level p95 was measured.',
            'The maintenance worker was not started. Source review, not this probe, establishes the 15-minute snapshot expiry and bounded purge.',
            'This is an optimization observation and does not change any device or deployment acceptance status.'
        ]}
    (output / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'result': str(output / 'result.json'), 'requests': len(observations),
                      'first': observations[0], 'last': observations[-1]}, ensure_ascii=False))


if __name__ == '__main__':
    main()
