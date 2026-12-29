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

import numpy as np  # noqa: E402
from PyQt6.QtGui import QFont, QFontMetrics  # noqa: E402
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

    # the picture follows the core: no stars and no capture times in these pictures, so it says why; then a known path
    w.tl_slider.setValue(5)
    q.track.click()
    drawn(w)
    check('following the core that cannot be found says why', w.ui_vals['track_core'] == 1 and q.track_note.isVisible()
          and len(q.track_note.text()) > 20, q.track_note.text())
    check('its zoom is on, the pan sliders are off', q.rows['track_zoom'].isEnabled() and not q.rows['kb_pan_x'].isEnabled())
    w.resize(1100, 680)
    pump(sec=0.2)
    check('motion group: nothing cut off', not cut_buttons(w), str(cut_buttons(w)))
    snap(w, '05_track_1100')
    w.resize(1440, 900)
    core = w.preview.prev.core()
    w.preview.prev._core = {'ok': True, 'why': '', 'x': [0.3 + 0.04 * i for i in range(10)], 'y': [0.4] * 10, 'f': 0.6, 'cuts': []}
    q.aspect.setCurrentIndex(q.aspect.findData('tall'))
    w._set_vid_aspect('tall')
    drawn(w)
    a = w._last_final
    check('upright: the preview shows what the video shows', abs(a.shape[1] / a.shape[0] - 9 / 16) < 0.01 and not q.track_note.isVisible()
          and not w.b_crop.isEnabled(), str(a.shape))
    x5 = w.preview.prev.window[0]
    w.tl_slider.setValue(8)
    drawn(w)
    check('it moves along with the core', w.preview.prev.window[0] > x5 + 0.05, f'{x5:.3f} {w.preview.prev.window[0]:.3f}')
    snap(w, '05_track_1440')
    w.undo()
    drawn(w)
    check('undo takes the shape of the video back', w.vid_aspect == 'fill' and q.aspect.currentData() == 'fill' and w.ui_vals['track_core'] == 1)
    w.redo()
    drawn(w)
    w.preview.prev._core = core
    w.undo()
    w.undo()
    drawn(w)
    check('undo switches following off', not w.ui_vals['track_core'] and not q.track.isChecked() and q.rows['kb_pan_x'].isEnabled())

    # frames lost in fog: said, left out only when ticked, skipped while playing, undone in one step
    prev = w.preview.prev
    real, prev._fog = prev._fog, [4, 5]
    q.group.button(1).click()
    w._refresh_tl_ui()
    check('fog: the note says which frames, nothing is left out yet', q.fog.isVisible() and not q.fog.isChecked() and '5–6' in q.fog_note.text()
          and q.fog_note.isVisible(), q.fog_note.text())
    q.fog.click()
    w.tl_slider.setValue(4)
    drawn(w)
    said = w.tl_info.text()
    w.tl_slider.setValue(3)
    w._tl_step_play()
    check('fog: ticked, the frame is marked and playing goes past it', w.ui_vals['drop_fog'] == 1 and w.tl_slider.value() == 6
          and w.tl_info.text() != said and said.count('·') == 1, said)
    w.resize(1100, 680)
    pump(sec=0.2)
    check('fog: nothing cut off', not cut_buttons(w), str(cut_buttons(w)))
    snap(w, '07_fog_1100')
    w.resize(1440, 900)
    drawn(w)
    snap(w, '07_fog_1440')
    w.undo()
    drawn(w)
    check('fog: undo keeps every frame', not w.ui_vals['drop_fog'] and not q.fog.isChecked())
    prev._fog = real

    # taken out by hand: one frame, the start, the end; marked, skipped, stored, undone
    last = w.tl_slider.maximum()
    w.tl_slider.setValue(2)
    pump(sec=0.1)
    check('by hand: the buttons name the frame on screen', q.cut_one.isVisible() and '3' in q.cut_one.text() and not q.cut_note.isVisible(), q.cut_one.text())
    q.cut_one.click()
    drawn(w)
    check('by hand: one frame is out, said and stored', w.ui_vals['cut'] == [2] and q.cut_note.isVisible() and '3' in q.cut_text.text() and w._finish_params().get('cut') == [2]
          and w.tl_info.text().count('·') == 1, w.tl_info.text())
    q.cut_one.click()
    drawn(w)
    check('by hand: the same button takes it back', not w.ui_vals['cut'] and 'cut' not in w._finish_params() and not q.cut_note.isVisible())
    q.cut_run.click()
    w.tl_slider.setValue(last - 1)
    pump(sec=0.1)
    q.cut_run.click()
    drawn(w)
    check('by hand: up to here, and from here on', w.ui_vals['cut'] == [0, 1, 2, last - 1, last] and not q.cut_run.isEnabled() and '1–3' in q.cut_text.text(), q.cut_text.text())
    w._tl_step_play()
    check('by hand: playing goes past them', w.tl_slider.value() == 3)
    w.resize(1100, 680)
    pump(sec=0.2)
    check('by hand: nothing cut off', not cut_buttons(w), str(cut_buttons(w)))
    snap(w, '07_by_hand_1100')
    w.resize(1440, 900)
    drawn(w)
    snap(w, '07_by_hand_1440')
    had = list(w.ui_vals['cut'])
    w._set_cut(range(last))
    check('by hand: two frames always stay', w.ui_vals['cut'] == had)
    w.undo()
    w.undo()
    drawn(w)
    check('by hand: undo gives them back', not w.ui_vals.get('cut') and not q.cut_note.isVisible(), str(w.ui_vals.get('cut')))

    # a lamp on the land: ticked, the note says how many frames were mended; undone in one step
    from types import SimpleNamespace
    q.lamps.click()
    pump(lambda: prev.lamps(False) is not None, sec=20)
    drawn(w)
    w._refresh_tl_ui()
    check('lamps: ticked, none in these pictures, and it says so', w.ui_vals['drop_lamps'] == 2 and q.lamps_note.isVisible() and q.lamps_note.text() == A.tr('Bộ ảnh này không có khung nào bị đèn rọi vào cảnh.'), q.lamps_note.text())
    was, prev._lamps = prev._lamps, SimpleNamespace(lender={4: 3, 5: 6}, gone=None, borrow=lambda *_: None, hide=lambda *_: None, mend=lambda i, a, b, sky: a)
    w._refresh_tl_ui()
    check('lamps: the note counts the mended frames', '2' in q.lamps_note.text() and not cut_buttons(w), q.lamps_note.text())
    snap(w, '07_lamps_1440')
    prev._lamps = was
    w.undo()
    drawn(w)
    check('lamps: undo switches it off', not w.ui_vals['drop_lamps'] and not q.lamps.isChecked())

    # the Milky Way on its own: no stars in these pictures, so it says why; then a band that is known
    q.group.button(5).click()
    drawn(w)
    plain = w._last_final.copy()
    q.rows['mw'].set_value(0.6, emit=True)
    pump(lambda: prev.band(False) is not None, sec=20)
    drawn(w)
    check('Milky Way that cannot be found says why, and the picture stays', q.band_note.isVisible() and len(q.band_note.text()) > 20
          and (w._last_final == plain).all() and not q.rows['mw_sat'].isEnabled() and q.rows['mw'].isEnabled(), q.band_note.text())
    w.resize(1100, 680)
    pump(sec=0.2)
    check('Milky Way group: nothing cut off', not cut_buttons(w), str(cut_buttons(w)))
    names = [b.text() for b in q.group.buttons()]
    for b in q.group.buttons():
        b.setText(b.text().removesuffix(' •') + ' •')
    f = QFontMetrics(theme.font(13, QFont.Weight.DemiBold))                  # as the chosen one is written, inside its border
    tight = [(b.text(), f.horizontalAdvance(b.text()), b.width()) for g in (q.group, q.view) for b in g.buttons() if f.horizontalAdvance(b.text()) > b.width() - 4]
    check('Milky Way group: all six names fit with their dots', not tight, str(tight))
    for b, t in zip(q.group.buttons(), names):
        b.setText(t)
    snap(w, '08_band_1100')
    w.resize(1440, 900)
    found = prev._band

    class Known:
        """a band that lies further right in every frame"""
        ok, why = True, ''

        def mask(self, i, sky):
            x = np.arange(sky.shape[1], dtype=np.float32) / sky.shape[1]
            return np.exp(-((x - .2 - .06 * i) / .1) ** 2)[None] * sky

        def add(self, x, i, sky, p, gain=1.0):
            return x + .2 * float(p.get('mw') or 0) * self.mask(i, sky)[..., None]
    prev._band = Known()
    w._request_preview()
    drawn(w)
    at = lambda: float((np.abs(w._last_final - base).mean((0, 2)) * np.arange(w._last_final.shape[1])).sum() / np.abs(w._last_final - base).mean((0, 2)).sum() / w._last_final.shape[1])  # noqa: E731
    went = []
    for i in (2, 7):
        w.tl_slider.setValue(i)
        q.rows['mw'].set_value(0.0, emit=True)
        drawn(w)
        base = w._last_final.copy()
        q.rows['mw'].set_value(0.6, emit=True)
        drawn(w)
        went.append(at())
    check('Milky Way: the slider works where the band is in that frame', went[1] > went[0] + .15 and not q.band_note.isVisible()
          and q.rows['mw_sat'].isEnabled() and '•' in q.group.button(5).text(), str(went))
    q.view.button(2).click()
    drawn(w)
    seen = w._last_final.mean((0, 2))
    check('Milky Way: its reach can be looked at', seen.argmax() / len(seen) > .4 and w.v_caption.text().startswith(q.view.button(2).text()), w.v_caption.text())
    snap(w, '08_band_1440')
    q.view.button(0).click()
    while w.ui_vals.get('mw') and w._undo:
        w.undo()
        pump(sec=0.1)
    prev._band = found
    q.group.button(0).click()

    # a second night, finished in its own project
    p2 = Project.create(tmp / 'TL_GUI_2', 'TL_GUI_2', presets.template('timelapse', lights=[str(f) for f in files[:8]]))
    ok = p2.run(until='timelapse_finish')
    p3 = Project.create(tmp / 'TL_GUI_3', 'TL_GUI_3', presets.template('timelapse', lights=[str(f) for f in files[:8]]))
    for x in (p2, p3):
        if x._logf:
            x._logf.close()
            x._logf = None

    # commit finish and open Export page
    w._commit_finish()
    w.rail.select(6)
    pump(sec=0.4)
    check('export page shows video options', w.e_vid_box.isVisible() and not w.e_still_box.isVisible())
    check('export estimate populated', '×' in w.e_est.text(), w.e_est.text())
    ranged, note = w.e_est.text(), Path(w.proj.root) / 'cache' / w.proj.stage_id(w.proj.index_of('timelapse_export')) / 'rate.json'
    note.parent.mkdir(parents=True, exist_ok=True)
    kept = note.read_bytes() if note.is_file() else None
    note.write_text('{"quality": "high", "bppf": 0.9}', encoding='utf-8')
    w._update_export_estimate()
    measured = w.e_est.text()
    note.unlink() if kept is None else note.write_bytes(kept)
    w._update_export_estimate()
    check('export estimate: a range at first, one number once an export was measured', (' đến ' in ranged or ' to ' in ranged) == (kept is None)
          and ' đến ' not in measured and ' to ' not in measured, f'{ranged} | {measured}')
    snap(w, '04_export_1440')
    w.resize(1100, 680)
    pump(sec=0.2)
    snap(w, '04_export_1100')

    # nights: added, put first, refused when not ready, kept in the project
    saved = lambda: Project(proj_dir).data['pipeline'][2]['params']      # noqa: E731
    w.resize(1440, 900)
    alone = w.e_est.text()
    check('one night: no list', not w.e_nights.isVisible() and w.b_night_add.isVisible())
    w.add_night(str(p3.root))
    check('a night that is not ready is refused with the reason', w.e_night_note.isVisible() and 'TL_GUI_3' in w.e_night_note.text()
          and w._nights == [''] and 'nights' not in saved(), w.e_night_note.text())
    w.add_night(str(p2.root))
    pump(sec=0.2)
    check('a night is added and kept', ok and [x['project'] for x in saved()['nights']] == ['', str(p2.root)] and w.e_nights.isVisible()
          and w.e_nights.count() == 2 and w.e_est.text() != alone and '16' in w.e_est.text(), w.e_est.text())
    w.b_night_up.click()
    pump(sec=0.2)
    check('and put first', [x['project'] for x in saved()['nights']] == [str(p2.root), ''] and w.e_nights.currentRow() == 0
          and not w.b_night_up.isEnabled() and w.b_night_down.isEnabled())
    w.add_night(str(proj_dir))
    check('no night twice', len(w._nights) == 2 and w.e_night_note.isVisible())
    w.e_vid_aspect.setCurrentIndex(w.e_vid_aspect.findData('tall'))
    check('the shape chosen here is kept for the finish page', w.vid_aspect == 'tall' and saved()['aspect'] == 'tall' and '1080×1920' in w.e_est.text())
    snap(w, '06_nights_1440')
    w.resize(1100, 680)
    pump(sec=0.2)
    check('export page: nothing cut off', not cut_buttons(w), str(cut_buttons(w)))
    snap(w, '06_nights_1100')
    w.rail.select(5)
    pump(sec=0.3)
    w.rail.select(6)
    pump(sec=0.3)
    check('the list comes back', w._nights == [str(p2.root), ''] and w.e_vid_aspect.currentData() == 'tall')
    check('deleting a joined project warns', w._uses(proj_dir, p2.root.resolve()) and not w._uses(proj_dir, p3.root.resolve()))
    w.e_nights.setCurrentRow(0)
    w.b_night_out.click()
    check('a night taken out', w._nights == [''] and 'nights' not in saved() and not w.e_nights.isVisible())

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
