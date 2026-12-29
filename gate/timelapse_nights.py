"""Timelapse that follows the core of the Milky Way, and several nights in one film. The night sky here is drawn from the
star catalogue, so where the core is in every frame is known.
  - the core is found within a few pixels, also in frames without stars, and after the tripod was touched
  - a set the core is not in, without stars or without times says so, and the video still comes out
  - the shown part stays inside the photo, keeps the core where it belongs and moves without jerks
  - frames lost in fog can be left out, and the others stay as they were
  - nights join in the order asked for, dissolve into each other, and a wider lens shows the core at the same size"""
import json
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from astrostudio import nightscape, presets, skytrack, timelapse, video  # noqa: E402
from astrostudio import stages_timelapse as S  # noqa: E402
from astrostudio.panosolve import SID, Rz  # noqa: E402
from astrostudio.project import Project  # noqa: E402
from astrostudio.widesolve import catalogue, vec2pix  # noqa: E402

W, H, T0 = 1280, 853, 1740948521.0
CORE = skytrack._unit(*skytrack.CORE)


def _pointing(right=0.0, up=0.0, turn=0.0):
    """camera -> sky, with the core this many degrees left of the middle and below it"""
    z = CORE
    x = np.cross(z, [0, 0, 1.0])
    x /= np.linalg.norm(x)
    R = np.stack([x, np.cross(z, x), z], 1)
    a, b = np.radians(right), np.radians(up)
    Ry = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    Rx = np.array([[1, 0, 0], [0, np.cos(b), np.sin(b)], [0, -np.sin(b), np.cos(b)]])
    return R @ Rz(np.radians(turn)) @ Ry @ Rx


def _sky(R, f, cat, rng, w=W, h=H, stars=True, light=0.03):
    """linear picture of the sky above a dark ridge with two lamps"""
    a = np.full((h, w), light, np.float32)
    if stars:
        v, mag, _ = cat
        c = v @ R
        k = (c[:, 2] > 0.3) & (mag < 5.2)
        xy = vec2pix(c[k], w, h, f, 0.0, 0.0, -1)
        for (x, y), m in zip(xy, mag[k]):
            if 4 < x < w - 5 and 4 < y < h - 5:
                i, j = int(x), int(y)
                gy, gx = np.mgrid[j - 3:j + 5, i - 3:i + 5]
                a[j - 3:j + 5, i - 3:i + 5] += np.float32(10 ** (-0.4 * (m - 1.0))) * np.exp(-((gx - x) ** 2 + (gy - y) ** 2) / 2.0)
    a += rng.normal(0, 0.0012, a.shape).astype(np.float32)
    a[int(h * 0.86):] = 0.004
    for x in (0.2, 0.7):
        cv2.circle(a, (int(w * x), int(h * 0.93)), 3, 1.2, -1)
    return np.repeat(np.clip(a, 0, 1.9)[..., None], 3, 2)


def _night(folder, Rs, f, dt, cat, dark=(), focal=20.0):
    """a prepared set as timelapse_prep leaves it, and the true place of the core"""
    rng = np.random.default_rng(4)
    folder.mkdir(parents=True)
    (folder / 'proxies').mkdir()
    frames, true = [], []
    for i, R0 in enumerate(Rs):
        R = Rz(SID * dt * i) @ R0
        timelapse.write_proxy(folder / 'proxies' / f'f_{i:05d}.png', _sky(R, f, cat, rng, stars=i not in dark))
        true.append((vec2pix((CORE @ R)[None], W, H, f, 0.0, 0.0, -1)[0] + 0.5) / (W, H))
        frames.append({'name': f'{i}.NEF', 'file': f'{i}.NEF', 'proxy': f'f_{i:05d}.png', 'time': T0 + dt * i, 'date': 'x', 'exp': 0})
    mask = np.zeros((H, W), np.float32)
    mask[:int(H * 0.86)] = 1
    S._save_mask(folder / 'sky_mask.png', mask)
    info = {'frames': frames, 'width': W * 4, 'height': H * 4, 'proxy_width': W, 'proxy_height': H, 'camera': '', 'focal': focal, 'is_raw': True}
    (folder / 'timelapse.json').write_text(json.dumps(info), encoding='utf-8')
    return info, np.array(true)


def _find(folder, info):
    return skytrack.find(info, folder, nightscape.load_mask(folder / 'sky_mask.png'))


def _core(check, tmp, cat):
    f = 20.0 / 36.0 * W
    A = _pointing(6, 4, 30)
    n, hit = 30, 17
    B = _pointing(1, 6, 33)                      # the tripod was touched before frame `hit`
    info, true = _night(tmp / 'touched', [A if i < hit else B for i in range(n)], f, 240.0, cat, dark=range(25, n))
    c = _find(tmp / 'touched', info)
    d = np.hypot(*((np.stack([c['x'], c['y']], 1) - true) * (W, H)).T) if c['ok'] else np.array([99.])
    check('timelapse core: found within 3 px in every frame, also without stars', c['ok'] and d.max() < 3, f'{d.max():.2f} px, {c.get("solved")} solved')
    check('timelapse core: the frame the tripod was touched at', c.get('cuts') == [hit], str(c.get('cuts')))
    box = timelapse.track_boxes(c, W, H, 9 / 16, {})
    at = (np.array(c['x']) * W - box[:, 0]) / box[:, 2]
    check('timelapse core: it stays in the middle, also right after the touch', np.abs(at - 0.5).max() < 0.02, f'{np.abs(at - 0.5).max():.3f}')

    # on a tracker the core stands still
    info, true = _night(tmp / 'tracker', [Rz(-SID * 300.0 * i) @ A for i in range(8)], f, 300.0, cat)
    c = _find(tmp / 'tracker', info)
    d = np.hypot(*((np.stack([c['x'], c['y']], 1) - true) * (W, H)).T) if c['ok'] else np.array([99.])
    check('timelapse core: on a star tracker', c['ok'] and d.max() < 3, f'{d.max():.2f} px')

    info, _ = _night(tmp / 'north', [_pointing(130, 0, 0)] * 6, f, 60.0, cat)
    away = _find(tmp / 'north', info)
    info, _ = _night(tmp / 'cloud', [A] * 6, f, 60.0, cat, dark=range(6))
    cloud = _find(tmp / 'cloud', info)
    for fm in info['frames']:
        fm['date'] = ''
    undated = _find(tmp / 'cloud', info)
    for fm in info['frames']:
        fm['date'] = 'x'
    nolens = _find(tmp / 'cloud', {**info, 'focal': None})
    check('timelapse core: says why it cannot be followed', [x.get('why') for x in (away, cloud, undated, nolens)] == ['outside', 'stars', 'time', 'lens']
          and all(skytrack.say(x) for x in (away, cloud, undated)), str([x.get('why') for x in (away, cloud, undated)]))
    # stars that are nowhere in the sky: noise, city lights
    t = time.time()
    rng = np.random.default_rng(8)
    s = skytrack._Solver(info, tmp / 'cloud', nightscape.load_mask(tmp / 'cloud' / 'sky_mask.png'))
    s.xy = {j: np.c_[rng.uniform(0, W, 150), rng.uniform(0, H * 0.8, 150), np.ones(150)] for j in range(30)}
    got = [s.solve(j) for j in range(30)]
    took = time.time() - t
    check('timelapse core: lights that are no stars are given up on in time', not any(got) and took < 60, f'{took:.0f} s')

    # found once, read after that
    m = tmp / 'cloud' / 'timelapse.json'
    skytrack.core_path(m, tmp / 'cloud' / 'sky_mask.png')
    real, skytrack.find = skytrack.find, None
    try:
        kept = skytrack.core_path(m, tmp / 'cloud' / 'sky_mask.png')
    finally:
        skytrack.find = real
    check('timelapse core: kept beside the set', kept['why'] == 'stars')


def _boxes(check):
    n = 300
    u = np.linspace(0, 1, n)
    core = {'x': 0.1 + 1.0 * u, 'y': 0.6 - 0.7 * u, 'cuts': []}
    ok, jerk = True, 0.0
    for asp in (16 / 9, 9 / 16, 1.5):
        for p in ({}, {'track_zoom': 0}, {'track_zoom': 1.0, 'kb_zoom': 0.4}, {'kb_zoom': -0.4}):
            for crop in (None, (0.1, 0.05, 0.0, 0.2)):
                b = timelapse.track_boxes(core, 6000, 4000, asp, p, crop)
                l, t, r, e = crop or (0,) * 4
                ok &= bool((b[:, 0] >= l * 6000 - 1e-6).all() and (b[:, 1] >= t * 4000 - 1e-6).all()
                           and (b[:, 0] + b[:, 2] <= 6000 * (1 - r) + 1e-6).all() and (b[:, 1] + b[:, 3] <= 4000 * (1 - e) + 1e-6).all()
                           and np.abs(b[:, 2] / b[:, 3] / asp - 1).max() < 1e-6)
                jerk = max(jerk, float(np.abs(np.diff(b, 2, axis=0)).max()))
    check('timelapse core: the shown part stays inside the photo and the crop', ok)
    check('timelapse core: it comes to rest at the edge without a jerk', jerk < 3, f'{jerk:.2f} px of 6000')
    b = timelapse.track_boxes(core, 6000, 4000, 9 / 16, {})
    k = n * 2 // 5
    at = (core['x'][k] * 6000 - b[k, 0]) / b[k, 2], (core['y'][k] * 4000 - b[k, 1]) / b[k, 3]
    check('timelapse core: in the middle, land below', abs(at[0] - 0.5) < 0.01 and abs(at[1] - timelapse.CORE_AT) < 0.01, f'{at[0]:.3f} {at[1]:.3f}')
    sizes = [video.target_size(8256, 5504, r, 'tall') for r in ('720p', '1080p', '4k', 'orig')] + [video.target_size(4000, 6000, 'orig', 'tall')]
    check('timelapse: upright video sizes', sizes == [(720, 1280), (1080, 1920), (2160, 3840), (3096, 5504), (3376, 6000)], str(sizes))


def _project(tmp, name, R, f, cat, n=9, grey=None, focal=None, fog=()):
    d = tmp / f'imgs_{name}'
    d.mkdir()
    rng = np.random.default_rng(9)
    for i in range(n):
        a = _sky(Rz(SID * 600.0 * i) @ R, f, cat, rng) if grey is None else np.full((H // 2, W // 2, 3), grey, np.float32)
        if i in fog:
            a = a * 0.2 + 0.3
        cv2.imencode('.jpg', (np.clip(a, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 95])[1].tofile(str(d / f'a{i:03d}.jpg'))
    p = Project.create(tmp / name, name, presets.template('timelapse', lights=[str(x) for x in sorted(d.glob('*.jpg'))]))
    p.set_param('timelapse_export', 'res', '720p')
    ok = p.run(until='timelapse_finish')
    meta = p.root / 'cache' / '00_timelapse_prep' / 'timelapse.json'
    info = json.loads(meta.read_text(encoding='utf-8'))
    for i, fm in enumerate(info['frames']):                       # a JPG drawn here has no capture time in it
        fm.update(time=T0 + 600.0 * i, date='x')
    info['focal'] = focal
    meta.write_text(json.dumps(info), encoding='utf-8')
    return p, ok


def _movie(p):
    cap = cv2.VideoCapture(str(next((p.root / 'output').glob('*.mp4'))))
    out = []
    while True:
        ok, a = cap.read()
        if not ok:
            cap.release()
            return out
        out.append(a[..., ::-1])


def _close(*ps):
    for p in ps:
        if p._logf:
            p._logf.close()
            p._logf = None


def _join(check, tmp, cat):
    if video.find_ffmpeg() is None:
        return print('SKIP  timelapse nights: FFmpeg not found')
    a, ok1 = _project(tmp, 'đêm 1', None, 0, cat, 12, 0.05)
    b, ok2 = _project(tmp, 'đêm 2', None, 0, cat, 9, 0.6)
    a.set_param('timelapse_export', 'join', 50)                   # more than the short night has room for: a third of it
    a.set_param('timelapse_export', 'nights', [{'project': str(b.root)}, {'project': ''}])
    a.save()
    ok = ok1 and ok2 and a.run()
    m = [float(x[:, :, 1].mean()) for x in _movie(a)] if ok else []
    want = 9 + 12 - 3
    check('timelapse nights: joined in the order asked for', len(m) == want and m[0] > 180 and m[-1] < 100, f'{len(m)} frames of {want}: {[round(x) for x in m]}')
    check('timelapse nights: one dissolves into the other', len(m) == want and max(m[:6]) - min(m[:6]) < 2 and max(m[9:]) - min(m[9:]) < 2
          and m[5] - 5 > m[6] > m[7] + 5 > m[8] + 10 > m[9] + 10)
    key = S.night_stamp(b.root)
    b.set_param('timelapse_finish', 'exposure', 0.4)
    b.save()
    a.set_param('timelapse_export', 'join', 0)
    a.save()
    check('timelapse nights: a night that is not finished is named, and nothing is made', not a.run() and S.night_stamp(b.root) != key
          and 'đêm 2' in a.data['state']['02_timelapse_export'].get('error', ''), a.data['state']['02_timelapse_export'].get('error', '')[:120])
    _close(a, b)

    # (ten minutes from frame to frame here) two lenses, the picture follows the core: it stands at the same place at the same size while one dissolves into the other
    R = _pointing(4, 3, 20)
    fs = {'tele': 0.62 * W, 'wide': 0.45 * W}
    with ThreadPoolExecutor(2) as ex:                             # focal length and sensor: full frame, and a smaller one
        (p, ok1), (q, ok2) = ex.map(lambda x: _project(tmp, x[0], R, fs[x[0]], cat, focal=x[1]), (('tele', 0.62 * 36), ('wide', 0.45 * 23.5)))
    p.set_param('timelapse_finish', 'track_core', 1)
    for k, v in (('aspect', 'tall'), ('join', 3), ('nights', [{'project': str(q.root)}, {'project': ''}])):
        p.set_param('timelapse_export', k, v)
    p.save()
    plan, real = [], S._frame_the_film
    S._frame_the_film = lambda c, nights, *a: (real(c, nights, *a), plan.extend(nights))[0]
    try:
        ok = ok1 and ok2 and p.run()
    finally:
        S._frame_the_film = real
    mv = _movie(p) if ok else []
    if len(mv) != 15 or len(plan) != 2:
        check('timelapse nights: two lenses', False, f'{len(mv)} frames')
        return _close(p, q)
    at, wide, off = [], [], []
    for g, first in zip(plan, (0, 6)):
        f = fs['wide' if g is plan[0] else 'tele']
        true = np.array([(vec2pix((CORE @ Rz(SID * 600.0 * i) @ R)[None], W, H, f, 0.0, 0.0, -1)[0] + 0.5) for i in range(g.n)])
        at.append((true - g.boxes[:, :2]) / g.boxes[:, 2:])
        wide.append(g.boxes[:, 2] / f)
        for i in (0, 1) if first == 0 else (7, 8):                # outside the dissolve: are the stars where the plan has them?
            off += _stars_off(mv[first + i], g.boxes[i], Rz(SID * 600.0 * i) @ R, f, cat)
    d = np.abs(at[0][-3:] - at[1][:3]).max()
    check('timelapse nights: the core at one place and one size with two lenses', mv[0].shape == (1280, 720, 3) and d < 0.02
          and np.ptp(np.r_[wide[0], wide[1]]) < 0.01 * wide[0][0], f'{d:.4f} of the picture, width {wide[0][0]:.3f} and {wide[1][0]:.3f} rad')
    check('timelapse nights: the video shows what was planned', len(off) > 8 and np.median(off) < 1.5, f'{len(off)} stars, {np.median(off or [99]):.2f} px off')
    _close(p, q)


def _stars_off(frame, box, R, f, cat):
    """px between where the stars are in a frame of the video and where they belong"""
    v, mag, _ = cat
    c = v @ R
    xy = (vec2pix(c, W, H, f, 0.0, 0.0, -1) + 0.5 - box[:2]) * frame.shape[1] / box[2]
    lum, off = cv2.GaussianBlur(frame.astype(np.float32).mean(2), (0, 0), 1.5), []
    for x, y in xy[(c[:, 2] > 0.5) & (mag < 2.8) & (xy > 40).all(1) & (xy[:, 0] < 680) & (xy[:, 1] < 900)]:
        x0, y0 = int(x) - 12, int(y) - 12
        j, k = np.unravel_index(lum[y0:y0 + 25, x0:x0 + 25].argmax(), (25, 25))
        off.append(float(np.hypot(x0 + k + 0.5 - x, y0 + j + 0.5 - y)))
    return off


def _fog(check, tmp, cat):
    """frames left out: gone from the film, and every other one keeps its own place, values and part of the photo"""
    if video.find_ffmpeg() is None:
        return print('SKIP  timelapse fog: FFmpeg not found')
    R, f = _pointing(4, 3, 20), 0.6 * W
    p, ok = _project(tmp, 'sương', R, f, cat, 10, focal=0.6 * 36, fog=(4, 5))
    for k, v in (('track_core', 1), ('keyframes', [{'frame': 3, 'vals': {'exposure': 0.0}}, {'frame': 6, 'vals': {'exposure': 1.0}}])):
        p.set_param('timelapse_finish', k, v)
    p.set_param('timelapse_export', 'aspect', 'tall')
    p.save()
    films, plan, real = [], [], S._frame_the_film
    S._frame_the_film = lambda c, nights, *a: (real(c, nights, *a), plan.extend(nights))[0]
    try:
        for on in (0, 1):
            p.set_param('timelapse_finish', 'drop_fog', on)
            p.save()
            ok = p.run() and ok
            films.append(_movie(p) if ok else [])
    finally:
        S._frame_the_film = real
    _close(p)
    light = [[float(np.median(x)) for x in m] for m in films]
    check('timelapse fog: left out only when asked', [len(m) for m in films] == [10, 8] and max(light[0]) > 2 * light[0][0] and
          max(light[1]) < 1.8 * light[1][0], str([[round(x) for x in m] for m in light]))
    if len(films[1]) != 8:
        return
    g = plan[1]
    off = [o for i in (0, 3, 4, 7) for o in _stars_off(films[1][i], g.boxes[i], Rz(SID * 600.0 * g.keep[i]) @ R, f, cat)]
    check('timelapse fog: the frames after it follow the core as before', g.keep == [0, 1, 2, 3, 6, 7, 8, 9] and len(off) > 8 and np.median(off) < 1.5,
          f'{len(off)} stars, {np.median(off or [99]):.2f} px off')
    check('timelapse fog: a keyframe stays with its photo', light[1][3] * 1.2 < light[1][4] and abs(light[1][4] - light[1][7]) < 3, str(light[1]))


def _cut(check, tmp, cat):
    """frames taken out by hand: the same as fog does, and never fewer than two are left"""
    from astrostudio import timelapse
    meta = [{'ev': 0., 'lum_sky': .1}] * 6
    k = lambda **p: timelapse.kept(meta, p)  # noqa: E731
    check('timelapse cut: nothing taken out, nothing changes', k() == k(cut=[]) == k(cut=None) == list(range(6)))
    check('timelapse cut: single frames, the start and the end', k(cut=[3]) == [0, 1, 2, 4, 5] and k(cut=[1, 0, 5, 5, 99, -1, 'x']) == [2, 3, 4])
    check('timelapse cut: a list that leaves fewer than two frames is not followed', k(cut=range(5)) == k(cut=list(range(5))) == list(range(6)) and k(cut=[0, 1, 2, 3]) == [4, 5])
    if video.find_ffmpeg() is None:
        return print('SKIP  timelapse cut: FFmpeg not found')
    p, ok = _project(tmp, 'bỏ tay', _pointing(4, 3, 20), 0.6 * W, cat, 8, focal=0.6 * 36, fog=(4,))
    films = []
    for cut in ([], [0, 1, 4, 7]):
        p.set_param('timelapse_finish', 'cut', cut)
        p.save()
        ok = p.run() and ok
        films.append(_movie(p) if ok else [])
    _close(p)
    light = [[float(np.median(x)) for x in m] for m in films]
    check('timelapse cut: they are gone from the film, the others are the same', [len(m) for m in films] == [8, 4] and max(light[0]) > 2 * light[0][0] and
          max(light[1]) < 1.2 * light[1][0], str([[round(x) for x in m] for m in light]))


PARTS = {'core': _core, 'join': _join, 'fog': _fog, 'cut': _cut}


def run(check, part=None):
    """part: one of PARTS, to run them side by side"""
    if part in (None, 'core'):
        _boxes(check)
    for name in [part] if part else PARTS:
        with tempfile.TemporaryDirectory(prefix='tl_nights_', ignore_cleanup_errors=True) as d:
            PARTS[name](check, Path(d), catalogue())


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    fails = []

    def _chk(name, ok, note=''):
        print(f"{'PASS' if ok else 'FAIL'}  {name}  {note}", flush=True)
        if not ok:
            fails.append(name)

    run(_chk, sys.argv[1] if len(sys.argv) > 1 else None)
    print(f'\n{len(fails)} failed' if fails else '\nall passed')
    sys.exit(1 if fails else 0)
