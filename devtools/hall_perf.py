"""Freeze a scene plan before capture and assemble reproducible performance evidence.

This is an evidence calculator, not a recorder or a device-acceptance authority.
All timestamps in input CSV files use the same monotonic nanosecond clock.
"""
from __future__ import annotations
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import tempfile
import stat

SHA = re.compile(r'[0-9a-f]{64}')
SOURCES = {'android-frame-timeline', 'vulkan-display-timing', 'software-buffer-handover'}


def expected_seconds(window, exclusions):
    return window[1] - window[0] - sum(max(0, min(window[1], e['end_seconds']) - max(window[0], e['start_seconds'])) for e in exclusions)


def require_coverage(measured, expected):
    # A handful of valid samples must not stand in for the rest of a frozen
    # window. Allow only small boundary/sample alignment loss, never cherry-picking.
    if measured + max(1, expected * .01) < expected:
        raise ValueError('Incomplete frozen measurement window; preserve the missing-data failure')


def canonical(value): return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
def digest(raw): return hashlib.sha256(raw).hexdigest()
def timestamp(value):
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if parsed.tzinfo is None: raise ValueError('UTC timestamps must include an offset')
    return parsed.timestamp()


def read_json(path):
    if path.stat().st_size > 1024**2: raise ValueError('Metadata exceeds 1 MiB')
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result: raise ValueError('Duplicate metadata field')
            result[key] = value
        return result
    return json.loads(path.read_text('utf-8'), object_pairs_hook=unique,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Non-finite number')))


def plan_checked(plan):
    required = {'scene_plan_id', 'game_id', 'release_id', 'route', 'target_fps', 'duration_seconds', 'present_source', 'windows', 'loading_exclusions', 'conditions'}
    if set(plan) != required or plan['target_fps'] not in (30, 60) or plan['present_source'] not in SOURCES: raise ValueError('Scene plan fields differ from the supported contract')
    if type(plan['duration_seconds']) is not int or not 1800 <= plan['duration_seconds'] <= 7200 or not 10 <= len(plan['route']) <= 4000: raise ValueError('Freeze a 30–120 minute route before capture')
    if set(plan['windows']) != {'cold', 'hot'}: raise ValueError('Declare both cold and hot windows')
    for name, interval in plan['windows'].items():
        if len(interval) != 2 or not 0 <= interval[0] < interval[1] <= plan['duration_seconds'] or interval[1] - interval[0] < 60: raise ValueError('Each frozen measurement window must contain at least 60 seconds')
    if plan['windows']['cold'][1] > plan['windows']['hot'][0]: raise ValueError('Cold and hot windows cannot overlap')
    if len(plan['loading_exclusions']) > 32: raise ValueError('Too many loading exclusions')
    last = 0
    for item in plan['loading_exclusions']:
        if set(item) != {'start_seconds', 'end_seconds', 'reason'} or not last <= item['start_seconds'] < item['end_seconds'] <= plan['duration_seconds'] or not item['reason']: raise ValueError('Loading exclusions must be sorted and frozen in advance')
        last = item['end_seconds']
    if any(expected_seconds(window, plan['loading_exclusions']) < 60 for window in plan['windows'].values()): raise ValueError('Loading exclusions leave fewer than 60 measurable seconds')
    if not isinstance(plan['conditions'], dict) or set(plan['conditions']) != {'resolution', 'render_scale', 'power_mode', 'ambient_celsius', 'charging', 'cooling'}: raise ValueError('Freeze the measurement conditions')
    return plan


def freeze(plan, output, now=None):
    plan_checked(plan)
    if output.exists(): raise ValueError('Use a new immutable scene plan path')
    document = {'plan_schema': 1, 'frozen_at': now or datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
                'plan_sha256': digest(canonical(plan)), 'plan': plan}
    timestamp(document['frozen_at'])
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x', encoding='utf-8') as stream: json.dump(document, stream, ensure_ascii=False, sort_keys=True, indent=2); stream.write('\n')
    return document


def csv_rows(path, columns):
    if path.stat().st_size > 128 * 1024**2: raise ValueError('Raw CSV exceeds 128 MiB')
    with path.open(newline='', encoding='utf-8') as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != columns: raise ValueError('CSV column contract differs: ' + ','.join(columns))
        for n, row in enumerate(reader):
            if n >= 2_000_000 or None in row or any(v is None or len(v) > 256 for v in row.values()): raise ValueError('Invalid or excessive CSV rows')
            yield row


def finite(value):
    value = float(value)
    if not math.isfinite(value): raise ValueError('Non-finite measurement')
    return value


def import_nvn(source, destination, allow_handover=False):
    """Use explicit Android source tags; legacy relative times are insufficient."""
    if destination.exists(): raise ValueError('Never overwrite a normalized capture')
    if source.stat().st_size > 128 * 1024**2: raise ValueError('Raw TSV exceeds 128 MiB')
    destination.parent.mkdir(parents=True, exist_ok=True)
    pending, previous_frame, previous_ns, count = {}, -1, -1, 0
    temporary = None
    try:
        with tempfile.NamedTemporaryFile('w', newline='', encoding='utf-8', dir=destination.parent, prefix='.frames-', delete=False) as output:
            temporary = Path(output.name)
            writer = csv.writer(output); writer.writerow(['timestamp_ns', 'presented', 'source'])
            with source.open(encoding='utf-8', newline='') as stream:
                for n, line in enumerate(stream):
                    if n >= 2_000_000 or len(line) > 16384: raise ValueError('Excessive raw TSV input')
                    if line.startswith('#') or line.startswith('frame\t'): continue
                    cells = line.rstrip('\r\n').split('\t')
                    if len(cells) != 3: raise ValueError('Invalid raw NVN TSV row')
                    frame, metric, value = cells
                    if metric not in ('@pres_monotonic_ns', '@pres_source'): continue
                    frame = int(frame)
                    if frame <= previous_frame: raise ValueError('Repeated or reversed presentation evidence')
                    item = pending.setdefault(frame, {})
                    if metric in item: raise ValueError('Duplicate presentation measurement')
                    item[metric] = value
                    if len(pending) > 64: raise ValueError('Unpaired presentation source/time records')
                    if len(item) != 2: continue
                    ns, provenance = int(item['@pres_monotonic_ns']), finite(item['@pres_source'])
                    if not 0 < ns <= 2**63 - 1 or ns <= previous_ns or provenance not in (1, 2): raise ValueError('Invalid presentation clock or provenance')
                    if provenance != 2 and not allow_handover: raise ValueError('Hand-over fallback is not actual presentation; use a separate approximate plan')
                    writer.writerow([ns, 1, 'software-buffer-handover' if allow_handover else 'vulkan-display-timing'])
                    previous_frame, previous_ns = frame, ns
                    del pending[frame]; count += 1
            if pending or not count: raise ValueError('No complete presentation samples; legacy TSV cannot establish source')
            output.flush(); os.fsync(output.fileno())
        os.link(temporary, destination)
    finally:
        if temporary is not None: temporary.unlink(missing_ok=True)
    return count


def frame_metrics(points, window, exclusions, origin):
    def eligible(start, end):
        a, b = (start - origin) / 1e9, (end - origin) / 1e9
        return window[0] <= a < b <= window[1] and not any(a < e['end_seconds'] and b > e['start_seconds'] for e in exclusions)
    durations = [(b - a) / 1e6 for a, b in zip(points, points[1:]) if eligible(a, b)]
    measured = sum(durations) / 1000
    if len(durations) < 120 or measured < 60: raise ValueError('Insufficient continuous presented frames in a frozen window')
    expected = expected_seconds(window, exclusions)
    require_coverage(measured, expected)
    ordered = sorted(durations)
    worst = ordered[-max(1, math.ceil(len(ordered) * .01)):]
    return {'frames': len(durations), 'measured_seconds': measured, 'expected_measured_seconds': expected, 'coverage_ratio': measured / expected, 'average_fps': 1000 * len(durations) / sum(durations),
            'frame_p95_ms': ordered[math.ceil(len(ordered) * .95) - 1], 'low1_fps': 1000 / (sum(worst) / len(worst))}


def _assemble_snapshot(plan_path, capture_path, frames_path, logic_path, thermal_path, output):
    document, capture = read_json(plan_path), read_json(capture_path)
    plan = document['plan']
    if document.get('plan_schema') != 1 or document['plan_sha256'] != digest(canonical(plan)): raise ValueError('Frozen scene plan changed')
    plan_checked(plan)
    if timestamp(document['frozen_at']) >= timestamp(capture['started_at']) or timestamp(capture['ended_at']) <= timestamp(capture['started_at']): raise ValueError('The plan must be frozen before capture starts')
    for name in ('app_build_id', 'runtime_registry_sha256', 'driver_digest', 'manifest_sha256', 'profile_digest'):
        if not SHA.fullmatch(capture.get(name, '')): raise ValueError('Missing exact artifact identity: ' + name)
    for name in ('game_id', 'release_id'):
        if capture[name] != plan[name]: raise ValueError('Captured release differs from the frozen plan')
    if type(capture['app_version_code']) is not int or capture['app_version_code'] < 1 or type(capture['process_id']) is not int or capture['process_id'] < 1: raise ValueError('Capture requires app and process identity')
    if capture['present_source'] != plan['present_source'] or capture['conditions'] != plan['conditions']: raise ValueError('Capture source or conditions differ from the frozen plan')
    if not capture.get('runtime_slot_id') or not capture.get('driver_id') or not capture.get('layer_name'): raise ValueError('Capture requires slot, driver and display layer identity')
    origin, end = int(capture['monotonic_start_ns']), int(capture['monotonic_end_ns'])
    duration = (end - origin) / 1e9
    if duration < plan['duration_seconds'] or abs(timestamp(capture['ended_at']) - timestamp(capture['started_at']) - duration) > 5: raise ValueError('Capture did not cover the frozen real-time duration')
    points = []; dropped = 0; previous = -1
    for row in csv_rows(frames_path, ['timestamp_ns', 'presented', 'source']):
        value = int(row['timestamp_ns'])
        if row['source'] != plan['present_source'] or row['presented'] not in ('0', '1') or value <= previous or not origin <= value <= end: raise ValueError('Frame source, ordering or time bounds differ')
        previous = value
        if row['presented'] == '1': points.append(value)
        else: dropped += 1
    logic = []; previous = origin - 1; previous_game = -1.
    for row in csv_rows(logic_path, ['wall_ns', 'game_seconds']):
        wall, game = int(row['wall_ns']), finite(row['game_seconds'])
        if wall <= previous or game < previous_game or not origin <= wall <= end: raise ValueError('Logic observations must advance on the same wall clock')
        logic.append((wall, game)); previous, previous_game = wall, game
    thermal = []; previous = origin - 1
    for row in csv_rows(thermal_path, ['wall_ns', 'status', 'battery_celsius', 'cpu_khz', 'gpu_khz']):
        wall, status = int(row['wall_ns']), int(row['status'])
        if wall <= previous or not origin <= wall <= end or not 0 <= status <= 6 or not -20 <= finite(row['battery_celsius']) <= 80 or min(int(row['cpu_khz']), int(row['gpu_khz'])) < 0: raise ValueError('Invalid raw thermal observation')
        thermal.append({'wall_ns': wall, 'status': status, 'battery_celsius': finite(row['battery_celsius']), 'cpu_khz': int(row['cpu_khz']), 'gpu_khz': int(row['gpu_khz'])}); previous = wall
    if len(thermal) < 2 or thermal[0]['wall_ns'] > origin + 30e9 or thermal[-1]['wall_ns'] < end - 30e9: raise ValueError('Capture both initial and final thermal states')
    metrics = {}
    for name, window in plan['windows'].items():
        item = frame_metrics(points, window, plan['loading_exclusions'], origin)
        observed = [(w, g) for w, g in logic if window[0] <= (w-origin)/1e9 <= window[1]]
        intervals = [(b[0]-a[0], b[1]-a[1]) for a,b in zip(observed,observed[1:])
                     if not any((a[0]-origin)/1e9 < e['end_seconds'] and (b[0]-origin)/1e9 > e['start_seconds'] for e in plan['loading_exclusions'])]
        seconds = sum(w for w,g in intervals) / 1e9
        if seconds < 60: raise ValueError('Logic speed requires at least 60 seconds in each frozen window')
        require_coverage(seconds, expected_seconds(window, plan['loading_exclusions']))
        item['logic_measured_seconds'] = seconds
        item['game_speed_ratio'] = sum(g for w,g in intervals) / seconds
        minimum, p95, low = (27, 50, 20) if plan['target_fps'] == 30 else (54, 25, 40)
        item['thresholds_passed'] = item['average_fps'] >= minimum and item['frame_p95_ms'] <= p95 and item['low1_fps'] >= low and .95 <= item['game_speed_ratio'] <= 1.05
        metrics[name] = item
    performance = all(item['thresholds_passed'] for item in metrics.values()) and max(item['status'] for item in thermal) < 3 and plan['present_source'] != 'software-buffer-handover'
    if output.exists(): raise ValueError('Never overwrite an existing evidence bundle')
    output.mkdir(parents=True)
    inputs = {'frozen-plan.json': plan_path, 'capture.json': capture_path, 'frames.csv': frames_path, 'logic.csv': logic_path, 'thermal.csv': thermal_path}
    artifacts = []
    for name, source in inputs.items():
        target = output/name; shutil.copyfile(source,target)
        with target.open('rb') as stream: h=hashlib.file_digest(stream,'sha256').hexdigest()
        artifacts.append({'path':name,'bytes':str(target.stat().st_size),'sha256':h})
    report = {'report_schema':1,'scene_plan_id':plan['scene_plan_id'],'scene_plan_sha256':document['plan_sha256'],'identity':capture,
              'duration_seconds':duration,'windows':metrics,'thermal':{'initial':thermal[0],'final':thermal[-1],'maximum_status':max(t['status'] for t in thermal)},
              'dropped_observations':dropped,'performance_thresholds_passed':performance,'acceptance':'pending_human_review',
              'formula':{'fps':'interval_count / measured_seconds','p95':'nearest-rank ceil(N*.95)','low1':'1000 / mean(slowest ceil(N*.01) intervals in ms)'},
              'artifacts':artifacts,'limitations':['Manual input, audio/video, save/reload, return and dual-game G0 still require exact-APK evidence.','Declared capture source and trace-to-process attribution require independent reviewer inspection.']}
    (output/'report.json').write_bytes(canonical(report)+b'\n')
    (output/'README.md').write_text('# Performance evidence / 性能证据\n\nStatus / 状态: pending human review / 待人工审核\n\n'+json.dumps(metrics,ensure_ascii=False,indent=2)+'\n\nThe report does not approve a game or APK. 此报告不会自动批准游戏或 APK。\n','utf-8')
    return report


def _snapshot_input(source, target, maximum):
    source = Path(source)
    flags = os.O_RDONLY | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NOFOLLOW', 0)
    if source.is_symlink(): raise ValueError('Evidence inputs must be regular files, not links')
    with os.fdopen(os.open(source, flags), 'rb') as incoming, target.open('xb') as out:
        before = os.fstat(incoming.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size > maximum: raise ValueError('Evidence input exceeds the regular-file budget')
        count = 0
        while block := incoming.read(65536):
            count += len(block)
            if count > maximum or count > before.st_size: raise ValueError('Evidence input changed during snapshot')
            out.write(block)
        out.flush(); os.fsync(out.fileno())
        after = os.fstat(incoming.fileno())
        if source.is_symlink(): raise ValueError('Evidence input changed into a link during snapshot')
        # Windows 3.13 stat/fstat expose different legacy ctime semantics.
        # Compare handle metadata on both sides, retaining inode/size/time checks.
        with os.fdopen(os.open(source, flags), 'rb') as current:
            named = os.fstat(current.fileno())
        identity = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
        if count != before.st_size or identity(before) != identity(after) or identity(after) != identity(named):
            raise ValueError('Evidence input changed during snapshot; stop capture writers and retry')


def assemble(plan_path, capture_path, frames_path, logic_path, thermal_path, output):
    """Freeze first, then validate/calculate/hash the same privately retained bytes."""
    output = Path(output)
    if output.exists(): raise ValueError('Never overwrite an existing evidence bundle')
    output.parent.mkdir(parents=True, exist_ok=True)
    lock = output.with_name(output.name + '.publish-lock')
    # Cooperative publishers for the same destination cannot race each other.
    with lock.open('x') as publication_lock:
        try:
            with tempfile.TemporaryDirectory(prefix='.nsa-perf-', dir=output.parent) as name:
                staging = Path(name)
                assert staging.resolve().parent == output.parent.resolve()
                inputs = staging / 'inputs'; inputs.mkdir()
                sources = [('frozen-plan.json', plan_path, 1024 * 1024), ('capture.json', capture_path, 1024 * 1024),
                           ('frames.csv', frames_path, 256 * 1024 * 1024), ('logic.csv', logic_path, 128 * 1024 * 1024),
                           ('thermal.csv', thermal_path, 128 * 1024 * 1024)]
                for filename, source, maximum in sources: _snapshot_input(source, inputs / filename, maximum)
                bundle = staging / 'bundle'
                report = _assemble_snapshot(*(inputs / filename for filename, _, _ in sources), bundle)
                for path in bundle.iterdir():
                    with path.open('r+b') as stream: stream.flush(); os.fsync(stream.fileno())
                if output.exists(): raise ValueError('Never overwrite an existing evidence bundle')
                os.rename(bundle, output)
                if os.name == 'posix':
                    descriptor = os.open(output.parent, os.O_RDONLY)
                    try: os.fsync(descriptor)
                    finally: os.close(descriptor)
                return report
        finally:
            # Windows does not allow unlinking a still-open publication lock.
            publication_lock.close()
            lock.unlink(missing_ok=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__); commands=parser.add_subparsers(dest='command',required=True)
    f=commands.add_parser('freeze');f.add_argument('--input',type=Path,required=True);f.add_argument('--output',type=Path,required=True)
    n=commands.add_parser('import-nvn');n.add_argument('--input',type=Path,required=True);n.add_argument('--output',type=Path,required=True);n.add_argument('--allow-handover',action='store_true')
    a=commands.add_parser('assemble')
    for name in ('plan','capture','frames','logic','thermal','output'):a.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    if args.command=='freeze':freeze(read_json(args.input),args.output)
    elif args.command=='import-nvn':import_nvn(args.input,args.output,args.allow_handover)
    else:assemble(args.plan,args.capture,args.frames,args.logic,args.thermal,args.output)

if __name__=='__main__':main()
