"""Star trail checks on made-up frames: no photos needed. The sky turns around a pole outside the picture, the land stands still.
scene() makes the frames, stack() sends them through the pipeline stage 'star_trails' with only the RAW reading replaced."""
import sys
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from astrostudio import camera, nightscape, stages, stages_trails, trails  # noqa: E402

H, W, N, BLACK, TOP = 640, 960, 24, 600, 2 ** 14 - 600
RIDGE = 470 + (40 * np.sin(np.arange(W) / 90)).astype(int)


def _add(a, x, y, amp, s=1.0):
    """round spots of light"""
    for dx in range(-4, 5):
        for dy in range(-4, 5):
            xi, yi = np.round(x).astype(int) + dx, np.round(y).astype(int) + dy
            k = (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H)
            np.add.at(a, (yi[k], xi[k]), (amp[k, None] * np.exp(-((xi - x) ** 2 + (yi - y) ** 2) / (2 * s * s))[k, None]))


def scene(pause=.02, seed=1):
    """-> frames (black level 0), and what is in them. pause: part of the time in which the camera does not look"""
    rng = np.random.default_rng(seed)
    n = 1800
    r, a0 = np.sqrt(rng.uniform(150 ** 2, 1100 ** 2, n)), rng.uniform(0, 2 * np.pi, n)
    amp = rng.pareto(1.1, n) * 160 + 160
    amp[:12] = 5000
    r[:12], a0[:12] = np.linspace(350, 800, 12), np.linspace(.35, 2.4, 12)
    pole, step = (300, -120), .0055
    yy = np.arange(H)[:, None]
    land = yy >= RIDGE[None]
    base = np.where(land, 40., 300 + yy * .3)[..., None] * np.array([.6, 1, .7])
    tex = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 1.2)
    base = base + (np.where(land, 25 * tex, 0))[..., None]
    lamps = np.array([[200, 560], [600, 540], [800, 590]], float)
    hot = np.stack([rng.integers(5, W - 5, 60), rng.integers(5, 380, 60)], 1)
    frames, lit = [], np.zeros((H, W))
    for i in range(N):
        f = np.zeros((H, W, 3))
        ts = i + np.linspace(0, 1 - pause, 7)
        for t in ts:
            a = a0 + step * t
            _add(f, pole[0] + r * np.cos(a), pole[1] + r * np.sin(a), amp / 7 * 1.6)
        f *= np.array([.55, 1, .7]) * ~land[..., None]
        lit = np.maximum(lit, f[..., 1])
        f += base
        _add(f, lamps[:, 0], lamps[:, 1], np.full(3, 9000. * (1 + .3 * np.sin(i))), 2)
        if i in (7, 8):                                                   # a satellite crosses in two frames
            m = np.zeros((H, W), np.float32)
            x0 = 100 + 380 * (i - 7)
            cv2.line(m, (x0, 90 + (i - 7) * 95), (x0 + 380, 185 + (i - 7) * 95), 1, 1, cv2.LINE_AA)
            f += (cv2.GaussianBlur(m, (0, 0), .8) * 900)[..., None] * np.array([.6, 1, .8])
        if i == 15:                                                       # somebody lights the land for one frame
            f += (land & (np.hypot(np.arange(W)[None] - 480, yy - 560) < 60))[..., None] * 1500.
        f = f + rng.normal(0, 1, f.shape) * np.sqrt(np.maximum(f, 0) + 25 ** 2)
        f[hot[:, 1], hot[:, 0]] += 2500
        frames.append(np.minimum(f, TOP).astype(np.float32))
    truth = {'pole': pole, 'r': r[:12], 'a0': a0[:12], 'step': step, 'land': land, 'hot': hot, 'base': base.astype(np.float32), 'lit': lit}
    return frames, truth


def stack(tmp, frames, pause=0, clean=True, orient=1, step='star_trails', **more):
    """-> what the stage hands on, and its log"""
    old = stages_trails._decode, camera.read_exif, camera.raw_black, stages_trails.colour.find, stages_trails.sensor.readings
    files = [Path(tmp) / f'DSC_{i:04d}.nef' for i in range(len(frames))]
    for f in files:
        f.write_bytes(b'x' * 1000)
    lines = []
    stages_trails._decode = lambda ctx, fs, black, size: (frames[int(f.stem[4:])].copy() for f in fs)
    camera.raw_black = lambda f: BLACK
    stages_trails.colour.find = lambda *_: None
    stages_trails.sensor.readings = lambda *_: None                               # these frames never lay on a sensor

    def exif(f):
        s = int(int(Path(f).stem[4:]) * (30 + pause))
        return {'camera': 'Test', 'exposure': 30.0, 'focal': None, 'orientation': orient, 'date': f'2026:01:01 {s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d}'}
    camera.read_exif = exif
    work = Path(tmp) / f'work{len(list(Path(tmp).glob("work*")))}'
    work.mkdir()
    try:
        ctx = SimpleNamespace(work=work, log=lines.append, siril=SimpleNamespace(exe=''))
        out = stages.REGISTRY[step](ctx, {'lights': [str(f) for f in reversed(files)], 'clean': clean, **more}, {})
    finally:
        stages_trails._decode, camera.read_exif, camera.raw_black, stages_trails.colour.find, stages_trails.sensor.readings = old
    return out, lines


def layers(out, width=None):
    return stages_trails.open_layers(*(out[k] for k in stages_trails.LAYERS), width=width)


def along(t, lay, k, m=600):
    """brightness of the trail of bright star k from its first to its last moment, where it is over the land or outside: NaN"""
    a = t['a0'][k] + t['step'] * np.linspace(.3, N - .3, m)
    x, y = t['pole'][0] + t['r'][k] * np.cos(a), t['pole'][1] + t['r'][k] * np.sin(a)
    ok = (x > 3) & (x < W - 4) & (y > 3) & (y < H - 4)
    v = np.full(m, np.nan)
    img = cv2.dilate(lay, np.ones((3, 3)))
    v[ok] = img[np.round(y[ok]).astype(int), np.round(x[ok]).astype(int)]
    v[ok] = np.where(y[ok] < RIDGE[np.round(x[ok]).astype(int)] - 12, v[ok], np.nan)
    return v


def run(check, tmp):
    frames, t = scene()
    out, log = stack(tmp, frames)
    c = layers(out)

    lum = trails._lum(c.trail)
    dips = [np.nanmin(v) / np.nanmedian(v) for v in (along(t, lum, k) for k in range(12)) if np.isfinite(v).sum() > 200]
    check('star trails run on without a gap', len(dips) >= 6 and min(dips) > .5, f'{len(dips)} trails, weakest spot {min(dips):.2f} of the trail')
    full = TOP * .93
    sky = c.sky > .5
    wrong = np.mean(sky != ~t['land'])
    check('trails: skyline found by the moving stars', wrong < .02, f'{100 * wrong:.2f} % of the picture on the wrong side')
    empty = cv2.erode((sky & (t['lit'] < 2)).astype(np.uint8), np.ones((7, 7))) > 0
    x = c.mean[..., 1]
    hx, hy = t['hot'].T
    left = (np.maximum(c.trail, 0).sum(2) + np.abs(c.mean - cv2.GaussianBlur(c.mean, (0, 0), 4)).sum(2))[hy, hx]
    check('trails: hot pixels gone', np.mean(left > 600 / full) < .15, f'{int((left > 600 / full).sum())} of {len(hx)} left')
    n = sum(1 for r in out['trails_info']['removed'])
    keep = layers(stack(tmp, frames, clean=False)[0])
    xs = np.arange(120, 460)
    ys = np.round(90 + (xs - 100) * .25).astype(int)
    sat = lambda q: float(np.median(trails._lum(q.trail)[ys, xs]))  # noqa: E731
    check('trails: satellite removed, and kept when asked', n == 2 and sat(c) < .15 * sat(keep), f'{n} removed, {sat(keep):.4f} -> {sat(c):.4f}')
    ok = cv2.erode((t['land'] & (np.hypot(np.arange(W)[None] - 480, np.arange(H)[:, None] - 560) > 80)).astype(np.uint8), np.ones((25, 25))) > 0
    for lx, ly in ((200, 560), (600, 540), (800, 590)):
        ok[ly - 20:ly + 21, lx - 20:lx + 21] = False
    y0 = trails.develop(c, {})
    g = x / np.median(x[ok]) * np.median(t['base'][..., 1][ok])
    check('trails: land is the clean mean', np.std((g - t['base'][..., 1])[ok]) < 9, f"grain {np.std((g - t['base'][..., 1])[ok]):.1f}, one frame {np.std((frames[3][..., 1] - t['base'][..., 1])[ok]):.1f}")
    grain = np.std(trails._lum(c.trail)[empty]) * full
    check('trails: empty sky stays empty', np.median(lum[empty]) == 0 and grain < 12, f'grain {grain:.1f}, one frame {np.std((frames[3] - t["base"])[..., 1][empty]):.1f}')
    check('trails: neutral sliders change nothing', np.array_equal(y0, trails.develop(c, dict(trails.DEFAULTS))))
    spot = lambda q: float(q[540:580, 460:500].mean())  # noqa: E731
    p1 = trails.develop(c, {'paint': 1})
    check('trails: light painting kept by its slider', spot(p1) > 1.5 * spot(y0) and np.array_equal(p1[:380], y0[:380]), f'{spot(y0):.3f} -> {spot(p1):.3f}')
    q = trails._lum(c.trail) > np.percentile(trails._lum(c.trail)[sky], 97)
    r = c.trail[q] / c.trail[q][:, 1:2]
    check('trails: no green or pink stars', np.percentile(np.abs(np.log(r[:, 0] * r[:, 2])), 95) < .02, f'R/G {np.median(r[:, 0]):.2f}, B/G {np.median(r[:, 2]):.2f}')
    burnt = np.zeros((200, 300, 3), np.float32)
    burnt[100:103, 20:280] = (1, .9, .3)
    check('trails: a burnt star stays within the range of the file', trails.star_colour(burnt, 1.).max() <= 1 < trails.star_colour(burnt).max())
    seen = trails.lamp_light(np.float32([[[1, .7, 1], [.7, 1, 1], [1, .8, .4], [1, .2, .1], [.3, .8, .2], [.5, .5, .5]]]))[0]
    seen /= seen.max(1, keepdims=True)
    check('trails: no pink lamps or teal fog, other colours stay', np.ptp(seen[0]) < .02 and np.ptp(seen[1]) < .1
          and np.abs(seen[2:4] - [[1, .8, .4], [1, .2, .1]]).max() < .1 and seen[4, 1] == 1 and seen[4].min() < .35 and np.ptp(seen[5]) < 1e-6, str(np.round(seen, 2).tolist()))
    warm, cold = trails.develop(c, {'ground_temp': 1}), trails.develop(c, {'sky_temp': -1})
    check('trails: white balance of sky and land apart', np.array_equal(warm[:380], y0[:380]) and np.array_equal(cold[-100:], y0[-100:])
          and (warm - y0)[-100:, :, 0].mean() > .002 and (cold - y0)[:380, :, 2].mean() > .002)
    cam = np.array([1.3, 1., .6])
    lit = np.clip(np.random.default_rng(3).uniform(.02, .2, (64, 96, 1)) * np.ones(3), 0, 1).repeat(10, 0).repeat(10, 1)
    g = trails.ground_balance(lit * 1000 / cam, lit, np.zeros(lit.shape[:2]), 1000.)
    check('trails: land takes the colours of the camera', np.allclose(g / g[1], cam, rtol=.03) and trails.ground_balance(lit, lit, np.ones(lit.shape[:2]), 1.) is None, str(np.round(g / g[1], 2)))
    zoomed, near, off = cv2.dilate(trails._lum(c.swirled(.7)[0]), np.ones((5, 5))), [], []
    for j in range(12):                                             # where each bright star has to be: drawn in towards the pole
        u = np.linspace(.03, .97, 200)
        a, r = t['a0'][j] + t['step'] * N * u, t['r'][j] * (1 - .36 * .7 * (1 - u))
        x, y = np.round(t['pole'][0] + r * np.cos(a)).astype(int), np.round(t['pole'][1] + r * np.sin(a)).astype(int)
        x0, y0_ = t['pole'][0] + t['r'][j] * np.cos(a), t['pole'][1] + t['r'][j] * np.sin(a)       # where the camera saw it
        ok = (x > 5) & (x < W - 6) & (y > 5) & (y < 400) & (x0 > 5) & (x0 < W - 6) & (y0_ > 5)
        ok &= y0_ < RIDGE[np.clip(np.round(x0).astype(int), 0, W - 1)] - 12
        if ok.sum() > 60:
            v = zoomed[y[ok], x[ok]]
            near.append(np.percentile(v, 5) / max(np.median(v), 1e-9))
            off.append(np.median(v) / np.nanmedian(along(t, lum, j)))
    check('trails: swirl puts every star on its spiral, without a gap', len(near) >= 5 and min(near) > .4 and .5 < min(off) and max(off) < 2
          and c.swirled(0)[0] is c.trail, f'{len(near)} trails, weakest spot {min(near):.2f}, brightness x{min(off):.2f} to {max(off):.2f}')
    k = max(range(12), key=lambda j: np.isfinite(along(t, lum, j)).sum())
    ends = {}
    for v in (-1, 1):
        s = along(t, trails._lum(trails.develop(c, {'comet': v})), k)
        s = s[np.isfinite(s)]
        ends[v] = s[-60:].mean() / s[:60].mean()
    check('trails: comet slider fades the start, or the end', ends[1] > 1.6 and ends[-1] < .62, f'end/start {ends[1]:.2f} and {ends[-1]:.2f}')
    pv = layers(out, 480)
    for name, p in (('neutral', {}), ('all moved', {'trail_ev': 1, 'faint': .3, 'comet': .6, 'trail_sat': .5, 'sky_ev': -.5, 'ground_ev': 1, 'paint': .5, 'temp': .3}), ('swirl', {'swirl': .7})):
        a = cv2.resize(trails.develop(c, p), (480, 320), interpolation=cv2.INTER_AREA)
        d = np.abs(a - trails.develop(pv, p))
        wide = 2 if name == 'swirl' else 1                          # a new trail is at least a preview pixel wide
        check(f'trails: preview as the export, {name}', d.mean() < .008 * wide and np.percentile(d, 99) < .08 * wide, f"difference {255 * d.mean():.1f}, 1 % of the picture over {255 * np.percentile(d, 99):.0f} (of 255)")
    turned = layers(stack(tmp, frames[:8], orient=8)[0])
    check('trails: a portrait picture stands upright', turned.sky.shape == (W, H))
    r = np.hypot(np.arange(W)[None] - W / 2 - 25, np.arange(H)[:, None] - H / 2 + 15) / W
    lens = (np.cos(r * 1.3) ** 4)[..., None] * np.array([9000., 16000, 12000])
    dawn = np.where(t['land'][..., None], 300., 4000 + 9000 * np.arange(W)[None, :, None] / W * np.array([1.4, 1, .6]))
    check('trails: a flat is used, a dawn sky taken for one is not', trails.is_flat(lens.astype(np.float32)) and not trails.is_flat(dawn.astype(np.float32)))
    fr2, t2 = scene(pause=.25, seed=2)
    out2, log2 = stack(tmp, fr2, pause=10)
    l2 = trails._lum(layers(out2).trail)
    d2 = [np.nanmin(v) / np.nanmedian(v) for v in (along(t2, l2, k) for k in range(12)) if np.isfinite(v).sum() > 200]
    check('trails: pauses between the frames are bridged', np.median(d2) > .5, f'weakest spot {np.median(d2):.2f}')
    return c, keep


if __name__ == '__main__':
    import tempfile
    sys.stdout.reconfigure(encoding='utf-8')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        c, keep = run(lambda n, ok, note='': print('PASS' if ok else 'FAIL', n, note, flush=True), d)
        if len(sys.argv) > 1:
            a = np.hstack([trails.develop(x, {}) for x in (keep, c)])
            cv2.imwrite(sys.argv[1], (nightscape.draw_line(a, np.hstack([keep.sky, c.sky]))[..., ::-1] * 255).astype(np.uint8))
