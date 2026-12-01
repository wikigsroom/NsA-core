"""Native host preflight, cooperative API/worker control and read-only monitoring.

No containers, shell evaluation, secret-valued command arguments or cloud writes.
Production start/migration is an explicit operator command, never a preflight side effect.
"""
from __future__ import annotations
import argparse
import asyncio
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'services'))
from catalog.config import Settings


def load_environment(path: Path):
    """Read a private key=value file as data. Never source it in a shell."""
    for raw in path.read_text(encoding='utf-8-sig').splitlines():
        line = raw.strip()
        if not line or line.startswith('#'): continue
        key, separator, value = line.partition('=')
        if not separator or not key.replace('_', '').isalnum() or not key.startswith(('NSA_', 'AWS_', 'PG')):
            raise ValueError('Environment file contains an unsupported setting name')
        if value[:1] in ('"', "'"):
            if value[-1:] != value[:1]: raise ValueError('Unclosed environment value')
            value = value[1:-1]
        if '\x00' in value: raise ValueError('Invalid environment value')
        os.environ[key] = value


def preflight(settings, online=False):
    production = settings.mode == 'production'
    checks = {'configuration': True, 'signing_key': None if production else settings.signing_key.is_file(),
              'independent_signer': None if production else True,
              'production_database': settings.mode != 'production' or settings.database_url.startswith('postgresql'),
              'object_versioning': None, 'database': None, 'oidc': None, 'public_health': None}
    if not production and settings.signing_key.is_file():
        from catalog.crypto import Signer
        Signer(settings)
    if online:
        if production:
            from catalog.remote_signer import RemoteSigner
            provider = RemoteSigner(settings)
            checks['signing_key'] = True  # API has no private key; pin and remote health replace a local key probe.
            checks['independent_signer'] = provider.available()
        from catalog.db import connect
        from sqlalchemy import text
        engine, _ = connect(settings.database_url)
        try:
            with engine.connect() as connection: connection.execute(text('SELECT 1'))
            checks['database'] = True
        finally: engine.dispose()
        if settings.mode == 'production':
            import boto3, httpx
            objects = boto3.client('s3', endpoint_url=settings.s3_endpoint)
            objects.head_bucket(Bucket=settings.s3_bucket)
            checks['object_versioning'] = objects.get_bucket_versioning(Bucket=settings.s3_bucket).get('Status') == 'Enabled'
            with httpx.Client(timeout=20, follow_redirects=False) as client:
                discovery = client.get(settings.oidc_issuer.rstrip('/') + '/.well-known/openid-configuration')
                discovery.raise_for_status()
                info = discovery.json()
                checks['oidc'] = info['issuer'] == settings.oidc_issuer and info['jwks_uri'] == settings.oidc_jwks_url
                response = client.get(settings.public_url + '/healthz')
                checks['public_health'] = response.is_success and response.json().get('status') == 'ok'
    return {'schema': 1, 'mode': settings.mode, 'online': online, 'checks': checks,
            'ready': online and all(v is True for v in checks.values())}


def provision_admin(settings, subject, reason):
    """One-time host operator bootstrap after migration, never a public route.

    OIDC still authenticates the exact issuer/subject; no local login credential
    is created. Subsequent assignments use the audited administrative API.
    """
    if not subject or subject != subject.strip() or len(subject) > 160 or any(ord(c) < 32 for c in subject):
        raise ValueError('Provide one exact bounded OIDC subject')
    if not reason or not 10 <= len(reason.strip()) <= 1000:
        raise ValueError('Provide a bounded bootstrap reason of at least ten characters')
    from catalog.db import Audit, Record, change, connect, create, rows
    from catalog.policy import write_fence
    engine, sessions = connect(settings.database_url)
    try:
        with sessions.begin() as db:
            write_fence(db)  # Missing migration fails; concurrent bootstraps serialize.
            if any(set(row.data().get('roles', [])).intersection({'admin', 'administrator'}) for row in rows(db, 'roles')):
                raise ValueError('An administrator already exists; use the authenticated role API')
            data = {'roles': ['admin'], 'game_ids': [], 'artifact_ids': [], 'all_games': True}
            row = db.get(Record, ('roles', subject))
            if row is None: row = create(db, 'roles', subject, data, state='active')
            else: row = change(db, row, row.revision, data, 'active')
            db.add(Audit(identity=secrets.token_hex(16), actor='host-bootstrap', action='provisionInitialAdmin',
                         target=subject, request_id=secrets.token_hex(16), occurred=int(time.time()),
                         payload=json.dumps({'reason': reason.strip(), 'revision': row.revision})))
        return {'schema': 1, 'subject': subject, 'roles': ['admin'], 'state': 'provisioned', 'local_login_created': False}
    finally:
        engine.dispose()


def paths(settings, kind):
    control = settings.local_root / 'control'; control.mkdir(parents=True, exist_ok=True)
    return control, control / (kind + '.json')


def start(settings, kind, environment: Path):
    control, record = paths(settings, kind)
    if record.exists() and not status(settings, kind).get('stopped', False): raise ValueError('Managed instance already exists; inspect status before starting another')
    instance = secrets.token_hex(16)
    stop = control / (instance + '.stop')
    log = control / (kind + '-' + instance + '.log')
    command = [sys.executable, '-X', 'utf8', str(Path(__file__).resolve()), '--env-file', str(environment.resolve()), '_run', '--kind', kind, '--instance', instance]
    with log.open('xb') as output:
        child = subprocess.Popen(command, cwd=ROOT, env=os.environ.copy(), stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT,
                                 creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
    record.write_text(json.dumps({'instance': instance, 'pid': child.pid, 'kind': kind, 'started_at': int(time.time()), 'stop_file': stop.name}), encoding='utf-8')
    return {'kind': kind, 'pid': child.pid, 'state': 'starting', 'log': str(log)}


def status(settings, kind):
    control, record = paths(settings, kind)
    if not record.exists(): return {'kind': kind, 'state': 'not_started', 'stopped': True}
    data = json.loads(record.read_text(encoding='utf-8'))
    heartbeat = control / (data['instance'] + '.heartbeat')
    ended = control / (data['instance'] + '.ended')
    return {'kind': kind, 'pid': data['pid'], 'stopped': ended.exists(),
            'state': 'stopped' if ended.exists() else 'responsive' if heartbeat.exists() and time.time() - heartbeat.stat().st_mtime < 20 else 'starting_or_unresponsive'}


def request_stop(settings, kind):
    control, record = paths(settings, kind)
    if not record.exists(): return {'kind': kind, 'state': 'not_started'}
    data = json.loads(record.read_text(encoding='utf-8'))
    instance = data['instance']
    if len(instance) != 32 or any(c not in '0123456789abcdef' for c in instance): raise ValueError('Invalid managed identity')
    # Cooperative instance-specific stop: no PID reuse race and no unrelated kill.
    (control / (instance + '.stop')).touch(exist_ok=True)
    return {'kind': kind, 'state': 'stop_requested', 'note': 'Current verification/transaction completes before exit; inspect status.'}


def run_managed(settings, kind, instance):
    if len(instance) != 32 or any(c not in '0123456789abcdef' for c in instance): raise ValueError('Invalid managed identity')
    control, _ = paths(settings, kind)
    stop, ended, heartbeat = (control / (instance + suffix) for suffix in ('.stop', '.ended', '.heartbeat'))
    halt = threading.Event()
    def beat():
        while not halt.is_set(): heartbeat.touch(); halt.wait(5)
    thread = threading.Thread(target=beat, daemon=True); thread.start()
    try:
        if kind == 'worker':
            from catalog.app import Platform
            from worker.main import run_once, MaintenanceLoop, record_heartbeat
            platform = Platform(settings)
            with MaintenanceLoop(platform):
                while not stop.exists():
                    record_heartbeat(platform, instance)
                    if not run_once(platform): halt.wait(2)
        else:
            import uvicorn
            # Public TLS is terminated by the operator's reverse proxy. The
            # application binds only the local host, with access logs disabled.
            server = uvicorn.Server(uvicorn.Config('catalog.app:create_app', factory=True, host='127.0.0.1', port=int(os.environ.get('NSA_API_PORT', '8080')), access_log=False))
            async def serve():
                async def watch():
                    while not stop.exists(): await asyncio.sleep(.5)
                    server.should_exit = True
                watcher = asyncio.create_task(watch())
                try: await server.serve()
                finally: watcher.cancel()
            asyncio.run(serve())
    finally:
        halt.set(); thread.join(timeout=6); ended.touch()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--env-file', type=Path)
    parser.add_argument('command', choices=['plan', 'preflight', 'migrate', 'provision-admin', 'start', 'stop', 'status', '_run'])
    parser.add_argument('--online', action='store_true'); parser.add_argument('--kind', choices=['api', 'worker'], default='api'); parser.add_argument('--instance')
    parser.add_argument('--subject'); parser.add_argument('--reason')
    args = parser.parse_args()
    try:
        if args.env_file: load_environment(args.env_file)
        settings = Settings.load()
        if args.command in ('plan', 'preflight'): result = preflight(settings, args.online)
        elif args.command == 'provision-admin': result = provision_admin(settings, args.subject, args.reason)
        elif args.command == 'migrate':
            from catalog.db import migrate_schema, connect
            from catalog.policy import initialize_policy_sequence
            from catalog.receipts import ReceiptCipher, migrate_receipts
            engine, sessions = connect(settings.database_url)
            try:
                migrate_schema(engine); initialize_policy_sequence(sessions)
                converted = migrate_receipts(sessions, ReceiptCipher(settings.secret))
            finally: engine.dispose()
            result = {'schema': 3, 'legacy_receipts_encrypted': converted, 'existing_records_retained': True}
        elif args.command == 'start':
            if not args.env_file: raise ValueError('Starting a managed process requires a private environment file')
            result = start(settings, args.kind, args.env_file)
        elif args.command == 'stop': result = request_stop(settings, args.kind)
        elif args.command == 'status': result = status(settings, args.kind)
        else: run_managed(settings, args.kind, args.instance); result = {'state': 'stopped'}
        print(json.dumps(result, indent=2))
        if result.get('ready') is False: sys.exit(2)
    except Exception as error:
        # Third-party connection errors may contain passwords, tokens or signed
        # URLs. Only an error class is safe for the console/control log.
        print(json.dumps({'state': 'failed', 'error_type': type(error).__name__, 'detail': 'Check private configuration, dependencies and service connectivity; no secret values were printed.'}))
        sys.exit(1)
