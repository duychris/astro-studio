"""Finishing: stretch starless and stars separately, colour, sky tint, recombine (screen).
Port of the script that produced the approved M31 and Orion finals; defaults reproduce it exactly."""
import numpy as np
import cv2

from . import areas, cleanlook, components, curves, tone

DEFAULTS = {
    'neb_k': 60.0,          # starless stretch: k (>= 1) or target median (< 1)
    'star_k': 25.0,         # star-layer stretch, same convention
    'sat': 1.6,             # chroma gain inside the object mask
    'star_scale': 0.85,     # star layer brightness
    'small_keep': 1.0,      # 1 = keep all small stars, 0.3 = fade the small-star carpet to 30 %
    'bg_keep': 0.35,        # chroma kept in the sky (0 = grey)
    'tint': [1.04, 0.97, 1.18],   # luminance-preserving sky tint (R, G, B)
    'mask_blur': 12.0,
    'mask_pow': 1.0,
    'gal_neutral': 0.0,     # galaxies: remove part of the disk's mean colour before boosting
    'chroma_in': 0.0,       # chroma blur inside the mask (galaxies)
    'flatten': True,        # flatten residual sky vignetting
    'lc': 0.0,              # local contrast amount (inside mask)
    'lc_sigma': 25.0,
    'lc_presmooth': 2.0,
    'lc_edge': False,       # guided-filter base = "anti-halo"
    'lc_eps': 1e-3,
    'hdr': 0.0,             # core compression
    'sky_target': 0.0,      # final sky brightness (0 = leave)
    'black_sigma': 2.0,     # black point below the sky median, in noise units (more = keeps dark clouds)
    'faint_smooth': 0.0,    # 0..1, smooth only near-sky signal before the stretch (removes dark specks)
    # --- familiar (Lightroom-style) controls; all 0 = no change, so approved results stay identical
    'exposure': 0.0,        # EV, -2..+2
    'contrast': 0.0,        # -1..+1, S-curve around the sky level
    'highlights': 0.0,      # -1..+1
    'shadows': 0.0,         # -1..+1
    'dehaze': 0.0,          # 0..1, takes off the veil that lies over dark and bright parts alike (tone.py)
    'local_tone': False,    # highlights and shadows by the light around a point, on the picture without its stars (tone.py; projects made since 2026-12-31)
    'whites': 0.0,          # -1..+1, white point
    'blacks': 0.0,          # -1..+1, black point (+ = deeper black)
    'temp': 0.0,            # -1..+1, cool (blue) .. warm (yellow)
    'tint_gm': 0.0,         # -1..+1, green .. magenta
    'vibrance': 0.0,        # -1..+1, boosts muted colours more
    'saturation': 0.0,      # -1..+1, all colours
    'obj_lift': 0.0,        # 0..1, brighten the object against the sky (background separation)
    'bg_dark': 0.0,         # -1..+1, darken (+) or lift (-) the sky only
    'bg_smooth': 0.0,       # 0..1, smooth sky noise outside the object
    'star_reduce': 0.0,     # 0..1, make stars smaller (morphological)
    'star_color': 1.1,      # star colour saturation
    'star_fringe': 0.0,     # 0..1, takes the violet rim of the lens off the stars (tone.defringe)
    'hsl': None,            # {'red': [hue, sat, lum], ...} per hue band, each -1..+1 (nebula colours)
    'obj_faint': 0.0,       # 0..1, how faint a dust still counts as object ('clean' look)
    'obj_edge': 0.0,        # -1..+1, how wide the edge of the object mask fades, a quarter to four times ('clean' look)
    'soft': 0.0,            # 0..1, surface blur of the starless picture: faint texture goes, clear edges stay
    'soft_edge': 0.5,       # 0..1, how faint an edge still counts as one
    'scale': 1.0,           # preview: image size / full size; pixel-sized radii are multiplied by it
    'anchor': None,         # preview: {'med', 'mad'} measured on the full-size starless image
    # --- separate parts (components.py): Ha emission, RGB (other object light); all 0 = no change
    'ha_gain': 0.0,         # -1..+1: -1 removes the Ha, +1 triples it
    'ha_hue': 0.0,          # -1..+1: orange-red .. pink
    'rgb_gain': 0.0,        # -1..+1: dust, reflection nebulae, galaxy disks (-1 removes, +1 doubles)
    'rgb_sat': 0.0,         # -1..+1
    'ha_span': 0.0,         # -1..+1, how much counts as Ha: left, faint light leaves first; right, more of it comes in
    'ha_cut': 1.0,          # > 1: only redder light counts as Ha (when dust or a galaxy core leaks in)
    'ha_local': False,      # galaxies: compare with the colour of the light around, not the stars
    'ha_ref': None,         # preview: components.reference() measured on the full-size pair
    'look': '',             # 'clean' = dark smooth sky, deep colour (cleanlook.py)
    'keep_light': False,    # 'clean' look: halos of bright stars, dust and star clouds are no noise, the sky is not darkened (projects made since 2026-12-31)
    'areas': None,          # single objects with sliders of their own, their masks loaded (areas.load())
    'curve': None,          # drawn by the user, after everything else (curves.py); None = straight
    'tap': None,            # preview: a dict that learns what the picture was before white balance, tone and curve
}


def anchors(sl):
    """Background statistics of the full-size starless image, so a small preview stretches the same way."""
    lum = sl.mean(2)
    med = float(np.median(lum))
    return {'med': med, 'mad': float(np.median(np.abs(lum - med)) * 1.4826)}


def _asinh(x, k, bp):
    y = np.clip((x - bp) / (1 - bp), 0, None)
    return np.arcsinh(k * y) / np.arcsinh(k)


def _solve_k(target, m):
    lo, hi = 1.0, 1e6
    for _ in range(80):
        k = (lo * hi) ** 0.5
        if np.arcsinh(k * m) / np.arcsinh(k) < target:
            lo = k
        else:
            hi = k
    return k


def _curve(x, toe=0.06, gamma=1.15):
    y = np.clip((x - toe) / (1 - toe), 0, 1)
    return y ** gamma


# parameters that only post() reads: moving them never needs the expensive first half
POST_KEYS = {'exposure', 'contrast', 'highlights', 'shadows', 'whites', 'blacks', 'temp', 'tint_gm', 'vibrance',
             'saturation', 'obj_lift', 'bg_dark', 'bg_smooth', 'star_reduce', 'star_color', 'hsl', 'small_keep',
             'star_scale', 'sky_target', 'soft', 'soft_edge', 'curve', 'areas', 'tap', 'dehaze', 'local_tone', 'star_fringe'}


def finish(full, sl, params=None, log=print):
    """full, sl: linear HxWx3 RGB (top-down) float32. Returns (final, starless_stretched) in [0, 1]."""
    return post(finish_core(full, sl, params, log), params, log)


def _levels(p, med, mad):
    """black point, k of the starless stretch, k of the star stretch"""
    neb_k, star_k = float(p['neb_k']), float(p['star_k'])
    bp = med - float(p['black_sigma']) * mad
    m_rel = (med - bp) / (1 - bp)
    return bp, _solve_k(neb_k, m_rel) if neb_k < 1 else neb_k, _solve_k(star_k, m_rel) if star_k < 1 else star_k


def finish_core(full, sl, params=None, log=print):
    p = dict(DEFAULTS)
    p.update(params or {})
    sat = float(p['sat'])
    s = float(p.get('scale') or 1.0)
    sg = lambda v: float(v) * s                                   # pixel radius at this size
    odd = lambda k: max(1, int(round(k * s)) | 1)                 # odd kernel size at this size
    div = max(2, int(round(32 * s)))                              # coarse grid keeps the same cell count
    if p.get('anchor'):
        med, mad = p['anchor']['med'], p['anchor']['mad']
    else:
        lum = sl.mean(2)
        med = np.median(lum)
        mad = np.median(np.abs(lum - med)) * 1.4826
    bp, neb_k, star_k = _levels(p, med, mad)
    if p.get('look') != 'clean':
        log(f'   black point {bp:.5f}, k nebula {neb_k:.0f}, k stars {star_k:.0f}')
    clean = p.get('look') == 'clean'
    if clean:
        an = (p.get('anchor') or {}).get('clean') or cleanlook.measure(full, sl)
    parts = {}
    if components.active(p):
        # after the black point, which stays that of the original image, so the sky does not move
        ref = p.get('ha_ref') or components.reference(full, sl, log)
        full, sl = components.apply(full, sl, p, ref, scale=s, parts=parts)

    if clean:
        out = cleanlook.core(full, sl, p, an, log)
        return {**out, 'w_rgb': parts.get('w_rgb')}

    # --- starless: stretch + curve
    fs = float(p['faint_smooth'])
    if fs > 0:
        sl_s = cv2.GaussianBlur(sl, (0, 0), sg(3.0))
        w = fs / (1 + (np.maximum(sl_s.mean(2) - med, 0) / (12 * mad + 1e-12)) ** 2)
        sl = sl + (sl_s - sl) * w[..., None].astype(np.float32)
    neb = _asinh(sl, neb_k, bp)
    neb = _curve(neb, toe=float(np.percentile(neb.mean(2), 5)) * 0.8, gamma=1.05)
    lab = cv2.cvtColor(np.clip(neb, 0, 1).astype(np.float32), cv2.COLOR_RGB2Lab)
    L = lab[..., 0] / 100.0
    # object mask = structure above a large-scale background model of L
    H_, W_ = L.shape
    small = cv2.resize(L, (W_ // div, H_ // div), interpolation=cv2.INTER_AREA)
    bgmap = cv2.resize(cv2.medianBlur((small * 255).astype(np.uint8), 31).astype(np.float32) / 255, (W_, H_),
                       interpolation=cv2.INTER_CUBIC)
    exc = cv2.GaussianBlur(L, (0, 0), sg(6.0)) - bgmap
    nz = float(np.median(np.abs(exc - np.median(exc)))) * 1.4826 + 1e-6
    m = np.clip((exc - 0.3 * nz) / (2.5 * nz), 0, 1)
    m = cv2.GaussianBlur(m, (0, 0), sg(p['mask_blur']))
    m = m ** float(p['mask_pow'])
    log(f'   object mask covers {(m > 0.5).mean() * 100:.1f} % of frame')
    gn = float(p['gal_neutral'])
    core_m = m > 0.5
    if gn > 0 and core_m.any():
        ga, gb = float(np.median(lab[..., 1][core_m])), float(np.median(lab[..., 2][core_m]))
        lab[..., 1] -= gn * ga * m
        lab[..., 2] -= gn * gb * m
    fct = (float(p['bg_keep']) * (1 - m) + sat * m)
    lab[..., 1] *= fct
    lab[..., 2] *= fct
    ab = lab[..., 1:]
    ab_s = np.dstack([cv2.GaussianBlur(ab[..., i], (0, 0), sg(5.0)) for i in range(2)])
    ci = float(p['chroma_in'])
    ab_in = np.dstack([cv2.GaussianBlur(ab[..., i], (0, 0), sg(ci)) for i in range(2)]) if ci > 0 else ab
    lab[..., 1:] = ab_in * m[..., None] + ab_s * (1 - m[..., None])
    neb = np.clip(cv2.cvtColor(lab, cv2.COLOR_Lab2RGB), 0, 1)
    # SCNR only inside the mask
    g_max = (neb[..., 0] + neb[..., 2]) / 2
    neb[..., 1] = neb[..., 1] - m * np.maximum(neb[..., 1] - g_max, 0)
    # brightness-dependent sky neutralisation (10 bands)
    Ln = neb.mean(2)
    sky = m < 0.2
    edges = np.percentile(Ln[sky], np.linspace(0, 97, 11)) if sky.any() else np.zeros(0)
    cent, offs = [], []
    for lo, hi in zip(edges[:-1], edges[1:]):
        sel = sky & (Ln >= lo) & (Ln < hi)
        if sel.sum() < 500:
            continue
        mm = np.array([np.median(neb[..., c][sel]) for c in range(3)])
        cent.append(float(np.median(Ln[sel])))
        offs.append(mm - mm.mean())
    if cent:                                        # none when the object fills the frame, or the sky is all one value
        cent = np.array(cent)
        offs = np.array(offs)
        corr = np.dstack([np.interp(Ln, cent, offs[:, c]) for c in range(3)])
        neb = np.clip(neb - corr * (1 - m[..., None]), 0, 1)
    # flatten residual sky vignetting
    if p['flatten'] and (m < 0.2).any():
        Ln = neb.mean(2)
        sky_med = float(np.median(Ln[m < 0.2]))
        fill = np.where(m < 0.2, Ln, sky_med).astype(np.float32)
        sm = cv2.resize(fill, (W_ // div, H_ // div), interpolation=cv2.INTER_AREA)
        sm = cv2.medianBlur((np.clip(sm, 0, 1) * 65535).astype(np.uint16), 5).astype(np.float32) / 65535
        sm = cv2.GaussianBlur(sm, (0, 0), 6)
        bgL = cv2.resize(sm, (W_, H_), interpolation=cv2.INTER_CUBIC)
        neb = np.clip(neb + (sky_med - bgL)[..., None], 0, 1)
    # local contrast + HDR inside the mask
    lc = float(p['lc'])
    if lc > 0 or float(p['hdr']) > 0:
        labc = cv2.cvtColor(neb.astype(np.float32), cv2.COLOR_RGB2Lab)
        Lc = labc[..., 0] / 100.0
        sig = sg(p['lc_sigma'])
        Ls = cv2.GaussianBlur(Lc, (0, 0), sg(p['lc_presmooth']))
        if p['lc_edge']:
            r = max(1, int(sig))
            eps = float(p['lc_eps'])
            bf = lambda x: cv2.boxFilter(x, -1, (2 * r + 1, 2 * r + 1))
            mI = bf(Lc)
            vI = bf(Lc * Lc) - mI * mI
            a_ = vI / (vI + eps)
            b_ = mI - a_ * mI
            base = bf(a_) * Lc + bf(b_)
        else:
            base = cv2.GaussianBlur(Lc, (0, 0), sig)
        det = Ls - base
        big = cv2.GaussianBlur(Lc, (0, 0), sig * 4)
        Ln2 = Lc + lc * det * m - float(p['hdr']) * np.clip(big - np.percentile(Lc, 90), 0, None) * m
        labc[..., 0] = np.clip(Ln2, 0, 1) * 100
        neb = np.clip(cv2.cvtColor(labc, cv2.COLOR_Lab2RGB), 0, 1)
    # sky tint (luminance preserving, sky only)
    tint = np.array([float(x) for x in p['tint']], np.float32)
    tint = tint / tint.mean()
    neb = np.clip(neb * (1 + (tint - 1) * (1 - m)[..., None]), 0, 1)

    # --- stars: same gentle stretch on full and starless, unscreen
    fs = _asinh(full, star_k, bp)
    ss = _asinh(sl, star_k, bp)
    stars = np.clip(1 - (1 - fs) / np.clip(1 - ss, 1e-4, None), 0, 1)
    toe = float(np.percentile(stars.max(2), 75)) * 1.6
    stars = np.clip((stars - toe) / (1 - toe), 0, 1)
    return {'neb': neb, 'stars': stars, 'm': m, 'bp': bp, 'neb_k': neb_k, 'star_k': star_k, 'star_toe': toe,
            'w_rgb': parts.get('w_rgb')}


def post(core, params=None, log=print, layers=None):
    """The cheap second half: background separation, nebula colours, star layer, recombine, tone and colour.
    The preview caches finish_core() and reruns only this while those sliders move.
    layers: dict to receive the finished star layer, for display."""
    p = dict(DEFAULTS)
    p.update(params or {})
    s = float(p.get('scale') or 1.0)
    sg = lambda v: float(v) * s
    odd = lambda k: max(1, int(round(k * s)) | 1)
    neb, stars, m = core['neb'], core['stars'], core['m']
    if float(p['soft']) > 0:
        neb = surface_blur(neb, float(p['soft']), float(p['soft_edge']))
    neb = _separate(neb, m, p, sg)
    rs = float(p.get('rgb_sat') or 0)
    if rs and core.get('w_rgb') is not None:          # colour of the RGB part only, on the stretched image
        lab = cv2.cvtColor(np.clip(neb, 0, 1).astype(np.float32), cv2.COLOR_RGB2Lab)
        lab[..., 1:] *= np.clip(1 + rs * core['w_rgb'], 0, None)[..., None]
        neb = np.clip(cv2.cvtColor(lab, cv2.COLOR_Lab2RGB), 0, 1)
    if p.get('hsl'):
        neb = _hsl(neb, p['hsl'])
    if p.get('areas'):
        neb = areas.apply(neb, p['areas'], m < 0.1)
    neb = tone.dehaze(neb, float(p['dehaze']))
    if p['local_tone']:
        neb = tone.local(neb, m, float(p['highlights']), float(p['shadows']))
    small_keep = float(p['small_keep'])
    if small_keep < 1.0:
        big = core.get('big_stars')                    # preview: found on the full-size image, see big_stars()
        if big is None:
            big = big_stars(stars.max(2) > 0.25, s)
        big = cv2.dilate(big, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (odd(21), odd(21))))
        w_big = cv2.GaussianBlur(big.astype(np.float32), (0, 0), sg(3.0))[..., None]
        stars = stars * (w_big + (1 - w_big) * small_keep)
    sr = float(p['star_reduce'])
    if sr > 0:
        # less than a pixel on the small preview, where a star is already blurred by its size: measured against the full render
        stars = shrink_stars(stars, sr * STAR_SHRINK * stars.shape[1] * (1 + 0.7 * (1 - min(s, 1.0))))
    if core.get('halo') is not None:                    # 'clean' look, keep_light: never thinned out or shrunk with the small stars
        stars = 1 - (1 - stars) * (1 - core['halo'])
    stars = tone.defringe(stars, float(p['star_fringe'])) * float(p['star_scale'])
    sl_lab = cv2.cvtColor(stars.astype(np.float32), cv2.COLOR_RGB2Lab)
    sl_lab[..., 1:] *= float(p['star_color'])
    stars = np.clip(cv2.cvtColor(sl_lab, cv2.COLOR_Lab2RGB), 0, 1)
    if layers is not None:
        layers['stars'] = stars

    final = np.clip(1 - (1 - neb) * (1 - stars), 0, 1)
    sky_t = float(p['sky_target'])
    if sky_t > 0 and (m < 0.1).any():
        s_now = float(np.median(final.mean(2)[m < 0.1]))
        g = np.log(sky_t) / np.log(max(s_now, 1e-4))
        final = np.clip(final, 0, 1) ** g
        log(f'   sky lifted {s_now:.4f} -> {sky_t}')
    final = _bg_level(final, m, p, sg)
    if p['tap'] is not None:
        p['tap']['raw'] = final
    final = curves.apply(_develop(final, p, m), p)
    return final, neb


# ---------------------------------------------------------------- soft detail
SOFT_R = 0.002              # half the window, share of the long side (12 px on 6000)


def surface_blur(img, amount, edge=0.5):
    """Guided filter, each Lab channel by itself: flat within the window -> averaged, a step larger than the threshold
    -> kept. Colour has its own edges, so a red nebula does not turn pale next to the grey sky."""
    r = max(1, int(round(SOFT_R * max(img.shape[:2]))))
    eps = 4e-3 * 10 ** (-2 * float(np.clip(edge, 0, 1)))        # threshold squared: 0.063 .. 0.0063 of full brightness
    box = lambda a: cv2.blur(a, (2 * r + 1,) * 2, borderType=cv2.BORDER_REFLECT)
    lab = cv2.cvtColor(np.clip(img, 0, 1).astype(np.float32), cv2.COLOR_RGB2Lab)
    for c in range(3):
        x = lab[..., c] / 100
        mean = box(x)
        a = np.clip(box(x * x) - mean * mean, 0, None)
        a = a / (a + eps)
        lab[..., c] += (box(a) * x + box(mean - a * mean) - x) * (100 * min(amount, 1.0))
    return np.clip(cv2.cvtColor(lab, cv2.COLOR_Lab2RGB), 0, 1)


# ---------------------------------------------------------------- stars
STAR_SHRINK = 0.0004        # full slider: this share of the image width comes off the radius (2.4 px on 6000)


def big_stars(bright, s=1.0):
    """bright: where the star layer is above 0.25. Keeps the discs at least 5 px wide on the full-size image."""
    k = max(1, int(round(5 * s)) | 1)
    return cv2.morphologyEx(np.asarray(bright, np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))


def shrink_stars(stars, r):
    """Take r pixels off the radius of every star. r may be a fraction, so the small preview shows the same as the full
    picture; a cross and a square are averaged to keep the discs round."""
    out = stars.astype(np.float32)
    kernels = [cv2.getStructuringElement(x, (3, 3)) for x in (cv2.MORPH_CROSS, cv2.MORPH_RECT)]
    while r > 1e-3:
        er = (cv2.erode(out, kernels[0]) + cv2.erode(out, kernels[1])) / 2
        out = out + (er - out) * min(r, 1.0)
        r -= 1
    return out


# ---------------------------------------------------------------- familiar controls
def _smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def tone_lut(p, pivot=0.2, n=4096):
    """Exposure / contrast / highlights / shadows / whites / blacks as one monotonic curve on luminance."""
    x = np.linspace(0, 1, n, dtype=np.float64)
    y = x.copy()
    ev = float(p.get('exposure', 0))
    if ev:
        y = np.clip((y ** 2.2) * 2 ** ev, 0, None) ** (1 / 2.2)
        y = y / (1 + np.clip(y - 1, 0, None))                   # soft shoulder instead of a hard clip
        y = np.minimum(y, 1)
    b = float(p.get('blacks', 0))
    if b:
        bp = 0.08 * b
        y = np.clip((y - bp) / (1 - bp), 0, 1) if b > 0 else y * (1 + bp) - bp
    w = float(p.get('whites', 0))
    if w:
        wp = 1 - 0.25 * w if w > 0 else 1.0
        y = np.clip(y / wp, 0, 1) if w > 0 else y * (1 + 0.25 * w)
    c = float(p.get('contrast', 0))
    if c:
        pv = float(np.clip(pivot, 0.05, 0.6))
        sexp = 1 + c * (0.8 if c > 0 else 0.45)             # the same strength both ways; -0.8 flattened the stars away
        lo = pv * (np.clip(y, 0, pv) / pv) ** sexp
        hi = 1 - (1 - pv) * ((1 - np.clip(y, pv, 1)) / (1 - pv)) ** sexp
        y = np.where(y < pv, lo, hi)
    h = float(p.get('highlights', 0))
    if h:
        wh = _smooth(0.35, 1.0, y)
        y = y + h * 0.3 * wh * ((1 - y) if h > 0 else y)
    sh = float(p.get('shadows', 0))
    if sh:
        ws = 1 - _smooth(0.0, 0.45, y)
        y = y + sh * 0.25 * ws * np.sqrt(np.clip(y, 0, 1)) * (1 - y)
    y = np.maximum.accumulate(np.clip(y, 0, 1))                 # keep it monotonic
    return y.astype(np.float32)


def _develop(img, p, m=None):
    if p.get('local_tone'):                                     # done before the stars came back, see post()
        p = {**p, 'highlights': 0.0, 'shadows': 0.0}
    keys = ('exposure', 'contrast', 'highlights', 'shadows', 'whites', 'blacks', 'temp', 'tint_gm', 'vibrance',
            'saturation')
    if not any(float(p.get(k, 0)) for k in keys):
        return img
    out = img.astype(np.float32)
    if any(float(p.get(k, 0)) for k in keys[:6]):
        sky = (m < 0.1) if m is not None else None
        sky_level = float(np.median(out.mean(2)[sky])) if sky is not None and sky.any() else 0.2
        lut = tone_lut(p, pivot=sky_level)
        Y = out @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        Yn = np.interp(Y, np.linspace(0, 1, lut.size), lut).astype(np.float32)
        out = out * (Yn / np.maximum(Y, 1e-5))[..., None]
        out = np.where(Y[..., None] < 1e-5, Yn[..., None], out)
    t, g = float(p.get('temp', 0)), float(p.get('tint_gm', 0))
    if t or g:
        gain = np.array([1 + 0.12 * t + 0.04 * g, 1 - 0.08 * g, 1 - 0.12 * t + 0.04 * g], np.float32)
        Y0 = out @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        out = out * gain
        Y1 = out @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        out = out * (Y0 / np.maximum(Y1, 1e-5))[..., None]
    v, sa = float(p.get('vibrance', 0)), float(p.get('saturation', 0))
    if v or sa:
        lab = cv2.cvtColor(np.clip(out, 0, 1), cv2.COLOR_RGB2Lab)
        C = np.hypot(lab[..., 1], lab[..., 2])
        f = (1 + sa) * (1 + v * (1 - np.clip(C / 40, 0, 1)))
        lab[..., 1:] *= np.clip(f, 0, 4)[..., None]
        out = cv2.cvtColor(lab, cv2.COLOR_Lab2RGB)
    return np.clip(out, 0, 1)


def _separate(neb, m, p, sg):
    lift, smooth = float(p.get('obj_lift', 0)), float(p.get('bg_smooth', 0))
    if not (lift or smooth):
        return neb
    out = neb.astype(np.float32)
    ms = _soft(m, sg)
    sky = (1 - ms)[..., None]
    if smooth:
        bl = cv2.GaussianBlur(out, (0, 0), sg(1.5 + 2.5 * smooth))
        out = out + (bl - out) * sky * min(smooth, 1.0)
    if lift:
        objm = ms[..., None]
        out = 1 - (1 - out) * (1 - objm * out * 0.6 * lift)      # screen the object over itself, inside the mask
    return np.clip(out, 0, 1)


def _soft(m, sg):
    """a much softer mask than the colour mask, so these edits never draw the mask outline"""
    ms = cv2.GaussianBlur(m.astype(np.float32), (0, 0), sg(40.0))
    return np.clip(ms / max(float(ms.max()), 1e-6), 0, 1) ** 0.7


def _bg_level(img, m, p, sg):
    """darken (+) or lift (-) the sky only, after the sky-brightness target so it is not undone"""
    dark = float(p.get('bg_dark', 0))
    if not dark:
        return img
    sky = (1 - _soft(m, sg))[..., None]
    Y = img.mean(2, keepdims=True)
    # gamma on the sky: + pushes the sky toward black, - lifts it; colour ratios kept
    g = 1 + 0.9 * dark if dark > 0 else 1 / (1 - 0.6 * dark)
    Yn = np.clip(Y, 0, 1) ** g
    tgt = img * (Yn / np.maximum(Y, 1e-5))
    return np.clip(img + (tgt - img) * sky, 0, 1)


# hue bands for nebula colours: centre (HSV hue, degrees), in order round the circle
HSL_BANDS = {'red': 0, 'orange': 35, 'yellow': 60, 'green': 120, 'teal': 180, 'blue': 225, 'purple': 275, 'magenta': 320}


def _band_weight(H, band):
    """1 at the band's centre, 0 at the centres on either side; the bands add up to 1 at every hue, so no colour is
    left between two sliders"""
    cs = list(HSL_BANDS.values())
    i = list(HSL_BANDS).index(band)
    lo, hi = (cs[i] - cs[i - 1]) % 360, (cs[(i + 1) % len(cs)] - cs[i]) % 360
    d = (H - cs[i] + 180) % 360 - 180
    return _smooth(0.0, 1.0, 1 - np.where(d < 0, -d / lo, d / hi))


def _hsl(img, hsl):
    bands = {k: v for k, v in (hsl or {}).items() if k in HSL_BANDS and any(float(x) for x in v)}
    if not bands:
        return img
    rgb = np.clip(img, 0, 1).astype(np.float32)
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)                  # H in degrees for float input
    H = hsv[..., 0]
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2Lab)
    C = np.hypot(lab[..., 1], lab[..., 2])
    cw = np.clip(C / 12.0, 0, 1)                                 # neutral sky / stars hardly change
    dh = np.zeros_like(H)
    ds = np.zeros_like(H)
    dl = np.zeros_like(H)
    for k, (hue, sat, lum) in ((k, [float(x) for x in v]) for k, v in bands.items()):
        wt = _band_weight(H, k) * cw
        dh += wt * hue * 30.0
        ds += wt * sat
        dl += wt * lum
    ang = np.deg2rad(dh)
    a, b = lab[..., 1], lab[..., 2]
    ca, sa_ = np.cos(ang), np.sin(ang)
    a2, b2 = a * ca - b * sa_, a * sa_ + b * ca
    f = np.clip(1 + ds, 0, 3)
    lab[..., 1], lab[..., 2] = a2 * f, b2 * f
    lab[..., 0] = np.clip(lab[..., 0] * (1 + 0.5 * dl), 0, 100)
    return np.clip(cv2.cvtColor(lab, cv2.COLOR_Lab2RGB), 0, 1)


# ---------------------------------------------------------------- layer views (preview)
def part_view(part, ref, params, anchor, sat=0.0):
    """The Ha or RGB layer (linear) alone, stretched like the picture, on a black sky. It does not need the picture
    itself, so it follows a slider at once. sat: the colour slider of the RGB layer."""
    p = {**DEFAULTS, **params}
    if p.get('look') == 'clean':
        an = anchor['clean']
        off, k = cleanlook.levels(p, an)
        bp = float(np.array(an['med'], np.float32).mean()) - off
    else:
        bp, k, _ = _levels(p, anchor['med'], anchor['mad'])
    b = np.asarray(ref['b'], np.float32)
    y = _asinh(b + part, k, bp)
    sky = _asinh(b[None, None, :], k, bp)
    y = np.clip((y - sky) / np.maximum(1 - sky, 1e-6), 0, 1)
    if sat:
        lab = cv2.cvtColor(y.astype(np.float32), cv2.COLOR_RGB2Lab)
        lab[..., 1:] *= max(0.0, 1 + sat)
        y = np.clip(cv2.cvtColor(lab, cv2.COLOR_Lab2RGB), 0, 1)
    return y


def sky_view(final, core):
    """What the sky sliders act on: the object is dimmed, the sky stays as it is."""
    m = core['m'][..., None]
    return np.clip(final * (1 - 0.6 * m), 0, 1)


def mask_view(final, core):
    """The picture with the object mask over it in red: what the sky sliders leave alone, and what 'Làm nổi đối tượng' lifts."""
    m = .6 * core['m'][..., None]
    return np.clip(final * (1 - m) + m * np.array([1, .16, .12], np.float32), 0, 1)
