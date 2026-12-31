"""Milky Way above a landscape, edited region by region (stage 'mw_layers').

With every slider at its default the picture is the clean linear file under ONE curve, the same for sky, land and all three
channels: nothing is denoised, tinted or brought out. That is the neutral start the owner asked for (like the file Sequator
writes); taste belongs to the sliders. Each region has its own: Milky Way, Ha, sky, stars, land.

Everything a slider does is a smooth map worked out at WORK px wide: a gain, or a little light added. The full picture is
multiplied by the same maps, enlarged, so the preview and the export agree and the detail of the file is never redrawn."""
from pathlib import Path

import cv2
import numpy as np

from . import components, curves, hydrogen, nightscape, skyplates, tone
from .milkyway import PEDESTAL, WORK, _fit, _g, _gm, _sm, galactic_latitude, trees
from .strips import strips

SOFT, WHITE = .6, 60.           # the curve: arcsinh, the sky lands near 34/255, light 60 times the sky is white
DEFAULTS = {
    'mw': 0.0, 'mw_detail': 0.0, 'mw_sat': 0.0,                                  # Milky Way
    'ha_gain': 0.0, 'ha_hue': 0.0,                                               # hydrogen
    'sky_ev': 0.0, 'cool': 0.0, 'bg_sat': 0.0, 'haze': 0.0, 'bg_smooth': 0.0,    # the sky around it
    'stars': 1.0, 'small_stars': 1.0, 'star_sat': 0.0, 'star_fringe': 0.0,
    'ground_ev': 0.0, 'ground_shadows': 0.0, 'ground_highlights': 0.0, 'ground_temp': 0.0, 'ground_sat': 0.0,
    'exposure': 0.0, 'contrast': 0.0, 'highlights': 0.0, 'shadows': 0.0, 'whites': 0.0, 'blacks': 0.0, 'temp': 0.0, 'tint_gm': 0.0, 'saturation': 0.0,
    'dehaze': 0.0,
}
REGIONS = ('mw', 'ha', 'sky', 'stars', 'land')
# colour by range of hue, after Siril's Color Saturation (its ranges, measured on a colour chart: 346-20, 20-60, 60-200,
# 170-200, 200-280, 280-346 degrees; here 60-170, so that no hue lies in two). Siril cuts hard at a range's edge and at the
# background threshold, which speckles a noisy sky: here both fade.
BAND_COLOUR = 9.                       # times its own colour, the saturation slider of the Milky Way at the far right
RAISED_MOST = 4.        # times its own colour, at most, that comes with the light the Milky Way slider adds
COLD, BAND_FULL = .25, .6      # share of the colour the blue side of the band gets; how much colour, against its light, it takes at most
SIZES = (6, 14, 34, 80)                 # px at WORK wide: grain, knots, lanes, star clouds; the rest is the glow, and a town's haze is as wide: it gets less
BAND_LIGHT = (.7, 1.2, 2.0, 2.5, 1.9)   # how far the Milky Way slider raises each of them, finest first
BAND_RELIEF = ((.5, .05), (1.3, .12), (1.5, .2), (.8, .3))                       # detail slider: (how far, where it bends over)
HUES = {'red': (346, 20), 'orange': (20, 60), 'green': (60, 170), 'cyan': (170, 200), 'blue': (200, 280), 'purple': (280, 346)}
HUE_SLIDERS = ('mw_sat', 'bg_sat', 'ground_sat')                                 # each also as <name>_<hue>
DEFAULTS |= {f'{k}_{h}': 0.0 for k in HUE_SLIDERS for h in HUES}
DEFAULTS |= {'mw_guard': 0.0, 'ground_guard': 0.0}                               # colour is added only above the background
# no sliders: which region the Milky Way sliders reach. mw_seen, projects made since 2026-12-31: it follows the light in the picture
# (skyplates.light_of_band) instead of being one wide soft stripe. mask_*: what the user painted on a region, see repaint(); file in the project folder
# local_tone, projects made since 2027-01-01: 'highlights' and 'shadows' go by the light around a point, see tone.night
CHOICES = {'mw_seen': 0.0, 'mask_mw': '', 'mask_ha': '', 'local_tone': 0.0}
DEFAULTS |= CHOICES
SPANS = {'mw_span': 0.0, 'ha_span': 0.0}                                         # how much a region holds: -1 = only its brightest parts, dust and faint light leave first; +1 = faint light too
DEFAULTS |= SPANS
MELT = 1.7                             # how far paint fades out beside itself, against half its own width
RED, VEIL = (1, .16, .12), .6          # a region is shown in this colour, as finishing.mask_view does
DEFAULTS |= {'bge': 0.0, 'bge_amount': 1.0}                                      # background extraction: a switch (0 or 1), and how much of it


def _snug(m, L, r):
    """the mask drawn onto the edges of the picture itself (guided filter), so a slider leaves no rim along the ridge"""
    box = lambda x: cv2.blur(x, (2 * r + 1,) * 2, borderType=cv2.BORDER_REFLECT)  # noqa: E731
    mg, mp = box(L), box(m)
    a = (box(L * m) - mg * mp) / (box(L * L) - mg * mg + 2e-3)
    q = box(a) * L + box(mp - a * mg)
    far = cv2.erode((m > .5).astype(np.uint8), np.ones((2 * r + 1,) * 2, np.uint8)) > 0
    deep = cv2.erode((m <= .5).astype(np.uint8), np.ones((2 * r + 1,) * 2, np.uint8)) > 0
    return np.where(far, 1, np.where(deep, 0, _sm(q, .3, .7))).astype(np.float32)


def _share(raw, line, S, tree, u):
    """How much of the light at each point comes from the sky, near the skyline. Land smeared by a tracking mount, leaves
    and soft ridges are sky and land mixed: given to one side whole, the light of the other is multiplied with it and shows
    as a rim. Worked out from the sky above and the land below; the sliders then each take their own part, and the edge runs
    evenly from one to the other whatever they are set to. line: sky mask as drawn; S: that mask on the edges, used where
    haze leaves no difference to go by, and away from the skyline."""
    H, W = raw.shape
    row = (line > .5).sum(0)
    if row.min() >= H - 2 or row.max() <= 2:
        return S
    if ((line > .5) != (np.arange(H)[:, None] < row[None])).mean() > .01:          # a round or cut-out panorama: sky is not simply on top
        return S
    y = np.arange(H)[:, None]
    up = (row[None] - y).astype(np.float32)                                      # rows above the line; below it negative
    L = _g(raw, .8 * u)
    R = max(4, int(.03 * H))
    k = np.ones((4 * R + 1, 2 * R + 1), np.uint8)                                # deep enough to get under the smear
    soft = _g(raw, 5 * u)
    lo = cv2.erode(np.where(up < 0, soft, 1e9).astype(np.float32), k)            # the land without the sky mixed into it
    has = (lo < 1e8).astype(np.float32)
    lo = _gm(np.where(has > 0, lo, 0).astype(np.float32), has, .5 * R)
    above = ((up > .02 * H) & (up < .12 * H) & (tree < .1)).astype(np.float32)
    hi = _gm(np.where(above > 0, soft, 0).astype(np.float32), above, 1.2 * R)
    hi = np.maximum(hi, 1e-6)
    al = np.clip((L - 1.04 * lo) / np.maximum(hi - 1.04 * lo, .05 * hi), 0, 1)
    # going up from the line only more sky, going down only less: a dark cloud is not land, a lamp under the ridge not sky
    bar = np.ones((1, max(3, int(14 * u) | 1)), np.uint8)                        # what a star left behind must not draw a streak
    a1 = np.maximum.accumulate(cv2.morphologyEx(np.where(up >= 0, al, 0).astype(np.float32), cv2.MORPH_OPEN, bar)[::-1], 0)[::-1]
    a2 = np.minimum.accumulate(cv2.morphologyEx(np.where(up < 0, al, 1).astype(np.float32), cv2.MORPH_CLOSE, bar), 0)
    al = _g(np.where(up >= 0, np.maximum(a1, al), np.minimum(a2, al)).astype(np.float32), .8 * u)
    s = np.where(al > .995, 1, np.clip(al * hi / np.maximum(L, 1e-6), 0, 1))
    sure = _sm(1 - lo / hi, .12, .35).astype(np.float32)
    sure = np.minimum(sure, _g(cv2.erode(sure, np.ones((1, 4 * R + 1), np.uint8)), 1.5 * R))      # no step where haze begins
    s = s * sure + _sm(up / H, -.035, .025) * (1 - sure)                          # haze: no edge to find, a wide fade
    near = np.where(up >= 0, 1 - _sm(up / H, .05, .08), 1 - _sm(-up / H, .035, .06))
    q = s * near + S * (1 - near)
    return np.where(q > .998, 1, np.where(q < .002, 0, q)).astype(np.float32)


def _chroma(x, L, s):
    return _g(x - L[..., None], s)


def hue_weight(H, name, soft=8.):
    """1 inside the range, 0 outside, fading over soft degrees to each side; the ranges add up to 1 at every hue"""
    lo, hi = HUES[name]
    half = ((hi - lo) % 360) / 2
    d = np.abs((H - lo - half + 180) % 360 - 180)
    return np.clip((half + soft - d) / (2 * soft), 0, 1)


def _hue(C, L):
    x = np.maximum(C + L[..., None], 1e-6).astype(np.float32)
    return cv2.cvtColor(x / x.max(), cv2.COLOR_RGB2HSV)[..., 0]


def _above(r, on, g):
    """Siril's background factor: where the light r stands over the background. on: where that background is. Full slider:
    from 3 sigma up, as Siril's threshold is the median and some sigma"""
    v = r[on] if on.sum() > 500 else r.ravel()
    md = float(np.median(v))
    s = max(1.4826 * float(np.median(np.abs(v - md))), .01 * md)
    return 1 - min(1., 4 * g) * (1 - _sm(r, md + (3 * g - 1) * s, md + (3 * g + 1) * s))


def _band_saturation(p, C, L, keep=None):
    """_saturation() of the Milky Way. Its own light is a thin layer over the light of the sky, so its colour stays weak at the
    2.5 times of the other regions (the owner, 2026-12-24: "Tăng thêm sức mạnh cho slider saturation của phần ngân hà"):
    up to BAND_COLOUR times here. The first half of the slider stays gentle, close to what it was. One colour works on top
    of all colours, so its slider at the far left is grey whatever the other says."""
    up = lambda v: 1.5 * v + (BAND_COLOUR - 2.5) * v ** 3 if v > 0 else v  # noqa: E731
    if not any(p[k] for k in ('mw_sat', *(f'mw_sat_{h}' for h in HUES))):
        return None
    k = np.float32(1 + up(p['mw_sat']))
    if any(p[f'mw_sat_{h}'] for h in HUES):
        H = _hue(C, L)
        k = k * np.maximum(1 + sum(up(p[f'mw_sat_{h}']) * hue_weight(H, h) for h in HUES if p[f'mw_sat_{h}']), 0)
    k = np.clip(k, 0, 1.5 * BAND_COLOUR) - 1
    return k if keep is None else np.where(k > 0, k * keep, k)


def _saturation(p, key, C, L, keep=None):
    """-> how much of its own colour to add at each point (0 = as it is, -1 = grey), None when no slider is set"""
    up = lambda v: v * (1.5 if v > 0 else 1)  # noqa: E731
    k = up(p[key]) if p[key] else None
    if any(p[f'{key}_{h}'] for h in HUES):
        H = _hue(C, L)
        k = (k or 0.) + sum(up(p[f'{key}_{h}']) * hue_weight(H, h) for h in HUES if p[f'{key}_{h}'])
    if k is None:
        return None
    k = np.maximum(k, -1.)
    return k if keep is None else np.where(k > 0, k * keep, k)                   # taking colour away needs no guard


BAND_TINT = .25             # how far the colour of the band itself may lie from that of the sky, in log


def _front_colour(v, out, clear, sky):
    """out, the log light in front of the Milky Way on tiles, with a colour that can be: what is seen is that light and the band's
    together, so the two colours differ by no more than the band's share of the light times BAND_TINT. Where no tile of plain
    sky is near, the fitted surface knows nothing of this and may run away in one channel."""
    z = np.log(np.maximum(v, 1e-9))
    L, lum = out.mean(2, keepdims=True), z.mean(2, keepdims=True)
    k = clear.astype(np.float32)
    even = lambda x, r: _g((x * k[..., None]).astype(np.float32), r) / np.maximum(_g(k, r), 1e-3)[..., None]  # noqa: E731
    seen = even(z - lum, 2.)
    room = BAND_TINT * np.clip(1 - np.exp(L - lum), 0, .8) + .01
    c = out - L
    fix = (np.clip(c, seen - room, seen + room) - c) * (clear & ~sky)[..., None]
    return (out + even(fix, 2.) * k[..., None]).astype(np.float32)


def sky_surface(sl, S, near, st, grid=64):
    """The light of the sky itself, without the Milky Way: town light, air glow, dark corners. -> surface h x w x 3, the colour
    and brightness of the cleanest fifth of the sky, which the rest is brought down to, the tiles that are sky, and
    how much every tile looks like sky by its stars; None = too little sky to tell.
    Fitted in log on tiles of sky off the band: cubic, and a wide correction where there are tiles. st: the light of the stars; the
    fit starts from the tiles richest in them, and those that do not go with it are dropped (land nobody painted, cloud lit by a
    lamp). Across the band and the land it never leaves the range of the sky seen.
    Its colour is held to what is seen under the band, see _front_colour: over a corner the band covers the fit guessed 30 % too
    little red, which came back as a red cloud of "Milky Way" (D4, 2026-12-24)."""
    H, W = S.shape
    t = max(4, W // grid)
    gh, gw = H // t, W // t
    tile = lambda x: x[:gh * t, :gw * t].reshape(gh, t, gw, t, -1).transpose(0, 2, 1, 3, 4).reshape(gh, gw, t * t, -1)  # noqa: E731
    v = np.median(tile(sl), 2)
    w = (tile(S).min(2)[..., 0] > .99) * (1 - tile(near).mean(2)[..., 0]) * (v.min(2) > 0)
    on = w > .5
    if on.sum() < 60:
        return None
    y, x = np.mgrid[0:gh, 0:gw]
    X, Y = (x + .5) / gw * 2 - 1, (y + .5) / gh * 2 - 1
    T = np.stack([X ** i * Y ** j for i in range(4) for j in range(4 - i)], -1)
    A, z = T[on], np.log(v[on])
    stiff = .01 * np.sqrt(len(z)) * np.eye(A.shape[1])[1:]                        # no wild terms where no tile holds them
    has = (tile(st).max(2)[..., 0] > .15 * v.mean(2)).astype(np.float32)          # is there a star in it
    rich = cv2.erode(cv2.blur(has, (5, 5), borderType=cv2.BORDER_REFLECT), np.ones((3, 3), np.uint8))
    need = max(.6 * float(np.percentile(rich[on], 90)), 1e-3)
    lum, wt = z.mean(1), (rich[on] >= need).astype(np.float64)
    if wt.sum() < 40:                                                            # hardly a star anywhere: nothing to choose by
        wt[:], rich[:] = 1, need
    seed = wt > 0
    for _ in range(15):                                                          # which tiles are sky
        k = np.sqrt(w[on] * wt)[:, None]
        r = lum - A @ np.linalg.lstsq(np.r_[A * k, stiff], np.r_[lum * k[:, 0], np.zeros(len(stiff))], rcond=None)[0]
        s = max(1.4826 * float(np.median(np.abs(r[seed]))), .01)
        wt = seed / (1 + (r / (2 * s)) ** 2) ** 2
    good = np.abs(r) < 4 * s
    wt = good / (1 + (r / (2 * s)) ** 2) ** 2
    k = np.sqrt(w[on] * wt)[:, None]
    co = np.linalg.lstsq(np.r_[A * k, stiff], np.r_[z * k, np.zeros((len(stiff), 3))], rcond=None)[0]
    full, kk = np.zeros((gh, gw, 3), np.float32), np.zeros((gh, gw), np.float32)
    full[on], kk[on] = z - A @ co, (k[:, 0] ** 2) * good
    n, d = _g(full * kk[..., None], .1 * gw), _g(kk, .1 * gw)
    out = T @ co + n / (d + .1 * d.max())[..., None]
    out = np.clip(out, *(np.percentile(z[good], q, axis=0) + e for q, e in ((.5, -.1), (99.5, .1)))).astype(np.float32)
    L, sky = out.mean(2), np.zeros((gh, gw), bool)
    sky[on] = good
    out = _front_colour(v, out, (tile(S).min(2)[..., 0] > .99) & (v.min(2) > 0) & (sky | ~on), sky)
    level = np.exp(np.median(out[sky & (L <= np.percentile(L[sky], 20))], 0)).astype(np.float32)
    return np.exp(cv2.resize(_g(out, 1.), (W, H), interpolation=cv2.INTER_CUBIC)), level, sky, np.clip(rich / need, 0, 1)


def _band(sl, S, near, lat, model, u):
    """Where the Milky Way is, drawn by its own light: what stands over the surface of the sky, in the channel that shows it best
    (seen through dust it is red and hardly brighter). Dark lanes between bright parts belong to it. The stars' positions only tell
    where to look, with a wide fade: they never draw an edge, or the band would be a straight stripe."""
    H, W = S.shape
    B, _, seen, starry = model
    e = (np.stack([_gm(sl[..., i], S, 8 * u) for i in range(3)], 2) / B - 1).max(2).astype(np.float32)
    off = e[(near < .1) & (cv2.resize(seen.astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST) > 0)]      # plain sky, not a hill
    md = float(np.median(off)) if off.size > 500 else 0.
    sd = 1.4826 * float(np.median(np.abs(off - md))) if off.size > 500 else .02
    f = max(1, int(6 * u))
    e = cv2.resize(np.where(S > .5, np.clip(e - md, -.5, 3), 0).astype(np.float32), (W // f, H // f), interpolation=cv2.INTER_AREA)
    disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * max(1, int(r * u / f)) + 1,) * 2)  # noqa: E731
    e = cv2.morphologyEx(e, cv2.MORPH_OPEN, disc(16), borderType=cv2.BORDER_REFLECT)                              # a star's halo is not the band
    small = lambda x: cv2.resize(x.astype(np.float32), e.shape[::-1], interpolation=cv2.INTER_AREA)  # noqa: E731
    look = small(near if lat is None else S * (1 - _sm(np.abs(lat), 12, 32)) * near ** .25)
    look = look * _sm(_g(cv2.resize(starry.astype(np.float32), e.shape[::-1], interpolation=cv2.INTER_LINEAR), 20 * u / f), .3, .8)
    e = e * (look > .02)
    fill = _g(cv2.morphologyEx(e, cv2.MORPH_CLOSE, disc(110), borderType=cv2.BORDER_REFLECT), 45 * u / f)         # over the dark lanes
    if lat is not None:                          # the great rift is wide: near the plane light is carried over it from further away
        far = _g(cv2.morphologyEx(e, cv2.MORPH_CLOSE, disc(330), borderType=cv2.BORDER_REFLECT), 60 * u / f)
        fill = np.maximum(fill, far * (1 - _sm(small(np.abs(lat)), 4, 18)))
    e = np.maximum(_g(e, 18 * u / f), .85 * fill)
    core = e[look > .9]
    top = float(np.percentile(core, 95)) if core.size > 50 else 5 * sd
    m = _g((look * _sm(e, .5 * sd, max(5 * sd, .6 * top))).astype(np.float32), 16 * u / f)
    return np.clip(cv2.resize(m, (W, H), interpolation=cv2.INTER_CUBIC) * S, 0, 1).astype(np.float32)


def _feather(band, S, up, u):
    """The mask melting into the sky around it, over more than half the width of the band, so no slider shows where it ends (the owner
    asked for it twice as soft as the first try, 2026-12-24; much wider and it is the whole sky, no longer the Milky Way).
    It sees sky only, and the edge towards the land stays where it is."""
    on = (band > .5).astype(np.uint8)
    half = float(cv2.distanceTransform(on, cv2.DIST_L2, 5).max()) if on.any() and not on.all() else 0.
    soft = float(np.clip(.95 * half, 90 * u, 210 * u))
    b = _gm(band, S, soft) * S
    # so wide a blur drains the band where it is narrow, and that is the core: the sliders reached it with .37 of their strength and
    # the wide pale end with all of it. Measured against the band nearby, the middle is whole everywhere and only the outside fades
    b = b / np.hypot(_gm(b, band * S + 1e-4, soft), .14 * max(float(b.max()), 1e-3))
    if (S < .5).any():
        # low down only the band itself: dark cloud lies there, and the slider would colour it blue and purple
        b = b * _sm(up / len(S), 0, .04) * (1 - (1 - _sm(up / len(S), 0, .1)) * (1 - _sm(_gm(band, S, .5 * soft), .05, .5)))
    return np.clip(b, 0, 1).astype(np.float32)


def _melt(band, S, up, u):
    """A band measured point by point -> the mask the sliders use: star clouds whole, the lanes between them in part, and all round it a
    wide fade, so no slider shows where it ends (see _feather). The edge towards the land stays where it is."""
    H, W = S.shape
    f = max(1, int(6 * u))
    r = max(1, int(50 * u / f))
    e = cv2.resize(band, (max(1, W // f), max(1, H // f)), interpolation=cv2.INTER_AREA)
    e = cv2.morphologyEx(e, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2), borderType=cv2.BORDER_REFLECT)
    around = np.clip(cv2.resize(_g(e, 55 * u / f), (W, H), interpolation=cv2.INTER_CUBIC), 0, 1)
    b = 1 - (1 - band) * (1 - .6 * around)
    if (S < .5).any():
        b = b * _sm(up / H, 0, .04) * (1 - (1 - _sm(up / H, 0, .1)) * (1 - _sm(_gm(band, S, 60 * u), .05, .5)))
    return np.clip(b * S, 0, 1).astype(np.float32)


def painted(e, size, u):
    """What the user painted on a region, uint8: 255 = put in, 0 = taken out, about 128 = as the app has it. -> (how much of the region
    of the app is kept, how much is put in), both 0-1. Paint is hard and does all it says; the soft edge is made here and lies beside it,
    as wide as the paint is: a dab gets a narrow one, half a sky a wide one. So the edge is never painted, and never worn by painting twice."""
    def reach(on):
        if not on.any():
            return np.zeros(on.shape, np.float32)
        deep = cv2.distanceTransform(cv2.copyMakeBorder(on.astype(np.uint8), 1, 1, 1, 1, cv2.BORDER_REPLICATE), cv2.DIST_L2, 5)[1:-1, 1:-1]
        n, lab = cv2.connectedComponents(on.astype(np.uint8))
        most = np.zeros(n, np.float32)
        np.maximum.at(most, lab.ravel(), np.minimum(deep, 1e5).ravel())
        away, who = cv2.distanceTransformWithLabels((~on).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        width = np.zeros(int(who.max()) + 1, np.float32)
        width[who[on]] = np.clip(MELT * most[lab[on]], 12 * u, 220 * u)
        width = cv2.blur(width[who], (2 * max(1, int(8 * u)) + 1,) * 2)
        return (1 - _sm(away / np.maximum(width, 1e-3), 0, 1)).astype(np.float32)
    f = min(1., 900 / max(size))                                                  # the edge is soft: found on a small copy, quick enough to follow the hand
    u = u * f
    e = cv2.resize(e, (max(1, round(size[0] * f)), max(1, round(size[1] * f))), interpolation=cv2.INTER_NEAREST)
    out, put = (reach(x) for x in (e < 64, e > 191))
    out, put = out / (1.0001 - out), put / (1.0001 - put)                         # beside each other they share the ground between them
    n = 1 + out + put
    back = lambda x: np.clip(cv2.resize(_g(x.astype(np.float32), 2 * u), size, interpolation=cv2.INTER_LINEAR), 0, 1)  # noqa: E731
    return back(1 / n), back(put / n)


def repaint(m, S, e, u):
    """region m (0-1) as the user painted it: see painted(). S: how much of every point is sky, it holds no more than that"""
    keep, put = painted(e, m.shape[1::-1], u)
    return (m * keep + S * put).astype(np.float32)


def load_masks(root, p, log=lambda *_: None):
    """-> {'mw': uint8, 'ha': uint8}, what the user painted on the regions named in p; None = nothing"""
    out = {}
    for k in ('mw', 'ha'):
        name = Path(str(p.get(f'mask_{k}') or '')).name
        if name and root:
            f = Path(root) / name
            m = cv2.imdecode(np.fromfile(str(f), np.uint8), cv2.IMREAD_GRAYSCALE) if f.is_file() else None
            if m is None:
                log(f'   ! mất tệp vùng đã sửa {name}, dùng vùng app tìm')
            else:
                out[k] = m
    return out or None


def spanned(c, q, mw, ha):
    """the regions of q drawn in or let out: see SPANS. c: the maps as prepare() made them. Every step is a little more or less of
    the last one: nothing jumps, and at 0 nothing changes"""
    S, out = c['S'], {}
    if mw:                                       # all of it is soft: worked out on a small copy, quick enough to follow the hand
        f = min(1., 700 / max(S.shape))
        less = lambda x: cv2.resize(x.astype(np.float32), (max(1, round(c['W'] * f)), max(1, round(c['H'] * f))), interpolation=cv2.INTER_AREA)  # noqa: E731
        back = lambda x: cv2.resize(x, (c['W'], c['H']), interpolation=cv2.INTER_LINEAR)  # noqa: E731
        raw, sky, u = less(np.maximum(c.get('bare', c['sl']).mean(2), 1e-6)), less(S), c['u'] * f
        if mw < 0:                               # its light over the sky it lies on: lanes and the faint rim have least
            where = less(np.clip(q['where'], 0, 1))
            light = np.maximum(_gm(raw, sky, 30 * u) / np.maximum(less(q['alone']), 1e-6) - 1, 0) * where          # wide: or haze by the skyline comes out in holes
            k = _g(components.brightest(light, where > .05, -.97 * mw, .7), 14 * u)                                  # the edge melts as that of the region itself does
            k = back((1 - min(-mw / .2, 1) * (1 - k)).astype(np.float32))
            new = {n: q[n] * k for n in ('band', 'where', 'reach') if n in q}
        else:                                    # its own rim and lanes fill up first, then all that lies near the plane
            wide = np.maximum(c['band'], .9 * c['near']) if 'reach' not in q else c['band']
            k = wide * _sm(wide, 1 - mw, 1.5 - mw) * _sm(mw, 0, .12) * S
            new, had = {}, {}
            for n in ('band', 'where', 'reach'):
                if n in q:                       # 'band' and 'reach' are often the same map
                    had.setdefault(id(q[n]), np.maximum(cv2.pow(np.clip(q[n], 0, 1).astype(np.float32), 1 - .7 * mw), k))
                    new[n] = had[id(q[n])]
        out = {n: x.astype(np.float32) for n, x in new.items()}
        out['alone'] = back(_gm(raw, sky * (1 - less(out['where'])) + .02 * sky, 60 * u).astype(np.float32))
    if ha:
        full = .12 * c['s0']
        out['ha'] = x = components.span(c['ha'], c['ha_more'], ha, full, c['u'])
        if ha > 0:                               # nearly all of its light is in already: what is faint counts for more. 'ha_lit': the light there is
            f = min(1., 1000 / max(x.shape))
            v = c['u'] * f
            thin = _g(cv2.resize(x, None, fx=f, fy=f, interpolation=cv2.INTER_AREA), 6 * v) / full
            r = max(1, int(60 * v))              # by the brightest light around: a cloud is raised as a whole, its rim stays as soft as it is
            thin = _g(cv2.dilate(thin, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)), 40 * v)
            out['ha_lit'], lift = x, 1 + (np.clip(thin, .1, 1) ** (-.8 * ha) - 1) * _sm(thin, .06, .2)           # not the last traces, nor specks of a star cloud where no nebula is known
            if 'ha_drawn' in c:
                lift = 1 + (lift - 1) * cv2.resize(c['ha_drawn'], lift.shape[::-1], interpolation=cv2.INTER_AREA)
            out['ha'] = (x * cv2.resize(lift.astype(np.float32), x.shape[::-1], interpolation=cv2.INTER_LINEAR)).astype(np.float32)
    return out


def masked(c, p):
    """the maps with the regions this project wants: see CHOICES. p['masks']: from load_masks()"""
    if 'as' in c:
        return c                                                                  # chosen already
    want = bool(p.get('mw_seen')) and bool(c.get('lit')), p.get('mask_mw') or '', p.get('mask_ha') or '', float(p.get('mw_span') or 0), float(p.get('ha_span') or 0)
    if want == (False, '', '', 0, 0):
        return c
    if c.get('chosen', (None,))[0] == want:
        return c['chosen'][1]
    q = {**{k: v for k, v in c.items() if k not in ('lev', 'chosen', 'lit')}, 'as': want}
    if want[0]:
        q.update(c['lit'])
    if want[3] or want[4]:
        q.update(spanned(c, q, *want[3:]))
    got, S, u = p.get('masks') or {}, c['S'], c['u']
    if want[1] and got.get('mw') is not None:
        keep, put = painted(got['mw'], (c['W'], c['H']), u)
        for k in ('band', 'where', 'reach'):
            q[k] = (q.get(k, c['near']) * keep + S * put).astype(np.float32)
        q['alone'] = _gm(np.maximum(c.get('bare', c['sl']).mean(2), 1e-6).astype(np.float32), S * (1 - q['where']) + .02 * S, 60 * u)
    if want[2] and got.get('ha') is not None:         # put in: all the red light there is, without asking whether it is hydrogen
        keep, put = painted(got['ha'], (c['W'], c['H']), u)
        q.update({n: (q[n] * keep + np.maximum(q[n], c['ha_all']) * put).astype(np.float32) for n in ('ha', 'ha_lit') if n in q})
        q['ha_on'] = (put * S).astype(np.float32)
    c['chosen'] = want, q
    return q


def region(c, name):
    """0-1: what the sliders of a region reach"""
    if name == 'mw':
        return c['band']
    if name == 'ha':
        return np.maximum(np.clip(c['ha'] / (.12 * c['s0']), 0, 1), c.get('ha_on', 0)).astype(np.float32)
    if name == 'stars':
        return (_sm(np.maximum(c['a'] - c['sl'], 0).mean(2) / c['s0'], .3, 1.) * c['S']).astype(np.float32)
    return (1 - c['S'] if name == 'land' else c['S'] * (1 - c['band'])).astype(np.float32)


def prepare(rgb, starless, mask, sol=None, flat=False, log=lambda *_: None, work=WORK, own=False, through=False, plates=False, seen=False):
    """Linear picture, the same without stars, sky mask, plate solution or None -> the maps no slider changes.
    own: the mask is what the user painted, taken as it is; no trees or skyline are looked for.
    through: the mask is measured point by point (seethrough.py): branches are in it, nothing is drawn onto edges any more
    plates: projects made since 2026-12-29, the band and the hydrogen are helped by what is known of the sky (skyplates.py, hydrogen.py)
    seen: also work out the band as this picture shows it, for masked()"""
    fh, fw = mask.shape
    W = min(work, fw)
    H = int(round(W * fh / fw))
    u = W / WORK
    a, sl, m = (_fit(x, W, H) for x in (rgb, starless, mask))
    a, sl = a - PEDESTAL, sl - PEDESTAL
    if (m > .99).sum() < 2000:
        raise RuntimeError('không thấy phần trời nào đủ rộng trong ảnh')
    line, tree = m, np.zeros_like(m) if own else trees(sl, m, u)[0]
    m = m * (1 - tree)
    if (m > .99).sum() < 2000:
        raise RuntimeError('không thấy phần trời nào đủ rộng trong ảnh')
    shown, stars = sl, np.maximum(a - sl, 0)
    raw = np.maximum(sl.mean(2), 1e-6).astype(np.float32)
    s0 = float(np.median(raw[m > .99]))
    if own and m.min() > .99:
        S = np.ones_like(m)                                                       # no land kept: all of it is sky
    elif through:
        S = m.astype(np.float32)
        # the sky is measured as it is behind the branches, not dimmed by them, or a slider would treat it differently beside each one
        sl = np.where(S[..., None] < 1, sl / np.maximum(S, .2)[..., None], sl).astype(np.float32)
        raw = np.maximum(sl.mean(2), 1e-6).astype(np.float32)
    else:
        S = _snug(m, np.log(np.maximum(_g(raw, u) / s0, .02)), max(3, int(36 * u)))
        S = _share(raw, line, S, tree, u)
    sky = S > .99
    if sky.sum() < 2000:
        raise RuntimeError('không thấy phần trời nào đủ rộng trong ảnh')

    # the band: around the galactic plane when the stars were recognised, else where the sky is brighter
    if sol is not None:
        near = 1 - _sm(np.abs(galactic_latitude(sol, W, H)), 11, 24)
    else:
        wide = _gm(raw, S, 45 * u) / np.maximum(_gm(raw, S, 260 * u), 1e-6)        # against the glow it stands in
        near = _sm(wide, *np.percentile(wide[sky], [55, 85]))
    # town light over the horizon is not the band
    ground = S < .5
    if through:                                  # a tree before the band is no horizon: the band goes on behind it
        ground = cv2.morphologyEx(ground.astype(np.uint8), cv2.MORPH_OPEN, np.ones((max(3, int(40 * u)),) * 2, np.uint8)) > 0
    up = cv2.distanceTransform((~ground).astype(np.uint8), cv2.DIST_L2, 5)
    if ground.any():
        near = near * _sm(up / H, .01, .12 if sol is not None else .25)
    near = (near * S).astype(np.float32)
    pure = S * _sm(S, .9, .99) + 1e-3 * S                                         # no land mixed in: it would pull the sky's level down
    away = pure * (1 - near) + .02 * pure
    if ((away > .9) & sky).sum() > 2000:        # sky off the band; where that is mostly town light, the whole sky is nearer to it
        s0 = min(s0, float(np.median(raw[(away > .9) & sky])))
    around = np.maximum(_gm(raw, away, 170 * u), .2 * s0)                         # the sky the band lies on
    D = np.maximum(_gm(raw, S, 2.5 * u), .05 * s0)
    model = sky_surface(sl, S, near, stars.mean(2)) if own else None                             # older projects keep the mask they were edited with
    if model is not None:                        # a glow over half the frame is neither the band nor the sky around it: see _band
        around = np.maximum(model[0].mean(2), .2 * s0)
        r = _gm(raw, S, 8 * u) / around
        near = (near * _sm(r, .4, .7) * (1 - _sm(r, 3.5, 5))).astype(np.float32)   # a mountain or a lamp in front of it
        band = _band(sl, S, near, None if sol is None else galactic_latitude(sol, W, H), model, u)
    else:
        band = near * _sm(_gm(raw, S, 45 * u) / around, .97, 1.14)                # one piece, with the lanes inside it
        if sol is not None and ('lat' in sol or own):
            band = np.maximum(band, .75 * near)      # a panorama shows the whole arch: its faint stretches belong to it too
    gal = skyplates.of_solution(sol, W, H) if plates and own and sol is not None else None
    told = None if gal is None else skyplates.band(gal, S)
    if told is not None:                         # its known shape, dark lanes and faint stretches with it
        r = _gm(raw, S, 8 * u) / around
        band = np.clip(_g(told, 16 * u) * S * _sm(r, .4, .7) * (1 - _sm(r, 3.5, 5)), 0, 1).astype(np.float32)       # a mountain or a lamp in front of it
    where = band                                                                  # what is measured off the band goes by this, the sliders by 'band'
    if own:
        band = _feather(band, S, up, u)
    alone = _gm(raw, S * (1 - where) + .02 * S, 60 * u)
    lit = skyplates.light_of_band(sl, gal, S) if seen and told is not None else None
    if lit is not None:
        w = np.clip(lit[0] * _sm(r, .4, .7) * (1 - _sm(r, 3.5, 5)), 0, 1).astype(np.float32)
        b = _melt(w, S, up, u)
        lit = {'band': b, 'where': w, 'reach': b, 'alone': _gm(raw, S * (1 - w) + .02 * S, 60 * u)}

    # hydrogen: red beyond the colour of the light around it. The land is filled with sky, or its lamps would count
    pick = sl[sky & (raw <= np.percentile(raw[sky], 40))]
    fill = pick[np.random.default_rng(2).integers(0, len(pick), (H, W))]
    k = S[..., None]
    x = (sl * k + fill * (1 - k)).astype(np.float32)
    ref = components.reference(x + stars * k, x, lambda *_: None)
    ha, _ = components.split(x, ref, local=True, scale=u)
    more = _g(ha, 3 * u)
    ha = _g(ha, 1.2 * u)
    red = np.maximum(ha * S - .01 * s0, 0).astype(np.float32)                     # all of it, for a region the user paints: masked()
    ha = ha * cv2.erode((~ground if through else S > .99).astype(np.float32), np.ones((max(3, int(40 * u)),) * 2, np.uint8)) * (S if through else 1)
    # a cloud of hydrogen adds light; the rim of a dark cloud only changes colour
    ha = ha * _sm(_gm(raw, S, 4 * u) / np.maximum(_gm(raw, S, 45 * u), .2 * s0), 1.02, 1.10)
    # hydrogen shines in blue-green too, so its light is pink; starlight reddened by dust lacks blue most of all
    dr, dg, db = (_gm(sl[..., i], S, 4 * u) - _gm(sl[..., i], S, 45 * u) for i in range(3))
    pink = _sm((db - dg) / np.maximum(dr - dg, .005 * s0), -.42, -.15)
    ha = ha * pink
    town = 1 - _sm(_gm(raw, S, 12 * u) / s0, 3, 6)                               # no: cloud lit by a town
    ha = ha * town
    known = None if gal is None else hydrogen.guide(sl, lambda a, b: cv2.resize(gal, (a, b), interpolation=cv2.INTER_AREA), 1 - S)
    drawn = {}
    if known is not None:                        # where hydrogen is known to lie the red light needs less proof; all of it is still the picture's own
        big = lambda x: cv2.resize(x, (W, H), interpolation=cv2.INTER_LINEAR)  # noqa: E731
        ha = np.maximum(big(known['ha']) * _sm(S, .9, .99) + .01 * s0 * _sm(big(known['sure']), 0, .5), ha)
        more = np.maximum(more * pink, big(known['most']))
        pink, drawn = 1, {'ha_drawn': big(known['drawn'])}
        log(f'   Ha theo hình tinh vân đã vẽ: ảnh khớp {100 * known["trust"]:.0f} %')
    if ground.any():
        ha = ha * _sm(up / H, .02, .10)
        more = more * _sm(up / H, .06, .25)                                      # haze and cloud low in the sky are red as well
    ha = np.maximum(ha - .01 * s0, 0).astype(np.float32)
    # what 'ha_span' lets in: pink light around the clouds that were found, never that of the Milky Way at large
    none = (ha < .03 * s0).astype(np.uint8)
    far = 99 if none.all() else cv2.distanceTransform(none, cv2.DIST_L2, 5) / u
    more = np.maximum(np.maximum(more * pink * town * (1 - _sm(far, 15, 60)) * _sm(S, .9, .99) - .01 * s0, 0), ha).astype(np.float32)
    found = float((ha > .06 * s0).sum()) / max(int(sky.sum()), 1)
    log(f'   mức trời {s0:.4f}; {"dải Ngân Hà theo định vị sao" if sol is not None else "dải Ngân Hà theo độ sáng"}; '
        f'khí hydro (Ha) phủ {100 * found:.3f} % bầu trời')
    lum = np.maximum(a.mean(2), 0).astype(np.float32)
    return {**({'bare': sl} if through else {}), 'W': W, 'H': H, 'u': u, 'a': a, 'sl': shown, 'S': S, 'through': through, 's0': s0, 'sky0': s0, 'away': away, 'model': model, 'near': near, 'band': band, 'where': where, 'around': around, 'D': D,
            'layers': _layers(D, around, S, u) if own else (),
            'lit': lit, 'alone': alone, 'ha': ha, 'ha_all': red, 'ha_more': more, **drawn, 'has_ha': found > 1e-5, 'C': _chroma(sl, raw, 5 * u), 'Ca': _chroma(a, lum, 3 * u),
            'Lg': np.maximum(_g(lum, 2 * u), .02 * s0),
            'white': float(np.clip(np.percentile(_g(lum, 2 * u), 99.9) / s0, 12, WHITE))}


def levelled(c, k):
    """Background extraction: the same maps for a sky whose own light is brought down to that of its cleanest part, and in 'off'
    what was added to the starless picture for it (mostly less than 0). k: 0-1, how much of it. The Milky Way, the stars and the
    land keep their light. What is darker than the sky behind it (land nobody painted) is scaled instead, so it never goes black.
    'glow': the surface of an older project, looked for only when it is asked for; False = too little sky, nothing is done"""
    if not k:
        return c
    if c.get('lev', (None,))[0] == k:
        return c['lev'][1]
    whole = c.get('bare', c['sl'])               # the sky as it is behind the branches: see prepare
    if not c['model'] and 'glow' not in c:
        c['glow'] = sky_surface(whole, c['S'], c['near'], np.maximum(c['a'] - c['sl'], 0).mean(2)) or False
    model = c['model'] or c['glow']
    if not model:
        return c
    (B, level, *_), S, u, sl = model, c['S'], c['u'], whole
    seen = np.stack([_gm(sl[..., i], S, 2.5 * u) for i in range(3)], 2)
    off = (k * (level - B) * np.clip(seen / B, 0, 1)).astype(np.float32)
    new, back = sl + off, (B + k * (level - B)).astype(np.float32)
    raw = np.maximum(new.mean(2), 1e-6).astype(np.float32)
    free = raw[(c['away'] > .9) & (S > .99)]
    s0 = float(np.median(free)) if free.size > 2000 else float(back.mean())
    around, D = np.maximum(back.mean(2), .2 * s0), np.maximum(_gm(raw, S, 2.5 * u), .05 * s0)
    q = {**c, 'off': off, 'sky0': s0, 'D': D, 'C': _chroma(new, raw, 5 * u), 'around': around,
         'alone': _gm(raw, S * (1 - c['where']) + .02 * S, 60 * u)}
    if c['model']:
        q['model'] = (back, *model[1:])
    if c['layers']:
        q['layers'] = _layers(D, around, S, u)
    q.pop('lev', None)
    c['lev'] = (k, q)
    return q


def _layers(D, around, S, u):
    """log of the light against the sky in front of the band, taken apart by size: what is finer than each of SIZES and coarser
    than the one before it, and last the glow that is left. They add up to the whole."""
    x = np.log(np.clip(D / around, .3, 12)).astype(np.float32)
    out = []
    for r in SIZES:
        y = _gm(x, S, r * u)
        out.append(x - y)
        x = y
    return (*out, x)


def _glow(c, v):
    """Milky Way slider -> gain, in logarithms. The glow of the band is raised most and its grain least, so it comes forward as one
    soft light: one power for all of it made hard-edged patches out of the dust (the owner: 'nothing smooth in it', 2026-12-24).
    The lanes sink half as far as the light rises, and the brightest part bends over instead of burning out."""
    t = sum(k * x for k, x in zip(BAND_LIGHT, c['layers']))
    t = v * (1 + .5 * v) * np.where(t > 0, t, .4 * t)                            # gentle at first, far at the end
    return np.where(t > 0, t / (1 + np.maximum(t, 0) / 3), t) * c.get('reach', c['near'])


def _relief(c, v):
    """Detail slider -> gain, in logarithms. Every size bends over at its own limit: a faint lane shows, a hard edge is not driven
    harder and gets no rim; the finest size, where the grain is, takes the smallest part."""
    t = sum(k * m * np.tanh(x / m) for (k, m), x in zip(BAND_RELIEF, c['layers']))
    return v * t * c.get('reach', c['near'])


def _band_colour(d, r, L, p):
    """Colour the saturation slider adds to the Milky Way, held to what good pictures of it show (19 awarded ones measured, docs/
    nghien-cuu/milkyway-tien-canh.md): one run from cool grey to cream, 21 % saturation in the core, no colour where there is no light.
    d: colour to add; r: light against the sky in front; L: light. The blue side only follows when its own slider asks for it."""
    d = d * _sm(r, .92, 1.06)[..., None]
    size = np.sqrt((d * d).sum(2)) + 1e-9
    cold = _sm((d[..., 2] - d[..., 0]) / size, -.2, .7)
    asked = min(max(p['mw_sat_blue'], p['mw_sat_cyan'], p['mw_sat_purple'], 0.), 1.)
    m = size / np.maximum(L, 1e-6)
    return (d * ((1 - (1 - COLD) * (1 - asked) * cold) / np.sqrt(1 + (m / BAND_FULL) ** 2))[..., None]).astype(np.float32)


def _raised_colour(D, lift):
    """How much of the band's own colour comes with the light the Milky Way slider adds (see _maps). D: light against the sky in
    front of the band; lift: the share of the raised light that the slider put there"""
    return np.minimum(lift / np.maximum(D - 1, .02), RAISED_MOST) * _sm(D, 1., 1.06)


def _maps(c, p):
    """-> sky gain, light added to the sky before it, land gain, light added to the land; None where nothing changes"""
    S, u, s0, sky0 = c['S'], c['u'], c['s0'], c.get('sky0', c['s0'])             # sky0: the level of the sky once its background is taken off
    G = add = GL = addL = None
    mul = lambda g, x: x if g is None else g * x  # noqa: E731
    if c['layers'] and (p['mw'] > 0 or p['mw_detail']):
        t = 0.
        if p['mw'] > 0:
            t = t + _glow(c, p['mw'])
        if p['mw_detail']:
            t = t + _relief(c, p['mw_detail'])
        G = mul(G, np.exp(t).astype(np.float32))
    if p['mw'] and not (c['layers'] and p['mw'] > 0):                                    # a power of the brightness against the sky around: it never reaches black
        e = 2. * p['mw'] if p['mw'] > 0 else p['mw']
        G = mul(G, np.clip(c['D'] / c['around'], .3, 12) ** (e * c.get('reach', c['near'])))
    if p['mw_detail'] and not c['layers']:
        G = mul(G, np.clip(c['D'] / np.maximum(_gm(c['D'], S, 24 * u), .05 * sky0), .4, 2.5) ** (1.6 * p['mw_detail'] * c.get('reach', c['near'])))
    # where the mask is measured point by point develop() shares the light out itself: the sky behind a branch gets the whole
    # change. Weakened there once more, every edge kept a line of the old brightness
    full = np.ones_like(S) if c.get('through') else S
    bg = full * (1 - c['band'])
    if p['sky_ev']:
        # light of the sky taken off or put on, under the band too: no mask to see, and the band keeps its own light
        r, k = np.clip(c['D'] / c['around'], .3, 12), 2. ** p['sky_ev']
        G = mul(G, np.maximum((r - 1 + k) / r, .6 * k) ** full)
    if p['haze']:
        G = mul(G, np.clip(c['alone'] / sky0, 1, 50) ** (-p['haze'] * full))
    if G is not None:
        G = G[..., None]
    if p['cool']:
        v = p['cool'] * bg[..., None]
        G = mul(G, 1 + v * np.array([-.10, 0, .14], np.float32))
    D, off = c['D'] / c['around'], (S > .99) & (c['where'] < .02)
    Cb = c['C']
    if c['model']:                                 # the band's own light: more colour must not tint the sky in front of it too
        front = c['model'][0]                      # a lane darker than that sky lacks light, it has no colour of its own: taking all
        Cb = c['C'] - (front - front.mean(2, keepdims=True)) * np.minimum(D, 1)[..., None]   # of the sky off it left the opposite one, blue
    kb = _band_saturation(p, Cb, D * sky0, _above(D, off, p['mw_guard']) if p['mw_guard'] else None)
    kg = _saturation(p, 'bg_sat', c['C'], D * sky0)
    lift = 0.
    if p.get('own_band') and c['model'] and p['mw'] > 0:
        # what the slider adds is light of the band alone. The gain also raises the grey sky in front of it, two thirds of the light in
        # the core of a D600 picture: brighter and no more coloured, so it looked washed out (the owner: "khiến màu nhạt đi nhiều")
        lift = np.maximum(1 - np.exp(-_glow(c, p['mw'])), 0) * (1 + (0. if kb is None else np.minimum(kb, 0)))
    if kb is not None or kg is not None or p.get('own_band') and np.any(lift):
        add = c['C'] * ((0. if kb is None else kb if Cb is c['C'] else np.minimum(kb, 0)) * c['band'] + (0. if kg is None else kg) * bg)[..., None].astype(np.float32)
        if kb is not None and Cb is not c['C'] or np.any(lift):
            more = np.maximum(0. if kb is None else kb, 0) + _raised_colour(D, lift)
            add = add + _band_colour(Cb * more[..., None], D, D * sky0, p) * c['band'][..., None]
        if np.any(lift):
            add = add - ((front - front.mean(2, keepdims=True)) * (np.minimum(D, 1) * lift * c['band'])[..., None]).astype(np.float32)
    if kg is not None and c['model'] and np.min(kg) < 0:    # the light in front of the band is the same sky: grey beside it and
        v = (front - front.mean(2, keepdims=True)) * np.minimum(D, 1)[..., None]            # green over it is no grey sky
        add = add + (v * (np.minimum(kg, 0) * c['band'])[..., None]).astype(np.float32)
    if p['ha_gain'] or p['ha_hue']:
        g = components.gain(p['ha_gain'], 6.)
        x = c['ha'] if g >= 1 else np.minimum(c['ha'], c.get('ha_lit', c['ha']))                                      # no more is taken away than there is
        d = x[..., None] * (g * components.ha_colour(p['ha_hue']) - components.H_ALPHA)
        add = d if add is None else add + d
    r = c['Lg'] / s0
    if p['ground_ev']:
        GL = mul(GL, np.full_like(S, 2. ** p['ground_ev']))
    if p['ground_shadows']:
        GL = mul(GL, 2. ** (2.5 * p['ground_shadows'] * np.exp(-r / .6)))
    if p['ground_highlights']:
        GL = mul(GL, np.clip(r / 2, 1, 5) ** (.7 * p['ground_highlights']))
    if GL is not None:
        GL = GL[..., None]
    if p['ground_temp']:
        GL = mul(GL, np.array([1 + .35 * p['ground_temp'], 1, 1 - .35 * p['ground_temp']], np.float32)[None, None])
    kl = _saturation(p, 'ground_sat', c['Ca'], c['Lg'], _above(c['Lg'], S < .01, p['ground_guard']) if p['ground_guard'] else None)
    if kl is not None:
        addL = c['Ca'] * np.asarray(kl, np.float32)[..., None] if np.ndim(kl) else c['Ca'] * kl
    return G, add, GL, addL, S * (1 - c['band'])


def curve(x, s0, white=WHITE):
    return np.arcsinh(np.maximum(x, 0) * (SOFT / s0)) / np.arcsinh(SOFT * white)


def srgb(x, unit=1.):
    """linear light -> screen, the sRGB standard on every channel: colours, shadows and lights are shown as they are in the
    file, nothing pressed down or brought out. unit: see shown_as_shot"""
    def draw(x):
        x = np.clip(x * np.float32(unit), 0, 1)
        return np.where(x <= .0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055).astype(np.float32)
    return strips(draw, x)


def curve_colour(x, s0, white=WHITE):
    """curve() on the brightness only: the three channels keep their proportions. curve() pulls each one towards grey by
    itself, which costs 20 to 30 % of the colour. What would leave the range fades to white, in its own hue"""
    s0, white = float(s0), float(white)          # plain numbers: a numpy one would turn the picture into float64, twice as slow
    x = np.maximum(x, 0).astype(np.float32, copy=False)
    lum = .25 * x[..., 0] + .5 * x[..., 1] + .25 * x[..., 2]
    g = np.minimum(curve(lum, s0, white), 1)
    y = x * (g / np.maximum(lum, 1e-3 * s0))[..., None]
    hot = np.nonzero(np.maximum(np.maximum(y[..., 0], y[..., 1]), y[..., 2]) > 1)
    if len(hot[0]):
        v, q = y[hot], g[hot][:, None]
        y[hot] = q + (v - q) * (1 - q) / np.maximum(v.max(-1, keepdims=True) - q, 1e-6)
    return y


def develop(c, params, full=None, view='final'):
    """Sliders -> picture in [0, 1], at working size, or at full size when full = (picture, starless).
    view: 'final', or a name of REGIONS: the picture with that region laid over it in red"""
    p = {**DEFAULTS, **{k: v for k, v in params.items() if v is not None}}
    c = masked(c, p)
    a, sl, u = c['a'], c['sl'], c['u']
    fit = lambda x: x  # noqa: E731
    if full is not None:
        fh, fw = full[0].shape[:2]
        a, sl, u = full[0] - PEDESTAL, full[1] - PEDESTAL, c['u'] * fw / c['W']

        def fit(x):
            return x if x is None or x.shape[:2] == (1, 1) else cv2.resize(x.astype(np.float32), (fw, fh), interpolation=cv2.INTER_LINEAR)
    q = levelled(c, float(np.clip(p['bge_amount'], 0, 1))) if p['bge'] else c
    G, add, GL, addL, bg = _maps(q, p)
    off = fit(q.get('off'))
    three = lambda x: x if x is None or x.ndim == 3 else x[..., None]  # noqa: E731
    G, add, GL, addL = (three(fit(x)) for x in (G, add, GL, addL))
    S = (fit(c['S']) if full is None or len(full) < 3 else full[2])[..., None]          # branches are thinner than the working size shows
    share = S
    if c.get('through') and any(x is not None for x in (G, add, GL, addL, off)):
        # half a point of dark branch, half of sky: nearly all of its light is the sky's. Shared out by area, a slider that lifts
        # the shadows of the land lifted that light as well and drew a bright line around every branch and ridge
        lum = _g(np.maximum(sl.mean(2), 0).astype(np.float32), .7 * u)
        share = np.clip(S[..., 0] * fit(c['D']) / np.maximum(lum, 1e-3 * c['s0']), 0, 1)[..., None]
        share = np.where(S > .995, S, np.where(S < .005, S, share)).astype(np.float32)
        off = off if off is None else off * (S / np.maximum(share, 1e-3))
        add = add if add is None else add * (S / np.maximum(share, 1e-3))              # these are light, not a share of it
        addL = addL if addL is None else addL * ((1 - S) / np.maximum(1 - share, 1e-3))
    st = a - sl
    sky = sl
    if p['bg_smooth']:
        sky = sky + (_g(sl, 5 * u) - sl) * (p['bg_smooth'] * fit(bg))[..., None]
    sky = sky if off is None else sky + off
    sky = sky if add is None else sky + add
    sky = sky if G is None else sky * G
    st = tone.defringe(st, p['star_fringe'])
    if p['small_stars'] != 1 or p['star_sat'] or p['stars'] != 1:
        q = np.maximum(st, 0).mean(2)
        g = p['stars']
        if p['small_stars'] != 1:                  # by the peak of each star, so a star fades as a whole
            r = max(3, int(round(7 * u)) | 1)
            pk = _g(cv2.dilate(q, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r))), 1.2 * max(u, .5))
            big = _sm(np.log(pk / c['s0'] + 1e-6), np.log(1.2), np.log(8.))
            g = (g * (p['small_stars'] + (1 - p['small_stars']) * big))[..., None]
        if p['star_sat']:
            hue = _g(st, 1.5 * u) - _g(st.mean(2), 1.5 * u)[..., None]
            st = st + hue * p['star_sat']
        st = st * g
    sky = sky + st
    land = a if addL is None else a + addL
    land = land if GL is None else land * GL
    x = (sky * share + land * (1 - share)) * 2. ** p['exposure']
    draw = curve_colour if p.get('keep_colour') else curve
    y = srgb(x, p['unit']) if p.get('unit') else draw(x, c['s0'], c['white']).astype(np.float32)
    y = np.minimum(y, 1)
    if p['local_tone'] and (p['highlights'] or p['shadows']):
        y, p = tone.night(y, S, p['highlights'], p['shadows']), {**p, 'highlights': 0.0, 'shadows': 0.0}
    y = curves.apply(nightscape.grade(y, p), p, S)
    if view in REGIONS:
        w = VEIL * fit(region(c, view))[..., None]
        y = (y * (1 - w) + w * np.array(RED, np.float32)).astype(np.float32)
    return y


def finish(rgb, starless, mask, sol, params, log=lambda *_: None, flat=False):
    through = bool(params.get('see_through'))
    y = develop(prepare(rgb, starless, mask, sol, flat, log, own=bool(params.get('unit')), through=through, plates=params.get('plates') or False, seen=bool(params.get('mw_seen'))), params,
                (rgb, starless, mask) if through else (rgb, starless))
    if params.get('unit'):                       # this file is for editing: no grain added to its shadows
        return y
    # a smooth sky shows steps in an 8-bit JPEG: half a level of noise hides them
    return np.clip(y + (np.random.default_rng(1).random(y.shape, np.float32) - .5) / 255, 0, 1)
