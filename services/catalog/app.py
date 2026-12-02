"""Contract-driven HTTP service. Every normative operation is dispatched explicitly."""
from __future__ import annotations
import asyncio
from collections import defaultdict, deque
from datetime import datetime, timezone
import hashlib
import hmac
import json
import math
import logging
import os
from pathlib import Path
import re
import secrets
import time
from threading import Lock
import uuid
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from jsonschema import ValidationError
from sqlalchemy import select, func, update
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool
from .auth import Actor, Auth, CredentialExpired, require, require_contract_roles, canonical_roles
from .capability import meets_minimum
from .config import Settings
from .contracts import OPENAPI, strict_json, validate
from .crypto import signing_provider, canonical, digest, seal, token_hash, unseal
from .db import Audit, Base, Conflict, Record, change, connect, create, rows, related_rows, migrate_schema, require_schema
from .catalogue_query import materialize, page_entries, frozen_summary, admin_scope, snapshot_for, scope_key, SnapshotCapacity
from .regions import permits as region_permits, resolve as request_region, CODE as REGION_CODE
from .maintenance_health import summary as retention_summary
from .storage import Objects
from .policy import initialize_policy_sequence, policy_snapshot, write_fence
from .receipts import ReceiptCipher
from .artifact_access import require_artifact_read, require_reference_access
from .diagnostics import verify_diagnostic
from .record_access import can_read_record, require_record_access, can_read_audit
from .compatibility import evidence_for, runtime_fingerprint, validate_verified_identity, admission_metadata, public_evidence
from .approvals import approval_record, require_release_approval
from .metrics import accept as accept_observations, summary as metrics_summary, counter as metric_counter

logger = logging.getLogger('nsa.contracts')

def identity(prefix=''):
    return prefix + uuid.uuid4().hex

def utc(timestamp=None):
    return datetime.fromtimestamp(timestamp or time.time(), timezone.utc).isoformat().replace('+00:00', 'Z')

class ApiError(Exception):
    def __init__(self, code, message, status=400):
        self.code, self.message, self.status = code, message, status

def needed(db, kind, key):
    result = db.get(Record, (kind, key))
    if not result:
        raise ApiError('NOT_FOUND', 'The requested record was not found', 404)
    return result

def view(row):
    return {**row.data(), 'revision': row.revision, 'state': row.state}

def artifact(row):
    return {key: row.data()[key] for key in ('object_id', 'bytes', 'sha256')}

class Platform:
    def __init__(self, settings):
        self.settings = settings
        self.engine, self.sessions = connect(settings.database_url)
        if settings.mode != 'production':
            migrate_schema(self.engine)
            initialize_policy_sequence(self.sessions)
        else: require_schema(self.engine)
        self.signer, self.objects, self.auth = signing_provider(settings), Objects(settings), Auth(settings)
        self.receipts = ReceiptCipher(settings.secret)
        with self.sessions() as db:
            if db.get(Record, ('revoked_key', settings.key_id)) is not None:
                raise RuntimeError('The configured signing key has been permanently revoked')
        self.limits = defaultdict(deque)
        self.rate_lock = Lock()
        self.catalogue_observations = deque(maxlen=10000)
        self.observation_started = time.monotonic()
        self.observation_truncated_until = 0.0
        self.instance_id = uuid.uuid4().hex[:12]

    def credentials(self, db, installation_id, scopes):
        access, refresh = secrets.token_urlsafe(48), secrets.token_urlsafe(64)
        expires = int(time.time()) + 3600
        data = {'installation_id': installation_id, 'expires': expires, 'scopes': scopes}
        create(db, 'credential', token_hash(access), data, installation_id, 'active')
        create(db, 'refresh', token_hash(refresh), {**data, 'expires': int(time.time()) + 30 * 86400}, installation_id, 'active')
        return {'installation_id': installation_id, 'access_token': access, 'expires_at': utc(expires), 'refresh_token': refresh}

    def signed_url(self, object_id, owner, method='GET', seconds=900, part=None, region=None):
        if self.objects.s3:
            if part:
                return self.objects.presign('upload_part', self.objects.upload_key(object_id), UploadId=part['upload_id'], PartNumber=part['number'])
            return self.objects.presign('get_object' if method == 'GET' else 'put_object', object_id if method == 'GET' else self.objects.upload_key(object_id))
        grant = seal(self.settings.secret, {'object': object_id, 'owner': owner, 'method': method,
                                          'exp': int(time.time()) + seconds, 'part': part['number'] if part else None, 'region': region})
        return f'{self.settings.public_url}/objects/{object_id}?grant={grant}'

    def audit(self, db, actor, action, target, request_id, data):
        # Store references and reasons, never bearer tokens or private material contents.
        kinds = (('app_update', 'app_update_candidate') if action == 'publishAppUpdate' else
                 ('app_update_candidate',) if 'AppUpdateCandidate' in action else
                 ('revoked_key',) if action == 'revokeSigningKey' else
                 ('roles',) if action in ('changeSubjectRoles', 'setPrincipalRoles', 'assignSubjectRoles') else
                 ('rights',) if 'Rights' in action else ('release',) if 'Release' in action else
                 ('evidence',) if 'CompatibilityEvidence' in action else ('build',) if 'Build' in action else
                 ('game',) if 'Game' in action else ('artifact',) if 'ArtifactUpload' in action else
                 ('feedback',) if 'Feedback' in action else ())
        matches = list(db.scalars(select(Record).where(Record.identity == target, Record.kind.in_(kinds))))
        revisions = [{'kind': row.kind, 'revision': row.revision} for row in matches]
        db.add(Audit(identity=identity(), actor=actor.identity, action=action, target=target, request_id=request_id,
                     occurred=int(time.time()), payload=json.dumps({'reason': data.get('reason', ''), 'expected_revision': data.get('expected_revision'),
                         'before_revision': data.get('expected_revision', 0 if action.startswith('create') or action in ('publishAppUpdate', 'registerBuild', 'revokeSigningKey') else None),
                         'before_revisions': data.get('_audit_before', []), 'after_revisions': revisions})))

    def admin_result(self, db, row, request_id, operation=None):
        operation_id = operation or identity('op-')
        if not operation:
            create(db, 'operation', operation_id, {'target_id': row.identity, 'state': 'succeeded'}, state='succeeded')
        return {'operation_id': operation_id, 'target_id': row.identity, 'revision': row.revision, 'state': row.state, 'request_id': request_id}

    def manifest(self, db, release):
        return needed(db, 'manifest', release.identity).data()

    def rights_allow(self, db, release, actor):
        if release.data()['channel'] == 'internal' and 'internal_content' not in actor.scopes:
            return False
        rights = needed(db, 'rights', release.data()['rights_record_id'])
        data = rights.data()
        now = utc()
        from .db import utc_bound
        if rights.state != 'approved' or rights.valid_from > utc_bound(now, '') or rights.valid_until < utc_bound(now, ''):
            return False
        return region_permits(data.get('regions', []), actor.region)

    def visible(self, db, release, actor):
        from .approvals import effective_release_state
        return effective_release_state(release) == 'published' and self.rights_allow(db, release, actor)

    def held_grant(self, db, release, actor):
        from .approvals import effective_release_state
        if effective_release_state(release) not in ('published', 'unlisted') or not self.rights_allow(db, release, actor):
            return False
        return bool(db.scalar(select(Record.identity).where(Record.kind == 'download', Record.related_key == release.identity,
                    Record.owner == actor.identity, Record.state == 'active', Record.expires_at > time.time()).limit(1)))

    def compatibility(self, db, release, *args, **kwargs):
        result = self._compatibility(db, release, *args, **kwargs)
        game = needed(db, 'game', release.data()['game_id']).data()
        result['known_limitations'] = list(dict.fromkeys([*game.get('known_limitations', []), *result.get('known_limitations', [])]))
        return result

    def _compatibility(self, db, release, capability=None, app_version=1, app_build_id=None, registry_sha=None, runtime_bindings=None):
        manifest = self.manifest(db, release)
        if app_version < manifest['required_app_version_code']:
            status, reason = 'app_update_required', 'app_version'
        elif capability and not meets_minimum(capability, manifest['minimum_capability']):
            status, reason = 'unsupported', 'minimum_capability'
        elif release.state == 'blocked':
            status, reason = 'unsupported', 'release_blocked'
        else:
            verified = evidence_for(db, release, manifest, capability, app_version, app_build_id, registry_sha, runtime_bindings or [])
            status = verified.data()['result'] if verified else 'unverified'
            reason = 'device_evidence' if status == 'verified' else 'experimental_evidence' if verified else 'current_combination_not_verified'
            result = {'status': status, 'reason_code': reason, 'evaluated_at': utc(), 'known_limitations':
                verified.data().get('known_limitations', []) if status == 'verified' else ['Actual gameplay and save/reload are not formally verified for this device.']}
            if verified:
                result['evidence_id'] = verified.identity
                result['evidence_summary'] = public_evidence(verified)
            return result
        return {'status': status, 'reason_code': reason, 'evaluated_at': utc(), 'required_app_version_code': manifest['required_app_version_code'], 'known_limitations': []}

    def summary(self, db, release):
        game = needed(db, 'game', release.data()['game_id']).data()
        manifest = self.manifest(db, release)
        return {'game_id': game['game_id'], 'name': game['name'], 'aliases': game.get('aliases', []), 'genre': game['genre'],
                **({'cover_object_id': game['cover_object_id']} if game.get('cover_object_id') else {}),
                'release_id': release.identity, 'published_at': release.data().get('published_at', utc(release.updated)),
                'compatibility': self.compatibility(db, release), 'download_bytes': manifest['archive']['bytes'], **admission_metadata(manifest)}

    def admit_game_images(self, db, actor, data):
        if data.get('cover_url'): raise ValueError('Choose a verified cover_object_id instead of an arbitrary URL')
        for key, kind in [(data.get('cover_object_id'), 'cover'), *((key, 'screenshot') for key in data.get('screenshot_object_ids', []))]:
            if not key: continue
            row = needed(db, 'artifact', key); require_artifact_read(db, actor, row)
            if row.state != 'verified' or row.data().get('kind') != kind or not row.data().get('image_admission'):
                raise ValueError('Images must pass controlled raster admission')

    def image_url(self, db, key, release_id, actor):
        row = db.get(Record, ('artifact', key)) if key else None
        if not row or row.state != 'verified' or not row.data().get('image_admission'): return None
        if self.objects.s3:
            from .media import mime
            return self.objects.presign('get_object', key, ResponseContentType=mime(row.data()))
        grant = seal(self.settings.secret, {'object': key, 'owner': 'image:' + release_id, 'method': 'GET',
            'part': None, 'exp': int(time.time()) + 900, 'region': actor.region, 'internal': 'internal_content' in actor.scopes})
        return self.settings.public_url + '/objects/' + key + '?grant=' + grant

    def with_cover(self, db, item, actor):
        item = {k: v for k, v in item.items() if k != 'cover_url'}
        url = self.image_url(db, item.get('cover_object_id'), item['release_id'], actor)
        if url: item['cover_url'] = url
        return item

    def page(self, db, kind, query, transform=view, predicate=lambda row: True, actor=None):
        limit = min(max(int(query.get('limit', 24)), 1), 50)
        offset = 0
        if query.get('cursor'):
            cursor = unseal(self.settings.secret, query['cursor'])
            if cursor.get('kind') != kind:
                raise ValueError('Cursor belongs to another collection')
            offset = cursor['offset']
        if type(offset) is not int or offset < 0: raise ValueError('Invalid page offset')
        statement = select(Record).where(Record.kind == kind)
        if actor is not None: statement = statement.where(admin_scope(db, actor))
        items = list(db.scalars(statement.order_by(Record.created.desc(), Record.identity).offset(offset).limit(limit + 1)))
        next_cursor = seal(self.settings.secret, {'kind': kind, 'offset': offset + limit, 'exp': int(time.time()) + 900}) if len(items) > limit else None
        return {'items': [transform(r) for r in items[:limit] if predicate(r)], 'next_cursor': next_cursor}

    def dispatch(self, db, op, body, path, query, actor, request_id):
        if op == 'submitUsageObservations':
            return accept_observations(self, db, actor, body)
        if op == 'getAppUpdateArtifact':
            update = self.app_update(db, query, actor, artifact=True)
            if update is None: return None
            info = update['apk']
            row = needed(db, 'artifact', info['object_id'])
            if row.state != 'verified': raise Conflict('Update artifact is not verified')
            return {**info, 'download_url': self.signed_url(row.identity, 'update-' + actor.identity), 'expires_at': utc(time.time() + 900)}
        if op == 'bootstrapInstallation':
            if body['channel'] == 'internal':
                grant = body.get('access_grant', '')
                record = db.get(Record, ('access_grant', token_hash(grant)))
                if not record or record.state != 'active' or record.data()['expires'] < time.time():
                    raise ApiError('CAT_SCOPE_DENIED', 'A valid internal testing invitation is required', 403)
                scopes = ['internal_content']
                change(db, record, record.revision, record.data(), 'consumed')
            else:
                scopes = []
            installation = identity('installation-')
            create(db, 'installation', installation, {'nonce': digest(body['installation_nonce'].encode()), 'channel': body['channel']}, state='active')
            return self.credentials(db, installation, scopes)
        if op == 'refreshInstallationCredential':
            row = db.get(Record, ('refresh', token_hash(body['refresh_token'])))
            if not row or row.state != 'active' or row.data()['expires'] < time.time():
                raise ApiError('AUTH_EXPIRED', 'Refresh credential expired or was rotated', 401)
            data = row.data()
            change(db, row, row.revision, data, 'rotated')
            return self.credentials(db, row.owner, data['scopes'])
        if op == 'listCatalogue':
            from .db import normalize_search
            q = normalize_search(query.get('q', ''))
            if len(q) > 64:
                raise ValueError('Search is limited to 64 characters')
            binding = digest(canonical({'owner': actor.identity, 'q': q, 'genre': query.get('genre', '')}))
            offset = 0
            if query.get('cursor'):
                try:
                    cursor = unseal(self.settings.secret, query['cursor'])
                    row = db.get(Record, ('catalogue_snapshot', cursor['snapshot']))
                    if row is None: raise ValueError('Expired snapshot was collected')
                    snapshot = row.data()
                    same_scope = snapshot.get('scope_key') == scope_key(actor, q, query.get('genre', '')) if snapshot.get('storage') == 'database-v2' else snapshot.get('binding') == binding
                    if cursor['binding'] != binding or not same_scope or snapshot['expires'] < time.time():
                        raise ValueError('Expired or mismatched snapshot')
                    offset = cursor['offset']
                except (ValueError, KeyError):
                    raise ApiError('CURSOR_EXPIRED', 'Start a new catalogue search', 409)
            else:
                try: snapshot = snapshot_for(db, actor, q, query.get('genre', ''), self.settings)
                except SnapshotCapacity: raise ApiError('CATALOGUE_CAPACITY', 'Catalogue capacity is temporarily unavailable; retry after existing snapshots expire', 503)
            limit = min(max(int(query.get('limit', 24)), 1), 50)
            if type(offset) is not int or offset < 0: raise ApiError('CURSOR_EXPIRED', 'Start a new catalogue search', 409)
            if snapshot.get('storage') in ('database-v1', 'database-v2'):
                page = [frozen_summary(entry, snapshot['updated_at'], utc) for entry in page_entries(db, snapshot['snapshot_id'], offset, limit)]
                total = snapshot['count']
            else: page, total = snapshot['items'][offset:offset + limit], len(snapshot['items'])
            # A cached snapshot must never bypass a later block or withdrawal.
            page = [self.with_cover(db, item, actor) for item in page if self.visible(db, needed(db, 'release', item['release_id']), actor)]
            next_cursor = seal(self.settings.secret, {'snapshot': snapshot['snapshot_id'], 'binding': binding, 'offset': offset + limit,
                                                     'exp': snapshot['expires']}) if total > offset + limit else None
            return {'items': page, 'next_cursor': next_cursor, 'snapshot_id': snapshot['snapshot_id'], 'updated_at': snapshot['updated_at']}
        if op == 'getGameDetail':
            releases = [r for r in db.scalars(select(Record).where(Record.kind == 'release', Record.game_key == path['game_id']).order_by(Record.created.desc(), Record.identity)) if self.visible(db, r, actor)]
            if not releases: raise ApiError('NOT_FOUND', 'Game is not available in this catalogue', 404)
            release, game = releases[0], needed(db, 'game', path['game_id']).data()
            manifest = self.manifest(db, release)
            return {'game': self.with_cover(db, self.summary(db, release), actor), 'game_version': release.data()['game_version'], 'manifest_sha256': digest(canonical(manifest)),
                    'languages': game['languages'], 'input_modes': game['input_modes'], 'description': game['description'],
                    'screenshots': [url for key in game.get('screenshot_object_ids', []) if (url := self.image_url(db, key, release.identity, actor))],
                    'download_bytes': manifest['archive']['bytes'], 'unpacked_bytes': manifest['unpacked_bytes'], 'working_bytes': manifest['working_bytes'], 'file_index_bytes': manifest['file_index']['bytes'], 'chunk_index_bytes': manifest['chunk_index']['bytes'],
                    'runtime_slot_id': manifest['runtime']['runtime_slot_id'], 'offline_permitted': manifest['offline_permitted'], 'release_state': release.state,
                    **admission_metadata(manifest)}
        if op == 'evaluateCompatibility':
            context = identity('cap-')
            data = {**body, 'expires': int(time.time()) + 3600}
            evaluations = []
            for key in body['release_ids']:
                release = needed(db, 'release', key)
                if not self.visible(db, release, actor): continue
                evaluations.append({'release_id': key, 'compatibility': self.compatibility(db, release, body['capability'], body['app_version_code'],
                    body.get('app_build_id'), body.get('runtime_registry_sha256'), body.get('runtime_bindings'))})
            if not evaluations:
                raise ApiError('NOT_FOUND', 'No requested release is currently available; refresh the catalogue', 404)
            create(db, 'capability', context, data, actor.identity, 'active')
            return {'evaluations': evaluations, 'capability_context_id': context, 'expires_at': utc(data['expires'])}
        if op == 'getReleaseManifest':
            release = needed(db, 'release', path['release_id'])
            if not (self.visible(db, release, actor) or self.held_grant(db, release, actor)):
                raise ApiError('NOT_FOUND', 'The requested manifest is not available to this installation', 404)
            require_release_approval(db, release)
            return self.signer.envelope('release', self.manifest(db, release))
        if op == 'createDownloadSession':
            release = needed(db, 'release', body['release_id'])
            if not self.visible(db, release, actor): raise ApiError('RELEASE_BLOCKED', 'Release cannot be downloaded', 403)
            require_release_approval(db, release)
            manifest = self.manifest(db, release)
            if body['manifest_sha256'] != digest(canonical(manifest)): raise Conflict('Manifest identity differs')
            context = needed(db, 'capability', body['capability_context_id'])
            capability = context.data()
            if context.owner != actor.identity or capability['expires'] < time.time() or body['runtime_registry_sha256'] != capability['runtime_registry_sha256'] or body['app_version_code'] != capability['app_version_code'] or body.get('app_build_id') != capability.get('app_build_id') or release.identity not in capability['release_ids']:
                raise PermissionError('Capability context is expired or belongs to another request')
            evaluation = self.compatibility(db, release, capability['capability'], body['app_version_code'], capability.get('app_build_id'),
                capability.get('runtime_registry_sha256'), capability.get('runtime_bindings'))
            if evaluation['status'] != 'verified' and not (evaluation['status'] in ('experimental', 'unverified') and 'internal_content' in actor.scopes and body.get('experimental_acknowledged')):
                raise ApiError('DEVICE_UNVERIFIED', 'Compatibility requires verified evidence or explicit internal experimental consent', 422)
            obj = next((manifest[k] for k in ('archive', 'file_index', 'chunk_index') if manifest[k]['object_id'] == body['object_id']), None)
            if not obj: raise PermissionError('Object does not belong to this manifest')
            session_id = identity('download-')
            data = {'release_id': release.identity, 'manifest_sha256': body['manifest_sha256'], **obj, 'expires': int(time.time()) + 7 * 86400,
                    'scopes': sorted(actor.scopes), 'region': actor.region}
            data['etag'] = needed(db, 'artifact', obj['object_id']).data().get('etag', '"' + obj['sha256'] + '"')
            create(db, 'download', session_id, data, actor.identity, 'active')
            return self.download_grant(session_id, data, actor.identity, actor.region)
        if op == 'renewDownloadSession':
            row = needed(db, 'download', path['download_session_id'])
            data = row.data()
            release = needed(db, 'release', data['release_id'])
            if row.owner != actor.identity or data['expires'] < time.time() or any(body[k] != data[k] for k in ('object_id', 'manifest_sha256')): raise PermissionError('Download session identity differs or expired')
            if row.state != 'active' or not self.held_grant(db, release, actor): raise ApiError('RELEASE_BLOCKED', 'The existing grant is no longer permitted', 403)
            return self.download_grant(row.identity, data, actor.identity, actor.region)
        if op == 'getReleasePolicies':
            return policy_snapshot(db, self.signer, 'internal_content' in actor.scopes)
        if op == 'getAppUpdate':
            candidate = self.app_update(db, query, actor)
            return self.signer.envelope('app_update', candidate) if candidate else None
        if op == 'createDiagnosticUpload':
            if int(body['bytes']) > 10 * 1024 * 1024: raise ValueError('Diagnostic limit is 10 MiB')
            upload_id = identity('diagnostic-')
            create(db, 'diagnostic', upload_id, {**body, 'object_id': upload_id, 'expires': int(time.time()) + 900}, actor.identity, 'pending')
            return {'upload_id': upload_id, 'upload_url': self.signed_url(upload_id, actor.identity, 'PUT'), 'expires_at': utc(time.time() + 900), 'maximum_bytes': '10485760'}
        if op == 'completeDiagnosticUpload':
            row = needed(db, 'diagnostic', path['upload_id'])
            if row.owner != actor.identity: raise PermissionError('Diagnostic owner differs')
            if row.state == 'verified':
                if row.data()['sha256'] != body['sha256']: raise Conflict('Diagnostic digest changed')
                return {'upload_id': row.identity, 'verified': True, 'retention_until': utc(row.data()['retention_until'])}
            if row.state != 'pending' or row.data()['expires'] < time.time(): raise PermissionError('Diagnostic upload has expired')
            size, sha = self.objects.size_hash(row.identity)
            if sha != body['sha256'] or sha != row.data()['sha256'] or size != int(row.data()['bytes']): raise ValueError('Diagnostic read-back verification failed')
            verify_diagnostic(self.objects.read(row.identity, 10 * 1024 * 1024), row.data()['content_type'])
            change(db, row, row.revision, {**row.data(), 'retention_until': int(time.time()) + self.settings.diagnostic_retention_days * 86400}, 'verified')
            return {'upload_id': row.identity, 'verified': True, 'retention_until': utc(row.data()['retention_until'])}
        if op == 'submitFeedback':
            if body.get('diagnostic_upload_id'):
                diagnostic = needed(db, 'diagnostic', body['diagnostic_upload_id'])
                if diagnostic.owner != actor.identity or diagnostic.state != 'verified': raise PermissionError('Diagnostic is not a verified upload owned by this installation')
            ticket = identity('feedback-')
            received = utc()
            create(db, 'feedback', ticket, {**body, 'ticket_id': ticket, 'received_at': received, 'status': 'open'}, actor.identity, 'open')
            return {'ticket_id': ticket, 'received_at': received, 'diagnostic_attached': bool(body.get('diagnostic_upload_id'))}
        return self.admin(db, op, body, path, query, actor, request_id)

    def download_grant(self, key, data, owner, region=None):
        return {'download_session_id': key, **{k: data[k] for k in ('release_id', 'manifest_sha256', 'object_id', 'bytes', 'sha256')},
                'etag': data.get('etag', '"' + data['sha256'] + '"'), 'url': self.signed_url(data['object_id'], owner, region=region), 'expires_at': utc(time.time() + 900)}

    def app_update(self, db, query, actor, artifact=False):
        current = int(query['app_version_code'])
        if current < 0: raise ValueError('Invalid installed version')
        application = query.get('application_id', 'org.nsa.hall')
        channel = query.get('channel', 'official')
        if channel not in ('official', 'internal'): raise ValueError('Invalid update channel')
        if channel == 'internal' and 'internal_content' not in actor.scopes:
            raise PermissionError('Internal update channel requires an internal installation')
        api_level, abi = int(query.get('api_level', 2**31 - 1)), query.get('abi', 'arm64-v8a')
        requested = int(query['version_code']) if query.get('version_code') is not None else None
        if artifact and requested is None: raise ValueError('An exact update version is required')
        candidates = [r.data() for r in rows(db, 'app_update') if r.state == 'published']
        candidates = [item for item in candidates if item['application_id'] == application
                      and item.get('channel', 'official') == channel and current < item['version_code']
                      and item['min_api'] <= api_level and abi in item['abis']
                      and (requested is None or item['version_code'] == requested)]
        return max(candidates, key=lambda item: item['version_code']) if candidates else None

    def admin(self, db, op, body, path, query, actor, request_id):
        if op == 'listAppUpdateCandidates':
            require(actor, 'read')
            return self.page(db, 'app_update_candidate', query, predicate=lambda row: can_read_record(db, actor, row), actor=actor)
        if op == 'createAppUpdateCandidate':
            require(actor, 'release')
            metadata = body['metadata']; validate(metadata, 'app-update.schema.json')
            apk = needed(db, 'artifact', metadata['apk']['object_id'])
            require_artifact_read(db, actor, apk)
            if apk.state != 'verified' or apk.data()['kind'] != 'app_apk' or any(apk.data()[k] != metadata['apk'][k] for k in ('bytes', 'sha256')):
                raise Conflict('App update APK is not verified')
            target = metadata['application_id'] + '-' + metadata.get('channel', 'official') + '-' + str(metadata['version_code'])
            row = create(db, 'app_update_candidate', target, {'candidate_id': target, 'metadata': metadata,
                'metadata_sha256': digest(canonical(metadata))}, actor.identity, 'draft')
            self.audit(db, actor, op, target, request_id, body)
            return self.admin_result(db, row, request_id)
        if op == 'reviewAppUpdateCandidate':
            require(actor, 'review')
            row = needed(db, 'app_update_candidate', path['candidate_id']); require_record_access(db, actor, row)
            if row.owner == actor.identity: raise PermissionError('A different reviewer must approve this App update')
            if row.state not in ('draft', 'rejected'): raise Conflict('The App update candidate cannot be reviewed in this state')
            metadata = row.data()['metadata']
            apk = needed(db, 'artifact', metadata['apk']['object_id']); require_artifact_read(db, actor, apk)
            if apk.state != 'verified' or any(apk.data()[k] != metadata['apk'][k] for k in ('bytes', 'sha256')):
                raise Conflict('The candidate APK identity changed')
            row = change(db, row, body['expected_revision'], {**row.data(), 'reviewer_id': actor.identity, 'review_reason': body['reason']},
                         'approved' if body['verdict'] == 'approve' else 'rejected')
            self.audit(db, actor, op, row.identity, request_id, body)
            return self.admin_result(db, row, request_id)
        if op == 'getOperatorIdentity':
            return {'subject_id': actor.identity, 'roles': sorted(canonical_roles(actor)), 'game_ids': sorted(actor.game_ids), 'artifact_ids': sorted(actor.artifact_ids), 'all_games': actor.all_games}
        if op == 'listAppUpdates':
            require(actor, 'read')
            return self.page(db, 'app_update', query)
        if op == 'getCompatibilityEvidence':
            require(actor, 'read')
            row = needed(db, 'evidence', path['evidence_id'])
            release = needed(db, 'release', row.data()['release_id'])
            require_record_access(db, actor, row)
            result = view(row)
            result.pop('recorded_release_revision', None)  # Private approval binding, outside EvidenceView.
            return result
        if op == 'getDiagnosticAccess':
            require(actor, 'feedback')
            ticket = needed(db, 'feedback', path['ticket_id'])
            require_record_access(db, actor, ticket)
            diagnostic_id = ticket.data().get('diagnostic_upload_id')
            if not diagnostic_id: raise ApiError('NOT_FOUND', 'This ticket has no diagnostic attachment', 404)
            if not (actor.all_games or diagnostic_id in actor.artifact_ids or ticket.data().get('game_id') in actor.game_ids):
                raise PermissionError('This diagnostic ticket is outside the assigned support scope')
            row = needed(db, 'diagnostic', diagnostic_id)
            if row.state != 'verified' or row.data().get('retention_until', 0) < time.time(): raise ApiError('NOT_FOUND', 'Diagnostic retention has ended', 404)
            return {**artifact(row), 'content_type': row.data()['content_type'], 'download_url': self.signed_url(row.identity, actor.identity), 'expires_at': utc(time.time() + 900)}
        if op in ('getSigningKeyStatus', 'revokeSigningKey'):
            require(actor, 'keys')
            if op == 'getSigningKeyStatus':
                return {'active_key_id': self.settings.key_id, 'revoked_key_ids': sorted(r.identity for r in rows(db, 'revoked_key'))}
            key_id = path['key_id']
            if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,159}', key_id): raise ValueError('Invalid signing key identity')
            if key_id == self.settings.key_id:
                raise Conflict('Install and activate a replacement trust root before revoking the active signing key')
            write_fence(db)
            row = create(db, 'revoked_key', key_id, {'key_id': key_id, 'reason': body['reason'], 'revoked_at': utc()}, actor.identity, 'revoked')
            self.audit(db, actor, op, key_id, request_id, body)
            return self.admin_result(db, row, request_id)
        if op in ('getSubjectRoles', 'changeSubjectRoles', 'setPrincipalRoles', 'querySubjectRoles', 'assignSubjectRoles'):
            require(actor, 'roles')
            subject = body.get('subject_id') or path.get('subject_id', path.get('principal_id'))
            row = db.get(Record, ('roles', subject))
            if op in ('getSubjectRoles', 'querySubjectRoles'): return {'subject_id': subject, 'revision': row.revision if row else 0,
                                               **(row.data() if row else {'roles': ['viewer'], 'game_ids': [], 'artifact_ids': [], 'all_games': False})}
            if subject == actor.identity: raise PermissionError('An administrator cannot change their own roles')
            from .auth import ROLE_ACTIONS
            if any(role not in ROLE_ACTIONS for role in body['roles']): raise ValueError('Unknown role')
            assignment = {key: body.get(key, default) for key, default in [('roles', []), ('game_ids', []), ('artifact_ids', []), ('all_games', False)]}
            if row: row = change(db, row, body['expected_revision'], assignment, 'active')
            else:
                if body['expected_revision'] != 0: raise Conflict('Role record has not been created')
                row = create(db, 'roles', subject, assignment, actor.identity, 'active')
            self.audit(db, actor, op, subject, request_id, body)
            return self.admin_result(db, row, request_id)
        if op == 'publishAppUpdate':
            require(actor, 'publish')
            metadata = body['metadata']; validate(metadata, 'app-update.schema.json')
            write_fence(db)
            target = metadata['application_id'] + '-' + metadata.get('channel', 'official') + '-' + str(metadata['version_code'])
            candidate = needed(db, 'app_update_candidate', target)
            require_record_access(db, actor, candidate)
            if candidate.state != 'approved' or candidate.data()['metadata_sha256'] != digest(canonical(metadata)):
                raise Conflict('The exact App update metadata needs independent approval')
            previous = [r.data()['version_code'] for r in rows(db, 'app_update')
                        if r.data()['application_id'] == metadata['application_id']
                        and r.data().get('channel', 'official') == metadata.get('channel', 'official')]
            if previous and metadata['version_code'] <= max(previous):
                raise Conflict('App update version must increase within the application and channel')
            apk = needed(db, 'artifact', metadata['apk']['object_id'])
            require_artifact_read(db, actor, apk)
            if apk.state != 'verified' or apk.data()['kind'] != 'app_apk' or any(apk.data()[key] != metadata['apk'][key] for key in ('bytes', 'sha256')): raise Conflict('App update APK is not verified')
            before = [{'kind': 'app_update', 'revision': 0}, {'kind': 'app_update_candidate', 'revision': candidate.revision}]
            row = create(db, 'app_update', target, metadata, actor.identity, 'published')
            change(db, candidate, candidate.revision, candidate.data(), 'published')
            self.audit(db, actor, op, row.identity, request_id, {**body, '_audit_before': before})
            return self.admin_result(db, row, request_id)
        reads = {'listAdminGames': 'game', 'listAdminReleases': 'release', 'listFeedbackTickets': 'feedback'}
        singles = {'getAdminGame': ('game', 'game_id'), 'getAdminRelease': ('release', 'release_id'), 'getRightsRecord': ('rights', 'rights_record_id'), 'getBuildRecord': ('build', 'build_id'), 'getAdminOperation': ('operation', 'operation_id')}
        if op in reads:
            require(actor, 'feedback' if op == 'listFeedbackTickets' else 'read')
            return self.page(db, reads[op], query, predicate=lambda row: can_read_record(db, actor, row), actor=actor)
        if op in singles:
            require(actor, 'read')
            kind, key = singles[op]
            row = needed(db, kind, path[key]); require_record_access(db, actor, row)
            return view(row)
        if op == 'readHealthSummary':
            require(actor, 'read')
            while self.catalogue_observations and time.monotonic() - self.catalogue_observations[0][0] > 300:
                self.catalogue_observations.popleft()
            failures = sum(status >= 500 for _, status, _ in self.catalogue_observations)
            rate = failures / len(self.catalogue_observations) if self.catalogue_observations else 0.0
            durations = sorted(item[2] for item in self.catalogue_observations)
            jobs = dict(db.execute(select(Record.state, func.count()).where(Record.kind == 'operation').group_by(Record.state)).all())
            return {'observed_at': utc(), 'window_seconds': 300, 'catalogue_error_rate': rate, 'failed_jobs': jobs.get('failed', 0),
                    'worker_ready': bool(db.scalar(select(Record.identity).where(((Record.kind == 'worker_heartbeat') | ((Record.kind == 'operation') & (Record.state == 'running'))), Record.expires_at > time.time()).limit(1))),
                    'queued_jobs': jobs.get('pending', 0) + jobs.get('queued', 0), 'retention': retention_summary(db),
                    'catalogue_samples': len(durations), 'catalogue_server_p95_ms': durations[max(0, math.ceil(len(durations) * .95) - 1)] if durations else 0,
                    'signer_available': self.signer.available(), 'object_store_available': self.objects.available(),
                    'sample_coverage': {'configured_window_seconds': 300, 'actual_coverage_seconds': max(0, min(300, time.monotonic() - self.observation_started,
                        time.monotonic() - self.catalogue_observations[0][0] if self.catalogue_observations else 0)),
                        'truncated': time.monotonic() < self.observation_truncated_until, 'scope': 'this-process', 'instance_id': self.instance_id},
                    'delivery_metrics': metrics_summary(db, actor),
                    'delivery_probe': db.get(Record, ('delivery_probe', 'latest')).data() if db.get(Record, ('delivery_probe', 'latest')) else {'state': 'unconfigured'},
                    'alerts': [view(row) for row in db.scalars(select(Record).where(Record.kind == 'operational_alert', Record.state == 'open').limit(100))]}
        if op == 'listAuditLog':
            require(actor, 'read')
            limit = min(int(query.get('limit', 24)), 50)
            offset = int(unseal(self.settings.secret, query['cursor'])['offset']) if query.get('cursor') else 0
            entries = list(db.scalars(select(Audit).order_by(Audit.occurred.desc(), Audit.identity).offset(offset).limit(limit + 1)))
            return {'items': [{**json.loads(r.payload), 'audit_id': r.identity, 'actor_id': r.actor, 'action': r.action, 'target_id': r.target, 'request_id': r.request_id,
                               'created_at': utc(r.occurred), 'occurred_at': utc(r.occurred), 'reason': json.loads(r.payload).get('reason') or r.action}
                              for r in entries[:limit] if can_read_audit(db, actor, r)],
                    'next_cursor': seal(self.settings.secret, {'offset': offset + limit, 'exp': int(time.time()) + 900}) if len(entries) > limit else None}
        if op == 'getArtifactAccess':
            require(actor, 'read')
            row = needed(db, 'artifact', path['object_id'])
            if row.state != 'verified': raise Conflict('Artifact is not verified')
            require_artifact_read(db, actor, row)
            return {**artifact(row), 'download_url': self.signed_url(row.identity, actor.identity), 'expires_at': utc(time.time() + 900)}
        creates = {'createGame': ('game', 'game_id', 'game'), 'createRightsRecord': ('rights', 'rights_record_id', 'rights'),
                   'registerBuild': ('build', 'build_id', 'build'), 'createRelease': ('release', 'release_id', 'release'),
                   'createCompatibilityEvidence': ('evidence', 'evidence_id', 'evidence')}
        if op in creates:
            kind, key, permission = creates[op]
            require(actor, permission)
            require_reference_access(db, actor, body)
            if kind == 'game': self.admit_game_images(db, actor, body)
            if kind == 'rights' and any(not REGION_CODE.fullmatch(region) for region in body.get('regions', [])):
                raise ValueError('Rights regions must be uppercase two-letter region codes')
            if kind in ('rights', 'release'): require_record_access(db, actor, needed(db, 'game', body['game_id']))
            if kind == 'build':
                for obj in body['artifact_ids']:
                    if needed(db, 'artifact', obj).state != 'verified': raise Conflict('Build references an unverified artifact')
            if kind == 'release':
                rights, build = needed(db, 'rights', body['rights_record_id']), needed(db, 'build', body['build_id'])
                require_record_access(db, actor, rights); require_record_access(db, actor, build)
                # Validate before adding a release association. Otherwise that
                # association itself can turn a foreign build into "my game".
                require_reference_access(db, actor, build.data())
                if rights.data()['game_id'] != body['game_id']: raise ValueError('Rights belong to another game')
                if rights.data()['kind'] == 'internal_test' and body['channel'] != 'internal': raise PermissionError('Internal rights cannot publish to the official channel')
                body = {**body, 'evidence_ids': []}
            if kind == 'evidence':
                release = needed(db, 'release', body['release_id'])
                require_record_access(db, actor, release)
                tested = body.get('input_modes_tested', [])
                declared = needed(db, 'game', release.data()['game_id']).data().get('input_modes', [])
                if set(tested) - set(declared) or tested and body.get('input_passed') is not True:
                    raise ValueError('Tested input modes require passing input evidence and declared modes')
                for obj in body['evidence_object_ids']:
                    if needed(db, 'artifact', obj).state != 'verified': raise Conflict('Evidence artifact is not verified')
                if body['result'] == 'verified':
                    validate_verified_identity(body, self.manifest(db, release))
                    threshold = (27, 50, 20) if body['target_fps'] == 30 else (54, 25, 40)
                    if body['average_fps'] < threshold[0] or body['frame_p95_ms'] > threshold[1] or body['low1_fps'] < threshold[2] or not .95 <= body['game_speed_ratio'] <= 1.05:
                        raise ValueError('Verified evidence does not meet the performance gate')
                if db.get(Record, ('manifest', release.identity)) is not None:
                    body = {**body, 'runtime_fingerprint': runtime_fingerprint(self.manifest(db, release))}
                body = {**body, 'recorded_release_revision': release.revision + 1}
                change(db, release, release.revision, {**release.data(), 'evidence_ids': [*release.data().get('evidence_ids', []), body[key]]})
            row = create(db, kind, body[key], body, actor.identity, 'recorded' if kind in ('evidence', 'build') else 'draft')
        elif op == 'updateGame':
            require(actor, 'game')
            require_reference_access(db, actor, body['changes'])
            row = needed(db, 'game', path['game_id'])
            require_record_access(db, actor, row)
            self.admit_game_images(db, actor, body['changes'])
            row = change(db, row, body['expected_revision'], {**row.data(), **body['changes']})
        elif op == 'triageFeedbackTicket':
            require(actor, 'feedback')
            row = needed(db, 'feedback', path['ticket_id'])
            require_record_access(db, actor, row)
            row = change(db, row, body['expected_revision'], {**row.data(), 'status': body['status']}, body['status'])
        elif op == 'createArtifactUpload':
            require(actor, 'upload')
            from .media import KINDS, MAX_BYTES
            if body.get('kind') in KINDS and int(body['bytes']) > MAX_BYTES: raise ValueError('Image exceeds the 8 MiB budget')
            key = identity('object-')
            mode = 'multipart' if int(body['bytes']) >= 64 * 1024 * 1024 else 'single'
            data = {**body, 'object_id': key, 'mode': mode, 'expires': int(time.time()) + 86400}
            if self.objects.s3: data['upload_storage_key'] = self.objects.upload_key(key)
            if mode == 'multipart':
                data.update(part_bytes=64 * 1024 * 1024, part_count=math.ceil(int(body['bytes']) / (64 * 1024 * 1024)))
                if data['part_count'] > 10000: raise ValueError('Multipart upload exceeds 10000 parts')
                if self.objects.s3: data['upload_id'] = self.objects.s3.create_multipart_upload(Bucket=self.settings.s3_bucket, Key=self.objects.upload_key(key))['UploadId']
            row = create(db, 'artifact', key, data, actor.identity, 'uploading')
            self.audit(db, actor, op, key, request_id, body)
            grant = {'object_id': key, 'revision': 1, 'mode': mode, 'upload_session_expires_at': utc(data['expires'])}
            return {**grant, **({'part_bytes': str(data['part_bytes']), 'part_count': data['part_count']} if mode == 'multipart' else {'upload_url': self.signed_url(key, actor.identity, 'PUT'), 'expires_at': utc(time.time() + 900)})}
        elif op == 'authorizeUploadParts':
            require(actor, 'upload')
            row = needed(db, 'artifact', path['object_id']); data = row.data()
            if row.owner != actor.identity or row.state != 'uploading' or row.revision != body['expected_revision'] or data['expires'] < time.time(): raise Conflict('Upload is not active at the expected revision')
            if self.objects.s3 and data.get('upload_storage_key') != self.objects.upload_key(row.identity): raise Conflict('Legacy upload must be aborted and uploaded again')
            if data['mode'] != 'multipart' or len(set(body['part_numbers'])) != len(body['part_numbers']) or any(n < 1 or n > data['part_count'] for n in body['part_numbers']): raise ValueError('Invalid part numbers')
            return {'object_id': row.identity, 'parts': [{'part_number': n, 'upload_url': self.signed_url(row.identity, actor.identity, 'PUT', part={'number': n, 'upload_id': data.get('upload_id')}), 'expires_at': utc(time.time() + 900)} for n in body['part_numbers']]}
        elif op in ('completeArtifactUpload', 'abortArtifactUpload'):
            require(actor, 'upload')
            row = needed(db, 'artifact', path['object_id']); data = row.data()
            if row.owner != actor.identity or row.state != 'uploading' or data['expires'] < time.time(): raise Conflict('Upload is not active')
            if row.revision != body['expected_revision']: raise Conflict('Upload revision differs')
            if op == 'abortArtifactUpload':
                if self.objects.s3 and data.get('upload_id'): self.objects.s3.abort_multipart_upload(Bucket=self.settings.s3_bucket, Key=data.get('upload_storage_key', row.identity), UploadId=data['upload_id'])
                for part in self.objects.root.glob(row.identity + '.part-*'): part.unlink(missing_ok=True)
                self.objects.temporary(row.identity).unlink(missing_ok=True)
                row = change(db, row, row.revision, data, 'aborted')
            else:
                if self.objects.s3:
                    if data.get('upload_storage_key') != self.objects.upload_key(row.identity): raise Conflict('Legacy upload must be aborted and uploaded again')
                    # CAS before any final-key write. A concurrent completer
                    # cannot overwrite an already verified object after waiting.
                    row = change(db, row, body['expected_revision'], data)
                if data['mode'] == 'multipart':
                    parts = body.get('parts', [])
                    if [p['part_number'] for p in parts] != list(range(1, data['part_count'] + 1)): raise ValueError('Completion must contain every part in order')
                    if self.objects.s3:
                        self.objects.complete_staged_multipart(row.identity, data['upload_id'], [{'PartNumber': p['part_number'], 'ETag': p['etag']} for p in parts])
                    else:
                        with self.objects.temporary(row.identity).open('wb') as out:
                            for part in parts:
                                source = self.objects.path(row.identity + '.part-' + str(part['part_number']))
                                with source.open('rb') as incoming:
                                    part_sha = hashlib.sha256()
                                    while chunk := incoming.read(1024 * 1024):
                                        part_sha.update(chunk); out.write(chunk)
                                    if part['etag'].strip('"') != part_sha.hexdigest(): raise ValueError('Part ETag differs')
                            out.flush(); os.fsync(out.fileno())
                        self.objects.temporary(row.identity).replace(self.objects.path(row.identity))
                if self.objects.s3: self.objects.seal_upload(row.identity)
                size, sha = self.objects.size_hash(row.identity)
                if size != int(data['bytes']) or sha != data['sha256']: raise ValueError('Object read-back hash or size differs')
                from .media import KINDS, MAX_BYTES, inspect_image
                if data.get('kind') in KINDS: data['image_admission'] = inspect_image(self.objects.read(row.identity, MAX_BYTES))
                data['etag'] = self.objects.s3.head_object(Bucket=self.settings.s3_bucket, Key=row.identity)['ETag'] if self.objects.s3 else '"' + sha + '"'
                if self.objects.s3: data['storage_seal'] = 1
                row = change(db, row, row.revision, data, 'verified')
                for part in self.objects.root.glob(row.identity + '.part-*'): part.unlink(missing_ok=True)
        elif op in ('reviewRightsRecord', 'reviewRelease'):
            write_fence(db)
            kind, key = ('rights', 'rights_record_id') if op == 'reviewRightsRecord' else ('release', 'release_id')
            require(actor, 'rights_review' if kind == 'rights' else 'review')
            row = needed(db, kind, path[key])
            require_record_access(db, actor, row)
            if row.owner == actor.identity: raise PermissionError('A different reviewer must approve this record')
            if kind == 'release' and row.state not in ('verified', 'rejected', 'blocked', 'published', 'unlisted'):
                raise Conflict('Release must pass artifact verification before review')
            if kind == 'rights':
                for obj in row.data()['material_object_ids']:
                    if needed(db, 'artifact', obj).state != 'verified': raise Conflict('Rights document is not verified')
            data = {**row.data(), 'reviewer_id': actor.identity, 'review_reason': body['reason']}
            if kind == 'release':
                if body.get('evidence_ids'): data['evidence_ids'] = body['evidence_ids']
                data['approval'] = approval_record(db, row, actor.identity, body['verdict'], data, restoration=row.state == 'blocked')
            state = row.state if kind == 'release' and row.state == 'blocked' else 'approved' if body['verdict'] == 'approve' else 'rejected'
            row = change(db, row, body['expected_revision'], data, state)
        elif op == 'verifyReleaseArtifacts':
            require(actor, 'verify')
            row = needed(db, 'release', path['release_id'])
            require_record_access(db, actor, row)
            if row.state not in ('draft', 'verification_failed', 'verified', 'rejected'): raise Conflict('Release cannot enter verification from this state')
            operation = identity('op-')
            row = change(db, row, body['expected_revision'], {**row.data(), 'verification_operation_id': operation}, 'verifying')
            create(db, 'operation', operation, {'target_id': row.identity, 'state': 'pending', 'lease_until': 0, 'attempts': 0}, actor.identity, 'pending')
            self.audit(db, actor, op, row.identity, request_id, body)
            return self.admin_result(db, row, request_id, operation)
        elif op in ('publishRelease', 'unlistRelease', 'blockRelease', 'unblockRelease'):
            write_fence(db)
            action = {'publishRelease': 'publish', 'unlistRelease': 'unlist', 'blockRelease': 'block', 'unblockRelease': 'unblock'}[op]
            require(actor, action)
            row = needed(db, 'release', path['release_id']); require_record_access(db, actor, row); data = row.data()
            rights = needed(db, 'rights', data['rights_record_id'])
            state = {'publish': 'published', 'unlist': 'unlisted', 'block': 'blocked', 'unblock': 'published'}[action]
            if action == 'publish' and row.state != 'approved': raise Conflict('Release needs independent approval before publication')
            if action == 'unblock' and row.state != 'blocked': raise Conflict('Release is not blocked')
            if action == 'unlist' and row.state == 'blocked': raise Conflict('Restore the serious block through independent review before unlisting')
            if action in ('publish', 'unblock'):
                require_release_approval(db, row, restoration=action == 'unblock')
                if rights.state != 'approved' or rights.data().get('valid_until', '9999') < utc() or rights.data()['valid_from'] > utc(): raise Conflict('Rights are not valid')
                if not self.manifest(db, row): raise Conflict('Verified manifest is missing')
                evidence = [needed(db, 'evidence', e).data() for e in data.get('evidence_ids', [])]
                if data['channel'] == 'official' and not any(e['result'] == 'verified' for e in evidence): raise Conflict('Official publication requires verified device evidence')
            if action == 'block':
                data = {**data, 'approval': None, 'blocked_revision': row.revision + 1,
                        'blocked_by': actor.identity, 'blocked_at': utc(), 'blocked_evidence_ids': data.get('evidence_ids', [])}
            if action == 'unblock': data = {**data, 'restored_block_revision': data['blocked_revision']}
            row = change(db, row, body['expected_revision'], {**data, 'published_at': data.get('published_at', utc()), 'policy_reason': body['reason']}, state)
        else:
            raise ApiError('NOT_FOUND', 'Unknown operation', 404)
        self.audit(db, actor, op, row.identity, request_id, body)
        return self.admin_result(db, row, request_id)

def create_app(settings=None):
    platform = Platform(settings or Settings.load())
    app = FastAPI(title='NsA catalogue', docs_url=None, redoc_url=None, openapi_url=None)
    app.state.platform = platform

    @app.middleware('http')
    async def boundary(request, call_next):
        request.state.request_id = identity('request-')
        began = time.monotonic()
        try:
            response = await call_next(request)
        except Exception:
            # Exception details can contain storage paths or credentials; do not return them.
            response = JSONResponse({'request_id': request.state.request_id, 'code': 'INTERNAL_ERROR', 'message': 'The operation failed. Retry using the request ID.'}, status_code=500)
        response.headers.update({'X-Request-ID': request.state.request_id, 'X-Content-Type-Options': 'nosniff',
                                 'Cache-Control': 'no-store', 'Referrer-Policy': 'no-referrer', 'X-Frame-Options': 'DENY'})
        if request.url.path == '/v1/catalogue':
            observed = time.monotonic()
            while platform.catalogue_observations and observed - platform.catalogue_observations[0][0] > 300:
                platform.catalogue_observations.popleft()
            elapsed = (observed - began) * 1000
            if len(platform.catalogue_observations) == platform.catalogue_observations.maxlen:
                platform.observation_truncated_until = observed + 300
            platform.catalogue_observations.append((observed, response.status_code, elapsed))
            response.headers['Server-Timing'] = 'app;dur=' + format(elapsed, '.3f')
        category = {'createDownloadSession': 'download_authorization', 'renewDownloadSession': 'url_renewal'}.get(getattr(request.state, 'operation', ''))
        if category:
            def observe_request():
                try:
                    with platform.sessions.begin() as metrics_db:
                        metric_counter(metrics_db, category, 'succeeded' if response.status_code < 400 else 'failed',
                                       release=getattr(request.state, 'metric_release', ''))
                except Exception:
                    logger.warning('Server delivery counter unavailable; request outcome preserved')
            await run_in_threadpool(observe_request)
        return response

    def endpoint(operation, path):
        async def handle(request: Request):
            request.state.operation = operation['operationId']
            request_id = request.state.request_id
            try:
                maximum = 4 * 1024 * 1024 if operation['operationId'] == 'completeArtifactUpload' else 256 * 1024
                raw = bytearray()
                async for part in request.stream():
                    raw.extend(part)
                    if len(raw) > maximum: raise ApiError('REQUEST_INVALID', 'Request body exceeds its limit', 422)
                body = strict_json(bytes(raw), maximum) if raw else {}
                reference = operation.get('requestBody', {}).get('content', {}).get('application/json', {}).get('schema', {}).get('$ref')
                if reference: validate(body, reference)
                admin = path.startswith('/admin/')
                public = operation.get('security') == []
                def execute():
                    # Object read-back, OIDC and database work must not block the ASGI loop.
                    with platform.sessions() as db:
                        actor = Actor('bootstrap', set(), set(), True) if public else platform.auth.actor(db, request.headers.get('Authorization', ''), admin)
                        if not public and not admin:
                            actor.region = request_region(platform.settings.region_assertion_secret, request.headers.get('Authorization', ''),
                                                          request.headers.get('X-NSA-Region-Assertion', ''))
                        if admin: require_contract_roles(actor, operation)
                        # Assign only server-resolved, attributable identities,
                        # before dispatch can reject an owned renewal on policy.
                        if operation['operationId'] == 'renewDownloadSession':
                            held = db.get(Record, ('download', request.path_params['download_session_id']))
                            if held is not None and held.owner == actor.identity:
                                release = db.get(Record, ('release', held.data()['release_id']))
                                if release is not None: request.state.metric_release = release.identity
                        elif operation['operationId'] == 'createDownloadSession':
                            release = db.get(Record, ('release', body['release_id']))
                            if release is not None and platform.visible(db, release, actor): request.state.metric_release = release.identity
                        now = time.monotonic()
                        rate_key = (actor.identity if not public else (request.client.host if request.client else 'local'), operation['operationId'])
                        with platform.rate_lock:
                            if rate_key not in platform.limits and len(platform.limits) >= 10000:
                                expired = [key for key, values in platform.limits.items() if not values or now - values[-1] > 60]
                                for key in expired: del platform.limits[key]
                                if len(platform.limits) >= 10000: raise ApiError('RATE_LIMITED', 'Request capacity reached', 429)
                            window = platform.limits[rate_key]
                            while window and now - window[0] > 60: window.popleft()
                            if len(window) >= (6 if operation['operationId'] == 'submitUsageObservations' else 20 if public else 120): raise ApiError('RATE_LIMITED', 'Too many requests', 429)
                            window.append(now)
                        mutation = request.method not in ('GET', 'HEAD')
                        idempotency = request.headers.get('Idempotency-Key', '')
                        key = digest(canonical([actor.identity, request.url.path, idempotency]))
                        request_digest = digest(bytes(raw))
                        if mutation:
                            if not re.fullmatch(r'[A-Za-z0-9._-]{8,128}', idempotency): raise ValueError('A valid Idempotency-Key is required')
                            previous = db.get(Record, ('idempotency', key))
                            if previous and previous.data()['expires'] >= time.time():
                                saved = previous.data()
                                if saved['digest'] != request_digest: raise Conflict('Idempotency key was reused for different input')
                                replay = platform.receipts.replay(db, previous)
                                if operation['operationId'] in ('createDownloadSession', 'renewDownloadSession'):
                                    held = needed(db, 'download', replay['download_session_id'])
                                    release = needed(db, 'release', held.data()['release_id'])
                                    if held.owner != actor.identity or held.state != 'active' or held.expires_at <= time.time() or not platform.held_grant(db, release, actor):
                                        raise PermissionError('The replayed download grant is no longer permitted')
                                    replay = platform.download_grant(held.identity, held.data(), actor.identity, actor.region)
                                db.commit()
                                return Response(status_code=204) if saved['status'] == 204 else JSONResponse(replay, status_code=saved['status'])
                        result = platform.dispatch(db, operation['operationId'], body, request.path_params, dict(request.query_params), actor, request_id)
                        if operation['operationId'] in ('createDownloadSession', 'renewDownloadSession') and isinstance(result, dict):
                            request.state.metric_release = result.get('release_id', '')
                        statuses = [int(code) for code in operation['responses'] if code.isdigit() and int(code) < 300]
                        status = min(statuses or [200])
                        if result is None: status = 204
                        receipt_seconds = 86400 if not public or operation['operationId'] in ('refreshInstallationCredential', 'createFeedback') else 600
                        if mutation:
                            if previous:
                                change(db, previous, previous.revision, {'digest': request_digest, 'response': platform.receipts.seal(key, result), 'status': status, 'expires': int(time.time()) + receipt_seconds})
                            else:
                                create(db, 'idempotency', key, {'digest': request_digest, 'response': platform.receipts.seal(key, result), 'status': status, 'expires': int(time.time()) + receipt_seconds})
                        db.commit()
                        return Response(status_code=204) if status == 204 else JSONResponse(result, status_code=status)
                return await run_in_threadpool(execute)
            except CredentialExpired:
                return JSONResponse({'request_id': request_id, 'code': 'AUTH_EXPIRED', 'message': 'Installation credential expired'}, status_code=401)
            except (PermissionError, jwt_error_types()) as error:
                return JSONResponse({'request_id': request_id, 'code': 'PERMISSION_DENIED', 'message': str(error) if isinstance(error, PermissionError) else 'Invalid identity credential'}, status_code=403)
            except (Conflict, IntegrityError) as error:
                return JSONResponse({'request_id': request_id, 'code': 'REVISION_CONFLICT', 'message': str(error) if isinstance(error, Conflict) else 'Concurrent request conflict'}, status_code=409)
            except ValidationError as error:
                # Only contract locations are logged, never request values or credentials.
                logger.warning('Contract rejected request=%s route=%s validator=%s received_type=%s path=%s schema=%s', request_id, path,
                               error.validator, type(error.instance).__name__, json.dumps(list(error.absolute_path)), json.dumps(list(error.absolute_schema_path)))
                return JSONResponse({'request_id': request_id, 'code': 'REQUEST_INVALID', 'message': 'Request validation failed'}, status_code=422)
            except (ValueError, KeyError) as error:
                return JSONResponse({'request_id': request_id, 'code': 'REQUEST_INVALID', 'message': 'Request validation failed'}, status_code=422)
            except ApiError as error:
                return JSONResponse({'request_id': request_id, 'code': error.code, 'message': error.message}, status_code=error.status)
        return handle

    for path, methods in OPENAPI['paths'].items():
        for method, operation in methods.items():
            if method.lower() in ('get', 'post', 'patch', 'delete', 'put'):
                app.add_api_route(path, endpoint(operation, path), methods=[method.upper()], name=operation['operationId'])

    @app.api_route('/objects/{object_id}', methods=['GET', 'PUT'])
    async def local_object(object_id: str, request: Request):
        if platform.settings.mode == 'production': return Response(status_code=404)
        try:
            grant = unseal(platform.settings.secret, request.query_params.get('grant', ''))
            if grant['object'] != object_id or grant['method'] != request.method: raise ValueError('Grant identity differs')
            with platform.sessions() as db:
                row = db.get(Record, ('artifact', object_id)) or db.get(Record, ('diagnostic', object_id))
                if not row: raise ValueError('Unknown object')
                data = row.data()
                part_number = grant.get('part')
                if request.method == 'PUT':
                    if row.owner != grant['owner'] or row.state not in ('uploading', 'pending') or data['expires'] < time.time(): raise PermissionError('Upload expired')
                    maximum = int(data['bytes'])
                    if part_number:
                        if data.get('mode') != 'multipart' or not 1 <= part_number <= data['part_count']: raise ValueError('Invalid upload part')
                        maximum = min(data['part_bytes'], maximum - (part_number - 1) * data['part_bytes'])
                    target = platform.objects.path(object_id + ('.part-' + str(part_number) if part_number else ''))
                    temporary = platform.objects.path(identity('incoming-'))
                    count, sha = 0, hashlib.sha256()
                    upload_kind, upload_revision, upload_state = row.kind, row.revision, row.state
                    try:
                        with temporary.open('xb') as stream:
                            async for chunk in request.stream():
                                count += len(chunk)
                                if count > maximum: raise ValueError('Upload exceeds declared size')
                                sha.update(chunk)
                                await run_in_threadpool(stream.write, chunk)
                            await run_in_threadpool(stream.flush)
                            await run_in_threadpool(os.fsync, stream.fileno())
                        if count != maximum: raise ValueError('Upload is incomplete')
                        # Refresh after streaming, then serialize publication with
                        # retention's row lock. An expired upload cannot recreate bytes.
                        db.rollback()
                        def publish_upload():
                            with platform.sessions.begin() as commit_db:
                                locked = commit_db.execute(update(Record).where(Record.kind == upload_kind, Record.identity == object_id,
                                    Record.revision == upload_revision, Record.state == upload_state, Record.expires_at > time.time()).values(updated=Record.updated),
                                    execution_options={'synchronize_session': False})
                                if locked.rowcount != 1: raise PermissionError('Upload expired or changed before publication')
                                temporary.replace(target)
                        await run_in_threadpool(publish_upload)
                    finally: temporary.unlink(missing_ok=True)
                    return Response(status_code=200, headers={'ETag': '"' + sha.hexdigest() + '"'})
                if row.state != 'verified': raise PermissionError('Object has not passed verification')
                if grant['owner'].startswith('image:'):
                    release = needed(db, 'release', grant['owner'][6:])
                    image_actor = Actor('image-viewer', set(), {'internal_content'} if grant.get('internal') else set(), True, region=grant.get('region'))
                    game = needed(db, 'game', release.data()['game_id']).data()
                    if (not data.get('image_admission') or object_id not in [game.get('cover_object_id'), *game.get('screenshot_object_ids', [])]
                            or not platform.visible(db, release, image_actor)): raise PermissionError('Image access has expired')
                if row.kind == 'artifact' and grant['owner'].startswith('installation-'):
                    # Re-check active publication to revoke local signed URLs immediately.
                    references = list(db.scalars(select(Record).where(Record.kind == 'download', Record.owner == grant['owner'], Record.state == 'active', Record.expires_at > time.time())))
                    if not any(r.data()['object_id'] == object_id and
                               platform.held_grant(db, needed(db, 'release', r.data()['release_id']),
                                   Actor(grant['owner'], set(), set(r.data().get('scopes', [])), True, region=grant.get('region'))) for r in references):
                        raise PermissionError('Download authorization was revoked')
                path = platform.objects.path(object_id); size = path.stat().st_size
                start, end, status = 0, size - 1, 200
                etag = '"' + data['sha256'] + '"'
                if request.headers.get('range'):
                    match = re.fullmatch(r'bytes=(\d+)-(\d*)', request.headers['range'])
                    if not match or request.headers.get('if-range', etag) != etag: return Response(status_code=412)
                    start, end = int(match[1]), min(int(match[2]) if match[2] else end, end)
                    if start > end or start >= size: return Response(status_code=416, headers={'Content-Range': f'bytes */{size}'})
                    status = 206
                def stream_file():
                    with path.open('rb') as source:
                        source.seek(start); remaining = end - start + 1
                        while remaining:
                            chunk = source.read(min(1024 * 1024, remaining))
                            if not chunk: break
                            remaining -= len(chunk); yield chunk
                headers = {'ETag': etag, 'Accept-Ranges': 'bytes', 'Content-Length': str(end - start + 1)}
                if status == 206: headers['Content-Range'] = f'bytes {start}-{end}/{size}'
                from .media import mime
                return StreamingResponse(stream_file(), status_code=status, media_type=mime(data), headers=headers)
        except (ValueError, PermissionError, KeyError): return Response(status_code=403)

    @app.get('/healthz')
    def health():
        with platform.engine.connect() as connection:
            from sqlalchemy import text
            connection.execute(text('SELECT 1'))
        return {'status': 'ok', 'mode': platform.settings.mode}

    @app.get('/operations-config')
    def operations_config():
        # Public OIDC client metadata only. No service credentials are sent to the browser.
        return {'client_id': os.environ.get('NSA_OIDC_CLIENT_ID', ''),
                'authorization_endpoint': os.environ.get('NSA_OIDC_AUTHORIZATION_ENDPOINT', ''),
                'token_endpoint': os.environ.get('NSA_OIDC_TOKEN_ENDPOINT', '')}

    @app.options('/objects/{object_id}')
    def object_options(object_id: str):
        return Response(headers={'Access-Control-Allow-Origin': platform.settings.public_url, 'Access-Control-Allow-Methods': 'PUT,GET', 'Access-Control-Allow-Headers': 'Content-Type', 'Access-Control-Max-Age': '600'})

    admin_assets = Path(__file__).resolve().parents[1] / 'admin'
    app.mount('/operations', StaticFiles(directory=admin_assets, html=True), name='operations')
    return app

def jwt_error_types():
    import jwt
    return jwt.PyJWTError
