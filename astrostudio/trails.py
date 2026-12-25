"""Star trails: many frames from a fixed tripod, one after the other -> the path of every star.

The usual way keeps the brightest value each pixel ever had ("lighten"). That also keeps the brightest noise, every car lamp
and every cloud. Here the frames are taken apart first: the mean of all frames is the sky and the land (clean), and only what
stands above a frame's own background goes into the trails. Both are kept as layers, so the finish step can weigh them.

  Stacker   frame by frame, memory does not grow with the number of frames
  finish    the layers and the sliders -> picture ('trails_finish')

The pipeline stages are in stages_trails.py."""
import copy

import cv2
import numpy as np

from . import curves, mwlayers, nightscape

STAR = 15.041                       # arcsec per second a star moves at the celestial equator
SMALL = 8                           # the background of a frame is worked out on a copy this much smaller
DEFAULTS = {
    'trail_ev': 0.0, 'faint': 1.0, 'comet': 0.0, 'ends': 0.0, 'dash': 0.0, 'head': 0.0, 'swirl': 0.0, 'sky_temp': 0.0, 'sky_tint': 0.0, 'ground_temp': 0.0, 'ground_tint': 0.0, 'trail_sat': 0.0,                                    # trails
    'sky_ev': 0.0, 'sky_sat': 0.0,                                                                    # the sky behind them
    'ground_ev': 0.0, 'ground_sat': 0.0, 'paint': 0.0,                                                # land
    'exposure': 0.0, 'contrast': 0.0, 'highlights': 0.0, 'shadows': 0.0, 'whites': 0.0, 'blacks': 0.0, 'temp': 0.0, 'tint_gm': 0.0, 'saturation': 0.0,
    'land': '',                                   # the land as the user corrected it: file in the project folder (skymask.corrected)
}

# ready-made looks: the sliders that shape a trail; every other slider stays as it is
STYLES = {
    'full': {},
    'comet': {'comet': .7},
    'ends': {'ends': .6},
    'star': {'head': 1.0, 'comet': .35},
    'dash': {'dash': 1.0},
    'few': {'faint': .08},
    'swirl': {'swirl': .7},
}
SHAPE = ('faint', 'comet', 'ends', 'dash', 'head', 'swirl')


def style_values(name):
    return {k: STYLES[name].get(k, DEFAULTS[k]) for k in SHAPE}


def style_of(params):
    """name of the look the sliders are at, or None"""
    return next((n for n in STYLES if all(abs(params.get(k, DEFAULTS[k]) - v) < 1e-6 for k, v in style_values(n).items())), None)


def _lum(a):
    return .25 * a[..., 0] + .5 * a[..., 1] + .25 * a[..., 2]


def _sm(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def drift(seconds, focal, pixel_um):
    """how far a star at the equator moves in that time, in pixels"""
    return seconds * STAR * focal / (206.265 * pixel_um) if focal and pixel_um else 0.0


def background(f):
    """light of the frame without its stars: small median, enlarged"""
    h, w = f.shape[:2]
    s = cv2.resize(f, (max(8, w // SMALL), max(8, h // SMALL)), interpolation=cv2.INTER_AREA)
    s = np.dstack([cv2.medianBlur(np.ascontiguousarray(s[..., c]), 5) for c in range(3)])
    return cv2.resize(cv2.GaussianBlur(s, (0, 0), 1.5), (w, h), interpolation=cv2.INTER_LINEAR)


def is_flat(a):
    """A flat shows only the lens: one colour all over, the same on both sides of the middle. Short exposures of a dawn sky in
    the same folder are easily taken for flats, and dividing by one ruins the picture"""
    s = cv2.GaussianBlur(cv2.resize(a, (60, 40), interpolation=cv2.INTER_AREA), (0, 0), 1.5)
    s = s / np.maximum(np.median(s, (0, 1)), 1e-6)
    g = np.maximum(s[..., 1], 1e-3)
    tint = max(np.percentile(s[..., c] / g, 97) / max(np.percentile(s[..., c] / g, 3), 1e-3) for c in (0, 2))
    lop = np.percentile(np.abs(g - g[::-1, ::-1]) / (g + g[::-1, ::-1]), 90)
    return bool(tint < 1.35 and lop < .15)


def expected_max(n):
    """the largest of n draws of noise lies this many sigmas over the mean"""
    from scipy.stats import norm
    return float(norm.ppf((n - .375) / (n + .25))) if n > 1 else 0.0


def streaks(lum, beside, move):
    """Aircraft and satellites: straight thin lines in one frame, much longer than a star moves in it.
    lum, beside: brightness over the background in this frame and in the one next to it. -> (mask or None, [(x, y) of the middle of each])"""
    h, w = lum.shape

    def lines(a):                                       # lit fog and cloud have wide, soft edges
        a = cv2.resize(a, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
        return cv2.GaussianBlur(a, (0, 0), 1) - cv2.GaussianBlur(a, (0, 0), 6)
    s = lines(lum)
    s = np.minimum(s, s - lines(beside))                # new, and bright in itself: not the shadow of a streak next door
    x = s[::3, ::3]
    sd = 1.4826 * float(np.median(np.abs(x - np.median(x)))) + 1e-9
    on = (s > 5 * sd).astype(np.uint8)
    on = cv2.morphologyEx(on, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(on, connectivity=8)
    long = max(4 * move / 2, .025 * w / 2, 25)
    out, found = np.zeros_like(on), []
    for k in np.flatnonzero(np.hypot(st[:, 2], st[:, 3]) > long):
        if k == 0:
            continue
        x0, y0, bw, bh, area = st[k]
        yy, xx = np.nonzero(lab[y0:y0 + bh, x0:x0 + bw] == k)
        p = np.stack([xx, yy], 1).astype(np.float64)
        p -= p.mean(0)
        val, vec = np.linalg.eigh(np.cov(p.T))
        along = np.ptp(p @ vec[:, 1])
        if along > long and np.sqrt(max(val[0], 0)) < max(2, .01 * along) and area > .5 * along:
            out[y0:y0 + bh, x0:x0 + bw][yy, xx] = 1
            found.append((2 * int(x0 + bw / 2), 2 * int(y0 + bh / 2)))
    if not found:
        return None, []
    out = cv2.dilate(out, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    return cv2.resize(out, (w, h), interpolation=cv2.INTER_NEAREST) > 0, found


class Stacker:
    """add() every frame in the order it was taken (float32, black level taken out, 0 = no light), then result()"""

    def __init__(self, n, move=0.0, clean=True):
        self.n, self.move, self.clean, self.i, self.removed = n, move, clean, 0, []      # removed: (frame, x, y)
        self.mean = None

    def add(self, f, beside=None):
        """beside: the brightness layer of a neighbouring frame, needed for the first one only"""
        if self.mean is None:
            h, w = f.shape[:2]
            self.mean, self.rise = np.zeros_like(f), np.zeros_like(f)               # sums
            self.top, self.light = np.zeros_like(f), np.zeros_like(f)               # the brightest moment over the background; the most light in all
            self.best, self.when = np.full((h, w), -2e9, np.float32), np.zeros((h, w), np.uint16)
            self.hot, self.cold, self.noise, self.last = None, None, [], beside
        h_ = f - background(f)
        lum = _lum(h_)
        bad = None
        if self.clean and self.last is not None:
            bad, k = streaks(lum, self.last, self.move)
            self.removed += [(self.i, *xy) for xy in k]
        self.last = lum
        self.mean += f
        self.rise += h_
        if self.i % max(1, self.n // 8) == 0:
            self.noise.append(self._noise(lum))
        if self.i % max(1, self.n // 12) == 0:         # a hot pixel stands at the same place in every frame; stars move on
            d = lum - cv2.medianBlur(lum, 5)
            hot, cold = np.maximum(d, 0), np.maximum(-d, 0)
            self.hot = hot if self.hot is None else np.minimum(self.hot, hot)
            self.cold = cold if self.cold is None else np.minimum(self.cold, cold)
        if bad is not None:
            lum = np.where(bad, -1e9, lum)
        new = lum > self.best                          # all three colours from the same moment: a maximum for each would tint faint trails
        self.best[new], self.when[new], self.top[new] = lum[new], self.i, h_[new]
        np.maximum(self.light, f, out=self.light)      # only shown on the land, where a moving lamp is wanted
        self.i += 1

    @staticmethod
    def _noise(lum):
        """sigma of the grain, a small map"""
        hh, ww = (x // 32 for x in lum.shape)
        a = np.abs(lum[:hh * 32:2, :ww * 32:2]).reshape(hh, 16, ww, 16).transpose(0, 2, 1, 3).reshape(hh, ww, -1)
        return 1.4826 * np.median(a, 2).astype(np.float32)

    def result(self, gap=0.0, log=lambda *_: None):
        """gap: pixels a star moves while the camera pauses between two frames.
        -> mean, trail, light (H x W x 3) and when (0..1, the moment each trail pixel was lit)"""
        n = max(self.i, 1)
        h, w = self.best.shape
        mean, trail = self.mean / n, self.top - self.rise / n
        sd = cv2.resize(cv2.GaussianBlur(np.median(self.noise, 0), (0, 0), 1.5), (w, h), interpolation=cv2.INTER_LINEAR)
        sd += 1e-9
        e = expected_max(n)                                        # empty sky reaches this height by its grain alone
        gate = _sm(cv2.GaussianBlur(_lum(trail), (0, 0), .8) / sd, e + .3, e + 2.2)
        trail = np.maximum(trail, 0) * gate[..., None]
        hot = self.hot
        lim = max(6 * float(np.percentile(hot[::5, ::5], 99)), 3 * float(np.median(sd)))
        pts = cv2.dilate((hot > lim).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        dead = self.cold > max(4 * float(np.percentile(self.cold[::5, ::5], 99)), 1.5 * float(np.median(sd)))
        pts |= dead
        log(f'   {int((hot > lim).sum() + dead.sum())} điểm nóng, điểm chết của cảm biến được xoá')
        for a in (mean, trail, self.light):
            a[pts] = np.dstack([cv2.medianBlur(np.ascontiguousarray(a[..., c]), 5) for c in range(3)])[pts]
        when = self.when.astype(np.float32) / max(n - 1, 1)
        trail, when = join(trail, when, gate > .5, gap)
        return mean, trail, self.light, when


def _way(trail):
    """direction of the trails, 0 to pi, at half size"""
    h, w = trail.shape[:2]
    s = cv2.resize(_lum(trail), (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    s = np.sqrt(np.maximum(s, 0))                                  # bright stars must not outvote the rest
    gx, gy = cv2.Sobel(s, cv2.CV_32F, 1, 0), cv2.Sobel(s, cv2.CV_32F, 0, 1)
    a, b, c = (cv2.GaussianBlur(x, (0, 0), 10) for x in (gx * gx, gy * gy, gx * gy))
    return (.5 * np.arctan2(2 * c, a - b) + np.pi / 2) % np.pi


def star_colour(trail, top=None, keep=.35):
    """A star has one colour all along its trail, somewhere between blue, white and orange, never green or pink. What a pixel
    shows besides that comes from noise, from the lens (fringes) and from haze and town light over a part of the sky.
    top: level of a burnt pixel, nothing goes above it. keep: how much of the slow change over the sky stays (stars do get redder near the horizon)"""
    h, w = trail.shape[:2]
    size = int(np.clip(w // 100, 9, 61)) | 1
    a = _along(cv2.GaussianBlur(trail, (0, 0), 1.2), cv2.resize(_way(trail), (w, h), interpolation=cv2.INTER_NEAREST), size)
    a = np.maximum(a, 1e-3 * a.max(-1, keepdims=True) + 1e-12)
    warm = .5 * np.log(a[..., 0] / a[..., 2])                        # the other direction, green to pink, is left out
    k = 400 / w
    small = lambda x: cv2.GaussianBlur(cv2.resize(x, (400, round(h * k)), interpolation=cv2.INTER_AREA), (0, 0), 40)  # noqa: E731
    lum = _lum(trail)
    wt = np.minimum(lum, np.percentile(lum[::4, ::4], 98))          # a few bright stars must not decide
    slow = small(warm * wt) / np.maximum(small(wt), 1e-12)
    warm -= (1 - keep) * cv2.resize(slow, (w, h), interpolation=cv2.INTER_LINEAR)
    warm = .55 * np.tanh(warm / .55)
    c = np.dstack([np.exp(warm), np.ones_like(warm), np.exp(-warm)])
    return np.minimum(c * (lum / _lum(c))[..., None], np.inf if top is None else top).astype(np.float32)


def sensor_colour(trail, mean, sites, use, top):
    """Trails in the colour the sensor measured. Working out the two missing colours of every pixel gives small sharp stars too much
    red and blue, and a trail is made of their brightest moments: purple trails in the middle of a picture whose stars were white
    (Nikon D4, 2026-12-24: 1.21 and 1.26 against green, 0.94 and 1.07 on the bare sensor). The mean of the frames still holds the bare readings,
    and a mean favours no moment: region by region the trails get the average colour of the star light in it. Differences from
    star to star stay. No colour is assumed. sites: for R, G, B the places (row, column) in a 2 x 2 block that were really measured;
    use: the pixels to compare; top: a burnt pixel. All in the sensor's own colours"""
    h, w = use.shape
    lum = _lum(trail)
    on = use & (lum > 0) & ((mean + trail).max(-1) < .5 * top)
    if on.sum() < 5000:
        return trail
    on &= lum > np.percentile(lum[on][::7], 70)
    d, box = mean - background(mean), max(16, w // 60 // 2 * 2)
    gh, gw = h // box, w // box

    def region(a):                                                  # sums over blocks, then over a tenth of the picture
        a = a[:gh * box, :gw * box].reshape(gh, box, gw, box).sum((1, 3), dtype=np.float64).astype(np.float32)
        return cv2.GaussianBlur(a, (0, 0), gw / 12, borderType=cv2.BORDER_CONSTANT) + .02 * a.sum() / a.size
    n, gain = region(on), []
    for c in range(3):
        at = np.zeros((h, w), bool)
        for y, x in sites[c]:
            at[y::2, x::2] = True
        seen = region(np.where(at & on, d[..., c], 0)) / np.maximum(region(at & on), 1e-6)
        gain.append(np.maximum(seen, 1e-9) / np.maximum(region(np.where(on, trail[..., c], 0)) / np.maximum(n, 1e-6), 1e-9))
    gain = np.dstack(gain)
    gain = np.clip(gain / gain[..., 1:2], .5, 2)
    out = trail * cv2.resize(gain, (w, h), interpolation=cv2.INTER_LINEAR)
    return out * (lum / np.maximum(_lum(out), 1e-9))[..., None]


def join(trail, when, on, gap):
    """Close the notches where one exposure ends and the next begins: along the trail only, so neighbours stay apart"""
    size = int(np.clip(np.ceil(gap) + 5, 5, 41)) | 1
    h, w = trail.shape[:2]
    way = _way(trail)
    turns = max(12, min(48, int(np.ceil(size * 1.2))))
    pick = cv2.resize((np.round(way / np.pi * turns).astype(np.int32) % turns).astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST)
    out = trail.copy()
    r = size // 2
    for k in range(turns):
        here = pick == k
        if not here.any():
            continue
        t = np.pi * k / turns
        ker = np.zeros((size, size), np.uint8)
        dx, dy = r * np.cos(t), r * np.sin(t)
        cv2.line(ker, (int(round(r - dx)), int(round(r - dy))), (int(round(r + dx)), int(round(r + dy))), 1)
        ys, xs = np.flatnonzero(here.any(1)), np.flatnonzero(here.any(0))
        y0, y1, x0, x1 = max(ys[0] - size, 0), ys[-1] + size + 1, max(xs[0] - size, 0), xs[-1] + size + 1
        shut = cv2.morphologyEx(trail[y0:y1, x0:x1], cv2.MORPH_CLOSE, ker)
        m = here[y0:y1, x0:x1]
        out[y0:y1, x0:x1][m] = shut[m]
    # the moment of a pixel between two trails, or in a notch, is that of the trail beside it
    e = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(5, min(size, 15)),) * 2)
    when = np.where(on, when, cv2.dilate(when * on, e))
    return out, when


# ---------------------------------------------------------------- finish
class Layers:
    """What the sliders work on, at full size or as the small copy of the preview"""

    def __init__(self, linear, trail, light, when, sky, width=None, frames=100, degrees=15., ground=(1, 1, 1), own=False):
        h, w = sky.shape
        self.own = own                                              # new projects: with every slider at 0 the picture is the stack as shot
        self.last = 1 - 1.5 / max(frames - 1, 2)                   # moment of the last frame
        self.anchor = self._anchor(np.maximum(linear - trail, 0), trail, sky)          # at full size: preview and export agree
        if width and w > width:
            size = (width, max(16, round(h * width / w)))
            small = lambda a: cv2.resize(a, size, interpolation=cv2.INTER_AREA)  # noqa: E731
            lum = _lum(trail) + 1e-7
            when = small(when * lum) / small(lum)
            linear, trail, light, sky = small(linear), small(trail), small(light), small(sky)
        self.ground = np.array(ground, np.float32)                  # white balance of the land beside that of the sky
        self.frames, self.turn, self._swirled = max(frames, 2), np.radians(degrees), (0.0, None)
        self.mean, self.trail, self.light, self.when, self.sky = np.maximum(linear - trail, 0), trail, light, when, sky

    def smaller(self, f):
        """the same layers at 1/f of the size"""
        h, w = self.sky.shape
        small = lambda a: cv2.resize(a, (max(1, round(w / f)), max(1, round(h / f))), interpolation=cv2.INTER_AREA)  # noqa: E731
        c, lum = copy.copy(self), _lum(self.trail) + 1e-7
        c.when = small(self.when * lum) / small(lum)
        c.mean, c.trail, c.light, c.sky = (small(a) for a in (self.mean, self.trail, self.light, self.sky))
        c._swirled = (0.0, None)
        return c

    def swirled(self, v):
        """-> trail and when as if the lens had been zoomed during the series; the last one is kept, it takes a while"""
        if not v:
            return self.trail, self.when
        if self._swirled[0] != v:
            self._swirled = (0.0, None)                             # the old one is let go first: these are large
            self._swirled = (v, swirl(self.trail * (self.sky > .5)[..., None], self.when, v, self.frames, self.turn, .02 * self.anchor['s0']))
        return self._swirled[1]

    def empty_sky(self):
        """The mean picture without the little that every star left along its old trail"""
        h, w = self.when.shape
        size = (max(w // 4, 8), max(h // 4, 8))
        small, sky = (cv2.resize(a, size, interpolation=cv2.INTER_AREA) for a in (self.mean, self.sky))
        sky = (sky > .99).astype(np.float32)                        # the dark land must not reach into the sky beside it
        near = cv2.GaussianBlur(small * sky[..., None], (0, 0), 8) / np.maximum(cv2.GaussianBlur(sky, (0, 0), 8), 1e-6)[..., None]
        small = np.where((sky > 0)[..., None], small, near)
        small = cv2.GaussianBlur(cv2.medianBlur(cv2.medianBlur(small, 5), 5), (0, 0), 1.5)
        return np.minimum(self.mean, cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR))

    @staticmethod
    def _anchor(mean, trail, sky):
        """brightness of the typical sky, and how bright faint and strong trails are"""
        s = sky[::3, ::3] > .9
        s = s if s.sum() > 1000 else np.ones_like(s)
        lum, t = _lum(mean[::3, ::3])[s], _lum(trail[::3, ::3])[s]
        grey = np.maximum(np.median(mean[::3, ::3][s], 0), 1e-9)     # town light and air glow tint the whole sky: most of that goes
        grey = np.clip(grey.mean() / grey, .5, 2) ** .85
        grey = (grey / (grey @ [.25, .5, .25])).astype(np.float32)
        t = t[t > .3 * np.percentile(t, 90)] if t.any() else np.array([1e-3])
        return {'grey': grey, 's0': max(float(np.median(lum)), 1e-6), 'lo': float(np.percentile(t, 30)), 'hi': float(np.percentile(t, 85))}


TINT = .45                          # share of a star's measured colour that is shown: the trails are brightened a lot, and colour with them
DASHES = 9                          # strokes of a dashed trail


def fade(when, comet=0., ends=0., dash=0.):
    """Weight of a trail pixel by the moment it was lit (0-1); None = all alike.
    comet > 0: the start of each trail is dark and it grows brighter to its end; < 0: the other way round. ends: both ends
    run out. dash: broken into strokes"""
    if not (comet or ends or dash):
        return None
    t = np.clip(when, 0, 1)
    g = (t if comet > 0 else 1 - t) ** (2.5 * abs(comet))
    if ends:
        g = g * np.sin(np.pi * (.02 + .96 * t)) ** (2.5 * ends)
    if dash:
        x = np.abs((t * DASHES) % 1 - .5) * 2                       # 0 in the middle of a stroke, 1 between two
        g = g * (1 - dash * _sm(x, .5, .72))
    return g


def centre(trail):
    """The point all trails turn around (x, y as fractions of width and height; may lie outside the picture): every trail runs
    square to the line that joins it to that point"""
    h, w = trail.shape[:2]
    k = 600 / w
    s = np.sqrt(np.maximum(cv2.resize(_lum(trail), (600, round(h * k)), interpolation=cv2.INTER_AREA), 0))
    gx, gy = cv2.Sobel(s, cv2.CV_32F, 1, 0), cv2.Sobel(s, cv2.CV_32F, 0, 1)
    a, b, c = (cv2.GaussianBlur(x, (0, 0), 6) for x in (gx * gx, gy * gy, gx * gy))
    way = .5 * np.arctan2(2 * c, a - b) + np.pi / 2                 # along the trail
    sure = np.hypot(a - b, 2 * c) / (a + b + 1e-12)
    yy, xx = np.mgrid[:s.shape[0], :600]
    on = (sure > .5) & (a + b > np.percentile(a + b, 40))
    if on.sum() < 200:
        return .5, .5
    t = np.stack([np.cos(way[on]), np.sin(way[on])], 1)
    p = np.stack([xx[on], yy[on]], 1).astype(float)
    wt = np.ones(len(p))
    for _ in range(8):                                              # clouds and noise point anywhere: trust them less each time
        m = np.linalg.lstsq(t * wt[:, None], (t * p).sum(1) * wt, rcond=None)[0]
        off = np.abs((t * (p - m)).sum(1)) / np.maximum(np.hypot(*(p - m).T), 1)
        wt = 1 / (1 + (off / .1) ** 2)
    return float(m[0] / 600), float(m[1] / s.shape[0])


def _along(a, way, size):
    """mean of every plane of a over a short line along the trail"""
    h, w = way.shape
    out, turns = np.zeros_like(a), 24
    pick = np.round(way / np.pi * turns).astype(np.int32) % turns
    for k in range(turns):
        m = pick == k
        if not m.any():
            continue
        ys, xs = np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0))
        y0, y1, x0, x1 = max(ys[0] - size, 0), min(ys[-1] + size + 1, h), max(xs[0] - size, 0), min(xs[-1] + size + 1, w)
        ker, r = np.zeros((size, size), np.float32), size // 2
        d = r * np.array([np.cos(np.pi * k / turns), np.sin(np.pi * k / turns)])
        cv2.line(ker, tuple(int(round(r - x)) for x in d), tuple(int(round(r + x)) for x in d), 1)
        b = cv2.filter2D(a[y0:y1, x0:x1], -1, ker / ker.sum())
        out[y0:y1, x0:x1][m[y0:y1, x0:x1]] = b[m[y0:y1, x0:x1]]
    return out


def _turn(trail, when, cx, cy):
    """How far the trails really turn around the centre in the whole series (radians): a wide lens stretches the sky, so it is
    not the 15 degrees an hour. None if it cannot be told"""
    h, w = when.shape
    lum = _lum(trail)
    lo, hi = np.percentile(lum[::3, ::3], (95, 98))
    ys, xs = np.nonzero(lum > hi)
    if len(ys) < 2000:
        return None
    k = np.random.default_rng(0).choice(len(ys), min(len(ys), 40000), replace=False)
    ys, xs = ys[k], xs[k]
    d = 12 / max(np.median(np.hypot(xs - cx, ys - cy)), 50)
    x = np.rint(cx + (xs - cx) * np.cos(d) - (ys - cy) * np.sin(d)).astype(int)
    y = np.rint(cy + (xs - cx) * np.sin(d) + (ys - cy) * np.cos(d)).astype(int)
    ok = (x >= 0) & (x < w) & (y >= 0) & (y < h)
    ok[ok] = lum[y[ok], x[ok]] > lo
    dt = when[y[ok], x[ok]] - when[ys[ok], xs[ok]]
    dt = dt[np.abs(dt) < .5]
    if len(dt) < 500:
        return None
    for reach in (.2, .08, .04):                                    # pixels of the same trail agree, the others are spread out
        dens, edge = np.histogram(dt, 60, (dt.min(), dt.max() + 1e-6)) if reach == .2 else (None, None)
        mid = edge[dens.argmax()] + (edge[1] - edge[0]) / 2 if dens is not None else mid
        mid = float(np.median(dt[np.abs(dt - mid) < reach]))
    return float(np.clip(d / abs(mid), .01, 6)) if abs(mid) > 1e-4 else None


def swirl(trail, when, v, frames, turn, floor=0.):
    """The sky of every moment drawn at its own size around the point it turns about: the trails become spirals. The last
    moment stays where it is. v > 0: the trails run outwards, < 0: inwards. turn: how far the sky turned in the series, in
    radians. floor: light too faint to be seen is left out. -> trail and when of the new picture"""
    h, w = when.shape
    cx, cy = centre(trail)
    cx, cy = float(np.clip(cx, -.5, 1.5)) * w, float(np.clip(cy, -.5, 1.5)) * h
    z, turn = .36 * v, _turn(trail, when, cx, cy) or max(turn, .02)
    far = max(np.hypot(x - cx, y - cy) for x in (0, w) for y in (0, h))
    lum = _lum(trail).astype(np.float32)
    yy, xx = np.mgrid[:h, :w].astype(np.float32)
    xx, yy = xx - np.float32(cx), yy - np.float32(cy)
    # a frame lasts several pixels of trail: give each of them its own moment, or the spiral has steps. The mean moment around
    # a pixel belongs to the mean place, which is not the pixel itself near the end of a trail: go on from there by the turn
    size = int(np.clip(np.ceil(4 * far * turn / frames), 5, 61)) | 1
    a = _along(np.dstack([lum, when * lum, xx * lum, yy * lum]), cv2.resize(_way(trail), (w, h), interpolation=cv2.INTER_NEAREST), size)
    ys, xs = np.nonzero(lum > floor)
    if not len(ys):
        return trail, when
    m = a[ys, xs]
    del a
    m = m[:, 1:] / np.maximum(m[:, :1], 1e-12)
    own, dx, dy = lum[ys, xs], xx[ys, xs], yy[ys, xs]
    r = np.maximum(np.hypot(dx, dy), 20)
    step = (m[:, 1] * dy - m[:, 2] * dx) / r ** 2                   # angle from the mean place to the pixel
    way = np.sign(np.sum(step * (when[ys, xs] - m[:, 0]) * own)) or 1.
    t0 = np.clip(m[:, 0] + way * step / turn, 0, 1).astype(np.float32)
    same = np.abs(t0 - when[ys, xs]) < 3 / frames                    # noise has any moment, a trail runs on
    ys, xs, own, dx, dy, r, t0 = (v[same] for v in (ys, xs, own, dx, dy, r, t0))
    light, weight = trail[ys, xs], own / max(own.max(initial=0), 1e-12)
    dt = 1 / (turn * r)                                             # time a star needs for one pixel
    n = int(np.clip(np.ceil(1.5 * abs(z) / turn) + 1, 2, 24))       # pixels between two neighbours of a trail after the change
    sums = [np.zeros(h * w, np.float32) for _ in range(5)]          # colour, moment, weight: where trails meet the brighter counts
    for k in (np.arange(n, dtype=np.float32) + .5) / n - .5:
        t = np.clip(t0 + k * dt, 0, 1).astype(np.float32)
        q = 1 - np.float32(z) * (1 - t)
        x, y = np.rint(cx + dx * q).astype(np.int32), np.rint(cy + dy * q).astype(np.int32)
        ok = np.flatnonzero((x >= 0) & (x < w) & (y >= 0) & (y < h))
        at, g, lt = y[ok].astype(np.int64) * w + x[ok], weight[ok], light[ok]
        for a, v in zip(sums, (g * lt[:, 0], g * lt[:, 1], g * lt[:, 2], g * t[ok], g)):
            a += np.bincount(at, v, h * w)
    sums = np.dstack([a.reshape(h, w) for a in sums])
    near = cv2.GaussianBlur(sums, (0, 0), .8)
    hole = (sums[..., 4] <= 0) & (cv2.blur((sums[..., 4] > 0).astype(np.float32), (3, 3)) > .4)
    sums[hole] = near[hole]
    out = sums / np.maximum(sums[..., 4:], 1e-30)
    line = out[..., :3].copy()
    line = _along(line, cv2.resize(_way(line), (w, h), interpolation=cv2.INTER_NEAREST), 9)         # the edges are rough by up to a pixel
    return line, np.clip(np.where(sums[..., 4] > 0, out[..., 3], near[..., 3] / np.maximum(near[..., 4], 1e-30)), 0, 1)


def gains(temp, tint):
    """White balance sliders (-1..1) -> gains (R, G, B); the brightness of grey stays"""
    g = np.exp(np.array([.45 * temp + .15 * tint, -.15 * tint, -.45 * temp + .15 * tint]))
    return (g / (g @ [.25, .5, .25])).astype(np.float32)


def ground_balance(ours, camera, sky, full):
    """Gains that give the land the colours the camera itself showed. The sky is balanced on the stars, but lamps, fog and hills
    under town light turn green or orange with that. ours: linear frame; camera: its own JPEG of the same frame, made linear;
    full: level of a burnt pixel. -> gains (R, G, B), or None if the land is too dark to tell"""
    size = (96, 64)
    ok = cv2.resize(((sky < .01) & (ours.max(2) < .6 * full)).astype(np.float32), size, interpolation=cv2.INTER_AREA) > .98
    a, b = (cv2.resize(x.astype(np.float32), size, interpolation=cv2.INTER_AREA) for x in (ours / full, camera))
    ok &= (b.min(2) > .002) & (b.max(2) < .6) & (a.min(2) > 1e-5)
    if ok.sum() < 40:
        return None
    r = np.log(b[ok] / a[ok])
    r = np.median(r - r[:, 1:2], 0)
    g = np.exp(np.clip(r, -.7, .7))
    return (g / (g @ [.25, .5, .25])).astype(np.float32)


def lamp_light(a):
    """Colours no lamp, fog or hill has at night. Pink: a burnt lamp lost its green, it was white or yellow. Teal: fog under
    white street lamps, which the eye sees grey; a little green goes with it. Yellow, orange, red and the green of plants stay"""
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    top = np.maximum(a.max(-1), 1e-9)
    g = g + _sm((np.minimum(r, b) - g) / top, 0, .08) * np.maximum((r + b) / 2 - g, 0)
    r = r + .8 * np.maximum(np.minimum(g, b) - r, 0)
    g = g - np.minimum(.7 * np.maximum(g - (r + b) / 2, 0), .12 * g)
    y = np.dstack([r, g, b])
    return (y * (_lum(a) / np.maximum(_lum(y), 1e-9))[..., None]).astype(np.float32)


def develop(c, params):
    """Sliders -> picture in [0, 1]"""
    p = {**DEFAULTS, **{k: v for k, v in params.items() if v is not None}}
    anchor = c.anchor
    s0, sky, w = anchor['s0'], c.sky[..., None], c.sky.shape[1]
    trail, when = c.swirled(p['swirl'])
    t = trail
    lum = _lum(t)[..., None]
    t = np.maximum(lum + (t - lum) * np.float32((1 if c.own else TINT) * (1 + p['trail_sat'] * (2 if p['trail_sat'] > 0 else 1))), 0)
    t *= lum / np.maximum(_lum(t)[..., None], 1e-9)
    g = 2.0 ** p['trail_ev']
    if p['faint'] < 1:
        r = max(3, int(round(.0015 * w)) | 1)
        pk = cv2.GaussianBlur(cv2.dilate(_lum(trail), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r))), (0, 0), max(.6, r / 5))
        strong = _sm(np.log(pk + 1e-9), np.log(anchor['lo'] + 1e-9), np.log(max(anchor['hi'], 1.2 * anchor['lo']) + 1e-9))
        g = g * (p['faint'] + (1 - p['faint']) * strong)
    f = fade(when, p['comet'], p['ends'], p['dash'])
    if f is not None:
        g = g * f
    if p['head']:                                                    # the star itself at the end of its trail
        g = g * (1 - .6 * p['head']) + p['head'] * 1.5 * _sm(when, c.last - .004, c.last)
    t = t * (g[..., None] if np.ndim(g) else np.float32(g))

    def tuned(a, ev, sat):
        if sat:
            lum = _lum(a)[..., None]
            a = np.maximum(lum + (a - lum) * (1 + sat), 0)
        return a * np.float32(2.0 ** ev) if ev else a
    land = c.mean if not p['paint'] else c.mean + (c.light - c.mean) * np.float32(p['paint'])       # light painting is short: the mean loses it
    over, under = gains(p['sky_temp'], p['sky_tint']), gains(p['ground_temp'], p['ground_tint'])
    back = c.empty_sky() if p['swirl'] else c.mean
    if c.own:
        x = (tuned(back, p['sky_ev'], p['sky_sat']) + t) * over * sky + tuned(land * under, p['ground_ev'], p['ground_sat']) * (1 - sky)
        return curves.apply(nightscape.grade(mwlayers.srgb(x, 2.0 ** p['exposure']), p), p, sky)
    x = (tuned(back * anchor['grey'], p['sky_ev'], p['sky_sat']) + t) * over * sky + tuned(lamp_light(land * c.ground) * under, p['ground_ev'], p['ground_sat']) * (1 - sky)
    x = (x * np.float32(2.0 ** p['exposure'])).astype(np.float32)
    y = mwlayers.curve_colour(x, s0)
    y += (np.minimum(mwlayers.curve(x, s0), 1) - y) * (1 - sky)     # lamps and lit fog fade to white as in a camera
    return curves.apply(nightscape.grade(np.minimum(y, 1), p), p, sky)


def finish(layers, params):
    y = develop(layers, params)
    if layers.own:                                                  # this file is for editing: no grain added to its shadows
        return y
    return np.clip(y + (np.random.default_rng(1).random(y.shape, np.float32) - .5) / 255, 0, 1)      # a smooth sky shows steps in 8 bits
