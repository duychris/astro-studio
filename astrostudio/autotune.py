"""'Tự động' beside the name of a group of sliders: measure the picture, work out where the sliders of that group belong.

It runs only when the button is pressed, and it only moves sliders: no pixel is touched here, and no default changes.
What it can measure is technical: how bright the sky, the object and the brightest light are, whether the empty sky is grey, how
noisy it is. Colour strength, stars, hydrogen, the shape of trails are taste and have no button.

Two rules keep it predictable:
  * the sliders of the group are measured from their defaults, so pressing twice gives the same as pressing once;
  * the group of the whole picture never works against the sliders of the regions. Somebody who made the sky darker or bluer does
    not get that undone by it, and what a region has put right already is not put right twice: see _Meter.agreed().

White balance is part of it, night landscapes too. That colours must stay as the camera took them is a rule for everything before
the finishing page (AGENTS.md 0.1); here somebody pressed a button (the owner, 2026-12-24).

The levels aimed for come from pictures the owner approved or handed in as samples, see LEVELS."""
import copy

import cv2
import numpy as np

from . import curves, finishing, mwlayers, post, tone, trails

SIZE = 400                              # px wide: the copy the levels are read from
LUM = np.array([.2126, .7152, .0722], np.float32)
# brightness on screen, 0..1
LEVELS = {
    # sky: the range the owner likes, 'lift': how far brightening the object may take it along before its noise shows
    'finish': {'sky': (16 / 255, 34 / 255), 'lift': 28 / 255, 'object': 104 / 255, 'top': 215 / 255},
    # the sky of 19 awarded pictures: 58 (docs/nghien-cuu/milkyway-tien-canh.md); the range is that of the owner's sample
    'mw_layers': {'sky': (26 / 255, 87 / 255), 'mid': 58 / 255, 'top': 222 / 255, 'land': 20 / 255, 'bright': 200 / 255},
}
LEVELS['trails_finish'] = LEVELS['mw_layers']
# keep_light (cleanlook.py): the owner chose a sky of about 56 for it (2026-12-31), so the button must not darken it again
KEPT = {**LEVELS['finish'], 'sky': (16 / 255, 66 / 255), 'lift': 62 / 255}
QUIET = 1.1 / 255                       # noise of the sky that no longer shows at the size of the preview
RIDGE = .8                              # hills on the skyline against the sky right over them, at most
GREENEST = 97                           # per cent of the sky that must not be greener than grey,
PINK = .03                              # as long as neither the middle of it nor lamplight on the land gets pinker than this. See _Meter.cast
GREY = .02                              # a cast smaller than this is not seen: leave the sliders alone
# what each group may move, in the order of the sliders on the page
GROUPS = {
    'finish': {'light': ('exposure', 'contrast', 'highlights', 'shadows', 'whites', 'blacks'), 'colour': ('temp', 'tint_gm'),
               'sky': ('bg_dark', 'cool', 'bg_smooth')},
    'mw_layers': {'whole': ('exposure', 'contrast', 'highlights', 'blacks', 'temp', 'tint_gm', 'bg_sat'), 'sky': ('sky_ev', 'cool', 'bg_smooth', 'bg_sat'),
                  'land': ('ground_ev', 'ground_highlights')},
    'trails_finish': {'balance': ('sky_temp', 'sky_tint'), 'sky': ('sky_ev',), 'land': ('ground_ev',),
                      'whole': ('exposure', 'contrast', 'highlights', 'blacks', 'temp', 'tint_gm')},
}


def sky_tint(v):
    """the slider 'Màu nền' of a deep-sky picture -> gains (R, G, B) of the sky. Above 0 cool, below 0 warm"""
    return ([round(1 + 0.04 * v, 4), round(1 - 0.03 * v, 4), round(1 + 0.18 * v, 4)] if v >= 0 else
            [round(1 - 0.08 * v, 4), 1.0, round(1 + 0.14 * v, 4)])


def _small(a, size):
    return cv2.resize(np.asarray(a, np.float32), size, interpolation=cv2.INTER_AREA)


def _all_small(x, size, was):
    """every map of the size was = (h, w), also those inside a tuple (the layers of the band, the surface of the sky)"""
    if isinstance(x, tuple):
        return tuple(_all_small(v, size, was) for v in x)
    return _small(x, size) if isinstance(x, np.ndarray) and x.shape[:2] == was else x


def _size(w, h):
    w2 = min(SIZE, w)
    return w2, max(16, int(round(h * w2 / w)))


def _cut(a, prev, cut):
    """the part of the picture that will be exported"""
    a = prev._crop(a)
    if not cut:
        return a
    x0, y0, x1, y1 = post.crop_box(a.shape[1], a.shape[0], cut)
    return a[y0:y1, x0:x1]


def _skyline(S):
    """-> land just under the skyline, sky just over it. The border between them is wide where hills stand in haze: counted from there"""
    def beside(a, b):
        if not a.any() or not b.any():
            return np.zeros(S.shape, bool)
        d = cv2.distanceTransform((~b).astype(np.uint8), cv2.DIST_L2, 5)
        return a & (d <= np.percentile(d[a], 3) + .05 * S.shape[0])
    sky, land = S > .99, S < .01
    return beside(land, sky), beside(sky, land)


def _noise(y, on):
    """grain of the sky: what is left without everything wider than a few pixels"""
    L = (y @ LUM).astype(np.float32)
    d = (L - cv2.GaussianBlur(L, (0, 0), 2.0))[on]
    return float(np.median(np.abs(d - np.median(d)))) * 1.4826 if d.size > 500 else 0.0


# ------------------------------------------------------------------ small copies that answer in milliseconds
class Deep:
    """'finish': everything up to the last sliders once, then only those on a small copy"""
    LAST = ('exposure', 'contrast', 'highlights', 'shadows', 'whites', 'blacks', 'temp', 'tint_gm', 'vibrance', 'saturation', 'bg_dark')
    REGION = {'bg_dark': 0.0, 'cool': 0.0}

    def __init__(self, prev, params, cut=None):
        # 'cool' is the slider, 'tint' what the engine reads; an extra name would make the preview start over
        params = {k: v for k, v in params.items() if k != 'cool'}
        p = {**params, **{k: 0.0 for k in self.LAST}}
        final, neb = prev.render(p)
        m = _cut(prev._core['m'], prev, cut)
        final, neb = (post_cut(a, cut) for a in (final, neb))
        h, w = m.shape
        self.size = _size(w, h)
        self.scale = prev.scale * self.size[0] / w
        self.base, self.m = _small(final, self.size), _small(m, self.size)
        # stars lie over both; the older looks brighten the picture after adding them, so there the difference says nothing
        star = _small((final - neb).max(2) > .05, self.size) > .1 if not float(p.get('sky_target') or 0) else np.zeros(self.m.shape, bool)
        self.sky, self.obj = (self.m < .1) & ~star, (self.m > .5) & ~star
        self.was = np.array(params.get('tint') or (1, 1, 1), np.float32)
        self.local = bool(params.get('local_tone'))
        self.noise = None if params.get('look') == 'clean' else lambda q: _noise(post_cut(prev.render(
            {**params, **{k: v for k, v in q.items() if k != 'cool'}})[0], cut), m < .1)

    def shot(self, p):
        x = self.base
        now = np.array(sky_tint(float(p.get('cool', 0.0))), np.float32)
        a, b = now / now.mean(), self.was / self.was.mean()
        if np.abs(a - b).max() > 1e-5:
            w = (1 - self.m)[..., None]
            x = np.clip(x * (1 + (a - 1) * w) / (1 + (b - 1) * w), 0, 1)
        if self.local:
            x = tone.local(x, self.m, float(p.get('highlights') or 0), float(p.get('shadows') or 0))
        x = finishing._bg_level(x, self.m, p, lambda v: float(v) * self.scale)
        return finishing._develop(x, {**finishing.DEFAULTS, 'local_tone': self.local, **{k: p[k] for k in self.LAST if k in p}}, self.m)


class Bands:
    """'mw_layers' at SIZE px"""
    REGION = {k: v for k, v in mwlayers.DEFAULTS.items() if k not in GROUPS['mw_layers']['whole'] and k != 'saturation' and k not in {**mwlayers.CHOICES, **mwlayers.SPANS}}

    def __init__(self, prev, params, cut=None):
        c = mwlayers.masked(prev._core, prev._painted(params)) if hasattr(prev, '_painted') else prev._core
        w, h = c['W'], c['H']
        size = _size(w, h)
        self.c = {k: _all_small(v, size, (h, w)) for k, v in c.items() if k not in ('lev', 'chosen')}      # 'lev' is worked out again at this size
        self.c.update(W=size[0], H=size[1], u=c['u'] * size[0] / w)
        self.how, self.cut = prev.how, lambda a: _cut(a, prev, cut)
        S, band = self.cut(self.c['S']), self.cut(self.c['where'])
        self.sky, self.obj, self.land = (S > .99) & (band < .05), (S > .99) & (band > .5), S < .01
        self.ridge, self.over = _skyline(S)
        big = _cut(np.where(c['where'] < .05, c['S'], 0), prev, cut) > .99
        self.noise = lambda q: _noise(_cut(prev.render({**params, **q})[0], _Whole, cut), big)

    def shot(self, p):
        return self.cut(mwlayers.develop(self.c, {**p, **self.how}))


class Paths:
    """'trails_finish' at SIZE px"""
    REGION = {k: v for k, v in trails.DEFAULTS.items() if k not in GROUPS['trails_finish']['whole'] and k != 'saturation'}
    noise = None

    def __init__(self, prev, params, cut=None):
        c = self.c = copy.copy(prev._c)
        h, w = c.sky.shape
        size = _size(w, h)
        lum = trails._lum(c.trail) + 1e-7
        c.when = _small(c.when * lum, size) / _small(lum, size)
        c.mean, c.trail, c.light, c.sky = (_small(a, size) for a in (c.mean, c.trail, c.light, c.sky))
        c._way = c._tint = None
        self.cut = lambda a: _cut(a, prev, cut)
        S = self.cut(c.sky)
        self.sky, self.obj, self.land = S > .99, S > .99, S < .01
        self.ridge, self.over = _skyline(S)

    def shot(self, p):
        return self.cut(trails.develop(self.c, p))


class _Whole:
    """stands in for a preview whose own crop has been applied already"""
    @staticmethod
    def _crop(a):
        return a


def post_cut(a, cut):
    return _cut(a, _Whole, cut)


PROBES = {'finish': Deep, 'mw_layers': Bands, 'trails_finish': Paths}


# ------------------------------------------------------------------ from a level to the slider that gives it
def _solve(f, target, lo, hi, close=.0012, steps=12):
    """x in [lo, hi] where the rising f reaches target, or the nearer end. A chord first, halves when it creeps"""
    a, b = f(lo) - target, f(hi) - target
    if a >= 0:
        return lo
    if b <= 0:
        return hi
    for i in range(steps):
        x = (lo + hi) / 2 if i % 3 == 2 else lo - a * (hi - lo) / (b - a)
        y = f(x) - target
        if abs(y) < close or hi - lo < .004:
            return x
        lo, hi, a, b = (x, hi, y, b) if y < 0 else (lo, x, a, y)
    return x


class _Meter:
    """The picture for any slider values. rest: the sliders of the regions at rest, for the group of the whole picture"""

    def __init__(self, probe, params, rest):
        self.probe, self.p = probe, dict(params)
        self.rest = rest if any(abs(float(params.get(k, v)) - v) > 1e-6 for k, v in rest.items() if not isinstance(v, str)) else {}

    def shot(self, real=True, **new):
        return self.probe.shot({**self.p, **({} if real else self.rest), **new})

    def level(self, region, q=50, real=True, **new):
        on = getattr(self.probe, region)
        return float(np.percentile(self.shot(real, **new)[on] @ LUM, q))

    def cast(self, real=True, **new):
        """how far the empty sky is from grey: red against blue in the middle of it, green against both in its greenest part.
        A sky has gradients: with the middle just grey, the light over the horizon came out green (two panoramas, 2026-12-24).
        The greenest part alone may be one corner where the lens loses red (Nikon D4, 14 mm): grey there made the whole sky pink,
        the owner: "Bấm auto như này cũng fail". So whichever comes first. The owner's own edit of a panorama has the middle at -.03.
        Fog lit by street lamps turns pink before a sky with airglow is grey: it has a say too"""
        x, on = self.shot(real, **new), self.probe.sky
        r, _, b = (float(c) for c in np.median(x[on], 0))
        v = cv2.blur(x.astype(np.float32), (9, 9))[cv2.erode(on.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0]
        v = v if len(v) > 200 else x[on]                             # the grain is not colour, and no light from beside the sky
        s = np.maximum(v.mean(1), 1e-4)
        g = (v[:, 1] - (v[:, 0] + v[:, 2]) / 2) / s
        green = min(float(np.percentile(g, GREENEST)), float(np.median(g)) + PINK)
        lit = self._lit()
        if lit is not None:
            v = x[lit]
            green = min(green, float(np.median((v[:, 1] - (v[:, 0] + v[:, 2]) / 2) / np.maximum(v.mean(1), 1e-4))) + PINK)
        return (r - b) / max(float(np.median(s)), 1e-4), green

    def _lit(self):
        """land brighter than the sky: only lamps do that at night. None when there is hardly any"""
        if not hasattr(self, '_lamps'):
            self._lamps, land = None, getattr(self.probe, 'land', None)
            if land is not None and land.any() and self.probe.sky.any():
                L = self.shot(temp=0.0, tint_gm=0.0) @ LUM
                on = land & (L > 1.3 * float(np.median(L[self.probe.sky])))
                self._lamps = on if on.mean() > .02 else None
        return self._lamps

    def agreed(self, find):
        """find(real) -> where a slider belongs, in the picture as it is and with the regions at rest. The smaller move when both
        go the same way, else none: what a region did on purpose stays, what it has put right is not put right again"""
        x = find(True)
        if not self.rest or not x:
            return x
        y = find(False)
        return 0.0 if x * y <= 0 else min(x, y, key=abs)

    def seen(self, region, least=.004):
        on = getattr(self.probe, region, None)
        return on is not None and on.mean() > least and on.sum() > 200


def _light(m, keys, lv, out):
    """exposure, contrast, highlights and the dark end; what is found goes into m.p at once, the next one builds on it"""
    lo, hi = lv['sky']

    def put(k, x):
        out[k] = m.p[k] = round(float(x), 2) + 0.0
    sky, obj = m.seen('sky'), m.seen('obj')

    def exposure(real):
        if 'object' in lv:                                  # deep sky: the object leads, as far as the sky stays dark
            # down only a little: a burnt core is the work of the highlights, the faint parts must not go with it
            x = _solve(lambda v: m.level('obj', 90, real, exposure=v), lv['object'], -.3, 1.2) if obj else 0.0
            return min(x, max(_solve(lambda v: m.level('sky', 50, real, exposure=v), lv['lift'], -1, 1.2), 0.0)) if sky else x
        if not sky or abs(m.level('sky', 50, real, exposure=0.0) / lv['mid'] - 1) < .15:
            return 0.0
        return _solve(lambda v: m.level('sky', 50, real, exposure=v), lv['mid'], -2, 3)
    if 'exposure' in keys:
        put('exposure', m.agreed(exposure))
    if 'contrast' in keys and obj and 'object' in lv:       # turns on the level of the sky: lifts the object only
        put('contrast', m.agreed(lambda real: _solve(lambda v: m.level('obj', 90, real, contrast=v), lv['object'], 0, .3)))
    dark = 'blacks' if 'blacks' in keys else 'shadows' if 'shadows' in keys else None
    if dark and sky and m.level('sky') > hi * 1.03:         # right is deeper black for one, brighter for the other
        s = 1 if dark == 'blacks' else -1
        put(dark, m.agreed(lambda real: s * _solve(lambda v: -m.level('sky', 50, real, **{dark: s * v}), -hi, 0, .6)))
    if 'highlights' in keys and obj and m.level('obj', 99.5) > lv['top']:           # burnt or not is a matter of the real picture
        both = 'whites' in keys                             # then the highlights go no further than the owner's own edits did (-.43)
        put('highlights', _solve(lambda v: m.level('obj', 99.5, highlights=v), lv['top'], -.45 if both else -.6, 0))
        if both and m.level('obj', 99.5) > lv['top'] * 1.01:                       # and the white point takes the rest
            put('whites', _solve(lambda v: m.level('obj', 99.5, whites=v), lv['top'], -.5, 0))


def _grey(m, warm, green, out, sign=1, span=.8):
    """the two colour sliders that make the empty sky grey. warm: more of it = redder (sign 1); green: more of it = pinker;
    span: how far the first may go"""
    if not m.seen('sky') or any(max(abs(x) for x in m.cast(real)) < GREY for real in ((True, False) if m.rest else (True,))):
        return

    def put(k, x):
        out[k] = m.p[k] = round(float(x), 2) + 0.0
    for _ in range(2):
        if green:
            put(green, m.agreed(lambda real: _solve(lambda v: -m.cast(real, **{green: v})[1], 0.0, -.9, .9, .003)))
        put(warm, sign * m.agreed(lambda real: _solve(lambda v: m.cast(real, **{warm: sign * v})[0], 0.0, -span, span, .003)))


def _grey_sky(m, out):
    """With land in the picture the colour of the air is taken off the sky alone: balancing the whole picture against a green sky
    turned the hills pink (the owner, 2026-12-24: "Sao tiền cảnh bị hồng tím thế kia?")"""
    def cast(v):
        x = m.shot(bg_sat=-v)[m.probe.sky]
        r, g, b = (float(c) for c in np.median(x, 0))
        return max(abs(r - b), abs(g - (r + b) / 2)) / max((r + g + b) / 3, 1e-4)
    if m.seen('sky') and cast(0.) >= GREY:
        out['bg_sat'] = m.p['bg_sat'] = round(-_solve(lambda v: -cast(v), -GREY, 0, 1, .002), 2) + 0.0


def _sky(m, stage, keys, lv, out, alone):
    """the empty sky: into its range, grey, quiet"""
    lo, hi = lv['sky']
    k, rise = ('bg_dark', -1) if stage == 'finish' else ('sky_ev', 1)
    if not m.seen('sky'):
        return
    s = m.level('sky')
    if not lo * .97 <= s <= hi * 1.03:
        out[k] = m.p[k] = round(rise * _solve(lambda v: m.level('sky', **{k: rise * v}), lo if s < lo else hi, -1, 1), 2) + 0.0
    if alone:
        _grey_sky(m, out)
    elif 'cool' in keys:
        _grey(m, 'cool', None, out, sign=-1, span=2.0)
    if 'bg_smooth' in keys and m.probe.noise is not None:
        n = m.probe.noise({**out, 'bg_smooth': 0.0})
        out['bg_smooth'] = round(float(np.clip(1 - QUIET / max(n, 1e-6), 0, .8)), 2)


def _land(m, keys, lv, out):
    """At night the land is darker than the sky, far hills most of all: it is brightened only where its shape has gone to black, and
    never so far that the hills on the skyline melt into the sky"""
    sky = m.level('sky') if m.seen('sky') else lv['mid']
    s, want = m.level('land'), None
    if s < lv['land'] * .95:
        want = lv['land']
    elif s > sky:
        want = .9 * sky
    if want is not None:
        x = _solve(lambda v: m.level('land', ground_ev=v), want, -.7, 1.2)
        if x > 0 and m.seen('ridge', .001) and m.seen('over', .001):
            x = min(x, max(_solve(lambda v: m.level('ridge', ground_ev=v), RIDGE * m.level('over'), 0, 1.2), 0.0))
        out['ground_ev'] = m.p['ground_ev'] = round(x, 2) + 0.0
    if 'ground_highlights' in keys and m.level('land', 97) > lv['bright']:          # lit fog; lamps themselves are burnt for good
        out['ground_highlights'] = round(_solve(lambda v: m.level('land', 97, ground_highlights=v), lv['bright'], -.4, 0), 2) + 0.0


def group(prev, stage, name, params, defaults, keys=None, cut=None):
    """prev: the preview object of the page; params: what it renders now; defaults: the values of this group's sliders at rest;
    keys: the sliders in sight (others stay); cut: the crop [left, top, right, bottom]. -> {slider: value} for all of the group"""
    keys = [k for k in GROUPS[stage][name] if keys is None or k in keys]
    out = {k: float(defaults[k]) for k in keys}
    lv, kind = KEPT if stage == 'finish' and params.get('keep_light') else LEVELS[stage], PROBES[stage]
    params = {k: x for k, x in params.items() if k not in curves.KEYS}     # a curve is the user's own, and may turn the picture round
    m = _Meter(kind(prev, params, cut), {**params, **out}, kind.REGION if name in ('light', 'colour', 'whole') else {})
    alone = 'bg_sat' in out and m.seen('land', .02)
    if 'bg_sat' in out and not alone:                       # no land: the whole picture is balanced, that slider stays where it is
        del out['bg_sat']
        m.p['bg_sat'] = params.get('bg_sat', 0.0)
    if name in ('light', 'whole'):
        _light(m, keys, lv, out)
    if alone and name == 'whole':
        _grey_sky(m, out)
    elif name in ('colour', 'whole'):
        _grey(m, 'temp', 'tint_gm', out)
    if name == 'balance':
        _grey(m, 'sky_temp', 'sky_tint', out)
    if name == 'sky':
        _sky(m, stage, keys, lv, out, alone)
    if name == 'land' and m.seen('land'):
        _land(m, keys, lv, out)
    return out
