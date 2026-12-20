"""Where in the sky is this picture? Finds the centre of a stack when neither the file nor the user says what it shows,
so that Siril's plate solver (which needs a starting point) can do the exact job.

The pixel scale (focal length and pixel size) helps but is not needed: without it, or when it turns out wrong, the field
widths of LADDER are tried one by one (many TIFFs, e.g. DeepSkyStacker's, record nothing). Catalogue: Siril's own Gaia
extract (the file its plate solver uses) plus Siril's list of named stars for the few that are too bright for Gaia.

1. The brightest stars of every patch of sky, as many per picture area as the picture has bright detections.
2. Triangles of neighbouring stars, compared by side ratios and size, sky region by sky region.
3. Each match predicts where all other stars should be; the one that puts most detections on a star wins. Chance gives
   about 5 of 40, a real match 15 or more."""
import time
from pathlib import Path

import cv2
import numpy as np
from scipy.spatial import cKDTree

from .widesolve import catalogue, detect, pix2vec

HEAD, NPIX = 128, 786432             # Siril's 'astrometric extract': 128 bytes, star count index, then 16-byte records
REC = np.dtype([('ra', '<i4'), ('dec', '<i4'), ('pm', '<i4'), ('teff', '<u2'), ('mag', '<i2')])
SCALE_TOL, RATIO_TOL = 0.08, 0.004
WIDE_TOL = 0.25                      # natural log; neighbours in LADDER overlap with it
LADDER = (8, 12.5, 20, 32, 50, 5, 3.1, 2, 1.25)      # picture widths in degrees: usual and quick ones first
CONE = 12                            # degrees around a named object searched first
PER_FIELD, DEEP = 30, 70             # catalogue stars per picture area: for the triangles / for the check
MIN_VOTES = 14
LIMIT = 120                          # seconds; only fields below about 2 degrees ever take that long


def _unit(ra, dec):
    return np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)], 1)


def gaia_bright(path, per_patch, level):
    """The per_patch brightest stars of each patch (12 * 4^level patches): unit vectors, brightest first in a patch, rank."""
    if Path(path).stat().st_size < HEAD + 4 * NPIX or open(path, 'rb').read(30) != b'Siril Gaia DR4 astrometric ext':
        raise ValueError('unknown star catalogue file')
    end = np.fromfile(path, '<u4', NPIX, offset=HEAD).astype(np.int64)
    if Path(path).stat().st_size != HEAD + 4 * NPIX + end[-1] * REC.itemsize:
        raise ValueError('star catalogue file is incomplete')
    stars = np.memmap(path, REC, 'r', offset=HEAD + 4 * NPIX)
    step = 4 ** (8 - level)                           # the file is ordered by nested level-8 pixels
    n_patch, block = NPIX // step, max(1, 2048 // step)
    out, rank = [], []
    for a in range(0, n_patch, block):
        b = min(a + block, n_patch)
        s0, s1 = (end[a * step - 1] if a else 0), end[b * step - 1]
        part = np.array(stars[s0:s1])
        patch = np.searchsorted(end[a * step + step - 1:b * step:step], np.arange(s0, s1), side='right')
        keep = np.nonzero(part['mag'] < 14500)[0]
        o = keep[np.lexsort((part['mag'][keep], patch[keep]))]
        first = np.searchsorted(patch[o], np.arange(b - a))
        r = np.arange(len(o)) - first[patch[o]]
        m = r < per_patch
        out.append(part[o[m]])
        rank.append(r[m])
    out, rank = np.concatenate(out), np.concatenate(rank)
    k = 2 * np.pi / 2 ** 31
    return _unit(out['ra'] * k, out['dec'] * k), rank


def star_list(path, area_deg2):
    """(unit vectors, is one of the PER_FIELD brightest) at a density that suits a picture of this area"""
    level = int(np.clip(np.round(np.log(41253 / 12 / (area_deg2 / 4)) / np.log(4)), 0, 8))
    per = 41253 / (12 * 4 ** level) / area_deg2       # patch area / picture area
    v, rank = gaia_bright(path, max(2, round(DEEP * per)), level)
    few = max(1, round(PER_FIELD * per))
    nv, nm, _ = catalogue()
    nv = nv[nm < 5]
    d, _ = cKDTree(v).query(nv, distance_upper_bound=np.radians(0.02))
    nv = nv[~np.isfinite(d)]
    return np.concatenate([nv, v]), np.concatenate([np.ones(len(nv), bool), rank < few])


def _triangles(v, reach, near, centre=None):
    """Triangles of each star (of `centre`) with pairs of its `near` nearest neighbours: vertices by side length."""
    tree = cKDTree(v)
    c = np.arange(len(v)) if centre is None else centre
    d, nb = tree.query(v[c], k=min(near + 1, len(v)), distance_upper_bound=reach)
    d, nb = d[:, 1:], nb[:, 1:]
    a, b = np.triu_indices(nb.shape[1], 1)
    ok = np.isfinite(d[:, b]) & (d[:, a] > 0.08 * reach)
    i, k = np.nonzero(ok)
    T = np.stack([c[i], nb[i, a[k]], nb[i, b[k]]], 1)
    S = np.stack([np.linalg.norm(v[T[:, 1]] - v[T[:, 2]], axis=1), np.linalg.norm(v[T[:, 0]] - v[T[:, 2]], axis=1),
                  np.linalg.norm(v[T[:, 0]] - v[T[:, 1]], axis=1)], 1)         # side opposite each vertex
    o = np.argsort(S, 1)
    S, T = np.take_along_axis(S, o, 1), np.take_along_axis(T, o, 1)
    m = (S[:, 0] > 0.08 * reach) & (np.diff(S, axis=1).min(1) > 0.02 * S[:, 2])
    S, T = S[m], T[m]
    hand = np.sign(np.einsum('ij,ij->i', v[T[:, 0]], np.cross(v[T[:, 1]], v[T[:, 2]])))
    return T, S, hand


def _rotations(a, b):
    """Kabsch for stacks of three vectors: R with R a = b"""
    u, _, vt = np.linalg.svd(np.einsum('nki,nkj->nij', a, b))
    d = np.sign(np.linalg.det(u) * np.linalg.det(vt))
    vt = vt.copy()
    vt[:, 2] *= d[:, None]
    return np.einsum('nji,nkj->nik', vt, u)


def locate(xy, w, h, f, stars, log=print, tol=SCALE_TOL):
    """xy: detections, brightest first; f: focal length in pixels, right within `tol`. Returns {'ra', 'dec', 'f', 'votes', 'of'} or None."""
    v, few = stars
    cat_v = v[few]
    if len(cat_v) < 3:
        return None
    full = cKDTree(v)
    diag = np.hypot(w, h) / f                          # picture diagonal, radians (small-angle; only sets limits)
    tri_xy, check = xy[:30], xy[:40]
    reach = 2 * np.sin(min(0.35 * 2 * np.arctan(diag / 2), 0.9) / 2)
    order = np.random.default_rng(0).permutation(len(cat_v))
    best, t0 = None, time.time()
    img = []
    for parity in (1, -1):
        iv = pix2vec(tri_xy, w, h, f, parity=parity)
        T, S, hand = _triangles(iv, reach * (1 + tol), 14)
        img.append((parity, iv, T, S, hand))
    for c in np.array_split(order, max(1, len(order) // 20000)):
        T, S, hand = _triangles(cat_v, reach, 10, c)
        key = np.stack([S[:, 0] / S[:, 2], S[:, 1] / S[:, 2], np.log(S[:, 2]) * RATIO_TOL / tol, hand], 1)
        for parity, iv, iT, iS, ih in img:
            if not len(iT):
                continue
            ik = np.stack([iS[:, 0] / iS[:, 2], iS[:, 1] / iS[:, 2], np.log(iS[:, 2]) * RATIO_TOL / tol, ih], 1)
            near = cKDTree(ik).query(key, k=4, distance_upper_bound=RATIO_TOL, p=np.inf, workers=-1)[1]
            ci, kk = np.nonzero(near < len(ik))
            if not len(ci):
                continue
            ii = near[ci, kk]
            for a in range(0, len(ci), 20000):
                cc, jj = ci[a:a + 20000], ii[a:a + 20000]
                fs = f * iS[jj, 2] / S[cc, 2]          # this match's own scale
                R = _rotations(_cam(tri_xy[iT[jj]], w, h, fs, parity), cat_v[T[cc]])
                p = np.einsum('nij,nkj->nki', R, _cam(np.broadcast_to(check, (len(cc),) + check.shape), w, h, fs, parity))
                d, _ = full.query(p.reshape(-1, 3), distance_upper_bound=0.004 * diag, workers=-1)
                n = np.isfinite(d).reshape(len(cc), -1).sum(1)
                j = int(n.argmax())
                if best is None or n[j] > best['votes']:
                    x = R[j] @ np.array([0, 0, 1.0])
                    best = {'ra': float(np.degrees(np.arctan2(x[1], x[0])) % 360), 'dec': float(np.degrees(np.arcsin(x[2]))),
                            'f': float(fs[j]), 'votes': int(n[j]), 'of': len(check)}
        if best and best['votes'] >= 22:
            break
        if time.time() - t0 > LIMIT:
            log('   tự dò vị trí: quá 2 phút, dừng')
            break
    return best if best and best['votes'] >= MIN_VOTES else None


def _cam(xy, w, h, f, parity):
    x = parity * (xy[..., 0] - (w - 1) / 2) / f[:, None]
    y = -(xy[..., 1] - (h - 1) / 2) / f[:, None]
    v = np.stack([x, y, np.ones_like(x)], -1)
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def _cone(stars, near, fov):
    c = _unit(np.radians([near[0]]), np.radians([near[1]]))[0]
    m = stars[0] @ c > np.cos(np.radians(CONE + fov))
    return stars[0][m], stars[1][m]


def find(img, scale, catalogue_file, log=print, near=None):
    """Centre of a linear picture (H x W or H x W x 3): {'ra', 'dec', 'f' (focal length in pixels), 'fov', ...} or None.
    scale: the focal length in pixels as far as known, or None. near: (ra, dec) the picture is thought to show."""
    t0 = time.time()
    lum = np.nan_to_num(img.mean(2) if img.ndim == 3 else img).astype(np.float32)
    k = max(1, int(round(max(lum.shape) / 3000)))
    if k > 1:
        lum = cv2.resize(lum, (lum.shape[1] // k, lum.shape[0] // k), interpolation=cv2.INTER_AREA)
    h, w = lum.shape
    try:
        xy = detect(lum)[:, :2]
    except ValueError:                                 # not one star
        xy = np.zeros((0, 2))
    if len(xy) < 12:
        log(f'   tự dò vị trí: chỉ thấy {len(xy)} sao, không đủ')
        return None
    lists = {}

    def attempt(f, tol, cone):
        fov = np.degrees(2 * np.arctan(w / 2 / f))
        if f not in lists:
            lists[f] = star_list(catalogue_file, fov * np.degrees(2 * np.arctan(h / 2 / f)))
        return locate(xy, w, h, f, _cone(lists[f], near, fov) if cone else lists[f], log, tol)

    tries = [(scale / k, SCALE_TOL)] if scale else []
    ladder = [(w / 2 / np.tan(np.radians(a / 2)), WIDE_TOL) for a in LADDER]
    r = None
    for cone in ((True, False) if near else (False,)):
        for i, (f, tol) in enumerate(tries + ladder):
            if i == len(tries):
                log('   tự dò vị trí: ' + ('tiêu cự / kích thước pixel đã cho không khớp hình sao, ' if scale else
                                           'chưa biết tiêu cự, ') + 'thử lần lượt các cỡ khung'
                    + (' quanh đối tượng đã nhập' if cone else ' trên cả bầu trời'))
            r = attempt(f, tol, cone)
            if r:
                break
        if r:
            break
    if r:
        r['f'] *= k
        r['fov'] = float(np.degrees(2 * np.arctan(w * k / 2 / r['f'])))
    log(f"   tự dò vị trí trong {time.time() - t0:.0f} giây: " +
        (f"RA {r['ra']:.2f}°, Dec {r['dec']:+.2f}° ({r['votes']}/{r['of']} sao sáng khớp, khung rộng {r['fov']:.1f}°)"
         if r else 'không tìm ra'))
    return r
