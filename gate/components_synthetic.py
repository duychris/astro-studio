"""Synthetic check of astrostudio.components (Ha / RGB split): no data files needed, so run_gate.py runs it
on every computer.

A made-up colour-calibrated frame: flat sky with noise, stars of mixed colour around neutral, a blob of pure
Ha emission and a blob of blue reflection nebula. The split must find the Ha in the first blob and not in the
second, leave stars and sky alone, and give back the input when every slider is at 0.
That finishing with the new sliders at 0 changes nothing is checked by the M31 and Orion image comparisons."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from astrostudio import components  # noqa: E402

H, W = 600, 900
SKY = np.array([0.010, 0.010, 0.010], np.float32)
NOISE = 2e-4


def blob(cx, cy, r):
    yy, xx = np.mgrid[0:H, 0:W]
    return np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r)).astype(np.float32)


def make(seed=1):
    rng = np.random.default_rng(seed)
    ha_true = 0.02 * blob(250, 300, 70)                                    # red units
    refl = 0.015 * blob(650, 300, 70)[..., None] * np.array([0.6, 0.85, 1.3], np.float32)
    sl = SKY + ha_true[..., None] * components.H_ALPHA + refl
    sl = sl + rng.normal(0, NOISE, sl.shape).astype(np.float32)
    stars = np.zeros_like(sl)
    n = 400
    xs, ys = rng.uniform(10, W - 10, n), rng.uniform(10, H - 10, n)
    rg = rng.normal(1.0, 0.12, n)                                           # star colour spread around white
    flux = rng.uniform(0.02, 0.3, n)
    yy, xx = np.mgrid[-6:7, -6:7]
    psf = np.exp(-(xx ** 2 + yy ** 2) / (2 * 1.3 ** 2)).astype(np.float32)
    for x, y, c, f in zip(xs, ys, rg, flux):
        xi, yi = int(x), int(y)
        col = np.array([c, 1.0, 1.0 / c], np.float32) * f
        stars[yi - 6:yi + 7, xi - 6:xi + 7] += psf[..., None] * col
    return sl + stars, sl, ha_true, refl


def run():
    full, sl, ha_true, refl = make()
    ref = components.reference(full, sl, log=lambda *_: None)
    ha, rgb = components.split(sl, ref)
    core = blob(250, 300, 70) > 0.5
    other = blob(650, 300, 70) > 0.5
    r = {'k': ref['k']}
    r['ha found'] = float(np.median(ha[core] / ha_true[core]))                      # ~1
    r['ha in reflection'] = float(ha[other].mean() / refl[..., 0][other].mean())     # ~0
    r['rgb in reflection'] = float(rgb[other].mean() / refl[other].mean())          # ~1
    zero = {k: 0.0 for k in components.KEYS}
    f0, s0 = components.apply(full, sl, zero, ref)
    r['identity'] = bool(np.array_equal(f0, full) and np.array_equal(s0, sl))
    f1, s1 = components.apply(full, sl, {'ha_gain': -1.0}, ref)
    d = s1[..., 0] - ref['k'] * s1[..., 1] - (SKY[0] - ref['k'] * SKY[1])
    r['ha removed'] = float(np.abs(d[core]).mean() / ha_true[core].mean())           # ~0
    r['stars kept'] = float(np.abs((f1 - s1) - (full - sl)).max())                  # ~0
    sky = (blob(250, 300, 70) < 0.01) & (blob(650, 300, 70) < 0.01)
    f2, s2 = components.apply(full, sl, {'ha_gain': 1.0, 'rgb_gain': 1.0}, ref)
    r['sky kept'] = float(np.abs(s2 - sl)[sky].mean() / NOISE)                      # well under 1 noise
    return r


if __name__ == '__main__':
    for k, v in run().items():
        print(f'{k:20s} {v}')
