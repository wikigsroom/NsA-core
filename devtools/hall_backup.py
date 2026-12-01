"""Encrypted catalogue backups and isolated restore extraction on the native host.

The encryption key is an operator-supplied 32-byte file, escrowed separately.
PostgreSQL uses a shared exported snapshot; S3 versions remain in the versioned
bucket. Extraction never connects to or overwrites a production database.
"""
from __future__ import annotations
import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import secrets
import shutil
import sqlite3
import struct
import subprocess
import sys
import tempfile
import time
import zipfile
from contextlib import closing
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'services'))
sys.path.insert(0, str(ROOT / 'devtools'))
from catalog.config import Settings
from catalog.db import connect, Record
from hall_ops import load_environment

MAGIC = b'NSA-BACKUP-1\0'
CHUNK = 4 * 1024 * 1024


def encrypt_stream(source, destination, key):
    if len(key) != 32: raise ValueError('Backup key must contain exactly 32 bytes')
    cipher, prefix = AESGCM(key), secrets.token_bytes(8)
    header = MAGIC + prefix; destination.write(header)
    index = 0
    while True:
        data = source.read(CHUNK)
        if index >= 2**32: raise ValueError('Backup exceeds nonce capacity')
        counter = struct.pack('>I', index)
        encrypted = cipher.encrypt(prefix + counter, data, header + counter + (b'data' if data else b'end'))
        destination.write(struct.pack('>I', len(encrypted))); destination.write(encrypted)
        index += 1
        if not data: break


def decrypt_stream(source, destination, key):
    header = source.read(len(MAGIC) + 8)
    if len(key) != 32 or not header.startswith(MAGIC) or len(header) != len(MAGIC) + 8: raise ValueError('Invalid encrypted backup header/key')
    cipher, index = AESGCM(key), 0
    while True:
        raw = source.read(4)
        if len(raw) != 4 or index >= 2**32: raise ValueError('Truncated encrypted backup')
        count = struct.unpack('>I', raw)[0]
        if not 16 <= count <= CHUNK + 16: raise ValueError('Invalid encrypted backup chunk')
        encrypted = source.read(count)
        if len(encrypted) != count: raise ValueError('Truncated encrypted backup chunk')
        counter = struct.pack('>I', index); final = count == 16
        data = cipher.decrypt(header[-8:] + counter, encrypted, header + counter + (b'end' if final else b'data'))
        if final:
            if source.read(1): raise ValueError('Unexpected trailing backup bytes')
            return
        destination.write(data); index += 1


def postgres_environment(url):
    from sqlalchemy.engine import make_url
    parsed = make_url(url)
    environment = os.environ.copy()
    for name, value in [('PGHOST', parsed.host), ('PGPORT', parsed.port or 5432), ('PGUSER', parsed.username), ('PGPASSWORD', parsed.password), ('PGDATABASE', parsed.database), ('PGSSLMODE', parsed.query.get('sslmode', 'require'))]:
        if value is not None: environment[name] = str(value)
    return environment


def snapshot(settings, dump):
    if settings.database_url.startswith('sqlite:///'):
        source = Path(settings.database_url.removeprefix('sqlite:///'))
        with closing(sqlite3.connect(source.resolve().as_uri() + '?mode=ro', uri=True)) as original, closing(sqlite3.connect(dump)) as copy:
            original.backup(copy)
            copy.commit()
            return 'sqlite', [json.loads(payload) for (payload,) in copy.execute("SELECT payload FROM records WHERE kind='artifact' AND state='verified'")]
    from sqlalchemy import select, text
    engine, _ = connect(settings.database_url)
    try:
        with engine.connect().execution_options(isolation_level='REPEATABLE READ') as connection, connection.begin():
            snapshot_id = connection.execute(text('SELECT pg_export_snapshot()')).scalar_one()
            artifacts = [json.loads(payload) for payload in connection.execute(select(Record.payload).where(Record.kind == 'artifact', Record.state == 'verified')).scalars()]
            executable = str(Path(os.environ['NSA_PG_BIN']) / 'pg_dump.exe') if os.environ.get('NSA_PG_BIN') else 'pg_dump'
            with dump.open('xb') as output:
                result = subprocess.run([executable, '--format=custom', '--no-owner', '--no-acl', '--snapshot=' + snapshot_id], env=postgres_environment(settings.database_url), stdout=output, stderr=subprocess.PIPE)
            if result.returncode: raise ValueError('PostgreSQL snapshot failed; private driver output was suppressed')
            return 'postgresql', artifacts
    finally: engine.dispose()


def backup(settings, output: Path, key_file: Path):
    if output.exists(): raise ValueError('Backups are immutable; choose a new destination')
    output.parent.mkdir(parents=True, exist_ok=True)
    key = key_file.read_bytes()
    if len(key) != 32: raise ValueError('Backup key must contain exactly 32 bytes')
    work_root = settings.local_root / 'backup-work'; work_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='backup-', dir=work_root) as temporary:
        work = Path(temporary)
        kind, artifacts = snapshot(settings, work / 'database.dump')
        inventory = []
        if settings.mode == 'production':
            import boto3
            objects = boto3.client('s3', endpoint_url=settings.s3_endpoint)
            if objects.get_bucket_versioning(Bucket=settings.s3_bucket).get('Status') != 'Enabled': raise ValueError('Enable S3 versioning before a production backup')
            for item in artifacts:
                head = objects.head_object(Bucket=settings.s3_bucket, Key=item['object_id'])
                version = head.get('VersionId')
                if not version or version == 'null' or head['ContentLength'] != int(item['bytes']): raise ValueError('A referenced immutable S3 object has no valid version/size')
                inventory.append({**{k: item[k] for k in ('object_id', 'bytes', 'sha256')}, 'version_id': version})
        with (work / 'database.dump').open('rb') as incoming: database_digest = hashlib.file_digest(incoming, 'sha256').hexdigest()
        manifest = {'backup_schema': 1, 'database_kind': kind, 'created_at': int(time.time()),
                    'database_sha256': database_digest,
                    'objects': inventory, 's3_bucket': settings.s3_bucket if settings.mode == 'production' else None,
                    'restore_requirements': 'Keep listed S3 versions and separately escrow the backup key; verify every restored object digest.'}
        with zipfile.ZipFile(work / 'backup.zip', 'w', compression=zipfile.ZIP_STORED, allowZip64=True) as archive:
            archive.write(work / 'database.dump', 'database.dump')
            archive.writestr('backup-manifest.json', json.dumps(manifest, separators=(',', ':')))
            archive.writestr('private/service-secret.bin', settings.secret)
            archive.write(settings.signing_key, 'private/signing-key.pem')
            if settings.mode != 'production':
                for item in artifacts:
                    path = settings.local_root / 'objects' / item['object_id']
                    with path.open('rb') as incoming:
                        if hashlib.file_digest(incoming, 'sha256').hexdigest() != item['sha256']: raise ValueError('Local backup object differs from its verified digest')
                    archive.write(path, 'objects/' + item['object_id'])
        partial = output.with_name(output.name + '.partial-' + secrets.token_hex(6))
        try:
            with (work / 'backup.zip').open('rb') as source, partial.open('xb') as destination:
                encrypt_stream(source, destination, key); destination.flush(); os.fsync(destination.fileno())
            # A creation link fails instead of replacing a concurrently-created backup.
            os.link(partial, output)
        finally: partial.unlink(missing_ok=True)
    with output.open('rb') as stream: digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    return {'backup': str(output), 'bytes': output.stat().st_size, 'sha256': digest, 'database_kind': kind}


def restore_extract(backup_file: Path, destination: Path, key_file: Path):
    if destination.exists(): raise ValueError('Restore requires a new isolated destination; existing data is never overwritten')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='restore-', dir=destination.parent) as temporary:
        work = Path(temporary)
        with backup_file.open('rb') as source, (work / 'backup.zip').open('xb') as plain:
            decrypt_stream(source, plain, key_file.read_bytes())
        extracted = work / 'extracted'; extracted.mkdir()
        with zipfile.ZipFile(work / 'backup.zip') as archive:
            seen = set()
            for item in archive.infolist():
                name = PurePosixPath(item.filename)
                if item.filename in seen or name.is_absolute() or any(p in ('..', '.') for p in name.parts) or '\\' in item.filename or ':' in item.filename or item.is_dir(): raise ValueError('Unsafe backup entry')
                if item.filename not in {'database.dump', 'backup-manifest.json', 'private/service-secret.bin', 'private/signing-key.pem'} and not (len(name.parts) == 2 and name.parts[0] == 'objects' and all(c.isalnum() or c in '._-' for c in name.parts[1])): raise ValueError('Unexpected backup entry')
                seen.add(item.filename)
                target = extracted.joinpath(*name.parts); target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(item) as source, target.open('xb') as output: shutil.copyfileobj(source, output, 1024 * 1024)
        required = {'database.dump', 'backup-manifest.json', 'private/service-secret.bin', 'private/signing-key.pem'}
        if not required.issubset(seen): raise ValueError('Incomplete backup')
        manifest = json.loads((extracted / 'backup-manifest.json').read_text())
        with (extracted / 'database.dump').open('rb') as incoming:
            if hashlib.file_digest(incoming, 'sha256').hexdigest() != manifest['database_sha256']: raise ValueError('Restored database digest differs')
        if manifest['database_kind'] == 'sqlite':
            with closing(sqlite3.connect((extracted / 'database.dump').resolve().as_uri() + '?mode=ro', uri=True)) as db:
                if db.execute('PRAGMA quick_check').fetchone()[0] != 'ok': raise ValueError('Restored SQLite integrity check failed')
        # Atomic move to a nonexistent sibling on the same filesystem.
        if destination.exists(): raise ValueError('Restore destination appeared during verification')
        extracted.rename(destination)
    return {'restored_to': str(destination), 'database_kind': manifest['database_kind'], 'production_modified': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['backup', 'restore-extract']); parser.add_argument('--env-file', type=Path)
    parser.add_argument('--key-file', type=Path, required=True); parser.add_argument('--output', type=Path, required=True); parser.add_argument('--backup-file', type=Path)
    args = parser.parse_args()
    try:
        if args.env_file: load_environment(args.env_file)
        result = backup(Settings.load(), args.output, args.key_file) if args.command == 'backup' else restore_extract(args.backup_file, args.output, args.key_file)
        print(json.dumps(result, indent=2))
    except Exception as error:
        print(json.dumps({'state': 'failed', 'error_type': type(error).__name__, 'detail': 'Backup/restore failed; original data retained and sensitive driver output suppressed.'})); sys.exit(1)
