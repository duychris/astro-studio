"""Verification & screenshots for UI wave 3 (feat/giao-dien-dot1).

Usage:
  python -s gate/gui_dot3.py [vi|en] [<du-an dir>] [<out dir>]

Always runs offscreen with mocked QSettings and never touches Pictures/ or SynologyDrive/.
Cleans up all temporary project copies on exit."""
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
lang = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in ('vi', 'en') else 'vi'
src_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else None
out_dir = (Path(sys.argv[3]) / lang) if len(sys.argv) > 3 else None
os.environ['ASTRO_LANG'] = lang
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
sys.stdout.reconfigure(encoding='utf-8')

import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PyQt6.QtCore import QEvent, QObject, QPointF, Qt, pyqtSignal  # noqa: E402
from PyQt6.QtGui import QMouseEvent  # noqa: E402
from PyQt6.QtWidgets import QApplication, QPushButton  # noqa: E402

from astrostudio import imageio, stages  # noqa: E402
from astrostudio.gui import app as A, common as CMOD, theme  # noqa: E402
from astrostudio.gui.pages import run as run_mod  # noqa: E402
from astrostudio.project import Project  # noqa: E402

bad = []


def check(name, ok, detail=''):
    print(('ok  ' if ok else 'FAIL'), name, f'({detail})' if detail else '', flush=True)
    if not ok:
        bad.append(f'{name}: {detail}' if detail else name)


settings_store = {}


class FakeSettings:
    def __init__(self, *_):
        pass

    def value(self, k, d=None, **_):
        return settings_store.get(k, d)

    def setValue(self, k, v):
        settings_store[k] = v

    def sync(self):
        pass


class FakeProcess(QObject):
    ProcessChannelMode = run_mod.QProcess.ProcessChannelMode
    ProcessState = run_mod.QProcess.ProcessState
    readyReadStandardOutput = pyqtSignal()
    finished = pyqtSignal(int, object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.started_args = None

    def setWorkingDirectory(self, _):
        pass

    def setProcessChannelMode(self, _):
        pass

    def setProcessEnvironment(self, _):
        pass

    def start(self, exe, args):
        self.started_args = (exe, list(args))

    def state(self):
        return run_mod.QProcess.ProcessState.NotRunning

    def readAllStandardOutput(self):
        return b''


orig_QSettings = A.QSettings
orig_remember = A.remember_project
orig_recent = A.recent_projects
orig_start_run = A.MainWindow.start_run
orig_QProcess = run_mod.QProcess

runs_started = []
tmp = Path(tempfile.mkdtemp(prefix=f'astro_dot3_{lang}_'))
try:
    A.QSettings = FakeSettings
    A.remember_project = lambda *_: None
    A.recent_projects = lambda: []
    A.MainWindow.start_run = lambda self, *a, **k: runs_started.append((a, k))

    app = QApplication(sys.argv[:1])
    theme.FONT = 'Segoe UI'
    theme.font.__defaults__ = (*theme.font.__defaults__[:2], 'Segoe UI')
    theme.apply(app)

    def pump(sec):
        t = time.time()
        while time.time() - t < sec:
            app.processEvents()
            time.sleep(0.02)

    # =========================================================================
    # Bug-fix checks: (a) start_run(force_from=True), (b) closeEvent & _on_output, (c) _close_project align.npz
    # =========================================================================
    w = A.MainWindow()
    w.resize(1440, 900)
    w.show()
    pump(0.1)

    # (a) start_run(force_from=True) must drop the chosen step AND every step after it
    p_a_dir = tmp / 'bug_a'
    pl_a = [
        {'stage': 'load', 'params': {'file': str(p_a_dir / 'in.fits')}},
        {'stage': 'bge', 'params': {'method': 'subsky', 'degree': 1}},
        {'stage': 'finish', 'params': {'preset': 'clean'}},
        {'stage': 'export', 'params': {'name': 'final'}},
    ]
    p_a = Project.create(p_a_dir, 'BugA', pl_a)
    keys = p_a.keys()
    for i, sid in enumerate([p_a.stage_id(j) for j in range(len(pl_a))]):
        d = p_a.root / 'cache' / sid
        d.mkdir(parents=True, exist_ok=True)
        art_file = d / f'out_{i}.dat'
        art_file.write_bytes(b'x')
        art = {'outputs': [str(art_file)]} if sid.endswith('export') else {'image' if i >= 2 else 'linear': str(art_file)}
        p_a.data['state'][sid] = {'status': 'done', 'key': keys[i], 'seconds': 1.0, 'art': art}
    p_a.save()

    w.open_project(str(p_a.root))
    pump(0.05)
    run_mod.QProcess = FakeProcess
    try:
        orig_start_run(w, start=p_a.stage_id(1), force_from=True)
    finally:
        run_mod.QProcess = orig_QProcess
        if hasattr(w, '_tick'):
            w._tick.stop()
        w.proc = None

    p_a_after = Project(p_a.root)
    st_after = {sid: st for sid, st, *_ in p_a_after.status()}
    state_keys = set(p_a_after.data['state'].keys())
    check('bug(a) force_from drops chosen step and all later steps',
          state_keys == {'00_load'} and st_after['00_load'] == 'done'
          and all(st_after[k] == 'todo' for k in ('01_bge', '02_finish', '03_export')),
          f'state={sorted(state_keys)}, status={st_after}')

    # (b2) _on_output must not crash when self.proc is None
    w.proc = None
    on_out_err = ''
    try:
        w._on_output()
    except Exception as e:  # noqa: BLE001
        on_out_err = f'{type(e).__name__}: {e}'
    check('bug(b2) _on_output handles self.proc is None safely', not on_out_err, on_out_err or 'no error')

    # (c) _close_project releases self._pano_align so align.npz is closed and removable on Windows
    p_c_dir = tmp / 'bug_c'
    pl_c = [
        {'stage': 'pano_align', 'params': {'lights': []}},
        {'stage': 'pano_view', 'params': {}},
        {'stage': 'mw_layers', 'params': {}},
        {'stage': 'export', 'params': {'name': 'final'}},
    ]
    p_c = Project.create(p_c_dir, 'BugC', pl_c)
    align_dir = p_c.root / 'cache' / '00_pano_align'
    align_dir.mkdir(parents=True, exist_ok=True)
    npz_path = align_dir / 'align.npz'
    json_path = align_dir / 'align.json'
    np.savez(npz_path,
             covered=np.ones((20, 40), dtype=bool),
             picture=np.zeros((20, 40, 3), dtype=np.uint8),
             H=np.eye(3, dtype=np.float64))
    json_path.write_text(json.dumps({
        'grid': [0.0, 0.5, 0.02, 40, 20],
        'scene': {'centre': [0.0, 0.0, 1.0], 'top': 30.0},
        'native': 0.02,
    }), encoding='utf-8')
    c_keys = p_c.keys()
    p_c.data['state']['00_pano_align'] = {
        'status': 'done',
        'key': c_keys[0],
        'seconds': 1.0,
        'art': {'pano': str(json_path), 'pano_info': [{'name': 'f1.nef', 'exp': 15, 'layer': 'trời', 'sweep': 1, 'stars': 50, 'resid_arcsec': 30.0}]},
    }
    p_c.save()

    w.open_project(str(p_c.root))
    w.rail.select(2)
    pump(0.1)
    loaded_align = w._pano_align[1]
    had_handle = loaded_align is not None and getattr(loaded_align, 'z', None) is not None and loaded_align.z.fid is not None
    w._close_project()
    pump(0.05)
    handle_closed = loaded_align is not None and loaded_align.z.fid is None
    unlink_err = ''
    try:
        npz_path.unlink()
    except OSError as e:
        unlink_err = f'{type(e).__name__}: {e}'
    check('bug(c) _close_project releases _pano_align and closes align.npz',
          had_handle and w._pano_align == (None, None) and handle_closed and not unlink_err,
          f'had_handle={had_handle}, released={w._pano_align == (None, None)}, closed={handle_closed}, unlink={unlink_err or "ok"}')

    # =========================================================================
    # Item 1: Export page & st_export (byte-exact defaults, formats, web_size, dir, no overwrite, estimate)
    # =========================================================================
    p_e_dir = tmp / 'item1_export'
    pl_e = [
        {'stage': 'load', 'params': {'file': str(p_e_dir / 'in.fits')}},
        {'stage': 'finish', 'params': {'preset': 'clean'}},
        {'stage': 'export', 'params': {'name': 'final', 'quality': 95}},
    ]
    p_e = Project.create(p_e_dir, 'ExportTest', pl_e)
    fin_dir = p_e.root / 'cache' / '01_finish'
    fin_dir.mkdir(parents=True, exist_ok=True)
    fin_tif = fin_dir / 'finish.tif'
    yy, xx = np.mgrid[0:1600, 0:2400].astype(np.float32)
    syn = np.stack([xx / 2400.0, yy / 1600.0, 0.5 * (1.0 - xx / 2400.0)], axis=-1)
    imageio.write_tif16(fin_tif, syn)
    e_keys_before = p_e.keys()
    p_e.data['state']['00_load'] = {'status': 'done', 'key': e_keys_before[0], 'seconds': 0.1, 'art': {'linear': str(fin_tif)}}
    p_e.data['state']['01_finish'] = {'status': 'done', 'key': e_keys_before[1], 'seconds': 0.1, 'art': {'image': str(fin_tif)}}
    p_e.save()

    # Byte-for-byte identity of default st_export vs legacy reference
    ref_dir = tmp / 'ref_export'
    ref_dir.mkdir()
    ref_tif = ref_dir / 'final_16bit.tif'
    shutil.copyfile(fin_tif, ref_tif)
    ref_a = imageio.read_tif16(fin_tif)
    imageio.write_jpg(ref_dir / 'final.jpg', ref_a, 95)
    imageio.write_jpg(ref_dir / 'final_preview.jpg', ref_a, 92, 1600)

    exp_work = p_e.root / 'cache' / '02_export'
    exp_work.mkdir(parents=True, exist_ok=True)
    ctx_e = stages.Context(root=p_e.root, work=exp_work, tools={}, siril=None, log=lambda *_: None)
    res_def = stages.st_export(ctx_e, {'name': 'final', 'quality': 95}, {'image': str(fin_tif)})
    out_paths = [Path(x) for x in res_def['outputs']]
    exact = (len(out_paths) == 3
             and out_paths[0].read_bytes() == ref_tif.read_bytes()
             and out_paths[1].read_bytes() == (ref_dir / 'final.jpg').read_bytes()
             and out_paths[2].read_bytes() == (ref_dir / 'final_preview.jpg').read_bytes())
    check('item1 default st_export produces exact 3 files byte-for-byte', exact,
          str([p.name for p in out_paths]))

    # GUI: default settings do not pollute project.json or change cache key; estimate works
    w.open_project(str(p_e.root))
    w.rail.select(6)
    pump(0.1)
    est_all = w.e_est.text()
    w._export()
    p_e_re = Project(p_e.root)
    ep = p_e_re.data['pipeline'][2]['params']
    check('item1 default GUI export keeps project.json clean & cache key identical',
          set(ep.keys()) == {'name', 'quality'} and p_e_re.keys() == e_keys_before,
          f'params={ep}')

    # Unchecking TIF updates estimate; unchecking all 3 disables export button
    w.e_fmts['tif'].setChecked(False)
    pump(0.05)
    est_no_tif = w.e_est.text()
    check('item1 size estimate updates when formats change',
          est_all != est_no_tif and ('MB' in est_all or 'KB' in est_all),
          f'{est_all!r} -> {est_no_tif!r}')
    w.e_fmts['jpg'].setChecked(False)
    w.e_fmts['web'].setChecked(False)
    pump(0.05)
    check('item1 unchecking all formats disables export button', not w.b_export.isEnabled())

    # Custom formats, web_size=2048, external dir + no overwrite of user file
    ext_dir = tmp / 'user_exports'
    ext_dir.mkdir()
    user_file = ext_dir / 'final.jpg'
    user_file.write_bytes(b'USER_OWN_PHOTO_DO_NOT_OVERWRITE')
    w.e_fmts['jpg'].setChecked(True)
    w.e_fmts['web'].setChecked(True)
    w.e_web_size.setCurrentIndex(w.e_web_size.findData(2048))
    w._set_export_dir(str(ext_dir))
    pump(0.05)
    w._export()
    ep2 = Project(p_e.root).data['pipeline'][2]['params']
    check('item1 custom options saved only when non-default',
          ep2.get('dir') == str(ext_dir) and ep2.get('formats') == ['jpg', 'web'] and ep2.get('web_size') == 2048,
          str(ep2))
    res_ext = stages.st_export(ctx_e, ep2, {'image': str(fin_tif)})
    ext_outs = [Path(x) for x in res_ext['outputs']]
    web_im = cv2.imdecode(np.fromfile(str(ext_outs[1]), np.uint8), cv2.IMREAD_COLOR)
    check('item1 external export preserves user file, writes _v2 with chosen formats & 2048 long edge',
          user_file.read_bytes() == b'USER_OWN_PHOTO_DO_NOT_OVERWRITE'
          and [p.name for p in ext_outs] == ['final_v2.jpg', 'final_v2_preview.jpg']
          and max(web_im.shape[:2]) == 2048,
          f'files={[p.name for p in ext_outs]}, web_shape={web_im.shape[:2]}')
    # Re-exporting updates final_v2 without creating _v3 and still leaves user's final.jpg intact
    res_ext2 = stages.st_export(ctx_e, ep2, {'image': str(fin_tif)})
    check('item1 re-export updates app-owned _v2 without touching user file',
          user_file.read_bytes() == b'USER_OWN_PHOTO_DO_NOT_OVERWRITE'
          and [Path(x).name for x in res_ext2['outputs']] == ['final_v2.jpg', 'final_v2_preview.jpg'],
          str([Path(x).name for x in res_ext2['outputs']]))
    # web_size=0 exports original dimensions; web_size=4096 does not upscale 2400x1600
    res_orig = stages.st_export(ctx_e, {'name': 'origtest', 'dir': str(ext_dir), 'formats': ['web'], 'web_size': 0}, {'image': str(fin_tif)})
    im_orig = cv2.imdecode(np.fromfile(res_orig['outputs'][0], np.uint8), cv2.IMREAD_COLOR)
    res_4k = stages.st_export(ctx_e, {'name': 'k4test', 'dir': str(ext_dir), 'formats': ['web'], 'web_size': 4096}, {'image': str(fin_tif)})
    im_4k = cv2.imdecode(np.fromfile(res_4k['outputs'][0], np.uint8), cv2.IMREAD_COLOR)
    check('item1 web_size=0 keeps full size and web_size=4096 does not upscale',
          im_orig.shape[:2] == (1600, 2400) and im_4k.shape[:2] == (1600, 2400),
          f'orig={im_orig.shape[:2]}, 4k={im_4k.shape[:2]}')
    w._close_project()

    # =========================================================================
    # Item 2: Recent projects list (thumbnails, project type, background disk size)
    # =========================================================================
    r_dso = tmp / 'recent_dso'
    r_pano = tmp / 'recent_pano'
    r_trails = tmp / 'recent_trails'
    Project.create(r_dso, 'M42 Test', [{'stage': 'load', 'params': {}}, {'stage': 'finish', 'params': {'preset': 'clean'}}, {'stage': 'export', 'params': {}}])
    Project.create(r_pano, 'Pano Test', [{'stage': 'pano_align', 'params': {}}, {'stage': 'pano_view', 'params': {}}, {'stage': 'mw_layers', 'params': {}}, {'stage': 'export', 'params': {}}])
    Project.create(r_trails, 'Trails Test', [{'stage': 'star_trails', 'params': {}}, {'stage': 'trails_finish', 'params': {}}, {'stage': 'export', 'params': {}}])
    (r_dso / 'output').mkdir()
    cv2.imencode('.jpg', np.full((120, 160, 3), 180, dtype=np.uint8))[1].tofile(str(r_dso / 'output' / 'final_preview.jpg'))
    (r_dso / 'cache' / '00_load').mkdir(parents=True)
    (r_dso / 'cache' / '00_load' / 'blob.bin').write_bytes(b'\0' * (2 * 1024 * 1024))
    (r_pano / 'cache' / '00_pano_align').mkdir(parents=True)
    (r_pano / 'cache' / '00_pano_align' / 'blob.bin').write_bytes(b'\0' * (512 * 1024))

    A.recent_projects = lambda: [str(r_dso), str(r_pano), str(r_trails)]
    t0 = time.time()
    w._fill_recent()
    dt_fill = time.time() - t0
    check('item2 _fill_recent returns immediately (non-blocking)', dt_fill < 0.5 and w.recent.count() == 3,
          f'{dt_fill * 1000:.0f} ms, count={w.recent.count()}')
    # Wait for background _RecentLoader to finish
    t_wait = time.time()
    while w._recent_loader and w._recent_loader.isRunning() and time.time() - t_wait < 5.0:
        pump(0.05)
    pump(0.1)
    texts = [w.recent.item(i).text() for i in range(w.recent.count())]
    dso_px = w.recent.item(0).icon().pixmap(56, 42).toImage()
    dso_center = dso_px.pixelColor(28, 21)
    check('item2 recent items show type, background size and loaded thumbnail',
          'Deep-sky' in texts[0] and '2 MB' in texts[0] and dso_center.red() > 140
          and ('Pano' in texts[1] or 'panorama' in texts[1]) and ('512 KB' in texts[1] or '524 KB' in texts[1] or '525 KB' in texts[1] or 'KB' in texts[1])
          and ('Vệt sao' in texts[2] or 'Trails' in texts[2]) and ('KB' in texts[2] or 'MB' in texts[2]),
          f'texts={texts}, dso_thumb_r={dso_center.red()}')
    A.recent_projects = lambda: []

    # =========================================================================
    # Item 4: Small UI polish (Ctrl+B compact rail + tooltip, Language in View menu,
    #         readable log summary, elided caption, star-trails segmented groups)
    # =========================================================================
    # (4a) Ctrl+B collapses step rail to 56 px icon column & hover shows step name
    w.resize(1440, 900)
    pump(0.1)
    was_expanded = not w.rail.compact and w.rail.width() >= 200
    w._toggle_rail_compact()
    pump(0.1)
    is_compact = w.rail.compact and w.rail.width() <= 60
    r0 = w.rail._row(0).center()
    w.rail.mouseMoveEvent(QMouseEvent(QEvent.Type.MouseMove, r0, r0, Qt.MouseButton.NoButton, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier))
    tip0 = w.rail.toolTip()
    w._toggle_rail_compact()
    pump(0.1)
    restored = not w.rail.compact and w.rail.width() >= 200
    w._rail_pinned = None
    check('item4a Ctrl+B collapses rail to icon column and hover shows step name',
          was_expanded and is_compact and (A.STEPS[0] in tip0) and restored,
          f'expanded={was_expanded}, compact={is_compact}, tip={tip0!r}, restored={restored}')

    # (4b) Language menu is inside View menu, not top-level menu bar
    top_menus = [a.text() for a in w.menuBar().actions()]
    view_act = next(a for a in w.menuBar().actions() if 'Xem' in a.text() or 'View' in a.text())
    view_sub = [a.text() for a in view_act.menu().actions()]
    has_top_lang = any('Language' in t for t in top_menus)
    has_view_lang = any('Language' in t for t in view_sub)
    check('item4b Language menu moved inside View menu',
          not has_top_lang and has_view_lang and len(w.lang_group.actions()) == 2,
          f'top={top_menus}, view_lang={has_view_lang}')

    # (4c) Readable log summary instead of '== finished in 2041.2s'
    s_fin = CMOD._log_summary('[21:45:12] == finished in 2041.2s')
    s_done = CMOD._log_summary('[21:40:00]    done in 125.4s')
    check('item4c readable log summary replaces raw "== finished in 2041.2s"',
          '==' not in s_fin and '2041' not in s_fin and '34' in s_fin and '2' in s_done,
          f'{s_fin!r} | {s_done!r}')

    # (4d) Caption under image elides with '…' when narrow, keeping full text in tooltip
    long_cap = 'Ảnh đầy đủ 6000×4000 (lần xuất gần nhất, chưa cắt viền, chưa có các chỉnh sửa mới rất dài để kiểm tra dấu ba chấm)'
    w.v_caption.setFixedWidth(160)
    w.v_caption.setText(long_cap)
    pump(0.05)
    cap_shown = w.v_caption.text()
    cap_tip = w.v_caption.toolTip()
    w.v_caption.setMinimumWidth(0)
    w.v_caption.setMaximumWidth(16777215)
    check('item4d image caption elides with ellipsis when narrow and keeps full tooltip',
          '…' in cap_shown and len(cap_shown) < len(long_cap) and cap_tip == long_cap,
          f'shown={cap_shown!r}')

    # (4e) Star-trails finish page uses segmented group tabs instead of one long column
    p_tr_dir = tmp / 'item4_trails'
    p_tr = Project.create(p_tr_dir, 'TrailsTabs', [
        {'stage': 'star_trails', 'params': {}},
        {'stage': 'trails_finish', 'params': {}},
        {'stage': 'export', 'params': {'name': 'final'}},
    ])
    (p_tr.root / 'run.log').write_text('[21:45:12] == finished in 2041.2s\n', encoding='utf-8')
    w.open_project(str(p_tr.root))
    check('item4c opening project summarizes run.log last line',
          '==' not in w.log_last.fullText() and '34' in w.log_last.fullText(),
          repr(w.log_last.fullText()))
    w.rail.select(5)
    pump(0.15)
    qt = w.land['trails_finish']
    qt.body.setEnabled(True)        # enable sliders & group tabs as on a ready project
    tab_counts = []
    for ti in range(len(qt.groups)):
        qt.group.button(ti).click()
        pump(0.03)
        vis = [k for k, r in qt.rows.items() if r.isVisibleTo(qt.body)]
        tab_counts.append(len(vis))
    # Put dots on all 5 groups and check no button text cutoff
    w._ui_root = p_tr.root
    w.ui_vals = dict(A.LAND['trails_finish'][1])
    for key, val in (('trail_ev', 0.5), ('sky_temp', 0.2), ('sky_ev', 0.3), ('ground_ev', 0.3), ('exposure', 0.2)):
        qt.rows[key].set_value(val, emit=True)
    pump(0.05)
    all_dots = all('•' in b.text() for b in qt.group.buttons())
    trail_cuts = [b.text() for b in qt.group.buttons()
                  if b.fontMetrics().horizontalAdvance(b.text().replace('&', '')) > b.width() - 2]
    check('item4e star trails finish splits 24 sliders into 5 segmented groups with dots and no cutoff',
          tab_counts == [8, 4, 2, 3, 7] and all_dots and not trail_cuts,
          f'counts={tab_counts}, dots={all_dots}, cuts={trail_cuts}')
    w._close_project()

    # (b1) closeEvent waits for QThreads in self._workers
    slow_done = []
    worker = A.Worker(lambda: (time.sleep(0.35), slow_done.append(True)))
    w._keep(worker)
    pump(0.05)
    was_running = worker.isRunning()
    w.close()
    still_running = worker.isRunning()
    check('bug(b1) closeEvent waits for QThreads in _workers',
          was_running and not still_running and bool(slow_done),
          f'was_running={was_running}, still_running={still_running}, finished={bool(slow_done)}')
    if still_running:
        worker.wait(2000)

finally:
    A.QSettings = orig_QSettings
    A.remember_project = orig_remember
    A.recent_projects = orig_recent
    A.MainWindow.start_run = orig_start_run
    run_mod.QProcess = orig_QProcess
    shutil.rmtree(tmp, ignore_errors=True)

print('FAILED: ' + '; '.join(bad) if bad else 'all ok', flush=True)
sys.stdout.flush()
os._exit(1 if bad else 0)
