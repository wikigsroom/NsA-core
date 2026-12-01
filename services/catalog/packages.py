"""Streaming, bounded package validation used by publication workers and local tools."""
from __future__ import annotations
import hashlib
import stat
import zipfile
from pathlib import Path
from contextlib import ExitStack
from .contracts import validate
from .package_rules import safe_path, count
from .index_store import IndexStore
from .zip_budget import preflight_zip

def verify_archive(path, manifest, index, chunk_index, checkpoint=lambda: None):
    validate(manifest, 'release-manifest.schema.json')
    with ExitStack() as stack:
        index = index if isinstance(index, IndexStore) else stack.enter_context(IndexStore.from_data(index, 'files', Path(path).parent))
        chunks = chunk_index if isinstance(chunk_index, IndexStore) else stack.enter_context(IndexStore.from_data(chunk_index, 'chunks', Path(path).parent))
        declared = count(manifest['unpacked_bytes'])
        if index.rows != manifest['file_count'] or index.total != declared or index['release_id'] != manifest['release_id']:
            raise ValueError('File index and manifest summaries differ')
        if chunks['object_id'] != manifest['archive']['object_id'] or chunks['bytes'] != manifest['archive']['bytes']:
            raise ValueError('Chunk index and archive identities differ')
        preflight_zip(path, index.rows)
        total = 0; index.reset_seen()
        with zipfile.ZipFile(path) as archive:
            if len(archive.infolist()) != index.rows: raise ValueError('Archive entry count differs')
            for item in archive.infolist():
                checkpoint(); name = safe_path(item.filename); mode = item.external_attr >> 16
                if item.flag_bits & 1 or stat.S_ISLNK(mode) or (stat.S_IFMT(mode) and not stat.S_ISREG(mode)):
                    raise ValueError('Encrypted, linked or special archive entry')
                if item.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED): raise ValueError('Unsupported ZIP compression')
                target = index.find(name)
                if not target or item.file_size != target[0]: raise ValueError('File size differs from signed index')
                index.mark_seen(name); h, size = hashlib.sha256(), 0
                with archive.open(item) as stream:
                    while data := stream.read(1024 * 1024):
                        checkpoint(); size += len(data)
                        if size > target[0] or total + size > declared: raise ValueError('Expanded file exceeds signed budget')
                        h.update(data)
                if h.hexdigest() != target[1] or size != target[0]: raise ValueError('File hash differs')
                total += size
        if total != declared or not index.complete_seen(): raise ValueError('Expanded archive differs from index')
        archive_sha = hashlib.sha256()
        with open(path, 'rb') as stream:
            for chunk in chunks.entries():
                remaining, h = count(chunk['length_bytes']), hashlib.sha256()
                while remaining:
                    checkpoint(); data = stream.read(min(1024 * 1024, remaining))
                    if not data: raise ValueError('Truncated archive chunk')
                    remaining -= len(data); h.update(data); archive_sha.update(data)
                if h.hexdigest() != chunk['sha256']: raise ValueError('Archive chunk differs')
            if stream.read(1) or stream.tell() != count(manifest['archive']['bytes']): raise ValueError('Archive total size differs')
        if archive_sha.hexdigest() != manifest['archive']['sha256']: raise ValueError('Complete archive hash differs')
        return {'files': index.rows, 'bytes': str(total), 'archive_verified': True}
