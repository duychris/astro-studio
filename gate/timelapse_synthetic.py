"""Synthetic regression tests for timelapse:
  - deflicker removes flicker while preserving smooth dawn trend
  - Holy Grail step leveling removes 1 EV exposure jump cleanly
  - PCHIP keyframe interpolation hits keyframes without overshoot
  - progressive growing / comet trails affect sky only, leaving land sharp
  - Ken Burns pan & zoom yields exact output size with no black borders
  - scan.timelapse_runs keeps gradual exposure changes together and splits on long pauses
  - full 3-stage pipeline (timelapse_prep -> timelapse_finish -> timelapse_export) encodes valid MP4
"""
import json
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from astrostudio import presets, scan, timelapse, video  # noqa: E402
from astrostudio.project import Project  # noqa: E402


def _make_scene_frames(folder, n=12, w=480, h=320, flicker=True, hg=False):
    """Create n synthetic sky+land JPG frames with moving stars and optional flicker / HG jump."""
    rng = np.random.default_rng(42)
    yy, xx = np.mgrid[:h, :w].astype(np.float32)
    ridge = int(h * 0.72) + 12 * np.sin(xx[0] / 60.0)
    sky_mask = (yy < ridge[None, :]).astype(np.float32)
    # fixed stars on sky coordinates
    sx = rng.uniform(0, w, 140).astype(np.float32)
    sy = rng.uniform(8, h * 0.65, 140).astype(np.float32)
    sb = rng.uniform(0.6, 2.5, 140).astype(np.float32)

    paths = []
    t0 = datetime(2025, 3, 2, 4, 0, 0)
    for i in range(n):
        frame = np.zeros((h, w, 3), np.float32)
        # sky gradient
        sky_bg = 0.04 + 0.05 * (yy / h)
        # dawn trend
        trend = 1.0 + 0.04 * i
        if hg and i >= n // 2:
            trend *= 0.5          # simulate 1 EV exposure drop
        fl = (1.0 + (0.28 if i % 2 == 0 else -0.22)) if flicker else 1.0
        sky_rgb = np.stack([sky_bg * 0.85, sky_bg * 0.95, sky_bg * 1.35], axis=-1) * trend * fl
        # land silhouette with small warm lamp
        land_rgb = np.full((h, w, 3), [0.025, 0.022, 0.018], np.float32)
        ridge_y = int(h * 0.82)
        land_rgb[ridge_y:ridge_y + 4, int(w * 0.35):int(w * 0.35) + 4] = [0.9, 0.75, 0.45]
        frame = sky_rgb * sky_mask[..., None] + land_rgb * (1.0 - sky_mask[..., None])
        # draw moving stars strictly in sky
        stars = np.zeros((h, w), np.float32)
        for x0, y0, br in zip(sx, sy, sb):
            x = int(round((x0 + i * 3.0) % (w - 4)))
            y = int(round(y0 + i * 0.4))
            if 1 <= y < ridge[min(x, w - 1)] - 3 and 1 <= x < w - 1:
                stars[y, x] = br
        stars = cv2.GaussianBlur(stars, (0, 0), 1.1)
        frame += stars[..., None] * np.array([0.95, 0.98, 1.05], np.float32)
        srgb = np.clip(np.power(np.clip(frame, 0.0, 1.0), 1.0 / 2.2) * 255.0 + 0.5, 0, 255).astype(np.uint8)
        p = folder / f'IMG_{i:04d}.jpg'
        ok, buf = cv2.imencode('.jpg', srgb[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 95])
        assert ok
        buf.tofile(str(p))
        # set mtime monotonically for sorting
        ts = (t0 + timedelta(seconds=20 * i)).timestamp()
        import os
        os.utime(p, (ts, ts))
        paths.append(p)
    return paths


def run(check):
    # 1. Deflicker reduces alternating flicker while preserving slow dawn trend
    n = 40
    t = np.linspace(0, 1, n)
    trend = 0.05 * (2.0 ** (1.2 * t))
    alt = np.array([1.22 if i % 2 == 0 else 0.82 for i in range(n)])
    meta = [{'lum_sky': float(trend[i] * alt[i]), 'lum_all': float(trend[i] * alt[i]),
             'rgb_sky': [1.0, 1.0, 1.0], 'ev': 0.0, 'exp': 10.0, 'iso': 1600, 'fnumber': 2.8} for i in range(n)]
    df = timelapse.compute_deflicker(meta, {'deflicker': 1.0, 'deflicker_smooth': 0.25})
    raw_d = np.diff(df['raw_curve'])
    fin_d = np.diff(df['final_curve'])
    check('timelapse: deflicker cuts oscillation >85% and keeps dawn rise',
          fin_d.std() < 0.15 * raw_d.std() and (df['final_curve'][-1] - df['final_curve'][0]) > 0.8,
          f'diff std {raw_d.std():.3f} -> {fin_d.std():.3f}')

    # 2. Holy Grail step leveling eliminates a 1 EV step jump
    meta_hg = []
    for i in range(30):
        step = i >= 15
        lum = 0.08 * (2.0 ** (0.015 * i)) * (0.5 if step else 1.0)
        meta_hg.append({'lum_sky': float(lum), 'lum_all': float(lum), 'rgb_sky': [1.0, 1.0, 1.0],
                        'ev': -1.0 if step else 0.0, 'exp': 5.0 if step else 10.0, 'iso': 1600, 'fnumber': 2.8})
    df_hg = timelapse.compute_deflicker(meta_hg, {'holy_grail': 1.0, 'deflicker': 0.0})
    jump_raw = abs(df_hg['raw_curve'][15] - df_hg['raw_curve'][14])
    jump_fin = abs(df_hg['final_curve'][15] - df_hg['final_curve'][14])
    check('timelapse: Holy Grail removes 1 EV jump cleanly',
          df_hg['has_hg'] and jump_raw > 0.9 and jump_fin < 0.05,
          f'jump {jump_raw:.3f} -> {jump_fin:.3f} EV')

    # 3. PCHIP keyframes: exact values at keys, monotonic between them
    p_kf = {'keyframes': [{'frame': 0, 'vals': {'exposure': -1.0}},
                          {'frame': 10, 'vals': {'exposure': 0.0}},
                          {'frame': 20, 'vals': {'exposure': 1.0}}]}
    vals = [timelapse.resolve_frame_params(p_kf, i, 21)['exposure'] for i in range(21)]
    mono = all(b >= a - 1e-6 for a, b in zip(vals, vals[1:]))
    check('timelapse: PCHIP keyframes hit knots and stay monotonic',
          abs(vals[0] + 1.0) < 1e-6 and abs(vals[10]) < 1e-6 and abs(vals[20] - 1.0) < 1e-6 and mono,
          f'v0={vals[0]:.2f} v10={vals[10]:.2f} v20={vals[20]:.2f}')

    # 4. Progressive star trails stay strictly above the sky mask
    sky = np.zeros((100, 120), np.float32)
    sky[:60] = 1.0
    st = timelapse.TrailState('comet', length=8)
    land_changed = 0.0
    for k in range(5):
        f = np.full((100, 120, 3), 0.05, np.float32)
        f[25, 20 + k * 6] = 0.95            # moving star in sky
        f[80, 20 + k * 6] = 0.95            # moving car light on land
        out = st.update(f, sky, trail_ev=0.0)
        land_changed = max(land_changed, float(np.abs(out[60:] - f[60:]).max()))
    sky_trail = float(out[25, 20 + 0 * 6, 0] - f[25, 20 + 0 * 6, 0])
    check('timelapse: comet trails grow in sky and leave land untouched',
          sky_trail > 0.2 and land_changed < 1e-6,
          f'sky_trail={sky_trail:.3f}, land_diff={land_changed:.2e}')

    # 5. Ken Burns pan & zoom keeps exact target size and stays inside source bounds
    img = np.zeros((400, 600, 3), np.float32)
    img[:] = (0.2, 0.5, 0.8)
    boxes = [timelapse.ken_burns_box(600, 400, 16 / 9, t, {'kb_zoom': 0.35, 'kb_pan_x': 0.6, 'kb_pan_y': -0.4})
             for t in (0.0, 0.5, 1.0)]
    inside = all(bx >= -1e-4 and by >= -1e-4 and bx + bw <= 600.001 and by + bh <= 400.001 for bx, by, bw, bh in boxes)
    warped = timelapse.ken_burns_warp(img, 0.5, 320, 180, {'kb_zoom': 0.35, 'kb_pan_x': 0.6, 'kb_pan_y': -0.4})
    check('timelapse: Ken Burns stays inside frame and outputs exact size',
          inside and warped.shape == (180, 320, 3) and abs(boxes[0][2] - boxes[2][2]) > 50,
          f'w0={boxes[0][2]:.1f} w1={boxes[2][2]:.1f}')

    # 5b. scan.timelapse_runs keeps gradual exposure changes together and splits on long pauses
    orig_read = timelapse.read_exif_any
    fake_exif = {}
    t_base = datetime(2025, 3, 2, 4, 0, 0)
    for i in range(6):
        fake_exif[f'a_{i}.NEF'] = {'date': (t_base + timedelta(seconds=20 * i)).strftime('%Y:%m:%d %H:%M:%S'),
                                   'exposure': 20.0 if i < 3 else 10.0, 'camera': 'Nikon D4', 'focal': 14.0}
    for i in range(5):
        fake_exif[f'b_{i}.NEF'] = {'date': (t_base + timedelta(minutes=15, seconds=20 * i)).strftime('%Y:%m:%d %H:%M:%S'),
                                   'exposure': 10.0, 'camera': 'Nikon D4', 'focal': 14.0}
    try:
        timelapse.read_exif_any = lambda p: fake_exif[Path(p).name]
        runs = scan.timelapse_runs(list(fake_exif.keys()))
    finally:
        timelapse.read_exif_any = orig_read
    check('timelapse: scan.timelapse_runs keeps HG steps together and splits long pauses',
          [len(r['files']) for r in runs] == [6, 5], str([len(r['files']) for r in runs]))

    # 6. Full 3-stage pipeline on synthetic JPG sequence -> valid MP4 via FFmpeg
    ff = video.find_ffmpeg()
    with tempfile.TemporaryDirectory(prefix='tl_gate_', ignore_cleanup_errors=True) as d:
        tmp = Path(d)
        seq = tmp / 'seq_có dấu'
        seq.mkdir()
        files = _make_scene_frames(seq, n=12, flicker=True)
        found = scan.scan(seq)
        check('timelapse: scan finds JPG sequence as kind=images',
              found['kind'] == 'images' and len(found['groups'][0]['files']) == 12)
        if ff is None:
            print('SKIP  timelapse MP4 export: FFmpeg not found')
            return
        proj_dir = tmp / 'proj_tl'
        pl = presets.template('timelapse', lights=[str(f) for f in files])
        p = Project.create(proj_dir, 'TL_Test', pl)
        p.set_param('timelapse_finish', 'deflicker', 0.85)
        p.set_param('timelapse_finish', 'trail_mode', 'comet')
        p.set_param('timelapse_finish', 'trail_len', 6)
        p.set_param('timelapse_finish', 'kb_zoom', 0.15)
        p.set_param('timelapse_export', 'res', '720p')
        p.set_param('timelapse_export', 'fps', 24)
        ok = p.run()
        if p._logf:
            p._logf.close()
            p._logf = None
        mp4 = proj_dir / 'output' / 'timelapse.mp4'
        cap = cv2.VideoCapture(str(mp4)) if mp4.is_file() else None
        cnt = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) if cap and cap.isOpened() else 0
        vw = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)) if cap and cap.isOpened() else 0
        vh = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) if cap and cap.isOpened() else 0
        if cap:
            cap.release()
        check('timelapse: full prep -> finish -> export produces valid MP4 (Unicode folder)',
              ok and mp4.is_file() and cnt == 12 and vw == 1280 and vh == 720,
              f'ok={ok}, {vw}x{vh}, {cnt} frames')
        # verify schedule.json exists and has deflicker curve
        sched = json.loads((proj_dir / 'cache' / '01_timelapse_finish' / 'schedule.json').read_text(encoding='utf-8'))
        check('timelapse: schedule records per-frame deflicker curve',
              len(sched['deflicker']['ev']) == 12)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    fails = []

    def _chk(name, ok, note=''):
        print(f"{'PASS' if ok else 'FAIL'}  {name}  {note}", flush=True)
        if not ok:
            fails.append(name)

    run(_chk)
    print(f'\n{len(fails)} failed' if fails else '\nall passed')
    sys.exit(1 if fails else 0)
