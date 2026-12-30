"""Offscreen check that the export page shows the picture as it was left on the finish page, before anything is run again:
python -s gate/gui_export_view.py <COPY of a finished project, exported once> <folder for pictures> [vi|en] [edit|later|crop]
Without the last word all three parts run; each part leaves its edits in the copy, so side by side they need a copy each."""
import json
import os
import sys
import tempfile
import time
os.environ['ASTRO_LANG'] = sys.argv[3] if len(sys.argv) > 3 else 'vi'
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pathlib import Path

import cv2
import numpy as np
from PyQt6.QtWidgets import QApplication
from astrostudio import plaque, preview
from astrostudio.gui import app as gui_app, theme
from astrostudio.gui.app import MainWindow
from astrostudio.gui.common import _qimage_rgb
from astrostudio.gui.pages import export
from astrostudio.gui.pages.finish import LAND

root, out, lang = sys.argv[1], sys.argv[2], os.environ['ASTRO_LANG']
FINISH = ('finish', *LAND)
parts = sys.argv[4:] or ['edit', 'later', 'crop']
saved = (Path(root) / 'project.json').read_text(encoding='utf-8')
for kind in (preview.FinishPreview, preview.LayersPreview):     # a smaller picture: it is drawn in a second, not in four
    kind.__init__.__defaults__ = tuple(700 if d in (1200, 1600) else d for d in kind.__init__.__defaults__)
plaque.LOGO_FILE = Path(tempfile.mkdtemp()) / 'logo.png'        # never the user's own


class Taste(dict):                                              # nor what the user has chosen before
    def setValue(self, k, v):
        self[k] = v

    def value(self, k, d=None):
        return self.get(k, d)


taste = Taste()
export.settings = lambda: taste
gui_app.remember_project = lambda *_: None
app = QApplication(sys.argv[:1])
theme.FONT = 'Segoe UI'
theme.apply(app)
bad = []


def pump(until, sec=40):
    """-> True as soon as until() holds"""
    t = time.time()
    while time.time() - t < sec:
        app.processEvents()
        if until():
            return True
        time.sleep(.01)
    return False


def rest(sec):
    pump(lambda: False, sec)


def check(name, ok, info=''):
    print('PASS ' if ok else 'FAIL ', name, info, flush=True)
    if not ok:
        bad.append(name)


def seen(w):
    return None if w.viewer.after is None else _qimage_rgb(w.viewer.after) * 255


def far(a, b, bar=False):
    """mean difference of two pictures in steps of 255; bar: b has the info bar under it"""
    if a is None or b is None:
        return 999.0
    h, wd = a.shape[:2]
    if bar:
        b = b[:round(h * b.shape[1] / wd)]
    if abs(b.shape[0] / b.shape[1] - h / wd) > .01:
        return 999.0                                            # another crop
    return float(np.abs(cv2.resize(b, (wd, h), interpolation=cv2.INTER_AREA) - a).mean())


def edited(w):
    """the finish page has drawn what its sliders say"""
    p = w.preview
    return p is not None and p.prev is not None and w._last_final is not None and not w._debounce.isActive() and not p._want and p.drawn.get('exposure') == w.ui_vals['exposure']


def opened():
    """the project as it was given, exported without the bar"""
    w = MainWindow()
    w.start_run = lambda *a, **k: None
    w.resize(1440, 900)
    w.show()
    w.open_project(root)
    return w


def leave(w):
    w._stop_preview()
    w.close()


def stored(**vals):
    """the project as it was given, the bar off, and these values of the finish step"""
    d = json.loads(saved)
    for s in d['pipeline']:
        if s['stage'] in FINISH:
            s['params'].update(vals)
        elif s['stage'] == 'export':
            s['params']['plaque'] = {'kind': 'none'}
    (Path(root) / 'project.json').write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8')
    return next(s['params'] for s in d['pipeline'] if s['stage'] in FINISH)


def finish_page(w):
    w.rail.select(5)
    pump(lambda: edited(w))
    rest(.4)
    return seen(w)


def move(w, by):
    w._slider_changed('exposure', w.ui_vals['exposure'] + by)
    pump(lambda: edited(w))
    rest(.4)
    return seen(w)


def told(w, a):
    return f'{far(a, seen(w)):.1f} of 255 · {w.v_caption.text()}'


if 'edit' in parts:
    stored()
    w = opened()
    old = finish_page(w)
    new = move(w, -1.2)
    check('the slider changes the picture', 8 < far(old, new) < 999, f'{far(old, new):.1f} of 255')
    w.grab().save(f'{out}/{lang}_export_view_finish.png')
    w.rail.select(6)
    check('export page: the edited picture, at once', far(new, seen(w)) < 1, told(w, new))
    rest(1)
    check('and it stays', far(new, seen(w)) < 1, told(w, new))
    w.view_actual()
    check('100 % does not bring the old one back', far(new, seen(w)) < 1, told(w, new))
    if not w._is_video_export():
        w.e_bar.setCurrentIndex(w.e_bar.findData('dark'))
        rest(.4)
        b = seen(w)
        check('the same with the info bar', b.shape[0] / b.shape[1] > new.shape[0] / new.shape[1] + .03 and far(new, b, bar=True) < 2, f'{far(new, b, bar=True):.1f} of 255')
        w.grab().save(f'{out}/{lang}_export_view_export.png')
        w.e_bar.setCurrentIndex(w.e_bar.findData('none'))
        rest(.4)
        check('and with the bar off again', far(new, seen(w)) < 1, told(w, new))
    if w._land() == 'mw_layers':
        w.rail.select(5)
        q = w.land['mw_layers']
        q.view.button(1).click()
        q.solo.click()
        pump(lambda: far(new, seen(w)) > 4, 8)
        rest(.4)
        w.rail.select(6)
        check('one region alone was shown there: not here', seen(w) is None, w.viewer.empty_text)
        pump(lambda: far(new, seen(w)) < 1, 8)
        check('but the whole picture', far(new, seen(w)) < 1, told(w, new))
        w.rail.select(5)
        pump(lambda: far(new, seen(w)) > 4, 8)
        check('back there: the region again', far(new, seen(w)) > 4, told(w, new))
    leave(w)

if 'later' in parts:                                             # the project is opened another day, straight at the export page
    p = stored()
    p = stored(exposure=p.get('exposure', 0) - 1.2)
    w = opened()
    w.rail.select(6)
    rest(.05)
    check('opened later: nothing old while it is drawn', seen(w) is None, w.viewer.empty_text)
    pump(lambda: seen(w) is not None)
    rest(.4)
    here = seen(w)
    there = finish_page(w)
    check('then the edited picture', far(there, here) < 1, f'{far(there, here):.1f} of 255')
    leave(w)

if 'crop' in parts:
    stored()
    w = opened()
    w.rail.select(6)
    rest(.4)
    ran = seen(w)
    whole = finish_page(w)
    w.rail.select(6)
    rest(.4)
    check('nothing edited: the export page shows a file', w.preview is not None and not w._export_live and far(whole, seen(w)) < 4, told(w, whole))
    check('the same one as at first', far(ran, seen(w)) == 0, told(w, ran))
    w.rail.select(5)
    rest(.4)
    w._before_edit('crop')
    w.crop_cut = [.3, .05, .1, .05]
    w._show_final(keep_view=False)
    cut = seen(w)
    check('the crop is another', far(whole, cut) == 999)
    w.rail.select(6)
    rest(.4)
    check('and is seen here too', far(cut, seen(w)) < 4, told(w, cut))
    leave(w)

(Path(root) / 'project.json').write_text(saved, encoding='utf-8')
print(f'{len(bad)} failed' if bad else 'all good')
sys.stdout.flush()
os._exit(bool(bad))
