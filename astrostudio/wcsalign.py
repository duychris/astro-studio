"""Put stacks from any camera, lens or night on one pixel grid using their plate solve (WCS) solutions.

Arrays are in Siril FITS order, (C, H, W) with rows bottom-up, which is exactly how the WCS in the header
counts pixels; nothing here flips. Pixel coordinates are 0-based (astropy origin 0)."""
import warnings

import numpy as np
import cv2
from astropy.wcs import WCS, FITSFixedWarning

warnings.simplefilter('ignore', FITSFixedWarning)


# ---------------------------------------------------------------- WCS helpers
def read_wcs(header):
    """Celestial WCS of a FITS header (SIP distortion included), or None when the image is not plate solved."""
    try:
        w = WCS(header, naxis=2, relax=True)
    except Exception:  # noqa: BLE001
        return None
    if not w.has_celestial or not str(w.wcs.ctype[0]).startswith('RA'):
        return None
    if not (header.get('CD1_1') or header.get('PC1_1') or header.get('CDELT1')):
        return None
    return w


def pixel_scale(w):
    """arcsec per pixel at the reference pixel."""
    return float(np.sqrt(abs(np.linalg.det(w.pixel_scale_matrix))) * 3600.0)


def _edge_points(shape, n=48):
    """0-based (x, y) points along the border of an H x W image."""
    H, W = shape
    t = np.linspace(0, 1, n)
    xs = np.concatenate([t * (W - 1), np.full(n, W - 1.0), (1 - t) * (W - 1), np.zeros(n)])
    ys = np.concatenate([np.zeros(n), t * (H - 1), np.full(n, H - 1.0), (1 - t) * (H - 1)])
    return xs, ys


def make_frame(ref_wcs, ref_shape, others=(), mode='ref', scale=None):
    """Output grid: (wcs, (H, W)).

    mode 'ref'   : the reference stack's own grid; with scale=None it is the reference WCS itself, so the
                   reference stack is copied without resampling.
    mode 'union' : a tangent plane around all footprints (mosaic), oriented like the reference.
    scale        : output arcsec/px (None = reference scale)."""
    s_ref = pixel_scale(ref_wcs)
    if mode == 'ref' and (scale is None or abs(scale - s_ref) / s_ref < 1e-6):
        return ref_wcs.deepcopy(), tuple(ref_shape)
    s_out = float(scale or s_ref)
    lin = ref_wcs.pixel_scale_matrix                       # deg/px, carries rotation and parity
    cd = lin * (s_out / s_ref)
    groups = [(ref_wcs, ref_shape)] + (list(others) if mode == 'union' else [])
    ras, decs = [], []
    for w, shp in groups:
        xs, ys = _edge_points(shp)
        ra, dec = w.pixel_to_world_values(xs, ys)
        ras.append(np.atleast_1d(ra))
        decs.append(np.atleast_1d(dec))
    ra, dec = np.concatenate(ras), np.concatenate(decs)
    # centre: mean direction of the border points
    v = np.stack([np.cos(np.radians(dec)) * np.cos(np.radians(ra)),
                  np.cos(np.radians(dec)) * np.sin(np.radians(ra)), np.sin(np.radians(dec))]).mean(1)
    c_ra = float(np.degrees(np.arctan2(v[1], v[0])) % 360)
    c_dec = float(np.degrees(np.arcsin(v[2] / np.linalg.norm(v))))
    out = WCS(naxis=2)
    out.wcs.ctype = ['RA---TAN', 'DEC--TAN']
    out.wcs.crval = [c_ra, c_dec]
    out.wcs.cd = cd
    out.wcs.crpix = [0.0, 0.0]
    x, y = out.wcs_world2pix(ra, dec, 0)
    x0, y0 = np.floor(x.min()), np.floor(y.min())
    W = int(np.ceil(x.max() - x0)) + 1
    H = int(np.ceil(y.max() - y0)) + 1
    out.wcs.crpix = [1.0 - x0, 1.0 - y0]                   # FITS crpix is 1-based
    out.wcs.set()
    return out, (H, W)


def pixel_map(w_in, in_shape, w_out, out_shape, step=16, warp=None):
    """For every output pixel, its (x, y) position in the input image (float32 maps for cv2.remap).

    The WCS round trip runs on a coarse grid (every `step` px) and is interpolated bilinearly in between;
    the mapping is smooth, so the error is far below 0.01 px. Points far outside the input map to -1.
    warp(x, y) -> (x, y): what the plate solve left over, measured on the stars (mosaic.refine)."""
    H, W = out_shape
    gx = np.arange(0, W - 1 + step, step, dtype=np.float64)
    gy = np.arange(0, H - 1 + step, step, dtype=np.float64)
    X, Y = np.meshgrid(gx, gy)
    ra, dec = w_out.pixel_to_world_values(X, Y)
    hi, wi = in_shape
    # first the linear part only: SIP polynomials are meaningless far outside the input and can fold back
    lx, ly = w_in.wcs_world2pix(ra, dec, 0)
    margin = 0.15 * max(hi, wi)
    near = (lx > -margin) & (lx < wi - 1 + margin) & (ly > -margin) & (ly < hi - 1 + margin) & np.isfinite(lx)
    mx = np.full(X.shape, -1e6)
    my = np.full(X.shape, -1e6)
    if near.any():
        if w_in.sip is not None:
            px, py = w_in.all_world2pix(ra[near], dec[near], 0, quiet=True, maxiter=60, tolerance=1e-5)
        else:
            px, py = lx[near], ly[near]
        mx[near], my[near] = (px, py) if warp is None else warp(px, py)
    # coarse grid -> full resolution: cv2.remap of the coarse maps at fractional positions (x/step, y/step)
    fx, fy = np.meshgrid(np.arange(W, dtype=np.float32) / step, np.arange(H, dtype=np.float32) / step)
    big_x = cv2.remap(mx.astype(np.float32), fx, fy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    big_y = cv2.remap(my.astype(np.float32), fx, fy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return big_x, big_y


def reproject(data, w_in, w_out, out_shape, valid=None, step=16, warp=None):
    """Resample a (C, H, W) stack onto the output grid.

    Lanczos interpolation clamped to the local 3x3 range (no dark rings around stars), with an anti-alias
    blur first when the output pixels are coarser. Returns (out (C, H', W') float32, valid mask (H', W') bool).
    `valid` marks the input pixels that hold data (default: all channels > 0, Siril's no-data value)."""
    data = np.asarray(data, np.float32)
    if data.ndim == 2:
        data = data[None]
    C, hi, wi = data.shape
    if valid is None:
        valid = np.all(data > 0, 0)
    mx, my = pixel_map(w_in, (hi, wi), w_out, out_shape, step, warp)
    f = pixel_scale(w_out) / pixel_scale(w_in)              # > 1: output pixels are bigger
    k3 = np.ones((3, 3), np.uint8)
    out = np.zeros((C,) + tuple(out_shape), np.float32)
    for c in range(C):
        ch = data[c]
        if f > 1.2:
            ch = cv2.GaussianBlur(ch, (0, 0), 0.42 * np.sqrt(f * f - 1))
        lz = cv2.remap(ch, mx, my, cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        lo = cv2.remap(cv2.erode(ch, k3), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        hi_ = cv2.remap(cv2.dilate(ch, k3), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        out[c] = np.clip(lz, lo, hi_)
    vm = cv2.remap(valid.astype(np.float32), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    ok = (vm > 0.999) & (mx >= 0) & (my >= 0) & (mx <= wi - 1) & (my <= hi - 1)
    out[:, ~ok] = 0
    return out, ok


def crop_wcs(w, x0, y0):
    """WCS of the same grid after cutting x0 columns and y0 rows off the start (0-based array crop)."""
    w2 = w.deepcopy()
    w2.wcs.crpix = [w.wcs.crpix[0] - x0, w.wcs.crpix[1] - y0]
    if w2.sip is not None:
        from astropy.wcs import Sip
        s = w.sip
        w2.sip = Sip(s.a, s.b, s.ap, s.bp, (s.crpix[0] - x0, s.crpix[1] - y0))
    w2.wcs.set()
    return w2


def wcs_header(w):
    """Header cards for a WCS, SIP included; drop the keys that only describe the old image."""
    h = w.to_header(relax=True)
    for k in ('DATE-OBS', 'MJD-OBS', 'DATEREF', 'MJDREF', 'WCSAXES'):
        h.remove(k, ignore_missing=True)
    return h


# ---------------------------------------------------------------- matching brightness and colour
def _poly_terms(x, y, degree):
    """Low-order 2-D polynomial terms on coordinates scaled to about [-1, 1]."""
    t = [np.ones_like(x)]
    if degree >= 1:
        t += [x, y]
    if degree >= 2:
        t += [x * x, x * y, y * y]
    return t


def _robust_lstsq(X, y, iters=8):
    """Least squares with Tukey biweight reweighting; returns (beta, robust sigma of the residuals)."""
    w = np.ones(len(y))
    sig = 0.0
    beta = np.zeros(X.shape[1])
    for _ in range(iters):
        sw = np.sqrt(w)
        A = X * sw[:, None]
        lam = 1e-9 * np.trace(A.T @ A) / A.shape[1]
        beta = np.linalg.solve(A.T @ A + lam * np.eye(A.shape[1]), A.T @ (y * sw))
        res = y - X @ beta
        sig = float(np.median(np.abs(res[w > 0])) * 1.4826) + 1e-15
        u = res / (4.685 * sig)
        w = np.where(np.abs(u) < 1, (1 - u * u) ** 2, 0)
    return beta, sig


def star_photometry(img, xs, ys, rap, valid=None):
    """Aperture flux per channel for stars at (xs, ys): (N, C), background from a ring rap+2 .. rap+6."""
    C, H, W = img.shape
    R = int(np.ceil(rap + 6))
    gy, gx = np.mgrid[-R:R + 1, -R:R + 1]
    rr = np.hypot(gx, gy)
    ap, ring = rr <= rap, (rr >= rap + 2) & (rr <= rap + 6)
    out = np.full((len(xs), C), np.nan)
    for i, (x, y) in enumerate(zip(xs, ys)):
        if x < R or y < R or x >= W - R or y >= H - R:
            continue
        if valid is not None and not valid[y - R:y + R + 1, x - R:x + R + 1].all():
            continue
        win = img[:, y - R:y + R + 1, x - R:x + R + 1].astype(np.float64)
        bg = np.median(win[:, ring], 1)
        out[i] = win[:, ap].sum(1) - bg * ap.sum()
    return out


def photometric_fit(src, ref, overlap, degree=1, smooth=3.0, n=200000, seed=0):
    """Match a stack to the reference, both already on one grid: ref ~ gain * src + gradient, per channel.

    Like a photometric mosaic tool: the gain of each channel comes from the same stars measured in both
    images (stars are white-light sources, so this is a colour calibration too), and the brightness
    difference that is left is fitted on empty sky only, as a polynomial of order `degree` (0 = offset,
    1 = tilt, 2 = curve). Nebulae never steer the fit, so a camera that sees H-alpha differently keeps its
    own nebula brightness instead of dragging the sky or the stars.
    smooth: px of blur before the sky fit, so noise and star sizes do not matter there.
    Returns a dict for apply_photometry()."""
    C, H, W = src.shape
    k = overlap & np.all(src > 0, 0) & np.all(ref > 0, 0)
    k = cv2.erode(k.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    if k.sum() < 2000:
        raise ValueError('the stacks overlap too little to match their brightness and colour')
    ys, xs = np.nonzero(k)
    box = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
    norm = ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2, max((box[2] - box[0]) / 2, 1), max((box[3] - box[1]) / 2, 1))
    note = []
    # --- gains from stars
    lr, ls = ref.mean(0), src.mean(0)
    sx, sy = star_positions(np.where(k, lr, 0), 600)
    fw = max(fwhm(lr, sx, sy), fwhm(ls, sx, sy)) if len(sx) else 3.0
    rap = max(3.0, 1.5 * fw)
    gain = np.ones(C)
    n_st, scatter = 0, float('nan')
    if len(sx) >= 10:
        # isolated stars only: nothing brighter than half their peak inside the outer ring
        far = np.ones(len(sx), bool)
        lim = (rap + 6) ** 2
        for i in range(len(sx)):
            d2 = (sx - sx[i]) ** 2 + (sy - sy[i]) ** 2
            far[i] = not np.any((d2 > 0) & (d2 < lim))
        sx, sy = sx[far], sy[far]
        top_r = np.percentile(ref[:, k], 99.99, axis=1)
        top_s = np.percentile(src[:, k], 99.99, axis=1)
        unsat = np.all(ref[:, sy, sx] < 0.8 * top_r[:, None], 0) & np.all(src[:, sy, sx] < 0.8 * top_s[:, None], 0)
        sx, sy = sx[unsat], sy[unsat]
        fr = star_photometry(ref, sx, sy, rap, k)
        fs = star_photometry(src, sx, sy, rap, k)
        ok = np.all(np.isfinite(fr) & np.isfinite(fs) & (fr > 0) & (fs > 0), 1)
        if ok.sum() >= 10:
            lr_ = np.log(fr[ok] / fs[ok])                       # (N, C) log flux ratios
            keep = np.ones(len(lr_), bool)
            for _ in range(5):                                  # sigma-clip in log space
                med = np.median(lr_[keep], 0)
                mad = np.median(np.abs(lr_[keep] - med), 0) * 1.4826 + 1e-6
                keep = np.all(np.abs(lr_ - med) < 3 * mad, 1)
            gain = np.exp(np.median(lr_[keep], 0))
            n_st = int(keep.sum())
            scatter = float(np.median(np.median(np.abs(lr_[keep] - np.log(gain)), 0) * 1.4826))
    if n_st < 10:
        note.append('too few shared stars: gains from the overlapping pixels instead')
        blur = (lambda a: cv2.GaussianBlur(a, (0, 0), smooth)) if smooth > 0 else (lambda a: a)
        pick = np.random.default_rng(seed).choice(len(xs), min(n, len(xs)), replace=False)
        for c in range(C):
            s_, r_ = blur(src[c])[ys[pick], xs[pick]], blur(ref[c])[ys[pick], xs[pick]]
            X = np.stack([s_ / (np.std(s_) + 1e-12), np.ones_like(s_)], 1)
            beta, _ = _robust_lstsq(X, r_)
            gain[c] = beta[0] / (np.std(s_) + 1e-12)
    # --- what is left on empty sky: offset / gradient
    blur = (lambda a: cv2.GaussianBlur(a, (0, 0), smooth)) if smooth > 0 else (lambda a: a)
    Lr = blur(lr)
    stars = np.zeros((H, W), np.uint8)
    for x, y in zip(*star_positions(np.where(k, lr, 0), 3000)):
        cv2.circle(stars, (int(x), int(y)), int(rap * 2 + 2), 1, -1)
    sky = k & (stars == 0) & (Lr < np.percentile(Lr[k], 60))
    if sky.sum() < 2000:
        sky = k
        note.append('little empty sky: gradient fitted on the whole overlap')
    sy_, sx_ = np.nonzero(sky)
    if len(sx_) > n:
        pick = np.random.default_rng(seed + 1).choice(len(sx_), n, replace=False)
        sy_, sx_ = sy_[pick], sx_[pick]
    G = np.stack(_poly_terms((sx_ - norm[0]) / norm[2], (sy_ - norm[1]) / norm[3], degree), 1)
    coef = np.zeros((C, G.shape[1]))
    c0 = np.zeros(C)
    resid = []
    for c in range(C):
        d = blur(ref[c])[sy_, sx_] - gain[c] * blur(src[c])[sy_, sx_]
        beta, sig = _robust_lstsq(G, d.astype(np.float64))
        coef[c] = beta
        c0[c] = float(np.median(G @ beta))
        resid.append(sig)
    # the fitted surface holds inside the overlap; away from it, fade to its mean offset so a curve fitted on a
    # small overlap never runs wild over the rest of a big stack (mosaics)
    dist = cv2.distanceTransform((~k).astype(np.uint8), cv2.DIST_L2, 5)
    tau = max(50.0, 0.25 * float(np.sqrt(k.sum())))
    taper = np.exp(-0.5 * (dist / tau) ** 2).astype(np.float32)
    return {'M': np.diag(gain), 'coef': coef, 'c0': c0, 'taper': taper, 'degree': int(degree), 'norm': norm,
            'stars': n_st, 'star_scatter': scatter, 'sky_residual': resid, 'sky_pixels': int(sky.sum()),
            'note': '; '.join(note)}


def apply_photometry(img, fit, valid=None):
    """Map a stack (on the same grid as the fit) to the reference's brightness and colour."""
    C, H, W = img.shape
    out = np.tensordot(fit['M'].astype(np.float32), img.astype(np.float32), axes=(1, 0))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy, sx, sy = fit['norm']
    terms = _poly_terms((xx - cx) / sx, (yy - cy) / sy, fit['degree'])
    T = fit.get('taper')
    for c in range(C):
        surf = sum(float(b) * t for b, t in zip(fit['coef'][c], terms))
        if T is not None:
            surf = surf * T + float(fit['c0'][c]) * (1 - T)
        out[c] += surf
    if valid is not None:
        out[:, ~valid] = 0
    return out


def noise(img, valid=None):
    """Per-channel background noise (robust sigma of a 3x3 high-pass), in the image's own units."""
    out = []
    for c in range(img.shape[0]):
        ch = img[c].astype(np.float32)
        hp = ch - cv2.blur(ch, (3, 3))
        v = hp[valid] if valid is not None else hp.ravel()
        v = v[np.abs(v - np.median(v)) < 5 * np.median(np.abs(v - np.median(v))) + 1e-12]
        out.append(float(np.median(np.abs(v - np.median(v))) * 1.4826 * 1.0607))   # 3x3 high-pass keeps 0.943 sigma
    return np.array(out)


# ---------------------------------------------------------------- checking the match
def star_positions(lum, n=300, box=9):
    """Bright isolated stars on a 2-D image: (x, y) peaks, brightest first."""
    lum = np.nan_to_num(lum.astype(np.float32))
    bg = cv2.medianBlur(np.clip(lum / max(float(lum.max()), 1e-9) * 65535, 0, 65535).astype(np.uint16), 5)
    bg = cv2.GaussianBlur(bg.astype(np.float32) / 65535 * float(lum.max()), (0, 0), 25)
    d = lum - bg
    nz = float(np.median(np.abs(d - np.median(d)))) * 1.4826 + 1e-12
    peak = (d == cv2.dilate(d, np.ones((box, box), np.uint8))) & (d > 12 * nz) & (lum < 0.9 * float(lum.max()))
    ys, xs = np.nonzero(peak)
    r = box // 2 + 2
    keep = (xs > r) & (ys > r) & (xs < lum.shape[1] - r - 1) & (ys < lum.shape[0] - r - 1)
    xs, ys = xs[keep], ys[keep]
    order = np.argsort(-d[ys, xs])[:n]
    return xs[order], ys[order]


def centroid(img, xs, ys, r=4, sigma=None, iters=6):
    """Star centres around integer guesses: Gaussian-windowed and iterated (like SExtractor's XWIN), with the
    background taken from a ring around the window. sigma: window width in px (default r / 2.5)."""
    sigma = float(sigma or r / 2.5)
    R = int(np.ceil(max(r, 3 * sigma)))
    gy, gx = np.mgrid[-R - 3:R + 4, -R - 3:R + 4]
    ring = (np.hypot(gx, gy) > R) & (np.hypot(gx, gy) <= R + 3)
    H, W = img.shape
    out = []
    for x, y in zip(xs, ys):
        if x < R + 3 or y < R + 3 or x >= W - R - 4 or y >= H - R - 4:
            out.append((np.nan, np.nan))
            continue
        win = img[y - R - 3:y + R + 4, x - R - 3:x + R + 4].astype(np.float64)
        win = win - np.median(win[ring])
        cx, cy = 0.0, 0.0
        for _ in range(iters):
            wgt = np.exp(-((gx - cx) ** 2 + (gy - cy) ** 2) / (2 * sigma * sigma)) * (np.hypot(gx, gy) <= R)
            f = win * wgt
            s = f.sum()
            if s <= 0:
                cx = np.nan
                break
            dx, dy = 2 * (f * (gx - cx)).sum() / s, 2 * (f * (gy - cy)).sum() / s
            cx, cy = float(np.clip(cx + dx, -R / 2, R / 2)), float(np.clip(cy + dy, -R / 2, R / 2))
            if abs(dx) < 1e-3 and abs(dy) < 1e-3:
                break
        out.append((x + cx, y + cy) if np.isfinite(cx) else (np.nan, np.nan))
    return np.array(out).reshape(-1, 2)


def fwhm(lum, xs, ys, r=10):
    """Median star FWHM (px) from second moments."""
    vals = []
    gy, gx = np.mgrid[-r:r + 1, -r:r + 1]
    H, W = lum.shape
    for x, y in zip(xs[:60], ys[:60]):
        if x < r or y < r or x >= W - r or y >= H - r:
            continue
        win = lum[y - r:y + r + 1, x - r:x + r + 1].astype(np.float64)
        win = win - np.median(win)
        win[win < 0.1 * win.max()] = 0
        s = win.sum()
        if s <= 0:
            continue
        mx, my = (win * gx).sum() / s, (win * gy).sum() / s
        var = (win * ((gx - mx) ** 2 + (gy - my) ** 2)).sum() / s / 2
        vals.append(2.3548 * np.sqrt(max(var, 0.1)))
    return float(np.median(vals)) if vals else 3.0


def match_error(a, b, valid=None, n=300):
    """How well two images on the same grid line up: per-star offsets of b against a, measured with the same
    window on both (sized to the wider of the two star profiles).

    Returns {'stars', 'median_px', 'rms_px', 'dx', 'dy', 'fwhm_a', 'fwhm_b'}: a perfect match gives offsets of
    a few hundredths of a pixel (centroid noise)."""
    la = a.mean(0) if a.ndim == 3 else a
    lb = b.mean(0) if b.ndim == 3 else b
    if valid is not None:
        la = np.where(valid, la, 0)
        lb = np.where(valid, lb, 0)
    xs, ys = star_positions(la, n)
    if valid is not None and len(xs):
        k = valid[ys, xs]
        xs, ys = xs[k], ys[k]
    nan = float('nan')
    if len(xs) < 5:
        return {'stars': int(len(xs)), 'median_px': nan, 'rms_px': nan, 'dx': 0.0, 'dy': 0.0}
    fa, fb = fwhm(la, xs, ys), fwhm(lb, xs, ys)
    sg = max(fa, fb) / 2.3548
    ca, cb = centroid(la, xs, ys, sigma=sg), centroid(lb, xs, ys, sigma=sg)
    d = cb - ca
    d = d[np.all(np.isfinite(d), 1)]
    r = np.hypot(d[:, 0], d[:, 1])
    k = r < max(3 * np.median(r), 0.5)
    return {'stars': int(k.sum()), 'median_px': float(np.median(r[k])), 'rms_px': float(np.sqrt((r[k] ** 2).mean())),
            'dx': float(np.median(d[k, 0])), 'dy': float(np.median(d[k, 1])), 'fwhm_a': fa, 'fwhm_b': fb}
