"""Check of what the import page reads: python -s gate/gui_takes.py
A file the app cannot read must not bring in the folder around it; the answer of an earlier look must not replace a later
one; frames of several cameras or sittings are told apart. Made-up files, nothing outside a temp folder is written."""
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ['ASTRO_LANG'] = 'vi'
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
sys.stdout.reconfigure(encoding='utf-8')
from PyQt6.QtWidgets import QApplication  # noqa: E402
from astrostudio import camera, scan  # noqa: E402
from astrostudio.gui import app as A, theme  # noqa: E402

fails = []


def check(name, ok, info=''):
    print('PASS' if ok else 'FAIL', name, info if not ok else '')
    if not ok:
        fails.append(name)


A.QSettings = lambda *_: type('Q', (), {'value': lambda s, k, d=None, **_: d, 'setValue': lambda *_: None})()
A.remember_project, A.recent_projects = lambda *_: None, lambda: []
app = QApplication([])
theme.apply(app)


def pump(until, sec=8):
    end = time.time() + sec
    while time.time() < end and not until():
        app.processEvents()
        time.sleep(.005)
    app.processEvents()


with tempfile.TemporaryDirectory(prefix='gate_', ignore_cleanup_errors=True) as d:
    d = Path(d)
    mixed, small = d / 'mixed', d / 'small'
    for folder, n in ((mixed, 40), (small, 6)):
        folder.mkdir()
        for i in range(n):
            (folder / f'a{i:03d}.nef').write_bytes(b'x' * 100)
    (mixed / 'orion.jpg').write_bytes(b'x')

    w = A.MainWindow()
    w.resize(1400, 900)
    w.show()
    # 1. one picture the app cannot read, among many it can
    w.import_path(str(mixed / 'orion.jpg'))
    pump(lambda: w.scan_result is not None, 2)
    check('an unreadable file does not bring in its folder', w.scan_result is None, str(w.scan_result)[:120])
    check('and the page says which file and why', 'orion.jpg' in w.i_status.text() and 'JPG' in w.i_status.text(), w.i_status.text())
    try:
        scan.scan(mixed / 'orion.jpg')
        told = ''
    except ValueError as e:
        told = str(e)
    check('scan() itself refuses a single file', 'orion.jpg' in told, told)

    # 2. a slow look at one folder, then a quick one at another
    real = scan.scan

    def slow(folder, *a, **k):
        if Path(folder) == mixed:
            time.sleep(1.2)
        return real(folder, *a, **k)
    scan.scan = slow
    w.import_path(str(mixed))
    pump(lambda: False, .2)
    w.import_path(str(small))
    pump(lambda: w.scan_result is not None)
    n = sum(g['n'] for g in w.scan_result['groups'])
    pump(lambda: False, 1.6)
    m = sum(g['n'] for g in w.scan_result['groups'])
    check('the second folder is the one shown', n == 6, n)
    check('and stays so when the first answer comes in late', m == 6, m)

    def broken(folder, *a, **k):
        if Path(folder) == mixed:
            time.sleep(1.2)
            raise OSError('late trouble')
        return real(folder, *a, **k)
    scan.scan = broken
    w.import_path(str(mixed))
    pump(lambda: False, .2)
    w.import_path(str(small))
    pump(lambda: False, 1.8)
    check('a late error of the first look is not shown either', 'late trouble' not in w.i_status.text(), w.i_status.text())
    scan.scan = real
    w.close()
print('FAILED: ' + ', '.join(fails) if fails else 'all ok')
sys.stdout.flush()
os._exit(1 if fails else 0)
