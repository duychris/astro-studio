"""Turning a panorama by hand on the framing page, with a real mouse on a stand-in that only reads the aligned frames of a project:
  python -s gate/gui_turn.py <vi|en> <pano project, aligned> <new folder> [window]"""
import os
import shutil
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ['ASTRO_LANG'] = sys.argv[1]
real = 'window' in sys.argv
if not real:
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
import numpy as np  # noqa: E402
from PyQt6.QtCore import QPoint, QPointF, Qt  # noqa: E402
from PyQt6.QtGui import QWheelEvent  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402
from astrostudio import panoview  # noqa: E402
from astrostudio.gui import app as A, theme  # noqa: E402
from astrostudio.gui.i18n import tr  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')
src, out = Path(sys.argv[2]), Path(sys.argv[3])
out.mkdir(parents=True)
root = out / 'copy'
(root / 'cache').mkdir(parents=True)
shutil.copy(src / 'project.json', root)
for f in [*src.glob('cache/*/*.jpg'), *src.glob('cache/*/*.png')]:
    (root / 'cache' / f.parent.name).mkdir(exist_ok=True)
    shutil.copy(f, root / 'cache' / f.parent.name)
A.QSettings = lambda *_: type('Q', (), {'value': lambda s, k, d=None, **_: d, 'setValue': lambda *_: None})()
A.remember_project = lambda *_: None
app = QApplication(sys.argv[:1])
if not real:
    theme.FONT = 'Segoe UI'
theme.apply(app)
w = A.MainWindow(); w.resize(1440, 900); w.show()
bad = []
L, R, NO, SHIFT = Qt.MouseButton.LeftButton, Qt.MouseButton.RightButton, Qt.KeyboardModifier.NoModifier, Qt.KeyboardModifier.ShiftModifier


def pump(sec, until=lambda: False):
    t = time.time()
    while time.time() - t < sec and not until():
        app.processEvents(); time.sleep(0.01)


def check(what, ok, note=''):
    print('ok  ' if ok else 'FAIL', what, note, flush=True)
    if not ok:
        bad.append(what)


def shot(name):
    pump(.3)
    w.grab().save(str(out / f'{name}.png'))


def spot(v, fx, fy):
    """the direction shown at a place of the picture"""
    r, c = int(fy * v.H), int(fx * v.W)
    return v.dirs(r, r + 1, c, c + 1)[0, 0]


def where(v, d):
    x, y = v.pixels(d[None])
    return float(x[0] / v.W), float(y[0] / v.H)


def drag(a, b, button=L, mod=NO):
    """a, b: places on the picture as fractions. -> how far the scene lies from the hand at the end, in pixels on screen"""
    r, _ = w.viewer._geom()
    p, q = (QPoint(round(r.left() + x * r.width()), round(r.top() + y * r.height())) for x, y in (a, b))
    d = spot(w._pv, *a)
    QTest.mousePress(w.viewer, button, mod, p)
    for k in range(1, 9):
        m = p + (q - p) * k / 8
        ev = A.QMouseEvent if hasattr(A, 'QMouseEvent') else __import__('PyQt6.QtGui', fromlist=['QMouseEvent']).QMouseEvent
        app.sendEvent(w.viewer, ev(ev.Type.MouseMove, QPointF(m), w.viewer.mapToGlobal(QPointF(m)), Qt.MouseButton.NoButton, button, mod))
        pump(.03)
    QTest.mouseRelease(w.viewer, button, mod, q)
    pump(.3)
    x, y = where(w._pv, d)
    return float(np.hypot((x - b[0]) * r.width(), (y - b[1]) * r.height()))


def project(key):
    i = [k for k, *_ in w.PROJ].index(key)
    w.w_proj.setCurrentIndex(i); w.w_proj.activated.emit(i)
    pump(.4)


w.open_project(str(root)); w.rail.select(2)
pump(20, lambda: w._pv is not None)
before = (root / 'project.json').read_bytes()
start = w._framing()
check('the page takes the drag', w.viewer.turn)
w._set_framing({}); w._framing_changed(); pump(.4)
shot('1-start')
for key in ('equirect', 'mercator', 'stereo'):
    w._set_framing({}); project(key)
    pic, v0 = w.viewer.after.copy(), w._pv
    corners = [spot(v0, x, y) for x, y in ((.01, .01), (.99, .99))]
    w._go_free(); w._framing_changed(); pump(.4)
    gap = max(np.degrees(np.arccos(np.clip(a @ spot(w._pv, x, y), -1, 1))) for a, (x, y) in zip(corners, ((.01, .01), (.99, .99))))
    check(f'{key}: taking hold changes nothing', gap < .6 and abs(w._pv.W / w._pv.H - v0.W / v0.H) < .02, f'{gap:.3f} deg')
    off = drag((.5, .5), (.66, .5))
    high = np.degrees(panoview.look(w._pv)[1]) > 70                # near the zenith it cannot, while up stays up
    check(f'{key}: sideways, the scene follows the hand', off < 8 or high, f'{off:.1f} px, az {w._val("az"):.1f}')
    off = drag((.5, .5), (.5, .62))
    check(f'{key}: up and down', off < 8, f'{off:.1f} px')
    if key == 'mercator':
        shot('2-dragged')
        took, w._hold = [], (1,)
        for _ in range(5):
            t = time.time(); w._draw_framing(); took.append(time.time() - t)
        w._hold = None
        check('a step of a drag is quick', min(took) < .15, f'{1000 * min(took):.0f} ms')
w._set_framing({}); project('allsky')
a, b = (.8, .5), (.6, .8)
d = spot(w._pv, *a)
drag(a, b)
v = w._pv
(x0, y0), (x1, y1) = where(v, d), b
way = [np.arctan2(v.y1 - y * v.H * v.step, v.x0 + x * v.W * v.step) for x, y in ((x0, y0), (x1, y1))]
off = abs(np.degrees((way[0] - way[1] + np.pi) % (2 * np.pi) - np.pi))
check('allsky: the scene goes round the zenith with the hand', off < 1.5, f'{off:.2f} deg')
shot('3-allsky')
w._set_framing({}); project('mercator')
drag((.8, .5), (.8, .6), R)
roll = w._val('roll')
check('right button: right side pulled down rolls to the right', roll > .3, f'{roll:.2f}')
r0 = roll
drag((.8, .5), (.8, .56), L, SHIFT)
check('Shift does the same', w._val('roll') > r0 + .1, f'{w._val("roll"):.2f}')
up = panoview._turn(w._pv.az, w._val('roll'), w._val('pitch'))[2]
drag((.5, .5), (.7, .5))
now = panoview._turn(w._pv.az, w._val('roll'), w._val('pitch'))[2]
check('turning keeps the horizon as it was put', np.degrees(np.arccos(min(up @ now, 1))) < .05, f'{np.degrees(np.arccos(min(up @ now, 1))):.4f}')
shot('4-rolled')
w.w_level.click(); pump(.3)
check('Level', w._val('roll') == 0 and w._val('pitch') == 0 and not w.w_level.isEnabled())
w.w_mid.click(); pump(.3)
check('Centre', abs(w._val('az')) < 1e-6)
n = len(w._fr_undo)
had = w._framing()
pump(.8)
drag((.5, .5), (.6, .5))
check('one drag is one step back', len(w._fr_undo) == n + 1, f'{n} {len(w._fr_undo)}')
w.undo(); pump(.3)
check('undo', w._framing() == had)
w.redo(); pump(.3)
check('redo', w._framing() != had)
# matching the colour between photos: off unless asked for, kept in the project, one step back
check("'Cân màu giữa các tấm' is off", not w.w_match.isChecked() and 'match' not in w._framing())
w.w_match.click(); pump(.2)
check('ticking it is a change to build', w._framing().get('match') is True)
p_ = w._framing(); w._set_framing({}); w._set_framing(p_)
check('it comes back with the project', w.w_match.isChecked() and w._framing() == p_)
w.w_match.click(); pump(.2)
check('and off again leaves no trace', 'match' not in w._framing())
# the angles
w._set_framing({}); project('mercator'); w._go_free(); w._framing_changed(); pump(.3)
w._free['at'][1] = .4; w._framing_changed(); pump(.3)       # far from the zenith: there a window in degrees has a top
a, b = w.w_fov
a.setValue(90.); pump(.3)
fw, fh = panoview.fov(w._pv)
check('width typed in degrees', abs(fw - 90) < .2, f'{fw:.2f} x {fh:.2f}')
b.setValue(50.); pump(.3)
f2 = panoview.fov(w._pv)
check('height typed, width stays', abs(f2[1] - 50) < .2 and abs(f2[0] - fw) < .2, f'{f2[0]:.2f} x {f2[1]:.2f}')
check('no crop sliders in the free frame', w.w_rows['left'].isHidden() and w._framing()['frame'] == 'free')
lit = w.viewer.after.copy()
w.w_edges.setChecked(True); pump(.5)
w.q_table.selectRow(3); pump(.4)
shot('5-edges')
check('the edges are drawn', w.viewer.after != lit)
w.w_edges.setChecked(False)
keep = w._framing()
w.w_bright.set_value(1., emit=True); pump(.4)
check('brighter to look at, nothing stored', w._framing() == keep and w.viewer.after != lit)
w.w_bright.set_value(0., emit=True); pump(.4)
check('and back', w.viewer.after == lit)
project('stereo'); check('another projection keeps the place', abs(panoview.fov(w._pv)[0] - f2[0]) < 1, str(panoview.fov(w._pv)))
project('equirect')
e = panoview.fov(w._pv)
check('and back again', abs(e[0] - f2[0]) < 1 and abs(e[1] - f2[1]) < 1.5, str(e))
# zoomed: the drag moves the picture
az = w._val('az')
c = QPointF(w.viewer.rect().center())
for _ in range(6):
    app.sendEvent(w.viewer, QWheelEvent(c, w.viewer.mapToGlobal(c), QPoint(), QPoint(0, 120), Qt.MouseButton.NoButton, NO, Qt.ScrollPhase.NoScrollPhase, False))
o = QPointF(w.viewer.offset)
p = c.toPoint()
QTest.mousePress(w.viewer, L, NO, p); QTest.mouseMove(w.viewer, p + QPoint(60, 0)); QTest.mouseMove(w.viewer, p + QPoint(120, 0)); QTest.mouseRelease(w.viewer, L, NO, p + QPoint(120, 0))
check('zoomed in, a drag moves the picture and not the look', w._val('az') == az and w.viewer.offset != o)
w.viewer.fit()
shot('6-free')
w.resize(1100, 640); shot('7-small'); w.resize(1440, 900)
stored = w._framing()
w._set_framing(stored); pump(.2)
check('stored and opened again: the same', w._framing() == stored, str(stored))
check('the project is not touched', (root / 'project.json').read_bytes() == before)
w._set_framing(start); w._framing_changed(); pump(.3)
check('back to the frame in use', w._framing() == start, f'{w._framing()} {start}')
w.rail.select(3); pump(.2)
check('other pages do not turn', not w.viewer.turn)
print('FAILED: ' + '; '.join(bad) if bad else 'ALL OK', flush=True)
if real:
    pump(10)
os._exit(bool(bad))
