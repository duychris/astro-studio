"""The missing star catalogue in the window: offer, progress, stop, continue, an error, done, then solving again.
The files come from a small server on this computer. Usage (from the repo root): python gate/gui_data.py <empty out dir>"""
import bz2, hashlib, http.server, os, sys, tempfile, threading, time
from pathlib import Path
os.environ['ASTRO_LANG'] = 'vi'           # the checks read Vietnamese text, whatever the owner's app is set to
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PyQt6.QtWidgets import QApplication
from astrostudio import downloads
from astrostudio.gui import app as gui_app, theme
from astrostudio.gui.data import DataBox
from astrostudio.project import Project

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
RAW = os.urandom(12 << 20); PACKED = bz2.compress(RAW)
down, bad = [False], []


class Server(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if down[0]:
            return self.send_error(404)
        r = self.headers.get('Range'); start = int(r[6:-1]) if r else 0
        self.send_response(206 if start else 200)
        self.send_header('Content-Length', str(len(PACKED) - start)); self.end_headers()
        try:
            for i in range(start, len(PACKED), 1 << 18):
                self.wfile.write(PACKED[i:i + (1 << 18)]); time.sleep(0.04)
        except OSError:
            pass

    def log_message(self, *a):
        pass


def pump(sec, until=lambda: False):
    t = time.time()
    while time.time() - t < sec and not until():
        app.processEvents(); time.sleep(0.02)


def check(name, ok, info=''):
    print('ok  ' if ok else 'FAIL', name, info)
    if not ok:
        bad.append(name)


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Server)
threading.Thread(target=srv.serve_forever, daemon=True).start()
tmp = Path(tempfile.mkdtemp(prefix='gate_data_'))
item = downloads.Item(f'http://127.0.0.1:{srv.server_port}/x', len(PACKED), len(RAW), hashlib.sha256(PACKED).hexdigest(), str(tmp / 'siril'), 'stars.dat')
downloads.star_catalogue = lambda cfg=None: item
gui_app.remember_project = lambda *_: None
gui_app.recent_projects = lambda: []
app = QApplication(sys.argv[:1])
theme.FONT = 'Segoe UI'
theme.apply(app)
w = gui_app.MainWindow(); w.resize(1440, 900); w.show(); pump(0.5)
box = w.stack.widget(0).findChild(DataBox)
check('a new computer sees the offer, nothing is fetched yet', box.isVisible() and box.go.isVisible() and not item.part.exists(), box.go.text())
w.grab().save(str(out / '1_offer.png'))
box.go.click(); pump(8, lambda: w.stars.part > 0.3)
check('progress shows', box.bar.isVisible() and box.bar.value() > 200 and box.halt.isVisible(), box.note.text())
w.grab().save(str(out / '2_progress.png'))
box.halt.click(); pump(5, lambda: w.stars.job is None)
kept = item.fetched
check('stopped: what came is kept', kept > 0 and box.go.text() == 'Tải tiếp' and not item.installed, box.note.text())
w.grab().save(str(out / '3_stopped.png'))
down[0] = True; box.go.click(); pump(5, lambda: w.stars.job is None)
check('an error is told in the box', '404' in box.text.text() and item.fetched == kept, box.text.text())
w.grab().save(str(out / '4_error.png'))
down[0] = False

fits = tmp / 'a.fits'; fits.write_bytes(b'')
proj = Project.create(tmp / 'p', 'Thử', [{'stage': 'load', 'params': {'file': str(fits)}}, {'stage': 'solve', 'params': {}}, {'stage': 'spcc', 'params': {}}])
w.open_project(str(proj.root))
real = w._art
w._art = lambda name, offset=0: ({'meta': {'solved': False, 'solve_error': 'máy này chưa có danh mục sao Gaia.'}} if name == 'solve' else real(name, offset))
w.rail.select(3); w._fill_run(); pump(0.5)
check('run page: says why, offers the download, not the name box', w.r_data.isVisible() and w.r_err.isVisible() and not w.r_fix.isVisible(), w.r_err_text.text())
w.grab().save(str(out / '5_run_missing.png'))
w.r_data.go.click(); pump(15, lambda: not w.stars.missing and w.stars.job is None); pump(0.3)
check('done: boxes gone, file complete, no leftovers', not w.r_data.isVisible() and item.path.read_bytes() == RAW and
      [f.name for f in item.path.parent.iterdir()] == ['stars.dat'])
check('run page: solving again is offered', w.r_fix.isVisible(), w.r_err_text.text())
w.grab().save(str(out / '6_run_after.png'))
asked = []
w.start_run = lambda **k: asked.append(k)
w._solve_again()
check('solving again needs no name', asked == [{'start': proj.stage_id(1), 'force_from': True}], asked)
w.close(); srv.shutdown()
import shutil; shutil.rmtree(tmp, ignore_errors=True)
print(f'{len(bad)} failed' if bad else 'all good'); sys.exit(bool(bad))
