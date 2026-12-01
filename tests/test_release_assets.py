"""Public bundle exclusions and byte-integrity checks, using disposable fixtures."""
import importlib.util
import hashlib
import json
from pathlib import Path
import tempfile
import sys
import unittest
from unittest.mock import patch
import zipfile

SPEC = importlib.util.spec_from_file_location('nsa_release_assets', Path(__file__).resolve().parents[1] / 'packaging/release_assets.py')
release = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(release)
DEPENDENCIES = importlib.util.spec_from_file_location('nsa_dependency_inventory', Path(__file__).resolve().parents[1] / 'packaging/dependencies/record.py')
inventory = importlib.util.module_from_spec(DEPENDENCIES)
DEPENDENCIES.loader.exec_module(inventory)


class ReleaseAssetsTest(unittest.TestCase):
    def bundle(self, directory, platform='windows-x64', extra=None, missing=None, version='v0.4.0'):
        files = {'README.md': 'English', 'README.zh-CN.md': '中文', 'docs/README.md': 'index',
                 'docs/README.zh-CN.md': '索引', 'docs/media/README.md': 'captures',
                 'docs/media/botw-gameplay.png': 'fixture', 'docs/media/botw-input.gif': 'fixture',
                 'docs/releases/v0.4.0.md': 'notes', 'LICENSE': 'license', 'VERSION': version,
                 'INSTALL.md': 'install', 'INSTALL.zh-CN.md': '安装',
                 'nxnative/dm/tools/nso.py': 'tracked source', 'nxnative/LICENSE': 'engine license'}
        files['nx2android.exe' if platform.startswith('windows') else 'nx2android'] = 'executable fixture'
        if missing: files.pop(missing)
        files.update(extra or {})
        path = directory / f'nx2android-v0.4.0-{platform}.zip'
        with zipfile.ZipFile(path, 'w') as target:
            for name, text in files.items(): target.writestr('nx2android/' + name, text)
        return path

    def test_private_game_credentials_and_unsafe_paths_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name in ['.gamedump/game/data', 'services/local/key', 'prod.keys', 'internal-grant.txt',
                         'tools/player/cache', 'game.nsp', 'game.apk', 'libnsa_botw.so', '../outside', '/outside']:
                with self.subTest(name=name):
                    with self.assertRaises(ValueError): release.inspect_bundle(self.bundle(root, extra={name: 'private'}), 'v0.4.0')

    def test_both_languages_and_gameplay_are_required(self):
        with tempfile.TemporaryDirectory() as temporary:
            for name in ['README.zh-CN.md', 'docs/README.md', 'docs/media/botw-input.gif']:
                with self.subTest(name=name):
                    with self.assertRaises(ValueError): release.inspect_bundle(self.bundle(Path(temporary), missing=name), 'v0.4.0')

    def test_cached_or_dirty_bundle_version_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            for version in ['v0.3.0', 'v0.4.0-dirty', 'v0.4.0-1-g1234567']:
                with self.subTest(version=version):
                    with self.assertRaises(ValueError): release.inspect_bundle(self.bundle(Path(temporary), version=version), 'v0.4.0')

    def test_uploaded_readback_detects_tampering_and_extra_assets(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            windows = self.bundle(root)
            self.bundle(root, 'macos-arm64')
            with patch.object(release.subprocess, 'check_output', return_value='a' * 40):
                release.prepare(root, 'v0.4.0')
            release.verify_download(root)
            extra = root / 'unlisted.txt'; extra.write_text('extra')
            with self.assertRaises(ValueError): release.verify_download(root)
            extra.unlink()
            windows.write_bytes(windows.read_bytes() + b'changed')
            with self.assertRaises(ValueError): release.verify_download(root)

    def test_modern_bundle_binds_actual_dependencies_sbom_lock_and_source(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); lock_path = 'packaging/dependencies/requirements-windows-py314.lock'; lock = b'example==1.0\n'
            sha = hashlib.sha256(lock).hexdigest()
            inventory = {'schema': 1, 'platform': 'windows-py314', 'lock_path': lock_path, 'lock_sha256': sha, 'source_revision': 'a' * 40,
                         'packages': [{'name': 'example', 'version': '1.0'}]}
            sbom = {'bomFormat': 'CycloneDX', 'specVersion': '1.6', 'components': [{'name': 'example', 'version': '1.0'}],
                    'metadata': {'properties': [{'name': 'nsa:source-revision', 'value': 'a' * 40}, {'name': 'nsa:dependency-lock-sha256', 'value': sha}]}}
            for mutation in [None, 'lock', 'actual-version', 'sbom', 'source']:
                current = json.loads(json.dumps(inventory)); current_sbom = json.loads(json.dumps(sbom))
                if mutation == 'actual-version': current['packages'][0]['version'] = '2.0'
                if mutation == 'sbom': current_sbom['components'][0]['version'] = '2.0'
                if mutation == 'source': current['source_revision'] = 'b' * 40
                extra = {'docs/releases/v0.6.0.md': 'fixture', 'DEPENDENCIES.json': json.dumps(current), 'DEPENDENCIES.txt': 'example==1.0\n',
                         'SBOM.cdx.json': json.dumps(current_sbom), lock_path: 'example==2.0\n' if mutation == 'lock' else lock.decode(), 'requirements.txt': 'example==1.0\n'}
                path = self.bundle(root, extra=extra, version='v0.6.0').rename(root / 'nx2android-v0.6.0-windows-x64.zip')
                if mutation is None: release.inspect_bundle(path, 'v0.6.0', 'a' * 40)
                else:
                    with self.assertRaises(ValueError): release.inspect_bundle(path, 'v0.6.0', 'a' * 40)
                path.unlink()

    @unittest.skipUnless((sys.platform, sys.version_info[:2]) in [('win32', (3, 14)), ('darwin', (3, 13))], 'actual reviewed desktop build platform is required')
    def test_actual_inventory_writer_round_trips_through_public_bundle_validation(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            target = 'windows-py314' if sys.platform == 'win32' else 'macos-py313'
            platform = 'windows-x64' if sys.platform == 'win32' else 'macos-x64'
            lock_path = 'packaging/dependencies/requirements-' + target + '.lock'
            lock = root / lock_path; lock.parent.mkdir(parents=True); lock.write_bytes(b'example==1.0\n')
            produced = root / 'produced'; produced.mkdir()
            with patch.object(inventory.importlib.metadata, 'version', return_value='1.0'), patch.object(inventory.subprocess, 'check_output', return_value='a' * 40):
                inventory.inventory(produced, root)
            self.assertEqual((produced / 'DEPENDENCIES.txt').read_bytes(), b'example==1.0\n')
            extra = {path.name: path.read_bytes() for path in produced.iterdir()}
            extra.update({lock_path: lock.read_bytes(), 'requirements.txt': 'example==1.0\n', 'docs/releases/v0.6.1.md': 'fixture'})
            archive = self.bundle(root, platform=platform, version='v0.6.1', extra=extra).rename(root / ('nx2android-v0.6.1-' + platform + '.zip'))
            release.inspect_bundle(archive, 'v0.6.1', 'a' * 40)


if __name__ == '__main__': unittest.main()
