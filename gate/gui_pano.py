"""Offscreen check of the pano screens. Usage (from the repo root):
  python gate/gui_pano.py import <RAW folder> <out dir>
  python gate/gui_pano.py project <finished pano project> <out dir>      (older project: QC, run, colour and finish pages)
  python gate/gui_pano.py framing <new pano project, aligned> <out dir>  (projection, straightening, crop; nothing is saved)"""
import os, sys, time
from pathlib import Path
os.environ['ASTRO_LANG'] = 'vi'           # the checks read Vietnamese text, whatever the owner's app is set to
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding='utf-8')
from PyQt6.QtCore import QEventLoop, QSettings
from PyQt6.QtWidgets import QApplication
from astrostudio.gui import theme
from astrostudio.gui.app import MainWindow
from astrostudio import panophotos
panophotos.sharpness = lambda *_, **__: {}         # it would be kept in the project, which is only read

what, src, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
saved = {k: QSettings('AstroStudio', 'AstroStudio').value(k) for k in ('import_mode', 'recent')}
app = QApplication(sys.argv[:1])
theme.apply(app)
w = MainWindow()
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


try:
    if what == 'import':
        w.import_path(src)
        pump(60, lambda: w.scan_result is not None)
        print('pano recognised:', w.scan_result.get('pano'), '| goal:', w.i_goal.checkedId())
        print(w.i_status.text(), '|', w.i_est.text())
        shot('import_pano')
        w.i_goal.button(1).click()
        shot('import_plain')
    elif what == 'framing':
        import numpy as np
        w.open_project(src)
        w.rail.select(2)
        pump(20, lambda: w.w_info.text())
        saved_params = [dict(x.get('params', {})) for x in w.proj.data['pipeline']]
        shot('framing')
        seen, bad = {}, []

        def now():
            pump(0.35)
            return w._framing(), w.w_info.text(), w.viewer._after.size() if getattr(w.viewer, '_after', None) else None
        for i, (key, *_r) in enumerate(w.PROJ):
            w.w_proj.setCurrentIndex(i)
            w.w_proj.activated.emit(i)
            seen[key] = now()
            print(key, *seen[key])
            shot(f'framing_{key}')
        if len({x[1] for k, x in seen.items() if k != 'auto'}) != 4:
            bad.append('projections give the same frame')
        i = [k for k, *_r in w.PROJ].index('stereo')                    # the only one with every slider
        w.w_proj.setCurrentIndex(i)
        w.w_proj.activated.emit(i)
        now()
        w._old_cut = True                                              # the cut in per cent: only for projects that already have one
        now()
        for key, row in w.w_rows.items():
            if row.isHidden():
                bad.append(f'{key} hidden')
            t = time.time()
            row.set_value(0.2 if key in ('left', 'right', 'top', 'bottom') else 30.0 if key == 'alt' else 8.0, emit=True)
            w._draw_framing()
            print(f'{key}: {1000 * (time.time() - t):.0f} ms', w._framing())
            if key not in w._framing():
                bad.append(f'{key} not taken')
        w._set_framing({})
        w._framing_changed()
        fixed = {k: True for k in ('even', 'whole', 'as_shot') if k in w._framing()}      # no control of their own: carried over
        if now()[0] != fixed:
            bad.append(f'defaults are not empty: {w._framing()}')
        w.w_frame.button(1).click()
        if w.w_flat.isHidden() != ('as_shot' in fixed):
            bad.append('evening out the sky: offered to older projects only')
        w.w_flat.click()
        if now()[0] != {'frame': 'all', **({} if 'as_shot' in fixed else {'flatten': False}), **fixed}:
            bad.append(str(w._framing()))
        shot('framing_all')
        w.resize(1100, 640)
        shot('framing_small')
        if [dict(x.get('params', {})) for x in w.proj.data['pipeline']] != saved_params:
            bad.append('project changed without asking')
        print('FAILED: ' + '; '.join(bad) if bad else 'ok')
    else:
        w.open_project(src)
        for i, name in ((2, 'qc'), (3, 'run'), (4, 'color'), (5, 'finish')):
            w.rail.select(i)
            if i == 5:
                t = time.time()
                pump(90, lambda: w.v_caption.text().startswith('Xem trước'))
                print(f'preview after {time.time() - t:.0f} s:', w.v_caption.text())
            shot(name)
        w.land['pano_finish'].view.button(1).click()
        pump(40, lambda: w.v_caption.text().startswith('Đường'))
        shot('finish_line')
        w.land['pano_finish'].view.button(0).click()
        w.land['pano_finish'].rows['sky_ev'].set_value(0.7, emit=True)
        w.land['pano_finish'].rows['ground_ev'].set_value(1.0, emit=True)
        pump(3)
        print('after sliders:', w.v_caption.text())
        shot('finish_brighter')
        w.resize(1000, 700)
        shot('finish_small')
        w._stop_preview()
finally:
    for k, v in saved.items():
        QSettings('AstroStudio', 'AstroStudio').setValue(k, v)
