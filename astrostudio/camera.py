"""Camera (DSLR / mirrorless) helpers: read RAW EXIF without extra libraries, sort frames into
lights / darks / flats / bias, camera tables (pixel size, black level, SPCC sensor) and an offline
object-name lookup (data/catalogue)."""
import contextlib
import csv
import os
import re
import struct
from pathlib import Path

RAW_EXT = ('.nef', '.nrw', '.arw', '.srf', '.sr2', '.cr2', '.cr3', '.crw', '.raf', '.dng', '.orf', '.rw2', '.pef',
           '.srw', '.3fr', '.fff', '.iiq', '.erf', '.mef', '.mos', '.x3f', '.rwl', '.mrw', '.dcr', '.kdc')
FITS_EXT = ('.fits', '.fit', '.fts')

# ---------------------------------------------------------------- EXIF
_TAGS = {0x010F: 'make', 0x0110: 'model', 0x829A: 'exposure', 0x8827: 'iso', 0x920A: 'focal', 0x9003: 'date',
         0x8769: '_exif', 0x829D: 'fnumber', 0x0112: 'orientation'}


def _ifd(buf, base, off, end, out, depth=0):
    if off <= 0 or off + 2 > len(buf) or depth > 3:
        return
    n = struct.unpack(end + 'H', buf[off:off + 2])[0]
    if n > 500:
        return
    size = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 7: 1, 9: 4, 10: 8}
    for i in range(n):
        e = off + 2 + 12 * i
        if e + 12 > len(buf):
            return
        tag, typ, cnt = struct.unpack(end + 'HHI', buf[e:e + 8])
        name = _TAGS.get(tag)
        if not name or name in out:
            continue
        ln = size.get(typ, 1) * cnt
        voff = e + 8 if ln <= 4 else base + struct.unpack(end + 'I', buf[e + 8:e + 12])[0]
        raw = buf[voff:voff + (min(ln, 4096) if typ == 2 else ln)]
        try:
            if typ == 2:
                val = raw.split(b'\0')[0].decode('latin-1').strip()
            elif typ == 3:
                val = struct.unpack(end + 'H', raw[:2])[0]
            elif typ == 4:
                val = struct.unpack(end + 'I', raw[:4])[0]
            elif typ in (5, 10):
                a, b = struct.unpack(end + ('II' if typ == 5 else 'ii'), raw[:8])
                val = a / b if b else 0.0
            else:
                continue
        except struct.error:
            continue
        if name == '_exif':
            if isinstance(val, int):
                _ifd(buf, base, base + val, end, out, depth + 1)
        else:
            out[name] = val


def _tiff(buf, base):
    if base < 0 or base + 8 > len(buf):
        return {}
    end = {b'II': '<', b'MM': '>'}.get(buf[base:base + 2])
    if not end:
        return {}
    out = {}
    _ifd(buf, base, base + struct.unpack(end + 'I', buf[base + 4:base + 8])[0], end, out)
    return out


def _fuji_held(buf, start):
    """Fujifilm DR200 and DR400: the RAW is taken one or two stops darker to save the highlights, the JPEG is lifted again, and
    shutter, aperture and ISO say nothing. On DR-Auto the camera changes to it by itself in the middle of a night, at dawn. -> stops"""
    i = buf.find(b'FUJIFILM', start)
    while i > 0:                                               # the name of the maker stands before its notes too
        if buf[i + 8:i + 12] == b'\x0c\0\0\0' and i + 14 <= len(buf):
            n = struct.unpack('<H', buf[i + 12:i + 14])[0]
            for k in range(min(n, 200)):
                e = buf[i + 14 + 12 * k:i + 26 + 12 * k]
                if len(e) == 12:
                    tag, kind, _, v = struct.unpack('<HHIH2x', e)
                    if tag in (0x1403, 0x140b) and kind == 3 and v in (200, 400):         # set by hand, chosen by the camera
                        return v // 200
            return 0
        i = buf.find(b'FUJIFILM', i + 8)
    return 0


def read_exif(path):
    """-> dict(make, model, exposure s, iso, focal mm, date, held: stops the RAW is darker than those say) for TIFF-based raws, CR3, RAF and DNG."""
    p = Path(path)
    with open(p, 'rb') as fh:
        buf = fh.read(1 << 20)
    if not buf:
        return {}
    out = {}
    ext = p.suffix.lower()
    if ext == '.cr3':
        for box in (b'CMT1', b'CMT2'):          # CMT1 = IFD0 (make/model), CMT2 = Exif IFD
            i = buf.find(box)
            if i > 0:
                t = _tiff(buf, i + 4)
                out.update({k: v for k, v in t.items() if k not in out})
                if box == b'CMT2' and i + 12 <= len(buf):
                    end = {b'II': '<', b'MM': '>'}.get(buf[i + 4:i + 6])
                    if end:
                        o2 = {}
                        _ifd(buf, i + 4, i + 4 + struct.unpack(end + 'I', buf[i + 8:i + 12])[0], end, o2)
                        out.update({k: v for k, v in o2.items() if k not in out})
    elif ext == '.raf':
        j = buf.find(b'Exif\0\0')
        if j > 0:
            out = _tiff(buf, j + 6)
            held = _fuji_held(buf, j + 6)
            if held:
                out['held'] = held
    else:
        out = _tiff(buf, 0)
        # Lightroom writes this block at the very end of a DNG, many programs that of a TIFF
        if ext in ('.dng', '.tif', '.tiff') and 'exposure' not in out and p.stat().st_size > len(buf):
            import mmap
            try:
                with open(p, 'rb') as fh, mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ) as whole:
                    out = _tiff(whole, 0)
            except (OSError, ValueError):
                pass
        if not out and buf[:4] == b'IIRO':                 # Olympus ORF
            out = _tiff(b'II*\0' + buf[4:], 0)
        if not out and buf[:4] == b'IIU\0':                # Panasonic RW2
            out = _tiff(b'II*\0' + buf[4:], 0)
    make = out.get('make') if isinstance(out.get('make'), str) else ''
    model = out.get('model') if isinstance(out.get('model'), str) else ''
    first = make.split()[0] if make.split() else ''
    if model and first and not model.lower().startswith(first.lower()):
        out['camera'] = f"{first.title()} {model}"
    elif model:
        out['camera'] = model
    if 'camera' in out:
        out['camera'] = re.sub(r'\s+', ' ', out['camera'].replace('NIKON', 'Nikon').replace('CORPORATION', '')).strip()
    return out


# ---------------------------------------------------------------- frame roles
ROLES = ('light', 'dark', 'flat', 'bias', 'darkflat', 'skip')
ROLE_VI = {'light': 'Light (ảnh chính)', 'dark': 'Dark', 'flat': 'Flat', 'bias': 'Bias / offset',
           'darkflat': 'Dark-flat', 'skip': 'Bỏ qua'}
_KEYS = [('darkflat', r'dark[ _-]?flats?|flat[ _-]?darks?|df\b'), ('bias', r'bias|offset'), ('flat', r'flats?\b|flat'),
         ('dark', r'darks?\b|dark|toi\b|tối'), ('light', r'lights?\b|light|sang\b|sáng')]


def guess_role(path, root=None):
    """From folder / file names ('darks', 'Flat_001.NEF', 'bias'...)."""
    p = Path(path)
    parts = [p.stem] + [q.name for q in p.parents][:3]
    if root:
        parts = [p.stem] + [q.name for q in p.parents if Path(root) in q.parents or q == Path(root)][:3]
    for part in parts:
        low = part.lower()
        for role, pat in _KEYS:
            if re.search(pat, low):
                return role
    return None


def find_frames(folder, max_depth=5, exts=RAW_EXT + FITS_EXT):
    """max_depth: a folder of nights holds target / night / camera / kind; two levels left whole nights out without a word"""
    folder = Path(folder)
    out = []

    def walk(d, depth):
        try:
            for e in sorted(d.iterdir()):
                if e.is_dir() and depth < max_depth and not e.name.startswith(('.', '_')) and e.name not in ('cache', 'process'):
                    walk(e, depth + 1)
                elif e.is_file() and e.suffix.lower() in exts:
                    out.append(e)
        except PermissionError:
            pass
    walk(folder, 0)
    return out


def _looks_flat(files):
    """Sample up to 3 frames (first, middle, last) via embedded JPEG; False if a readable one is not a flat."""
    import cv2
    import numpy as np

    from . import trails
    for i in sorted({0, len(files) // 2, len(files) - 1}):
        try:
            jpg = embedded_jpeg(files[i])
            if not jpg:
                continue
            img = cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_REDUCED_COLOR_4 | cv2.IMREAD_IGNORE_ORIENTATION)
            if img is not None and not trails.is_flat((img[..., ::-1].astype(np.float32) / 255.0) ** 2.2):
                return False
        except (OSError, TypeError, ValueError, cv2.error):
            continue
    return True


def thumbnail(path):
    """The small picture near the start of a RAW file, grey (h x w, uint8), or None. Some milliseconds: the file is not read whole."""
    import cv2
    import numpy as np
    if Path(path).suffix.lower() not in RAW_EXT:
        return None
    try:
        with open(path, 'rb') as fh:
            head = fh.read(400_000)
    except OSError:
        return None
    grey = cv2.IMREAD_GRAYSCALE | cv2.IMREAD_IGNORE_ORIENTATION
    i = head.find(b'\xff\xd8\xff')
    while i >= 0:
        j = head.find(b'\xff\xd9', i + 1000)
        a = cv2.imdecode(np.frombuffer(head[i:j + 2], np.uint8), grey) if j > 0 else None
        if a is not None and 100 <= max(a.shape) <= 700:
            return a
        i = head.find(b'\xff\xd8\xff', i + 3)
    jpg = embedded_jpeg(path)
    return cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_REDUCED_GRAYSCALE_8 | cv2.IMREAD_IGNORE_ORIENTATION) if jpg else None


def has_stars(readings):
    """Points of light in the readings of a sensor (h x w, 2 x 2 colours)? A hot pixel stands alone; a star lies over several. Two minutes
    on a warm sensor leave some hundred spots that get past the median (27 to 145, Sony A7 III), nearly all of 1 to 3 points: only the
    larger ones count. The same camera under the sky: thousands."""
    import cv2
    import numpy as np
    h, w = readings.shape[0] // 2 * 2, readings.shape[1] // 2 * 2
    a = readings[:h, :w].astype(np.float32)
    a = cv2.medianBlur((a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4, 3)
    a = a - cv2.blur(a, (31, 31))                            # dark corners, the glow of the electronics
    s = 1.4826 * float(np.median(np.abs(a - np.median(a)))) + .05
    _, _, st, _ = cv2.connectedComponentsWithStats((a > 8 * s).astype(np.uint8))
    return int((st[1:, cv2.CC_STAT_AREA] >= 4).sum()) >= 25


def capped(files):
    """Which of these RAW frames (in the order of shooting) were shot with the cap on -> set of files. Their picture is black; an
    underexposed sky can look like that too, so the readings of both ends and the middle of every black run are searched for stars."""
    import numpy as np
    from concurrent.futures import ThreadPoolExecutor

    from . import raw

    def black(f):
        a = thumbnail(f)
        return a is not None and float(a.mean()) <= 4 and float(np.percentile(a, 99)) <= 8

    def empty(f):
        try:
            return not has_stars(raw.read(f)[0])
        except Exception:  # noqa: BLE001 - a RAW LibRaw cannot read: leave the frame as it was
            return False
    with ThreadPoolExecutor(4) as pool:
        runs, before = [], False
        for f, b in zip(files, pool.map(black, files)):
            if b:
                runs = runs if before else runs + [[]]
                runs[-1].append(f)
            before = b
        ask = [sorted({0, len(r) // 2, len(r) - 1}) for r in runs]
        said = list(pool.map(empty, [r[i] for r, a in zip(runs, ask) for i in a]))
        out = set()
        for r, a in zip(runs, ask):
            mine, said = said[:len(a)], said[len(a):]
            out |= set(r) if all(mine) else {f for f, e in zip(r, pool.map(empty, r)) if e} if any(mine) else set()
    return out


def _find_darks(rows):
    """Darks that lie among the lights without a word in their names: groups taken for lights are split, the capped frames become
    darks ('seen': found by looking). One or two are no dark to use and are left out. Nothing is touched where every frame is black."""
    mine = [g for g in rows if g.pop('guessed', False) and g['role'] == 'light']
    found = {id(g): capped(g['files']) for g in mine}
    for cam in {g['camera'] for g in mine}:
        same = [g for g in mine if g['camera'] == cam]
        if all(len(found[id(g)]) == len(g['files']) for g in same):
            continue
        for g in same:
            black = found[id(g)]
            if black:
                rows.append({**g, 'role': 'dark' if len(black) >= 3 else 'skip', 'files': [f for f in g['files'] if f in black], 'seen': True})
                g['files'] = [f for f in g['files'] if f not in black]
    return [g for g in rows if g['files']]


def scan_camera(folder, skip=(), exts=RAW_EXT + FITS_EXT, tick=None, files=None):
    """Group camera frames by (folder, role guess, camera, exposure, ISO).
    Frames with no name hint: the most common exposure is the light; others guessed by exposure
    (very short = bias, short = flat, same as light = dark if in a different folder).
    skip: files to leave out (already-stacked images found by scan.stacked_fits). exts: the kinds of file to look at.
    tick(done, all): told after each file; it may raise to stop. files: these, instead of all that lie in the folder."""
    skip = {str(s) for s in skip}
    files = [f for f in (find_frames(folder, exts=exts) if files is None else map(Path, files)) if str(f) not in skip and (f.suffix.lower() in RAW_EXT
             or not re.search(r'stack|master|result|final|^r_|^pp_', f.stem, re.I))]
    groups = {}
    for i, f in enumerate(files):
        if tick:
            tick(i, len(files))
        ex = read_exif(f) if f.suffix.lower() not in FITS_EXT else {}
        exp = round(float(ex.get('exposure') or 0), 6)         # 1/8000 s stays 1/8000
        key = (str(f.parent), guess_role(f, folder), ex.get('camera', ''), exp, int(ex.get('iso') or 0))
        g = groups.setdefault(key, {'folder': str(f.parent), 'role': key[1], 'camera': key[2], 'exp': exp,
                                     'iso': key[4], 'focal': ex.get('focal'), 'files': [], 'date': ex.get('date', '')})
        g['files'].append(str(f))
    if tick:
        tick(len(files), len(files))                        # all read; what follows looks into some of them
    rows = sorted(groups.values(), key=lambda g: (-len(g['files'])))
    named = [g for g in rows if g['role']]
    light_exp = next((g['exp'] for g in named if g['role'] == 'light'), None)
    if light_exp is None and rows:
        light_exp = max(rows, key=lambda g: (len(g['files']) * (g['exp'] >= 1), g['exp']))['exp']
    guessed_flats = []
    for g in rows:
        if g['role']:
            continue
        if g['exp'] and g['exp'] <= 1 / 1000:
            g['role'] = 'bias'
        elif g['exp'] and g['exp'] < 1 and (light_exp or 0) >= 2:
            g['role'] = 'flat'
            guessed_flats.append(g)
        else:
            g['role'], g['guessed'] = 'light', True
    rows = _find_darks(rows)
    light_folders = {g['folder'] for g in rows if g['role'] == 'light'}
    for g in guessed_flats:
        if g['folder'] in light_folders and not _looks_flat(g['files']):
            g['role'] = 'skip'
    for g in rows:
        g['n'] = len(g['files'])
    return rows


# ---------------------------------------------------------------- camera tables
PIXEL_UM = {
    'Nikon D600': 5.95, 'Nikon D610': 5.95, 'Nikon D750': 5.95, 'Nikon D780': 5.94, 'Nikon Z 6': 5.94, 'Nikon Z 6_2': 5.94,
    'Nikon Z 5': 5.95, 'Nikon Zf': 5.94, 'Nikon D800': 4.88, 'Nikon D800E': 4.88, 'Nikon D810': 4.88, 'Nikon D810A': 4.88,
    'Nikon D850': 4.35, 'Nikon Z 7': 4.35, 'Nikon Z 7_2': 4.35, 'Nikon Z 8': 4.35, 'Nikon Z 9': 4.35, 'Nikon D700': 8.45,
    'Nikon D3X': 5.94, 'Nikon D4': 7.3, 'Nikon D4S': 7.3, 'Nikon D5100': 4.78, 'Nikon D7000': 4.78, 'Nikon D90': 5.5, 'Nikon D5300': 3.89,
    'Nikon D5500': 3.89, 'Nikon D5600': 3.89, 'Nikon D3300': 3.89, 'Nikon D3400': 3.89, 'Nikon D3500': 3.89,
    'Nikon D7100': 3.89, 'Nikon D7200': 3.89, 'Nikon D7500': 4.2, 'Nikon D500': 4.2, 'Nikon Z 50': 4.2,
    'Canon EOS 6D': 6.55, 'Canon EOS 6D Mark II': 5.67, 'Canon EOS 5D Mark III': 6.25, 'Canon EOS 5D Mark IV': 5.36,
    'Canon EOS R': 5.36, 'Canon EOS Ra': 5.36, 'Canon EOS RP': 5.75, 'Canon EOS R6': 6.56, 'Canon EOS R6m2': 5.98,
    'Canon EOS R5': 4.39, 'Canon EOS R8': 5.98, 'Canon EOS 600D': 4.3, 'Canon EOS 550D': 4.3, 'Canon EOS 650D': 4.3,
    'Canon EOS 700D': 4.3, 'Canon EOS 60D': 4.3, 'Canon EOS 80D': 3.72, 'Canon EOS 90D': 3.2, 'Canon EOS 2000D': 3.72,
    'Canon EOS 1100D': 5.2, 'Canon EOS 1200D': 4.3, 'Canon EOS 40D': 5.7, 'Canon EOS 50D': 4.7, 'Canon EOS 500D': 4.7,
    'Sony ILCE-7M2': 5.95, 'Sony ILCE-7M3': 5.93, 'Sony ILCE-7M4': 5.12, 'Sony ILCE-7RM2': 4.5, 'Sony ILCE-7RM3': 4.5,
    'Sony ILCE-7RM3A': 4.5, 'Sony ILCE-7RM4': 3.76, 'Sony ILCE-7RM4A': 3.76, 'Sony ILCE-7RM5': 3.76, 'Sony ILCE-7S': 8.4,
    'Sony ILCE-7SM2': 8.4, 'Sony ILCE-7SM3': 8.4, 'Sony ILCE-7CM2': 5.12, 'Sony ILCE-7C': 5.93, 'Sony ILCE-6000': 3.9,
    'Sony ILCE-6400': 3.9, 'Sony ILCE-6600': 3.9, 'Fujifilm X-T3': 3.76, 'Fujifilm X-T4': 3.76, 'Fujifilm X-T30': 3.76,
    'Fujifilm X-T5': 3.04, 'Fujifilm X-H2': 3.04, 'Fujifilm X-S10': 3.76,
}
# sensors in the SPCC database (exact names) or the chip the camera is known to use
SPCC_SENSOR = {'Sony ILCE-7M3': 'Sony IMX410', 'Sony ILCE-7C': 'Sony IMX410', 'Nikon Z 6': 'Sony IMX410',
               'Nikon Z 6_2': 'Sony IMX410', 'Sony ILCE-7RM4': 'Sony IMX455', 'Sony ILCE-7RM4A': 'Sony IMX455',
               'Sony ILCE-7RM5': 'Sony IMX455'}
SPCC_DSLR = ['Canon EOS 1D Mark III', 'Canon EOS 20D', 'Canon EOS 300D', 'Canon EOS 40D', 'Canon EOS 500D',
             'Canon EOS 50D', 'Canon EOS 600D', 'Canon EOS 60D', 'Nikon D200', 'Nikon D3', 'Nikon D300s', 'Nikon D3X',
             'Nikon D40', 'Nikon D50', 'Nikon D500', 'Nikon D5100', 'Nikon D700', 'Nikon D7200', 'Nikon D750',
             'Nikon D80', 'Nikon D90']
# raw black level (raw.py does not take it off), one number for a whole maker: right for the cameras of today, wrong for many older
# ones (Canon 5D 128, 40D 1024). New projects ask the file itself: raw_black(own=True)
BLACK = {'canon': 2048, 'sony': 512, 'fujifilm': 1024, 'olympus': 256, 'panasonic': 128, 'pentax': 512}
NIKON_BLACK600 = ('D750', 'D780', 'D810', 'D850', 'D500', 'D7500', 'D5600', 'Z ')


def _norm(cam):
    return re.sub(r'\s+', ' ', (cam or '').strip())


def orientation(files):
    """EXIF orientation of the first RAW that has one, when the camera was turned: 3 (upside down), 6 or 8 (portrait).
    -> that number, or None"""
    for f in files or []:
        if Path(f).is_dir():
            f = next((g for g in sorted(Path(f).iterdir()) if g.suffix.lower() in RAW_EXT), f)
        if Path(f).suffix.lower() in RAW_EXT:
            o = read_exif(f).get('orientation')
            return int(o) if o in (3, 6, 8) else None
    return None


def upright(d, orient):
    """rows as in a FITS file (bottom-up) turned as the camera was held"""
    import numpy as np
    if orient not in (3, 6, 8):
        return d
    k = {3: 2, 6: -1, 8: 1}[orient]                         # turns, counter-clockwise, of the picture as seen
    return np.flip(np.rot90(np.flip(d, -2), k, axes=(-2, -1)), -2)


def upright_fits(path, orient, log=lambda *_: None):
    """Turn a FITS made of a RAW file so that it stands as the camera held it (once: the header remembers)."""
    import numpy as np
    from astropy.io import fits
    if orient not in (3, 6, 8):
        return
    with fits.open(path, memmap=False) as hl:                # Windows cannot replace a file that is still mapped
        h, d = hl[0].header.copy(), np.array(hl[0].data)
    if h.get('ASUPRIGH'):
        return
    d = upright(d, orient)
    h['ASUPRIGH'] = (orient, 'turned upright from EXIF')
    fits.writeto(path, np.ascontiguousarray(d), h, overwrite=True)
    log(f'   ảnh chụp {"ngược" if orient == 3 else "dọc"}: đã xoay cho đứng như lúc cầm máy')


def pixel_size(camera):
    cam = _norm(camera)
    if cam in PIXEL_UM:
        return PIXEL_UM[cam]
    low = {k.lower(): v for k, v in PIXEL_UM.items()}
    return low.get(cam.lower())


def spcc_sensor(camera):
    cam = _norm(camera)
    if cam in SPCC_SENSOR:
        return SPCC_SENSOR[cam]
    for s in SPCC_DSLR:
        if s.lower() == cam.lower():
            return s
    return None


def black_level(camera):
    cam = _norm(camera)
    make = cam.split(' ')[0].lower()
    if make == 'nikon':
        return 600 if any(k in cam for k in NIKON_BLACK600) else 0
    return BLACK.get(make)


def raw_black(path, own=False):
    """Black level the camera wrote into this RAW file (Nikon maker note, tag 0x3D), else the table above, else None.
    own (new projects, `file_black`): what LibRaw has for this very file goes first. With 2048 taken off a Canon 5D, which has 128, whole
    pictures came out black. Where the two nearly agree the number above stays: LibRaw's wavers from frame to frame (Fujifilm X-T5
    1020 to 1023), and once it was wrong (2145 in a DNG made of 5D Mark III video, its darkest readings are 2063)"""
    said = _said_black(path)
    if own:
        from . import raw
        try:
            real = raw.black(path)
        except (OSError, ValueError, AttributeError):
            real = None
        if real is not None and not (said and abs(real - said) < said / 10):
            return real
    return said


def _said_black(path):
    with open(path, 'rb') as fh:
        buf = fh.read(1 << 20)
    i = buf.find(b'Nikon\0\2')
    try:
        if i > 0:
            base = i + 10
            end = {b'II': '<', b'MM': '>'}[buf[base:base + 2]]
            o = base + struct.unpack(end + 'I', buf[base + 4:base + 8])[0]
            for k in range(struct.unpack(end + 'H', buf[o:o + 2])[0]):
                tag, _typ, cnt, off = struct.unpack(end + 'HHII', buf[o + 2 + 12 * k:o + 14 + 12 * k])
                if tag == 0x3D and cnt == 4:
                    return sum(struct.unpack(end + '4H', buf[base + off:base + off + 8])) / 4
    except (KeyError, struct.error):
        pass
    return black_level(read_exif(path).get('camera'))


def colour_matrix(path):
    """3 x 3 matrix from this camera's colours (white balanced) to sRGB, from LibRaw (raw.py): it knows nearly every camera.
    A sensor's own colours are mixed and look pale without it. path: a RAW file, or the folder it is in. None when it is no RAW,
    or the camera is unknown."""
    return _raw_colour(path)[0]


def shot_balance(path):
    """The white balance the camera wrote into this RAW file: gains (R, G, B), the smallest is 1; None when there is none"""
    return _raw_colour(path)[1]


def white_level(path):
    """The reading of a burnt pixel of this camera, black level included, as LibRaw knows it; None when it does not"""
    return _raw_colour(path)[2]


def daylight(path):
    """The white balance for daylight that LibRaw has for this model as it left the factory: gains (R, G, B), green is 1; or None"""
    return _raw_colour(path)[3]


def _raw_colour(path):
    """-> matrix or None, white balance as shot or None, the reading of a burnt pixel or None, daylight balance or None"""
    import numpy as np

    from . import raw
    path = Path(path)
    if path.is_dir():
        path = next((f for f in sorted(path.iterdir()) if f.suffix.lower() in RAW_EXT), path)
    if path.suffix.lower() not in RAW_EXT:
        return None, None, None, None
    try:
        m, wb, white, sun = raw.facts(path)
    except (OSError, ValueError, AttributeError):
        return None, None, None, None
    # each row adds up to 1 (white stays white); the identity means that LibRaw does not know this camera
    good = np.isfinite(m).all() and np.abs(m.sum(1) - 1).max() < 0.02 and 0.1 < np.abs(m - np.eye(3)).max() < 3
    fair = np.isfinite(wb).all() and wb.min() > 0 and wb.max() < 12 * wb.min()
    return m if good else None, wb / wb.min() if fair else None, white if white > 1000 else None, \
        sun / sun[1] if np.isfinite(sun).all() and sun.min() > 0 else None


def maker_colour(rgb, gains, m, top):
    """Linear picture as the sensor gave it -> linear sRGB with the maker's numbers and nothing else: the white balance as shot,
    then the matrix of the camera. top: the light at which a pixel is burnt; it comes out white, as in every RAW converter.
    Only a colour sRGB cannot hold is changed: paler in its own hue, just as far as it has to be."""
    import numpy as np
    y = np.minimum(rgb * np.asarray(gains, np.float32), top) @ np.asarray(m, np.float32).T
    g, low = np.maximum(y @ np.array([.25, .5, .25], np.float32), 0)[..., None], y.min(-1, keepdims=True)
    y = np.where(low < 0, g + (y - g) * (g / np.maximum(g - low, 1e-12)), y)
    return np.clip(y, 0, top).astype(np.float32)


def true_colour(rgb, m, top=None):
    """linear picture in the camera's colours, white balanced -> linear sRGB. top: the light at which a pixel is burnt.
    A burnt pixel lost its colour: the matrix fades out towards it, else lamps turn pink. A colour outside sRGB goes
    paler in its own hue: cutting off its negative channel turned blue lamps violet"""
    import numpy as np
    lum = np.array([.25, .5, .25], np.float32)
    y = _no_deep_blue(rgb @ np.asarray(m, np.float32).T)
    if top:
        t = np.clip((rgb.max(-1, keepdims=True) / top - .5) * 2, 0, 1)
        y += (rgb - y) * (t * t * (3 - 2 * t))
    g, low = np.maximum(y @ lum, 0)[..., None], y.min(-1, keepdims=True)
    y = np.where(low < 0, g + (y - g) * (g / np.maximum(g - low, 1e-12)), y)
    return np.clip(y, 0, top).astype(np.float32)


def true_sky_colour(rgb, m, grain=False):
    """true_colour() for a deep-sky picture, whose black is the sky and not 0: the sky level and its grey stay where they
    are, the light above it gets its real colour. Noise may go below the sky, so nothing is cut off there. grain: see _no_green()"""
    import numpy as np
    med = np.median(rgb[::3, ::3], (0, 1)).astype(np.float32)
    top = np.percentile(rgb[::2, ::2], 99.998, (0, 1)).astype(np.float32)
    t = np.clip((((rgb - med) / np.maximum(top - med, 1e-9)).max(-1, keepdims=True) - .5) * 2, 0, 1)
    y = (rgb - med) @ np.asarray(m, np.float32).T + med
    d = y - med
    x = d[::3, ::3].mean(2)
    noise = 1.4826 * float(np.median(np.abs(x - np.median(x)))) + 1e-9
    y = _no_green(_no_deep_blue(d, noise), grain) + med
    return np.maximum(y + (rgb - y) * (t * t * (3 - 2 * t)), 0).astype(np.float32)          # burnt cores keep their colour


def _no_deep_blue(d, noise=0.0):
    """The hottest stars have about 2.6 times as much blue as red. The matrix pushed the violet fringe a lens leaves around
    bright stars, and lamps, far past that: an electric blue ring. Such light goes paler until it is as blue as a hot star.
    Teal light (oxygen: as much green as blue) stays. noise: of the sky, whose grain is left alone"""
    import numpy as np
    r, g, b = d[..., 0], d[..., 1], d[..., 2]
    lum = np.maximum(.25 * r + .5 * g + .25 * b, 1e-9)
    s = np.clip(.62 * lum / np.maximum(.38 * (b - lum) - (r - lum), 1e-9), 0, 1)
    step = lambda v, lo, hi: (lambda t: t * t * (3 - 2 * t))(np.clip((v - lo) / (hi - lo), 0, 1))  # noqa: E731
    w = step(b / np.maximum(g, 1e-9), 1.05, 1.35) * (step(lum / noise, 4, 12) if noise else 1)
    s = np.where((b > r) & (r < .38 * b), 1 + (s - 1) * w, 1)[..., None]
    return (lum[..., None] + (d - lum[..., None]) * s).astype(np.float32)


def _no_green(d, grain=False):
    """Light above the sky, linear sRGB: starlight runs red - orange - white - blue and is never green, but a balance a few
    percent off, enlarged by the matrix, turned M31 green. Green above what a star of that warmth has is taken off. Light
    with little red (oxygen, comets) really is green or teal and stays. grain: see _wide_green()"""
    import cv2
    import numpy as np
    s = cv2.GaussianBlur(d, (0, 0), 6)
    lum = s.mean(2)
    x = lum[::4, ::4]
    noise = 1.4826 * float(np.median(np.abs(x - np.median(x)))) + 1e-9
    r, g, b = (np.maximum(s[..., i], 1e-9) for i in range(3))
    # ln(R B / G^2) of black bodies of 3500 to 15000 K against their ln(B / R)
    warm = np.interp(np.log(b / r), [-1.15, -.40, .14, .52, .78, .97], [-.31, -.10, .04, .12, .20, .25]).astype(np.float32)
    keep = np.minimum(np.sqrt(r * b) * np.exp(-warm / 2) / g, 1)
    step = lambda v, lo, hi: (lambda t: t * t * (3 - 2 * t))(np.clip((v - lo) / (hi - lo), 0, 1))  # noqa: E731
    w = step(lum / noise, 2, 8) * step(r / g, .7, .9)
    out = d.copy()
    out[..., 1] *= 1 + (keep - 1) * w
    if grain:
        out[..., 1] -= _wide_green(s, lum, w, grain >= 2)
    return out


def _wide_green(s, lum, done, dark=False):
    """The green _no_green() leaves in the faint rim of a wide galaxy. The noise of a picture is measured by its spread, and M31 fills
    the frame, so that was the galaxy: 3.4 times the noise. Here it is what points a little apart differ by. Faint light has two traps,
    both seen on M42. Hydrogen in a sky the lens made green turned magenta: so only light as warm as old stars and no redder (red over
    green tells hydrogen, blue over red such sky; M31's rim has .8 to 1.1 and .5 to .85). And the glow of a warm star passed for a
    galaxy, which drew violet rings: so stars are taken out first, and what is subtracted is as smooth as the wide light itself.
    dark (grain: 2): the light is counted from the darkest fifth of the frame. The middle value of a frame full of M31 is not the sky, and
    is off by another amount in each colour: with the matrix of a Dwarf 3 the rim had .64 to .81 of red over green and passed for
    oxygen. From the dark part the rim has .82 to .99 and M110 .81, with .67 to .94 of blue over red; the hydrogen of Orion in its
    green sky has .70 to .84 and 1.03 to 1.19, and must keep its green. So must what the two limits from the middle value hold back"""
    import cv2
    import numpy as np
    from .cleanlook import _grain
    H, W = lum.shape
    size = (max(1, round(W / 12)), max(1, round(H / 12)))
    a = cv2.resize(s, size, interpolation=cv2.INTER_AREA)
    a = cv2.GaussianBlur(cv2.medianBlur(a, 5), (0, 0), 1)      # 60 px wide: a star and its glow are less than half of that
    red, blue = (np.maximum(a[..., i], 1e-9) / np.maximum(a[..., j], 1e-9) for i, j in ((0, 1), (2, 0)))
    if dark:
        y = a.mean(2)
        a = a - np.median(a[y <= np.percentile(y, 20)], 0)
    r, g, b = (np.maximum(a[..., i], 1e-9) for i in range(3))
    warm = np.interp(np.log(b / r), [-1.15, -.40, .14, .52, .78, .97], [-.31, -.10, .04, .12, .20, .25])
    keep = np.minimum(np.sqrt(r * b) * np.exp(-warm / 2) / g, 1)
    step = lambda v, lo, hi: (lambda t: t * t * (3 - 2 * t))(np.clip((v - lo) / (hi - lo), 0, 1))  # noqa: E731
    star = (step(r / g, .65, .8) * (1 - step(b / r, .92, 1.04))) if dark else step(r / g, .7, .9)
    star = star * (1 - step(red, 1.05, 1.2)) * (1 - step(blue, .85, 1.05)) * step(keep, .6, .7)
    off = g * (1 - keep) * star * step(a.mean(2) / _grain(lum), 2, 8) * (1 - cv2.resize(done, size, interpolation=cv2.INTER_AREA))
    return cv2.resize(cv2.GaussianBlur(off.astype(np.float32), (0, 0), 1), (W, H), interpolation=cv2.INTER_LINEAR)


# ---------------------------------------------------------------- object names -> coordinates
_CAT = None


_SIZED = None


def _catalog():
    global _CAT
    if _CAT is not None:
        return _CAT
    _CAT = {}
    from . import tools
    base = tools.DATA / 'catalogue'
    for name in ('messier', 'ngc', 'ic', 'sh2', 'ldn'):
        f = base / f'{name}.csv'
        if not f.exists():
            continue
        with open(f, encoding='utf-8', errors='replace') as fh:
            for r in csv.DictReader(fh):
                try:
                    ra, dec = float(r['ra']), float(r['dec'])
                except (KeyError, ValueError):
                    continue
                for n in [r.get('name', '')] + (r.get('alias') or '').split('/'):
                    k = _key(n)
                    if k and k not in _CAT:
                        _CAT[k] = (ra, dec, r.get('name', n))
    return _CAT


def _key(s):
    return re.sub(r'[^a-z0-9]', '', (s or '').lower())


def catalogue_objects():
    """[(name, ra, dec, diameter in arc minutes, alias)] of everything in the catalogue that has a size: Messier, NGC, IC"""
    global _SIZED
    if _SIZED is None:
        from . import tools
        _SIZED = []
        for name in ('messier', 'ngc', 'ic'):
            f = tools.DATA / 'catalogue' / f'{name}.csv'
            if not f.exists():
                continue
            with open(f, encoding='utf-8', errors='replace') as fh:
                for r in csv.DictReader(fh):
                    try:
                        _SIZED.append((r['name'], float(r['ra']), float(r['dec']), float(r['diameter']), r.get('alias') or ''))
                    except (KeyError, TypeError, ValueError):
                        continue
    return _SIZED


def lookup(name):
    """'M42', 'M 42', 'Orion nebula', 'NGC 7000' -> (ra_deg, dec_deg, catalogue name) or None."""
    if not name:
        return None
    cat = _catalog()
    k = _key(name)
    if k in cat:
        return cat[k]
    m = re.match(r'^(m|ngc|ic|sh2|ldn)0*(\d+)$', k)
    if m and _key(m.group(1) + m.group(2)) in cat:
        return cat[_key(m.group(1) + m.group(2))]
    hits = [v for kk, v in cat.items() if len(k) >= 5 and k in kk]
    return hits[0] if hits else None


_AFTER_SCAN = re.compile(rb'\xff[^\x00\xd0-\xd7\xff]')       # the first marker that ends a run of coded picture data


def _jpeg_at(data, i):
    """Walk the JPEG that starts at byte i from marker to marker, so that what is stored inside its header (the EXIF thumbnail is a
    whole JPEG of its own) does not count as its end. -> (end, True when it is a picture to look at), or None when it is no JPEG.
    Not to look at: lossless data (the raw picture itself in DNG and CR2) and the gain map phones add for HDR screens."""
    k, photo, gain = i + 2, False, False
    while k + 4 <= len(data) and data[k] == 0xFF:
        m = data[k + 1]
        if m == 0xFF:                            # padding
            k += 1
            continue
        if m == 0xD9:
            return k + 2, photo and not gain
        if m == 1 or 0xD0 <= m <= 0xD7:          # markers without a length
            k += 2
            continue
        size = struct.unpack('>H', data[k + 2:k + 4])[0]
        if m < 0xC0 or m == 0xD8 or size < 2:
            return None
        part = data[k + 4:k + 2 + size]
        if m in (0xC0, 0xC1, 0xC2):
            photo = part[:1] == b'\x08' and part[5:6] == b'\x03'         # one channel: the readings of old PowerShots (G3) are kept that way
        elif m == 0xC3:                          # lossless: only its end is of interest
            j = data.find(b'\xff\xd9', k)
            return (j + 2, False) if j > 0 else None
        elif m == 0xE1 and b'GainMapMax' in part or m == 0xE2 and part.startswith(b'urn:iso:std:iso:ts:21496:-1\0') and len(part) > 40:
            gain = True                          # its own numbers; the photo it belongs to only says that there is one
        k += 2 + size
        if m == 0xDA:
            s = _AFTER_SCAN.search(data, k)
            if not s:
                return None
            k = s.start()
    return (k + 2, photo and not gain) if data[k:k + 2] == b'\xff\xd9' else None


def _raf_jpeg(path):
    """Fujifilm: the header of the file says where the camera's JPEG lies. That JPEG carries the camera's whole EXIF, a thumbnail and
    pieces that look like the start of another one, so a search through the bytes finds the wrong thing or nothing (X-T5).
    It comes back without its turn mark: like the preview of other cameras it lies as the sensor does, the caller turns it"""
    with open(path, 'rb') as fh:
        head = fh.read(92)
        if head[:15] != b'FUJIFILMCCD-RAW' or len(head) < 92:
            return None
        at, n = struct.unpack('>2I', head[84:92])
        fh.seek(at)
        jpg = bytearray(fh.read(n))
    if len(jpg) < n or jpg[:3] != b'\xff\xd8\xff':
        return None
    t = jpg.find(b'Exif\0\0', 0, 64) + 6
    if t > 5 and jpg[t:t + 2] in (b'II', b'MM'):
        e = '<' if jpg[t:t + 2] == b'II' else '>'
        try:
            d = t + struct.unpack_from(e + 'I', jpg, t + 4)[0]
            for i in range(struct.unpack_from(e + 'H', jpg, d)[0]):
                if struct.unpack_from(e + 'H', jpg, d + 2 + 12 * i)[0] == 0x112:
                    struct.pack_into(e + 'H', jpg, d + 10 + 12 * i, 1)
        except struct.error:
            pass
    return bytes(jpg)


def embedded_jpeg(path):
    """Largest JPEG preview embedded in a RAW file (bytes) or None; raw.look() is what the app shows. Cameras store a full-size or
    near-full-size preview, which is enough for a first look without demosaicing.
    It lies as the sensor does. Phones and Fujifilm write into it as well how the camera was held, and OpenCV turns such a picture
    by itself: decode it with IMREAD_IGNORE_ORIENTATION, or it is turned twice."""
    p = Path(path)
    if p.suffix.lower() not in RAW_EXT:
        return None
    if p.suffix.lower() == '.raf':
        jpg = _raf_jpeg(p)
        if jpg:
            return jpg
    data = p.read_bytes()
    best, i = (0, 0), data.find(b'\xff\xd8\xff')
    while i >= 0:
        end, look = _jpeg_at(data, i) or (i + 2, False)
        if look and end - i > best[1] - best[0]:
            best = i, end
        i = data.find(b'\xff\xd8\xff', end)
    return data[best[0]:best[1]] if best[1] - best[0] > 20000 else None
