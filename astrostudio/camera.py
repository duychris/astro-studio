"""Camera (DSLR / mirrorless) helpers: read RAW EXIF without extra libraries, sort frames into
lights / darks / flats / bias, camera tables (pixel size, black level, SPCC sensor) and an offline
object-name lookup from Siril's own catalogues."""
import csv
import re
import struct
from pathlib import Path

RAW_EXT = ('.nef', '.nrw', '.arw', '.srf', '.sr2', '.cr2', '.cr3', '.crw', '.raf', '.dng', '.orf', '.rw2', '.pef',
           '.srw', '.3fr', '.iiq', '.erf', '.mef', '.mos', '.x3f')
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
        raw = buf[voff:voff + ln]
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
            _ifd(buf, base, base + val, end, out, depth + 1)
        else:
            out[name] = val


def _tiff(buf, base):
    end = {b'II': '<', b'MM': '>'}.get(buf[base:base + 2])
    if not end:
        return {}
    out = {}
    _ifd(buf, base, base + struct.unpack(end + 'I', buf[base + 4:base + 8])[0], end, out)
    return out


def read_exif(path):
    """-> dict(make, model, exposure s, iso, focal mm, date) for TIFF-based raws, CR3, RAF and DNG."""
    p = Path(path)
    with open(p, 'rb') as fh:
        buf = fh.read(1 << 20)
    out = {}
    ext = p.suffix.lower()
    if ext == '.cr3':
        for box in (b'CMT1', b'CMT2'):          # CMT1 = IFD0 (make/model), CMT2 = Exif IFD
            i = buf.find(box)
            if i > 0:
                t = _tiff(buf, i + 4)
                if box == b'CMT2' and not t:
                    pass
                out.update({k: v for k, v in t.items() if k not in out})
                if box == b'CMT2':
                    end = {b'II': '<', b'MM': '>'}.get(buf[i + 4:i + 6])
                    if end:
                        o2 = {}
                        _ifd(buf, i + 4, i + 4 + struct.unpack(end + 'I', buf[i + 8:i + 12])[0], end, o2)
                        out.update({k: v for k, v in o2.items() if k not in out})
    elif ext == '.raf':
        j = buf.find(b'Exif\0\0')
        if j > 0:
            out = _tiff(buf, j + 6)
    else:
        out = _tiff(buf, 0)
        if not out and buf[:4] == b'IIRO':                 # Olympus ORF
            out = _tiff(b'II*\0' + buf[4:], 0)
        if not out and buf[:4] == b'IIU\0':                # Panasonic RW2
            out = _tiff(b'II*\0' + buf[4:], 0)
    if 'model' in out and 'make' in out and not out['model'].lower().startswith(out['make'].split()[0].lower()):
        out['camera'] = f"{out['make'].split()[0].title()} {out['model']}"
    elif 'model' in out:
        out['camera'] = out['model']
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


def find_frames(folder, max_depth=2):
    folder = Path(folder)
    out = []

    def walk(d, depth):
        try:
            for e in sorted(d.iterdir()):
                if e.is_dir() and depth < max_depth and not e.name.startswith(('.', '_')) and e.name not in ('cache', 'process'):
                    walk(e, depth + 1)
                elif e.is_file() and e.suffix.lower() in RAW_EXT + FITS_EXT:
                    out.append(e)
        except PermissionError:
            pass
    walk(folder, 0)
    return out


def scan_camera(folder, skip=()):
    """Group camera frames by (folder, role guess, camera, exposure, ISO).
    Frames with no name hint: the most common exposure is the light; others guessed by exposure
    (very short = bias, short = flat, same as light = dark if in a different folder).
    skip: files to leave out (already-stacked images found by scan.stacked_fits)."""
    skip = {str(s) for s in skip}
    files = [f for f in find_frames(folder) if str(f) not in skip and (f.suffix.lower() in RAW_EXT
             or not re.search(r'stack|master|result|final|^r_|^pp_', f.stem, re.I))]
    groups = {}
    for f in files:
        ex = read_exif(f) if f.suffix.lower() in RAW_EXT else {}
        exp = round(float(ex.get('exposure') or 0), 4)
        key = (str(f.parent), guess_role(f, folder), ex.get('camera', ''), exp, int(ex.get('iso') or 0))
        g = groups.setdefault(key, {'folder': str(f.parent), 'role': key[1], 'camera': key[2], 'exp': exp,
                                     'iso': key[4], 'focal': ex.get('focal'), 'files': [], 'date': ex.get('date', '')})
        g['files'].append(str(f))
    rows = sorted(groups.values(), key=lambda g: (-len(g['files'])))
    named = [g for g in rows if g['role']]
    light_exp = next((g['exp'] for g in named if g['role'] == 'light'), None)
    if light_exp is None and rows:
        light_exp = max(rows, key=lambda g: (len(g['files']) * (g['exp'] >= 1), g['exp']))['exp']
    for g in rows:
        if g['role']:
            continue
        if g['exp'] and g['exp'] <= 1 / 1000:
            g['role'] = 'bias'
        elif g['exp'] and g['exp'] < 1 and (light_exp or 0) >= 2:
            g['role'] = 'flat'
        else:
            g['role'] = 'light'
    for g in rows:
        g['n'] = len(g['files'])
    return rows


# ---------------------------------------------------------------- camera tables
PIXEL_UM = {
    'Nikon D600': 5.95, 'Nikon D610': 5.95, 'Nikon D750': 5.95, 'Nikon D780': 5.94, 'Nikon Z 6': 5.94, 'Nikon Z 6_2': 5.94,
    'Nikon Z 5': 5.95, 'Nikon Zf': 5.94, 'Nikon D800': 4.88, 'Nikon D800E': 4.88, 'Nikon D810': 4.88, 'Nikon D810A': 4.88,
    'Nikon D850': 4.35, 'Nikon Z 7': 4.35, 'Nikon Z 7_2': 4.35, 'Nikon Z 8': 4.35, 'Nikon Z 9': 4.35, 'Nikon D700': 8.45,
    'Nikon D3X': 5.94, 'Nikon D5100': 4.78, 'Nikon D7000': 4.78, 'Nikon D90': 5.5, 'Nikon D5300': 3.89,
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
# sensors in Siril's SPCC database (exact names) or the chip the camera is known to use
SPCC_SENSOR = {'Sony ILCE-7M3': 'Sony IMX410', 'Sony ILCE-7C': 'Sony IMX410', 'Nikon Z 6': 'Sony IMX410',
               'Nikon Z 6_2': 'Sony IMX410', 'Sony ILCE-7RM4': 'Sony IMX455', 'Sony ILCE-7RM4A': 'Sony IMX455',
               'Sony ILCE-7RM5': 'Sony IMX455'}
SPCC_DSLR = ['Canon EOS 1D Mark III', 'Canon EOS 20D', 'Canon EOS 300D', 'Canon EOS 40D', 'Canon EOS 500D',
             'Canon EOS 50D', 'Canon EOS 600D', 'Canon EOS 60D', 'Nikon D200', 'Nikon D3', 'Nikon D300s', 'Nikon D3X',
             'Nikon D40', 'Nikon D50', 'Nikon D500', 'Nikon D5100', 'Nikon D700', 'Nikon D7200', 'Nikon D750',
             'Nikon D80', 'Nikon D90']
# raw black level as Siril reads it (not subtracted by Siril); only used to calibrate flats when no bias exists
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


def upright_fits(path, orient, log=lambda *_: None):
    """Turn a FITS written by Siril so that it stands as the camera held it (once: the header remembers)."""
    import numpy as np
    from astropy.io import fits
    if orient not in (3, 6, 8):
        return
    with fits.open(path, memmap=False) as hl:                # Windows cannot replace a file that is still mapped
        h, d = hl[0].header.copy(), np.array(hl[0].data)
    if h.get('ASUPRIGH'):
        return
    k = {3: 2, 6: -1, 8: 1}[orient]                         # turns, counter-clockwise, of the picture as seen
    d = np.flip(np.rot90(np.flip(d, -2), k, axes=(-2, -1)), -2)         # FITS rows run bottom-up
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


def raw_black(path):
    """Black level the camera wrote into this RAW file (Nikon maker note, tag 0x3D), else the table above, else None."""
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


# ---------------------------------------------------------------- object names -> coordinates
_CAT = None


def _catalog():
    global _CAT
    if _CAT is not None:
        return _CAT
    _CAT = {}
    base = None
    for c in (Path(r'C:\Program Files\Siril\share\siril\catalogue'), Path('/usr/share/siril/catalogue')):
        if c.is_dir():
            base = c
            break
    if not base:
        return _CAT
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


def embedded_jpeg(path, max_bytes=60 << 20):
    """Largest JPEG preview embedded in a RAW file (bytes) or None. Cameras store a full-size or
    near-full-size preview, which is enough for a first look without demosaicing."""
    p = Path(path)
    if p.suffix.lower() not in RAW_EXT:
        return None
    data = p.read_bytes()[:max_bytes]
    best, i = None, data.find(b'\xff\xd8\xff')
    while i >= 0:
        j = data.find(b'\xff\xd9', i)
        while j > 0 and j - i < 1500:            # skip tiny thumbnails' early EOI
            j = data.find(b'\xff\xd9', j + 2)
        if j < 0:
            break
        if best is None or (j - i) > len(best):
            best = data[i:j + 2]
        i = data.find(b'\xff\xd8\xff', j)
    return best if best and len(best) > 20000 else None
