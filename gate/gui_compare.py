"""Check of what 'Before / after' compares with: python -s gate/gui_compare.py
The one frame the run page shows first is laid on the result star on star: turned, cut, smaller, without its stars; and it is not
used where it is only a part of the picture. Made-up skies, nothing is written."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
import cv2
import numpy as np
from astrostudio.gui import compare as K
from astrostudio.gui.widgets import to_qimage

sys.stdout.reconfigure(encoding='utf-8')
bad = []


def check(what, ok, more=''):
    print('ok  ' if ok else 'FAIL', what, '' if ok else more)
    if not ok:
        bad.append(what)


rng = np.random.default_rng(3)
W, H = 2400, 1600
sky = np.full((H, W), .12, np.float32)
at = rng.uniform((30, 30), (H - 30, W - 30), (500, 2))
for (y, x), f in zip(at, rng.pareto(1.6, 500) * .12 + .12):
    y0, x0 = int(y) - 8, int(x) - 8
    yy, xx = np.mgrid[y0:y0 + 17, x0:x0 + 17]
    sky[y0:y0 + 17, x0:x0 + 17] += min(f, .8) * np.exp(-((yy - y) ** 2 + (xx - x) ** 2) / 5)


def shot(M, size, noise=.01, k=1.):
    """the sky through a transform of the frame -> h x w x 3, 0..1"""
    a = cv2.warpAffine(sky, np.float32(M), size, flags=cv2.INTER_AREA) * k
    return np.clip(np.repeat(a[..., None], 3, 2) + rng.normal(0, noise, (size[1], size[0], 3)), 0, 1)


def off(M, laid):
    """how far, in pixels of the picture, the frame lies from where it belongs"""
    A, (w, h) = laid[1][0], (laid[0].width(), laid[0].height())
    p = rng.uniform(0, 1, (200, 2))
    q = cv2.perspectiveTransform(p[None], A)[0] * (w, h)
    return float(np.hypot(*(q - (p * (W, H) @ np.array(M)[:, :2].T + np.array(M)[:, 2])).T).max())


one = to_qimage(shot([[1, 0, 0], [0, 1, 0]], (W, H), .03))
same = [[1, 0, 0], [0, 1, 0]]
got = K.lay(one, to_qimage(shot(same, (W, H), .004, .6)))
check('a stack of the same size', got and off(same, got) < 1.5, got and off(same, got))
known = got[1]
c, s = np.cos(np.radians(4)) * .5, np.sin(np.radians(4)) * .5
M = [[c, -s, 40], [s, c, -30]]
got = K.lay(one, to_qimage(shot(M, (1100, 760))))
check('turned by 4 degrees, half the size, cut', got and off(M, got) < 1.5, got and off(M, got))
M = [[1, 0, -500], [0, 1, -300]]
got = K.lay(one, to_qimage(shot(M, (1500, 1000))))
check('a crop out of the middle', got and off(M, got) < 1.5, got and off(M, got))
flat = to_qimage(np.full((H, W, 3), .2, np.float32))
got = K.lay(one, flat, known)
check('the stars are taken out: as on the step before', got and off(same, got) < 1.5)
got = K.lay(one, flat)
check('no stars anywhere, the same shape: over the whole picture', got and off(same, got) < .01)
check('no stars, another shape: not used', K.lay(one, to_qimage(np.full((900, 900, 3), .2, np.float32)), known) is None)
M = [[.5, 0, 700], [0, .5, 100]]
check('one field of a wider picture: not used', K.lay(one, to_qimage(shot(M, (2400, 1000)))) is None)
check('every pixel is kept', K.pixels(one).shape == (H, W, 3))
check('no files left: nothing to compare with', K.one_frame({'lights': [str(Path(__file__).with_name('no such file.nef'))]}) == (None, ''))
print('FAILED: ' + '; '.join(bad) if bad else 'all ok')
sys.exit(bool(bad))
