"""Offscreen check: header progress while the engine runs a small sharpen project."""
import os, sys, time
os.environ['ASTRO_LANG'] = 'vi'           # the checks read Vietnamese text, whatever the owner's app is set to
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
from PyQt6.QtWidgets import QApplication
from astrostudio.gui import theme
from astrostudio.gui.app import MainWindow
app = QApplication(sys.argv[:1]); theme.apply(app)
w = MainWindow(); w.resize(1440, 900); w.show()
w.open_project(sys.argv[1]); [w.proj.data['state'].pop(k) for k in list(w.proj.data['state']) if k[3:] in ('denoise', 'sharpen')]; w.proj.save()
w.rail.select(3); w.start_run()
t = time.time(); shots = 0; seen = []
while w.proc and time.time() - t < 300:
    app.processEvents(); time.sleep(0.05)
    txt = f'{w.h_pct.text()} | {w.h_status.text()}'
    if not seen or seen[-1] != txt:
        seen.append(txt)
    if shots < 2 and w._real_pct and w._sub > 0.3 * (shots + 1):
        w.grab().save(f'{sys.argv[2]}/progress_{shots}.png'); shots += 1
for x in seen[::max(1, len(seen) // 15)]:
    print(x)
print('final', w.h_status.text())
