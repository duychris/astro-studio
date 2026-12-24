"""Where in the sky is this picture? Finds centre, scale and rotation from the star pattern alone, so that platesolve.py
(which needs a starting point) can do the exact job, or, when that gives up, so that the app can write the
coordinates itself.

Neither the place nor the pixel scale has to be known; both help. Without the scale, or when it turns out wrong, the field
widths of LADDER are tried one by one (many TIFFs, e.g. DeepSkyStacker's, record nothing). Catalogue: the Gaia
extract made for Siril (platesolve.py reads the same file) plus Siril's list of named stars for the few that are too bright for Gaia.

1. The brightest stars of every patch of sky, as many per picture area as the picture has bright detections.
2. Triangles of neighbouring stars, compared by side ratios and size, sky region by sky region.
3. Each match predicts where all other stars should be; the first that puts far more detections on stars than chance
   ever could wins. Chance gives up to 9 of 40, a real match usually 25 or more.

PASSES goes from quick to thorough: a few bright catalogue stars at the usual scales, then at very narrow ones, then all
again with many stars. Each time with round point-like detections, then blobs of any shape (defocused, trailed), then
burnt-out stars ranked by size (stretched); a list that is nearly the same as an earlier one is left out. gate/bench_solve.py measures all this on real,
deliberately spoiled pictures: run it after any change here."""
import time
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from scipy.spatial import cKDTree

from .widesolve import catalogue, pix2vec

HEAD, NPIX = 128, 786432             # the 'astrometric extract' of Siril's makers: 128 bytes, star count index, then 16-byte records
REC = np.dtype([('ra', '<i4'), ('dec', '<i4'), ('pm', '<i4'), ('teff', '<u2'), ('mag', '<i2')])
PIXEL8 = 41253 / NPIX                # square degrees of one patch of the file's index
SCALE_TOL, RATIO_TOL = 0.08, 0.004
WIDE_TOL = 0.25                      # natural log; neighbours in LADDER overlap with it
LADDER = (8, 12.5, 20, 32, 5, 3.1, 50, 2, 1.25, 0.8, 0.5)      # picture widths in degrees: usual and quick ones first
SLOW = 1.5                           # narrower ones take most of the time: tried after every kind of detection had its turn
CONE = 12                            # degrees around a named object searched first
DEEP = 70                            # catalogue stars per picture area for the check
KINDS = ('points', 'blobs', 'sized')
PASSES = ((10, 7, False), (10, 7, True), (30, 10, False), (30, 10, True))       # catalogue stars per area, neighbours, slow part
BUDGET = 150                         # seconds for everything


def _unit(ra, dec):
    return np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)], 1)


def _radec(v):
    return float(np.degrees(np.arctan2(v[1], v[0])) % 360), float(np.degrees(np.arcsin(np.clip(v[2], -1, 1))))


# ---------------------------------------------------------------- catalogue
def gaia_bright(path, per_pixel, limit):
    """The per_pixel brightest stars of each of the file's level-8 pixels: unit vectors, magnitude, pixel number."""
    if Path(path).stat().st_size < HEAD + 4 * NPIX or open(path, 'rb').read(30) != b'Siril Gaia DR4 astrometric ext':
        raise ValueError('unknown star catalogue file')
    end = np.fromfile(path, '<u4', NPIX, offset=HEAD).astype(np.int64)
    if Path(path).stat().st_size != HEAD + 4 * NPIX + end[-1] * REC.itemsize:
        raise ValueError('star catalogue file is incomplete')
    stars = np.memmap(path, REC, 'r', offset=HEAD + 4 * NPIX)
    out, pix = [], []
    for a in range(0, NPIX, 16384):
        b = min(a + 16384, NPIX)
        s0, s1 = (end[a - 1] if a else 0), end[b - 1]
        part = stars[s0:s1]
        mag = np.array(part['mag'])
        keep = np.nonzero(mag < limit * 1000)[0]
        patch = np.searchsorted(end[a:b], keep + s0, side='right')
        o = np.lexsort((mag[keep], patch))
        keep, patch = keep[o], patch[o]
        m = np.arange(len(keep)) - np.searchsorted(patch, patch) < per_pixel
        out.append(part[keep[m]])
        pix.append(patch[m] + a)
    out, pix = np.concatenate(out), np.concatenate(pix)
    k = 2 * np.pi / 2 ** 31
    return _unit(out['ra'] * k, out['dec'] * k), out['mag'] / 1000, pix


class StarList:
    """Stars at a density that suits one picture size. rank: 0.. = place among the stars of one picture area."""

    def __init__(self, v, rank):
        self.v, self.rank, self._tree = v, rank, None

    @property
    def tree(self):
        self._tree = self._tree or cKDTree(self.v, balanced_tree=False, compact_nodes=False)
        return self._tree

    def cone(self, near, radius_deg):
        m = self.v @ _unit(np.radians([near[0]]), np.radians([near[1]]))[0] > np.cos(np.radians(min(radius_deg, 179)))
        return StarList(self.v[m], self.rank[m])


class Sky:
    """The catalogue file, read when needed (about 5 s; once more, deeper, for fields below 1.3 degrees)."""

    def __init__(self, path):
        self.path, self.raw, self.lists = path, {}, {}

    def stars(self, area_deg2):
        if area_deg2 not in self.lists:
            self.lists[area_deg2] = self._make(area_deg2)
        return self.lists[area_deg2]

    def _make(self, area):
        deep = area < 1.2
        if deep not in self.raw:
            self.raw[deep] = gaia_bright(self.path, *((24, 15.5) if deep else (8, 14.5)))
        v, mag, pix = self.raw[deep]
        level = int(np.clip(np.round(np.log(41253 / 12 / (area / 4)) / np.log(4)), 0, 8))
        per = 41253 / (12 * 4 ** level) / area         # patch area / picture area
        n = max(2, round(DEEP * per))
        patch = pix >> (2 * (8 - level))               # nested numbering: still in order
        if level < 8:
            bright = mag < np.partition(mag, min(len(mag) - 1, 12 * 4 ** level * n * 4))[min(len(mag) - 1, 12 * 4 ** level * n * 4)]
            v, mag, patch = v[bright], mag[bright], patch[bright]
        o = np.lexsort((mag, patch))
        patch = patch[o]
        r = np.arange(len(o)) - np.searchsorted(patch, patch)
        m = r < n
        v, rank = v[o[m]], r[m] / per
        nv, nm, _ = catalogue()                        # the naked-eye stars Gaia lacks
        nv = nv[nm < 5]
        d, _ = cKDTree(v).query(nv, distance_upper_bound=np.radians(0.02))
        nv = nv[~np.isfinite(d)]
        return StarList(np.concatenate([nv, v]), np.concatenate([np.zeros(len(nv)), rank]))


@lru_cache(1)
def _sky(path):
    """one catalogue for all the pictures of a mosaic: reading it takes longer than finding a picture"""
    return Sky(path)


# ---------------------------------------------------------------- picture
def _flatten(lum):
    small = cv2.resize(lum, None, fx=1 / 8, fy=1 / 8, interpolation=cv2.INTER_AREA)
    bg = cv2.resize(cv2.medianBlur(small, 5), lum.shape[::-1], interpolation=cv2.INTER_LINEAR)
    d = lum - cv2.GaussianBlur(bg, (0, 0), 8)
    return d, 1.4826 * float(np.median(np.abs(d - np.median(d)))) + 1e-12


def _star_flux(lum, xy, r=15):
    """Light inside the half-height radius of each star. Burnt-out stars differ by their size alone, so a small fixed window
    would rank the brightest stars of a stretched picture among the faint ones."""
    if not len(xy):
        return np.zeros(0)
    pad = cv2.copyMakeBorder(lum, r, r, r, r, cv2.BORDER_REFLECT)
    x, y = np.round(xy[:, 0]).astype(int) + r, np.round(xy[:, 1]).astype(int) + r
    gy, gx = np.mgrid[-r:r + 1, -r:r + 1]
    dist = np.round(np.hypot(gx, gy)).astype(int).ravel()
    ring = np.stack([(dist == i) for i in range(r + 1)], 1).astype(np.float32)
    win = pad[y[:, None, None] + gy, x[:, None, None] + gx].reshape(len(x), -1)
    prof = win @ ring / ring.sum(0)                    # mean of each ring
    low = np.percentile(win[:, dist >= r - 1], 25, axis=1)
    half = low + 0.5 * (prof[:, :2].max(1) - low)
    inside = np.cumprod(prof > half[:, None], 1)       # rings until the profile first drops below half
    return ((prof - low[:, None]) * inside * ring.sum(0)).sum(1)


def detections(lum, kind='points', n=150):
    """Stars as (x, y, flux), in an order that suits matching: brightest first, but no corner of the picture may fill the
    list alone (a nebula's knots, a cluster). 'points': round and star-sized. 'blobs': any shape up to some 40 pixels. 'sized': points ranked by
    their size too, for stretched pictures; worse than 'points' on noisy ones."""
    h, w = lum.shape
    empty = cv2.dilate((cv2.erode((lum == 0).astype(np.uint8), np.ones((5, 5), np.uint8))), np.ones((25, 25), np.uint8))
    s = 1
    if kind == 'blobs':
        s = 4 if max(w, h) > 1600 else 2
        lum = cv2.resize(lum[:h // s * s, :w // s * s], (w // s, h // s), interpolation=cv2.INTER_AREA)
        empty = cv2.resize(empty, lum.shape[::-1], interpolation=cv2.INTER_NEAREST)
    d, sd = _flatten(lum)
    sm = cv2.GaussianBlur(d, (0, 0), 1.2)
    # a burnt-out area is flat: without a slope every pixel of it would be a peak of its own
    sm += 0.01 * cv2.GaussianBlur(d, (0, 0), 4) + 0.001 * cv2.GaussianBlur(d, (0, 0), 12)
    peak = (sm == cv2.dilate(sm, np.ones((9, 9), np.uint8))) & (sm > (8 if s == 1 else 5) * sd) & (empty == 0)
    peak[:6], peak[-7:], peak[:, :6], peak[:, -7:] = False, False, False, False
    ys, xs = np.nonzero(peak)
    if len(ys) > 6000:
        o = np.argsort(-sm[ys, xs])[:6000]
        ys, xs = ys[o], xs[o]
    if not len(ys):
        return np.zeros((0, 3))
    gy, gx = np.mgrid[-4:5, -4:5]
    win = d[ys[:, None, None] + gy, xs[:, None, None] + gx].clip(0)
    f = win.sum((1, 2)) + 1e-12
    cx, cy = (win * gx).sum((1, 2)) / f, (win * gy).sum((1, 2)) / f
    out = np.stack([(xs + cx) * s + (s - 1) / 2, (ys + cy) * s + (s - 1) / 2, f], 1)
    if s == 1:
        sxx = (win * (gx - cx[:, None, None]) ** 2).sum((1, 2)) / f
        syy = (win * (gy - cy[:, None, None]) ** 2).sum((1, 2)) / f
        single = win[:, 4, 4] / f                      # a hot pixel has nothing around it
        out = out[(np.maximum(sxx, syy) < 3 * np.maximum(1e-6, np.minimum(sxx, syy))) & (single < 0.85)]
    out = out[np.argsort(-out[:, 2])][:2000]
    if kind == 'sized':
        out[:, 2] = _star_flux(lum, out[:, :2])
        out = out[np.argsort(-out[:, 2])]
    if len(out) > 1:                                   # one big star is one star
        pairs = cKDTree(out[:, :2]).query_pairs(0.004 * np.hypot(w, h), output_type='ndarray')
        dup = np.zeros(len(out), bool)
        dup[pairs.max(1) if len(pairs) else []] = True
        out = out[~dup]
    cell = (out[:, 0] * 3 // w) * 2 + out[:, 1] * 2 // h
    place = np.zeros(len(out), int)
    for c in np.unique(cell):
        place[cell == c] = np.arange((cell == c).sum())
    return out[np.argsort(place // 8, kind='stable')][:n]


# ---------------------------------------------------------------- matching
def _triangles(v, reach, near, centre=None):
    """Triangles of each star (of `centre`) with pairs of its `near` nearest neighbours: vertices by side length."""
    tree = cKDTree(v)
    c = np.arange(len(v)) if centre is None else centre
    d, nb = tree.query(v[c], k=min(near + 1, len(v)), distance_upper_bound=reach, workers=-1)
    d, nb = d[:, 1:], nb[:, 1:]
    a, b = np.triu_indices(nb.shape[1], 1)
    ok = np.isfinite(d[:, b]) & (d[:, a] > 0.08 * reach)
    i, k = np.nonzero(ok)
    T = np.stack([c[i], nb[i, a[k]], nb[i, b[k]]], 1)
    p = v[T]
    S = np.sqrt(np.stack([((p[:, 1] - p[:, 2]) ** 2).sum(1), ((p[:, 0] - p[:, 2]) ** 2).sum(1),
                          ((p[:, 0] - p[:, 1]) ** 2).sum(1)], 1))              # side opposite each vertex
    o = np.argsort(S, 1)
    S, T = np.take_along_axis(S, o, 1), np.take_along_axis(T, o, 1)
    m = (S[:, 0] > 0.08 * reach) & (np.diff(S, axis=1).min(1) > 0.02 * S[:, 2])
    S, T = S[m], T[m]
    p = v[T]
    hand = np.sign(np.einsum('ij,ij->i', p[:, 0], np.cross(p[:, 1], p[:, 2])))
    return T, S, hand


def _frame(a, b):
    """Right-handed axes (rows) set by two directions"""
    z = np.cross(a, b)
    z /= np.linalg.norm(z, axis=1, keepdims=True) + 1e-30
    m = a + b
    m /= np.linalg.norm(m, axis=1, keepdims=True)
    return np.stack([m, np.cross(z, m), z], 1)


def _cam(xy, w, h, f, parity):
    x = parity[:, None] * (xy[..., 0] - (w - 1) / 2) / f[:, None]
    y = -(xy[..., 1] - (h - 1) / 2) / f[:, None]
    v = np.stack([x, y, np.ones_like(x)], -1)
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def votes_needed(n):
    """Out of n detections, so that chance does not get there in 1e9 tries. A detection falls on one of the DEEP stars
    with p = 0.008; three are on stars by construction. With many detections two votes more: stars come in clumps."""
    lam = 0.01 * n
    term = np.exp(-lam)
    tail, k = 1 - term, 1                              # chance of k or more
    while tail > 1e-9:
        term *= lam / k
        tail -= term
        k += 1
    return 3 + k + max(0, n - 10) // 15


def locate(xy, w, h, f, stars, tol=SCALE_TOL, per=30, near=10, deadline=np.inf):
    """xy: detections, best first; f: focal length in pixels, right within `tol`. Returns {'ra', 'dec', 'f', 'votes', 'of',
    'R' (camera -> sky), 'parity'} or None."""
    cat_v = stars.v[stars.rank < per]
    if len(cat_v) < 3 or len(xy) < 6:
        return None
    diag = np.hypot(w, h) / f                          # picture diagonal, radians (small-angle; only sets limits)
    tri_xy, check = xy[:30], xy[:40]
    need = votes_needed(len(check))
    reach = 2 * np.sin(min(0.35 * 2 * np.arctan(diag / 2), 0.9) / 2)
    iT, iS, ih = _triangles(pix2vec(tri_xy, w, h, f), reach * (1 + tol), 14)
    if not len(iT):
        return None

    def keys(S):
        return np.stack([S[:, 0] / S[:, 2], S[:, 1] / S[:, 2], np.log(S[:, 2]) * RATIO_TOL / tol], 1)
    tree = cKDTree(keys(iS))

    def hits(R, pts, fs, par, radius=0.004 * diag):
        p = np.einsum('nji,nkj->nki', R, _cam(np.broadcast_to(pts, (len(fs),) + pts.shape), w, h, fs, par))
        return np.isfinite(stars.tree.query(p.reshape(-1, 3), distance_upper_bound=radius, workers=-1)[0]).reshape(len(fs), -1)
    order = np.random.default_rng(0).permutation(len(cat_v))
    for c in np.array_split(order, max(1, len(order) // 30000)):
        T, S, hand = _triangles(cat_v, reach, near, c)
        if not len(T):
            continue
        ci, kk = np.nonzero((m := tree.query(keys(S), k=6, distance_upper_bound=RATIO_TOL, p=np.inf, workers=-1)[1]) < len(iT))
        ii = m[ci, kk]
        for a in range(0, len(ci), 50000):
            cc, jj = ci[a:a + 50000], ii[a:a + 50000]
            fs = f * iS[jj, 2] / S[cc, 2]              # this match's own scale
            par = hand[cc] * ih[jj]                    # mirrored picture or not
            cam = _cam(tri_xy[iT[jj]], w, h, fs, par)
            Fa, Fb = _frame(cam[:, 0], cam[:, 1]), _frame(cat_v[T[cc, 0]], cat_v[T[cc, 1]])
            R = np.einsum('nki,nkj->nij', Fa, Fb)      # sky = cam @ R
            own = (iT[jj] < 12).sum(1)
            m = np.nonzero(hits(R, check[:12], fs, par).sum(1) - own >= 2)[0]        # most candidates stop here
            if not len(m):
                continue
            n = hits(R[m], check, fs[m], par[m]).sum(1)
            j = int(n.argmax())
            if n[j] >= need:
                R, fj, pj = R[m[j]], float(fs[m[j]]), float(par[m[j]])
                ra, dec = _radec(R[2])
                return {'ra': ra, 'dec': dec, 'f': fj, 'votes': int(n[j]), 'of': len(check), 'R': R, 'parity': pj}
        if time.time() > deadline:
            return None
    return None


def refine(hit, xy, w, h, stars):
    """Least squares on every detection that has a star: adds 'wcs' (crval, crpix counted from 0, cd in degrees per pixel),
    'matched' and 'rms' (pixels)."""
    from .widesolve import vec2pix
    diag = np.hypot(w, h)
    c = hit['R'][2]
    near = stars.v[stars.v @ c > np.cos(min(1.5, 0.75 * diag / hit['f']))]
    cam = near @ hit['R'].T
    east = np.cross([0, 0, 1.0], c)
    east /= np.linalg.norm(east) + 1e-30
    north = np.cross(c, east)
    z = near @ c
    sky = np.degrees(np.stack([near @ east / z, near @ north / z, np.radians(np.ones(len(z)))], 1))     # tangent plane
    at = vec2pix(cam, w, h, hit['f'], parity=hit['parity'])
    A, good = None, None
    for radius in (0.004, 0.003, 0.002, 0.0015, 0.0015):
        d, j = cKDTree(at).query(xy, distance_upper_bound=radius * diag)
        m = np.nonzero(np.isfinite(d))[0]
        if len(m) < 6:
            break
        sol = np.linalg.lstsq(sky[j[m]], xy[m], rcond=None)[0]
        A, good = sol, np.hypot(*(sky[j[m]] @ sol - xy[m]).T)
        at = sky @ sol
    if A is None:
        return hit
    cd = np.linalg.inv(A[:2].T)
    hit['wcs'] = {'crval': _radec(c), 'crpix': A[2].tolist(), 'cd': cd.tolist()}
    hit['matched'], hit['rms'] = len(good), float(np.sqrt(np.mean(good ** 2)))
    x = cd @ (np.array([(w - 1) / 2, (h - 1) / 2]) - A[2])
    t = np.radians(x)
    v = c + t[0] * east + t[1] * north
    hit['ra'], hit['dec'] = _radec(v / np.linalg.norm(v))
    hit['f'] = float(1 / np.radians(np.sqrt(abs(np.linalg.det(cd)))))
    return hit


def find(img, scale, catalogue_file, log=print, near=None, budget=BUDGET):
    """Centre of a linear picture (H x W or H x W x 3): {'ra', 'dec', 'f' (focal length in pixels), 'fov', 'wcs', ...} or
    None. scale: the focal length in pixels as far as known, or None. near: (ra, dec) the picture is thought to show."""
    t0 = time.time()
    lum = np.nan_to_num(img.mean(2) if img.ndim == 3 else img, posinf=0, neginf=0).astype(np.float32)
    k = max(1, int(round(max(lum.shape) / 3000)))
    if k > 1:
        H, W = lum.shape[0] // k * k, lum.shape[1] // k * k
        lum = cv2.resize(lum[:H, :W], (W // k, H // k), interpolation=cv2.INTER_AREA)
    h, w = lum.shape
    sets = {kind: detections(lum, kind) for kind in KINDS}
    n = {kind: len(x) for kind, x in sets.items()}
    if max(n.values()) < 6:
        log(f'   tự dò vị trí: chỉ thấy {max(n.values())} sao, không đủ')
        return None
    sky = _sky(str(catalogue_file))
    kinds = []
    for kind in KINDS:
        a = sets[kind][:30, :2]
        if len(a) >= 6 and not any(len(b := sets[q][:30, :2]) and np.mean(cKDTree(b).query(a)[0] < 6) > 0.8 for q in kinds):
            kinds.append(kind)

    def area(f):
        return np.degrees(2 * np.arctan(w / 2 / f)) * np.degrees(2 * np.arctan(h / 2 / f))
    ladder = [(w / 2 / np.tan(np.radians(a / 2)), WIDE_TOL) for a in LADDER]
    # cheap and likely first: the given place and scale, then each of them alone, then the whole sky at every scale
    plan = []
    if scale:
        plan += [([(scale / k, SCALE_TOL)], near is not None)] + ([([(scale / k, SCALE_TOL)], False)] if near else [])
    if near:
        plan.append((ladder, True))
    plan.append((ladder, False))
    r = None
    for i, (scales, cone) in enumerate(plan):
        if scales is ladder:
            log('   tự dò vị trí: ' + ('tiêu cự / kích thước pixel đã cho không khớp hình sao, ' if scale else
                                       'chưa biết tiêu cự, ') + 'thử lần lượt các cỡ khung'
                + (' quanh đối tượng đã nhập' if cone else ' trên cả bầu trời'))
        # an earlier part of the plan may use at most half of the time that is left
        end = time.time() + (budget - (time.time() - t0)) / (1 if i == len(plan) - 1 else 2)
        todo = [(per, nb, kind, f, tol) for per, nb, slow in PASSES for kind in kinds for f, tol in scales
                if slow == (scales is ladder and 2 * np.degrees(np.arctan(w / 2 / f)) < SLOW)]
        for per, nb, kind, f, tol in todo:
            if time.time() > end:
                break
            xy = sets[kind][:, :2]
            s = sky.stars(area(f))
            if cone:
                s = s.cone(near, CONE + np.degrees(np.arctan(np.hypot(w, h) / 2 / f)))
            r = locate(xy, w, h, f, s, tol, per, nb, end)
            if r:
                r = refine(r, xy, w, h, s)
                break
        if r:
            break
    if r:
        r['fov'] = float(np.degrees(2 * np.arctan(w / 2 / r['f'])))
        r['f'] *= k
        if 'wcs' in r:
            r['wcs']['crpix'] = [x * k + (k - 1) / 2 for x in r['wcs']['crpix']]
            r['wcs']['cd'] = (np.array(r['wcs']['cd']) / k).tolist()
            r['rms'] *= k
    log(f"   tự dò vị trí trong {time.time() - t0:.0f} giây: " +
        (f"RA {r['ra']:.2f}°, Dec {r['dec']:+.2f}° ({r['votes']}/{r['of']} sao sáng khớp, khung rộng {r['fov']:.1f}°)"
         if r else f"không tìm ra (thấy {n['points']} sao tròn, {n['blobs']} đốm sáng)"))
    return r
