"""Curves drawn by the user on the finished picture, the last thing done to it. A curve is a few points (x = before, y = after,
both 0..1) for all three channels together ('rgb') and for each alone ('r', 'g', 'b'). Straight = the picture is not touched.

  curve        the whole picture
  curve_sky    only the sky, curve_land only the land: pictures with a sky mask. They come first, the whole picture after them

tap: a dict the preview hands in, to learn what the picture was before: 'hist' (behind the curve on the page) and 'raw' (the
picture before white balance and tone, for the white point picker)."""
import numpy as np
from scipy.interpolate import PchipInterpolator

from .strips import strips

KEYS = ('curve', 'curve_sky', 'curve_land')
CHANNELS = ('rgb', 'r', 'g', 'b')
GAP = .01                               # points keep this far apart, or the curve would have to stand upright
MOST = 16                               # points of one channel
N = 4096
LINE = [[0., 0.], [1., 1.]]


def points(raw):
    """-> the points of one channel, sorted and inside the square; None = a straight line, or nothing that can be read"""
    try:
        a = sorted([float(x), float(y)] for x, y in raw)
    except (TypeError, ValueError):
        return None
    out = []
    for x, y in a:
        if not (np.isfinite(x) and np.isfinite(y)):
            return None
        x, y = round(min(max(x, 0.), 1.), 4), round(min(max(y, 0.), 1.), 4)
        if not out or x - out[-1][0] >= GAP - 1e-9:
            out.append([x, y])
    if len(out) < 2 or len(out) > MOST:
        return None
    straight = out[0][0] == 0 and out[-1][0] == 1 and all(abs(x - y) < 5e-4 for x, y in out)
    return None if straight else out


def clean(curve):
    """-> {channel: points} with only the channels that change something; None when none does"""
    if not isinstance(curve, dict):
        return None
    out = {k: p for k in CHANNELS if (p := points(curve.get(k))) is not None}
    return out or None


def lut(pts, n=N):
    """the curve through the points: smooth, never past a point it goes through, level outside the first and the last"""
    p = np.asarray(pts, np.float64)
    return np.clip(PchipInterpolator(p[:, 0], p[:, 1])(np.clip(np.linspace(0, 1, n), p[0, 0], p[-1, 0])), 0, 1).astype(np.float32)


def _look(table, x):
    t = np.clip(x, 0, 1) * np.float32(N - 1)
    i = np.minimum(t.astype(np.int32), N - 2)
    a = table[i]
    return a + (table[i + 1] - a) * (t - i.astype(np.float32))


def draw(y, curve):
    """one curve on a picture H x W x 3 in [0, 1]; the picture itself comes back when the curve is straight"""
    c = clean(curve)
    if c is None:
        return y
    tables = {k: lut(p) for k, p in c.items()}

    def part(a):
        out = _look(tables['rgb'], a) if 'rgb' in tables else np.array(a, np.float32)
        for i, k in enumerate('rgb'):
            if k in tables:
                out[..., i] = _look(tables[k], out[..., i])
        return out.astype(np.float32)
    return strips(part, y)


def hist(y, w=None):
    """3 x 256: how much of the picture has each value. w: how much each pixel counts"""
    k = max(1, round((y.shape[0] * y.shape[1] / 120000) ** .5))         # a shape to look at: this many pixels are plenty
    a = (np.clip(y[::k, ::k], 0, 1) * 255 + .5).astype(np.uint8)
    w = None if w is None else w[::k, ::k].ravel()
    return np.stack([np.bincount(a[..., c].ravel(), w, 256) for c in range(3)]).astype(np.float32)


def apply(y, params, sky=None):
    """the curves of the page on the finished picture. sky: H x W, 1 = sky; without it only 'curve' counts"""
    tap = params.get('tap')
    h = {} if tap is not None else None
    was, whole = y, None if h is None else hist(y)
    if sky is not None:
        sky = sky[..., 0] if sky.ndim == 3 else sky
        if h is not None:
            h['curve_sky'] = hist(y, sky)
            h['curve_land'] = np.maximum(whole - h['curve_sky'], 0)
        a, b = draw(y, params.get('curve_sky')), draw(y, params.get('curve_land'))
        if a is not y or b is not y:
            m = sky[..., None].astype(np.float32)
            y = a * m + b * (1 - m)
    if h is not None:
        h['curve'] = whole if y is was else hist(y)                     # worked out on every step of a drag: no more than needed
        tap['hist'] = h
    return draw(y, params.get('curve'))


# what 'temp' and 'tint_gm' at 1 add to the gain of R, G, B: nightscape.grade, and finishing._develop for deep sky
WB = {'land': ((.25, 0., -.25), (.08, -.16, .08)), 'deep': ((.12, 0., -.12), (.04, -.08, .04))}


def white_point(rgb, kind='land'):
    """The two white balance sliders that make this colour grey. rgb: as it is before them (tap['raw']).
    -> temp, tint, and whether the sliders reach that far; None = too dark to have a colour"""
    r, g, b = (float(x) for x in rgb)
    if min(r, g, b) < 2e-3:
        return None
    (t0, t1, t2), (m0, m1, m2) = WB[kind]
    try:                                                                 # red = green and blue = green, after the gains
        t, m = np.linalg.solve([[r * t0 - g * t1, r * m0 - g * m1], [b * t2 - g * t1, b * m2 - g * m1]], [g - r, g - b])
    except np.linalg.LinAlgError:
        return None
    a, c = (float(np.clip(x, -1, 1)) for x in (t, m))
    return a, c, bool(abs(a - t) < 1e-6 and abs(c - m) < 1e-6)
