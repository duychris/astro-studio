"""Astro Studio's own sky-gradient removal (the 'astro' method of the 'bge' step): no AI model, no outside tool.

Runs on the linear image, stars included, before plate solving:
1. the sky is measured on a grid of tiles: a star-proof median per tile, and how grainy the tile is;
2. tiles that hold the object are found (brighter than the surface around them, or textured like nebula)
   and left out, a tile of margin around them too; repeated until the choice settles;
3. a smooth surface is fitted on the sky tiles: a low-degree polynomial for the overall slope plus a wide
   Gaussian-weighted correction for shapes a polynomial cannot follow (corners, light domes);
4. the surface is subtracted and each channel's mean sky level is added back, so the picture stays as bright as it was.
Holes left by a big object are filled from the sky around them. A few seconds on a 24 MP image."""
import numpy as np
import cv2

DEFAULTS = {
    'smoothing': 0.5,   # 0 = follows the sky closely (small objects), 1 = very wide surface (object fills the frame)
    'degree': 3,        # polynomial part (3 beat 2 on all four test images and on the synthetic test)
    'grid': 64,         # tiles across the long side
    'protect': 2.5,     # tiles brighter than the surface by this many sigma count as object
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


def fit(img, smoothing=0.5, degree=3, grid=64, protect=2.5, log=print, trace=False):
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
    for i in range(1, n):
        m = lab == i
        across = m.any(1).all() or m.any(0).all()
        if across and np.percentile(rl[m], 95) < 3 * protect * sd and textured[m].mean() < 0.1:
            obj[m] = 0
            if trace:
                log(f'      band across the frame ({m.mean() * 100:.0f} % of tiles) taken as sky glow')
    new = settle(obj, r)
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


def remove(img, surface):
    """Subtract the surface, keeping each channel's mean sky level."""
    out = img - surface + surface.mean(axis=(1, 2), keepdims=True)
    hi = 1.0 if float(np.nanmax(img)) <= 1.0 + 1e-6 else None
    return np.clip(out, 0, hi).astype(np.float32)
