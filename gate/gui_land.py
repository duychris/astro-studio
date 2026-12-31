"""Check of 'Giữ tiền cảnh': python -s gate/gui_land.py [folder for pictures] [vi|en]
A made-up set of camera TIFs: tick, paint with the mouse, erase, undo, create, change it on the frame check page. No run is started."""
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ['ASTRO_LANG'] = sys.argv[2] if len(sys.argv) > 2 else 'vi'
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
sys.stdout.reconfigure(encoding='utf-8')
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PyQt6.QtCore import QPoint, Qt  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402
from astrostudio import landai  # noqa: E402
from astrostudio.gui import app as A, theme  # noqa: E402

shots = Path(sys.argv[1]) if len(sys.argv) > 1 else None
fails = []


def check(name, ok, info=''):
    print('PASS' if ok else 'FAIL', name, info if not ok else '')
    if not ok:
        fails.append(name)


A.QSettings = lambda *_: type('Q', (), {'value': lambda s, k, d=None, **_: d, 'setValue': lambda *_: None})()
A.remember_project, A.recent_projects = lambda *_: None, lambda: []
app = QApplication([])
theme.apply(app)
with tempfile.TemporaryDirectory(prefix='gate_', ignore_cleanup_errors=True) as d:
    d = Path(d)
    landai.FOLDER = d / 'models'             # no AI model here, whatever this computer has: the hand paints (gui_models.py has the rest)
    raw = d / 'raw'
    raw.mkdir()
    pic = np.full((400, 600, 3), 40, np.uint8)
    pic[280:] = 6
    files = []
    for i in range(6):
        files.append(str(raw / f'f{i}.jpg'))
        cv2.imwrite(files[-1], pic)
    w = A.MainWindow()
    ran = []
    w.resize(1400, 900)
    w.show()
    w.rail.select(1)
    w._set_import_mode(1, rescan=False)
    group = {'role': 'light', 'exp': 20., 'n': 6, 'focal': 14, 'camera': 'X', 'iso': 1600, 'temp': None, 'folder': str(raw), 'files': files}
    w._look_for_bad = w._look_for_mosaic = lambda *_: None
    w._scan_done({'kind': 'camera', 'groups': [group], 'sessions': [], 'calib': None, 'target': '', 'stacks': [], 'pano': False, 'tif': True})
    app.processEvents()
    b, v = w.i_land, w.viewer
    check('a wide-angle set shows the tick box, off', b.isVisible() and not b.wanted() and not b.tools.isVisible())
    check('not ticked: ready, no brush on the picture', b.ready() and v.land is None)
    w.i_dest.setText(str(d / 'p'))

    def shot(name):
        app.processEvents()
        if shots:
            shots.mkdir(parents=True, exist_ok=True)
            w.grab().save(str(shots / f'land_{name}.png'))

    def drag(points, button=Qt.MouseButton.LeftButton):
        r, _ = v._geom()
        q = [QPoint(int(r.x() + x * r.width()), int(r.y() + y * r.height())) for x, y in points]
        QTest.mousePress(v, button, Qt.KeyboardModifier.NoModifier, q[0])
        for a in q[1:]:
            QTest.mouseMove(v, a)
        QTest.mouseRelease(v, button, Qt.KeyboardModifier.NoModifier, q[-1])
        app.processEvents()

    b.tick.click()
    app.processEvents()
    check('ticked: brush tools and a brush on the picture', b.tools.isVisible() and v.land is not None)
    shot('empty')
    w.b_create.click()
    check('nothing painted: no project is made', not (d / 'p' / 'project.json').exists() and 'Giữ tiền cảnh' in w.i_status.text() or os.environ['ASTRO_LANG'] == 'en')
    for y in (.8, .9, .98):
        drag([(.01, y), (.5, y), (.99, y)])
    s = b.share()
    check('three strokes paint the land', .15 < s < .45, f'{s:.2f}')
    m = b.mask
    check('paint is where the mouse was', m[-10, m.shape[1] // 2] > 200 and m[10, m.shape[1] // 2] == 0)
    w.undo()
    check('undo takes the last stroke back', b.share() < s)
    drag([(.01, .98), (.5, .98), (.99, .98)])
    b.mode.button(1).click()
    drag([(.1, .8), (.3, .8)])
    check('the eraser takes paint away', b.share() < s)
    b.mode.button(0).click()
    drag([(.05, .8), (.35, .8)])
    x0 = v._geom()[0].x()
    drag([(.5, .5), (.6, .5)], Qt.MouseButton.RightButton)
    check('right button moves the picture and paints nothing', v._geom()[0].x() > x0 and abs(b.share() - s) < .02)
    v.fit()
    point = b.pointer
    before, was = b.mask.copy(), len(v.land_steps)
    import fake_points
    fake_points.install(w.models)
    check('a model is there: nothing is painted over by itself', (b.mask == before).all())

    def press(x, y):
        r, _ = v._geom()
        QTest.mouseClick(v, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(int(r.x() + x * r.width()), int(r.y() + y * r.height())))
        t = time.time()
        while time.time() - t < 10 and (point.busy or time.time() - t < .1):
            app.processEvents()
            time.sleep(.005)

    gain = lambda: ((b.mask > 127) & (before <= 127)).mean()
    point.tap.click()
    press(.5, .3)
    g = gain()
    check('one press paints the whole thing there', b.mask[int(.3 * b.mask.shape[0]), b.mask.shape[1] // 2] > 200 and .03 < g < .06, f'{g:.3f}')
    check('smaller and larger can be asked for', point.less.isEnabled() and point.more.isEnabled())
    shot('pointed')
    point.more.click()
    check('larger', gain() > 2 * g and not point.more.isEnabled())
    point.less.click(); point.less.click()
    check('smaller', gain() < g / 3 and not point.less.isEnabled())
    w.undo()
    check('one undo takes it back', (b.mask == before).all() and len(v.land_steps) == was and not point.more.isEnabled())
    b.mode.button(1).click()
    press(.5, .9)
    check('with the eraser the thing is wiped', b.mask[int(.9 * b.mask.shape[0]), b.mask.shape[1] // 2] < 50 and gain() == 0)
    w.undo()
    b.mode.button(0).click()
    if point.tap.isChecked():
        point.tap.click()
    b.b_bright.click()
    shot('painted')
    w.rail.select(0)
    check('another page: the brush is gone', v.land is None)
    w.rail.select(1)
    check('and back with what was painted', v.land is not None and abs(b.share() - s) < .02)
    w.start_run = lambda *a, **k: ran.append(1)
    w.b_create.click()
    app.processEvents()
    del w.start_run
    p = w.proj
    check('project made', p is not None and Path(p.root) == (d / 'p').resolve(), w.i_status.text())
    q = next(x['params'] for x in p.data['pipeline'] if x['stage'] == 'mw_split')
    f = d / 'p' / (q.get('ground') or 'none')
    check('the painted land is in the project folder', q.get('ground', '').startswith('land_') and f.exists(), q)
    check('and is what was painted', f.exists() and np.array_equal(cv2.imdecode(np.fromfile(str(f), np.uint8), 0), b.mask))
    check('no brush once the project is open', v.land is None)
    w.rail.select(2)
    app.processEvents()
    q2 = w.q_land
    check('frame check page: same tick, same land', q2.wanted() and np.array_equal(q2.mask, b.mask) and v.land is not None)
    check('nothing changed: nothing to stack again', not w.q_land_go.isEnabled())
    shot('check')
    q2.b_clear.click()
    app.processEvents()
    check('cleared: cannot be applied', not w.q_land_go.isEnabled())
    w.rail.select(3)
    w.start_run()
    check('ticked and not painted: the run does not start', w.proc is None and w.rail.current == 2)
    w.undo()
    check('undo after coming back does not crash', True)
    q2.tick.click()
    app.processEvents()
    check('tick off: can be applied, no brush', w.q_land_go.isEnabled() and v.land is None)
    w.start_run = lambda *a, **k: ran.append(2)
    w._apply_land()
    q = next(x['params'] for x in w.proj.data['pipeline'] if x['stage'] == 'mw_split')
    check('applied: no land, one run asked for', q['ground'] == '' and ran[-1:] == [2])
    q.clear()
    q.update({'lamps': True, 'flatten': True, 'whole': True, 'colour': files[0]})            # an older project
    w.rail.select(2)
    app.processEvents()
    check('older project: told so, and can be changed', w.q_land_old.isVisible() and w.q_land_go.isEnabled())
    shot('older')
    w._apply_land()
    check('older project changed: no guess left', set(q) == {'ground', 'fringe', 'colour', 'own_band', 'see_through', 'sky_first', 'any_lens', 'plates', 'flatten', 'walls'}, q)
    w.close()
print(f'\n{len(fails)} failed' if fails else '\nall passed')
sys.exit(1 if fails else 0)
