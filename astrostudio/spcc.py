"""White balance against real stars (the way SPCC does it): Gaia measured the spectrum of every star in the picture, the curves of the
sensor and filter say how red and how blue this camera should see it. The line between "should" and "did" gives the balance; white
is the light of an average spiral galaxy. Without spectra for this part of the sky, or without the sensor's curves, the temperature
of each star stands in for its spectrum (as PCC does).

Data: Gaia DR3 sampled spectra in the files Siril's users download (Zenodo 14738271), curves: astrostudio/data/spcc."""
import json
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

from . import tools

NM = np.arange(336., 1021., 2.)                             # what Gaia's sampled spectra are given at
HEAD, PIXELS = 128, 16384                                   # one file: header, how many stars up to each patch, the stars
REC = np.dtype([('ra', '<i4'), ('dec', '<i4'), ('pmra', '<i2'), ('pmdec', '<i2'), ('mag', '<i2'), ('exp', 'u1'), ('flux', '<f2', 343)])
TYPICAL = 'Sony IMX571'


class NoSpectra(RuntimeError):
    """this part of the sky is not among the files on this computer"""


@lru_cache(8)
def _curves(kind):
    out = {}
    for f in sorted((tools.DATA / 'spcc' / kind).glob('*.json')):
        try:
            for c in json.loads(f.read_text(encoding='utf-8')):
                w, v = (np.asarray(c[k]['value'], float) for k in ('wavelength', 'values'))
                units = str(c['wavelength'].get('units') or '').lower()
                w = w / (10 if units.startswith('ang') or w.max() > 2500 else 1)
                r = c['values'].get('range')
                i = np.argsort(w)
                y = np.interp(NM, w[i], v[i] / (float(r) if r else 1.), 0, 0)
                for name in {c.get('model'), c.get('name')} - {None}:
                    out.setdefault(name, {})[str(c.get('channel') or '').upper()] = y
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return out


def response(sensor, filt=None):
    """-> 3 x 343: what red, green and blue make of each wavelength; None: a sensor without curves. ValueError: unknown filter"""
    q = _curves('osc_sensors').get(sensor)
    if not q or not {'RED', 'GREEN', 'BLUE'} <= set(q):
        return None
    out = np.stack([q[c] for c in ('RED', 'GREEN', 'BLUE')])
    if filt and filt != 'No filter':
        f = _curves('osc_filters').get(filt)
        if not f:
            raise ValueError(f'no curve for the filter {filt}')
        if {'RED', 'GREEN', 'BLUE'} <= set(f):
            return out * np.stack([f[c] for c in ('RED', 'GREEN', 'BLUE')])
        return out * next(iter(f.values()))
    return out


def white():
    return next(iter(_curves('wb_refs')['Average Spiral Galaxy'].values()))


def spectra(folder, ra, dec, radius):
    """Stars with a spectrum within radius degrees: ra, dec, magnitude, n x 343"""
    from .healpix import around
    folder = Path(folder or '-')
    todo = around(ra, dec, radius)
    got, missing = [], 0
    for chunk in np.unique(todo // PIXELS):
        f = folder / f'siril_cat1_healpix8_xpsamp_{chunk}.dat'
        if not f.is_file():
            missing += int((todo // PIXELS == chunk).sum())
            continue
        end = np.fromfile(f, '<u4', PIXELS, offset=HEAD).astype(np.int64)
        if f.stat().st_size != HEAD + 4 * PIXELS + end[-1] * REC.itemsize:
            raise NoSpectra(f'{f.name} is incomplete')
        all_ = np.memmap(f, REC, 'r', offset=HEAD + 4 * PIXELS)
        for k in todo[todo // PIXELS == chunk] % PIXELS:
            got.append(np.array(all_[end[k - 1] if k else 0:end[k]]))
    if missing > .5 * len(todo) or not got:
        raise NoSpectra('no star spectra for this part of the sky')
    s = np.concatenate(got)
    k = 360 / 2 ** 31
    a, d = s['ra'] * k, s['dec'] * k
    near = np.hypot((((a - ra) + 180) % 360 - 180) * np.cos(np.radians(d)), d - dec) < radius
    s, a, d = s[near], a[near], d[near]
    return a % 360, d, s['mag'] / 1000, s['flux'].astype(np.float32)


def temperatures(catalogue, ra, dec, radius):
    """The same from the catalogue the plate solver uses: ra, dec, magnitude, black-body spectra of each star's temperature"""
    from .healpix import gaia
    s, a, d, mag = gaia(catalogue, ra, dec, radius)
    ok = np.flatnonzero((s['teff'] > 2500) & (s['teff'] < 30000))[:20000]
    return a[ok], d[ok], mag[ok], bodies(s['teff'][ok].astype(np.float32))


def bodies(t):
    x = NM.astype(np.float32)
    f = 1 / (x ** 5 * np.expm1(1.4388e7 / (x[None] * np.asarray(t, np.float32)[:, None])))
    return f / f[:, [120]]


def light(img, fwhm, xy, least=8.):
    """Red, green and blue light of the stars at xy, sky around each taken off; nan for burnt or cut ones and those less
    than `least` times above the noise. img: 3 x h x w"""
    r = max(3., 1.6 * fwhm)
    k = int(np.ceil(2.4 * r)) + 2
    h, w = img.shape[1:]
    out = np.full((len(xy), 3), np.nan)
    top = [.7 * float(p.max()) for p in img]
    gy, gx = np.mgrid[-k:k + 1, -k:k + 1]
    for i, (x, y) in enumerate(xy):
        a, b = int(round(x)), int(round(y))
        if not (k < a < w - k - 1 and k < b < h - k - 1):
            continue
        d = np.hypot(gx - (x - a), gy - (y - b))
        inside = np.clip(r + .5 - d, 0, 1)
        ring = (d > 1.5 * r) & (d < 2.4 * r)
        box = img[:, b - k:b + k + 1, a - k:a + k + 1]
        if (box[:, d < 2].max(1) > top).any() or (box == 0).all(0).any():
            continue
        v = []
        for p in box:
            q = p[ring]
            m = np.median(q)
            s = 1.4826 * np.median(np.abs(q - m)) + 1e-12
            m = q[np.abs(q - m) < 2.5 * s].mean()
            f = float(((p - m) * inside).sum())
            v.append(f if f > least * s * np.sqrt(inside.sum()) else np.nan)
        out[i] = v
    return out


def line(x, y):
    """y = a + b x through most of the points (repeated medians, then the points close to it)"""
    if len(x) > 700:
        i = np.random.default_rng(0).choice(len(x), 700, replace=False)
        u, v = x[i], y[i]
    else:
        u, v = x, y
    with np.errstate(divide='ignore', invalid='ignore'):
        s = (v[None] - v[:, None]) / (u[None] - u[:, None])
    s[~np.isfinite(s)] = np.nan
    b = float(np.nanmedian(np.nanmedian(s, 1)))
    a = float(np.median(y - b * x))
    for _ in range(5):
        e = y - a - b * x
        ok = np.abs(e) < 2.5 * 1.4826 * np.median(np.abs(e)) + 1e-9
        if ok.sum() < 10:
            break
        b, a = np.polyfit(x[ok], y[ok], 1)
    return float(a), float(b), float(1.4826 * np.median(np.abs(y - a - b * x)))


def gains(img, wcs, stars, resp, log=print):
    """img: 3 x h x w linear; wcs: astropy WCS; stars: ra, dec, magnitude, spectra; resp: response() -> factors for R, G, B (G = 1)"""
    from scipy.spatial import cKDTree

    from . import frames
    seen, fw, _ = frames.stars(img * np.float32(65535 if img.max() <= 2 else 1), most=3000)
    if len(seen) < 20:
        raise RuntimeError(f'only {len(seen)} stars in the picture')
    ra, dec, mag, flux = stars
    pos = np.stack(wcs.all_pix2world(seen[:, 0], seen[:, 1], 0), 1)
    vec = lambda a, d: np.stack([np.cos(np.radians(d)) * np.cos(np.radians(a)), np.cos(np.radians(d)) * np.sin(np.radians(a)), np.sin(np.radians(d))], 1)  # noqa: E731
    pix = np.sqrt(abs(np.linalg.det(wcs.pixel_scale_matrix)))
    tree = cKDTree(vec(ra, dec))
    d, j = tree.query(vec(pos[:, 0], pos[:, 1]), k=2)
    near = np.degrees(d[:, 0]) / pix < max(2.5, .8 * (fw if np.isfinite(fw) else 3))
    # another catalogue star of like brightness under the same spot would mix its colour in
    alone = (np.degrees(d[:, 1]) / pix > 6) | (mag[np.minimum(j[:, 1], len(mag) - 1)] > mag[np.minimum(j[:, 0], len(mag) - 1)] + 2.5)
    i = np.flatnonzero(near & alone)
    if len(i) < 15:
        raise RuntimeError(f'only {len(i)} stars of the picture are in the catalogue')
    # faint stars read too green: only clear ones, as long as there are enough
    for least in (25., 8.):
        got = light(img, fw if np.isfinite(fw) else 3., seen[i, :2], least)
        ok = np.isfinite(got).all(1)
        if ok.sum() >= 60:
            break
    got, f = got[ok], flux[j[i[ok], 0]]
    if len(got) < 15:
        raise RuntimeError(f'only {len(got)} stars could be measured')
    count = resp * NM                                       # a sensor counts photons: more of them for the same energy in the red
    want = f.astype(np.float64) @ count.T
    ref = white() @ count.T
    k, note = [1., 1., 1.], []
    for c in (0, 2):
        x, y = want[:, c] / want[:, 1], got[:, c] / got[:, 1]
        good = np.isfinite(x) & np.isfinite(y) & (x > 0) & (y > 0) & (y < 20)
        a, b, s = line(x[good], y[good])
        at = a + b * ref[c] / ref[1]
        if not np.isfinite(at) or at <= 0:
            raise RuntimeError('the colours of the stars do not fit the catalogue')
        k[c] = 1 / at
        note.append(s)
    log(f'   {len(got)} sao dùng để cân màu: đỏ x{k[0]:.3f}, lam x{k[2]:.3f} so với lục (sai số {note[0]:.3f}, {note[1]:.3f})')
    return np.array(k), len(got)


def balance(img, k):
    """The factors applied, the brightest kept at 1, the sky of the three colours on one level"""
    k = np.asarray(k, np.float32) / np.float32(max(k))
    out = img * k[:, None, None]
    has = img.any(0)
    small = np.stack([cv2.resize(p, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)[::2, ::2] for p in out])
    in_ = small.any(0)
    sky = []
    for p in small:
        v = p[in_]
        m, s = np.median(v), 0.
        for _ in range(4):                                  # without stars and nebula
            s = 1.4826 * np.median(np.abs(v - m)) + 1e-12
            v = v[(v > m - 3 * s) & (v < m + 2 * s)]
            m = np.median(v)
        sky.append(float(m))
    for p, m in zip(out, sky):
        p += np.float32(np.mean(sky) - m)
    return np.where(has, np.maximum(out, 0), 0).astype(np.float32)
