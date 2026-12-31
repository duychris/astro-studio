"""Star trail checks on made-up frames: no photos needed. The sky turns around a pole outside the picture, the land stands still.
scene() makes the frames, stack() sends them through the pipeline stage 'star_trails' with only the RAW reading replaced."""
import sys
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from astrostudio import camera, flashes, nightscape, stages, stages_trails, trails  # noqa: E402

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


GRID = np.array([[0, 1], [1, 2]])


def bare(f):
    """what the sensor would have read of this frame"""
    a = np.empty(f.shape[:2], np.float32)
    for y in (0, 1):
        for x in (0, 1):
            a[y::2, x::2] = f[y::2, x::2, GRID[y, x]] + BLACK
    return a


def stack(tmp, frames, pause=0, clean=True, orient=1, step='star_trails', **more):
    """-> what the stage hands on, and its log"""
    old = stages_trails._decode, camera.read_exif, camera.raw_black, stages_trails.colour.find, stages_trails.sensor.readings, flashes.look
    files = [Path(tmp) / f'DSC_{i:04d}.nef' for i in range(len(frames))]
    for f in files:
        f.write_bytes(b'x' * 1000)
    lines = []
    stages_trails._decode = lambda ctx, fs, black, size: (frames[int(f.stem[4:])].copy() for f in fs)
    camera.raw_black = lambda *_: BLACK
    flashes.look = lambda fs, tell: np.stack([flashes.small(bare(frames[int(f.stem[4:])]), GRID) for f in fs])
    stages_trails.colour.find = lambda *_: None
    stages_trails.sensor.readings = lambda *_: None                               # these frames never lay on a sensor

    def exif(f):
        s = int(int(Path(f).stem[4:]) * (30 + pause))
        return {'camera': 'Test', 'exposure': 30.0, 'focal': None, 'orientation': orient, 'date': f'2026:01:01 {s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d}'}
    camera.read_exif = exif
    work = Path(tmp) / f'work{len(list(Path(tmp).glob("work*")))}'
    work.mkdir()
    try:
        ctx = SimpleNamespace(work=work, log=lines.append)
        out = stages.REGISTRY[step](ctx, {'lights': [str(f) for f in reversed(files)], 'clean': clean, **more}, {})
    finally:
        stages_trails._decode, camera.read_exif, camera.raw_black, stages_trails.colour.find, stages_trails.sensor.readings, flashes.look = old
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


def plain(check, tmp):
    """new projects: the brightest moments as they are, a tree before the trails, and somebody with a torch"""
    frames, t = scene()
    tree = np.zeros((H, W), np.uint8)
    for x0, y0, x1, y1, wide in ((420, 480, 430, 300, 5), (430, 300, 380, 200, 3), (430, 300, 500, 180, 3), (400, 240, 330, 190, 2), (470, 230, 560, 200, 2)):
        cv2.line(tree, (x0, y0), (x1, y1), 1, wide, cv2.LINE_8)
    tree = tree > 0
    rng = np.random.default_rng(5)
    yy, xx = np.mgrid[:H, :W]
    torch, tent = (np.hypot(xx - 480, yy - 560) < 60) & t['land'], np.zeros((H, W), bool)
    tent[545:600, 650:720] = True
    made = []
    for i, f in enumerate(frames):
        f = f.copy()
        dark = tree & ~t['land']
        f[dark] = 60 + rng.normal(0, 25, (int(dark.sum()), 3))
        f[np.roll(tent, 80, 1) if i > 18 else tent] += 900                 # a lit tent, put up anew in the night
        if i == 11:                                                       # a head lamp in front of the sky
            f += (np.hypot(xx - 700, yy - 300) < 45)[..., None] * np.float32(4000)
        made.append(f.astype(np.float32))
    a, b = (stack(tmp, made, as_shot=True, upright=True, plain=v)[0] for v in (False, True))
    a, b = layers(a), layers(b)
    shown = trails.develop(b, {})[..., 1]
    sky = (np.arange(H)[:, None] < RIDGE[None] - 12) & ~cv2.dilate(tree.astype(np.uint8), np.ones((9, 9))).astype(bool)
    twig = tree & (yy < RIDGE[None] - 14)
    beside = cv2.dilate(twig.astype(np.uint8), np.ones((25, 25))).astype(bool) & sky
    gap = lambda c: float(np.median(trails._lum(c.mean + c.trail)[twig]) / np.median(trails._lum(c.mean + c.trail)[beside]))  # noqa: E731
    check('plain trails: a tree before them stays dark and whole', gap(b) < .62 and np.mean(trails._lum(b.mean + b.trail)[twig] > np.median(trails._lum(b.mean + b.trail)[beside])) < .05,
          f'{gap(b):.2f} of the sky beside it, {gap(a):.2f} the older way')
    lum = trails._lum(b.trail)
    dips = [np.nanmin(v) / np.nanmedian(v) for v in (along(t, lum, k) for k in range(12)) if np.isfinite(v).sum() > 200]
    check('plain trails: they run on without a gap', len(dips) >= 6 and np.median(dips) > .5, f'{len(dips)} trails, weakest spots {np.round(np.sort(dips), 2).tolist()}')
    lamp = (np.hypot(xx - 700, yy - 300) < 30) & (t['lit'] < 2)
    around = (np.hypot(xx - 700, yy - 300) > 90) & (np.hypot(xx - 700, yy - 300) < 130) & (t['lit'] < 2) & sky
    check('plain trails: a head lamp leaves no blob', np.median(shown[lamp]) < 1.08 * np.median(shown[around]), f'{np.median(shown[lamp]):.3f} beside {np.median(shown[around]):.3f}')
    grass = lambda c, m: float(np.median(c.mean[..., 1][m]) / np.median(c.mean[..., 1][(yy > 600) & (np.abs(xx - 480) > 150) & (xx < 640)]))  # noqa: E731
    lit = grass(a, torch & (np.hypot(xx - 480, yy - 560) < 40)), grass(b, torch & (np.hypot(xx - 480, yy - 560) < 40))
    check('plain trails: the torch of one frame is not in the land', lit[1] < 1.12 < 1.3 < lit[0], f'{lit[1]:.2f} times the grass around, {lit[0]:.2f} the older way')
    second = np.roll(tent, 80, 1) & ~tent & (yy > 555) & (yy < 590) & (xx > 742) & (xx < 780)
    check('plain trails: a tent that was moved stands once', grass(b, second) < 1.5 < grass(a, second), f'{grass(b, second):.2f} where it stood later, {grass(a, second):.2f} the older way')
    p1 = trails.develop(b, {'paint': 1})[..., 1]
    check('plain trails: the torch is still there for its slider', np.median(p1[torch]) > 1.5 * np.median(shown[torch]))
    sky_, twig_ = 200 + rng.normal(0, 14, (H, W)).astype(np.float32), np.zeros((H, W), np.uint8)
    cv2.line(twig_, (200, 100), (600, 420), 1, 3)
    sky_[twig_ > 0] = 90
    front = trails.branches(cv2.GaussianBlur(sky_, (0, 0), .8) - 200, cv2.GaussianBlur(sky_, (0, 0), .8))
    check('plain trails: a twig is told from the grain of a dark sky', front[twig_ > 0].mean() > .9 and (front[cv2.dilate(twig_, np.ones((25, 25))) == 0] > .1).mean() < .005,
          f'{front[twig_ > 0].mean():.2f}, {100 * (front[cv2.dilate(twig_, np.ones((25, 25))) == 0] > .1).mean():.2f} % of the open sky')
    k = max(range(12), key=lambda j: np.isfinite(along(t, lum, j)).sum())
    wide = lambda p, u: _width(t, trails._lum(trails.develop(b, p)), k, u)  # noqa: E731
    small, big = {'comet': 1., 'taper': .6, 'faint': .12}, {'comet': 1., 'taper': .6, 'faint': .12, 'big': 1.}
    old = trails.HEAD
    try:
        trails.HEAD = .006                                                # made-up frames are small: heads a few pixels wide can be measured
        w0, w1 = wide(small, .96), wide(big, .96)
        s0, s1 = wide(small, .3), wide(big, .3)
    finally:
        trails.HEAD = old
    check('trails: bigger heads widen the end of a trail and not its tail', w1 > 1.4 * w0 and s1 < 1.2 * s0 + .5, f'end {w0:.1f} -> {w1:.1f}, tail {s0:.1f} -> {s1:.1f} pixels')


def _width(t, img, k, u):
    """how wide the trail of bright star k is where it was at the time u (0..1): light across it by its height"""
    out = []
    for v in np.linspace(u - .03, u + .03, 9):
        a = t['a0'][k] + t['step'] * (N - 1) * v
        r = t['r'][k] + np.linspace(-14, 14, 57)
        x, y = t['pole'][0] + r * np.cos(a), t['pole'][1] + r * np.sin(a)
        s = cv2.remap(img.astype(np.float32), x.astype(np.float32)[None], y.astype(np.float32)[None], cv2.INTER_LINEAR)[0]
        s = s - np.percentile(s, 20)
        out.append(float((s > .5 * s[20:37].max()).sum() / 2))
    return float(np.median(out))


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
    k = max(range(12), key=lambda j: np.isfinite(along(t, lum, j)).sum())
    ends = {}
    for v in (-1, 1):
        s = along(t, trails._lum(trails.develop(c, {'comet': v})), k)
        s = s[np.isfinite(s)]
        ends[v] = s[-60:].mean() / s[:60].mean()
    check('trails: comet slider fades the start, or the end', ends[1] > 1.6 and ends[-1] < .62, f'end/start {ends[1]:.2f} and {ends[-1]:.2f}')
    pv = layers(out, 480)
    for name, p in (('neutral', {}), ('all moved', {'trail_ev': 1, 'faint': .3, 'comet': .6, 'trail_sat': .5, 'sky_ev': -.5, 'ground_ev': 1, 'paint': .5, 'temp': .3}), ('comet', {**trails.STYLES['comet'], 'star_tint': .5})):
        a = cv2.resize(trails.develop(c, p), (480, 320), interpolation=cv2.INTER_AREA)
        d = np.abs(a - trails.develop(pv, p))
        check(f'trails: preview as the export, {name}', d.mean() < .008 and np.percentile(d, 99) < .08, f"difference {255 * d.mean():.1f}, 1 % of the picture over {255 * np.percentile(d, 99):.0f} (of 255)")
    plain(check, tmp)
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
