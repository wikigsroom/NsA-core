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
from pathlib import Path
import re
import shutil

SHA = re.compile(r'[0-9a-f]{64}')
SOURCES = {'android-frame-timeline', 'vulkan-display-timing', 'software-buffer-handover'}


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


def frame_metrics(points, window, exclusions, origin):
    def eligible(start, end):
        a, b = (start - origin) / 1e9, (end - origin) / 1e9
        return window[0] <= a < b <= window[1] and not any(a < e['end_seconds'] and b > e['start_seconds'] for e in exclusions)
    durations = [(b - a) / 1e6 for a, b in zip(points, points[1:]) if eligible(a, b)]
    measured = sum(durations) / 1000
    if len(durations) < 120 or measured < 60: raise ValueError('Insufficient continuous presented frames in a frozen window')
    ordered = sorted(durations)
    worst = ordered[-max(1, math.ceil(len(ordered) * .01)):]
    return {'frames': len(durations), 'measured_seconds': measured, 'average_fps': 1000 * len(durations) / sum(durations),
            'frame_p95_ms': ordered[math.ceil(len(ordered) * .95) - 1], 'low1_fps': 1000 / (sum(worst) / len(worst))}


def assemble(plan_path, capture_path, frames_path, logic_path, thermal_path, output):
    document, capture = read_json(plan_path), read_json(capture_path)
    plan = plan_checked(document['plan'])
    if document.get('plan_schema') != 1 or document['plan_sha256'] != digest(canonical(plan)): raise ValueError('Frozen scene plan changed')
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
        if len(observed) < 2 or (observed[-1][0] - observed[0][0]) / 1e9 < 60: raise ValueError('Logic speed requires at least 60 seconds in each frozen window')
        item['game_speed_ratio'] = (observed[-1][1] - observed[0][1]) / ((observed[-1][0]-observed[0][0])/1e9)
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


def main():
    parser=argparse.ArgumentParser(description=__doc__); commands=parser.add_subparsers(dest='command',required=True)
    f=commands.add_parser('freeze');f.add_argument('--input',type=Path,required=True);f.add_argument('--output',type=Path,required=True)
    a=commands.add_parser('assemble')
    for name in ('plan','capture','frames','logic','thermal','output'):a.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    if args.command=='freeze':freeze(read_json(args.input),args.output)
    else:assemble(args.plan,args.capture,args.frames,args.logic,args.thermal,args.output)

if __name__=='__main__':main()
