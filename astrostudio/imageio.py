"""Image I/O helpers. FITS from Siril is (C, H, W) stored bottom-up; working arrays are H x W x 3 RGB top-down."""
from pathlib import Path
import numpy as np
import cv2
from astropy.io import fits


def int32_to_unit(raw):
    """32-bit integer pixels (DeepSkyStacker's '32-bit integer' files) -> float32 in [0, 1]. Full scale is the whole integer
    range, unless every value fits 16 bits: then it is 16-bit data in a wider file."""
    top = 65535.0 if raw.max() <= 65535 else float(np.iinfo(raw.dtype).max)
    return raw.astype(np.float32) / np.float32(top)


def fits_int32_to_float(src, dst):
    """A 32-bit integer FITS -> a float copy in [0, 1] at `dst`, header kept (WCS, camera). False = other kind, nothing written."""
    if fits.getheader(src).get('BITPIX') != 32:
        return False
    raw, hdr = fits.getdata(src, header=True)
    for k in ('BZERO', 'BSCALE', 'DATAMIN', 'DATAMAX'):
        hdr.remove(k, ignore_missing=True)
    fits.writeto(dst, int32_to_unit(raw), hdr, overwrite=True)
    return True


def load_fits_rgb(path):
    raw = fits.getdata(path)
    wide = raw.dtype.kind in 'iu' and raw.dtype.itemsize == 4
    a = int32_to_unit(raw) if wide else raw.astype(np.float32)
    if wide:
        pass
    elif np.issubdtype(raw.dtype, np.integer) or a.max() > 2.0:   # 16-bit FITS -> [0, 1]
        a /= 65535.0
    if a.ndim == 2:
        a = np.stack([a] * 3)
    return np.flipud(np.transpose(a, (1, 2, 0))).copy()


def autostretch(a, sky=0.2, plain=False):
    """Linked auto-stretch of a linear RGB image for previews: one black point and one asinh for all channels,
    so colour casts stay visible; the sky median lands near `sky`. plain: the black point is the darkest place, so shadows are
    not cut off, for pictures shown as they left the stack."""
    lum = a.mean(2)
    med = float(np.median(lum))
    mad = float(np.median(np.abs(lum - med))) * 1.4826
    bp = med - 2.8 * mad
    if plain:
        bp = min(bp, .9 * float(np.percentile(lum, .1)))
    y = np.clip((a - bp) / max(1e-6, 1 - bp), 0, 1)
    m = float(np.median(np.clip((lum - bp) / max(1e-6, 1 - bp), 0, 1)))
    k = 1.0
    if 0 < m < sky:   # pick k so the sky median lands near `sky`
        lo, hi = 1.0, 1e5
        for _ in range(50):
            k = (lo * hi) ** 0.5
            lo, hi = (k, hi) if np.arcsinh(k * m) / np.arcsinh(k) < sky else (lo, k)
    return np.arcsinh(k * y) / np.arcsinh(k)


TIFF_EXT = ('.tif', '.tiff')
TIFF_COLOR_MARK = 'Astro Studio ASTCOLOR'


def imread(path, flags=cv2.IMREAD_COLOR):
    """cv2.imread that works on non-ASCII Windows paths; returns None on missing or unreadable files."""
    try:
        buf = np.fromfile(str(path), np.uint8)
    except OSError:
        return None
    if buf.size == 0:
        return None
    try:
        return cv2.imdecode(buf, flags)
    except cv2.error:
        return None


def imwrite(path, img, params=()):
    """cv2.imwrite that works on non-ASCII Windows paths; raises OSError on failure."""
    p = Path(path)
    ext = p.suffix
    if not ext:
        raise OSError(f'cannot write {path}: missing file extension')
    try:
        ok, buf = cv2.imencode(ext, img, list(params)) if params else cv2.imencode(ext, img)
    except cv2.error as e:
        raise OSError(f'cannot encode {path}: {e}') from e
    if not ok:
        raise OSError(f'cannot encode {path}')
    buf.tofile(str(p))
    return True


def set_tiff_software(buf, text=TIFF_COLOR_MARK):
    """Append a new IFD to a classic 32-bit TIFF buffer with Software (tag 305) set to `text`, keeping all existing tags."""
    import struct
    data = bytearray(buf)
    if len(data) < 8 or bytes(data[:2]) not in (b'II', b'MM'):
        raise ValueError('not a TIFF buffer')
    end = '<' if data[:2] == b'II' else '>'
    if struct.unpack_from(end + 'H', data, 2)[0] != 42:
        raise ValueError('not a classic 32-bit TIFF')
    ifd_off = struct.unpack_from(end + 'I', data, 4)[0]
    if ifd_off + 2 > len(data):
        raise ValueError('truncated TIFF IFD')
    n = struct.unpack_from(end + 'H', data, ifd_off)[0]
    pos = ifd_off + 2
    if pos + 12 * n + 4 > len(data):
        raise ValueError('truncated TIFF IFD')
    entries = []
    for i in range(n):
        raw = bytes(data[pos + 12 * i:pos + 12 * i + 12])
        tag = struct.unpack_from(end + 'H', raw, 0)[0]
        if tag != 305:
            entries.append((tag, raw))
    next_ifd = struct.unpack_from(end + 'I', data, pos + 12 * n)[0]
    val = text.encode('ascii') + b'\x00'
    if len(val) <= 4:
        ent = struct.pack(end + 'HHI', 305, 2, len(val)) + val.ljust(4, b'\x00')
    else:
        if len(data) % 2:
            data.append(0)
        val_off = len(data)
        data.extend(val)
        ent = struct.pack(end + 'HHII', 305, 2, len(val), val_off)
    entries.append((305, ent))
    entries.sort(key=lambda e: e[0])
    if len(data) % 2:
        data.append(0)
    new_ifd_off = len(data)
    data.extend(struct.pack(end + 'H', len(entries)))
    for _, raw in entries:
        data.extend(raw)
    data.extend(struct.pack(end + 'I', next_ifd))
    struct.pack_into(end + 'I', data, 4, new_ifd_off)
    return bytes(data)


def read_tiff_any(path):
    """8 / 16 / 32-bit TIFF, grey or colour -> (float32 H x W x 3 in [0, 1] top-down, bits per sample)."""
    a = imread(path, cv2.IMREAD_UNCHANGED)
    if a is None:
        raise ValueError(f'cannot read {path}')
    bits = {np.dtype(np.uint8): 8, np.dtype(np.uint16): 16}.get(a.dtype, 32)
    if a.ndim == 2:
        a = np.stack([a] * 3, -1)
    a = a[..., :3][..., ::-1]                                  # drop alpha, BGR -> RGB
    if a.dtype.kind in 'iu' and bits == 32:
        a = int32_to_unit(a.view(np.uint32) if a.dtype == np.int32 else a)      # some OpenCV versions hand unsigned over as signed
    a = a.astype(np.float32)
    if bits == 8:
        a /= 255.0
    elif bits == 16:
        a /= 65535.0
    elif np.nanmax(a) > 1.5:                                        # float TIFF written on a 0..65535 scale
        a /= 65535.0
    return fill_bad(np.ascontiguousarray(a)), bits


def has_profile(path):
    """Does this TIFF carry a colour profile or our Software mark? Then its colours are already real sRGB.
    So has the app itself in a stack it exported (stackfile.py marks that FITS and TIFF)."""
    if Path(path).suffix.lower() in ('.fit', '.fits', '.fts'):
        return bool(fits.getheader(path).get('ASTCOLOR'))
    if Path(path).suffix.lower() not in TIFF_EXT:
        return False
    import struct
    try:
        with open(path, 'rb') as fh:
            head = fh.read(8)
            if len(head) < 8:
                return False
            end = {b'II': '<', b'MM': '>'}[head[:2]]
            if struct.unpack(end + 'H', head[2:4])[0] != 42:
                return False
            fh.seek(struct.unpack(end + 'I', head[4:8])[0])
            n_raw = fh.read(2)
            if len(n_raw) < 2:
                return False
            n = struct.unpack(end + 'H', n_raw)[0]
            raw = fh.read(12 * n)
            if len(raw) < 12 * n:
                return False
            for i in range(n):
                ent = raw[12 * i:12 * i + 12]
                tag, typ, cnt = struct.unpack_from(end + 'HHI', ent, 0)
                if tag == 34675:
                    return True
                if tag == 305 and typ == 2 and 0 < cnt <= 4096:
                    if cnt <= 4:
                        val = ent[8:8 + cnt]
                    else:
                        fh.seek(struct.unpack_from(end + 'I', ent, 8)[0])
                        val = fh.read(cnt)
                    if TIFF_COLOR_MARK in val.decode('ascii', 'ignore'):
                        return True
            return False
    except (OSError, KeyError, struct.error):
        return False


def _icc(path):
    """The colour profile inside a TIFF (bytes), or None"""
    import struct
    try:
        with open(path, 'rb') as fh:
            head = fh.read(8)
            end = {b'II': '<', b'MM': '>'}[head[:2]]
            if struct.unpack(end + 'H', head[2:4])[0] != 42:
                return None
            fh.seek(struct.unpack(end + 'I', head[4:8])[0])
            raw = fh.read(12 * struct.unpack(end + 'H', fh.read(2))[0])
            for i in range(len(raw) // 12):
                tag, _, n, off = struct.unpack_from(end + 'HHII', raw, 12 * i)
                if tag == 34675:
                    fh.seek(off)
                    return fh.read(n)
    except (OSError, KeyError, struct.error):
        pass
    return None


def _light_curve(icc):
    """Light (0..1) for each 16-bit value, from the green or grey tone curve of a colour profile; None when it cannot be read"""
    import struct
    x = np.linspace(0, 1, 65536)
    try:
        n = struct.unpack('>I', icc[128:132])[0]
        tags = {icc[132 + 12 * i:136 + 12 * i]: struct.unpack('>I', icc[136 + 12 * i:140 + 12 * i])[0] for i in range(min(n, 100))}
        t = icc[tags[b'gTRC'] if b'gTRC' in tags else tags[b'kTRC']:]
        if t[:4] == b'curv':
            k = struct.unpack('>I', t[8:12])[0]
            v = np.frombuffer(t, '>u2', k, 12) if k else None
            y = x if not k else x ** (v[0] / 256) if k == 1 else np.interp(x, np.linspace(0, 1, k), v / 65535)
        elif t[:4] == b'para':
            kind = struct.unpack('>H', t[8:10])[0]
            q = np.frombuffer(t, '>i4', (1, 3, 4, 5, 7)[kind], 12) / 65536
            g, a, b, c, d, e, f = [*q, *[0.0] * 7][:7]
            if kind == 0:
                y = x ** g
            elif kind < 3:
                y = np.where(a * x + b >= 0, np.maximum(a * x + b, 0) ** g, 0) + c
            else:
                y = np.where(x >= d, np.maximum(a * x + b, 0) ** g + e, c * x + f)
        else:
            return None
    except (KeyError, IndexError, ValueError, struct.error):
        return None
    return np.clip(y, 0, 1).astype(np.float32) if np.isfinite(y).all() else None


def read_tiff_linear(path):
    """A TIFF as light, for stacking: float32 H x W x 3 in [0, 1] top-down. A raw converter (Lightroom, a phone) writes the
    values bent by the tone curve of the colour profile it puts in the file; that curve is undone. 8-bit without a profile is
    taken as sRGB, 16 and 32-bit without one as linear already."""
    rgb, bits = read_tiff_any(path)
    icc = _icc(path)
    if icc is None and bits != 8:
        return rgb
    curve = _light_curve(icc) if icc else None
    if curve is None:                                              # sRGB
        x = np.linspace(0, 1, 65536)
        curve = np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4).astype(np.float32)
    return curve[(np.clip(rgb, 0, 1) * 65535 + 0.5).astype(np.uint16)]


def fill_bad(a):
    """NaN / infinite pixels (DeepSkyStacker leaves some where no frame had data) -> the level around them, in place."""
    for c in range(a.shape[2]) if not np.isfinite(a).all() else ():
        ok = np.isfinite(a[..., c])
        if ok.all() or not ok.any():
            continue
        near = cv2.blur(np.where(ok, a[..., c], 0).astype(np.float32), (31, 31))
        w = cv2.blur(ok.astype(np.float32), (31, 31))
        mid = float(np.median(a[..., c][ok]))
        a[..., c][~ok] = np.where(w > 0.02, near / np.maximum(w, 1e-6), mid)[~ok]
    return a


def write_fits_rgb(path, rgb, header=None):
    """float RGB H x W x 3 top-down -> 32-bit FITS (C, H, W) bottom-up, as Siril writes it."""
    fits.writeto(path, np.flipud(rgb).transpose(2, 0, 1).astype(np.float32), header, overwrite=True)


def read_tif16(path):
    """-> float32 RGB in [0, 1]"""
    a = imread(path, cv2.IMREAD_UNCHANGED)
    if a is None:
        raise FileNotFoundError(path)
    return a[..., ::-1].astype(np.float32) / 65535


def to_u16(rgb):
    # truncation (not rounding) matches the scripts the approved finals were made with
    return (np.clip(rgb, 0, 1) * 65535).astype(np.uint16)


def write_tif16(path, rgb):
    imwrite(path, to_u16(rgb)[..., ::-1])


def write_jpg(path, rgb, quality=95, width=None):
    bgr = np.clip(rgb[..., ::-1], 0, 1)
    if width:
        bgr = cv2.resize(bgr, (width, int(width * bgr.shape[0] / bgr.shape[1])), interpolation=cv2.INTER_AREA)
    imwrite(path, (bgr * 255).round().astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, quality])
