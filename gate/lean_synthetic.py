"""Synthetic check of frames that cover different parts of the picture (ownstack.level_out, `lean`), the same scene as the mobile app's
Tests/more.cpp, 'leaning': each frame ends somewhere else and its sky leans its own way. No data files needed.
python -s gate/lean_synthetic.py"""
import sys
import tempfile
from pathlib import Path

import numpy as np
from astropy.io import fits

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from astrostudio import camera, frames, ownstack, presets, stages  # noqa: E402

W, H = 1440, 960


def scene(d, n, apart=True, streak=False):
    d.mkdir()
    rng = np.random.default_rng(5)
    y, x = np.mgrid[:H, :W].astype(np.float32)
    stars = np.zeros((H, W), np.float32)
    for cx, cy, b in zip(rng.integers(15, W - 15, 260), rng.integers(15, H - 15, 260), 300 + rng.random(260) * 9000):
        t = np.s_[max(cy - 9, 0):cy + 10, max(cx - 9, 0):cx + 10]
        stars[t] += b * np.exp(-((x[t] - cx) ** 2 + (y[t] - cy) ** 2) / 4.5)
    files = []
    for k in range(n):
        q = k % 4
        lean = 120 * ((q == 0) - .5) * (2 * x / W - 1) + 90 * ((q == 2) - .5) * (2 * y / H - 1) + 25 * q
        a = 1000 + stars + lean + rng.normal(0, 12, (3, H, W)).astype(np.float32)
        if streak and k == 4:
            a[:, 500:506] += 3000
        if apart:
            a[:, (x < (360 if q == 1 else 0)) | (x >= (W - 420 if q == 2 else W)) | (y < (300 if q == 3 else 0))] = 0
        files.append(d / f'r_x_{k + 1:05d}.fits')
        fits.writeto(files[-1], np.clip(a, 0, 65535).round().astype(np.uint16), fits.Header({'ROWORDER': 'BOTTOM-UP'}))
    return files, stars


def step(a):
    """the worst step where one of the frames ends"""
    col = lambda x: np.median(a[1, 350:900, x:x + 12])  # noqa: E731
    row = lambda y: np.median(a[1, y:y + 12, 450:950])  # noqa: E731
    return float(max(abs(col(340) - col(368)), abs(col(W - 440) - col(W - 412)), abs(row(280) - row(308))))


def run(check):
    with tempfile.TemporaryDirectory(prefix='lean_', ignore_cleanup_errors=True) as t:
        t = Path(t)

        def made(files, **k):
            said = []
            frames.stack(files, t / 'o.fits', log=said.append, **k)
            return fits.getdata(t / 'o.fits') * 65535, ' '.join(said)
        for n in (4, 10):
            files, stars = scene(t / f's{n}', n, streak=n > 8)
            old, first, new = (made(files, lean=k) for k in (False, True, 2))
            check(f'leaning frames: {n} of them, as projects before 2027 ask for it', step(first[0]) < 3, f'{step(first[0]):.1f}')
            check(f'leaning frames: {n} of them join without a step', step(new[0]) < 3 < step(old[0]) and 'lệch khung' in new[1] and 'lệch khung' not in old[1], f'{step(old[0]):.1f} before, {step(new[0]):.1f} of a sky of 1000')
            bright = stars > 3000
            k = float(np.median((new[0][1] - np.median(new[0][1]))[bright] / stars[bright]))
            check(f'leaning frames: {n}, the stars keep their light, no hole', abs(k - 1) < .05 and new[0].min() > 500, f'{k:.3f}')
            if n > 8:
                bare = (stars < 1)[500:506, 400:1000]
                check('leaning frames: and what crossed one of them is still left out', abs(np.median(new[0][1, 500:506, 400:1000][bare]) - np.median(new[0][1, 520:540, 400:1000])) < 8)
        for n in (4, 9):
            files, _ = scene(t / f'f{n}', n, apart=False)
            a, b = (made(files, lean=k)[0] for k in (False, 2))
            check(f'leaning frames: {n} that cover the same are stacked as ever', np.array_equal(a, b))
        check('leaning frames: nothing to level where all cover the same', ownstack.level_out(np.zeros((5, 3, 20, 30))) is None)
        walled(t, check)
        covered(t, check)
    at = lambda kind, **k: presets.template(kind, **k)[0]['params'].get('lean')  # noqa: E731
    check('leaning frames: asked for by new deep-sky projects alone', at('camera', lights=['a.nef']) == 2 and at('dwarf', sessions=['a'], calib_dir='') == 2
          and at('camera', lights=['a.nef'], preset='milkyway') is None)


def walled(t, check):
    """a wall lit by a lamp that moves into the picture from the left while the mount follows the stars, as on 28 November 2025"""
    d, n = t / 'wall', 12
    d.mkdir()
    rng = np.random.default_rng(8)
    y, x = np.mgrid[:H, :W].astype(np.float32)
    stars, files = np.zeros((H, W), np.float32), []
    for cx, cy in zip(rng.integers(500, W - 200, 90), rng.integers(15, H - 15, 90)):
        q = np.s_[cy - 9:cy + 10, cx - 9:cx + 10]
        stars[q] += 2500 * np.exp(-((x[q] - cx) ** 2 + (y[q] - cy) ** 2) / 4.5)
    for k in range(n):
        a = 1000 + 40 * (k % 3 - 1) * (2 * x / W - 1) + rng.normal(0, 12, (3, H, W)).astype(np.float32)
        a += stars + 8000 / (1 + np.exp(np.clip((x - 30 * k - 40) / 8, -50, 50)))
        a[:, x >= W - 10 * k] = 0                                          # the field drifts: every frame ends a little earlier
        files.append(d / f'r_x_{k + 1:05d}.fits')
        fits.writeto(files[-1], np.clip(a, 0, 65535).round().astype(np.uint16), fits.Header({'ROWORDER': 'BOTTOM-UP'}))
    off = {}
    for lean in (1, 2):
        s = ownstack.stack(files, None, ownstack.DEEP, lean)[0][1]
        off[lean] = float(np.abs(np.median(s[200:700, W - 100:].reshape(500, 10, 10), (0, 2)) - 1000).max())
    dip = 1000 - 500 * np.exp(-(np.hypot(*np.mgrid[-20:21, -20:21]) / 3) ** 2)
    check('leaning frames: where nothing but the rim of a wall is found, no width of stars', np.isnan(ownstack.shape_of(dip, np.array([[20, 20]] * 30))[0]))
    check('leaning frames: a wall in a part of them does not lift the far edge', off[2] < 12 and off[1] > 3 * off[2], f'{off[1]:.0f} before, {off[2]:.0f} now, sky 1000')


def covered(t, check):
    """frames.count_cover: the border is cut where frames are missing, not where the lens made the picture noisy"""
    d, h, w, n = t / 'cover', 400, 640, 10
    d.mkdir()
    rng = np.random.default_rng(3)
    y, x = np.mgrid[:h, :w].astype(np.float32)
    far = np.hypot((x - w / 2) / (w / 2), (y - h / 2) / (h / 2))
    dark = 1 + 4 * np.clip(far - .7, 0, 1)                                      # corners lifted by the flat: every frame there, more noise
    files = []
    for k in range(n):
        a = 3000 + rng.normal(0, 40, (3, h, w)) * dark
        a[:, :, :60] = 0 if k >= 5 else a[:, :, :60]                            # half of the frames end 60 px from the left
        files.append(d / f'r_x_{k + 1:05d}.fits')
        fits.writeto(files[-1], np.clip(a, 0, 65535).round().astype(np.uint16))
    out = d / 'stk.fits'
    stack = np.mean([fits.getdata(f) for f in files], 0).astype(np.float32) / 65535
    fits.writeto(out, stack, fits.Header({'STACKCNT': n}))
    frames.count_cover(files, out)
    c = frames.cover(out, (h, w))
    check('cover: half of the frames read as half, the noisy corner as all', abs(c[200, 20] - .5) < .02 and c[5, w - 5] > .99 and c[200, 300] > .99, f'{c[200, 20]:.2f} {c[5, w - 5]:.2f}')
    size = {}
    for counted in (False, True):
        work = d / f'w{counted:d}'
        work.mkdir()
        p = dict(presets.COMBINE, counted=counted)
        r = stages.st_combine(stages.Context(root=d, work=work, tools={}, log=lambda *_: None), p, {'stacks': [str(out)], 'stacks_aligned': True})
        size[counted] = fits.getdata(r['linear']).shape[1:]
    check('cover: only the side with half of the frames is cut away', size[True][0] >= h - 20 and w - 80 <= size[True][1] <= w - 58, f'{size[False]} before, {size[True]} now')
    camera.upright_fits(str(out), 6)
    c = frames.cover(out, fits.getdata(out).shape[1:])
    thin, light = ([float(np.mean(z)) for z in (a[:20], a[-20:])] for a in (c, fits.getdata(out)[1]))          # 0 in half of the frames: half the light
    check('cover: turned with the picture', c.shape == (w, h) and abs(min(thin) - .5) < .02 and max(thin) > .99 and np.argmin(thin) == np.argmin(light), f'{thin}')
    p = lambda **k: next(s for s in presets.template('camera', lights=['a.nef'], **k) if s['stage'] == 'combine')['params'].get('counted')  # noqa: E731
    check('cover: asked for by new deep-sky projects alone', p() is True and p(preset='milkyway') is None and 'counted' not in presets.COMBINE)


if __name__ == '__main__':
    bad = []

    def check(name, ok, info=''):
        print('PASS ' if ok else 'FAIL ', name, info)
        if not ok:
            bad.append(name)
    run(check)
    sys.exit(bool(bad))
