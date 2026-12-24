"""Timelapse engine: deflicker, Holy Grail exposure leveling & PCHIP keyframes,
animated star trails (growing / comet), and sub-pixel Ken Burns pan & zoom.

Every slider defaults to neutral (no change). Pipeline stages live in stages_timelapse.py."""
from datetime import datetime
import re
from pathlib import Path
import struct

import cv2
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d

from . import camera, curves, mwlayers, nightscape, trails

PROXY_WIDTH = 1280
TRAIL_MODES = ('none', 'grow', 'comet')

GRADE_KEYS = (
    'exposure', 'contrast', 'highlights', 'shadows', 'whites', 'blacks', 'temp', 'tint_gm', 'saturation',
    'sky_ev', 'sky_sat', 'sky_temp', 'sky_tint',
    'ground_ev', 'ground_sat', 'ground_temp', 'ground_tint',
)

DEFAULTS = {
    # overall light & colour
    'exposure': 0.0, 'contrast': 0.0, 'highlights': 0.0, 'shadows': 0.0, 'whites': 0.0, 'blacks': 0.0,
    'temp': 0.0, 'tint_gm': 0.0, 'saturation': 0.0,
    # sky & land separate grading
    'sky_ev': 0.0, 'sky_sat': 0.0, 'sky_temp': 0.0, 'sky_tint': 0.0,
    'ground_ev': 0.0, 'ground_sat': 0.0, 'ground_temp': 0.0, 'ground_tint': 0.0,
    # deflicker & Holy Grail
    'deflicker': 0.0, 'deflicker_smooth': 0.35, 'holy_grail': 0.0, 'deflicker_wb': 0.0,
    # animated star trails
    'trail_mode': 'none', 'trail_len': 20, 'trail_ev': 0.0, 'trail_fade': 0.0,
    # Ken Burns pan & zoom
    'kb_zoom': 0.0, 'kb_pan_x': 0.0, 'kb_pan_y': 0.0, 'kb_ease': 0.5,
}


# ---------------------------------------------------------------- EXIF helpers
def read_exif_any(path):
    """Read basic EXIF (camera, exposure, iso, fnumber, focal, date, orientation) from RAW, TIFF, or JPEG."""
    p = Path(path)
    ext = p.suffix.lower()
    if ext in camera.RAW_EXT:
        return camera.read_exif(p)
    out = {}
    try:
        with open(p, 'rb') as fh:
            buf = fh.read(256 << 10)
    except OSError:
        return out
    if ext in ('.tif', '.tiff'):
        out = camera._tiff(buf, 0)
    elif ext in ('.jpg', '.jpeg'):
        # scan JPEG APP1 Exif markers without external libs
        i = 2
        while i + 4 < len(buf) and buf[i] == 0xFF:
            marker = buf[i + 1]
            if marker in (0xDA, 0xD9):          # SOS or EOI
                break
            ln = struct.unpack('>H', buf[i + 2:i + 4])[0]
            if marker == 0xE1 and buf[i + 4:i + 10] == b'Exif\0\0':
                out = camera._tiff(buf, i + 10)
                break
            i += 2 + ln
    if 'model' in out and 'make' in out and not out['model'].lower().startswith(out['make'].split()[0].lower()):
        out['camera'] = f"{out['make'].split()[0].title()} {out['model']}"
    elif 'model' in out:
        out['camera'] = out['model']
    if 'camera' in out:
        out['camera'] = ' '.join(out['camera'].replace('NIKON', 'Nikon').replace('CORPORATION', '').split())
    return out


def frame_time(ex, path):
    try:
        return datetime.strptime(ex['date'], '%Y:%m:%d %H:%M:%S').timestamp()
    except (KeyError, ValueError):
        return Path(path).stat().st_mtime


def shot_times(files, exif):
    """-> ({file: seconds}, dated). A picture without a date (taken out of a RAW, saved by an editor) has only its name to go by:
    the time the file was written is the order the copying ended in"""
    files = [Path(f) for f in files]
    if all(exif[f].get('date') for f in files):
        return {f: frame_time(exif[f], f) for f in files}, True
    by_name = sorted(files, key=lambda f: ([int(x) if x.isdigit() else x for x in re.split(r'(\d+)', f.stem.lower())], f.name))
    return {f: float(i) for i, f in enumerate(by_name)}, False


def frame_ev(ex):
    """Relative exposure value log2(exp * iso / fnumber^2) from EXIF, or None if exposure is unknown."""
    exp = float(ex.get('exposure') or 0)
    if exp <= 0:
        return None
    iso = float(ex.get('iso') or 100)
    fn = float(ex.get('fnumber') or 2.8)
    if fn <= 0:
        fn = 2.8
    return float(np.log2(max(exp * iso / (fn * fn), 1e-12)))


# ---------------------------------------------------------------- 16-bit linear proxy IO (sqrt-encoded PNG)
def write_proxy(path, lin):
    """Save linear float32 RGB [0..1.99] as sqrt-encoded 16-bit PNG (Unicode-safe path)."""
    u16 = np.clip(np.sqrt(np.clip(lin, 0.0, 1.99) / 2.0) * 65535.0 + 0.5, 0, 65535).astype(np.uint16)
    ok, buf = cv2.imencode('.png', u16[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 1])
    if not ok:
        raise RuntimeError(f'không ghi được proxy {path}')
    buf.tofile(str(path))


def read_proxy_u16(path):
    """The proxy as it is stored (sqrt-encoded uint16 RGB): half the memory of the linear picture."""
    raw = np.fromfile(str(path), dtype=np.uint8)
    img = cv2.imdecode(raw, cv2.IMREAD_UNCHANGED)
    if img is None:
        raise RuntimeError(f'không đọc được proxy {path}')
    if img.ndim == 2:
        img = np.dstack([img] * 3)
    return np.ascontiguousarray(img[..., 2::-1])


def proxy_linear(u16):
    rgb = u16.astype(np.float32) / 65535.0
    return 2.0 * (rgb * rgb)


def read_proxy(path):
    """Load sqrt-encoded 16-bit PNG back into linear float32 RGB."""
    return proxy_linear(read_proxy_u16(path))


# ---------------------------------------------------------------- frame stats
def frame_stats(lin, sky):
    """Measure representative sky/overall luminance and sky RGB median on a downsampled view."""
    s = max(1, lin.shape[1] // 320)
    a = lin[::s, ::s]
    m = sky[::s, ::s] > 0.85
    lum_all = float(np.maximum(np.median(trails._lum(a)), 1e-6))
    if m.sum() >= 64:
        px = a[m]
        lum_sky = float(np.maximum(np.median(trails._lum(px)), 1e-6))
        rgb_sky = [float(max(v, 1e-6)) for v in np.median(px, axis=0)]
    else:
        lum_sky = lum_all
        rgb_sky = [float(max(v, 1e-6)) for v in np.median(a.reshape(-1, 3), axis=0)]
    return {'lum_sky': lum_sky, 'lum_all': lum_all, 'rgb_sky': rgb_sky}


# ---------------------------------------------------------------- deflicker & Holy Grail
def _robust_smooth(y, sigma):
    """Two-pass outlier-resistant Gaussian smoothing on linearly detrended data so dawn/dusk ramps keep exact endpoints."""
    n = len(y)
    if n < 3 or sigma <= 0.1:
        return y.copy()
    x = np.arange(n, dtype=np.float64)
    slope, intercept = np.polyfit(x, y, 1)
    line = slope * x + intercept
    r0 = y - line
    s = gaussian_filter1d(r0, sigma=sigma, mode='nearest')
    for _ in range(2):
        r = r0 - s
        mad = 1.4826 * float(np.median(np.abs(r - np.median(r)))) + 1e-4
        w = np.clip(r0, s - 2.5 * mad, s + 2.5 * mad)
        s = gaussian_filter1d(w, sigma=sigma, mode='nearest')
    return line + s


def has_hg_steps(frames_meta):
    """True when consecutive frames change exposure/ISO/aperture by more than ~0.12 EV."""
    for a, b in zip(frames_meta, frames_meta[1:]):
        if _is_hg_step(a, b):
            return True
    return False


def _is_hg_step(a, b):
    ea, eb = a.get('ev'), b.get('ev')
    if ea is None or eb is None:
        return False
    changed = (abs((b.get('exp') or 0) - (a.get('exp') or 0)) > 1e-4
               or int(b.get('iso') or 0) != int(a.get('iso') or 0)
               or abs((b.get('fnumber') or 0) - (a.get('fnumber') or 0)) > 0.05)
    return changed and abs(eb - ea) > 0.12


def compute_deflicker(frames_meta, params):
    """Compute per-frame EV compensation and WB gains for Holy Grail + Deflicker.

    -> {'ev': list[float], 'wb': list[[r,g,b]], 'raw_curve': list[float],
        'final_curve': list[float], 'has_hg': bool, 'steps': list[int]}
    """
    n = len(frames_meta)
    if n == 0:
        return {'ev': [], 'wb': [], 'raw_curve': [], 'final_curve': [], 'has_hg': False, 'steps': []}
    p = {**DEFAULTS, **{k: v for k, v in (params or {}).items() if v is not None}}
    lum = np.array([max(float(m.get('lum_sky') or m.get('lum_all') or 1e-6), 1e-6) for m in frames_meta], np.float64)
    L = np.log2(lum)
    diffs = np.diff(L) if n > 1 else np.zeros(0, np.float64)
    steps = [i for i in range(1, n) if _is_hg_step(frames_meta[i - 1], frames_meta[i])]
    step_set = set(steps)

    # 1. Holy Grail step leveling
    hg_strength = float(np.clip(p.get('holy_grail', 0.0), 0.0, 1.0))
    hg_ev = np.zeros(n, np.float64)
    if steps and hg_strength > 0:
        jumps = np.zeros(n, np.float64)
        for i in steps:
            d_ev = float(frames_meta[i]['ev'] - frames_meta[i - 1]['ev'])
            # estimate local natural drift from nearby non-step differences
            near = [diffs[j] for j in range(max(0, i - 4), min(len(diffs), i + 3)) if (j + 1) not in step_set]
            drift = float(np.median(near)) if near else 0.0
            measured = float(diffs[i - 1] - drift)
            # clamp close to EXIF delta so lightning/car lamps cannot poison a step
            jumps[i] = float(np.clip(measured, d_ev - 0.6, d_ev + 0.6))
        hg_ev = -np.cumsum(jumps) * hg_strength
        hg_ev -= float(np.median(hg_ev))

    L_hg = L + hg_ev

    # 2. Deflicker
    df_strength = float(np.clip(p.get('deflicker', 0.0), 0.0, 1.0))
    smooth_val = float(np.clip(p.get('deflicker_smooth', 0.35), 0.0, 1.0))
    sigma = 1.5 + 22.0 * smooth_val
    df_ev = np.zeros(n, np.float64)
    if df_strength > 0 and n >= 3:
        target = _robust_smooth(L_hg, sigma)
        df_ev = df_strength * np.clip(target - L_hg, -2.5, 2.5)

    total_ev = hg_ev + df_ev
    final_curve = L + total_ev

    # 3. White-balance deflicker
    wb_strength = float(np.clip(p.get('deflicker_wb', 0.0), 0.0, 1.0))
    wb_gains = np.ones((n, 3), np.float64)
    if wb_strength > 0 and n >= 3:
        rgb = np.array([m.get('rgb_sky') or [1.0, 1.0, 1.0] for m in frames_meta], np.float64)
        rgb = np.maximum(rgb, 1e-6)
        lr = np.log(rgb[:, 0] / rgb[:, 1])
        lb = np.log(rgb[:, 2] / rgb[:, 1])
        sr = _robust_smooth(lr, sigma)
        sb = _robust_smooth(lb, sigma)
        gr = np.exp(wb_strength * np.clip(sr - lr, -0.5, 0.5))
        gb = np.exp(wb_strength * np.clip(sb - lb, -0.5, 0.5))
        g = np.stack([gr, np.ones(n, np.float64), gb], axis=1)
        g /= np.maximum((g @ np.array([0.25, 0.5, 0.25]))[:, None], 1e-9)
        wb_gains = g

    return {
        'ev': [round(float(x), 5) for x in total_ev],
        'wb': [[round(float(c), 5) for c in row] for row in wb_gains],
        'raw_curve': [round(float(x), 5) for x in L],
        'final_curve': [round(float(x), 5) for x in final_curve],
        'has_hg': bool(steps),
        'steps': steps,
    }


# ---------------------------------------------------------------- Holy Grail keyframes (PCHIP)
def clean_keyframes(raw):
    """Sort and deduplicate keyframes: [{'frame': int, 'vals': {key: float}}]."""
    by = {}
    for kf in raw or []:
        try:
            fi = int(kf['frame'])
            vals = {k: float(v) for k, v in (kf.get('vals') or {}).items() if k in GRADE_KEYS}
        except (KeyError, TypeError, ValueError):
            continue
        by[fi] = vals
    return [{'frame': k, 'vals': by[k]} for k in sorted(by)]


def resolve_frame_params(params, frame_idx, n_frames=1):
    """Interpolate GRADE_KEYS between keyframes using monotonic PCHIP (no overshoot)."""
    base = {**DEFAULTS, **{k: v for k, v in (params or {}).items() if v is not None and k != 'keyframes'}}
    kfs = clean_keyframes((params or {}).get('keyframes'))
    if not kfs:
        return base
    if len(kfs) == 1:
        for k, v in kfs[0]['vals'].items():
            base[k] = v
        return base
    xs = np.array([kf['frame'] for kf in kfs], np.float64)
    x = float(np.clip(frame_idx, xs[0], xs[-1]))
    for k in GRADE_KEYS:
        ys = np.array([kf['vals'].get(k, base[k]) for kf in kfs], np.float64)
        if np.allclose(ys, ys[0]):
            base[k] = float(ys[0])
        else:
            interp = PchipInterpolator(xs, ys)
            base[k] = float(interp(x))
    return base


def edit_keyframe(params, frame, key, val, n_frames=1):
    """A colour slider moved with the cursor on `frame`. With keyframes in use the picture follows them alone, so the value
    has to land in one: a frame without a keyframe gets its own, holding what it showed until then.
    -> the keyframes, [] when none are in use"""
    kfs = clean_keyframes((params or {}).get('keyframes'))
    if not kfs or key not in GRADE_KEYS:
        return kfs
    at = next((kf for kf in kfs if kf['frame'] == int(frame)), None)
    if at is None:
        fp = resolve_frame_params(params, frame, n_frames)
        at = {'frame': int(frame), 'vals': {k: float(fp[k]) for k in GRADE_KEYS}}
        kfs.append(at)
    at['vals'][key] = float(val)
    return clean_keyframes(kfs)


# ---------------------------------------------------------------- animated star trails
class TrailState:
    """Progressive star trail accumulator (growing or comet) applied strictly to the sky mask."""

    def __init__(self, mode='none', length=20, fade=0.0, own=False):
        self.own = bool(own)                 # new projects: a star keeps the colour the camera gave it
        self.mode = mode if mode in TRAIL_MODES else 'none'
        self.length = max(1, int(length or 20))
        self.fade = float(np.clip(fade or 0.0, 0.0, 1.0))
        self.acc = None
        self.frame_idx = -1

    def active(self):
        return self.mode != 'none'

    def copy(self):
        c = TrailState(self.mode, self.length, self.fade, self.own)
        c.acc = None if self.acc is None else self.acc.copy()
        c.frame_idx = self.frame_idx
        return c

    @staticmethod
    def _stars(f, own=False):
        """-> (all light above the background, the stars alone in the colour of a star). Adding up the brightest value of each
        channel on its own also adds up the noise, which is stronger in red and blue: sky and trails turned purple with time.
        So the grain stays out, and a star is somewhere between blue, white and orange, never pink (as in trails.star_colour)"""
        d = f - trails.background(f)
        above = np.maximum(d, 0.0)
        y = trails._lum(d)
        grain = 1.4826 * float(np.median(np.abs(y[::4, ::4]))) + 1e-9
        on = y > 1.5 * grain
        w = np.clip((y[on] / grain - 1.5) / 2.5, 0.0, 1.0)
        w *= w * (3.0 - 2.0 * w)
        near = cv2.blur(above, (3, 3))[on] + np.float32(grain)
        if own:
            col = near
        else:
            warm = np.clip(0.5 * np.log(near[:, 0] / near[:, 2]), -0.45, 0.6)
            col = np.stack([np.exp(warm), np.ones_like(warm), np.exp(-warm)], 1)
        stars = np.zeros_like(above)
        stars[on] = col * (trails._lum(above[on]) * w / trails._lum(col))[:, None]
        return above, stars

    def add(self, frame_lin):
        """the stars of one more frame; -> all its light above the background"""
        above, stars = self._stars(frame_lin, self.own)
        decay = 0.05 ** (1.0 / self.length) if self.mode == 'comet' else 1.0 - 0.04 * self.fade
        if self.acc is None or self.acc.shape != frame_lin.shape:
            self.acc = stars
        else:
            old = self.acc if decay == 1.0 else self.acc * np.float32(decay)
            self.acc = np.where((trails._lum(stars) > trails._lum(old))[..., None], stars, old)     # one star, whole
        return above

    def update(self, frame_lin, sky_mask, trail_ev=0.0):
        """add the frame and draw the trails over it, in the sky only"""
        if not self.active():
            return frame_lin
        above = self.add(frame_lin)
        trail = self.acc * np.float32(2.0 ** float(trail_ev))
        shown = (trails._lum(trail) > 0.98 * trails._lum(above))[..., None] & (trail.max(-1, keepdims=True) > 0)
        sky = sky_mask[..., None].astype(np.float32) if sky_mask.ndim == 2 else sky_mask.astype(np.float32)
        return (frame_lin + np.where(shown, trail - above, 0.0) * sky).astype(np.float32)


# ---------------------------------------------------------------- Ken Burns pan & zoom
def _base_box(src_w, src_h, dst_aspect, base_crop=None):
    if base_crop:
        l, t, r, b = [float(x) for x in base_crop]
        x0, y0 = l * src_w, t * src_h
        x1, y1 = (1.0 - r) * src_w, (1.0 - b) * src_h
    else:
        x0, y0, x1, y1 = 0.0, 0.0, float(src_w), float(src_h)
    bw, bh = max(x1 - x0, 2.0), max(y1 - y0, 2.0)
    if dst_aspect and dst_aspect > 0:
        if bw / bh > dst_aspect:
            nw = bh * dst_aspect
            x0 += (bw - nw) / 2.0
            bw = nw
        else:
            nh = bw / dst_aspect
            y0 += (bh - nh) / 2.0
            bh = nh
    return x0, y0, bw, bh


def ken_burns_box(src_w, src_h, dst_aspect, t, params=None, base_crop=None):
    """Return floating-point crop box (x, y, w, h) at progress t in [0..1] without black borders."""
    p = {**DEFAULTS, **{k: v for k, v in (params or {}).items() if v is not None}}
    bx, by, bw, bh = _base_box(src_w, src_h, dst_aspect, base_crop)
    zoom = float(p.get('kb_zoom', 0.0))
    px = float(np.clip(p.get('kb_pan_x', 0.0), -1.0, 1.0))
    py = float(np.clip(p.get('kb_pan_y', 0.0), -1.0, 1.0))
    ease = float(np.clip(p.get('kb_ease', 0.5), 0.0, 1.0))
    if abs(zoom) < 1e-6 and abs(px) < 1e-6 and abs(py) < 1e-6:
        return bx, by, bw, bh
    t = float(np.clip(t, 0.0, 1.0))
    te = t * (1.0 - ease) + (t * t * (3.0 - 2.0 * t)) * ease
    pan_pad = 1.0 + 0.18 * float(np.hypot(px, py))
    if zoom >= 0:
        z0, z1 = pan_pad, pan_pad * (1.0 + zoom)
    else:
        z0, z1 = pan_pad * (1.0 - zoom), pan_pad
    z = z0 + (z1 - z0) * te
    cw, ch = bw / z, bh / z
    # available pan margin at both endpoints so neither end ever hits black
    mx0, my0 = max(0.0, (bw - bw / z0) / 2.0), max(0.0, (bh - bh / z0) / 2.0)
    mx1, my1 = max(0.0, (bw - bw / z1) / 2.0), max(0.0, (bh - bh / z1) / 2.0)
    cx_mid, cy_mid = bx + bw / 2.0, by + bh / 2.0
    cx0, cy0 = cx_mid - px * mx0, cy_mid - py * my0
    cx1, cy1 = cx_mid + px * mx1, cy_mid + py * my1
    cx = cx0 + (cx1 - cx0) * te
    cy = cy0 + (cy1 - cy0) * te
    # final safety clamp inside base box
    cx = float(np.clip(cx, bx + cw / 2.0, bx + bw - cw / 2.0))
    cy = float(np.clip(cy, by + ch / 2.0, by + bh - ch / 2.0))
    return cx - cw / 2.0, cy - ch / 2.0, cw, ch


def ken_burns_warp(img, t, dst_w, dst_h, params=None, base_crop=None):
    """Sub-pixel affine warp from source image to (dst_w, dst_h) with anti-moiré pre-filter for stars."""
    src_h, src_w = img.shape[:2]
    dst_w, dst_h = max(2, int(dst_w)), max(2, int(dst_h))
    x, y, cw, ch = ken_burns_box(src_w, src_h, dst_w / dst_h, t, params, base_crop)
    scale = cw / dst_w
    src = img
    if scale > 1.8:
        sigma = float(np.clip((scale - 1.0) * 0.42, 0.3, 2.5))
        src = cv2.GaussianBlur(img, (0, 0), sigma)
    sx = dst_w / cw
    sy = dst_h / ch
    M = np.array([[sx, 0.0, -x * sx], [0.0, sy, -y * sy]], np.float32)
    interp = cv2.INTER_CUBIC if scale < 1.05 else cv2.INTER_LINEAR
    out = cv2.warpAffine(src, M, (dst_w, dst_h), flags=interp, borderMode=cv2.BORDER_REPLICATE)
    return out


def has_motion(params):
    p = params or {}
    return any(abs(float(p.get(k, 0.0) or 0.0)) > 1e-6 for k in ('kb_zoom', 'kb_pan_x', 'kb_pan_y'))


# ---------------------------------------------------------------- develop one frame
def _tuned(a, ev, sat):
    if sat:
        lum = trails._lum(a)[..., None]
        a = np.maximum(lum + (a - lum) * np.float32(1.0 + sat), 0.0)
    return a * np.float32(2.0 ** ev) if ev else a


def develop_frame(lin, sky, info, frame_params, df_ev=0.0, df_wb=None, trail_state=None):
    """Linear frame -> sRGB [0, 1] using separate sky/land grading and curve matching star trails."""
    p = {**DEFAULTS, **{k: v for k, v in (frame_params or {}).items() if v is not None}}
    x = lin.astype(np.float32, copy=False)
    if df_ev:
        x = x * np.float32(2.0 ** float(df_ev))
    if df_wb is not None:
        g = np.asarray(df_wb, np.float32)
        if np.max(np.abs(g - 1.0)) > 1e-4:
            x = x * g
    if trail_state is not None and trail_state.active():
        x = trail_state.update(x, sky, p.get('trail_ev', 0.0))

    sky_m = sky[..., None].astype(np.float32) if sky.ndim == 2 else sky.astype(np.float32)
    over = trails.gains(p['sky_temp'], p['sky_tint'])
    under = trails.gains(p['ground_temp'], p['ground_tint'])
    is_raw = bool(info.get('is_raw', True))
    own = bool(info.get('own'))              # new projects: sliders at 0 = the frame as the camera shot it (AGENTS.md 0.1)

    if is_raw and not own:
        anchor = info.get('anchor') or {}
        s0 = float(anchor.get('s0', 0.05))
        grey = np.asarray(anchor.get('grey', (1.0, 1.0, 1.0)), np.float32)
        ground_wb = np.asarray(info.get('ground_wb', (1.0, 1.0, 1.0)), np.float32)
        has_land = bool((sky_m < 0.99).any())
        sky_part = _tuned(x * grey, p['sky_ev'], p['sky_sat']) * over
        if has_land:
            land_part = _tuned(trails.lamp_light(x * ground_wb) * under, p['ground_ev'], p['ground_sat'])
            x = sky_part * sky_m + land_part * (1.0 - sky_m)
        else:
            x = sky_part
        if p['exposure']:
            x = x * np.float32(2.0 ** p['exposure'])
        y = mwlayers.curve_colour(np.maximum(x, 0.0), s0)
        if has_land:
            y = y + (np.minimum(mwlayers.curve(np.maximum(x, 0.0), s0), 1.0) - y) * (1.0 - sky_m)
        y = np.minimum(y, 1.0)
    else:
        # all sliders at 0 leaves the picture unchanged: JPG / rendered TIFF, and RAW in new projects
        sky_part = _tuned(x, p['sky_ev'], p['sky_sat']) * over
        has_land = bool((sky_m < 0.99).any())
        if has_land:
            land_part = _tuned(x * under, p['ground_ev'], p['ground_sat'])
            x = sky_part * sky_m + land_part * (1.0 - sky_m)
        else:
            x = sky_part
        if p['exposure']:
            x = x * np.float32(2.0 ** p['exposure'])
        y = mwlayers.srgb(x) if is_raw else np.power(np.clip(x, 0.0, 1.0), np.float32(1.0 / 2.2))

    # skip nightscape.grade when all grade sliders are neutral
    if p.get('tap') is not None:
        p['tap']['raw'] = y
    if any(abs(float(p.get(k, 0.0))) > 1e-6 for k in ('contrast', 'highlights', 'shadows', 'whites', 'blacks', 'temp', 'tint_gm', 'saturation')):
        y = nightscape.grade(y, p)
    y = curves.apply(y, p, sky_m)
    return np.clip(y, 0.0, 1.0).astype(np.float32)
