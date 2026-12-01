from __future__ import annotations
from dataclasses import dataclass
import os
from pathlib import Path
from urllib.parse import urlsplit
import ipaddress
import re

ROOT = Path(__file__).resolve().parents[1]


def https_endpoint(value: str, setting: str, *, production=False):
    """Validate without echoing a possibly credential-bearing configured value."""
    try:
        parsed = urlsplit(value)
        valid = (parsed.scheme == 'https' and parsed.hostname and not parsed.username and not parsed.password
                 and not parsed.query and not parsed.fragment and '\\' not in value and not any(c.isspace() or ord(c) < 32 for c in value)
                 and (parsed.port is None or 1 <= parsed.port <= 65535))
        if production and valid:
            host = parsed.hostname.rstrip('.').lower()
            valid = host != 'localhost' and not host.endswith(('.localhost', '.invalid', '.example'))
            try:
                address = ipaddress.ip_address(host)
                valid = valid and not (address.is_loopback or address.is_unspecified or address.is_link_local)
            except ValueError:
                pass
        if not valid:
            raise ValueError()
    except (ValueError, TypeError) as error:
        raise RuntimeError(setting + ' must be an explicit HTTPS endpoint without credentials, query or fragment') from error
    return value.rstrip('/')

@dataclass(frozen=True)
class Settings:
    mode: str
    database_url: str
    local_root: Path
    public_url: str
    signing_key: Path
    key_id: str
    oidc_issuer: str
    oidc_audience: str
    oidc_jwks_url: str
    s3_bucket: str
    s3_endpoint: str | None
    secret: bytes
    diagnostic_retention_days: int = 30
    maintenance_history_days: int = 30
    signer_endpoint: str = ''
    signer_token: str = ''
    signer_public_key_sha256: str = ''
    region_assertion_secret: bytes = b''
    snapshot_entry_limit: int = 10000
    snapshot_total_entries: int = 200000
    snapshot_payload_bytes: int = 16 * 1024 * 1024
    snapshot_total_payload_bytes: int = 128 * 1024 * 1024
    delivery_probe_object_id: str = ''

    @classmethod
    def load(cls) -> 'Settings':
        mode = os.environ.get('NSA_MODE', 'production')
        if mode not in ('production', 'development', 'test'):
            raise RuntimeError('Invalid NSA_MODE')
        local = Path(os.environ.get('NSA_LOCAL_ROOT', str(ROOT / 'local'))).resolve()
        if mode != 'production':
            local.mkdir(parents=True, exist_ok=True)
        secret_path = local / 'service-secret.bin'
        if mode != 'production' and not secret_path.exists():
            secret_path.write_bytes(os.urandom(64))
        secret = os.environ.get('NSA_SERVICE_SECRET', '').encode() or (secret_path.read_bytes() if secret_path.exists() else b'')
        if len(secret) < 32:
            raise RuntimeError('Configure NSA_SERVICE_SECRET (at least 32 random bytes)')
        database = os.environ.get('NSA_DATABASE_URL', '' if mode == 'production' else 'sqlite:///' + (local / 'catalogue.db').as_posix())
        public_url = https_endpoint(os.environ.get('NSA_PUBLIC_URL', 'https://localhost:8443'), 'NSA_PUBLIC_URL', production=mode == 'production')
        issuer = os.environ.get('NSA_OIDC_ISSUER', '')
        audience = os.environ.get('NSA_OIDC_AUDIENCE', '')
        jwks = os.environ.get('NSA_OIDC_JWKS_URL', '')
        bucket = os.environ.get('NSA_S3_BUCKET', '')
        if mode == 'production':
            if not os.environ.get('NSA_LOCAL_ROOT') or not Path(os.environ['NSA_LOCAL_ROOT']).is_absolute() or not os.environ.get('NSA_KEY_ID'):
                raise RuntimeError('Production requires an absolute local root and an explicit signing key ID')
            if (not os.environ.get('NSA_SIGNER_ENDPOINT') or len(os.environ.get('NSA_SIGNER_TOKEN', '')) < 32
                    or not re.fullmatch(r'[0-9a-f]{64}', os.environ.get('NSA_SIGNER_PUBLIC_KEY_SHA256', ''))):
                raise RuntimeError('Production requires an independent signer endpoint, service credential and pinned public key digest')
            https_endpoint(os.environ['NSA_SIGNER_ENDPOINT'], 'NSA_SIGNER_ENDPOINT', production=True)
            if os.environ.get('NSA_SIGNING_KEY'):
                raise RuntimeError('The production API/worker must not receive NSA_SIGNING_KEY; configure it only in the isolated signer')
            if not database.startswith('postgresql') or not all((issuer, audience, jwks, bucket)):
                raise RuntimeError('Production requires PostgreSQL, OIDC issuer/audience/JWKS and S3 bucket')
            for name, value in [('NSA_OIDC_ISSUER', issuer), ('NSA_OIDC_JWKS_URL', jwks),
                                ('NSA_S3_ENDPOINT', os.environ.get('NSA_S3_ENDPOINT', '')),
                                ('NSA_OIDC_AUTHORIZATION_ENDPOINT', os.environ.get('NSA_OIDC_AUTHORIZATION_ENDPOINT', '')),
                                ('NSA_OIDC_TOKEN_ENDPOINT', os.environ.get('NSA_OIDC_TOKEN_ENDPOINT', ''))]:
                if value:
                    https_endpoint(value, name, production=True)
            web_login = [os.environ.get(name, '') for name in ('NSA_OIDC_CLIENT_ID', 'NSA_OIDC_AUTHORIZATION_ENDPOINT', 'NSA_OIDC_TOKEN_ENDPOINT')]
            if any(web_login) and not all(web_login):
                raise RuntimeError('Configure all three OIDC browser login settings together')
        retention = int(os.environ.get('NSA_DIAGNOSTIC_RETENTION_DAYS', '30'))
        history = int(os.environ.get('NSA_MAINTENANCE_HISTORY_DAYS', '30'))
        if not 1 <= retention <= 365 or not 1 <= history <= 90: raise RuntimeError('Retention days are outside the documented bounds')
        region_secret = os.environ.get('NSA_REGION_ASSERTION_SECRET', '').encode()
        if region_secret and len(region_secret) < 32: raise RuntimeError('Region assertion secret must contain at least 32 bytes')
        entry_limit = int(os.environ.get('NSA_SNAPSHOT_ENTRY_LIMIT', '10000'))
        total_entries = int(os.environ.get('NSA_SNAPSHOT_TOTAL_ENTRIES', '200000'))
        if not 50 <= entry_limit <= 100000 or not entry_limit <= total_entries <= 2000000:
            raise RuntimeError('Catalogue snapshot budgets are outside supported bounds')
        page_bytes = int(os.environ.get('NSA_SNAPSHOT_PAYLOAD_BYTES', str(16 * 1024**2)))
        all_bytes = int(os.environ.get('NSA_SNAPSHOT_TOTAL_PAYLOAD_BYTES', str(128 * 1024**2)))
        if not 1024**2 <= page_bytes <= all_bytes <= 2 * 1024**3:
            raise RuntimeError('Catalogue snapshot payload budgets are outside supported bounds')
        probe_id = os.environ.get('NSA_DELIVERY_PROBE_OBJECT_ID', '')
        if probe_id and not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,159}', probe_id):
            raise RuntimeError('Delivery probe requires one exact bounded object ID')
        return cls(mode, database, local, public_url,
                   Path(os.environ.get('NSA_SIGNING_KEY', str(local / 'signing-key.pem'))),
                   os.environ.get('NSA_KEY_ID', 'local-release-v1'), issuer, audience, jwks, bucket,
                   os.environ.get('NSA_S3_ENDPOINT'), secret, retention, history,
                   os.environ.get('NSA_SIGNER_ENDPOINT', ''), os.environ.get('NSA_SIGNER_TOKEN', ''),
                   os.environ.get('NSA_SIGNER_PUBLIC_KEY_SHA256', ''), region_secret, entry_limit, total_entries, page_bytes, all_bytes,
                   probe_id)
