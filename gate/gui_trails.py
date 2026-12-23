"""Offscreen check of the star trail screens. Usage (from the repo root):
  python gate/gui_trails.py import <RAW folder> <out dir>
  python gate/gui_trails.py project <finished star trail project> <out dir>     (nothing is saved)
  python gate/gui_trails.py make <RAW folder> <out dir>      (a real window: makes a project of the shortest run in <out dir>, runs it, exports)"""
import os
import sys
import time
from pathlib import Path
os.environ['ASTRO_LANG'] = os.environ.get('ASTRO_LANG', 'vi')
if sys.argv[1] != 'make':
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding='utf-8')
from PyQt6.QtCore import QEventLoop, QSettings
from PyQt6.QtWidgets import QApplication
from astrostudio import trails
from astrostudio.gui import theme
from astrostudio.gui.app import TRAIL_STYLES, MainWindow, catch_errors

what, src, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
saved = {k: QSettings('AstroStudio', 'AstroStudio').value(k) for k in ('import_mode', 'recent')}
app = QApplication(sys.argv[:1])
theme.apply(app)
w = MainWindow()
catch_errors(w)                                          # as main() does: without it any error in a handler ends the process
w.resize(1440, 900)
w.show()
fails = []


def pump(sec, until=lambda: False):
    t = time.time()
    while time.time() - t < sec and not until():
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 50)
        time.sleep(0.02)


def shot(name):
    pump(0.4)
    w.grab().save(str(out / f'{name}.png'))


def check(name, ok, note=''):
    print('PASS' if ok else 'FAIL', name, note, flush=True)
    if not ok:
        fails.append(name)


try:
    if what == 'import':
        w.import_path(src)
        pump(60, lambda: w.scan_result is not None)
        mw = w._mw_import()
        check('trails offered, not chosen', w.i_goal.button(2).isEnabled() and not w.i_trails.isChecked() and w.i_clean.isHidden())
        w.i_trails.click()
        check('ticked: no object, no pixel size, no pano', w.i_target.isHidden() and w.i_pix.isHidden() and not w.i_pano.isChecked()
              and not w.i_clean.isHidden() and w.i_preset.isHidden(), w.i_est.text())
        print([w.i_run.itemText(i) for i in range(w.i_run.count())])
        n = [len(w._run_files(['x'] * 3)) for w.i_run_i in range(w.i_run.count()) if w.i_run.setCurrentIndex(w.i_run_i) is None]
        check('runs: longest first, all at the end', not n or n[:-1] == sorted(n[:-1], reverse=True), str(n[:6]))
        w.i_run.setCurrentIndex(0)
        shot('import')
        w.i_goal.button(5).click()
        check('pano instead', not w.i_trails.isChecked() and w.i_clean.isHidden())
        w.i_trails.click()
        w.i_trails.click()
        check('cleared: as before', w._mw_import() == mw and not w._trails_import())
    elif what == 'make':
        w.import_path(src)
        pump(60, lambda: w.scan_result is not None)
        w.i_trails.click()
        w.i_run.setCurrentIndex(max(0, w.i_run.count() - 3))
        n = len(w._run_files([]))
        w.i_dest.setText(str(out / 'project'))
        shot('make_import')
        w.b_create.click()
        check('project made', bool(w.proj) and len(w.proj.data['pipeline'][0]['params']['lights']) == n, f'{n} frames')
        w.start_run()
        pump(2)
        shot('make_running')
        pump(900, lambda: w.proc is None)
        check('run finished', all(r[1] == 'done' for r in w.proj.status()))
        shot('make_run')
        w.rail.select(5)
        pump(30, lambda: getattr(w, 'preview', None) is not None and w.preview.prev is not None)
        pump(2)
        q = w.land['trails_finish']
        q.look.setCurrentIndex(1)
        q.look.activated.emit(1)
        pump(2)
        before = {f: f.stat().st_mtime for f in (out / 'project' / 'output').iterdir()}
        w.apply_finish()
        pump(2)
        pump(90, lambda: w.proc is None)
        done = [f.name for f in (out / 'project' / 'output').iterdir() if f.stat().st_mtime > before.get(f, 0)]
        check('style saved and exported', w.proj.data['pipeline'][1]['params'].get('comet') == .7 and any(f.endswith('16bit.tif') for f in done), str(done))
        shot('make_done')
    else:
        w.open_project(src)
        for i, name in ((2, 'qc'), (3, 'run'), (4, 'colour')):
            w.rail.select(i)
            shot(name)
        print(w.q_note.text())
        w.rail.select(5)
        pump(60, lambda: getattr(w, 'preview', None) is not None and w.preview.prev is not None)
        pump(3)
        q = w.land['trails_finish']
        check('starts as saved', trails.style_of(w.ui_vals) == TRAIL_STYLES[q.look.currentIndex()][0] if q.look.currentIndex() >= 0 else True)
        ev = q.rows['trail_ev']
        for i, (key, name, _) in enumerate(TRAIL_STYLES):
            q.look.setCurrentIndex(i)
            q.look.activated.emit(i)
            pump(1.5)
            check(f'style {name}', trails.style_of(w.ui_vals) == key and q.look.currentIndex() == i and w.ui_vals['trail_ev'] == ev.value())
            pump(9 if key == 'swirl' else 0)                   # it takes a few seconds the first time
            shot(f'finish_{key}')
        w._slider_changed('comet', .33)
        check('a slider moved: own setting', q.look.currentIndex() == -1, q.look_hint.text())
        w.undo()
        check('undo brings the style back', trails.style_of(w.ui_vals) == TRAIL_STYLES[-1][0])
        q.view.button(1).click()
        pump(1)
        shot('finish_line')
        w.resize(1280, 720)
        shot('finish_small')
finally:
    for k, v in saved.items():
        QSettings('AstroStudio', 'AstroStudio').setValue(k, v)
    if getattr(w, 'preview', None):
        w.preview.stop()
        w.preview.wait(3000)
print(f'{len(fails)} failed' if fails else 'all passed', flush=True)
os._exit(1 if fails else 0)
