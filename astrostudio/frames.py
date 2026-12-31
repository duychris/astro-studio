"""From the camera's files to a stack: opening RAW, darks and flats, hot points, the missing colours, laying the frames on each other by
their stars, averaging. The app's own work from end to end, on 16-bit FITS files in a working folder.

Files are written bottom row first (ROWORDER BOTTOM-UP), 65535 = full scale; stacks are 32-bit, 1 = 65535. A pixel that is 0 in every
colour lies outside its frame."""
import os
import re
import subprocess
import sys
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from astropy.io import fits
from scipy.spatial import cKDTree

from . import compiled  # noqa: F401 - sets the folder of numba's cache
from numba import njit

F32 = np.float32
CORES = os.cpu_count() or 4


class FrameError(RuntimeError):
    """these frames cannot be used the way they were asked to; the text says why"""


def _workers(pixels, planes=8):
    """threads for work that holds `planes` float pictures each: never more than a third of the free memory"""
    return int(np.clip(free_memory() / 3 / (4. * planes * pixels), 1, max(1, min(8, CORES - 2))))


def told(fn, n, tell):
    """fn, and after each of its n calls, made from several threads, tell(share that is done)"""
    if tell is None:
        return fn
    done = []

    def one(x):
        y = fn(x)
        done.append(1)
        tell(len(done) / n)
        return y
    return one


def _mac_memory():
    """macOS fills idle memory with files it has read, so what it calls free is always little: count what it gives back on demand"""
    said = subprocess.run(['/usr/bin/vm_stat'], capture_output=True, text=True, timeout=5).stdout
    pages = dict(re.findall(r'Pages ([a-z -]+):\s+(\d+)', said))
    return float(re.search(r'page size of (\d+)', said)[1]) * sum(int(pages[k]) for k in ('free', 'inactive', 'speculative'))


def free_memory():
    """bytes free now; 4 GB where the system does not tell"""
    try:
        import ctypes as C

        class Status(C.Structure):
            _fields_ = [('len', C.c_ulong), ('load', C.c_ulong)] + [(k, C.c_ulonglong) for k in ('total', 'free', 'a', 'b', 'c', 'd', 'e')]
        s = Status()
        s.len = C.sizeof(s)
        if C.windll.kernel32.GlobalMemoryStatusEx(C.byref(s)):
            return float(s.free)
    except (AttributeError, OSError):
        pass
    if sys.platform == 'darwin':
        try:
            return _mac_memory()
        except (OSError, subprocess.SubprocessError, KeyError, TypeError):
            return 4e9
    try:                                             # Linux too gives back what it fills with files
        return float(re.search(r'MemAvailable:\s+(\d+) kB', Path('/proc/meminfo').read_text())[1]) * 1024
    except (OSError, TypeError):
        return 4e9


# ---------------------------------------------------------------- files
def load(path):
    """-> readings as float32 with 65535 as full scale, header without the scaling words"""
    with fits.open(path, memmap=False) as hl:
        hdu = next((x for x in hl if x.data is not None and x.data.ndim in (2, 3)), None)
        if hdu is None:
            raise FrameError(f'{Path(path).name}: no picture inside')
        a, hdr = np.asarray(hdu.data), hdu.header.copy()
    whole = np.issubdtype(a.dtype, np.integer)
    a = np.array(a, F32)
    for k in ('BZERO', 'BSCALE'):
        hdr.remove(k, ignore_missing=True)
    if a.ndim == 3 and a.shape[0] == 1:
        a = a[0]
    if not whole and np.nanmax(a) <= 2:
        a *= F32(65535)
    return a, hdr


def save(path, a, hdr, whole=True):
    """whole: 16-bit readings; else 32-bit, 1 = 65535. Written completely or not at all"""
    part = Path(path).with_suffix('.part')
    a = np.clip(np.rint(a), 0, 65535).astype(np.uint16) if whole else (a / F32(65535)).astype(F32)
    fits.writeto(part, a, hdr, overwrite=True)
    part.replace(path)


def pattern(hdr):
    """The colour of each reading as a block of 0 1 2 (2 x 2 or 6 x 6) from the first pixel of the file on; None: no such words"""
    name = ''.join(str(hdr.get('BAYERPAT') or hdr.get('COLORTYP') or '').upper().split())
    n = {4: 2, 36: 6}.get(len(name))
    if not n or set(name) != set('RGB'):
        return None
    at = np.array(['RGB'.index(c) for c in name]).reshape(n, n)
    try:
        dx, dy = (int(float(hdr.get(k) or 0)) for k in ('XBAYROFF', 'YBAYROFF'))
    except (TypeError, ValueError):
        dx = dy = 0
    at = np.roll(at, (-dy, -dx), (0, 1))
    if str(hdr.get('ROWORDER') or 'TOP-DOWN').strip().upper() != 'BOTTOM-UP':
        return at
    h = int(hdr['NAXIS2'])
    return at[[(h - 1 - r) % n for r in range(n)]]


def _raw_header(path, colour):
    from . import camera
    ex = camera.read_exif(path)
    h = fits.Header()
    h['PROGRAM'], h['FILENAME'], h['ROWORDER'] = 'Astro Studio', Path(path).name.encode('ascii', 'replace').decode()[-60:], 'BOTTOM-UP'
    if ex.get('date'):
        h['DATE-OBS'] = str(ex['date'])[:19].replace(':', '-', 2).replace(' ', 'T')
    for key, name in (('EXPTIME', 'exposure'), ('ISOSPEED', 'iso'), ('FOCALLEN', 'focal')):
        try:
            h[key] = float(ex[name])
        except (KeyError, TypeError, ValueError):
            pass
    name = str(ex.get('camera') or '').encode('ascii', 'replace').decode()
    if name:
        h['INSTRUME'] = name[:60]
    size = camera.pixel_size(name)
    if size:
        h['XPIXSZ'] = h['YPIXSZ'] = float(size)
    h['BAYERPAT'], h['XBAYROFF'], h['YBAYROFF'], h['STACKCNT'] = ''.join('RGB'[c] for c in np.ravel(colour)), 0, 0, 1
    return h


def open_raw(files, d, name='light', start=1, colour=False, tell=None):
    """RAW files -> d/<name>_00001.fits ...; colour: with the missing colours worked out, else as the sensor read them; tell: see told()"""
    from . import raw
    from .debayer import debayer
    d = Path(d)

    def one(kv):
        i, f = kv
        try:
            a, at = raw.read(f)
        except (ValueError, OSError) as e:
            raise FrameError(f'không đọc được file RAW {Path(f).name}: {e}') from e
        hdr = _raw_header(f, at)
        a = a[::-1]
        out = d / f'{name}_{i:05d}.fits'
        if colour:
            hdr['NAXIS2'] = a.shape[0]
            at = pattern(hdr)
            _coloured(hdr)
            a = debayer(a, at)
        save(out, a, hdr)
        return out
    files = list(files)
    if not files:
        return []
    with ThreadPoolExecutor(min(len(files), _workers(5e7 if colour else 2.5e7))) as pool:
        return list(pool.map(told(one, len(files), tell), enumerate(files, start)))


def _coloured(hdr):
    for k in ('BAYERPAT', 'COLORTYP', 'XBAYROFF', 'YBAYROFF', 'NAXIS1', 'NAXIS2', 'NAXIS3', 'NAXIS', 'BITPIX', 'SIMPLE', 'EXTEND'):
        hdr.remove(k, ignore_missing=True)


# ---------------------------------------------------------------- darks, flats, hot points
def deviant(dark, k=3.):
    """hot and cold points of a master dark: further than k standard deviations from its middle"""
    m, s = float(np.median(dark)), float(dark.std())
    return np.abs(dark - m) > k * s if s > 0 else np.zeros(dark.shape, bool)


@njit(nogil=True, cache=True)
def _mend(a, bad, step):
    """marked points of one plane take the median of the unmarked ones of their colour around them"""
    h, w = a.shape
    near = np.empty(24, np.float32)
    ys, xs = np.nonzero(bad)
    new = np.empty(len(ys), np.float32)
    for i in range(len(ys)):
        y, x = ys[i], xs[i]
        k = 0
        for r in (1, 2):
            k = 0
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    v, u = y + dy * step, x + dx * step
                    if 0 <= v < h and 0 <= u < w and not bad[v, u]:
                        near[k] = a[v, u]
                        k += 1
            if k >= 4:
                break
        new[i] = np.median(near[:k]) if k else a[y, x]
    for i in range(len(ys)):
        a[ys[i], xs[i]] = new[i]


def mend(a, bad, n):
    """n: the colours repeat every n points (1: one colour, or a plane of a colour picture)"""
    for p in (a if a.ndim == 3 else a[None]):
        _mend(p, bad if bad.ndim == 2 else bad.any(0), n)


@njit(nogil=True, cache=True)
def _lonely(a, n, k, floor, bad):
    """Points that stand out alone. A star is spread by the lens over its neighbours, whatever their colour; a hot point is not.
    a: readings; n: the colours repeat every n points; k: how many times the noise around it; floor: the least noise"""
    h, w = a.shape
    s, t = np.empty(8, np.float32), np.empty(8, np.float32)
    for y in range(2 * n, h - 2 * n):
        for x in range(2 * n, w - 2 * n):
            v = a[y, x]
            hi = lo = a[y, x - n]
            for u in (a[y, x + n], a[y - n, x], a[y + n, x]):
                hi, lo = max(hi, u), min(lo, u)
            if lo <= v <= hi:                              # most points end here
                continue
            i = 0
            for dy in (-n, 0, n):
                for dx in (-n, 0, n):
                    if dy or dx:
                        s[i] = a[y + dy, x + dx]
                        i += 1
            m = np.median(s)
            for i in range(8):
                t[i] = abs(s[i] - m)
            sd = max(np.float32(1.4826) * np.median(t), floor)
            d = v - m
            if abs(d) < k * sd:
                continue
            if d > 0:
                top = s.max()
                if v - top < .5 * d:                       # a neighbour of its colour is bright too
                    continue
                # the four points beside it, each against its own colour two steps further out
                near = np.float32(0)
                for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                    near += a[y + dy, x + dx] - np.float32(.5) * (a[y + dy + n * dy, x + dx + n * dx] + a[y + dy - n * dx, x + dx + n * dy])
                if near > .25 * d and near > 4 * floor:
                    continue
            bad[y, x] = True


def lonely(a, n, k=8.):
    q = a[::n, ::n]
    d = q[1:-1:3, 2::3] - 2 * q[1:-1:3, 1:-1:3][:, :q[1:-1:3, 2::3].shape[1]] + q[1:-1:3, :-2:3][:, :q[1:-1:3, 2::3].shape[1]]
    floor = max(1.4826 * float(np.median(np.abs(d))) / 6 ** .5, .5)
    bad = np.zeros(a.shape, bool)
    _lonely(a, n, k, F32(floor), bad)
    return bad


def even_flat(flat, at):
    """What a frame is multiplied by. at: its colours; each is taken by its own level in the middle of the flat, so that the flat takes
    off dark corners and dust and leaves the colours alone"""
    h, w = flat.shape[-2:]
    out = np.empty_like(flat)
    n = 1 if at is None else len(at)
    mid = np.zeros((h, w), bool)
    mid[h // 3:2 * h // 3, w // 3:2 * w // 3] = True
    for p, o in zip(flat if flat.ndim == 3 else flat[None], out if flat.ndim == 3 else out[None]):
        levels = {}
        for c in {0} if at is None else set(np.ravel(at)):
            m = np.zeros((n, n), bool) if at is not None else np.ones((1, 1), bool)
            if at is not None:
                m[at == c] = True
            here = np.tile(m, (h // n + 1, w // n + 1))[:h, :w]
            levels[c] = float(p[here & mid].mean())
            o[here] = F32(levels[c])
        np.divide(o, np.maximum(p, F32(1e-3 * max(levels.values()))), out=o)
    return out


def calibrate(files, out, dark=None, bias=None, flat=None, take=0., colour=True, hot=True, search=False, keep=True, tell=None, under=0.):
    """files -> out(file), a path for each. dark or bias: master files taken off; take: or one number; flat: a master to divide by;
    under: the black level that is still in the frames then: the lens did not darken it, so the flat leaves it alone, and it stays in them;
    hot: the deviant points of the dark are mended; search: without a dark they are looked for in each frame; colour: work out the
    missing colours. keep=False: each input is deleted when done"""
    from .debayer import debayer
    files = [Path(f) for f in files]
    if not files:
        return []
    base = load(dark or bias)[0] if dark or bias else None
    bad = deviant(base) if dark and hot else None
    hdr0 = fits.getheader(files[0])
    fl, made = (load(flat)[0], {}) if flat else (None, None)

    def one(f):
        a, hdr = load(f)
        at = pattern(hdr) if a.ndim == 2 else None
        if base is not None:
            if base.shape != a.shape:
                raise FrameError(f'{f.name} khác cỡ ảnh với dark hoặc bias')
            a -= base
        elif take:
            a -= F32(take)
        if fl is not None:
            key = None if at is None else at.tobytes()
            if fl.shape[-2:] != a.shape[-2:]:
                raise FrameError(f'{f.name} khác cỡ ảnh với flat')
            if key not in made:
                made[key] = even_flat(fl, at)
            if under:
                a = (a - F32(under)) * made[key] + F32(under)
            else:
                a *= made[key]
        n = 1 if at is None else len(at)
        if bad is not None:
            mend(a, bad, n)
        elif search and a.ndim == 2:
            mend(a, lonely(a, n), n)
        if colour and at is not None:
            _coloured(hdr)
            a = debayer(a, at)
        o = out(f)
        save(o, a, hdr)
        if not keep:
            f.unlink()
        return o
    one = told(one, len(files), tell)
    first = one(files[0])                                  # alone: it also makes the flat for everybody
    with ThreadPoolExecutor(min(len(files), _workers(hdr0['NAXIS1'] * hdr0['NAXIS2'], 9))) as pool:
        return [first, *pool.map(one, files[1:])]


# ---------------------------------------------------------------- averages without looking at stars: darks, flats, land
@njit(nogil=True, cache=True)
def _clipped(b, seen, wt, lo, hi, winsor, median, out):
    """b: frames x points; seen: 0 = this frame has nothing there"""
    n, m = b.shape
    v, w, o = np.empty(n, np.float64), np.empty(n, np.float64), np.empty(n, np.float64)
    for p in range(m):
        k = 0
        for i in range(n):
            if seen[i, p]:
                v[k], w[k] = b[i, p], wt[i]
                k += 1
        if not k:
            out[p] = 0
            continue
        if median:
            s = np.sort(v[:k])
            out[p] = .5 * (s[(k - 1) // 2] + s[k // 2])
            continue
        while lo > 0 and k > 3:
            s = np.sort(v[:k])
            med = .5 * (s[(k - 1) // 2] + s[k // 2])
            sd = np.std(v[:k])
            if winsor:
                o[:k] = v[:k]
                for _ in range(20):
                    was = sd
                    for i in range(k):
                        o[i] = min(max(o[i], med - 1.5 * sd), med + 1.5 * sd)
                    sd = 1.134 * np.std(o[:k])
                    if abs(sd - was) <= .0005 * was:
                        break
            q = 0
            for i in range(k):
                if med - v[i] <= lo * sd + 1e-6 and v[i] - med <= hi * sd + 1e-6:
                    q += 1
            if q == k or q < 3:
                break
            q = 0
            for i in range(k):
                if med - v[i] <= lo * sd + 1e-6 and v[i] - med <= hi * sd + 1e-6:
                    v[q], w[q] = v[i], w[i]
                    q += 1
            k = q
        a = c = 0.
        for i in range(k):
            a += v[i] * w[i]
            c += w[i]
        out[p] = a / c


def average(files, out, clip=3., winsor=True, norm=None, median=False, zero=True, weights=None, count=None):
    """Mean of frames as they lie, stray readings left out. clip: 0 = none left out; norm: None, 'mul' (flats: every frame to the level
    of the first) or 'add' (level and contrast); zero: a 0 is a reading, else it means that the frame has nothing there"""
    files = [Path(f) for f in files]
    if not files:
        raise FrameError('không có ảnh nào để ghép')
    first, hdr = load(files[0])
    planes = first if first.ndim == 3 else first[None]
    c, h, w = planes.shape
    n = len(files)
    mul, add = np.ones((n, c), F32), np.zeros((n, c), F32)
    if norm:
        def level(f):
            a = load(f)[0] if f is not files[0] else first
            a = a.reshape(c, h, w)[:, ::3, ::3].reshape(c, -1)
            got = []
            for x in a:
                x = x if zero else x[x > 0]
                m = float(np.median(x)) if len(x) else 1.
                got.append((m, 1.4826 * float(np.median(np.abs(x - m))) if len(x) else 1.))
            return got
        with ThreadPoolExecutor(min(n, _workers(c * h * w, 2))) as pool:
            lev = np.array(list(pool.map(level, files)))          # frames x colours x (middle, spread)
        if norm == 'mul':
            mul = (lev[0, :, 0] / np.maximum(lev[:, :, 0], 1e-6)).astype(F32)
        else:
            mul = np.where((lev[:, :, 1] > 0) & (lev[0, :, 1] > 0), lev[0, :, 1] / np.maximum(lev[:, :, 1], 1e-6), 1).astype(F32)
            add = (lev[0, :, 0] - lev[:, :, 0] * mul).astype(F32)
    res = np.empty((c, h, w), F32)
    wt = np.ones(n, np.float64) if weights is None else np.asarray(weights, np.float64)
    rows = int(np.clip(free_memory() / 4 / (n * w * 5. * CORES), 1, 64))
    ends = [_place(f) for f in files]

    def strip(cy):
        i, y = cy
        y1 = min(h, y + rows)
        b = np.stack([_rows(e, i, y, y1, c, h, w) for e in ends]).reshape(n, -1)
        seen = np.ones(b.shape, np.bool_) if zero else b != 0
        b = b * mul[:, i, None] + add[:, i, None]
        o = np.empty(b.shape[1], F32)
        _clipped(b, seen, wt, float(clip), float(clip), winsor, median, o)
        res[i, y:y1] = o.reshape(y1 - y, w)
    with ThreadPoolExecutor(max(1, CORES - 2)) as pool:
        list(pool.map(strip, [(i, y) for i in range(c) for y in range(0, h, rows)]))
    hdr['STACKCNT'] = count or n
    save(out, res if first.ndim == 3 else res[0], hdr, whole=False)
    return Path(out)


def _place(f):
    """where the numbers of a file begin and how they are written"""
    with fits.open(f, memmap=True, do_not_scale_image_data=True) as hl:
        hd = hl[0].header
        kind = {16: '>i2', -32: '>f4'}.get(hd['BITPIX'])
        if kind is None:
            return str(f), None, None, 0.
        return str(f), hl[0]._data_offset, np.dtype(kind), float(hd.get('BZERO', 0))


def _rows(e, i, y, y1, c, h, w):
    """rows y..y1 of plane i, 65535 = full scale"""
    name, at, kind, zero = e
    if kind is None:                                       # an unusual way of writing: read whole
        return load(name)[0].reshape(c, h, w)[i, y:y1]
    with open(name, 'rb', buffering=0) as fh:
        fh.seek(at + kind.itemsize * w * (i * h + y))
        a = np.frombuffer(fh.read(kind.itemsize * w * (y1 - y)), kind)
    if a.size != w * (y1 - y):
        raise OSError(f'{name}: cut short')
    a = a.astype(F32).reshape(y1 - y, w)
    return a + F32(zero) if kind.kind == 'i' else a * F32(65535)


# ---------------------------------------------------------------- stars
G9 = np.mgrid[-5:6, -5:6].astype(F32)


def stars(a, hide=None, most=1500):
    """a: 3 x h x w or h x w -> x, y, light of its stars, brightest first; the typical width (FWHM, pixels) and roundness (0..1)"""
    from . import ownstack
    lum = (a.mean(0) if a.ndim == 3 else a).astype(F32)
    h, w = lum.shape
    none = np.zeros((0, 3)), np.nan, np.nan
    if min(h, w) < 64:
        return none
    small = cv2.resize(lum, (max(4, w // 16), max(4, h // 16)), interpolation=cv2.INTER_AREA)
    flat = lum - cv2.resize(cv2.GaussianBlur(cv2.medianBlur(small, 5), (0, 0), 1.), (w, h), interpolation=cv2.INTER_LINEAR)
    soft = cv2.GaussianBlur(flat, (0, 0), 1.3)
    sky = soft[::5, ::5]
    m = np.median(sky)
    sd = 1.4826 * float(np.median(np.abs(sky - m))) + 1e-6
    if hide is not None:
        soft[hide] = m
    peak = (soft == cv2.dilate(soft, np.ones((9, 9), np.uint8))) & (soft > m + 6 * sd)
    edge = 12
    peak[:edge] = peak[-edge:] = False
    peak[:, :edge] = peak[:, -edge:] = False
    y, x = np.nonzero(peak)
    if len(y) < 1:
        return none
    o = np.argsort(-soft[y, x])[:3 * most]
    y, x = y[o], x[o]
    box = flat[y[:, None, None] + G9[0].astype(int), x[:, None, None] + G9[1].astype(int)]
    ring = np.hypot(*G9) > 4.6
    box = box - np.median(box[:, ring], 1)[:, None, None]
    cy, cx = np.zeros(len(y)), np.zeros(len(y))
    for s in (2., 1.6, 1.6, 1.6, 1.6):                     # the middle of the light under a round window that follows it
        g = np.exp(-((G9[0] - cy[:, None, None]) ** 2 + (G9[1] - cx[:, None, None]) ** 2) / (2 * s * s)) * box
        f = g.sum((1, 2))
        ok = f > 0
        f = np.where(ok, f, 1)
        cy += 2 * np.where(ok, (g * (G9[0] - cy[:, None, None])).sum((1, 2)) / f, 0)
        cx += 2 * np.where(ok, (g * (G9[1] - cx[:, None, None])).sum((1, 2)) / f, 0)
        cy, cx = np.clip(cy, -3, 3), np.clip(cx, -3, 3)
    # one bright point is no star: its neighbours carry light too
    near = (box[:, 4:7, 4:7].sum((1, 2)) - box[:, 5, 5]) > .8 * box[:, 5, 5]
    ok &= near & (np.hypot(cx, cy) < 2.5)
    got = np.stack([x + cx, y + cy, box.clip(0).sum((1, 2))], 1)[ok][:most]
    if len(got) < 8:
        return got, np.nan, np.nan
    top = lum.max()
    q = got[:400, :2].round().astype(int)
    q = q[lum[q[:, 1], q[:, 0]] < .7 * top] if (lum[q[:, 1], q[:, 0]] < .7 * top).sum() >= 8 else q
    try:
        width, rnd = ownstack.shape_of(lum, q[:300])
    except (ValueError, FloatingPointError, np.linalg.LinAlgError):
        width, rnd = np.nan, np.nan
    return got, width, rnd


def measure(files, hide=None, tell=None):
    """-> for each frame its stars, width, roundness and size: {'xy', 'fwhm', 'round', 'shape'}"""
    files = list(files)
    hdr = fits.getheader(files[0])

    def one(f):
        a, _ = load(f)
        xy, fw, rn = stars(a, hide)
        return {'xy': xy, 'fwhm': fw, 'round': rn, 'shape': a.shape[-2:]}
    with ThreadPoolExecutor(min(len(files), _workers(hdr['NAXIS1'] * hdr['NAXIS2'], 9))) as pool:
        return list(pool.map(told(one, len(files), tell), files))


def _on(H, p):
    q = np.c_[p, np.ones(len(p))] @ H.T
    return q[:, :2] / q[:, 2:]


def _fit(ref, got, guess):
    """-> H (reference pixel -> pixel of the frame), pairs, scatter; None"""
    tree = cKDTree(got)
    h, w = guess['shape']
    H = guess['H']
    for r in (6., 3., 1.5, 1.2):
        p = _on(H, ref)
        d, j = tree.query(p)
        ok = d < r
        if ok.sum() < 8:
            return None
        cv2.setRNGSeed(7)
        if ok.sum() < 30:                                  # few stars: turn, shift and scale only
            M, used = cv2.estimateAffinePartial2D(ref[ok], got[j[ok]], method=cv2.RANSAC, ransacReprojThreshold=max(1., r / 2))
            if M is None:
                return None
            H = np.vstack([M, [0, 0, 1]])
        else:
            H2, used = cv2.findHomography(ref[ok], got[j[ok]], cv2.RANSAC, max(1., r / 2))
            if H2 is None:
                return None
            H = H2
    p = _on(H, ref)
    d, j = tree.query(p)
    inside = ((p > 6) & (p < [w - 6, h - 6])).all(1)
    ok = (d < 1.5) & inside
    if ok.sum() < max(8, .25 * min(inside.sum(), len(got))):
        return None
    if ok.sum() >= 30:
        H2, _ = cv2.findHomography(ref[ok], got[j[ok]], 0)
        if H2 is not None:
            d2 = np.hypot(*(_on(H2, ref[ok]) - got[j[ok]]).T)
            if np.median(d2) <= np.median(d[ok]) * 1.05:
                H = H2
                d = d.copy()
                d[ok] = d2
    return H, int(ok.sum()), float(np.median(d[ok]))


def lay(a, b):
    """a, b: measure() of the reference and of a frame -> (H, pairs, scatter) that carries reference pixels to the frame's, or None"""
    from . import mosaic
    if min(len(a['xy']), len(b['xy'])) < 8:
        return None
    A, B = a['xy'][:, :2], b['xy'][:, :2]
    guesses = [np.eye(3)]
    M = mosaic.match({'xy': A, 'shape': a['shape']}, {'xy': B, 'shape': b['shape']})
    if M is not None:
        guesses.insert(0, np.vstack([M, [0, 0, 1]]))
    for H in guesses:
        got = _fit(A, B, {'H': H, 'shape': b['shape']})
        if got:
            return got
    return None


def quality(m, pairs=None, usual=None):
    """star width of a frame, larger when few stars are seen: thin cloud, dew. Smaller is better"""
    fw = m['fwhm'] if np.isfinite(m['fwhm']) else 99.
    n = len(m['xy']) if pairs is None else pairs
    return fw * max(1., (usual or n) / max(n, 1)) ** .5


def best(ms):
    """index of the frame that the others are laid on: sharp, many stars, near the middle of the set"""
    n = max((len(m['xy']) for m in ms), default=0)
    if n < 8:
        raise FrameError('ảnh quá ít sao để canh các tấm với nhau')
    mid = (len(ms) - 1) / 2
    q = [quality(m, None, n) * (1 + .02 * abs(i - mid) / max(mid, 1)) for i, m in enumerate(ms)]
    return int(np.argmin(q))


def align(ms, ref=None):
    """ms: measure() of each frame; ref: index of the reference (default: the best one)
    -> {'ref', 'maps': [H or None], 'fwhm', 'wfwhm', 'round'}: what apply() and stack() need"""
    ref = best(ms) if ref is None else ref
    with ThreadPoolExecutor(min(8, CORES)) as pool:
        got = list(pool.map(lambda m: (np.eye(3), len(m['xy']), 0.) if m is ms[ref] else lay(ms[ref], m), ms))
    pairs = [g[1] for i, g in enumerate(got) if g and i != ref]
    usual = float(np.median(pairs)) if pairs else 1.
    return {'ref': ref, 'maps': [g[0] if g else None for g in got], 'fwhm': [m['fwhm'] for m in ms],
            'wfwhm': [quality(m, g[1] if i != ref else usual, usual) if g else np.inf for i, (m, g) in enumerate(zip(ms, got))],
            'round': [m['round'] for m in ms]}


def pick(al, rule):
    """indices of the frames that are laid and pass `rule`: '-filter-wfwhm=90% -filter-round=90%' keeps the best 90 % by each"""
    import re
    good = [i for i, H in enumerate(al['maps']) if H is not None]
    keep = set(good)
    for name, value, per in re.findall(r'-filter-(wfwhm|fwhm|round|nbstars|bkg|quality)=([\d.]+)(%?)', rule or ''):
        v = {'wfwhm': al['wfwhm'], 'fwhm': al['fwhm'], 'round': [-x for x in al['round']]}.get(name)
        if v is None:
            continue
        v = np.nan_to_num(np.array(v, float), nan=np.inf)
        if per:
            o = sorted(good, key=lambda i: v[i])
            keep &= set(o[:max(1, int(np.ceil(len(good) * float(value) / 100)))])
        else:
            keep &= {i for i in good if (v[i] <= float(value) if name != 'round' else -v[i] >= float(value))}
    return sorted(keep) if len(keep) >= 3 or len(good) < 3 else good


def moved(a, H):
    """picture (planes x h x w, float) laid on the reference; 0 where it has nothing. Between a star and the dark sky beside it the
    sharp interpolation swings below the sky: there the plain one is taken"""
    h, w = a.shape[-2:]
    how = dict(flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    out = np.empty_like(a)
    for c, p in enumerate(a):
        o = cv2.warpPerspective(p, H, (w, h), **how)
        g = cv2.warpPerspective(p, H, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        low = o < .98 * g
        o[low] = g[low]
        out[c] = o
    y, x = np.mgrid[0:h:16, 0:w:16].astype(np.float64)
    full = cv2.warpPerspective(np.full((h, w), 255, np.uint8), H, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                               borderMode=cv2.BORDER_CONSTANT, borderValue=0) == 255
    out[:, ~full] = 0
    return out


def apply(files, al, out, only=None, keep=True, tell=None):
    """Writes every frame that fits, laid on the reference, to out(file). only: indices. -> [(index, path)]"""
    files = [Path(f) for f in files]
    todo = [i for i in (range(len(files)) if only is None else only) if al['maps'][i] is not None]
    if not todo:
        return []
    hdr = fits.getheader(files[0])

    def one(i):
        a, hd = load(files[i])
        whole = hdr['BITPIX'] > 0
        planes = a if a.ndim == 3 else a[None]
        if i != al['ref']:
            planes = moved(planes, al['maps'][i])
        if whole:                                          # 0 is kept for "nothing there"
            has = planes.any(0)
            planes = np.where(has, np.clip(np.rint(planes), 1, 65535), 0) if i != al['ref'] else planes
        o = out(files[i])
        save(o, planes if a.ndim == 3 else planes[0], hd, whole=whole)
        if not keep:
            files[i].unlink()
        return i, o
    with ThreadPoolExecutor(min(len(todo), _workers(hdr['NAXIS1'] * hdr['NAXIS2'], 12))) as pool:
        return list(pool.map(told(one, len(todo), tell), todo))


# ---------------------------------------------------------------- the stack of aligned frames
LEAST = 8                                                  # fewer frames do not show what does not belong: the middle one is taken


def _few_apart(files, out, say, lean=True):
    """a handful of frames that cover different parts -> stacked without a step where one ends; False: they do not, or cannot be read so"""
    from . import ownstack
    try:
        return ownstack.stack_file(files, out, say, ownstack.DEEP, lean) is not None
    except ValueError:                                     # not 16 bit, or no place in common
        return False


def stack(files, out, say=None, even=False, full=False, log=lambda *_: None, wide=False, lean=False):
    """Aligned frames -> the picture (ownstack.py; with fewer than 8 frames, their median). wide: a Milky Way; even: the sky of the three colours on one
    level; full: scaled to 0..1 by its darkest and brightest point, as older projects expect; lean: frames that cover different
    parts of the picture are levelled against each other and fade towards their edges (new deep-sky projects; 2, since 2027-01-01: see `wall` of ownstack.level_out)"""
    files = sorted(Path(f) for f in files)
    if len(files) == 1:
        a, hdr = load(files[0])
        save(out, a, hdr, whole=False)
    elif len(files) < LEAST or fits.getheader(files[0])['NAXIS'] != 3:
        if lean and _few_apart(files, out, say, lean):
            log(f'   {len(files)} ảnh lệch khung nhau: cân nền từng ảnh, nhạt dần ở mép')
        else:
            average(files, out, norm='add', median=len(files) < LEAST, clip=3., zero=False)
    else:
        from . import ownstack
        lost, facts = ownstack.stack_file(files, out, say, ownstack.SHARP if wide else ownstack.DEEP, lean)
        if facts['apart']:
            log(f'   {len(files)} ảnh lệch khung nhau: cân nền từng ảnh, nhạt dần ở mép')
        log(f'   app ghép {len(files)} ảnh; bỏ {100 * lost:.1f} % số đo lạc; '
            f'ảnh mờ nhất có sao to gấp {facts["soft"].max():.2f} lần ảnh nét nhất')
    if even or full:
        finish(out, even, full)
    return Path(out)


def cover_file(stack):
    return Path(stack).with_suffix('.cover.png')


def count_cover(files, out, step=4):
    """How many of the aligned frames reach each place of the picture, 255 = all of them, one value for step x step pixels, rows as in the
    FITS file. Written beside the stack: noise cannot tell it, corners the lens darkened are noisier with every frame there."""
    n, seen = 0, None
    for f in files:
        with fits.open(f, memmap=True, do_not_scale_image_data=True) as hl:
            d, zero = hl[0].data, hl[0].header.get('BZERO', 0)
            a = np.asarray(d[..., step // 2::step, step // 2::step])
            has = a != (-zero if a.dtype.kind == 'i' and zero else 0)      # 0 is "nothing there"; 16 bit files keep it as -32768
            has = has.all(0) if has.ndim == 3 else has
        seen = has.astype(np.uint16) if seen is None else seen + has
        n += 1
    cv2.imencode('.png', np.round(255. * seen / max(n, 1)).astype(np.uint8))[1].tofile(str(cover_file(out)))


def cover(stack, shape):
    """0..1 as count_cover() wrote it, on the pixels of this stack (turned upright with it), or None"""
    f = cover_file(stack)
    if not f.exists():
        return None
    c = cv2.imdecode(np.fromfile(str(f), np.uint8), cv2.IMREAD_GRAYSCALE)
    if c is None:
        return None
    from .camera import upright
    c = np.ascontiguousarray(upright(c, fits.getheader(stack).get('ASUPRIGH')))
    if abs(c.shape[0] / c.shape[1] - shape[0] / shape[1]) > .02:
        return None                                                        # not the cover of this picture
    return cv2.resize(c, (shape[1], shape[0]), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255


def finish(path, even, full):
    with fits.open(path, memmap=False) as hl:
        a, hdr = np.array(hl[0].data, F32), hl[0].header.copy()
    planes = a if a.ndim == 3 else a[None]
    has = planes.any(0)
    if has.any():
        if even and len(planes) == 3:
            mid = [float(np.median(p[has][::7])) for p in planes]
            for p, m in zip(planes, mid):
                p[has] += F32(np.mean(mid) - m)
        if full:
            lo, hi = float(planes[:, has].min()), float(planes[:, has].max())
            if hi > lo:
                planes[:, has] = np.maximum((planes[:, has] - F32(lo)) / F32(hi - lo), F32(1e-7))
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        part = Path(path).with_suffix('.part')
        fits.writeto(part, a, hdr, overwrite=True)
        part.replace(path)


def colour_frames(files, ahead=4):
    """RAW files one by one as float pictures h x w x 3, top row first, in the numbers of the sensor. The next few are worked out
    while one is used"""
    from collections import deque

    from . import raw
    from .debayer import debayer
    files = [Path(f) for f in files]

    def one(f):
        try:
            a, at = raw.read(f)
        except (ValueError, OSError) as e:
            raise FrameError(f'không đọc được file RAW {f.name}: {e}') from e
        return np.ascontiguousarray(np.moveaxis(debayer(a, at), 0, -1))     # OpenCV writes only into plain arrays
    ahead = max(1, min(ahead, _workers(5e7)))
    with ThreadPoolExecutor(ahead) as pool:
        jobs, left = deque(), iter(files)
        for f in left:
            jobs.append(pool.submit(one, f))
            if len(jobs) > ahead:
                yield jobs.popleft().result()
        while jobs:
            yield jobs.popleft().result()
