"""Offscreen check of the finish page: familiar sliders, hue-band mixer, detail mode."""
import os, sys, time
os.environ['ASTRO_LANG'] = 'vi'           # the checks read Vietnamese text, whatever the owner's app is set to
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
from PyQt6.QtWidgets import QApplication, QScrollArea
from astrostudio.gui import theme
from astrostudio.gui.app import MainWindow, params_from_ui

out = sys.argv[2]
app = QApplication(sys.argv[:1])
theme.apply(app)
w = MainWindow(); w.resize(1440, 900); w.show()


def pump(sec):
    t = time.time()
    while time.time() - t < sec:
        app.processEvents(); time.sleep(0.02)


w.open_project(sys.argv[1]); pump(0.5)
w.rail.select(5); pump(6)
w.grab().save(f'{out}/f1_auto_default.png')
for k, v in [('exposure', 0.4), ('contrast', 0.3), ('vibrance', 0.4), ('obj_lift', 0.6), ('bg_dark', 0.35),
             ('star_reduce', 0.5)]:
    w.f_rows[k].set_value(v, emit=True)
w.f_bands.select('blue'); w.f_rows['hsl_s'].set_value(0.6, emit=True)
w.f_bands.select('red'); w.f_rows['hsl_s'].set_value(0.3, emit=True); w.f_rows['hsl_l'].set_value(0.2, emit=True)
pump(6)
import json; json.dump(params_from_ui(w.ui_vals), open(f'{out}/f_params.json','w'), default=str); print('saved params')
w.grab().save(f'{out}/f2_auto_edited.png')
sc = w.stack.currentWidget()
sc = sc if isinstance(sc, QScrollArea) else sc.findChild(QScrollArea)
sc.verticalScrollBar().setValue(sc.verticalScrollBar().maximum()); pump(0.3)
w.grab().save(f'{out}/f3_auto_bottom.png')
w.f_mode.button(1).click(); sc.verticalScrollBar().setValue(0); pump(0.5)
w.grab().save(f'{out}/f4_detail.png')
print('status', w.f_status.text())
