"""Reproduce ditto's missing UTF-8 bit and verify real document/link preservation."""
import hashlib
import importlib.util
from pathlib import Path
import stat
import struct
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


bundle = module('bundle_archive_builder', 'packaging/build_bundle.py')
release = module('bundle_archive_verifier', 'packaging/release_assets.py')


class BundleArchive(unittest.TestCase):
    def fixture(self, root):
        path = root / 'macos.zip'
        document = 'docs/产品与技术开发基线.html'
        content = '<html>中文文档</html>'.encode('utf-8')
        link = zipfile.ZipInfo('nx2android/_internal/QtCore.framework/Versions/Current')
        link.create_system = 3
        link.external_attr = (stat.S_IFLNK | 0o777) << 16
        with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as target:
            target.writestr('nx2android/' + document, content)
            target.writestr(link, b'A')
        data = bytearray(path.read_bytes())
        with zipfile.ZipFile(path) as source:
            for info in source.infolist():
                flags = struct.unpack_from('<H', data, info.header_offset + 6)[0]
                struct.pack_into('<H', data, info.header_offset + 6, flags & ~0x800)
            central = source.start_dir
        while data[central:central + 4] == b'PK\x01\x02':
            flags = struct.unpack_from('<H', data, central + 8)[0]
            struct.pack_into('<H', data, central + 8, flags & ~0x800)
            n, extra, comment = struct.unpack_from('<HHH', data, central + 28)
            central += 46 + n + extra + comment
        path.write_bytes(data)
        blob = hashlib.sha1(b'blob ' + str(len(content)).encode() + b'\0' + content).hexdigest()
        listing = ('100644 blob ' + blob + '\t' + document).encode() + b'\0'
        return path, document, content, listing

    def test_default_readers_get_chinese_paths_and_unix_links(self):
        with tempfile.TemporaryDirectory() as directory:
            path, name, content, _ = self.fixture(Path(directory))
            with zipfile.ZipFile(path) as source:
                self.assertNotIn('nx2android/' + name, source.namelist())
            bundle.normalize_macos_zip(path)
            with zipfile.ZipFile(path) as source:
                self.assertEqual(source.read('nx2android/' + name), content)
                self.assertTrue(source.getinfo('nx2android/' + name).flag_bits & 0x800)
                link = source.getinfo('nx2android/_internal/QtCore.framework/Versions/Current')
                self.assertTrue(stat.S_ISLNK(link.external_attr >> 16))
                self.assertEqual(source.read(link), b'A')
                self.assertIsNone(source.testzip())

    def test_missing_encoding_and_changed_tagged_media_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path, _, _, listing = self.fixture(Path(directory))
            with patch.object(release.subprocess, 'check_output', return_value=listing):
                with self.assertRaisesRegex(ValueError, 'UTF-8'):
                    release.verify_tracked_documents(path, 'v0.5.2')
                bundle.normalize_macos_zip(path)
                self.assertEqual(release.verify_tracked_documents(path, 'v0.5.2'), 1)
                changed = listing.replace(listing.split()[2], b'0' * 40, 1)
                with patch.object(release.subprocess, 'check_output', return_value=changed):
                    with self.assertRaisesRegex(ValueError, 'differs'):
                        release.verify_tracked_documents(path, 'v0.5.2')
