"""Check of the "Tiếp" button: python -s gate/gui_next.py <finished project> <new folder> [window]
Works on a stand-in that only reads the project's big files; its export step is run again, nothing else.
Further projects named at the end are only looked at, through stand-ins too. 'window' = a real window."""
import json, os, shutil, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ['ASTRO_LANG'] = 'vi'           # the checks read Vietnamese text, whatever the owner's app is set to
if 'window' not in sys.argv:
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
from PyQt6.QtWidgets import QApplication
from astrostudio.gui import app as A, theme

sys.stdout.reconfigure(encoding='utf-8')
src, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True)
root = out / 'copy'
(root / 'cache').mkdir(parents=True)
shutil.copy(src / 'project.json', root)
for f in [*src.glob('cache/*/*.jpg'), *src.glob('cache/*/*.png')]:       # what the pages show; the big files stay where they are
    (root / 'cache' / f.parent.name).mkdir(exist_ok=True)
    shutil.copy(f, root / 'cache' / f.parent.name)
A.QSettings = lambda *_: type('Q', (), {'value': lambda s, k, d=None, **_: d, 'setValue': lambda *_: None})()
A.remember_project = lambda *_: None
app = QApplication(sys.argv[:1]); theme.apply(app)
w = A.MainWindow(); w.resize(1440, 900); w.show()
bad = []


def pump(sec, until=lambda: False):
    t = time.time()
    while time.time() - t < sec and not until():
        app.processEvents(); time.sleep(0.02)


def shot(n):
    pump(1.0); w.grab().save(str(out / f'{n}.png'))


def check(what, ok):
    print('ok  ' if ok else 'FAIL', what)
    if not ok:
        bad.append(what)


def state():
    return w.b_next.text() if w.n_bar.isVisibleTo(w) else None, w.b_next.isEnabled(), w.b_next.objectName()


def walk():
    """click from the run page to the end -> the pages passed"""
    w.rail.select(3); seen = [3]
    while w.n_bar.isVisibleTo(w) and w.b_next.isEnabled() and len(seen) < 9:
        w.b_next.click(); pump(0.3); seen.append(w.rail.current)
    return seen


check('no project: no button', state()[0] is None)
w.open_project(str(root)); w.rail.select(3); pump(0.5)
print('     run page:', state())
if any(x[1] != 'done' for x in w.proj.status()):
    print('FAILED: choose a project with every step done'); sys.stdout.flush(); os._exit(1)
w.start_run(start=w.proj.stage_id(w.proj.index_of('export')), force_from=True)
check('while running: off, with the reason', not w.b_next.isEnabled() and bool(w.n_note.text())); shot('1_running')
pump(90, lambda: w.proc is None)
if w.proc:
    w.stop_run()
    pump(5, lambda: w.proc is None)
    bad.append('the export did not end')
shot('2_done')
check('run done: on, and the main button', w.b_next.isEnabled() and w.b_next.objectName() == 'primary')
check('the label shows the whole name', '&&' in w.b_next.text() or '&' not in w.b_next.text())
check('run done: "Chạy tất cả" is a plain button', all(b.objectName() != 'primary' for b in w._run_btns))
w.b_next.click(); shot('3_next'); check('the click leaves the run page', w.rail.current == 5)
check('five steps in the rail', w.rail.order == (0, 1, 3, 5, 6))
w.rail.select(4); shot('3b_colour'); check('colour page from the menu: back to the run page', w._next_step(True) == 3)
print('     pages:', walk()); check('the walk ends at export', w.rail.current == 6 and state()[0] is None)
w.rail.select(5); shot('4_finish')
w.rail.select(3); w.resize(1100, 640); shot('5_small'); w.resize(1440, 900)
i = w.proj.index_of(w._finish_stage()) - 1
w.proj.data['pipeline'][i].setdefault('params', {})['x_test'] = 1; w.proj.save(); w.update_rail(); w.refresh_step()
check('settings changed: off, running is the main button', not w.b_next.isEnabled() and w.b_runall.objectName() == 'primary')
shot('6_changed')
for k, other in enumerate(x for x in sys.argv[3:] if x != 'window'):
    r = out / f'other{k}'; r.mkdir(); shutil.copy(Path(other) / 'project.json', r)
    w.open_project(str(r)); ready, land = w._ready_to_edit(), w._land()
    seen = walk(); print('    ', Path(other).name, land, 'ready' if ready else 'not ready', seen)
    check('ends at export, nothing empty on the way', not ready or seen == ([3, 2, 5, 6] if w._is_pano() else [3, 5, 6]))
w.open_project(str(root)); pump(0.2)
if w._has('stack_camera'):
    lights = w.proj.data['pipeline'][w.proj.index_of('stack_camera')]['params'].get('lights') or ['x.nef']
    w.proj.data['state'][w.proj.stage_id(w.proj.index_of('stack_camera'))]['art']['suspect'] = [{'file': str(lights[0]), 'why': 'band'}]
    w.proj.save(); w.rail.select(3); shot('7_bad'); check('odd frames: the run page says so', w.r_bad.isVisibleTo(w))
    w.rail.select(2); shot('8_frames'); check('and the frame page lists them', w.q_bad.isVisibleTo(w))
w._stop_preview()
print('FAILED: ' + ', '.join(bad) if bad else 'ok'); sys.stdout.flush(); os._exit(1 if bad else 0)
