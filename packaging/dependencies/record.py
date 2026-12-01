"""Record actual installed bundle dependencies and the matching reviewed lock."""
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def inventory(destination, root=ROOT):
    target = {('win32', (3, 14)): 'windows-py314', ('darwin', (3, 13)): 'macos-py313'}.get((sys.platform, sys.version_info[:2]))
    if target is None: raise ValueError('Bundle builds require a reviewed platform/Python dependency lock')
    lock = root / 'packaging/dependencies' / ('requirements-' + target + '.lock')
    pins = re.findall(r'^([A-Za-z0-9_.-]+)==([^\s\\]+)', lock.read_text('utf-8'), re.MULTILINE)
    if not pins: raise ValueError('Empty bundle dependency lock')
    components = []
    for name, version in pins:
        actual = importlib.metadata.version(name)
        if actual != version: raise ValueError('Installed dependency differs from lock: ' + name)
        normalized = re.sub(r'[-_.]+', '-', name).lower()
        components.append({'type': 'library', 'name': name, 'version': actual, 'purl': f'pkg:pypi/{normalized}@{actual}'})
    record = {'schema': 1, 'platform': target, 'python': platform.python_version(),
              'source_revision': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip(),
              'lock_path': lock.relative_to(root).as_posix(), 'lock_sha256': hashlib.sha256(lock.read_bytes()).hexdigest(),
              'packages': [{'name': c['name'], 'version': c['version']} for c in components]}
    destination = Path(destination)
    (destination / 'DEPENDENCIES.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8', newline='\n')
    (destination / 'DEPENDENCIES.txt').write_text(''.join(f'{name}=={version}\n' for name, version in pins), encoding='utf-8', newline='\n')
    (destination / 'SBOM.cdx.json').write_text(json.dumps({'bomFormat': 'CycloneDX', 'specVersion': '1.6', 'version': 1,
        'metadata': {'properties': [{'name': 'nsa:dependency-lock-sha256', 'value': record['lock_sha256']},
                                    {'name': 'nsa:source-revision', 'value': record['source_revision']}]},
        'components': components}, indent=2) + '\n', encoding='utf-8', newline='\n')
    return record
