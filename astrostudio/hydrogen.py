"""Our own drawing of where hydrogen lies (data/hydrogen.tsv), to stand in for the H-alpha plate of skyplates.bin in
projects with 'plates': 2. gate/compare_hydrogen.py lays both under real pictures. How the table was made, and why: docs/nghien-cuu/kho-mask-ha.md

It says where to look, never what is seen: no light in a picture comes from here. What is not drawn is not known; it does not say
that there is no hydrogen."""
import functools
from pathlib import Path

import cv2
import numpy as np

from . import skyplates
from .skyplates import TO_GALACTIC

FILE = Path(__file__).with_name('data') / 'hydrogen.tsv'
NONE = .3                                                                         # rayleighs, the least the old plate has too
SIDE = 1024                                                                       # the size find() works at, as skyplates.guide()
LEAST = 7                                                                         # points across: what is smaller the app finds by itself
SOFT = .3                                                                         # how wide a rim is, as a share of the half width


def _unit(ra, dec):
    a, d = np.radians(ra), np.radians(dec)
    return np.array([np.cos(d) * np.cos(a), np.cos(d) * np.sin(a), np.sin(d)])


@functools.lru_cache(1)
def shapes():
    """-> [(name, shape, light, size, points)], size in degrees: disc (long, short, angle), ring (diameter, thickness), line (thickness,)"""
    out = []
    for n, row in enumerate(FILE.read_text(encoding='utf-8').splitlines(), 1):
        if not row or row[0] == '#':
            continue
        try:
            name, shape, light, size, points = row.split('\t')
            size, _, angle = size.partition('@')
            size = [float(x) for x in size.split('x')] + ([float(angle)] if angle else [])
            points = [tuple(float(x) for x in p.split(',')) for p in points.split()]
            if len(size) != {'disc': 3, 'ring': 2, 'line': 1}[shape] or (len(points) > 1) != (shape == 'line') or min(map(len, points)) != 2:
                raise ValueError(shape)
        except (ValueError, KeyError) as e:
            raise RuntimeError(f'{FILE.name}, line {n}: cannot be read ({e})') from None
        out.append((name, shape, float(light), size, points))
    return out


def _apart(v, c):
    """degrees between the unit vectors v and c; by the chord, exact for small angles too"""
    return np.degrees(2 * np.arcsin(np.clip(np.linalg.norm(v - c, axis=-1) / 2, 0, 1)))


def _inside(d):
    """d: how far out, 1 = the edge. 1 well inside, half at the edge, 0 outside"""
    t = np.clip((1 + SOFT - d) / (2 * SOFT), 0, 1)
    return t * t * (3 - 2 * t)


def _drawn(shape, size, points, v):
    """0-1 of one shape for unit vectors v (n x 3, J2000)"""
    if shape == 'line':
        far = np.full(len(v), np.pi)
        for a, b in zip(points, points[1:]):
            a, b = _unit(*a), _unit(*b)
            t = np.clip(((v - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)[:, None]
            far = np.minimum(far, np.linalg.norm(v - (a + t * (b - a)), axis=1))
        return _inside(np.degrees(far) / (size[0] / 2))
    ra, dec = points[0]
    c, a, d = _unit(ra, dec), np.radians(ra), np.radians(dec)
    east, north = np.array([-np.sin(a), np.cos(a), 0]), np.array([-np.sin(d) * np.cos(a), -np.sin(d) * np.sin(a), np.cos(d)])
    r = _apart(v, c)
    if shape == 'ring':
        return _inside(np.abs(r - size[0] / 2) / (size[1] / 2))
    t = np.arctan2(v @ east, v @ north) - np.radians(size[2])
    return _inside(np.hypot(r * np.cos(t) / (size[0] / 2), r * np.sin(t) / (size[1] / 2)))


def _reach(shape, size, points):
    """a circle around all of a shape: unit vector, degrees"""
    p = np.array([_unit(*x) for x in points])
    c = p.mean(0)
    c /= np.linalg.norm(c)
    half = max(size[:2]) / 2 if shape == 'disc' else sum(size) / 2
    return c, _apart(p, c).max() + half * (1 + SOFT) + .1


def plate(gal):
    """What stands in for the H-alpha plate of skyplates: the drawn clouds and nothing between them. The Milky Way itself is not in
    it: red light along it is mostly starlight behind dust, which has a region of its own. gal: galactic unit vectors"""
    return np.minimum(drawing(gal), 300)


def guide(sl, gal_of, land=None, log=None):
    """skyplates.guide() without its H-alpha plate: the whole picture held against plate(), and every drawn cloud by itself, find()"""
    b = find(sl, gal_of, land, log)
    a = b and b['trust'] >= .05 and skyplates.guide(sl, gal_of, land, plate) or None                          # no cloud shows: the camera is blind to hydrogen
    if a is None:
        return b
    return {'trust': max(a['trust'], b['trust']), 'stays': np.ones_like(a['stays']), 'most': b['most'], 'drawn': b['drawn'], 'seen': b['seen'],     # what is not drawn is not known: nothing is taken away
            **{k: np.maximum(a[k], b[k]) for k in ('sure', 'ha')}}


def drawing(gal):
    """how much hydrogen is drawn at every point of gal (galactic unit vectors, ... x 3), in the units of skyplates' HYDROGEN"""
    v = (gal.reshape(-1, 3) / np.maximum(np.linalg.norm(gal.reshape(-1, 3), axis=1, keepdims=True), 1e-6)).astype(np.float64) @ TO_GALACTIC
    out = np.full(len(v), NONE)
    for name, shape, light, size, points in shapes():
        if name.endswith(' dust'):
            continue
        c, r = _reach(shape, size, points)
        near = np.flatnonzero(v @ c > np.cos(np.radians(min(r, 180))))
        if len(near):
            out[near] = np.maximum(out[near], light * _drawn(shape, size, points, v[near]))
    return out.reshape(gal.shape[:-1]).astype(np.float32)


def moved(degrees):
    """the drawing pushed along the Milky Way to where it is wrong, without what then lies on something drawn: a check on find()"""
    t, out = np.radians(degrees), []
    turn = np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1]])
    for name, shape, light, size, points in shapes():
        v = np.array([_unit(*p) for p in points]) @ TO_GALACTIC.T @ turn.T @ TO_GALACTIC
        points = [(float(np.degrees(np.arctan2(y, x)) % 360), float(np.degrees(np.arcsin(z)))) for x, y, z in v]
        c = _reach(shape, size, points)[0]
        if max(float(_drawn(*x[1:2], *x[3:], c[None])[0]) for x in shapes()) < .2:
            out.append((name, shape, light, size, points))
    return out


def _fit(T, v, wt):
    K = (T * wt[:, None]).T @ T
    K[np.diag_indices(len(K))] += 1e-9 * np.trace(K) / len(K)
    return np.linalg.solve(K, (T * wt[:, None]).T @ v)


def _robust(T, v):
    """least squares in which what does not go with the rest counts less and less"""
    wt = np.ones(len(v))
    for _ in range(6):
        co = _fit(T, v, wt)
        e = v - T @ co
        wt = 1 / (1 + (e / (3 * max(1.4826 * float(np.median(np.abs(e))), 1e-9))) ** 2) ** 2
    return co


def find(sl, gal_of, land=None, log=None, drawing=None):
    """What skyplates.guide() is asked, answered with the drawing: every cloud is looked for by itself, against the sky right around
    it. sl: linear picture without its stars, H x W x 3; gal_of(w, h): the directions of a w x h copy; land: 0-1, or None; drawing: instead of shapes().
    -> {'trust', 'sure', 'stays', 'ha'} as guide() gives them, 'most': their light with its faint rim, unweighed,
    'drawn': 0-1 where the table has anything at all, small clouds too, and 'seen': {name: 0-1}; None = the picture shows none of them.

    A cloud counts when red light fills its shape better than the same shape moved about, and when that light is pink: hydrogen
    shines in blue-green too, starlight behind dust lacks blue most of all. Only a shape named '... dust' may be yellow; it says
    nothing about whether the camera sees hydrogen."""
    h, w = sl.shape[:2]
    q = max(1., max(h, w) / SIDE)
    W, H = int(round(w / q)), int(round(h / q))
    gal = gal_of(W, H) if min(W, H) >= 64 else None
    if gal is None:
        return None
    a = cv2.resize(sl.astype(np.float32), (W, H), interpolation=cv2.INTER_AREA)
    a = np.dstack([cv2.medianBlur(np.minimum(cv2.medianBlur(c, 5), c), 5) for c in cv2.split(a)])              # what was left of the stars
    ok = np.ones((H, W), bool) if land is None else cv2.resize(land.astype(np.float32), (W, H), interpolation=cv2.INTER_AREA) < .03
    lit = a[..., 1][(a[..., 1] > 0) & ok]
    if lit.size < 1000:
        return None
    ok &= a[..., 1] > .25 * np.percentile(lit, 70)
    ok = cv2.erode(ok.astype(np.uint8), np.ones((5, 5), np.uint8), borderType=cv2.BORDER_REFLECT) > 0
    unit = float(np.median(a[..., 1][ok])) if ok.any() else 0
    if unit <= 0:
        return None
    a /= unit
    u = max(W, H) / 1024
    v = (gal.reshape(-1, 3) / np.linalg.norm(gal.reshape(-1, 3), axis=1, keepdims=True)).astype(np.float64) @ TO_GALACTIC
    ok = ok.ravel()
    mid = W * (H // 2) + W // 2
    px = float(_apart(v[mid - 20], v[mid + 20])) / 40                             # degrees in a point
    if not px > 0:
        return None
    drawn = [(name, light, _reach(shape, size, points), shape, size, points) for name, shape, light, size, points in drawing or shapes() if not name.endswith(' glow')]      # a glow has no edge to look for
    drawn = [(*x, _drawn(*x[3:], v)) for x in drawn if x[2][1] > LEAST * px and (v @ x[2][0]).max() > np.cos(np.radians(min(x[2][1], 180)))]
    ha, sure, most, seen = np.zeros(H * W, np.float32), np.zeros(H * W, np.float32), np.zeros(H * W, np.float32), {}
    flat = [np.log(np.maximum(cv2.GaussianBlur(a[..., i], (0, 0), 1.2), 1e-3)).ravel() for i in range(3)]       # colours are ratios: thin haze or a glow leaves them be
    yy, xx = (x.ravel() for x in np.mgrid[0:H, 0:W])
    for name, light, (c, r), shape, size, points, P in drawn:
        far = _apart(v, c)
        others = np.max([x[-1] for x in drawn if x[0] != name] or [np.zeros(H * W)], axis=0)
        here = np.flatnonzero(ok & (far < 1.9 * r) & ((others < .3) | (P > .5)))
        p = P[here]
        inside = int((p > .5).sum())
        if inside < LEAST ** 2 / 2 or (p < .1).sum() < inside / 2 or inside < .4 * (P > .5).sum():               # too small, or nothing to hold it against
            continue
        few = here[::max(1, len(here) // 20000)]
        x, y = (xx[few] - xx[few].mean()) / max(np.ptp(xx[few]), 1), (yy[few] - yy[few].mean()) / max(np.ptp(yy[few]), 1)
        T = np.c_[np.ones(len(few)), x, y, x * x, x * y, y * y, flat[1][few]]
        out = P[few] < .1
        if out.sum() < 100:
            continue
        rg, bg = flat[0][few], flat[2][few]
        with_p = np.c_[T, P[few]]
        red, blue = float(_robust(with_p, rg)[-1]), float(_robust(with_p, bg)[-1])
        co = _robust(T[out], rg[out])
        e = rg - T @ co
        # the same shape laid beside itself: what a chance patch of this sky gives
        rng, chance = np.random.default_rng(1), []
        grid = P.reshape(H, W)
        step = max(3, int(1.15 * r / px))
        for t in np.arange(8) * np.pi / 4 + rng.uniform(0, .5):
            moved = grid[np.clip(yy[few] - int(step * np.sin(t)), 0, H - 1), np.clip(xx[few] - int(step * np.cos(t)), 0, W - 1)]
            use = P[few] < .3
            if (moved[use] > .5).sum() > 30:
                chance.append(float(_robust(np.c_[T[use], moved[use]], rg[use])[-1]))
        if len(chance) < 3:
            continue
        chance = max(float(np.sqrt(np.mean(np.square(chance)))), .002)
        sharp = _smooth(red / chance, 2., 4.) * _smooth(red, .004, .012) * (1 if name.endswith(' dust') else _smooth(blue / max(red, 1e-6), -.35, -.05))
        if log:
            log(f'   {name}: red {red:+.4f}, blue {blue:+.4f}, by chance {chance:.4f} -> {sharp:.2f}')
        seen[name] = max(sharp, seen.get(name, 0.))
        if sharp < .05:
            continue
        x, y = (xx - xx[few].mean()) / max(np.ptp(xx[few]), 1), (yy - yy[few].mean()) / max(np.ptp(yy[few]), 1)
        on = np.flatnonzero(P > .02)
        full = np.c_[np.ones(len(on)), x[on], y[on], x[on] ** 2, x[on] * y[on], y[on] ** 2, flat[1][on]] @ co
        more = np.zeros(H * W, np.float32)                                        # red light beyond the colour of the sky around it
        more[on] = (np.exp(np.clip(flat[0][on], -5, 5)) - np.exp(np.clip(full, -5, 5))) * ok[on]
        wide = cv2.GaussianBlur(more.reshape(H, W), (0, 0), max(.8, 5 * u)).ravel()
        n1 = 1.4826 * float(np.median(np.abs(e[out] - np.median(e[out])))) / max(1., 5 * u) + 1e-6
        more, wide = np.maximum(more[on], 0), np.maximum(wide[on], 0)
        s = P[on] * sharp * wide ** 2 / (wide ** 2 + 4 * n1 ** 2)
        ha[on], sure[on] = np.maximum(ha[on], more * s), np.maximum(sure[on], s)
        most[on] = np.maximum(most[on], np.maximum(wide, more * s) * P[on] * sharp)
    if not seen or max(seen.values()) < .05:
        return None
    return {'trust': max([0., *(x for n, x in seen.items() if not n.endswith(' dust'))]), 'sure': sure.reshape(H, W), 'stays': np.ones((H, W), np.float32), 'ha': (ha * unit).reshape(H, W),
            'most': (most * unit).reshape(H, W), 'drawn': np.maximum(np.clip(plate(gal) / 10, 0, 1), sure.reshape(H, W)), 'seen': seen}


def _smooth(x, lo, hi):
    t = float(np.clip((x - lo) / (hi - lo), 0, 1))
    return t * t * (3 - 2 * t)
