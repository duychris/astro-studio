"""Synthetic check of astrostudio.mosaic: made-up skies, no data files, so run_gate.py runs it on every computer."""
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from astropy.io import fits

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from astrostudio import mosaic, wcsalign  # noqa: E402
from wcs_synthetic import make_wcs, render  # noqa: E402


def foot(ra, dec, rot=0, w=2.0, h=1.4):
    shape = (int(h * 360), int(w * 360))
    return mosaic.corners(make_wcs(ra, dec, 10, rot, shape), shape)


def sky(n, seed, size):
    return np.random.default_rng(seed).uniform(0, size, (n, 2))


def shot(name, stars, dx, dy, turn=0.0, shape=(1000, 1500), extra=0):
    """star list of a frame whose corner is at (dx, dy) of a flat sky"""
    c = np.array([shape[1] / 2, shape[0] / 2])
    t = np.radians(turn)
    p = (stars - [dx, dy] - c) @ np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]]) + c
    p = p + np.random.default_rng(len(name) + int(dx)).normal(0, 0.4, p.shape)
    p = p[(p[:, 0] > 5) & (p[:, 1] > 5) & (p[:, 0] < shape[1] - 5) & (p[:, 1] < shape[0] - 5)][:150]
    return {'file': name, 'xy': p, 'shape': shape}


def run():
    r = {}
    L = mosaic.layout
    r['same field: dither, turned 90 deg, a small frame inside'] = not L(
        [foot(80, 10), foot(80.1, 10.05), foot(80, 10, 90), foot(80.4, 10.2, 20, .5, .4)])['mosaic']
    lay = L([foot(80, 10), foot(81.6, 10), foot(80, 11.1), foot(81.6, 11.1), None])
    r['2 x 2 mosaic with one unsolved'] = lay['mosaic'] and lay['fields'] == 4 and lay['field'][4] is None and not lay['apart']
    lay = L([foot(80, 10), foot(81.6, 10), foot(120, 40)])
    r['a far field is left out'] = lay['mosaic'] and lay['fields'] == 2 and lay['apart'] == [2]
    lay = L([foot(80, 10), foot(200, -30)])
    r['two targets are no mosaic'] = not lay['mosaic'] and len(lay['apart']) == 1
    lay = L([foot(359.4, 88.6), foot(120, 89.0), foot(240, 89.0)])
    r['across the pole'] = lay['mosaic']

    # raw frames: a panel to the right with 25 % overlap, dither, a meridian flip
    stars = sky(1500, 3, 4000)
    frames = {f'a{i}': shot(f'a{i}', stars, 100 + 9 * i, 200 - 7 * i, 180 * (i > 2)) for i in range(5)}
    frames |= {f'b{i}': shot(f'b{i}', stars, 1230 + 9 * i, 200 - 7 * i) for i in range(5)}
    frames['c'] = {'file': 'c', 'xy': np.zeros((3, 2)), 'shape': (1000, 1500)}
    drift = {f'd{i:02d}': shot(f'd{i:02d}', stars, 100 + 60 * i, 200) for i in range(20)}
    keep = mosaic._frame, mosaic._solve, mosaic._scale
    try:
        mosaic._frame = lambda f: {**frames, **drift}[f]
        mosaic._scale = lambda *a: None
        where = {'a': foot(80, 10), 'b': foot(81.5, 10)}
        mosaic._solve = lambda fr, *a: {'ra': 80, 'dec': 10, 'f': 1, 'corners': where[fr['file'][0]]}
        quiet = {'log': lambda m: None}
        order = [f'a{i}' for i in range(5)] + [f'b{i}' for i in range(3)] + ['c', 'b3', 'b4']
        s = mosaic.split(order, __file__, **quiet)
        r['raw frames sorted by field, cloudy one with its neighbours'] = s['mosaic'] and [g['files'] for g in s['fields']] == [
            order[:5], order[5:]] and not s['lost']
        r['one field, flipped after the meridian'] = [len(g['files']) for g in mosaic.split(order[:5], __file__, **quiet)['fields']] == [5]
        r['sky drifting through a fixed frame is no mosaic'] = len(mosaic.split(sorted(drift), __file__, **quiet)['fields']) == 1
        mosaic._solve = lambda *a: None
        s = mosaic.split(order, __file__, **quiet)
        r['fields that cannot be placed are reported, not guessed'] = s['unsure'] and not s['mosaic'] and len(s['fields']) == 2
    finally:
        mosaic._frame, mosaic._solve, mosaic._scale = keep

    ok = np.ones((40, 60), bool)
    ok[:10, :20] = False
    r['largest box'] = mosaic._largest_box(ok) == (10, 40, 0, 60)
    # one field's rim came out too bright: it gives way, the good sky in the middle of its neighbour stays
    flat, bad = np.zeros((3, 60, 60)), np.zeros((3, 60, 60))
    bad[:, :, :10] = np.linspace(4, 0, 10)
    fix, _ = mosaic.level([flat, bad], [(0, 0), (0, 35)], (60, 95), 0)
    r['a bright rim does not lift the next field'] = float(np.abs((bad + fix[1])[:, 5:-5, :10]).max()) < 1.0

    # two pictures of one sky with their own gain, sky level and tilt -> one even picture
    rng = np.random.default_rng(5)
    n, shape = 900, (700, 1000)
    ra, dec, flux = rng.uniform(80.5, 85, n), rng.uniform(-1.6, 1.6, n), rng.uniform(.05, .5, n)
    with tempfile.TemporaryDirectory() as tmp:
        items = []
        for i, (c, gain, base, tilt) in enumerate(((82.0, 1.0, .02, 0), (83.6, 1.3, .035, .008))):
            w = make_wcs(c, 0, 8, 3 * i, shape)
            a = render(w, shape, ra, dec, flux, 3.0) - .05
            a = np.stack([a] * 3) * gain + base + tilt * np.linspace(0, 1, shape[1]) + rng.normal(0, 4e-4, (3, *shape))
            a[:, ::97, ::89] = 0                                # dead pixels inside are no border
            a[:, :, :12] = 0                                    # an empty strip is
            f = Path(tmp) / f's{i}.fits'
            fits.writeto(f, a.astype(np.float32))
            items.append({'file': str(f), 'src': str(f), 'wcs': w, 'shape': shape, 'scale': 8.0, 'frames': 5 - i, 'camera': '',
                          'header': {}})
        ctx = SimpleNamespace(log=lambda m: None, tools={})
        out = mosaic.join(ctx, {}, items)
    x, y = out['wcs'].wcs_world2pix(ra, dec, 0)
    img = out['data'][1]
    k = (x > 12) & (y > 12) & (x < img.shape[1] - 13) & (y < img.shape[0] - 13)
    k &= np.array([np.sum(np.hypot(x - a, y - b) < 14) == 1 for a, b in zip(x, y)])
    f = np.array([(lambda q: (q - np.median(q)).sum())(img[int(b) - 6:int(b) + 7, int(a) - 6:int(a) + 7]) for a, b in zip(x[k], y[k])])
    q = f / flux[k]
    left, right = q[x[k] < 500], q[x[k] > img.shape[1] - 500]
    r['joined: stars equally bright on both sides'] = abs(np.median(left) / np.median(right) - 1) < .02
    r['joined: single black pixels cost no area'] = out['kept'] > .85
    r['joined: wider than either'] = out['data'].shape[2] > 1500 and len(out['info']) == 2
    cell = mosaic._cells(out['data'], np.ones(img.shape, bool), 32)[1]
    step = np.abs(np.diff(np.nanmedian(cell, 0))).max()
    r['joined: no step in the sky'] = bool(step < 1.2e-3)
    r['notes'] = f'star scale {np.median(left):.3f} and {np.median(right):.3f}, largest sky step {step:.1e}'
    return r


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    for name, v in run().items():
        print(v, name)
