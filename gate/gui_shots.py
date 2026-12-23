"""Offscreen self-test: open a project, visit every step, grab screenshots."""
import os, sys, time
os.environ['ASTRO_LANG'] = 'vi'           # the checks read Vietnamese text, whatever the owner's app is set to
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QEventLoop, QTimer
from astrostudio.gui import theme
from astrostudio.gui.app import MainWindow

out = sys.argv[2]
app = QApplication(sys.argv[:1])
theme.apply(app)
w = MainWindow()
w.resize(1440, 900)
w.show()

def pump(sec):
    t = time.time()
    while time.time() - t < sec:
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 50)
        time.sleep(0.02)

pump(0.3)
w.grab().save(f'{out}/0_empty.png')
w.open_project(sys.argv[1])
for i in range(7):
    w.rail.select(i)
    pump(1.0 if i != 5 else 25)
    if i == 5:
        w.b_split.setChecked(True); pump(0.3)
        w.grab().save(f'{out}/5_finish_split.png')
        w.f_mode.button(1).click(); w.b_split.setChecked(False); pump(0.5)
        w.f_rows['neb_k'].set_value(0.45, emit=True); pump(6)
        print('status:', w.f_status.text(), '|', w.v_caption.text())
    w.grab().save(f'{out}/{i}_{["project","import","qc","run","color","finish","export"][i]}.png')
w.resize(1000, 700); pump(0.5)
w.grab().save(f'{out}/7_compact.png')
w.b_log.toggle(); pump(0.3)
w.grab().save(f'{out}/8_log.png')
w._stop_preview()
print('ok')
