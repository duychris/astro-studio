"""Verification & screenshots for UI wave 1 (feat/giao-dien-dot1).
Usage: python -s gate/gui_dot1.py <vi|en> <du-an dir> <out dir> [window]
Opens stand-in copies in a temp folder so the source projects are never modified and Pictures is never touched."""
import json
import os
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
lang = sys.argv[1]
src_dir = Path(sys.argv[2])
out_dir = Path(sys.argv[3]) / lang
os.environ['ASTRO_LANG'] = lang
if 'window' not in sys.argv:
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
sys.stdout.reconfigure(encoding='utf-8')

import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PyQt6.QtCore import QEvent, QPointF, Qt  # noqa: E402
from PyQt6.QtGui import QMouseEvent  # noqa: E402
from PyQt6.QtWidgets import QApplication, QFrame, QPushButton  # noqa: E402

from astrostudio.gui import app as A, theme  # noqa: E402
from astrostudio.project import Project  # noqa: E402

out_dir.mkdir(parents=True, exist_ok=True)
tmp = Path(tempfile.mkdtemp(prefix=f'astro_dot1_{lang}_'))
A.QSettings = lambda *_: type('Q', (), {'value': lambda s, k, d=None, **_: d, 'setValue': lambda *_: None, 'sync': lambda *_: None})()
A.remember_project = lambda *_: None
A.MainWindow.start_run = lambda *a, **k: None

app = QApplication(sys.argv[:1])
if os.environ.get('QT_QPA_PLATFORM') == 'offscreen':
    theme.FONT = 'Segoe UI'
    theme.font.__defaults__ = (*theme.font.__defaults__[:2], 'Segoe UI')
theme.apply(app)
w = A.MainWindow()
w.start_run = lambda *a, **k: None
w.resize(1440, 900)
w.show()
bad = []


def pump(sec, until=lambda: False):
    t = time.time()
    while time.time() - t < sec and not until():
        app.processEvents()
        time.sleep(0.02)


def check(name, ok, detail=''):
    print(('ok  ' if ok else 'FAIL'), name, f'({detail})' if detail else '', flush=True)
    if not ok:
        bad.append(f'{name}: {detail}' if detail else name)


def primary_btns():
    return [b.text() for b in w.findChildren(QPushButton) if b.isVisibleTo(w) and b.objectName() == 'primary']


def visible_footers():
    return [f for f in w.findChildren(QFrame) if f.isVisibleTo(w) and f.objectName() == 'footer']


def cutoffs():
    out = []
    for b in w.findChildren(QPushButton):
        if b.isVisibleTo(w):
            need = b.fontMetrics().horizontalAdvance(b.text().replace('&', ''))
            if need > b.width() - 2:
                out.append(f'{b.text()!r} ({need}>{b.width()})')
    return out


def hover_center():
    c = QPointF(w.viewer.width() / 2, w.viewer.height() / 2)
    ev = QMouseEvent(QEvent.Type.MouseMove, c, c, Qt.MouseButton.NoButton, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier)
    w.viewer.mouseMoveEvent(ev)
    pump(0.1)


def leave_viewer():
    w.viewer.leaveEvent(QEvent(QEvent.Type.Leave))
    pump(0.05)


def shot(name, size=(1440, 900)):
    w.resize(*size)
    pump(0.35)
    w.grab().save(str(out_dir / f'{name}_{size[0]}x{size[1]}.png'))


def stand_in(src, name):
    """Stand-in project in tmp that rewrites artifact paths from Pictures/AstroStudio/<orig> to src (read-only)."""
    dst = tmp / name
    (dst / 'cache').mkdir(parents=True)
    raw = (src / 'project.json').read_text(encoding='utf-8')
    # Rewrite Windows/POSIX paths pointing to Pictures/AstroStudio/<proj> -> src
    src_posix = src.resolve().as_posix()
    raw = re.sub(r'[A-Za-z]:(?:\\\\|/)Users(?:\\\\|/)[^"\\/]+(?:\\\\|/)Pictures(?:\\\\|/)AstroStudio(?:\\\\|/)[^"\\/]+',
                 lambda _: src_posix, raw)
    data = json.loads(raw)
    # Recompute matching keys for all done stages so the stand-in appears cleanly finished
    (dst / 'project.json').write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    for f in [*src.glob('cache/*/*.jpg'), *src.glob('cache/*/*.png')]:
        (dst / 'cache' / f.parent.name).mkdir(exist_ok=True)
        shutil.copy(f, dst / 'cache' / f.parent.name)
    if (src / 'output').exists():
        (dst / 'output').mkdir(exist_ok=True)
        for f in (src / 'output').glob('*_preview.jpg'):
            shutil.copy(f, dst / 'output' / f.name)
    p = Project(dst)
    # If m42 stand-in lacks 07_starnet linear/starless, point them to ASTRO_GATE_DATA Orion linear/starless
    gate_data = Path(os.environ.get('ASTRO_GATE_DATA') or ROOT / 'gate' / 'data')
    if not (gate_data / 'orion' / 's04_dn.fit').exists():
        raise SystemExit(f'no picture data in {gate_data}: set ASTRO_GATE_DATA')
    keys = p.keys()
    for i, sid in enumerate([p.stage_id(k) for k in range(len(p.data['pipeline']))]):
        rec = p.data['state'].get(sid)
        if rec and rec.get('status') == 'done':
            rec['key'] = keys[i]
            art = rec.get('art') or {}
            if 'linear' in art and not Path(art['linear']).exists():
                lin = gate_data / 'orion' / 's04_dn.fit'
                if lin.exists():
                    art['linear'] = str(lin)
            if 'starless' in art and not Path(art['starless']).exists():
                sl = gate_data / 'orion' / 'starless_s04_dn.fit'
                if sl.exists():
                    art['starless'] = str(sl)
    p.save()
    return dst


try:
    # 1. Welcome screen (no project)
    pump(0.4)
    check('welcome: stop & runall hidden', not w.b_stop.isVisibleTo(w) and not w.b_runall.isVisibleTo(w))
    check('welcome: view_bar & hist_bar hidden', not w.view_bar.isVisibleTo(w) and not w.hist_bar.isVisibleTo(w))
    foot = visible_footers()                             # the project page: Open and Delete under the list, nothing else
    check('welcome: 1 footer, with Open and Delete', len(foot) == 1 and foot[0].isAncestorOf(w.b_open) and foot[0].isAncestorOf(w.b_delete))
    pb = primary_btns()
    check('welcome: <= 1 primary', len(pb) <= 1, str(pb))
    check('welcome: no button cutoff', not cutoffs(), str(cutoffs()))
    shot('01_welcome', (1440, 900))
    shot('01_welcome', (1100, 680))

    # 2. DSO (m42)
    m42 = stand_in(src_dir / 'm42', 'm42')
    w.open_project(str(m42))
    pump(0.5)
    check('m42: stop & runall shown', w.b_stop.isVisibleTo(w) and w.b_runall.isVisibleTo(w))
    for i in (0, 1, 2, 3, 4, 6):
        w.rail.select(i)
        pump(0.3)
        pb = primary_btns()
        check(f'm42 page {i}: <= 1 primary', len(pb) <= 1, str(pb))
        check(f'm42 page {i}: <= 1 footer', len(visible_footers()) <= 1, str(len(visible_footers())))

    w.rail.select(5)
    pump(40, lambda: w.preview is not None and w.preview.prev is not None and w._last_final is not None)
    check('m42 finish: the picture to work on is there', w._last_final is not None)
    pump(0.6)
    check('m42 finish: 1 footer', len(visible_footers()) == 1, str(len(visible_footers())))
    check('m42 finish: view_bar & hist_bar shown', w.view_bar.isVisibleTo(w) and w.hist_bar.isVisibleTo(w))
    check('m42 finish: redo button visible & initially disabled', w.b_redo.isVisibleTo(w) and not w.b_redo.isEnabled())

    # Test edit -> undo -> redo + dots on layers
    orig_exp = w.f_rows['exposure'].value()
    w.f_rows['exposure'].set_value(orig_exp + 0.5, emit=True)
    w._settle.stop()
    w.f_rows['ha_gain'].set_value(0.3, emit=True)
    w._settle.stop()
    w.f_rows['bg_dark'].set_value(0.2, emit=True)
    pump(0.4)
    check('m42 finish: undo enabled, redo disabled', w.b_undo.isEnabled() and not w.b_redo.isEnabled())
    w.b_undo.click()
    pump(0.25)
    check('m42 finish: after undo, redo enabled', w.b_redo.isEnabled())
    w.b_redo.click()
    pump(0.4)
    check('m42 finish: after redo, bg_dark restored', abs(w.f_rows['bg_dark'].value() - 0.2) < 1e-3)
    check('m42 finish: dots on edited layers', all('•' in w.f_view.button(i).text() for i in (0, 1, 3)))
    check('m42 finish: no cutoff with dots', not cutoffs(), str(cutoffs()))

    # Histogram Log | Linear
    w.h_scale.button(0).click()
    pump(0.2)
    check('m42 finish: histogram log on', w.hist.log_scale is True)
    hover_center()
    check('m42 finish: probe visible with 8-bit label', w.v_probe.isVisibleTo(w) and ('8 bit' in w.v_probe.text() or '8-bit' in w.v_probe.text()), w.v_probe.text())
    shot('02_dso_finish_log', (1440, 900))
    shot('02_dso_finish_log', (1100, 680))
    w.h_scale.button(1).click()
    pump(0.2)
    check('m42 finish: histogram linear on', w.hist.log_scale is False)
    shot('02_dso_finish_lin', (1440, 900))
    leave_viewer()
    check('m42 finish: probe hidden after leave', not w.v_probe.isVisibleTo(w))

    # Test unfinished step on Finish page: still <= 1 primary!
    w.proj.data['state'].pop(w.proj.stage_id(w.proj.index_of('export')), None)
    w.proj.save()
    w.update_rail()
    pump(0.2)
    pb = primary_btns()
    check('m42 finish with pending export: 1 primary (Save & export)',
          len(pb) == 1 and w.b_apply.objectName() == 'primary' and w.b_runall.objectName() != 'primary', str(pb))

    # Test not-ready Finish page (starnet missing): Run all is primary, Save & export is plain!
    w.proj.data['state'].pop(w.proj.stage_id(w.proj.index_of('starnet')), None)
    w.proj.save()
    w.update_rail()
    w.refresh_step(5)
    pump(0.2)
    pb = primary_btns()
    check('m42 finish not ready: 1 primary (Run all)',
          len(pb) == 1 and w.b_runall.objectName() == 'primary' and w.b_apply.objectName() != 'primary', str(pb))

    # 3. Pano (old pano_finish + Check frames)
    pano = stand_in(src_dir / 'pano', 'pano')
    w.open_project(str(pano))
    w.rail.select(2)
    pump(0.8)
    pb = primary_btns()
    check('pano qc: <= 1 primary, 1 footer', len(pb) <= 1 and len(visible_footers()) == 1, str(pb))
    shot('03_pano_qc', (1440, 900))
    w.rail.select(5)
    pump(40, lambda: w.preview is not None and w.preview.prev is not None and w._last_final is not None)
    pump(0.6)
    hover_center()
    pb = primary_btns()
    check('pano finish: 1 footer, <= 1 primary', len(visible_footers()) == 1 and len(pb) <= 1, str(pb))
    check('pano finish: no cutoff', not cutoffs(), str(cutoffs()))
    shot('03_pano_finish', (1440, 900))
    shot('03_pano_finish', (1100, 680))
    leave_viewer()

    # 4. Star trails (vetsao)
    vetsao = stand_in(src_dir / 'vetsao', 'vetsao')
    w.open_project(str(vetsao))
    w.rail.select(5)
    pump(40, lambda: w.preview is not None and w.preview.prev is not None and w._last_final is not None)
    pump(0.6)
    hover_center()
    pb = primary_btns()
    check('vetsao finish: 1 footer, <= 1 primary', len(visible_footers()) == 1 and len(pb) <= 1, str(pb))
    check('vetsao finish: no cutoff', not cutoffs(), str(cutoffs()))
    shot('04_vetsao_finish', (1440, 900))
    shot('04_vetsao_finish', (1100, 680))
    leave_viewer()

    # 5. Synthetic pano_align + mw_layers stand-in (verifies 6-button region tabs with dots + framing single footer)
    from astrostudio import imageio as IM, presets  # noqa: E402
    syn = tmp / 'syn_pano'
    pl = presets.template('pano', lights=['a.nef', 'b.nef', 'c.nef'], focal=24.0)
    p = Project.create(syn, 'Pano_Test', pl)
    H, W = 320, 480
    img = np.full((H, W, 3), 0.08, np.float32)
    img[:H // 2, :, 2] = 0.14
    mask = np.zeros((H, W), np.uint8)
    mask[:H // 2] = 255
    d0 = syn / 'cache' / p.stage_id(0)
    d1 = syn / 'cache' / p.stage_id(1)
    d2 = syn / 'cache' / p.stage_id(2)
    for d in (d0, d1, d2):
        d.mkdir(parents=True, exist_ok=True)
    al = d0 / 'align.npz'
    cov = np.ones((64, 128), np.uint8)
    pic = np.full((64, 128, 3), 90, np.uint8)
    np.savez(al, covered=cov, picture=pic, H=np.eye(3, dtype=np.float64))
    (d0 / 'align.json').write_text(json.dumps({
        'grid': [-1.0, 0.8, 0.02, 128, 64],
        'scene': {'top': 45.0, 'centre': [1.0, 0.0, 0.25]},
        'native': 0.02,
    }), encoding='utf-8')
    IM.write_tif16(d1 / 'pano.tif', img)
    IM.write_tif16(d2 / 'starless.tif', img * 0.9)
    cv2.imwrite(str(d1 / 'sky_mask.png'), mask)
    (d1 / 'sky.json').write_text(json.dumps({'solved': True, 'has_ha': True, 'flat': True, 'sky_level': 0.08}), encoding='utf-8')
    info = [{'name': 'A.NEF', 'sweep': 1, 'exp': 15.0, 'layer': 'trời + đất', 'stars': 180, 'resid_arcsec': 18.0}]
    keys = p.keys()
    for i, sid in enumerate([p.stage_id(k) for k in range(len(pl))]):
        art = {}
        if i == 0:
            art = {'pano': str(al), 'pano_info': info}
        elif i == 1:
            art = {'linear': str(d1 / 'pano.tif'), 'sky_mask': str(d1 / 'sky_mask.png'), 'sky_info': str(d1 / 'sky.json')}
        elif i == 2:
            art = {'linear': str(d1 / 'pano.tif'), 'starless': str(d2 / 'starless.tif'), 'sky_mask': str(d1 / 'sky_mask.png'), 'sky_info': str(d1 / 'sky.json')}
        p.data['state'][sid] = {'status': 'done', 'key': keys[i], 'seconds': 1.0, 'art': art}
    p.save()
    w.open_project(str(syn))
    w.rail.select(5)
    pump(20, lambda: w.preview is not None and w.preview.prev is not None and w._last_final is not None)
    pump(0.5)
    q = w.land['mw_layers']
    # Put dots on ALL 6 region tabs to stress-test dot spacing!
    for key, val in (('exposure', 0.3), ('mw', 0.4), ('ha_gain', 0.3), ('sky_ev', 0.2), ('stars', 1.2), ('ground_ev', 0.3)):
        q.rows[key].set_value(val, emit=True)
    pump(0.4)
    check('mw_layers: all 6 dots shown', all('•' in q.view.button(i).text() for i in range(6)))
    check('mw_layers: no cutoff with all 6 dots', not cutoffs(), str(cutoffs()))
    check('mw_layers: 1 footer, <= 1 primary', len(visible_footers()) == 1 and len(primary_btns()) <= 1, str(primary_btns()))
    shot('05_mw_layers_6dots', (1440, 900))
    shot('05_mw_layers_6dots', (1100, 680))

    # Also check pano_align framing footer
    w.rail.select(2)
    pump(0.5)
    w.w_info.setText('Ảnh xuất 8903×4493, 40 MP. Khung này chưa được dựng.' if lang == 'vi'
                     else 'Output 8903×4493, 40 MP. This view has not been built yet.')
    w.w_foot.setEnabled(True)
    w.w_apply.setEnabled(True)
    w._show_next()
    pump(0.3)
    pb = primary_btns()
    check('pano_align framing: 1 footer, 1 primary (Build image)',
          len(visible_footers()) == 1 and len(pb) == 1 and w.w_apply.objectName() == 'primary', str(pb))
    check('pano_align framing: no cutoff', not cutoffs(), str(cutoffs()))
    shot('06_pano_framing', (1440, 900))
    shot('06_pano_framing', (1100, 680))

    # 6. Close project -> back to clean welcome state
    w._close_project()
    pump(0.3)
    check('closed: stop/runall/view/hist hidden, only the footer of the project page',
          not w.b_stop.isVisibleTo(w) and not w.b_runall.isVisibleTo(w)
          and not w.view_bar.isVisibleTo(w) and not w.hist_bar.isVisibleTo(w)
          and len(visible_footers()) == 1 and visible_footers()[0].isAncestorOf(w.b_open))

    w._stop_preview()
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print('FAILED: ' + '; '.join(bad) if bad else 'all ok', flush=True)
sys.stdout.flush()
os._exit(1 if bad else 0)
