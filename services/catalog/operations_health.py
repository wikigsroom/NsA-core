"""Small configured delivery probes and durable, dashboard-routed alert state."""
from __future__ import annotations
import json
import re
import time
import socket
import ssl
from urllib.error import URLError
from urllib.request import Request, build_opener
from sqlalchemy import select, func
from .crypto import digest
from .db import Record, OperationalCounter, create, change
from .remote_signer import NoRedirect
from .maintenance_health import summary as retention_summary

RULES_FILE = __import__('pathlib').Path(__file__).resolve().parents[1] / 'config/alert-rules.json'


def transport(url, headers):
    with build_opener(NoRedirect()).open(Request(url, headers=headers), timeout=15) as response:
        raw = response.read(65537)
        if len(raw) > 65536: raise ValueError('Probe object exceeded the fixed budget')
        return response.status, dict(response.headers), raw


def probe(platform, fetch=transport):
    now = int(time.time())
    with platform.sessions() as db:
        old = db.get(Record, ('delivery_probe', 'latest'))
        if old and old.data().get('observed_at', 0) > now - 60: return old.data()
        configured = platform.settings.delivery_probe_object_id
        row = db.get(Record, ('artifact', configured)) if configured else None
        artifact = row.data() if row else None
        previous_failures = old.data().get('consecutive_failures', 0) if old else 0
    result = {'state': 'unconfigured', 'observed_at': now, 'scope': 'configured object origin GET and Range; not a player CDN or gameplay acceptance',
              'code': '', 'failure_stage': '', 'duration_ms': 0, 'consecutive_failures': 0}
    if configured:
        began = time.monotonic()
        stage = 'configuration'
        try:
            if row is None or row.state != 'verified' or artifact['kind'] != 'health_probe' or not 2 <= int(artifact['bytes']) <= 65536:
                raise ValueError()
            url = platform.signed_url(configured, 'probe-worker', seconds=60)
            stage = 'get_transport'
            status, headers, raw = fetch(url, {})
            stage = 'get_validation'
            headers = {k.lower(): v for k, v in headers.items()}
            if status != 200 or len(raw) != int(artifact['bytes']) or digest(raw) != artifact['sha256']: raise ValueError()
            etag = headers.get('etag', '')
            if not etag: raise ValueError()
            end = min(len(raw) - 1, 31)
            stage = 'range_transport'
            status, partial_headers, partial = fetch(url, {'Range': f'bytes=0-{end}', 'If-Range': etag})
            stage = 'range_validation'
            partial_headers = {k.lower(): v for k, v in partial_headers.items()}
            if status != 206 or partial != raw[:end + 1] or partial_headers.get('content-range') != f'bytes 0-{end}/{len(raw)}' or partial_headers.get('etag') != etag: raise ValueError()
            result.update(state='healthy', code='')
        except Exception as error:
            cause = error.reason if isinstance(error, URLError) else error
            if isinstance(cause, socket.gaierror): stage = 'dns'
            elif isinstance(cause, ssl.SSLError): stage = 'tls'
            elif isinstance(cause, TimeoutError): stage = 'timeout'
            result.update(state='failed', code='DELIVERY_PROBE_FAILED', failure_stage=stage, consecutive_failures=previous_failures + 1)
        result['duration_ms'] = int((time.monotonic() - began) * 1000)
    with platform.sessions.begin() as db:
        # A concurrent winner is newer; do not overwrite it with an older probe.
        old = db.get(Record, ('delivery_probe', 'latest'))
        if old and old.data().get('observed_at', 0) > now: return old.data()
        if old: change(db, old, old.revision, result, result['state'])
        else: create(db, 'delivery_probe', 'latest', result, state=result['state'])
    return result


def alerts(platform):
    rules = json.loads(RULES_FILE.read_text('utf-8'))
    by_id = {rule['id']: rule for rule in rules['rules']}
    delivery = by_id['delivery_authorization_failures']
    now = int(time.time())
    with platform.sessions.begin() as db:
        counts = dict(db.execute(select(OperationalCounter.outcome, func.sum(OperationalCounter.count))
            .where(OperationalCounter.source == 'server', OperationalCounter.category.in_(('download_authorization', 'url_renewal')),
                   OperationalCounter.minute >= (now - delivery['window_seconds']) // 60).group_by(OperationalCounter.outcome)).all())
        total, failures = int(sum(counts.values())), int(counts.get('failed', 0))
        probe_row = db.get(Record, ('delivery_probe', 'latest'))
        probe_data = probe_row.data() if probe_row else {}
        heartbeat = db.scalar(select(func.max(Record.expires_at)).where(Record.kind == 'worker_heartbeat')) or 0
        retention = retention_summary(db)
        signals = {
            'delivery_authorization_failures': (total >= delivery['minimum_samples'] and failures / max(total, 1) >= delivery['failure_ratio'], {'samples': total, 'failed': failures}),
            'delivery_probe_failure': (probe_data.get('consecutive_failures', 0) >= by_id['delivery_probe_failure']['consecutive_failures'], {'consecutive_failures': probe_data.get('consecutive_failures', 0)}),
            'worker_heartbeat_stale': (heartbeat - 90 < now - by_id['worker_heartbeat_stale']['stale_seconds'], {'last_heartbeat_epoch': max(0, heartbeat - 90)}),
            'retention_degraded': (retention['consecutive_failures'] >= by_id['retention_degraded']['consecutive_failures'], {'consecutive_failures': retention['consecutive_failures']}),
        }
        for rule in rules['rules']:
            triggered, values = signals[rule['id']]
            old = db.get(Record, ('operational_alert', rule['id']))
            if not triggered and old is None: continue
            state = 'open' if triggered else 'resolved'
            data = {'alert_id': rule['id'], 'rule': rule, 'values': values, 'owner_role': rules['owner_role'],
                    'notification_mode': rules['notification_mode'], 'external_route_status': rules['external_route_status'],
                    'observed_at': now, 'opened_at': old.data()['opened_at'] if old and old.state == 'open' else now,
                    'resolved_at': 0 if triggered else now}
            if old: change(db, old, old.revision, data, state)
            else: create(db, 'operational_alert', rule['id'], data, state=state)


def maintain(platform):
    probe(platform)
    alerts(platform)
