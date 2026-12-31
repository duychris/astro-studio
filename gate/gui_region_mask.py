"""Offscreen check of a region of the landscape ('mw_layers'): shown in red, painted on, its soft edge made anew after every stroke.
Usage (from the repo root), on a COPY of a project run up to 'starnet':  python gate/gui_region_mask.py <project> <out dir>"""
import json
import os
import sys
import time
from pathlib import Path
os.environ['ASTRO_LANG'] = 'vi'
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding='utf-8')
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PyQt6.QtCore import QEventLoop, QPointF, QSettings, Qt  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402
from astrostudio import mwlayers  # noqa: E402
from astrostudio.gui import app as A  # noqa: E402
from astrostudio.gui import theme  # noqa: E402

proj, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
saved = {k: QSettings('AstroStudio', 'AstroStudio').value(k) for k in ('import_mode', 'recent')}
app = QApplication(sys.argv[:1])
theme.apply(app)
w = A.MainWindow()
w.resize(1440, 900)
w.show()
fails = []


def check(name, ok, info=''):
    print(('PASS ' if ok else 'FAIL ') + name, info)
    if not ok:
        fails.append(name)


def pump(sec, until=lambda: False):
    t = time.time()
    while time.time() - t < sec and not until():
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 50)
        time.sleep(0.01)


def settled():
    """the picture on screen belongs to the values of now"""
    want = {**w.ui_vals, **({'_whole': True} if w._area else {})}
    pump(.3)
    pump(40, lambda: not w._debounce.isActive() and w.preview.drawn == want and w._last_view == ('final' if w._area else w._land_view()))
    pump(.2)
    return w._last_final.copy()


def shot(name):
    pump(.3)
    w.grab().save(str(out / f'{name}.png'))


def open_brush():
    q.b_mask.click()
    pump(40, lambda: w._area is not None and w._area.open)
    pump(.2)


def stroke(*path, erase):
    """drag the mouse over the picture. path: points as fractions of it"""
    w.a_mode.button(1 if erase else 0).click()
    v = w.viewer
    r, _ = v._geom()
    at = [(r.topLeft() + QPointF(x * r.width(), y * r.height())).toPoint() for x, y in path]
    QTest.mousePress(v, Qt.MouseButton.LeftButton, pos=at[0])
    for a, b in zip(at, at[1:]):
        for k in range(1, 9):
            QTest.mouseMove(v, a + (b - a) * k / 8)
    t = time.time()
    QTest.mouseRelease(v, Qt.MouseButton.LeftButton, pos=at[-1])
    return time.time() - t


red = lambda a: float(np.mean(a[..., 0] - a[..., 1:].max(2)))  # noqa: E731
try:
    w.open_project(str(proj))
    w.rail.select(5)
    pump(90, lambda: w.v_caption.text().startswith('Xem trước'))
    q, prev = w.land['mw_layers'], w.preview.prev
    start = w._finish_params()
    q.view.button(1).click()
    plain = settled()
    if prev.can_see and not w.ui_vals['mw_seen']:
        old = prev.region('mw', w.ui_vals)[0].copy()
        check('an older project offers the closer region, and keeps its own until asked', q.b_seen.isVisible() and 'mw_seen' not in start)
        q.solo.click()
        settled()
        shot('1_cu')
        q.b_seen.click()
        settled()
        new = prev.region('mw', w.ui_vals)[0]
        check('the closer region is smaller, and still one of the sky', .1 < new.sum() / old.sum() < .9 and not q.b_seen.isVisible(), f'{new.sum() / old.sum():.2f} of the old one')
        q.solo.click()
    seen = settled()
    q.solo.click()
    shown = settled()
    shot('2_moi')
    rest = np.abs(shown - seen)[prev._crop(mwlayers.region(mwlayers.masked(prev._core, w.ui_vals), 'mw')) < 1e-4].max()
    check('the chosen region is shown in red, the rest as it is', red(shown) > red(seen) + .02 and rest < 1e-4, f'{red(seen):.3f} -> {red(shown):.3f}, elsewhere {255 * rest:.3f}/255')
    for i in (0, 4, 5):
        if not q.view.button(i).isHidden():
            q.view.button(i).click()
            settled()
            check(f'{A.REGION_VIEWS[i][0]}: nothing to edit here', not q.b_mask.isVisible() and q.mask_note.isVisible() == (i > 0))
    q.view.button(1).click()
    settled()

    open_brush()
    m0 = w.viewer.land_mask()
    h, wd = m0.shape
    check('the brush opens on the region', w.area_bar.isVisible() and np.abs(m0 / 255. - w._area.app).max() < .02 and not any(b.isVisible() for b in w.a_point.buttons))
    ys, xs = np.nonzero(m0 > 250)
    cy, cx = np.median(ys) / h, np.median(xs) / wd
    w.a_size.setValue(70)
    took = stroke((cx - .05, cy), (cx + .05, cy), erase=True)
    m1 = w.viewer.land_mask()
    iy, ix = int(cy * h), int(cx * wd)
    shot('3_tay')
    free = cv2.erode((w._area.sky > .995).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0       # a branch before the sky has its own edge, and a sharp one
    band = np.s_[max(0, iy - h // 5):iy + h // 5, max(0, ix - wd // 12):ix + wd // 12]
    edge = np.abs(np.diff(m1.astype(int) - m0, axis=0, append=0))[band][free[band]]
    check('what is wiped off is gone', m1[iy, ix] < 6, int(m1[iy, ix]))
    check('its edge is soft, made by the app', edge.max() < 255 / 6 and ((m1 > 20) & (m1 < 235) & (m0 > 250)).sum() > 500, f'steepest step {edge.max()} of 255, {took * 1000:.0f} ms')
    w.viewer.land_undo()
    check('undo gives the region back', np.array_equal(w.viewer.land_mask(), m0) and w._area.paint is w._area.none)
    stroke((cx - .05, cy), (cx + .05, cy), erase=True)
    check('the same stroke gives the same again', np.abs(w.viewer.land_mask().astype(int) - m1).max() <= 1)
    for _ in range(3):
        stroke((cx - .05, cy), (cx + .05, cy), erase=True)
    again = w.viewer.land_mask()
    check('wiping over it again does not wear the edge away', np.abs(again.astype(int) - m1).mean() < 1.5, f'{np.abs(again.astype(int) - m1).mean():.2f}')
    sky = (w._area.sky > .99) & (m0 < 3)                             # painted on, where the app saw none
    at = np.argwhere(np.lib.stride_tricks.sliding_window_view(sky[::8, ::8], (12, 12)).all((2, 3)))
    py, px = at[len(at) // 2] * 8 + 48
    stroke((px / wd, py / h), (px / wd + .02, py / h), erase=False)
    m2 = w.viewer.land_mask()
    check('what is painted on is in, with a soft edge', m2[py, px] > 250 and ((m2 > 20) & (m2 < 235) & sky).sum() > 300, int(m2[py, px]))
    check('the land is never in it', (m2[w._area.sky < .01] < 3).all())
    shot('4_to_them')
    paint = w._area.paint.copy()
    QTest.keyClick(w.viewer, Qt.Key.Key_Return)
    pump(.2)
    after = settled()
    name = w.ui_vals['mask_mw']
    check('Enter keeps it, in a file of the project', w._area is None and name and (proj / name).is_file() and w._finish_params().get('mask_mw') == name, name)
    shot('5_xong')
    mine = prev._crop(mwlayers.region(mwlayers.masked(prev._core, prev._painted(w.ui_vals)), 'mw'))
    Y, X = (np.array([iy, py]) * mine.shape[0] / h).astype(int), (np.array([ix, px]) * mine.shape[1] / wd).astype(int)
    check('the sliders reach what was painted, not what was wiped', mine[Y[0], X[0]] < .03 and mine[Y[1], X[1]] > .97, np.round(mine[Y, X], 3).tolist())
    check('the page says so', 'đã tô tay' in q.mask_note.text() and q.mask_note.isVisible())

    q.view.button(3).click()                                         # the sky is what the Milky Way leaves
    settled()
    open_brush()
    s = w.viewer.land_mask() / 255.
    check('the sky is the other side of it', np.abs(s + m2 / 255. - 1)[free].max() < .06, f'{np.abs(s + m2 / 255. - 1)[free].max():.3f}')
    shot('6_nen')
    w.a_clear.click()
    check('"Về vùng app tìm" drops all that was painted', w._area.paint is w._area.none and np.array_equal(w.viewer.land_mask(), w._area.base))
    w.undo()
    check('and can be taken back', np.array_equal(w._area.paint, 255 - paint))
    QTest.keyClick(w.viewer, Qt.Key.Key_Escape)
    pump(.2)
    check('Esc keeps nothing new', w._area is None and w.ui_vals['mask_mw'] == name)
    settled()
    w._defaults()
    settled()
    check('"Về mặc định" leaves the region alone', w.ui_vals['mask_mw'] == name)
    w.undo()
    settled()

    q.view.button(2).click()
    settled()
    open_brush()
    check('hydrogen has its own', w._area.name == 'ha')
    stroke((px / wd, py / h), (px / wd + .02, py / h), erase=False)
    QTest.keyClick(w.viewer, Qt.Key.Key_Return)
    settled()
    check('hydrogen: painted on, kept apart from the Milky Way', w.ui_vals['mask_ha'] and w.ui_vals['mask_mw'] == name)
    shot('7_ha')
    for _ in range(12):
        if w._finish_params() == start:
            break
        w.undo()
        pump(.1)
    end = settled()
    check('undo goes all the way back', w._finish_params() == start, json.dumps(w._finish_params())[:200])
    q.view.button(1).click()
    if q.solo.isChecked():
        q.solo.click()
    check('and the picture with it', np.abs(settled() - plain).max() < 1e-6)
    w._stop_preview()
finally:
    for k, v in saved.items():
        QSettings('AstroStudio', 'AstroStudio').setValue(k, v)
print('FAILED ' + '; '.join(fails) if fails else 'ok')
sys.exit(1 if fails else 0)
