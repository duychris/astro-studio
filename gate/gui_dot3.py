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

import numpy as np  # noqa: E402
from PyQt6.QtCore import QObject, pyqtSignal  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from astrostudio.gui import app as A, theme  # noqa: E402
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
