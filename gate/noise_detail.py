"""Check of astrostudio/detail.py on a made-up sky, where the clean picture is known. Under a minute.

    python -s gate/noise_detail.py

Errors in units of the grain, before -> after: in the empty sky, in the nebula, blotches of 8-16 px (what makes a picture look
ragged), and how much of the nebula's own detail (4-10 px) is left. Stars: width, light kept, dark ring around bright ones."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import star_removal as made_up  # noqa: E402
from astrostudio import detail as ds  # noqa: E402

SCENES = (('ít sao, ít nhiễu', 1, 400, .0004), ('ít sao, nhiều nhiễu', 2, 400, .0016), ('dày sao', 3, 5000, .0008))


def band(a, lo, hi):
    return ds.blur(a, lo) - ds.blur(a, hi)


def scene(seed, stars, noise):
    """made_up.sky has nearly white grain; stacks have blotchy grain, so some coarser noise is added"""
    img, base, pos, flux, _ = made_up.sky(seed, stars, noise=1e-9)
    rng = np.random.default_rng(seed + 50)
    g = np.zeros_like(img)
    for s, a in ((.6, 1.), (2., .22), (6., .08)):
        n = np.dstack([ds.blur(rng.normal(size=img.shape[:2]).astype(np.float32), s) for _ in range(3)])
        g += a * n / n.std()
    g *= noise / g.std() * np.sqrt(1 + img.mean(2, keepdims=True) / .05)
    return (img + g).astype(np.float32), img, base, pos, flux


def measure(job):
    name, seed, stars, noise = job
    x, clean, base, pos, flux = scene(seed, stars, noise)
    log = []
    dn, sharp = ds.run(x, log=log.append)
    n = clean.shape[0]
    far = np.ones((n, n), np.uint8)
    for (y, a), f in zip(pos, flux):
        cv2.circle(far, (int(a), int(y)), int(np.clip(6 * (f / noise) ** .3, 6, 90)), 0, -1)
    lum = base.mean(2)
    sky, neb = (far > 0) & (lum < .011), (far > 0) & (lum > .014) & (lum < .1)
    rms = lambda a, m: float(np.sqrt(np.mean(a[m] ** 2)))  # noqa: E731
    e0, e1, e2 = (a.mean(2) - clean.mean(2) for a in (x, dn, sharp))
    t = band(clean.mean(2), 1.5, 4)
    keep = [float((band(a.mean(2), 1.5, 4) * t)[neb].sum() / (t * t)[neb].sum()) for a in (dn, sharp)]
    col = lambda a: (a - clean)[..., 0] - (a - clean)[..., 2]  # noqa: E731
    r = [f'{name}: {log[0].split(";")[0].strip()}, {log[-1].strip()}',
         f'  nền      {rms(e0, sky) / noise:.2f} -> {rms(e1, sky) / noise:.2f} -> làm nét {rms(e2, sky) / noise:.2f}',
         f'  tinh vân {rms(e0, neb) / noise:.2f} -> {rms(e1, neb) / noise:.2f} -> làm nét {rms(e2, neb) / noise:.2f}',
         f'  loang 8-16 px {rms(band(e0, 3, 7), sky) / noise:.3f} -> {rms(band(e1, 3, 7), sky) / noise:.3f}',
         f'  nhiễu màu {rms(col(x), sky) / noise:.2f} -> {rms(col(dn), sky) / noise:.2f}',
         f'  chi tiết tinh vân còn {100 * keep[0]:.0f} %, sau làm nét {100 * keep[1]:.0f} %']
    w0, w1, light, ring = [], [], [], []
    yy, xx = np.mgrid[-14:15, -14:15]
    rho = np.hypot(yy, xx)
    for i in np.argsort(-flux):
        y, a = np.round(pos[i]).astype(int)
        if not (20 < y < n - 20 and 20 < a < n - 20) or flux[i] > .7 or flux[i] < 40 * noise:
            continue
        d = np.hypot(*(pos - pos[i]).T)
        if ((d > 0) & (d < 22) & (flux > .05 * flux[i])).any() or lum[y, a] > .1:
            continue
        s = slice(y - 14, y + 15), slice(a - 14, a + 15)
        b = lum[s]
        u, v = clean.mean(2)[s] - b, sharp.mean(2)[s] - b
        w0.append(ds.width(np.maximum(u, 0)))
        w1.append(ds.width(np.maximum(v, 0)))
        light.append(v[rho < 9].sum() / u[rho < 9].sum())
        ring.append(min(ds.blur(v.astype(np.float32), .8)[(rho > 2) & (rho < 10)].min() / noise, 0))
    r.append(f'  {len(w0)} sao: rộng {np.median(w0):.2f} -> {np.median(w1):.2f} px, giữ {100 * np.median(light):.0f} % ánh sáng, '
             f'viền tối {np.median(ring):.1f} lần nhiễu (tệ nhất {min(ring):.1f})')
    return '\n'.join(r)


if __name__ == '__main__':
    with ProcessPoolExecutor(3) as pool:
        for r in pool.map(measure, SCENES):
            print(r, flush=True)
