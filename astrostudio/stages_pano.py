"""'pano': camera RAW frames of a fixed-tripod Milky Way panorama -> one linear picture and its sky mask.

Siril debayers the frames a few at a time (full-size 16-bit FITS are ~270 MB each, so disk use stays bounded); each is
scaled to the output resolution and kept as a small temporary file until the pano is built."""
import json
import os
import shutil
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
from astropy.io import fits

from . import camera, colour, mwlayers, nightscape, pano, panophotos, panosolve, panoview
from .imageio import load_fits_rgb, write_fits_rgb, write_jpg, write_tif16
from .panosolve import Frame, Grid, deg, rad
from .stages import _link_or_copy, _need, stage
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
    def _proc(item, expected):
        idx, f, src = item
        a = load_fits_rgb(src)
        a *= 65535.0
        src.unlink()
        sz = (a.shape[1], a.shape[0])
        if expected is not None and sz != expected:
            raise RuntimeError(f'{f.name} khác cỡ ảnh với các tấm còn lại')
        p9999 = float(np.percentile(a[::7, ::7], 99.99))
        a -= black
        half = cv2.resize(a.mean(2), (sz[0] // 2, sz[1] // 2), interpolation=cv2.INTER_AREA)
        fr_file = d / f'{idx:04d}.npy'
        np.save(fr_file, cv2.resize(a, None, fx=res, fy=res, interpolation=cv2.INTER_AREA).astype(np.float16))
        # hot pixels sit at the same place in every frame: free the float32 frame before medianBlur to bound RAM
        a += 2048
        np.clip(a, 0, 65535, out=a)
        u = a.astype(np.uint16)
        del a
        med = cv2.medianBlur(u, 5)
        cv2.subtract(u, med, dst=u)
        del med
        t0, expo = times[idx]
        px_um = camera.pixel_size(exif[idx].get('camera', '')) or 36000.0 / sz[0]
        trail = expo * 15.04 / (206.265 * 2 * px_um / (focal or 14))        # star trail in pixels of 'half'
        xy = detect(half, n=400) if trail < 5 else detect_trails(half, trail, n=400)
        del half
        fr = Frame(f.name, t0 + expo / 2, xy[:, :2].astype(np.float64), sz[0] // 2, sz[1] // 2)
        fr.exp, fr.level = expo, (light[idx] / ref_light) or 1.0
        fr.short = expo <= 1.5 * e_min                                      # only these make the sky layer
        fr.weight = max(expo / e_min, 1.0) if e_min else 1.0
        fr.held = exif[idx].get('orientation') or 1
        fr.file = fr_file
        return f.name, sz, p9999, u, fr

    def _apply(results):
        nonlocal size, top, hot
        for fname, sz, p9999, ex_, fr in results:
            size = size or sz
            if sz != size:
                raise RuntimeError(f'{fname} khác cỡ ảnh với các tấm còn lại')
            top = max(top, p9999)
            hot = ex_ if hot is None else np.minimum(hot, ex_, out=hot)
            del ex_
            frames.append(fr)
            pct(45 * len(frames) / len(files), f'đọc RAW {len(frames)}/{len(files)}')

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
        items = [(i + k, f, src) for k, (f, src) in enumerate(zip(part, out))]
        n_workers = max(1, min(4, os.cpu_count() or 1, len(items)))
        expected = size
        if n_workers > 1:
            with ThreadPoolExecutor(n_workers) as pool:
                _apply(pool.map(lambda it: _proc(it, expected), items))
        else:
            _apply(_proc(it, expected) for it in items)
        shutil.rmtree(b, ignore_errors=True)
    hot = hot.astype(np.float32)
    hot[hot < max(30.0, 6 * float(np.percentile(hot[::5, ::5], 99)))] = 0
    ctx.log(f'   {int((hot.max(2) > 0).sum())} điểm nóng của cảm biến được xoá')
    hot = cv2.resize(hot, None, fx=res, fy=res, interpolation=cv2.INTER_AREA)
    bits = next((b for b in (12, 14, 16) if top < 1.25 * 2 ** b), 16)
    return frames, size, hot, 0.93 * 2 ** bits - black, focal


def _aligned(ctx, p, share, whole=False):
    """RAW frames -> where each one points, how bright it is, where the land begins. share: what part of the progress bar.
    whole: the sky up to the zenith, and frames in several rows"""
    files = _files(p['lights'])
    if len(files) < 3:
        raise RuntimeError('pano cần ít nhất 3 tấm')
    if any(f.suffix.lower() not in camera.RAW_EXT for f in files):
        raise RuntimeError('pano hiện chỉ nhận file RAW của máy ảnh')
    exif = [camera.read_exif(f) for f in files]
    order = sorted(range(len(files)), key=lambda i: _time(exif[i], files[i])[0])
    files, exif = [files[i] for i in order], [exif[i] for i in order]
    if not p.get('focal') and not any(e.get('focal') for e in exif):
        raise RuntimeError('file RAW không ghi tiêu cự: đặt tham số "focal" (mm) cho bước ghép pano')
    res = float(np.clip(p.get('res', 0.6), 0.1, 1.0))
    cam = exif[0].get('camera', '')
    black = camera.raw_black(files[0])
    if black is None:
        black = 0.0
        ctx.log(f'   ! không biết mức đen của {cam or "máy này"}: tối góc có thể cân chưa hết')

    ctx.log(f'   {cam}: {len(files)} tấm, mức đen {black:g}')
    frames, size, hot, sat, focal = _prepare(ctx, files, exif, black, res, share)
    pix = p.get('pixelsize') or camera.pixel_size(cam)
    focal = p.get('focal') or focal
    f_half = focal / ((pix or 36000.0 / size[0]) * 1e-3 * size[0] / frames[0].w)
    lens, t_ref = panosolve.solve_frames(frames, f_half, ctx.log,
                                         lambda k, n: share(45 + 10 * k / n, f'định vị sao {k}/{n}'))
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
    load = _loader(hot)

    # a small copy of every frame in memory for the coarse pass
    native = deg(1 / lens['f']) * frames[0].w / hot.shape[1]          # degrees per pixel of the scaled frames
    s = min(1.0, native / (0.7 * COARSE))
    for f in good:
        f.img = cv2.resize(load(f), None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    coef = pano.match_brightness(frames, H, t_ref, log=ctx.log)
    cg = panosolve.make_grid(frames, H, t_ref, rad(COARSE), **({'alt_hi': 90.0} if whole else {}))
    renders, cover, single = pano.coarse(frames, H, t_ref, cg, coef,
                                         lambda k, n: share(55 + 8 * k / n, 'tìm đường chân trời'))
    path, differ, crisp = pano.find_skyline(renders, cover['sky'] & cover['ground'], COARSE)
    if whole:
        path = np.round(pano.close_pits(path, COARSE)).astype(path.dtype)
    strips = pano.find_strips(frames, H, t_ref, cg, single, path, landed=whole)
    lay = pano.Layout(cg, path, differ, crisp, strips)
    for f in good:
        f.img = None
    rows = np.arange(cg.H)[:, None]
    covered = np.where(rows < path[None, :], cover['sky'], cover['ground'])
    native = deg(1 / lens['f']) * frames[0].w / size[0] / res
    return SimpleNamespace(frames=frames, good=good, H=H, t_ref=t_ref, spread=spread, coef=coef, cg=cg, lay=lay, covered=covered,
                           renders=renders, native=native, sat=sat, hot=hot, load=load, cam=cam, focal=focal, pix=pix)


def _loader(hot):
    def load(f):
        a = np.load(f.file).astype(np.float32) - hot
        a /= f.level
        return a
    return load


def _frame_rows(a):
    """what the app shows about every frame"""
    info = []
    for f in a.frames:
        row = {'name': f.name, 'sweep': f.sweep + 1, 'exp': f.exp, 'layer': 'trời + đất' if f.short else 'đất'}
        if f.sol:
            c = a.H @ f.R_ground(a.t_ref) @ [0, 0, 1.0]
            row.update(stars=f.sol['stars'], resid_arcsec=round(f.sol['resid_arcsec'], 1),
                       az=round(float(deg(np.arctan2(-c[1], c[0])) % 360), 1), alt=round(float(deg(np.arcsin(c[2]))), 1),
                       gain=round(f.gain, 3), guided=bool(f.sol.get('guided')))
        info.append(row)
    return info


@stage('pano', version=1)
def st_pano(ctx, p, art):
    """Older projects: aligned and laid out in one go, azimuth / altitude only. New ones: pano_align, pano_view."""
    def pct(v, label):
        ctx.log(f'   %% {int(v)} {label}')
    a = _aligned(ctx, p, pct)
    frames, H, t_ref, spread, coef, cg, lay, covered = a.frames, a.H, a.t_ref, a.spread, a.coef, a.cg, a.lay, a.covered
    sat, load, cam, focal, pix, fine = a.sat, a.load, a.cam, a.focal, a.pix, a.native
    if p.get('crop', 'fill') == 'fill':
        r0, r1, c0, c1 = pano.biggest_rectangle(cv2.erode(covered.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)
    else:
        r0, r1 = np.nonzero(covered.any(1))[0][[0, -1]] + [0, 1]
        c0, c1 = np.nonzero(covered.any(0))[0][[0, -1]] + [0, 1]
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
    info = _frame_rows(a)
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


# ---------------------------------------------------------------- new projects: align once, then lay out as often as wanted
FRAME_KEYS = ('name', 't', 'w', 'h', 'sol', 'sweep', 'gain', 'exp', 'level', 'short', 'weight')


def _picture(a, real=None):
    """the coarse canvas as a small finished-looking picture: what the framing page shows while its sliders move"""
    cg, line = a.cg, a.lay.alt_line
    alt = (deg(cg.alt1) - np.arange(cg.H) * deg(cg.step))[:, None]
    m = np.clip((alt - line + a.lay.feather) / (2 * a.lay.feather), 0, 1)[..., None]
    x = a.renders['sky'][0] * m + a.renders['ground'][0] * (1 - m)
    if real is not None:                                               # as the camera shot it
        return np.where(a.covered[..., None], mwlayers.srgb(real(x.astype(np.float32))) * 255, 0).astype(np.uint8)
    x = x / np.maximum(np.median(x[a.covered & (m[..., 0] > .99)], 0), 1e-6)            # grey sky: no white balance yet
    if a.rgb_cam is not None:
        x = camera.true_colour(x, a.rgb_cam)
    y = mwlayers.curve_colour(x, mwlayers.SOFT / .8, 16 * .8 / mwlayers.SOFT)
    return np.where(a.covered[..., None], np.clip(y, 0, 1) * 255, 0).astype(np.uint8)


def even_picture(a):
    """a.picture (open_align) with the sky brought to grey, as pano_view with 'even' will show it"""
    from . import lens
    from .milkyway import POLE
    cg, z = a.cg, a.z
    alt = (deg(cg.alt1) - np.arange(cg.H) * deg(cg.step))[:, None]
    line, feather = np.asarray(z['alt_line'], float), np.maximum(np.asarray(z['feather'], float), 1e-3)
    sky = np.where(a.covered, np.clip((alt - line + feather) / (2 * feather), 0, 1), 0).astype(np.float32)
    lat = np.degrees(np.arcsin(np.clip(cg.dirs(0, cg.H, 0, cg.W) @ np.asarray(a.H) @ POLE, -1, 1))).reshape(cg.H, cg.W)
    x = a.picture.astype(np.float32)
    g = lens.even_sky(x, sky, lambda *_: None, near=.035, skip=np.abs(lat) < 8)
    return a.picture if g is None else np.clip(x * g, 0, 255).astype(np.uint8)


def open_align(folder):
    """What pano_align wrote -> everything the layout needs, without the frames themselves. Fast: the app calls it too."""
    d = json.loads((Path(folder) / 'align.json').read_text(encoding='utf-8'))
    with np.load(Path(folder) / 'align.npz') as f:
        z = {k: f[k] for k in f.files}
    cg = Grid.__new__(Grid)
    cg.az0, cg.alt1, cg.step, cg.W, cg.H = d['grid']
    return SimpleNamespace(cg=cg, covered=z['covered'], picture=z['picture'], H=z['H'], scene=d['scene'], native=rad(d['native']),
                           data=d, z=z)


@stage('pano_align', version=1)
def st_pano_align(ctx, p, art):
    """RAW frames -> the frames debayered, solved and evened out, kept for pano_view"""
    def pct(v, label):
        ctx.log(f'   %% {int(min(99, v * 100 / 63))} {label}')
    a = _aligned(ctx, p, pct, whole=True)
    own = bool(p.get('as_shot'))                                       # new projects (AGENTS.md 0.1): the maker's colours, nothing of our own
    if own:
        real, gains, m = colour.developer(str(_files(p['lights'])[0]), {'camera': a.cam}, ctx.siril.exe, float(a.sat), ctx.log)
        a.rgb_cam = None
    else:
        a.rgb_cam = colour.find(str(_files(p['lights'])[0]), {'camera': a.cam}, ctx.siril.exe, ctx.log)
    keep = ctx.work / 'frames'
    shutil.rmtree(keep, ignore_errors=True)
    (ctx.work / 'tmp').rename(keep)
    for f in a.frames:
        f.file = f.file.name
    lay, cg = a.lay, a.cg
    c = np.mean([a.H @ f.R_ground(a.t_ref) @ [0, 0, 1.0] for f in a.good], 0)
    top = deg(cg.alt1) - np.nonzero(a.covered.any(1))[0][0] * deg(cg.step)
    pic = _picture(a, (lambda x: real(x) / np.float32(a.sat)) if own else None)
    np.savez(ctx.work / 'align.npz', covered=a.covered, picture=pic, H=a.H, coef=a.coef, hot=a.hot, alt_line=lay.alt_line,
             feather=lay.feather, alt_land=lay.alt_land, near=lay.near,
             **{f'strip{i}_{k}': v for i, s in enumerate(lay.strips) for k, v in zip('lr', s[1:])})
    info = _frame_rows(a)
    (ctx.work / 'align.json').write_text(json.dumps(
        {'grid': [float(cg.az0), float(cg.alt1), float(cg.step), cg.W, cg.H], 't_ref': a.t_ref, 'native': a.native,
         'sat': float(a.sat), 'scene': {'centre': [float(v) for v in c], 'top': float(top)}, 'spread_deg': round(2 * a.spread, 1),
         'frames': [{**{k: getattr(f, k) for k in FRAME_KEYS}, 'file': f.file} for f in a.frames],
         'strips': [s[0].name for s in lay.strips], 'rgb_cam': None if a.rgb_cam is None else a.rgb_cam.tolist(),
         **({'maker': [gains, m]} if own else {})}, ensure_ascii=False, default=float), encoding='utf-8')
    cv2.imencode('.jpg', pic[..., ::-1])[1].tofile(str(ctx.work / 'preview.jpg'))
    try:                                                               # a hint for the user, never a reason to stop
        (ctx.work / 'sharp.json').unlink(missing_ok=True)
        panophotos.sharpness(ctx.work, log=ctx.log)
    except Exception as e:  # noqa: BLE001
        ctx.log(f'   ! không đo được độ nét các tấm: {e}')
    pct(63, '')
    return {'pano': str(ctx.work / 'align.json'), 'pano_info': info,
            'meta': {**art.get('meta', {}), 'camera': a.cam, 'focal': a.focal, 'pixelsize': a.pix}}


@stage('pano_view', version=1)
def st_pano_view(ctx, p, art):
    """The aligned frames -> one linear picture in the projection and framing asked for (panoview.py), with its sky mask and
    the place of the Milky Way in it: the inputs of 'starnet' and 'mw_layers'"""
    from .milkyway import POLE
    folder = Path(_need(art, 'pano', 'pano_view')).parent
    ph = panophotos.open_photos(folder)
    a, frames, lay = ph.a, ph.frames, ph.lay
    d, z = a.data, a.z
    v, q = panoview.plan(a.cg, a.covered, a.scene, p, a.native)
    ctx.log(f'   {NAMES[q["proj"]]}, khung {v.W}×{v.H} ({v.W * v.H / 1e6:.0f} MP), {deg(v.step) * 60:.1f}′ mỗi điểm ảnh ở giữa')
    load, own = _loader(z['hot']), {}
    if p.get('match'):                                                  # only when the user ticked it
        ctx.log('   %% 1 cân màu giữa các tấm')
        pano.match_colours(frames, a.H, d['t_ref'], z['coef'], a.cg, z['alt_line'], load, ctx.log)
        own = {'top': float(d['sat'])}
    if p.get('masks') or p.get('skip'):                                 # painted, or left out, on the framing page
        own.update(marks=panophotos.read_marks(ctx.root, p.get('masks')), skip=p.get('skip') or ())
        ctx.log(f'   vùng Giữ / Bỏ trên {len(p.get("masks") or {})} tấm, bỏ hẳn {len(p.get("skip") or ())} tấm')
    rgb, sky, cov = pano.render_view(frames, a.H, d['t_ref'], lay, z['coef'], v, load,
                                     lambda k, n: ctx.log(f'   %% {int(90 * k / n)} ghép tấm {k}/{n}'), **own)
    if p.get('as_shot'):
        return _as_shot(ctx, rgb, sky, cov, d, panoview.galactic_latitude(v, a.H, POLE), art)
    wb = pano.star_white_balance(rgb, sky, d['sat'], ctx.log)
    top = d['sat'] * float(wb.min())
    rgb = np.minimum(rgb * wb, top)                                     # blown lights stay white, not magenta
    if d.get('rgb_cam'):
        rgb = camera.true_colour(rgb, d['rgb_cam'], top)
        ctx.log('   màu thật: áp ma trận màu của máy ảnh')
    if p.get('flatten', True):
        from .stages_milkyway import flat_sky
        rgb = np.minimum(flat_sky(rgb, sky, log=lambda *_: None), top)
        ctx.log('   san nền trời: bớt loang màu và chênh sáng giữa các vùng trời')
    lat = panoview.galactic_latitude(v, a.H, POLE)
    if p.get('even'):                                                   # town light and air glow differ all round: grey everywhere
        from . import lens
        g = lens.even_sky(rgb, sky, ctx.log, near=.035, skip=np.abs(lat) < 8)
        rgb = rgb if g is None else np.minimum(rgb * g, top)
    if p.get('whole'):                                                  # nothing cut off at the top
        rgb /= max(float(rgb[cov].max()) * 1.01, 1e-6)
    else:
        rgb /= max(min(float(np.percentile(rgb[::3, ::3][cov[::3, ::3]], 99.9)) * 1.3, top), 1e-6)       # as in mw_split
    rgb[~cov] = 0
    out, mask, info = ctx.work / 'pano.fits', ctx.work / 'sky_mask.png', ctx.work / 'sky.json'
    write_fits_rgb(out, np.clip(rgb + nightscape.PEDESTAL, 0, 1))
    cv2.imencode('.png', (sky * 65535).astype(np.uint16))[1].tofile(str(mask))
    info.write_text(json.dumps({'sol': {'lat': np.round(lat, 2).tolist()}, 'colour': True}), encoding='utf-8')
    return {'linear': str(out), 'sky_mask': str(mask), 'sky_info': str(info),
            'meta': {**art.get('meta', {}), 'solved': True}}


def _as_shot(ctx, rgb, sky, cov, d, lat, art):
    """New projects: the joined frames in the maker's colours, as bright as they were shot. 'unit' leads back to that brightness"""
    top = float(d['sat'])
    rgb = camera.maker_colour(rgb, *d['maker'], top) / np.float32(top)
    unit = max(float(rgb[cov].max()) * 1.01, 1e-6)
    rgb /= unit
    rgb[~cov] = 0
    out, mask, info = ctx.work / 'pano.fits', ctx.work / 'sky_mask.png', ctx.work / 'sky.json'
    write_fits_rgb(out, np.clip(rgb + nightscape.PEDESTAL, 0, 1))
    cv2.imencode('.png', (sky * 65535).astype(np.uint16))[1].tofile(str(mask))
    info.write_text(json.dumps({'sol': {'lat': np.round(lat, 2).tolist()}, 'colour': True, 'own': True, 'unit': unit}), encoding='utf-8')
    return {'linear': str(out), 'sky_mask': str(mask), 'sky_info': str(info), 'meta': {**art.get('meta', {}), 'solved': True}}


NAMES = {'equirect': 'trải phẳng', 'mercator': 'giữ hình dạng', 'stereo': 'mắt cá mềm', 'allsky': 'toàn bầu trời'}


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
