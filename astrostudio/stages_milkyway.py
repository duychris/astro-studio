"""One picture of the Milky Way above a landscape, opened as a file (milkyway.py does the picture work).

'mw_split'  finds the skyline and the plane of the Milky Way, sets black level and white balance
'mw_layers' puts the clean file under one curve; its sliders edit each region (mwlayers.py), new projects use it
'mw_finish' develops sky and land in one of the looks (older projects)"""
import json
from pathlib import Path

import cv2
import numpy as np

from . import camera, colour, lens, milkyway, mwlayers, nightscape, seethrough, sensor, starwhite
from .imageio import load_fits_rgb, write_fits_rgb, write_jpg, write_tif16
from .pano import star_white_balance
from .stages import _need, stage
from .widesolve import build_index, detect, solve_frame, solve_loose

ENOUGH = 20                     # matched stars that make a solution sure; wrong ones stop at 6
LENSES = [.36 * 1.2 ** i for i in range(11)]        # focal length / width of the frame, for a camera whose pixels nobody knows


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


def with_land(a, land, m):
    """Star-aligned stack + the same frames stacked as shot (fixed tripod) -> one picture: the aligned one wherever the
    turning land did not smear into it, the other below the skyline and wherever they disagree (smeared ridge, lamps)."""
    h, w = m.shape
    s = (max(64, w // 4), max(64, h // 4))
    la, lb = (cv2.medianBlur(cv2.resize(x.mean(2), s, interpolation=cv2.INTER_AREA).astype(np.float32), 5) for x in (a, land))
    sky = cv2.resize(m, s, interpolation=cv2.INTER_AREA) > .99
    noise = float(np.median(np.abs(la - cv2.GaussianBlur(la, (0, 0), 2))[sky])) * 1.5 if sky.any() else 1e-4
    bad = (np.abs(la - lb) > .12 * np.maximum(lb, 0) + 4 * noise).astype(np.uint8)
    bad = cv2.dilate(bad, np.ones((5, 5), np.uint8)).astype(np.float32)
    near = cv2.erode((cv2.resize(m, s, interpolation=cv2.INTER_AREA) > .5).astype(np.uint8),
                     np.ones((max(3, s[1] // 8) | 1, 3), np.uint8)) == 0     # the smear of a turning land reaches only so high
    bad = bad * near
    wb = cv2.resize(np.clip(cv2.GaussianBlur(bad, (0, 0), 3) * 2, 0, 1), (w, h), interpolation=cv2.INTER_LINEAR)
    wb = np.maximum(wb, 1 - m)[..., None]
    return (a * (1 - wb) + land * wb).astype(np.float32)


def land_line(half, land, h, w, cloud=False):
    """Skyline of a fixed-tripod set: drawn on the land stack, kept near where the stars of the aligned stack end. A point
    that is a star in the aligned stack and a point in the land stack too is a lamp, not a star."""
    hb = cv2.resize(land.mean(2), (w // 2, h // 2), interpolation=cv2.INTER_AREA).astype(np.float32)
    xy = detect(half * 65535, 3000)[:, :2]
    if len(xy):
        pa, pb = half - cv2.medianBlur(half, 5), hb - cv2.medianBlur(hb, 5)
        q = xy.astype(int)
        xy = xy[pb[q[:, 1], q[:, 0]] < .3 * pa[q[:, 1], q[:, 0]]] * 2
    lo, hi = milkyway.star_floor(xy, w, h, slack=-.06), milkyway.star_floor(xy, w, h, slack=.14)
    stars = xy / [w, h] if len(xy) else np.zeros((0, 2))
    row, clear = milkyway.skyline(land, stars, floor=hi, ceil=lo, cloud=cloud)
    if hi is not None:                           # where the line sits on the bound, the stars ended at a cloud: let it go lower
        pinned = cv2.dilate((np.abs(row - hi) < .01).astype(np.uint8)[None], np.ones((1, milkyway.COLS // 40 | 1), np.uint8))[0] > 0
        if pinned.any():
            row, clear = milkyway.skyline(land, stars, floor=np.where(pinned, hi + .2, hi), ceil=lo, cloud=cloud)
    return no_pits(row, hb), clear


def no_pits(row, lum):
    """A narrow pit in the skyline with a dark ridge between the sky and what shines in it is not a valley but something
    lit on the land: a tent, a house. lum: brightness of the land stack. -> the line, closed over such pits"""
    n = len(row)
    r = np.asarray(row, np.float32)
    k = np.ones((1, n // 5 | 1), np.uint8)
    lid = cv2.dilate(cv2.erode(r[None], k, borderType=cv2.BORDER_REPLICATE), k, borderType=cv2.BORDER_REPLICATE)[0]
    H = 1000
    g = cv2.resize(lum, (n, H), interpolation=cv2.INTER_AREA)
    g = g - np.percentile(g, .2)
    m, lab = cv2.connectedComponents((r - lid > .004).astype(np.uint8)[None])
    for i in range(1, m):
        on = lab[0] == i
        if (r - lid)[on].max() < .02:
            continue
        top, end = int(lid[on].mean() * H), int(r[on].max() * H)
        v = cv2.blur(np.median(g[:, on], 1).astype(np.float32)[:, None], (1, 5))[:, 0]
        sky = v[max(0, top - 40):max(1, top - 15)].max()
        q = np.maximum(v[max(0, top - 15):max(end, top + 1)], 1e-6)
        under = np.maximum.accumulate(q[::-1])[::-1]                # the brightest thing below each row
        if ((q < .3 * sky) & (under > 3 * q) & (under > .1 * sky)).any():
            r = np.where(on, lid, r)
    return r


def solve_wide(half, meta, log, pct=lambda *_: None, frame=None, any_lens=False):
    """Wide-angle plate solve. Focal length and pixel size are tried first when known; without them every usual angle of
    view is tried. frame: width, height of the whole frame and the corner of this cut in it, in pixels of half.
    any_lens: nothing found that way, so searched once more in a way that leaves no gap between those angles.
    -> solution with the size it belongs to, or None"""
    h, w = half.shape
    xy = detect(half, 400)
    if len(xy) < 16:
        return None, xy
    cat, idx = build_index()
    pts = xy[:150, :2].astype(np.float64)
    cut = None
    if frame and tuple(frame) != (w, h, 0, 0):
        cut = [frame[2], frame[3], w, h]
        pts = pts + frame[2:]
        w, h = frame[:2]
    tries = []                                                  # focal length / width of the sensor
    f = float(meta.get('focal') or 0)
    if f:
        full_w = meta.get('full_width') or 2 * w
        sensors = [float(meta['pixelsize']) * 1e-3 * full_w] if meta.get('pixelsize') else []
        tries = [f / s for s in sensors + [36., 23.5, 17.3, 13.2]]
    tries += LENSES
    done, plan = [], []
    for t in tries:
        if not any(abs(t / d - 1) < .05 for d in done):
            done.append(t)
            plan.append((solve_frame, t))
    if any_lens:
        plan += [(solve_loose, t) for t in LENSES]
    for k, (solve, t) in enumerate(plan):
        pct(10 + 30 * k / len(plan), 'định vị dải Ngân Hà')
        s = solve(pts, w, h, t * w, cat, idx)
        if s and s['stars'] >= ENOUGH:
            s.update(w=w, h=h, **({'cut': cut} if cut else {}))
            log(f"   định vị được theo {s['stars']} sao, góc nhìn ngang {2 * np.degrees(np.arctan(w / 2 / s['f'])):.0f}°")
            return s, xy
    return None, xy


def white_lamps(a, lo=.6, hi=.95, warm=(1., .93, .80)):
    """Lamps too bright for the camera -> warm white, as the eye sees them. Near the top one channel reaches the
    ceiling before the others (green first in a camera, red and blue after the white balance) and the lamp turns pink."""
    mx = a.max(2)
    # green burnt in some frames only: the mean is not at the top, but green stays under red and blue (pink, purple)
    pink = np.clip(np.minimum(a[..., 0], a[..., 2]) - a[..., 1], 0, None) * np.clip((mx - .1) / .2, 0, 1)
    a = a.copy()
    a[..., 1] += cv2.GaussianBlur(pink.astype(np.float32), (0, 0), .8)
    w = cv2.GaussianBlur(np.clip((mx - lo) / (hi - lo), 0, 1).astype(np.float32), (0, 0), 1.2)
    if not w.any():
        return a, w
    k = w[..., None]
    return np.minimum(a * (1 - k) + a.max(2, keepdims=True) * np.float32(warm) * k, 1).astype(np.float32), w


def flat_sky(a, m, deg=3, above=.016, log=print):
    """No flats: vignetting and light pollution together, divided out of the sky. A smooth model under the sky (a lower
    envelope, so the band and the stars do not pull it up) is fitted in log; below a line a little above the skyline the
    model keeps the value it has there, so the light over the ridge is not blown up and sky and land stay one piece."""
    h, w = m.shape
    f = max(4, w // 300)
    hs, ws = h // f, w // f
    small = np.stack([np.median(a[:hs * f, :ws * f, c].reshape(hs, f, ws, f).transpose(0, 2, 1, 3).reshape(hs, ws, -1), 2)
                      for c in range(3)], 2)
    small = cv2.medianBlur(small.astype(np.float32), 5)
    er = max(3, int(.012 * w / f) | 1)
    sky = cv2.erode((cv2.resize(m, (ws, hs), interpolation=cv2.INTER_AREA) > .99).astype(np.uint8), np.ones((er, er), np.uint8)) > 0
    if sky.sum() < 200:
        log('   ! quá ít trời để gỡ tối góc: bỏ qua')
        return a
    yy, xx = np.mgrid[0:hs, 0:ws]
    X, Y = (xx - ws / 2) / (ws / 2), (yy - hs / 2) / (hs / 2)
    def terms(d):
        return np.stack([(X ** i * Y ** j).ravel() for i in range(d + 1) for j in range(d + 1 - i)], 1)

    def fit(z, T, low=True):
        M, wt = T[sky.ravel()], np.ones(len(z))
        for _ in range(15):
            co = np.linalg.lstsq(M * wt[:, None], z * wt, rcond=None)[0]
            r = z - M @ co
            s = 1.4826 * float(np.median(np.abs(r))) + 1e-6
            wt = np.where(r > 0, 1 / (1 + (r / s) ** 2), 1.) if low else 1 / (1 + (r / (2 * s)) ** 2)
        return (T @ co).reshape(hs, ws)
    # the shape (vignetting is grey) from the brightness; the colour of the light dome may only tilt across the frame
    lum = np.maximum(small.mean(2), 1e-6)
    BL = np.exp(fit(np.log(lum.ravel()[sky.ravel()]), terms(deg)))
    B = np.stack([BL * np.exp(fit(np.log(np.maximum(small[..., c] / lum, 1e-6)).ravel()[sky.ravel()], terms(deg), False))
                  for c in range(3)], 2).astype(np.float32)
    Bf = cv2.resize(B, (w, h), interpolation=cv2.INTER_CUBIC)
    on = m > .5                                                                 # the lowest sky of every column
    ys = np.clip(np.where(on.any(0), h - 1 - np.argmax(on[::-1], 0), 0).astype(np.float32) - above * h, 0, h - 1)
    ys = cv2.GaussianBlur(ys[None], (0, 0), .005 * w)[0].astype(int)
    idx = np.minimum(np.arange(h)[:, None], ys[None, :])
    Bc = Bf[idx, np.arange(w)[None, :]]
    under = (np.arange(h)[:, None] > ys[None, :]).astype(np.float32)[..., None]
    Bc = Bc * (1 - under) + cv2.GaussianBlur(Bc, (0, 0), .006 * w) * under
    lvl = float(np.median(B[sky].mean(1)))
    log(f'   gỡ tối góc và ô nhiễm: góc trên còn {100 * float(B[1, 1].mean() / B[hs // 3, ws // 2].mean()):.0f} % sáng so với giữa')
    return (a / np.maximum(Bc, 1e-6) * lvl).astype(np.float32)


def painted_sky(file, w, h, frame=None):
    """The land the user painted (white in a PNG that covers the whole frame) -> sky mask of this w x h cut, 1 = sky.
    frame: width and height of the whole frame, left and top of the cut in it. No file: every pixel is sky."""
    if not file:
        return np.ones((h, w), np.float32)
    land = cv2.imdecode(np.fromfile(str(file), np.uint8), cv2.IMREAD_GRAYSCALE)
    if land is None:
        raise RuntimeError('không đọc được vùng đất đã tô: tô lại ở trang Kiểm tra khung')
    W, H, x0, y0 = [int(round(v)) for v in frame] if frame else (w, h, 0, 0)
    k = land.shape[1] / land.shape[0] / (W / H)
    if not .6 < k < 1.7:
        raise RuntimeError('vùng đất đã tô không khớp khung ảnh: tô lại ở trang Kiểm tra khung')
    if abs(k - 1) > .03:                         # the camera's own small picture can be a 16:9 cut out of the middle
        y, x = (int(round(land.shape[0] * (k - 1) / 2)), 0) if k > 1 else (0, int(round(land.shape[1] * (1 / k - 1) / 2)))
        land = cv2.copyMakeBorder(land, y, y, x, x, cv2.BORDER_REPLICATE)
    big = cv2.resize(land.astype(np.float32) / 255, (W, H), interpolation=cv2.INTER_LINEAR)
    big = cv2.copyMakeBorder(big, 0, max(0, y0 + h - H), 0, max(0, x0 + w - W), cv2.BORDER_REPLICATE)[y0:y0 + h, x0:x0 + w]
    m = 1 - cv2.GaussianBlur(big, (0, 0), max(1., .0015 * w))                      # the brush is round and soft, the paste as well
    return np.where(m > .998, 1, np.where(m < .002, 0, m)).astype(np.float32)


def true_dark(a):
    """Where a picture is as dark as its own noise, one point has no colour to tell: cutting off what lies below 0 there gives red
    and blue light nobody photographed. The colour of the few points around it is used, its own brightness is kept."""
    low = np.stack([cv2.GaussianBlur(a[..., c], (0, 0), 6) for c in range(3)], -1)
    lum, soft = a.mean(2), low.mean(2)
    dark = soft < np.percentile(soft[::4, ::4], 10)
    noise = 1.4826 * float(np.median(np.abs((a[..., 0] - low[..., 0])[dark]))) + 1e-9
    t = np.clip((soft / noise - 4) / 8, 0, 1)
    w = (1 - t * t * (3 - 2 * t))[..., None].astype(np.float32)
    low = np.maximum(low, 0)
    own = low * (np.maximum(lum, 0) / np.maximum(low.mean(2), 1e-9))[..., None]
    return (a + (own - a) * w).astype(np.float32)


def behind_trees(ctx, art, a, land, m, sol, box, pct, ease=False, even=False, town=False):
    """seethrough.rebuild(), or None when the frames are not there any more or do not tell: the picture is made all the same"""
    note = Path(art['frames_note'])
    if not note.exists():
        return None
    try:
        first = json.loads(note.read_text(encoding='utf-8')).get('first')
        shots = seethrough.Shots(note, box, a.shape[1], a.shape[0], sol, first and Path(first))
        if not all(f.exists() for f in shots.files):
            ctx.log('   ! không còn đủ ảnh gốc để dựng trời sau cây: ghép đất như trước')
            return None
        got = seethrough.rebuild(ctx, shots, a, land, m, pct, ease, even, town)
    except (OSError, RuntimeError, ValueError, MemoryError, IndexError, ArithmeticError, cv2.error) as e:
        ctx.log(f'   ! không dựng được trời sau cây ({type(e).__name__}: {e}): ghép đất như trước')
        return None
    if got is None and sol is None:
        ctx.log('   ! không định vị được sao nên không dựng được trời sau cây: ghép đất như trước')
    return got


@stage('mw_split', version=1)
def st_mw_split(ctx, p, art):
    a = load_fits_rgb(_need(art, 'linear', 'mw_split'))
    if float(np.abs(a[::9, ::9, 0] - a[::9, ::9, 2]).max()) < 1e-6:
        raise RuntimeError('ảnh đen trắng: kiểu Dải Ngân Hà cần ảnh màu')

    def pct(v, label):
        ctx.log(f'   %% {int(v)} {label}')
    full_height, full_width = a.shape[:2]
    land = load_fits_rgb(art['land_stack']) if art.get('land_stack') else None
    if land is not None and land.shape != a.shape:
        ctx.log(f'   ! stack đất {land.shape[1]}x{land.shape[0]} lệch cỡ ảnh: bỏ qua')
        land = None
    t, b, l, r = stack_edges(a)
    if t or b or l or r:
        a = a[t:a.shape[0] - b, l:a.shape[1] - r]
        land = None if land is None else land[t:land.shape[0] - b, l:land.shape[1] - r]
        ctx.log(f'   cắt viền stack: trên {t}, dưới {b}, trái {l}, phải {r} điểm ảnh')
    h, w = a.shape[:2]
    half = cv2.resize(a.mean(2), (w // 2, h // 2), interpolation=cv2.INTER_AREA).astype(np.float32) * 65535
    meta, fr = art.get('meta', {}), art.get('frame')
    known = {**meta, 'full_width': full_width, **{k: p[k] for k in ('focal', 'pixelsize') if p.get(k)}}
    frame = [v / 2 for v in (fr[0], fr[1], fr[2] + l, fr[3] + t)] if fr else None
    wide = bool(p.get('any_lens'))
    sol, xy = solve_wide(half, known, ctx.log, pct, frame, wide)
    if sol is None:
        ctx.log(f'   ! không định vị được ({len(xy)} sao): app tìm dải Ngân Hà theo độ sáng')
    own = 'ground' in p                          # the user paints the land ('' = no land); without the key: an older project, the app looks for it
    pct(42, 'lấy vùng đất đã tô' if own else 'tìm đường chân trời')
    if own and not p['ground']:
        land = None                              # one stack, aligned on the stars, nothing pasted into it
    if land is not None:                         # fixed tripod: the land from the frames stacked as shot, the sky from the star-aligned stack
        if not own:
            land = land * (np.median(a[::4, ::4], (0, 1)) / np.maximum(np.median(land[::4, ::4], (0, 1)), 1e-9)).astype(np.float32)
    if own:
        m = painted_sky(p['ground'] and ctx.work.parent.parent / p['ground'], w, h, [fr[0], fr[1], fr[2] + l, fr[3] + t] if fr else [full_width, full_height, l, t])
        if (m > .99).mean() < .02:
            raise RuntimeError('vùng đất đã tô phủ gần hết ảnh: xoá bớt ở trang Kiểm tra khung')
        row = cv2.resize((m > .5).mean(0).astype(np.float32)[None], (milkyway.COLS, 1), interpolation=cv2.INTER_AREA)[0]
        clear = np.ones(milkyway.COLS)
        if land is not None:                     # both stacks on one scale, one number for all channels: the land keeps its colour
            on = m[::4, ::4] > .99
            land = land * np.float32(np.median(a[::4, ::4][on]) / max(float(np.median(land[::4, ::4][on])), 1e-9))
    elif land is None:
        row, clear = milkyway.skyline(a, xy[:, :2] / [w // 2, h // 2] if len(xy) else np.zeros((0, 2)),
                                    cloud=bool(p.get('cloud')))
    else:
        row, clear = land_line(half / 65535, land, h, w, cloud=bool(p.get('cloud')))
    if not own:
        m = milkyway.line_mask(row, clear, w, h)
    if sol is None and p.get('sky_first'):       # the lamps of a town outshine every star: once more with the land hidden
        sky = cv2.resize(m, (w // 2, h // 2), interpolation=cv2.INTER_AREA) > .98
        if sky.any() and not sky.all():
            ctx.log('   thử định vị lại, chỉ dùng phần trời')
            sol, _ = solve_wide(np.where(sky, half, np.median(half[sky])).astype(np.float32), known, ctx.log, pct, frame, wide)
    built = None
    if own and p['ground'] and p.get('see_through') and art.get('frames_note'):
        built = behind_trees(ctx, art, a, land, m, sol, [fr[0], fr[1], fr[2] + l, fr[3] + t] if fr else [full_width, full_height, l, t], pct, int(p['see_through']) > 1, int(p['see_through']) > 2,
                             int(p['see_through']) > 3)
    if built is not None:
        a, m = built
        row = cv2.resize((m > .5).mean(0).astype(np.float32)[None], (milkyway.COLS, 1), interpolation=cv2.INTER_AREA)[0]
    elif land is not None:
        a = with_land(a, land, m)
        ctx.log('   đất lấy từ stack không căn sao (máy đứng yên): núi và cây giữ nét')
    if not own:
        ctx.log(f'   đất chiếm {100 * float((m < .5).mean()):.0f} % ảnh; mép rõ ở {100 * float((clear > .45).mean()):.0f} % bề ngang')
    elif p['ground']:
        ctx.log(f'   giữ đất theo vùng đã tô: {100 * float((m < .5).mean()):.0f} % ảnh')
    else:
        ctx.log('   không tô đất: cả ảnh là trời, ghép theo sao')
    if own:                                      # the shadows are what the stack was made for: nothing is taken off them
        a = np.maximum(true_dark(a) if meta.get('below_black') else a, 0)
    else:
        black = np.percentile(a[::4, ::4].reshape(-1, 3), .05, axis=0).astype(np.float32)
        a = np.maximum(a - black * .95, 0)
    unit = 1.
    if own:                                      # the maker's colours and nothing else, or those the file came with
        source = p.get('colour')
        if isinstance(source, str) and Path(source).is_dir():        # a folder was given as the lights
            source = str(next(iter(starwhite.some([source], 1)), source))
        got = colour.maker(source, meta, ctx.log)
        raw = None if got is None else Path(source)
        if got is not None:
            burnt = 1. if meta.get('light') else sensor.burnt_level(raw, a)
            if burnt is None:
                ctx.log('   ! không so được độ sáng bản stack với tấm RAW: lấy điểm sáng nhất làm mức cháy sáng')
                burnt = max(float(a.max()), 1e-6)
            else:
                ctx.log(f'   độ sáng: đúng như tấm RAW lúc chụp, mức cháy sáng của cảm biến nằm ở {burnt:.2f} trong bản stack')
            if p.get('balance'):                 # the sky by its stars, the land by itself
                pct(80, 'cân màu theo sao')
                file = p['ground'] and ctx.work.parent.parent / p['ground']
                star = starwhite.by_stars(ctx, p['balance'], (lambda W, H: painted_sky(file, W, H)) if file else None, bool(meta.get('file_black')))
                a = starwhite.develop(a, got, burnt, m, star, camera.daylight(raw), ctx.log)
            else:
                a = camera.maker_colour(a, *got, burnt) / np.float32(burnt)
    else:
        top = max(float(np.percentile(a[::4, ::4], 99.99)), 1e-6)
        wb = star_white_balance(a / top, m, .9, ctx.log)
        a = a * wb
    if p.get('colour') and not own:              # the camera's own colours -> real ones
        cam = colour.find(p['colour'], meta, ctx.log)
        if cam is not None:
            top *= float(np.min(wb))
            a = camera.true_colour(np.minimum(a, top), cam, top)     # blown lights stay white, not magenta
    if p.get('fringe'):                          # red and cyan sides of the stars
        a, _ = lens.align_colours(a, m > .9, ctx.log)
    if p.get('flatten') and own:
        g = milkyway.lens_shade(a.mean(2), m, milkyway.galactic_latitude(sol, w // 4, h // 4) if sol else None, bool(p.get('walls')))
        ctx.log(f'   gỡ tối góc: ống kính làm góc tối nhất còn {100 / float(g.max()):.0f} % sáng so với giữa, bù đều cả ba kênh màu')
        a = a * g[..., None]
    elif p.get('flatten'):
        a = flat_sky(a, m, log=ctx.log)
    elif p.get('even') and not own:              # levelled already, by flats or before it was opened: only the colour
        g = lens.even_sky(a, m, ctx.log)
        a = a if g is None else a * g
    if own:                                      # nothing cut off; 'unit' leads back to the brightness of the stack
        unit = max(float(a.max()) * 1.01, 1e-6)
        a /= unit
    else:
        a /= max(float(np.percentile(a[::3, ::3], 99.9)) * 1.3, 1e-6)
    over = np.maximum(a.max(2, keepdims=True), 1) if p.get('whole') and not own else None
    if over is not None:                         # the brightest lights are kept as far apart as they were, not cut off at one level
        a = a / over
    if p.get('lamps') and not own:
        a, lw = white_lamps(a)
        ctx.log(f'   đèn cháy đưa về trắng ấm: {100 * float((lw > .5).mean()):.2f} % ảnh')
    if over is not None:
        a = a * over
        a /= max(float(a.max()) * 1.01, 1.)
    out, mask, info = ctx.work / 'split.fits', ctx.work / 'sky_mask.png', ctx.work / 'sky.json'
    write_fits_rgb(out, np.clip(a + milkyway.PEDESTAL, 0, 1))
    cv2.imencode('.png', (m * 65535).astype(np.uint16))[1].tofile(str(mask))
    info.write_text(json.dumps({'sol': sol, 'line': [round(float(v), 4) for v in row], 'clear': [round(float(v), 2) for v in clear],
                                **({'flat': True} if p.get('flatten') and not own else {}), **({'colour': True} if p.get('colour') else {}), **({'own': True, 'unit': unit} if own else {}),
                                **({'own_band': True} if p.get('own_band') and own else {}),
                                **({'plates': p['plates']} if p.get('plates') and own else {}),
                                **({'see_through': True} if built is not None else {})}),
                    encoding='utf-8')
    pct(100, '')
    return {'linear': str(out), 'sky_mask': str(mask), 'sky_info': str(info), 'meta': {**meta, 'solved': sol is not None}}


def load_inputs(linear, starless, mask, info):
    """-> picture, starless picture, sky mask, plate solution or None, was the sky levelled by mw_split?"""
    with open(info, encoding='utf-8') as fh:
        d = json.load(fh)
    rgb, sl, m = load_fits_rgb(linear), load_fits_rgb(starless), nightscape.load_mask(mask)
    if rgb.shape != sl.shape or rgb.shape[:2] != m.shape:
        raise RuntimeError(f'ảnh {rgb.shape[1]}x{rgb.shape[0]}, ảnh không sao và mặt nạ trời lệch cỡ')
    return rgb, sl, m, d.get('sol'), bool(d.get('flat'))


def shown_as_shot(info):
    """new projects: what the picture is multiplied by to be as bright as the stack; None = an older project with its own curve"""
    return how_shown(info)['unit']


def how_shown(info):
    """What mw_split noted for mwlayers.develop. keep_colour: older projects, was this picture made for the curve that keeps
    colours? unit: see shown_as_shot. own_band, projects made since 2026-12-25: the Milky Way slider raises the light of the band
    alone, not the sky in front of it. see_through: the mask is measured, see seethrough.py, and used as it is. plates: see skyplates.py"""
    with open(info, encoding='utf-8') as fh:
        d = json.load(fh)
    own = bool(d.get('own'))
    return {'keep_colour': bool(d.get('colour')), 'unit': float(d['unit']) if own else None, **({'own_band': True} if d.get('own_band') else {}),
            **({'plates': d['plates']} if d.get('plates') else {}), **({'see_through': True} if d.get('see_through') else {})}


@stage('mw_finish', version=1)
def st_mw_finish(ctx, p, art):
    return _finish(ctx, p, art, 'mw_finish', milkyway.finish)


@stage('mw_layers', version=3)
def st_mw_layers(ctx, p, art):
    return _finish(ctx, {**p, **how_shown(_need(art, 'sky_info', 'mw_layers')), 'masks': mwlayers.load_masks(ctx.root, p, ctx.log)}, art, 'mw_layers', mwlayers.finish)


def _finish(ctx, p, art, name, make):
    rgb, sl, m, sol, flat = load_inputs(*(_need(art, k, name) for k in ('linear', 'starless', 'sky_mask', 'sky_info')))
    final = make(rgb, sl, m, sol, p, ctx.log, flat)
    out = ctx.work / 'finish.tif'
    write_tif16(out, final)
    write_jpg(ctx.work / 'preview.jpg', final, 90, 1600)
    return {'image': str(out)}
