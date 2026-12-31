"""Synthetic check of keep_light (cleanlook.py): a bright star behind a diffusion filter keeps its soft light, dust lanes and star clouds
are not taken for noise, an empty sky stays as smooth as it was, and projects made before it do not change.
No data files needed. python -s gate/keeplight_synthetic.py"""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from astrostudio import cleanlook, finishing, presets  # noqa: E402

W, H, STAR = 1500, 1000, (1000, 520)
SKY, GRAIN = .008, 4e-5
QUIET = lambda *_: None  # noqa: E731
P = {**finishing.DEFAULTS, **presets.FINISH['clean']}


def scene(clouds, seed=3):
    """-> (picture, the same without stars, the dust and star clouds alone), linear. The numbers are those of the picture this was made for:
    Deneb through a soft filter, 130 mm, Milky Way all over the frame"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    wide = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 110)           # lanes in that picture: 120 to 330 px wide
    dust = wide / wide.std() * 1.5e-4 * clouds
    noise = cv2.GaussianBlur(rng.normal(0, 1, (H, W, 3)).astype(np.float32), (0, 0), 1.2)
    sl = SKY + dust[..., None] + noise / noise.std() * GRAIN
    r = np.hypot(x - STAR[0], y - STAR[1])
    glow = .03 * np.exp(-r / 28)                                       # the filter
    disc = .7 * np.exp(-(r / 4) ** 2)
    stars = np.zeros((H, W), np.float32)
    n = 600
    stars[rng.integers(5, H - 5, n), rng.integers(5, W - 5, n)] = rng.uniform(.02, .4, n)
    stars = cv2.GaussianBlur(stars, (0, 0), 1.4)
    return (sl + ((glow + disc)[..., None] * np.float32([.8, 1, 1.25]) + stars[..., None])).astype(np.float32), sl.astype(np.float32), dust


def rings(y):
    """median brightness round the star, ring by ring from 16 to 120 pixels: small stars do not count"""
    yy, xx = np.mgrid[0:y.shape[0], 0:y.shape[1]]
    f = y.shape[1] / W
    r = np.hypot(xx - STAR[0] * f, yy - STAR[1] * f) / f
    return np.array([np.median(y[(r >= a) & (r < a + 8)]) for a in range(16, 120, 8)])


def run(check):
    full, sl, dust = scene(1)
    an = cleanlook.measure(full, sl)
    draw = lambda **k: finishing.finish(full, sl, {**P, 'anchor': {**finishing.anchors(sl), 'clean': an}, **k}, QUIET)[0].mean(2)  # noqa: E731
    old, new = draw(), draw(keep_light=True)
    a, b = rings(old), rings(new)
    far = float(np.median(new))
    check('keep_light: the light round a bright star falls off evenly, with no rim', (np.diff(b) < .004).all() and np.abs(np.diff(b)).max() < .4 * (b[0] - far), np.round(b, 3).tolist())
    check('keep_light: and it is there', b[4] - far > .1 and b[4] - far > 2 * (a[4] - float(np.median(old))), f'48 px from the star {b[4] - far:.3f} over the sky, before {a[4] - np.median(old):.3f}')
    away = np.hypot(*np.meshgrid(np.arange(W) - STAR[0], np.arange(H) - STAR[1])) > 260
    lanes, clouds = away & (dust < -1.5e-4), away & (dust > 1.5e-4)
    gap = [float(np.median(x[clouds]) - np.median(x[lanes])) for x in (old, new)]
    check('keep_light: dust lanes stay dark against star clouds', gap[1] > 1.3 * gap[0], f'{gap[0]:.4f} -> {gap[1]:.4f}')
    check('keep_light: off, nothing changes', np.array_equal(old, draw(keep_light=False)))
    # preview against export
    f = .5
    s = [cv2.resize(x, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) for x in (full, sl)]
    small = finishing.finish(*s, {**P, 'anchor': {**finishing.anchors(sl), 'clean': an}, 'keep_light': True, 'scale': f}, QUIET)[0].mean(2)
    d = np.abs(rings(small) - b)
    check('keep_light: the preview shows the same light as the export', d.max() < .03, f'at most {d.max():.3f} apart')
    # a sky with nothing in it
    full, sl, _ = scene(0)
    an = cleanlook.measure(full, sl)
    q = [finishing.finish_core(full, sl, {**P, 'anchor': {**finishing.anchors(sl), 'clean': an}, 'keep_light': k}, QUIET)['neb'].mean(2)[50:300, 50:500].std() for k in (False, True)]
    check('keep_light: an empty sky stays as smooth', q[1] < 1.15 * q[0], f'{q[0]:.5f} -> {q[1]:.5f}')


if __name__ == '__main__':
    bad = []

    def check(name, ok, info=''):
        print('PASS ' if ok else 'FAIL ', name, info)
        if not ok:
            bad.append(name)
    run(check)
    sys.exit(bool(bad))
