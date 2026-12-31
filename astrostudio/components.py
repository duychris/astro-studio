"""Split the linear starless image into three parts that can be edited on their own:

  Ha   red emission: the red left over once the starlight-coloured continuum is taken out (R - k*G).
       Nebula: k = colour of the stars in the same frame (they are pure continuum).
       Galaxy: k = colour of the galaxy light around each spot, so only HII knots count as Ha.
  RGB  everything else that is real signal: dust, reflection nebulae, OIII, galaxy disks.
  sky  what is left: sky level and noise. Its sliders act later, on the stretched image (finishing.py).

starless - sky pedestal = Ha + RGB + sky residual, exactly, so all sliders at 0 give back the input.
Only works on colour-calibrated data (SPCC): it assumes star colours mean something."""
import numpy as np
import cv2

H_ALPHA = np.array([1.0, 0.05, 0.05], np.float32)   # pure Ha after SPCC: nearly all red, a little Bayer leak
KEYS = ('ha_gain', 'ha_hue', 'rgb_gain', 'rgb_sat')   # sliders, each -1..+1, 0 = no change


def active(p):
    return any(float(p.get(k) or 0) for k in KEYS)


def gain(v, top=3.0):
    """slider -1..+1 -> factor: -1 removes the part, +1 multiplies it by top"""
    v = float(v or 0)
    return 1 + v if v < 0 else 1 + (top - 1) * v


def _blur(a, s):
    return cv2.GaussianBlur(a, (0, 0), max(float(s), 0.3))


def _sub(a, n=2_000_000):
    """every n-th pixel, for statistics: point samples keep the per-pixel noise"""
    step = max(1, int(np.sqrt(a.shape[0] * a.shape[1] / n)))
    return a[::step, ::step]


def reference(full, sl, log=print):
    """Measured once on the full-size linear pair (top-down HxWx3): continuum colour from the stars,
    sky pedestal and noise. The preview passes the same numbers so it splits like the full render."""
    lum = _sub(sl).mean(2)
    sky = lum < np.percentile(lum, 40)
    subs = _sub(sl)
    b = np.array([np.median(subs[..., c][sky]) for c in range(3)], np.float32)
    noise = [float(np.median(np.abs(subs[..., c][sky] - b[c])) * 1.4826) for c in range(3)]
    # star layer = full - starless; colour per star = ratio of its summed light
    S = np.clip(full - sl, 0, None)
    ls = S.mean(2)
    thr = float(np.percentile(_sub(ls), 99.7))
    n, lab, st, _ = cv2.connectedComponentsWithStats((ls > thr).astype(np.uint8), connectivity=8)
    k, spread = 1.0, (1.0, 1.0)
    if n > 1:
        flat = lab.ravel()
        sums = np.stack([np.bincount(flat, weights=S[..., c].ravel(), minlength=n) for c in range(3)], 1)
        clipped = np.bincount(flat, weights=(full.max(2) > 0.9).ravel(), minlength=n)
        good = (np.arange(n) > 0) & (st[:, cv2.CC_STAT_AREA] >= 3) & (clipped == 0) & (sums[:, 1] > 0)
        if good.sum() >= 20:
            rg = sums[good, 0] / sums[good, 1]
            k = float(np.median(rg))
            spread = (float(np.percentile(rg, 25)), float(np.percentile(rg, 75)))
        n = int(good.sum())
    log(f'   Ha split: continuum R/G {k:.3f} from {n} stars (middle half {spread[0]:.2f}-{spread[1]:.2f})')
    return {'k': k, 'k_spread': list(spread), 'stars': n, 'b': [float(x) for x in b], 'noise': noise}


def _step(t):
    t = np.clip(t, 0, 1)
    return (t * t * (3 - 2 * t)).astype(np.float32)


def brightest(light, among, k, soft=.35, shown=None):
    """0-1: what of a light is brighter than the faintest k (0-1) of the points named in among; shown: k is a share not of the points
    but of what is seen of them, which is full at this light. So every step of a slider takes or gives as much as the last one,
    whatever the picture holds; the edge is a slope in brightness, not a line"""
    some = light[among]
    if some.size < 100:
        return np.zeros_like(light)
    some = np.sort(some[::max(1, some.size // 200000)])
    sums = np.cumsum(np.minimum(some, shown) if shown else np.ones_like(some), dtype=np.float64)
    bar = max(float(some[min(np.searchsorted(sums, min(max(k, 0), 1) * sums[-1]), some.size - 1)]), 1e-6)
    return _step((np.log(np.maximum(light, 1e-9) / bar) + soft) / (2 * soft))


def span(ha, more, k, full, u):
    """The strength of the Ha mask. k < 0: the faintest of its light leaves first, at -1 only the brightest is left; k > 0: light that
    may be hydrogen too (more) comes in, the brightest first. full: the light that is shown as wholly inside; u: size of a point"""
    f = min(1., 1000 / max(ha.shape))            # which light is in is soft: found on a small copy, quick enough to follow the hand
    less = lambda x: cv2.resize(x.astype(np.float32), None, fx=f, fy=f, interpolation=cv2.INTER_AREA)  # noqa: E731
    back = lambda x: cv2.resize(x, ha.shape[::-1], interpolation=cv2.INTER_LINEAR)  # noqa: E731
    u = u * f
    if k < 0:
        light = _blur(less(ha), 5 * u + .5)
        part = back(_blur(brightest(light, light > .03 * full, -.97 * k, shown=full), 4 * u + .5))
        return (ha * (1 - min(-k / .2, 1) * (1 - part))).astype(np.float32)
    few = less(more)
    light = _blur(few, 6 * u + .5)
    part = back(_blur(brightest(light, (light > .03 * full) & (less(ha) < .5 * few), 1 - k, shown=full), 4 * u + .5))
    part = np.maximum(cv2.pow(np.clip(ha / np.maximum(more, 1e-9), 0, 1).astype(np.float32), 1 - .7 * k), part * min(k / .1, 1))
    return np.maximum(ha, more * part).astype(np.float32)


def split(sl, ref, local=False, scale=1.0, cut=1.0, known=None, strength=0.0):
    """-> (ha, rgb): Ha amount per pixel (HxW, red units) and the RGB part (HxWx3), both linear.
    local: continuum colour from the surroundings (galaxies) instead of the stars (nebulae).
    cut: multiplies the continuum colour; > 1 counts only redder light as Ha.
    known: skyplates.guide() of this picture; where hydrogen is known to lie the red light needs less proof.
    strength: 'ha_span', -1 ... 1: how much counts as Ha, see span()"""
    b = np.asarray(ref['b'], np.float32)
    x = sl - b
    k = float(ref['k']) * float(cut)
    sky = _sub(x).mean(2) < np.percentile(_sub(x).mean(2), 40)
    if local:
        # galaxy light changes colour slowly (yellow core, blue arms); HII knots are small: compare each
        # pixel with the colour of the light around it, never bluer than the stars
        r = 40.0 * scale
        xr, xg = _blur(x[..., 0], r), _blur(x[..., 1], r)
        gn = float(ref['noise'][1])
        kmap = np.where(xg > 5 * gn / max(r, 1.0), xr / np.maximum(xg, 1e-12), k)
        k = np.maximum(kmap * float(cut), k).astype(np.float32)
    d = x[..., 0] - k * x[..., 1]
    hg = float(H_ALPHA[1])
    a = d / (1 - k * hg)          # Ha leaks a little into G, so the red excess slightly undercounts it
    # how sure each pixel is real signal, from a smoothed copy, as a smooth 0..1 weight (no hard edge):
    # sky noise must not become red speckle when Ha is boosted, nor a noisy rim when RGB is
    w = _weight(d, sky, scale)
    if known:
        big = lambda x: cv2.resize(x, w.shape[::-1], interpolation=cv2.INTER_LINEAR)  # noqa: E731
        w = np.maximum(w * big(known['stays']), big(known['sure']))
    ha = np.clip(a, 0, None) * w
    if strength:
        ha = span(ha.astype(np.float32), np.clip(_blur(a, 3 * scale + .7), 0, None), strength, 10 * float(ref['noise'][0]), scale)
    cont = x - ha[..., None] * H_ALPHA
    rgb = cont * _weight(cont.mean(2), sky, scale)[..., None]
    return ha.astype(np.float32), rgb.astype(np.float32)


def _weight(sig, sky, scale, t=3.0):
    """s^2 / (s^2 + (t*noise)^2) on the smoothed signal, then smoothed widely: where the signal fades into the
    noise the weight must not follow the noise, or a boosted layer gets a ragged rim"""
    r = 6.0 * scale + 0.7
    s = _blur(sig, r)
    ss = _sub(s)[sky]
    mu = float(np.median(ss))
    sd = float(np.median(np.abs(ss - mu)) * 1.4826) + 1e-12
    s = np.clip(s - mu, 0, None)
    w = s * s / (s * s + (t * sd) ** 2)
    return _blur(w.astype(np.float32), 20.0 * scale + 1.0)


def ha_colour(hue):
    """-1 = orange-red, 0 = Ha as recorded, +1 = pink (Ha with H-beta, the way the eye expects it)"""
    hue = float(hue or 0)
    c = H_ALPHA.copy()
    if hue > 0:
        c[2] += 0.45 * hue
    elif hue < 0:
        c[1] += 0.30 * -hue
    return c


def adjust_ha(ha, p):
    return ha[..., None] * (gain(p.get('ha_gain')) * ha_colour(p.get('ha_hue')))


def adjust_rgb(rgb, p):
    return rgb * gain(p.get('rgb_gain'), top=2.0)        # RGB is the whole object: x2 is plenty


def apply(full, sl, p, ref, scale=1.0, parts=None):
    """Rebuild full and starless with the Ha and RGB parts changed; the star layer (full - starless) is kept.
    parts: dict to receive the weight of the RGB part."""
    ha, rgb = split(sl, ref, local=bool(p.get('ha_local')), scale=scale, cut=float(p.get('ha_cut') or 1.0), known=p.get('ha_known'), strength=float(p.get('ha_span') or 0))
    ha_new, rgb_new = adjust_ha(ha, p), adjust_rgb(rgb, p)
    delta = (ha_new - ha[..., None] * H_ALPHA) + (rgb_new - rgb)
    if parts is not None:
        parts['w_rgb'] = rgb_share(rgb_new, ha_new, ref, scale)
    return full + delta, sl + delta


def rgb_share(rgb, ha, ref, scale=1.0):
    """0..1: how much of the light at each pixel is the RGB part, fading to 0 near the noise.
    'Bão hoà RGB' acts after the stretch with this weight: saturating linear data turned its colour noise
    into brown and blue blotches on M31."""
    fl = 3.0 * float(np.mean(ref['noise'])) * np.sqrt(3)
    r_ = np.clip(rgb.sum(2), 0, None)
    w = r_ / (r_ + np.clip(ha.sum(2), 0, None) + fl)
    return _blur(w.astype(np.float32), 8.0 * scale + 0.7)

