"""Offscreen check of 'Giữ bụi' on the colour page and of the object mask on the finish page (Nền): python -s gate/gui_dust.py
<COPY of a finished deep-sky project of the 'clean' look> <folder for pictures> [vi|en]"""
import os
import sys
import time
os.environ['ASTRO_LANG'] = sys.argv[3] if len(sys.argv) > 3 else 'vi'
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from PyQt6.QtWidgets import QApplication
from astrostudio import presets
from astrostudio.gui import app as gui_app, theme
from astrostudio.gui.app import LAYERS, MainWindow

out, lang = sys.argv[2], os.environ['ASTRO_LANG']
gui_app.remember_project = lambda *_: None                      # keep test copies out of the user's recent list
app = QApplication(sys.argv[:1])
theme.FONT = 'Segoe UI'                                         # offscreen has no 'Segoe UI Variable Text'
theme.apply(app)
w = MainWindow()
w.resize(1440, 900)
w.show()
got, bad, runs = [], [], []
w.start_run = lambda *a, **k: runs.append(a)                    # what the button writes is looked at, nothing is run


def pump(sec):
    t = time.time()
    while time.time() - t < sec:
        app.processEvents()
        time.sleep(.02)


def act(do, limit=60):
    """do something, wait for its picture: (picture, the view it was drawn as)"""
    got.clear()
    do()
    t = time.time()
    size = w.preview.prev._crop(w.preview.prev.full).shape
    while not (got and got[-1][0].shape == size) and time.time() - t < limit:
        pump(.05)
    pump(.6)
    return got[-1] if got else (None, None)


def check(name, ok, info=''):
    print('PASS ' if ok else 'FAIL ', name, info)
    if not ok:
        bad.append(name)


def shots(name):
    for width in (1440, 1100):
        w.resize(width, 900 if width == 1440 else 720)
        pump(.4)
        w.grab().save(f'{out}/{lang}_{name}_{width}.png')
    w.resize(1440, 900)
    pump(.3)


names = lambda: [s['stage'] for s in w.proj.data['pipeline']]  # noqa: E731
at = lambda n: w.proj.data['pipeline'][w.proj.index_of(n)].get('params', {})  # noqa: E731
w.open_project(sys.argv[1])
pump(.5)
was = [dict(s) for s in __import__('copy').deepcopy(w.proj.data['pipeline'])]

# ---- the colour page
w.rail.select(4)
pump(.5)
check('colour page: the project shows the way it was made with', w.c_method.currentData() == at('bge').get('method', 'subsky') and w.c_flat.isVisible())
shots('colour_before')
w.c_method.setCurrentIndex(w.c_method.findData('dust'))
pump(.2)
check('keep dust: nothing else to set', not any(x.isVisible() for x in (w.c_degree, w.c_smooth, w.c_flat, w.c_flat_help)) and w.c_method_help.text() != '')
shots('colour_dust')
w._apply_bge()
n = names()
check('keep dust: written into the project, after the stars are out', runs and at('bge') == {'method': 'dust'} and n[n.index('starnet') + 1] == 'flatten_bg'
      and at('flatten_bg') == {'method': 'dust'} and at('finish').get('flatten') is False)
w._fill_color()
check('keep dust: and shown again', w.c_method.currentData() == 'dust' and w.c_flat.isChecked() == any(s['stage'] == 'flatten_bg' for s in was) and not w.c_flat.isVisible())
w._apply_bge()
check('keep dust: pressed twice, one step', names().count('flatten_bg') == 1)
was[names().index('bge')]['params'].setdefault('degree', 1)                                    # what the button writes down for this way
w.c_method.setCurrentIndex(w.c_method.findData('subsky'))
w._apply_bge()
check('keep dust: back to the polynomial, the project is as it was', w.proj.data['pipeline'] == was, '' if w.proj.data['pipeline'] == was else str([a for a, b in zip(w.proj.data['pipeline'], was) if a != b])[:300])

# ---- the finish page
w.rail.select(5)
t = time.time()
while (w.preview is None or w.preview.prev is None) and time.time() - t < 40:
    pump(.1)
assert w.preview and w.preview.prev, 'no preview: is the project finished?'
w.preview.ready.connect(lambda final, shown, ms: got.append((np.array(final), shown)))
whole, _ = act(w._request_preview)
sky = [x[1] for x in LAYERS].index('sky')
a, shown = act(w.f_view.button(sky).click)
faint, edge = w.f_rows['obj_faint'], w.f_rows['obj_edge']
check('object mask: both sliders at 0, the picture as it was', faint.isVisible() and faint.value() == 0 and edge.value() == 0 and np.array_equal(a, whole))
a, shown = act(lambda: w.f_mask.setChecked(True))
red = float((a[..., 0] - a[..., 1]).mean())
check('object mask: shown on request', shown == 'mask' and red > .005, f'{red:.3f}')
shots('mask_0')
b, shown = act(lambda: faint.set_value(.6, emit=True))
more = float((b[..., 0] - b[..., 1]).mean())
check('object mask: the slider takes in more', shown == 'mask' and more > 1.2 * red, f'{red:.3f} -> {more:.3f}')
shots('mask_60')
c, shown = act(lambda: w.f_mask.setChecked(False))
check('object mask: hidden again, the picture itself', shown == 'final' and not np.array_equal(c, b))
act(lambda: w.f_mask.setChecked(True))
d, shown = act(w.f_view.button(0).click)
check('object mask: never over another layer', shown == 'final' and np.array_equal(d, c) and not w.f_mask.isVisible())
kept = w._params() if hasattr(w, '_params') else __import__('astrostudio.gui.pages.finish', fromlist=['x']).params_from_ui(w.ui_vals)
check('object mask: goes into the project with the rest', abs(kept.get('obj_faint', 0) - .6) < 1e-6 and 'f_mask' not in kept)
old = {**w.ui_vals, 'look': ''}
w.ui_vals = old
w.f_view.button(sky).click()
w._show_rows()
check('object mask: not offered in the looks of older projects, which do not read it', not faint.isVisible() and not w.f_mask.isVisible())
# ---- the note about a sky that still changes colour
rec = w.proj.data['state'][w.proj.stage_id(w.proj.index_of('finish') - 1)]['art']
line = w.proj.data['pipeline']
keep = [s for s in line if s['stage'] != 'flatten_bg']
way = next(s for s in line if s['stage'] == 'bge')['params']
way['method'] = 'subsky'
auto = [{'stage': 'bge', 'params': {'method': 'astro'}} if s['stage'] == 'bge' else s for s in keep]
seen = {}
for name, pl, left in (('uneven', keep, [16.8, 13.5]), ('even', keep, [4.6, 2.2]), ('older', keep, None), ('astro', auto, [4.3, 7.8]), ('flattened', keep[:-2] + [{'stage': 'flatten_bg', 'params': {}}] + keep[-2:], [16.8, 13.5])):
    seen[name] = presets.sky_uneven(pl, {'sky_left': left} if left else {})
check('sky note: only where colour was left and nothing flattens it later, and not to a project on that way already', seen == {'uneven': True, 'even': False, 'older': False, 'astro': False, 'flattened': False}, str(seen))
if len(keep) == len(line):
    for left in ([4.6, 2.2], [16.8, 13.5]):
        rec['sky_left'] = left
        w._enter_finish()
        pump(.5)
        check(f'sky note: {left}', w.f_sky.isVisible() == (left[1] > 6))
    shots('sky_note')
    w.f_sky.findChild(type(w.b_colour)).click()
    pump(.4)
    check('sky note: its button opens the colour page', w.stack.currentIndex() == 4)
print(len(bad), 'failed')
w.close()
sys.stdout.flush()
os._exit(bool(bad))
