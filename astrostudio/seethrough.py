"""Trees and ridges in front of the sky, for new Milky Way projects ('see_through' of mw_split).

What the user paints says where to look, not which point is land: a crown is mostly sky seen between branches. Taken as land
whole it came out as a grey patch, with star trails in it. Here the picture near the land is built as

    clean sky x how much of it comes through (1 = open sky, 0 = land)

The clean sky comes from the frames laid on the stars: land moves over the sky, so what one frame hides another shows. How much
comes through is measured on the land itself, and that depends on how the set was shot (the owner, 2026-12-25: "Có 2 kiểu chụp là
tripod và tracker nên hướng xử lý cần linh hoạt đấy"):
  tripod   the land stands still in every frame: measured on their mean
  tracker  the land drifts through the frames, a mean of them smears: measured on one frame, the sharpest
Which of the two it was is worked out from the times of the frames and the way of the stars (Shots.land_drift)."""
import json
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

from . import lens, milkyway
from .panosolve import SID, Rz
from .widesolve import pix2vec, vec2pix

MOST = 32                       # frames read for the clean sky
DRIFT = 4.                      # pixels the land may move in the frames of a tripod: wind, a lens model that is a little off
LEAST = .35                     # a frame counts for the sky where at least this much of it comes through
CROWN = .02                     # of the width: branches with gaps up to twice this are a crown
MARGIN = .02                    # of the width: how far off the edge the brush may have been
WIDE = .08                      # of the width: a shaded stretch without a gap, wider than this, is a ridge and not a crown
SURE = .05                      # of the width: where ground has nothing clearly dark this near, the paint decides and not the brightness
RIM = .008                      # of the width: the edge of a ridge is not wider than this
BOARD = .002                    # of the width: a beam or a wall is even over twice this at least, a crown is not
LANDS = (.93, .9)               # shaded against the sky beside it: this is something in front of it; this, all the way down, is ground


def _g(x, s):
    return cv2.GaussianBlur(x, (0, 0), s)


def _sm(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _disc(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)


class Shots:
    """The frames of a set as stack_camera noted them, seen from the cut of the stack that is being worked on.
    box: width, height of the whole upright frame, left and top of the cut in it; w, h: size of the cut; sol: its plate solution"""

    def __init__(self, note, box, w, h, sol, first=None):
        self.dir = Path(note).parent
        with open(note, encoding='utf-8') as fh:
            self.note = n = json.load(fh)
        self.files, self.t = [Path(f) for f in n['files']], np.array(n['t'], float)
        self.maps = [lens.Map(np.array(m['H']), np.array(m['c']), n['w'], n['h'], m['deg']) for m in n['maps']]
        self.box, self.w, self.h, self.sol = [int(round(v)) for v in box], w, h, sol
        self.turn = {3: 2, 6: -1, 8: 1}.get(n.get('orient'), 0)
        self.first = first if first in self.files else self.files[int(np.argmin(self.t))]       # the photo the land was painted on

    def fits(self):
        raw = (self.note['h'], self.note['w']) if self.turn % 2 else (self.note['w'], self.note['h'])
        return tuple(self.box[:2]) == raw

    # ---- points: x, y in the cut, top row first; the maps are kept in the numbers of the files, bottom row first
    def _to_file(self, p):
        x, y, w, h = p[:, 0] + self.box[2], p[:, 1] + self.box[3], self.note['w'], self.note['h']
        x, y = {0: (x, y), 1: (w - 1 - y, x), -1: (y, h - 1 - x), 2: (w - 1 - x, h - 1 - y)}[self.turn]
        return np.stack([x, h - 1 - y], 1)

    def _from_file(self, p):
        w, h = self.note['w'], self.note['h']
        x, y = p[:, 0], h - 1 - p[:, 1]
        x, y = {0: (x, y), 1: (y, w - 1 - x), -1: (h - 1 - y, x), 2: (w - 1 - x, h - 1 - y)}[self.turn]
        return np.stack([x - self.box[2], y - self.box[3]], 1)

    def camera(self, i, p):
        """point of the picture (which follows the stars) -> where the camera had it in frame i"""
        return self._from_file(self.maps[i](self._to_file(p)))

    def land(self, p, dt):
        """land seen at p is here dt seconds later: under a sky that is held still the land turns with the Earth"""
        s, c = self.sol, (self.sol.get('cut') or (0, 0))[:2]
        args = s['w'], s['h'], s['f'], s['k1'], s['k2'], s['parity']
        v = pix2vec((p + .5) / 2 + c, *args) @ np.array(s['R']).T @ Rz(SID * dt).T
        return (vec2pix(v @ np.array(s['R']), *args) - c) * 2 - .5

    def land_drift(self, m):
        """how far the land (m: 1 = sky) moves in the camera from the first frame to the last, and how far the stars would on a
        tripod, both in pixels"""
        y, x = np.nonzero(m[::40, ::40] < .5)
        p = np.stack([x, y], 1) * 40.
        a, b = int(np.argmin(self.t)), int(np.argmax(self.t))
        at = [self.camera(i, self.land(p, self.t[i] - self.t[a])) for i in (a, b)]
        way = np.hypot(*(self.land(p, self.t[b] - self.t[a]) - p).T)
        return float(np.median(np.hypot(*(at[1] - at[0]).T))), float(np.median(way))

    def light(self, i, rows):
        """frame i laid on the stars, these rows of the cut -> h x w x 3, light (1 = burnt), and where it has a picture"""
        from .stages_camera import one_light
        a = one_light(self.note, self.dir, self.files[i], self.dir / f'one_{i}')
        at = self.field(lambda p: self.maps[i](self._to_file(p)), rows)
        fh, fw = a.shape[1:]
        ok = (at[..., 0] > 1) & (at[..., 1] > 1) & (at[..., 0] < fw - 2) & (at[..., 1] < fh - 2)
        return np.stack([cv2.remap(c, at[..., 0], at[..., 1], cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE) for c in a], 2), ok

    def field(self, fn, rows):
        y0, y1 = rows
        return lens._field(lambda p: fn(p + [0, y0]), self.w, y1 - y0)

    def moved(self, m, fn, rows):
        """m, a mask of the whole cut, looked up at fn(points) for these rows"""
        at = self.field(fn, rows)
        return cv2.remap(m, at[..., 0], at[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def _boards(rs, paint):
    """Beams, walls, poles with some light on them: the same brightness over a good many points, well below the sky. Nothing comes
    through them, they shine by themselves; branches too fine to be told apart are never that even.
    rs: brightness against the sky -> where they are, how bright they are there and just beside"""
    W = rs.shape[1]
    r = max(2, round(BOARD * W))
    x = np.clip(rs, 0, 2).astype(np.float32)
    even = (cv2.dilate(x, _disc(r)) - cv2.erode(x, _disc(r)) < .1) & (x < .6) & (paint > 0)
    even = even.astype(np.uint8)
    n, lab, stat, _ = cv2.connectedComponentsWithStats(even)
    long_ = np.maximum(stat[:, cv2.CC_STAT_WIDTH], stat[:, cv2.CC_STAT_HEIGHT]) > .02 * W              # a dense tuft can be even for a few points
    long_[0] = False
    core = long_[lab].astype(np.float32)
    s = max(1.5, 1.5 * r)
    k = _g(core, s)
    return core, np.where(k > .02, _g(x * core, s) / np.maximum(k, .02), 0), np.clip(k * 4, 0, 1)


def _glow(bright, lit):
    """which of the lit patches are a cloud over the lights of a town: bright all around as well, where a lamp has dark land or plain sky"""
    n, lab, stat, _ = cv2.connectedComponentsWithStats(lit.astype(np.uint8))
    cloud = np.zeros(n, bool)
    r = 4
    for i in range(1, min(n, 2000)):
        x, y, a, b = stat[i, :4]
        c = np.s_[max(0, y - r):y + b + r, max(0, x - r):x + a + r]
        on = (lab[c] == i).astype(np.uint8)
        ring = (cv2.dilate(on, _disc(r)) > cv2.dilate(on, _disc(1))) & (lab[c] == 0)
        cloud[i] = ring.any() and float(np.percentile(bright[c][ring], 75)) > 1.15          # leaves may be in the way
    return cloud[lab]


def through(lum, sky, shade=None, town=False):
    """lum: brightness of a picture in which the land is sharp; sky: what the user painted, there (1 = sky).
    shade: projects made since 2026-12-26: what evens out the dark corners of the lens; beams are told from branches, see _boards()
    town: projects made since 2026-12-30: lamps under bright fog are no stars. Taken for stars they turned the painted valley into sky,
    cut off straight where the ridges beside it begin (Nikon D4)
    -> how bright each point is against the sky behind it, how much of it is sky (1 .. 0)"""
    h, w = lum.shape
    shot, boards = lum, shade is not None        # stars are looked for in the light as shot: evened out, the noise of the corners passes for them
    lum = lum * shade if boards else lum
    q = max(1, round(w / 1000))
    W, H = w // q, h // q
    small = lambda x: cv2.resize(x, (W, H), interpolation=cv2.INTER_AREA)  # noqa: E731
    big = lambda x: cv2.resize(x.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)  # noqa: E731
    paint = (small(1 - sky) > .5).astype(np.uint8)
    r = max(3, round(MARGIN * W))
    near = cv2.dilate(paint, _disc(r))
    open_ = (cv2.dilate(near, _disc(max(2, r // 2))) == 0).astype(np.float32)
    l0 = cv2.medianBlur(lum, 3)
    s = small(_g(cv2.medianBlur(l0, 5), .5 * q))
    s = cv2.medianBlur(cv2.morphologyEx(s, cv2.MORPH_OPEN, _disc(3)), 5)                                # no stars
    u = W / 1000

    def wide(k):
        return _g(s * open_, k * u) / np.maximum(_g(open_, k * u), 1e-4)
    level = np.where(_g(open_, 60 * u) > .02, wide(60), wide(250))                                      # the open sky, carried on over the land
    top = np.maximum(cv2.morphologyEx(s, cv2.MORPH_CLOSE, _disc(max(4, round(CROWN * W)))), .65 * level)
    top = _g(top.astype(np.float32), 4 * u)
    base = np.maximum(big(top), 1e-7)
    calm = np.minimum(_g(l0, .3 * q), _g(cv2.medianBlur(l0, 5), .3 * q) * 1.03)
    ratio = calm / base
    rs = np.minimum(s, 1e9) / np.maximum(top, 1e-7)

    t = np.clip((rs - .1) / (LANDS[0] - .1), 0, 1)
    # lamps, tents: what shines on the land is not sky. Sky hangs together with the sky above, or shines much less than a lamp does
    lit = (rs * top > 1.35 * level) & (paint > 0)
    lamps = lit                                  # the bright fog around them too
    if boards:
        lit = lit & ~_glow(rs * top / np.maximum(level, 1e-7), lit)
    t = np.where(lit, 0, t)
    n, lab, stat, _ = cv2.connectedComponentsWithStats((t > .35).astype(np.uint8))
    hang = np.zeros(n, bool)
    hang[np.unique(lab[(open_ > 0) & (lab > 0)])] = True
    rim = max(2, round(RIM * W))
    seen = cv2.dilate(hang[lab].astype(np.uint8), _disc(rim)) > 0
    # small gaps between branches are closed off by them: sky as well, when they are as bright as it
    gaps = (stat[:, cv2.CC_STAT_AREA] < .0004 * W * W)
    around = cv2.dilate(hang[lab].astype(np.uint8), _disc(max(4, round(CROWN * W)))) > 0
    for i in np.flatnonzero(gaps & ~hang)[:4000]:
        x, y, a, b = stat[i, :4]
        on = lab[y:y + b, x:x + a] == i
        if around[y:y + b, x:x + a][on].mean() > .5 and .8 < float(np.median((rs * top / np.maximum(level, 1e-7))[y:y + b, x:x + a][on])) < 1.2:
            seen[y:y + b, x:x + a] |= on
    t = np.where(seen, t, 0)
    # ground: shaded all the way down to the lower edge; a trunk is too thin for it. A hazy ridge is land though it is nearly as bright
    down = lambda m: np.logical_and.accumulate(m[::-1], 0)[::-1]  # noqa: E731
    flat = np.ones((1, max(3, round(.02 * W)) | 1), np.uint8)
    solid = cv2.morphologyEx(down(t < (LANDS[1] - .1) / (LANDS[0] - .1)).astype(np.uint8), cv2.MORPH_OPEN, flat)
    # painted ground as bright as the sky and far from any edge (a sea of cloud, snow): the user says it is land
    dark = ((t < .7) & (near > 0) & ~lit).astype(np.uint8)
    far = cv2.distanceTransform(1 - dark, cv2.DIST_L2, 5) > 1.5 * CROWN * W if dark.any() else np.ones_like(seen)
    kept = cv2.morphologyEx((down(paint > 0) & far).astype(np.uint8), cv2.MORPH_OPEN, flat)
    if kept.any():                               # unless stars shine in it: then it is sky the brush, or the AI, went over
        fine = cv2.medianBlur(shot, 3) - cv2.medianBlur(shot, 5) if q < 2 else shot - _g(shot, 3)
        dull = 1 - cv2.dilate((lamps if town else lit).astype(np.uint8), _disc(max(2, r // 2)))         # lights of a town are no stars
        star = dull * small((fine > 6 * 1.4826 * float(np.median(np.abs(fine[::4, ::4])))).astype(np.float32))
        usual = float(star[open_ > 0].mean()) if open_.any() else 0.
        n, lab = cv2.connectedComponents(kept)
        size, area = np.bincount(lab.ravel(), minlength=n), np.maximum(np.bincount(lab.ravel(), dull.ravel(), n), 1)
        starry = (np.bincount(lab.ravel(), star.ravel(), n) / area > .2 * usual) & (area > .5 * size)
        kept = (kept & ~starry[lab]).astype(np.uint8)
        # no sky under such ground: the strip down to a darker ridge in front of it is land too
        kept = (np.logical_or.accumulate(kept > 0, 0) & (paint > 0)).astype(np.uint8)
    # a ridge may stand over a bright sea of cloud: painted, and under a ridge, it is land however bright it is
    plain = np.maximum(level, 1e-7)              # without the glow of the sky, or the Milky Way beside a gap would make it look shaded
    s3 = cv2.resize(s / plain, (W // 3, H // 3), interpolation=cv2.INTER_AREA)
    t3 = cv2.morphologyEx(s3, cv2.MORPH_CLOSE, _disc(max(3, round(.012 * W))))                          # the light around, from 4 % of the width
    dim = ((small(l0) / plain < .88 * cv2.resize(t3, (W, H), interpolation=cv2.INTER_LINEAR)) & (paint > 0)).astype(np.uint8)     # not s: gaps in a crown count
    ridge = cv2.morphologyEx(dim, cv2.MORPH_OPEN, np.ones((max(3, round(.004 * W)), round(WIDE * W) | 1), np.uint8))
    ridge = cv2.dilate(ridge, _disc(max(4, round(CROWN * W)))) & dim                                    # its peaks are narrower
    under = np.logical_or.accumulate(ridge > 0, 0) & (paint > 0)
    solid = (under | (solid > 0)).astype(np.uint8)
    if kept.any():                               # what is left between a ridge and the bright ground beside it
        kept = cv2.morphologyEx(((kept > 0) | under).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((1, round(.07 * W) | 1), np.uint8)) & paint & (1 - under.astype(np.uint8))
    # and something in front of the sky stands on the land: a dark nebula and a thin cloud do not
    shade = cv2.dilate((t < .97).astype(np.uint8), _disc(2))
    n, lab = cv2.connectedComponents(shade)
    foot = np.bincount(lab[(t < .35) & (paint > 0) & (shade > 0)], minlength=n) >= 12
    foot[0] = False
    stands = _g(cv2.dilate((foot[lab] & (near > 0)).astype(np.uint8), _disc(2)).astype(np.float32), 1.)

    # the ridge itself: 0 is the brightness of the land beside the edge, not black, or haze would leave a rim
    # a tracker drags the ridge along while the shutter is open, so the edge can be wide: only well inside it is it all land
    deep = cv2.erode(solid | (kept > 0).astype(np.uint8), _disc(rim)).astype(np.float32)
    shady = deep * (rs < LANDS[0])
    sw = _g(shady, 10 * u)
    lo = np.where(sw > .02, np.clip(_g((np.clip(rs, 0, 1) * shady).astype(np.float32), 10 * u) / np.maximum(sw, .02), .1, .85), .1)
    if boards:
        core, own, at = _boards(rs, paint)
        lo = np.maximum(lo, lo + (np.clip(own + .03, .1, .7) - lo) * at)
    lo = big(_g(lo.astype(np.float32), 2 * u))
    T = np.clip((ratio - lo) / (LANDS[0] - lo), 0, 1)
    hold = np.clip(big(stands), 0, 1)                                          # 1: something stands here
    keep = 1 - np.maximum(big(_g(kept.astype(np.float32), 2 * u)), big(_g(deep, 2 * u)))
    if boards:
        keep = np.minimum(keep, 1 - big(_g(core, .7 * u)))
    inside = big(_g(seen.astype(np.float32), 2 * u))
    T = (T * inside * hold + 1 - hold) * np.clip(keep, 0, 1)
    ratio = np.clip(ratio / .985, 0, 1) * hold + 1 - hold
    # hazy ridges, a sea of cloud: the brightness says little there and the user has said it already
    core = cv2.morphologyEx(((t < .45) & (near > 0) & ~lit).astype(np.uint8), cv2.MORPH_OPEN, _disc(1))
    ground = cv2.dilate(((kept > 0) | under).astype(np.uint8), _disc(round(SURE * W)))
    sure = (cv2.dilate(core, _disc(round(SURE * W))) | (1 - ground)).astype(np.float32)
    sure = np.clip(big(_g(sure, .012 * W)) * 2, 0, 1)
    T = sky + (T - sky) * sure
    T = np.where(T > .985, 1, np.where(T < .01, 0, T))
    return ratio.astype(np.float32), T.astype(np.float32)


def _sharp(T, near):
    """how steep the edges of what stands before the sky are: the frame with the least shake and wind"""
    t = _g(T, 2.)[::2, ::2]
    g = np.hypot(cv2.Sobel(t, cv2.CV_32F, 1, 0), cv2.Sobel(t, cv2.CV_32F, 0, 1))[near[::2, ::2]]
    return float(np.sort(g)[-max(1, len(g) // 50):].mean()) if len(g) else 0.


def _scale(a, b, on):
    """one number that brings b to the light of a"""
    a, b = a[::8, ::8].mean(2)[on[::8, ::8]], b[::8, ::8].mean(2)[on[::8, ::8]]
    return float(np.median(a) / max(float(np.median(b)), 1e-9)) if len(a) > 50 else None


def rebuild(ctx, shots, a, land, m, pct=lambda *_: None, ease=False, even=False, town=False):
    """a: the stack that follows the stars, land: the frames averaged as shot or None, m: what the user painted, on the first photo
    (1 = sky) -> the picture, how much of each point is sky; None: these frames do not tell, the older way is taken.
    ease: projects made since 2026-12-25, see _ease() and _strays()
    even: since 2026-12-26: how much comes through is measured with the dark corners of the lens evened out. In them the open sky is
    darker than the sky carried on from the middle, was taken for something half covered, and got streaks (Fujifilm X-T5, 18 mm)
    town: see through()"""
    h, w = m.shape
    if shots.sol is None or len(shots.files) < 3 or not shots.fits():
        return None
    first = shots.files.index(shots.first)
    drift, way = shots.land_drift(m)
    tripod = drift < max(DRIFT, (.2 if ease else .1) * way)      # a phone lens is told less exactly: 13 % on the X9 Ultra
    if tripod:
        ctx.log(f'   máy đứng yên trên chân: đất trôi {drift:.0f} điểm ảnh trong khung từ tấm đầu tới tấm cuối, sao trên trời đi {way:.0f}')
    else:
        ctx.log(f'   máy đặt trên tracker: đất trôi {drift:.0f} điểm ảnh trong khung từ tấm đầu tới tấm cuối, sao trên trời đi {way:.0f}')
    if tripod and land is None:
        return None
    use = sorted({int(round(v)) for v in np.linspace(0, len(shots.files) - 1, min(MOST, len(shots.files)))})
    at0 = None
    if not tripod:                               # where the painted land was on the sky when that photo was taken
        at0 = shots.moved(m, lambda p: shots.camera(first, p), (0, h))

    def painted(i, rows):
        """the painted land where it was before the stars in frame i"""
        if tripod:
            return shots.moved(m, lambda p: shots.camera(i, p), rows)
        return shots.moved(at0, lambda p: shots.land(p, shots.t[first] - shots.t[i]), rows)
    ends = min(use, key=lambda i: shots.t[i]), max(use, key=lambda i: shots.t[i])
    top = min(int(np.nonzero((q < .5).any(1))[0].min(initial=h)) for q in (m, *(painted(i, (0, h)) for i in ends)))
    y0 = max(0, top - int(.12 * w))
    rows, n = (y0, h), h - y0
    if n < 32:
        return None
    r = a[y0:]
    shade = None
    if even:
        lat = milkyway.galactic_latitude(shots.sol, w // 4, h // 4)
        shade = milkyway.lens_shade((land if tripod else a).mean(2), m if tripod else at0, lat).astype(np.float32)
        shade = shade if tripod else shade[y0:]
    free = shutil.disk_usage(ctx.work).free
    room = max(0, int(.5 * free / (n * w * 6)))
    if room < len(use):
        use = [use[int(k)] for k in np.linspace(0, len(use) - 1, max(3, room))]
    tmp = ctx.work / 'see_through'
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    try:
        B = np.lib.format.open_memmap(tmp / 'light.npy', 'w+', np.float16, (len(use), n, w, 3))
        R = np.lib.format.open_memmap(tmp / 'ratio.npy', 'w+', np.float16, (len(use), n, w))
        V = np.lib.format.open_memmap(tmp / 'valid.npy', 'w+', bool, (len(use), n, w))
        if tripod:
            ratio, T = through(land.mean(2), m, shade, town)
            weigh = ratio * _sm(T, 0, .15)       # a lamp is bright, but no sky
        clear = np.ones((n, w), bool)
        for i in ends:
            clear &= cv2.erode((painted(i, rows) > .99).astype(np.uint8), np.ones((3, 3), np.uint8), iterations=int(MARGIN * w)) > 0
        done = []

        def one(k):
            i = use[k]
            f, ok = shots.light(i, rows)
            g = _scale(r, f, clear & ok)
            if g is None or not .1 < g < 10:
                return k, None, 0., 0.
            f = f * np.float32(g)
            if tripod:
                q, s = shots.moved(weigh, lambda p: shots.camera(i, p), rows), 0.
            else:
                q, t = through(f.mean(2), painted(i, rows), shade, town)
                q = q * _sm(t, 0, .15)
                s = _sharp(t, painted(i, rows) < .5)
            B[k], R[k], V[k] = np.clip(f, -8, 8), q, ok
            done.append(k)
            pct(45 + 30 * len(done) / len(use), 'dựng trời sau cây')
            return k, g, s, float(ok.mean())
        with ThreadPoolExecutor(3) as pool:
            facts = [v for v in pool.map(one, range(len(use))) if v[1]]
        if len(facts) < 3:
            ctx.log('   ! không đủ ảnh để dựng trời sau cây: ghép đất như trước')
            return None
        if tripod:
            f, ratio, T, fok = land[y0:], ratio[y0:], T[y0:], np.ones((n, w), bool)
        else:                                    # sharp, but a frame that had to be brightened brings its noise along
            least = min(v[1] for v in facts)
            k, g, _, _ = max(facts, key=lambda v: v[2] * (least / v[1]) ** .5)
            i = use[k]
            f, fok = np.array(B[k], np.float32), np.array(V[k])            # copies: a file still in use cannot be removed
            ratio, T = through(f.mean(2), painted(i, rows), shade, town)
            ctx.log(f'   đất và cây lấy từ {shots.files[i].name}, tấm nét nhất')
        ks = [v[0] for v in facts]
        clean, least = _clean(B, R, V, ks, r, pct)
        # the older stack stays wherever nothing ever stood in front of it
        touched = cv2.dilate(((least < .985) | (T < 1)).astype(np.uint8), _disc(max(2, w // 500)))
        if ease:
            odd = _strays(r, clean, touched) * (sum(np.asarray(V[k], np.uint8) for k in ks) >= 3)
            r = _ease(_patch(r, clean, touched, odd), clean, touched)
        blend = _g(touched.astype(np.float32), max(1., w / 800))
        blend = np.clip(blend * 2, 0, 1)[..., None]
        seen = _sm(T, .12, .3)[..., None]
        pic = clean * ratio[..., None] * seen + f * (1 - seen)
        hold = _g(cv2.erode(fok.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(np.float32), 2.)[..., None]
        pic = pic * hold + r * (1 - hold)        # the sharpest frame does not reach this far
        out, mask = a.copy(), np.ones((h, w), np.float32)
        out[y0:], mask[y0:] = r * (1 - blend) + pic * blend, T
        ctx.log(f'   trời sau cây dựng từ {len(ks)} ảnh; đất và cành che {100 * float((1 - mask).mean()):.0f} % ảnh')
        return out.astype(np.float32), mask
    finally:
        B = R = V = None
        shutil.rmtree(tmp, ignore_errors=True)


def _strays(r, clean, touched):
    """What the older stack kept from a few frames only, a scrap of cloud at the edge where hardly any frame reaches: the sky made
    from many frames does not know it. Broad differences are left to _ease()"""
    n, w = touched.shape
    k = max(2, round(w / 768))
    small = lambda x: cv2.resize(x, (w // k, n // k), interpolation=cv2.INTER_AREA)  # noqa: E731
    a, b = (cv2.medianBlur(small(x.mean(2)).astype(np.float32), 5) for x in (r, clean))
    free = small((touched == 0).astype(np.float32)) > .99
    if free.sum() < 50:
        return np.zeros_like(touched)
    d = (a - b) / np.maximum(b, .1 * float(np.median(b[free])) + 1e-9)
    s = w / 40 / k
    d -= _g(d * free, s) / (_g(free.astype(np.float32), s) + 1e-3)
    grain = 1.4826 * float(np.median(np.abs(d[free])))
    odd = ((np.abs(d) > max(.12, 6 * grain)) & free).astype(np.uint8)
    odd = cv2.dilate(cv2.morphologyEx(odd, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)), _disc(max(2, round(w / 40 / k))))
    return (cv2.resize(odd, (w, n), interpolation=cv2.INTER_NEAREST) > 0).astype(touched.dtype)


def _patch(r, clean, touched, odd):
    """odd points of the older stack from the rebuilt sky, at the level the older stack has around them: the glow of a town differs by
    a few percent between the two, a plain exchange leaves a dent with a rim"""
    n, w = touched.shape
    k = 8
    small = lambda x: cv2.resize(x, (w // k, n // k), interpolation=cv2.INTER_AREA)  # noqa: E731
    near = small(((touched == 0) & (cv2.dilate(odd, _disc(max(2, w // 100))) == 0)).astype(np.float32))
    d = np.clip(small(r - clean), -.2, .2) * (near > .99)[..., None]
    s = max(1., w / 50 / k)
    q = _g(d, s) / (_g((near > .99).astype(np.float32), s)[..., None] + 1e-3)
    soft = np.clip(_g(odd.astype(np.float32), max(1.5, w / 250)) * 2, 0, 1)
    soft = (soft * soft * (3 - 2 * soft))[..., None]
    return r * (1 - soft) + (clean + cv2.resize(q, (w, n), interpolation=cv2.INTER_CUBIC)) * soft


def _ease(r, clean, touched):
    """The older stack beside the rebuilt sky, led over to it: both see the same sky there, but the glow of a town went another way
    through their frames, and the join showed as a step. Only the broad difference is taken over, fading out with the distance."""
    n, w = touched.shape
    dist = cv2.distanceTransform((touched == 0).astype(np.uint8), cv2.DIST_L2, 5)
    fade = 1 - _sm(dist, 0, .12 * w)
    fade *= _sm(np.arange(n, dtype=np.float32), 0, .1 * w)[:, None]          # nothing was rebuilt above the first row
    k = 8
    free = (touched == 0).astype(np.float32)
    small = lambda x: cv2.resize(x, (w // k, n // k), interpolation=cv2.INTER_AREA)  # noqa: E731
    d = np.clip(clean - r, -.2, .2) * free[..., None]
    s = max(1., w / 90 / k)
    q = _g(small(d), s) / (_g(small(free), s)[..., None] + 1e-3)
    return r + cv2.resize(q, (w, n), interpolation=cv2.INTER_CUBIC) * fade[..., None]


def _clean(B, R, V, ks, r, pct):
    """the sky with nothing in front of it, and the least that came through at each point in any frame"""
    n, w = r.shape[:2]
    clean, least = np.empty((n, w, 3), np.float32), np.ones((n, w), np.float32)

    def part(y):
        y0, y1 = max(0, y - 8), min(n, y + 136)                               # a few rows more: what is left out is judged by patches
        c, cut = np.s_[y0:y1], np.s_[y - y0:y - y0 + 128]
        q = np.stack([np.asarray(R[k][c], np.float32) for k in ks])
        ok = np.stack([np.asarray(V[k][c]) for k in ks])
        x = np.stack([np.asarray(B[k][c], np.float32) for k in ks]) / np.maximum(q, LEAST)[..., None]
        v = (q * _sm(q, LEAST, .75)) ** 2 * ok + 1e-6
        lum = np.stack([_g(v_, 2.) for v_ in x.mean(-1)])
        z = np.sort(np.where(v > .2, lum, np.inf), 0)                          # satellites, a lamp swinging by
        many = (v > .2).sum(0)
        mid = np.take_along_axis(z, np.maximum((many - 1) // 2, 0)[None], 0)[0]
        d = np.sort(np.where(v > .2, np.abs(lum - np.where(many > 0, mid, 0)), np.inf), 0)
        sd = np.take_along_axis(d, np.maximum((many - 1) // 2, 0)[None], 0)[0]
        mid, sd = np.where(many > 0, mid, 0), np.where(many > 2, sd, 1e6)
        off = np.abs(lum - mid) / (6 * sd + .15 * np.abs(mid) + 1e-9)
        off = np.stack([_g(np.minimum(v_, 4), 4.) for v_ in off])               # fading out, or a drifting cloud would be speckled
        v = (v * np.clip(2 - off, 0, 1) + 1e-6)[..., None]
        clean[y:y + 128] = ((x * v).sum(0) / v.sum(0))[cut]
        least[y:y + 128] = np.where(ok, q, 1).min(0)[cut]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(part, range(0, n, 128)))
    pct(76, 'dựng trời sau cây')
    return clean, least
