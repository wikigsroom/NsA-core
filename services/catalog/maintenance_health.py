"""Safe, bounded maintenance outcomes independent of verification heartbeats."""
from __future__ import annotations
import json
import logging
import time
import uuid
from sqlalchemy import select, delete, func
from sqlalchemy.exc import IntegrityError
from .db import Record, Audit, Conflict, create, change

LOGGER = logging.getLogger('nsa.retention')


def record_outcome(platform, attempted, elapsed_ms, error_code='', deleted=0):
    for retry in range(3):
        try:
            with platform.sessions.begin() as db:
                row = db.get(Record, ('maintenance', 'retention'))
                previous = row.data() if row else {}
                data = {'last_attempt': attempted, 'last_success': previous.get('last_success', 0) if error_code else attempted,
                        'last_error_code': error_code, 'consecutive_failures': previous.get('consecutive_failures', 0) + 1 if error_code else 0,
                        'attempts': previous.get('attempts', 0) + 1, 'last_duration_ms': elapsed_ms, 'deleted_objects': deleted}
                if row: change(db, row, row.revision, data, 'degraded' if error_code else 'healthy')
                else: create(db, 'maintenance', 'retention', data, state='degraded' if error_code else 'healthy')
                event = uuid.uuid4().hex
                db.add(Audit(identity=event, actor='retention-worker', action='retention_attempt', target='retention', request_id='maintenance-' + event,
                             occurred=attempted, payload=json.dumps({'reason': 'Scheduled retention: ' + (error_code or 'completed') + '; deleted objects=' + str(deleted), 'expected_revision': None})))
                cutoff = attempted - platform.settings.maintenance_history_days * 86400
                db.execute(delete(Audit).where(Audit.action == 'retention_attempt', Audit.occurred < cutoff))
            return True
        except (Conflict, IntegrityError):
            if retry == 2: LOGGER.warning('Retention outcome could not be persisted code=REVISION_CONFLICT')
        except Exception:
            LOGGER.warning('Retention outcome could not be persisted code=RETENTION_STATE_UNAVAILABLE')
            return False
    return False


def summary(db, now=None):
    now = int(time.time()) if now is None else now
    row = db.get(Record, ('maintenance', 'retention'))
    data = row.data() if row else {}
    last = data.get('last_attempt', 0)
    status = 'never_run' if not last else 'stale' if now - last > 120 else 'degraded' if data.get('last_error_code') else 'healthy'
    due = (Record.kind == 'diagnostic') & (Record.state != 'expired') & (Record.expires_at > 0) & (Record.expires_at < now)
    pending = db.scalar(select(func.count()).select_from(Record).where(due)) or 0
    oldest = db.scalar(select(func.min(Record.expires_at)).where(due))
    return {'status': status, 'last_attempt_epoch': last, 'last_success_epoch': data.get('last_success', 0),
            'last_error_code': data.get('last_error_code', ''), 'consecutive_failures': data.get('consecutive_failures', 0),
            'pending_expired_objects': pending, 'oldest_overdue_seconds': max(0, now - oldest) if oldest else 0,
            'last_duration_ms': data.get('last_duration_ms', 0)}
