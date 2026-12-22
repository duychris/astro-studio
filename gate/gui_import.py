"""Offscreen check of the camera-first Import screen."""
import os, sys, time
os.environ['ASTRO_LANG'] = 'vi'           # the checks read Vietnamese text, whatever the owner's app is set to
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QEventLoop
from astrostudio.gui import theme
from astrostudio.gui.app import MainWindow
app = QApplication(sys.argv[:1]); theme.apply(app)
w = MainWindow(); w.resize(1440, 900); w.show()
def pump(sec):
    t = time.time()
    while time.time() - t < sec:
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 50); time.sleep(0.02)
w.rail.select(1); w.i_path.setText(sys.argv[1]); w._scan()
t = time.time()
while w.scan_result is None and time.time() - t < 60: pump(0.2)
pump(0.5)
print('status:', w.i_status.text()); print('target:', w.i_target.text(), '|', w.i_target_hint.text())
print('pix:', w.i_pix.value(), '| est:', w.i_est.text(), '| dest:', w.i_dest.text())
w.grab().save(sys.argv[2])
