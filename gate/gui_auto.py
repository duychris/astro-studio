"""The 'Tự động' button beside the name of a group of sliders, on a stand-in that only reads the big files of a finished project:
  python -s gate/gui_auto.py <vi|en> <project> <new folder> [window]
Deep sky, Milky Way (mw_layers) or star trails. 'window' = a real window, left open for ten seconds at the end."""
import os
import shutil
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ['ASTRO_LANG'] = sys.argv[1]
real = 'window' in sys.argv
if not real:
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
import numpy as np  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtCore import Qt  # noqa: E402
from PyQt6.QtWidgets import QApplication, QPushButton  # noqa: E402
from astrostudio import autotune  # noqa: E402
from astrostudio.gui import app as A, theme  # noqa: E402
from astrostudio.gui.i18n import tr  # noqa: E402
from astrostudio.gui.pages.finish import AUTO  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')
src, out = Path(sys.argv[2]), Path(sys.argv[3])
out.mkdir(parents=True)
root = out / 'copy'
(root / 'cache').mkdir(parents=True)
shutil.copy(src / 'project.json', root)
for f in [*src.glob('cache/*/*.jpg'), *src.glob('cache/*/*.png')]:
    (root / 'cache' / f.parent.name).mkdir(exist_ok=True)
    shutil.copy(f, root / 'cache' / f.parent.name)
A.QSettings = lambda *_: type('Q', (), {'value': lambda s, k, d=None, **_: d, 'setValue': lambda *_: None})()
A.remember_project = lambda *_: None
app = QApplication(sys.argv[:1])
if not real:
    theme.FONT = 'Segoe UI'                              # offscreen has no 'Segoe UI Variable Text'
theme.apply(app)
w = A.MainWindow(); w.resize(1440, 900); w.show()
bad, got = [], []


def pump(sec, until=lambda: False):
    t = time.time()
    while time.time() - t < sec and not until():
        app.processEvents(); time.sleep(0.01)


def check(what, ok, note=''):
    print('ok  ' if ok else 'FAIL', what, note if not ok or note else '', flush=True)
    if not ok:
        bad.append(what)


w.open_project(str(root)); w.rail.select(5)
pump(90, lambda: w.preview is not None and w.preview.prev is not None and getattr(w, '_last_final', None) is not None)
assert w.preview and w.preview.prev, 'no preview: is the project finished?'
w.preview.ready.connect(lambda final, shown, ms: got.append(np.array(final)))
land = w._land()
stage = land or 'finish'
page = w.land[stage] if land else None
rows = page.rows if land else w.f_rows
keys_of = {g: [k for k in autotune.GROUPS[stage][n] if k in rows] for g, n in AUTO[stage].items()}


def head(g):
    if not land:
        return w.f_heads[g][0]
    i = [x[0] for x in A.LAND[stage][0]].index(g) if hasattr(A, 'LAND') else [x[0] for x in __import__('astrostudio.gui.pages.finish', fromlist=['LAND']).LAND[stage][0]].index(g)
    return page.groups[i][0]


def show(g):
    """the page as a person would have it to see that group"""
    if land:
        i = [h is head(g) for h, *_ in page.groups].index(True)
        b = (page.group or page.view).button(i)
    else:
        b = w.f_view.button(3 if g == tr('Nền trời') else 0)
    if not b.isChecked():
        b.click(); pump(1.5)


def settled():
    """the picture for the values now, at its full preview size"""
    got.clear(); w._request_preview()
    pump(40, lambda: bool(got)); pump(0.6)
    return got[-1]


def press(g):
    """with the keyboard: it must be reachable without a mouse"""
    b = head(g).auto
    got.clear()
    b.setFocus()
    QTest.keyClick(b, Qt.Key.Key_Space)
    pump(60, lambda: w._auto_job is None)
    pump(0.3)


def values():
    return {k: r.value() for k, r in rows.items()}


start = values()
check('opening the project moves nothing', all(r.is_default() or abs(r.value() - float((w.ui_vals.get(k) or 0))) < .006 for k, r in rows.items() if not k.startswith('hsl')) and not w._undo)
buttons = [b for b in (page.page if land else w.f_pages.widget(0)).findChildren(QPushButton) if b.objectName() == 'auto']
check('a button for every group that can be measured, and no other', len(buttons) == len(AUTO[stage]), [b.accessibleName() for b in buttons])
check('each button has a name of its own and says what it moves', len({b.accessibleName() for b in buttons}) == len(buttons) and all(b.toolTip() for b in buttons))
w._defaults(); pump(1.0)
w._reset_edits(w.proj.root)
moved_any = False
for g, keys in keys_of.items():
    show(g)
    h = head(g)
    check(f'{g}: in sight, at least 28 px high, inside the panel', h.isVisible() and h.auto.isVisible() and h.auto.height() >= 28 and h.auto.width() >= h.auto.sizeHint().width(),
          (h.auto.width(), h.auto.height()))
    before, was, n = settled(), values(), len(w._undo)
    press(g)
    now = values()
    changed = [k for k in now if abs(now[k] - was[k]) > .004]
    hidden = [k for k in keys if rows[k].isHidden()]
    check(f'{g}: only its own sliders moved, none out of sight', set(changed) <= set(keys) - set(hidden), {k: now[k] for k in changed})
    if changed:
        moved_any = True
        after = settled()
        check(f'{g}: the picture follows', not np.array_equal(before, after))
        check(f'{g}: one step for undo', len(w._undo) == n + 1)
        w.undo(); pump(0.3)
        check(f'{g}: Ctrl+Z brings every slider back', values() == was)
        w.redo(); pump(0.3)
        check(f'{g}: and forward again', values() == now)
    else:
        check(f'{g}: says that nothing was needed', g in w.f_status.text() and len(w._undo) == n, w.f_status.text())
    n = len(w._undo)
    press(g)
    check(f'{g}: pressed again, nothing changes', values() == now and len(w._undo) == n)
    w.grab().save(str(out / f'{len(list(out.glob("*.png"))) + 1}_{AUTO[stage][g]}.png'))
g = next(iter(keys_of))
show(g)
k = next(x for x in keys_of[g] if not rows[x].isHidden())
b = head(g).auto
b.click()
rows[k].set_value(rows[k].value() + .3, emit=True)
mine = rows[k].value()
pump(60, lambda: w._auto_job is None)
check('a slider dragged during the measuring stays where the hand put it', rows[k].value() == mine)
stored = w._finish_params()
check('what is stored is what the sliders show', all(abs(float(stored.get(x, start.get(x, 0)) or 0) - r.value()) < .006 for x, r in rows.items() if x in stored and x in rows))
if not land:
    show(tr('Ánh sáng'))
    w.f_mode.button(1).click(); pump(0.5)
    rows['exposure'].set_value(2.0, emit=True); settled()
    press(tr('Ánh sáng'))
    check('advanced: whites and blacks are in sight and belong to it', rows['blacks'].isVisible() and abs(rows['exposure'].value()) < 1.3)
    w.f_mode.button(0).click(); pump(0.3)
w.resize(1100, 680); pump(0.6)
check('narrow window: the button is not cut', head(g).auto.width() >= head(g).auto.sizeHint().width())
settled(); w.grab().save(str(out / 'narrow.png'))
assert not (src / 'project.json').read_bytes() == b''
if real:
    pump(10)
w.close(); pump(0.5)
print('all ok' if not bad else f'{len(bad)} failed: {bad}')
sys.stdout.flush()
os._exit(1 if bad else 0)
