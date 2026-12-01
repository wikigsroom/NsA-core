"""Management record/project scope, separate from purpose-specific raw bytes."""
from __future__ import annotations
from .auth import canonical_roles
from .db import Record, rows
from sqlalchemy import select


def record_games(db, row):
    data = row.data()
    result = {row.identity} if row.kind == 'game' else set()
    if data.get('game_id'): result.add(data['game_id'])
    if row.kind == 'build':
        result.update(db.scalars(select(Record.game_key).where(Record.kind == 'release', Record.build_key == row.identity)))
    if row.kind == 'evidence':
        release = db.get(Record, ('release', data.get('release_id', '')))
        if release: result.add(release.data()['game_id'])
    return result


def can_read_record(db, actor, row):
    if actor.installation: return False
    if actor.all_games or 'admin' in canonical_roles(actor) or row.owner == actor.identity: return True
    data = row.data()
    if row.kind == 'app_update_candidate' and data.get('metadata', {}).get('apk', {}).get('object_id') in actor.artifact_ids: return True
    if data.get('diagnostic_upload_id') in actor.artifact_ids: return True
    games = record_games(db, row)
    if games.intersection(actor.game_ids): return True
    for game_id in games:
        game = db.get(Record, ('game', game_id))
        if game is not None and game.owner == actor.identity: return True
    if row.kind == 'operation':
        for kind in ('game', 'release', 'rights', 'build', 'evidence', 'app_update_candidate'):
            target = db.get(Record, (kind, data.get('target_id', '')))
            if target is not None and can_read_record(db, actor, target): return True
    return False


def require_record_access(db, actor, row):
    if not can_read_record(db, actor, row): raise PermissionError('This record is outside the assigned project or support scope')


def can_read_audit(db, actor, entry):
    if actor.all_games or 'admin' in canonical_roles(actor) or entry.actor == actor.identity: return True
    return any((record := db.get(Record, (kind, entry.target))) is not None and can_read_record(db, actor, record)
               for kind in ('game', 'release', 'rights', 'build', 'evidence', 'feedback', 'app_update_candidate'))
