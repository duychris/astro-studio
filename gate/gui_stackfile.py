"""Check of 'Xuất ảnh đã stack' on the run page: python -s gate/gui_stackfile.py <finished project> <new folder> [window]
Works on a stand-in project that only points at the given one's files. 'window' = a real window instead of offscreen."""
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


w.open_project(str(root)); w.rail.select(3); shot('1_before')
print('before:', w.r_stack_note.text(), '| button', w.b_stack.isVisibleTo(w), w.b_stack.isEnabled())
t = time.time(); w.b_stack.click(); pump(0.05); print('busy:', w.r_stack_note.text(), w.b_stack.isEnabled())
w.start_run(); assert w.proc is None, 'a run started during the export'
pump(90, lambda: not w._stack_busy); shot('2_after')
print(f'after {time.time() - t:.1f}s:', w.r_stack_note.text())
files = sorted((root / 'output').iterdir())
for f in files:
    print('  ', f.name, f'{f.stat().st_size / 1e6:.0f} MB')
ok = len(files) == 3 and not w.b_stack.isVisibleTo(w) and w.b_stack_dir.isVisibleTo(w)
away = root / 'noi khac'; away.mkdir()
w.r_stack_kinds['fits'].click(); w.r_stack_kinds['jpg'].click(); w._set_stack_options(str(away)); shot('4_options')
ok &= w.b_stack.isVisibleTo(w)
w.b_stack.click(); pump(90, lambda: not w._stack_busy)
print('chosen:', [f.name for f in away.iterdir()]); ok &= [f.suffix for f in away.iterdir()] == ['.tif'] and not w.b_stack.isVisibleTo(w)
w.r_stack_kinds['tif'].click(); print('none:', w.r_stack_note.text()); ok &= not w.b_stack.isVisibleTo(w)
w.resize(1100, 640); w.stack.currentWidget().verticalScrollBar().setValue(260); shot('3_small')
i = A.stackfile.source_index(w.proj.data['pipeline'])
w.proj.data['pipeline'][i].setdefault('params', {})['x_test'] = 1; w.proj.save(); w.refresh_step(); pump(0.2)
print('settings changed:', w.r_stack_note.text().splitlines()[-1:])
print('ok' if ok else 'FAILED'); sys.stdout.flush(); os._exit(0 if ok else 1)
