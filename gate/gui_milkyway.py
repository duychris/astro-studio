"""Offscreen check of the 'Dải Ngân Hà có tiền cảnh' screens. Usage (from the repo root), on a COPY of a project:
  python gate/gui_milkyway.py <wide colour FITS> <finished milkyway project> <out dir> [<folder of wide camera RAW>]"""
import os, sys, time
from pathlib import Path
os.environ['ASTRO_LANG'] = 'vi'           # the checks read Vietnamese text, whatever the owner's app is set to
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding='utf-8')
from PyQt6.QtCore import QEventLoop, QSettings
from PyQt6.QtWidgets import QApplication
from astrostudio.gui import app as A
from astrostudio.gui import theme

src, proj, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
saved = {k: QSettings('AstroStudio', 'AstroStudio').value(k) for k in ('import_mode', 'recent')}
app = QApplication(sys.argv[:1])
theme.apply(app)
w = A.MainWindow()
w.resize(1440, 900)
w.show()


def pump(sec, until=lambda: False):
    t = time.time()
    while time.time() - t < sec and not until():
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 50)
        time.sleep(0.02)


def shot(name):
    pump(0.4)
    w.grab().save(str(out / f'{name}.png'))


def drawn(fn, sec=40):
    """do something, wait for the picture to settle. -> the picture"""
    seen = []
    on = lambda a, view, ms: seen.append((time.time(), a, ms))  # noqa: E731
    w.preview.ready.connect(on)
    t = time.time()
    fn()
    pump(sec, lambda: seen and time.time() - seen[-1][0] > 1.5 and seen[-1][1].shape[1] > 1100)
    w.preview.ready.disconnect(on)
    print(f'   first {seen[0][0] - t:.1f} s, final {seen[-1][0] - t:.1f} s')
    return seen[-1][1].copy()


try:
    w.import_path(src)
    pump(60, lambda: w.scan_result is not None)
    n = 1                                                       # the choice after 'Tinh vân, thiên hà'
    print('offered:', w.i_preset.count() == n + 1, '| chosen by itself:', w.i_preset.currentIndex() == n)
    shot('import_before')
    w.i_preset.setCurrentIndex(n)
    print(w.i_status.text())
    shot('import')
    w._set_import_mode(1, rescan=False)
    assert w.i_preset.count() == n and w.i_preset.currentIndex() < n, 'no choice before a scan'
    if len(sys.argv) > 4:                                       # camera RAW frames in Stack mode
        w.import_path(sys.argv[4])
        pump(120, lambda: w.scan_result is not None)
        print('Stack: offered', w.i_preset.count() == n + 1, '| chosen by itself:', w.i_preset.currentIndex() == n)
        shot('import_stack')
        w.i_pano.setChecked(True)
        w._stacks_ui()
        print('pano ticked: offered', w.i_preset.count() == n + 1)
        w.i_pano.setChecked(False)
        w._stacks_ui()
        w.i_preset.setCurrentIndex(n)                           # 'Tạo dự án' with this choice once raised KeyError 'file'
        w.i_dest.setText(str(out / 'stack_mw_project'))
        w._create_project()
        made = (out / 'stack_mw_project' / 'project.json').exists()
        print('Stack + Milky Way: project made', made)
        assert made, w.i_status.text()
        w.rail.select(2)
        shot('qc_stack_before_run')

    w.open_project(proj)
    for i, name in ((2, 'qc'), (3, 'run'), (4, 'color')):
        w.rail.select(i)
        shot(name)
    t = time.time()
    w.rail.select(5)
    pump(90, lambda: w.v_caption.text().startswith('Xem trước'))
    print(f'first preview after {time.time() - t:.0f} s:', w.v_caption.text())
    q = w.land['mw_finish']
    base = drawn(lambda: w._request_preview())
    shot('finish')
    pics = {'slate': base}
    for i, (key, *_) in enumerate(A.MW_STYLES):
        pics[key] = drawn(q.style.button(i).click) if i else base
        shot(f'finish_{key}')
    assert w._finish_params()['style'] == 'warm'
    w.undo()
    w.undo()
    pump(3)
    assert w._finish_params() == {'style': 'slate'}, w._finish_params()
    for key, row in q.rows.items():                     # every slider changes the picture, and goes back
        s = next(s for g in A.MW_SLIDERS for s in g[1] if s[0] == key)
        row.set_value(s[2] if w.ui_vals[key] != s[2] else s[3], emit=True)
        y = drawn(lambda: None)
        if y.shape != base.shape:                       # a big picture: the full core came after the quick one
            import cv2
            y = cv2.resize(y, base.shape[1::-1], interpolation=cv2.INTER_AREA)
        d = abs(y - base).mean() * 255
        print(f'{key:12s} {d:.2f}', '' if d > 0.05 else '!! nothing changed')
        w.undo()
    pump(3)
    assert w._finish_params() == {'style': 'slate'}, w._finish_params()
    drawn(q.view.button(1).click)
    shot('finish_line')
    drawn(q.view.button(0).click)
    w.resize(1100, 640)
    shot('finish_small')
    w._stop_preview()
finally:
    for k, v in saved.items():
        QSettings('AstroStudio', 'AstroStudio').setValue(k, v)
print('ok')
