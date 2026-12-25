"""The photos behind a panorama on the framing page: sharp preview, which photo lies there, keep / drop, soft photos, horizon points.
Works on a stand-in: the aligned photos are linked, everything else is copied, so the project itself is only read.
  python -s gate/gui_photos.py <vi|en> <pano project, aligned> <new folder> <view|paint|skip|level|soft|export> [small]"""
import json
import os
import shutil
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ['ASTRO_LANG'] = sys.argv[1]
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PyQt6.QtCore import QPoint, QPointF, Qt  # noqa: E402
from PyQt6.QtGui import QMouseEvent  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402
from astrostudio import panophotos, panoview  # noqa: E402
from astrostudio.gui import app as A, theme  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')
src, out, part = Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
out.mkdir(parents=True)
root = out / 'copy'
fold = next(src.glob('cache/*pano_align'))
for f in (src / 'cache' if part == 'export' else fold).rglob('*'):
    if f.is_file() and f.name != 'sharp.json':
        to = root / f.relative_to(src)
        to.parent.mkdir(parents=True, exist_ok=True)
        os.link(f, to) if f.stat().st_size > 2e6 else shutil.copy(f, to)
text = (src / 'project.json').read_text(encoding='utf-8')
(root / 'project.json').write_text(text.replace(json.dumps(str(src))[1:-1], json.dumps(str(root))[1:-1]), encoding='utf-8')
mine = root / 'cache' / fold.name
A.QSettings = lambda *_: type('Q', (), {'value': lambda s, k, d=None, **_: d, 'setValue': lambda *_: None})()
A.remember_project = lambda *_: None
app = QApplication(sys.argv[:1])
theme.FONT = 'Segoe UI'
theme.apply(app)
bad = []
L, NO = Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier


def pump(sec, until=lambda: False):
    t = time.time()
    while time.time() - t < sec and not until():
        app.processEvents(); time.sleep(0.01)
    return time.time() - t


def check(what, ok, note=''):
    print('ok  ' if ok else 'FAIL', what, note, flush=True)
    if not ok:
        bad.append(what)


def shot(name):
    pump(.3)
    w.grab().save(str(out / f'{name}.png'))


def px(x, y):
    r, _ = w.viewer._geom()
    return QPoint(round(r.left() + x * r.width()), round(r.top() + y * r.height()))


def click(x, y):
    QTest.mouseClick(w.viewer, L, NO, px(x, y)); pump(.25)


def drag(a, b, button=L):
    p, q = px(*a), px(*b)
    QTest.mousePress(w.viewer, button, NO, p)
    for k in range(1, 9):
        m = QPointF(p + (q - p) * k / 8)
        app.sendEvent(w.viewer, QMouseEvent(QMouseEvent.Type.MouseMove, m, w.viewer.mapToGlobal(m), Qt.MouseButton.NoButton, button, NO))
    QTest.mouseRelease(w.viewer, button, NO, q); pump(.2)


def settled(sec=40):
    """seconds until the picture from the photos is there"""
    pump(.5)
    return pump(sec, lambda: w._ready and not w._asked and not w._detail_timer.isActive() and not w._framing_timer.isActive())


def pixels(img):
    img = img.convertToFormat(img.Format.Format_RGB888)
    return np.frombuffer(img.constBits().asarray(img.sizeInBytes()), np.uint8).reshape(img.height(), -1)[:, :img.width() * 3].reshape(img.height(), img.width(), 3).astype(float)


if part == 'soft':                                       # one photo a little out of focus, in the copy only
    d = json.loads((mine / 'align.json').read_text(encoding='utf-8'))
    ill = next(f for f in d['frames'][len(d['frames']) // 2:] if f.get('sol'))
    f = mine / 'frames' / ill['file']
    a = np.load(f)
    f.unlink()
    np.save(f, cv2.GaussianBlur(a.astype(np.float32), (0, 0), 3).astype(a.dtype))
import fake_points  # noqa: E402
fake_points.install()                                    # the same answers on every computer
w = A.MainWindow(); w.resize(*((1100, 680) if 'small' in sys.argv else (1440, 900))); w.show()
before = {f: f.stat().st_mtime_ns for f in src.rglob('*') if f.is_file()}
w.open_project(str(root)); w.rail.select(2)
pump(20, lambda: w._pv is not None)
w._set_framing({}); w._framing_changed(); pump(1)
w._fr_undo, w._fr_redo, w._fr_now = [], [], w._framing()
pump(30, lambda: w._ready)
check('the photos are found', w._ready)
kept = (root / 'project.json').read_bytes()

if part == 'view':
    settled()
    check('as a whole the quick picture is enough', w._detail is None)
    shot('1-whole')
    w.view_actual(); took = settled()
    check('one pixel of the panorama for one on screen', abs(w.viewer._geom()[1] * w.viewer.unit - 1) < 1e-3, f'{w.viewer._geom()[1] * w.viewer.unit:.3f}')
    check('drawn from the photos', w.viewer.detail is not None, f'{took:.1f} s')
    if w._detail:
        rgb = w._detail[3].astype(float)
        small = panoview.quick(w._pano_align[1].cg, w._pano_align[1].picture, w._detail[1], 1200, level=False).astype(float)
        off = np.median(abs(cv2.resize(rgb, small.shape[1::-1], interpolation=cv2.INTER_AREA) - small)[rgb.shape[0] and small.max(-1) > 0])
        check('same light as the quick picture', off < 6, f'{off:.1f} of 255')
        lum = lambda x: cv2.Laplacian(x.mean(-1), cv2.CV_64F).std()
        up = cv2.resize(small, rgb.shape[1::-1], interpolation=cv2.INTER_CUBIC)
        check('and more detail than it', lum(rgb) > 1.5 * lum(up), f'{lum(rgb):.2f} : {lum(up):.2f}')
    shot('2-actual')
    was = w._detail[0]
    drag((.5, .5), (.51, .5), Qt.MouseButton.MiddleButton)
    w.viewer.offset += QPointF(300, 0); w.viewer.update(); settled()
    check('moving on draws the new part', w._detail and w._detail[0] != was)
    w.viewer.fit(); settled()
    check('whole again: the quick picture', w._detail is None and w.viewer.detail is None)
    w.w_match.click(); took = settled(60)
    check('matched brightness shows at once, without a build', w.viewer.detail is not None and w._detail[1].W <= w.viewer.width() * 1.2, f'{took:.1f} s')
    shot('3-matched')
    check('nothing is saved by looking', (root / 'project.json').read_bytes() == kept)

if part == 'paint':
    click(.5, .6)
    check('a click names a photo', w._card is not None and w.k_card.isVisible(), w.k_text.fullText())
    shot('1-card')
    n0 = w._card['name']
    if len(w._card['found']) > 1:
        w.k_next.click(); pump(.3)
        check('the next one at the same place', w._card['name'] != n0, w._card['name'])
        w.k_prev.click(); pump(.3)
    check('its line in the table is picked', w.q_table.currentRow() == w._pano_names.index(n0))
    pose = w._framing()
    w.k_open.click(); pump(20, lambda: w._photo is not None)
    check('the photo opens', w._photo == n0)
    x, y = w.viewer.spot
    shot('2-photo')
    w.k_size.setValue(150)
    drag((x - .04, y), (x + .04, y))
    m = w._painted_marks()
    check('red where it was painted', m is not None and (m[..., 2] > 127).any() and not (m[..., 0] > 127).any(), f'{(m[..., 2] > 127).mean():.4f} of the photo' if m is not None else '')
    w.k_mode.button(1).click()
    drag((.2, .2), (.3, .2))
    m = w._painted_marks()
    check('blue for keep', (m[..., 0] > 127).any())
    shot('3-painted')
    w.viewer.setFocus()
    point = w.k_point
    seen = lambda a: np.rot90(a, w._turned_by)            # the marks lie as the sensor did, the photo is shown upright
    keep0 = seen(w._painted_marks())
    point.tap.click()
    for i, ch, other, name in ((0, 2, 0, 'drop'), (1, 0, 2, 'keep')):
        w.k_mode.button(i).click()
        click(.7, .8); pump(20, lambda: not point.busy)
        a = seen(w._painted_marks())
        y, x = int(.8 * a.shape[0]), int(.7 * a.shape[1])
        check(f'one press marks the whole thing: {name}', a[y, x, ch] > 127 and a[y, x, other] < 127 and point.more.isEnabled(), a[y, x])
        shot(f'3-pointed-{name}')
        w.undo() if name == 'drop' else w.k_mode.button(2).click()
    click(.7, .8); pump(20, lambda: not point.busy)
    a = seen(w._painted_marks())
    check('and the eraser wipes it', a[y, x].max() < 127 and (abs(a.astype(int) - keep0) > 30).mean() < .002, a[y, x])
    point.tap.click()
    m = w._painted_marks()
    QTest.keyClick(w.viewer, Qt.Key.Key_Return); pump(.5)
    p = w._framing()
    check('kept with the framing', list(p.get('masks', {})) == [n0] and (root / p['masks'][n0]).is_file(), p.get('masks'))
    took = settled(60)
    check('the panorama shows it', w.viewer.detail is not None, f'{took:.1f} s')
    drop, keep = np.moveaxis(panophotos.read_marks(root, p['masks'])[n0], -1, 0)
    f = w._photos.photos.by[n0]
    xy = w._card['found'][0][1:]
    h, wd = drop.shape
    check('the mark lies on the clicked place of the photo', drop[int(xy[1] * h), int(xy[0] * wd)] > .9)
    shot('4-back')
    w.k_open.click(); pump(20, lambda: w._photo is not None)
    m2 = w._painted_marks()
    check('opened again, the marks are there', m2 is not None and (abs(m2.astype(int) - m) > 8).mean() < .002, f'{(abs(m2.astype(int) - m) > 8).mean():.5f}')
    QTest.keyClick(w.viewer, Qt.Key.Key_Escape); pump(.4)
    check('Esc changes nothing', w._framing() == p)

if part == 'skip':
    click(.5, .6)
    n0, pose = w._card['name'], w._framing()
    f = w._photos.photos.by[n0]
    a = np.zeros((f.h, f.w, 3), np.uint8); a[: f.h // 2, :, 2] = 255
    cv2.imencode('.png', a)[1].tofile(str(root / 'marks_x_0123456789.png'))
    w._masks = {n0: 'marks_x_0123456789.png'}; w._note_step(); w._fr_settle.stop()
    p = w._framing()
    w.k_skip.click(); pump(.4)
    check('left out', w._framing().get('skip') == [n0])
    settled(60)
    shot('5-skipped')
    w.undo(); pump(.4)
    check('undo brings it back', 'skip' not in w._framing() and 'masks' in w._framing())
    w.undo(); pump(.4)
    check('one more undo takes the marks', 'masks' not in w._framing() and w._framing() == pose, w._framing())
    w.redo(); pump(.4)
    check('redo', w._framing() == p)
    drag((.5, .5), (.6, .5))
    check('a drag still turns the scene', w._framing().get('az') is not None)
    w.w_reset.click(); pump(.4)
    check('the reset of the view keeps the marks', w._framing().get('masks') == p['masks'] and 'az' not in w._framing())
    check('not saved before the build', (root / 'project.json').read_bytes() == kept)

if part == 'level':
    a0 = w._az0()
    w._set_framing({'proj': 'mercator', 'frame': 'all'}); w._framing_changed(); pump(.5)
    flat = w._pv
    true = [panoview.ray(flat, x, .8) for x in np.linspace(.2, .8, 5)]           # these lie level now
    w._put(roll=4., pitch=3.); w._framing_changed(); pump(.5)
    now = w._pv
    at = [(float(x[0]) / now.W, float(y[0]) / now.H) for x, y in (now.pixels(d[None]) for d in true)]
    QTest.keyClick(w, Qt.Key.Key_G); pump(.3)
    if w.viewer.line is None:
        w.w_horizon.click(); pump(.3)
    check('the tool is on', w.viewer.line is not None and w.k_level.isVisible())
    for q in at:
        click(*q)
    click(.5, .3); click(.5, .3)
    check('a second click takes a point away', len(w.viewer.line) == 5, len(w.viewer.line))
    shot('1-points')
    QTest.keyClick(w.viewer, Qt.Key.Key_Return); pump(.6)
    up = panoview._turn(w._pv.az, w._val('roll'), w._val('pitch'))[2]
    lift = [np.degrees(np.arcsin(d @ up)) for d in true]
    check('the points lie level', np.ptp(lift) < .4, f'{np.ptp(lift):.2f} deg, roll {w._val("roll"):.2f} pitch {w._val("pitch"):.2f}')
    shot('2-level')
    w.undo(); pump(.4)
    check('one undo', abs(w._val('roll') - 4) < .01 and abs(w._val('pitch') - 3) < .01, f'{w._val("roll"):.2f} {w._val("pitch"):.2f}')
    w.w_horizon.click(); pump(.3)
    click(.3, .6)
    QTest.keyClick(w.viewer, Qt.Key.Key_Escape); pump(.4)
    check('Esc leaves without a change', w.viewer.line is None and abs(w._val('roll') - 4) < .01 and not w.photo_bar.isVisible())

if part == 'soft':
    pump(55, lambda: w._sizes)
    name = ill['name']
    soft = [n for n, s in w._sizes.items() if s.get('soft')]
    check('only the soft photo is named', soft == [name], f'{soft} {w._sizes.get(name)}')
    check('it is said in words', Path(name).stem in w.q_note.text())
    w.q_table.selectRow(w._pano_names.index(name)); pump(.5)
    check('its line opens the card', w._card and w._card['name'] == name, w.k_text.fullText())
    w.q_table.scrollToItem(w.q_table.item(w._pano_names.index(name), 0))
    shot('1-table')
    check('kept for next time', (mine / 'sharp.json').is_file())
if part == 'export':
    w.rail.select(6); pump(.5)
    check('layers are offered', w.e_layer_box.isVisible() and not w._export_layers())
    was = w.e_est.text()
    shot('1-page')
    for cb in w.e_layers.values():
        cb.click()
    pump(.3)
    check('the estimate counts them', w.e_est.text() != was, f'{was} -> {w.e_est.text()}')
    shot('2-ticked')
    w.start_run = lambda *a, **k: None                    # only what would be asked for
    w._export()
    par = w.proj.data['pipeline'][w.proj.index_of('export')]['params']
    check('asked for', par.get('layers') == ['parts', 'photos', 'clear'], par)
    for cb in w.e_layers.values():
        cb.click()
    w._export()
    check('nothing ticked: as before', 'layers' not in w.proj.data['pipeline'][w.proj.index_of('export')]['params'])
    check('photos are told as one line', w._told(['a/x.jpg', 'a/x_layers/1.tif', 'a/x_layers/2.tif'])[-1].startswith('x_layers: 2'))
w.close(); pump(.3)
check('the thread is gone', w._photos is None)
check('the project itself was not touched', before == {f: f.stat().st_mtime_ns for f in src.rglob('*') if f.is_file()} and (src / 'project.json').read_text(encoding='utf-8') == text)
print('FAILED: ' + ', '.join(bad) if bad else 'ALL OK')
sys.exit(bool(bad))
