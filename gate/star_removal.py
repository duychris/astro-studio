"""Check of astrostudio/starless.py on a made-up sky, where the picture without stars is known exactly.

    python -s gate/star_removal.py [out.jpg]        # about 2 min

Nebula with filaments and dark lanes, a galaxy bulge, grain, then stars: Moffat shapes, blue spread wider, oval,
burnt out, some with spikes. Error is given in units of the grain, inside the star places and outside them."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from astrostudio import starless as srp  # noqa: E402

N = 900


def cloud(rng, beta):
    f = np.hypot(np.fft.fftfreq(N)[:, None], np.fft.rfftfreq(N)[None])
    f[0, 0] = 1
    a = np.fft.irfft2(np.fft.rfft2(rng.normal(size=(N, N))) * f ** (-beta / 2), s=(N, N))
    return ((a - a.min()) / np.ptp(a)).astype(np.float32)


def sky(seed, stars, noise=0.0004, fwhm=2.6, coma=False):
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[:N, :N].astype(np.float32)
    neb = np.clip(cloud(rng, 3.2) - .45, 0, 1) ** 1.5 * .12 * np.clip(cloud(rng, 2.8) * 1.6 - .3, .1, 1)
    r = np.hypot((x - 620) / 1.6, y - 640)
    bulge = .25 * np.exp(-(r / 9) ** .55) + .5 * np.exp(-r / 5)
    base = .01 + neb[..., None] * np.array([1, .45, .5]) + bulge[..., None] * np.array([1, .92, .8])
    img = base.copy()
    flux = np.minimum(.004 * rng.pareto(.85, stars) + .002, 40)
    pos = rng.uniform(0, N, (stars, 2))
    for (sy, sx), f in zip(pos, flux):
        tint = np.array([1, 1, 1]) + rng.uniform(-.3, .3) * np.array([1, 0, -1])
        R = int(np.clip(8 * (f / noise) ** .28, 10, 120))
        y0, y1, x0, x1 = max(0, int(sy) - R), min(N, int(sy) + R), max(0, int(sx) - R), min(N, int(sx) + R)
        yy, xx = np.mgrid[y0:y1, x0:x1]
        d = np.hypot((yy - sy) * 1.08, xx - sx)
        if coma:                                             # stretched away from the centre, like a fast wide lens
            out = np.hypot(sy - N / 2, sx - N / 2) / (N * .7)
            u = np.array([sy - N / 2, sx - N / 2]) / (np.hypot(sy - N / 2, sx - N / 2) + 1e-6)
            along, across = (yy - sy) * u[0] + (xx - sx) * u[1], (yy - sy) * u[1] - (xx - sx) * u[0]
            d = np.hypot(along / (1 + 1.6 * out ** 2), across / (1 + .3 * out ** 2))
        for c, wide in enumerate((1, 1, 1.15)):
            a = fwhm * wide / 2 / np.sqrt(2 ** (1 / 3.) - 1)
            m = (1 + (d / a) ** 2) ** -3.
            if f > 3:
                m += .004 * np.exp(-d / 14) * (np.exp(-((yy - sy) / .9) ** 2) + np.exp(-((xx - sx) / .9) ** 2))
            img[y0:y1, x0:x1, c] += f * tint[c] * m
    g = rng.normal(0, noise, img.shape)
    g = np.dstack([cv2.GaussianBlur(g[..., c], (0, 0), .6) for c in range(3)])
    return np.clip(img + g, 0, 1).astype(np.float32), base.astype(np.float32), pos, flux, float(g.std())


SCENES = (('ít sao', 1, 400, 0), ('nhiều sao', 2, 2500, 0), ('rất dày', 3, 9000, 0), ('không sao', 4, 0, 0),
          ('méo ở góc', 5, 4000, 1))


def scene(name, seed, n, coma):
    """-> (passed, lines to print, picture)"""
    cv2.setNumThreads(2)
    srp.WORKERS = 2
    lines = []
    img, truth, pos, flux, g = sky(seed, n, coma=bool(coma))
    out, hole = srp.remove_stars(img, log=lambda s: None)
    e = (cv2.GaussianBlur(out - truth, (0, 0), 1.0)).mean(2) / g
    before = (cv2.GaussianBlur(img - truth, (0, 0), 1.0)).mean(2) / g
    near = np.zeros((N, N), bool)
    for sy, sx in pos:
        near[max(0, int(sy) - 3):int(sy) + 4, max(0, int(sx) - 3):int(sx) + 4] = True
    core = np.hypot((np.mgrid[:N, :N][1] - 620) / 1.6, np.mgrid[:N, :N][0] - 640) < 25
    left = [abs(before[int(a), int(b)]) > 12 and e[int(a), int(b)] > max(4, .1 * before[int(a), int(b)]) for a, b in pos]
    seen = sum(before[int(a), int(b)] > 12 for a, b in pos)
    if coma:
        far = [np.hypot(a - N / 2, b - N / 2) > .5 * N for a, b in pos]
        see = [before[int(a), int(b)] > 12 for a, b in pos]
        lines.append(f'   riêng góc: sót {sum(l and f for l, f in zip(left, far))}/{sum(s and f for s, f in zip(see, far))}')
    q = lambda m: np.percentile(np.abs(e[m]), (50, 95)).round(1) if m.any() else '-'
    lines.append(f'{name}: lấp {hole.mean() * 100:.1f} %, sao còn sót {sum(left)}/{seen}, lệch chỗ có sao {q(near)}, '
          f'chỗ khác {q(~near & ~core)}, lõi thiên hà {q(core)} (lần hạt nhiễu; trung vị, 95 %)')
    ok = np.percentile(np.abs(e[~near]), 50) < 1 and np.percentile(np.abs(e[core]), 50) < 3
    if n:
        ok &= sum(left) < (.05 if n < 5000 else .2) * seen
    v = lambda a: (np.clip(np.arcsinh((a - .009) / .003) / np.arcsinh(80), 0, 1) * 255).astype('u1')[..., ::-1]
    return bool(ok), lines, np.hstack([v(img), v(out), v(truth)])[0 if coma else 250:550 if coma else 800]


def main():
    with ProcessPoolExecutor(3) as pool:
        got = list(pool.map(scene, *zip(*SCENES)))
    for _, lines, _ in got:
        print(*lines, sep='\n')
    if len(sys.argv) > 1:
        cv2.imwrite(sys.argv[1], np.vstack([g[2] for g in got]))
    print('ĐẠT' if all(g[0] for g in got) else 'TRƯỢT')


if __name__ == '__main__':
    main()
