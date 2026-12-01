"""Render stable delivery IDs and fail closed before publishing a phone APK."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def file_hash(path):
    with path.open('rb') as stream: return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify_evidence(evidence, root, actual, kind=None):
    path = (root / evidence['path']).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file() or file_hash(path) != evidence['sha256']:
        raise ValueError('Missing, changed or external acceptance evidence')
    if kind == 'device' and (evidence.get('kind') != 'physical_device' or evidence.get('apk_sha256') != actual):
        raise ValueError('Host checks cannot replace artifact-bound phone evidence')
    if kind == 'deployment' and evidence.get('kind') != 'actual_deployment': raise ValueError('Preparation is not deployment evidence')

def check_release(ledger, apk: Path, root=ROOT, requirements=None, profile=None):
    excluded = set()
    authoritative_kinds = None
    if profile is not None:
        policy = json.loads((ROOT / 'docs/hall/data/release-profiles.json').read_text(encoding='utf-8'))['profiles'].get(profile)
        target = ledger.get('targets', {}).get(profile)
        if policy is None or target is None or target.get('release_profile') != profile or target.get('scope') != policy['scope']:
            raise ValueError('An explicit reviewed release target is required')
        authoritative_kinds = {item['id']: item['acceptance_kind'] for item in json.loads((ROOT / 'docs/hall/data/delivery-ledger.json').read_text(encoding='utf-8'))['items']}
        if not policy['publishable'] or policy['scope'] != 'public': raise ValueError('Experimental targets cannot use public APK publication')
        actual = file_hash(apk)
        if target.get('apk_sha256') != actual or not re.fullmatch('[0-9a-f]{40}', target.get('source_revision') or ''):
            raise ValueError('Target source and exact APK acceptance remain open')
        with zipfile.ZipFile(apk) as archive: registry = json.loads(archive.read('assets/runtime-registry.json'))
        slots = [entry['runtime_slot_id'] for entry in registry['slots']]
        if len(slots) != len(set(slots)) or set(slots) != set(policy['runtime_slots']) or len(slots) < max(2, policy['minimum_games']):
            raise ValueError('The same public APK must contain the reviewed two-game runtime scope')
        excluded = set(policy['excluded_delivery'])
        if excluded - {'U-044'}: raise ValueError('Release profiles cannot waive generic or G0 delivery gates')
        games = target.get('game_results', {})
        if set(games) != set(policy['games']): raise ValueError('Complete target game inventory is required')
        for slot, game in games.items():
            if game.get('game_id') != policy['games'][slot] or game.get('status') != 'accepted' or game.get('cases') != {case: 'accepted' for case in policy['required_game_cases']} or not game.get('evidence'):
                raise ValueError('Actual per-game launch/input/save/audio/return acceptance is incomplete: ' + slot)
            for evidence in game['evidence']: verify_evidence(evidence, root, actual, 'device')
        requirement_path = (root / target['requirements_path']).resolve()
        if not requirement_path.is_relative_to(root.resolve()): raise ValueError('External target rule inventory')
        requirements = json.loads(requirement_path.read_text(encoding='utf-8'))
        if requirements.get('release_profile') != profile or requirements.get('apk_sha256') != actual or requirements.get('source_revision') != target['source_revision']:
            raise ValueError('Target rule acceptance belongs to another artifact or source')
        ledger = target
    expected = {f'U-{n:03}' for n in range(1, 76)}
    items = ledger['items']
    if len(items) != 75 or {item['id'] for item in items} != expected: raise ValueError('The complete stable delivery inventory is required')
    actual = file_hash(apk)
    if ledger.get('apk_sha256') != actual: raise ValueError('Acceptance belongs to a different APK')
    if any(ledger['constraints'].get(key) != 'accepted' for key in ('physical_acceptance', 'actual_deployment')):
        raise ValueError('Physical and deployment acceptance remain open or user-deferred')
    for item in items:
        if authoritative_kinds is not None and item['acceptance_kind'] != authoritative_kinds[item['id']]:
            raise ValueError('A release target cannot relabel delivery evidence kinds: ' + item['id'])
        if item['id'] in {'U-074', 'U-075'} | excluded: continue  # explicit scoped applicability; no G0 waiver
        if item['status'] != 'accepted' or not item.get('evidence'): raise ValueError('Unaccepted delivery item: ' + item['id'])
        for evidence in item['evidence']:
            verify_evidence(evidence, root, actual, item['acceptance_kind'])
    normative = json.loads((ROOT / 'docs/product/data/requirements.json').read_text(encoding='utf-8'))['requirements']
    requirements = requirements or json.loads((ROOT / 'docs/hall/data/requirement-acceptance.json').read_text(encoding='utf-8'))
    groups = requirements['requirements']
    if len(groups) != 90 or {item['id'] for item in groups} != {item['id'] for item in normative}: raise ValueError('Complete 90-requirement inventory is required')
    by_id = {item['id']: item for item in normative}
    rule_kinds = {rule['id']: rule['acceptance_kind'] for group in json.loads((ROOT / 'docs/hall/data/requirement-acceptance.json').read_text(encoding='utf-8'))['requirements'] for rule in group['rules'] if rule['acceptance_kind'] != 'unclassified'} if profile else None
    if rule_kinds is not None: rule_kinds.update(policy.get('mandatory_rule_kinds', {}))
    for group in groups:
        expected_group = by_id[group['id']]
        if [rule['id'] for rule in group['rules']] != [rule['id'] for rule in expected_group['rules']]: raise ValueError('Per-rule inventory differs: ' + group['id'])
        if expected_group['priority'] != 'P0': continue
        for rule in group['rules']:
            if rule_kinds is not None and rule['id'] in rule_kinds and rule['acceptance_kind'] != rule_kinds[rule['id']]: raise ValueError('A release target cannot relabel rule evidence kinds: ' + rule['id'])
            if rule['status'] != 'accepted' or rule['acceptance_kind'] not in {'source', 'host', 'device', 'deployment'} or not rule.get('evidence'): raise ValueError('P0 rule remains unaccepted: ' + rule['id'])
            for evidence in rule['evidence']:
                verify_evidence(evidence, root, actual, rule['acceptance_kind'])
    return actual


def report(ledger):
    lines = ['# NsA delivery ledger / 交付验收账本', '', '2026-12-01 · Stable U IDs are preserved. Source/host checks do not accept device or deployment cases.', '',
             '本轮用户明确暂缓真机验收与实际部署。未执行内容不得标成通过；历史截图保留旧包身份。', '',
             '| ID | 事项 / Item | 源码状态 / Implementation | 验收类别 / Kind | 验收状态 / Acceptance |', '|---|---|---|---|---|']
    for item in ledger['items']:
        lines.append('| ' + ' | '.join(str(item[key]).replace('|', '\\|').replace('\n', ' ') for key in ('id', 'title', 'implementation', 'acceptance_kind', 'status')) + ' |')
    lines += ['', 'Sources of truth: [delivery-ledger.json](data/delivery-ledger.json) and the complete [90 requirements / 360 rules](data/requirement-acceptance.json). Release requires executed evidence, hashes and the exact APK identity.', '',
              '可选 P1 的五项继续独立列在 JSON 中，不自动改变首版范围。', '']
    lines += ['## Explicit artifact targets / 独立工件范围', '', 'Public originals and internal BotW retain separate evidence; global pending/deferred items above remain visible. No profile waives same-APK two-game G0 or accepts historical phone evidence.', '',
              '| Target | Scope | APK accepted | Device/deployment |', '|---|---|---|---|']
    for name, target in ledger.get('targets', {}).items():
        lines.append('| ' + ' | '.join([name, target['scope'], 'yes' if target.get('apk_sha256') else 'pending', str(target['constraints'].get('physical_acceptance')) + ' / ' + str(target['constraints'].get('actual_deployment'))]) + ' |')
    return '\n'.join(lines)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['report', 'check-release'])
    parser.add_argument('--ledger', type=Path, default=ROOT / 'docs/hall/data/delivery-ledger.json')
    parser.add_argument('--output', type=Path); parser.add_argument('--apk', type=Path)
    parser.add_argument('--profile', choices=['public-originals'])
    args = parser.parse_args(); ledger = json.loads(args.ledger.read_text(encoding='utf-8'))
    if args.command == 'report':
        if args.output: args.output.write_text(report(ledger), encoding='utf-8')
        else: print(report(ledger))
    else:
        try: print('Phone release gates accepted; APK SHA-256 ' + check_release(ledger, args.apk, profile=args.profile))
        except (ValueError, KeyError) as error: print(str(error)); sys.exit(2)
