"""One picture of the Milky Way above a landscape, opened as a file (milkyway.py does the picture work).

'mw_split'  finds the skyline and the plane of the Milky Way, sets black level and white balance
'mw_finish' develops sky and land in one of the looks"""
import json

import cv2
import numpy as np

from . import milkyway, nightscape
from .imageio import load_fits_rgb, write_fits_rgb, write_jpg, write_tif16
from .pano import star_white_balance
from .stages import _need, stage
from .widesolve import build_index, detect, solve_frame

ENOUGH = 20                     # matched stars that make a solution sure; wrong ones stop at 6


def stack_edges(a, most=0.03):
    """Columns and rows to drop on each side: where a stack has fewer frames the noise is higher. -> top, bottom, left, right"""
    lum = a.mean(2)
    d = np.abs(lum[:-1, :-1] - lum[1:, 1:])
    out = []
    for prof in (np.median(d, 1), np.median(d, 0)):
        n = len(prof)
        lim = int(most * n)
        p = cv2.blur(prof.astype(np.float32)[None], (5, 1))[0]
        for q in (p, p[::-1]):
            bad = np.nonzero(q[:lim] > 1.25 * np.median(q[lim:3 * lim]) + 1e-9)[0]
            out.append(int(bad[-1]) + 3 if len(bad) else 0)
    return out


def solve_wide(half, meta, log, pct=lambda *_: None):
    """Wide-angle plate solve. Focal length and pixel size are tried first when known; without them every usual angle of
    view is tried. -> solution with the size it belongs to, or None"""
    h, w = half.shape
    xy = detect(half, 400)
    if len(xy) < 16:
        return None, xy
    cat, idx = build_index()
    pts = xy[:150, :2].astype(np.float64)
    tries = []                                                  # focal length / width of the sensor
    f = float(meta.get('focal') or 0)
    if f:
        full_w = meta.get('full_width') or 2 * w
        sensors = [float(meta['pixelsize']) * 1e-3 * full_w] if meta.get('pixelsize') else []
        tries = [f / s for s in sensors + [36., 23.5, 17.3, 13.2]]
    tries += [.36 * 1.2 ** i for i in range(11)]
    done = []
    for k, t in enumerate(tries):
        if any(abs(t / d - 1) < .05 for d in done):
            continue
        done.append(t)
        pct(10 + 60 * k / len(tries), 'định vị dải Ngân Hà')
        s = solve_frame(pts, w, h, t * w, cat, idx)
        if s and s['stars'] >= ENOUGH:
            s.update(w=w, h=h)
            log(f"   định vị được theo {s['stars']} sao, góc nhìn ngang {2 * np.degrees(np.arctan(w / 2 / s['f'])):.0f}°")
            return s, xy
    return None, xy


@stage('mw_split', version=1)
def st_mw_split(ctx, p, art):
    a = load_fits_rgb(_need(art, 'linear', 'mw_split'))
    if float(np.abs(a[::9, ::9, 0] - a[::9, ::9, 2]).max()) < 1e-6:
        raise RuntimeError('ảnh đen trắng: kiểu Dải Ngân Hà cần ảnh màu')

    def pct(v, label):
        ctx.log(f'   %% {int(v)} {label}')
    full_width = a.shape[1]
    t, b, l, r = stack_edges(a)
    if t or b or l or r:
        a = a[t:a.shape[0] - b, l:a.shape[1] - r]
        ctx.log(f'   cắt viền stack: trên {t}, dưới {b}, trái {l}, phải {r} điểm ảnh')
    h, w = a.shape[:2]
    half = cv2.resize(a.mean(2), (w // 2, h // 2), interpolation=cv2.INTER_AREA).astype(np.float32) * 65535
    meta = art.get('meta', {})
    sol, xy = solve_wide(half, {**meta, 'full_width': full_width, **{k: p[k] for k in ('focal', 'pixelsize') if p.get(k)}},
                         ctx.log, pct)
    if sol is None:
        ctx.log(f'   ! không định vị được ({len(xy)} sao): app tìm dải Ngân Hà theo độ sáng')
    pct(75, 'tìm đường chân trời')
    row, clear = milkyway.skyline(a, xy[:, :2] / [w // 2, h // 2] if len(xy) else np.zeros((0, 2)))
    m = milkyway.line_mask(row, clear, w, h)
    ctx.log(f'   đất chiếm {100 * float((m < .5).mean()):.0f} % ảnh; mép rõ ở {100 * float((clear > .45).mean()):.0f} % bề ngang')
    black = np.percentile(a[::4, ::4].reshape(-1, 3), .05, axis=0).astype(np.float32)
    a = np.maximum(a - black * .95, 0)
    top = max(float(np.percentile(a[::4, ::4], 99.99)), 1e-6)
    a = a * star_white_balance(a / top, m, .9, ctx.log)
    a /= max(float(np.percentile(a[::3, ::3], 99.9)) * 1.3, 1e-6)
    out, mask, info = ctx.work / 'split.fits', ctx.work / 'sky_mask.png', ctx.work / 'sky.json'
    write_fits_rgb(out, np.clip(a + milkyway.PEDESTAL, 0, 1))
    cv2.imencode('.png', (m * 65535).astype(np.uint16))[1].tofile(str(mask))
    info.write_text(json.dumps({'sol': sol, 'line': [round(float(v), 4) for v in row], 'clear': [round(float(v), 2) for v in clear]}),
                    encoding='utf-8')
    pct(100, '')
    return {'linear': str(out), 'sky_mask': str(mask), 'sky_info': str(info), 'meta': {**meta, 'solved': sol is not None}}


def load_inputs(linear, starless, mask, info):
    """-> picture, starless picture, sky mask, plate solution or None"""
    with open(info, encoding='utf-8') as fh:
        sol = json.load(fh).get('sol')
    rgb, sl, m = load_fits_rgb(linear), load_fits_rgb(starless), nightscape.load_mask(mask)
    if rgb.shape != sl.shape or rgb.shape[:2] != m.shape:
        raise RuntimeError(f'ảnh {rgb.shape[1]}x{rgb.shape[0]}, ảnh không sao và mặt nạ trời lệch cỡ')
    return rgb, sl, m, sol


@stage('mw_finish', version=1)
def st_mw_finish(ctx, p, art):
    rgb, sl, m, sol = load_inputs(*(_need(art, k, 'mw_finish') for k in ('linear', 'starless', 'sky_mask', 'sky_info')))
    final = milkyway.finish(rgb, sl, m, sol, p, ctx.log)
    out = ctx.work / 'finish.tif'
    write_tif16(out, final)
    write_jpg(ctx.work / 'preview.jpg', final, 90, 1600)
    return {'image': str(out)}
