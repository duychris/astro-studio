"""Synthetic check of the object mask of the 'clean' look and its two sliders (cleanlook._faint, obj_faint, obj_edge), the same scene as
the mobile app's Tests/more.cpp: faint dust over half the picture, an uneven sky, and nothing moved while both stand at 0.
No data files needed. python -s gate/objmask_synthetic.py"""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from astrostudio import cleanlook, finishing, presets  # noqa: E402

W, H = 1800, 1200
QUIET = lambda *_: None  # noqa: E731
LOOK = presets.FINISH['clean']


def scene(dusty, seed=5):
    """-> (picture without stars, the dust alone) in readings of 65535"""
    y, x = np.mgrid[0:H, 0:W].astype(np.float64)
    u, v = (x - 900) / 900, (y - 600) / 900
    g = lambda cx, cy, a, b: np.exp(-(x - cx) ** 2 / (2 * a * a) - (y - cy) ** 2 / (2 * b * b))  # noqa: E731
    wavy = np.maximum(0, .75 + .5 * np.sin(x / 98 + 2 * np.sin(y / 158)) * np.sin(y / 71 + x / 225))
    dust = 150 * wavy * g(825, 600, 490, 315) if dusty else np.zeros((H, W))
    a = 1200 * (1 - .03 * (u * u + v * v)) + dust + (9000 * g(825, 675, 75, 75) if dusty else 0)
    return (a[..., None] + np.random.default_rng(seed).normal(0, 15, (H, W, 3))).astype(np.float32) / 65535, dust


SEEN = {}


def mask(a, **k):
    if id(a) not in SEEN:
        SEEN[id(a)] = a, cleanlook.measure(a, a)
    return cleanlook.core(a, a, {**finishing.DEFAULTS, **LOOK, **k}, SEEN[id(a)][1], QUIET)


def run(check):
    a, dust = scene(True)
    on, sky = dust > 60, dust < 10
    base = mask(a)
    m = {f: mask(a, obj_faint=f)['m'] for f in (.25, .5, 1)}
    found, wrong = ([float(x[k].mean()) for x in (base['m'], m[.25], m[.5], m[1])] for k in (on, sky))
    check('object mask: the slider for faint dust finds dust over half the picture', found[3] > .8 and wrong[3] < .1, f'dust {np.round(found, 2).tolist()}, plain sky {np.round(wrong, 3).tolist()} at 0, 25, 50, 100')
    check('object mask: it grows with the slider and never loses what it had', found == sorted(found) and all((x >= base['m'] - 1e-6).all() for x in m.values()))
    b, _ = scene(False)
    e = [float(mask(b, obj_faint=f)['m'].mean()) for f in (0, .5, 1)]
    check('object mask: an uneven sky is no object', max(e) < .1, str(np.round(e, 3).tolist()))
    # a slope of town light under the same dust
    x = np.linspace(-1, 1, W, dtype=np.float32)[None, :, None]
    t = mask(a * (1 + .06 * x), obj_faint=1.)['m']
    check('object mask: nor is the light of a town beside the dust', float(t[on].mean()) > .75 and float(t[sky].mean()) < .12, f'dust {t[on].mean():.2f}, sky {t[sky].mean():.3f}')
    # the edge: 0 as it was, and wider or tighter by the slider
    steep = [float(np.abs(np.diff(mask(a, obj_edge=k)['m'], axis=1)).max()) for k in (-1, 0, 1)]
    check('object mask: the edge fades wider or tighter', steep[0] > 2 * steep[1] > 4 * steep[2], str(np.round(steep, 4).tolist()))
    p = {**finishing.DEFAULTS, **LOOK}
    old = {k: v for k, v in p.items() if k not in ('obj_faint', 'obj_edge')}
    r = cleanlook.core(a, a, old, SEEN[id(a)][1], QUIET)
    check('object mask: both at 0 change nothing', all(np.array_equal(r[k], base[k]) for k in ('m', 'neb', 'stars')))
    # a small preview finds what the export finds
    s = cv2.resize(a, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
    q = cleanlook.core(s, s, {**p, 'obj_faint': 1., 'scale': .5}, SEEN[id(a)][1], QUIET)['m']
    d = np.abs(q - cv2.resize(m[1], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
    check('object mask: the preview shows what the export does', float(d.mean()) < .03, f'{d.mean():.3f} apart, at most {d.max():.2f}')
    v = finishing.mask_view(np.zeros((H, W, 3), np.float32), {'m': m[1]})
    check('object mask: shown in red, only where it is', float(v[on][:, 0].mean()) > .4 and float(v[sky].mean()) < .05)
    # and it does what it is for: the sky darkened, the dust stays
    out = [finishing.post(mask(a, obj_faint=f), {**p, 'obj_faint': f, 'bg_dark': 1.}, QUIET)[1].mean(2) for f in (0, 1)]
    rise = [float(np.median(o[on]) - np.median(o[sky])) for o in out]
    check('object mask: a sky made darker no longer takes the dust along', rise[1] > 1.2 * rise[0], f'dust over sky {rise[0]:.3f} -> {rise[1]:.3f}')


if __name__ == '__main__':
    bad = []

    def check(name, ok, info=''):
        print('PASS ' if ok else 'FAIL ', name, info)
        if not ok:
            bad.append(name)
    run(check)
    sys.exit(bool(bad))
