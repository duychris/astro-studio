"""Synthetic check of astrostudio.hydrogen, our own drawing of the hydrogen clouds: the table can be read and lies where the
catalogues say, a cloud is found where the picture shows it, and neither red dust nor a drawing in the wrong place is taken for one.
A trial, not in run_gate.py yet. No data files needed. python -s gate/hydrogen_synthetic.py"""
import csv
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from astrostudio import hydrogen as hy, skyplates as sp  # noqa: E402
from plates_synthetic import camera  # noqa: E402

W, H = 1500, 1000
SKY = camera(88, 1, 50, W, H)
SHOWN = {"Barnard's Loop": .06, 'Lambda Orionis': .04, 'Sh2-284': .10}                 # how much red they add, as a share of the sky
DUST = 'Rosette around'                                                           # here starlight behind dust: red, but short of blue


def picture(seed):
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    g = 700 + 200 * (y / H) ** 2 + 80 * x / W + 260 * np.exp(-((x - .2 * W - .3 * y) / 160) ** 2)
    a = np.stack([1.1 * g, g, .85 * g], 2)
    v = sp.of_solution(SKY, W, H).reshape(-1, 3).astype(np.float64)
    v = v / np.linalg.norm(v, axis=1, keepdims=True) @ sp.TO_GALACTIC
    for name, shape, _, size, points in hy.shapes():
        if name in SHOWN or name == DUST:
            p = hy._drawn(shape, size, points, v).reshape(H, W, 1) * g[..., None]
            a += p * (np.array([.12, .02, -.05]) if name == DUST else SHOWN[name] * np.array([1, .05, .3]))
    return ((a + rng.normal(0, 1.2, a.shape) * np.sqrt(a)) / 65535).astype(np.float32)


def run(check=None):
    """-> [(name, good, info)]; check: run_gate.check, told each of them"""
    res = []
    ok = lambda name, v, info='': res.append((name, bool(v), info))  # noqa: E731
    cat = {}
    for f in ('sh2', 'ngc', 'ic', 'messier'):
        with open(hy.FILE.parent / 'catalogue' / f'{f}.csv', encoding='utf-8') as o:
            cat.update({r['name'].replace(' ', ''): (float(r['ra']), float(r['dec'])) for r in csv.DictReader(o)})
    off, n = [], 0
    for name, shape, _, size, points in hy.shapes():
        at = cat.get(name.replace(' around', '').replace(' glow', '').replace(' ', ''))
        if at and shape != 'line':
            n += 1
            d = float(hy._apart(hy._unit(*points[0]), hy._unit(*at)))
            if d > max(.25, .3 * size[0]):
                off.append(f'{name} {d:.2f}')
    ok('drawing: what bears the name of a catalogue lies where the catalogue says', n > 40 and not off, f'{n} looked up {off}')

    a, where = picture(1), lambda w, h: sp.of_solution(SKY, w, h)
    k = hy.find(a, where)
    seen = {} if k is None else k['seen']
    ok('find: the clouds in the picture are seen', all(seen.get(n, 0) > .6 for n in SHOWN), {n: round(v, 2) for n, v in seen.items() if v > .05})
    ok('find: starlight reddened by dust is not hydrogen', seen.get(DUST, 1) < .1, seen.get(DUST))
    ok('find: nor is a drawn cloud the picture does not show', max(v for n, v in seen.items() if n not in SHOWN and n != DUST) < .3)
    if k is not None:
        h, w = k['ha'].shape
        v = where(w, h).reshape(-1, 3).astype(np.float64)
        v = v / np.linalg.norm(v, axis=1, keepdims=True) @ sp.TO_GALACTIC
        shape, _, size, points = [x[1:] for x in hy.shapes() if x[0] == 'Lambda Orionis'][0]
        m = hy._drawn(shape, size, points, v).reshape(h, w) > .9
        sky = float(np.median(cv2.resize(a[..., 1], (w, h), interpolation=cv2.INTER_AREA)[m]))
        got = float(k['ha'][m].mean()) / sky
        ok('find: the light is that of the picture, not of the drawing', .5 < got / SHOWN['Lambda Orionis'] < 1.3, f"{got:.4f} of {SHOWN['Lambda Orionis']}")
        ok('find: what is not drawn is left as it was', (k['stays'] == 1).all() and float(k['ha'][k['sure'] == 0].max()) == 0)
    wrong = [n for d in (6, -6, 11) for n, s in (hy.find(a, where, drawing=hy.moved(d)) or {}).get('seen', {}).items() if s >= .3]
    ok('find: a drawing in the wrong place finds next to nothing', len(wrong) <= 1, wrong)
    land = np.zeros((H, W), np.float32)
    land[H // 2:] = 1
    ok('find: nothing in the land', (lambda q: q is None or not q['ha'][q['ha'].shape[0] // 2 + 4:].any())(hy.find(a, where, land)))
    for x in res if check else ():
        check(*x)
    return res


if __name__ == '__main__':
    out = run()
    for name, good, info in out:
        print('PASS' if good else 'FAIL', name, info)
    sys.exit(not all(x[1] for x in out))
