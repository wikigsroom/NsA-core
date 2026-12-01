"""Publish only the exact protected-CI APK that completed the delivery ledger."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'devtools'))
from hall_acceptance import check_release, file_hash


def prepare(directory, tag):
    if not re.fullmatch(r'v0\.\d+\.\d+', tag): raise ValueError('Use an immutable core release tag')
    apks = list(directory.rglob('app-release.apk'))
    records = list(directory.rglob('apk-verification.json'))
    if len(apks) != 1 or len(records) != 1: raise ValueError('Expected exactly one protected production APK and verification record')
    apk, record = apks[0], json.loads(records[0].read_text(encoding='utf-8'))
    ledger = json.loads((ROOT / 'docs/hall/data/delivery-ledger.json').read_text(encoding='utf-8'))
    digest = check_release(ledger, apk, profile='public-originals')
    target = ledger['targets']['public-originals']
    if record.get('apk_sha256') != digest or record.get('source_revision') != target.get('source_revision') or record.get('public') is not True or record.get('application_id') != 'org.nsa.hall':
        raise ValueError('Protected build, public scope, source and accepted APK must match')
    notes = ROOT / 'docs/releases' / (tag + '.md')
    if not notes.is_file(): raise ValueError('Complete committed version notes are required')
    destination = directory / 'nsa-hall.apk'
    if destination.exists(): raise ValueError('Use a fresh release staging directory')
    shutil.copyfile(apk, destination)
    (directory / 'android-SHA256SUMS.txt').write_text(digest + '  nsa-hall.apk\n', encoding='utf-8')
    (directory / 'android-release-manifest.json').write_text(json.dumps({'release_schema': 1, 'tag': tag, 'release_profile': 'public-originals', 'excluded_delivery': ['U-044'], **record}, indent=2) + '\n', encoding='utf-8')
    body = notes.read_text(encoding='utf-8') + '\n\n## Accepted Android APK / 已验收 Android 安装包\n\n'
    body += f"Android {record['version_name']} (code {record['version_code']}), `org.nsa.hall`. Exact APK SHA-256: `{digest}`.\n\n"
    body += 'This CI-built public-originals artifact completed its scoped device/deployment ledger and same-APK two-game G0. BotW-specific U-044 belongs to the separate experimental target; each public game still requires audio, input, save/reload and return evidence. Install it, choose a supported title, download its resources, then tap Play.\n\n'
    body += '本附件来自已完成真机与部署验收的同一 CI 构建，安装后按发现游戏、下载资源、开始游玩的顺序使用。支持范围以该版本目录和验证记录为准，包含 BotW 在内的实验内容不会因发布自动变成正式支持。\n'
    (directory / 'android-release-notes.md').write_text(body, encoding='utf-8')


def verify(directory):
    manifest = json.loads((directory / 'android-release-manifest.json').read_text(encoding='utf-8'))
    digest = file_hash(directory / 'nsa-hall.apk')
    if digest != manifest['apk_sha256'] or (directory / 'android-SHA256SUMS.txt').read_text(encoding='utf-8').strip() != digest + '  nsa-hall.apk':
        raise ValueError('Published Android bytes do not match accepted CI artifact')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['prepare', 'verify']); parser.add_argument('--directory', type=Path, required=True); parser.add_argument('--tag')
    args = parser.parse_args()
    if args.command == 'prepare': prepare(args.directory, args.tag)
    else: verify(args.directory)
    print('Exact accepted Android release artifact verified.')
