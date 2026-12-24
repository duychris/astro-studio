"""Does the picture follow the hand? Drags sliders in the real window and counts the new pictures painted before the button is let go.
Opens a window (add --hidden for none). Usage (from the repo root), on a COPY of a project run up to the finishing step:
  python -s gate/gui_drag.py <project> [slider ...] [--framing] [--hidden] [--start '{"mw": 0.4}'] [--report] [--debug]
--framing: the sliders of 'Kiểm tra khung' of a panorama. --start: sliders that are set already. --report: only print the figures.
--debug: every picture that was drawn, and where the threads stand when none comes. Run it alone: it measures time."""
import faulthandler
import json
import os
import sys
import threading
import time
from pathlib import Path
os.environ['ASTRO_LANG'] = 'vi'
args = [a for a in sys.argv[1:]]
start = json.loads(args.pop(args.index('--start') + 1)) if '--start' in args else {}
flags = {a for a in args if a.startswith('--')}
args = [a for a in args if not a.startswith('--')]
if '--hidden' in flags:
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np  # noqa: E402
from PyQt6.QtCore import QCoreApplication, QEvent, QEventLoop, QPointF, QSettings, Qt  # noqa: E402
from PyQt6.QtGui import QMouseEvent  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402
from astrostudio.gui import app as A  # noqa: E402
from astrostudio.gui import theme  # noqa: E402
from astrostudio import panophotos  # noqa: E402
panophotos.sharpness = lambda *_, **__: {}               # it would be kept in the project, which is only read

SECONDS, HZ = 3.0, 125                    # one drag, and how often a mouse reports
FPS, LAG = 8, 400                         # the least pictures a second, and the longest wait (ms) for one. Before 0.3.8: 2 and 850
saved = {k: QSettings('AstroStudio', 'AstroStudio').value(k) for k in ('import_mode', 'recent')}
app = QApplication(sys.argv[:1])
app.setApplicationName(A.APP_NAME)
theme.apply(app)
w = A.MainWindow()
w._commit_finish = lambda: None           # nothing of this is written to the project
w.resize(1440, 900)
w.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
w.show()
DEBUG = '--debug' in flags
FRAMING = '--framing' in flags
fails = []


def pump(sec, until=lambda: False):
    t = time.time()
    while time.time() - t < sec and not until():
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents | QEventLoop.ProcessEventsFlag.WaitForMoreEvents, 20)


def drag(row):
    """-> pictures painted while the button was down, the longest wait (ms) between two and when (s), ms the window spent on one move, ms from
    letting go to the fine picture"""
    sl, v = row.sl, w.viewer
    painted, spent, free = [], [], threading.Event()
    free.set()
    old_paint, old_move, old_release = v.paintEvent, sl.mouseMoveEvent, sl.mouseReleaseEvent
    done, was = threading.Event(), v.after

    def paint(e):
        old_paint(e)
        if v.after is not None and (not painted or painted[-1][1] is not v.after):
            painted.append((time.perf_counter(), v.after))

    def move(e):
        t = time.perf_counter()
        old_move(e)
        spent.append((time.perf_counter() - t) * 1000)
        free.set()

    def release(e):
        old_release(e)
        done.set()

    v.paintEvent, sl.mouseMoveEvent, sl.mouseReleaseEvent = paint, move, release
    log = {'asked': [], 'drawn': []}
    if DEBUG and not FRAMING:
        req = w.preview.request
        w.preview.request = lambda *a, **k: (log['asked'].append(time.perf_counter()), req(*a, **k))[1]

        def got(a, view, ms):
            log['drawn'].append((time.perf_counter(), a.shape[1], ms))
            faulthandler.cancel_dump_traceback_later()
        w.preview.ready.connect(got)
    y, x0, x1 = sl.height() / 2, sl._x(sl.value()), sl.width() - sl.EDGE if sl.value() < .6 * sl.maximum() else sl.EDGE

    def post(kind, x, held=Qt.MouseButton.LeftButton):
        p = QPointF(x, y)
        b = Qt.MouseButton.NoButton if kind == QEvent.Type.MouseMove else Qt.MouseButton.LeftButton
        QCoreApplication.postEvent(sl, QMouseEvent(kind, p, sl.mapToGlobal(p), b, held, Qt.KeyboardModifier.NoModifier))

    def hand():
        t0 = time.perf_counter()
        while (t := time.perf_counter() - t0) < SECONDS:
            if free.is_set():             # Windows keeps one move waiting, not a queue of them
                free.clear()
                post(QEvent.Type.MouseMove, x0 + (x1 - x0) * t / SECONDS)
            time.sleep(1 / HZ)
        post(QEvent.Type.MouseButtonRelease, x1, Qt.MouseButton.NoButton)

    left = []                             # when the handle first left its place: the notch at the default holds it for some pixels
    note = lambda _: left or left.append(time.perf_counter())  # noqa: E731
    sl.valueChanged.connect(note)
    post(QEvent.Type.MouseButtonPress, x0)
    if DEBUG and not FRAMING:             # stuck? where every thread stands
        faulthandler.dump_traceback_later(1.5, repeat=False, file=sys.stdout)
    th = threading.Thread(target=hand)
    th.start()
    pump(SECONDS + 15, done.is_set)
    t1 = time.perf_counter()
    th.join()
    sl.valueChanged.disconnect(note)
    t0 = left[0]
    seen = [t for t, a in painted if t > t0 and a is not was]
    pump(10, lambda: v.after is not was and not v.draft and not (
        w._framing_timer.isActive() if FRAMING else w._debounce.isActive() or w.preview._ev.is_set()))
    sharp = (time.perf_counter() - t1) * 1000
    v.paintEvent, sl.mouseMoveEvent, sl.mouseReleaseEvent = old_paint, old_move, old_release
    if DEBUG and not FRAMING:
        w.preview.request = req
        w.preview.ready.disconnect(got)
        print(f'     asked {sum(t0 <= t <= t1 for t in log["asked"])}, drawn {[(round(t - t0, 2), n, ms) for t, n, ms in log["drawn"] if t <= t1 + .5][:12]}, painted {len(painted)}, exposed {w.windowHandle().isExposed()} {w.windowState()}, moves {len(spent)}, '
              f'sizes tried {w.preview.prev.__dict__.get("_took")}')
    at = [t0, *seen, t1]
    lag, since = max((b - a, a - t0) for a, b in zip(at, at[1:]))
    return len(seen), lag * 1000, since, float(np.median(spent)), sharp


try:
    w.open_project(args[0])
    w.rail.select(2 if FRAMING else 5)
    if FRAMING:
        pump(60, lambda: w._pano_align[1] is not None and w.viewer.after is not None)
        rows = {k: r for k, r in w.w_rows.items() if not r.isHidden()}
        print(f'framing: {w.viewer.after.width()} x {w.viewer.after.height()} px')
    else:
        pump(60, lambda: w.preview is not None and w.preview.prev is not None and w._last_final is not None)
        assert w.preview and w.preview.prev, 'no preview: is the project finished?'
        w.preview.failed.connect(lambda m: (print('FAIL preview:', m), fails.append('preview')))
        q = w.land.get(w._land())
        rows = q.rows if q else w.f_rows
        print(f'{w._land() or "finish"}: {w._last_final.shape[1]} x {w._last_final.shape[0]} px, viewer {w.viewer.width()} x {w.viewer.height()}, '
              f'screen scale {w.devicePixelRatioF():g}')
    pump(2)
    for k, x in start.items():
        rows[k].set_value(x, emit=True)
    pump(2)
    for key in args[1:] or list(rows)[:1]:
        base = rows[key].value()
        n, lag, since, ms, sharp = drag(rows[key])
        ok = n / SECONDS >= FPS and lag <= LAG
        print(f'{"ok  " if ok else "FAIL" if "--report" not in flags else "slow"} {key:18s} {n / SECONDS:5.1f} pictures/s  longest wait {lag:5.0f} ms (at {since:.1f} s)  '
              f'one move {ms:4.1f} ms  sharp {sharp:4.0f} ms after', flush=True)
        if not ok:
            fails.append(key)
        rows[key].set_value(base, emit=True)
        pump(1)
finally:
    w._stop_preview()
    for k, x in saved.items():
        QSettings('AstroStudio', 'AstroStudio').remove(k) if x is None else QSettings('AstroStudio', 'AstroStudio').setValue(k, x)
print('all ok' if not fails else f'{len(fails)} too slow: {", ".join(fails)}')
sys.stdout.flush()
os._exit(1 if fails and '--report' not in flags else 0)
