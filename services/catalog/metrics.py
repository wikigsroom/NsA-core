"""Bounded consented observations and separate server-request counters."""
from __future__ import annotations
from datetime import datetime, timezone
import hashlib
import hmac
import json
import re
import time
from .contracts import CONTRACTS
from .auth import canonical_roles
from sqlalchemy import select, func, update, delete, or_
from .crypto import canonical, digest
from .db import Record, OperationalCounter, create
from .catalogue_query import admin_scope

APIS = ('31-32', '33-34', '35plus')
GPUS = ('adreno', 'mali', 'other', 'unknown')
RAM = ('under6', '6to8', '8plus', 'unknown')
PAGES = ('4k', '16k', 'other', 'unknown')
DEVICE_BUCKETS = {':'.join((a, g, r, p)) for a in APIS for g in GPUS for r in RAM for p in PAGES}
SAFE_EVENT_ID = re.compile(r'[0-9a-f]{32}|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}')
ERROR_CODES = {item['code'] for item in json.loads((CONTRACTS / 'errors.json').read_text('utf-8'))['errors']}


def insert_for(db, table):
    if db.bind.dialect.name == 'postgresql':
        from sqlalchemy.dialects.postgresql import insert
    else:
        from sqlalchemy.dialects.sqlite import insert
    return insert(table)


def counter(db, category, outcome, *, release='', app='', device='', source='server', now=None):
    minute = int((time.time() if now is None else now) // 60)
    values = dict(minute=minute, category=category, outcome=outcome, release_id=release,
                  app_version=app, device_bucket=device, source=source, count=1)
    columns = ['minute', 'category', 'outcome', 'release_id', 'app_version', 'device_bucket', 'source']
    db.execute(insert_for(db, OperationalCounter).values(**values).on_conflict_do_update(
        index_elements=columns, set_={'count': OperationalCounter.count + 1}))


def accept(platform, db, actor, body):
    if body.get('consent') is not True or body.get('consent_version') != 'usage-v1':
        raise PermissionError('Usage observation consent is required')
    events = body['events']
    # One durable fence prevents concurrent batches exceeding the raw-row budget.
    db.execute(insert_for(db, Record).values(kind='metrics_fence', identity='global', payload='{}', state='active')
               .on_conflict_do_nothing(index_elements=['kind', 'identity']))
    db.execute(update(Record).where(Record.kind == 'metrics_fence', Record.identity == 'global').values(revision=Record.revision),
               execution_options={'synchronize_session': False})
    count = db.scalar(select(func.count()).select_from(Record).where(Record.kind == 'observation'))
    now = time.time()
    accepted = duplicates = discarded = 0
    for event in events:
        if not SAFE_EVENT_ID.fullmatch(event['event_id']) or not SAFE_EVENT_ID.fullmatch(event['attempt_id']) or event['device_bucket'] not in DEVICE_BUCKETS or event.get('code', '') not in ERROR_CODES | {''}:
            raise ValueError('Observation fields are not in the minimal approved vocabulary')
        occurred = datetime.fromisoformat(event['occurred_at'].replace('Z', '+00:00')).timestamp()
        if not now - 7 * 86400 <= occurred <= now + 300: discarded += 1; continue
        release = db.get(Record, ('release', event['release_id']))
        if release is None or release.data()['game_id'] != event['game_id'] or not (platform.visible(db, release, actor) or platform.held_grant(db, release, actor)):
            discarded += 1; continue
        key = hmac.new(platform.settings.secret, ('observation:' + actor.identity + ':' + event['event_id']).encode(), hashlib.sha256).hexdigest()
        old = db.get(Record, ('observation', key))
        fingerprint = digest(canonical(event))
        if old:
            if old.data()['event_sha256'] != fingerprint:
                # A malformed replay cannot poison unrelated valid samples.
                counter(db, 'observation_conflict', 'discarded', release=event['release_id'], now=now)
                discarded += 1
                continue
            duplicates += 1; continue
        if count + accepted >= 100000:
            counter(db, 'observation_capacity', 'discarded', now=now)
            discarded += 1; continue
        version = str(event['app_version_code'])
        registered = db.scalar(select(Record.identity).where(
            or_((Record.kind == 'app_update') & (Record.state == 'published'), (Record.kind == 'evidence') & (Record.visibility == 'verified')),
            Record.build_key == version).limit(1))
        version_bucket = version if registered else 'unregistered'
        owner = hmac.new(platform.settings.secret, ('cohort:' + str(int(now // 86400)) + ':' + actor.identity).encode(), hashlib.sha256).hexdigest()
        create(db, 'observation', key, {'event': event, 'event_sha256': fingerprint, 'game_id': event['game_id'],
            'release_id': event['release_id'], 'consent_version': 'usage-v1', 'received_at': now,
            'retention_until': int(now) + 7 * 86400}, owner, 'received')
        counter(db, event['category'], event['outcome'], release=event['release_id'], app=version_bucket,
                device=event['device_bucket'], source='consented-client', now=now)
        accepted += 1
    return {'accepted': accepted, 'duplicates': duplicates, 'discarded': discarded,
            'received_at': datetime.fromtimestamp(now, timezone.utc).isoformat().replace('+00:00', 'Z')}


def summary(db, actor, seconds=3600):
    now = int(time.time())
    seconds = min(max(seconds, 300), 7 * 86400)
    allowed_releases = select(Record.identity).where(Record.kind == 'release', admin_scope(db, actor))
    visible = or_(OperationalCounter.release_id.in_(allowed_releases),
                  (OperationalCounter.release_id == '') if actor.all_games or 'admin' in canonical_roles(actor) else False)
    query = (select(OperationalCounter.category, OperationalCounter.outcome, OperationalCounter.release_id,
                    OperationalCounter.app_version, OperationalCounter.device_bucket, OperationalCounter.source,
                    func.sum(OperationalCounter.count).label('count'))
             .where(OperationalCounter.minute >= (now - seconds) // 60, visible)
             .group_by(OperationalCounter.category, OperationalCounter.outcome, OperationalCounter.release_id,
                       OperationalCounter.app_version, OperationalCounter.device_bucket, OperationalCounter.source))
    rows = db.execute(query.order_by(OperationalCounter.source, OperationalCounter.release_id, OperationalCounter.category).limit(501)).mappings().all()
    return {'window_seconds': seconds, 'window_basis': 'server_received_minute', 'sample_scope': 'consented clients and separate server authorization requests',
            'all_user_rate_available': False, 'rows': [{**row, 'count': int(row['count'])} for row in rows[:500]], 'truncated': len(rows) > 500,
            'denominator_note': 'Started and terminal events are separate; missing starts, offline delay, opt-out and dropped samples prevent all-user rate estimates.',
            'observed_at': datetime.fromtimestamp(now, timezone.utc).isoformat().replace('+00:00', 'Z')}


def reap(db, now):
    db.execute(delete(Record).where(Record.kind == 'observation', Record.expires_at < now))
    db.execute(delete(OperationalCounter).where(OperationalCounter.minute < int((now - 7 * 86400) // 60)))
