"""Offscreen check: frames with a lamp or a lit band in them are named on the Import screen and on the frame check page.
    & $py -s gate/gui_badframes.py <folder with raw frames, some spoilt> <out folder> [project stacked from such a folder]"""
import os, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding='utf-8')
os.environ['ASTRO_LANG'] = 'vi'           # the checks read Vietnamese text, whatever the owner's app is set to
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
from PyQt6.QtCore import QEventLoop, Qt
from PyQt6.QtWidgets import QApplication
from astrostudio.gui import theme
from astrostudio.gui.app import MainWindow
app = QApplication(sys.argv[:1]); theme.apply(app)
out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
w = MainWindow(); w.resize(1440, 900); w.show()
def pump(sec):
    t = time.time()
    while time.time() - t < sec:
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 50); time.sleep(0.02)
mode = w.i_mode.checkedId()
try:
    w.rail.select(1); w._set_import_mode(1, rescan=False); w.i_path.setText(sys.argv[1]); w._scan()
    t = time.time()
    while time.time() - t < 90 and w.i_bad.isHidden(): pump(0.1)
    print(f'{time.time() - t:.0f} s:', w.i_bad.title.text(), [Path(b['file']).name + ' ' + b['why'] for b in w.i_bad.entries()], '| ticked', w.i_bad.ticked())
    w.i_bad.list.setCurrentRow(w.i_bad.list.count() - 1); w.i_bad.list.item(w.i_bad.list.count() - 1).setCheckState(Qt.CheckState.Checked)
    pump(1); print('ticked', [Path(f).name for f in w.i_bad.ticked()], '|', w.v_caption.text()); w.grab().save(str(out / 'nhap.png'))
    w.resize(1100, 640); pump(0.3); w.i_bad.list.setFocus(); w.grab().save(str(out / 'nhap_nho.png')); w.resize(1440, 900)
    if sys.argv[3:]:
        w.open_project(sys.argv[3]); w.rail.select(2); pump(1)
        print('check page:', not w.q_bad.isHidden(), w.q_bad.title.text(), '| restack enabled', w.q_restack.isEnabled())
        w.q_bad.list.setCurrentRow(0); w.q_bad.list.item(0).setCheckState(Qt.CheckState.Checked); pump(1)
        print('after a tick: restack enabled', w.q_restack.isEnabled()); w.grab().save(str(out / 'kiem_tra.png'))
        ran = []; w.start_run = lambda *a, **k: ran.append(1); saved = Path(sys.argv[3], 'project.json').read_bytes()
        w._restack(); print('restack asked', ran, '| left out', [Path(f).name for f in w.proj.data['pipeline'][0]['params'].get('skip', [])])
        Path(sys.argv[3], 'project.json').write_bytes(saved)
finally:
    w._set_import_mode(mode, rescan=False)            # the setting is the user's
