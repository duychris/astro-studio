"""Finishing for night landscapes (stage 'pano_finish'): sky and land are developed separately and joined on the sky
mask that the pano stage wrote.

Every radius is a fraction of the image width, so the small preview shows the same picture as the full render."""
import cv2
import numpy as np

from . import tone
from .presets import COOL_SKY
from .strips import strips

PEDESTAL = 0.002            # added by stages_pano so that noise around black is kept

# slider values: 0 = neutral unless noted
DEFAULTS = {
    'sky_ev': 0.0,          # sky brightness, EV
    'ground_ev': 0.0,       # land brightness, EV
    'haze': 0.6,            # 0 = leave light pollution and horizon glow, 1 = take all of it out
    'mw': 0.5,              # Milky Way structure: local contrast of the sky
    'small_stars': 0.4,     # 0 = keep every star, 1 = only the bright ones stay
    'cool': 1.0,            # 1 = the approved cool sky tone (presets.COOL_SKY), 0 = neutral, below 0 = warm
    'contrast': 0.0, 'blacks': 0.0, 'highlights': 0.0, 'shadows': 0.0, 'whites': 0.0,
    'temp': 0.0, 'tint_gm': 0.0, 'saturation': 0.0, 'dehaze': 0.0,
}
SKY_TARGET = 0.25           # brightness of the empty sky after the stretch
LAND_TARGET = 0.20          # brightness of the typical land


def _smooth(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def sky_surface(rgb, sky, degree=3):
    """Smooth brightness of the empty sky (light pollution, horizon glow): a low-order surface per channel through the
    sky tiles that are not brighter than it, so the Milky Way stays out. Full-size H x W x 3."""
    h, w = rgb.shape[:2]
    s = 240 / w
    size = (240, max(16, int(round(h * s))))
    # minimum-ish of small blocks: stars do not count
    small = cv2.resize(cv2.erode(rgb, np.ones((3, 3), np.uint8)), size, interpolation=cv2.INTER_AREA)
    m = cv2.erode((cv2.resize(sky, size, interpolation=cv2.INTER_AREA) > 0.98).astype(np.uint8), np.ones((3, 3))) > 0
    y, x = np.mgrid[-1:1:size[1] * 1j, -1:1:size[0] * 1j]
    A = np.stack([x ** i * y ** j for i in range(degree + 1) for j in range(degree + 1 - i)], -1)
    if m.sum() < 200:
        return np.zeros_like(rgb)
    lum = small.mean(2)
    keep = m.copy()
    for _ in range(12):
        c = np.linalg.lstsq(A[keep], lum[keep], rcond=None)[0]
        r = lum - A @ c
        sd = 1.4826 * np.median(np.abs(r[keep])) + 1e-9
        new = m & (r < max(1.0 * sd, np.percentile(r[m], 45))) & (r > -4 * sd)
        if new.sum() < 10 * A.shape[-1] or (new == keep).all():
            break
        keep = new
    coef = np.linalg.lstsq(A[keep], small[keep], rcond=None)[0]
    surf = (A @ coef).astype(np.float32)
    # the surface is only known where there is sky: below the skyline hold its value there
    last = np.where(m.any(0), m.shape[0] - 1 - np.argmax(m[::-1], 0), 0)
    rows = np.minimum(np.arange(size[1])[:, None], last[None, :])
    surf = surf[rows, np.arange(size[0])[None, :]]
    surf = cv2.GaussianBlur(surf, (0, 0), 3)
    return np.maximum(cv2.resize(surf, (w, h), interpolation=cv2.INTER_CUBIC), 0)


def _solve_k(m, target):
    """k so that asinh(k m) / asinh(k) = target"""
    lo, hi = 1e-3, 1e6
    for _ in range(60):
        k = (lo * hi) ** 0.5
        lo, hi = (k, hi) if np.arcsinh(k * m) / np.arcsinh(k) < target else (lo, k)
    return float(k)


WORK = 1700                 # smooth layers are computed at this width: fast, and the same in preview and full size


def _low(a, size):
    return cv2.resize(a, size, interpolation=cv2.INTER_AREA)


def _up(a, w, h):
    return cv2.resize(a, (w, h), interpolation=cv2.INTER_LINEAR)


def _blur(a, sigma):
    """Gaussian blur; a wide one runs on a smaller copy (same result to 0.1 %, many times faster)."""
    k = int(sigma / 5)
    if k < 2:
        return cv2.GaussianBlur(a, (0, 0), sigma)
    h, w = a.shape[:2]
    b = cv2.resize(a, (max(8, w // k), max(8, h // k)), interpolation=cv2.INTER_AREA)
    return cv2.resize(cv2.GaussianBlur(b, (0, 0), sigma * b.shape[1] / w), (w, h), interpolation=cv2.INTER_LINEAR)


def _blur_in(a, m, sigma):
    """Gaussian blur that only sees the pixels where m > 0. -> blurred, how much there was to see"""
    d = _blur(m, sigma)
    n = _blur(a * (m[..., None] if a.ndim == 3 else m), sigma)
    return n / (np.maximum(d, 1e-5)[..., None] if a.ndim == 3 else np.maximum(d, 1e-5)), d


def _extend(a, m, sigmas):
    """Smooth a and carry it past the edge of m, from the nearest values. sigmas from wide to narrow."""
    out = np.broadcast_to(np.median(a[m > 0], axis=0), a.shape).astype(np.float32)
    for sg in sigmas:
        v, d = _blur_in(a, m, sg)
        c = _smooth(d, 0.005, 0.25)
        out = out + (v - out) * (c[..., None] if a.ndim == 3 else c)
    return out


def prepare(rgb, sky, params):
    """The part that does not depend on the quick sliders. -> dict

    The sky gets its glow and a black point subtracted. The land gets no subtraction: at the skyline it is multiplied by
    what the sky next to it went through (after / before), so ridges, mist and gaps between trees keep their brightness
    relative to the sky; further down that fades into the land's own exposure."""
    p = {**DEFAULTS, **params}
    h, w = sky.shape
    ww = min(WORK, w)
    size = (ww, max(16, int(round(h * ww / w))))
    x = rgb - PEDESTAL
    xs, ms = _low(x, size), _low(sky, size)
    sure = cv2.erode((ms > 0.98).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32)
    if sure.sum() < 1000:
        sure = np.ones_like(ms)
    s1 = sure > 0
    xm = np.dstack([cv2.medianBlur(np.ascontiguousarray(xs[..., c]), 5) for c in range(3)])
    near = np.maximum(_extend(xm, sure, [0.1 * ww, 0.03 * ww, 0.012 * ww]), 1e-6)      # the sky as it is around here
    surf = np.minimum(_extend(sky_surface(xs, ms), sure, [0.1 * ww, 0.03 * ww, 0.012 * ww]), near)
    low = float(np.percentile(surf[s1].mean(1), 10))
    lum = surf.mean(2, keepdims=True)
    # brightness of the glow by the slider; its colour cast nearly all
    glow = float(p['haze']) * np.maximum(lum - low, 0) + 0.8 * (surf - lum)
    med = np.median((xm - glow)[s1], axis=0)
    glow = glow + 0.9 * (med - med.mean())
    level = float(med.mean())
    black = 0.45 * level
    # the sky never sinks below this: no dark holes above the horizon
    after = np.maximum((near - glow).mean(2, keepdims=True) - black, 0.4 * (level - black))
    glow = near - np.maximum(near - glow - black, 0)
    glow = np.minimum(glow, near - after * np.clip((near - glow) / np.maximum((near - glow).mean(2, keepdims=True), 1e-6),
                                                   0.6, 1.5))
    gain = np.clip((near - glow) / near, 0.02, 3.0)

    g = ms < 0.3
    m_sky = level - black
    m_land = max(float(np.median(xm[g].mean(1))), 1e-6) if g.sum() > 50 else m_sky
    k = _solve_k(m_sky, SKY_TARGET)
    want = np.sinh(LAND_TARGET * np.arcsinh(k)) / k
    ev = float(np.clip(np.log2(want / m_land), -2.0, 2.3))      # more than that only lifts noise
    ambient = np.median(near[s1], axis=0)                       # land is lit by the sky: take part of its colour out
    own = 2.0 ** ev * (ambient.mean() / ambient) ** 0.6
    near = _extend(near, sure, [0.1 * ww, 0.03 * ww])
    gain = _extend(gain, sure, [0.1 * ww, 0.04 * ww])           # smooth, so the shape of the mask does not show in mist
    up = lambda a: _up(a.astype(np.float32), w, h)  # noqa: E731
    # land darker than the sky behind it: lift the shadows, never past the sky
    r = cv2.GaussianBlur(x.mean(2), (0, 0), max(0.5, 0.0004 * w)) / up(near.mean(2))
    lift = -0.45 * np.log(np.clip(r, 0.06, 1.0))
    # t: 1 at the skyline, 0 well below it
    t = _smooth(_blur(ms, 0.03 * ww), 0.02, 0.42)
    tu = up(t)
    land = x * np.exp(up(t[..., None] * np.log(gain) + (1 - t[..., None]) * np.log(own)) + (tu * lift)[..., None])
    # a band of sky along the skyline goes the same way as the land under it
    e = up(_smooth(1 - _blur(ms, 0.025 * ww), 0.02, 0.35))[..., None]
    out = x - up(glow)
    out = out + (land - out) * e
    return {'sky': out, 'land': land, 'mask': sky, 'near_sky': tu, 'detail': sky * (1 - e[..., 0]), 'k': k}


def _tone(x, k):
    """Colour-keeping stretch: the curve acts on brightness, colours follow, and the brightest parts go white."""
    L = np.maximum(x.mean(2), 0)
    y = np.arcsinh(k * L) / float(np.arcsinh(k))
    out = x * (y / np.maximum(L, 1e-6))[..., None]
    over = _smooth(y, 0.75, 1.1)[..., None]
    return out + (y[..., None] - out) * over


def develop(core, params):
    """Sliders -> finished picture, RGB in [0, 1]."""
    p = {**DEFAULTS, **params}
    mask, t, detail = core['mask'], core['near_sky'], core['detail']     # detail: sky away from the skyline
    h, w = mask.shape
    px = lambda f: max(0.6, f * w)  # noqa: E731
    air = mask + (1 - mask) * t                     # how much a pixel belongs to the sky or the air in front of the hills
    lin = core['sky'] * mask[..., None] + core['land'] * (1 - mask[..., None])
    if p['sky_ev'] or p['ground_ev']:
        lin = lin * (2.0 ** (p['sky_ev'] * air + p['ground_ev'] * (1 - air)))[..., None]
    y = _tone(lin, core['k'])

    L = y.mean(2)
    ww = min(WORK, w)
    size = (ww, max(16, int(round(h * ww / w))))
    m = _low(mask, size)
    free = cv2.medianBlur(cv2.medianBlur(_low(L, size), 5), 5)            # without stars
    if p['small_stars']:
        fu = _up(cv2.GaussianBlur(free, (0, 0), 1.0), w, h)
        star = np.maximum(L - fu, 0)
        r = 2 * int(round(px(0.0006))) + 1
        keep = 1 - p['small_stars'] * (1 - _smooth(cv2.dilate(star, np.ones((r, r), np.uint8)), 0.2, 0.6))
        q = (np.minimum(L, fu) + star * keep) / np.maximum(L, 1e-4)
        y = y * (1 + (q - 1) * detail)[..., None]
    if p['mw']:
        b = [_blur_in(free, m, f * ww)[0] for f in (0.002, 0.014, 0.05)]
        add = p['mw'] * (1.5 * (b[0] - b[2]) + 1.0 * (b[0] - b[1])) * (1 - _smooth(b[0], 0.6, 0.9))
        q = np.clip(1 + add / np.maximum(b[0], 0.05), 0.45, 2.2)
        y = y * (1 + (_up(q, w, h) - 1) * detail)[..., None]
    # colour: noise sits in fine colour detail, so the land's colour is taken a little softer
    L = y.mean(2, keepdims=True)
    c = y - L
    c = c + (cv2.GaussianBlur(c, (0, 0), px(0.0005)) - c) * (1 - detail[..., None])
    y = L + c * (1.1 + 0.4 * air[..., None])
    if p['cool']:
        tint = np.array(COOL_SKY, np.float32)
        tint = (tint / tint.mean() - 1) * p['cool'] if p['cool'] > 0 else np.array([-0.08, 0, 0.14], np.float32) * p['cool']
        wt = air[..., None] * (1 - 0.75 * _smooth(L, 0.25, 0.6))          # the Milky Way core keeps its warm light
        y = y * (1 + tint * wt)
    return grade(np.clip(y, 0, None), p)


def grade(y, p):
    """Sliders for the whole picture, on a developed one."""
    if p.get('dehaze'):                                # over the whole picture at once, not in strips
        y = tone.dehaze(y, p['dehaze'])
    if p.get('tap') is not None:                       # see curves.py
        p['tap']['raw'] = y
    return strips(lambda y: _grade(y, p), y)


def _grade(y, p):
    if p['temp'] or p['tint_gm']:
        y = y * np.array([1 + 0.25 * p['temp'] + 0.08 * p['tint_gm'], 1 - 0.16 * p['tint_gm'],
                          1 - 0.25 * p['temp'] + 0.08 * p['tint_gm']], np.float32)
    L = y.mean(2, keepdims=True)
    L2 = np.clip(L, 0, 1)
    if p['highlights']:
        L2 = np.clip(L2 + p['highlights'] * 0.35 * _smooth(L2, 0.35, 1.0) * L2 * (1 - 0.5 * L2), 0, 1)
    if p.get('shadows'):                                  # a gain, so black stays black and its noise is not torn out of it
        L2 = np.clip(L2 * 2. ** (1.5 * p['shadows'] * (1 - _smooth(L2, 0., 0.45))), 0, 1)
    if p['contrast']:
        c = 0.28                                          # the pivot sits just above the sky
        z = np.where(L2 < c, c * (L2 / c) ** (1 + p['contrast'] * 0.8), L2 + p['contrast'] * 0.6 * (L2 - c) * (1 - L2))
        L2 = np.clip(z, 0, 1)
    if p['blacks']:
        b = 0.12 * p['blacks']
        L2 = np.clip((L2 - b) / (1 - b), 0, 1) if b > 0 else L2 * (1 + b) - b
    if p.get('whites'):
        w = 0.25 * p['whites']
        L2 = np.clip(L2 / (1 - w), 0, 1) if w > 0 else L2 * (1 + w)
    sat = 1 + p['saturation']
    y = L2 + (y - L) * sat * (np.maximum(L2, 1e-4) / np.maximum(L, 1e-4))
    return np.clip(y, 0, 1).astype(np.float32)


CORE_KEYS = ('haze',)           # prepare() depends on these; all other sliders only run develop()


def finish(rgb, sky, params):
    return develop(prepare(rgb, sky, params), params)


def load_mask(path):
    """16-bit PNG written by the pano stage -> float32 in [0, 1], 1 = sky"""
    m = cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_UNCHANGED)
    if m is None:
        raise RuntimeError(f'không đọc được {path}')
    return m.astype(np.float32) / np.iinfo(m.dtype).max


def draw_line(rgb, sky, colour=(1.0, 0.62, 0.2)):
    """Picture with the line between sky and land drawn on it."""
    h, w = rgb.shape[:2]
    m = (cv2.resize(sky, (w, h), interpolation=cv2.INTER_AREA) > 0.5).astype(np.uint8)
    out = np.array(rgb, np.float32)
    out[cv2.morphologyEx(m, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0] = colour
    return out
