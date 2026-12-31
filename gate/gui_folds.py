"""Offscreen check of the finish page: groups of sliders fold away and are remembered, grey sliders say why.
python -s gate/gui_folds.py <COPY of a finished deep-sky project> <folder for pictures> [vi|en]"""
import os
import sys
import time
os.environ['ASTRO_LANG'] = sys.argv[3] if len(sys.argv) > 3 else 'vi'
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PyQt6.QtWidgets import QApplication
from astrostudio.gui import app as A, common, theme

store, bad = {}, []
Q = type('Q', (), {'value': lambda s, k, d=None, **_: store.get(k, d), 'setValue': lambda s, k, v: store.__setitem__(k, v), 'remove': lambda s, k: store.pop(k, None)})
A.QSettings = common.QSettings = lambda *_: Q()
A.remember_project = lambda *_: None
app = QApplication(sys.argv[:1])
theme.FONT = 'Segoe UI'
theme.apply(app)


def pump(sec):
    t = time.time()
    while time.time() - t < sec:
        app.processEvents()
        time.sleep(.01)


def check(name, ok, info=''):
    print('PASS ' if ok else 'FAIL ', name, info)
    if not ok:
        bad.append(name)


def window():
    w = A.MainWindow()
    w.resize(1440, 900)
    w.show()
    w.open_project(sys.argv[1])
    pump(.3)
    w.rail.select(5)
    pump(.5)
    w.f_view.button(0).click()
    pump(.2)
    return w


w = window()
rows = lambda: {k for k, r in w.f_rows.items() if r.isVisible()}  # noqa: E731
high = lambda: w.f_scroll.widget().sizeHint().height()  # noqa: E731
names = [g for g, h in w.f_folds.items() if h.isVisible()]
all_, was = rows(), high()
check('folds: all open at first, five groups', len(names) == 5 and not store.get('finish_folded') and {'exposure', 'temp', 'hsl_h', 'soft'} <= all_, names)
w.grab().save(f'{sys.argv[2]}/folds_open.png')
w.f_folds[names[1]].click()
pump(.1)
check('folds: a click hides that group and no other', 'temp' not in rows() and not w.f_pick.isVisible() and {'exposure', 'hsl_h', 'soft'} <= rows())
for g in names[2:]:
    w.f_folds[g].click()
pump(.2)
check('folds: four closed groups leave one screen', high() < 700 < was and not w.f_curve.body.isVisible() and w.f_curve.isVisible() and not w.f_bands.isVisible(), f'{was} -> {high()} px')
w.f_rows['temp'].set_value(.3, emit=True)
pump(.1)
head = w.f_folds[names[1]]
check('folds: a closed group shows that something in it was moved', head.text().endswith('•') and ',' in head.accessibleName() and not w.f_folds[names[4]].text().endswith('•'), head.text())
w.grab().save(f'{sys.argv[2]}/folds_closed.png')
w.f_view.button(3).click()
pump(.2)
one = [h for h in w.f_folds.values() if h.isVisible()]
check('folds: a layer of its own has nothing to fold', 'bg_dark' in rows() and len(one) == 1 and one[0].text() == one[0].name)
w2, w = w, window()
check('folds: remembered by the next window', 'temp' not in rows() and 'exposure' in rows() and w.f_folds[names[1]].closed)
for g in names[1:]:
    w.f_folds[g].click()
pump(.2)
check('folds: opened again, as it was', rows() == all_ and abs(high() - was) < 3 and store['finish_folded'] == [])
soft = w.f_rows['soft_edge']
w.f_rows['soft'].set_value(0., emit=True)
pump(.2)
why = soft.sl.toolTip()
w.f_rows['soft'].set_value(.5, emit=True)
pump(.2)
check('grey slider: says what wakes it, then its own tip again', soft.isEnabled() and bool(why) and soft.sl.toolTip() != why, why)
print(len(bad), 'failed')
sys.stdout.flush()
os._exit(bool(bad))
