"""The Milky Way of a timelapse (skyband.py) on a made-up night: a band over a fixed tripod, haze near the ground, a hill, and a
cloud in the second half. Where the camera points is given here, so nothing is solved:  python -s gate/skyband_synthetic.py"""
import json
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from astrostudio import milkyway, skyband, skytrack, timelapse  # noqa: E402
from astrostudio.panosolve import SID, Rz  # noqa: E402

W, H, N, STEP = 960, 640, 16, 360.
LENS = {'f': 675., 'k1': 0., 'k2': 0., 'parity': 1.}
TINT = np.array([1.25, 1., .75])


def _aim():
    """looking at the core, a little to the side"""
    z = skytrack._unit(*skytrack.CORE)
    x = np.cross([0, 0, 1.], z)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(z, x), z], 1)


def _night(folder, cloud=True, away=False):
    folder = Path(folder)
    (folder / 'proxies').mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(3)
    R0 = _aim()
    if away:                                                                    # at the pole of the Galaxy, far from the band
        z = milkyway.POLE / np.linalg.norm(milkyway.POLE)
        x = np.cross([0, 0, 1.], z) / np.linalg.norm(np.cross([0, 0, 1.], z))
        R0 = np.stack([x, np.cross(z, x), z], 1)
    turn = {'ok': True, 'why': '', 'key': f'made{cloud}{away}', 'R': [(Rz(SID * STEP * i) @ R0).ravel().tolist() for i in range(N)], 'lens': [LENS] * N}
    sky = np.ones((H, W), np.float32)
    sky[H - 110 - (45 * np.sin(np.arange(W) / 200)).astype(int).max():] = 0
    y, x = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
    front = (.02 + .012 * y ** 2 + .003 * x)[..., None] * np.array([1.05, 1., .95])
    info = {'proxy_width': W, 'proxy_height': H, 'width': 2 * W, 'height': 2 * H, 'frames': []}
    truth = []
    for i in range(N if not away else 0):
        lon, lat = skyband._lb(turn, info, i, W, H)
        band = .012 * np.exp(-.5 * (lat / 7) ** 2) * (1 - .7 * np.exp(-.5 * ((lat - 2 * np.sin(lon / 6)) / 1.6) ** 2))
        truth.append(band)
        # stars that stand in the sky: places on a grid of it, picked at random
        a = front + band[..., None] * TINT
        if cloud and i >= N // 2:
            a[:, :W // 3] = (front * 1.25)[:, :W // 3]
        a = a + rng.normal(0, .0012, a.shape)
        px, py = rng.integers(0, W, 2500), rng.integers(0, H - 160, 2500)
        a[py, px] += rng.exponential(.03, 2500)[:, None]
        a = cv2.GaussianBlur(np.float32(a), (0, 0), .7) * np.where(sky > .5, 1, .15)[..., None]
        info['frames'].append({'name': f'{i}.jpg', 'proxy': f'f_{i:05d}.png', 'time': 1000 + STEP * i, 'ev': None, 'lum_sky': .025, 'lum_all': .025})
        timelapse.write_proxy(folder / 'proxies' / f'f_{i:05d}.png', a)
    if away:                                                                    # told by where the camera points: no picture is opened
        info['frames'] = [{'name': f'{i}.jpg', 'proxy': '', 'time': i, 'lum_sky': .025, 'ev': None} for i in range(N)]
    (folder / 'timelapse.json').write_text(json.dumps(info), encoding='utf-8')
    cv2.imwrite(str(folder / 'sky_mask.png'), np.uint8(sky * 255))
    return info, turn, sky, truth


def run(check, tmp):
    tmp = Path(tmp) / 'skyband'
    kept = skytrack.core_path
    try:
        info, turn, sky, truth = _night(tmp / 'a')
        skytrack.core_path = lambda *a, **k: turn
        said = []
        b = skyband.Band(tmp / 'a' / 'timelapse.json', tmp / 'a' / 'sky_mask.png', log=said.append)
        check('timelapse band: found on a made-up night', b.ok and 'đo trên' in ''.join(said), str(b.why))
        if not b.ok:
            return
        frame = lambda i: timelapse.read_proxy(tmp / 'a' / 'proxies' / info['frames'][i]['proxy'])  # noqa: E731
        # the mask lies on the band in every frame although the band moves
        y, x = np.mgrid[0:H, 0:W]
        off, went = [], []
        for i in range(0, N, 3):
            m, t = b.mask(i, sky), truth[i] * sky
            inside = float((m * t).sum() / t.sum())
            off.append(inside)
            went.append(float((t * y).sum() / t.sum() + (t * x).sum() / t.sum()))
        check('timelapse band: the mask goes along with the sky', min(off) > .8 and np.ptp(went) > 25, f'{100 * min(off):.0f} % of the band under it at worst; it went {np.ptp(went):.0f} px')
        edge = np.abs(np.diff(b.mask(4, np.ones((H, W), np.float32)), axis=0)).max()
        check('timelapse band: the mask ends softly', edge < .012 and b.mask(4, sky)[sky < .5].max() == 0, f'steepest {edge:.4f} a pixel, none on the land')
        f0 = frame(3)
        rest = {k: 0.0 for k in skyband.SLIDERS}
        check('timelapse band: sliders at rest change nothing', b.add(f0, 3, sky, rest) is f0)
        up = b.add(f0, 3, sky, {'mw': 1.0}) - f0
        t = truth[3]
        on, away = (t > .006) & (sky > .5), (t < .0002) & (sky > .5)
        gain = float(np.median(up[on].mean(1) / t[on]))
        check('timelapse band: light is added to the band, not to the sky beside it or the land',
              gain > .5 * skyband.LIFT and np.abs(up[away]).mean() < .1 * up[on].mean() and np.abs(up[sky < .5]).max() == 0,
              f'{gain:.2f} times its light, beside it {100 * np.abs(up[away]).mean() / up[on].mean():.1f} %')
        c = up[on].mean(0)
        c = c / c[1]
        check('timelapse band: what is added has the colour of the band', np.abs(c - TINT).max() < .2, np.round(c, 2))
        dn = b.add(f0, 3, sky, {'mw': -1.0})
        left = (dn - f0 + t[..., None] * TINT * 1)[on].mean() / (t[..., None] * TINT)[on].mean()
        check('timelapse band: far left it goes back into the sky', left < .4, f'{100 * left:.0f} % of its light left')
        # colour alone keeps the brightness
        s = b.add(f0, 3, sky, {'mw_sat': 1.0}) - f0
        check('timelapse band: colour does not brighten', abs(float(s[on].mean())) < .03 * float(np.abs(s[on]).mean()) + 1e-5 and s[on][:, 0].mean() > 0 > s[on][:, 2].mean())
        # a cloud in front of a third of the picture, later in the film
        side = np.zeros((H, W), bool)
        side[:, :W // 3 - 70] = True
        r = [float((b.add(frame(i), i, sky, {'mw': 1.0}) - frame(i))[side & (truth[i] > .004) & (sky > .5)].mean() / truth[i][side & (truth[i] > .004) & (sky > .5)].mean()) for i in (3, N - 3)]
        check('timelapse band: not lifted where a cloud hides it', r[1] < .45 * r[0], f'{r[0]:.2f} in clear sky, {r[1]:.2f} behind the cloud')
        steps = np.abs(np.diff(b.seen, axis=0)).max()
        check('timelapse band: comes and goes evenly', steps < .3, f'{steps:.2f} from one frame to the next at most')
        # the full-size picture gets what the preview showed
        big, bs = (cv2.resize(v, (2 * W, 2 * H), interpolation=cv2.INTER_LINEAR) for v in (f0, sky))
        ub = cv2.resize(b.add(big, 3, bs, {'mw': 1., 'mw_detail': 1., 'mw_sat': 1.}) - big, (W, H), interpolation=cv2.INTER_AREA)
        us = b.add(f0, 3, sky, {'mw': 1., 'mw_detail': 1., 'mw_sat': 1.}) - f0
        d = float(np.abs(ub - us)[sky > .5].mean() / np.abs(us)[sky > .5].mean())
        check('timelapse band: the export gets what the preview shows', d < .03, f'{100 * d:.1f} % apart')
        again = skyband.Band(tmp / 'a' / 'timelapse.json', tmp / 'a' / 'sky_mask.png', log=said.append)
        ua = again.add(f0, 3, sky, {'mw': 1.0}) - f0
        check('timelapse band: measured once, then read', len(said) == 1 and np.abs(ua - up).max() < 2e-4, f'{np.abs(ua - up).max():.1e} apart')
        # the picture is developed the same with the band at hand and no slider moved
        q = {'exposure': .5}
        check('timelapse band: a film without these sliders is as before',
              np.array_equal(timelapse.develop_frame(f0, sky, info, q), timelapse.develop_frame(f0, sky, info, q, band=b, frame=3)))
        _, turn, _, _ = _night(tmp / 'b', cloud=False, away=True)
        o = skyband.Band(tmp / 'b' / 'timelapse.json', tmp / 'b' / 'sky_mask.png')
        check('timelapse band: another part of the sky is told so', not o.ok and skyband.say(o) in skyband.WHY.values(), o.why)
    finally:
        skytrack.core_path = kept
    # an answer kept by an earlier version has no directions: found again when they are needed, not when they are not
    d = tmp / 'a'
    calls, find = [], skytrack.find
    try:
        skytrack.find = lambda *a, **k: calls.append(1) or {'ok': False, 'why': 'stars'}
        skytrack.core_path(d / 'timelapse.json', d / 'sky_mask.png', info)
        f = next(d.glob('core_path*.json'))
        old = {**json.loads(f.read_text(encoding='utf-8')), 'ok': True, 'why': ''}
        f.write_text(json.dumps(old), encoding='utf-8')
        skytrack.core_path(d / 'timelapse.json', d / 'sky_mask.png', info)
        n = len(calls)
        skytrack.core_path(d / 'timelapse.json', d / 'sky_mask.png', info, turns=True)
        check('timelapse band: an older path of the core is still good, and completed when needed', (n, len(calls)) == (1, 2), str((n, len(calls))))
    finally:
        skytrack.find = find


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    bad = []
    with tempfile.TemporaryDirectory() as t:
        run(lambda name, ok, note='': (print('PASS' if ok else 'FAIL', name, note, flush=True), ok or bad.append(name)), t)
    sys.exit(bool(bad))
