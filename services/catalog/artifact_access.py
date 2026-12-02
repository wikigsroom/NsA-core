"""Raw artifact access requires a purpose-specific role and an explicit object scope."""
from __future__ import annotations

from .db import Record, rows
from .auth import canonical_roles

ARTIFACT_ROLES = {
    'rights_document': {'editor', 'reviewer', 'rights_reviewer', 'publisher', 'admin', 'administrator'},
    'evidence': {'qa', 'reviewer', 'publisher', 'oncall', 'admin', 'administrator'},
    'content_archive': {'editor', 'builder', 'qa', 'reviewer', 'publisher', 'admin', 'administrator'},
    'runtime_module': {'editor', 'builder', 'qa', 'reviewer', 'publisher', 'admin', 'administrator'},
    'file_index': {'editor', 'builder', 'qa', 'reviewer', 'publisher', 'admin', 'administrator'},
    'chunk_index': {'editor', 'builder', 'qa', 'reviewer', 'publisher', 'admin', 'administrator'},
    'app_apk': {'editor', 'builder', 'qa', 'reviewer', 'publisher', 'admin', 'administrator'},
    'cover': {'editor', 'reviewer', 'publisher', 'admin', 'administrator'},
    'screenshot': {'editor', 'reviewer', 'publisher', 'admin', 'administrator'},
    'sbom': {'editor', 'builder', 'qa', 'reviewer', 'publisher', 'admin', 'administrator'},
    'health_probe': {'builder', 'qa', 'oncall', 'admin', 'administrator'},
}
REFERENCE_LISTS = {'artifact_ids', 'asset_object_ids', 'evidence_object_ids', 'document_object_ids', 'material_object_ids', 'screenshot_object_ids'}


def artifact_references(value):
    found = set()
    if isinstance(value, dict):
        for key, item in value.items():
            if key == 'object_id' or key.endswith('_object_id'):
                if isinstance(item, str): found.add(item)
            elif key in REFERENCE_LISTS and isinstance(item, list):
                found.update(v for v in item if isinstance(v, str))
            elif isinstance(item, (dict, list)):
                found.update(artifact_references(item))
    elif isinstance(value, list):
        for item in value:
            if isinstance(item, (dict, list)): found.update(artifact_references(item))
    return found


def referenced_scope(db, object_id):
    games = set()
    referenced = False
    for kind in ('game', 'rights', 'build', 'release', 'evidence', 'app_update_candidate'):
        for row in rows(db, kind):
            data = row.data()
            if object_id not in artifact_references(data): continue
            referenced = True
            if kind == 'game': games.add(row.identity)
            if isinstance(data.get('game_id'), str): games.add(data['game_id'])
            if kind == 'build':
                games.update(release.data()['game_id'] for release in rows(db, 'release') if release.data().get('build_id') == row.identity)
            if data.get('release_id'):
                release = db.get(Record, ('release', data['release_id']))
                if release: games.add(release.data()['game_id'])
    return referenced, games


def require_artifact_read(db, actor, row):
    kind = row.data().get('kind')
    if actor.installation or not canonical_roles(actor).intersection(ARTIFACT_ROLES.get(kind, set())):
        raise PermissionError('This role cannot access this artifact kind')
    # An uploader can inspect their own bytes. Cross-owner review is explicitly
    # supported; it is not replaced by an owner-only rule.
    if row.owner == actor.identity or row.identity in actor.artifact_ids:
        return
    referenced, games = referenced_scope(db, row.identity)
    owns_game = any((game := db.get(Record, ('game', game_id))) is not None and game.owner == actor.identity for game_id in games)
    if referenced and (actor.all_games or games.intersection(actor.game_ids) or owns_game):
        return
    raise PermissionError('This artifact is outside the assigned review or production scope')


def require_reference_access(db, actor, body):
    # Prevent scope laundering by attaching a guessed foreign object to a game
    # that the editor can read. The association itself must already be allowed.
    for object_id in artifact_references(body):
        row = db.get(Record, ('artifact', object_id))
        if row is None:
            raise ValueError('Referenced artifact does not exist')
        require_artifact_read(db, actor, row)
