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
    'trail_ev': 0.0, 'faint': 1.0, 'comet': 0.0, 'ends': 0.0, 'taper': 0.0, 'dash': 0.0, 'head': 0.0, 'big': 0.0, 'sky_temp': 0.0, 'sky_tint': 0.0, 'ground_temp': 0.0, 'ground_tint': 0.0, 'trail_sat': 0.0, 'star_tint': 0.0,    # trails
    'sky_ev': 0.0, 'sky_sat': 0.0,                                                                    # the sky behind them
    'ground_ev': 0.0, 'ground_sat': 0.0, 'paint': 0.0,                                                # land
    'exposure': 0.0, 'contrast': 0.0, 'highlights': 0.0, 'shadows': 0.0, 'whites': 0.0, 'blacks': 0.0, 'temp': 0.0, 'tint_gm': 0.0, 'saturation': 0.0, 'dehaze': 0.0,
    'land': '',                                   # the land as the user corrected it: file in the project folder (skymask.corrected)
}

# ready-made looks: the sliders that shape a trail; every other slider stays as it is
STYLES = {
    'full': {},
    'comet': {'comet': 1., 'taper': .6, 'faint': .12, 'big': .5},
    'ends': {'ends': 1., 'taper': .5, 'faint': .12},
    'star': {'head': 1.0, 'comet': .35},
    'dash': {'dash': 1.0},
    'few': {'faint': .08},
}
SHAPE = ('faint', 'comet', 'ends', 'taper', 'dash', 'head', 'big')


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

    def __init__(self, n, move=0.0, clean=True, plain=False, turn=0):
        """plain (new projects): every trail point is the brightest moment as the camera had it, nothing weighed or coloured again.
        turn: how the frames were turned before they come here, for the maps of flashes.py"""
        self.n, self.move, self.clean, self.i, self.removed = n, move, clean, 0, []      # removed: (frame, x, y)
        self.plain, self.turn, self.mean = plain, turn, None

    def add(self, f, beside=None, lit=None, other=None, shot=None, lamp=None):
        """beside: the brightness layer of a neighbouring frame, needed for the first one only. lit, other: maps of flashes.find() for
        this frame: light of a lamp stays out of sky, trails and land, what was moved out of the land. shot: the frame before an even
        light was taken off f (flashes.veil), lamp: all that a lamp lit in it; the land goes by these two"""
        if self.plain:
            return self._add_plain(f, beside, lit, other, f if shot is None else shot, lit if lamp is None else lamp)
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
        self._watch(lum)
        if bad is not None:
            lum = np.where(bad, -1e9, lum)
        new = lum > self.best                          # all three colours from the same moment: a maximum for each would tint faint trails
        self.best[new], self.when[new], self.top[new] = lum[new], self.i, h_[new]
        np.maximum(self.light, f, out=self.light)      # only shown on the land, where a moving lamp is wanted
        self.i += 1

    def _add_plain(self, f, beside, lit, other, shot, lamp):
        from .flashes import Mean, full
        h, w = f.shape[:2]
        if self.mean is None:
            self.mean, self.ground, self.rise = Mean(self.turn), Mean(self.turn), np.zeros((h, w), np.float32)
            self.top, self.light = np.zeros_like(f), np.zeros_like(f)
            self.best, self.most, self.when = np.full((h, w), -2e9, np.float32), np.full((h, w), -2e9, np.float32), np.zeros((h, w), np.uint16)
            self.hot, self.cold, self.noise, self.last = None, None, [], beside
        lum, y = _lum(f - background(f)), _lum(f)
        bad = None
        if self.clean and self.last is not None:
            bad, k = streaks(lum, self.last, self.move)
            self.removed += [(self.i, *xy) for xy in k]
        self.last = lum
        self.mean.add(f, lit)
        self.ground.add(shot, None if lamp is None else np.maximum(lamp, other))
        self.rise += lum
        self._watch(lum)
        if lit is not None and (lit > .5).any():
            out = full(lit, f.shape, self.turn) > .5
            bad = out if bad is None else bad | out
        if bad is not None:
            lum, y = np.where(bad, -1e9, lum), np.where(bad, -1e9, y)
        new = lum > self.best                          # the moment: over the frame's own background, or a cloud would set it
        self.best[new], self.when[new] = lum[new], self.i
        new = y > self.most
        self.most[new], self.top[new] = y[new], f[new]
        np.maximum(self.light, shot, out=self.light)
        self.i += 1

    def _watch(self, lum):
        """grain, and the points that stand still at the same place in every frame"""
        if self.i % max(1, self.n // 8) == 0:
            self.noise.append(self._noise(lum))
        if self.i % max(1, self.n // 12) == 0:         # a hot pixel stands at the same place in every frame; stars move on
            d = lum - cv2.medianBlur(lum, 5)
            hot, cold = np.maximum(d, 0), np.maximum(-d, 0)
            self.hot = hot if self.hot is None else np.minimum(self.hot, hot)
            self.cold = cold if self.cold is None else np.minimum(self.cold, cold)

    @staticmethod
    def _noise(lum):
        """sigma of the grain, a small map"""
        hh, ww = (x // 32 for x in lum.shape)
        a = np.abs(lum[:hh * 32:2, :ww * 32:2]).reshape(hh, 16, ww, 16).transpose(0, 2, 1, 3).reshape(hh, ww, -1)
        return 1.4826 * np.median(a, 2).astype(np.float32)

    def result(self, gap=0.0, log=lambda *_: None):
        """gap: pixels a star moves while the camera pauses between two frames.
        -> mean, trail, light (H x W x 3) and when (0..1, the moment each trail pixel was lit). plain: self.ground is the land"""
        n = max(self.i, 1)
        h, w = self.best.shape
        if self.plain:
            mean, self.ground, rise = self.mean.result(), self.ground.result(), self.rise / n
            trail, over = np.maximum(self.top - mean, 0), self.best - rise
        else:
            mean, trail = self.mean / n, self.top - self.rise / n
            over = _lum(trail)
        sd = cv2.resize(cv2.GaussianBlur(np.median(self.noise, 0), (0, 0), 1.5), (w, h), interpolation=cv2.INTER_LINEAR)
        sd += 1e-9
        e = expected_max(n)                                        # empty sky reaches this height by its grain alone
        gate = _sm(cv2.GaussianBlur(over, (0, 0), .8) / sd, e + .3, e + 2.2)
        if not self.plain:
            trail = np.maximum(trail, 0) * gate[..., None]
        hot = self.hot
        lim = max(6 * float(np.percentile(hot[::5, ::5], 99)), 3 * float(np.median(sd)))
        pts = cv2.dilate((hot > lim).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        dead = self.cold > max(4 * float(np.percentile(self.cold[::5, ::5], 99)), 1.5 * float(np.median(sd)))
        pts |= dead
        log(f'   {int((hot > lim).sum() + dead.sum())} điểm nóng, điểm chết của cảm biến được xoá')
        for a in (mean, trail, self.light, *([self.ground] if self.plain else [])):
            a[pts] = np.dstack([cv2.medianBlur(np.ascontiguousarray(a[..., c]), 5) for c in range(3)])[pts]
        when = self.when.astype(np.float32) / max(n - 1, 1)
        if self.plain:
            trail, when = close(trail, when, gate > .5, gap, branches(rise, _lum(mean)))
        else:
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


def sensor_colour(trail, mean, sites, use, top, whole=False):
    """Trails in the colour the sensor measured. Working out the two missing colours of every pixel gives small sharp stars too much
    red and blue, and a trail is made of their brightest moments: purple trails in the middle of a picture whose stars were white
    (Nikon D4, 2026-12-24: 1.21 and 1.26 against green, 0.94 and 1.07 on the bare sensor). The mean of the frames still holds the bare readings,
    and a mean favours no moment: region by region the trails get the average colour of the star light in it. Differences from
    star to star stay. No colour is assumed. sites: for R, G, B the places (row, column) in a 2 x 2 block that were really measured;
    use: the pixels to compare; top: a burnt pixel. All in the sensor's own colours. whole (new projects): one set of numbers for the
    picture, from how the light goes up and down from pixel to pixel: region by region a tree before the sky led it astray"""
    h, w = use.shape
    lum = _lum(trail)
    on = use & (lum > 0) & ((mean + trail).max(-1) < .5 * top)
    if on.sum() < 5000:
        return trail
    if whole:
        fine = lambda x: x - cv2.blur(x, (25, 25))  # noqa: E731
        ll, got = fine(lum), []
        for c in range(3):
            at = np.zeros((h, w), bool)
            for y, x in sites[c]:
                at[y::2, x::2] = True
            at &= on
            got.append(float((fine(mean[..., c])[at] * ll[at]).sum(dtype=np.float64)) / max(float((fine(trail[..., c])[at] * ll[at]).sum(dtype=np.float64)), 1e-9))
        out = trail * np.clip(np.array(got) / max(got[1], 1e-9), .5, 2).astype(np.float32)
        return out * (lum / np.maximum(_lum(out), 1e-9))[..., None]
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


def branches(rise, mean):
    """Where something thin stands before the sky, 0..1. In the mean of the frames a star is a little light all along its trail and
    never a shadow; a twig is darker than the sky around it, wind or not. rise: mean of what stands above the background of its frame"""
    dark = -cv2.GaussianBlur(rise, (0, 0), 1.) / np.maximum(mean - rise, 1e-6)
    # the sky between two trails is a little darker than its surroundings as well, and has its grain: a twig stands out of both and
    # hangs together with something clearly dark
    b = 64
    q = np.abs(dark[:dark.shape[0] // b * b:3, :dark.shape[1] // b * b:3])
    usual = [np.median(q[y:y + 22, x:x + 22]) for y in range(0, q.shape[0], 22) for x in range(0, q.shape[1], 22)]
    lo = max(.03, 3 * float(np.percentile(usual, 40))) if usual else .03
    n, lab = cv2.connectedComponents((dark > lo).astype(np.uint8), connectivity=8)
    core = np.bincount(lab[dark > max(.2, 2 * lo)], minlength=n) >= 12
    core[0] = False
    dark = cv2.dilate((_sm(dark, lo, 1.8 * lo) * core[lab]).astype(np.float32), np.ones((5, 5), np.uint8))
    return cv2.GaussianBlur(dark, (0, 0), 1.5)


def close(trail, when, on, gap, front):
    """join() for plain trails: the brightness of the notches only, in the colour of the trail around them, and not across a twig:
    a twig before a trail is a notch too, and closing it broke the tree into pieces. front: branches()"""
    y = _lum(trail)
    shut, when = join(y[..., None].repeat(3, 2), when, on, gap)
    y = shut[..., 0] * (1 - front) + y * front
    del shut
    soft = cv2.GaussianBlur(trail, (0, 0), 2.5) + 1e-6
    return y[..., None] * soft / _lum(soft)[..., None], when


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
        self._way = self._tint = None
        self.mean, self.trail, self.light, self.when, self.sky = np.maximum(linear - trail, 0), trail, light, when, sky

    def smaller(self, f):
        """the same layers at 1/f of the size"""
        h, w = self.sky.shape
        small = lambda a: cv2.resize(a, (max(1, round(w / f)), max(1, round(h / f))), interpolation=cv2.INTER_AREA)  # noqa: E731
        c, lum = copy.copy(self), _lum(self.trail) + 1e-7
        c.when = small(self.when * lum) / small(lum)
        c.mean, c.trail, c.light, c.sky = (small(a) for a in (self.mean, self.trail, self.light, self.sky))
        c._way = c._tint = None
        return c

    def way(self):
        """direction of the trails at every point; like tint() worked out once, the sliders do not change it"""
        if self._way is None:
            h, w = self.sky.shape
            self._way = cv2.resize(_way(self.trail), (w, h), interpolation=cv2.INTER_NEAREST)
        return self._way

    def tint(self):
        if self._tint is None:
            self._tint = star_tint(self.trail, self.way())
        return self._tint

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
HEAD, HEAD0, HEAD1 = .003, .6, 1.   # the head of a comet: how much wider (of the picture), from which moment of the series to which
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


def big_heads(t, when, strong, way, v):
    """The trail grows wide towards its end, round like a drop: the light there is spread sideways, further the later it came.
    strong: 1 = a trail that stands out; the faint ones stay thin, or the sky would close up"""
    w = when.shape[1]
    most = HEAD * v * w                                             # half the width a head gains, in pixels
    if most < .6:
        return t
    steps = int(np.clip(np.ceil(most * 1.5), 3, 12))
    # a trail is a row of beads, one for each frame: spread as they are they would stay beads
    n = max(5, int(.0095 * w)) | 1
    k = _along(np.dstack([t, strong, when * strong]).astype(np.float32), way, n)
    held = _sm(k[..., 3], .3, .75)
    size = _along(cv2.GaussianBlur(strong * strong, (0, 0), max(1., w / 1500)), way, n)
    src = np.maximum(k[..., :3], .8 * t) * held[..., None]
    when = np.where(k[..., 3] > .05, k[..., 4] / np.maximum(k[..., 3], 1e-6), when)
    out = t.copy()
    grow = np.clip((when - HEAD0) / (HEAD1 - HEAD0), 0, 1) ** 1.5 * np.clip(size, 0, 1)     # a brighter star has the bigger head
    for i in range(1, steps + 1):
        x = i / steps
        r = most * x
        on = _sm(grow, x - .8 / steps, x)
        if on.max() <= 0:
            continue
        k = int(np.ceil(r)) * 2 + 1
        yy, xx = np.mgrid[:k, :k] - (k - 1) / 2
        out = np.maximum(out, cv2.dilate(src * on[..., None], (np.hypot(xx, yy) <= r + .25).astype(np.uint8)))
    return cv2.GaussianBlur(out, (0, 0), max(.5, .22 * most)) if most > 1.2 else out


def star_tint(trail, way, burnt=.55):
    """Colour of every trail beside the usual one around it, from the parts that are not burnt -> gains (R, G, B), strongest 1"""
    h, w = trail.shape[:2]
    s = max(1.2, w / 700)
    ok = np.clip((burnt - trail.max(2)) / (.5 * burnt), .002, 1)[..., None]
    k = cv2.GaussianBlur(trail * ok * _lum(trail)[..., None], (0, 0), s)
    k = _along(k, way, max(9, int(.012 * w) | 1))
    c = np.log(np.maximum(k, 1e-12)) - np.log(np.maximum(_lum(k), 1e-12))[..., None]
    wt = np.minimum(_lum(k), np.percentile(_lum(k[::4, ::4]), 95))[..., None]
    small = lambda a: cv2.resize(a, (160, max(8, round(160 * h / w))), interpolation=cv2.INTER_AREA)  # noqa: E731
    usual = cv2.GaussianBlur(small(c * wt), (0, 0), 14) / np.maximum(cv2.GaussianBlur(small(wt[..., 0]), (0, 0), 14), 1e-15)[..., None]
    c = np.exp(np.clip(c - cv2.resize(usual, (w, h), interpolation=cv2.INTER_LINEAR), -.45, .45))
    lo, hi = np.minimum(c[..., 0], c[..., 2]), np.maximum(c[..., 0], c[..., 2])
    c[..., 1] = np.clip(c[..., 1], lo + .35 * (hi - lo), hi - .15 * (hi - lo))         # stars run from orange to blue: none is green or pink
    return c / c.max(2, keepdims=True)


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


def star_colours(c, y, x, t, p):
    """'star_tint': burnt trails get back the colour of their own edges. y: the picture; x: its light, t: the part the trails have in it"""
    if not p['star_tint']:
        return y
    tint, w = c.tint(), y.shape[1]
    r = int(np.ceil(HEAD * p['big'] * w)) * 2 + 1
    if p['big'] and r > 3:                                           # a wider head has the colour of its trail
        q = _lum(c.trail)[..., None] ** 2
        tint = cv2.blur(tint * q, (r, r)) / np.maximum(cv2.blur(q, (r, r)), 1e-15)[..., None]
    tint = np.maximum(1 - (1 - tint) * np.float32(2.2 * p['star_tint']), .15)
    part = _lum(t)
    part = np.maximum(part - cv2.GaussianBlur(part, (0, 0), max(3., w / 60)) * .6, 0)       # a trail is thin; a lit cloud is not
    part = (part / np.maximum(_lum(x), 1e-9))[..., None]
    return y + (y.max(2, keepdims=True) * tint - y) * np.clip(1.6 * part, 0, 1) * np.float32(min(1, 1.5 * p['star_tint']))


def develop(c, params):
    """Sliders -> picture in [0, 1]"""
    p = {**DEFAULTS, **{k: v for k, v in params.items() if v is not None}}
    anchor = c.anchor
    s0, sky, w = anchor['s0'], c.sky[..., None], c.sky.shape[1]
    trail, when = c.trail, c.when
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
        if p['taper']:                                               # where it fades it grows thin too: a drop, a needle
            y = _lum(trail)
            r = max(5, int(round(.0045 * w)) | 1)
            pk = cv2.GaussianBlur(cv2.dilate(y, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r))), (0, 0), r / 5)
            thin = 1 - cv2.GaussianBlur(f.astype(np.float32), (0, 0), max(1., r / 5))
            f = f * np.clip(y / np.maximum(pk, 1e-9), 1e-4, 1) ** (8 * p['taper'] * np.clip(thin, 0, 1))
        g = g * f
    if p['head']:                                                    # the star itself at the end of its trail
        g = g * (1 - .6 * p['head']) + p['head'] * 1.5 * _sm(when, c.last - .004, c.last)
    t = t * (g[..., None] if np.ndim(g) else np.float32(g))
    if p['big']:
        y = _lum(trail)
        lo, hi = max(anchor['lo'], .7 * anchor['hi']), 5 * anchor['hi']
        strong = _sm(np.log(y + 1e-9), np.log(lo + 1e-9), np.log(hi + 1e-9))
        r = int(.012 * w) * 2 + 1                                    # lamps on the ridge and what is left of a trail there stay small
        strong = strong * cv2.erode((c.sky > .98).astype(np.uint8), np.ones((r, r), np.uint8), borderValue=1)
        t = big_heads(t, when, strong, c.way(), p['big'])

    def tuned(a, ev, sat):
        if sat:
            lum = _lum(a)[..., None]
            a = np.maximum(lum + (a - lum) * (1 + sat), 0)
        return a * np.float32(2.0 ** ev) if ev else a
    land = c.mean if not p['paint'] else c.mean + (c.light - c.mean) * np.float32(p['paint'])       # light painting is short: the mean loses it
    over, under = gains(p['sky_temp'], p['sky_tint']), gains(p['ground_temp'], p['ground_tint'])
    if c.own:
        x = (tuned(c.mean, p['sky_ev'], p['sky_sat']) + t) * over * sky + tuned(land * under, p['ground_ev'], p['ground_sat']) * (1 - sky)
        return curves.apply(nightscape.grade(star_colours(c, mwlayers.srgb(x, 2.0 ** p['exposure']), x, t * over * sky, p), p), p, sky)
    x = (tuned(c.mean * anchor['grey'], p['sky_ev'], p['sky_sat']) + t) * over * sky + tuned(lamp_light(land * c.ground) * under, p['ground_ev'], p['ground_sat']) * (1 - sky)
    x = (x * np.float32(2.0 ** p['exposure'])).astype(np.float32)
    y = star_colours(c, mwlayers.curve_colour(x, s0), x, t * over * sky, p)
    y += (np.minimum(mwlayers.curve(x, s0), 1) - y) * (1 - sky)     # lamps and lit fog fade to white as in a camera
    return curves.apply(nightscape.grade(np.minimum(y, 1), p), p, sky)


def finish(layers, params):
    y = develop(layers, params)
    if layers.own:                                                  # this file is for editing: no grain added to its shadows
        return y
    return np.clip(y + (np.random.default_rng(1).random(y.shape, np.float32) - .5) / 255, 0, 1)      # a smooth sky shows steps in 8 bits
