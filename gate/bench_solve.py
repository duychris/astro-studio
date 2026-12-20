"""How robust and how fast is blindsolve.find? Takes solved FITS files (any project's *_solve/solved.fits) as the truth,
spoils them the ways real pictures are spoiled, and counts the right answers.

  python -s gate/bench_solve.py <cache dir> <solved.fits>... [--only crop2,trail] [--base name] [--known]

Not part of the gate: it needs real pictures and takes minutes."""
import argparse
import sys
import time
import warnings
from pathlib import Path

import cv2
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from astrostudio import blindsolve, tools  # noqa: E402

warnings.filterwarnings('ignore')


def base(path, cache):
    p = Path(path)
    name = p.parents[2].name
    f = Path(cache) / f'{name}.npz'
    if not f.exists():
        d = np.nan_to_num(fits.getdata(p).astype(np.float32))
        lum = d.mean(0) if d.ndim == 3 else d
        np.savez(f, lum=lum, hdr=fits.getheader(p).tostring())
    z = np.load(f)
    w = WCS(fits.Header.fromstring(str(z['hdr'])), naxis=2)
    if w.sip is None:                                      # a SIP ctype without coefficients
        w.wcs.ctype = [c.replace('-SIP', '') for c in w.wcs.ctype]
    return name, z['lum'], w


def noise_of(a):
    s = a[::5, ::5]
    return 1.4826 * np.median(np.abs(s - np.median(s)))


def cases(lum, deg_per_px):
    """name, picture, (x, y) in the base picture of its middle, pixels of the base per pixel, mirrored"""
    H, W = lum.shape
    rng = np.random.default_rng(1)
    mid = ((W - 1) / 2, (H - 1) / 2)
    sd = noise_of(lum)
    k = max(1, round(W / 3000))
    s = cv2.resize(lum[:H // k * k, :W // k * k], (W // k, H // k), interpolation=cv2.INTER_AREA) if k > 1 else lum
    sm = ((W // k * k - 1) / 2, (H // k * k - 1) / 2)
    ssd = noise_of(s)
    yield 'full', lum, mid, 1
    for deg in (5, 3, 2, 1.5, 1):
        w = int(deg / deg_per_px)
        if 700 <= w < 0.8 * W:
            h = w * 2 // 3
            for tag, fx, fy in (('', .5, .5), ('b', .2, .25)):
                x0, y0 = int((W - w) * fx), int((H - h) * fy)
                yield f'crop{deg:g}{tag}', np.ascontiguousarray(lum[y0:y0 + h, x0:x0 + w]), (x0 + (w - 1) / 2, y0 + (h - 1) / 2), 1
    yield 'blur', cv2.GaussianBlur(s, (0, 0), 5), sm, k
    ring = np.zeros((23, 23), np.float32)
    cv2.circle(ring, (11, 11), 10, 1, -1)
    cv2.circle(ring, (11, 11), 4, 0, -1)
    yield 'donut', cv2.filter2D(s, -1, ring / ring.sum()), sm, k
    line = np.zeros((31, 31), np.float32)
    cv2.line(line, (3, 8), (27, 22), 1, 1)
    yield 'trail', cv2.filter2D(s, -1, line / line.sum()), sm, k
    yield 'noise', s + rng.normal(0, 8 * ssd, s.shape).astype(np.float32), sm, k
    yield 'mirror', s[:, ::-1].copy(), sm, k
    yield 'upside', s[::-1].copy(), sm, k
    x = np.clip((s - np.median(s) + 3 * ssd) / (60 * ssd), 0, None)
    yield 'stretched', (np.clip(np.arcsinh(5 * x) / np.arcsinh(50), 0, 1) ** 0.8 * 255).astype(np.uint8).astype(np.float32) / 255, sm, k
    hot = s.copy()
    n = 600
    hot[rng.integers(0, s.shape[0], n), rng.integers(0, s.shape[1], n)] = rng.uniform(.2, 1, n)
    yield 'hot', hot, sm, k
    b = s.copy()
    m = s.shape[1] // 8
    b[:, :m] = 0
    b[:m // 2] = 0
    b[5:60, 5:60] = np.nan
    yield 'border', b, sm, k
    g = np.mgrid[0:s.shape[0], 0:s.shape[1]][1] / s.shape[1]
    yield 'glow', (s + 300 * ssd * g ** 3).astype(np.float32), sm, k
    pts = np.zeros_like(s)
    pts[rng.integers(20, s.shape[0] - 20, 200), rng.integers(20, s.shape[1] - 20, 200)] = rng.uniform(.05, 1, 200)
    yield 'RANDOM', cv2.GaussianBlur(pts, (0, 0), 1.5) + rng.normal(0, 1e-4, s.shape).astype(np.float32), sm, k


def main():
    a = argparse.ArgumentParser()
    a.add_argument('cache')
    a.add_argument('files', nargs='+')
    a.add_argument('--only', default='')
    a.add_argument('--known', action='store_true', help='tell it the scale and a nearby name')
    a = a.parse_args()
    cat = tools.load()['gaia_astro_catalog']
    Path(a.cache).mkdir(parents=True, exist_ok=True)
    good = bad = 0
    total = 0
    for f in a.files:
        name, lum, w = base(f, a.cache)
        c0 = w.all_pix2world([[lum.shape[1] / 2, lum.shape[0] / 2], [lum.shape[1] / 2 + 100, lum.shape[0] / 2]], 0)
        v = blindsolve._unit(*np.radians(c0).T)
        dpp = np.degrees(np.linalg.norm(v[0] - v[1])) / 100
        for case, img, (x, y), k in cases(lum, dpp):
            if a.only and case not in a.only.split(','):
                continue
            ra, dec = w.all_pix2world([[x, y]], 0)[0]
            fov = np.degrees(2 * np.arctan(np.radians(dpp * k) * img.shape[1] / 2))
            f_true = 1 / np.radians(dpp * k)
            t = time.time()
            lines = []
            r = blindsolve.find(img, f_true if a.known else None, cat, lines.append, (ra + 2, dec - 1) if a.known else None)
            t = time.time() - t
            if case == 'RANDOM':
                ok = r is None
            else:
                ok = False
                if r:
                    p, q = blindsolve._unit(np.radians([ra, r['ra']]), np.radians([dec, r['dec']]))
                    ok = np.degrees(np.linalg.norm(p - q)) < 0.06 * fov and abs(r['f'] / f_true - 1) < 0.06
            good, bad, total = good + ok, bad + (not ok), total + t
            print(f"{'ok  ' if ok else 'MISS'} {name:12s} {case:10s} {fov:5.1f} deg {t:6.1f} s  " +
                  (f"{r['votes']}/{r['of']}" if r else 'nothing') + ('' if ok or r else '  ' + lines[0].strip()[:90]), flush=True)
    print(f'{good} right, {bad} wrong, {total:.0f} s in all')


if __name__ == '__main__':
    main()
