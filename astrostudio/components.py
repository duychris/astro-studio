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


def split(sl, ref, local=False, scale=1.0, cut=1.0, known=None):
    """-> (ha, rgb): Ha amount per pixel (HxW, red units) and the RGB part (HxWx3), both linear.
    local: continuum colour from the surroundings (galaxies) instead of the stars (nebulae).
    cut: multiplies the continuum colour; > 1 counts only redder light as Ha.
    known: skyplates.guide() of this picture; where hydrogen is known to lie the red light needs less proof."""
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
    ha, rgb = split(sl, ref, local=bool(p.get('ha_local')), scale=scale, cut=float(p.get('ha_cut') or 1.0), known=p.get('ha_known'))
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

