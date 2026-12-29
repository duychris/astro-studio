"""Synthetic check of frames that cover different parts of the picture (ownstack.level_out, `lean`), the same scene as the mobile app's
Tests/more.cpp, 'leaning': each frame ends somewhere else and its sky leans its own way. No data files needed.
python -s gate/lean_synthetic.py"""
import sys
import tempfile
from pathlib import Path

import numpy as np
from astropy.io import fits

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from astrostudio import frames, ownstack, presets  # noqa: E402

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
            old, new = (made(files, lean=k) for k in (False, True))
            check(f'leaning frames: {n} of them join without a step', step(new[0]) < 3 < step(old[0]) and 'lệch khung' in new[1] and 'lệch khung' not in old[1], f'{step(old[0]):.1f} before, {step(new[0]):.1f} of a sky of 1000')
            bright = stars > 3000
            k = float(np.median((new[0][1] - np.median(new[0][1]))[bright] / stars[bright]))
            check(f'leaning frames: {n}, the stars keep their light, no hole', abs(k - 1) < .05 and new[0].min() > 500, f'{k:.3f}')
            if n > 8:
                bare = (stars < 1)[500:506, 400:1000]
                check('leaning frames: and what crossed one of them is still left out', abs(np.median(new[0][1, 500:506, 400:1000][bare]) - np.median(new[0][1, 520:540, 400:1000])) < 8)
        for n in (4, 9):
            files, _ = scene(t / f'f{n}', n, apart=False)
            a, b = (made(files, lean=k)[0] for k in (False, True))
            check(f'leaning frames: {n} that cover the same are stacked as ever', np.array_equal(a, b))
        check('leaning frames: nothing to level where all cover the same', ownstack.level_out(np.zeros((5, 3, 20, 30))) is None)
    at = lambda kind, **k: presets.template(kind, **k)[0]['params'].get('lean')  # noqa: E731
    check('leaning frames: asked for by new deep-sky projects alone', at('camera', lights=['a.nef']) is True and at('dwarf', sessions=['a'], calib_dir='') is True
          and at('camera', lights=['a.nef'], preset='milkyway') is None)


if __name__ == '__main__':
    bad = []

    def check(name, ok, info=''):
        print('PASS ' if ok else 'FAIL ', name, info)
        if not ok:
            bad.append(name)
    run(check)
    sys.exit(bool(bad))
