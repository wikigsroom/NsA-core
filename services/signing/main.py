"""Run as a separate OS identity with key access and restricted DB credentials."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import time
import uuid
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from catalog.crypto import Signer, canonical, digest
from catalog.contracts import strict_json
from catalog.db import Audit, Record, connect, require_schema, utc_bound
from catalog.policy import policy_snapshot, write_fence
from catalog.approvals import require_release_approval

ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,159}')
PURPOSES = {'public_key', 'release', 'app_update', 'policy:official', 'policy:internal'}


@dataclass(frozen=True)
class SignerSettings:
    signing_key: Path
    key_id: str
    database_url: str
    token_hashes: dict
    mode: str = 'production'

    @classmethod
    def load(cls):
        path = Path(os.environ.get('NSA_SIGNER_PRIVATE_KEY', ''))
        key_id = os.environ.get('NSA_KEY_ID', '')
        database = os.environ.get('NSA_SIGNER_DATABASE_URL', '')
        hashes = json.loads(os.environ.get('NSA_SIGNER_CLIENTS_JSON', '{}'))
        if not path.is_absolute() or not key_id or not ID.fullmatch(key_id) or not database.startswith('postgresql'):
            raise RuntimeError('Signer requires its own absolute key path, key ID and restricted PostgreSQL identity')
        if not hashes or not isinstance(hashes, dict) or any(not re.fullmatch(r'[0-9a-f]{64}', k) or
                not isinstance(v, list) or not v or not set(v) <= PURPOSES for k, v in hashes.items()):
            raise RuntimeError('Signer requires explicit hashed service credentials and allowed purposes')
        return cls(path, key_id, database, hashes)


def approved_payload(db, purpose, target):
    if purpose == 'release':
        release = db.get(Record, ('release', target))
        if release is None or release.state not in ('published', 'unlisted'):
            raise PermissionError()
        require_release_approval(db, release)
        rights = db.get(Record, ('rights', release.data()['rights_record_id']))
        now = utc_bound(datetime.now(timezone.utc).isoformat(), '')
        if (rights is None or rights.state != 'approved' or rights.valid_from > now or rights.valid_until < now
                or not rights.data().get('reviewer_id') or rights.data()['reviewer_id'] == rights.owner):
            raise PermissionError()
        manifest = db.get(Record, ('manifest', target))
        if manifest is None or manifest.state != 'verified': raise PermissionError()
        return manifest.data()
    if purpose == 'app_update':
        update = db.get(Record, ('app_update', target))
        candidate = db.get(Record, ('app_update_candidate', target))
        if (update is None or update.state != 'published' or candidate is None or candidate.state not in ('approved', 'published')
                or candidate.data().get('reviewer_id') in (None, candidate.owner)
                or candidate.data().get('metadata_sha256') != digest(canonical(update.data()))):
            raise PermissionError()
        return update.data()
    raise PermissionError()


def create_signer_app(settings=None):
    settings = settings or SignerSettings.load()
    engine, sessions = connect(settings.database_url)
    require_schema(engine)
    signer = Signer(settings)  # This process alone has the private-key filesystem permission.
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.state.sessions, app.state.signer = sessions, signer

    def authorize(request, purpose):
        header = request.headers.get('Authorization', '')
        if not header.startswith('Bearer ') or len(header) > 1024: raise PermissionError()
        supplied = hashlib.sha256(header[7:].encode()).hexdigest()
        allowed = next((set(v) for k, v in settings.token_hashes.items() if hmac.compare_digest(k, supplied)), set())
        if purpose not in allowed: raise PermissionError()
        return 'signer-client-' + supplied[:24]

    async def body(request):
        raw = bytearray()
        async for chunk in request.stream():
            raw.extend(chunk)
            if len(raw) > 16384: raise ValueError()
        return strict_json(bytes(raw), 16384)

    def audit(db, actor, purpose, target, request_id, envelope, before=None):
        kinds = ('release', 'manifest') if purpose == 'release' else ('app_update', 'app_update_candidate') if purpose == 'app_update' else ('policy_snapshot', 'policy_sequence')
        references = []
        for kind in kinds:
            row = db.get(Record, (kind, 'global' if kind == 'policy_sequence' else target))
            if row is not None: references.append({'kind': kind, 'identity': row.identity, 'revision': row.revision})
        db.add(Audit(identity=uuid.uuid4().hex, actor=actor, action='sign_' + purpose, target=target,
            request_id=request_id, occurred=int(time.time()), payload=json.dumps({'reason': 'Controlled signing of committed approved facts',
                'expected_revision': None, 'revision_semantics': 'created_or_observed_policy' if purpose == 'policy' else 'read_only_committed_facts',
                'before_revisions': before, 'revisions': references,
                'payload_sha256': envelope['payload_sha256'], 'key_id': envelope['key_id']})))

    @app.get('/v1/public-key')
    def public_key(request: Request):
        try: authorize(request, 'public_key'); return signer.public_document()
        except PermissionError: return JSONResponse({'code': 'SIGNER_DENIED'}, status_code=403)

    @app.get('/v1/health')
    def health(request: Request):
        try:
            authorize(request, 'public_key')
            with sessions() as db:
                if db.get(Record, ('revoked_key', settings.key_id)): raise PermissionError()
            return {'status': 'ready', 'key_id': settings.key_id}
        except PermissionError: return JSONResponse({'code': 'SIGNER_DENIED'}, status_code=403)

    @app.post('/v1/sign')
    async def sign(request: Request):
        try:
            data = await body(request)
            if set(data) != {'purpose', 'target_id', 'payload_sha256', 'request_id'} or not ID.fullmatch(data['target_id']) or not ID.fullmatch(data['request_id']) or len(data['request_id']) > 50 or not re.fullmatch(r'[0-9a-f]{64}', data['payload_sha256']):
                raise ValueError()
            actor = authorize(request, data['purpose'])
            def execute():
                with sessions.begin() as db:
                    write_fence(db)
                    if db.get(Record, ('revoked_key', settings.key_id)): raise PermissionError()
                    payload = approved_payload(db, data['purpose'], data['target_id'])
                    if digest(canonical(payload)) != data['payload_sha256']: raise PermissionError()
                    envelope = signer.envelope(data['purpose'], payload)
                    audit(db, actor, data['purpose'], data['target_id'], data['request_id'], envelope)
                    return envelope
            return await run_in_threadpool(execute)
        except PermissionError: return JSONResponse({'code': 'SIGNER_DENIED'}, status_code=403)
        except (ValueError, KeyError, TypeError): return JSONResponse({'code': 'SIGNER_INVALID'}, status_code=422)
        except Exception: return JSONResponse({'code': 'SIGNER_UNAVAILABLE'}, status_code=503)

    @app.post('/v1/policy')
    async def policy(request: Request):
        try:
            data = await body(request)
            if set(data) != {'internal', 'request_id'} or type(data['internal']) is not bool or not ID.fullmatch(data['request_id']) or len(data['request_id']) > 50: raise ValueError()
            actor = authorize(request, 'policy:internal' if data['internal'] else 'policy:official')
            def execute():
                with sessions.begin() as db:
                    if db.get(Record, ('revoked_key', settings.key_id)): raise PermissionError()
                    write_fence(db)
                    scope = 'internal' if data['internal'] else 'official'
                    before = []
                    for kind, target in (('policy_snapshot', scope), ('policy_sequence', 'global')):
                        row = db.get(Record, (kind, target))
                        before.append({'kind': kind, 'identity': target, 'revision': row.revision if row else 0})
                    envelope = policy_snapshot(db, signer, data['internal'])
                    audit(db, actor, 'policy', scope, data['request_id'], envelope, before)
                    return envelope
            return await run_in_threadpool(execute)
        except PermissionError: return JSONResponse({'code': 'SIGNER_DENIED'}, status_code=403)
        except (ValueError, KeyError, TypeError): return JSONResponse({'code': 'SIGNER_INVALID'}, status_code=422)
        except Exception: return JSONResponse({'code': 'SIGNER_UNAVAILABLE'}, status_code=503)
    return app
