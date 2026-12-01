from __future__ import annotations
import argparse
import json
import os
import time
import threading
import uuid
from contextlib import ExitStack
from sqlalchemy import delete, select, or_, update
from catalog.app import Platform, needed, utc
from catalog.config import Settings
from catalog.contracts import strict_json, validate
from catalog.crypto import canonical, digest
from catalog.db import Audit, CatalogueEntry, Conflict, Record, change, create, rows
from catalog.maintenance_health import record_outcome
from catalog.packages import verify_archive
from catalog.index_store import IndexStore
from catalog.package_rules import count, MAX_FILE_INDEX, MAX_CHUNK_INDEX

LEASE_SECONDS = 600
RENEW_SECONDS = 30


class Lease:
    def __init__(self, platform, operation_id, owner):
        self.platform, self.operation_id, self.owner = platform, operation_id, owner
        self.stopped, self.lost = threading.Event(), threading.Event()
        self.thread = threading.Thread(target=self.keep_alive, name='nsa-verification-lease', daemon=True)

    def renew(self):
        with self.platform.sessions() as db:
            row = needed(db, 'operation', self.operation_id)
            if row.state != 'running' or row.data().get('lease_owner') != self.owner:
                self.lost.set(); return False
            change(db, row, row.revision, {**row.data(), 'lease_until': time.time() + LEASE_SECONDS})
            db.commit()
        return True

    def keep_alive(self):
        while not self.stopped.wait(RENEW_SECONDS):
            try:
                if not self.renew(): return
            except Exception:
                # Losing ownership or storage connectivity must prevent publication.
                self.lost.set(); return

    def stop(self):
        self.stopped.set()
        self.thread.join(timeout=35)
        if self.thread.is_alive(): self.lost.set()


def verify(platform, db, release, checkpoint=lambda: None):
    data = release.data()
    build = needed(db, 'build', data['build_id']).data()
    artifacts = [needed(db, 'artifact', key) for key in build['artifact_ids']]
    if any(row.state != 'verified' for row in artifacts):
        raise ValueError('Build contains an unverified artifact')
    for row in artifacts:
        checkpoint()
        # The complete archive digest is checked alongside its chunks below.
        if row.data()['kind'] == 'content_archive': continue
        size, sha = platform.objects.size_hash(row.identity)
        if size != int(row.data()['bytes']) or sha != row.data()['sha256']:
            raise ValueError('Artifact changed after upload verification')
    sboms = [r for r in artifacts if r.data()['kind'] == 'sbom']
    if len(sboms) != 1:
        raise ValueError('Exactly one build SBOM must contain the proposed release manifest')
    sbom = strict_json(platform.objects.read(sboms[0].identity, 2 * 1024 * 1024))
    proposed = [p['value'] for p in sbom.get('properties', []) if p['name'] == 'nsa:release-manifest']
    if len(proposed) != 1:
        raise ValueError('SBOM requires one nsa:release-manifest property')
    manifest = strict_json(proposed[0].encode())
    validate(manifest, 'release-manifest.schema.json')
    for row in artifacts:
        if row.data()['kind'] == 'content_archive' and row.identity != manifest['archive']['object_id']:
            size, sha = platform.objects.size_hash(row.identity)
            if size != int(row.data()['bytes']) or sha != row.data()['sha256']:
                raise ValueError('Additional build artifact changed after upload verification')
    if any(manifest[key] != data[key] for key in ('game_id', 'release_id', 'game_version', 'channel')):
        raise ValueError('Proposed manifest belongs to another release')
    if manifest['runtime']['profile_digest'] != build['profile_digest'] or manifest['runtime']['runtime_slot_id'] != build['runtime_slot_id']:
        raise ValueError('Build profile/slot differs from manifest')
    by_id = {row.identity: row for row in artifacts}
    for key in ('archive', 'file_index', 'chunk_index'):
        reference = manifest[key]
        row = by_id.get(reference['object_id'])
        if not row or any(row.data()[field] != reference[field] for field in ('bytes', 'sha256')):
            raise ValueError('Manifest object differs from registered artifacts')
    with ExitStack() as stack:
        indexes = []
        for key, kind, maximum in [('file_index', 'files', MAX_FILE_INDEX), ('chunk_index', 'chunks', MAX_CHUNK_INDEX)]:
            if count(manifest[key]['bytes']) > maximum: raise ValueError('Index object exceeds its byte budget')
            path, temporary = platform.objects.download_path(manifest[key]['object_id'])
            if temporary: stack.callback(path.unlink, missing_ok=True)
            indexes.append(stack.enter_context(IndexStore.from_path(path, kind, checkpoint)))
        path, temporary = platform.objects.download_path(manifest['archive']['object_id'])
        if temporary: stack.callback(path.unlink, missing_ok=True)
        result = verify_archive(path, manifest, *indexes, checkpoint=checkpoint)
    # A verified candidate is not yet independently approved for signing.
    validate(manifest, 'release-manifest.schema.json')
    return result, manifest

def run_once(platform):
    operation_id = None
    owner = uuid.uuid4().hex
    with platform.sessions() as db:
        now = time.time()
        candidates = list(db.scalars(select(Record).where(Record.kind == 'operation', or_(Record.state == 'pending', (Record.state == 'running') & (Record.expires_at < now))).order_by(Record.created, Record.identity).limit(100)))
        for row in candidates:
            try:
                data = row.data()
                change(db, row, row.revision, {**data, 'lease_owner': owner, 'lease_until': now + LEASE_SECONDS, 'attempts': data.get('attempts', 0) + 1}, 'running')
                operation_id = row.identity
                db.commit()
                break
            except Conflict:
                db.rollback()
    if not operation_id: return False
    lease = Lease(platform, operation_id, owner)
    lease.thread.start()
    failure, result, manifest, release_revision = '', None, None, None
    try:
        # No writes while reading large objects: renewals use a separate connection.
        with platform.sessions() as db:
            operation = needed(db, 'operation', operation_id)
            release = needed(db, 'release', operation.data()['target_id'])
            release_revision = release.revision
            if release.state != 'verifying': raise ValueError('Release no longer awaits verification')
            def checkpoint():
                if lease.lost.is_set(): raise ValueError('Verification lease lost')
            result, manifest = verify(platform, db, release, checkpoint)
    except Exception as error:
        failure = type(error).__name__
    finally:
        lease.stop()
    if lease.lost.is_set(): return True
    try:
        with platform.sessions() as db:
            operation = needed(db, 'operation', operation_id)
            if operation.state != 'running' or operation.data().get('lease_owner') != owner: return True
            release = needed(db, 'release', operation.data()['target_id'])
            unchanged = release.revision == release_revision and release.state == 'verifying'
            if not unchanged: failure = 'ReleaseChanged'
            if failure:
                if unchanged: change(db, release, release.revision, release.data(), 'verification_failed')
                state, extra = 'failed', {'error': failure}
            else:
                old = db.get(Record, ('manifest', release.identity))
                if old: change(db, old, old.revision, manifest, 'verified')
                else: create(db, 'manifest', release.identity, manifest, state='verified')
                change(db, release, release.revision, release.data(), 'verified')
                state, extra = 'succeeded', {'result': result}
            change(db, operation, operation.revision, {**operation.data(), **extra, 'state': state, 'completed_at': utc()}, state)
            db.commit()
    except Conflict:
        # A newer owner or administrator won the CAS. Never overwrite their result.
        return True
    return True

def maintenance_rows(db, kind, cutoff):
    query = select(Record).where(Record.kind == kind, Record.expires_at < cutoff)
    if kind == 'diagnostic': query = query.where(Record.state != 'expired')
    return db.scalars(query.execution_options(yield_per=100))

def _maintenance(platform):
    """Delete expired private uploads; preserve immutable release artifacts and audit."""
    now = int(time.time())
    deleted = 0
    with platform.sessions() as db:
        from catalog.metrics import reap
        reap(db, now)
        policy = {'diagnostic_retention_days': platform.settings.diagnostic_retention_days, 'maintenance_history_days': platform.settings.maintenance_history_days}
        previous = db.get(Record, ('maintenance_policy', 'retention'))
        if previous is None or previous.data() != policy:
            expected = previous.revision if previous else None
            old_policy = previous.data() if previous else None
            if previous: change(db, previous, previous.revision, policy, 'active')
            else: create(db, 'maintenance_policy', 'retention', policy, state='active')
            event = uuid.uuid4().hex
            db.add(Audit(identity=event, actor='retention-worker', action='retention_policy_changed', target='retention', request_id='policy-' + event,
                         occurred=now, payload=json.dumps({'reason': 'Host retention configuration recorded; existing upload deadlines retained.', 'expected_revision': expected, 'previous_policy': old_policy, 'policy': policy})))
            db.commit()
        for row in maintenance_rows(db, 'diagnostic', now):
            expires = row.data().get('retention_until', row.data().get('expires', now))
            if expires < now and row.state != 'expired':
                # Use the same row lock as local upload publication before touching
                # bytes. Revision/payload guards also preserve a replaced upload.
                claim = db.execute(update(Record).where(Record.kind == row.kind, Record.identity == row.identity,
                    Record.revision == row.revision, Record.payload == row.payload, Record.state != 'expired', Record.expires_at < now)
                    .values(updated=Record.updated), execution_options={'synchronize_session': False})
                if claim.rowcount != 1: continue
                if platform.objects.s3: platform.objects.s3.delete_object(Bucket=platform.settings.s3_bucket, Key=row.identity)
                else: platform.objects.path(row.identity).unlink(missing_ok=True)
                change(db, row, row.revision, row.data(), 'expired')
                deleted += 1
        for kind in ('idempotency', 'capability', 'credential', 'refresh', 'catalogue_snapshot'):
            for row in maintenance_rows(db, kind, now - (0 if kind in ('idempotency', 'catalogue_snapshot') else 86400)):
                if row.data().get('expires', now) < now - (0 if kind in ('idempotency', 'catalogue_snapshot') else 86400):
                    # A key may have been reused after this expired snapshot.
                    # Never delete its newer, valid response receipt. Payload
                    # also prevents ABA if another cleaner deleted the old row
                    # before that same identity was recreated at revision one.
                    result = db.execute(delete(Record).where(Record.kind == row.kind, Record.identity == row.identity,
                               Record.revision == row.revision, Record.payload == row.payload), execution_options={'synchronize_session': False})
                    if result.rowcount == 1 and kind == 'catalogue_snapshot': db.execute(delete(CatalogueEntry).where(CatalogueEntry.snapshot_id == row.identity))
        for row in maintenance_rows(db, 'worker_heartbeat', now - 86400 + 90):
            if row.data().get('observed_at', 0) < now - 86400:
                db.execute(delete(Record).where(Record.kind == row.kind, Record.identity == row.identity,
                           Record.revision == row.revision, Record.payload == row.payload), execution_options={'synchronize_session': False})
        db.commit()
        db.execute(delete(Record).where(Record.kind == 'diagnostic', Record.state == 'expired', Record.updated < now - platform.settings.maintenance_history_days * 86400))
        db.commit()
    return deleted

def maintenance(platform):
    attempted, began = int(time.time()), time.monotonic()
    try: deleted = _maintenance(platform)
    except Exception as error:
        code = 'RETENTION_CONFLICT' if isinstance(error, Conflict) else 'RETENTION_OBJECT_OR_DATABASE_FAILURE'
        record_outcome(platform, attempted, int((time.monotonic() - began) * 1000), code)
        import logging
        logging.getLogger('nsa.retention').warning('Retention attempt failed code=%s', code)
        raise
    record_outcome(platform, attempted, int((time.monotonic() - began) * 1000), deleted=deleted)
    return deleted

def record_heartbeat(platform, worker_id):
    with platform.sessions.begin() as db:
        row = db.get(Record, ('worker_heartbeat', worker_id))
        data = {'observed_at': int(time.time())}
        if row: change(db, row, row.revision, data, 'active')
        else: create(db, 'worker_heartbeat', worker_id, data, state='active')


class MaintenanceLoop:
    """Retention must not starve behind a continuous or long verification job."""
    def __init__(self, platform):
        self.platform, self.stop_event = platform, threading.Event()
        self.thread = threading.Thread(target=self.run, name='nsa-retention', daemon=True)
    def run(self):
        while not self.stop_event.is_set():
            try: maintenance(self.platform)
            except Exception: pass  # maintenance recorded a safe failure outcome; retry independently
            try:
                from catalog.operations_health import maintain
                maintain(self.platform)
            except Exception:
                # A failed monitor cannot prevent verification and retention.
                import logging
                logging.getLogger('nsa.operations').warning('Operations monitoring failed; next maintenance retries')
            self.stop_event.wait(30)
    def __enter__(self): self.thread.start(); return self
    def __exit__(self, *_): self.stop_event.set(); self.thread.join(timeout=35)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true')
    args = parser.parse_args()
    platform = Platform(Settings.load())
    worker_id = uuid.uuid4().hex
    with MaintenanceLoop(platform):
        while True:
            record_heartbeat(platform, worker_id)
            worked = run_once(platform)
            if args.once: break
            if not worked: time.sleep(2)

if __name__ == '__main__': main()
