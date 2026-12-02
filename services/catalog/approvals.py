"""Affirmative approval of exact committed facts, shared by API and signer."""
from __future__ import annotations

from datetime import datetime, timezone
from .crypto import canonical, digest
from .db import Record, utc_bound
from .compatibility import validate_verified_identity, runtime_fingerprint

# Lifecycle annotations do not change the reviewed content. Block identity does.
ANNOTATIONS = {'approval', 'reviewer_id', 'review_reason', 'published_at', 'policy_reason',
               'verification_operation_id', 'blocked_by', 'blocked_at', 'restored_block_revision'}


def effective_release_state(release):
    data = release.data()
    if data.get('blocked_revision') and data.get('restored_block_revision') != data['blocked_revision']:
        return 'blocked'
    return release.state


def reviewed_facts(db, release, data=None):
    data = release.data() if data is None else data
    manifest = db.get(Record, ('manifest', release.identity))
    rights = db.get(Record, ('rights', data['rights_record_id']))
    if manifest is None or manifest.state != 'verified' or rights is None:
        raise PermissionError('Verified manifest and rights facts are required')
    evidence = []
    for key in sorted(set(data.get('evidence_ids', []))):
        row = db.get(Record, ('evidence', key))
        if row is None or row.data().get('release_id') != release.identity:
            raise PermissionError('Evidence must belong to the reviewed release')
        evidence.append({'evidence_id': key, 'revision': row.revision, 'sha256': digest(canonical(row.data()))})
    game_record = db.get(Record, ('game', data['game_id']))
    if game_record is None: raise PermissionError('The reviewed game declaration is unavailable')
    game = game_record.data()
    return {'release_id': release.identity, 'limitations': {'declared': game.get('limitations_declared', False), 'items': game.get('known_limitations', [])}, 'content': {k: v for k, v in data.items() if k not in ANNOTATIONS},
            'manifest_sha256': digest(canonical(manifest.data())),
            'rights_record_id': rights.identity, 'rights_revision': rights.revision, 'evidence': evidence}


def approval_record(db, release, reviewer, verdict, data=None, *, restoration=False):
    data = release.data() if data is None else data
    if verdict == 'approve':
        game = db.get(Record, ('game', data['game_id']))
        if game is None or game.data().get('limitations_declared') is not True:
            raise PermissionError('Declare limitations or explicitly confirm none before approval')
    if restoration and (not data.get('blocked_revision') or not data.get('blocked_by')):
        raise PermissionError('Record the legacy block again before independently reviewing restoration')
    if reviewer == release.owner or restoration and reviewer == data.get('blocked_by'):
        raise PermissionError('Approval requires an independent reviewer')
    return {'verdict': verdict, 'reviewer_id': reviewer, 'reviewed_revision': release.revision,
            'facts_sha256': digest(canonical(reviewed_facts(db, release, data))),
            'scope': 'restoration' if restoration else 'publication',
            'reviewed_at': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')}


def require_release_approval(db, release, *, restoration=False):
    data = release.data()
    approval = data.get('approval') or {}
    if (approval.get('verdict') != 'approve' or not approval.get('reviewer_id')
            or approval.get('scope') not in ('publication', 'restoration')
            or approval['reviewer_id'] == release.owner
            or approval.get('facts_sha256') != digest(canonical(reviewed_facts(db, release)))
            or restoration and (approval.get('scope') != 'restoration' or approval['reviewer_id'] == data.get('blocked_by'))):
        raise PermissionError('The exact release facts need current affirmative independent approval')
    rights = db.get(Record, ('rights', data['rights_record_id']))
    now = utc_bound(datetime.now(timezone.utc).isoformat(), '')
    if (rights.state != 'approved' or rights.valid_from > now or rights.valid_until < now
            or not rights.data().get('reviewer_id') or rights.data()['reviewer_id'] == rights.owner):
        raise PermissionError('Independently approved current rights are required')
    manifest = db.get(Record, ('manifest', release.identity)).data()
    evidence = [db.get(Record, ('evidence', entry['evidence_id'])).data() for entry in reviewed_facts(db, release)['evidence']]
    if data['channel'] == 'official' and not any(item['result'] == 'verified' for item in evidence):
        raise PermissionError('Official publication requires verified evidence')
    if restoration or approval['scope'] == 'restoration':
        fresh = []
        for item in evidence:
            # A new selection of an old row is not newly recorded evidence.
            # The server stamps the release revision in the creation transaction.
            if item.get('recorded_release_revision', 0) <= data.get('blocked_revision', 0): continue
            if item['evidence_id'] in data.get('blocked_evidence_ids', []) or item['result'] not in ('verified', 'experimental'): continue
            if data['channel'] == 'official' and item['result'] != 'verified': continue
            try: validate_verified_identity(item, manifest)
            except ValueError: continue
            if item.get('runtime_fingerprint') == runtime_fingerprint(manifest): fresh.append(item)
        if not fresh: raise PermissionError('Restoration requires new applicable evidence and independent review')
    return approval
