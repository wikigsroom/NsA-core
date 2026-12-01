"""Isolated public Android inputs. Never copy the generated debug source tree."""
from __future__ import annotations
import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'services'))
sys.path.insert(0, str(ROOT / 'nxnative/dm/android'))
from catalog.config import https_endpoint
from catalog.contracts import strict_json, validate as validate_contract
from catalog.public_games import PUBLIC_GAMES, source_inventory, source_digest
from slot_identity import verify_compiled_identity
from devtools.hall_notices import bundle as notice_bundle


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def validate_inputs(root: Path, endpoint: str, version: int):
    https_endpoint(endpoint, 'Android catalogue', production=True)
    root = root.resolve()
    provenance = strict_json((root / 'distribution.json').read_bytes())
    if provenance.get('scope') != 'public' or provenance.get('channel') != 'official':
        raise ValueError('Production inputs require explicitly reviewed public scope and official channel')
    registry_file, trust_file = root / 'assets/runtime-registry.json', root / 'assets/trusted-keys.json'
    registry, trust = strict_json(registry_file.read_bytes()), strict_json(trust_file.read_bytes())
    validate_contract(registry, 'runtime-registry.schema.json')
    if registry['app_version_code'] != version or provenance['app_version_code'] != version:
        raise ValueError('Android version, registry and public provenance differ')
    if digest(trust_file) != provenance['trusted_keys_sha256'] or digest(registry_file) != provenance['registry_sha256']:
        raise ValueError('Public trust/registry changed after review')
    keys = trust.get('keys', [])
    if not keys or len({k['key_id'] for k in keys}) != len(keys): raise ValueError('Explicit unique production trust is required')
    from cryptography.hazmat.primitives.serialization import load_der_public_key
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    for key in keys:
        if key['key_id'].lower().startswith(('local', 'dev', 'test')): raise ValueError('Development signing trust cannot enter a production APK')
        if not isinstance(load_der_public_key(base64.b64decode(key['public_key_base64'], validate=True)), Ed25519PublicKey): raise ValueError('Ed25519 trust is required')
    if not {'release', 'policy', 'app_update'}.issubset({p for k in keys for p in k['purposes']}):
        raise ValueError('Production trust must cover release, policy and app updates')
    development = ROOT / 'android/app/src/debug/assets/trusted-keys.json'
    if development.exists():
        dev_keys = {key['public_key_base64'] for key in strict_json(development.read_bytes())['keys']}
        if dev_keys.intersection(key['public_key_base64'] for key in keys): raise ValueError('Production and development content keys must differ')
    # Only reviewed original sources are eligible; no downloaded native slots.
    selected = {item['runtime_slot_id'] for item in registry['slots']}
    if selected != set(PUBLIC_GAMES) or selected != set(provenance['allowed_runtime_slots']):
        raise ValueError('Public runtime scope is not approved for this distribution')
    if provenance.get('source_inventory') != source_inventory(): raise ValueError('Public source/license inventory differs')
    expected = {'assets/runtime-registry.json', 'assets/trusted-keys.json', 'distribution.json'}
    libraries = provenance['libraries']
    for relative, raw in notice_bundle({Path(item['path']).name: item['sha256'] for item in libraries}).items():
        path = root / 'assets' / relative
        if path.read_bytes() != raw: raise ValueError('Offline notices differ from reviewed runtime dependencies')
        expected.add('assets/' + relative)
    if len(libraries) != len({item['path'] for item in libraries}): raise ValueError('Duplicate public library record')
    for item in libraries:
        relative = item['path']
        if relative not in {'jniLibs/arm64-v8a/libnsa_bootstrap.so', *('jniLibs/arm64-v8a/' + game['library_name'] for game in PUBLIC_GAMES.values())} or item.get('license') != 'MIT':
            raise ValueError('Unexpected or unlicensed public native input')
        path = root / relative
        if digest(path) != item['sha256']: raise ValueError('Public native bytes differ from reviewed provenance')
        expected.add(relative)
    if {item['path'] for item in libraries} != {'jniLibs/arm64-v8a/libnsa_bootstrap.so', *('jniLibs/arm64-v8a/' + game['library_name'] for game in PUBLIC_GAMES.values())}:
        raise ValueError('The public bootstrap and selected runtime must both be recorded')
    for item in registry['slots']:
        game = PUBLIC_GAMES[item['runtime_slot_id']]
        if item['profile_digest'] != source_digest(game['slug']) or item['supported_module_build_ids'] != [source_digest(game['slug'])]: raise ValueError('Public runtime source identity differs')
        library = root / 'jniLibs/arm64-v8a' / item['library_name']
        if digest(library) != item['library_sha256']: raise ValueError('Public runtime digest differs')
        verify_compiled_identity(library.read_bytes(), item)
    actual = set()
    for path in root.rglob('*'):
        if path.is_symlink(): raise ValueError('Public input symlinks are not accepted')
        if path.is_file(): actual.add(path.relative_to(root).as_posix())
    if actual != expected: raise ValueError('Public inputs contain missing or unreviewed files')
    return provenance


def prepare(root: Path, slots: Path, trust: Path, ndk: Path):
    root = root.resolve()
    if not root.is_relative_to((ROOT / '.gamedump/Hall/distribution').resolve()):
        raise ValueError('Keep distribution staging below .gamedump/Hall/distribution')
    if root.exists(): raise ValueError('Use a new immutable distribution directory')
    chosen = strict_json(slots.read_bytes())['slots']
    if {item['registry']['runtime_slot_id'] for item in chosen} != set(PUBLIC_GAMES):
        raise ValueError('Select both original public runtimes; private slots cannot be staged')
    root.mkdir(parents=True)
    subprocess.run([sys.executable, str(ROOT / 'devtools/hall_native.py'), '--slots', str(slots), '--ndk', str(ndk), '--output-root', str(root)], check=True)
    (root / 'assets/trusted-keys.json').write_bytes(trust.read_bytes())
    registry = strict_json((root / 'assets/runtime-registry.json').read_bytes())
    provenance = {'distribution_schema': 1, 'scope': 'public', 'channel': 'official', 'app_version_code': registry['app_version_code'],
                  'source_revision': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                  'allowed_runtime_slots': sorted(PUBLIC_GAMES), 'source_inventory': source_inventory(), 'trusted_keys_sha256': digest(root / 'assets/trusted-keys.json'),
                  'registry_sha256': digest(root / 'assets/runtime-registry.json'),
                  'libraries': [{'path': path.relative_to(root).as_posix(), 'sha256': digest(path), 'license': 'MIT'} for path in sorted((root / 'jniLibs').rglob('*.so'))]}
    (root / 'distribution.json').write_text(json.dumps(provenance, indent=2) + '\n', encoding='utf-8')
    return provenance


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    check = commands.add_parser('validate')
    check.add_argument('--input', type=Path, required=True); check.add_argument('--endpoint', required=True); check.add_argument('--version-code', type=int, required=True)
    stage = commands.add_parser('prepare')
    stage.add_argument('--input', type=Path, required=True); stage.add_argument('--slots', type=Path, required=True); stage.add_argument('--trust', type=Path, required=True)
    stage.add_argument('--ndk', type=Path, default=ROOT / 'tools/player/toolchains/android-ndk-r27c')
    args = parser.parse_args()
    if args.command == 'validate': validate_inputs(args.input, args.endpoint, args.version_code)
    else: prepare(args.input, args.slots, args.trust, args.ndk)
    print('Public Android input boundaries verified; no device/deployment acceptance is implied.')
