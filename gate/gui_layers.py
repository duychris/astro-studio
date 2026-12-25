"""Offscreen check of the layer buttons on the finish page. Usage (from the repo root), on a COPY of a finished deep-sky project:
  python gate/gui_layers.py <project> <out dir>
Picking a layer must keep the whole picture; 'Chỉ lớp này' shows the layer alone."""
import os, sys, time
os.environ['ASTRO_LANG'] = 'vi'           # the checks read Vietnamese text, whatever the owner's app is set to
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
import numpy as np
from PyQt6.QtWidgets import QApplication
from astrostudio.gui import app as gui_app, theme
from astrostudio.gui.app import LAYERS, MainWindow

out = sys.argv[2]
gui_app.remember_project = lambda *_: None                      # keep test copies out of the user's recent list
app = QApplication(sys.argv[:1])
theme.FONT = 'Segoe UI'                              # offscreen has no 'Segoe UI Variable Text'
theme.apply(app)
w = MainWindow(); w.resize(1440, 900); w.show()
got, bad = [], []


def pump(sec):
    t = time.time()
    while time.time() - t < sec:
        app.processEvents(); time.sleep(0.02)


def act(do, limit=60):
    """do something, wait for its picture: (picture, the view it was drawn as)"""
    got.clear(); do(); t = time.time()
    size = w.preview.prev._crop(w.preview.prev.full).shape       # a half-size draft may come first
    while not (got and got[-1][0].shape == size) and time.time() - t < limit:
        pump(0.05)
    pump(0.6)
    return got[-1] if got else (None, None)


def check(name, ok):
    print('ok  ' if ok else 'FAIL', name)
    if not ok:
        bad.append(name)


w.open_project(sys.argv[1]); pump(0.5)
w.rail.select(5)
t = time.time()
while (w.preview is None or w.preview.prev is None) and time.time() - t < 40:
    pump(0.1)
assert w.preview and w.preview.prev, 'no preview: is the project finished?'
w.preview.ready.connect(lambda final, shown, ms: got.append((np.array(final), shown)))
whole, _ = act(w._request_preview)
KEY = {'ha': ('ha_gain', 0.6), 'rgb': ('rgb_gain', 0.6), 'sky': ('bg_dark', -0.6), 'stars': ('star_scale', 0.6)}
for i, (name, view, _) in enumerate(LAYERS[1:5], 1):                # the sixth, 'Vật': gui_areas.py
    a, shown = act(w.f_view.button(i).click)
    check(f'{name}: whole picture kept', shown == 'final' and np.array_equal(a, whole))
    check(f'{name}: choice of view in sight', w.f_show_box.isVisible() and w.f_show.checkedId() == 0)
    w.grab().save(f'{out}/l{i}_{view}_whole.png')
    k, x = KEY[view]
    b, shown = act(lambda: w.f_rows[k].set_value(x, emit=True))
    check(f'{name}: slider moves the whole picture', shown == 'final' and b is not None and not np.array_equal(b, whole))
    c, shown = act(w.f_show.button(1).click)
    check(f'{name}: layer alone on request', shown == view and w.v_caption.text().startswith(f'Lớp {name}'))
    w.grab().save(f'{out}/l{i}_{view}_alone.png')
    d, shown = act(w.f_show.button(0).click)
    check(f'{name}: back to the whole picture', shown == 'final' and np.array_equal(d, b))
    e, _ = act(w.undo)
    check(f'{name}: undo', np.array_equal(e, whole))
act(w.f_show.button(1).click)
_, shown = act(w.f_view.button(0).click)
check('Ảnh: always the whole picture', shown == 'final' and not w.f_show_box.isVisible())
soft, edge = w.f_rows['soft'], w.f_rows['soft_edge']
check('Độ mềm chi tiết: in sight, off, edge slider waits', soft.isVisible() and soft.value() == 0 and not edge.isEnabled())
a, _ = act(lambda: soft.set_value(1.0, emit=True))
check('Độ mềm chi tiết: changes the picture', not np.array_equal(a, whole) and edge.isEnabled())
b, _ = act(lambda: edge.set_value(0.0, emit=True))
check('Giữ nét mép: changes the picture', not np.array_equal(a, b))
check('both are stored', w._finish_params().get('soft') == 1.0 and w._finish_params().get('soft_edge') == 0.0)
w.f_scroll.ensureWidgetVisible(edge); pump(0.3)
w.grab().save(f'{out}/soft.png')
act(w.undo); c, _ = act(w.undo)
check('Độ mềm chi tiết: undo', np.array_equal(c, whole) and not edge.isEnabled())
w._dirty = False
print('FAILED: ' + ', '.join(bad) if bad else 'all ok')
sys.stdout.flush()
os._exit(bool(bad))
