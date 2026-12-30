"""The list of AI models, and 'Giữ tiền cảnh' painting the land by itself: python -s gate/gui_models.py <folder for pictures> [vi|en] [model.zip photo]
Without the last two a small server on this computer hands out a file and a stand-in answers for the model. With them: the real
model on a real picture (nothing is fetched), with the time it took."""
import hashlib, http.server, os, shutil, sys, tempfile, threading, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ['ASTRO_LANG'] = LANG = sys.argv[2] if len(sys.argv) > 2 else 'vi'
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
sys.stdout.reconfigure(encoding='utf-8')
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PyQt6.QtCore import QPoint, Qt  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402
from astrostudio import downloads, landai  # noqa: E402
from astrostudio.gui import app as A, theme  # noqa: E402
from astrostudio.gui.i18n import tr  # noqa: E402

out, real = Path(sys.argv[1]), sys.argv[3:5]
out.mkdir(parents=True, exist_ok=True)
fails = []


def check(name, ok, info=''):
    print('PASS' if ok else 'FAIL', name, info if info != '' else '', flush=True)
    if not ok:
        fails.append(name)


BLOB = os.urandom(6 << 20)


class Server(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        r = self.headers.get('Range')
        start = int(r[6:-1]) if r else 0
        self.send_response(206 if start else 200)
        self.send_header('Content-Length', str(len(BLOB) - start))
        self.end_headers()
        try:
            for i in range(start, len(BLOB), 1 << 17):
                self.wfile.write(BLOB[i:i + (1 << 17)])
                time.sleep(.03)
        except OSError:
            pass

    def log_message(self, *a):
        pass


class Fake:
    fail, none, wait, asked = False, False, .5, 0


def stand_in(file, rgb, size):
    """in place of the model: what is not dark is sky"""
    assert Path(file).stat().st_size == len(BLOB) and rgb.shape == (landai.SIDE, landai.SIDE, 3) and rgb.dtype == np.uint8
    Fake.asked += 1
    time.sleep(Fake.wait)
    if Fake.fail:
        raise ValueError('no')
    return None if Fake.none else cv2.resize((rgb[..., 0] > 35).astype(np.uint8) * 255, size, interpolation=cv2.INTER_NEAREST)


tmp = Path(tempfile.mkdtemp(prefix='gate_models_'))
if real:
    landai.FOLDER = tmp
    shutil.copy(real[0], landai.models()[0].item.path)
else:
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Server)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    m0 = landai.models()[0]
    item = downloads.Item(f'http://127.0.0.1:{srv.server_port}/m.zip', len(BLOB), 0, hashlib.sha256(BLOB).hexdigest(), str(tmp), 'm.zip', packed=False)
    landai.models = lambda: [landai.Model(m0.key, m0.name, m0.by, m0.licence, m0.page, item)]
    landai.find_sky = stand_in
A.QSettings = lambda *_: type('Q', (), {'value': lambda s, k, d=None, **_: d, 'setValue': lambda *_: None})()
A.remember_project, A.recent_projects = lambda *_: None, lambda: []
app = QApplication([])
theme.FONT = 'Segoe UI'                                  # offscreen has no 'Segoe UI Variable Text'
theme.apply(app)
longest = [0.]


def pump(sec, until=lambda: False):
    t = time.time()
    while time.time() - t < sec and not until():
        a = time.time()
        app.processEvents()
        longest[0] = max(longest[0], time.time() - a)
        time.sleep(.005)
    return until()


raw = tmp / 'raw'
raw.mkdir()
if real:
    pic = cv2.imread(real[1])
else:
    pic = np.full((400, 600, 3), 60, np.uint8)
    cv2.fillPoly(pic, [np.int32([(0, 400), (0, 260), (150, 200), (300, 300), (300, 400)])], (20, 20, 20))
    cv2.fillPoly(pic, [np.int32([(300, 400), (300, 300), (480, 230), (600, 290), (600, 400)])], (8, 8, 8))
files = [str(raw / f'f{i}.jpg') for i in range(6)]
for f in files:
    cv2.imwrite(f, pic, [cv2.IMWRITE_JPEG_QUALITY, 98])
w = A.MainWindow()
w.resize(1400, 900)
w.show()
w.rail.select(1)
w._set_import_mode(1, rescan=False)
w._look_for_bad = w._look_for_mosaic = lambda *_: None
group = {'role': 'light', 'exp': 20., 'n': 6, 'focal': 14, 'camera': 'X', 'iso': 1600, 'temp': None, 'folder': str(raw), 'files': files}
w._scan_done({'kind': 'camera', 'groups': [group], 'sessions': [], 'calib': None, 'target': '', 'stacks': [], 'pano': False, 'tif': True})
b, v, M = w.i_land, w.viewer, w.models
idle = lambda: not b._key  # noqa: E731


def shot(name, of=None):
    pump(.15)                                            # a wrapped line needs a few rounds until the panel has its height
    app.processEvents()
    (of or w).grab().save(str(out / f'{name}.png'))


def at(x, y):
    r, _ = v._geom()
    return QPoint(int(r.x() + x * r.width()), int(r.y() + y * r.height()))


def drag(a, c):
    QTest.mousePress(v, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, at(*a))
    q = [at(*a) + (at(*c) - at(*a)) * i / 5 for i in range(1, 6)]
    for p in q:
        QTest.mouseMove(v, p)
    QTest.mouseRelease(v, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, q[-1])
    app.processEvents()


if real:
    t = time.time()
    b.tick.click()
    pump(60, idle)
    print(f'land painted {time.time() - t:.1f} s after the tick: {100 * b.share():.1f} % |', b.hint.text())
    print(f'the window never stood still longer than {1000 * longest[0]:.0f} ms')
    shot('1_painted')
    w.close()
    sys.exit(0)

b.tick.click()
app.processEvents()
check('no model: the brush as before, and an offer', (b.size.isVisible() and v.land is not None) and b.b_ai.text() == tr('Xem và tải…') and tr('Model AI tô sẵn phần đất. Tải một lần, {p0}.')[:20] in b.hint.text(), b.hint.text())
shot('1_no_model')
drag((.1, .9), (.2, .9))
hand = b.share()
check('no model: the hand paints, the project may run', hand > .005 and b.ready())
w.undo()
b.b_ai.click()
app.processEvents()
L = M._window
r = L.rows[0]
check('the list opens beside the work, not over it', L.isVisible() and not L.isModal() and r.go.isVisible() and not r.halt.isVisible() and not r.gone.isVisible())
check('it says how big, whose and under which licence', 'MB' in r.size.text() and any('Apache-2.0' in x.text() and 'Meta' in x.text() for x in r.findChildren(A.QLabel)))
shot('2_list', L)
r.go.click()
pump(8, lambda: r.d.part > .2)
check('progress, in the list and beside the brush', r.bar.isVisible() and r.bar.value() > 150 and r.halt.isVisible() and 'MB' in b.hint.text(), b.hint.text())
shot('3_progress', L)
r.halt.click()
pump(8, lambda: r.d.job is None)
kept = r.d.item.fetched
check('stopped: what came is kept', kept > 0 and r.go.text() == tr('Tải tiếp') and M.here is None, r.note.text())
shot('4_stopped', L)
r.go.click()
L.close()
check('the list closed: the download goes on', r.d.job is not None)
check('it arrives: the model starts by itself, the box is ticked already', pump(12, lambda: b._key is not None), b.note.text())
check('says that it is busy', b.note.text() == tr('AI đang tìm mép trời…') and not b.b_ai.isEnabled())
drag((.4, .1), (.6, .1))
shot('5_busy')
check('and paints all that is not sky', pump(5, idle) and .3 < b.share() < .42 and b.mask[-20].min() > 127 and b.mask[:20].max() == 0, f'{b.share():.2f} {b.hint.text()}')
one = b.share()
shot('6_painted')
check('the project may run; the brush is away, the picture can be moved', b.ready() and not b.tools.isVisible() and v.land_lock and b.b_fix.text() == tr('Sửa vùng đất'))
b.b_fix.click()
check('one press and the brush is at hand', not v.land_lock and (b.size.isVisible() and v.land is not None) and b.b_ai.text() == tr('AI tô lại'))
w.undo()
check('undo takes it back in one step, to what the hand had painted', 0 < b.share() < .1)
w.undo()
b.b_ai.click()
pump(5, idle)
check('asked again by the button', abs(b.share() - one) < .002)
drag((.4, .1), (.6, .1))
check('the brush adds', b.share() > one + .01)
b.mode.button(1).click()
drag((.4, .1), (.6, .1))
check('the eraser takes away', abs(b.share() - one) < .01)
b.mode.button(0).click()
drag((.4, .1), (.6, .1))
mine, n = b.share(), Fake.asked
w.rail.select(0)
w.rail.select(1)
pump(1)
check('another page and back: what was corrected stays, the model is not asked again', b.share() == mine and Fake.asked == n and v.land is not None)
b.tick.click()
b.tick.click()
pump(1)
check('unticked and ticked: the same', abs(b.share() - mine) < .002 and Fake.asked == n)
b.b_clear.click()
pump(1)
check('all cleared: it stays cleared', b.share() == 0 and Fake.asked == n and b.b_ai.text() == tr('AI tô đất'))
b.tick.click()
b.tick.click()
check('nothing painted and ticked: painted again', pump(5, lambda: b.share() > 0) and Fake.asked == n + 1)
b.b_clear.click()
b.b_ai.click()
w.rail.select(0)
pump(1)
check('left the page meanwhile: the late answer is dropped', b.share() == 0 and v.land is None)
w.rail.select(1)
check('and asked again on return', pump(5, lambda: b.share() > 0))
Fake.none = True
b.b_ai.click()
pump(5, idle)
check('no sky found: says so, changes nothing', abs(b.share() - one) < .002 and b.hint.text() == tr('AI không tìm ra bầu trời. Tô đất bằng Cọ.'))
Fake.none, Fake.fail = False, True
b.b_ai.click()
pump(5, idle)
check('the model fails: told beside the brush, the window goes on', abs(b.share() - one) < .002 and 'no' in b.hint.text(), b.hint.text())
Fake.fail = False
m = np.zeros((400, 1000), np.uint8)
m[3:300, 5:-5] = 255
check('the strip the model leaves at the sides of the picture is sky too', landai.to_the_rim(m > 0)[:300].all() and not landai.to_the_rim(m > 0)[300:].any())
check('the window never stood still', longest[0] < .25, f'{1000 * longest[0]:.0f} ms')
M.show()
app.processEvents()
shot('7_here', L)
check('here: can be removed', r.gone.isVisible() and not r.go.isVisible(), r.note.text())
r.gone.click()
pump(3, lambda: M.here is None)
check('removed: gone from the disk, back to the offer', not r.d.item.path.exists() and r.go.isVisible() and b.b_ai.text() == tr('Xem và tải…') and b.share() > 0)
w.resize(1100, 680)
app.processEvents()
shot('8_narrow')
r.go.click()
t = time.time()
w.close()
check('closing the window ends the download', time.time() - t < 8 and r.d.job is None or not r.d.job.isRunning(), f'{time.time() - t:.1f} s')
shutil.rmtree(tmp, ignore_errors=True)
print(f'\n{len(fails)} failed' if fails else '\nall passed')
sys.exit(1 if fails else 0)
