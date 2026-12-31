"""'star_trails': RAW frames from a fixed tripod -> the layers of a star trail picture; 'trails_finish': layers + sliders -> picture.
The calculation is in trails.py. The frames are opened a few at a time."""
import json
import shutil
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
from scipy.spatial import cKDTree

from . import badframes, camera, colour, flashes, frames, milkyway, nightscape, pano, sensor, skymask, trails
from .imageio import load_fits_rgb, write_fits_rgb, write_jpg, write_tif16
from .stages import _need, stage
from .stages_camera import _files



def _time(ex, path):
    try:
        return datetime.strptime(ex['date'], '%Y:%m:%d %H:%M:%S').timestamp()
    except (KeyError, ValueError):
        return Path(path).stat().st_mtime


def pauses(times, exposures):
    """-> usual pause between two frames in s, [(index of the frame after it, pause)] for the long ones.
    Cameras note whole seconds, so the usual pause is a mean over the run and not one difference"""
    d = np.diff(times)
    if not len(d):
        return 0.0, []
    e = np.asarray(exposures[:-1], float)
    usual = d - e < np.median(d - e) + 2.5
    base = max(float((d - e)[usual].mean()), 0.0)
    return base, [(i + 1, float(d[i] - e[i])) for i in np.flatnonzero(~usual)]


def _decode(ctx, files, black, size):
    """float32 pictures one by one, black level taken out; the next few are opened while one is used"""
    for a in frames.colour_frames(files, size):
        a -= black
        yield a


def _master(ctx, files, black, size, what):
    """plain mean of darks or flats"""
    if not files:
        return None
    ctx.log(f'   master {what}: {len(files)} frames')
    total, n = 0, 0
    for a in _decode(ctx, files, black, size):
        total, n = total + a, n + 1
    return total / n


def movers(s0, s1):
    """Which detections of s0 (x, y) are stars: they glide on together with their neighbours. Lamps stand still or blink"""
    if min(len(s0), len(s1)) < 30:
        return np.zeros(len(s0), bool)
    d, k = cKDTree(s1).query(s0)
    v = s1[k] - s0
    c = (s0 - s0.mean(0)) / (s0.std(0) + 1e-9)
    x, y = c.T
    A = np.stack([np.ones_like(x), x, y, x * x, x * y, y * y, x ** 3, x * x * y, x * y * y, y ** 3], 1)
    go = (d > 1.5) & (d < 25)
    # where a voting window agrees on one motion, start from that motion
    near = cKDTree(s0[go]) if go.sum() > 30 else None
    if near is None:
        return np.zeros(len(s0), bool)
    mid = np.median(v[go][near.query(s0, k=25)[1]], 1)
    ok = go & (np.hypot(*(v - mid).T) < 1.5)
    for _ in range(6):
        if ok.sum() < 30:
            return np.zeros(len(s0), bool)
        fit = A @ np.linalg.lstsq(A[ok], v[ok], rcond=None)[0]
        ok = go & (np.hypot(*(v - fit).T) < 1.0)
    p = s0[ok]
    far = cKDTree(p).query(p, k=6)[0][:, 5]              # a lone one far from all others fitted in by chance
    ok[np.flatnonzero(ok)[far > 4 * np.median(far)]] = False
    return ok


def _stars(half, log):
    """half: {frame number: half-size picture}, with frame 0 -> stars of frame 0 (x, y), how far the fastest move per frame.
    Several distances in time are tried: too short and nothing has moved, too long and a star is taken for its neighbour"""
    from .widesolve import detect
    pts = {}
    for i, a in half.items():
        try:
            pts[i] = detect(a, 6000)[:, :2] * 2
        except ValueError:                              # nothing found at all
            pts[i] = np.zeros((0, 2))
    best, speed = np.zeros((0, 2)), 0.0
    for i in sorted(set(pts) - {0}):
        ok = movers(pts[0], pts[i])
        if ok.sum() > max(len(best), 29):
            best = pts[0][ok]
            speed = float(np.percentile(cKDTree(pts[i]).query(best)[0], 95)) / i
    if not len(best):
        log('   ! quá ít sao để tìm đường chân trời: coi cả ảnh là trời')
    else:
        log(f'   {len(best)} sao đang di chuyển, nhanh nhất {speed:.1f} điểm ảnh mỗi tấm')
    return best, speed


def _skyline(mean, stars, log):
    """-> sky mask 0..1"""
    h, w = mean.shape[:2]
    if not len(stars):
        return np.ones((h, w), np.float32)
    row, clear = milkyway.skyline(mean, stars / [w, h])
    m = milkyway.line_mask(row, clear, w, h).astype(np.float32)
    log(f'   đất chiếm {100 * float((m < .5).mean()):.0f} % ảnh')
    return m


@stage('star_trails', version=1)
def st_star_trails(ctx, p, art):
    def pct(v, label):
        ctx.log(f'   %% {int(v)} {label}')
    files = _files(p['lights'])
    if p.get('skip'):
        out = {badframes.same(f) for f in p['skip']}
        files = [f for f in files if badframes.same(f) not in out]
    if len(files) < 5:
        raise RuntimeError('ghép vệt sao cần ít nhất 5 tấm chụp liên tục')
    if any(f.suffix.lower() not in camera.RAW_EXT for f in files):
        raise RuntimeError('ghép vệt sao hiện chỉ nhận file RAW của máy ảnh')
    exif = {f: camera.read_exif(f) for f in files}
    files.sort(key=lambda f: (_time(exif[f], f), f.name))
    ex = [exif[f] for f in files]
    n, cam = len(files), ex[0].get('camera', '')
    expo = [float(e.get('exposure') or 0) for e in ex]
    times = [_time(e, f) for e, f in zip(ex, files)]
    focal = p.get('focal') or next((float(e['focal']) for e in ex if e.get('focal')), None)
    pix = p.get('pixelsize') or camera.pixel_size(cam)
    pause, holes = pauses(times, expo)
    minutes = (times[-1] - times[0] + expo[-1]) / 60
    ctx.log(f'   {cam}: {n} tấm trong {minutes:.0f} phút, vệt dài khoảng {minutes * .25:.1f}°; máy nghỉ khoảng {pause:.1f} giây giữa hai tấm')
    if pause > .6 * max(np.median(expo), 1):
        ctx.log('   ! máy nghỉ lâu giữa hai tấm nên vệt có thể bị đứt: lần sau tắt khử nhiễu phơi sáng lâu trong máy')
    if holes:
        ctx.log(f'   ! {len(holes)} chỗ máy ngừng chụp lâu hơn (lâu nhất {max(s for _, s in holes):.0f} giây): vệt có khoảng hở ở đó')
    if max(expo) > 1.5 * max(min(expo), 1e-3):
        ctx.log('   ! các tấm có thời gian phơi khác nhau: vệt có thể sáng tối không đều')

    black = camera.raw_black(files[0], bool(p.get('file_black')))
    if black is None:
        black = camera.black_level(cam) or 0.0
    mem = files[0].stat().st_size * 6
    size = int(np.clip(shutil.disk_usage(ctx.work).free * .2 / mem, 2, 8))
    dark = _master(ctx, _files(p.get('darks')), black, size, 'dark')
    flat = _master(ctx, _files(p.get('flats')), black, size, 'flat')
    if flat is not None and not trails.is_flat(flat):
        ctx.log('   ! ảnh được xếp loại flat trông như ảnh chụp cảnh: không dùng')
        flat = None
    if flat is not None:
        flat = cv2.GaussianBlur(np.maximum(flat, 1), (0, 0), 1)      # short exposures: their own dark signal does not matter
        flat = np.maximum(flat / np.percentile(flat[::9, ::9], 99, (0, 1)), .05).astype(np.float32)

    lit = other = keep = off = [None] * n            # keep: lit without the even light, which is taken off instead
    if p.get('plain'):
        maps = flashes.look(files, lambda i, m: pct(8 * i / m, f'tìm tấm bị đèn rọi {i}/{m}'))
        found = None if maps is None else flashes.find(maps, black)
        if found:
            lit, other = found
            flashes.note(lit, ctx.log)
            off, keep = flashes.veil(maps, lit, black)
        del maps
    top, seen, ahead, half, st = 0.0, 0, None, {}, None
    passing = skymask.Passing() if p.get('by_stars') else None
    steps = [i for i in (0, 1, 2, 4, 8) if i < n]

    def small(f):
        return cv2.resize(f.mean(2), (f.shape[1] // 2, f.shape[0] // 2), interpolation=cv2.INTER_AREA).astype(np.float32)
    turn = {3: 2, 6: -1, 8: 1}.get(ex[0].get('orientation'))        # as the camera was held
    early = turn if p.get('upright') else None
    raw_shape = shape = None
    burnt = None
    if p.get('as_shot'):
        # a lamp in drifting fog is burnt in some frames only: cut to white frame by frame, as every RAW converter does. The mean of
        # readings cut at one level for all three colours is pink
        white, own = camera.white_level(files[0]), colour.maker(str(files[0]), {'camera': cam}, lambda *_: None)
        if white and own:
            full = next((b for b in (12, 14, 16) if white < 1.25 * 2 ** b), 16)
            burnt = ((.93 * 2 ** full - black) / np.asarray(own[0], np.float32)).astype(np.float32)
    for f in _decode(ctx, files, black, size):
        if raw_shape is None:
            raw_shape = f.shape
        if f.shape != raw_shape:
            raise RuntimeError(f'{files[seen].name} khác cỡ ảnh với các tấm còn lại')
        top = max(top, float(np.percentile(f[::7, ::7], 99.99)) + black)
        if dark is not None:
            f = f - dark
        if flat is not None:
            f = f / flat
        f = f.astype(np.float32)
        if burnt is not None:
            f = np.minimum(f, burnt)
        shot = None
        if off[seen] is not None:
            shot, light = f, np.dstack([flashes.full(x, f.shape) for x in off[seen]])
            f = f - (light if flat is None else light / flat)
        if early:
            f = np.ascontiguousarray(np.rot90(f, early))
            shot = None if shot is None else np.ascontiguousarray(np.rot90(shot, early))
        if shape is None:
            shape = f.shape                             # a camera not in the table: taken for a full-frame one
            move = trails.drift(float(np.median(expo)), focal, pix or 36000 / max(shape))
            st = trails.Stacker(n, move, p.get('clean', True), bool(p.get('plain')), early or 0)
        if seen in steps:
            half[seen] = small(f)
        if passing:
            passing.add(cv2.resize(f, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if (k := skymask.WIDTH / max(f.shape)) < 1 else f)
        if seen == 0:                                   # the first frame is compared with the second
            ahead = one = f
            first = shot
        else:
            if ahead is not None:
                st.add(ahead, trails._lum(f - trails.background(f)), keep[0], other[0], first, lit[0])
                ahead = first = None
            st.add(f, None, keep[seen], other[seen], shot, lit[seen])
        seen += 1
        pct(88 * seen / n if lit[0] is None else 8 + 80 * seen / n, f'ghép vệt sao {seen}/{n}')
    pct(89, 'nối vệt sao')
    stars, speed = _stars(half, ctx.log)
    del half
    speed = speed or move
    mean, trail, light, when = st.result(speed * pause / max(pause + float(np.median(expo)), 1e-3), ctx.log)
    removed, ground = st.removed, st.ground if p.get('plain') else None
    del st

    pct(93, 'tìm đường chân trời')
    sky = skymask.sky(passing, mean, ctx.log, 0 if early else turn or 0, bool(p.get('plain'))) if passing else None
    if sky is None:
        sky = _skyline(mean / 65535, stars, ctx.log)
    del passing
    if ground is not None:                              # below the skyline: without lamps, and without what was moved in between
        k = cv2.GaussianBlur(sky, (0, 0), 1)[..., None]
        mean = mean * k + ground * (1 - k)
        del ground
    removed = [[files[i].name, x, y] for i, x, y in removed if sky[min(y, shape[0] - 1), min(x, shape[1] - 1)] > .5]
    if removed:
        ctx.log(f'   xoá {len(removed)} vệt máy bay, vệ tinh ở {len({r[0] for r in removed})} tấm')
    bits = next((b for b in (12, 14, 16) if top < 1.25 * 2 ** b), 16)
    sat = .93 * 2 ** bits - black
    if p.get('as_shot'):                                # before the colours are shifted: the bare readings must be in their places
        got = sensor.readings(files[0])
        if got:
            trail = trails.sensor_colour(trail, mean, sensor.turned(got[1], raw_shape, early), sky > .99, sat, bool(p.get('plain')))
            ctx.log('   màu vệt sao: lấy đúng số đo của cảm biến, bỏ phần đỏ và lam mà bước giải màu thêm vào sao nhỏ')
    if p.get('fringe'):                                 # measured where stars are still points; the lens did the same to every frame
        from . import lens
        fixed, shifts = lens.align_colours(one, sky > .9, ctx.log)
        if shifts:
            one = fixed
            mean, trail, light = (lens.apply_colours(a, shifts) for a in (mean, trail, light))
    if p.get('as_shot'):
        return _as_shot(ctx, files, mean, trail, light, when, sky, sat, flat is None, None if early else turn,
                        {'frames': n, 'minutes': round(minutes, 1), 'degrees': round(minutes * .25, 1), 'exposure': expo[0], 'pause': round(pause, 1),
                         'holes': len(holes), 'removed': removed, 'first': files[0].name, 'last': files[-1].name},
                        {**art.get('meta', {}), 'camera': cam, 'focal': focal, 'pixelsize': pix})
    wb = pano.star_white_balance(one, sky, sat, ctx.log)
    m = colour.find(str(files[0]), {'camera': cam}, ctx.log)
    full = sat * float(wb.min())

    def real(a):
        a = np.minimum(np.maximum(a, 0) * wb, full)     # blown lights stay white, not magenta
        return camera.true_colour(a, m, full) if m is not None else a
    mean, trail, light = real(mean), trails.star_colour(real(trail), full), real(light)
    med = np.median(mean[::4, ::4][sky[::4, ::4] > .99], 0) if (sky > .99).any() else np.ones(3)
    green = float(np.clip((med[0] + med[2]) / 2 / max(med[1], 1e-9), .8, 1))
    for a in (mean, light):                             # air glow and town light on a sky balanced for white stars: grey, not green
        a[..., 1] *= green
    if p.get('even'):
        from . import lens
        g = lens.even_sky(mean, sky, ctx.log)
        if g is not None:
            mean, light = mean * g, light * g
    ground = None
    try:                                                # only a look at the camera's own picture: without one the land keeps the sky's balance
        own = cv2.imdecode(np.frombuffer(camera.embedded_jpeg(files[0]), np.uint8), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
        if own is not None and early:
            own = np.ascontiguousarray(np.rot90(own, early))
        if own is not None and abs(own.shape[1] / own.shape[0] - shape[1] / shape[0]) < .03:
            ground = trails.ground_balance(real(one) * np.array([1, green, 1], np.float32), (own[..., ::-1] / 255.) ** 2.2, sky, full)
    except (OSError, TypeError, ValueError, cv2.error):
        pass
    if ground is None:
        ctx.log('   mặt đất: không đọc được màu máy ảnh, dùng chung cân trắng với trời')
        ground = np.ones(3)
    else:
        ctx.log(f'   cân trắng mặt đất theo màu máy ảnh: R x{ground[0]:.2f}, G x{ground[1]:.2f}, B x{ground[2]:.2f}')
    scale = np.float32(1 / full)
    if turn and not early:
        mean, trail, light, when, sky = (np.ascontiguousarray(np.rot90(a, turn)) for a in (mean, trail, light, when, sky))
    pct(96, 'ghi ảnh')
    out = {'linear': ctx.work / 'trails.fits', 'trail': ctx.work / 'trail.fits', 'light': ctx.work / 'light.fits',
           'when': ctx.work / 'when.png', 'sky_mask': ctx.work / 'sky_mask.png'}
    write_fits_rgb(out['linear'], np.minimum((mean + trail) * scale, 1.99))        # above 2 a FITS is read as a 16-bit one
    for k, a in (('trail', trail), ('light', light)):
        write_fits_rgb(out[k], a * scale)
    for k, a in (('when', when), ('sky_mask', sky)):
        cv2.imencode('.png', (np.clip(a, 0, 1) * 65535).astype(np.uint16))[1].tofile(str(out[k]))
    info = {'frames': n, 'minutes': round(minutes, 1), 'degrees': round(minutes * .25, 1), 'exposure': expo[0], 'pause': round(pause, 1),
            'ground_wb': [round(float(v), 4) for v in ground],
            'holes': len(holes), 'removed': removed, 'first': files[0].name, 'last': files[-1].name}
    (ctx.work / 'trails.json').write_text(json.dumps(info, ensure_ascii=False), encoding='utf-8')
    return {**{k: str(v) for k, v in out.items()}, 'trails_info': info,
            'meta': {**art.get('meta', {}), 'camera': cam, 'focal': focal, 'pixelsize': pix}}


def _as_shot(ctx, files, mean, trail, light, when, sky, sat, shade, turn, info, meta):
    """New projects (AGENTS.md 0.1): the maker's colours on the stack, the dark corners of the lens taken off when there are no
    flats, and nothing else: no colour, brightness or contrast of our own"""
    real, *_ = colour.developer(str(files[0]), {'camera': meta['camera']}, sat, ctx.log)
    both = real(mean + trail)                           # a star is burnt together with the sky it lies on
    mean, light = real(mean), real(light)
    trail = np.maximum(both - mean, 0)
    del both
    if shade:
        up = turn or 0                                  # measured on the picture as it stands: the sky is above the land
        g = np.ascontiguousarray(np.rot90(milkyway.lens_shade(*(np.ascontiguousarray(np.rot90(a, up)) for a in (mean.mean(2), sky))), -up))
        ctx.log(f'   gỡ tối góc: ống kính làm góc tối nhất còn {100 / float(g.max()):.0f} % sáng so với giữa, bù đều cả ba kênh màu')
        mean, trail, light = (a * g[..., None] for a in (mean, trail, light))
    # 1 = a burnt pixel. The gain can lift a lamp in a corner above it: 'unit' keeps that, as a FITS above 2 is read as a 16-bit one
    unit = max(1., float(max((mean + trail).max(), light.max())) / sat / 1.9)
    scale = np.float32(1 / sat / unit)
    if turn:                                            # as the camera was held, when the frames were not turned before
        mean, trail, light, when, sky = (np.ascontiguousarray(np.rot90(a, turn)) for a in (mean, trail, light, when, sky))
    ctx.log('   %% 96 ghi ảnh')
    out = {'linear': ctx.work / 'trails.fits', 'trail': ctx.work / 'trail.fits', 'light': ctx.work / 'light.fits',
           'when': ctx.work / 'when.png', 'sky_mask': ctx.work / 'sky_mask.png'}
    for k, a in (('linear', mean + trail), ('trail', trail), ('light', light)):
        write_fits_rgb(out[k], a * scale)
    for k, a in (('when', when), ('sky_mask', sky)):
        cv2.imencode('.png', (np.clip(a, 0, 1) * 65535).astype(np.uint16))[1].tofile(str(out[k]))
    info = {**info, 'own': True, 'unit': unit}
    (ctx.work / 'trails.json').write_text(json.dumps(info, ensure_ascii=False), encoding='utf-8')
    return {**{k: str(v) for k, v in out.items()}, 'trails_info': info, 'meta': meta}


def open_layers(linear, trail, light, when, sky_mask, width=None, land=''):
    a = [load_fits_rgb(f) for f in (linear, trail, light)]
    info = json.loads((Path(when).parent / 'trails.json').read_text(encoding='utf-8'))
    if info.get('unit', 1) != 1:
        a = [x * np.float32(info['unit']) for x in a]
    return trails.Layers(*a, nightscape.load_mask(when), skymask.corrected(sky_mask, land), width, info['frames'], info['degrees'],
                         info.get('ground_wb', (1, 1, 1)), bool(info.get('own')))


LAYERS = ('linear', 'trail', 'light', 'when', 'sky_mask')


@stage('trails_finish', version=1)
def st_trails_finish(ctx, p, art):
    c = open_layers(*(_need(art, k, 'trails_finish') for k in LAYERS), land=p.get('land') or '')
    final = trails.finish(c, p)
    out = ctx.work / 'finish.tif'
    write_tif16(out, final)
    write_jpg(ctx.work / 'preview.jpg', final, 90, 1600)
    return {'image': str(out)}
