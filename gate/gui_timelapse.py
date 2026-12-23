"""Offscreen GUI test for Timelapse:
  python -s gate/gui_timelapse.py [vi|en] [folder_for_screenshots]
Tests:
  - 5-goal Import page (no cut-off labels at 1440x900 and 1100x680)
  - scanning JPG sequence auto-selects goal 4 (Timelapse) and creates timelapse project
  - Timelapse finish page: DeflickerPlot, timeline scrub, play/pause, Holy Grail keyframe add/remove,
    trail mode switch, Ken Burns slider, undo/redo
  - Export video page: resolution/aspect/fps/quality/keep_frames, estimate text
  - "Create Timelapse from these frames..." button on star_trails project
"""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'gate'))
sys.stdout.reconfigure(encoding='utf-8')

lang = 'en' if 'en' in sys.argv[1:] else 'vi'
shots = next((Path(a) for a in sys.argv[1:] if a not in ('vi', 'en')), None)
if shots:
    shots.mkdir(parents=True, exist_ok=True)

os.environ['ASTRO_LANG'] = lang
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')

from PyQt6.QtWidgets import QApplication, QFileDialog, QPushButton  # noqa: E402
from astrostudio import presets  # noqa: E402
from astrostudio.gui import app as A, theme  # noqa: E402
from astrostudio.project import Project  # noqa: E402
import timelapse_synthetic as TS  # noqa: E402

A.QSettings = lambda *_: type('Q', (), {'value': lambda s, k, d=None, **_: d, 'setValue': lambda *_: None})()
A.remember_project, A.recent_projects = lambda *_: None, lambda: []
A.MainWindow.start_run = lambda *a, **k: None

app = QApplication([])
theme.font.__defaults__ = (*theme.font.__defaults__[:2], 'Segoe UI')
theme.apply(app)

fails = []


def check(name, ok, note=''):
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {note}", flush=True)
    if not ok:
        fails.append(name)


def pump(until=None, sec=6.0):
    end = time.time() + sec
    while time.time() < end:
        app.processEvents()
        if until and until():
            break
        time.sleep(0.01)
    app.processEvents()


def drawn(w, sec=20.0):
    """wait until the picture on screen is the one asked for last, however busy the computer is"""
    prev = w.preview.prev
    if not hasattr(prev, 'done'):
        real, prev.done = prev.render, (None, None)

        def render(params, view='final'):
            out = real(params, view)
            prev.done = (params, out[0])
            return out
        prev.render = render
        w._request_preview()
    pump(lambda: not w._debounce.isActive() and prev.done[0] is w.preview._params and w._last_final is prev.done[1], sec=sec)


def cut_buttons(w):
    bad = []
    for b in w.findChildren(QPushButton):
        if b.isVisible() and b.text().strip():
            txt = b.text().replace('&&', '&').replace('&', '')
            if b.fontMetrics().horizontalAdvance(txt) > b.width() - 2:
                bad.append((txt, b.fontMetrics().horizontalAdvance(txt), b.width()))
    return bad


def snap(w, name):
    if shots:
        w.grab().save(str(shots / f'{lang}_{name}.png'))


with tempfile.TemporaryDirectory(prefix='gui_tl_', ignore_cleanup_errors=True) as d:
    tmp = Path(d)
    seq = tmp / 'imgs'
    seq.mkdir()
    files = TS._make_scene_frames(seq, n=10, w=480, h=320, flicker=True)

    w = A.MainWindow()
    for sz in ((1440, 900), (1100, 680)):
        w.resize(*sz)
        w.show()
        w.rail.select(1)
        pump(sec=0.3)
        cuts = cut_buttons(w)
        check(f'import 5 goals no cut-off ({sz[0]}x{sz[1]})', not cuts, str(cuts))
    w.resize(1440, 900)
    w.import_path(str(seq))
    pump(lambda: w.scan_result is not None, sec=5.0)
    check('JPG sequence auto-selects goal 4 (Timelapse)', w.i_goal.checkedId() == 4, str(w.i_goal.checkedId()))
    snap(w, '01_import_1440')
    w.resize(1100, 680)
    pump(sec=0.2)
    snap(w, '01_import_1100')

    # create and run prep + finish (mocked off-GUI via Project.run)
    proj_dir = tmp / 'TL_GUI'
    w.i_dest.setText(str(proj_dir))
    w._create_project()
    pump(sec=0.3)
    check('timelapse project created with 3 stages',
          w.proj is not None and [s['stage'] for s in w.proj.data['pipeline']] ==
          ['timelapse_prep', 'timelapse_finish', 'timelapse_export'])

    p = Project(proj_dir)
    ok = p.run(until='timelapse_finish')
    if p._logf:
        p._logf.close()
        p._logf = None
    check('timelapse_prep + timelapse_finish ran', ok)

    # open on finish page
    w.resize(1440, 900)
    w.open_project(str(proj_dir))
    w.rail.select(5)
    pump(lambda: w.preview is not None and w.preview.prev is not None and w._last_final is not None, sec=8.0)
    check('timeline bar visible on finish page', w.tl_bar.isVisible() and w.tl_slider.maximum() == 9,
          f'vis={w.tl_bar.isVisible()}, max={w.tl_slider.maximum()}')

    # switch to flicker tab, raise deflicker, add 2 keyframes
    q = w.land['timelapse_finish']
    q.group.button(1).click()
    pump(sec=0.2)
    q.rows['deflicker'].set_value(0.8)
    w._slider_changed('deflicker', 0.8)
    w.tl_slider.setValue(1)
    pump(sec=0.3)
    w._tl_toggle_kf()
    w.tl_slider.setValue(8)
    pump(sec=0.3)
    w._tl_toggle_kf()
    pump(sec=0.4)
    check('Holy Grail keyframes added', len(w.ui_vals.get('keyframes') or []) == 2)
    snap(w, '02_finish_flicker_1440')

    # a colour slider between the two keyframes: gets its own keyframe, the picture follows, undo takes it back
    kfs = lambda: {k['frame']: k['vals'] for k in w.ui_vals.get('keyframes') or []}      # noqa: E731
    w.tl_slider.setValue(5)
    drawn(w)
    was = w._last_final.copy()
    q.rows['exposure'].set_value(1.2, emit=True)
    drawn(w)
    check('slider between keyframes makes one there', sorted(kfs()) == [1, 5, 8] and abs(kfs()[5]['exposure'] - 1.2) < 0.01
          and kfs()[1]['exposure'] == 0 == kfs()[8]['exposure'], str(sorted(kfs())))
    check('the picture follows it', float(abs(w._last_final.astype(float) - was.astype(float)).max()) > 0.02)
    saved = w._finish_params()
    w.tl_slider.setValue(8)
    pump(sec=0.2)
    check('moving along the video changes nothing that is saved', w._finish_params() == saved and len(saved['keyframes']) == 3)
    at8 = q.rows['exposure'].value()
    w.tl_slider.setValue(5)
    pump(sec=0.2)
    check('the slider shows the frame under the cursor', at8 == 0 and abs(q.rows['exposure'].value() - 1.2) < 0.01, f'{at8}')
    w.b_tl_play.setChecked(True)
    pump(sec=0.4)
    q.rows['exposure'].set_value(0.5, emit=True)
    n1 = len(kfs())
    q.rows['exposure'].set_value(0.7, emit=True)
    pump(sec=0.3)
    check('a slider moved while playing stops at one frame', not w.b_tl_play.isChecked() and len(kfs()) == n1 <= 4, str(sorted(kfs())))
    while len(kfs()) != 2 or w.ui_vals.get('exposure'):
        if not w._undo:
            break
        w.undo()
        pump(sec=0.1)
    check('undo takes the made keyframes back', sorted(kfs()) == [1, 8], str(sorted(kfs())))
    w.tl_slider.setValue(8)
    pump(sec=0.3)
    w.resize(1100, 680)
    pump(sec=0.25)
    snap(w, '02_finish_flicker_1100')

    # switch to motion tab, choose comet trails & Ken Burns
    w.resize(1440, 900)
    q.group.button(0).click()
    q.tl_mode.setCurrentIndex(2)
    plain = w._last_final.copy()
    w._set_tl_mode(2)
    drawn(w)
    check('trail mode switched to comet', w.ui_vals.get('trail_mode') == 'comet')
    trail, first = w._last_final.copy(), w._last_final
    check('the comet trail is in the picture', trail.shape == plain.shape and (trail != plain).any())
    w._request_preview()
    drawn(w)
    check('the trail stays when the frame is drawn again', w._last_final is not first and (w._last_final == trail).all())
    snap(w, '03_finish_motion_1440')

    # undo / redo
    w.undo()
    pump(sec=0.2)
    check('undo restores trail mode', w.ui_vals.get('trail_mode') == 'none')
    w.redo()
    pump(sec=0.2)
    check('redo reapplies comet mode', w.ui_vals.get('trail_mode') == 'comet')

    # a saved recipe: the keyframes and the trail mode are not in it and stay, its colours go to the frame under the cursor
    w.tl_slider.setValue(5)
    pump(sec=0.2)
    before = w._finish_params()
    w.apply_recipe('x', {'exposure': 0.9, 'deflicker': 0.4})
    drawn(w)
    check('a recipe keeps keyframes and trail mode', sorted(kfs()) == [1, 5, 8] and w.ui_vals['trail_mode'] == 'comet'
          and abs(kfs()[5]['exposure'] - 0.9) < 0.01 and kfs()[1]['exposure'] == 0 and abs(w.ui_vals['deflicker'] - 0.4) < 0.01
          and abs(q.rows['exposure'].value() - 0.9) < 0.01, str(sorted(kfs())))
    w.undo()
    pump(sec=0.2)
    check('undo takes the recipe back', w._finish_params() == before)

    # commit finish and open Export page
    w._commit_finish()
    w.rail.select(6)
    pump(sec=0.4)
    check('export page shows video options', w.e_vid_box.isVisible() and not w.e_still_box.isVisible())
    check('export estimate populated', '×' in w.e_est.text(), w.e_est.text())
    snap(w, '04_export_1440')
    w.resize(1100, 680)
    pump(sec=0.2)
    snap(w, '04_export_1100')

    # a folder with a stacked FITS and pictures of it opens the stack, as before there was a timelapse
    import numpy as np
    from astropy.io import fits
    mix = tmp / 'mix'
    mix.mkdir()
    h = fits.Header()
    h['STACKCNT'], h['LIVETIME'] = 40, 4000.0
    fits.PrimaryHDU(np.random.default_rng(1).random((3, 60, 90), np.float32), h).writeto(mix / 'M42_stacked.fit')
    for f in files[:6]:
        (mix / f.name).write_bytes(f.read_bytes())
    w.rail.select(1)
    w.import_path(str(mix))
    pump(lambda: (w.scan_result or {}).get('kind') == 'linear', sec=6.0)
    check('stacked FITS beside JPGs opens as a stack', w.i_goal.checkedId() == 3 and (w.scan_result or {}).get('kind') == 'linear',
          f"{w.i_goal.checkedId()} {(w.scan_result or {}).get('kind')}")

    # test star_trails -> create_timelapse_from_trails
    tr_dir = tmp / 'TR_SRC'
    Project.create(tr_dir, 'TR_SRC', presets.template('trails', lights=[str(f) for f in files]))
    w.open_project(str(tr_dir))
    w.rail.select(6)
    pump(sec=0.2)
    check('star_trails export shows Create Timelapse button', w.b_export_tl.isVisible())
    tl_sibling = tmp / 'TR_SRC_timelapse'
    QFileDialog.getExistingDirectory = staticmethod(lambda *a, **k: str(tl_sibling))
    w.create_timelapse_from_trails()
    pump(sec=0.2)
    check('create_timelapse_from_trails creates sibling timelapse project',
          (tl_sibling / 'project.json').is_file() and w.proj.root == tl_sibling.resolve())
    w._stop_preview()
    w.close()

print(f'\n{len(fails)} failed' if fails else '\nall ok')
sys.stdout.flush()
os._exit(1 if fails else 0)
