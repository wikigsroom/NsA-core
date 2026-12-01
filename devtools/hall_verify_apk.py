"""Reject stale or mismatched APK contents before installing the hall."""
from __future__ import annotations
import argparse
import hashlib
import json
import re
from pathlib import Path
import sys
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'nxnative/dm/android'))
from slot_identity import verify_compiled_identity
REQUIRED_CLASSES = (
    b'Lorg/nsa/hall/MainActivity;',
    b'Lorg/nsa/hall/data/DeviceCapabilities;',
    b'Lorg/nsa/hall/runtime/GameActivity;',
    b'Lorg/nsa/hall/runtime/GameProcessService;',
    b'Lorg/nsa/hall/transfer/TransferWorker;',
    b'Lorg/nsa/hall/transfer/Installation;',
    b'Lorg/nsa/hall/transfer/TransferJobService;',
    b'Lorg/nsa/hall/transfer/TransferRunner;',
)


def verify_native_inventory(apk, selected, dependencies):
    """Approve framework code by exact digest, separately from game slots."""
    approved = {item['name']: item for item in dependencies}
    selected_names = set(selected)
    if len(approved) != len(dependencies) or selected_names.intersection(approved):
        raise ValueError('Native dependency identities are duplicated or shadowed')
    names = {name for name in apk.namelist() if name.startswith('lib/') and name.endswith('.so')}
    if any(not name.startswith('lib/arm64-v8a/') for name in names):
        raise ValueError('APK contains an unapproved native ABI')
    actual = {name.removeprefix('lib/arm64-v8a/') for name in names}
    if actual != selected_names.union(approved): raise ValueError('APK contains a missing or unselected native library')
    for name, expected in selected.items():
        if hashlib.sha256(apk.read('lib/arm64-v8a/' + name)).hexdigest() != expected:
            raise ValueError('APK selected native library differs from its collected bytes')
    for name, item in approved.items():
        if hashlib.sha256(apk.read('lib/arm64-v8a/' + name)).hexdigest() != item['library_sha256']:
            raise ValueError('APK framework native library differs from the reviewed dependency')
    return dependencies


def verify_asset_inventory(apk, inputs):
    expected = {path.relative_to(inputs / 'assets').as_posix(): path for path in (inputs / 'assets').rglob('*') if path.is_file()}
    actual = {name.removeprefix('assets/') for name in apk.namelist() if name.startswith('assets/') and not name.endswith('/')}
    if actual != set(expected): raise ValueError('APK contains a missing or unselected asset')
    if any(apk.read('assets/' + name) != path.read_bytes() for name, path in expected.items()):
        raise ValueError('APK asset differs from its reviewed input')


def verify(path: Path, inputs: Path | None = None, sdk: Path | None = None, application_id=None, version_code=None, certificate=None, public=False, report=None, catalogue_url=None):
    if public:
        if inputs is None or not all((application_id, version_code, certificate, catalogue_url)): raise ValueError('Public APK verification requires explicit inputs, identity, certificate and catalogue')
        from hall_distribution import validate_inputs
        validate_inputs(inputs, catalogue_url, version_code)
    inputs = inputs or ROOT / 'android/app/src/debug'
    with zipfile.ZipFile(path) as apk:
        if len(apk.namelist()) != len(set(apk.namelist())): raise ValueError('APK contains duplicate entries')
        dex = [apk.read(name) for name in apk.namelist() if name.endswith('.dex')]
        if catalogue_url and not any(catalogue_url.encode('utf-8') in part for part in dex): raise ValueError('APK does not contain the configured catalogue URL')
        missing = [name.decode() for name in REQUIRED_CLASSES if not any(name in part for part in dex)]
        if missing:
            raise ValueError('APK contains stale or missing classes; run a clean build: ' + ', '.join(missing))
        raw = apk.read('assets/runtime-registry.json')
        generated = inputs / 'assets/runtime-registry.json'
        if raw != generated.read_bytes():
            raise ValueError('APK runtime registry differs from the generated registry')
        registry = json.loads(raw)
        if version_code is not None and registry['app_version_code'] != version_code: raise ValueError('APK registry version differs from app version')
        if apk.read('assets/trusted-keys.json') != (inputs / 'assets/trusted-keys.json').read_bytes(): raise ValueError('APK contains unexpected content trust')
        verify_asset_inventory(apk, inputs)
        expected_libraries = {}
        for library_path in (inputs / 'jniLibs/arm64-v8a').glob('*.so'):
            with library_path.open('rb') as incoming:
                expected_libraries[library_path.name] = hashlib.file_digest(incoming, 'sha256').hexdigest()
        dependencies = json.loads((ROOT / 'android/native-dependencies.json').read_text(encoding='utf-8'))
        if dependencies['schema'] != 1 or dependencies['abi'] != 'arm64-v8a': raise ValueError('Unsupported native dependency inventory')
        dependency_records = verify_native_inventory(apk, expected_libraries, dependencies['libraries'])
        if public and any(name in apk.namelist() for name in ('assets/local-ca.pem', 'assets/internal-grant.txt')): raise ValueError('Production APK contains development provisioning')
        for slot in registry['slots']:
            library = apk.read('lib/arm64-v8a/' + slot['library_name'])
            if hashlib.sha256(library).hexdigest() != slot['library_sha256']:
                raise ValueError('APK runtime library does not match its registered digest')
            verify_compiled_identity(library, slot)
        if 'lib/arm64-v8a/libnsa_bootstrap.so' not in apk.namelist():
            raise ValueError('APK is missing the native activity bootstrap')
    metadata = {}
    if sdk is not None:
        tools = max((p for p in (sdk / 'build-tools').iterdir() if p.is_dir()), key=lambda p: tuple(int(n) for n in re.findall(r'\d+', p.name)))
        aapt = tools / ('aapt2.exe' if sys.platform == 'win32' else 'aapt2')
        badging = subprocess.check_output([str(aapt), 'dump', 'badging', str(path)], text=True, encoding='utf-8')
        package = re.search(r"package: name='([^']+)' versionCode='(\d+)' versionName='([^']+)'", badging)
        if not package: raise ValueError('APK package identity could not be read')
        metadata.update(application_id=package[1], version_code=int(package[2]), version_name=package[3])
        if application_id is not None and metadata['application_id'] != application_id: raise ValueError('APK application ID differs')
        if version_code is not None and metadata['version_code'] != version_code: raise ValueError('APK version code differs')
        signer = tools / ('apksigner.bat' if sys.platform == 'win32' else 'apksigner')
        signature = subprocess.check_output([str(signer), 'verify', '--verbose', '--print-certs', str(path)], text=True, encoding='utf-8')
        certificates = re.findall(r'Signer #\d+ certificate SHA-256 digest: ([0-9a-fA-F]{64})', signature)
        if len(certificates) != 1: raise ValueError('Expected one verified APK signer')
        metadata['signing_certificate_sha256'] = certificates[0].lower()
        if certificate and metadata['signing_certificate_sha256'] != certificate.lower(): raise ValueError('APK signing certificate differs from approved certificate')
    elif public or certificate or application_id:
        raise ValueError('Android SDK is required for package/signature verification')
    with path.open('rb') as incoming:
        digest = hashlib.file_digest(incoming, 'sha256').hexdigest()
    print(f'APK contents verified: {len(registry["slots"])} runtime slots; SHA-256 {digest}')
    if metadata: print(json.dumps(metadata, sort_keys=True))
    if report:
        record = {'apk_verification_schema': 1, 'source_revision': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                  'apk_sha256': digest, 'apk_bytes': path.stat().st_size, 'public': public,
                  'runtime_registry_sha256': hashlib.sha256(raw).hexdigest(), 'runtime_slots': registry['slots'],
                  'native_dependencies': dependency_records,
                  'selected_native_sha256': expected_libraries,
                  'catalogue_url': catalogue_url, **metadata}
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    return digest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('apk', type=Path, nargs='?', default=ROOT / 'android/app/build/outputs/apk/debug/app-debug.apk')
    parser.add_argument('--input', type=Path); parser.add_argument('--sdk', type=Path); parser.add_argument('--application-id')
    parser.add_argument('--version-code', type=int); parser.add_argument('--certificate-sha256'); parser.add_argument('--public', action='store_true')
    parser.add_argument('--report', type=Path); parser.add_argument('--catalogue-url')
    args = parser.parse_args()
    verify(args.apk, args.input, args.sdk, args.application_id, args.version_code, args.certificate_sha256, args.public, args.report, args.catalogue_url)
