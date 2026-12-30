"""Timelapse pipeline stages:
  timelapse_prep    RAW or JPG/TIF sequence -> 16-bit linear proxies, sky mask, per-frame metadata & EXIF
  timelapse_finish  sliders + keyframes + deflicker -> schedule.json + preview.jpg (< 1 s)
  timelapse_export  proxies (720p) or full-res frames (1080p/4K/orig) -> H.264 MP4 (+ optional JPG sequence)"""
from collections import deque
from concurrent.futures import ThreadPoolExecutor
import json
import os
import shutil
import time
from pathlib import Path

import cv2
import numpy as np

from . import badframes, camera, colour, flashes, icc, milkyway, nightscape, pano, skyband, skymask, skytrack, timelapse, trails, video
from .frames import free_memory
from .imageio import imread, load_fits_rgb, read_tiff_any, write_fits_rgb, write_jpg
from .stages import _need, stage
from .stages_camera import _files
from .stages_trails import _decode, _master, _skyline, _stars, pauses


def _read_image_linear(path, orient=None):
    """Read JPG/TIF as float32 linear RGB [0..1], oriented upright."""
    p = Path(path)
    ext = p.suffix.lower()
    if ext in ('.tif', '.tiff'):
        rgb, bits = read_tiff_any(p)
        if bits == 8:
            rgb = np.power(np.clip(rgb, 0.0, 1.0), 2.2)
    else:
        bgr = imread(p, cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
        if bgr is None:
            raise RuntimeError(f'không đọc được ảnh {p.name}')
        rgb = np.power(bgr[..., ::-1].astype(np.float32) / 255.0, 2.2)
    turn = {3: 2, 6: -1, 8: 1}.get(orient)
    if turn:
        rgb = np.ascontiguousarray(np.rot90(rgb, turn))
    return rgb.astype(np.float32)


def _resize_to_width(a, width):
    h, w = a.shape[:2]
    if w <= width:
        return a
    nh = max(2, int(round(h * width / w)))
    return cv2.resize(a, (width, nh), interpolation=cv2.INTER_AREA)


def _save_mask(path, mask):
    ok, buf = cv2.imencode('.png', (np.clip(mask, 0.0, 1.0) * 65535.0 + 0.5).astype(np.uint16))
    if not ok:
        raise RuntimeError(f'không ghi được {path}')
    buf.tofile(str(path))


def _apply_even(a, even):
    if even is None:
        return a
    h, w = a.shape[:2]
    if even.shape[:2] != (h, w):
        g = cv2.resize(even, (w, h), interpolation=cv2.INTER_LINEAR)
    else:
        g = even
    return a * g


def _anchor_from_proxies(proxy_dir, frames_meta, sky_proxy):
    """Compute representative sky colour and brightness anchor from a sample of proxies."""
    n = len(frames_meta)
    picks = sorted({n // 4, n // 2, (3 * n) // 4})
    s = sky_proxy[::3, ::3] > 0.9
    if s.sum() < 500:
        s = np.ones_like(s)
    lums, meds = [], []
    for i in picks:
        a = timelapse.read_proxy(proxy_dir / frames_meta[i]['proxy'])
        px = a[::3, ::3][s]
        lums.append(float(np.median(trails._lum(px))))
        meds.append(np.median(px, axis=0))
    s0 = max(float(np.median(lums)), 1e-6)
    med = np.maximum(np.median(np.stack(meds, axis=0), axis=0), 1e-9)
    grey = np.clip(med.mean() / med, 0.5, 2.0) ** 0.85
    grey = (grey / (grey @ np.array([0.25, 0.5, 0.25]))).astype(np.float32)
    return {'s0': round(s0, 6), 'grey': [round(float(v), 5) for v in grey]}


def _save_shifts(path, fields, full_w, full_h):
    """Save lens colour-offset fields compactly (downsampled; exact to <0.01 px since fields are degree-3 smooth)."""
    gw = min(160, full_w)
    gh = max(2, int(round(full_h * gw / full_w)))
    data = {'full_w': np.int32(full_w), 'full_h': np.int32(full_h)}
    for k in (0, 1):
        if fields[k] is not None:
            data[f'f{k}'] = cv2.resize(fields[k].astype(np.float32), (gw, gh), interpolation=cv2.INTER_AREA)
    np.savez_compressed(str(path), **data)


def _load_shifts(path, w, h):
    if not path or not Path(path).is_file():
        return None
    with np.load(str(path)) as z:
        fw, fh = float(z['full_w']), float(z['full_h'])
        sx, sy = np.float32(w / max(fw, 1.0)), np.float32(h / max(fh, 1.0))
        out = []
        for k in (0, 1):
            key = f'f{k}'
            if key in z:
                f = cv2.resize(z[key].astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)
                f[..., 0] *= sx
                f[..., 1] *= sy
                out.append(f)
            else:
                out.append(None)
    return out if any(f is not None for f in out) else None


def _prep_raw(ctx, p, files, exif, ex, pct):
    n = len(files)
    cam = ex[0].get('camera', '')
    black = camera.raw_black(files[0], bool(p.get('file_black')))
    if black is None:
        black = camera.black_level(cam) or 0.0
    mem = max(files[0].stat().st_size * 6, 1)
    size = int(np.clip(shutil.disk_usage(ctx.work).free * 0.2 / mem, 2, 8))
    dark = _master(ctx, _files(p.get('darks')), black, size, 'dark')
    flat = _master(ctx, _files(p.get('flats')), black, size, 'flat')
    if flat is not None and not trails.is_flat(flat):
        ctx.log('   ! ảnh được xếp loại flat trông như ảnh chụp cảnh: không dùng')
        flat = None
    if flat is not None:
        flat = cv2.GaussianBlur(np.maximum(flat, 1.0), (0, 0), 1)
        flat = np.maximum(flat / np.percentile(flat[::9, ::9], 99, (0, 1)), 0.05).astype(np.float32)
    dark_path = flat_path = None
    if dark is not None:
        dark_path = ctx.work / 'master_dark.fits'
        write_fits_rgb(dark_path, dark.astype(np.float32) / 65535.0)
    if flat is not None:
        flat_path = ctx.work / 'master_flat.fits'
        write_fits_rgb(flat_path, flat.astype(np.float32))

    proxy_dir = ctx.work / 'proxies'
    shutil.rmtree(proxy_dir, ignore_errors=True)
    proxy_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir = ctx.work / 'raw_proxies'
    shutil.rmtree(tmp_dir, ignore_errors=True)
    tmp_dir.mkdir(parents=True, exist_ok=True)

    orient = ex[0].get('orientation')
    turn = {3: 2, 6: -1, 8: 1}.get(orient)
    steps = [i for i in (0, 1, 2, 4, 8) if i < n]
    half, shape, top, mean, ref_idx = {}, None, 0.0, None, min(n // 2, n - 1)
    passing = skymask.Passing() if p.get('by_stars') else None
    ref_frame = None
    first_frame = None

    for i, f in enumerate(_decode(ctx, files, black, size)):
        if shape is None:
            shape = f.shape
            mean = np.zeros_like(f, dtype=np.float32)
        if f.shape != shape:
            raise RuntimeError(f'{files[i].name} khác cỡ ảnh với các tấm còn lại')
        top = max(top, float(np.percentile(f[::7, ::7], 99.99)) + black)
        if dark is not None:
            f = f - dark
        if flat is not None:
            f = f / flat
        f = np.maximum(f, 0.0).astype(np.float32)
        mean += f
        if i in steps:
            half[i] = cv2.resize(f.mean(2), (f.shape[1] // 2, f.shape[0] // 2), interpolation=cv2.INTER_AREA).astype(np.float32)
        if i == 0:
            first_frame = f.copy()
        if i == ref_idx:
            ref_frame = f.copy()
        if passing:
            passing.add(_resize_to_width(f, skymask.WIDTH))
        small = _resize_to_width(f, timelapse.PROXY_WIDTH)
        np.save(tmp_dir / f'{i:05d}.npy', small.astype(np.float32))
        pct(68 * (i + 1) / n, f'đọc ảnh RAW {i + 1}/{n}')

    mean /= max(n, 1)
    pct(72, 'tìm đường chân trời')
    sky = skymask.sky(passing, mean, ctx.log, turn or 0) if passing else None
    def upright(a, k):
        return np.ascontiguousarray(np.rot90(a, k)) if turn else a
    if sky is None:                             # the land is looked for below the sky: portrait frames lie on their side
        stars, _ = _stars({i: upright(a, turn) for i, a in half.items()}, ctx.log)
        sky = upright(_skyline(upright(mean, turn) / 65535.0, stars, ctx.log), -(turn or 0))
    del half, passing

    fringe_path = None
    if p.get('fringe') and ref_frame is not None:
        from . import lens
        fixed, shifts = lens.align_colours(ref_frame, sky > 0.9, ctx.log)
        if shifts:
            ref_frame = fixed
            mean = lens.apply_colours(mean, shifts)
            if first_frame is not None:
                first_frame = lens.apply_colours(first_frame, shifts)
            fringe_path = ctx.work / 'fringe.npz'
            _save_shifts(fringe_path, shifts, shape[1], shape[0])

    bits = next((b for b in (12, 14, 16) if top < 1.25 * 2 ** b), 16)
    sat = 0.93 * 2 ** bits - black
    wb_src = ref_frame if ref_frame is not None else first_frame
    own = bool(p.get('as_shot'))
    if own:                                      # new projects (AGENTS.md 0.1): the maker's colours and nothing of our own
        real, wb, m = colour.developer(str(files[0]), {'camera': cam}, sat, ctx.log)
        m, full, green = np.asarray(m, np.float32), float(sat), 1.0
        mean_c = real(mean)
    else:
        wb = pano.star_white_balance(wb_src, sky, sat, ctx.log)
        m = colour.find(str(files[0]), {'camera': cam}, ctx.log)
        full = float(sat * float(wb.min()))

        def real(a):
            a = np.minimum(np.maximum(a, 0.0) * wb, full)
            return camera.true_colour(a, m, full) if m is not None else a

        mean_c = real(mean)
        med = np.median(mean_c[::4, ::4][sky[::4, ::4] > 0.99], 0) if (sky > 0.99).any() else np.ones(3)
        green = float(np.clip((med[0] + med[2]) / 2.0 / max(med[1], 1e-9), 0.8, 1.0))
        mean_c[..., 1] *= green

    even_small = None
    if own and flat is None:
        up = turn or 0                          # measured on the picture as it stands: the sky is above the land
        g = np.ascontiguousarray(np.rot90(milkyway.lens_shade(*(np.ascontiguousarray(np.rot90(a, up)) for a in (mean_c.mean(2), sky))), -up))
        ctx.log(f'   gỡ tối góc: ống kính làm góc tối nhất còn {100 / float(g.max()):.0f} % sáng so với giữa, bù đều cả ba kênh màu')
        even_small = np.repeat(_resize_to_width(g, 400)[..., None], 3, 2)
        np.save(ctx.work / 'even.npy', even_small)
    elif p.get('even') and not own:
        from . import lens
        g = lens.even_sky(mean_c, sky, ctx.log)
        if g is not None:
            even_small = _resize_to_width(g.astype(np.float32), 400)
            np.save(ctx.work / 'even.npy', even_small)

    ground = None
    try:
        jpg = None if own else cv2.imdecode(np.frombuffer(camera.embedded_jpeg(files[0]), np.uint8),
                           cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
        if jpg is not None and abs(jpg.shape[1] / jpg.shape[0] - shape[1] / shape[0]) < 0.03:
            ground = trails.ground_balance(real(first_frame) * np.array([1, green, 1], np.float32),
                                           (jpg[..., ::-1] / 255.0) ** 2.2, sky, full)
    except (OSError, TypeError, ValueError, cv2.error):
        pass
    if own:
        ground = np.ones(3, np.float32)
    elif ground is None:
        ctx.log('   mặt đất: không đọc được màu máy ảnh, dùng chung cân trắng với trời')
        ground = np.ones(3, np.float32)
    else:
        ctx.log(f'   cân trắng mặt đất theo màu máy ảnh: R x{ground[0]:.2f}, G x{ground[1]:.2f}, B x{ground[2]:.2f}')

    sky_proxy = upright(_resize_to_width(sky, timelapse.PROXY_WIDTH), turn)     # made small as it lies, like the frames, then turned
    if turn:
        sky = np.ascontiguousarray(np.rot90(sky, turn))
        if even_small is not None:
            even_small = np.ascontiguousarray(np.rot90(even_small, turn))
            np.save(ctx.work / 'even.npy', even_small)

    out_h, out_w = sky.shape[:2]
    scale = np.float32(1.0 / full)
    ph, pw = sky_proxy.shape[:2]
    # shifts are saved in unrotated coordinates
    shifts_proxy = _load_shifts(fringe_path, ph if turn in (1, -1) else pw, pw if turn in (1, -1) else ph) if fringe_path else None
    frames_meta = []
    for i, fpath in enumerate(files):
        arr = np.load(tmp_dir / f'{i:05d}.npy')
        (tmp_dir / f'{i:05d}.npy').unlink()             # 13 MB each: the proxy takes its place
        if shifts_proxy:
            from . import lens
            arr = lens.apply_colours(arr, shifts_proxy)
        arr = real(arr)
        arr[..., 1] *= green
        if even_small is not None:
            ev_map = np.rot90(even_small, -turn) if turn else even_small
            arr = _apply_even(arr, ev_map)
        if turn:
            arr = np.ascontiguousarray(np.rot90(arr, turn))
        arr = np.clip(arr * scale, 0.0, 1.99).astype(np.float32)
        pname = f'f_{i:05d}.png'
        timelapse.write_proxy(proxy_dir / pname, arr)
        st = timelapse.frame_stats(arr, sky_proxy)
        e = ex[i]
        frames_meta.append({
            'file': str(fpath), 'name': fpath.name, 'proxy': pname,
            'time': timelapse.frame_time(e, fpath),
            'date': e.get('date', ''),
            'exp': float(e.get('exposure') or 0),
            'iso': int(e.get('iso') or 0),
            'fnumber': float(e.get('fnumber') or 0),
            'ev': timelapse.frame_ev(e),
            **({'held': e['held']} if e.get('held') else {}),
            **st,
        })
        pct(75 + 20 * (i + 1) / n, f'chuẩn hoá màu {i + 1}/{n}')
    shutil.rmtree(tmp_dir, ignore_errors=True)

    anchor = _anchor_from_proxies(proxy_dir, frames_meta, sky_proxy)
    calib = {
        'black': float(black), 'wb': [float(v) for v in wb], 'full': float(full),
        'green': float(green), 'matrix': m.tolist() if m is not None else None,
        'dark': str(dark_path) if dark_path else None,
        'flat': str(flat_path) if flat_path else None,
        'even': str(ctx.work / 'even.npy') if even_small is not None else None,
        'fringe': str(fringe_path) if fringe_path else None,
        'orient': int(orient) if orient else None, **({'own': True} if own else {}),
    }
    return {
        **({'own': True} if own else {}),
        'is_raw': True, 'width': int(out_w), 'height': int(out_h),
        'proxy_width': int(sky_proxy.shape[1]), 'proxy_height': int(sky_proxy.shape[0]),
        'anchor': anchor, 'ground_wb': [round(float(v), 5) for v in ground],
        'calib': calib, 'frames': frames_meta,
    }, sky, sky_proxy


def _prep_images(ctx, p, files, ex, pct):
    n = len(files)
    proxy_dir = ctx.work / 'proxies'
    shutil.rmtree(proxy_dir, ignore_errors=True)
    proxy_dir.mkdir(parents=True, exist_ok=True)
    orient = ex[0].get('orientation')
    steps = [i for i in (0, 1, 2, 4, 8) if i < n]
    half, shape, mean = {}, None, None
    passing = skymask.Passing() if p.get('by_stars') else None
    frames_meta = []
    # First pass: decode, save proxy, accumulate mean & detect moving stars
    for i, fpath in enumerate(files):
        rgb = _read_image_linear(fpath, ex[i].get('orientation') or orient)
        if shape is None:
            shape = rgb.shape
            mean = np.zeros((max(2, shape[0] // 2), max(2, shape[1] // 2), 3), np.float32)
        if rgb.shape != shape:
            raise RuntimeError(f'{fpath.name} khác cỡ ảnh với các tấm còn lại')
        h2 = cv2.resize(rgb, (mean.shape[1], mean.shape[0]), interpolation=cv2.INTER_AREA)
        mean += h2
        if i in steps:
            half[i] = h2.mean(2).astype(np.float32)
        if passing:
            passing.add(_resize_to_width(h2, skymask.WIDTH))
        small = _resize_to_width(rgb, timelapse.PROXY_WIDTH)
        pname = f'f_{i:05d}.png'
        timelapse.write_proxy(proxy_dir / pname, small)
        e = ex[i]
        frames_meta.append({
            'file': str(fpath), 'name': fpath.name, 'proxy': pname,
            'time': timelapse.frame_time(e, fpath),
            'date': e.get('date', ''),
            'exp': float(e.get('exposure') or 0),
            'iso': int(e.get('iso') or 0),
            'fnumber': float(e.get('fnumber') or 0),
            'ev': timelapse.frame_ev(e),
            **({'held': e['held']} if e.get('held') else {}),
        })
        pct(78 * (i + 1) / n, f'đọc ảnh {i + 1}/{n}')

    mean /= max(n, 1)
    pct(85, 'tìm đường chân trời')
    sky_h = skymask.sky(passing, mean, ctx.log) if passing else None
    if sky_h is None:
        stars, _ = _stars(half, ctx.log)
        sky_h = _skyline(mean, stars / 2, ctx.log)     # the stars are in full-size pixels, `mean` is half that size
    del half, passing
    sky = cv2.resize(sky_h, (shape[1], shape[0]), interpolation=cv2.INTER_LINEAR)
    sky_proxy = _resize_to_width(sky, timelapse.PROXY_WIDTH)

    for i, fm in enumerate(frames_meta):
        a = timelapse.read_proxy(proxy_dir / fm['proxy'])
        fm.update(timelapse.frame_stats(a, sky_proxy))
        pct(86 + 10 * (i + 1) / n, f'đo độ sáng {i + 1}/{n}')

    return {
        **({'own': True} if p.get('as_shot') else {}),
        'is_raw': False, 'width': int(shape[1]), 'height': int(shape[0]),
        'proxy_width': int(sky_proxy.shape[1]), 'proxy_height': int(sky_proxy.shape[0]),
        'anchor': {}, 'ground_wb': [1.0, 1.0, 1.0],
        'calib': {'orient': int(orient) if orient else None},
        'frames': frames_meta,
    }, sky, sky_proxy


@stage('timelapse_prep', version=1)
def st_timelapse_prep(ctx, p, art):
    def pct(v, label):
        ctx.log(f'   %% {int(v)} {label}')
    files = _files(p['lights'])
    if p.get('skip'):
        out = {badframes.same(f) for f in p['skip']}
        files = [f for f in files if badframes.same(f) not in out]
    if len(files) < 5:
        raise RuntimeError('timelapse cần ít nhất 5 ảnh chụp liên tục')
    is_raw = all(f.suffix.lower() in camera.RAW_EXT for f in files)
    if not is_raw and any(f.suffix.lower() in camera.RAW_EXT for f in files):
        files = [f for f in files if f.suffix.lower() in camera.RAW_EXT]
        is_raw = True
        ctx.log(f'   ! bộ ảnh lẫn RAW và ảnh thường: chỉ dùng {len(files)} file RAW')

    exif = {f: timelapse.read_exif_any(f) for f in files}
    when, dated = timelapse.shot_times(files, exif)
    files.sort(key=lambda f: (when[f], f.name))
    ex = [exif[f] for f in files]
    n, cam = len(files), ex[0].get('camera', '')
    expo = [float(e.get('exposure') or 0) for e in ex]
    times = [when[f] for f in files]
    focal = p.get('focal') or next((float(e['focal']) for e in ex if e.get('focal')), None)
    pause, holes = pauses(times, expo) if dated else (0.0, [])
    minutes = (times[-1] - times[0] + (expo[-1] if expo else 0)) / 60.0 if dated else 0.0
    if dated:
        ctx.log(f'   {cam or "Timelapse"}: {n} tấm trong {minutes:.0f} phút, nghỉ khoảng {pause:.1f} giây giữa hai tấm')
    else:
        ctx.log(f'   {cam or "Timelapse"}: {n} tấm, ảnh không ghi giờ chụp nên xếp theo tên file')
    if holes:
        ctx.log(f'   ! {len(holes)} chỗ máy ngừng chụp lâu hơn (lâu nhất {max(s for _, s in holes):.0f} giây)')

    if is_raw:
        info, sky, sky_proxy = _prep_raw(ctx, p, files, exif, ex, pct)
    else:
        info, sky, sky_proxy = _prep_images(ctx, p, files, ex, pct)

    hg = timelapse.has_hg_steps(info['frames'])
    if hg:
        ctx.log('   phát hiện thay đổi phơi sáng / ISO (Holy Grail): bật Khử bước nhảy ở trang Hoàn thiện để làm mượt')
    info['has_hg'] = hg
    info['camera'] = cam
    info['focal'] = focal
    info['minutes'] = round(minutes, 1)
    info['pause'] = round(pause, 1)
    info['holes'] = len(holes)

    mask_path = ctx.work / 'sky_mask.png'
    _save_mask(mask_path, sky)
    meta_path = ctx.work / 'timelapse.json'
    meta_path.write_text(json.dumps(info, ensure_ascii=False), encoding='utf-8')

    mid = n // 2
    mid_lin = timelapse.read_proxy(ctx.work / 'proxies' / info['frames'][mid]['proxy'])
    mid_out = timelapse.develop_frame(mid_lin, sky_proxy, info, timelapse.DEFAULTS)
    write_jpg(ctx.work / 'preview.jpg', mid_out, 90, 1280)
    pct(100, 'sẵn sàng')
    return {'timelapse_meta': str(meta_path), 'sky_mask': str(mask_path),
            'meta': {**art.get('meta', {}), 'camera': cam, 'focal': focal}}


def _band(meta_path, mask_path, info, p, log):
    """the Milky Way of these frames for its sliders, or None: no slider was moved, or it is not to be found"""
    if not any(skyband.moved(q) for q in (p, *(k['vals'] for k in timelapse.clean_keyframes(p.get('keyframes'))))):
        return None
    b = skyband.Band(meta_path, mask_path, info, log)
    if not b.ok:
        log(f'   ! không chỉnh riêng được Dải Ngân Hà: {skyband.say(b)}')
    return b if b.ok else None


def _steady(meta_path, mask_path, info, p, log=lambda *_: None):
    """where lamps lit the land, or None: not asked for, or there were none"""
    if not p.get('drop_lamps'):
        return None
    s = flashes.Steady(meta_path, info, nightscape.load_mask(mask_path), {*timelapse.fogged(info['frames']), *timelapse.clean_cut(p.get('cut'))},
                       beam=int(p['drop_lamps']) > 1)
    log(f"   bỏ đèn rọi vào cảnh: {len(s.lender)}/{len(info['frames'])} khung")
    return s if s.on else None


@stage('timelapse_finish', version=1)
def st_timelapse_finish(ctx, p, art):
    meta_path = Path(_need(art, 'timelapse_meta', 'timelapse_finish'))
    mask_path = Path(_need(art, 'sky_mask', 'timelapse_finish'))
    info = json.loads(meta_path.read_text(encoding='utf-8'))
    df = timelapse.compute_deflicker(info['frames'], p)
    sched = {'params': dict(p), 'deflicker': df}
    sched_path = ctx.work / 'schedule.json'
    sched_path.write_text(json.dumps(sched, ensure_ascii=False), encoding='utf-8')

    n = len(info['frames'])
    keep = timelapse.kept(info['frames'], p)
    mid = keep[len(keep) // 2]
    by_hand = len(set(timelapse.clean_cut(p.get('cut'), n)) - set(keep))
    if p.get('drop_fog'):
        ctx.log(f'   bỏ khung sương trùm: {len(timelapse.fogged(info["frames"]))}/{n} khung')
    if by_hand:
        ctx.log(f'   bỏ khung bằng tay: {by_hand}/{n} khung')
    proxy_dir = meta_path.parent / 'proxies'
    sky = skymask.corrected(mask_path, p.get('land'))
    sky_p = cv2.resize(sky, (info['proxy_width'], info['proxy_height']), interpolation=cv2.INTER_AREA)
    steady = _steady(meta_path, mask_path, info, p, ctx.log)
    fp = timelapse.resolve_frame_params(p, mid, n)
    mode = p.get('trail_mode', 'none')
    if mode != 'none':
        st = timelapse.TrailState(mode, p.get('trail_len', 20), p.get('trail_fade', 0.0), info.get('own'))
        start = max(0, mid - int(p.get('trail_len', 20))) if mode == 'comet' else 0
        for i in range(start, mid):
            if i not in keep:
                continue
            lin_i = timelapse.read_proxy(proxy_dir / info['frames'][i]['proxy'])
            lin_i = lin_i * np.float32(2.0 ** df['ev'][i]) * np.asarray(df['wb'][i], np.float32)
            st.add(lin_i, steady.hide(i, lin_i.shape) if steady else None)
    else:
        st = None
    mid_lin = timelapse.read_proxy(proxy_dir / info['frames'][mid]['proxy'])
    if steady and mid in steady.lender:
        mid_lin = steady.mend(mid, mid_lin, timelapse.read_proxy(proxy_dir / info['frames'][steady.lender[mid]]['proxy']), sky_p)
    y = timelapse.develop_frame(mid_lin, sky_p, info, fp, df_ev=df['ev'][mid], df_wb=df['wb'][mid], trail_state=st,
                                band=_band(meta_path, mask_path, info, p, ctx.log), frame=mid,
                                hide=steady.hide(mid, mid_lin.shape) if steady else None)
    core = skytrack.core_path(meta_path, mask_path, info, ctx.log) if p.get('track_core') else None
    if core and core['ok']:
        ctx.log(f"   bám lõi Ngân Hà: định vị {core['solved']} khung theo sao, lõi nằm trong ảnh ở {core['inside']}/{n} khung")
        h, w = y.shape[:2]
        y = timelapse.warp_box(y, timelapse.track_boxes(core, w, h, w / h, p)[mid], w, h)
    elif timelapse.has_motion(p):
        y = timelapse.ken_burns_warp(y, 0.5, y.shape[1], y.shape[0], p)
    if core and not core['ok']:
        ctx.log(f'   ! không bám được lõi Ngân Hà: {skytrack.say(core)}')
    write_jpg(ctx.work / 'preview.jpg', y, 90, 1280)
    return {'timelapse_schedule': str(sched_path)}


def _norm(x):
    try:
        return str(Path(x).resolve()).lower()
    except OSError:
        return str(Path(x)).lower()


def _owned(ctx):
    """what earlier runs of this project exported: only these may be written over"""
    out = []
    try:
        out += json.loads((ctx.work / 'exported.json').read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError):
        pass
    try:
        state = json.loads((Path(ctx.root) / 'project.json').read_text(encoding='utf-8')).get('state') or {}
        for sid, rec in state.items():
            if sid.endswith('timelapse_export'):
                out += (rec.get('art') or {}).get('outputs') or []
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return {_norm(x) for x in out if isinstance(x, str)}


def _unique_mp4(ctx, outdir, name, owned, keep_frames=False):
    def _collides(base):
        targets = [outdir / f'{base}.mp4'] + ([outdir / f'{base}_frames'] if keep_frames else [])
        return any(t.exists() and _norm(t) not in owned for t in targets)

    base = name
    if _collides(base):
        v = 2
        while _collides(f'{name}_v{v}'):
            v += 1
        base = f'{name}_v{v}'
        ctx.log(f'   ! tệp đã có trong thư mục đích, đổi tên thành {base} để không ghi đè')
    return base, outdir / f'{base}.mp4'


class _Night:
    """One night of the film: its photos, how they were finished, and the part of them the video shows."""

    def __init__(self, name, art, crop=None):
        self.name = name
        self.meta_path = Path(_need(art, 'timelapse_meta', 'timelapse_export'))
        self.mask_path = Path(_need(art, 'sky_mask', 'timelapse_export'))
        self.info = json.loads(self.meta_path.read_text(encoding='utf-8'))
        sched = json.loads(Path(_need(art, 'timelapse_schedule', 'timelapse_export')).read_text(encoding='utf-8'))
        self.params = sched.get('params') or {}
        self.df = sched.get('deflicker') or timelapse.compute_deflicker(self.info['frames'], self.params)
        self.keep = timelapse.kept(self.info['frames'], self.params)              # which photos go into the film
        self.n, self.w, self.h, self.crop = len(self.keep), self.info['width'], self.info['height'], crop
        self.motion, self.ts = {}, []            # the movement of the film, and how far along it each photo is
        self.boxes = None                        # following the core: n x (x, y, w, h) in pixels of the photo


def open_night(root):
    """The timelapse project in this folder as a night to be joined. Says what is missing when it is not ready."""
    from .project import Project
    root = Path(root)
    try:
        q = Project(root)
        i, e = q.index_of('timelapse_finish'), q.index_of('timelapse_export')
    except (OSError, ValueError, KeyError):
        raise RuntimeError(f'không mở được dự án timelapse để nối: {root}') from None
    if not q.valid()[i]:
        raise RuntimeError(f'dự án "{q.data["name"]}" chưa chạy xong bước Hoàn thiện: mở dự án đó, chạy xong rồi nối lại')
    return _Night(q.data['name'], q.data['state'][q.stage_id(i)]['art'], q.data['pipeline'][e].get('params', {}).get('crop'))


def night_stamp(root):
    """Changes when a joined project was finished again: the film has to be made anew then"""
    from .project import Project
    q = Project(root)
    return q.keys()[q.index_of('timelapse_finish')] + json.dumps(q.data['pipeline'][q.index_of('timelapse_export')].get('params', {}).get('crop'))


def join_length(counts, join):
    """-> (frames two nights share in the dissolve, frames of the whole film)"""
    j = 0 if len(counts) < 2 else int(np.clip(int(join or 0), 0, min(counts) // 3))
    return j, sum(counts) - j * (len(counts) - 1)


def _frame_the_film(ctx, nights, join, total, aspect, params):
    """Which part of the photo every frame shows. The movement belongs to the film: the values of this project, over all of it"""
    cores = [None] * len(nights)
    if params.get('track_core'):
        for k, g in enumerate(nights):
            c = skytrack.core_path(g.meta_path, g.mask_path, g.info, ctx.log)
            who = f' ({g.name})' if len(nights) > 1 else ''
            if c['ok']:
                cores[k] = c
                ctx.log(f"   bám lõi Ngân Hà{who}: định vị {c['solved']} khung theo sao")
            else:
                ctx.log(f'   ! không bám được lõi Ngân Hà{who}: {skytrack.say(c)}')
    # two lenses show the core at two sizes: the wider one comes closer, so that it does not jump in the dissolve
    wide = [timelapse._base_box(g.w, g.h, aspect, g.crop)[2] / (c['f'] * g.w) if c else None for g, c in zip(nights, cores)]
    least = min((x for x in wide if x), default=1.0)
    start = 0
    for g, c, a in zip(nights, cores, wide):
        g.motion, g.ts = params, [(start + i) / max(total - 1, 1) for i in range(g.n)]
        start += g.n - join
        if c:
            ts = timelapse.along(len(c['x']), g.keep, g.ts)
            g.boxes = timelapse.track_boxes(c, g.w, g.h, aspect, params, g.crop, ts, a / least)[g.keep]
    cores = [c and {'x': [c['x'][i] for i in g.keep], 'y': [c['y'][i] for i in g.keep]} for g, c in zip(nights, cores)]
    for (g, c), (q, d) in zip(zip(nights, cores), zip(nights[1:], cores[1:])):
        if c and d:
            timelapse.meet((g.boxes, c, g.w, g.h, g.crop), (q.boxes, d, q.w, q.h, q.crop), join)


def _work_size(w, h, out_w, out_h, params, base_crop=None, boxes=None):
    """The size frames are developed at: the pixels the video shows where it is closest, not all the camera took.
    As the preview does it, and a 1080p frame of a 16 MP camera takes 4 s instead of 19"""
    near = float(boxes[:, 2].min()) if boxes is not None else \
        min(timelapse.ken_burns_box(w, h, out_w / out_h, t, params, base_crop)[2] for t in np.linspace(0, 1, 11))
    f = min(1.0, out_w / max(near, 1.0))
    return (w, h) if f > 0.95 else (int(np.ceil(w * f)), int(np.ceil(h * f)))


def _ahead(fn, items, hands):
    """fn(item) for one item after the other, the next few worked on meanwhile; the order stays"""
    with ThreadPoolExecutor(hands) as pool:
        waiting = deque()
        try:
            for x in items:
                waiting.append(pool.submit(fn, x))
                if len(waiting) >= hands:
                    yield waiting.popleft().result()
            while waiting:
                yield waiting.popleft().result()
        finally:
            for q in waiting:
                q.cancel()


def _hands(size):
    """frames worked on at a time: about 30 floats a pixel each, a fifth of the free memory at most"""
    free = free_memory()
    return int(np.clip(free * .2 / (size[0] * size[1] * 4 * 30), 1, max(1, min(4, (os.cpu_count() or 2) // 3))))


def _iter_linear(ctx, g, size, use_proxy):
    """The photos of a night one by one, linear, at this size"""
    info, frames, (ww, wh) = g.info, [g.info['frames'][i] for i in g.keep], size
    full_size = size == (g.w, g.h)
    if use_proxy:
        for fm in frames:
            yield timelapse.read_proxy(g.meta_path.parent / 'proxies' / fm['proxy'])
        return
    if not info.get('is_raw'):
        orient = info.get('calib', {}).get('orient')
        for fm in frames:
            a = _read_image_linear(fm['file'], orient)
            yield a if full_size else cv2.resize(a, (ww, wh), interpolation=cv2.INTER_AREA)
        return
    cal = info['calib']
    black = float(cal['black'])
    wb = np.asarray(cal['wb'], np.float32)
    full = float(cal['full'])
    green = float(cal['green'])
    m = np.asarray(cal['matrix'], np.float32) if cal.get('matrix') is not None else None
    dark = load_fits_rgb(cal['dark']) * 65535.0 if cal.get('dark') and Path(cal['dark']).is_file() else None
    flat = load_fits_rgb(cal['flat']) if cal.get('flat') and Path(cal['flat']).is_file() else None
    even = np.load(cal['even']) if cal.get('even') and Path(cal['even']).is_file() else None
    orient = cal.get('orient')
    lying = (wh, ww) if orient in (6, 8) else (ww, wh)          # as the sensor lies
    shifts_arr = _load_shifts(cal.get('fringe'), *lying)
    turn = {3: 2, 6: -1, 8: 1}.get(orient)
    files = [Path(fm['file']) for fm in frames]
    mem = max(files[0].stat().st_size * 6, 1)
    batch = int(np.clip(shutil.disk_usage(ctx.work).free * 0.2 / mem, 2, 8))

    def colours(a):
        if dark is not None:
            a = a - dark
        if flat is not None:
            a = a / flat
        a = np.maximum(a, 0.0).astype(np.float32)
        if (a.shape[1], a.shape[0]) != lying and not full_size:
            a = cv2.resize(a, lying, interpolation=cv2.INTER_AREA)
        if shifts_arr:
            from . import lens
            a = lens.apply_colours(a, shifts_arr)
        if cal.get('own'):
            a = camera.maker_colour(a, wb, m, full)
        else:
            a = np.minimum(a * wb, full)
            if m is not None:
                a = camera.true_colour(a, m, full)
            a[..., 1] *= green
        if turn:
            a = np.ascontiguousarray(np.rot90(a, turn))
        if even is not None:
            a = _apply_even(a, even)
        return np.clip(a / full, 0.0, 1.99).astype(np.float32)
    yield from _ahead(colours, _decode(ctx, files, black, batch), min(3, _hands(size)))


def _developed(ctx, g, out_w, out_h, use_proxy):
    """The finished frames of one night at the size of the video"""
    p = g.params
    size = (g.w, g.h) if use_proxy else _work_size(g.w, g.h, out_w, out_h, g.motion, g.crop, g.boxes)
    sky = skymask.corrected(g.mask_path, p.get('land'))
    if use_proxy:
        sky = cv2.resize(sky, (g.info['proxy_width'], g.info['proxy_height']), interpolation=cv2.INTER_AREA)
    elif size != (g.w, g.h):
        sky = cv2.resize(sky, size, interpolation=cv2.INTER_AREA)
    mode = p.get('trail_mode', 'none')
    st = timelapse.TrailState(mode, p.get('trail_len', 20), p.get('trail_fade', 0.0), g.info.get('own')) if mode != 'none' else None
    motion = timelapse.has_motion(g.motion)
    band = _band(g.meta_path, g.mask_path, g.info, p, ctx.log)
    steady = _steady(g.meta_path, g.mask_path, g.info, p)
    frames = _iter_linear(ctx, g, size, use_proxy)

    def gathered():
        for i, lin in enumerate(steady.mended(frames, g.keep, sky) if steady else frames):
            k = g.keep[i]
            q = timelapse.resolve_frame_params(p, k, g.n)
            yield i, q, timelapse.gather(lin, sky, q, g.df['ev'][k], g.df['wb'][k], st, band, k, steady.hide(k, lin.shape) if steady else None)

    def finished(what):
        i, q, x = what
        y = timelapse.tone(x, sky, g.info, q)
        h, w = y.shape[:2]
        if g.boxes is not None:
            y = timelapse.warp_box(y, g.boxes[i] * (w / g.w, h / g.h, w / g.w, h / g.h), out_w, out_h)
        elif motion or g.crop or (w, h) != (out_w, out_h):
            y = timelapse.ken_burns_warp(y, g.ts[i], out_w, out_h, g.motion, base_crop=g.crop)
        return y
    yield from _ahead(finished, gathered(), _hands(size))


def _joined(ctx, nights, join, out_w, out_h, use_proxy):
    """All frames of the film. In a dissolve the end of one night and the start of the next are made side by side"""
    lead = None
    for k, g in enumerate(nights):
        now = _developed(ctx, g, out_w, out_h, use_proxy)
        if lead is not None:
            for j in range(join):
                u = (j + 1) / (join + 1)
                u = np.float32(u * u * (3 - 2 * u))
                yield next(lead) * (1 - u) + next(now) * u
            lead.close()
        for _ in range(g.n - (join if k else 0) - (join if k < len(nights) - 1 else 0)):
            yield next(now)
        lead = now


@stage('timelapse_export', version=2)
def st_timelapse_export(ctx, p, art):
    outdir = Path(p.get('dir') or 'output')
    if not outdir.is_absolute():
        outdir = ctx.root / outdir
    name = p.get('name', 'timelapse')
    res = p.get('res', '1080p')
    aspect = p.get('aspect', 'fill')
    fps = int(p.get('fps', 30))
    quality = p.get('quality', 'normal')
    keep_frames = bool(p.get('keep_frames', False))

    mine = _Night('', art, p.get('crop'))
    # nights: folders of timelapse projects in the order they play, '' is this one
    folders = [x.get('project') or '' for x in p.get('nights') or []]
    nights = [open_night(f) if f else mine for f in folders] if len(folders) > 1 and '' in folders else [mine]
    if len(nights) > 1:
        mine.name = json.loads((Path(ctx.root) / 'project.json').read_text(encoding='utf-8')).get('name', '')
    join, n = join_length([g.n for g in nights], p.get('join', 24))

    outdir.mkdir(parents=True, exist_ok=True)
    rec_file = ctx.work / 'exported.json'
    owned = _owned(ctx)
    base, mp4_path = _unique_mp4(ctx, outdir, name, owned, keep_frames)
    frames_dir = outdir / f'{base}_frames'
    if keep_frames:
        frames_dir.mkdir(parents=True, exist_ok=True)

    l, t, r, b = [float(x) for x in mine.crop] if mine.crop else (0.0,) * 4
    out_w, out_h = video.target_size(mine.w * (1.0 - l - r), mine.h * (1.0 - t - b), res=res, aspect=aspect)
    if len(nights) > 1:
        names = ', '.join(f'{g.name} ({g.n})' for g in nights)
        ctx.log(f'   nối {len(nights)} đêm: {names}; chuyển cảnh {join} khung')
    ctx.log(f'   xuất video {out_w}×{out_h}, {fps} fps, {n} khung ({n / max(fps, 1):.1f}s) -> {mp4_path.name}')
    _frame_the_film(ctx, nights, join, n, out_w / out_h, mine.params)

    outputs = []
    with video.VideoWriter(mp4_path, out_w, out_h, fps=fps, quality=quality, cfg=ctx.tools, work=ctx.work) as vw:
        t0 = time.time()
        for i, y in enumerate(_joined(ctx, nights, join, out_w, out_h, res == '720p')):
            vw.write(y)
            if keep_frames:
                ok, buf = cv2.imencode('.jpg', (np.clip(y[..., ::-1], 0, 1) * 255.0 + 0.5).astype(np.uint8),
                                       [cv2.IMWRITE_JPEG_QUALITY, 95])
                if ok:
                    jpg = frames_dir / f'{base}_{i + 1:05d}.jpg'
                    buf.tofile(str(jpg))
                    icc.tag(jpg)
            if i == n // 2:
                write_jpg(ctx.work / 'preview.jpg', y, 90, 1280)
            left = (time.time() - t0) / (i + 1) * (n - i - 1)
            done = int(100 * (i + 1) / n)
            if i > 5 and left > 60:
                ctx.log(f'   %% {done} xuất video {i + 1}/{n}, còn khoảng {int(np.ceil(left / 60))} phút')
            else:
                ctx.log(f'   %% {done} xuất video {i + 1}/{n}')

    outputs.append(str(mp4_path))
    if keep_frames:
        outputs.append(str(frames_dir))
    owned.update(_norm(o) for o in outputs)
    try:
        tmp = rec_file.with_suffix('.tmp')
        tmp.write_text(json.dumps(sorted(owned), ensure_ascii=False), encoding='utf-8')
        os.replace(tmp, rec_file)
    except OSError:
        pass
    size = mp4_path.stat().st_size
    try:                                             # what one pixel took: the estimate on the export page goes by it next time
        (ctx.work / 'rate.json').write_text(json.dumps({'quality': quality, 'bppf': size * 8 / (out_w * out_h * n)}), encoding='utf-8')
    except OSError:
        pass
    ctx.log(f'   -> {mp4_path} ({size / 1e6:.1f} MB)')
    return {'outputs': outputs, 'video': str(mp4_path)}
