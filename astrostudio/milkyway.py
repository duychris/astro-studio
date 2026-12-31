"""One picture of the Milky Way above a landscape (stages 'mw_split' and 'mw_finish'); panoramas are nightscape.py.

How it works (docs/nghien-cuu/milkyway-tien-canh.md): the light of the sky itself is taken off while the data is still
linear, the sky is drawn again as a smooth gradient, and the band is added on top of it with one curve for all three
channels. Stars come back small and nearly white. The land is developed on its own.

THE SKY COLOUR IS A LOOK, NOT A MEASUREMENT: 'stops' below were read off reference pictures the owner chose. The user
picks the look, and the 'tint' slider takes the colour out again.

Everything smooth is worked out at 2400 px wide, for the preview and the full picture alike, so both show the same."""
import cv2
import numpy as np
from scipy.optimize import lsq_linear

from . import nightscape
from .pano import seam
from .widesolve import pix2vec

WORK = 2400
PEDESTAL = 0.002                # kept in the FITS so that noise around black is not clipped
# The numbers below were tuned on one picture; another one is scaled to its levels first.
SKY_REF, BAND_REF, STAR_REF = 0.2179, 0.0370, 0.1825

DEFAULTS = {
    'sky_ev': 0.0,              # sky brightness, EV
    'mw': 1.0,                  # strength of the band, 1 = as the look has it
    'tint': 1.0,                # colour the look gives the sky, 0 = plain grey
    'small_stars': 1.0,         # 1 = as the look has them, 0 = only the bright ones stay
    'stars': 1.0,               # brightness of all stars
    'ground_ev': 0.0,
    'contrast': 0.0, 'blacks': 0.0, 'highlights': 0.0, 'shadows': 0.0, 'whites': 0.0, 'temp': 0.0, 'tint_gm': 0.0, 'saturation': 0.0, 'dehaze': 0.0,
}
DEFAULT_STYLE = 'slate'          # projects that name no look were made with this one
NEW_STYLE = 'natural'            # what a new project gets
# sky: top / middle / horizon colours 0-255 ('stops'), or a brightness at the top and at the horizon ('top', 'hor')
STYLES = {
    # after "Milky Way over Tatra mountains", Lukasz Remkowicz
    'slate': {'sky': dict(gain=9.5, toe=.005, star=.7, top=.072, hor=.225, wb=(.89, 1.04, .95)),
              'land': dict(white=.78, contrast=1.1)},
    # after "Fireball in Paradise", Jason Rice
    'blue': {'sky': dict(gain=5.8, toe=.004, star=.95, wb=(1.0, .88, 1.02), wide=4.2, wide_tint=(1.18, .86, 1.16), red=.1,
                         lane=.22, stops=((36, 50, 74), (62, 74, 106), (96, 96, 116), (112, 108, 122))),
             'land': dict(white=.86, contrast=.9, own=.10, tint=(.99, .97, 1.04), dark_tint=(1.03, .99, .98), lift=.10)},
    # after "Galactic Gandalf", Evan McKay
    # the colour the camera recorded (an astro-modified camera shows its red nebulae), stretched softly, at full size: after
    # Vietnamese Milky Way pictures the owner sent (2026-12-21). Not a painted sky: 'nat' below, not 'sky', is what draws it.
    'natural': {'nat': dict(b=30., sat=1.5, bgt=0., bright=3.2, gamma=1.25, auto=.09, knee=.8, scol=1.6, star=.9, ha=1.2, lc=.45, smin=.22, dn=2., quiet=.5,
                            night_k=0., lift=.01, decast=.6), 'sky': dict(star=.7),
                'land': dict(white=.80, contrast=1.0, own=.45, tint=(1.0, 1.0, 1.02), dark_tint=(1.02, 1.0, .97), lift=.035)},
    'warm': {'sky': dict(gain=6.8, toe=.005, star=.7, wb=(1.0, .90, 1.0), sat=.95, wide=4., wide_tint=(1.16, .92, .98), red=.1,
                         lane=.25, stops=((24, 29, 34), (44, 46, 52), (92, 88, 80), (142, 134, 108)), side=(150, 108, 98)),
             'land': dict(white=.80, contrast=1.1, own=.10, tint=(1.04, .98, 1.0), dark_tint=(1.36, .92, .74), lift=.055)},
}


def _sm(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def _g(a, s):
    return cv2.GaussianBlur(a, (0, 0), s)


def _gm(x, k, s):
    """Blur of x that sees only the pixels with weight k; a wide one runs on a small copy."""
    h, w = k.shape
    f = max(1, int(s / 12))
    small = (lambda v: cv2.resize(v, (max(4, w // f), max(4, h // f)), interpolation=cv2.INTER_AREA)) if f > 1 else (lambda v: v)
    kk = k if x.ndim == 2 else k[..., None]
    n, d = _g(small((x * kk).astype(np.float32)), s / f), _g(small(k.astype(np.float32)), s / f)
    r = n / np.maximum(d if x.ndim == 2 else d[..., None], 1e-4)
    return cv2.resize(r, (w, h), interpolation=cv2.INTER_CUBIC) if f > 1 else r


# ---------------------------------------------------------------- where the sky ends
COLS = 800


def skyline(rgb, xy, starless_sky=.12, floor=None, ceil=None, cloud=False):
    """The line between sky and land in one linear picture. xy: stars as fractions of width and height.
    -> row (0 = top, 1 = bottom) for each of COLS columns, and how clear the edge is there (0-1 or more).

    Stars lie above it, the land is darker than the sky right above it, and no cloud bank or lamp lies above it. Where
    haze hides the edge the line runs level between the clear parts. The weights are the best of 16 sets tried on ten
    crops of two panoramas with known masks. starless_sky: cost of sky with no stars in it; higher where the stars are
    sure (moving points, a fixed tripod) and lit cloud below a ridge must not pass for sky. floor: for each of COLS columns
    the lowest row (0-1) the line may take, from star_floor(); ceil: the highest. cloud: lit cloud in the sky right above
    dark land is sky (new projects)."""
    h, w = rgb.shape[:2]
    H = int(round(h * COLS / w))
    a = cv2.resize(rgb, (COLS, H), interpolation=cv2.INTER_AREA)
    a = a - np.percentile(a.reshape(-1, 3), 0.2, axis=0) * 0.9
    g = cv2.medianBlur(np.maximum(a.mean(2), 1e-5).astype(np.float32), 5)
    L = np.log(g + 0.02 * np.median(g))
    pt = (np.asarray(xy) * [COLS, H]).astype(int).reshape(-1, 2)
    pt = pt[(pt[:, 0] >= 0) & (pt[:, 0] < COLS) & (pt[:, 1] >= 0) & (pt[:, 1] < H)]
    st = np.zeros((H, COLS), np.float32)
    st[pt[:, 1], pt[:, 0]] = 1
    den = _g(st, COLS * .02)
    star = np.clip(den / (np.percentile(den[:H // 2], 50) + 1e-9 if den[:H // 2].any() else 1), 0, 1)
    k, cols, rows = H / 100, np.arange(COLS), np.arange(H)[:, None]
    e, b = np.zeros_like(L), np.zeros_like(L)
    for r in (2, 5, 12):
        q = cv2.blur(L, (7, r))
        s = np.roll(q, r // 2 + 1, 0) - np.roll(q, -(r // 2 + 1), 0)
        s[:r + 2] = 0
        s[-r - 2:] = 0
        e, b = np.maximum(e, s), np.maximum(b, -s)
    n = max(np.percentile(e, 99), .15)
    cs, empty = np.cumsum(star, 0) / k, np.cumsum(1 - star, 0) / k * starless_sky
    cost = (cs[-1] - cs) * .3 + empty
    dark = np.clip((np.maximum.accumulate(_g(L, COLS * .015), 0) - L - .25) / .45, 0, 1)
    cost += np.cumsum(dark, 0) / k * .5
    low = np.where(np.cumsum(star[::-1], 0)[::-1] > .5, 0, 1)                       # below the last stars
    lit = np.clip(cv2.blur(b * (e < b), (COLS // 20, 1)) - .05, 0, .3) * low
    if cloud:
        lit = lit * (1 - _cloud_in_sky(L, low))
    cost += np.cumsum(lit, 0) * 5
    edge = -6 * np.clip(e / n, 0, 1.3)
    if floor is not None:                       # no line far below the last stars: lit cloud and far hills are not sky
        cost = cost + np.where(rows > np.asarray(floor)[None] * H, 60., 0.)
    if ceil is not None:                        # nor far above them: the stars go down to the land
        cost = cost + np.where(rows < np.asarray(ceil)[None] * H, 60., 0.)
    tall = np.ones((5, 1))
    p = seam(cost + edge, 4, .35)
    c = cv2.dilate(e, tall)[p, cols] / n
    sure = cv2.blur((c > .45).astype(np.float32)[None], (COLS // 40, 1))[0] > .7
    if sure.sum() > COLS * .1:
        lev = np.interp(cols, cols[sure], p[sure])
        lev = np.where(sure, p, cv2.blur(lev.astype(np.float32)[None], (COLS // 16, 1))[0])
        p = seam(cost - empty * (~sure)[None] + edge + np.where(sure, 0., .15) * np.abs(rows - lev[None]) / k * 3, 4, .35)
        c = cv2.dilate(e, tall)[p, cols] / n
    return (_fill_notches(p, H) + .5) / H, c


def _cloud_in_sky(L, low):
    """0-1 for each point: getting brighter downwards here is cloud in the sky, not fog or lamps under a ridge. No land has
    been passed yet (it is no darker than the sky at the last stars of the column), and far darker land comes further down.
    L: log brightness, low: 1 below the last stars."""
    H, W = L.shape
    s = cv2.blur(L, (W // 40 | 1, 5))
    last = np.clip(H - 1 - low.sum(0).astype(int), 0, H - 1)
    d = max(3, int(.10 * H))
    sky = np.array([np.median(s[max(0, y - d):y + 1, x]) for x, y in enumerate(last)], np.float32)
    sky = cv2.medianBlur(sky[None], 5)[0]
    seen = np.maximum.accumulate(np.where(low > 0, sky[None] - s, 0), 0)         # the darkest passed so far
    g = max(4, int(.12 * H))
    pad = np.pad(s, ((0, g), (0, 0)), mode='edge')
    below = cv2.blur(pad, (1, g), anchor=(0, 0), borderType=cv2.BORDER_REPLICATE)[3:H + 3]       # mean of the next g rows
    drop = np.roll(s, 3, 0) - below
    drop[:3] = 0
    ahead = np.maximum.accumulate((drop * low)[::-1], 0)[::-1]
    return _sm(ahead, .9, 1.6) * (1 - _sm(seen, .15, .4))


def star_floor(xy, w, h, slack=.08, upper=False):
    """Stars (pixels of a w x h picture) -> for each of COLS columns the lowest row (0-1) where sky can still be: the
    bottom of the starry area joined to the top of the picture, plus slack (haze near the horizon hides faint stars).
    None when there are too few stars to tell; NaN in a column where the stars fade out instead of ending. upper: the highest row the land can reach instead - a thin peak hides few
    stars, so the bound takes the highest bottom of the stars nearby."""
    xy = np.asarray(xy, np.float32).reshape(-1, 2)
    if len(xy) < 200:
        return None
    H = int(round(h * COLS / w))
    den = np.zeros((H, COLS), np.float32)
    p = (xy * [COLS / w, H / h]).astype(int)
    p = p[(p[:, 0] >= 0) & (p[:, 0] < COLS) & (p[:, 1] >= 0) & (p[:, 1] < H)]
    np.add.at(den, (p[:, 1], p[:, 0]), 1)
    den = _g(den, COLS * .015)
    ref = np.percentile(den[:H // 3], 50)
    if ref <= 0:
        return None
    _, lab = cv2.connectedComponents((den > .15 * ref).astype(np.uint8))
    top = np.unique(lab[0])
    sky = np.isin(lab, top[top > 0])
    rows = np.where(sky, np.arange(H)[:, None], -1).max(0).astype(np.float32)
    rows = np.where(rows < 0, np.nan, rows)
    if np.isnan(rows).all():
        return None
    rows = np.interp(np.arange(COLS), np.nonzero(~np.isnan(rows))[0], rows[~np.isnan(rows)])
    if upper:
        rows = cv2.erode(rows[None], np.ones((1, COLS // 6 | 1)))[0]
    else:
        rows = cv2.dilate(rows[None], np.ones((1, COLS // 30 | 1)))[0]      # a gap in the stars is not a hill
        k = max(2, int(.04 * H))                 # stars that fade out (cloud, haze) say nothing of where the land is:
        near = den[np.clip(rows.astype(int) - k, 0, H - 1), np.arange(COLS)]   # only a sharp end of the stars is a bound
        rows = np.where(cv2.erode((near > .2 * ref).astype(np.uint8)[None], np.ones((1, 5), np.uint8))[0] > 0, rows, np.nan)
    return np.clip(rows / H + slack, 0, 1)


def _fill_notches(p, H):
    """A lamp on the ridge or a bright patch behind it pulls the line down into a narrow pit with steep walls: go straight
    across. A valley has gentle sides and stays."""
    p = p.astype(np.float32)
    n = COLS // 12 | 1
    e = np.pad(p, n, mode='edge')[None]
    k = np.ones((1, n), np.uint8)
    flat = cv2.dilate(cv2.erode(e, k), k)[0, n:-n]
    cnt, lab = cv2.connectedComponents((p - flat > .006 * H).astype(np.uint8)[None])
    for i in range(1, cnt):
        x = np.nonzero(lab[0] == i)[0]
        a, b = max(x[0] - 3, 0), min(x[-1] + 3, COLS - 1)
        depth = (p - flat)[x].max()
        s = p[a:b + 1]
        steep = [np.abs(q[4:] - q[:-4]).max() > .6 * depth for q in (s[:max(8, len(s) // 2)], s[-max(8, len(s) // 2):]) if len(q) > 4]
        if a > 0 and b < COLS - 1 and len(steep) == 2 and all(steep):
            p[a:b + 1] = np.linspace(p[a], p[b], b - a + 1)
    return p


def line_mask(row, clear, w, h):
    """Skyline -> soft mask, 1 = sky: narrow at a clear ridge, wide where haze meets cloud."""
    x, xc = np.arange(w) / w, np.arange(COLS) / COLS
    r = np.interp(x, xc, _g(np.asarray(row, np.float32)[None], 1.5)[0]) * h
    soft = 1 - _sm(_g(np.asarray(clear, np.float32)[None], 8)[0], .2, .6)
    fe = np.interp(x, xc, soft) * .03 * h + .004 * h
    y = np.arange(h)[:, None].astype(np.float32)
    return (1 - _sm(y, r[None] - fe[None], r[None] + fe[None])).astype(np.float32)


POLE = np.array([np.cos(np.radians(27.1283)) * np.cos(np.radians(192.8595)),
                 np.cos(np.radians(27.1283)) * np.sin(np.radians(192.8595)), np.sin(np.radians(27.1283))])


def galactic_latitude(sol, w, h):
    """Degrees from the plane of the Milky Way for every pixel. sol: widesolve.solve_frame() plus the 'w', 'h' it used,
    or 'lat': the answer itself on a small grid (a panorama, which no single lens describes)."""
    if 'lat' in sol:
        return cv2.resize(np.float32(sol['lat']), (w, h), interpolation=cv2.INTER_CUBIC)
    gw = 96
    gh = max(8, int(round(gw * h / w)))
    y, x = np.mgrid[0:gh, 0:gw].astype(np.float64)
    x0, y0, cw, ch = sol.get('cut') or (0, 0, sol['w'], sol['h'])                 # a picture cut out of the frame that was solved
    p = np.stack([(x.ravel() + .5) / gw * cw + x0, (y.ravel() + .5) / gh * ch + y0], 1)
    v = pix2vec(p, sol['w'], sol['h'], sol['f'], sol['k1'], sol['k2'], sol['parity']) @ np.array(sol['R']).T
    b = np.degrees(np.arcsin(np.clip(v @ POLE, -1, 1))).reshape(gh, gw).astype(np.float32)
    return cv2.resize(b, (w, h), interpolation=cv2.INTER_CUBIC)


# ---------------------------------------------------------------- the part no slider changes
def sky_light(sl, m, u):
    """Light of the sky itself: a smooth surface per channel through the darkest blocks."""
    h, w = m.shape
    g = max(8, int(round(48 * u)))
    ys, xs, v = [], [], []
    for lim in (.99, .9, .5):
        for y in range(0, h - g, g):
            for x in range(0, w - g, g):
                if m[y:y + g, x:x + g].min() > lim:
                    ys.append((y + g / 2) / h * 2 - 1)
                    xs.append((x + g / 2) / w * 2 - 1)
                    v.append(np.median(sl[y:y + g, x:x + g].reshape(-1, 3), 0))
        if len(v) >= 40:
            break
        ys, xs, v = [], [], []
    if not v:
        raise RuntimeError('không thấy phần trời nào đủ rộng trong ảnh')
    ys, xs, v = map(np.array, (ys, xs, v))

    def basis(x, y):
        return np.stack([np.ones_like(x), x, y, x * x, x * y, y * y, y ** 3, y * y * x], -1)
    A, L, wt = basis(xs, ys), v.mean(1), np.ones(len(v))
    for _ in range(30):
        c = np.linalg.lstsq(A * wt[:, None], v * wt[:, None], rcond=None)[0]
        d = L - (A @ c).mean(1)
        s = np.median(np.abs(d)) * 1.5 + 1e-9
        wt = np.where(d > 0, 1 / (1 + (d / (.3 * s)) ** 2), 1) ** .5
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    return (basis(xx / w * 2 - 1, yy / h * 2 - 1) @ c).astype(np.float32)


def _fit(x, w, h):
    return x if x.shape[:2] == (h, w) else cv2.resize(x.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA)


def trees(sl, m, u):
    """What stands up from the skyline by more than a smeared ridge does: much darker than the sky around it and joined
    to the land. -> 0-1 for each pixel, and the brightness against that sky"""
    L = _g(sl.mean(2).astype(np.float32), 1.2 * u)
    sky = (m > .9).astype(np.float32)
    v = np.where(m > .9, L, 0)
    for _ in range(2):                                                   # the sky's own level, without the trees
        ref = _gm(v, sky, 90 * u)
        sky = ((m > .9) & (L > .8 * ref)).astype(np.float32)
    t = _sm(1 - L / np.maximum(ref, 1e-6), .25, .6) * (m > .4)
    land = m < .6
    n, lab, stat, _ = cv2.connectedComponentsWithStats(((t > .4) | land).astype(np.uint8))
    ours = np.isin(lab, np.setdiff1d(np.unique(lab[land]), [0])) & ~land
    n, lab, stat, _ = cv2.connectedComponentsWithStats(ours.astype(np.uint8), connectivity=4)
    up = cv2.distanceTransform((~land).astype(np.uint8), cv2.DIST_L2, 5)
    tall = np.zeros(n)
    np.maximum.at(tall, lab.ravel(), up.ravel())
    tall[0] = 0
    keep = cv2.dilate((tall[lab] > 45 * u).astype(np.uint8), np.ones((5, 5), np.uint8))
    return (t * keep).astype(np.float32), L / np.maximum(ref, 1e-6)


def _one_sided(L, use):
    """Something dark that stands in the picture and that nobody painted: a wall, a tree close by. Its edge is smeared when the frames
    are laid on the stars, so no step gives it away. But a lens takes the same light on both sides: here one side falls away
    within an eighth of the frame, and the mirrored place does not. L: log brightness; use: where it is known"""
    w = L.shape[1]
    both = use & use[:, ::-1]
    D = np.where(both, L - L[:, ::-1], 0).astype(np.float32)
    box = np.ones((3, 2 * int(.12 * w) + 1), np.uint8)
    low = np.where(use, L, L[use].min() if use.any() else 0).astype(np.float32)
    return (D < -np.log(1.4)) & (cv2.dilate(D, box) - D > np.log(1.5)) & (cv2.dilate(low, box) - L > np.log(1.5))


def lens_shade(lum, m, lat=None, walls=False):
    """No flats: how much light the lens takes off towards the corners -> gain h x w, 1 in the middle, the same for all channels, so
    no colour changes. The whole frame gets it, like the lens profile of a RAW converter: the land has no rim, nowhere gets darker.
    lum: brightness; m: 1 = sky, the only part measured; lat: degrees from the plane of the galaxy, when the stars told: the Milky Way
    hardly counts; walls: dark things on one side that nobody painted are found and left out, see _one_sided.
    log(sky) = one level for each row + a slope to the side + one curve that only falls with the distance from the middle, solved
    together. A sky that brightens towards the horizon or to one side is no lens and stays. (Until 2026-12-24 every point was
    compared with the one opposite the middle: the bright horizon hid the lens, the hill next to it did not, and the step
    between the two was a pale arc in the upper corners: Nikon Z6 upright.)"""
    h, w = m.shape
    f = max(1, w // 300)
    hs, ws = h // f, w // f
    small = np.median(lum[:hs * f, :ws * f].reshape(hs, f, ws, f).transpose(0, 2, 1, 3).reshape(hs, ws, -1), 2)
    small = cv2.medianBlur(small.astype(np.float32), 5)
    use = cv2.erode((cv2.resize(m, (ws, hs), interpolation=cv2.INTER_AREA) > .99).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    use &= small > 0
    L = np.log(np.maximum(small, 1e-9)).astype(np.float32)
    box = np.ones((5, 5), np.uint8)
    use &= cv2.dilate(L, box) - cv2.erode(L, box) < np.log(1.6)                  # no lens has edges: a hill nobody painted has
    if walls:
        use &= ~cv2.dilate(_one_sided(L, use).astype(np.uint8), box).astype(bool)
    part = cv2.connectedComponentsWithStats(use.astype(np.uint8), connectivity=4)
    use = part[1] == 1 + np.argmax(part[2][1:, cv2.CC_STAT_AREA]) if part[0] > 1 else use         # the sky is the largest part
    use[1::2], use[:, 1::2] = False, False                                       # every other point is plenty
    rows = np.flatnonzero(use.sum(1) >= 10)
    if len(rows) < 10 or use.sum() < 400:
        return np.ones((h, w), np.float32)
    trust = np.clip((rows.max() - np.arange(hs)) / (.5 * np.ptp(rows)), .05, 1)[:, None] * np.ones(ws)     # town glow sits on the horizon
    if lat is not None:
        trust = np.where(np.abs(cv2.resize(np.float32(lat), (ws, hs), interpolation=cv2.INTER_AREA)) > 12, trust, .003 * trust)
    yy, xx = np.mgrid[0:hs, 0:ws]
    half = np.hypot(ws, hs) / 2
    x = (xx - (ws - 1) / 2) / half
    r = np.hypot(x, (yy - (hs - 1) / 2) / half)
    t = np.linspace(0, 1, 26)
    n = len(t) - 1
    A, v, b = [], [], []
    for i in rows:
        k = use[i]
        a = np.c_[np.maximum(0, 1 - np.abs(r[i][k][:, None] - t) * n)[:, 1:], x[i][k]]       # the curve at the points t, the slope
        g = trust[i][k] ** 2 / (trust[i][k] ** 2).sum()
        A.append(a - g @ a)                                                      # the level of the row drops out
        v.append(L[i][k] - g @ L[i][k])
        b.append(trust[i][k])
    A, v, b = np.concatenate(A), np.concatenate(v), np.concatenate(b)
    bend = np.zeros((n, n + 1))                                                  # smooth, and level in the middle
    bend[0, 0], bend[1:, :n] = 1, np.diff(np.eye(n + 1), 2, axis=0)[:, 1:]
    bend *= .25 * np.sqrt((b ** 2).sum() / (n + 1))
    T = np.eye(n + 1)
    T[:n, :n] = -np.tril(np.ones((n, n)))                                        # solved for the steps down, none of them negative
    wt = b
    for _ in range(10):                                                          # clouds, lamps, land taken for sky count less and less
        a = A * wt[:, None]
        G = T.T @ (a.T @ a + bend.T @ bend) @ T
        C = np.linalg.cholesky(G + 1e-9 * np.trace(G) / len(G) * np.eye(n + 1))
        c = T @ lsq_linear(C.T, np.linalg.solve(C, T.T @ (a.T @ (v * wt))), bounds=(np.r_[np.zeros(n), -np.inf], np.inf)).x
        e = np.abs(v - A @ c)
        wt = b / np.maximum(e / (1.5 * np.median(e[b > .5 * b.max()]) + 1e-6), 1) ** .5
    # A sky three times brighter on the left bends in the logarithm just as a lens does, by half the slope squared: left alone
    lost = np.maximum.accumulate(np.maximum(np.r_[0, -c[:n]] - c[n] ** 2 / 2 * t ** 2, 0))
    lost /= (1 + (lost / np.log(5.5)) ** 6) ** (1 / 6)                           # never more than 5.5 times: past that it is noise
    seen = min(float(r[use].max()) + .1, 1)                                      # nothing is made up where no sky was seen
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return np.exp(np.interp(np.minimum(np.hypot(x - (w - 1) / 2, y - (h - 1) / 2) / (np.hypot(w, h) / 2), seen), t, lost)).astype(np.float32)


def _lifted(x, gain):
    """dark land gets the whole gain; the sky seen through the leaves and the lamps hardly any"""
    return x if gain <= 1 else x * (1 + (gain - 1) * np.exp(-np.maximum(x if x.ndim == 2 else x.mean(2, keepdims=True), 0) / .1))


def prepare(rgb, starless, mask, sol=None, flat=False, log=lambda *_: None, work=WORK):
    """Linear picture, the same without stars, sky mask, plate solution (or None) -> what develop() works on.
    flat: mw_split already took the light of the sky and the vignetting out ('flatten')."""
    fh, fw = mask.shape
    W = min(work, fw)
    H = int(round(W * fh / fw))
    u = W / WORK
    a, sl, m = (_fit(x, W, H) for x in (rgb, starless, mask))
    a, sl = a - PEDESTAL, sl - PEDESTAL
    tree, rel = trees(sl, m, u)
    bare = 1 - cv2.dilate(tree, np.ones((max(3, int(9 * u)),) * 2, np.uint8))        # sky with no tree in front
    S = _sm(m, .9, .995) * bare
    clear = m * bare > .99
    if clear.sum() < 2000:
        raise RuntimeError('không thấy phần trời nào đủ rộng trong ảnh')
    f_sky = SKY_REF / max(float(np.median(sl[clear].mean(1))), 1e-6)
    a, sl = a * f_sky, sl * f_sky
    bg = sky_light(sl, m * bare, u)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    odd = lambda v: max(3, int(round(v * u)) | 1)  # noqa: E731

    # the ridge of a star-aligned stack is smeared over the sky: what is dark and hangs on the land is land too
    land = (m < .6).astype(np.uint8)
    top = np.full(W, float(H), np.float32)
    if land.any():
        dk = (bare > 0) & (rel < .93) & (_g((sl - bg).mean(2).astype(np.float32), 2.5 * u) < -.011) & \
            (cv2.dilate((m < .5).astype(np.uint8), np.ones((odd(151), odd(61)), np.uint8)) > 0)
        _, lab = cv2.connectedComponents((dk | (land > 0)).astype(np.uint8))
        keep = np.unique(lab[land > 0])
        lm = np.isin(lab, keep[keep > 0]).astype(np.uint8)
        lm = cv2.morphologyEx(lm, cv2.MORPH_CLOSE, np.ones((odd(15), odd(15)), np.uint8))
        lm = cv2.morphologyEx(lm, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (odd(15), odd(15))))
        top = np.where(lm.any(0), np.argmax(lm > 0, 0), H).astype(np.float32)
        top = _g(cv2.medianBlur(top[None], 5), 2 * u)[0]
    soft = _g(((m > .05) & (m < .95)).sum(0).astype(np.float32)[None], 25 * u)[0] / u
    h0 = _sm(soft, 40, 110)
    top = top * (1 - h0) + _g(_g(top[None], 45 * u), 20 * u)[0] * h0
    dep = (yy - top) / u
    cl = _sm(-dep, 20, 34) * bare                                             # sky that no smeared ridge touches

    res = sl - bg
    if sol is not None:
        b = np.abs(galactic_latitude(sol, W, H))
        far = _sm(b, 6.3, 17.6) * S + .03 * S
        # the plane meets the horizon on this side
        q = np.take_along_axis(b, np.clip(top - 1, 0, H - 1).astype(int)[None], 0)[0]
        right = q[-(W // 4):].min() <= q[:W // 4].min()
    else:
        low = _gm(res.mean(2).astype(np.float32), S, 40 * u)
        far = (1 - _sm(low, *np.percentile(low[clear], [35, 60]))) * S + .03 * S
        right = low[clear & (xx > W / 2)].mean() >= low[clear & (xx <= W / 2)].mean() \
            if (clear & (xx > W / 2)).any() and (clear & (xx <= W / 2)).any() else True
    wide = _gm(res, far, 170 * u)
    wl = wide.mean(2, keepdims=True)
    res = res - (wide - wl) - .75 * wl                                   # its colour goes, its brightness mostly
    empty = far > .8
    res = res - np.median(res[empty if empty.sum() > 500 else clear], axis=0)
    # this band against the one the numbers were tuned on; noise must not be blown up with it
    band = float(np.percentile(_gm(res.mean(2).astype(np.float32), S, 10 * u)[clear], 99))
    f_band = float(np.clip(BAND_REF / max(band, 1e-5), .25, 4))
    res = (res * f_band).astype(np.float32)

    L = res.mean(2).astype(np.float32)
    C = res - L[..., None]
    sig = _sm(_gm(L, S, 10 * u), .003, .030)                             # 0 = empty sky, 1 = bright cloud
    n = float(np.median(np.abs(L - _g(L, 1.5))[S > .9]) * 1.48)
    v = (np.clip((L + .04) / .24, 0, 1) * 65535).astype(np.uint16)
    d = cv2.fastNlMeansDenoising(v, h=[max(n / .24 * 65535 * 1.1, 1.)], templateWindowSize=5, searchWindowSize=21,
                                 normType=cv2.NORM_L1).astype(np.float32) / 65535 * .24 - .04
    D = d * (1 - sig) + (.6 * d + .4 * L) * sig
    D = D * (1 - .6 * (1 - sig)) + _gm(D, S, 4 * u) * .6 * (1 - sig)
    s3 = sig[..., None]
    C = _gm(C, S, 4 * u) * s3 + _gm(C, S, 16 * u) * (1 - s3)

    ST = np.maximum(a - sl, 0)
    SQ = ST.mean(2)
    pk = cv2.dilate(SQ, np.ones((5, 5), np.uint8))
    hits = SQ[(SQ == pk) & (SQ > .02) & (cl > .9)]
    f_star = float(np.clip(STAR_REF / float(np.percentile(hits, 90)), .3, 3)) if len(hits) > 50 else 1.0
    ST, SQ = ST * f_star, SQ * f_star
    # near the horizon and where the light is clearly redder than any star cloud the colour is lamps and haze, not sky
    # height above a level horizon: a step in the skyline must not be drawn up into the sky
    level = _g(np.pad(top, W // 4, mode='reflect')[None], 110 * u)[0, W // 4:-(W // 4)]
    alt = np.clip(yy / np.maximum(level, 1), 0, 1)
    far_c = _gm(np.maximum(res, 0), S, 45 * u)
    lamp = _sm(far_c[..., 0] / np.maximum(far_c[..., 1], .002), LAMP[0], LAMP[1]) * _sm(far_c.mean(2), .002, .008) * _sm(alt, .4, .62)
    edge = np.maximum(_sm(alt, .80, .97), _g(lamp, 25 * u))
    log(f'   mức: trời x{f_sky:.2f}, dải x{f_band:.2f}, sao x{f_star:.2f}; '
        f'{"theo định vị sao" if sol is not None else "không định vị được, tìm dải theo độ sáng"}')

    core = {'W': W, 'H': H, 'u': u, 'S': S, 'cl': cl, 'tree': tree, 'top': top, 'dep': dep, 'alt': alt, 'edge': edge, 'D': D, 'C': C, 'm': m,
            'right': bool(right), 'cache': {}, 'levels': (f_sky, f_band, f_star), 'star_gain': f_sky * f_star, 'land_gain': (f_sky, 1.)}
    nr = lambda x, s: _gm(x, S, s * u)  # noqa: E731
    core['n7'], core['n24'], core['n25'] = nr(D, 7), nr(D, 24), nr(D, 25)
    pos = np.maximum(D, 0)
    core['n22'], core['n30'] = np.maximum(nr(D, 22), 0), nr(D, 30)
    core['glow'] = np.maximum(nr(D, 55), 0)
    core['inb'] = _sm(nr(pos, 70), .0035, .011) * (1 - _sm(alt, .62, .80))     # dust lanes exist only in front of the band
    core['fill'] = _sm(_gm(cl, np.ones_like(cl), 9 * u), .02, .45)[..., None]
    # stars
    er = cv2.erode(SQ, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    hi = _sm(np.log(pk + 1e-6), np.log(.08), np.log(.45))
    c = _g(ST, 1.3) / np.maximum(_g(SQ, 1.3), 1e-7)[..., None]
    seen = SQ > .05
    ref = np.median(c[seen], axis=0) if seen.sum() > 50 else np.ones(3)
    core.update(SQ=SQ, q=.45 * SQ + .55 * er, hi=hi,
                colour=np.clip(1 + (c / ref - 1) * (.35 + .5 * hi)[..., None], .6, 1.5).astype(np.float32))
    core['halo'] = _g((np.maximum(SQ - .25, 0) * hi).astype(np.float32), 5 * u)
    # land: below the smeared ridge, its own brightness carried up behind the ridge
    inner = _sm(dep, 26, 40) * _sm(1 - m, .9, .99)
    fill = np.where(inner[..., None] > .5, a, _gm(a, inner, 50 * u))
    q = (inner[..., None] * a + (1 - inner[..., None]) * fill).astype(np.float32)
    # a landscape with no cloud, snow or lamp in it would come out black
    low = dep > 40
    lift = float(np.clip(.14 / max(float(np.percentile(q.mean(2)[low], 75)), 1e-4), 1, 4)) if low.any() else 1.
    q = _lifted(q, lift)
    LL = cv2.bilateralFilter(q.mean(2), odd(9), .05, 3)
    lg = np.log(np.maximum(LL, .01))
    core['land'] = (LL, lg - _g(lg, 60 * u), _g(np.clip(q, 0, 1) / np.maximum(q.mean(2, keepdims=True), 1e-3), 18 * u))
    core['haze'] = _sm(soft, 40, 130)
    core['land_gain'] = (f_sky, lift)
    # a sea of cloud lit by a town is many times the sky: its shoulder moves up with it, so it keeps its shape
    core['land_knee'] = max(.55, .6 * float(np.percentile(LL[low], 95))) if low.any() else .55
    # 'natural': the sky's own light measured away from the band, so the glow around the band stays
    gb = np.abs(galactic_latitude(sol, W, H)) if sol is not None else None
    far_n = S * (gb > NAT_LAT) if gb is not None and (S * (gb > NAT_LAT) > .99).mean() > .04 else S
    # a sky that is level already has one background; a surface through the far sky alone would run away in the corners
    bg_n = np.zeros_like(sl) if flat else sky_light(sl, far_n, u)
    core['nat'] = dict(sl=sl, st=np.maximum(a - sl, 0).astype(np.float32), bg=bg_n, m=S, u=u, **nat_levels(sl - bg_n, S, u))
    if flat:
        # black below the darkest cloud in front of the sky, not at the sky's own level: nothing in a level sky is dead black
        n, sm = core['nat'], _g(sl, 3 * u).mean(2)[S > .99]
        z = max(float(np.percentile(sm, .5) - FLAT_ROOM * (np.median(sm) - np.percentile(sm, .5))), 0.)
        n['flat'] = True
        n['top'] += float(n['zero'].mean()) - z
        n['zero'] = (n['zero'] / max(float(n['zero'].mean()), 1e-6) * z).astype(np.float32)
        v = cv2.bilateralFilter(a.mean(2).astype(np.float32), odd(5), .02, 2)
        s0 = np.maximum(_over_ridge(sl.mean(2), S, top, u), 1e-4)                  # one level per column
        core['one'] = dict(v=v, s0=s0, hi=max(float(np.percentile((v / s0)[m < .5], 95)), 2.) if (m < .5).any() else 2.,
                           c=_g(np.maximum(a, 0), 6 * u) / np.maximum(_g(np.maximum(v, 0), 6 * u), 1e-3)[..., None])
    return core


FLAT_ROOM = .5                  # room under the darkest patch of a level sky, against its distance to the usual sky
NAT_LAT = 16                    # degrees off the galactic plane: sky that shows its own light, not the band's


def nat_levels(res, S, u):
    """black point of each channel (the emptiest sky) and the level that reaches the top of the curve"""
    sm = _g(res, 3 * u)
    sky = S > .99
    L = sm.mean(2)
    zero = np.median(sm[sky & (L < np.percentile(L[sky], 15))], 0).astype(np.float32)
    top = float(np.percentile(_g(L - zero.mean(), 4 * u)[sky], 99.9))
    return {'zero': zero, 'top': max(top, 1e-4)}


def _natural(n, ev=0., mw=1., tint=1., stars=1., small=1., b=12., sat=1.25, ha=1.5, bgt=.11, cool=(.98, .97, 1.06),
             lc=.35, dust=.25, star=.7, smin=.04, scol=.8, gamma=1., navy=0., bright=1., night=(1., .96, 1.03), night_k=.6, night_band=1., black=0., dn=1.2, quiet=0., lift=0., decast=0., skytone=(1., 1., 1.), auto=0., knee=1., sl=None, st=None, bg=None, m=None, u=None):
    """The sky with its stars as the camera saw it: black point per channel, one soft curve per channel (colours settle
    as the eye sees them and the band's edge fades into the sky), local contrast only where there is signal."""
    sl = n['sl'] if sl is None else sl
    st = n['st'] if st is None else st
    bg = n['bg'] if bg is None else bg
    m = n['m'] if m is None else m
    u = n['u'] if u is None else u
    late = 2. ** ev if n.get('flat') else 1.       # the slider acts after the automatic level, which would undo it
    top = n['top'] / (2. ** ev / late) / bright
    res = sl - bg - n['zero'] + lift * top                                     # lift: the darkest sky keeps a little light, no dead black
    L = res.mean(2)
    sky = m > .99
    if auto and sky.any():                         # a sky full of light dome: the curve starts higher, so it does not burn
        lv = float(np.median(_g(L, 4 * u)[sky]))
        if lv / auto > top:
            res = res + lift * (lv / auto - top)
            top = lv / auto
    top = top / late
    noise = float(np.median(np.abs(L - _g(L, 1.5))[sky]) * 1.48) if sky.any() else 1e-3
    lo, hi = -6 * noise, top * 1.5
    v = (np.clip((L - lo) / (hi - lo), 0, 1) * 65535).astype(np.uint16)
    d = cv2.fastNlMeansDenoising(v, h=[max(noise / (hi - lo) * 65535 * dn, 1.)], templateWindowSize=5, searchWindowSize=15,
                                 normType=cv2.NORM_L1).astype(np.float32) / 65535 * (hi - lo) + lo
    C = res - L[..., None]
    sig = np.clip((_g(d, 3.6 * u) - 2 * noise) / (top * .3), 0, 1)
    s3 = sig[..., None]
    C = _g(C, 1.5 * u) * s3 + _g(C, 5 * u) * (1 - s3)
    if decast:                                     # a cool cast spread over the sky (air glow, light dome) goes; the warm band keeps its colour
        Cl = _g(C, 40 * u)
        cast = np.clip((np.maximum(Cl[..., 1], Cl[..., 2]) - Cl[..., 0]) / (.01 * top), 0, 1)[..., None]
        C = C - Cl * cast * decast
    d = d * (1 - quiet * (1 - sig)) + _g(d, 3 * u) * quiet * (1 - sig)          # the empty sky is smooth, like the pictures we follow
    d = d + mw * sig * (lc * (d - _g(d, 6 * u)) + dust * (d - _g(d, 24 * u)))
    f = lambda x: np.arcsinh(b * np.maximum(x, 0)) / np.arcsinh(b)  # noqa: E731
    y = f((d[..., None] + C) / top) ** gamma
    Y = y.mean(2, keepdims=True)
    y = Y + (y - Y) * sat * tint
    # hydrogen clouds: redder than the star clouds around them, and only they get pink
    R, G, B = y[..., 0], y[..., 1], y[..., 2]
    yb = _g(y, 30 * u)
    brighter = _sm(Y[..., 0] - yb.mean(2), .0, .04) * _sm(Y[..., 0], .25, .45)                  # a cloud is brighter than what is around it, a lane is not
    ex = np.maximum((R - G) - (yb[..., 0] - yb[..., 1]) - .015, 0) * ha * tint * brighter
    y = np.dstack([R + ex, (G - .3 * ex) * (1 - navy * (1 - sig)), B + .25 * ex])      # faint sky: navy, not teal
    y = bgt * np.array(cool, np.float32) + (1 - bgt) * y
    # the faint sky takes one colour, whatever cast the air left in it; the band and its clouds keep theirs
    faint = (sig < .1) & sky
    if faint.sum() > 500:
        c = np.median(y[faint], 0)
        want = c.mean() * np.array(night, np.float32) / np.mean(night)
        y = y * (1 + np.clip(want / np.maximum(c, 1e-4) - 1, -.4, .4) * night_k * (1 - night_band * s3))
    y = y * (1 + (np.array(skytone, np.float32) - 1) * (1 - s3))                # the empty sky's tone; the band keeps its colour
    if knee < 1:                                   # a shoulder: the core and a light dome roll off instead of burning
        y = np.where(y > knee, knee + (1 - knee) * (1 - np.exp(-(y - knee) / (1 - knee))), y)
    # stars: the same curve on the picture with its stars; the small ones fade
    Ys, Y0 = f((d + st.mean(2)) / top) ** gamma, f(d / top) ** gamma
    z = np.clip((Ys - Y0) * star * stars, 0, 1)
    z = z * np.clip((_g(z, 1.5 * max(u, .5)) - smin) / smin, 0, 1) ** (.7 / max(small, .05))   # same stars kept at any size
    col = _g(st, 1) / np.maximum(_g(st.mean(2), 1), 1e-6)[..., None]
    col = np.clip(1 + (col - 1) * scol, .4, 1.8)
    y = 1 - (1 - np.clip(y, 0, 1)) * (1 - np.clip(z[..., None] * col, 0, 1))
    return np.clip((y - black) / (1 - black), 0, 1).astype(np.float32)


LAMP = (3.0, 5.0)               # red / green of a wide patch of light: the core of the Milky Way is near 2, street light above 3


# ---------------------------------------------------------------- look and sliders
def _shoulder(y, a=.55, c=.95):
    return np.where(y > a, a + (c - a) * np.tanh((y - a) / (c - a)), y)


def _sky(core, ev, mw, tint, gain=9., toe=.010, detail=.5, wb=(.90, 1.05, .92), top=.062, hor=.20, sat=1., star=1., stops=None, side=None,
         wide=3.6, wide_tint=(1.02, 1., 1.03), red=.75, lane=.30):
    """The sky without its stars."""
    D, S, u, alt, e = core['D'], core['S'], core['u'], core['alt'], core['edge'][..., None]
    sig = _sm(core['n25'], .004, .03)
    d = D + detail * sig * (.5 * (D - core['n7']) + .6 * (D - core['n24']))
    r = (d[..., None] + core['C'] * sat) * np.array(wb, np.float32)
    lum, lw = np.maximum(d, 0), .75 * core['n22'] / (core['n22'] + toe)
    r = r * (lw + .25 * lum / (lum + toe))[..., None]                    # the faint mottle of an empty sky stays quiet
    rl = r.mean(2, keepdims=True)
    r = (rl + (r - rl) * (1 - .85 * e)) * (1 - .55 * e)
    R, G, B = (r[..., i].copy() for i in range(3))
    ex = np.maximum(G - np.maximum(.46 * R + .54 * B, .80 * R), 0) * (1 - .75 * _sm(rl[..., 0], .03, .07))     # no teal rim
    R, G, B = R + .45 * ex, G - ex, B + .35 * ex
    rr = np.maximum(R - 1.45 * G, 0) * (1 - _sm(rl[..., 0], .02, .07))   # faint clouds: brown-grey, not red
    r = np.dstack([R - red * rr, G, B]) + (red / 3 * rr)[..., None]
    r = r + core['glow'][..., None] * np.array(wide_tint, np.float32) * wide * (1 - e) / gain
    if stops is None:
        a3 = alt[..., None]
        tc = np.array((.74, 1., 1.28), np.float32) * (1 - a3) + np.array((.95, 1.01, 1.04), np.float32) * a3
        ped = (top + (hor - top) * a3 ** 1.9) * tc / tc.mean(2, keepdims=True)
    else:
        q = np.array(stops, np.float32) / 255
        ped = np.dstack([np.interp(alt, np.linspace(0, 1, len(q)), q[:, c]) for c in range(3)]).astype(np.float32)
        if side is not None:                                             # the warm glow stands where the band goes down
            x = np.linspace(0, 1, core['W'], dtype=np.float32)
            k = (_sm(x if core['right'] else 1 - x, .25, .95) * _sm(alt, .35, 1))[..., None]
            ped = ped * (1 - k) + np.array(side, np.float32) / 255 * k
        ped = _g(ped, 40 * u)
    g = ped.mean(2, keepdims=True)
    ped = g + (ped - g) * tint
    ped = ped * (1 + lane * np.clip(np.minimum(_g(d, 1.5 * u), 0) / .010, -1, 0) * core['inb'])[..., None]     # darker, never black
    y = _shoulder((ped + gain * mw * r) * 2. ** ev).astype(np.float32)
    cl, w = core['cl'], core['fill']
    y = y * cl[..., None] + (_gm(y, cl, 9 * u) * w + _gm(y, cl, 40 * u) * (1 - w)) * (1 - cl[..., None])
    return np.clip(y, 0, 1)


def _stars(core, amount, small):
    """-> star brightness, glow of the brightest ones (both H x W)"""
    hi = core['hi']
    bnd = _sm(core['n30'], .004, .03)
    z = np.maximum(core['q'] - .006 * (1 - .8 * bnd), 0) * (3.6 + 5.5 * hi + 1.6 * bnd) * amount
    z = z * (small + (1 - small) * hi) if small != 1 else z
    z = .72 * np.tanh(z / .72) * core['cl'] * (1 - .5 * core['alt'] ** 3)
    return z.astype(np.float32), np.clip(core['halo'] * 1.6 * core['cl'] * min(amount / .7, 1.), 0, .5)


def _land(core, ev, own=.16, tint=(.93, .98, 1.09), contrast=.9, black=.02, white=.72, dark_tint=(1.04, 1., .92), lift=.03):
    LL, det, cc = core['land']
    v = np.maximum(LL - black, 0)
    kn = core.get('land_knee', .55)
    Y = lift + white * (v / (v + kn)) ** 1.25 * np.exp(contrast * det * _sm(LL, .12, .4))
    dark = _sm(LL, .03, .25)[..., None]
    ti = np.array(tint, np.float32) * dark + np.array(dark_tint, np.float32) * (1 - dark)
    y = Y[..., None] * (1 + (np.clip(cc, .6, 1.5) - 1) * own) * ti / ti.mean(2, keepdims=True)
    return np.clip(_shoulder(y * 2. ** ev) if ev else y, 0, 1).astype(np.float32)


def _over_ridge(x, S, top, u):
    """what the sky (weight S) shows a little above the ridge, for each column, smooth along it"""
    H, W = S.shape
    row = np.clip(top - 30 * u, 0, H - 1).astype(int)
    seen = _gm(S.astype(np.float32), np.ones_like(S), 12 * u)[row, np.arange(W)]
    v = _gm(x.astype(np.float32), S, 12 * u)[row, np.arange(W)]
    k = _sm(seen, .1, .5) + 1e-4
    return (_g((v * k)[None], 40 * u) / _g(k[None].astype(np.float32), 40 * u)).astype(np.float32)


def _land_one(o, y0, ev, v=None, c=None, power=1.25, bright=.60, own=.8):
    """Land of a level picture: the same light as the sky just above it gets the same brightness, darker land stays darker
    than that sky, lit cloud rolls off. So ranges one behind the other keep their order and the ridge shows no seam."""
    v = o['v'] if v is None else v
    wide = lambda x: x if x.shape[1] == v.shape[1] else cv2.resize(x, (v.shape[1], 1), interpolation=cv2.INTER_LINEAR)  # noqa: E731
    r = np.maximum(v / wide(o['s0']), 0)
    c = o['c'] if c is None else c
    mid = float(np.median(y0))
    y0 = wide(y0)
    room, lo, hi = max(bright - mid, .05), 1e-3, 10.
    for _ in range(40):                          # the bend that brings the bright part of the land to 'bright'
        g = (lo * hi) ** .5
        lo, hi = (g, hi) if g * np.log1p(mid * power * (o['hi'] - 1) / g) < room else (lo, g)
    Y = np.where(r < 1, y0 * np.minimum(r, 1) ** power, y0 + g * np.log1p(y0 * power * np.maximum(r - 1, 0) / g)).astype(np.float32)
    lamp = _sm(r, 1.5 * o['hi'], 3 * o['hi'])                                    # burnt lamps: white, brighter than any cloud
    Y = Y + (1 - Y) * lamp
    k = (own * _sm(r, .15, .7) * (1 - .8 * lamp))[..., None]                                         # the darkest land is noise: no colour of its own
    y = Y[..., None] * (1 + (np.clip(c, .5, 1.6) - 1) * k)
    return np.clip(_shoulder(y * 2. ** ev, .75, 1.), 0, 1).astype(np.float32)


def _cached(core, name, key, make):
    hit = core['cache'].get(name)
    if hit is None or hit[0] != key:
        hit = core['cache'][name] = (key, make())
    return hit[1]


def style_of(params):
    s = params.get('style', DEFAULT_STYLE)
    return s if s in STYLES else DEFAULT_STYLE


def _keys(p):
    name = style_of(p)
    if 'nat' in STYLES[name]:                    # stars are part of that sky
        return {'sky': (name, p['sky_ev'], p['mw'], p['tint'], p['stars'], p['small_stars']), 'stars': (name, 0),
                'land': (name, p['ground_ev'])}
    return {'sky': (name, p['sky_ev'], p['mw'], p['tint']), 'stars': (name, p['stars'], p['small_stars']),
            'land': (name, p['ground_ev'])}


def ready(core, params):
    """can develop() answer fast, with the slow part already there?"""
    hit = core['cache'].get('sky')
    return hit is not None and hit[0] == _keys({**DEFAULTS, **params})['sky']


def _calm(s, dep, u):
    """The sky right above the land is measured worst (smeared ridge, haze, the light model guessed): it keeps its brightness
    and takes a neutral colour, so no green or red seam runs along the ridge."""
    y = s.mean(2, keepdims=True)
    w = _sm(-dep, 10 * u, 150 * u)[..., None]
    return (y + (s - y) * (.2 + .8 * w)).astype(np.float32)


def develop(core, params, full=None):
    """Look + sliders -> picture in [0, 1], at working size, or at full size when full = (picture, starless)."""
    p = {**DEFAULTS, **{k: v for k, v in params.items() if v is not None}}
    name, keys = style_of(p), _keys(p)
    st, W, H, u, dep = STYLES[name], core['W'], core['H'], core['u'], core['dep']
    nat = 'nat' in st
    look = dict(ev=p['sky_ev'], mw=p['mw'], tint=p['tint'], stars=p['stars'], small=p['small_stars'], **st['nat']) if nat else None
    s = _cached(core, 'sky', keys['sky'],
                lambda: _calm(_natural(core['nat'], **look), dep, u) if nat else _sky(core, p['sky_ev'], p['mw'], p['tint'], **st['sky']))
    z, halo = _cached(core, 'stars', keys['stars'],
                      lambda: (np.zeros((H, W), np.float32),) * 2 if nat else
                      _stars(core, st['sky']['star'] * p['stars'], p['small_stars']))
    one = core.get('one') if nat else None         # a level picture: sky and land under one curve
    if one:
        keys['land'] += keys['sky']
        y0 = _cached(core, 'y0', keys['sky'], lambda: _over_ridge(s.mean(2), core['S'], core['top'], u))
    g = _cached(core, 'land', keys['land'], lambda: _land_one(one, y0, p['ground_ev']) if one else
                _land(core, p['ground_ev'], **st['land']))

    def join():
        """land fading into the light above the horizon, and how much of each pixel is sky"""
        hz = core['haze']
        row = np.clip(core['top'] - 14 * u, 0, H - 1).astype(int)
        line = _g(_gm(s, core['S'], 9 * u)[row, np.arange(W)][None], 40 * u)[0]
        f = (np.exp(-np.maximum(dep, 0) / 75) * (.25 + .75 * hz) * ((dep > -60) | (core['tree'] > 0)) * .75).astype(np.float32)[..., None]
        k = (_sm(-dep, -2.5, 3.5) * (1 - hz) + np.minimum(_sm(-dep, -30, 16), 1) * hz).astype(np.float32)
        k = k * (1 - core['tree'])
        if one:
            return g, k[..., None]
        return g * (1 - f) + line[None] * .9 * f, k[..., None]
    land, k = _cached(core, 'join', (keys['sky'], keys['land']), join)
    c = core['colour']
    if full is not None:
        # smooth parts are enlarged; stars and the grain of the land come from the full-size picture
        fh, fw = full[0].shape[:2]
        up = lambda x: cv2.resize(x, (fw, fh), interpolation=cv2.INTER_CUBIC)  # noqa: E731
        sq = np.maximum(full[0] - full[1], 0).mean(2) * core['star_gain']
        ratio = _g(z, 1.2) / np.maximum(_g(core['SQ'], 1.2), 1e-4)
        z = np.clip(sq * np.maximum(up(ratio), 0), 0, 1) * (up(core['SQ']) > 1e-4)
        big = cv2.bilateralFilter(_lifted((full[0].mean(2) - PEDESTAL) * core['land_gain'][0], core['land_gain'][1]).astype(np.float32), 5, .05, 2)
        LL = up(core['land'][0])
        fine = np.clip(np.maximum(big, .01) / np.maximum(LL, .01), .6, 1.6)
        if nat:                                  # that sky is drawn again at full size, for its detail
            fs, fsl = (full[0] - PEDESTAL) * core['land_gain'][0], (full[1] - PEDESTAL) * core['land_gain'][0]
            n = core['nat']
            s = _natural(n, sl=fsl, st=np.maximum(fs - fsl, 0), bg=up(n['bg']), m=up(n['m']), u=n['u'] * fw / W, **look)
            s = _calm(s, up(dep) * fw / W, u * fw / W)
            z = z * 0
        else:
            s = up(s)
        land, k, c, halo = up(land), up(k)[..., None], up(c), up(halo)
        if one:
            big = cv2.bilateralFilter(((full[0].mean(2) - PEDESTAL) * core['land_gain'][0]).astype(np.float32), 5, .02, 2)
            land = _land_one(one, y0, p['ground_ev'], big, up(one['c']))
        else:
            land = land * (1 + (fine - 1) * _sm(LL, .06, .2) * _sm(up(dep), 26, 60))[..., None]
    sky = 1 - (1 - np.clip(s, 0, 1)) * (1 - np.clip(z[..., None] * c, 0, 1)) * (1 - np.clip(halo[..., None] * c, 0, .5))
    k = np.clip(k, 0, 1)
    return nightscape.grade(np.clip(sky * k + np.clip(land, 0, 1) * (1 - k), 0, 1).astype(np.float32), p)


def finish(rgb, starless, mask, sol, params, log=lambda *_: None, flat=False):
    core = prepare(rgb, starless, mask, sol, flat, log)
    y = develop(core, params, (rgb, starless))
    # a smooth sky shows steps in an 8-bit JPEG: half a level of noise hides them
    return np.clip(y + (np.random.default_rng(1).random(y.shape, np.float32) - .5) / 255, 0, 1)
