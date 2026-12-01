"""Render stable delivery IDs and fail closed before publishing a phone APK."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def file_hash(path):
    with path.open('rb') as stream: return hashlib.file_digest(stream, 'sha256').hexdigest()


def check_release(ledger, apk: Path, root=ROOT, requirements=None):
    expected = {f'U-{n:03}' for n in range(1, 76)}
    items = ledger['items']
    if len(items) != 75 or {item['id'] for item in items} != expected: raise ValueError('The complete stable delivery inventory is required')
    actual = file_hash(apk)
    if ledger.get('apk_sha256') != actual: raise ValueError('Acceptance belongs to a different APK')
    if any(ledger['constraints'].get(key) != 'accepted' for key in ('physical_acceptance', 'actual_deployment')):
        raise ValueError('Physical and deployment acceptance remain open or user-deferred')
    for item in items:
        if item['id'] in {'U-074', 'U-075'}: continue  # publication/read-back happen after this gate
        if item['status'] != 'accepted' or not item.get('evidence'): raise ValueError('Unaccepted delivery item: ' + item['id'])
        for evidence in item['evidence']:
            path = (root / evidence['path']).resolve()
            if not path.is_relative_to(root.resolve()) or not path.is_file() or file_hash(path) != evidence['sha256']:
                raise ValueError('Missing, changed or external acceptance evidence: ' + item['id'])
            if item['acceptance_kind'] == 'device' and (evidence.get('kind') != 'physical_device' or evidence.get('apk_sha256') != actual):
                raise ValueError('Host checks cannot replace artifact-bound phone evidence: ' + item['id'])
            if item['acceptance_kind'] == 'deployment' and evidence.get('kind') != 'actual_deployment':
                raise ValueError('A preparation script is not a deployment observation: ' + item['id'])
    normative = json.loads((ROOT / 'docs/product/data/requirements.json').read_text(encoding='utf-8'))['requirements']
    requirements = requirements or json.loads((ROOT / 'docs/hall/data/requirement-acceptance.json').read_text(encoding='utf-8'))
    groups = requirements['requirements']
    if len(groups) != 90 or {item['id'] for item in groups} != {item['id'] for item in normative}: raise ValueError('Complete 90-requirement inventory is required')
    by_id = {item['id']: item for item in normative}
    for group in groups:
        expected_group = by_id[group['id']]
        if [rule['id'] for rule in group['rules']] != [rule['id'] for rule in expected_group['rules']]: raise ValueError('Per-rule inventory differs: ' + group['id'])
        if expected_group['priority'] != 'P0': continue
        for rule in group['rules']:
            if rule['status'] != 'accepted' or rule['acceptance_kind'] not in {'source', 'host', 'device', 'deployment'} or not rule.get('evidence'): raise ValueError('P0 rule remains unaccepted: ' + rule['id'])
            for evidence in rule['evidence']:
                path = (root / evidence['path']).resolve()
                if not path.is_relative_to(root.resolve()) or not path.is_file() or file_hash(path) != evidence['sha256']: raise ValueError('Changed rule evidence: ' + rule['id'])
                if rule['acceptance_kind'] == 'device' and (evidence.get('kind') != 'physical_device' or evidence.get('apk_sha256') != actual): raise ValueError('Rule is not bound to the accepted phone APK: ' + rule['id'])
                if rule['acceptance_kind'] == 'deployment' and evidence.get('kind') != 'actual_deployment': raise ValueError('Rule has no actual deployment evidence: ' + rule['id'])
    return actual


def report(ledger):
    lines = ['# NsA delivery ledger / 交付验收账本', '', '2026-12-01 · Stable U IDs are preserved. Source/host checks do not accept device or deployment cases.', '',
             '本轮用户明确暂缓真机验收与实际部署。未执行内容不得标成通过；历史截图保留旧包身份。', '',
             '| ID | 事项 / Item | 源码状态 / Implementation | 验收类别 / Kind | 验收状态 / Acceptance |', '|---|---|---|---|---|']
    for item in ledger['items']:
        lines.append('| ' + ' | '.join(str(item[key]).replace('|', '\\|').replace('\n', ' ') for key in ('id', 'title', 'implementation', 'acceptance_kind', 'status')) + ' |')
    lines += ['', 'Sources of truth: [delivery-ledger.json](data/delivery-ledger.json) and the complete [90 requirements / 360 rules](data/requirement-acceptance.json). Release requires executed evidence, hashes and the exact APK identity.', '',
              '可选 P1 的五项继续独立列在 JSON 中，不自动改变首版范围。', '']
    return '\n'.join(lines)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['report', 'check-release'])
    parser.add_argument('--ledger', type=Path, default=ROOT / 'docs/hall/data/delivery-ledger.json')
    parser.add_argument('--output', type=Path); parser.add_argument('--apk', type=Path)
    args = parser.parse_args(); ledger = json.loads(args.ledger.read_text(encoding='utf-8'))
    if args.command == 'report':
        if args.output: args.output.write_text(report(ledger), encoding='utf-8')
        else: print(report(ledger))
    else:
        try: print('Phone release gates accepted; APK SHA-256 ' + check_release(ledger, args.apk))
        except (ValueError, KeyError) as error: print(str(error)); sys.exit(2)
