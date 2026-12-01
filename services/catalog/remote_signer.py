"""Production signing client: no private-key path or private-key object."""
from __future__ import annotations
import base64
import hmac
import uuid
from urllib.request import Request, build_opener, HTTPRedirectHandler, HTTPSHandler
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from .crypto import canonical, digest
from .contracts import strict_json, validate


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class RemoteSigner:
    def __init__(self, settings):
        self.endpoint, self.token = settings.signer_endpoint, settings.signer_token
        self.key_id = settings.key_id
        self._opener = build_opener(NoRedirect(), HTTPSHandler())
        document = self._request('/v1/public-key')
        keys = document.get('keys', [])
        if len(keys) != 1 or keys[0].get('key_id') != self.key_id:
            raise RuntimeError('Signer identity does not match the configured key')
        raw = base64.b64decode(keys[0]['public_key_base64'], validate=True)
        if not hmac.compare_digest(digest(raw), settings.signer_public_key_sha256):
            raise RuntimeError('Signer public key does not match the configured pin')
        self.public_key = serialization.load_der_public_key(raw)
        if not isinstance(self.public_key, Ed25519PublicKey):
            raise RuntimeError('Signer public key is not Ed25519')
        self.document = document

    def _request(self, path, body=None):
        request = Request(self.endpoint.rstrip('/') + path, data=canonical(body) if body is not None else None,
                          headers={'Authorization': 'Bearer ' + self.token, 'Content-Type': 'application/json'})
        try:
            with self._opener.open(request, timeout=20) as response:
                raw = response.read(3 * 1024**2 + 1)
                if len(raw) > 3 * 1024**2: raise ValueError()
                return strict_json(raw, 3 * 1024**2)
        except Exception:
            raise RuntimeError('The controlled signing provider is unavailable or rejected the request') from None

    def _checked(self, response, purpose, expected=None):
        validate(response, 'signed-envelope.schema.json')
        raw = base64.b64decode(response['payload_base64'], validate=True)
        if (response['purpose'] != purpose or response['key_id'] != self.key_id or digest(raw) != response['payload_sha256']
                or expected is not None and raw != canonical(expected)):
            raise RuntimeError('Signing provider returned a different identity')
        self.public_key.verify(base64.b64decode(response['signature_base64'], validate=True), b'NSA/' + purpose.encode() + b'/v1\0' + raw)
        return response

    def envelope(self, purpose, payload):
        if purpose not in ('release', 'app_update'):
            raise ValueError('Policy signing uses the independently resolved policy operation')
        validate(payload, ('release-manifest' if purpose == 'release' else 'app-update') + '.schema.json')
        target = payload['release_id'] if purpose == 'release' else payload['application_id'] + '-' + payload.get('channel', 'official') + '-' + str(payload['version_code'])
        return self._checked(self._request('/v1/sign', {'purpose': purpose, 'target_id': target,
            'payload_sha256': digest(canonical(payload)), 'request_id': 'sign-' + uuid.uuid4().hex}), purpose, payload)

    def policy_snapshot(self, internal):
        response = self._checked(self._request('/v1/policy', {'internal': bool(internal), 'request_id': 'policy-' + uuid.uuid4().hex}), 'policy')
        payload = strict_json(base64.b64decode(response['payload_base64'], validate=True))
        validate(payload, 'policy.schema.json')
        if payload.get('visibility_scope') != ('internal' if internal else 'official'):
            raise RuntimeError('Signing provider returned a different policy visibility scope')
        return response

    def public_document(self):
        return self.document

    def available(self):
        try: return self._request('/v1/health').get('status') == 'ready'
        except RuntimeError: return False
