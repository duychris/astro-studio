"""The colour profile of the files the app hands over: sRGB, which is what the app shows and saves. Photoshop, Lightroom and
browsers guess when a file does not say. Only the label is added, no pixel is touched (gate/curves_synthetic.py).
The profile is built here from the published numbers of sRGB, so no file of somebody else is shipped."""
import struct
from functools import lru_cache
from pathlib import Path

import numpy as np

from .imageio import TIFF_EXT

# red, green, blue of sRGB, brought to the D50 white every profile is written for
PRIMARIES = {'rXYZ': (.43607, .22249, .01392), 'gXYZ': (.38515, .71687, .09708), 'bXYZ': (.14307, .06061, .71410), 'wtpt': (.9642, 1., .8249)}
D50 = (.9642, 1., .8249)


@lru_cache(1)
def srgb():
    """an ICC version 2 profile, bytes"""
    def xyz(v):
        return b'XYZ ' + bytes(4) + struct.pack('>3i', *(round(x * 65536) for x in v))
    x = np.linspace(0, 1, 1024)
    y = np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
    curve = b'curv' + bytes(4) + struct.pack('>I', len(x)) + (y * 65535 + .5).astype('>u2').tobytes()
    name = b'sRGB\0'
    desc = b'desc' + bytes(4) + struct.pack('>I', len(name)) + name + bytes(8 + 3 + 67)
    parts = [(b'desc', desc), (b'cprt', b'text' + bytes(4) + b'No copyright, use freely\0')]
    parts += [(k.encode(), xyz(v)) for k, v in PRIMARIES.items()] + [(k, curve) for k in (b'rTRC', b'gTRC', b'bTRC')]
    at = 128 + 4 + 12 * len(parts)
    table, body, seen = b'', b'', {}
    for tag, data in parts:
        if data not in seen:                                        # the three curves are one
            seen[data] = at + len(body)
            body += data + bytes(-len(data) % 4)
        table += tag + struct.pack('>II', seen[data], len(data))
    head = struct.pack('>I4sI4s4s4s6H4s4sIIIQI3i4s', at + len(body), bytes(4), 0x02100000, b'mntr', b'RGB ', b'XYZ ', 2026, 1, 1, 0, 0, 0,
                       b'acsp', bytes(4), 0, 0, 0, 0, 0, *(round(v * 65536) for v in D50), bytes(4))
    return head.ljust(128, b'\0') + struct.pack('>I', len(parts)) + table + body


def _jpeg(path):
    b = Path(path).read_bytes()
    if b[:2] != b'\xff\xd8' or b'ICC_PROFILE\0' in b[:65536]:
        return False
    at = 2
    while b[at] == 0xff and b[at + 1] in (0xe0, 0xe1):                # after what must come first
        at += 2 + struct.unpack('>H', b[at + 2:at + 4])[0]
    data = b'ICC_PROFILE\0\1\1' + srgb()
    Path(path).write_bytes(b[:at] + b'\xff\xe2' + struct.pack('>H', len(data) + 2) + data + b[at:])
    return True


def _tiff(path):
    """a new list of tags at the end of the file, and only then the pointer to it: the picture itself is not rewritten"""
    with open(path, 'r+b') as f:
        head = f.read(8)
        end = {b'II': '<', b'MM': '>'}.get(head[:2])
        if not end or struct.unpack(end + 'H', head[2:4])[0] != 42:
            return False
        f.seek(struct.unpack(end + 'I', head[4:])[0])
        n = struct.unpack(end + 'H', f.read(2))[0]
        raw = f.read(12 * n)
        after = f.read(4)
        tags = {struct.unpack(end + 'H', raw[i:i + 2])[0]: raw[i:i + 12] for i in range(0, 12 * n, 12)}
        size = f.seek(0, 2)
        if 34675 in tags or len(raw) < 12 * n or size > 2 ** 32 - 65536:
            return False
        f.write(bytes(size % 2))
        at = f.tell()
        f.write(srgb() + bytes(len(srgb()) % 2))
        tags[34675] = struct.pack(end + 'HHII', 34675, 7, len(srgb()), at)
        at = f.tell()
        f.write(struct.pack(end + 'H', len(tags)) + b''.join(tags[k] for k in sorted(tags)) + after)
        f.flush()
        f.seek(4)
        f.write(struct.pack(end + 'I', at))
    return True


def tag(path):
    """Say in a finished JPG or TIFF that its colours are sRGB. True when it was added; a file that has a profile keeps it."""
    s = Path(path).suffix.lower()
    try:
        return _tiff(path) if s in TIFF_EXT else _jpeg(path) if s in ('.jpg', '.jpeg') else False
    except (IndexError, struct.error):                               # not laid out as expected: the picture is fine as it is
        return False
