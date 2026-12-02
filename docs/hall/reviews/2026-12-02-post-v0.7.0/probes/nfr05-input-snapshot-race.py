"""Synthetic source-only probe; never a game/device performance result.

Pause the first archival copy, after assemble has computed the metrics, and let
an independent writer replace a CSV. The production module is not edited.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys
import threading


ROOT = Path(__file__).resolve().parents[5]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("nfr05_hall_perf", ROOT / "devtools/hall_perf.py")
perf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(perf)

WORK = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_suffix("")
WORK.mkdir(exist_ok=False)
conditions = {"resolution": "1280x720", "render_scale": 1, "power_mode": "balanced", "ambient_celsius": 23, "charging": False, "cooling": "none"}
plan = {"scene_plan_id": "synthetic-nfr05-only", "game_id": "synthetic", "release_id": "synthetic-release", "route": "Synthetic constant-rate input for reproducibility only; not physical gameplay.", "target_fps": 30, "duration_seconds": 1800, "present_source": "android-frame-timeline", "windows": {"cold": [0, 120], "hot": [1680, 1800]}, "loading_exclusions": [], "conditions": conditions}
frozen = WORK / "frozen-plan.json"
perf.freeze(plan, frozen, "2026-12-02T00:00:00Z")
capture = {key: "a" * 64 for key in ("app_build_id", "runtime_registry_sha256", "driver_digest", "manifest_sha256", "profile_digest")}
capture.update(game_id="synthetic", release_id="synthetic-release", app_version_code=4, runtime_slot_id="synthetic-slot", driver_id="system", process_id=123, layer_name="synthetic-nfr05-only", present_source=plan["present_source"], conditions=conditions, started_at="2026-12-02T00:00:01Z", ended_at="2026-12-02T00:30:01Z", monotonic_start_ns="0", monotonic_end_ns="1800000000000")
capture_path = WORK / "capture.json"
capture_path.write_text(json.dumps(capture), encoding="utf-8")
frames = WORK / "frames.csv"


def write_frames(fps: int) -> None:
    with frames.open("w", encoding="utf-8", newline="") as stream:
        stream.write("timestamp_ns,presented,source\n")
        for n in range(1800 * fps + 1):
            stream.write(f"{round(n * 1e9 / fps)},1,android-frame-timeline\n")


write_frames(30)
before_hash = hashlib.sha256(frames.read_bytes()).hexdigest()
logic = WORK / "logic.csv"
logic.write_text("wall_ns,game_seconds\n" + "".join(f"{n * 10**9},{n}\n" for n in range(0, 1801, 30)), encoding="utf-8")
thermal = WORK / "thermal.csv"
thermal.write_text("wall_ns,status,battery_celsius,cpu_khz,gpu_khz\n0,0,25,1000000,500000\n1800000000000,1,35,1000000,500000\n", encoding="utf-8")

copy_reached, writer_done = threading.Event(), threading.Event()
writer_failures = []


def external_writer() -> None:
    try:
        if not copy_reached.wait(10):
            raise RuntimeError("Archival copy was not reached")
        write_frames(10)
    except BaseException as exc:
        writer_failures.append(repr(exc))
    finally:
        writer_done.set()


original_copy = perf.shutil.copyfile
intercepted = False


def wait_for_writer_then_copy(source, target, *args, **kwargs):
    global intercepted
    if not intercepted:
        intercepted = True
        copy_reached.set()
        if not writer_done.wait(10):
            raise RuntimeError("Synthetic writer did not finish")
        if writer_failures:
            raise RuntimeError(writer_failures)
    return original_copy(source, target, *args, **kwargs)


writer = threading.Thread(target=external_writer)
writer.start()
perf.shutil.copyfile = wait_for_writer_then_copy
try:
    report = perf.assemble(frozen, capture_path, frames, logic, thermal, WORK / "bundle")
finally:
    perf.shutil.copyfile = original_copy
    writer.join(10)
    if writer.is_alive():
        raise RuntimeError("Synthetic writer remained alive")

bundle = WORK / "bundle"
replay = perf.assemble(bundle / "frozen-plan.json", bundle / "capture.json", bundle / "frames.csv", bundle / "logic.csv", bundle / "thermal.csv", WORK / "replay")
retained = next(item for item in report["artifacts"] if item["path"] == "frames.csv")
retained_hash = hashlib.sha256((bundle / "frames.csv").read_bytes()).hexdigest()
result = {
    "source": "synthetic control only; no game, device, emulator, USB, browser or deployment",
    "method": "An external thread rewrites frames.csv from 30 FPS to 10 FPS after metrics were calculated and before the first archival copy. Only the probe process pauses copyfile; devtools/hall_perf.py is unchanged.",
    "calculated_input_sha256": before_hash,
    "retained_input_sha256": retained_hash,
    "retained_hash_matches_manifest": retained_hash == retained["sha256"],
    "report": {"cold_fps": report["windows"]["cold"]["average_fps"], "hot_fps": report["windows"]["hot"]["average_fps"], "passes": report["performance_thresholds_passed"], "acceptance": report["acceptance"]},
    "replay_retained_inputs": {"cold_fps": replay["windows"]["cold"]["average_fps"], "hot_fps": replay["windows"]["hot"]["average_fps"], "passes": replay["performance_thresholds_passed"], "acceptance": replay["acceptance"]},
}
assert result["retained_hash_matches_manifest"]
assert before_hash != retained_hash
assert result["report"]["passes"] is True
assert result["replay_retained_inputs"]["passes"] is False
assert math.isclose(result["report"]["cold_fps"], 30, rel_tol=1e-12)
assert math.isclose(result["replay_retained_inputs"]["cold_fps"], 10, rel_tol=1e-12)
(WORK / "result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, indent=2))
