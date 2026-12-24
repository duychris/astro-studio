"""Exact position of a picture: blindsolve.py finds the place, scale and turn from the star pattern; here every star of the picture is
paired with the Gaia catalogue and the lens's distortion is measured. Written into the file as a WCS (TAN, or TAN-SIP when the lens
bends the picture)."""
import numpy as np
from astropy.io import fits
from scipy.spatial import cKDTree


def _header(w):
    """w: {'crval', 'crpix' counted from 0, 'cd'}"""
    h = fits.Header()
    h['CTYPE1'], h['CTYPE2'], h['CUNIT1'], h['CUNIT2'] = 'RA---TAN', 'DEC--TAN', 'deg', 'deg'
    h['CRVAL1'], h['CRVAL2'] = (float(v) for v in w['crval'])
    h['CRPIX1'], h['CRPIX2'] = float(w['crpix'][0]) + 1, float(w['crpix'][1]) + 1
    (h['CD1_1'], h['CD1_2']), (h['CD2_1'], h['CD2_2']) = np.asarray(w['cd'], float).tolist()
    h['RADESYS'], h['EQUINOX'] = 'ICRS', 2000.0
    return h


def _plane(v, crval):
    """unit vectors -> degrees on the plane that touches the sky at crval, and which of them lie on this side"""
    a, d = np.radians(crval)
    c = np.array([np.cos(d) * np.cos(a), np.cos(d) * np.sin(a), np.sin(d)])
    east = np.array([-np.sin(a), np.cos(a), 0])
    z = v @ c
    ok = z > .05
    z = np.where(ok, z, 1)
    return np.degrees(np.stack([v @ east / z, v @ np.cross(c, east) / z], 1)), ok


def _terms(p, order, low=0):
    return [(i, j) for i in range(order + 1) for j in range(order + 1 - i) if i + j >= low], \
        np.stack([p[:, 0] ** i * p[:, 1] ** j for i in range(order + 1) for j in range(order + 1 - i) if i + j >= low], 1)


def exact(seen, shape, wcs, vectors, log=lambda *_: None):
    """seen: x y of the picture's stars, brightest first; wcs: a first guess; vectors: catalogue stars around it
    -> {'crval', 'crpix', 'cd', 'A', 'B', 'order', 'stars', 'rms'} or None when too few stars agree"""
    H, W = shape
    half = max(H, W) / 2
    mid = np.array([(W - 1) / 2, (H - 1) / 2])
    # the plane touches the sky in the middle of the picture: the distortion of a lens is counted from there
    p = np.radians(np.asarray(wcs['cd']) @ (mid - wcs['crpix']))
    a, d = np.radians(wcs['crval'])
    c, east = np.array([np.cos(d) * np.cos(a), np.cos(d) * np.sin(a), np.sin(d)]), np.array([-np.sin(a), np.cos(a), 0])
    v0 = c + p[0] * east + p[1] * np.cross(c, east)
    v0 /= np.linalg.norm(v0)
    crval = np.degrees([np.arctan2(v0[1], v0[0]) % (2 * np.pi), np.arcsin(v0[2])])
    sky0, ok0 = _plane(vectors, wcs['crval'])
    at = (sky0 @ np.linalg.inv(np.asarray(wcs['cd'])).T + wcs['crpix'])
    keep = ok0 & ((at > -.05 * half) & (at < [W + .05 * half, H + .05 * half])).all(1)
    if keep.sum() < 8 or len(seen) < 8:
        return None
    at, vec = at[keep], vectors[keep]
    sky, _ = _plane(vec, crval)
    tree = cKDTree(seen)
    u = (at - mid) / half                                   # where the first guess puts them; the correction is a smooth curve on top
    move, best = np.zeros_like(at), None
    diag = np.hypot(H, W)
    steps = [(1, .006), (1, .004), (2, .003), (3, .002), (3, .0012), (4, .0008), (5, .0006), (5, .0005)]
    for order, reach in steps:
        r = max(2., reach * diag)
        dist, j = tree.query(at + move, distance_upper_bound=r)
        ok = np.isfinite(dist)
        # one catalogue star per star of the picture: the nearest
        near = np.full(len(seen), np.inf)
        np.minimum.at(near, j[ok], dist[ok])
        ok[ok] = dist[ok] <= near[j[ok]]
        n = int(ok.sum())
        if n < 8:
            break
        order = min(order, 1 if n < 25 else 2 if n < 60 else 3 if n < 120 else order)
        t = _terms(u, order)[1]
        diff = seen[j[ok]] - at[ok]
        good = np.ones(n, bool)
        for _ in range(5):
            coef = np.linalg.lstsq(t[ok][good], diff[good], rcond=None)[0]
            e = np.hypot(*(diff - t[ok] @ coef).T)
            good = e < max(3 * np.median(e[good]), .4)
        move = t @ coef
        i = np.flatnonzero(ok)[good]
        best = seen[j[i]], sky[i], order
    if best is None or len(best[0]) < 8:
        return None
    xy, s, order = best
    # pixel -> sky, as the file wants it: linear part and a polynomial, both linear in the unknowns once the centre is fixed
    crpix = mid.copy()
    for order in range(order, 0, -1):
        crpix = mid.copy()
        for _ in range(4):
            q = (xy - crpix) / half
            names, t = _terms(q, order)
            use = np.ones(len(q), bool)
            for _ in range(4):
                k = np.linalg.lstsq(t[use], s[use], rcond=None)[0]
                e = np.hypot(*(t @ k - s).T)
                use = e < max(3 * np.median(e[use]), 1e-9)
            lin = np.stack([k[names.index((1, 0))], k[names.index((0, 1))]], 1) / half       # degrees per pixel
            if abs(np.linalg.det(lin)) < 1e-14:
                return None
            crpix = crpix - np.linalg.solve(lin, k[names.index((0, 0))])
            if np.hypot(*np.linalg.solve(lin, k[names.index((0, 0))])) < 1e-4:
                break
        if np.hypot(*(crpix - mid)) < .3 * half:            # else the curve ran away: a stiffer one
            break
    scale = np.sqrt(abs(np.linalg.det(lin)))
    rms = float(np.sqrt(np.mean(e[use] ** 2)) / scale)
    out = {'crval': crval.tolist(), 'crpix': crpix.tolist(), 'cd': lin.tolist(), 'order': order, 'stars': int(use.sum()), 'rms': rms,
           'A': {}, 'B': {}}
    if order > 1:
        back = np.linalg.inv(lin)
        for (i, j), kk in zip(names, k):
            if i + j > 1:
                f = back @ kk / half ** (i + j)
                out['A'][i, j], out['B'][i, j] = float(f[0]), float(f[1])
    return out


def upright(w, height):
    """The same place for the picture turned top to bottom"""
    w = {**w, 'crpix': [w['crpix'][0], height - 1 - w['crpix'][1]], 'cd': (np.asarray(w['cd'], float) * [1, -1]).tolist()}
    if w.get('order', 1) > 1:
        w['A'] = {(i, j): v * (-1) ** j for (i, j), v in w['A'].items()}
        w['B'] = {(i, j): -v * (-1) ** j for (i, j), v in w['B'].items()}
    return w


def header(w):
    h = _header(w)
    if w.get('order', 1) > 1:
        h['CTYPE1'], h['CTYPE2'] = 'RA---TAN-SIP', 'DEC--TAN-SIP'
        for k in 'AB':
            h[f'{k}_ORDER'] = w['order']
            for (i, j), v in w[k].items():
                h[f'{k}_{i}_{j}'] = v
    return h


def solve(img, catalogue, scale=None, near=None, log=print):
    """img: planes x h x w or h x w, linear -> (what blindsolve found, the exact WCS or None); (None, None) when the place is not found.
    scale: focal length in pixels; near: (ra, dec) the picture is thought to show"""
    from . import blindsolve, frames
    from .healpix import gaia
    lum = img.mean(0) if img.ndim == 3 else img
    hit = blindsolve.find(lum, scale, catalogue, log, near)
    if not hit or 'wcs' not in hit:
        return hit, None
    seen = frames.stars(np.nan_to_num(lum) * np.float32(65535 if np.nanmax(lum) <= 2 else 1), most=2500)[0][:, :2]
    h, w = lum.shape
    wide, high = (np.degrees(2 * np.arctan(k / 2 / hit['f'])) for k in (w, h))
    around = np.degrees(np.arctan(np.hypot(h, w) / 2 / hit['f'])) * 1.05
    if around < 4:                                          # few patches: read straight from the file
        _, a, d, _ = gaia(catalogue, hit['ra'], hit['dec'], around)
        v = blindsolve._unit(np.radians(a[:4000]), np.radians(d[:4000]))
    else:
        v = blindsolve._sky(str(catalogue)).stars(float(f'{wide * high / 8:.1g}')).cone((hit['ra'], hit['dec']), around).v
    return hit, exact(seen, (h, w), hit['wcs'], v, log)
