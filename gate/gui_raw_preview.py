"""Real camera files in the app itself: python -s gate/gui_raw_preview.py [folder for pictures] [part of a file name ...]
For each sample in gate/data/raw-mau: a folder of four of it is scanned as a user does, the goal is the Milky Way, 'Giữ tiền cảnh' is
ticked, the land is painted; then the same file through 'Mở ảnh'. Nothing is stacked. The window is on the screen (QT_QPA_PLATFORM)."""
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ['ASTRO_LANG'] = 'vi'
sys.stdout.reconfigure(encoding='utf-8')
from PyQt6.QtCore import QPoint, Qt  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402
from astrostudio import landai  # noqa: E402
from astrostudio.gui import app as A, theme  # noqa: E402

DATA = Path(os.environ.get('ASTRO_GATE_DATA') or ROOT / 'gate' / 'data') / 'raw-mau'
shots = Path(sys.argv[1]) if len(sys.argv) > 1 else None
names = sys.argv[2:] or ['RAW_CANON_350D.CR2', 'RAW_CANON_EOS750D.CR2', 'RAW_CANON_G1XMKII.CR2', 'Canon PowerShot G3_ISO_50.CRW', 'Sony DSLR-A100.arw']
fails = []


def check(name, ok, info=''):
    print('PASS' if ok else 'FAIL', name, info if not ok else '', flush=True)
    if not ok:
        fails.append(name)


A.QSettings = lambda *_: type('Q', (), {'value': lambda s, k, d=None, **_: d, 'setValue': lambda *_: None})()
A.remember_project, A.recent_projects = lambda *_: None, lambda: []
app = QApplication([])
theme.apply(app)
with tempfile.TemporaryDirectory(prefix='gate_', ignore_cleanup_errors=True) as d:
    d = Path(d)
    landai.FOLDER = d / 'models'
    w = A.MainWindow()
    w.resize(1400, 900)
    w.show()
    w.rail.select(1)

    def wait(ready, most=40):
        t = time.time()
        while time.time() - t < most and not ready():
            app.processEvents()
            time.sleep(.01)
        for _ in range(5):
            app.processEvents()
        return ready()

    def shot(name):
        app.processEvents()
        if shots:
            shots.mkdir(parents=True, exist_ok=True)
            w.grab().save(str(shots / f'raw_{name}.png'))

    for name in names:
        f = next((x for x in DATA.rglob('*') if x.is_file() and name.lower() in x.name.lower() and x.suffix != '.part'), None)
        if f is None:
            print('skip', name, 'is not among the samples')
            continue
        many = d / f.stem.replace(' ', '_')
        many.mkdir()
        for i in range(4):
            shutil.copy(f, many / f'IMG_{i:04d}{f.suffix}')
        w._set_import_mode(1, rescan=False)
        w.i_path.setText(str(many))
        t = time.time()
        w._scan()
        wait(lambda: w.scan_result is not None)
        r = w.scan_result or {}
        took = time.time() - t
        check(f'{f.name}: the folder is read', r.get('kind') == 'camera', str(r.get('kind')))
        if r.get('kind') != 'camera':
            continue
        w._apply_goal(1)
        app.processEvents()
        view, b, v = w._import_view, w.i_land, w.viewer
        img = view[0] if view else None
        check(f'{f.name}: a picture to look at ({took:.1f} s)', img is not None and not img.isNull(), view[1] if view else '')
        b.tick.click()
        app.processEvents()
        check(f"{f.name}: 'Giữ tiền cảnh' gives the brush", b.tools.isVisible() and v.land is not None, b.note.text())
        if v.land is not None:
            g, _ = v._geom()
            for y in (.75, .85, .95):
                q = [QPoint(int(g.x() + x * g.width()), int(g.y() + y * g.height())) for x in (.01, .5, .99)]
                QTest.mousePress(v, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, q[0])
                for a in q[1:]:
                    QTest.mouseMove(v, a)
                QTest.mouseRelease(v, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, q[-1])
                app.processEvents()
            check(f'{f.name}: the land is painted, the project may be made', b.ready() and .1 < b.share() < .6, f'{b.share():.2f}')
        shot(f.stem.replace(' ', '_'))
        if b.wanted():
            b.tick.click()
        w._set_import_mode(0, rescan=False)
        w.i_path.setText(str(f))
        w._scan()
        wait(lambda: w.scan_result is not None)
        view = w._import_view
        check(f"{f.name}: 'Mở ảnh' shows it", bool(view) and view[0] is not None, view[1] if view else w.i_status.text())
        shot('open_' + f.stem.replace(' ', '_'))
    w.close()
print('FAILED: ' + ', '.join(fails) if fails else 'ok')
sys.exit(bool(fails))
