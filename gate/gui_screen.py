"""The picture area gives every screen the colours of its own profile, as Photos does, and touches nothing else.
A window opens for a few seconds. python -X utf8 gate/gui_screen.py"""
import os
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
os.environ.setdefault('ASTRO_LANG', 'vi')         # the texts the checks look for, whatever this computer speaks

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PyQt6.QtCore import QPointF, QRectF
from PyQt6.QtGui import QColorSpace, QImage
from PyQt6.QtWidgets import QApplication

from astrostudio.gui import screen
from astrostudio.gui.widgets import ImageViewer, to_qimage

sys.stdout.reconfigure(encoding='utf-8')
bad = []


def check(name, ok, note=''):
    print('ok  ' if ok else 'FAIL', name, note, flush=True)
    bad.extend([] if ok else [name])


# sRGB (D65) -> Display P3, worked out here from the published primaries, not by Qt
def _to_xyz(prim, white=(.3127, .3290)):
    m = np.array([[x / y, 1, (1 - x - y) / y] for x, y in prim]).T
    w = np.array([white[0] / white[1], 1, (1 - sum(white)) / white[1]])
    return m * np.linalg.solve(m, w)


M = np.linalg.solve(_to_xyz([(.68, .32), (.265, .69), (.15, .06)]), _to_xyz([(.64, .33), (.30, .60), (.15, .06)]))


def p3(rgb):
    x = np.array(rgb) / 255
    x = M @ np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
    return 255 * np.where(x <= .0031308, 12.92 * x, 1.055 * np.maximum(x, 0) ** (1 / 2.4) - .055)


def flat(rgb, w=300, h=200):
    return to_qimage(np.ones((h, w, 3), np.float32) * np.array(rgb, np.float32) / 255)


app = QApplication([])
tmp = Path(tempfile.mkdtemp())
(tmp / 'p3.icc').write_bytes(bytes(QColorSpace(QColorSpace.NamedColorSpace.DisplayP3).iccProfile()))
(tmp / 'srgb.icc').write_bytes(bytes(QColorSpace(QColorSpace.NamedColorSpace.SRgb).iccProfile()))
(tmp / 'broken.icc').write_bytes(b'not a profile')
real, now = screen.profile_of, ['']
screen.profile_of = lambda w: str(now[0])
v = ImageViewer()
v.resize(640, 480)
v.show()


def use(profile):
    now[0] = profile
    v._screen = None
    v.update()


def seen(fx=.5, fy=.5):
    app.processEvents()
    q = v.grab().toImage()
    return np.array(q.pixelColor(int(q.width() * fx), int(q.height() * fy)).getRgb()[:3], float)


warm, cool = (200, 90, 40), (60, 110, 180)
a, b = flat(warm), flat(cool)
v.set_images(a, b)
check('no profile: the numbers of the picture', np.array_equal(seen(), warm), seen())
for name in ('broken.icc', 'gone.icc', 'srgb.icc'):
    use(tmp / name)
    check(f'{name}: the numbers of the picture', np.abs(seen() - warm).max() <= 1, seen())
use(tmp / 'p3.icc')
check('a wide screen gets its own numbers', np.abs(seen() - p3(warm)).max() <= 1.5 and np.abs(seen() - warm).max() > 10, f'{seen()} {p3(warm).round(1)}')
v.set_split(True)
check('so does the picture before', np.abs(seen(.3) - p3(cool)).max() <= 1.5 and np.abs(seen(.7) - p3(warm)).max() <= 1.5, seen(.3))
v.set_split(False)
v.set_detail(flat((30, 160, 60)), QRectF(.25, .25, .5, .5))
check('and the sharper piece laid over it', np.abs(seen() - p3((30, 160, 60))).max() <= 1.5, seen())
v.set_detail(None, None)
check('the picture itself is not touched', v.after is a and a.pixelColor(5, 5).getRgb()[:3] == warm)
got = v._pixel_at(QPointF(v.width() / 2, v.height() / 2))
check('the numbers under the pointer are those of the file', got is not None and tuple(got[2:5]) == warm, got)
grey = [flat((g, g, g)) for g in (0, 128, 255)]
vals = []
for g in grey:
    v.set_images(g)
    vals.append(seen())
check('greys stay grey, black and white stay', all(np.ptp(x) <= 1 for x in vals) and vals[0].max() == 0 and vals[2].min() == 255, vals)
for _ in range(8):
    v.set_images(flat(warm), flat(cool))
    seen()
check('only the last few translations are kept', len(v._shown) <= 3, len(v._shown))
v.set_images(None)
check('none without a picture', not v._shown)
clear = QImage(20, 20, QImage.Format.Format_ARGB32_Premultiplied)
clear.fill(0)
check('see-through stays see-through', screen.translated(clear, screen.transform(str(tmp / 'p3.icc'))).pixelColor(3, 3).alpha() == 0)
big = to_qimage(np.random.default_rng(0).random((1600, 2400, 3), np.float32))
t = time.perf_counter()
screen.translated(big, screen.transform(str(tmp / 'p3.icc')))
t = (time.perf_counter() - t) * 1000
check('quick enough for a slider', t < 150, f'{t:.0f} ms for 3.8 Mpx')
screen.profile_of = real
t = time.perf_counter()
mine = real(v)
check('this screen can be asked', isinstance(mine, str) and (not mine or Path(mine).is_file()), f'{mine or "none"} {(time.perf_counter() - t) * 1000:.0f} ms')
v.close()
for f in tmp.iterdir():
    f.unlink()
os.rmdir(tmp)
print('FAILED ' + ', '.join(bad) if bad else 'all ok')
sys.exit(bool(bad))
