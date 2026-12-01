"""Reject excessive ZIP metadata before ZipFile allocates its central directory."""
from __future__ import annotations
import struct

MAX_DIRECTORY = 64 * 1024 * 1024


def preflight_zip(path, maximum_entries=250000, maximum_directory=MAX_DIRECTORY):
    with open(path, 'rb') as stream:
        stream.seek(0, 2); size = stream.tell()
        tail_length = min(size, 65557)
        stream.seek(size - tail_length); tail = stream.read(tail_length)
        position = tail.rfind(b'PK\x05\x06')
        if position < 0 or position + 22 > len(tail): raise ValueError('ZIP end record missing')
        end = struct.unpack_from('<4s4H2LH', tail, position)
        if position + 22 + end[7] != len(tail) or end[1] or end[2]: raise ValueError('Split or trailing ZIP data is not supported')
        absolute_end = size - tail_length + position
        entries, central_size, central_offset = end[4], end[5], end[6]
        central_end = absolute_end
        stream.seek(max(0, absolute_end - 20)); locator = stream.read(20)
        has_zip64 = len(locator) == 20 and locator[:4] == b'PK\x06\x07'
        if has_zip64 or central_size == 0xffffffff or central_offset == 0xffffffff:
            if absolute_end < 20: raise ValueError('ZIP64 locator missing')
            signature, disk, location, disks = struct.unpack('<4sLQL', locator)
            if signature != b'PK\x06\x07' or disk or disks != 1 or location + 56 > absolute_end - 20:
                raise ValueError('Invalid ZIP64 locator')
            stream.seek(location); record = stream.read(56)
            values = struct.unpack('<4sQ2H2L4Q', record)
            if values[0] != b'PK\x06\x06' or values[1] < 44 or values[1] > 1048576 or location + 12 + values[1] != absolute_end - 20:
                raise ValueError('Invalid ZIP64 end record')
            if values[4] or values[5] or values[6] != values[7]: raise ValueError('Split ZIP64 archive')
            entries, central_size, central_offset, central_end = values[7], values[8], values[9], location
        elif end[3] != entries:
            raise ValueError('Split ZIP entry counts')
        if not 1 <= entries <= maximum_entries or not 1 <= central_size <= maximum_directory:
            raise ValueError('ZIP central-directory budget exceeded')
        if central_offset < 0 or central_offset + central_size != central_end:
            raise ValueError('ZIP central-directory range differs')
        stream.seek(central_offset)
        consumed = 0
        for _ in range(entries):
            header = stream.read(46)
            if len(header) != 46: raise ValueError('Truncated ZIP central directory')
            item = struct.unpack('<4s6H3L5H2L', header)
            if item[0] != b'PK\x01\x02': raise ValueError('Invalid ZIP central-directory entry')
            name, extra, comment = item[10:13]
            if not 1 <= name <= 1024 or extra > 4096 or comment > 1024 or item[13]:
                raise ValueError('ZIP entry metadata budget exceeded')
            length = 46 + name + extra + comment
            consumed += length
            if consumed > central_size: raise ValueError('ZIP directory entry exceeds its boundary')
            stream.seek(name + extra + comment, 1)
        if consumed != central_size: raise ValueError('ZIP central-directory count differs')
        return {'entries': entries, 'directory_bytes': central_size}
