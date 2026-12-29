"""Finishing look 'clean': dark smooth sky, deep colour, whole stars. Made after the owner's hand-finished pictures
(2026-12-19), which the older look lost to: it lifts the sky, so noise shows as blotches and the object turns pale.

core() is a drop-in for the first half of finishing.finish_core(); the sliders of finishing.post() work on it as before.
Everything is measured against the sky noise, so one set of values suits any camera.

Sliders of finishing.DEFAULTS read here, with a meaning close to the older look:
  neb_k    sky level of the stretch before the toe; more = fainter light comes up, with its noise
  sat      colour of the object (1 = as calibrated);   bg_keep  colour kept where there is no signal
  star_k   stretch of the star layer;                  tint, flatten  as before
  obj_faint, obj_edge   how faint a light still counts as object, and how wide the edge of that mask fades; 0 = as it always was"""
import cv2
import numpy as np

from . import background
from .starless import pull_push

TOE = 0.575                 # share of the stretched sky level taken off again: sets how dark the sky ends
CONTRAST = 0.15
# sliders with nothing to do in this look; the app hides them
UNUSED = ('black_sigma', 'gal_neutral', 'chroma_in', 'faint_smooth', 'bg_smooth', 'mask_blur', 'mask_pow', 'lc', 'lc_sigma', 'hdr',
          'halo')


def _blur(a, s):
    return cv2.GaussianBlur(a, (0, 0), float(max(s, 0.3)))


def _step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _asinh(y, k):
    return np.arcsinh(k * np.clip(y, 0, None)) / np.arcsinh(k)


def _solve_k(target, level):
    lo, hi = 1.0, 1e7
    for _ in range(80):
        k = (lo * hi) ** 0.5
        if _asinh(level, k) < target:
            lo = k
        else:
            hi = k
    return float(k)


def _tint_back(rgb, Y, Yn):
    """Give rgb the brightness Yn and keep its colour ratios; what gets too bright for the screen fades to white."""
    r = rgb * (Yn / np.maximum(Y, 1e-7))[..., None]
    top = r.max(2)
    w = np.clip(np.maximum(top - 1, 0) / np.maximum(top - Yn, 1e-6), 0, 1)[..., None]
    return np.clip(r + (Yn[..., None] - r) * w, 0, 1)


def _noise(a):
    a = a[::2, ::2]
    return float(np.median(np.abs(a - np.median(a)))) * 1.4826 + 1e-9


def _red(d, s):
    """light that is red against both other channels: hydrogen; brown sky glow is not"""
    c = _blur(d, 8 * s)
    return np.minimum(c[..., 0] - c[..., 1], c[..., 0] - c[..., 2])


def measure(full, sl):
    """Sky level and noise of the full-size pair; the small preview must stretch with these, not with its own."""
    med = np.median(sl[::3, ::3], (0, 1))
    d = sl - med
    Y = d.mean(2)
    red = _red(d, 1.0)
    return {'med': [float(x) for x in med], 'mad': _noise(Y), 'nz': _noise(_blur(Y, 4)),
            'red': [float(np.median(red[::2, ::2])), _noise(red)],
            'top': [float(np.percentile(full[..., c], 99.998)) for c in range(3)]}


def levels(p, an):
    """black point below the sky, and the stretch that goes with it"""
    off = 6 * an['mad']
    return off, _solve_k(float(np.clip(p['neb_k'], 0.02, 0.9)), off)


def _points(d, mad, s):
    """Sharp bright points left in the starless picture (a small galaxy, a star that was missed), alone in dark sky. The smoothing
    of the sky would spread their light into a disc with a rim, a circle round the star. -> their light, or None"""
    Y = _blur(d.mean(2), max(.7 * s, .3))
    r = max(3, int(round(14 * s)))
    low = cv2.morphologyEx(Y, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
    up = Y - low
    n, lab, box, _ = cv2.connectedComponentsWithStats((up > 5 * mad).astype(np.uint8))
    if n < 2:
        return None
    top, under = np.zeros(n), np.zeros(n)
    on = lab > 0
    np.maximum.at(top, lab[on], up[on])
    np.maximum.at(under, lab[on], low[on])
    good = (top > 60 * mad) & (under < .15 * top) & (np.maximum(box[:, 2], box[:, 3]) < 4 * r)
    good[0] = False
    if not good.any():
        return None
    k = 2 * max(1, int(round(3 * s))) + 1
    hole = cv2.dilate(good[lab].astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))) > 0
    out = np.zeros_like(d)
    out[hole] = (d - pull_push(d, hole))[hole]
    return out


def _faint(light, amount):
    """0..1: light that stands out of the sky but not from pixel to pixel, dust above all. light (H, W, 3): linear, no stars. The usual
    mask asks for twice the grain over the middle of all pixels: dust over half the picture is that middle. Light only adds to the sky,
    so the sky is read on the dark side, and its grain from what near points differ by. The same rule as astro_object_of in the mobile
    app (Core/edit.cpp). amount 0..1: down to a third of what the eye just sees"""
    H, W = light.shape[:2]
    f = min(1., 512 / max(H, W))                                       # one size, so preview and export find the same
    a = cv2.resize(light, (max(8, round(W * f)), max(8, round(H * f))), interpolation=cv2.INTER_AREA)
    has = a[..., 1] > 0
    if has.sum() < 1000:
        return np.zeros((H, W), np.float32)
    sky = background.low(a, log=lambda *_: None)                       # town light and dark corners are no object
    y = a.mean(2) - (0 if sky is None else sky[0].mean(2) - float(np.mean(sky[2])))
    y[~has] = np.median(y[has])
    y = _blur(y, 1.2)
    up, down = np.percentile(y[has], (15, 2))
    side = (up - down) / 1.017
    pair = (has[::2, 3::2] & has[::2, :-3:2])
    nz = max(1.05 * float(np.median(np.abs(y[::2, 3::2] - y[::2, :-3:2])[pair])) if pair.any() else 0, 1e-9)
    nz = max(nz, min(side, max(2 * nz, .004 * abs(up))))               # no ground is ever quite even
    x = (y - up - 1.036 * min(nz, side)) / nz / (2.5 * 2 ** (1.5 - 3 * amount))
    m = _step(np.log2(np.maximum(x, 1e-3)), 0, 3) * min(1, 4 * amount)  # full at eight times what is just seen: it fades as dust does
    m[~has] = 0
    return np.clip(cv2.resize(m.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR), 0, 1)


def core(full, sl, p, an, log=print):
    """an: measure() of the full-size pair, before any slider touched it"""
    s = float(p.get('scale') or 1.0)
    med, mad, nz = np.array(an['med'], np.float32), an['mad'], an['nz']

    # clipped pixels have no colour left and show the sensor's pixel grid: even them out, fade them to white
    hot = np.max([full[..., c] / max(t, 1e-6) for c, t in enumerate(an['top'])], 0)

    def white(x, a, b):
        w = np.clip(_blur(_step(hot, a, b).astype(np.float32), 1.5 * s) * 1.4, 0, 1)[..., None]
        return x + (_blur(x, 1.6 * s).max(2, keepdims=True) - x) * w

    grid = np.clip(_blur(_step(hot, 0.25, 0.5).astype(np.float32), 1.5 * s), 0, 1)[..., None]

    # --- starless: the weaker the signal, the more smoothing and the less colour
    d = (sl - med).astype(np.float32)
    points = _points(d, mad, s)
    if points is not None:
        d = d - points
    snr = _blur(d.mean(2), 4 * s) / nz
    q = _step(snr, 8, 60)[..., None]
    e = _blur(d, 6 * s)
    e = e + (_blur(d, 2.2 * s) - e) * _step(snr, 1, 12)[..., None]
    e = e + (d - e) * q
    Y = e.mean(2)
    C = e - Y[..., None]
    m = _step(snr, 2, 12).astype(np.float32)
    if float(p.get('obj_faint') or 0) > 0:
        m = np.maximum(m, _faint(d + med, min(float(p['obj_faint']), 1)))
    m = _blur(m, 25 * s * 4 ** float(p.get('obj_edge') or 0))
    red = _step((_red(d, s) - an['red'][0]) / an['red'][1], 1.5, 5)          # faint hydrogen keeps its colour
    mc = np.maximum(m, _blur(red.astype(np.float32), 12 * s))
    C = _blur(C, 3 * s) * (1 - q) + C * q
    if p.get('flatten', True):                                               # wide uneven sky left without flats
        H, W = Y.shape
        div = max(2, int(round(32 * s)))
        size = (W // div, H // div)
        w = np.clip(1 - 1.5 * mc, 0.02, 1).astype(np.float32)
        lim = np.clip(Y, -6 * nz, 6 * nz)
        num, den = (cv2.resize(x, size, interpolation=cv2.INTER_AREA) for x in ((lim * w).astype(np.float32), w))
        bg = _blur(num, 5) / _blur(den, 5)
        Y = Y - cv2.resize(bg, (W, H), interpolation=cv2.INTER_CUBIC) * (1 - m)
    if points is not None:
        lum = points.mean(2)
        Y, C = Y + lum, C + points - lum[..., None]
    off, k = levels(p, an)
    toe = TOE * float(np.clip(p['neb_k'], 0.02, 0.9))
    sat = float(p['sat']) * mc + float(p['bg_keep']) * (1 - mc)
    rgb = np.clip(np.clip(Y + off, 1e-7, None)[..., None] + C * sat[..., None], 0, None)
    rgb = white(rgb + (_blur(rgb, 1.3 * s) - rgb) * grid, 0.75, 1.0)
    L = rgb.mean(2)
    Yn = np.clip((_asinh(L, k) - toe) / (1 - toe), 0, 1)
    per = np.clip((_asinh(rgb, k) - toe) / (1 - toe), 0, 1)
    neb = 0.7 * _tint_back(rgb, L, Yn) + 0.3 * per
    x, t, c = neb.mean(2), 0.12, CONTRAST
    y = np.where(x < t, x * (np.maximum(x, 1e-6) / t) ** c, 1 - (1 - x) * ((1 - x) / (1 - t)) ** (1.3 * c))
    neb = np.clip(neb * (y / np.maximum(x, 1e-5))[..., None], 0, 1)
    tint = np.array([float(x) for x in p['tint']], np.float32)
    neb = np.clip(neb * (1 + (tint / tint.mean() - 1) * (1 - mc)[..., None]), 0, 1)

    # --- stars: what the star removal took out, on a curve of its own
    st = np.clip(np.clip(white(full, 0.45, 0.8) - white(sl, 0.45, 0.8), 0, None) - 4 * mad, 0, None)
    top = st.max(2)
    stars = _tint_back(st, top, _asinh(top, max(2000 * float(p['star_k']), 1.0)) ** 1.1)
    log(f'   clean look: k {k:.0f}, object {float((m > 0.5).mean()) * 100:.1f} % of the frame')
    return {'neb': neb.astype(np.float32), 'stars': stars.astype(np.float32), 'm': m, 'bp': float(med.mean()) - off,
            'neb_k': k, 'star_k': max(2000 * float(p['star_k']), 1.0), 'star_off': 4 * mad}
