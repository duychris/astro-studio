"""Offscreen GUI + engine regression checks for round 3 (package C):
  python -s gate/gui_round3.py [folder for screenshots]

Tests:
  1. _start_preview reloads when input file mtime_ns / size changes
  2. st_export never overwrites user or stackfile files, keeps legacy re-export names
  3. closeEvent waits for writing threads without stopping them; stops & waits read-only threads
  4. Recipes: save/filter/apply/clamp/ignore-unknown/undo/delete/corrupt-file-kept
  5. Dust removal: post.remove_dust, st_export before crop (no TIF direct copy), GUI mode + undo
  6. Clipping warning: button next to histogram + J key, red >=254, blue <=1, preview only
"""
import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault('ASTRO_LANG', 'vi')         # the texts the checks look for, whatever this computer speaks
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')

import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PyQt6.QtCore import QPoint, QPointF, Qt, QThread  # noqa: E402
from PyQt6.QtGui import QWheelEvent  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication, QPushButton  # noqa: E402

from astrostudio import imageio, post, presets, stackfile, stages, tools  # noqa: E402
from astrostudio.gui import app as A, theme  # noqa: E402
from astrostudio.gui.common import Worker  # noqa: E402
from astrostudio.project import Project  # noqa: E402


class _FakeSettings:
    def __init__(self, *_):
        self._d = {}

    def value(self, k, d=None, **_):
        return self._d.get(k, d)

    def setValue(self, k, v):
        self._d[k] = v


def _make_sky(h=240, w=360, level=0.05, dust=True, big_neb=False):
    """Synthetic linear RGB image + starless pair (fast preview, clear dust spot & bright star)."""
    rng = np.random.default_rng(7)
    yy, xx = np.mgrid[:h, :w].astype(np.float32)
    sky = level + 0.002 * rng.normal(size=(h, w, 3)).astype(np.float32)
    neb = np.exp(-((xx - w * 0.35) ** 2 + (yy - h * 0.45) ** 2) / (2 * 45.0 ** 2))[..., None]
    sl = np.clip(sky + neb * np.array([0.08, 0.03, 0.04], np.float32), 0.001, 1.0).astype(np.float32)
    if big_neb:
        # Large bright nebula covering top 40%: sky median stays unchanged while stretched mean rises sharply
        sl[:int(h * 0.4), :, :] = np.clip(sl[:int(h * 0.4), :, :] + np.array([0.35, 0.25, 0.25], np.float32), 0.001, 1.0)
    if dust:
        d = np.hypot(xx - w * 0.65, yy - h * 0.50)
        sl *= (1.0 - 0.55 * np.exp(-(d ** 2) / (2 * 10.0 ** 2)))[..., None]
    stars = np.zeros((h, w), np.float32)
    stars[30::50, 30::60] = 6.0
    full = np.clip(sl + cv2.GaussianBlur(stars, (0, 0), 1.4)[..., None], 0.0, 1.0).astype(np.float32)
    return full, sl


def _make_project(root, name='Round3'):
    """Minimal finished deep-sky project in temp dir so Finish page loads immediately."""
    pl = presets.template('linear', linear=str(root / 'src.fits'))
    p = Project.create(root, name, pl)
    keys = p.keys()
    full, sl = _make_sky()
    st_i = p.index_of('starnet')
    st_dir = root / 'cache' / p.stage_id(st_i)
    st_dir.mkdir(parents=True, exist_ok=True)
    f_lin, f_sl = st_dir / 'full.fits', st_dir / 'starless.fits'
    imageio.write_fits_rgb(f_lin, full)
    imageio.write_fits_rgb(f_sl, sl)
    for i in range(st_i + 1):
        sid = p.stage_id(i)
        art = {'linear': str(f_lin)}
        if i == st_i:
            art['starless'] = str(f_sl)
        p.data['state'][sid] = {'status': 'done', 'key': keys[i], 'seconds': 0.1, 'art': art}
    p.save()
    return p, f_lin, f_sl


def _test_st_export(check, tmp):
    src_tif = tmp / 'src_export.tif'
    H, W = 160, 240
    yy, xx = np.mgrid[:H, :W].astype(np.float32)
    base = np.full((H, W, 3), 0.35, np.float32)
    base += (0.04 * (xx / W))[..., None]
    # Dark dust shadow centered at (0.4, 0.5) of uncropped image (x=96, y=80)
    d = np.hypot(xx - 96.0, yy - 80.0)
    base *= (1.0 - 0.6 * np.exp(-(d ** 2) / (2 * 4.5 ** 2)))[..., None]
    # Bright star outside dust circle (radius 14 px -> star at distance 20 px)
    base[78:83, 114:119] = 0.95
    imageio.write_tif16(src_tif, np.clip(base, 0.0, 1.0))

    # 2a: first export without exported.json must NOT overwrite existing foreign file in output/
    p1 = tmp / 'exp_foreign'
    (p1 / 'output').mkdir(parents=True)
    (p1 / 'cache' / '01_export').mkdir(parents=True)
    (p1 / 'project.json').write_text(json.dumps({'name': 'exp1', 'pipeline': [], 'state': {}}), encoding='utf-8')
    foreign = p1 / 'output' / 'final_16bit.tif'
    foreign.write_bytes(b'USER_OWNED_TIF')
    ctx1 = stages.Context(root=p1, work=p1 / 'cache' / '01_export', tools={}, log=lambda *_: None)
    out1 = stages.REGISTRY['export'](ctx1, {'name': 'final'}, {'image': str(src_tif)})['outputs']
    check('st_export does not overwrite foreign file on first run',
          foreign.read_bytes() == b'USER_OWNED_TIF' and any('final_v2_16bit.tif' in o for o in out1), str(out1))

    # 2b: st_export must NEVER overwrite stackfile outputs (even if exported.json was tampered)
    p2 = tmp / 'exp_stack'
    (p2 / 'output').mkdir(parents=True)
    (p2 / 'cache' / '01_export').mkdir(parents=True)
    sf_tif = p2 / 'output' / 'M31_stack_16bit.tif'
    sf_jpg = p2 / 'output' / 'M31_stack_preview.jpg'
    sf_tif.write_bytes(b'STACK_TIF')
    sf_jpg.write_bytes(b'STACK_JPG')
    (p2 / 'project.json').write_text(json.dumps({
        'name': 'M31', 'pipeline': [], 'state': {},
        'stack_files': {'last': [str(sf_tif), str(sf_jpg)], 'files': {str(sf_tif): [9, 1], str(sf_jpg): [9, 1]}},
    }), encoding='utf-8')
    ctx2 = stages.Context(root=p2, work=p2 / 'cache' / '01_export', tools={}, log=lambda *_: None)
    out2 = stages.REGISTRY['export'](ctx2, {'name': 'M31_stack'}, {'image': str(src_tif)})['outputs']
    check('st_export never overwrites stackfile outputs',
          sf_tif.read_bytes() == b'STACK_TIF' and sf_jpg.read_bytes() == b'STACK_JPG'
          and any('M31_stack_v2_16bit.tif' in o for o in out2), str(out2))

    # 2c: legacy project without exported.json, but with outputs recorded in project.json, re-exports to same name
    p3 = tmp / 'exp_legacy'
    (p3 / 'output').mkdir(parents=True)
    (p3 / 'cache' / '06_export').mkdir(parents=True)
    old_files = [p3 / 'output' / 'old_16bit.tif', p3 / 'output' / 'old.jpg', p3 / 'output' / 'old_preview.jpg']
    for f in old_files:
        f.write_bytes(b'OLD_EXPORT')
    (p3 / 'project.json').write_text(json.dumps({
        'name': 'legacy', 'pipeline': [],
        'state': {'06_export': {'status': 'done', 'art': {'outputs': [str(f) for f in old_files]}}},
    }), encoding='utf-8')
    ctx3 = stages.Context(root=p3, work=p3 / 'cache' / '06_export', tools={}, log=lambda *_: None)
    out3 = stages.REGISTRY['export'](ctx3, {'name': 'old'}, {'image': str(src_tif)})['outputs']
    check('st_export legacy project re-exports to its own previous name',
          Path(out3[0]).name == 'old_16bit.tif' and old_files[0].read_bytes() != b'OLD_EXPORT'
          and (p3 / 'cache' / '06_export' / 'exported.json').exists(), str(out3))

    # 5a: post.remove_dust heals dust, leaves no ring, leaves star outside untouched, clamps edges
    before_center = float(base[80, 96].mean())
    star_before = base[78:83, 114:119].copy()
    fixed = post.remove_dust(base, [[96.0 / W, 80.0 / H, 14.0 / min(H, W)], [0.005, 0.005, 0.08]])
    after_center = float(fixed[80, 96].mean())
    sky_local = float(0.35 + 0.04 * (96.0 / W))
    ring_mask = (d > 11.0) & (d < 16.0) & ~((np.abs(xx - 116) <= 3) & (np.abs(yy - 80) <= 3))
    ring_err = float(np.abs(fixed[ring_mask].mean(1) - (0.35 + 0.04 * xx[ring_mask] / W)).max())
    check('remove_dust lifts dust cleanly without ring',
          before_center < 0.22 and abs(after_center - sky_local) < 0.02 and ring_err < 0.02,
          f'center {before_center:.3f}->{after_center:.3f} (sky {sky_local:.3f}), ring err {ring_err:.3f}')
    check('remove_dust leaves star outside circle bit-for-bit untouched',
          np.array_equal(fixed[78:83, 114:119], star_before))

    # 5b: st_export with dust (and crop) applies dust before crop and does not copy TIF straight
    p4 = tmp / 'exp_dust'
    (p4 / 'cache' / '01_export').mkdir(parents=True)
    ctx4 = stages.Context(root=p4, work=p4 / 'cache' / '01_export', tools={}, log=lambda *_: None)
    spot = [[96.0 / W, 80.0 / H, 14.0 / min(H, W)]]
    out_dust = stages.REGISTRY['export'](ctx4, {'name': 'd_only', 'dust': spot}, {'image': str(src_tif)})['outputs']
    tif_dust = imageio.read_tif16(out_dust[0])
    check('st_export with dust does not copy TIF straight and heals dust',
          Path(out_dust[0]).read_bytes() != src_tif.read_bytes() and abs(float(tif_dust[80, 96].mean()) - sky_local) < 0.02,
          f'{tif_dust[80, 96].mean():.3f}')
    out_both = stages.REGISTRY['export'](
        ctx4, {'name': 'd_crop', 'dust': spot, 'crop': [0.1, 0.1, 0.1, 0.1]}, {'image': str(src_tif)})['outputs']
    tif_both = imageio.read_tif16(out_both[0])
    jpg_both = cv2.imdecode(np.fromfile(out_both[1], np.uint8), cv2.IMREAD_COLOR)[..., ::-1].astype(np.float32) / 255.0
    x0, y0, x1, y1 = post.crop_box(W, H, [0.1, 0.1, 0.1, 0.1])
    check('st_export applies dust before crop (TIF + JPG match)',
          tif_both.shape[:2] == (y1 - y0, x1 - x0) and jpg_both.shape[:2] == (y1 - y0, x1 - x0)
          and abs(float(tif_both[80 - y0, 96 - x0].mean()) - sky_local) < 0.02
          and abs(float(jpg_both[80 - y0, 96 - x0].mean()) - sky_local) < 0.03,
          f'shape {tif_both.shape}, tif {tif_both[80 - y0, 96 - x0].mean():.3f}, jpg {jpg_both[80 - y0, 96 - x0].mean():.3f}')


def _test_close_event(check, app, tmp):
    w = A.MainWindow()
    w.resize(1100, 680)
    w.show()
    out_file = tmp / 'writer_done.txt'

    class _Writer(QThread):
        def __init__(self):
            super().__init__()
            self.writes = True
            self.stop_called = False
            self.done_flag = False

        def stop(self):
            self.stop_called = True

        def run(self):
            time.sleep(0.25)
            out_file.write_text('ok', encoding='utf-8')
            self.done_flag = True

    class _Reader(QThread):
        def __init__(self):
            super().__init__()
            self.writes = False
            self.stop_called = False
            self._ev = threading.Event()

        def stop(self):
            self.stop_called = True
            self._ev.set()

        def run(self):
            self._ev.wait(10.0)

    wr, rd = _Writer(), _Reader()
    w._keep(wr, writes=True)
    w._keep(rd)
    time.sleep(0.03)
    w.close()
    app.processEvents()
    check('closeEvent waits for writing thread without stopping it',
          not wr.stop_called and wr.done_flag and not wr.isRunning() and out_file.exists(),
          f'stop={wr.stop_called} done={wr.done_flag} running={wr.isRunning()}')
    check('closeEvent stops and waits for read-only thread',
          rd.stop_called and not rd.isRunning(), f'stop={rd.stop_called} running={rd.isRunning()}')
    check('Worker marks stackfile.export as writing and plain tasks as read-only',
          Worker(stackfile.export, None).writes is True and Worker(lambda: None).writes is False)


def run(check, shots=None):
    app = QApplication.instance() or QApplication(sys.argv[:1])
    theme.font.__defaults__ = (*theme.font.__defaults__[:2], 'Segoe UI')
    theme.apply(app)

    orig = (A.QSettings, A.remember_project, A.recent_projects, A.MainWindow.start_run, tools.CONFIG_DIR)
    runs = []

    def pump(sec, until=lambda: False):
        end = time.time() + sec
        while time.time() < end and not until():
            app.processEvents()
            time.sleep(0.01)

    with tempfile.TemporaryDirectory(prefix='gate_r3_') as td:
        tmp = Path(td)
        tools.CONFIG_DIR = tmp / 'cfg'
        A.QSettings = _FakeSettings
        A.remember_project = lambda *_: None
        A.recent_projects = lambda: []
        A.MainWindow.start_run = lambda self, *a, **k: (self._commit_finish(), runs.append(a))
        try:
            _test_st_export(check, tmp)
            _test_close_event(check, app, tmp)

            proj_dir = tmp / 'proj'
            p, f_lin, f_sl = _make_project(proj_dir)

            w = A.MainWindow()
            w.resize(1440, 900)
            w.show()
            w.open_project(str(proj_dir))
            w.rail.select(5)
            pump(20, lambda: getattr(w, '_last_final', None) is not None)
            pump(0.4)

            def shot(name):
                if shots is not None:
                    Path(shots).mkdir(parents=True, exist_ok=True)
                    w.grab().save(str(Path(shots) / f'{name}.png'))

            def check_buttons(tag):
                bad_btns = [b.text() for b in w.findChildren(QPushButton)
                            if b.isVisible() and b.fontMetrics().horizontalAdvance(b.text().replace('&', '')) > b.width() - 2]
                check(f'no cut-off buttons ({tag})', not bad_btns, str(bad_btns))

            # 1: _start_preview reloads when file mtime_ns / size changes
            prev1 = w.preview
            mean1 = float(w._last_final.mean())
            full2, sl2 = _make_sky(level=0.05, dust=False, big_neb=True)
            imageio.write_fits_rgb(f_lin, full2)
            imageio.write_fits_rgb(f_sl, sl2)
            st = f_lin.stat()
            os.utime(f_lin, ns=(st.st_atime_ns, st.st_mtime_ns + 2_000_000_000))
            os.utime(f_sl, ns=(st.st_atime_ns, st.st_mtime_ns + 2_000_000_000))
            w._enter_finish()
            pump(6, lambda: w.preview is not prev1 and getattr(w, '_last_final', None) is not None)
            pump(0.5)
            mean2 = float(w._last_final.mean())
            check('_start_preview reloads when input mtime_ns/size changes',
                  w.preview is not prev1 and mean2 > mean1 + 0.05, f'{mean1:.3f} -> {mean2:.3f}')

            # Restore dusty image for remaining GUI tests
            full1, sl1 = _make_sky(level=0.08, dust=True)
            imageio.write_fits_rgb(f_lin, full1)
            imageio.write_fits_rgb(f_sl, sl1)
            st = f_lin.stat()
            os.utime(f_lin, ns=(st.st_atime_ns, st.st_mtime_ns + 4_000_000_000))
            os.utime(f_sl, ns=(st.st_atime_ns, st.st_mtime_ns + 4_000_000_000))
            prev2 = w.preview
            w._enter_finish()
            pump(6, lambda: w.preview is not prev2 and getattr(w, '_last_final', None) is not None)
            pump(0.5)

            shot('finish_1440')
            check_buttons('finish 1440x900')

            # 4: Recipes (save, filter, apply + clamp + ignore unknown, undo, delete, corrupt file)
            check('Recipes button visible and enabled on Finish', w.b_recipes.isVisible() and w.b_recipes.isEnabled())
            w.f_rows['exposure'].set_value(0.65, emit=True)
            w.f_rows['saturation'].set_value(0.35, emit=True)
            w.crop_cut = [0.1, 0.1, 0.1, 0.1]
            w.dust_spots = [[0.65, 0.50, 0.05]]
            ok_save = w.save_recipe('M31 soft')
            rfile = tools.CONFIG_DIR / 'recipes.json'
            rdata = json.loads(rfile.read_text(encoding='utf-8')) if rfile.exists() else {}
            saved_vals = (rdata.get('recipes') or {}).get('finish', {}).get('M31 soft', {})
            check('recipe saved in recipes.json beside tools.json without crop/dust',
                  ok_save and abs(saved_vals.get('exposure', 0) - 0.65) < 1e-3
                  and not ({'crop', 'dust', 'name', '_rest', 'ha_local'} & set(saved_vals)), str(list(saved_vals)[:8]))

            # Add a recipe for another finish stage + an out-of-range/unknown-key recipe
            rdata['recipes']['mw_layers'] = {'OtherStage': {'exposure': 1.0}}
            rdata['recipes']['finish']['ClampTest'] = {'exposure': 99.0, 'bogus_key': 42, 'crop': [0.3, 0.3, 0.3, 0.3]}
            rfile.write_text(json.dumps(rdata), encoding='utf-8')
            menu = w._build_recipes_menu()
            mtexts = [a.text() for a in menu.actions() if a.text()]
            check('recipes menu filters by finish stage',
                  'M31 soft' in mtexts and 'ClampTest' in mtexts and 'OtherStage' not in mtexts, str(mtexts))

            w.f_rows['exposure'].set_value(0.0, emit=True)
            w.apply_recipe('ClampTest')
            check('apply_recipe clamps values, ignores unknown keys, preserves crop/dust',
                  abs(w.ui_vals['exposure'] - 2.0) < 1e-4 and 'bogus_key' not in w.ui_vals
                  and w.crop_cut == [0.1, 0.1, 0.1, 0.1] and w.dust_spots == [[0.65, 0.50, 0.05]],
                  f"exp={w.ui_vals.get('exposure')}")
            w.undo()
            check('apply_recipe is undoable in one step', abs(w.ui_vals['exposure'] - 0.0) < 1e-4, str(w.ui_vals.get('exposure')))
            check('delete_recipe removes recipe', w.delete_recipe('M31 soft')
                  and 'M31 soft' not in json.loads(rfile.read_text(encoding='utf-8'))['recipes'].get('finish', {}))

            # Corrupt recipes.json kept intact and reported
            rfile.write_text('{corrupt_json', encoding='utf-8')
            ok_corrupt = w.save_recipe('ShouldNotOverwrite')
            check('corrupt recipes.json is preserved and reported',
                  not ok_corrupt and rfile.read_text(encoding='utf-8') == '{corrupt_json' and bool(w.h_status.text()))

            # Reset crop/dust before dust GUI tests
            w.crop_cut = None
            w.dust_spots = []
            w._show_final(keep_view=False)
            pump(0.1)

            # 5c: Dust GUI mode (button, click place, wheel resize, click remove, Esc, Enter, undo, commit)
            check('Dust button visible and enabled next to Crop', w.b_dust.isVisible() and w.b_dust.isEnabled())
            w.start_dust()
            pump(0.1)
            check('dust bar replaces view tools and has one blue button',
                  w.dust_bar.isVisible() and not w.b_dust.isVisible() and not w.b_crop.isVisible()
                  and len([b for b in w.findChildren(QPushButton) if b.isVisible() and b.objectName() == 'primary']) == 1)
            check_buttons('dust 1440x900')
            v = w.viewer
            r_geom, _ = v._geom()
            spot_pt = QPointF(r_geom.left() + r_geom.width() * 0.65, r_geom.top() + r_geom.height() * 0.50).toPoint()
            QTest.mousePress(v, Qt.MouseButton.LeftButton, pos=spot_pt)
            QTest.mouseRelease(v, Qt.MouseButton.LeftButton, pos=spot_pt)
            pump(0.05)
            check('clicking image places a dust circle', len(v.dust) == 1, str(v.dust))
            r0 = v.dust_r
            ev = QWheelEvent(QPointF(spot_pt), QPointF(spot_pt), QPoint(0, 0), QPoint(0, 120),
                             Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False)
            QApplication.sendEvent(v, ev)
            pump(0.05)
            check('wheel changes dust circle radius', v.dust_r > r0, f'{r0:.4f} -> {v.dust_r:.4f}')
            # Click existing circle to remove it
            QTest.mousePress(v, Qt.MouseButton.LeftButton, pos=spot_pt)
            QTest.mouseRelease(v, Qt.MouseButton.LeftButton, pos=spot_pt)
            pump(0.05)
            check('clicking existing dust circle removes it', len(v.dust) == 0, str(v.dust))
            # Place again and cancel with Esc
            QTest.mousePress(v, Qt.MouseButton.LeftButton, pos=spot_pt)
            QTest.mouseRelease(v, Qt.MouseButton.LeftButton, pos=spot_pt)
            pump(0.05)
            shot('dust_1440')
            QTest.keyClick(v, Qt.Key.Key_Escape)
            pump(0.05)
            check('Esc cancels dust edits', w.dust_spots == [] and v.dust is None)
            # Re-enter, place, Apply with Enter, test undo/redo and project.json save
            w.start_dust()
            pump(0.05)
            r_geom, _ = v._geom()
            spot_pt = QPointF(r_geom.left() + r_geom.width() * 0.65, r_geom.top() + r_geom.height() * 0.50).toPoint()
            QTest.mousePress(v, Qt.MouseButton.LeftButton, pos=spot_pt)
            QTest.mouseRelease(v, Qt.MouseButton.LeftButton, pos=spot_pt)
            pump(0.05)
            QTest.keyClick(v, Qt.Key.Key_Return)
            pump(0.05)
            check('Enter applies dust circles', len(w.dust_spots) == 1 and v.dust is None, str(w.dust_spots))
            w.undo()
            check('dust edit is undoable', w.dust_spots == [], str(w.dust_spots))
            w.redo()
            check('dust edit is redoable', len(w.dust_spots) == 1, str(w.dust_spots))
            w._commit_finish()
            exp_p = Project(proj_dir).data['pipeline'][Project(proj_dir).index_of('export')].get('params', {})
            check('dust stored as export param', len(exp_p.get('dust') or []) == 1, str(exp_p.get('dust')))

            # 6: Clipping warning (button next to histogram + J key, red >=254, blue <=1, preview only)
            check('Clipping toggle button visible next to histogram', w.b_clip.isVisible() and not w.b_clip.isChecked())
            was_look = w.ui_vals.get('look')
            w.ui_vals['look'] = 'clean'
            w.apply_recipe('x', {'exposure': 0.5, 'bg_smooth': 0.8})
            check('recipe leaves sliders the clean look hides', w.ui_vals['exposure'] == 0.5 and w.ui_vals.get('bg_smooth') != 0.8, str(w.ui_vals.get('bg_smooth')))
            w.undo()
            w.ui_vals['look'] = was_look
            w.start_dust()
            seen = v.after
            w.view_actual()
            check('100% keeps the picture while dust circles are open', v.after is seen and v.dust is not None)
            w.end_dust(False)
            w._closing = True
            n = len(w._workers)
            w._keep(None)
            check('nothing new starts while the window closes', len(w._workers) == n)
            w._closing = False
            w._stop_preview()                                   # a late frame must not replace the probe
            probe_rgb = np.full((120, 180, 3), 0.5, np.float32)
            probe_rgb[:40, :60] = (0.2, 254.0 / 255.0, 0.2)     # one channel >= 254 -> red
            probe_rgb[:40, 60:120] = (0.0, 1.0 / 255.0, 0.0)    # all channels <= 1 -> blue
            probe_rgb[40:80, 60:120] = (0.0, 0.5, 0.5)          # only one channel <= 1 -> NOT blue
            from astrostudio.gui.widgets import to_qimage
            v.set_images(to_qimage(probe_rgb), None, keep_view=False)
            QTest.keyClick(v, Qt.Key.Key_J)
            pump(0.05)
            v.grab()                                            # forces paintEvent -> builds _clip_img
            cimg = v._clip_img
            c_hi = cimg.pixelColor(20, 20) if cimg else None
            c_lo = cimg.pixelColor(80, 20) if cimg else None
            c_one_lo = cimg.pixelColor(80, 60) if cimg else None
            c_mid = cimg.pixelColor(150, 80) if cimg else None
            orig_hi = v.after.pixelColor(20, 20)
            check('J key toggles clipping warning: red >=254, blue all <=1, mid/partial unchanged, source untouched',
                  w.b_clip.isChecked() and v.show_clip and cimg is not None
                  and c_hi.red() > 200 and c_hi.green() < 80 and c_hi.blue() < 80
                  and c_lo.blue() > 200 and c_lo.red() < 80
                  and c_one_lo.red() == 0 and abs(c_one_lo.green() - 128) <= 2 and abs(c_one_lo.blue() - 128) <= 2
                  and abs(c_mid.red() - 128) <= 2 and orig_hi.green() >= 254,
                  f'hi={c_hi and c_hi.getRgb()} lo={c_lo and c_lo.getRgb()} one={c_one_lo and c_one_lo.getRgb()}')
            shot('clip_1440')
            QTest.keyClick(v, Qt.Key.Key_J)
            pump(0.05)
            check('J key toggles clipping warning off', not w.b_clip.isChecked() and not v.show_clip)

            # Small window layout (1100x680) + screenshots
            w.resize(1100, 680)
            w._show_final(keep_view=False)
            pump(0.15)
            shot('finish_1100')
            check_buttons('finish 1100x680')
            w.b_clip.setChecked(True)
            pump(0.05)
            shot('clip_1100')
            w.b_clip.setChecked(False)
            w.start_dust()
            pump(0.1)
            shot('dust_1100')
            check_buttons('dust 1100x680')
            w.end_dust(False)
            w.close()
        finally:
            A.QSettings, A.remember_project, A.recent_projects, A.MainWindow.start_run, tools.CONFIG_DIR = orig


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    fails = []

    def _check(name, ok, note=''):
        print(f"{'PASS' if ok else 'FAIL'}  {name}  {note}", flush=True)
        if not ok:
            fails.append(name)

    shots_dir = sys.argv[1] if len(sys.argv) > 1 else None
    run(_check, shots=shots_dir)
    print(f'\n{len(fails)} failed' if fails else '\nall passed', flush=True)
    sys.exit(1 if fails else 0)
