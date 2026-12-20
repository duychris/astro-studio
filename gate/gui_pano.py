"""Offscreen check of the pano screens. Usage (from the repo root):
  python gate/gui_pano.py import <RAW folder> <out dir>
  python gate/gui_pano.py project <finished pano project> <out dir>      (QC, run, colour and finish pages)"""
import os, sys, time
from pathlib import Path
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding='utf-8')
from PyQt6.QtCore import QEventLoop, QSettings
from PyQt6.QtWidgets import QApplication
from astrostudio.gui import theme
from astrostudio.gui.app import MainWindow

what, src, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
saved = {k: QSettings('AstroStudio', 'AstroStudio').value(k) for k in ('import_mode', 'recent')}
app = QApplication(sys.argv[:1])
theme.apply(app)
w = MainWindow()
w.resize(1440, 900)
w.show()


def pump(sec, until=lambda: False):
    t = time.time()
    while time.time() - t < sec and not until():
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 50)
        time.sleep(0.02)


def shot(name):
    pump(0.4)
    w.grab().save(str(out / f'{name}.png'))


try:
    if what == 'import':
        w.import_path(src)
        pump(60, lambda: w.scan_result is not None)
        print('pano recognised:', w.scan_result.get('pano'), '| box ticked:', w.i_pano.isChecked())
        print(w.i_status.text(), '|', w.i_est.text())
        shot('import_pano')
        w.i_pano.click()
        shot('import_plain')
    else:
        w.open_project(src)
        for i, name in ((2, 'qc'), (3, 'run'), (4, 'color'), (5, 'finish')):
            w.rail.select(i)
            if i == 5:
                t = time.time()
                pump(90, lambda: w.v_caption.text().startswith('Xem trước'))
                print(f'preview after {time.time() - t:.0f} s:', w.v_caption.text())
            shot(name)
        w.land['pano_finish'].view.button(1).click()
        pump(40, lambda: w.v_caption.text().startswith('Đường'))
        shot('finish_line')
        w.land['pano_finish'].view.button(0).click()
        w.land['pano_finish'].rows['sky_ev'].set_value(0.7, emit=True)
        w.land['pano_finish'].rows['ground_ev'].set_value(1.0, emit=True)
        pump(3)
        print('after sliders:', w.v_caption.text())
        shot('finish_brighter')
        w.resize(1000, 700)
        shot('finish_small')
        w._stop_preview()
finally:
    for k, v in saved.items():
        QSettings('AstroStudio', 'AstroStudio').setValue(k, v)
