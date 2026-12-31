"""Offscreen check that there is one look for deep-sky pictures and old projects keep theirs. Usage (from the repo root):
  python gate/gui_look.py <COPY of a finished project with preset nebula or galaxy> <one stacked FITS> <empty out dir>"""
import json, os, sys, time
from pathlib import Path
os.environ['ASTRO_LANG'] = 'vi'           # the checks read Vietnamese text, whatever the owner's app is set to
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
from PyQt6.QtWidgets import QApplication, QLabel
from astrostudio.gui import app as gui_app, theme

old, fits, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
gui_app.remember_project = lambda *_: None
app = QApplication(sys.argv[:1])
theme.FONT = 'Segoe UI'
theme.apply(app)
w = gui_app.MainWindow(); w.resize(1440, 900); w.show()
bad = []


def pump(sec, until=lambda: False):
    t = time.time()
    while time.time() - t < sec and not until():
        app.processEvents(); time.sleep(0.02)


def check(name, ok, info=''):
    print('ok  ' if ok else 'FAIL', name, info)
    if not ok:
        bad.append(name)


w.rail.select(1)
w._set_import_mode(0, rescan=False)
w.import_path(fits); pump(60, lambda: w.scan_result is not None); pump(0.5)
for target, galaxy in (('M31', True), ('M42', False)):
    w.i_target.setText(target); w._target_changed(target); pump(0.2)
    w.i_dest.setText(str(out / target)); w._create_project(); pump(0.3)
    fin = next(s for s in json.loads((out / target / 'project.json').read_text('utf8'))['pipeline'] if s['stage'] == 'finish')['params']
    check(f'new project {target}', fin.get('preset') == 'clean' and bool(fin.get('ha_local')) == galaxy, fin)
    w._load_saved_finish()
    w._load_defaults()
    check(f'{target}: defaults keep the way Ha is split', bool(w._finish_params().get('ha_local')) == galaxy, w._finish_params())
    w._dirty = False
    w.rail.select(1); w._set_import_mode(0, rescan=False); w.import_path(fits)
    pump(60, lambda: w.scan_result is not None); pump(0.3)
w.grab().save(str(out / 'import.png'))

saved = next(s for s in json.loads(Path(old, 'project.json').read_text('utf8'))['pipeline'] if s['stage'] == 'finish')['params']
w.open_project(old); w.rail.select(5); pump(25, lambda: w.preview is not None and w.preview.prev is not None); pump(4)
page = w.f_pages.currentWidget()
check('no look to choose', not any(x.text() == 'Kiểu ảnh' and x.isVisible() for x in page.findChildren(QLabel)))
before = w._finish_params()
check('old project keeps its look', before['preset'] == saved.get('preset', 'nebula'), before)
w.grab().save(str(out / 'old.png'))
w._defaults(); pump(4)
check('defaults lead to the one look', {k: v for k, v in w._finish_params().items() if k != 'plates'} == {'preset': 'clean', 'keep_light': True, 'local_tone': True}, w._finish_params())
w.grab().save(str(out / 'old_defaults.png'))
w.undo(); pump(1)
check('undo brings the old look back', w._finish_params() == before)
w._dirty = False
print('FAILED: ' + ', '.join(bad) if bad else 'all ok')
sys.stdout.flush()
os._exit(bool(bad))
