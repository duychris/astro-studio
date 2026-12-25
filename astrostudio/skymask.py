"""Which part of a fixed-tripod sequence is sky, point by point (new timelapse and star trail projects, 'by_stars').

milkyway.skyline() draws one line from the left edge to the right one: sky above it, land below. A roof, a pergola or a branch
that comes in from the top does not fit that, and the line shot up to the beam and took all the sky under it for land (a user's
272 frames from a Fuji X-T5, 2026-12-25). Over a sequence the stars tell more: they sweep across the frame, and where one went
by there is sky, while nothing ever moves over a beam. So the line is still used for the ground, but what stands in front of the
stars above it is taken out, and it is found on a picture without those things.

With an AI model on this computer (landai.py) the model finds the edge of the land and the stars find what it looks past. Measured
together and apart: docs/nghien-cuu/ai-chon-vung.md. What comes out is shown on the finish page and corrected there with the brush.

Works on small copies of the frames; brightness only, no colours."""
from pathlib import Path

import cv2
import numpy as np

from . import landai, milkyway, nightscape

LEAST = .015                    # of the picture must have seen a star go by, or the stars say too little
LONE = .003                     # of the picture: a larger patch in the middle of the sky is left for the user to judge
DARK = (.22, .5)                # log of how much darker than the sky around: from here on it may be land, from there on it is
ODD = .16                       # log of how much a patch without stars has to differ from the sky to be something
EMPTY = .12                     # see milkyway.skyline: cost of sky without stars
HOLE = .012                     # of the width: a patch wider than this without a star in a sky full of them is no gap


def _g(a, s):
    return cv2.GaussianBlur(a, (0, 0), s)


WIDTH = 1280                    # of the small frames


class Passing:
    """Small frames one by one -> what moved over each point. Two of the brightest moments are kept: a plane, a satellite or a
    cosmic ray comes once."""

    def __init__(self):
        self.n, self.mean, self.point, self.first, self.second = 0, 0., 0., None, None
        self.moved, self._last = 0., None

    def add(self, small):
        a = small.mean(2) if small.ndim == 3 else small
        a = np.float32(a / max(float(np.median(a[::4, ::4])), 1e-9))           # dusk, or another exposure: every frame weighs the same
        h = _g(a, .8) - _g(a, 3)
        if self.first is None:
            self.first, self.second = h.copy(), np.full_like(h, -1e9)
        else:
            self.second = np.maximum(self.second, np.minimum(h, self.first))
            self.first = np.maximum(self.first, h)
        if self._last is not None:
            self.moved = self.moved + np.abs(h - self._last)                     # from frame to frame: the noise, whatever it comes from
        self._last = h
        self.mean, self.point, self.n = self.mean + a, self.point + h, self.n + 1

    def maps(self, turn=0):
        """-> mean brightness, and where a star went by (bool), upright"""
        mean, still = self.mean / self.n, self.point / self.n
        lit = self.second - still
        rel = lit / np.maximum(np.sqrt(np.maximum(mean, .02)), mean)             # noise grows with the root of the light, drifting fog with the light
        sure = lit / np.maximum(_g(self.moved / max(self.n - 1, 1), 3), 1e-9)    # and dark land has the noise of the sensor, more than its light tells
        star = np.abs(still) < .5 * lit                                          # a lamp shines all the time, a star passes
        for x in (rel, sure):
            star &= x > 2.2 * float(np.median(x[x <= np.percentile(x, 20)]))
        n, lab, st, _ = cv2.connectedComponentsWithStats(star.astype(np.uint8))  # noise comes in single points, a star in a streak
        star = star & (st[:, cv2.CC_STAT_AREA] > 3)[lab]
        up = (lambda x: np.ascontiguousarray(np.rot90(x, turn))) if turn else (lambda x: x)
        return up(mean.astype(np.float32)), up(star)


def _sky_light(mean, star, w):
    """How bright the sky is at every point, also behind what stands in front of it: from the places where stars went by"""
    k = star.astype(np.float32)
    out = weight = 0.
    for s, trust in ((.02, 1.), (.06, 1e-2), (.25, 1e-4)):                       # near ones first, far ones where there are none
        d = milkyway._g(k, s * w)
        out, weight = out + trust * milkyway._g(mean * k, s * w), weight + trust * d
    return out / np.maximum(weight, 1e-9)


def _soft(x, lo, hi):
    return milkyway._sm(x, lo, hi).astype(np.float32)


def _grounded(m, side):
    """What stands before the sky holds on to the land or comes in from the edge of the picture: a small spot on its own is a star
    that hardly moved, or the Moon, and goes back to the sky"""
    h, w = m.shape
    near = cv2.dilate((m < .9).astype(np.uint8), np.ones((side, side), np.uint8))          # a branch may be broken into pieces
    n, lab, st, _ = cv2.connectedComponentsWithStats(near)
    x, y, a, b, _ = st.T
    alone = (x > 0) & (y > 0) & (x + a < w) & (y + b < h) & (np.bincount(lab[m < .5], minlength=n) < LONE * h * w)
    alone[0] = False
    return np.where(alone[lab], 1, m).astype(np.float32)


def find(mean, star, log=lambda *_: None, ground=None, through=False):
    """mean, star: Passing.maps() -> 1 = sky, 0 = land (float32), or None when too few stars moved to tell.
    ground: the sky as an AI model sees it (1 = sky, same size). It follows the edge of the land closely, also where fog or lamps
    make the land brighter than the sky, but looks past a beam or a tree in front of the stars: then only those are taken out here.
    through: a bare tree above the ground is sky as far as stars were seen between its branches (star trails run on behind it)"""
    h, w = mean.shape
    calm = cv2.medianBlur(mean, 5)
    few = float(np.clip(np.sqrt(.2 / max(float(star.mean()), 1e-9)), 1, 4))      # a short series of a sparse sky: look around farther
    side = max(3, int(HOLE * few * w)) | 1
    near = cv2.blur(star.astype(np.float32), (side, side))                       # how much of the surroundings saw a star
    full = float(np.percentile(near, 80))
    crowd = near > .3 * full
    # stars of the sky: the crowd that holds most of them, and what is cut off from it by a beam. Not the fog and lamps below
    n, lab, st, _ = cv2.connectedComponentsWithStats(crowd.astype(np.uint8))
    if n < 2 or full <= 0:
        return None
    main = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    light = float(np.median(calm[lab == main]))
    keep = np.zeros(n, bool)
    for i in range(1, n):
        a = lab == i if st[i, cv2.CC_STAT_AREA] > 4 * side * side else None
        keep[i] = i == main or (a is not None and st[i, 1] < st[main, 1] + st[main, 3] * .9 and .5 < np.median(calm[a]) / light < 2)
    seen = star & keep[lab]
    if seen.mean() < LEAST:
        return None
    bare = cv2.morphologyEx(calm, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))     # beside the streaks, not on them
    sky = _sky_light(bare, seen, w)
    less = np.log(np.maximum(sky, 1e-6) / np.maximum(calm, 1e-6))                # above 0: darker than the sky there
    dark = _soft(less, *DARK)
    seen &= dark < .5
    near = cv2.blur(seen.astype(np.float32), (side, side)) / full
    # a patch no star ever crossed is something only when its brightness differs too: the gaps between the stars look like the sky
    odd = (near < .1) & (np.abs(less) > ODD)
    odd = cv2.dilate(odd.astype(np.uint8), np.ones((side // 2 | 1,) * 2, np.uint8)) > 0
    lit = _soft(np.where(odd & ~seen, -less, 0), ODD / 2, ODD)
    front = np.maximum(dark, lit)
    # how far down the stars go in each column, and across a tree or a peak between two such places
    last = np.where(seen.any(0), h - 1 - np.argmax(seen[::-1], 0), 0).astype(np.float32)
    wide = int(.25 * w) | 1
    ends = np.pad(cv2.medianBlur(last[None], 5)[0], wide, mode='edge')[None]
    reach = cv2.erode(cv2.dilate(ends, np.ones((1, wide))), np.ones((1, wide)))[0, wide:-wide]
    among = np.arange(h)[:, None] < reach[None]
    over = np.arange(h)[:, None] < last[None]
    # the end of a beam where no star went by under it: it belongs to the beam
    n, lab = cv2.connectedComponents((dark > .5).astype(np.uint8))
    held = np.bincount(lab.ravel(), (among | over).ravel(), n) / np.maximum(np.bincount(lab.ravel(), minlength=n), 1)
    held[0] = 0
    among |= (held > .5)[lab]
    clean = np.where((front > .3) & (over | (held > .5)[lab]), sky, calm).astype(np.float32)          # the picture without it, for the line of the ground
    y, x = np.nonzero(seen)
    row, clear = milkyway.skyline(np.repeat(clean[..., None], 3, 2), np.c_[x / w, y / h], starless_sky=EMPTY)
    line = milkyway.line_mask(row, clear, w, h)
    # between the leaves of a tree the sky shows: as bright as the sky, and something dark right beside it
    leafy = cv2.blur((dark > .8).astype(np.float32), (2 * side + 1,) * 2) > .1
    gaps = np.where(among & leafy & (less > -ODD), 1 - dark, 0)
    m = np.where(over, 1 - front, np.maximum(line * (1 - np.where(among, front, 0)), gaps))
    if ground is not None:
        m = np.where(over, np.minimum(ground, 1 - front), np.minimum(ground, 1 - np.where(among, front, dark)))
    if through:                                                                  # a model takes the whole crown for land
        disc = lambda d: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (d | 1,) * 2)  # noqa: E731
        between = cv2.morphologyEx(seen.astype(np.uint8), cv2.MORPH_CLOSE, disc(4 * side))
        thick = cv2.morphologyEx(((dark > .5) & (line > .5)).astype(np.uint8), cv2.MORPH_OPEN, disc(max(5, side // 2)))
        _, lab = cv2.connectedComponents(thick)                                  # a beam or a roof comes in from the edge, a tree does not
        rim = np.unique(np.r_[lab[:3].ravel(), lab[:, :3].ravel(), lab[:, -3:].ravel()])
        thick = cv2.dilate(np.isin(lab, rim[rim > 0]).astype(np.uint8), disc(5))
        m = np.maximum(m, line * between * (1 - thick))
    m = _grounded(m.astype(np.float32), side)
    log(f'   {100 * float(seen.mean()):.0f} % ảnh có sao đi qua')
    return m


def by_model(rgb, size, log=lambda *_: None):
    """rgb: the mean of the frames, linear, upright; size: (w, h) -> 1 = sky as the AI model sees it, or None: no model on this
    computer, or no answer. The app never needs it"""
    file = next((m.item.path for m in landai.models() if m.item.installed), None)
    if file is None:
        return None
    a = cv2.resize(rgb.astype(np.float32), (landai.SIDE,) * 2, interpolation=cv2.INTER_AREA)
    a = a / np.maximum(np.median(a, (0, 1)), 1e-9)                               # bare camera numbers are green
    a = np.clip(a / max(float(np.percentile(a, 99.5)), 1e-9), 0, 1)
    a = np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)
    try:
        m = landai.find_sky(str(file), np.uint8(a * 255 + .5), size)
    except (cv2.error, MemoryError, OSError, StopIteration, ValueError) as e:    # 2.4 GB for a moment: not every computer has them
        log(f'   ! AI không chạy được ({type(e).__name__}), chỉ dựa vào vệt sao')
        return None
    return None if m is None else m.astype(np.float32) / 255


def sky(passing, rgb, log, turn=0, through=False):
    """The whole job for one sequence. rgb: mean of the frames, linear, as the frames lay; turn: np.rot90 that stands them upright
    -> sky mask of rgb's size, lying as rgb does, or None: the stars say too little and there is no model. through: see find()"""
    mean, star = passing.maps(turn)
    h, w = mean.shape
    ground = by_model(np.rot90(rgb, turn), (w, h), log)
    m = find(mean, star, log, ground, through)
    if m is None:
        m = ground
    if m is None:
        return None
    log(f"   đường chân trời: {'AI tìm mép đất, vệt sao tìm vật che' if ground is not None else 'theo vệt sao'}; đất chiếm {100 * float((m < .5).mean()):.0f} % ảnh")
    m = np.ascontiguousarray(np.rot90(m, -turn))
    return np.clip(cv2.resize(m, rgb.shape[1::-1], interpolation=cv2.INTER_LINEAR), 0, 1)


def corrected(mask_path, name=''):
    """The sky mask of a run with what the user painted over it on the finish page. name: file in the project folder (8 bit, 255 = sky,
    smaller than the picture), '' = nothing painted. Where it says the same as the run the fine edge of the run stays."""
    m = nightscape.load_mask(mask_path)
    if not name:
        return m
    a = nightscape.load_mask(Path(mask_path).parents[2] / Path(name).name)       # <project>/cache/<step>/sky_mask.png
    size = m.shape[1::-1]
    new = (np.abs(a - cv2.resize(m, a.shape[1::-1], interpolation=cv2.INTER_AREA)) > .03).astype(np.float32)
    new = cv2.resize(cv2.dilate(new, np.ones((3, 3))), size, interpolation=cv2.INTER_LINEAR)
    return m + (cv2.resize(a, size, interpolation=cv2.INTER_LINEAR) - m) * new
