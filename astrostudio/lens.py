"""What a lens does to stars, measured in the pictures themselves (no lens profiles).

align_colours   the lens draws red, green and blue at slightly different sizes: every star gets a red side and a cyan side.
                Red and blue are shifted onto green, by the stars.
follow_stars    frames of a wide lens follow the stars with one flat transform (a homography) only in the middle: the lens bends
                the picture, so stars towards the edges end up as short trails. Here each frame gets a bent map onto the
                reference, from its own stars. Lamps on the land are left out by a mask.
one_lens        the same bend for all frames, measured from all of them: right in dark corners too.
Positions are (x, y) in pixels; rows run the way the array does."""
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
from scipy.spatial import cKDTree


def _terms(xy, w, h, deg):
    x, y = (xy[:, 0] - w / 2) / (w / 2), (xy[:, 1] - h / 2) / (w / 2)
    return np.stack([x ** i * y ** j for i in range(deg + 1) for j in range(deg + 1 - i)], 1)


def _smooth(xy, d, w, h, deg, ridge=1e-3, rounds=6, floor=.15):
    """Smooth surface through offsets d (n x 2) at xy, wrong pairs dropped -> (coefficients, used)"""
    T = _terms(xy, w, h, deg)
    order = np.array([i + j for i in range(deg + 1) for j in range(deg + 1 - i)])
    R = np.diag(ridge * np.maximum(order - 1, 0.)) * 1.
    ok = np.ones(len(d), bool)
    for _ in range(rounds):
        A = T[ok]
        c = np.linalg.solve(A.T @ A / ok.sum() + R + 1e-9 * np.eye(len(R)), A.T @ d[ok] / ok.sum())
        r = np.hypot(*(d - T @ c).T)
        new = r < max(3 * float(np.median(r[ok])), floor)
        if new.sum() < 2 * T.shape[1] or np.array_equal(new, ok):
            break
        ok = new
    return c, ok


def _field(fn, w, h, step=32):
    """fn(points) -> n x 2, worked out on a coarse grid and spread to every pixel: h x w x 2"""
    gw, gh = w // step + 2, h // step + 2
    gx, gy = np.linspace(0, w - 1, gw), np.linspace(0, h - 1, gh)
    p = np.stack([v.ravel() for v in np.meshgrid(gx, gy)], 1)
    v = np.asarray(fn(p), np.float32).reshape(gh, gw, 2)
    mx = np.broadcast_to(np.arange(w, dtype=np.float32) * (gw - 1) / (w - 1), (h, w)).copy()
    my = np.broadcast_to((np.arange(h, dtype=np.float32) * (gh - 1) / (h - 1))[:, None], (h, w)).copy()
    return cv2.remap(v, mx, my, cv2.INTER_LINEAR)


def _shift(ch, off):
    """ch looked up at (x, y) + off"""
    h, w = ch.shape
    mx = off[..., 0] + np.arange(w, dtype=np.float32)
    my = off[..., 1] + np.arange(h, dtype=np.float32)[:, None]
    out = cv2.remap(ch, mx, my, cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    # the ripple of the resampling must not go beyond what stood around
    k = np.ones((3, 3), np.uint8)
    return np.clip(out, cv2.erode(ch, k), cv2.dilate(ch, k))


def colour_offsets(rgb, keep=None, most=6000):
    """Where red and blue star centres lie, seen from the green one -> (xy, red n x 2, blue n x 2)"""
    H, W = rgb.shape[:2]
    g = np.ascontiguousarray(rgb[..., 1], np.float32)
    small = cv2.resize(g, (max(1, W // 4), max(1, H // 4)), interpolation=cv2.INTER_AREA)
    d = g - cv2.resize(cv2.medianBlur(small, 5), (W, H), interpolation=cv2.INTER_LINEAR)
    s = 1.4826 * float(np.median(np.abs(d[::3, ::3] - np.median(d[::3, ::3])))) + 1e-12
    f = cv2.GaussianBlur(d, (0, 0), 1)
    top = (f == cv2.dilate(f, np.ones((15, 15), np.uint8))) & (f > 15 * s) & (g < .6 * float(g.max()))
    if keep is not None:
        top &= keep
    top[:8], top[-8:], top[:, :8], top[:, -8:] = False, False, False, False
    y, x = np.nonzero(top)
    o = np.argsort(-f[y, x])[:most]
    y, x = y[o], x[o]
    if len(y) < 60:
        return np.zeros((0, 2)), np.zeros((0, 2)), np.zeros((0, 2))
    a = np.arange(-5, 6)
    win = rgb[y[:, None, None] + a[:, None], x[:, None, None] + a].astype(np.float64)          # n x 11 x 11 x 3
    win = np.maximum(win - np.percentile(win, 45, axis=(1, 2), keepdims=True), 0) * (np.hypot(*np.meshgrid(a, a)) < 5)[..., None]
    t = win.sum((1, 2)) + 1e-12
    cx, cy = (win * a[:, None]).sum((1, 2)) / t, (win * a[:, None, None]).sum((1, 2)) / t
    c = np.stack([cx, cy], 2)                                                                       # n x colour x (x, y)
    ok = (t.min(1) > 12 * s) & (np.abs(c).max((1, 2)) < 2.5)
    return np.stack([x, y], 1)[ok].astype(float), (c[:, 0] - c[:, 1])[ok], (c[:, 2] - c[:, 1])[ok]


def align_colours(rgb, keep=None, log=print, least=.08, most=4.):
    """-> (picture, fields of the shifts or None). keep: where to look for stars (the sky)"""
    H, W = rgb.shape[:2]
    xy, dr, db = colour_offsets(rgb, keep)
    if len(xy) < 150:
        log('   ít sao quá, không đo được độ lệch màu của ống kính')
        return rgb, None
    lo, hi = xy.min(0), xy.max(0)
    fields, told = [], []
    for d in (dr, db):
        c, ok = _smooth(xy, d, W, H, 3, ridge=3e-3)
        # no stars there (land): the value at the nearest place that has some
        size = np.hypot(*(_terms(xy[ok], W, H, 3) @ c).T)
        told.append(float(np.percentile(size, 90)))
        good = told[-1] >= least and size.max() < most and ok.sum() > 100
        fields.append(_field(lambda p, c=c: _terms(np.clip(p, lo, hi), W, H, 3) @ c, W, H) if good else None)
    log(f'   ống kính vẽ lệch màu: đỏ {told[0]:.2f}, lam {told[1]:.2f} điểm ảnh so với lục ({len(xy)} sao)' +
        ('' if any(f is not None for f in fields) else '; không cần chỉnh'))
    if fields[0] is None and fields[1] is None:
        return rgb, None
    # the middle of a star that lies half outside its window is measured too close: a second look takes the rest
    xy, dr, db = colour_offsets(apply_colours(rgb, fields), keep)
    for k, d in enumerate((dr, db)):
        if fields[k] is not None and len(xy) >= 150:
            c, _ = _smooth(xy, d, W, H, 3, ridge=3e-3)
            fields[k] = fields[k] + _field(lambda p, c=c: _terms(np.clip(p, lo, hi), W, H, 3) @ c, W, H)
    return apply_colours(rgb, fields), fields


def apply_colours(rgb, fields):
    out = np.array(rgb, np.float32)
    empty = out.max(2) <= 0
    for k, f in ((0, fields[0]), (2, fields[1])):
        if f is not None:
            out[..., k] = _shift(np.ascontiguousarray(rgb[..., k], np.float32), f)
    out[empty] = 0
    return out


# ---------------------------------------------------------------- following the stars
def even_sky(a, sky, log=print, near=0., skip=None):
    """The colour the sky drifts through from corner to corner (a lens dims red more towards the corners, so they turn cyan and
    the middle red; town light adds its own), as h x w x 3 factors that make it grey. Brightness stays, the land stays, and only
    slow changes are taken: the Milky Way and a glow at the skyline keep most of their colour. None = too little sky
    near: for panoramas, where a surface over the whole frame is too stiff: the colour is that of the sky within about this
    share of the width. skip: h x w (any size), places not to measure (the Milky Way)"""
    H, W = sky.shape
    f = max(4, W // 300)
    size = (W // f, H // f)
    small = cv2.medianBlur(cv2.resize(np.asarray(a, np.float32), size, interpolation=cv2.INTER_AREA), 5)
    m = cv2.erode((cv2.resize(np.asarray(sky, np.float32), size, interpolation=cv2.INTER_AREA) > .99).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    m &= small.min(2) > 0
    if skip is not None:
        free = m & (cv2.resize(np.asarray(skip, np.uint8), size, interpolation=cv2.INTER_NEAREST) == 0)
        m = free if free.sum() > .3 * m.sum() else m
    if m.sum() < 300:
        return None
    y, x = np.nonzero(m)
    xy = np.stack([x, y], 1).astype(float)
    T = _terms(xy, *size, 2)
    v = np.log(small[m] / small[m].mean(1, keepdims=True))
    fit = np.zeros((len(v), 3))
    co = np.zeros((T.shape[1], 3))
    for c in range(3):
        wt = np.ones(len(v))
        for _ in range(12):
            co[:, c] = np.linalg.lstsq(T * wt[:, None], v[:, c] * wt, rcond=None)[0]
            r = v[:, c] - T @ co[:, c]
            wt = 1 / (1 + (r / (2 * 1.4826 * np.median(np.abs(r)) + 1e-6)) ** 2)
        fit[:, c] = T @ co[:, c]
    rg = np.exp(fit[:, 0] - fit[:, 1])
    log(f'   màu nền trời: đỏ/lục từ {np.percentile(rg, 2):.2f} đến {np.percentile(rg, 98):.2f} qua khung hình, đưa về xám đều')
    lo, hi = xy.min(0), xy.max(0)
    g = np.stack([_field(lambda p, c=c: np.repeat((_terms(np.clip(p / f, lo, hi), *size, 2) @ co[:, c])[:, None], 2, 1), W, H)[..., 0]
                  for c in range(3)], 2)
    if near:
        full = np.zeros((*m.shape, 3), np.float32)
        full[m] = v
        w8, est, done = m.astype(np.float32), None, None
        for k in (1, 2, 4, 8):                                        # places without sky of their own take it from further away
            b = cv2.GaussianBlur(w8, (0, 0), k * near * size[0], borderType=cv2.BORDER_REFLECT)
            e = cv2.GaussianBlur(full, (0, 0), k * near * size[0], borderType=cv2.BORDER_REFLECT) / np.maximum(b, 1e-6)[..., None]
            t = np.clip(b / .25, 0, 1)[..., None]
            est, done = (e * t, t) if est is None else (est + e * t * (1 - done), done + t * (1 - done))
        g = cv2.resize(est / np.maximum(done, 1e-3), (W, H), interpolation=cv2.INTER_CUBIC)
    g = np.exp(-g)
    g /= (g @ np.float32([.25, .5, .25]))[..., None]                 # no brighter, no darker
    w = np.clip(sky, 0, 1).astype(np.float32)[..., None]
    return (g * w + 1 - w).astype(np.float32)


def find_stars(planes, hide=None, most=900):
    """planes: 3 x h x w or h x w. -> n x 2, brightest first, full-size pixels"""
    from .widesolve import detect
    lum = planes.astype(np.float32).mean(0) if planes.ndim == 3 else planes.astype(np.float32)
    h, w = lum.shape
    half = cv2.resize(lum, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    top = float(half.max())
    half = half * (65535 / top if top < 2 else 1)
    try:
        xy = detect(half, 6000)[:, :2] * 2 + .5
    except ValueError:                                     # not one peak
        return np.zeros((0, 2))
    if hide is not None and len(xy):
        q = np.clip(xy.astype(int), 0, [w - 1, h - 1])
        xy = xy[~hide[q[:, 1], q[:, 0]]]
    return xy[:most]


def moving_only(lists, times, log=print):
    """lists: stars of each frame. A lamp stands still from the first frame to the last, a star does not: the lamps go. When most
    points stand still the mount followed the stars (or hardly any time went by): nothing is taken away then"""
    i, j = int(np.argmin(times)), int(np.argmax(times))
    if i == j or min(len(lists[i]), len(lists[j])) < 40:
        return lists
    a = lists[i]
    still = a[cKDTree(lists[j]).query(a)[0] < 1.]
    if not len(still) or len(still) > .4 * len(a):
        return lists
    tree = cKDTree(still)
    log(f'   bỏ {len(still)} đèn đứng yên khỏi phép căn sao')
    return [x[tree.query(x)[0] > 2.] if len(x) else x for x in lists]


class Map:
    """Reference pixel -> pixel of one frame"""

    def __init__(self, H, c, w, h, deg):
        self.H, self.c, self.w, self.h, self.deg = H, c, w, h, deg

    def __call__(self, p):
        q = np.c_[p, np.ones(len(p))] @ self.H.T
        q = q[:, :2] / q[:, 2:]
        return q + _terms(p, self.w, self.h, self.deg) @ self.c


def _match(ref, stars, tree, guess, w, h, r0):
    """Pairs near the guess, tighter each round -> Map, pairs, scatter; None when too few agree"""
    m, near = None, guess
    for r in (r0, r0 / 2, 4., 2.5, 2.):
        d, j = tree.query(near)
        ok = d < r
        if ok.sum() < 25:
            return None
        a, b = ref[ok], stars[j[ok]]
        H, used = cv2.findHomography(a, b, cv2.RANSAC, max(2., min(r, 6.)))
        if H is None or used.sum() < 20:
            return None
        flat = np.c_[a, np.ones(len(a))] @ H.T
        flat = flat[:, :2] / flat[:, 2:]
        deg = 4 if ok.sum() > 150 else 3 if ok.sum() > 70 else 1
        c, good = _smooth(a, b - flat, w, h, deg, ridge=1e-5, floor=.6)
        m = Map(H, c, w, h, deg)
        near = m(ref)
    d, j = tree.query(near)
    ok = d < 2
    seen = ((near > 8) & (near < [w - 8, h - 8])).all(1)
    if ok.sum() < max(25, .3 * min(seen.sum(), len(stars))):
        return None
    return m, int(ok.sum()), float(np.median(d[ok]))


def _vote(guess, stars, reach):
    """Common shift of most stars, when the frames lie further apart than expected"""
    a, b = guess[:250], stars[:250]
    d = (b[None] - a[:, None]).reshape(-1, 2)
    d = d[np.abs(d).max(1) < reach]
    if len(d) < 30:
        return np.zeros(2)
    n = cKDTree(d).query_ball_point(d, 3., return_length=True)
    return np.median(d[np.hypot(*(d - d[n.argmax()]).T) < 3], 0)


def follow_stars(ref, lists, times, t_ref, w, h, known=(), log=print):
    """ref: stars of the reference; lists: stars of each frame; times: seconds, or the frames' order; known: (time, Map) already
    found. Frames are taken outwards from the reference, each guessed from the nearest two. -> [Map or None], notes"""
    done = [(t_ref, lambda p: p)] + list(known)
    maps, note = [None] * len(lists), [''] * len(lists)
    left = set(range(len(lists)))
    for _ in range(len(lists)):
        i = min(left, key=lambda k: (min(abs(times[k] - t) for t, _ in done), k))
        left.discard(i)
        if len(lists[i]) < 25:
            note[i] = f'{len(lists[i])} sao'
            continue
        near = sorted(done, key=lambda q: abs(q[0] - times[i]))[:2]
        p0 = near[0][1](ref)
        guesses = [p0]
        if len(near) > 1 and near[0][0] != near[1][0]:
            guesses.insert(0, p0 + (p0 - near[1][1](ref)) * (times[i] - near[0][0]) / (near[0][0] - near[1][0]))
        tree = cKDTree(lists[i])
        best = None
        for g in guesses:
            best = _match(ref, lists[i], tree, g, w, h, 10.)
            if best:
                break
        for reach in () if best else (40, 160, 500):
            best = _match(ref, lists[i], tree, p0 + _vote(p0, lists[i], reach), w, h, 14.)
            if best:
                break
        if best and best[2] < 1.2:
            maps[i], n, s = best
            note[i] = f'{n} sao, lệch {s:.2f}'
            done.append((times[i], maps[i]))
        else:
            note[i] = 'không khớp'
    return maps, note


def all_stars(planes, hide=None):
    """Every star, the ones in a dark corner too: each is held against the grain around it, where find_stars takes the brightest of
    the whole frame and a corner the lens dims to a fifth is left with hardly any. -> n x 2, best first"""
    lum = planes.astype(np.float32).mean(0) if planes.ndim == 3 else planes.astype(np.float32)
    h, w = lum.shape
    half = cv2.resize(lum, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    f = cv2.GaussianBlur(half, (0, 0), 1.1) - cv2.GaussianBlur(half, (0, 0), 5)
    a = np.abs(f)
    z = f / (1.25 * cv2.blur(np.minimum(a, 3 * float(np.median(a[::3, ::3]))), (81, 81)) + 1e-9)
    y, x = np.nonzero((f == cv2.dilate(f, np.ones((7, 7), np.uint8))) & (z > 6))
    ok = (x > 1) & (y > 1) & (x < f.shape[1] - 2) & (y < f.shape[0] - 2)
    y, x = y[ok], x[ok]
    o = np.argsort(-z[y, x])
    y, x = y[o], x[o]

    def top(l, m, r):
        return np.clip((l - r) / np.minimum(2 * (l - 2 * m + r), -1e-12), -.5, .5)
    xy = np.stack([x + top(f[y, x - 1], f[y, x], f[y, x + 1]), y + top(f[y - 1, x], f[y, x], f[y + 1, x])], 1) * 2. + .5
    if hide is not None and len(xy):
        q = np.clip(xy.astype(int), 0, [w - 1, h - 1])
        xy = xy[~hide[q[:, 1], q[:, 0]]]
    return xy


def _evenly(xy, w, h, per=20, nx=12, ny=8):
    """The best few of every part of the frame"""
    k = np.minimum((xy[:, 0] * nx / w).astype(int), nx - 1) + nx * np.minimum((xy[:, 1] * ny / h).astype(int), ny - 1)
    return xy[np.sort(np.concatenate([np.flatnonzero(k == c)[:per] for c in range(nx * ny)]))]


def _flat(H, p):
    q = np.c_[p, np.ones(len(p))] @ H.T
    return q[:, :2] / q[:, 2:]


def _homography(a, b, unit, rounds):
    """Flat transform a -> b by least squares, far pairs counting less and less -> (H, distances in pixels)"""
    n, z = len(a), np.zeros((len(a), 3))
    A = np.c_[a, np.ones(n)]
    X = np.vstack([np.c_[A, z, -a * b[:, :1]], np.c_[z, A, -a * b[:, 1:]]])
    y, wt = np.r_[b[:, 0], b[:, 1]], np.ones(n)
    for _ in range(rounds):
        ww = np.r_[wt, wt]
        H = np.append(np.linalg.lstsq(X * ww[:, None], y * ww, rcond=None)[0], 1).reshape(3, 3)
        e = np.hypot(*(_flat(H, a) - b).T) * unit
        wt = 1 / (1 + (e / .7) ** 2)
    return H, e


class _Glass:
    """How one lens bends the picture: k = three numbers along the distance from its middle, and where that middle lies"""

    def __init__(self, w, h, k=None):
        self.half, self.mid, self.k = np.hypot(w, h) / 2, np.array([(w - 1) / 2, (h - 1) / 2]), np.zeros(5) if k is None else np.array(k, float)

    def _grow(self, r):
        return 1 + r * (self.k[0] + r * (self.k[1] + r * self.k[2]))

    def straight(self, p):
        q = (p - self.mid) / self.half - self.k[3:]
        return q * self._grow((q * q).sum(1, keepdims=True))

    def bent(self, u):
        q = u.copy()
        for _ in range(30):
            q = u / self._grow((q * q).sum(1, keepdims=True))
        return (q + self.k[3:]) * self.half + self.mid


def one_lens(ref, lists, maps, w, h, log=print):
    """follow_stars gives every frame a bend of its own, from the brightest stars. A dark corner has next to none of those, and there
    the bend was a guess: 28 pixels off after 22 minutes (Fujifilm X-T5, 18 mm) while the middle fitted to .3. But all frames came
    through the same lens: its bend is measured once, from all of them, and a frame only adds how the sky had turned.
    ref, lists: all_stars of the reference and of each frame; maps: from follow_stars. A frame keeps its old map unless the new one
    meets more stars. -> maps"""
    from scipy.optimize import least_squares
    some = [i for i, m in enumerate(maps) if m]
    ref = _evenly(ref, w, h) if len(ref) else ref
    if len(some) < 3 or len(ref) < 300:
        return maps
    edge = np.stack([v.ravel() for v in np.meshgrid(np.linspace(0, w - 1, 9), np.linspace(0, h - 1, 7))], 1)
    moved = {i: float(np.median(np.hypot(*(maps[i](edge) - edge).T))) for i in some}
    far = [i for i in some if moved[i] > .01 * w]
    if len(far) < 2:                                       # a mount that follows: the same star at the same place tells nothing
        return maps
    far.sort(key=lambda i: moved[i])
    tell = sorted({far[int(k)] for k in np.linspace(0, len(far) - 1, min(10, len(far)))})
    trees = {i: cKDTree(lists[i]) for i in some if len(lists[i]) >= 100}
    if any(i not in trees for i in tell):
        return maps
    now, glass = dict(enumerate(maps)), _Glass(w, h)

    def pairs(i, r):
        d, j = trees[i].query(now[i](ref))
        return ref[d < r], lists[i][j[d < r]]

    def turned(i, r, g):
        a, b = pairs(i, r)
        if len(a) < 100:
            return None
        H, _ = _homography(g.straight(a), g.straight(b), g.half, 8)
        return lambda p: g.bent(_flat(H, g.straight(p)))

    for r in (3., 3., 3., 2.5, 2.):                        # the corners join in as the bend gets better
        P = [pairs(i, r) for i in tell]
        if min(len(a) for a, _ in P) < 100:
            return maps

        def off(k):
            g = _Glass(w, h, k)
            return np.concatenate([np.arctan(np.minimum(_homography(g.straight(a), g.straight(b), g.half, 3)[1], 50) / 1.5) for a, b in P])
        glass = _Glass(w, h, least_squares(off, glass.k, x_scale=[.1, .1, .1, .01, .01], diff_step=1e-4, max_nfev=20).x)
        if np.abs(glass.k[:3]).max() > 1 or np.abs(glass.k[3:]).max() > .1:              # no lens
            return maps
        for i in tell:
            now[i] = turned(i, r, glass) or now[i]

    gx, gy = np.meshgrid(np.linspace(0, w - 1, 49), np.linspace(0, h - 1, 33))
    grid, deg = np.stack([gx.ravel(), gy.ravel()], 1), 12
    T = _terms(grid, w, h, deg)
    out, was, new = list(maps), [], []
    for i in trees:
        m = None
        for r in (3., 2.5, 2.):
            m = turned(i, r, glass)
            if m is None:
                break
            now[i] = m
        if m is None:
            continue
        to = m(grid)
        inside = ((to > -.1 * w) & (to < [1.1 * w, h + .1 * w])).all(1)
        if inside.sum() < 4 * T.shape[1] or not np.isfinite(to[inside]).all():
            continue
        H, _ = cv2.findHomography(grid[inside], to[inside])
        c = np.linalg.lstsq(np.vstack([T[inside], 1e-4 * np.eye(T.shape[1])]),
                            np.vstack([to[inside] - _flat(H, grid[inside]), np.zeros((T.shape[1], 2))]), rcond=None)[0]
        m = Map(H, c, w, h, deg)                           # kept the way follow_stars keeps its own
        at = m(grid)
        if ((at > 2) & (at < [w - 3, h - 3])).all(1)[~((to > -2) & (to < [w + 1, h + 1])).all(1)].any():
            continue                                       # where the frame has nothing, the surface must not lead back into it
        before, after = (trees[i].query(q(ref))[0] for q in (maps[i], m))
        if (after < 1.5).sum() > (before < 1.5).sum():
            out[i] = m
            was.append((before < 1.5).sum())
            new.append((after < 1.5).sum())
    if new:
        log(f'   một độ méo ống kính chung cho mọi ảnh: {len(new)}/{len(some)} ảnh khớp thêm sao ở rìa, ảnh lệch nhất từ {min(was)} lên {new[int(np.argmin(was))]} sao')
    return out


def warp(planes, m):
    """3 x h x w frame onto the reference; 0 where the frame has nothing"""
    h, w = planes.shape[1:]
    at = _field(m, w, h)
    inside = (at[..., 0] > 1) & (at[..., 1] > 1) & (at[..., 0] < w - 2) & (at[..., 1] < h - 2)
    top = np.iinfo(planes.dtype).max if planes.dtype.kind in 'iu' else None

    def one(ch):
        out = cv2.remap(ch.astype(np.float32), at[..., 0], at[..., 1], cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
        if top:
            out = np.clip(np.rint(out), 1, top)
        return np.where(inside, out, 0).astype(planes.dtype)
    with ThreadPoolExecutor(3) as pool:
        return np.stack(list(pool.map(one, planes)))


def hot_points(planes, first, last, hide=None, least=12.):
    """Points that stand still while the stars move: hot pixels the camera's own frames left in. Without darks they followed the
    sky backwards and drew short trails into the stack. planes: 3 x h x w, the frames averaged as shot, where a star is a line
    and a hot pixel a point. first, last: Maps of the outermost frames; only where stars moved `least` pixels. -> bool h x w"""
    h, w = planes.shape[1:]
    moved = _field(lambda p: last(p) - first(p), w, h, 64)
    ok = np.hypot(moved[..., 0], moved[..., 1]) >= least
    if hide is not None:
        ok &= ~hide
    ring = (np.hypot(*np.mgrid[-4:5, -4:5]).round() == 4).astype(np.uint8)
    out = np.zeros((h, w), bool)
    for ch in planes.astype(np.float32):
        d = ch - cv2.dilate(ch, ring)                      # a line is as bright 4 px further on, a point is not
        near = cv2.blur(ch, (9, 9))
        s = 1.4826 * np.median(np.abs((ch - near)[::5, ::5])) + 1e-12
        # and it stands on bare sky: along a flickering star line the ring is nearly as bright, whatever the noise says
        sky = cv2.erode(cv2.blur(ch, (3, 3)), np.ones((9, 9), np.uint8))
        out |= (d > 9 * s) & (d > .6 * (ch - sky)) & ok
    if out.mean() > .003:                                  # not hot pixels then
        return np.zeros((h, w), bool)
    return cv2.dilate(out.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0


def without(planes, bad):
    """planes with the marked points filled from around them, in place"""
    if bad is not None and bad.any():
        for ch in planes:
            ch[bad] = _ring_median(ch, bad)
    return planes


def _ring_median(ch, bad):
    y, x = np.nonzero(bad)
    h, w = ch.shape
    r = [(-3, 0), (3, 0), (0, -3), (0, 3), (-2, -2), (-2, 2), (2, -2), (2, 2)]
    v = np.stack([ch[np.clip(y + a, 0, h - 1), np.clip(x + b, 0, w - 1)] for a, b in r])
    return np.median(v, 0).astype(ch.dtype)
