"""Offscreen check: the Import screen tells a mosaic by itself.
    & $py -s gate/gui_mosaic.py <folder with raw frames of several fields> <out folder> [solved stack.fits ...]"""
import os, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding='utf-8')
os.environ['ASTRO_LANG'] = 'vi'           # the checks read Vietnamese text, whatever the owner's app is set to
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QEventLoop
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
    while w.scan_result is None and time.time() - t < 60: pump(0.1)
    pump(0.3); w.grab().save(str(out / 'dang_xem.png'))
    print('waiting:', w.i_mosaic_help.text(), '| create enabled:', w.b_create.isEnabled())
    while w._mosaic_busy and time.time() - t < 120: pump(0.1)
    pump(0.5); print(f'{time.time() - t:.0f} s: goal', w.i_goal.checkedButton().text(), '>', w.i_join.checkedButton().text(), '|', w.i_mosaic_help.text(), '| create enabled:', w.b_create.isEnabled())
    w.grab().save(str(out / 'raw.png'))
    was = w._goal(); w.i_goal.button(0).click(); pump(0.2); print('Deep-sky:', w.i_mosaic_help.text()); w.grab().save(str(out / 'deep_sky.png')); w.i_goal.button(was).click()
    w.resize(1100, 640); pump(0.3); w.grab().save(str(out / 'raw_nho.png')); w.resize(1440, 900)
    if sys.argv[3:]:
        w._set_import_mode(0, rescan=False); w._open_many(sys.argv[3:]); pump(4)
        print('stacks:', w.s_status.text(), '| mode', w.s_frame.checkedId()); w.grab().save(str(out / 'stacks.png'))
finally:
    w._set_import_mode(mode, rescan=False)            # the setting is the user's
