"""Check of the project page: python -s gate/gui_projects.py [<new folder for pictures>]
A made-up library of 30 projects: all are listed, a press marks one and shows its picture without opening it, two presses open it,
and what may be done while something runs. Nothing outside a temporary folder is touched."""
import json, os, sys, tempfile, time, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ['ASTRO_LANG'] = 'vi'
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
import cv2
import numpy as np
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from astrostudio.gui import app as A, common as K, theme

sys.stdout.reconfigure(encoding='utf-8')
bad, store = [], {}


def crash(*a):
    traceback.print_exception(*a); bad.append('an error in the window')


sys.excepthook = crash
Q = type('Q', (), {'value': lambda s, k, d=None, **_: store.get(k, d), 'setValue': lambda s, k, v: store.__setitem__(k, v)})
A.QSettings = K.QSettings = lambda *_: Q()
tmp = Path(tempfile.mkdtemp(prefix='astro_projects_'))
lib = tmp / 'AstroStudio'
K.library = lambda: lib
out = Path(sys.argv[1]) if len(sys.argv) > 1 else None
if out:
    out.mkdir(parents=True, exist_ok=True)


def check(what, ok, more=''):
    print('ok  ' if ok else 'FAIL', what, more)
    if not ok:
        bad.append(what)


def make(root, i, done=True, cache=True):
    (root / 'output').mkdir(parents=True)
    cv2.imencode('.jpg', np.full((90, 120, 3), 40 + 6 * i, np.uint8))[1].tofile(str(root / 'output' / 'final_preview.jpg'))
    if cache:
        (root / 'cache' / '00_load').mkdir(parents=True)
        (root / 'cache' / '00_load' / 'x.bin').write_bytes(b'0' * 2_000_000)
    pl = [{'stage': 'load', 'params': {'file': 'x.fit'}}, {'stage': 'finish', 'params': {}}, {'stage': 'export', 'params': {'name': root.name}}]
    sids = [f'{n:02d}_{s["stage"]}' for n, s in enumerate(pl)]
    (root / 'project.json').write_text(json.dumps({'name': root.name, 'pipeline': pl, 'state': {s: {'status': 'done'} for s in (sids if done else sids[:1])}}), encoding='utf-8')
    t = time.time() - 3600 * i
    os.utime(root / 'project.json', (t, t))
    return root


for i in range(28):
    make(lib / f'du_an_{i:02d}', i, done=i != 1, cache=i != 2)
make(lib / 'dem 3 thang 5' / 'trong thu muc con', 28)
(lib / 'khong_phai_du_an').mkdir(); (lib / 'khong_phai_du_an' / 'a.txt').write_text('x')
(lib / 'hong').mkdir(); (lib / 'hong' / 'project.json').write_text('{ hong', encoding='utf-8')
far = make(tmp / 'noi khac' / 'mo_tu_o_khac', 5)
store['recent'] = [str(far), str(tmp / 'da mat')]

app = QApplication(sys.argv[:1]); theme.apply(app)
w = A.MainWindow(); w.resize(1280, 800); w.show()


def pump(sec, until=lambda: False):
    t = time.time()
    while time.time() - t < sec and not until():
        app.processEvents(); time.sleep(0.01)
    return until()


def shot(n):
    pump(.2)
    if out:
        w.grab().save(str(out / f'{n}.png'))


def rows():
    return {w.recent.item(i).toolTip(): w.recent.item(i).text() for i in range(w.recent.count())}


def press(root, twice=False):
    it = w.recent.at(str(root))
    w.recent.scrollToItem(it); pump(.05)
    at = w.recent.visualItemRect(it).center()
    QTest.mouseClick(w.recent.viewport(), Qt.MouseButton.LeftButton, pos=at)
    if twice:
        QTest.mouseDClick(w.recent.viewport(), Qt.MouseButton.LeftButton, pos=at)
    pump(.2)


one, two, three = lib / 'du_an_00', lib / 'du_an_01', lib / 'du_an_02'
pump(10, lambda: all('đang đo' not in t for t in rows().values()))
r = rows()
check('every project of the library is listed, one in a folder of its own and one from elsewhere too', len(r) == 31 and str(far) in r
      and str(lib / 'dem 3 thang 5' / 'trong thu muc con') in r, len(r))
check('the last one worked on stands first', next(iter(r)) in (str(one), str(lib / 'hong')), next(iter(r)))
check('it scrolls', w.recent.verticalScrollBar().maximum() > 500)
check('state: done, half done, only pictures left, broken', 'xong' in r[str(one)] and 'xong 1/3 bước' in r[str(two)] and 'chỉ còn file xuất' in r[str(three)]
      and 'không đọc được' in r[str(lib / 'hong')], [r[str(x)] for x in (one, two, three, lib / 'hong')])
check('nothing marked: neither button', not w.b_open.isEnabled() and not w.b_delete.isEnabled() and not w.p_info.text())
check('and the place for photos in the middle', w.mid.currentWidget() is w.entry); shot('1_none')
press(two)
check('a press marks it, nothing opens', w._chosen_root == str(two) and w.proj is None and w.rail.current == 0)
check('its picture is in the middle', w.mid.currentWidget() is w.viewer and w.viewer.img is not None if hasattr(w.viewer, 'img') else w.mid.currentWidget() is w.viewer)
check('both buttons, the blue one opens', w.b_open.isEnabled() and w.b_delete.isEnabled() and w.b_open.objectName() == 'primary'); shot('2_marked')
at = w.recent.verticalScrollBar().value()
QTest.keyClick(w.recent, Qt.Key.Key_Down); pump(.2)
check('the arrow keys mark the next one', w._chosen_root == str(three), w._chosen_root)
w.b_open.click(); pump(.3)
check('"Mở" opens it', w.proj is not None and w.proj.root == three.resolve())
w.rail.select(0); pump(.3)
check('back on the page it is still marked', w._chosen_root == str(three))
press(one, twice=True)
check('two presses open', w.proj.root == one.resolve(), w.proj.root)
w.rail.select(0); pump(.2)
real, w.proc = w.proc, type('P', (), {'state': lambda s: None})()
w._mark_state()
check('while it runs: open yes, delete no, with the reason', w.b_open.isEnabled() and not w.b_delete.isEnabled() and 'xong mới xoá được' in w.p_info.text(), w.p_info.text())
check('its ring turns in the list', w.recent.running == str(one) and w.recent._beat.isActive()); shot('3_running')
press(two)
check('another one: it can be deleted, not opened', not w.b_open.isEnabled() and w.b_delete.isEnabled() and 'du_an_00' in w.p_info.text(), w.p_info.text())
w.proc = real
w._mark_state()
check('the ring stops with the run', w.recent.running is None and not w.recent._beat.isActive())
A.QFileDialog = None
import astrostudio.gui.pages.project as P
P.QFileDialog = type('D', (), {'getExistingDirectory': staticmethod(lambda *a, **k: str(lib / 'khong_phai_du_an'))})
was = w.proj.root
w.open_dialog(); pump(.2)
check('a folder that is no project: said on the page', w.p_wrong.isVisible() and 'khong_phai_du_an' in w.p_wrong.text() and w.proj.root == was); shot('4_wrong')
press(two)
check('and gone with the next press', not w.p_wrong.isVisible())
w._stop_recent_loader(wait=True)
# ---------- the picture on the run page: one frame first, then what the steps made
import astrostudio.gui.compare as L
from PyQt6.QtGui import QImage
frame = QImage(320, 200, QImage.Format.Format_RGB888); frame.fill(0x304050)
L.first_look = lambda f: frame
root = lib / 'moi tinh'; (root / 'output').mkdir(parents=True)
for i in range(5):
    (tmp / f'x{i}.nef').write_bytes(b'x')
pl = [{'stage': 'stack_camera', 'params': {'lights': [str(tmp / f'x{i}.nef') for i in range(5)]}}, {'stage': 'combine', 'params': {}}, {'stage': 'export', 'params': {'name': 'a'}}]
(root / 'project.json').write_text(json.dumps({'name': 'moi tinh', 'pipeline': pl, 'state': {}}), encoding='utf-8')
w.open_project(root); w.rail.select(3); pump(3, lambda: w.viewer.after is not None)
check('nothing done yet: one frame of the set, with its name', w.viewer.after is not None and w.viewer.after.width() == 320 and 'x2.nef' in w.v_caption.text(), w.v_caption.text()); shot('5_one_frame')
step = root / 'cache' / '00_stack_camera'; step.mkdir(parents=True)
cv2.imencode('.jpg', np.full((100, 160, 3), 90, np.uint8))[1].tofile(str(step / 'preview.jpg'))
w.proj.status = lambda: [('00_stack_camera', 'done', 1., None), ('01_combine', 'todo', None, None), ('02_export', 'todo', None, None)]
w.refresh_step(); pump(.2)
check('a step is done: its picture instead', w.viewer.after.width() == 160 and w.v_caption.text().startswith('Sau bước 1'), w.v_caption.text())
pump(5, lambda: w.viewer.before is not None)
check('and that frame is what it is compared with', w.viewer.before is not None and w.viewer.before.width() == 160 and w.b_split.isEnabled() and 'tấm gốc' in w.b_split.toolTip())
w.b_split.setChecked(True); shot('6_compare')
check('the line is there', w.viewer.show_split)
w.rail.select(0); pump(.2)
check('on the project page there is none', not w.b_split.isChecked() and not w.b_split.isEnabled())
# ---------- what the bar says
w._w, w._w_total, w._w_done, w._running_sid, w._sub, w._part_shown = {'01_combine': 1.}, 2., 1., '01_combine', .5, 0.
a = w._run_part(); w._sub = .1
check('the per cent never goes back', a == .75 and w._run_part() == .75, w._run_part())
print('FAILED: ' + ', '.join(bad) if bad else 'all ok'); sys.stdout.flush(); os._exit(1 if bad else 0)
