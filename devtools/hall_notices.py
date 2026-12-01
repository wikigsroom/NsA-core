"""Deterministic offline notices from an explicitly reviewed dependency catalogue."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / 'android/notices/catalog.json'


def sha(raw): return hashlib.sha256(raw).hexdigest()


def coordinates(lock=None, configuration='releaseRuntimeClasspath'):
    lock = lock or ROOT / 'android/app/gradle.lockfile'
    result = set()
    for line in lock.read_text('utf-8').splitlines():
        if '=' not in line or line.startswith(('#', 'empty=')): continue
        coordinate, configurations = line.split('=', 1)
        if configuration in configurations.split(','): result.add(coordinate)
    if not result: raise ValueError('The resolved runtime dependency lock is missing')
    return result


def bundle(libraries, *, lock=None, catalogue=None):
    catalogue = catalogue or CATALOG
    raw = catalogue.read_bytes(); catalog = json.loads(raw)
    components, texts = [], {}
    def include(reference):
        path = reference['path']
        if not path.startswith('texts/') or '..' in path.split('/'): raise ValueError('Unsafe notice path')
        data = (catalogue.parent / path).read_bytes()
        data.decode('utf-8')
        if len(data) > 1024**2 or sha(data) != reference['sha256']: raise ValueError('Reviewed license text changed')
        texts['notices/' + path] = data
        return {'path': path, 'sha256': sha(data), 'source': reference['source']}
    for coordinate in sorted(coordinates(lock)):
        item = catalog['maven'].get(coordinate)
        if item is None: raise ValueError('Review an offline license entry for the new runtime dependency: ' + coordinate)
        references = [catalog['licenses'][item['license_id']], *item['notices']]
        components.append({'name': coordinate, 'kind': 'maven', 'source': item['source'],
                           'license_ids': [item['license_id']], 'texts': [include(r) for r in references]})
    for name, digest in sorted(libraries.items()):
        ids = catalog['native'].get(name)
        if ids is None: raise ValueError('Unknown native dependency requires an offline attribution: ' + name)
        pin = catalog.get('native_pins', {}).get(name)
        if pin and pin['sha256'] != digest: raise ValueError('External native provenance changed; review its matching license inventory')
        components.append({'name': name, 'kind': 'native', 'sha256': digest, 'license_ids': ids,
                           **({'provenance': pin} if pin else {}),
                           'texts': [include(catalog['licenses'][key]) for key in ids]})
    index = {'notice_schema': 1, 'catalogue_sha256': sha(raw),
             'runtime_lock_sha256': sha((lock or ROOT / 'android/app/gradle.lockfile').read_bytes()),
             'components': components}
    texts['notices/index.json'] = (json.dumps(index, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode()
    return texts


def generate(assets, libraries):
    expected = bundle(libraries)
    # Only generated notices are owned by this helper. Never touch trust or slots.
    root = assets / 'notices'
    if root.exists():
        import shutil
        shutil.rmtree(root)
    for relative, raw in expected.items():
        path = assets / relative; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(raw)
    return expected


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True, help='Generated variant root containing jniLibs and assets')
    args = parser.parse_args()
    libraries = {p.name: sha(p.read_bytes()) for p in (args.input / 'jniLibs/arm64-v8a').glob('*.so')}
    if not libraries: raise ValueError('No native runtime inputs selected')
    generate(args.input / 'assets', libraries)
