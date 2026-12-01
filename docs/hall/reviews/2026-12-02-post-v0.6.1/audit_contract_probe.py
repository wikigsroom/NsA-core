"""Host-only audit HTTP response / normative schema observation.

Creates synthetic test-mode authentication and one synthetic audit fact. No
external network, private input, device, browser or virtualization is used.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import secrets
import sys
from unittest.mock import patch


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--repository', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--source-revision', required=True)
    args = parser.parse_args()
    repository, output = args.repository.resolve(), args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(repository / 'services'))
    from fastapi.testclient import TestClient
    from jsonschema import ValidationError
    from catalog.app import create_app
    from catalog.auth import Actor
    from catalog.config import Settings
    from catalog.contracts import validate
    from catalog.crypto import token_hash
    from catalog.db import create

    with patch.dict(os.environ, {'NSA_MODE': 'test', 'NSA_LOCAL_ROOT': str(output / 'service'),
                                'NSA_DATABASE_URL': 'sqlite:///' + (output / 'probe.sqlite').as_posix(),
                                'NSA_SIGNING_KEY': str(output / 'service' / 'test-key.pem'),
                                'NSA_SERVICE_SECRET': 'review-only-synthetic-secret-32-bytes', 'NSA_KEY_ID': 'review-test',
                                'NSA_OIDC_ISSUER': '', 'NSA_OIDC_AUDIENCE': '', 'NSA_OIDC_JWKS_URL': '',
                                'NSA_S3_BUCKET': '', 'NSA_S3_ENDPOINT': '',
                                'NSA_PUBLIC_URL': 'https://testserver'}):
        app = create_app(Settings.load())
    platform = app.state.platform
    token = secrets.token_urlsafe(48)
    with platform.sessions.begin() as db:
        create(db, 'dev_admin', token_hash(token), {'subject': 'synthetic-admin', 'roles': ['admin']}, state='active')
        platform.audit(db, Actor('synthetic-admin', {'admin'}, set()), 'synthetic-review',
                       'synthetic-target', 'synthetic-request', {'reason': 'Synthetic audit contract observation', 'expected_revision': 1})
    with TestClient(app, base_url='https://testserver') as client:
        response = client.get('/admin/v1/audit', headers={'Authorization': 'Bearer ' + token})
        response.raise_for_status()
        data = response.json()
        try:
            validate(data, 'domain.schema.json#/$defs/AuditPage')
            schema_result = {'valid': True}
        except ValidationError as error:
            schema_result = {'valid': False, 'validator': error.validator,
                             'instance_path': list(error.absolute_path), 'message': error.message}
    result = {'source_revision': args.source_revision,
              'environment': 'Native Windows; test-mode ASGI TestClient; SQLite; no external network or device',
              'request': 'GET /admin/v1/audit', 'http_status': response.status_code,
              'synthetic_audit_rows': len(data['items']), 'observed_item_keys': sorted(data['items'][0]),
              'schema': 'docs/engineering/contracts/domain.schema.json#/$defs/AuditPage',
              'schema_result': schema_result,
              'limits': ['This checks a production read endpoint with synthetic authentication and one synthetic audit row.',
                         'It does not execute publication, inspect private records or establish a production audit failure.',
                         'The timestamp exists under occurred_at; a schema mismatch does not mean an audit record was lost.']}
    (output / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
