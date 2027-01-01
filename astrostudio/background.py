"""Astro Studio's own sky-gradient removal (the 'astro' method of the 'bge' step): no AI model, no outside tool.

Runs on the linear image, stars included, before plate solving:
1. the sky is measured on a grid of tiles: a star-proof median per tile, and how grainy the tile is;
2. tiles that hold the object are found (brighter than the surface around them, or textured like nebula)
   and left out, a tile of margin around them too; repeated until the choice settles;
3. a smooth surface is fitted on the sky tiles: a low-degree polynomial for the overall slope plus a wide
   Gaussian-weighted correction for shapes a polynomial cannot follow (corners, light domes);
4. the surface is subtracted and each channel's mean sky level is added back, so the picture stays as bright as it was.
Holes left by a big object are filled from the sky around them. A few seconds on a 24 MP image."""
import warnings

import numpy as np
import cv2

DEFAULTS = {
    'smoothing': 0.5,   # 0 = follows the sky closely (small objects), 1 = very wide surface (object fills the frame)
    'degree': 3,        # polynomial part (3 beat 2 on all four test images and on the synthetic test)
    'grid': 64,         # tiles across the long side
    'protect': 2.5,     # tiles brighter than the surface by this many sigma count as object
    'glow': False,      # smooth light in a corner of the frame is a town or the lens, not an object, see _corner_glow (projects since 2027-01-01)
}


def sky_tiles(img, grid=64):
    """img (C, H, W) -> sky (C, gh, gw) star-proof level per tile, grain (gh, gw) robust spread of the
    luminance, and the tile centres in pixels (ys, xs)."""
    C, H, W = img.shape
    t = max(8, int(max(H, W) / grid))
    s = 2 if t >= 24 else 1                       # every other pixel is plenty for a median
    t -= t % s
    gh, gw = H // t, W // t
    oy, ox = (H - gh * t) // 2, (W - gw * t) // 2
    n = t // s
    a = img[:, oy:oy + gh * t:s, ox:ox + gw * t:s].astype(np.float32)
    a = a.reshape(C, gh, n, gw, n).transpose(0, 1, 3, 2, 4).reshape(C, gh, gw, n * n)
    med = np.median(a, -1, keepdims=True)
    mad = 1.4826 * np.median(np.abs(a - med), -1, keepdims=True) + 1e-12
    sky = np.nanmedian(np.where(np.abs(a - med) < 3 * mad, a, np.nan), -1)    # stars and hot pixels out
    lum = a.mean(0)
    grain = 1.4826 * np.median(np.abs(lum - np.median(lum, -1, keepdims=True)), -1)
    ys = oy + (np.arange(gh) + 0.5) * t
    xs = ox + (np.arange(gw) + 0.5) * t
    return sky, grain, ys, xs


def _basis(u, v, deg):
    """Polynomial terms up to deg; from degree 2 also r^4 and r^6 about the frame centre, the shape of lens
    vignetting (a plain polynomial cannot bend down into the corners that fast)."""
    terms = [u ** i * v ** j for i in range(deg + 1) for j in range(deg + 1 - i)]
    if deg >= 2:
        r2 = u * u + v * v
        terms += [r2 * r2, r2 * r2 * r2]
    return np.stack(terms, -1)


def _gauss(q, c, sigma):
    """Gaussian weights between query positions q and tile centres c (1-D, same units)."""
    return np.exp(-0.5 * ((q[:, None] - c[None, :]) / sigma) ** 2)


class Surface:
    """Polynomial + Gaussian-weighted correction, fitted on the kept tiles; evaluated on any regular grid."""

    def __init__(self, sky, keep, ys, xs, L, deg, sigma):
        self.ys, self.xs, self.L, self.deg, self.sigma = ys, xs, L, deg, sigma
        self.cy, self.cx = ys.mean(), xs.mean()
        U, V = np.meshgrid((xs - self.cx) / (L / 2), (ys - self.cy) / (L / 2))
        A = _basis(U, V, deg)                                     # (gh, gw, k)
        C = sky.shape[0]
        self.coef = np.linalg.lstsq(A[keep], sky.reshape(C, -1).T[keep.ravel()], rcond=None)[0]   # (k, C)
        poly = np.moveaxis(A @ self.coef, -1, 0)                  # (C, gh, gw)
        self.wres = (sky - poly) * keep                           # residuals of sky tiles only
        self.w = keep.astype(np.float64)

    def at(self, yq, xq):
        """Surface on the grid yq x xq (pixel positions) -> (C, len(yq), len(xq)).
        The correction is a locally linear Gaussian-weighted fit of the residuals: unlike a plain weighted
        mean it keeps following a slope up to the frame edge instead of flattening out there."""
        U, V = np.meshgrid((xq - self.cx) / (self.L / 2), (yq - self.cy) / (self.L / 2))
        poly = np.moveaxis(_basis(U, V, self.deg) @ self.coef, -1, 0)
        s = self.sigma
        gy, gx = _gauss(yq, self.ys, s), _gauss(xq, self.xs, s)
        dy = (self.ys[None, :] - yq[:, None]) / s
        dx = (self.xs[None, :] - xq[:, None]) / s
        gy1, gx1, gy2, gx2 = gy * dy, gx * dx, gy * dy * dy, gx * dx * dx
        w, r = self.w, self.wres

        def m(a, b, z):                                           # sum over tiles of a(y) z b(x)
            return a @ z @ b.T if z.ndim == 2 else np.einsum('ij,cjk,lk->cil', a, z, b)
        S = np.empty(gy.shape[:1] + gx.shape[:1] + (3, 3))
        S[..., 0, 0] = m(gy, gx, w)
        S[..., 0, 1] = S[..., 1, 0] = m(gy, gx1, w)
        S[..., 0, 2] = S[..., 2, 0] = m(gy1, gx, w)
        S[..., 1, 1] = m(gy, gx2, w)
        S[..., 2, 2] = m(gy2, gx, w)
        S[..., 1, 2] = S[..., 2, 1] = m(gy1, gx1, w)
        T = np.stack([m(gy, gx, r), m(gy, gx1, r), m(gy1, gx, r)], -1)          # (C, h, w, 3)
        # ridge: with almost no sky tiles nearby the correction fades to the polynomial alone, and a slope
        # is never taken from one side of a big object alone
        S += np.eye(3) * (0.02 * S[..., 0, 0].max())
        a = np.linalg.solve(S[None], T[..., None])[..., 0, 0]
        return poly + a


def _corner_glow(m, sky, base, textured):
    """Is what fills a corner of the frame (tiles m) the light of a town or of the lens? Such light bends as one: a surface of second
    degree tells it all, it is brightest at the edge of the frame, and it is not the red of hydrogen. Measured on seven stacks of a
    Sony A7 III: the surface tells 97 to 99 % of the glows, 3 to 85 % of nebulae, star clouds and a lit wall. base: the sky, a level
    for each channel"""
    gh, gw = m.shape
    if not (m[0, 0] or m[0, -1] or m[-1, 0] or m[-1, -1]) or textured[m].mean() > .15:
        return False
    yy, xx = np.nonzero(m)
    z = sky[:, m].mean(0)
    if len(z) < 8:                               # next to nothing: the margin of tiles beside it says as much
        return False
    y, x = yy / gh - .5, xx / gw - .5
    A = np.stack([np.ones(len(z)), y, x, y * y, x * x, x * y], -1)
    left = z - A @ np.linalg.lstsq(A, z, rcond=None)[0]
    top = int(np.argmax(z))
    if left.var() > .05 * z.var() or min(yy[top], gh - 1 - yy[top], xx[top], gw - 1 - xx[top]) > 1:
        return False
    more = np.percentile(sky[:, m], 90, axis=1) - base
    return len(more) < 3 or more[0] < 2 * max(more[1], 1e-12)


def _lamp_glow(m, sky, base, spread):
    """A lit roof or wall in a corner throws its light on the sky beside it: of the tiles m around it, those that are only that light,
    or None. The roof itself, many times as bright as the sky, stays an object, and so does what stands out of the smooth glow: a
    nebula at its far end (Orion 20/10: the roof 20 to 40 times the sky, the glow from twice the sky down to nothing). spread: of
    the sky tiles"""
    gh, gw = m.shape
    lum, sky0 = sky.mean(0), float(base.mean())
    n, lab = cv2.connectedComponents((m & (lum > 4 * sky0)).astype(np.uint8), connectivity=8)
    roof = np.zeros_like(m)
    for i in range(1, n):
        w = lab == i
        if w[0, 0] or w[0, -1] or w[-1, 0] or w[-1, -1]:
            roof |= w
    if not roof.any() or roof.mean() > .25:
        return None
    near = cv2.dilate(roof.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0      # its edge runs through these tiles
    on = m & ~near
    if on.sum() < 30:
        return None
    yy, xx = np.mgrid[:gh, :gw]
    y, x = yy / gh - .5, xx / gw - .5
    A = np.stack([np.ones_like(y), y, x, y * y, x * x, x * y, y ** 3, y * y * x, y * x * x, x ** 3], -1)
    fine = on                                    # tiles with a texture as well: a steep glow looks like one
    for _ in range(4):                           # what stands out of the glow has no say in its shape
        if fine.sum() < 30:
            return None
        surf = A @ np.linalg.lstsq(A[fine], lum[fine], rcond=None)[0]
        out = lum - surf
        fine = on & (out < 2.5 * max(spread, 1.4826 * np.median(np.abs(out[fine]))))
    if fine.sum() < .6 * on.sum() or out[fine].var() > .03 * lum[fine].var():
        return None
    far = cv2.distanceTransform((~near).astype(np.uint8), cv2.DIST_L2, 5)
    close = fine & (far <= 4)                    # strong beside the roof, fading away from it. Orion 28/11 has a wall and no glow:
    if not close.any() or np.median(lum[close]) < 1.3 * sky0 or np.corrcoef(far[fine], lum[fine])[0, 1] > -.6:       # the nebula there
        return None                              # is 11 % above the sky, twenty tiles away as well
    n, lab, stat, _ = cv2.connectedComponentsWithStats((on & ~fine).astype(np.uint8), connectivity=8)
    nebula = np.isin(lab, [i for i in range(1, n) if stat[i, cv2.CC_STAT_AREA] >= 4])
    return on & ~(cv2.dilate(nebula.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)


def fit(img, smoothing=0.5, degree=3, grid=64, protect=2.5, glow=False, log=print, trace=False):
    """Sky surface of img (C, H, W) -> (surface (C, H, W) float32, keep (gh, gw) bool of the sky tiles)."""
    C, H, W = img.shape
    L = float(max(H, W))
    sky, grain, ys, xs = sky_tiles(img, grid)
    gh, gw = grain.shape
    lum = sky.mean(0)
    sigma = L * (0.06 + 0.3 * float(np.clip(smoothing, 0, 1)))
    # grainier than ordinary sky: nebula texture or a galaxy disc (stars alone barely move a median spread)
    textured = grain > 1.8 * np.median(grain)
    keep = (lum < np.percentile(lum, 80)) & ~textured
    if keep.sum() < 12:
        keep = lum <= np.percentile(lum, 50)
    ring = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    nmin = 3 * _basis(np.zeros(1), np.zeros(1), degree).shape[-1]

    def settle(obj, r):
        obj = cv2.dilate(obj.astype(np.uint8), ring) > 0                    # one tile of margin
        if obj.mean() > 0.7:                                     # the object nearly fills the frame: keep the
            obj = r > np.percentile(r, 30)                       # darkest 30 % of tiles as sky
        return ~obj

    # 1. the broad shape, on a stiff surface (twice as wide), with the clearly bright tiles left out.
    # It never gets more flexible here: a flexible surface, refitted round after round without the tiles it
    # could not follow, slides under a strong light-pollution gradient until half the frame reads as object.
    # Darker-than-surface tiles are never dropped: that is how a vignetted corner or edge looks.
    for it in range(6):
        surf = Surface(sky, keep, ys, xs, L, degree, 2 * sigma)
        r = lum - surf.at(ys, xs).mean(0)
        if it == 0:
            # spread of the sky about the surface, from the tiles below it (objects are always above); read
            # once: re-read from an ever smaller, darker set of kept tiles it shrinks round after round
            m0 = np.median(r[keep])
            sd = 1.4826 * np.median(m0 - r[r < m0]) + 1e-12
        new = settle((r > protect * sd) | textured, r)
        if trace:
            log(f'      round {it}: sd {sd:.2e}, sky {new.mean():.2f}')
        if new.sum() < nmin:
            break
        changed = (new != keep).mean()
        keep = new
        if changed < 0.005:
            break
    # 2. each tile against the flexible surface too, fitted once on those sky tiles: it follows a gradient up
    # to the frame edge, while a small nebula or galaxy still stands out from it. Outskirts: up to three tiles
    # into neighbours still a little above it. Done once, not in a loop, so it cannot creep.
    rl = lum - Surface(sky, keep, ys, xs, L, degree, sigma).at(ys, xs).mean(0)
    obj = ((r > protect * sd) | (rl > protect * sd) | textured).astype(np.uint8)
    faint = (rl > sd).astype(np.uint8)
    for _ in range(3):
        obj |= cv2.dilate(obj, ring) & faint
    # 3. a faint, smooth band running from one frame edge to the opposite one is sky glow, not an object:
    # light pollution near the horizon meeting the vignetted frame edge makes exactly that. A galaxy or
    # nebula crossing the frame stands far higher above the sky, or is textured.
    n, lab = cv2.connectedComponents(cv2.dilate(obj, ring), connectivity=8)   # as wide as the final margin
    lamp = np.zeros(obj.shape, bool)
    for i in range(1, n):
        m = lab == i
        across = m.any(1).all() or m.any(0).all()
        if across and np.percentile(rl[m], 95) < 3 * protect * sd and textured[m].mean() < 0.1:
            obj[m] = 0
            if trace:
                log(f'      band across the frame ({m.mean() * 100:.0f} % of tiles) taken as sky glow')
        elif glow and _corner_glow(m, sky, np.median(sky[:, keep], 1), textured):
            obj[m] = 0
            if trace:
                log(f'      corner ({m.mean() * 100:.0f} % of tiles) taken as the glow of a town or the lens')
        elif glow:
            lit = _lamp_glow(m, sky, np.median(sky[:, keep], 1), sd)
            if lit is not None:
                lamp |= lit
                if trace:
                    log(f'      {lit.mean() * 100:.0f} % of tiles taken as the light of a lamp beside a lit roof')
    new = settle(obj, r) | lamp
    if new.sum() >= nmin:
        keep = new
    if isinstance(trace, dict):
        trace.update(r=r, rl=rl, sd=sd, textured=textured, keep=keep)
    if trace:
        log(f'      local check: sky {keep.mean():.2f}')
    surf = Surface(sky, keep, ys, xs, L, degree, sigma)
    wq = min(W, 256)
    hq = max(2, int(round(H * wq / W)))
    yq = (np.arange(hq) + 0.5) * H / hq - 0.5                 # cv2.resize sample positions
    xq = (np.arange(wq) + 0.5) * W / wq - 0.5
    small = surf.at(yq, xq).astype(np.float32)
    full = np.stack([cv2.resize(c, (W, H), interpolation=cv2.INTER_CUBIC) for c in small])
    log(f'   astro: {keep.mean() * 100:.0f} % of {gh}x{gw} tiles used as sky, {it + 1} rounds, '
        f'surface range {np.ptp(full.mean(0)):.2e}')
    return full, keep


def plane(img, degree=1, samples=20, tolerance=1., log=print):
    """A plane (degree 1) or a low polynomial through the sky, for pictures that an object nearly fills: it cannot bend after the
    object. samples: small boxes along the short side, their middle values stand for the sky; tolerance: how far above the others a box
    may lie before it counts as an object. -> (surface, boxes used as sky), as fit()"""
    C, H, W = img.shape
    r = 12
    gh = max(4, int(samples))
    gw = max(4, int(round(gh * W / H)))
    ys, xs = (np.linspace(r + 1, n - r - 2, g).round().astype(int) for n, g in ((H, gh), (W, gw)))
    sky = np.array([[np.median(img[:, y - r:y + r + 1, x - r:x + r + 1].reshape(C, -1), 1) for x in xs] for y in ys])
    u, v = np.meshgrid((xs - W / 2) / (W / 2), (ys - H / 2) / (H / 2))
    terms = lambda u, v, deg: np.stack([u ** i * v ** j for i in range(deg + 1) for j in range(deg + 1 - i)], -1)  # noqa: E731
    lum, has = sky.mean(-1), (sky > 0).all(-1)
    A = terms(u, v, 1)
    keep = has & (lum <= np.median(lum[has]))
    for _ in range(8):                                       # boxes above the sloping sky hold an object
        d = lum - A @ np.linalg.lstsq(A[keep], lum[keep], rcond=None)[0]
        m = np.median(d[has])
        s = np.median(np.abs(d[has] - m)) + 1e-12
        new = has & (d < m + s * np.exp(tolerance))
        if new.sum() < 12 or (new == keep).all():
            break
        keep = new
    A = terms(u, v, degree)
    coef = np.linalg.lstsq(A[keep], sky[keep], rcond=None)[0]
    y, x = (np.arange(H) - H / 2) / (H / 2), (np.arange(W) - W / 2) / (W / 2)
    out = np.empty(img.shape, np.float32)
    names = [(i, j) for i in range(degree + 1) for j in range(degree + 1 - i)]
    for c in range(C):
        M = np.zeros((degree + 1, degree + 1))
        for (i, j), k in zip(names, coef[:, c]):
            M[j, i] = k
        out[c] = np.vander(y, degree + 1, increasing=True) @ M @ np.vander(x, degree + 1, increasing=True).T
    log(f'   subsky: {100 * keep.mean():.0f} % of {gh}x{gw} boxes used as sky, surface range {np.ptp(out.mean(0)):.2e}')
    return out, keep


def uneven(img):
    """How much of the sky a plane left behind: (light, colour), the span of a gently bent surface over the picture in % of the sky.
    Measured on finished stacks: 5 of light and 2 of colour look even, 9 of colour shows as a blue and a green corner."""
    surf, _ = plane(img, 2, log=lambda *_: None)
    s = surf[:, ::16, ::16]
    d = s / np.maximum(np.median(img[:, ::16, ::16], axis=(1, 2)), 1e-9)[:, None, None]
    span = lambda a: float(np.percentile(a, 98) - np.percentile(a, 2)) * 100  # noqa: E731
    return span(d.mean(0)), max(span(d[0] - d[1]), span(d[2] - d[1])) if len(d) == 3 else 0.


def _step(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def low(sl, grid=64, log=print, sky_map=None):
    """The sky as optics and air make it, for the 'dust' way: a slope, and a lens that darkens round the middle by a curve of the
    distance that is held smooth, so nothing bends after a cloud of dust. fit() and stages.fit_background() take two thirds of wide
    faint dust along, because dust that covers half the picture looks like sky to them.
    Light only ever adds to the sky, so the surface runs along the dark side of the tiles, a tenth of them below it. What a lens
    throws on the middle is smooth and faint; where the middle is uneven or bright a nebula or a galaxy stands there, and the curve
    is told by the ring around it, unless that one runs higher still.
    sky_map: a map of what is surely bare sky, any size: the colour of the lens is then read there alone, see lens().
    sl (H, W, 3): linear, without its stars -> (surface (H, W, 3), tiles that hold a picture, middle of the surface per channel), or
    None: too little picture. The same rule as sky_low in the mobile app (Core/clean.cpp)."""
    H, W = sl.shape[:2]
    t = max(8, max(H, W) // grid)
    e = 2 if t >= 24 else 1
    t -= t % e
    gh, gw = H // t, W // t
    oy, ox, n = (H - gh * t) // 2, (W - gw * t) // 2, t // e
    a = sl[oy:oy + gh * t:e, ox:ox + gw * t:e].astype(np.float32).reshape(gh, n, gw, n, 3).transpose(0, 2, 4, 1, 3).reshape(gh, gw, 3, -1)
    empty = a[:, :, 1] <= 0
    has = (empty.mean(-1) < .1).ravel()
    if has.sum() < 40:
        return None
    if empty.any():
        a = np.where(empty[:, :, None], np.nan, a)
    with np.errstate(all='ignore'), warnings.catch_warnings():
        warnings.simplefilter('ignore')                              # tiles with nothing in them: not in 'has'
        mid = np.nanmedian(a, -1, keepdims=True)
        mad = 1.4826 * np.nanmedian(np.abs(a - mid), -1, keepdims=True) + 1e-12
        tile = np.nanmedian(np.where(np.abs(a - mid) < 3 * mad, a, np.nan), -1).reshape(-1, 3).astype(np.float64)
    tile = np.nan_to_num(tile)
    unit = max(float(np.median(tile[has])), 1e-9)                    # the numbers below are for a sky of about 1
    tile /= unit
    lum = tile.mean(1)
    R, KNOTS, TAU, STIFF = np.hypot(W, H) / 2, 11, .1, 1e-4

    def base(x, y):
        """a slope, a lens a little off the middle, and cubic pieces of the distance squared"""
        u, v = (x - W / 2) / R, (y - H / 2) / R
        r = np.minimum(u * u + v * v, 1)
        i = np.minimum((r * (KNOTS - 3)).astype(int), KNOTS - 4)
        f = r * (KNOTS - 3) - i
        g = 1 - f
        B = np.zeros((*r.shape, 4 + KNOTS))
        B[..., :4] = np.stack([u, v, u * r, v * r], -1)
        for k, q in enumerate((g ** 3 / 6, (3 * f ** 3 - 6 * f * f + 4) / 6, (3 * g ** 3 - 6 * g * g + 4) / 6, f ** 3 / 6)):
            np.put_along_axis(B, (4 + i + k)[..., None], q[..., None], -1)
        return B
    xs, ys = np.meshgrid(ox + (np.arange(gw) + .5) * t, oy + (np.arange(gh) + .5) * t)
    B = base(xs.ravel(), ys.ravel())
    away = np.hypot(xs.ravel() - W / 2, ys.ravel() - H / 2) / R
    bend = np.zeros((KNOTS - 3, 4 + KNOTS))
    for k in range(KNOTS - 3):
        bend[k, 4 + k:8 + k] = -1, 3, -3, 1
    hold = 1e-7 * np.eye(4 + KNOTS) + STIFF * bend.T @ bend

    def fitted(w, z):
        w = np.where(has, w, 0)
        return np.linalg.solve((B * w[:, None]).T @ B / w.sum() + hold, B.T @ (z * w) / w.sum())

    eps = None

    def along(hole):
        """the dark side of the tiles; hole: 0..1 how little the middle has to say -> (what stands above it, weights)"""
        nonlocal eps
        own = 1 - hole * (1 - _step(away, .35, .45))
        w = own
        for _ in range(60):
            r = lum - B @ fitted(w, lum)
            if eps is None:
                eps = .02 * float(np.median(np.abs(r[has]))) + 1e-9
            w = own * np.where(r > 0, TAU, 1 - TAU) / np.maximum(np.abs(r), eps)
        return r, w
    ring, _ = along(1.)
    r, w = along(0.)
    there, inner = 0., has & (away < .22)
    sky = float(np.percentile(lum[has], 20))
    if inner.sum() > 20 and sky > 0:
        uneven = float(np.percentile(r[inner], 50) - np.percentile(r[inner], 10)) / sky
        high = float(np.median((ring - r)[inner])) / sky
        there = float(max(_step(uneven, .012, .03), _step(high, .045, .065)) * _step(high, 0, .01))
        if there > 0:
            r, w = along(there)
    X, Y = min(W, 192), min(H, max(2, round(min(W, 192) * H / W)))
    gx, gy = np.meshgrid((np.arange(X) + .5) * W / X, (np.arange(Y) + .5) * H / Y)
    # one curve for all colours: fitted on its own, each colour would bend its own way into the hole in the middle, and M31 came out green.
    # A colour has a level, a slope, and two numbers for how much more or less of it the lens takes towards the corners: with the distance
    # squared, and with the distance, which comes to a point in the middle. Without them M42 of a Sony A7 without flats was green in the
    # middle and purple at the edges (green over red fell from 1.11 to .87); with the first alone the middle stayed a little green.
    # An object in the middle hides what the second is told by, so there it is held at nothing
    shape = fitted(w, lum)
    under, w = np.maximum(B @ shape, .05), np.where(has, w, 0) / np.where(has, w, 0).sum()

    def hue(x, y):
        u, v = (x - W / 2) / R, (y - H / 2) / R
        r = np.hypot(u, v)
        return np.stack([np.ones_like(u), u, v, r * r, r], -1)
    A = hue(xs.ravel(), ys.ravel())
    if sky_map is not None:
        bare = cv2.resize(sky_map.astype(np.float32), (gw, gh), interpolation=cv2.INTER_AREA).ravel() > .99
        if (bare & has).sum() > 200:
            w = np.where(bare, w, 0) / np.where(bare, w, 0).sum()
            there = 0.                                               # the object is out of it: nothing to hide the second number
    tint = np.linalg.solve((A * w[:, None]).T @ A + np.diag([0, 0, 0, 0, there + 1e-9]), (A * w[:, None]).T @ (tile / under[:, None]))
    m = ((base(gx, gy) @ shape)[..., None] * (hue(gx, gy) @ tint) * unit).astype(np.float32)
    log(f'   giữ bụi: nền chênh {100 * float(np.ptp(m.mean(2))) / max(float(np.median(m)), 1e-9):.0f} %, giữa ảnh là vật thể {100 * there:.0f} %')
    return cv2.resize(m, (W, H), interpolation=cv2.INTER_CUBIC), has.reshape(gh, gw), np.median(m, (0, 1))


def lens(sl, surface):
    """What the lens does to the sky, for the curved surface to go on from: low(), its colour read off the bare sky only. A nebula in
    the middle of the frame, where most people put it, would hide the colour of the lens there.
    surface: sl -> (surface, tiles used as sky), stages.fit_background. -> (what to take off, (H, W, 3); level of the sky per channel), or None: too little picture"""
    found = low(sl, log=lambda *_: None)
    if found is None:
        return None
    sky = surface(sl - (found[0] - found[2]))[1]
    found = low(sl, log=lambda *_: None, sky_map=sky)
    return found[0] - found[2], found[2]


def remove(img, surface):
    """Subtract the surface, keeping each channel's mean sky level."""
    out = img - surface + surface.mean(axis=(1, 2), keepdims=True)
    hi = 1.0 if float(np.nanmax(img)) <= 1.0 + 1e-6 else None
    return np.clip(out, 0, hi).astype(np.float32)
