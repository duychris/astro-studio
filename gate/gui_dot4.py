"""Check of the crop frame: python -s gate/gui_dot4.py <copy of a finished project> [folder for pictures] [vi|en]
WRITES into that project: give it a copy. The project is only opened and its last steps run in this process."""
import os, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding='utf-8')
os.environ['ASTRO_LANG'] = 'en' if 'en' in sys.argv else 'vi'
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
import cv2
import numpy as np
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QPushButton
from astrostudio import stages
from astrostudio.gui import app as A, theme
from astrostudio.imageio import read_tif16, to_u16
from astrostudio.project import Project

root = Path(sys.argv[1]).resolve()
assert 'pictures' not in root.as_posix().lower(), 'give a copy, not the project itself'
shots = Path(sys.argv[2]) if len(sys.argv) > 2 else None
bad, runs = [], []


def check(what, ok, detail=''):
    print('ok  ' if ok else 'FAIL', what, '' if ok else detail, flush=True)
    if not ok:
        bad.append(what)


class Q:
    def __init__(self, *_): pass
    def value(self, k, d=None, **_): return d
    def setValue(self, *_): pass


A.QSettings, A.remember_project, A.recent_projects = Q, lambda *_: None, lambda: []
A.MainWindow.start_run = lambda self, *a, **k: (self._commit_finish(), runs.append(a))
app = QApplication(sys.argv[:1]); theme.apply(app)
w = A.MainWindow(); w.resize(1100, 680); w.show()


def pump(sec, until=lambda: False):
    end = time.time() + sec
    while time.time() < end and not until():
        app.processEvents(); time.sleep(.01)


def drag(a, b):
    v = w.viewer
    QTest.mousePress(v, Qt.MouseButton.LeftButton, pos=a.toPoint())
    for k in (.3, .7, 1.):
        QTest.mouseMove(v, (a + (b - a) * k).toPoint()); app.processEvents()
    QTest.mouseRelease(v, Qt.MouseButton.LeftButton, pos=b.toPoint()); app.processEvents()


def shot(name):
    if shots:
        shots.mkdir(parents=True, exist_ok=True); w.grab().save(str(shots / f'{name}.png'))


def export_params():
    p = Project(root); return p.data['pipeline'][p.index_of('export')].get('params', {})


p = Project(root)
p.data['pipeline'][p.index_of('export')].setdefault('params', {}).pop('crop', None); p.save()
w.open_project(str(root)); w.rail.select(5)
pump(40, lambda: getattr(w, '_last_final', None) is not None)
pump(4)                                   # the quick picture comes first, the fine one after it
v = w.viewer
full = v.after.width(), v.after.height()
check('the page has a Crop button', w.b_crop.isVisible() and w.b_crop.isEnabled())
w.start_crop(); pump(.1)
check('crop tools take the place of the others', w.crop_bar.isVisible() and not w.b_split.isVisible() and not w.b_crop.isVisible())
cut_off = [b.text() for b in w.crop_bar.findChildren(QPushButton) if b.width() < b.sizeHint().width()]
check('no crop button is cut off in the small window', not cut_off, str(cut_off))
blue = [b.text() for b in w.findChildren(QPushButton) if b.isVisible() and b.objectName() == 'primary']
check('one blue button', len(blue) == 1, str(blue))
c = v._crop_px()
drag(c.topLeft(), c.topLeft() + QPointF(c.width() * .25, c.height() * .2))
check('dragging a corner', abs(v.crop.left() - .25) < .01 and abs(v.crop.top() - .2) < .02 and v.crop.right() > .999, str(v.crop))
c = v._crop_px(); drag(c.center(), c.center() - QPointF(c.width() * .1, 0))
check('dragging the middle moves it', abs(v.crop.width() - .75) < .01 and v.crop.left() < .2, str(v.crop))
w.c_ratio.setCurrentIndex(w.c_ratio.findText('1:1'))
px = lambda: v.crop.width() * full[0] / (v.crop.height() * full[1])
check('1:1 is square in pixels', abs(px() - 1) < .01, str(px()))
for h in v.HANDLES:                       # every handle, far past the edges: the shape and the picture's limits hold
    v.set_crop(QRectF(.3, .3, .3, .3)); v.set_crop_ratio(1.5)
    for d in (QPointF(-9, -9), QPointF(9, 9), QPointF(-9, 9), QPointF(9, -9)):
        v._drag_crop(h, QRectF(v.crop), d)
        k = v.crop
        ok = abs(px() - 1.5) < .01 and k.left() > -1e-6 and k.top() > -1e-6 and k.right() < 1 + 1e-6 and k.bottom() < 1 + 1e-6 and k.width() > .01
        if not ok:
            check(f'handle {h} {d}', False, str(k))
w.c_ratio.setCurrentIndex(0); v.set_crop(QRectF(.1, .2, .5, .6)); shot('cat')
QTest.keyClick(v, Qt.Key.Key_Escape)
check('Esc leaves everything as it was', w.crop_cut is None and (v.after.width(), v.after.height()) == full and not w._undo)
w.start_crop(); v.set_crop(QRectF(.1, .2, .5, .6)); QTest.keyClick(v, Qt.Key.Key_Return); pump(.1)
check('Enter crops the preview', w.crop_cut == [.1, .2, .4, .2] and abs(v.after.width() / full[0] - .5) < .01, f'{w.crop_cut} {v.after.width()}')
check('nothing is asked of a run', not runs); shot('da_cat')
w.undo()
check('undo', w.crop_cut is None and (v.after.width(), v.after.height()) == full, f'{w.crop_cut} {v.after.width()} {full}')
w.redo(); pump(1)
check('redo', w.crop_cut == [.1, .2, .4, .2])
w.rail.select(6); pump(.3)
check('kept in the project as a parameter of export', export_params().get('crop') == [.1, .2, .4, .2])
w.rail.select(5); pump(1)
check('back on the page it is still there', w.crop_cut == [.1, .2, .4, .2] and abs(v.after.width() / v.after.height() - full[0] * .5 / (full[1] * .6)) < .02, f'{w.crop_cut} {v.after and v.after.width()} {full}')
w.start_crop(); w._crop_whole(); w.end_crop(True); w._commit_finish()
check('whole picture = no parameter at all', 'crop' not in export_params())
w.start_crop(); v.set_crop(QRectF(.1, .2, .5, .6)); w.apply_finish()
check('Save and export takes the frame on screen', runs and export_params().get('crop') == [.1, .2, .4, .2])
w._finish_ready({}, ('x',))
check('no picture to work on: Crop is off', not w.b_crop.isEnabled())
w.close()

# the export step itself: from a small picture, so that every pixel can be compared
tmp = root / 'cache' / 'dot4'; tmp.mkdir(exist_ok=True)
a = np.random.default_rng(1).integers(0, 65535, (300, 501, 3)).astype(np.uint16)
cv2.imwrite(str(tmp / 'a.tif'), a[..., ::-1])
ctx = stages.Context(root=root, work=tmp, tools={}, siril=None, log=lambda *_: None)
art = {'image': str(tmp / 'a.tif')}
out = stages.REGISTRY['export'](ctx, {'name': 'x', 'dir': str(tmp / 'cắt'), 'crop': [.1, .2, .4, .2]}, art)['outputs']
t = to_u16(read_tif16(out[0])) if out[0].isascii() else cv2.imdecode(np.fromfile(out[0], np.uint8), cv2.IMREAD_UNCHANGED)[..., ::-1]
check('TIF holds exactly the pixels in the frame', np.array_equal(t, a[60:240, 50:301]), str(t.shape))
j = cv2.imdecode(np.fromfile(out[1], np.uint8), cv2.IMREAD_COLOR)
check('JPG has the same size', j.shape[:2] == (180, 251), str(j.shape))
plain = stages.REGISTRY['export'](ctx, {'name': 'y', 'dir': str(tmp / 'o')}, art)['outputs']
check('without a frame the TIF holds the same pixels', np.array_equal(read_tif16(plain[0]), read_tif16(tmp / 'a.tif')))
import shutil
shutil.rmtree(tmp)
print('FAILED: ' + '; '.join(bad) if bad else 'all ok')
sys.exit(bool(bad))
