"""Frames spoilt by stray light, on made-up sky maps. No data files needed; run_gate.py calls run()."""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from astrostudio import badframes  # noqa: E402


def _set(n, seed=1, fields=1):
    """n maps of a sky with dark corners, a slowly turning gradient and noise; each field has its own nebula"""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[-1:1:40j, -1:1:60j]
    out = []
    for i in range(n):
        f = i * fields // n
        neb = .3 * np.exp(-((x - .5 + f * .4) ** 2 + (y + .3 - f * .2) ** 2) / .03)
        m = (1 + .06 * np.cos(i / n) * x + .05 * i / n * y + neb) * (1 - .35 * (x * x + y * y) / 2) + rng.normal(0, .004, x.shape)
        out.append((m / np.median(m)).astype(np.float32))
    return out


def run():
    r = {}
    bad = lambda maps: [i for i, b in enumerate(badframes.check_maps(maps)) if b]  # noqa: E731
    r['clean set: nothing named'] = bad(_set(12)) == []
    r['clean mosaic of three fields: nothing named'] = bad(_set(15, fields=3)) == []
    m = _set(7)
    beam = np.zeros((40, 60), np.float32)
    cv2.line(beam, (59, 20), (40, 39), 1, 5)
    m[0] += .1 * beam                                       # a lamp shining across a corner
    m[2][:18, 15:] += .06                                   # a lit part with a straight lower edge
    r['a beam and a lit part among seven frames'] = bad(m) == [0, 2]
    m = _set(12)
    m[5][14:20] += .06
    b = badframes.check_maps(m)[5]
    r['a band is called a band, in the right place'] = bool(b) and b['why'] == 'band' and .25 < b['box'][1] < .45 and b['box'][3] < .6
    m = _set(9)
    m[4][10:20, 10:25] -= .1                                # a dark cloud
    r['less light is not stray light'] = 4 not in bad(m)
    rng = np.random.default_rng(3)
    m = [cv2.GaussianBlur(rng.normal(0, 1, (40, 60)).astype(np.float32), (0, 0), 5) * 3 + 1 for _ in range(10)]
    r['pictures of different things: no opinion'] = bad(m) == []
    r['two frames: no opinion'] = badframes.check_maps(_set(1) + [m[0]]) == [None, None]
    return r


if __name__ == '__main__':
    for k, v in run().items():
        print(v, k)
