"""Database-materialized immutable pages; only requested summaries enter Python."""
from __future__ import annotations
import json
import time
import uuid
from datetime import datetime, timezone
from sqlalchemy import select, insert, literal, func, or_, update, delete
from sqlalchemy.orm import aliased
from .db import Record, CatalogueEntry, utc_bound, create
from .auth import canonical_roles
from .crypto import canonical, digest


class SnapshotCapacity(Exception):
    pass


def payload_budget(row):
    # Four bytes per character is an upper bound for legacy Unicode payloads.
    # This budgets serialized payload/row allowance, not physical database pages.
    return 4 * (func.length(row.game_payload) + func.length(row.release_payload) + func.length(row.manifest_payload)) + 768


def materialize(db, snapshot_id, actor, query, genre, now, budgets=None):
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
    from .regions import CODE
    region = actor.region if actor.region and CODE.fullmatch(actor.region) else None
    eligible = eligible.where(or_(rights.regions_key == '', rights.regions_key.contains('|' + region + '|', autoescape=True)) if region else rights.regions_key == '')
    if query: eligible = eligible.where(game.search_text.contains(query, autoescape=True))
    if genre: eligible = eligible.where(game.genre == genre)
    latest = eligible.subquery()
    if budgets is not None:
        count, estimated = db.execute(select(func.count(), func.coalesce(func.sum(payload_budget(latest.c)), 0)).where(latest.c.game_rank == 1)).one()
        if count > budgets[0] or estimated > budgets[1]:
            raise SnapshotCapacity('The catalogue snapshot exceeds its configured payload budget')
    selection = select(literal(snapshot_id), func.row_number().over(order_by=(latest.c.created.desc(), latest.c.release_id)) - 1,
                       latest.c.release_id, latest.c.game_payload, latest.c.release_payload, latest.c.manifest_payload,
                       latest.c.release_updated, latest.c.evidence_id).where(latest.c.game_rank == 1)
    db.execute(insert(CatalogueEntry).from_select(['snapshot_id', 'ordinal', 'release_id', 'game_payload', 'release_payload', 'manifest_payload', 'release_updated', 'evidence_id'], selection))
    return db.scalar(select(func.count()).select_from(CatalogueEntry).where(CatalogueEntry.snapshot_id == snapshot_id))


def scope_key(actor, query, genre):
    return digest(canonical({'query': query, 'genre': genre, 'region': actor.region,
                             'scopes': sorted(actor.scopes), 'games': sorted(actor.game_ids),
                             'all_games': actor.all_games}))


def purge_expired_snapshots(db, now, limit=256):
    expired = list(db.scalars(select(Record.identity).where(Record.kind == 'catalogue_snapshot', Record.expires_at <= now).limit(limit)))
    if expired:
        db.execute(delete(CatalogueEntry).where(CatalogueEntry.snapshot_id.in_(expired)))
        db.execute(delete(Record).where(Record.kind == 'catalogue_snapshot', Record.identity.in_(expired), Record.expires_at <= now))


def snapshot_for(db, actor, query, genre, settings):
    now = time.time()
    key = scope_key(actor, query, genre)
    def generation():
        value = db.scalar(select(Record.revision).where(Record.kind == 'catalogue_generation', Record.identity == 'global'))
        if value is None: raise RuntimeError('Catalogue generation is missing; run the additive migration')
        return value
    def existing(version):
        row = db.scalar(select(Record).where(Record.kind == 'catalogue_snapshot', Record.related_key == key,
                            Record.build_key == str(version), Record.expires_at > now).order_by(Record.created.desc()).limit(1))
        return row.data() if row else None
    version = generation()
    cached = existing(version)
    if cached: return cached
    # Serialize creation and budget checks across API processes. Relevant fact
    # mutations advance this same row, so a fresh refresh sees their generation.
    db.execute(update(Record).where(Record.kind == 'catalogue_generation', Record.identity == 'global').values(revision=Record.revision),
               execution_options={'synchronize_session': False})
    db.expire_all()
    version = generation()
    cached = existing(version)
    if cached: return cached
    purge_expired_snapshots(db, now)
    snapshots = db.scalar(select(func.count()).select_from(Record).where(Record.kind == 'catalogue_snapshot'))
    entries, allocated = db.execute(select(func.count(), func.coalesce(func.sum(payload_budget(CatalogueEntry)), 0))).one()
    if snapshots >= 4096 or entries >= settings.snapshot_total_entries or allocated >= settings.snapshot_total_payload_bytes:
        raise SnapshotCapacity('Catalogue snapshot capacity is temporarily exhausted')
    expires = now + 900
    now_utc = utc_bound(datetime.fromtimestamp(now, timezone.utc).isoformat(), '')
    for column in (Record.valid_from, Record.valid_until):
        boundary = db.scalar(select(column).where(Record.kind == 'rights', Record.state == 'approved', column > now_utc, column < '9999').order_by(column).limit(1))
        if boundary:
            expires = min(expires, datetime.fromisoformat(boundary.replace('Z', '+00:00')).timestamp())
    stamp = datetime.fromtimestamp(now, timezone.utc).isoformat().replace('+00:00', 'Z')
    snapshot = {'snapshot_id': 'snapshot-' + uuid.uuid4().hex, 'scope_key': key, 'catalogue_generation': version,
                'expires': int(expires), 'updated_at': stamp, 'storage': 'database-v2'}
    snapshot['count'] = materialize(db, snapshot['snapshot_id'], actor, query, genre, stamp,
                                   (min(settings.snapshot_entry_limit, settings.snapshot_total_entries - entries),
                                    min(settings.snapshot_payload_bytes, settings.snapshot_total_payload_bytes - allocated)))
    create(db, 'catalogue_snapshot', snapshot['snapshot_id'], snapshot, 'scope-' + key[:40], 'active')
    return snapshot


def page_entries(db, snapshot_id, offset, limit):
    return list(db.scalars(select(CatalogueEntry).where(CatalogueEntry.snapshot_id == snapshot_id, CatalogueEntry.ordinal >= offset)
                           .order_by(CatalogueEntry.ordinal).limit(limit)))


def frozen_summary(entry, evaluated_at, utc):
    from .compatibility import admission_metadata
    game, release, manifest = (json.loads(raw) for raw in (entry.game_payload, entry.release_payload, entry.manifest_payload))
    compatibility = {'status': 'unverified', 'reason_code': 'capability_context_required',
                     'evaluated_at': evaluated_at, 'known_limitations': ['Actual gameplay and save/reload are not verified for this device.']}
    return {'game_id': game['game_id'], 'name': game['name'], 'aliases': game.get('aliases', []), 'genre': game['genre'],
            **({'cover_object_id': game['cover_object_id']} if game.get('cover_object_id') else {}), 'release_id': entry.release_id,
            'published_at': release.get('published_at', utc(entry.release_updated)), 'compatibility': compatibility, 'download_bytes': manifest['archive']['bytes'],
            **admission_metadata(manifest)}


def admin_scope(db, actor):
    if actor.all_games or 'admin' in canonical_roles(actor): return literal(True)
    game, release, target = (aliased(Record) for _ in range(3))
    games = select(game.identity).where(game.kind == 'game', or_(game.owner == actor.identity, game.identity.in_(actor.game_ids)))
    releases = select(release.identity).where(release.kind == 'release', release.game_key.in_(games))
    builds = select(release.build_key).where(release.kind == 'release', release.game_key.in_(games))
    def direct(row):
        return or_(row.owner == actor.identity, row.game_key.in_(actor.game_ids), row.game_key.in_(games),
                   (row.kind == 'build') & row.identity.in_(builds), (row.kind == 'evidence') & row.related_key.in_(releases),
                   ((row.kind == 'feedback') & row.related_key.in_(actor.artifact_ids)) if actor.artifact_ids else literal(False),
                   ((row.kind == 'app_update_candidate') & row.build_key.in_(actor.artifact_ids)) if actor.artifact_ids else literal(False))
    targets = select(target.identity).where(target.kind.in_(['game', 'release', 'rights', 'build', 'evidence', 'app_update_candidate']), direct(target))
    return or_(direct(Record), (Record.kind == 'operation') & Record.related_key.in_(targets))
