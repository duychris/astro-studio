"""Check of our own star removal on the run page: python -s gate/gui_starless.py <finished older project> <new folder> [window]
Works on a stand-in project that only points at the given one's files: sees the StarNet2 notice, presses the button, runs to the
exported picture. 'window' = a real window instead of offscreen, 'look' = stop before the run."""
import json, os, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ['ASTRO_LANG'] = 'vi'           # the checks read Vietnamese text, whatever the owner's app is set to
if 'window' not in sys.argv:
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
from PyQt6.QtWidgets import QApplication
from astrostudio.gui import app as A, theme
from astrostudio.gui.app import MainWindow

src, root = Path(sys.argv[1]), Path(sys.argv[2])
root.mkdir(parents=True)
d = json.loads((src / 'project.json').read_text(encoding='utf-8'))
d.pop('stack_files', None)
(root / 'project.json').write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8')
A.QSettings = lambda *_: type('Q', (), {'value': lambda s, k, d=None, **_: d, 'setValue': lambda *_: None})()      # nor the owner's settings
A.remember_project = lambda *_: None                 # keep the owner's list of recent projects clean
app = QApplication(sys.argv[:1]); theme.apply(app)
w = MainWindow(); w.resize(1440, 900); w.show()


def pump(sec, until=lambda: False):
    t = time.time()
    while time.time() - t < sec and not until():
        app.processEvents(); time.sleep(0.02)


def shot(n):
    pump(0.6); w.grab().save(str(root / f'{n}.png'))


def states():
    return {sid[3:]: s for sid, s, *_ in w.proj.status()}


w.open_project(str(root)); w.rail.select(3); pump(0.5)
print('before:', states()); ok = w.b_star.isVisibleTo(w) and states()['starnet'] == 'done'
bar = w.stack.currentWidget().verticalScrollBar(); bar.setValue(bar.maximum()); shot('1_old_project')
w.b_star.click(); pump(0.3); st = states(); print('after the click:', st)
ok &= not w.b_star.isVisibleTo(w) and st['starnet'] != 'done' and all(v == 'done' for k, v in st.items() if k in ('spcc', 'denoise', 'mw_split'))
shot('2_switched')
if 'look' in sys.argv:
    print('ok (not run)' if ok else 'FAILED'); sys.stdout.flush(); os._exit(0 if ok else 1)
t = time.time(); w.start_run(); pump(60, lambda: w.proc is None or time.time() - t > 45); shot('3_running'); print('status:', w.h_status.text())
pump(1500, lambda: w.proc is None); pump(1); st = states(); print(f'run {time.time() - t:.0f}s:', st, w.h_status.text())
shot('4_done'); w.rail.select(5); pump(8); shot('5_finish')
ok &= set(st.values()) == {'done'} and any((root / 'output').iterdir())
print('ok' if ok else 'FAILED'); sys.stdout.flush(); os._exit(0 if ok else 1)
