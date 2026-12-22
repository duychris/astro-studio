"""Milky Way above a landscape, edited region by region (stage 'mw_layers').

With every slider at its default the picture is the clean linear file under ONE curve, the same for sky, land and all three
channels: nothing is denoised, tinted or brought out. That is the neutral start the owner asked for (like the file Sequator
writes); taste belongs to the sliders. Each region has its own: Milky Way, Ha, sky, stars, land.

Everything a slider does is a smooth map worked out at WORK px wide: a gain, or a little light added. The full picture is
multiplied by the same maps, enlarged, so the preview and the export agree and the detail of the file is never redrawn."""
import cv2
import numpy as np

from . import components, nightscape
from .milkyway import PEDESTAL, WORK, _fit, _g, _gm, _sm, galactic_latitude, trees

SOFT, WHITE = .6, 60.           # the curve: arcsinh, the sky lands near 34/255, light 60 times the sky is white
DEFAULTS = {
    'mw': 0.0, 'mw_detail': 0.0, 'mw_sat': 0.0,                                  # Milky Way
    'ha_gain': 0.0, 'ha_hue': 0.0,                                               # hydrogen
    'sky_ev': 0.0, 'cool': 0.0, 'bg_sat': 0.0, 'haze': 0.0, 'bg_smooth': 0.0,    # the sky around it
    'stars': 1.0, 'small_stars': 1.0, 'star_sat': 0.0,
    'ground_ev': 0.0, 'ground_shadows': 0.0, 'ground_highlights': 0.0, 'ground_temp': 0.0, 'ground_sat': 0.0,
    'exposure': 0.0, 'contrast': 0.0, 'highlights': 0.0, 'blacks': 0.0, 'temp': 0.0, 'tint_gm': 0.0, 'saturation': 0.0,
}
REGIONS = ('mw', 'ha', 'sky', 'stars', 'land')
# colour by range of hue, after Siril's Color Saturation (its ranges, measured on a colour chart: 346-20, 20-60, 60-200,
# 170-200, 200-280, 280-346 degrees; here 60-170, so that no hue lies in two). Siril cuts hard at a range's edge and at the
# background threshold, which speckles a noisy sky: here both fade.
HUES = {'red': (346, 20), 'orange': (20, 60), 'green': (60, 170), 'cyan': (170, 200), 'blue': (200, 280), 'purple': (280, 346)}
HUE_SLIDERS = ('mw_sat', 'bg_sat', 'ground_sat')                                 # each also as <name>_<hue>
DEFAULTS |= {f'{k}_{h}': 0.0 for k in HUE_SLIDERS for h in HUES}
DEFAULTS |= {'mw_guard': 0.0, 'ground_guard': 0.0}                               # colour is added only above the background


def _snug(m, L, r):
    """the mask drawn onto the edges of the picture itself (guided filter), so a slider leaves no rim along the ridge"""
    box = lambda x: cv2.blur(x, (2 * r + 1,) * 2, borderType=cv2.BORDER_REFLECT)  # noqa: E731
    mg, mp = box(L), box(m)
    a = (box(L * m) - mg * mp) / (box(L * L) - mg * mg + 2e-3)
    q = box(a) * L + box(mp - a * mg)
    far = cv2.erode((m > .5).astype(np.uint8), np.ones((2 * r + 1,) * 2, np.uint8)) > 0
    deep = cv2.erode((m <= .5).astype(np.uint8), np.ones((2 * r + 1,) * 2, np.uint8)) > 0
    return np.where(far, 1, np.where(deep, 0, _sm(q, .3, .7))).astype(np.float32)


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


def prepare(rgb, starless, mask, sol=None, flat=False, log=lambda *_: None, work=WORK):
    """Linear picture, the same without stars, sky mask, plate solution or None -> the maps no slider changes."""
    fh, fw = mask.shape
    W = min(work, fw)
    H = int(round(W * fh / fw))
    u = W / WORK
    a, sl, m = (_fit(x, W, H) for x in (rgb, starless, mask))
    a, sl = a - PEDESTAL, sl - PEDESTAL
    if (m > .99).sum() < 2000:
        raise RuntimeError('không thấy phần trời nào đủ rộng trong ảnh')
    m = m * (1 - trees(sl, m, u)[0])
    raw = np.maximum(sl.mean(2), 1e-6).astype(np.float32)
    s0 = float(np.median(raw[m > .99]))
    S = _snug(m, np.log(np.maximum(_g(raw, u) / s0, .02)), max(3, int(36 * u)))
    sky = S > .99

    # the band: around the galactic plane when the stars were recognised, else where the sky is brighter
    if sol is not None:
        near = 1 - _sm(np.abs(galactic_latitude(sol, W, H)), 11, 24)
    else:
        wide = _gm(raw, S, 45 * u) / np.maximum(_gm(raw, S, 260 * u), 1e-6)        # against the glow it stands in
        near = _sm(wide, *np.percentile(wide[sky], [55, 85]))
    # town light over the horizon is not the band
    up = cv2.distanceTransform((S > .5).astype(np.uint8), cv2.DIST_L2, 5)
    if (S < .5).any():
        near = near * _sm(up / H, .01, .12 if sol is not None else .25)
    near = (near * S).astype(np.float32)
    away = S * (1 - near) + .02 * S
    if ((away > .9) & sky).sum() > 2000:        # sky off the band; where that is mostly town light, the whole sky is nearer to it
        s0 = min(s0, float(np.median(raw[(away > .9) & sky])))
    around = np.maximum(_gm(raw, away, 170 * u), .2 * s0)                         # the sky the band lies on
    D = np.maximum(_gm(raw, S, 2.5 * u), .05 * s0)
    band = near * _sm(_gm(raw, S, 45 * u) / around, .97, 1.14)                    # one piece, with the lanes inside it
    alone = _gm(raw, S * (1 - band) + .02 * S, 60 * u)

    # hydrogen: red beyond the colour of the light around it. The land is filled with sky, or its lamps would count
    pick = sl[sky & (raw < np.percentile(raw[sky], 40))]
    fill = pick[np.random.default_rng(2).integers(0, len(pick), (H, W))]
    k = S[..., None]
    x = (sl * k + fill * (1 - k)).astype(np.float32)
    ref = components.reference(x + np.maximum(a - sl, 0) * k, x, lambda *_: None)
    ha, _ = components.split(x, ref, local=True, scale=u)
    ha = _g(ha, 1.2 * u) * cv2.erode((S > .99).astype(np.float32), np.ones((max(3, int(40 * u)),) * 2, np.uint8))
    # a cloud of hydrogen adds light; the rim of a dark cloud only changes colour
    ha = ha * _sm(_gm(raw, S, 4 * u) / np.maximum(_gm(raw, S, 45 * u), .2 * s0), 1.02, 1.10)
    # hydrogen shines in blue-green too, so its light is pink; starlight reddened by dust lacks blue most of all
    dr, dg, db = (_gm(sl[..., i], S, 4 * u) - _gm(sl[..., i], S, 45 * u) for i in range(3))
    ha = ha * _sm((db - dg) / np.maximum(dr - dg, .005 * s0), -.42, -.15)
    ha = ha * (1 - _sm(_gm(raw, S, 12 * u) / s0, 3, 6))                          # no: cloud lit by a town
    if (S < .5).any():
        ha = ha * _sm(up / H, .02, .10)
    ha = np.maximum(ha - .01 * s0, 0).astype(np.float32)
    found = float((ha > .06 * s0).sum()) / max(int(sky.sum()), 1)
    log(f'   mức trời {s0:.4f}; {"dải Ngân Hà theo định vị sao" if sol is not None else "dải Ngân Hà theo độ sáng"}; '
        f'khí hydro (Ha) phủ {100 * found:.3f} % bầu trời')
    lum = np.maximum(a.mean(2), 0).astype(np.float32)
    return {'W': W, 'H': H, 'u': u, 'a': a, 'sl': sl, 'S': S, 's0': s0, 'near': near, 'band': band, 'around': around, 'D': D,
            'alone': alone, 'ha': ha, 'has_ha': found > 1e-5, 'C': _chroma(sl, raw, 5 * u), 'Ca': _chroma(a, lum, 3 * u),
            'Lg': np.maximum(_g(lum, 2 * u), .02 * s0),
            'white': float(np.clip(np.percentile(_g(lum, 2 * u), 99.9) / s0, 12, WHITE))}


def _maps(c, p):
    """-> sky gain, light added to the sky before it, land gain, light added to the land; None where nothing changes"""
    S, u, s0 = c['S'], c['u'], c['s0']
    G = add = GL = addL = None
    mul = lambda g, x: x if g is None else g * x  # noqa: E731
    if p['mw']:                                    # a power of the brightness against the sky around: it never reaches black
        e = 2. * p['mw'] if p['mw'] > 0 else p['mw']
        G = mul(G, np.clip(c['D'] / c['around'], .3, 12) ** (e * c['near']))
    if p['mw_detail']:
        G = mul(G, np.clip(c['D'] / np.maximum(_gm(c['D'], S, 24 * u), .05 * s0), .4, 2.5) ** (1.6 * p['mw_detail'] * c['near']))
    bg = S * (1 - c['band'])
    if p['sky_ev']:
        # light of the sky taken off or put on, under the band too: no mask to see, and the band keeps its own light
        r, k = np.clip(c['D'] / c['around'], .3, 12), 2. ** p['sky_ev']
        G = mul(G, np.maximum((r - 1 + k) / r, .6 * k) ** S)
    if p['haze']:
        G = mul(G, np.clip(c['alone'] / s0, 1, 50) ** (-p['haze'] * S))
    if G is not None:
        G = G[..., None]
    if p['cool']:
        v = p['cool'] * bg[..., None]
        G = mul(G, 1 + v * np.array([-.10, 0, .14], np.float32))
    D, off = c['D'] / c['around'], (S > .99) & (c['band'] < .02)
    kb = _saturation(p, 'mw_sat', c['C'], D * s0, _above(D, off, p['mw_guard']) if p['mw_guard'] else None)
    kg = _saturation(p, 'bg_sat', c['C'], D * s0)
    if kb is not None or kg is not None:
        add = c['C'] * ((0. if kb is None else kb) * c['band'] + (0. if kg is None else kg) * bg)[..., None].astype(np.float32)
    if p['ha_gain'] or p['ha_hue']:
        d = c['ha'][..., None] * (components.gain(p['ha_gain'], 6.) * components.ha_colour(p['ha_hue']) - components.H_ALPHA)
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
    return G, add, GL, addL, bg


def curve(x, s0, white=WHITE):
    return np.arcsinh(np.maximum(x, 0) * (SOFT / s0)) / np.arcsinh(SOFT * white)


def develop(c, params, full=None, view='final'):
    """Sliders -> picture in [0, 1], at working size, or at full size when full = (picture, starless).
    view: 'final', or a name of REGIONS: that region as it is, the rest of the picture dark"""
    p = {**DEFAULTS, **{k: v for k, v in params.items() if v is not None}}
    a, sl, u = c['a'], c['sl'], c['u']
    fit = lambda x: x  # noqa: E731
    if full is not None:
        fh, fw = full[0].shape[:2]
        a, sl, u = full[0] - PEDESTAL, full[1] - PEDESTAL, c['u'] * fw / c['W']

        def fit(x):
            return x if x is None or x.shape[:2] == (1, 1) else cv2.resize(x.astype(np.float32), (fw, fh), interpolation=cv2.INTER_LINEAR)
    G, add, GL, addL, bg = _maps(c, p)
    three = lambda x: x if x is None or x.ndim == 3 else x[..., None]  # noqa: E731
    G, add, GL, addL = (three(fit(x)) for x in (G, add, GL, addL))
    S = fit(c['S'])[..., None]
    st = a - sl
    sky = sl
    if p['bg_smooth']:
        sky = sky + (_g(sl, 5 * u) - sl) * (p['bg_smooth'] * fit(bg))[..., None]
    sky = sky if add is None else sky + add
    sky = sky if G is None else sky * G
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
    y = curve((sky * S + land * (1 - S)) * 2. ** p['exposure'], c['s0'], c['white']).astype(np.float32)
    y = nightscape.grade(np.minimum(y, 1), p)
    if view in REGIONS:
        w = {'mw': c['band'], 'ha': np.clip(c['ha'] / (.12 * c['s0']), 0, 1), 'sky': bg, 'land': 1 - c['S'],
             'stars': _sm(np.maximum(c['a'] - c['sl'], 0).mean(2) / c['s0'], .3, 1.) * c['S']}[view]
        y = y * (.18 + .82 * fit(w.astype(np.float32))[..., None])
    return y


def finish(rgb, starless, mask, sol, params, log=lambda *_: None, flat=False):
    y = develop(prepare(rgb, starless, mask, sol, flat, log), params, (rgb, starless))
    # a smooth sky shows steps in an 8-bit JPEG: half a level of noise hides them
    return np.clip(y + (np.random.default_rng(1).random(y.shape, np.float32) - .5) / 255, 0, 1)
