"""Prepare isolated native Windows development credentials, content and compiled-slot identities."""
from __future__ import annotations
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'services'))
sys.path.insert(0, str(ROOT))
os.environ.setdefault('NSA_MODE', 'development')
os.environ.setdefault('NSA_LOCAL_ROOT', str(ROOT / 'services/local'))
from catalog.app import Platform
from catalog.config import Settings
from catalog.crypto import canonical, digest, token_hash
from catalog.db import Record, create
from catalog.public_games import PUBLIC_GAMES, source_digest
from content_tools.package import package, hash_file, write_json
from nxnative.dm.android.slot_identity import write_identity_header

def initialize():
    platform = Platform(Settings.load())
    local = platform.settings.local_root
    from cryptography import x509
    from cryptography.x509.oid import NameOID
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    certificate, key_path = local / 'local-ca.pem', local / 'tls-key.pem'
    if not certificate.exists():
        key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
        name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'NsA local development')])
        cert = x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(datetime.now(timezone.utc) - timedelta(days=1)).not_valid_after(datetime.now(timezone.utc) + timedelta(days=90)).add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True).add_extension(x509.SubjectAlternativeName([x509.DNSName('localhost'), x509.IPAddress(ipaddress.ip_address('127.0.0.1'))]), critical=False).sign(key, hashes.SHA256())
        key_path.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        certificate.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    android = ROOT / 'android/app/src'
    (android / 'debug/assets').mkdir(parents=True, exist_ok=True)
    shutil.copy2(certificate, android / 'debug/assets/local-ca.pem')
    (android / 'debug/assets/trusted-keys.json').write_bytes(canonical(platform.signer.public_document()))
    credentials_path = local / 'development-credentials.json'
    if not credentials_path.exists():
        credentials = {}
        with platform.sessions() as db:
            for subject, roles in [('local-editor', ['editor', 'builder', 'qa', 'publisher', 'support', 'administrator', 'rights_reviewer']), ('local-reviewer', ['reviewer', 'rights_reviewer', 'viewer'])]:
                token = secrets.token_urlsafe(48)
                create(db, 'dev_admin', token_hash(token), {'subject': subject, 'roles': roles}, state='active')
                credentials[subject] = token
            db.commit()
        credentials_path.write_bytes(canonical(credentials))
    # A single-use invitation is a development provisioning aid, never a release asset.
    invitation = secrets.token_urlsafe(48)
    with platform.sessions() as db:
        import time
        create(db, 'access_grant', token_hash(invitation), {'expires': int(time.time()) + 7 * 86400}, state='active')
        db.commit()
    (android / 'debug/assets/internal-grant.txt').write_text(invitation, encoding='utf-8')
    print('Development TLS, signing trust and separate editor/reviewer credentials prepared. Credential values were not printed.')
    return platform

def profile_digest(directory):
    h = hashlib.sha256()
    for path in sorted(directory.rglob('*')):
        if path.is_file() and '__pycache__' not in path.parts:
            h.update(path.relative_to(directory).as_posix().encode()); h.update(bytes.fromhex(hash_file(path)))
    return h.hexdigest()

def prepare_slots(with_botw=False):
    local = ROOT / 'services/local'; local.mkdir(parents=True, exist_ok=True)
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    originals = []
    for slot_id, game in PUBLIC_GAMES.items():
        sha = source_digest(game['slug'])
        identity = {'runtime_slot_id': slot_id, 'library_name': game['library_name'], 'runtime_api_version': 1, 'core_revision': revision,
                    'profile_digest': sha, 'supported_module_build_ids': [sha], 'shader_chain_id': 'software-rgba-v1',
                    'shader_bundle_versions': [1], 'approved_driver_ids': ['system'], 'settings_schema_version': 1,
                    'touch_pad': False, 'performance_overlay': False, 'live_settings': True, 'cache_observations': True, 'critical_startup_paths': game['critical_startup_paths']}
        write_json(local / (game['slug'] + '-identity.json'), identity)
        generated = ROOT / '.gamedump/Hall/build' / revision / game['slug']; generated.mkdir(parents=True, exist_ok=True)
        write_identity_header(generated / 'hall_identity.h', identity)
        originals.append({'library_path': str(generated / game['library_name']), 'registry': identity})
    write_json(local / 'public-slots.json', {'slots': originals})
    if not with_botw:
        write_json(local / 'slots.json', {'slots': originals})
        print('Two original MIT game slots prepared; no private game inputs were read.')
        return
    profile = ROOT / 'nxnative/dm/games/01007EF00011E000'
    exefs = ROOT / '.gamedump/BOTW/input/01007EF00011E000_build/extract/v1114112/ExeFS'
    module_ids = []
    for name in ('main', 'subsdk0', 'sdk'):
        with (exefs / name).open('rb') as file:
            require_magic = file.read(4)
            if require_magic != b'NSO0': raise ValueError('Expected original NSO module')
            file.seek(0x40); module_ids.append(file.read(32).hex())
    botw = {'runtime_slot_id': 'botw-190-arm64-v1', 'library_name': 'libnsa_botw.so', 'runtime_api_version': 1, 'core_revision': revision,
            'profile_digest': profile_digest(profile), 'supported_module_build_ids': module_ids, 'shader_chain_id': 'nx2a-dmsv-v1',
            'shader_bundle_versions': [1], 'approved_driver_ids': ['turnip26-sysmem-adreno650'], 'settings_schema_version': 1, 'touch_pad': True, 'performance_overlay': True, 'live_settings': True, 'cache_observations': True,
            'runtime_env': {'DM_LANG': 'en-US', 'DM_FPS_TARGET': '30', 'DM_SHARED_FONT_EXT': '${PACKAGE_ROOT}/nintendo_ext.ttf', 'DM_VK_DRIVER': 'libnsa_driver_ad07xx.so', 'DM_VK_NOPREWARM': '1', 'DM_VK_UBWC': '3', 'DM_VK_VALIDATE': '0', 'DM_VK_RP': '0', 'DM_RENDER_SCALE': '0.6'}}
    write_json(local / 'botw-identity.json', botw)
    dependencies = [ROOT / '.gamedump/BOTW/host' / name for name in ('libadrenotools.so', 'libhook_impl.so', 'libmain_hook.so', 'libfile_redirect_hook.so', 'libgsl_alloc_hook.so')]
    driver = ROOT / '.gamedump/BOTW/graphics-debug/turnip26-sysmem/vulkan.ad07xx.so'
    generated = ROOT / '.gamedump/Hall/build' / revision / '2048'
    bundled_driver = generated.parent / 'libnsa_driver_ad07xx.so'; bundled_driver.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(driver, bundled_driver)
    dependencies.append(bundled_driver)
    slot_file = {'slots': [*originals, {'library_path': str(generated.parent / 'botw/libnsa_botw.so'), 'registry': {k: v for k, v in botw.items() if k != 'runtime_env'}, 'dependencies': [str(p) for p in dependencies], 'execution_driver': {'driver_id': botw['approved_driver_ids'][0], 'library_name': botw['runtime_env']['DM_VK_DRIVER']}}]}
    write_json(local / 'slots.json', slot_file)
    print('Two public originals plus the explicit private BotW slot prepared; BotW remains experimental.')

def native_build():
    local = ROOT / 'services/local'
    ndk = ROOT / 'tools/player/toolchains/android-ndk-r27c'
    clang = ndk / 'toolchains/llvm/prebuilt/windows-x86_64/bin/clang.exe'
    slots = json.loads((local / 'slots.json').read_text(encoding='utf-8'))['slots']
    for slot in slots:
        game = PUBLIC_GAMES.get(slot['registry']['runtime_slot_id'])
        if game is None: continue
        output = Path(slot['library_path']); output.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([str(clang), '--target=aarch64-linux-android31', '-O2', '-shared', '-fPIC', '-I' + str(output.parent), str(ROOT / 'android/native-games' / game['slug'] / 'game.c'), '-o', str(output), '-landroid', '-laaudio', '-lm', '-llog', '-Wl,-soname,' + game['library_name'], '-Wl,-z,max-page-size=16384'], check=True)
    if any(item['registry']['library_name'] == 'libnsa_botw.so' for item in slots):
        botw_out = Path(next(item['library_path'] for item in slots if item['registry']['library_name'] == 'libnsa_botw.so')).parent
        subprocess.run([sys.executable, str(ROOT / 'nxnative/dm/android/build.py'), '--game', '01007EF00011E000', '--ndk', str(ndk), '--out', str(botw_out), '--lib', '--hall-identity', str(local / 'botw-identity.json'), '--jobs', '4'], check=True)
    subprocess.run([sys.executable, str(ROOT / 'devtools/hall_native.py'), '--slots', str(local / 'slots.json'), '--ndk', str(ndk)], check=True)

def content_prepare():
    local = ROOT / 'services/local'
    materials = ROOT / '.gamedump/Hall/content'
    mini_source = materials / '2048-input'; (mini_source / 'RomFS').mkdir(parents=True, exist_ok=True)
    (mini_source / 'RomFS/rules.json').write_text('{"board":4,"target":2048,"save_schema":1}', encoding='utf-8')
    selected = json.loads((local / 'slots.json').read_text(encoding='utf-8'))['slots']
    (mini_source / 'RomFS/rules.tsv').write_text('board 4\ntarget 2048\nspawn_four_percent 10\n', encoding='utf-8')
    fifteen_source = materials / 'fifteen-input'; (fifteen_source / 'RomFS').mkdir(parents=True, exist_ok=True)
    (fifteen_source / 'RomFS/levels.txt').write_text('1938659\n6173581\n8432197\n13297639\n', encoding='utf-8')
    inputs = [('nsa-2048', mini_source, '2048-identity.json'), ('nsa-fifteen', fifteen_source, 'fifteen-identity.json')]
    if any(item['registry']['library_name'] == 'libnsa_botw.so' for item in selected):
        inputs.append(('botw', ROOT / '.gamedump/BOTW/output/ZeldaBreathOfTheWild-data', 'botw-identity.json'))
    for game, source, identity_file in inputs:
        profile = json.loads((local / identity_file).read_text(encoding='utf-8'))
        release_id = game + '-local-' + profile['profile_digest'][:12] if game != 'botw' else game + '-local-v1'
        write_json(local / (game + '-content-selection.json'), {'release_id': release_id})
        spec = {'game_id': game, 'release_id': release_id, 'game_version': '1.0' if game != 'botw' else '1.9.0', 'channel': 'official' if game != 'botw' else 'internal', 'required_app_version_code': 4 if game != 'botw' else 1,
                'runtime': {'runtime_api_version': 1, 'runtime_slot_id': profile['runtime_slot_id'], 'profile_digest': profile['profile_digest'], 'module_build_ids': profile['supported_module_build_ids'],
                            'shader_chain_id': profile['shader_chain_id'], 'shader_bundle_version': 1, 'approved_driver_ids': profile['approved_driver_ids']},
                'save': {'compatibility_group': game + '-save-v1', 'compatible_previous_releases': [], 'backup_before_upgrade': True}, 'offline_permitted': True, 'minimum_capability': {'api_level': 31, 'abi': 'arm64-v8a'}}
        destination = materials / game
        if not (destination / (spec['release_id'] + '-manifest.json')).exists(): package(source, destination, spec)
    print('Local content packages prepared without modifying original game data.')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['init', 'identities', 'native-build', 'content'])
    parser.add_argument('--with-botw', action='store_true', help='Explicitly include the existing local private BotW profile')
    args = parser.parse_args()
    if args.with_botw and args.command != 'identities': parser.error('--with-botw only applies to identities')
    if args.command == 'identities': prepare_slots(args.with_botw)
    else: {'init': initialize, 'native-build': native_build, 'content': content_prepare}[args.command]()
