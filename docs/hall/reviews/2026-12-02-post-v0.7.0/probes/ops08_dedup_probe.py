"""Small native, in-memory probe of the actual service accept() function.

No server, browser, Android device or external endpoint is started. The Android
event identity construction is reproduced from UsageObservations.kt:42,49-52;
the Android code itself is not executed. All persistent probe output stays here.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "services"))

from sqlalchemy import func, select
from catalog.auth import Actor
from catalog.db import Base, OperationalCounter, Record, connect, create
from catalog.metrics import accept


def main():
    engine, sessions = connect("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    actor = Actor("synthetic-installation", set(), set(), True)
    platform = SimpleNamespace(
        settings=SimpleNamespace(secret=b"isolated-benign-ops08-probe"),
        visible=lambda *_: True,
        held_grant=lambda *_: False,
    )
    with sessions.begin() as db:
        create(db, "release", "synthetic-release", {"game_id": "synthetic-game"}, state="published")

    attempt = "synthetic-task:1:0"
    when = datetime.now(timezone.utc)

    def event(category, outcome, occurred):
        identity = hashlib.sha256(f"usage-v1:{attempt}:{category}:{outcome}:".encode()).hexdigest()[:32]
        return {
            "event_id": identity,
            "attempt_id": hashlib.sha256(attempt.encode()).hexdigest()[:32],
            "game_id": "synthetic-game",
            "release_id": "synthetic-release",
            "category": category,
            "outcome": outcome,
            "app_version_code": 4,
            "app_build_id": "a" * 64,
            "device_bucket": "31-32:adreno:6to8:4k",
            "occurred_at": occurred.isoformat().replace("+00:00", "Z"),
        }

    def submit(events):
        with sessions.begin() as db:
            return accept(platform, db, actor, {"consent": True, "consent_version": "usage-v1", "events": events})

    def counts():
        with sessions() as db:
            return {
                "raw_observations": db.scalar(select(func.count()).select_from(Record).where(Record.kind == "observation")),
                "counter_total": db.scalar(select(func.sum(OperationalCounter.count))) or 0,
            }

    original = event("transfer", "started", when)
    replayed = event("transfer", "started", when + timedelta(seconds=1))
    fresh = event("hash", "succeeded", when + timedelta(seconds=2))
    first = submit([original])
    identical_replay = submit([original])
    before = counts()
    try:
        # A fresh event before the conflicting event proves rollback of the batch.
        submit([fresh, replayed])
    except ValueError as error:
        rejection = {"type": type(error).__name__, "message": str(error)}
    else:
        raise AssertionError("Expected changed-body replay rejection")
    after = counts()
    fresh_alone = submit([fresh])
    result = {
        "source_revision": "138ec6abf22c541649f1af2a0102c1f5a7e4bcd0",
        "product_source_revision": "2cd581af9156dd66da65caad1b9d604884c65725",
        "scope": "actual catalog.metrics.accept with in-memory SQLite and an intentionally visible synthetic release",
        "android_executed": False,
        "http_executed": False,
        "network_used": False,
        "first": first,
        "identical_replay": identical_replay,
        "same_event_id": original["event_id"] == replayed["event_id"],
        "changed_field": "occurred_at",
        "changed_body_rejection": rejection,
        "before_poisoned_batch": before,
        "after_poisoned_batch": after,
        "fresh_event_without_poison": fresh_alone,
    }
    assert first["accepted"] == 1 and identical_replay["duplicates"] == 1
    assert before == after == {"raw_observations": 1, "counter_total": 1}
    assert fresh_alone["accepted"] == 1
    output = Path(__file__).with_suffix(".json")
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    engine.dispose()
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
