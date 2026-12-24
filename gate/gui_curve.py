"""The curve, the histogram behind it, the picker of a neutral point, on a stand-in that only reads the big files of a finished project:
  python -s gate/gui_curve.py <vi|en> <project> <new folder> [window]
Deep sky, Milky Way (mw_layers), star trails or timelapse. 'window' = a real window, left open for ten seconds at the end."""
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
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402
from astrostudio import curves  # noqa: E402
from astrostudio.gui import app as A, theme  # noqa: E402
from astrostudio.gui.pages import retouch  # noqa: E402
from astrostudio.gui.pages.finish import CURVE  # noqa: E402
from astrostudio.project import Project  # noqa: E402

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
retouch._recipes_file = lambda: out / 'recipes.json'
app = QApplication(sys.argv[:1])
if not real:
    theme.FONT = 'Segoe UI'
theme.apply(app)
w = A.MainWindow(); w.resize(1440, 900); w.show()
bad, done = [], []
L, R = Qt.MouseButton.LeftButton, Qt.MouseButton.RightButton
NO = Qt.KeyboardModifier.NoModifier


def pump(sec, until=lambda: False):
    t = time.time()
    while time.time() - t < sec and not until():
        app.processEvents(); time.sleep(0.01)


def check(what, ok, note=''):
    print('ok  ' if ok else 'FAIL', what, note, flush=True)
    if not ok:
        bad.append(what)


def full():
    """the fine picture of what the page holds now: the one drawn from these very values, not an earlier one that comes in late"""
    w._debounce.stop(); w._moving = False
    del done[:]
    w._request_preview()
    mine = w.preview._params
    pump(60, lambda: any(p is mine for p, _ in done))
    a = next(a for p, a in done if p is mine)
    pump(5, lambda: w._last_final is a)
    return a.copy()


def shot(name):
    pump(.2)
    w.grab().save(str(out / f'{name}.png'))


w.open_project(str(root)); w.rail.select(5)
pump(90, lambda: w.preview is not None and w.preview.prev is not None and getattr(w, '_last_final', None) is not None)
assert w.preview and w.preview.prev, 'no preview: is the project finished?'
fine = w.preview.prev.fine


def noted(p, view):
    a = fine(p, view)
    done.append((p, a))
    return a


w.preview.prev.fine = noted
land = w._land()
q = w.land[land] if land else None
box, pick, rows = (q.curve, q.pick, q.rows) if q else (w.f_curve, w.f_pick, w.f_rows)
scroll = (q.page.findChild(A.QScrollArea) if hasattr(A, 'QScrollArea') else q.page.findChildren(__import__('PyQt6.QtWidgets', fromlist=['QScrollArea']).QScrollArea)[0]) if q else w.f_scroll
if q and q.group:
    i = [CURVE[land] == g for g, *_ in __import__('astrostudio.gui.pages.finish', fromlist=['LAND']).LAND[land][0]].index(True)
    q.group.button(i).click()
plot = box.plot
start = w._finish_params()
base = full()
check('the curve is in sight on the page', box.isVisible() and pick.isVisible())
check('histogram behind the curve', plot.hist is not None and plot.hist.sum() > 0)
scroll.ensureWidgetVisible(box, 0, 400); scroll.ensureWidgetVisible(plot, 0, 40)
shot('1-straight')


def at(x, y):
    return plot._px(x, y).toPoint()


def drag(a, b, steps=6, let=True):
    QTest.mousePress(plot, L, NO, a)
    for k in range(1, steps + 1):
        QTest.mouseMove(plot, a + (b - a) * k / steps); pump(.03)
    if let:
        QTest.mouseRelease(plot, L, NO, b)


drag(at(.25, .25), at(.22, .34))
up = full()
check('a point pulled up makes the picture brighter', up.mean() > base.mean() + .005, f'{base.mean():.4f} -> {up.mean():.4f}')
c = w.ui_vals['curve']
check('it sits where the pointer let go', c and abs(c['rgb'][1][0] - .22) < .01 and abs(c['rgb'][1][1] - .34) < .01, str(c))
check('one drag is one step back', len(w._undo) == 1, str(len(w._undo)))
drag(at(.75, .82), at(.75, .9))
shot('2-bent')
check('the number under the plot', any(ch.isdigit() for ch in box.read.text()), box.read.text())
QTest.mouseDClick(plot, L, NO, at(.75, .9))
check('double-click takes a point away', len(plot.pts) == 3, str(plot.pts))
drag(at(.22, .34), at(.22, .34) + QPoint(0, 400))
check('thrown out of the plot: gone, straight again', w.ui_vals['curve'] is None and np.abs(full() - base).max() < 1e-6)
QTest.mouseClick(plot, R, NO, at(0, 0))
check('the ends stay', len(plot.pts) == 2)
plot.setFocus()
QTest.keyClick(plot, Qt.Key.Key_Plus)
for _ in range(3):
    QTest.keyClick(plot, Qt.Key.Key_Up, Qt.KeyboardModifier.ShiftModifier)
check('the keys add and move a point', len(plot.pts) == 3 and abs(plot.pts[1][1] - .5 - 30 / 255) < .003, str(plot.pts))
QTest.keyClick(plot, Qt.Key.Key_Delete)
check('Delete removes it', len(plot.pts) == 2)
# one channel
box.ch.button(3).click()
drag(at(.3, .3), at(.3, .42))
blue = full()
check('the blue curve changes blue alone', np.abs(blue[..., :2] - base[..., :2]).max() < 1e-6 and blue[..., 2].mean() > base[..., 2].mean() + .003)
check('a dot on the channel, the button to undo it is on', '•' in box.ch.button(3).text() and box.b_reset.isEnabled())
shot('3-blue')
box.b_reset.click()
check('Straight again', w.ui_vals['curve'] is None and '•' not in box.ch.button(3).text())
box.ch.button(0).click()
if box.part:
    if box.part.button(2).isVisible():
        sky = getattr(w.preview.prev._core, 'S', None) if hasattr(w.preview.prev, '_core') else None
        box.part.button(1).click()
        drag(at(.3, .3), at(.3, .45))
        s = full()
        diff = np.abs(s - base).max(-1)
        h = len(diff)
        check('the sky curve moves the sky, not the bottom of the land', diff[:h // 4].mean() > .01 and diff[-h // 40:].mean() < .004,
              f'{diff[:h // 4].mean():.4f} {diff[-h // 40:].mean():.4f}')
        shot('4-sky')
        box.part.button(2).click()
        check('the land has its own curve and its own histogram', plot.pts == curves.LINE and not np.array_equal(box.hists['curve_sky'], box.hists['curve_land']))
        box.part.button(1).click(); box.b_reset.click(); box.part.button(0).click()
# stored, undone, recipe
drag(at(.25, .25), at(.22, .34))
keep = full()
w._commit_finish()
stage = w._finish_stage()
saved = Project(root).data['pipeline'][Project(root).index_of(stage)]['params']
check('the project keeps the curve', saved.get('curve') == w.ui_vals['curve'], str(saved.get('curve')))
w.save_recipe('curve')
w._defaults(); pump(.2)
check('defaults make it straight', not curves.clean(w.ui_vals.get('curve')) and len(plot.pts) == 2)
w.apply_recipe('curve')
check('a recipe brings it back', w.ui_vals.get('curve') == saved['curve'] and len(plot.pts) == 3)
w.undo(); w.undo(); pump(.2)
check('undo: as it was', np.abs(full() - keep).max() < 1e-6 and w.ui_vals['curve'] == saved['curve'])
box.b_reset.click()

# the picker
fin = full()
for k in ('temp', 'tint_gm'):
    rows[k].set_value(0., emit=True)
fin = full()
raw = w.preview.prev.tap['raw']
lum = raw.max(-1)
ok = np.argwhere((lum > .06) & (lum < .6))
y, x = ok[len(ok) // 2]
scroll.ensureWidgetVisible(pick)
pick.click()
check('the picker waits for a click', w.viewer.pick and pick.isChecked())
shot('5-pick')
QTest.keyClick(w.viewer, Qt.Key.Key_Escape)
check('Esc leaves it', not w.viewer.pick and not pick.isChecked())
pick.click()
r, _ = w.viewer._geom()
pos = QPointF(r.left() + (x + .5) / raw.shape[1] * r.width(), r.top() + (y + .5) / raw.shape[0] * r.height()).toPoint()
n = len(w._undo)
QTest.mousePress(w.viewer, L, NO, pos); QTest.mouseRelease(w.viewer, L, NO, pos)
after = full()


def cast(a):
    m = np.median(a[max(0, y - 5):y + 6, max(0, x - 5):x + 6].reshape(-1, 3), 0)
    return float(np.ptp(m) / m.mean())


moved = (w.ui_vals['temp'], w.ui_vals['tint_gm'])
check('the point is grey now, or the page says the sliders end there', cast(after) < max(.03, .25 * cast(fin)) or max(map(abs, moved)) > .999,
      f'{cast(fin):.3f} -> {cast(after):.3f}, {moved}')
check('one step back', len(w._undo) == n + 1, f'{n} {len(w._undo)}')
shot('6-picked')
w.undo()
check('undo of the picker', abs(w.ui_vals['temp']) < 1e-9 and abs(w.ui_vals['tint_gm']) < 1e-9)
# the two new sliders
if land:
    for k in ('shadows', 'whites'):
        rows[k].set_value(.6, emit=True)
        a = full()
        check(f'slider {k}: brighter', a.mean() > fin.mean() + 1e-4, f'{fin.mean():.4f} {a.mean():.4f}')
        rows[k].set_value(0., emit=True)
# two ways of looking, one at a time; neither changes the picture
full()                                      # the undo above draws once more
now = w.viewer.after.copy()
w.b_blotch.click(); pump(.3)
check("'Soi loang' shows its view", w.viewer.show_blotch and w.viewer._blotch_img is not None and w.viewer.after == now)
shot('7-blotches')
w.b_clip.click(); pump(.2)
check("'Báo cháy' takes over from it", w.viewer.show_clip and not w.viewer.show_blotch and not w.b_blotch.isChecked())
w.b_clip.click(); pump(.1)
check('and the picture is back', not w.viewer.show_clip and not w.viewer.show_blotch and w.viewer.after == now)
print('FAILED: ' + '; '.join(bad) if bad else 'ALL OK', flush=True)
if real:
    pump(10)
w._stop_preview()
os._exit(bool(bad))
