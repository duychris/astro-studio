"""Synthetic regression tests for timelapse:
  - deflicker removes flicker while preserving smooth dawn trend
  - Holy Grail step leveling removes 1 EV exposure jump cleanly
  - PCHIP keyframe interpolation hits keyframes without overshoot
  - progressive growing / comet trails affect sky only, leaving land sharp
  - Ken Burns pan & zoom yields exact output size with no black borders
  - scan.timelapse_runs keeps gradual exposure changes together and splits on long pauses
  - full 3-stage pipeline (timelapse_prep -> timelapse_finish -> timelapse_export) encodes valid MP4
  - the user's files: an MP4 already in the folder is not written over, stopping an export leaves the earlier video whole
  - preview: trails stay when the same frame is drawn again, memory for proxies is bounded
  - a colour slider moved between two keyframes changes the picture
  - scan: a stacked FITS beside JPGs still opens as a stack; the disk estimate covers what a RAW frame really takes
"""
import json
import os
import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from astrostudio import nightscape, presets, scan, stages, stages_timelapse, timelapse, video  # noqa: E402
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


def _frames(path):
    """frames of a video, 0 when it cannot be opened"""
    cap = cv2.VideoCapture(str(path))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) if cap.isOpened() else 0
    cap.release()
    return n


def _writer(check, tmp):
    """the video file itself: whole or untouched"""
    rng = np.random.default_rng(3)
    pics = [rng.integers(0, 255, (180, 320, 3), np.uint8) for _ in range(12)]
    mp4 = tmp / 'cũ.mp4'
    with video.VideoWriter(mp4, 320, 180) as vw:
        for a in pics:
            vw.write(a)
    before = mp4.read_bytes()
    try:
        with video.VideoWriter(mp4, 320, 180) as vw:
            for a in pics[:6]:
                vw.write(a)
            raise KeyboardInterrupt
    except KeyboardInterrupt:
        pass
    check('timelapse: stopping an export leaves the earlier video and no scraps',
          _frames(mp4) == 12 and mp4.read_bytes() == before and [f.name for f in tmp.glob('*.mp4')] == ['cũ.mp4'])
    # nothing half made where the user looks for the video; one that is open elsewhere stays, the new one is whole beside it
    work = tmp / 'work'
    work.mkdir()
    seen = lambda: sorted(f.name for f in tmp.glob('*.mp4*'))  # noqa: E731
    with video.VideoWriter(tmp / 'mới.mp4', 320, 180, work=work) as vw:
        for a in pics:
            vw.write(a)
        during = seen()
    check('timelapse: while it is made the output folder shows no unfinished file', during == ['cũ.mp4'] and seen() == ['cũ.mp4', 'mới.mp4']
          and _frames(tmp / 'mới.mp4') == 12 and not list(work.iterdir()), str(during))
    keep, said = os.replace, ''

    def held(a, b):
        raise PermissionError(13, 'open elsewhere')
    os.replace = held
    try:
        with video.VideoWriter(tmp / 'mới.mp4', 320, 180, work=work) as vw:
            for a in pics[:7]:
                vw.write(a)
    except RuntimeError as e:
        said = str(e)
    os.replace = keep
    check('timelapse: the old video is open in a player: both are there, and it says where', 'mới_v2.mp4' in said and _frames(tmp / 'mới_v2.mp4') == 7
          and _frames(tmp / 'mới.mp4') == 12, said)
    for f in ('mới.mp4', 'mới_v2.mp4'):
        (tmp / f).unlink()
    lo, hi = video.estimate_bytes(167, 1080, 1920, 'high')
    one = video.estimate_bytes(167, 1080, 1920, 'web', {'quality': 'high', 'bppf': .942})
    check('timelapse: the size told before an export holds for a real one (40.8 MB)', lo < 40.8e6 < hi and one[0] == one[1] and 9e6 < one[0] < 16e6, f'{lo / 1e6:.0f} to {hi / 1e6:.0f} MB')
    got, broke = list(stages_timelapse._ahead(lambda x: (time.sleep(.02 * (x % 3)), x)[1], range(9), 3)), False
    try:
        list(stages_timelapse._ahead(lambda x: 1 // (x - 4), range(9), 3))
    except ZeroDivisionError:
        broke = True
    check('timelapse: frames made side by side come out in order, an error is not lost', got == list(range(9)) and broke, str(got))
    said = ''
    try:
        with video.VideoWriter(mp4, 320, 180) as vw:
            vw.proc.kill()
            vw.proc.wait()
            for a in pics * 20:
                vw.write(a)
    except Exception as e:
        said = f'{type(e).__name__}: {e}'
    check('timelapse: FFmpeg gone half way is told in plain words, earlier video kept',
          said.startswith('RuntimeError: FFmpeg dừng bất ngờ') and mp4.read_bytes() == before, said)


def _files_kept(check, files, tmp):
    """an MP4 the project did not write stays; its own one is written again"""
    root = tmp / 'proj_own'
    p = Project.create(root, 'own', presets.template('timelapse', lights=[str(f) for f in files]))
    p.set_param('timelapse_export', 'res', '720p')
    out = root / 'output'
    out.mkdir(exist_ok=True)
    (out / 'timelapse.mp4').write_bytes(b'mine')
    ok = p.run()
    first = sorted(f.name for f in out.glob('*.mp4'))
    p.set_param('timelapse_export', 'fps', 24)
    ok = p.run() and ok
    if p._logf:
        p._logf.close()
        p._logf = None
    check('timelapse: an MP4 already in the folder is kept, the own one is replaced',
          ok and (out / 'timelapse.mp4').read_bytes() == b'mine' and first == ['timelapse.mp4', 'timelapse_v2.mp4']
          and sorted(f.name for f in out.glob('*.mp4')) == first and _frames(out / 'timelapse_v2.mp4') == len(files), str(first))
    art = {}
    for r in p.data['state'].values():
        art.update(r.get('art') or {})
    return art


def _preview(check, art):
    from astrostudio.preview import TimelapsePreview
    new = lambda: TimelapsePreview(art['timelapse_meta'], art['sky_mask'])      # noqa: E731
    pv = new()
    for mode in ('comet', 'grow'):
        q = {**timelapse.DEFAULTS, 'trail_mode': mode, 'trail_len': 5}
        plain = pv.render({**timelapse.DEFAULTS, '_frame': 8})[0].copy()
        a, b = (pv.render({**q, '_frame': 8})[0].copy() for _ in range(2))
        # wherever the cursor came from, a frame shows the same trail as in a preview just opened
        way = {}
        for i in (3, 4, 5, 9, 8, 2, 11, 8):
            way[i] = pv.render({**q, '_frame': i})[0].copy()
        fresh = {i: new().render({**q, '_frame': i})[0] for i in way}
        off = max(float(np.abs(way[i] - fresh[i]).max()) for i in way)
        check(f'timelapse: {mode} trail stays when the frame is drawn again, same from any direction',
              float(np.abs(a - plain).max()) > 0.1 and np.array_equal(a, b) and off < (0.06 if mode == 'comet' else 1e-6),
              f'{float(np.abs(a - plain).max()):.3f}, again {float(np.abs(a - b).max()):.3f}, way {off:.4f}')
    size = pv.info['proxy_width'] * pv.info['proxy_height'] * 6
    pv = new()
    pv._max_cache = 4
    for i in range(12):
        pv.render({**timelapse.DEFAULTS, '_frame': i})
    big = TimelapsePreview.CACHE / (1280 * 853 * 6)
    check('timelapse: proxies in memory are bounded', len(pv._cache) == 4 and pv._cache[11].nbytes == size and big < 150,
          f'{TimelapsePreview.CACHE / 1e9:.2f} GB, {big:.0f} frames of 1280x853')
    # keyframes at both ends: a slider moved on a frame between them has to show there and leave the ends alone
    kf = [{'frame': i, 'vals': {k: 0.0 for k in timelapse.GRADE_KEYS}} for i in (0, 11)]
    kf[1]['vals']['contrast'] = 0.4
    p = {**timelapse.DEFAULTS, 'keyframes': kf}
    at5 = timelapse.resolve_frame_params(p, 5, 12)
    p2 = {**p, 'keyframes': timelapse.edit_keyframe(p, 5, 'exposure', 1.0, 12)}
    r5 = timelapse.resolve_frame_params(p2, 5, 12)
    ends = [abs(timelapse.resolve_frame_params(p2, i, 12)[k] - timelapse.resolve_frame_params(p, i, 12)[k]) < 1e-9
            for i in (0, 11) for k in timelapse.GRADE_KEYS]
    d = float(np.abs(pv.render({**p, '_frame': 5})[0] - pv.render({**p2, '_frame': 5})[0]).max())
    check('timelapse: a slider moved between keyframes changes the picture and only that value',
          d > 0.05 and r5['exposure'] == 1.0 and abs(r5['contrast'] - at5['contrast']) < 1e-9 and all(ends)
          and len(p2['keyframes']) == 3 and timelapse.edit_keyframe(timelapse.DEFAULTS, 5, 'exposure', 1.0, 12) == [], f'{d:.3f}')


def _full_size(check, art, tmp):
    """1080p from pictures larger than the video: developed at the video's size, and it looks like the preview"""
    from astrostudio import stages_timelapse as S
    neutral = timelapse.DEFAULTS
    a = S._work_size(4928, 3280, 1920, 1080, neutral)
    z = S._work_size(4928, 3280, 1920, 1080, {**neutral, 'kb_zoom': 0.5})
    c = S._work_size(4928, 3280, 1920, 1080, neutral, (0.25, 0.25, 0.25, 0.25))
    same = S._work_size(1600, 1067, 1920, 1080, neutral), S._work_size(4928, 3280, 4928, 3280, neutral)
    check('timelapse: frames are developed at the size the video shows', a[0] == 1920 and 2800 < z[0] <= 4928 and 3800 < c[0] < 3900
          and same == ((1600, 1067), (4928, 3280)), f'{a} zoom {z} crop {c} {same}')
    rng = np.random.default_rng(5)
    base = cv2.GaussianBlur(rng.random((1600, 2400, 3)).astype(np.float32), (0, 0), 40)
    base = 0.25 + (base - base.mean()) * 8
    d = tmp / 'big'
    d.mkdir()
    for i in range(5):
        cv2.imencode('.jpg', (np.clip(base, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 95])[1].tofile(str(d / f'b{i}.jpg'))
    p = Project.create(tmp / 'proj_big', 'big', presets.template('timelapse', lights=[str(f) for f in sorted(d.glob('*.jpg'))]))
    p.set_param('timelapse_finish', 'exposure', 0.5)
    got = {}
    for res in ('720p', '1080p'):
        p.set_param('timelapse_export', 'res', res)
        ok = p.run()
        cap = cv2.VideoCapture(next(str(f) for f in (tmp / 'proj_big' / 'output').glob('*.mp4')))
        got[res] = cv2.resize(cap.read()[1], (640, 360), interpolation=cv2.INTER_AREA).astype(float) if ok else None
        cap.release()
    if p._logf:
        p._logf.close()
        p._logf = None
    d = float(np.abs(got['720p'] - got['1080p']).mean())
    check('timelapse: 1080p shows the same picture as 720p', d < 2.0, f'mean difference {d:.2f} of 255')


def _order(check, tmp):
    """pictures without a capture time: by the number in the name, whatever order they were copied in"""
    d = tmp / 'undated'
    d.mkdir()
    for i in range(12):
        f = d / f'IMG_{i + 1}.jpg'
        cv2.imwrite(str(f), np.full((40, 60, 3), 20 + 15 * i, np.uint8))
        os.utime(f, (1.7e9 + (i * 7) % 12, 1.7e9 + (i * 7) % 12))
    want = [f'IMG_{i + 1}.jpg' for i in range(12)]
    runs = scan.timelapse_runs([str(f) for f in d.glob('*.jpg')])
    p = Project.create(tmp / 'proj_order', 'order', presets.template('timelapse', lights=[str(f) for f in d.glob('*.jpg')]))
    p.run(until='timelapse_prep')
    if p._logf:
        p._logf.close()
        p._logf = None
    art = next(r['art'] for r in p.data['state'].values() if 'timelapse_meta' in (r.get('art') or {}))
    got = [Path(f['file']).name for f in json.loads(Path(art['timelapse_meta']).read_text(encoding='utf-8'))['frames']]
    check('timelapse: frames without a capture time go by the number in their name',
          len(runs) == 1 and [Path(f).name for f in runs[0]['files']] == want == got, str(got[:4]))


def _sky(check, art, files, tmp):
    """the line between sky and land, found in JPGs: the scene has it at 72 % of the height"""
    from astrostudio import stages_timelapse as S
    m = nightscape.load_mask(art['sky_mask'])
    h, w = m.shape
    ridge = h * 0.72 + 12 * h / 320 * np.sin(np.arange(w) * 480 / w / 60.0)
    off = float(np.abs((m > 0.5).sum(0) - ridge).mean() / h)
    seen, real = [], S._skyline

    def spy(mean, stars, log):
        seen.append(stars.max(0) / mean.shape[1::-1] if len(stars) else np.zeros(2))
        return real(mean, stars, log)
    S._skyline = spy
    try:
        pl = presets.template('timelapse', lights=[str(f) for f in files])
        pl[0]['params'].pop('by_stars')                  # as projects before it was there; the new way: skymask_synthetic.py
        p = Project.create(tmp / 'proj_sky', 'sky', pl)
        p.run(until='timelapse_prep')
    finally:
        S._skyline = real
    if p._logf:
        p._logf.close()
        p._logf = None
    # stars near the right edge and none below the ridge: they are where the picture has them, not at twice that
    ok = len(seen) == 1 and 0.8 < seen[0][0] <= 1 and 0.3 < seen[0][1] < 0.75
    check('timelapse: the skyline of a JPG sequence is where the land begins', off < 0.03 and ok, f'{100 * off:.1f} % of the height off, stars to {seen}')


def _lamps(check, tmp):
    """a torch on the grass in two frames: the land is mended, sky and trails stay; portrait files too; an export shows it like the preview"""
    from astrostudio import flashes, stages_timelapse as S
    # fog drifting over a town: every frame differs from the ones around it, and none has a lamp in it. A torch beside it is still found
    rng = np.random.default_rng(3)
    fog = np.full((40, 6, 60, 80), 1e4, np.float32)
    wave = np.stack([cv2.GaussianBlur(x, (0, 0), 4) for x in rng.normal(0, 1, (46, 25, 80)).astype(np.float32)])
    wave = np.stack([wave[i:i + 5].mean(0) for i in range(40)])
    fog[:, :, 35:] *= np.exp(.45 * wave / wave.std())[:, None]
    fog[20, :, 5:15, 10:30] *= 2
    a, b = flashes.find(fog)
    check('lamps: drifting fog is left as it is, a torch beside it is found', (a[:, 40:] > .3).mean() < .002 and (b[:, 40:] > .3).mean() < .002 and
          a[20, 6:14, 12:28].min() > .9, f'{100 * (a[:, 40:] > .3).mean():.2f} and {100 * (b[:, 40:] > .3).mean():.2f} % of the fog left out')
    # a lamp in the mist in front of the camera: an even light over sky and stars comes off, a torch on grass is left out as before
    air = np.full((24, 6, 60, 80), 1e3, np.float32)
    air[:, 1::2] = 900                                   # the dark end of each block
    air[:, 1::2, 45:] = 500                              # grass
    air *= rng.normal(1, .01, air.shape).astype(np.float32)
    glow = 1500 * np.exp(-((np.mgrid[:60, :80][1] - 60) / 30.) ** 2).astype(np.float32)
    air[12, :, :45] += glow[:45]
    air[12, :, 45:] *= 3
    off, keep = flashes.veil(air, flashes.find(air)[0])
    left = air[12, ::2, 5:38, 25:75] - off[12][:, 5:38, 25:75]
    check('lamps: an even light over the sky is taken off, one on the grass is left out', sum(x is not None for x in off) == 1 and np.abs(left / 1e3 - 1).max() < .12 and
          keep[12, 5:38, 25:75].max() < .1 and keep[12, 50:].min() > .9 and off[12][:, 50:].max() < 1, f'left {np.abs(left / 1e3 - 1).max():.3f}')
    # the dark land of a phone jumps about by itself: no lamp in that, but a real one still is (X9 Ultra: every frame looked lit)
    rng = np.random.default_rng(8)
    maps = np.full((40, 6, 60, 80), 1e4, np.float32)
    maps[:, :, 40:] = 600 * np.maximum(rng.normal(1, .3, (40, 6, 20, 80)), .1)
    maps[17, :, 44:54, 20:50] += 1500
    plain_, sure = ((flashes.find(maps, grain=k)[0] > .5).mean((1, 2)) for k in (False, True))
    rest = np.delete(np.arange(40), 17)
    check('timelapse lamps: grain in the land is no lamp, a torch on it is', (plain_[rest] > .001).mean() > .8 and (sure[rest] > .001).mean() < .1 and sure[17] > .04,
          f'{(plain_[rest] > .001).mean():.2f} of the frames taken for lit, now {(sure[rest] > .001).mean():.2f}; the torch {100 * sure[17]:.1f} % of the picture')
    from astrostudio.preview import TimelapsePreview
    d = tmp / 'cache' / 'lamps'
    (d / 'proxies').mkdir(parents=True)
    rng = np.random.default_rng(4)
    h, w, n = 480, 320, 24
    yy, xx = np.mgrid[:h, :w].astype(np.float32)
    sky = (yy < 330).astype(np.float32)
    grass = cv2.GaussianBlur(rng.random((h, w)).astype(np.float32), (0, 0), 2)[..., None] * np.float32([.03, .04, .02])
    torch = np.exp(-(((xx - 120) / 45) ** 2 + ((yy - 380) / 60) ** 2))[..., None] * np.float32([.12, .1, .06])
    ev = [0. if i < 16 else 1. for i in range(n)]                          # the camera opened up on the way: no lamp
    frames, plain = [], []
    for i in range(n):
        f = np.where(sky[..., None] > 0, np.float32([.02, .022, .03]), grass) * (1 + .01 * i)
        for k in range(12):
            cv2.circle(f, (20 + 25 * k + 2 * i, 40 + 21 * k), 1, (.5, .5, .5), -1)
        plain.append(f * 2 ** ev[i])
        f = (f + (torch if i in (9, 10) else 0)) * 2 ** ev[i] * (1.35 if i == 5 else 1) + rng.normal(0, 6e-4, f.shape)
        timelapse.write_proxy(d / 'proxies' / f'{i}.png', f)
        frames.append({'name': f'{i}.dng', 'file': f'{i}.dng', 'proxy': f'{i}.png', 'ev': ev[i], 'lum_sky': .02 * 2 ** ev[i], 'lum_all': .02 * 2 ** ev[i],
                       'rgb_sky': [.02, .022, .03], 'time': i, 'exp': 10., 'iso': 100, 'fnumber': 2.})
    info = {'own': True, 'is_raw': True, 'width': w, 'height': h, 'proxy_width': w, 'proxy_height': h, 'frames': frames, 'anchor': {}, 'ground_wb': [1, 1, 1], 'calib': {}}
    (d / 'timelapse.json').write_text(json.dumps(info), encoding='utf-8')
    S._save_mask(d / 'sky_mask.png', sky)
    s = flashes.Steady(d / 'timelapse.json', info, sky)
    check('timelapse lamps: the frames with a torch are found, a change of exposure or a flicker is none', s.lender == {9: 8, 10: 11}, str(s.lender))
    s.borrow({8, 11})
    check('timelapse lamps: a frame taken out by hand lends nothing', s.lender.get(9) not in (None, 8, 10, 11) and s.lender.get(10) not in (None, 8, 9, 11), str(s.lender))
    s.borrow()
    lin = [timelapse.read_proxy(d / 'proxies' / f['proxy']) for f in frames]
    ways = []
    for keep in (list(range(n)), [i for i in range(n) if i != 8]):
        got = list(s.mended((lin[i] for i in keep), keep, sky))
        ways.append(len(got) == len(keep) and all(np.array_equal(got[k], lin[i]) for k, i in enumerate(keep) if i not in (9, 10)))
        if len(keep) == n:
            err = [float(np.abs(cv2.blur(v[i], (9, 9)) - cv2.blur(plain[i], (9, 9)))[340:].max()) for v in (lin, got) for i in (9, 10)]
            same = all(np.array_equal(got[i][:320], lin[i][:320]) for i in (9, 10))
            film = got
    check('timelapse lamps: only the lit land is changed, in order, nothing lost', all(ways) and same and max(err[2:]) < .1 * min(err[:2]), str(np.round(err, 4).tolist()))
    pv = TimelapsePreview(d / 'timelapse.json', d / 'sky_mask.png')
    a, b = (pv.render({**timelapse.DEFAULTS, 'drop_lamps': k, '_frame': 10})[0].copy() for k in (0, 1))
    want = timelapse.develop_frame(film[10], sky, info, timelapse.DEFAULTS)
    check('timelapse lamps: the preview shows what the video will', np.abs(b - want).max() < 1e-6 and np.abs(a - b).max() > .1)
    # a beam from the land into the sky, a lit twig before the sky, and a cloud that grows brighter by itself
    rise = np.clip((330 - yy) / 230, 0, 1)
    ray = (np.exp(-((xx - 120 - 60 * rise) / (12 + 30 * rise)) ** 2) * (yy < 330) * (1 - .6 * rise))[..., None] * np.float32([.09, .08, .05]) * np.clip((yy - 60) / 60, 0, 1)[..., None]
    cloud = (np.exp(-(((xx - 270) / 40) ** 2 + ((yy - 90) / 40) ** 2)))[..., None] * np.float32([.008, .008, .008])
    lit9 = lin[9] + ray + cloud
    s.lit[9] = np.maximum(s.lit[9], cv2.resize((ray.max(2) > .003).astype(np.float32), s.lit.shape[:0:-1], interpolation=cv2.INTER_AREA))
    s.lit[9] = np.maximum(s.lit[9], cv2.resize((cloud.max(2) > .003).astype(np.float32), s.lit.shape[:0:-1], interpolation=cv2.INTER_AREA))
    old = s.mend(9, lit9, lin[8], sky)
    s.beam = True
    new, same = s.mend(9, lit9, lin[8], sky), s.mend(9, lin[9], lin[8], sky)
    s.beam = False
    off = lambda v, at: np.abs(cv2.blur(v, (9, 9)) - cv2.blur(plain[9], (9, 9))).max(2)[at].max() / .024  # noqa: E731
    where, stars_ = (ray.max(2) > .02) & (yy < 325), cv2.dilate((np.abs(plain[9] - np.median(plain[9][:300], (0, 1))).max(2) > .1).astype(np.uint8), np.ones((15, 15))) > 0
    where &= ~stars_ & ~(cv2.dilate((np.abs(plain[8] - np.median(plain[8][:300], (0, 1))).max(2) > .1).astype(np.uint8), np.ones((15, 15))) > 0)
    check('timelapse lamps: the beam in the sky goes, all the way up', off(old, where) > 2 and off(new, where) < .25, f'{off(old, where):.2f} -> {off(new, where):.2f} of the light of the sky')
    calm_ = (cloud.max(2) > .004) & (ray.max(2) < 1e-4)
    check('timelapse lamps: a cloud that grew brighter stays', np.abs(new - lit9)[calm_].max() < 1e-3, f'{np.abs(new - lit9)[calm_].max():.4f}')
    # the torch itself shines a little above the horizon: that goes as well. A star right there is as thin and bright as a lit twig, it may miss in that one frame
    d_ = np.abs(same - lin[9]).max(2)
    wide_ = cv2.dilate(stars_.astype(np.uint8), np.ones((9, 9))) > 0
    low = (yy > 280) & (yy < 325) & ~wide_
    left_ = [float(np.abs(cv2.blur(v, (9, 9)) - cv2.blur(plain[9], (9, 9)))[low].max()) for v in (lin[9], same)]
    check('timelapse lamps: no beam, the sky is left as it is but for the shine of the torch', d_[:240].max() == 0 and left_[1] < .25 * left_[0], f'{left_[0]:.4f} -> {left_[1]:.4f}')
    big = lambda v: cv2.resize(v.astype(np.float32), (4 * w, 4 * h), interpolation=cv2.INTER_LINEAR)  # noqa: E731
    s.beam = True
    wide = s.mend(9, big(lit9), big(lin[8]), big(sky))
    s.beam = False
    check('timelapse lamps: a large frame is mended like its small copy', np.abs(cv2.resize(wide, (w, h), interpolation=cv2.INTER_AREA) - new)[where].max() < .006, f'{np.abs(cv2.resize(wide, (w, h), interpolation=cv2.INTER_AREA) - new)[where].max():.4f}')
    bright = np.zeros((h, w, 3), np.float32)
    st = [timelapse.TrailState('grow', own=True) for _ in range(2)]
    bright[100:140, 100:101] = .5                                          # a lamp on a twig in front of the sky
    hide = np.zeros((h, w), np.float32)
    hide[90:150, 80:120] = 1
    for i in range(4):
        for t, q in zip(st, (None, hide)):
            t.add(plain[i] + (bright if i == 2 else 0), q if i == 2 else None)
    check('timelapse lamps: a trail does not take the lamp in', st[0].acc[110:130, 100].max() > .2 > .02 > st[1].acc[110:130, 100].max())


def _pauses(check, tmp):
    """a stop of more than half a minute starts another set, a short one to change the exposure does not"""
    rows, t = {}, 1.7e9
    for i in range(24):
        t += 15.3 + {8: 22.0, 16: 33.0}.get(i, 0.0)
        rows[tmp / f'P_{i:03d}.nef'] = {'date': datetime.fromtimestamp(t).strftime('%Y:%m:%d %H:%M:%S'), 'exposure': 15.0,
                                        'camera': 'NIKON D4', 'focal': 20.0}
    real, timelapse.read_exif_any = timelapse.read_exif_any, lambda f: rows[Path(f)]
    try:
        n = [len(r['files']) for r in scan.timelapse_runs([str(f) for f in rows])]
    finally:
        timelapse.read_exif_any = real
    check('timelapse: a stop over half a minute starts another set', n == [16, 8], str(n))


def _import(check, files, tmp):
    from astropy.io import fits
    mix = tmp / 'mix'
    mix.mkdir()
    h = fits.Header()
    h['STACKCNT'], h['LIVETIME'] = 40, 4000.0
    fits.PrimaryHDU(np.random.default_rng(1).random((3, 60, 90), np.float32), h).writeto(mix / 'M42_stacked.fit')
    for f in files[:6]:
        (mix / f.name).write_bytes(f.read_bytes())
    r = scan.scan(mix)
    check('timelapse: a stacked FITS beside JPGs still opens as a stack', r['kind'] == 'none' and len(r['stacks']) == 1, r['kind'])
    raws = []
    for i in range(300):
        raws.append(tmp / f'{i}.nef')
        raws[-1].touch()
    gb = scan.estimate_timelapse(raws)['peak_gb']
    need = 300 * 1280 * 853 * 12 / 1e9
    check('timelapse: disk estimate covers the frames kept during preparation', need <= gb < 1.5 * need, f'{gb:.1f} GB, takes {need:.1f}')
    for f in raws[:8]:
        with open(f, 'wb') as fh:
            fh.truncate(18_460_000)
    t = scan.estimate_timelapse(raws[:8])['minutes']
    check('timelapse: time estimate covers the export too', 8 * 6.7 / 60 <= t < 3 * 8 * 6.7 / 60, f'{t:.1f} min, 8 D4 frames took 0.9')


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

    # fog that closes in and is gone again; not the exposure, dawn, the ends, a long stretch or a little more light
    rng = np.random.default_rng(5)

    def night(more, n=160, step=False):
        ev = np.where(np.arange(n) >= 90, -1.0, 0.0) if step else np.zeros(n)
        g = np.log2(0.02) + ev + rng.normal(0, 0.03, n) + np.array([more(i) for i in range(n)], float)
        return [{'lum_sky': float(2 ** v), 'lum_all': 0.02, 'rgb_sky': [1.0, 1.0, 1.0], 'ev': float(e)} for v, e in zip(g, ev)]
    lit, dark = {40: 1.3, 41: 2.4, 42: 0.8, 100: 1.0}, {70: -0.9, 71: -1.4}
    mixed = night(lambda i: {**lit, **dark}.get(i, 0), step=True)
    got = timelapse.fogged(mixed)
    calm = [timelapse.fogged(night(f)) for f in (lambda i: 0.0, lambda i: max(0, i - 120) * 0.12, lambda i: max(0, 40 - i) * 0.12,
                                                 lambda i: 1.5 if 50 <= i < 110 else 0, lambda i: 1.5 if i > 156 or i < 2 else 0,
                                                 lambda i: 0.35 * (i in (60, 61)))]
    check('timelapse fog: found where it closes in, whatever the exposure', got == sorted([*lit, *dark]), str(got))
    check('timelapse fog: dawn, dusk, a long stretch, the ends and passing light stay', not any(calm), str(calm))
    keep = timelapse.kept(mixed, {'drop_fog': 1})
    a, b = (timelapse.compute_deflicker(mixed, {'deflicker': 1.0, 'holy_grail': 1.0, 'drop_fog': k}) for k in (0, 1))
    clean = timelapse.compute_deflicker([mixed[i] for i in keep], {'deflicker': 1.0, 'holy_grail': 1.0})
    check('timelapse fog: off, every frame stays; on, the others are evened out as if it had not been there',
          len(timelapse.kept(mixed, {})) == 160 and len(keep) == 154 and a['raw_curve'] == b['raw_curve']
          and np.abs(np.ptp(np.array(b['final_curve'])[keep]) - np.ptp(clean['final_curve'])) < 0.05)
    check('timelapse fog: the movement goes on without a pause', np.allclose(np.diff(timelapse.along(160, keep)[keep]), 1 / 153))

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

    # 4b. The brightest value of 60 frames, channel by channel, is a purple sky: red and blue have the most noise
    rng, n = np.random.default_rng(3), 60
    # colours as the lens draws them, with a purple fringe: a blue, a white and an orange star
    seen = {30: (0.55, 0.60, 1.10), 60: (0.80, 0.60, 0.85), 90: (0.90, 0.45, 0.30)}
    st = timelapse.TrailState('grow')
    sky = np.ones((120, 300), np.float32)
    for k in range(n):
        f = (0.05 + rng.normal(0, 1, (120, 300, 3)) * (0.006, 0.003, 0.006)).astype(np.float32)
        for y, col in seen.items():
            f[y - 1:y + 2, 20 + 4 * k:23 + 4 * k] += np.float32(col)
        out = st.update(np.maximum(f, 0), sky)
    m = lambda a: a.reshape(-1, 3).mean(0) / a.reshape(-1, 3).mean(0)[1]      # noqa: E731
    empty = m(out[100:, 20:250])
    t = {y: m(out[y, 40:200] - 0.05) for y in seen}
    pink = max(float(np.sqrt(v[0] * v[2])) for v in t.values())
    check('timelapse: long trails leave the sky grey and the stars blue, white or orange',
          float(np.abs(empty - 1).max()) < 0.03 and pink < 1.05 and t[30][2] > 1.2 > 1.1 > t[60][2] and t[90][0] > 1.2,
          f'sky R {empty[0]:.3f} B {empty[2]:.3f}; trails ' + ', '.join(f'{v[0]:.2f}/{v[2]:.2f}' for v in t.values()))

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
        art = _files_kept(check, files, tmp)
        _preview(check, art)
        (tmp / 'vw').mkdir()
        _writer(check, tmp / 'vw')
        _import(check, files, tmp)
        _full_size(check, art, tmp)
        _order(check, tmp)
        _sky(check, art, files, tmp)
        _pauses(check, tmp)
        _lamps(check, tmp)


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
