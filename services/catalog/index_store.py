"""Strict streaming JSON indexes backed by a disposable SQLite lookup table."""
from __future__ import annotations
from contextlib import closing
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import tempfile
import time
from .contracts import strict_json
from .crypto import canonical
from .package_rules import CHUNK, MAX_LONG, MAX_FILES, MAX_FILE_INDEX, MAX_CHUNK_INDEX, count, file_values

def integer(value, maximum):
    if type(value) not in (int, float) or not 0 <= value <= maximum or (isinstance(value, float) and not math.isfinite(value)) or int(value) != value: raise ValueError('Invalid index integer')
    return int(value)


def lease(stream, acquire):
    stream.seek(0)
    if os.name == 'nt':
        import msvcrt
        msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK if acquire else msvcrt.LK_UNLCK, 1)
    else:
        import fcntl
        fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB if acquire else fcntl.LOCK_UN)


def reap_indexes(directory, now=None):
    """Reclaim only expired, unlocked disposable indexes left by a killed process."""
    cutoff = (time.time() if now is None else now) - 86400
    for path in Path(directory).glob('nsa-index-*'):
        if path.is_symlink() or getattr(path, 'is_junction', lambda: False)() or not path.is_dir(): continue
        guard = path / 'lease'
        try:
            if not guard.is_file() or guard.is_symlink() or guard.stat().st_mtime >= cutoff: continue
            with guard.open('r+b') as stream:
                lease(stream, True)
                # A locked directory cannot belong to another active verifier.
                for child in path.iterdir():
                    if child.name != 'lease':
                        if child.is_dir() or child.is_symlink(): raise ValueError('Unexpected index cache entry')
                        child.unlink()
                lease(stream, False)
            guard.unlink(); path.rmdir()
        except (OSError, ValueError): continue


class JsonStream:
    def __init__(self, stream): self.stream, self.buffer, self.offset = stream, '', 0
    def peek(self):
        if self.offset == len(self.buffer): self.buffer, self.offset = self.stream.read(8192), 0
        return self.buffer[self.offset:self.offset + 1]
    def take(self):
        value = self.peek()
        if not value: raise ValueError('Truncated index JSON')
        self.offset += 1
        return value
    def space(self):
        while self.peek() and self.peek() in ' \t\r\n': self.take()
    def expect(self, value):
        self.space()
        if self.take() != value: raise ValueError('Unexpected index JSON token')
    def value(self):
        self.space(); first = self.peek()
        if not first: raise ValueError('Missing index JSON value')
        text, depth, quoted, escaped = [], 0, False, False
        container = first in '[{'
        while self.peek():
            c = self.peek()
            if not quoted and text and not container and first != '"' and c in ',]} \t\r\n': break
            c = self.take(); text.append(c)
            if len(text) > 8192: raise ValueError('Index item exceeds its parsing budget')
            if quoted:
                if escaped: escaped = False
                elif c == '\\': escaped = True
                elif c == '"':
                    quoted = False
                    if not container and first == '"': break
            elif c == '"': quoted = True
            elif c in '[{':
                depth += 1
                if depth > 32: raise ValueError('Index nesting budget exceeded')
            elif c in ']}':
                depth -= 1
                if depth == 0: break
        return strict_json(''.join(text).encode('utf-8'), 32768)


class IndexStore:
    def __init__(self, kind, directory):
        if kind not in ('files', 'chunks'): raise ValueError('Unknown index kind')
        self.kind, self.header, self.rows, self.total = kind, {}, 0, 0
        reap_indexes(directory)
        self.temporary = tempfile.TemporaryDirectory(prefix='nsa-index-', dir=directory)
        self.guard = (Path(self.temporary.name) / 'lease').open('w+b')
        self.guard.write(b'1'); self.guard.flush(); lease(self.guard, True)
        self.db = None
        try:
            self.db = sqlite3.connect(str(Path(self.temporary.name) / 'index.sqlite'))
            self.db.execute('PRAGMA cache_size=-2048')
            self.db.execute('PRAGMA temp_store=FILE')
            self.db.execute('PRAGMA journal_mode=OFF')
            self.db.execute('PRAGMA synchronous=OFF')
            self.db.execute('CREATE TABLE entries (ordinal INTEGER PRIMARY KEY, path TEXT UNIQUE, folded TEXT UNIQUE, bytes INTEGER NOT NULL, sha TEXT NOT NULL, role TEXT, seen INTEGER NOT NULL DEFAULT 0)')
            self.db.execute('BEGIN')
        except BaseException:
            self.close(); raise
    def __enter__(self): return self
    def __exit__(self, *_): self.close()
    def close(self):
        try:
            if self.db is not None: self.db.close()
        finally:
            self.guard.close(); self.temporary.cleanup()
    @classmethod
    def from_path(cls, path, kind, checkpoint=lambda: None):
        path = Path(path)
        maximum = MAX_FILE_INDEX if kind == 'files' else MAX_CHUNK_INDEX
        if not 0 < path.stat().st_size <= maximum: raise ValueError('Index byte budget exceeded')
        result = cls(kind, path.parent)
        try:
            with path.open('r', encoding='utf-8', errors='strict') as stream:
                reader, seen, header = JsonStream(stream), set(), {}
                allowed = {'index_schema', 'release_id', 'file_count', 'unpacked_bytes', 'files'} if kind == 'files' else {'index_schema', 'object_id', 'bytes', 'chunk_size_bytes', 'chunks'}
                reader.expect('{'); reader.space()
                while reader.peek() != '}':
                    key = reader.value()
                    allowed = {'index_schema', 'release_id', 'file_count', 'unpacked_bytes', 'files'} if kind == 'files' else {'index_schema', 'object_id', 'bytes', 'chunk_size_bytes', 'chunks'}
                    if not isinstance(key, str) or key not in allowed or key in seen: raise ValueError('Unexpected or duplicate index field')
                    seen.add(key); reader.expect(':')
                    if key == kind:
                        reader.expect('['); reader.space()
                        while reader.peek() != ']':
                            if result.rows % 128 == 0: checkpoint()
                            result.append(reader.value()); reader.space()
                            if reader.peek() == ']': break
                            reader.expect(','); reader.space()
                            if reader.peek() == ']': raise ValueError('Trailing index comma')
                        reader.expect(']')
                    else: header[key] = reader.value()
                    reader.space()
                    if reader.peek() == '}': break
                    reader.expect(','); reader.space()
                    if reader.peek() == '}': raise ValueError('Trailing index comma')
                reader.expect('}'); reader.space()
                if reader.peek() or seen != allowed: raise ValueError('Incomplete or trailing index JSON')
                result.finish(header)
            return result
        except BaseException:
            result.close(); raise
    @classmethod
    def from_data(cls, data, kind, directory):
        result = cls(kind, directory)
        try:
            for item in data[kind]: result.append(item)
            result.finish({k: v for k, v in data.items() if k != kind})
            return result
        except BaseException:
            result.close(); raise
    def append(self, item):
        if not isinstance(item, dict): raise ValueError('Index entry must be an object')
        if self.kind == 'files':
            path, length, sha, role = file_values(item); folded = path.upper().lower()
            parts = folded.split('/')
            for i in range(1, len(parts)):
                if self.db.execute('SELECT 1 FROM entries WHERE folded=?', ('/'.join(parts[:i]),)).fetchone():
                    raise ValueError('File used as an index parent directory')
            if self.db.execute('SELECT 1 FROM entries WHERE folded>=? AND folded<? LIMIT 1', (folded + '/', folded + '0')).fetchone():
                raise ValueError('Index directory conflicts with a file')
            try: self.db.execute('INSERT INTO entries(ordinal,path,folded,bytes,sha,role) VALUES(?,?,?,?,?,?)', (self.rows, path, folded, length, sha, role))
            except sqlite3.IntegrityError as error: raise ValueError('Duplicate or case-colliding index path') from error
            self.total += length
            if self.total > MAX_LONG or self.rows >= MAX_FILES: raise ValueError('File-index count or byte budget exceeded')
        else:
            if set(item) != {'index', 'offset_bytes', 'length_bytes', 'sha256'} or integer(item['index'], 1048575) != self.rows:
                raise ValueError('Chunk sequence differs')
            length, sha = count(item['length_bytes']), item['sha256']
            if count(item['offset_bytes']) != self.rows * CHUNK or not 1 <= length <= CHUNK or not isinstance(sha, str) or not re.fullmatch('[0-9a-f]{64}', sha):
                raise ValueError('Chunk offset, length or digest differs')
            if self.rows >= 1048576: raise ValueError('Chunk count budget exceeded')
            self.db.execute('INSERT INTO entries(ordinal,bytes,sha) VALUES(?,?,?)', (self.rows, length, sha))
            self.total += length
        self.rows += 1
    def finish(self, header):
        fields = {'index_schema', 'release_id', 'file_count', 'unpacked_bytes'} if self.kind == 'files' else {'index_schema', 'object_id', 'bytes', 'chunk_size_bytes'}
        if set(header) != fields or integer(header.get('index_schema'), 1) != 1 or not self.rows:
            raise ValueError('Invalid index header')
        identity = header['release_id' if self.kind == 'files' else 'object_id']
        if not isinstance(identity, str) or not re.fullmatch('[A-Za-z0-9][A-Za-z0-9._-]{0,159}', identity): raise ValueError('Invalid index identity')
        if self.kind == 'files':
            if integer(header['file_count'], MAX_FILES) != self.rows or count(header['unpacked_bytes']) != self.total:
                raise ValueError('File-index summary differs')
        else:
            total = count(header['bytes'])
            if not total or count(header['chunk_size_bytes']) != CHUNK or self.rows != (total + CHUNK - 1) // CHUNK or self.total != total:
                raise ValueError('Chunk-index summary differs')
            if self.db.execute('SELECT 1 FROM entries WHERE ordinal<? AND bytes!=? LIMIT 1', (self.rows - 1, CHUNK)).fetchone(): raise ValueError('Short nonfinal chunk')
            last = self.db.execute('SELECT bytes FROM entries WHERE ordinal=?', (self.rows - 1,)).fetchone()[0]
            if last != total - (self.rows - 1) * CHUNK: raise ValueError('Final chunk differs')
        self.header = dict(header); self.header['index_schema'] = 1
        if self.kind == 'files': self.header['file_count'] = self.rows
        self.db.commit()
    def __getitem__(self, key): return self.header[key]
    def find(self, path):
        return self.db.execute('SELECT bytes,sha FROM entries WHERE path=?', (path,)).fetchone()
    def reset_seen(self): self.db.execute('UPDATE entries SET seen=0')
    def mark_seen(self, path):
        if self.db.execute('UPDATE entries SET seen=1 WHERE path=? AND seen=0', (path,)).rowcount != 1: raise ValueError('Duplicate archive path')
    def complete_seen(self): return self.db.execute('SELECT count(*) FROM entries WHERE seen=1').fetchone()[0] == self.rows
    def entries(self):
        with closing(self.db.execute('SELECT ordinal,path,bytes,sha,role FROM entries ORDER BY ordinal')) as cursor:
            for ordinal, path, length, sha, role in cursor:
                yield ({'path': path, 'bytes': str(length), 'sha256': sha, 'role': role} if self.kind == 'files' else
                       {'index': ordinal, 'offset_bytes': str(ordinal * CHUNK), 'length_bytes': str(length), 'sha256': sha})
    def write(self, path, **overrides):
        header = {**self.header, **overrides}
        if self.kind == 'chunks' and not re.fullmatch('[A-Za-z0-9][A-Za-z0-9._-]{0,159}', header['object_id']): raise ValueError('Invalid archive identity')
        maximum = MAX_FILE_INDEX if self.kind == 'files' else MAX_CHUNK_INDEX
        written = 0
        stream = Path(path).open('xb')
        try:
            with stream:
                def put(raw):
                    nonlocal written
                    written += len(raw)
                    if written > maximum: raise ValueError('Serialized index byte budget exceeded')
                    stream.write(raw)
                put(b'{')
                for position, key in enumerate(sorted([*header, self.kind])):
                    if position: put(b',')
                    put(canonical(key) + b':')
                    if key == self.kind:
                        put(b'[')
                        for n, item in enumerate(self.entries()):
                            if n: put(b',')
                            put(canonical(item))
                        put(b']')
                    else: put(canonical(header[key]))
                put(b'}')
        except BaseException:
            Path(path).unlink(missing_ok=True); raise
