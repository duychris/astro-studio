"""Verification for UI wave 2 (splitting astrostudio/gui/app.py into gui/common.py + gui/pages/*.py).

Usage:
  python -s gate/gui_dot2.py [<before_shots_dir> <after_shots_dir>]

Checks:
  1. Every split GUI file stays under 1,000 lines.
  2. Every symbol imported by gate/, cli.py and setup/ from astrostudio.gui.app is still available.
  3. Monkeypatching names on astrostudio.gui.app (QSettings, QFile, remember_project, recent_projects,
     MainWindow.start_run) propagates to every split page (project, importing, framing, run, colour, finish, export).
  4. setup/build_portable.py copy_tree includes gui/common.py and gui/pages/*.py.
  5. When before/after screenshot directories are given, compares every PNG pixel-by-pixel (vi and en)."""
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ['ASTRO_LANG'] = 'vi'
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
sys.stdout.reconfigure(encoding='utf-8')

import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PyQt6.QtCore import QTimer  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from astrostudio.gui import app as A, theme  # noqa: E402
from astrostudio.gui.projectlist import AskDelete  # noqa: E402
from astrostudio.project import Project  # noqa: E402

bad = []


def check(name, ok, detail=''):
    print(('ok  ' if ok else 'FAIL'), name, f'({detail})' if detail else '', flush=True)
    if not ok:
        bad.append(f'{name}: {detail}' if detail else name)


# 1. Line counts of every split file
gui_root = ROOT / 'astrostudio' / 'gui'
split_files = [
    gui_root / 'app.py',
    gui_root / 'common.py',
    gui_root / 'pages' / '__init__.py',
    gui_root / 'pages' / 'project.py',
    gui_root / 'pages' / 'importing.py',
    gui_root / 'pages' / 'framing.py',
    gui_root / 'pages' / 'run.py',
    gui_root / 'pages' / 'colour.py',
    gui_root / 'pages' / 'finish.py',
    gui_root / 'pages' / 'export.py',
]
for f in split_files:
    exists = f.is_file()
    lines = len(f.read_text(encoding='utf-8').splitlines()) if exists else -1
    rel = f.relative_to(gui_root).as_posix()
    check(f'file {rel} exists & < 1000 lines', exists and lines < 1000, f'{lines} lines')

# 2. Public / gate API re-exported on astrostudio.gui.app
REQUIRED_EXPORTS = [
    'MainWindow', 'main', 'catch_errors',
    'SLIDERS', 'PRESETS', 'GROUPS', 'LAYERS', 'LAND',
    'TRAIL_STYLES', 'REGION_VIEWS', 'REGION_SLIDERS', 'HUE_BANDS',
    'ui_from_params', 'params_from_ui', 'preset_params',
    'stackfile', 'QSettings', 'QFile', 'remember_project', 'recent_projects',
    'STAGE_NAMES', 'STAGE_WEIGHT', 'STEPS', 'BadFrames', 'Worker', 'PreviewThread',
]
missing_exports = [n for n in REQUIRED_EXPORTS if not hasattr(A, n)]
check('all gate/cli/setup exports present on astrostudio.gui.app', not missing_exports, str(missing_exports or 'all present'))

# 3. Monkeypatch propagation across split pages
settings_log = []
settings_store = {'import_mode': 1, 'hist_log': False, 'recent': []}


class FakeSettings:
    def __init__(self, org='', name=''):
        settings_log.append(('init', org, name))

    def value(self, k, d=None, **_):
        settings_log.append(('get', k))
        return settings_store.get(k, d)

    def setValue(self, k, v):
        settings_log.append(('set', k, v))
        settings_store[k] = v

    def sync(self):
        settings_log.append(('sync',))


remembered = []
recent_calls = []
trashed = []
runs_started = []


class FakeFile:
    @staticmethod
    def moveToTrash(p):
        trashed.append(str(p))
        p = Path(p)
        if p.is_dir():
            shutil.rmtree(p)
        elif p.exists():
            p.unlink()
        return True, ''


orig_QSettings = A.QSettings
orig_QFile = A.QFile
orig_remember = A.remember_project
orig_recent = A.recent_projects
orig_start_run = A.MainWindow.start_run

tmp = Path(tempfile.mkdtemp(prefix='astro_dot2_'))
try:
    A.QSettings = FakeSettings
    # First check common.remember_project & common.recent_projects honour A.QSettings directly
    probe_proj = tmp / 'probe'
    probe_proj.mkdir()
    (probe_proj / 'project.json').write_text(json.dumps({'name': 'Probe', 'pipeline': [], 'state': {}}), encoding='utf-8')
    A.remember_project(probe_proj)
    got_recent = A.recent_projects()
    check('patch A.QSettings applies to remember_project & recent_projects',
          str(probe_proj) in got_recent and any(x[0] == 'set' and x[1] == 'recent' for x in settings_log),
          str(got_recent))

    # Now patch remember_project, recent_projects, QFile, MainWindow.start_run
    A.remember_project = lambda root: remembered.append(str(root))
    A.recent_projects = lambda: (recent_calls.append(1), [str(probe_proj)])[1]
    A.QFile = FakeFile
    A.MainWindow.start_run = lambda self, *a, **k: runs_started.append((a, k))

    app = QApplication(sys.argv[:1])
    theme.FONT = 'Segoe UI'
    theme.font.__defaults__ = (*theme.font.__defaults__[:2], 'Segoe UI')
    theme.apply(app)
    settings_log.clear()
    w = A.MainWindow()
    w.resize(1440, 900)
    w.show()

    def pump(sec):
        t = time.time()
        while time.time() - t < sec:
            app.processEvents()
            time.sleep(0.02)

    pump(0.2)
    check('patch A.QSettings used in importing._p_import & app._hist_bar',
          ('get', 'import_mode') in settings_log and ('get', 'hist_log') in settings_log,
          str([x for x in settings_log if x[0] == 'get']))
    check('patch A.recent_projects used in project._fill_recent',
          bool(recent_calls) and w.recent.count() == 1 and w.recent.item(0).toolTip() == str(probe_proj))

    # Importing page writes import_mode through patched QSettings
    settings_log.clear()
    w._set_import_mode(0, rescan=False)
    check('patch A.QSettings used in importing._set_import_mode',
          ('set', 'import_mode', 0) in settings_log, str(settings_log))

    # App histogram writes hist_log through patched QSettings
    settings_log.clear()
    w._set_hist_scale(0)
    check('patch A.QSettings used in app._set_hist_scale',
          ('set', 'hist_log', True) in settings_log, str(settings_log))

    # Project page: open_project calls patched remember_project & reads stack_export from patched QSettings
    pl = [
        {'stage': 'load', 'params': {'file': str(tmp / 'x.fits')}},
        {'stage': 'combine', 'params': {}},
        {'stage': 'bge', 'params': {'method': 'subsky', 'degree': 1}},
        {'stage': 'finish', 'params': {'preset': 'clean'}},
        {'stage': 'export', 'params': {'name': 'final'}},
    ]
    p1 = Project.create(tmp / 'p1', 'P1', pl)
    settings_log.clear()
    remembered.clear()
    w.open_project(str(p1.root))
    pump(0.1)
    check('patch A.remember_project used in project.open_project',
          remembered == [str(p1.root)], str(remembered))
    check('patch A.QSettings used in project.open_project (stack_export)',
          ('get', 'stack_export') in settings_log, str(settings_log))

    # Run page writes stack_export through patched QSettings
    settings_log.clear()
    w._set_stack_options('')
    check('patch A.QSettings used in run._set_stack_options',
          any(x[0] == 'set' and x[1] == 'stack_export' for x in settings_log), str(settings_log))

    # MainWindow.start_run patch hits colour, finish, export pages
    runs_started.clear()
    w._apply_bge()
    w.apply_finish()
    w._export()
    check('patch A.MainWindow.start_run used in colour/finish/export pages',
          len(runs_started) == 3, f'{len(runs_started)} calls')

    # Project page: delete_project calls patched A.QFile.moveToTrash & patched A.recent_projects
    recent_calls.clear()
    trashed.clear()

    def accept_delete():
        m = app.activeModalWidget()
        if not isinstance(m, AskDelete):
            return QTimer.singleShot(30, accept_delete)
        m.b_all.click()

    QTimer.singleShot(30, accept_delete)
    w.delete_project(p1.root)
    pump(0.1)
    check('patch A.QFile used in project.delete_project',
          bool(trashed) and not (p1.root / 'project.json').exists(), str(trashed))
    check('patch A.recent_projects used in project._ask_delete', bool(recent_calls))

    w._stop_preview()

    # 4. Packaging: setup/build_portable.py copies gui/common.py and gui/pages/*.py
    spec = importlib.util.spec_from_file_location('build_portable', ROOT / 'setup' / 'build_portable.py')
    bp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bp)
    bundle_app = tmp / 'bundle_app'
    bp.copy_tree(ROOT / 'astrostudio', bundle_app / 'astrostudio')
    missing_packed = [f.relative_to(ROOT).as_posix() for f in split_files if not (bundle_app / f.relative_to(ROOT)).is_file()]
    check('setup/build_portable.py copy_tree packs gui/common.py and gui/pages/*',
          not missing_packed, str(missing_packed or f'{len(split_files)} files packed'))

    # 5. Pixel-by-pixel comparison against baseline screenshots (when directories are passed)
    if len(sys.argv) >= 3:
        before_dir, after_dir = Path(sys.argv[1]), Path(sys.argv[2])
        before_pngs = sorted(p.relative_to(before_dir) for p in before_dir.rglob('*.png'))
        after_pngs = sorted(p.relative_to(after_dir) for p in after_dir.rglob('*.png'))
        check('screenshots: exact same file set before vs after',
              before_pngs == after_pngs and len(before_pngs) > 0,
              f'{len(before_pngs)} before, {len(after_pngs)} after')
        for rel in before_pngs:
            a = cv2.imdecode(np.fromfile(str(before_dir / rel), np.uint8), cv2.IMREAD_COLOR)
            b = cv2.imdecode(np.fromfile(str(after_dir / rel), np.uint8), cv2.IMREAD_COLOR)
            if a is None or b is None or a.shape != b.shape:
                check(f'pixel diff {rel.as_posix()}', False, f'shape {None if a is None else a.shape} vs {None if b is None else b.shape}')
                continue
            diff = np.abs(a.astype(np.int16) - b.astype(np.int16))
            px = int((diff.max(axis=2) > 0).sum())
            mx = int(diff.max())
            check(f'pixel exact {rel.as_posix()}', px == 0, f'diff_px={px}, max={mx}')
finally:
    A.QSettings = orig_QSettings
    A.QFile = orig_QFile
    A.remember_project = orig_remember
    A.recent_projects = orig_recent
    A.MainWindow.start_run = orig_start_run
    shutil.rmtree(tmp, ignore_errors=True)

print('FAILED: ' + '; '.join(bad) if bad else 'all ok', flush=True)
sys.stdout.flush()
os._exit(1 if bad else 0)
