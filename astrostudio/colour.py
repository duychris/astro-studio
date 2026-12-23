"""The colour matrix of a camera: its own colours (white balanced) -> sRGB. The filters over a sensor's pixels overlap, so
its raw colours are mixed and look pale; a white balance only scales the channels and cannot undo that.

find() takes the best source there is:
  1. a RAW file of the set, read by the libraw that comes with Siril
  2. the camera's name, looked up in the same libraw
  3. the sensor's measured curves in Siril's SPCC database (Dwarf, Seestar, astronomy cameras)
  4. nothing known (a TIFF of another program): the mean of common cameras; they differ little"""
import json
import os
import re
import struct
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import camera, tools

# mean of what libraw has for Canon 40D 60D 500D 600D, Nikon D90 D600 D700 D750 D5100 Z6 II, Sony A7
TYPICAL = np.array([[1.80, -.71, -.09], [-.12, 1.54, -.42], [.03, -.45, 1.42]], np.float32)

# names in a FITS header -> name in Siril's SPCC database. The digits of an ASI / QHY camera do not always name its chip
CHIPS = [('seestar s30', 'ZWO Seestar S30'), ('seestar s50 pro', 'ZWO Seestar S50 Pro'), ('seestar', 'ZWO Seestar S50'), ('dwarf', 'Sony IMX678'),
         ('2600', 'Sony IMX571'), ('268', 'Sony IMX571'), ('6200', 'Sony IMX455'), ('600c', 'Sony IMX455'),
         ('2400', 'Sony IMX410'), ('410', 'Sony IMX410'), ('533', 'Sony IMX533'), ('294', 'Sony IMX294'), ('585', 'Sony IMX585'),
         ('678', 'Sony IMX678'), ('676', 'Sony IMX676'), ('662', 'Sony IMX662'), ('715', 'Sony IMX715'), ('183', 'Sony IMX183'),
         ('178', 'Sony IMX178'), ('462', 'Sony IMX462'), ('482', 'Sony IMX482'), ('415', 'Sony IMX415'), ('385', 'Sony IMX385'),
         ('224', 'Sony IMX224'), ('071', 'Sony IMX071'), ('269', 'Sony IMX269')]


def _dng(make, model):
    """The smallest DNG libraw takes for this camera's: it then answers with the matrix it has for the name"""
    side, make, model = 256, make.encode('ascii', 'ignore') + b'\0', model.encode('ascii', 'ignore') + b'\0'
    tags = [(254, 4, 1, 0), (256, 4, 1, side), (257, 4, 1, side), (258, 3, 1, 16), (259, 3, 1, 1), (262, 3, 1, 32803),
            (271, 2, len(make), make), (272, 2, len(model), model), (273, 4, 1, None), (277, 3, 1, 1), (278, 4, 1, side),
            (279, 4, 1, side * side * 2), (33421, 3, 2, struct.pack('<2H', 2, 2)), (33422, 1, 4, bytes([0, 1, 1, 2])),
            (50706, 1, 4, bytes([1, 4, 0, 0]))]
    start, more, rows = 8 + 2 + 12 * len(tags) + 4, b'', []
    for tag, kind, n, v in tags:
        if isinstance(v, bytes) and len(v) > 4:
            v, more = struct.pack('<I', start + len(more)), more + v + b'\0' * (len(v) % 2)
        rows.append((tag, kind, n, v))
    body = b''.join(struct.pack('<HHI', tag, kind, n) + (v.ljust(4, b'\0') if isinstance(v, bytes) else
                    struct.pack('<I', start + len(more) if v is None else v)) for tag, kind, n, v in rows)
    return struct.pack('<2sHIH', b'II', 42, 8, len(tags)) + body + struct.pack('<I', 0) + more + \
        np.full(side * side, 2000, '<u2').tobytes()


@lru_cache(64)
def by_name(name, siril):
    """name: maker and model as camera.read_exif() or a FITS header gives it"""
    words = (name or '').split()
    if len(words) < 2:
        return None
    for model in (' '.join(words[1:]), ' '.join(words)):
        with tempfile.TemporaryDirectory(prefix='as_') as d:
            f = Path(d) / 'name.dng'
            f.write_bytes(_dng(words[0], model))
            m = camera.colour_matrix(f, siril)
        if m is not None:
            return m
    return None


def chip(name):
    low = (name or '').lower()
    if not re.search(r'asi|zwo|qhy|imx|seestar|dwarf|touptek|player|omegon|svbony|altair|atik|ogma|toup', low):
        return None
    return next((v for k, v in CHIPS if k in low), None)


def _database():
    return next((p for p in (*([tools.BUNDLE / 'siril' / tools.SPCC_DB] if tools.BUNDLE else []),
                             Path(os.environ.get('LOCALAPPDATA', '')) / 'siril-spcc-database', Path.home() / '.local/share/siril-spcc-database',
                             tools.PKG_DIR / 'siril-spcc-database') if (p / 'osc_sensors').is_dir()), None)


@lru_cache(64)
def by_sensor(sensor, folder=None):
    """From the sensitivity curves: the matrix that turns what this sensor sees of many smooth coloured surfaces under
    sunlight into what an eye sees of them. Within about 0.1 of libraw's numbers where both know the camera"""
    folder = folder or _database()
    if not sensor or not folder:
        return None
    nm = np.arange(400, 701, 5.)
    q = {}
    for f in sorted((Path(folder) / 'osc_sensors').glob('*.json')):
        try:
            d = json.loads(f.read_text(encoding='utf-8'))
            if not any(sensor in (c.get('model'), c.get('name')) for c in d):
                continue
            for c in d:
                w, v = (np.asarray(c[k]['value'], float) for k in ('wavelength', 'values'))
                w, i = w / (10 if w.max() > 2000 else 1), np.argsort(w)
                q[c['channel']] = np.interp(nm, w[i], v[i], 0, 0)
            break
        except (OSError, ValueError, KeyError, TypeError):
            continue
    if not {'RED', 'GREEN', 'BLUE'} <= set(q):
        return None
    q = np.stack([q['RED'], q['GREEN'], q['BLUE']], 1)

    def bump(mid, a, b):
        return np.exp(-.5 * ((nm - mid) / np.where(nm < mid, a, b)) ** 2)
    # the eye: CIE 1931 as sums of bells (Wyman, Sloan, Shirley 2013)
    eye = np.stack([1.056 * bump(599.8, 37.9, 31) + .362 * bump(442, 16, 26.7) - .065 * bump(501.1, 20.4, 26.2),
                    .821 * bump(568.8, 46.9, 40.5) + .286 * bump(530.9, 16.3, 31.1),
                    1.217 * bump(437, 11.8, 36) + .681 * bump(459, 26, 13.8)], 1)
    srgb = eye @ np.array([[3.2406, -1.5372, -.4986], [-.9689, 1.8758, .0415], [.0557, -.2040, 1.0570]]).T
    sun = 1 / (nm ** 5 * (np.exp(1.4388e7 / (nm * 5800)) - 1))
    sun /= sun.mean()
    rng = np.random.default_rng(0)
    bell = np.hanning(13) / np.hanning(13).sum()
    light = np.array([sun * np.convolve(np.pad(np.interp(nm, np.linspace(400, 700, 7), rng.uniform(.03, .9, 7)), 6, 'edge'),
                                        bell, 'valid') for _ in range(400)])
    want, got = light @ srgb / (sun @ srgb), light @ q / (sun @ q)
    m = np.zeros((3, 3), np.float32)
    for k in range(3):                           # each row adds up to 1: white stays white
        j = [i for i in range(3) if i != k]
        m[k, j] = np.linalg.lstsq((got - got[:, [k]])[:, j], want[:, k] - got[:, k], rcond=None)[0]
        m[k, k] = 1 - m[k].sum()
    return m if np.isfinite(m).all() and np.abs(m).max() < 4 else None


def maker(source, meta, siril, log=lambda *_: None):
    """The colours the maker gave the camera -> white balance as shot, matrix; or None: the picture keeps the colours it has.
    The owner's rule (2026-12-23): the app adds nothing of its own, so there is no guess here for a file that does not say."""
    if (meta or {}).get('colour_done') or not isinstance(source, str) or Path(source).suffix.lower() not in camera.RAW_EXT:
        log('   màu: giữ nguyên màu có sẵn trong file, app không cân lại')
        return None
    m, gains = camera.colour_matrix(source, siril), camera.shot_balance(source, siril)
    if m is None:
        m = by_name(str((meta or {}).get('camera') or ''), siril)
    if gains is None or m is None:
        log('   ! không đọc được cân trắng hoặc ma trận màu của máy trong file RAW: giữ nguyên màu cảm biến')
        return None
    log(f'   màu của hãng: cân trắng lúc chụp R x{gains[0] / gains[1]:.2f}, B x{gains[2] / gains[1]:.2f} và ma trận màu của máy')
    return gains, m


def find(source, meta, siril, log=lambda *_: None):
    """source: the stage's 'colour' value, a RAW file, its folder, or True. meta: what the project knows of the picture.
    -> matrix, or None for a picture whose colours another program has already converted"""
    meta = meta or {}
    if meta.get('colour_done'):
        log('   ảnh đã được chuyển màu sẵn (có hồ sơ màu): giữ nguyên màu')
        return None
    name, sensor = str(meta.get('camera') or ''), meta.get('sensor')
    for how, get in ((None, lambda: camera.colour_matrix(source, siril) if isinstance(source, str) else None),
                     (name, lambda: by_name(name, siril)),
                     (sensor, lambda: by_sensor(sensor)),
                     (chip(name), lambda: by_sensor(chip(name)))):
        m = get()
        if m is not None:
            log('   màu thật: áp ma trận màu của ' + (how or 'máy ảnh'))
            return m
    log('   màu thật: không rõ máy nào chụp, dùng ma trận màu trung bình của nhiều máy')
    return TYPICAL


def developer(source, meta, siril, top, log=lambda *_: None):
    """-> function: linear picture of the sensor (black taken off, burnt at top) -> the maker's colours in linear sRGB, the same
    numbers for every frame of a set; and those numbers (white balance as shot, matrix). A file that does not say: the sensor's own"""
    gains, m = maker(source, meta, siril, log) or ([1., 1., 1.], [[1., 0, 0], [0, 1., 0], [0, 0, 1.]])
    gains, m = [float(v) for v in gains], [[float(v) for v in r] for r in m]
    return (lambda a: camera.maker_colour(a, gains, m, top)), gains, m
