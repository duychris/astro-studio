"""Offscreen check of the info bar and the names on the export page: python -s gate/gui_plaque.py
<COPY of a finished deep-sky project that was located> <folder for pictures> [vi|en]"""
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

import numpy as np
from PyQt6.QtWidgets import QApplication, QFileDialog
from astrostudio import plaque
from astrostudio.gui import app as gui_app, theme
from astrostudio.gui.app import MainWindow
from astrostudio.gui.pages import export

out, lang = sys.argv[2], os.environ['ASTRO_LANG']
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
w = MainWindow()
w.resize(1440, 900)
w.show()
bad, runs = [], []
w.start_run = lambda *a, **k: runs.append(a)


def pump(sec):
    t = time.time()
    while time.time() - t < sec:
        app.processEvents()
        time.sleep(.02)


def check(name, ok, info=''):
    print('PASS ' if ok else 'FAIL ', name, info)
    if not ok:
        bad.append(name)


def shots(name):
    for width in (1440, 1100):
        w.resize(width, 900 if width == 1440 else 720)
        pump(.3)
        w.grab().save(f'{out}/{lang}_{name}_{width}.png')
    w.resize(1440, 900)
    pump(.2)


def pick(cb, v):
    cb.setCurrentIndex(cb.findData(v))
    pump(.4)


def saved():
    return json.loads((Path(sys.argv[1]) / 'project.json').read_text(encoding='utf-8'))['pipeline'][-1]['params']


w.open_project(sys.argv[1])
pump(.5)
w.rail.select(6)
pump(.8)
shown = []
real = w._show
w._show = lambda img, *a, **k: (shown.append(img), real(img, *a, **k))[1]
check('off by default, no fields in the way', w.e_bar.currentData() == 'none' and not w.e_names.isChecked() and not w.e_site.isVisible() and w.e_names.isVisible() and not w._bar_params())
w._export()
check('an export without it writes nothing new', 'plaque' not in saved())
shots('bar_off')
pick(w.e_bar, 'light')
check('the fields come with it', all(x.isVisible() for x in (w.e_title_text, w.e_site, w.e_by, w.e_logo)) and not w.b_logo.isVisible())
check('the title it will get is told', 'M 31' in w.e_title_text.placeholderText(), w.e_title_text.placeholderText())
plain = w._bar_plain
check('the picture on screen has the bar', shown and shown[-1].height() > plain.height() and shown[-1].width() == plain.width())
w.e_site.setText('Tà Xùa')
w.e_by.setText('Người thử')
w.e_names.setChecked(True)
pump(.6)
a, b = plaque.pixels(shown[-1])[:plain.height()], plaque.pixels(plain)
part = float((np.abs(a.astype(int) - b).max(2) > 2).mean())
check('names stand on it, the rest is as it was', 0 < part < .05, f'{100 * part:.2f} % of the points')
shots('bar_light')
pick(w.e_bar, 'frame')
shots('bar_frame')
QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: ('', ''))
pick(w.e_logo, 'own')
check('no logo chosen: back to that of the app', w.e_logo.currentData() == 'app')
f = Path(tempfile.mkdtemp()) / 'mine.png'
w.grab().save(str(f))
QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (str(f), ''))
pick(w.e_logo, 'own')
check('a logo of one\'s own', w.e_logo.currentData() == 'own' and plaque.LOGO_FILE.is_file() and w.b_logo.isVisible() and w._bar_params().get('stamp'))
pick(w.e_logo, 'app')
pick(w.e_bar, 'dark')
w._export()
p = saved().get('plaque') or {}
check('the export is told', p.get('kind') == 'dark' and p['names'] and p['site'] == 'Tà Xùa' and p['by'] == 'Người thử' and p['lang'] == lang and len(runs) == 2, p)
w._fill_export()
check('and the page shows it again', w.e_bar.currentData() == 'dark' and w.e_site.text() == 'Tà Xùa' and w.e_names.isChecked())
w.e_fmts['jpg'].setChecked(False)
w.e_fmts['web'].setChecked(False)
check('a TIF alone has no bar', not w.e_bar_box.isEnabled() and shown[-1].height() == plain.height())
w.e_fmts['jpg'].setChecked(True)
w.e_fmts['web'].setChecked(True)
pick(w.e_bar, 'none')
w.e_names.setChecked(False)
pump(.3)
w._export()
check('switched off again, the older projects stay without', saved().get('plaque') == {'kind': 'none'})
t = json.loads(taste['plaque'])
q = saved()
taste['plaque'] = json.dumps({**t, 'kind': 'light', 'since': '2999-01-01'})
w.proj.data['pipeline'][-1]['params'].pop('plaque')
w._fill_export()
check('a project older than the taste keeps its plain export', w.e_bar.currentData() == 'none' and w.e_by.text() == 'Người thử')
taste['plaque'] = json.dumps({**t, 'kind': 'light', 'since': '2000-01-01'})
w._fill_export()
check('a newer one starts with it', w.e_bar.currentData() == 'light')
print(f'{len(bad)} failed' if bad else 'all good')
sys.exit(bool(bad))
