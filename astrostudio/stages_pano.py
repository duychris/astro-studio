"""'pano': camera RAW frames of a fixed-tripod Milky Way panorama -> one linear picture and its sky mask.

Siril debayers the frames a few at a time (full-size 16-bit FITS are ~270 MB each, so disk use stays bounded); each is
scaled to the output resolution and kept as a small temporary file until the pano is built."""
import json
import os
import shutil
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
from astropy.io import fits

from . import camera, nightscape, pano, panosolve
from .imageio import load_fits_rgb, write_fits_rgb, write_jpg, write_tif16
from .panosolve import Frame, Grid, deg, rad
from .stages import _link_or_copy, stage
from .stages_camera import _files
from .widesolve import detect, detect_trails

BATCH = 4                   # frames debayered at once
COARSE = 0.1                # degrees per pixel of the pass that finds the skyline and the seams


def _time(ex, path):
    """(start of the exposure in s, exposure in s). Files without a capture time fall back to the file date."""
    try:
        t = datetime.strptime(ex['date'], '%Y:%m:%d %H:%M:%S').timestamp()
    except (KeyError, ValueError):
        t = Path(path).stat().st_mtime
    return t, float(ex.get('exposure') or 0)


def _prepare(ctx, files, exif, black, res, pct):
    """Debayer, take the black level out, find the stars, scale to the output size. -> [Frame], full size (w, h), sat"""
    d = ctx.work / 'tmp'
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir()
    need = len(files) * 110e6 * (res / 0.6) ** 2 + BATCH * 400e6
    free = shutil.disk_usage(d).free
    if free < need * 1.15:
        raise RuntimeError(f'ổ đĩa còn {free / 1e9:.1f} GB trống, bước ghép pano cần khoảng {need * 1.15 / 1e9:.1f} GB')
    times = [_time(e, f) for e, f in zip(exif, files)]
    light = [e * float(x.get('iso') or 100) / float(x.get('fnumber') or 1) ** 2 for (_, e), x in zip(times, exif)]
    ref_light = float(np.median([li for li, (_, e) in zip(light, times)])) or 1.0
    e_min = min(e for _, e in times) or 1.0
    focal = next((float(e['focal']) for e in exif if e.get('focal')), None)
    frames, hot, size, top = [], None, None, 0.0
    for i in range(0, len(files), BATCH):
        part = files[i:i + BATCH]
        b = d / 'b'
        shutil.rmtree(b, ignore_errors=True)
        b.mkdir()
        for k, f in enumerate(part, 1):
            _link_or_copy(f, b / f'raw_{k:05d}{f.suffix.lower()}')
        ctx.siril.run(b, ['convert f -debayer -out=.'], bits=16, name='convert.ssf', quiet=True)
        out = sorted(b.glob('f_*.fits'))
        if len(out) != len(part):
            raise RuntimeError(f'Siril chỉ đọc được {len(out)}/{len(part)} file RAW')
        for k, (f, src) in enumerate(zip(part, out)):
            a = load_fits_rgb(src) * 65535.0
            src.unlink()
            size = size or (a.shape[1], a.shape[0])
            if (a.shape[1], a.shape[0]) != size:
                raise RuntimeError(f'{f.name} khác cỡ ảnh với các tấm còn lại')
            top = max(top, float(np.percentile(a[::7, ::7], 99.99)))
            a -= black
            # hot pixels sit at the same place in every frame: keep the smallest excess over the neighbours seen so far
            u = np.clip(a + 2048, 0, 65535).astype(np.uint16)
            ex_ = cv2.subtract(u, cv2.medianBlur(u, 5))
            hot = ex_ if hot is None else np.minimum(hot, ex_)
            del u, ex_
            t0, expo = times[i + k]
            half = cv2.resize(a.mean(2), (size[0] // 2, size[1] // 2), interpolation=cv2.INTER_AREA)
            px_um = camera.pixel_size(exif[i + k].get('camera', '')) or 36000.0 / size[0]
            trail = expo * 15.04 / (206.265 * 2 * px_um / (focal or 14))        # star trail in pixels of 'half'
            xy = detect(half, n=400) if trail < 5 else detect_trails(half, trail, n=400)
            fr = Frame(f.name, t0 + expo / 2, xy[:, :2].astype(np.float64), half.shape[1], half.shape[0])
            fr.exp, fr.level = expo, (light[i + k] / ref_light) or 1.0
            fr.short = expo <= 1.5 * e_min                                      # only these make the sky layer
            fr.weight = max(expo / e_min, 1.0) if e_min else 1.0
            fr.file = d / f'{i + k:04d}.npy'
            np.save(fr.file, cv2.resize(a, None, fx=res, fy=res, interpolation=cv2.INTER_AREA).astype(np.float16))
            frames.append(fr)
            pct(45 * len(frames) / len(files), f'đọc RAW {len(frames)}/{len(files)}')
            del a, half
        shutil.rmtree(b, ignore_errors=True)
    hot = hot.astype(np.float32)
    hot[hot < max(30.0, 6 * float(np.percentile(hot[::5, ::5], 99)))] = 0
    ctx.log(f'   {int((hot.max(2) > 0).sum())} điểm nóng của cảm biến được xoá')
    hot = cv2.resize(hot, None, fx=res, fy=res, interpolation=cv2.INTER_AREA)
    bits = next((b for b in (12, 14, 16) if top < 1.25 * 2 ** b), 16)
    return frames, size, hot, 0.93 * 2 ** bits - black, focal


@stage('pano', version=1)
def st_pano(ctx, p, art):
    files = _files(p['lights'])
    if len(files) < 3:
        raise RuntimeError('pano cần ít nhất 3 tấm')
    if any(f.suffix.lower() not in camera.RAW_EXT for f in files):
        raise RuntimeError('pano hiện chỉ nhận file RAW của máy ảnh')
    exif = [camera.read_exif(f) for f in files]
    order = sorted(range(len(files)), key=lambda i: _time(exif[i], files[i])[0])
    files, exif = [files[i] for i in order], [exif[i] for i in order]
    res = float(np.clip(p.get('res', 0.6), 0.1, 1.0))
    cam = exif[0].get('camera', '')
    black = camera.raw_black(files[0])
    if black is None:
        black = 0.0
        ctx.log(f'   ! không biết mức đen của {cam or "máy này"}: tối góc có thể cân chưa hết')

    def pct(v, label):
        ctx.log(f'   %% {int(v)} {label}')

    ctx.log(f'   {cam}: {len(files)} tấm, mức đen {black:g}')
    frames, size, hot, sat, focal = _prepare(ctx, files, exif, black, res, pct)
    pix = p.get('pixelsize') or camera.pixel_size(cam)
    focal = p.get('focal') or focal
    if not focal:
        raise RuntimeError('file RAW không ghi tiêu cự: đặt tham số "focal" (mm) cho bước ghép pano')
    f_half = focal / ((pix or 36000.0 / size[0]) * 1e-3 * size[0] / frames[0].w)
    lens, t_ref = panosolve.solve_frames(frames, f_half, ctx.log,
                                         lambda k, n: pct(45 + 10 * k / n, f'định vị sao {k}/{n}'))
    good = [f for f in frames if f.sol]
    shorts = [f for f in good if f.short]
    if len(shorts) < 2:
        raise RuntimeError('cần ít nhất hai tấm phơi ngắn có sao để làm lớp trời')
    n_long = len(good) - len(shorts)
    if n_long:
        ctx.log(f'   {n_long} tấm phơi dài hơn: chỉ dùng cho mặt đất, vì sao trong đó đã thành vệt')
    t_ref = float(np.median([f.t for f in shorts]))
    H, spread = panosolve.horizon_frame(frames, t_ref, ctx.log)
    if spread > 2:
        ctx.log(f'   ! trục xoay các lượt lệch nhau {2 * spread:.0f}°: chân trời chỉ là ước lượng, chỉnh bằng '
                f'"Nghiêng chân trời" và "Cong chân trời" ở trang Kiểm tra khung nếu cần')
    H = panosolve.tilt(H, frames, t_ref, float(p.get('roll', 0)), float(p.get('pitch', 0)))

    def load(f, small=None):
        a = np.load(f.file).astype(np.float32) - hot
        a /= f.level
        return a

    # a small copy of every frame in memory for the coarse pass
    native = deg(1 / lens['f']) * frames[0].w / hot.shape[1]          # degrees per pixel of the scaled frames
    s = min(1.0, native / (0.7 * COARSE))
    for f in good:
        f.img = cv2.resize(load(f), None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    coef = pano.match_brightness(frames, H, t_ref, log=ctx.log)
    cg = panosolve.make_grid(frames, H, t_ref, rad(COARSE))
    renders, cover, single = pano.coarse(frames, H, t_ref, cg, coef,
                                         lambda k, n: pct(55 + 8 * k / n, 'tìm đường chân trời'))
    path, differ, crisp = pano.find_skyline(renders, cover['sky'] & cover['ground'], COARSE)
    strips = pano.find_strips(frames, H, t_ref, cg, single, path)
    lay = pano.Layout(cg, path, differ, crisp, strips)
    for f in good:
        f.img = None
    rows = np.arange(cg.H)[:, None]
    covered = np.where(rows < path[None, :], cover['sky'], cover['ground'])
    if p.get('crop', 'fill') == 'fill':
        r0, r1, c0, c1 = pano.biggest_rectangle(cv2.erode(covered.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)
    else:
        r0, r1 = np.nonzero(covered.any(1))[0][[0, -1]] + [0, 1]
        c0, c1 = np.nonzero(covered.any(0))[0][[0, -1]] + [0, 1]
    fine = deg(1 / lens['f']) * frames[0].w / size[0] / res
    g = Grid(cg.az0 + c0 * cg.step, cg.az0 + c1 * cg.step, cg.alt1 - r1 * cg.step, cg.alt1 - r0 * cg.step, rad(fine))
    ctx.log(f'   khung {g.W}×{g.H} ({g.W * g.H / 1e6:.0f} MP), {deg(c1 * cg.step - c0 * cg.step):.0f}° × '
            f'{deg((r1 - r0) * cg.step):.0f}°, {fine * 60:.1f}′ mỗi điểm ảnh')
    rgb, sky, cov = pano.render(frames, H, t_ref, lay, coef, g, load,
                                lambda k, n: pct(63 + 35 * k / n, f'ghép tấm {k}/{n}'))
    wb = pano.star_white_balance(rgb, sky, sat, ctx.log)
    rgb = np.minimum(rgb * wb, sat * float(wb.min())) / (sat * float(wb.min()))      # blown lights stay white, not magenta
    rgb[~cov] = 0
    # 32-bit linear, a small pedestal so that noise around black is not clipped by later steps
    out, mask = ctx.work / 'pano.fits', ctx.work / 'sky_mask.png'
    write_fits_rgb(out, np.clip(rgb + 0.002, 0, 1))
    cv2.imencode('.png', (sky * 65535).astype(np.uint16))[1].tofile(str(mask))      # imwrite fails on Vietnamese paths
    info = []
    for f in frames:
        row = {'name': f.name, 'sweep': f.sweep + 1, 'exp': f.exp, 'layer': 'trời + đất' if f.short else 'đất'}
        if f.sol:
            c = H @ f.R_ground(t_ref) @ [0, 0, 1.0]
            row.update(stars=f.sol['stars'], resid_arcsec=round(f.sol['resid_arcsec'], 1),
                       az=round(float(deg(np.arctan2(-c[1], c[0])) % 360), 1), alt=round(float(deg(np.arcsin(c[2]))), 1),
                       gain=round(f.gain, 3), guided=bool(f.sol.get('guided')))
        info.append(row)
    x = (np.arange(g.W) * g.step / cg.step + c0)
    line = (deg(g.alt1) - np.interp(x, np.arange(cg.W), lay.alt_line)) / deg(g.step) / g.H      # 0 = top, 1 = bottom
    (ctx.work / 'pano_info.json').write_text(json.dumps(
        {'frames': info, 'spread_deg': round(2 * spread, 1), 'deg_per_px': fine, 'white_balance': [float(v) for v in wb],
         'vignetting': [float(v) for v in coef], 'line': [round(float(v), 4) for v in line[::max(1, g.W // 800)]]},
        ensure_ascii=False, indent=1), encoding='utf-8')
    if not os.environ.get('ASTROSTUDIO_KEEP_TMP'):
        shutil.rmtree(ctx.work / 'tmp', ignore_errors=True)
    pct(100, '')
    return {'linear': str(out), 'sky_mask': str(mask), 'pano_info': info,
            'meta': {**art.get('meta', {}), 'camera': cam, 'focal': focal, 'pixelsize': pix}}


@stage('pano_finish', version=1)
def st_pano_finish(ctx, p, art):
    """Linear pano + sky mask -> finished picture (nightscape.py: sky and land developed separately)."""
    src, m = art.get('linear'), art.get('sky_mask')
    if not src or not m:
        raise RuntimeError('pano_finish cần kết quả của bước ghép pano')
    rgb = load_fits_rgb(src)
    sky = nightscape.load_mask(m)
    if rgb.shape[:2] != sky.shape:
        raise RuntimeError(f'ảnh {rgb.shape[1]}x{rgb.shape[0]} và mặt nạ trời {sky.shape[1]}x{sky.shape[0]} lệch cỡ')
    final = nightscape.finish(rgb, sky, p)
    out = ctx.work / 'finish.tif'
    write_tif16(out, final)
    write_jpg(ctx.work / 'preview.jpg', final, 90, 1600)
    return {'image': str(out)}
