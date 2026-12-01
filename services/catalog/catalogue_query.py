"""Database-materialized immutable pages; only requested summaries enter Python."""
from __future__ import annotations
import json
from sqlalchemy import select, insert, literal, func, or_
from sqlalchemy.orm import aliased
from .db import Record, CatalogueEntry, utc_bound
from .auth import canonical_roles


def materialize(db, snapshot_id, actor, query, genre, now):
    now = utc_bound(now, '')
    release, game, rights, manifest, evidence = (aliased(Record) for _ in range(5))
    verified = (select(evidence.identity).where(evidence.kind == 'evidence', evidence.related_key == release.identity, evidence.visibility == 'verified')
                .order_by(evidence.created.desc(), evidence.identity).limit(1).correlate(release).scalar_subquery())
    eligible = (select(release.identity.label('release_id'), release.created.label('created'), game.payload.label('game_payload'),
                       release.payload.label('release_payload'), manifest.payload.label('manifest_payload'), release.updated.label('release_updated'),
                       verified.label('evidence_id'), func.row_number().over(partition_by=release.game_key, order_by=(release.created.desc(), release.identity)).label('game_rank'))
                .select_from(release).join(game, (game.kind == 'game') & (game.identity == release.game_key))
                .join(rights, (rights.kind == 'rights') & (rights.identity == release.related_key))
                .join(manifest, (manifest.kind == 'manifest') & (manifest.identity == release.identity))
                .where(release.kind == 'release', release.state == 'published', rights.state == 'approved', rights.valid_from <= now, rights.valid_until >= now))
    if 'internal_content' not in actor.scopes: eligible = eligible.where(release.visibility != 'internal')
    if query: eligible = eligible.where(game.search_text.contains(query, autoescape=True))
    if genre: eligible = eligible.where(game.genre == genre)
    latest = eligible.subquery()
    selection = select(literal(snapshot_id), func.row_number().over(order_by=(latest.c.created.desc(), latest.c.release_id)) - 1,
                       latest.c.release_id, latest.c.game_payload, latest.c.release_payload, latest.c.manifest_payload,
                       latest.c.release_updated, latest.c.evidence_id).where(latest.c.game_rank == 1)
    db.execute(insert(CatalogueEntry).from_select(['snapshot_id', 'ordinal', 'release_id', 'game_payload', 'release_payload', 'manifest_payload', 'release_updated', 'evidence_id'], selection))
    return db.scalar(select(func.count()).select_from(CatalogueEntry).where(CatalogueEntry.snapshot_id == snapshot_id))


def page_entries(db, snapshot_id, offset, limit):
    return list(db.scalars(select(CatalogueEntry).where(CatalogueEntry.snapshot_id == snapshot_id, CatalogueEntry.ordinal >= offset)
                           .order_by(CatalogueEntry.ordinal).limit(limit)))


def frozen_summary(entry, evaluated_at, utc):
    game, release, manifest = (json.loads(raw) for raw in (entry.game_payload, entry.release_payload, entry.manifest_payload))
    if manifest['required_app_version_code'] > 1:
        compatibility = {'status': 'app_update_required', 'reason_code': 'app_version', 'evaluated_at': evaluated_at,
                         'required_app_version_code': manifest['required_app_version_code'], 'known_limitations': []}
    else:
        compatibility = {'status': 'verified' if entry.evidence_id else 'experimental', 'reason_code': 'device_evidence' if entry.evidence_id else 'device_not_verified',
                         'evaluated_at': evaluated_at, 'known_limitations': [] if entry.evidence_id else ['Actual gameplay and save/reload are not verified for this device.']}
        if entry.evidence_id: compatibility['evidence_id'] = entry.evidence_id
    return {'game_id': game['game_id'], 'name': game['name'], 'aliases': game.get('aliases', []), 'genre': game['genre'],
            **({'cover_url': game['cover_url']} if game.get('cover_url') else {}), 'release_id': entry.release_id,
            'published_at': release.get('published_at', utc(entry.release_updated)), 'compatibility': compatibility, 'download_bytes': manifest['archive']['bytes']}


def admin_scope(db, actor):
    if actor.all_games or 'admin' in canonical_roles(actor): return literal(True)
    game, release, target = (aliased(Record) for _ in range(3))
    games = select(game.identity).where(game.kind == 'game', or_(game.owner == actor.identity, game.identity.in_(actor.game_ids)))
    releases = select(release.identity).where(release.kind == 'release', release.game_key.in_(games))
    builds = select(release.build_key).where(release.kind == 'release', release.game_key.in_(games))
    def direct(row):
        return or_(row.owner == actor.identity, row.game_key.in_(actor.game_ids), row.game_key.in_(games),
                   (row.kind == 'build') & row.identity.in_(builds), (row.kind == 'evidence') & row.related_key.in_(releases),
                   ((row.kind == 'feedback') & row.related_key.in_(actor.artifact_ids)) if actor.artifact_ids else literal(False))
    targets = select(target.identity).where(target.kind.in_(['game', 'release', 'rights', 'build', 'evidence']), direct(target))
    return or_(direct(Record), (Record.kind == 'operation') & Record.related_key.in_(targets))
