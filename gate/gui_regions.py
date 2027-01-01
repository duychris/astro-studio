"""Offscreen check of the region sliders ('mw_layers'). Usage (from the repo root), on a COPY of a project run up to 'starnet':
  python gate/gui_regions.py <project> <out dir>"""
from collections import deque
import os
import sys
import threading
import time
from pathlib import Path
os.environ['ASTRO_LANG'] = 'vi'           # the checks read Vietnamese text, whatever the owner's app is set to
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
    seen, prev = [], w.preview.prev
    if not hasattr(prev, '_rendered'):                      # pair each picture with its own params across threads
        plain_render, prev._rendered, prev._lock = prev.render, deque(), threading.Lock()

        def render(p, view='final'):
            params = dict(p)
            out = plain_render(p, view)
            with prev._lock:
                prev._rendered.append((id(out[0]), out[0], params, view))
                while len(prev._rendered) > 8:
                    prev._rendered.popleft()
            return out
        prev.render = render

    def on(a, view, ms):
        with prev._lock:
            for i, (aid, _, params, _) in enumerate(prev._rendered):
                if aid == id(a):
                    for _ in range(i + 1):
                        prev._rendered.popleft()
                    seen.append((params, a, view))
                    return
    w.preview.ready.connect(on)
    fn()
    pump(30, lambda: seen and not w._debounce.isActive() and not w.preview._ev.is_set() and
         seen[-1][0] == dict(w.ui_vals) and seen[-1][2] == w._land_view())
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
    start = w._finish_params()                               # the owner may have edited this project already
    plain, _ = drawn(w._request_preview)
    shot('0_Ảnh')
    for i, (name, view) in enumerate(A.REGION_VIEWS):
        if view == 'land' and q.view.button(i).isHidden() == w.preview.prev.has_land:
            fails.append(f'{name}: button hidden {q.view.button(i).isHidden()}, project has ground {w.preview.prev.has_land}')
        if q.view.button(i).isHidden():         # no ground painted: nobody can reach these sliders
            print(f'{name:8s} hidden, project has ground: {w.preview.prev.has_land}')
            continue
        q.view.button(i).click()
        pump(1.2)
        shown = [k for k, r in q.rows.items() if not r.isHidden()]
        rows = [s[0] for s in A.REGION_SLIDERS[i][1]]
        hidden = {f'{b}_{n}' for b in q.hues for n, *_ in A.HUE_BANDS if n}
        if shown != [k for k in rows if k not in hidden]:
            fails.append(f'{name}: {shown}')
        for key in rows:
            base = next((b for b in q.hues if key.startswith(b)), None)
            if base:                                    # choose the colour first; only its slider may show
                q.hues[base].select(key[len(base) + 1:])
                pump(.1)
                if [k for k in rows if k.startswith(base) and not q.rows[k].isHidden()] != [key]:
                    fails.append(f'{key}: not the only colour slider')
            first = {'bge_amount': 'bge', 'mw_span': 'mw', 'ha_span': 'ha_gain'}.get(key) or (key.replace('guard', 'sat') if key.endswith('guard') else None)
            if first:                                   # acts only on colour that is being added, on a region that is being worked on, or while its tick box is on
                b = first
                if key == 'bge_amount' and q.rows[key].isEnabled():
                    fails.append('bge_amount: can be dragged while background extraction is off')
                ref, _ = drawn(lambda: q.rows[b].set_value(1, emit=True))
            s = next(s for s in A.REGION_SLIDERS[i][1] if s[0] == key)
            y, _ = drawn(lambda: q.rows[key].set_value(s[2] if w.ui_vals[key] != s[2] else s[3], emit=True))
            d = abs(y - (ref if first else plain)).max() * 255                # a nebula is a few points: not the mean
            print(f'{name:8s} {key:18s} {d:.2f}')
            if d < .5 and not (key.startswith('ha') and not w.preview.prev.has_ha) and not (base and key != base):   # a hue may be missing
                fails.append(f'{key}: nothing changed')
            if '•' not in q.view.button(i).text():
                fails.append(f'{key}: no dot on {name}')
            drawn(w.undo)                       # wait for it: a late picture must not be taken for the next one
            if first:
                drawn(w.undo)
            if base:
                q.hues[base].select('')
        if i:
            _, v = drawn(q.solo.click)
            if v != view:
                fails.append(f'{name}: drew {v}')
            shot(f'{i}_{name}')
            drawn(q.solo.click)
    pump(1)
    if w._finish_params() != start:
        fails.append(f'after undo: {w._finish_params()}')
    q.view.button(1).click()
    drawn(lambda: q.rows['mw'].set_value(.8, emit=True))
    w.resize(1100, 640)
    low = []
    t = time.time()
    while time.time() - t < 1.5:                        # no moment with the rows squeezed into each other
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 5)
        low.append(min(r.height() - r.minimumSizeHint().height() for r in q.rows.values() if not r.isHidden()))
    if min(low) < 0:
        fails.append(f'small window: rows squeezed by {-min(low)} px')
    shot('small')
    w._stop_preview()
finally:
    for k, v in saved.items():
        QSettings('AstroStudio', 'AstroStudio').setValue(k, v)
print('FAILED ' + '; '.join(fails) if fails else 'ok')
sys.exit(1 if fails else 0)
