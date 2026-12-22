"""Offscreen check of the region sliders ('mw_layers'). Usage (from the repo root), on a COPY of a project run up to 'starnet':
  python gate/gui_regions.py <project> <out dir>"""
import os
import sys
import time
from pathlib import Path
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding='utf-8')
from PyQt6.QtCore import QEventLoop, QSettings  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402
from astrostudio.gui import app as A  # noqa: E402
from astrostudio.gui import theme  # noqa: E402

proj, out = sys.argv[1], Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
saved = {k: QSettings('AstroStudio', 'AstroStudio').value(k) for k in ('import_mode', 'recent')}
app = QApplication(sys.argv[:1])
theme.apply(app)
w = A.MainWindow()
w.resize(1440, 900)
w.show()
fails = []


def pump(sec, until=lambda: False):
    t = time.time()
    while time.time() - t < sec and not until():
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 50)
        time.sleep(0.01)


def drawn(fn):
    """do something, wait for the picture that follows"""
    seen = []
    on = lambda a, view, ms: seen.append((time.time(), a, view))  # noqa: E731
    w.preview.ready.connect(on)
    fn()
    pump(20, lambda: seen and time.time() - seen[-1][0] > .6)
    w.preview.ready.disconnect(on)
    return seen[-1][1].copy(), seen[-1][2]


def shot(name):
    pump(.3)
    w.grab().save(str(out / f'{name}.png'))


try:
    w.open_project(proj)
    w.rail.select(5)
    pump(90, lambda: w.v_caption.text().startswith('Xem trước'))
    print(w.v_caption.text(), '| Ha:', w.preview.prev.has_ha)
    q = w.land['mw_layers']
    base, _ = drawn(w._request_preview)
    shot('0_Ảnh')
    for i, (name, view) in enumerate(A.REGION_VIEWS):
        q.view.button(i).click()
        pump(1.2)
        shown = [k for k, r in q.rows.items() if not r.isHidden()]
        if shown != [s[0] for s in A.REGION_SLIDERS[i][1]]:
            fails.append(f'{name}: {shown}')
        for key in shown:
            s = next(s for s in A.REGION_SLIDERS[i][1] if s[0] == key)
            y, _ = drawn(lambda: q.rows[key].set_value(s[2] if w.ui_vals[key] != s[2] else s[3], emit=True))
            d = abs(y - base).mean() * 255
            print(f'{name:8s} {key:18s} {d:.2f}')
            if d < .01 and not (key.startswith('ha') and not w.preview.prev.has_ha):
                fails.append(f'{key}: nothing changed')
            if '•' not in q.view.button(i).text():
                fails.append(f'{key}: no dot on {name}')
            drawn(w.undo)                       # wait for it: a late picture must not be taken for the next one
        if i:
            _, v = drawn(q.solo.click)
            if v != view:
                fails.append(f'{name}: drew {v}')
            shot(f'{i}_{name}')
            drawn(q.solo.click)
    pump(1)
    if w._finish_params() != {}:
        fails.append(f'after undo: {w._finish_params()}')
    q.view.button(1).click()
    drawn(lambda: q.rows['mw'].set_value(.8, emit=True))
    w.resize(1100, 640)
    shot('small')
    w._stop_preview()
finally:
    for k, v in saved.items():
        QSettings('AstroStudio', 'AstroStudio').setValue(k, v)
print('FAILED ' + '; '.join(fails) if fails else 'ok')
sys.exit(1 if fails else 0)
