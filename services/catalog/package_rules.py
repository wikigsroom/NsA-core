"""Package semantics shared by producers and publication consumers."""
from __future__ import annotations
import re
import unicodedata

CHUNK = 8 * 1024 * 1024
MAX_LONG = 2**63 - 1
MAX_FILES = 250000
MAX_FILE_INDEX = 64 * 1024 * 1024
MAX_CHUNK_INDEX = 16 * 1024 * 1024
RESERVED = {'con', 'prn', 'aux', 'nul'} | {f'{p}{n}' for p in ('com', 'lpt') for n in range(1, 10)}


def count(value):
    if not isinstance(value, str) or not re.fullmatch(r'0|[1-9][0-9]{0,18}', value):
        raise ValueError('Invalid decimal byte count')
    result = int(value)
    if result > MAX_LONG: raise ValueError('Byte count exceeds signed 64-bit')
    return result


def safe_path(name):
    if not isinstance(name, str) or not name or len(name.encode('utf-8')) > 1024 or name.startswith('/'):
        raise ValueError('Unsafe archive path')
    if any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in '\\:<>"|?*' for c in name):
        raise ValueError('Unsafe archive path character')
    parts = name.split('/')
    if len(parts) > 32 or any(not p or p in ('.', '..') or p.endswith(('.', ' ')) or p.split('.')[0].casefold() in RESERVED for p in parts):
        raise ValueError('Unsafe archive path component')
    if unicodedata.normalize('NFC', name) != name: raise ValueError('Archive paths must use NFC')
    return name


def file_values(item):
    if set(item) != {'path', 'bytes', 'sha256', 'role'}: raise ValueError('Unexpected file-index fields')
    path, size = safe_path(item['path']), count(item['bytes'])
    if not isinstance(item['sha256'], str) or not re.fullmatch('[0-9a-f]{64}', item['sha256']): raise ValueError('Invalid file digest')
    if item['role'] not in ('program', 'resource', 'shader', 'configuration'): raise ValueError('Invalid file role')
    if path in ('.ready.json', '.file-index.json') or path.lower().endswith(('.so', '.apk')):
        raise ValueError('Resources cannot replace native runtimes or installation records')
    return path, size, item['sha256'], item['role']


def chunk_values(item, number, total):
    offset = number * CHUNK
    if set(item) != {'index', 'offset_bytes', 'length_bytes', 'sha256'} or type(item['index']) is not int or item['index'] != number:
        raise ValueError('Invalid chunk sequence')
    length = count(item['length_bytes'])
    if count(item['offset_bytes']) != offset or length != min(CHUNK, total - offset) or length <= 0:
        raise ValueError('Chunk geometry differs from fixed 8 MiB boundaries')
    if not isinstance(item['sha256'], str) or not re.fullmatch('[0-9a-f]{64}', item['sha256']): raise ValueError('Invalid chunk digest')
    return offset, length, item['sha256']
