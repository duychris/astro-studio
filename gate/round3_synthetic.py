"""Synthetic checks for round 3 fixes (package A):
1. stages_trails upright=True (portrait & upside-down) and presets.template('trails')
2. project.force_from / run.py force_from cache clearing vs resume
3. camera.read_exif / scan_camera on 0-byte and truncated RAW files
4. importing._look_for_mosaic skipped for Star Trails goal
5. mwlayers.prepare raising RuntimeError (not IndexError) when too little sky remains after trees
6. gui/pages/project.py stopping/waiting _RecentLoader before trash and blocking delete/switch while exporting stack.

Runs standalone (`python -s gate/round3_synthetic.py`) or via `run(check)` from `run_gate.py`."""
import os
import struct
import sys
import tempfile
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from astrostudio import camera, mwlayers, presets, project, scan, stages, stages_trails  # noqa: E402
from astrostudio.milkyway import PEDESTAL  # noqa: E402


# ---------------------------------------------------------------- 1. stages_trails upright=True
def _trails_scene(h, w, n=10, seed=7):
    """Compact upright night scene: moving stars in top ~65%, dark land in bottom ~35%, satellite in frame 4."""
    rng = np.random.default_rng(seed)
    ridge = int(0.65 * h) + (12 * np.sin(np.arange(w) / 38.0)).astype(int)
    yy = np.arange(h)[:, None]
    land = yy >= ridge[None]
    sensor = np.array([0.7, 1.0, 0.8], np.float32)
    sky_base = np.where(land, 120.0, 520.0 + yy * 0.2)[..., None] * sensor
    # jittered grid of moving stars strictly inside upright sky, rotating around a pole above the frame
    pole = (w * 0.35, -200.0)
    step = 0.010
    xs0, ys0 = [w * 0.55], [h * 0.45]                        # star 0: isolated bright star to verify `when` direction
    gx, gy = np.meshgrid(np.arange(20, w - 20, 22), np.arange(18, int(0.58 * h), 20))
    for x, y in zip(gx.ravel() + rng.uniform(-5, 5, gx.size), gy.ravel() + rng.uniform(-5, 5, gy.size)):
        if np.hypot(x - xs0[0], y - ys0[0]) > 38.0:
            xs0.append(float(x))
            ys0.append(float(y))
    xs0, ys0 = np.array(xs0, np.float64), np.array(ys0, np.float64)
    r = np.hypot(xs0 - pole[0], ys0 - pole[1])
    a0 = np.arctan2(ys0 - pole[1], xs0 - pole[0])
    amp = rng.uniform(2200.0, 5200.0, len(r))
    amp[0] = 6000.0

    def add_stars(img, xs, ys, amps):
        for dx in range(-3, 4):
            for dy in range(-3, 4):
                xi = np.round(xs).astype(int) + dx
                yi = np.round(ys).astype(int) + dy
                ok = (xi >= 0) & (xi < w) & (yi >= 0) & (yi < h)
                g = np.exp(-((xi[ok] - xs[ok]) ** 2 + (yi[ok] - ys[ok]) ** 2) / (2.0 * 1.25 ** 2))
                np.add.at(img, (yi[ok], xi[ok]), (amps[ok] * g)[:, None] * sensor)

    frames = []
    for i in range(n):
        f = np.zeros((h, w, 3), np.float32)
        a = a0 + step * i
        add_stars(f, pole[0] + r * np.cos(a), pole[1] + r * np.sin(a), amp)
        f *= (~land)[..., None]
        f += sky_base
        if i == 4:
            m = np.zeros((h, w), np.float32)
            cv2.line(m, (24, 50), (w - 24, 120), 1.0, 1, cv2.LINE_AA)
            f += (cv2.GaussianBlur(m, (0, 0), 0.8) * 1400.0)[..., None] * sensor
        f += rng.normal(0.0, 18.0, f.shape).astype(np.float32)
        frames.append(np.clip(f, 1.0, 14000.0))

    # camera's own upright JPEG: warm land, cool sky (opposite tint catches missing 180-deg rotation on orient=3)
    cam_wb = np.array([1.35, 1.0, 0.65], np.float32)
    own_lin = np.where(land[..., None], 0.08 * cam_wb, 0.15 * np.array([0.7, 1.0, 1.4], np.float32))
    own_u8 = np.clip((own_lin ** (1.0 / 2.2)) * 255.0, 0, 255).astype(np.uint8)
    star0 = (pole[0] + r[0] * np.cos(a0[0]), pole[1] + r[0] * np.sin(a0[0]))
    star1 = (pole[0] + r[0] * np.cos(a0[0] + step * (n - 1)), pole[1] + r[0] * np.sin(a0[0] + step * (n - 1)))
    return frames, land, own_u8, cam_wb, (star0, star1)


def _test_stages_trails_upright(check, tmp):
    pl = presets.template('trails', lights=['a.nef'], darks=['d.nef'], clean=False)
    check('presets trails: sets upright=True on new projects without bumping stage version',
          pl[0]['params'].get('upright') is True and stages_trails.st_star_trails.version == 1,
          f"params={pl[0]['params']} ver={stages_trails.st_star_trails.version}")

    for orient, h_up, w_up in ((8, 480, 320), (3, 320, 480)):
        turn = {3: 2, 6: -1, 8: 1}[orient]
        up_frames, land, own_up, cam_wb, (s0, s1) = _trails_scene(h_up, w_up, n=10, seed=orient)
        # sensor orientation = inverse of `turn`
        raw_clean = [np.ascontiguousarray(np.rot90(f, -turn)) for f in up_frames]
        rh, rw = raw_clean[0].shape[:2]
        ry, rx = np.mgrid[0:rh, 0:rw].astype(np.float32)
        rad = np.hypot(rx - rw / 2.0, ry - rh / 2.0) / max(rh, rw)
        raw_flat = (10000.0 * (0.85 + 0.15 * np.cos(rad * 1.2) ** 4))[..., None] * np.ones(3, np.float32)
        flat_norm = raw_flat / np.percentile(raw_flat[::9, ::9], 99, (0, 1))
        raw_dark = np.full((rh, rw, 3), 80.0, np.float32)
        raw_dark[10:20, 10:20] = 3500.0
        raw_lights = [np.clip(f * flat_norm + raw_dark, 1.0, 15000.0).astype(np.float32) for f in raw_clean]
        own_raw = np.ascontiguousarray(np.rot90(own_up, -turn))
        ok_enc, jpg_buf = cv2.imencode('.jpg', own_raw[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 95])
        assert ok_enc
        jpg_bytes = jpg_buf.tobytes()

        sub = tmp / f'trails_o{orient}'
        sub.mkdir()
        lfiles = [sub / f'DSC_{i:04d}.nef' for i in range(len(raw_lights))]
        dfile, ffile = sub / 'DRK_0000.nef', sub / 'FLT_0000.nef'
        for p in lfiles + [dfile, ffile]:
            p.write_bytes(b'x' * 512)

        old = (stages_trails._decode, camera.read_exif, camera.raw_black,
               camera.embedded_jpeg, stages_trails.colour.find)

        def fake_decode(ctx, fs, black, size):
            for fp in fs:
                name = Path(fp).stem
                if name.startswith('DRK_'):
                    yield raw_dark.copy()
                elif name.startswith('FLT_'):
                    yield raw_flat.copy()
                else:
                    yield raw_lights[int(name[4:])].copy()

        def fake_exif(fp):
            idx = int(Path(fp).stem[4:]) if Path(fp).stem.startswith('DSC_') else 0
            s = idx * 30
            return {'camera': 'TestCam', 'exposure': 30.0, 'focal': None, 'orientation': orient,
                    'date': f'2026:01:01 {s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d}'}

        stages_trails._decode = fake_decode
        camera.read_exif = fake_exif
        camera.raw_black = lambda _f: 600.0
        camera.embedded_jpeg = lambda _f: jpg_bytes
        stages_trails.colour.find = lambda *_: None
        work_up = sub / 'work_up'
        work_up.mkdir()
        work_old = sub / 'work_old'
        work_old.mkdir()
        try:
            ctx_up = SimpleNamespace(work=work_up, log=lambda *_: None, siril=SimpleNamespace(exe=''))
            out_up = stages.REGISTRY['star_trails'](ctx_up, {
                'lights': [str(f) for f in lfiles], 'darks': [str(dfile)], 'flats': [str(ffile)],
                'clean': True, 'fringe': False, 'even': False, 'upright': True,
            }, {})
            project._write_preview(work_up, out_up, lambda *_: None)

            # legacy call without `upright` still runs cleanly and produces rotated output shape
            ctx_old = SimpleNamespace(work=work_old, log=lambda *_: None, siril=SimpleNamespace(exe=''))
            out_old = stages.REGISTRY['star_trails'](ctx_old, {
                'lights': [str(f) for f in lfiles], 'darks': [str(dfile)], 'flats': [str(ffile)],
                'clean': True, 'fringe': False, 'even': False,
            }, {})
        finally:
            (stages_trails._decode, camera.read_exif, camera.raw_black,
             camera.embedded_jpeg, stages_trails.colour.find) = old

        lay = stages_trails.open_layers(*(out_up[k] for k in stages_trails.LAYERS))
        sky_err = float(np.mean((lay.sky > 0.5) != ~land))
        shape_ok = lay.sky.shape == (h_up, w_up) and lay.when.shape == (h_up, w_up) and lay.mean.shape == (h_up, w_up, 3)
        gwb = np.array(out_up['trails_info']['ground_wb'], float)
        wb_ok = bool(np.allclose(gwb / gwb[1], cam_wb, rtol=0.12))
        rem = out_up['trails_info']['removed']
        rem_ok = all(                       # trails_synthetic.py checks that streaks are found at all
           
            0 <= x < w_up and 0 <= y < h_up and lay.sky[y, x] > 0.5
            and abs(x - w_up / 2.0) < 45 and abs(y - 85) < 35
            for _, x, y in rem
        )
        # check `when` increases along the upright trail of star 0 (not rotated twice)
        w0 = float(np.median(lay.when[int(round(s0[1])) - 1:int(round(s0[1])) + 2, int(round(s0[0])) - 1:int(round(s0[0])) + 2]))
        w1 = float(np.median(lay.when[int(round(s1[1])) - 1:int(round(s1[1])) + 2, int(round(s1[0])) - 1:int(round(s1[0])) + 2]))
        when_ok = w1 > w0 + 0.3
        prev_im = cv2.imread(str(work_up / 'preview.jpg'))
        prev_ok = prev_im is not None and prev_im.shape[:2] == (h_up, w_up)
        old_lay = stages_trails.open_layers(*(out_old[k] for k in stages_trails.LAYERS))
        old_err = float(np.mean((old_lay.sky > 0.5) != ~land))
        check(f'stages_trails upright=True (orient {orient}): skyline, ground_wb, removed, when, preview',
              shape_ok and sky_err < 0.05 and wb_ok and rem_ok and when_ok and prev_ok and old_lay.sky.shape == (h_up, w_up),
              f'sky_err={sky_err:.3f} (old={old_err:.3f}) gwb={(gwb / gwb[1]).round(2).tolist()} '
              f'rem={rem} when=({w0:.2f}->{w1:.2f}) prev={prev_ok}')


# ---------------------------------------------------------------- 3. camera.read_exif truncated / 0-byte
def _minimal_tiff_exif(make='Nikon', model='Z 50', exp=(10, 1), iso=1600):
    """Small valid little-endian TIFF with Make, Model, ExposureTime and ISO."""
    ifd0_off = 8
    exif_off = 8 + 2 + 3 * 12 + 4
    data_off = exif_off + 2 + 2 * 12 + 4
    make_b = make.encode('ascii') + b'\0'
    model_b = model.encode('ascii') + b'\0'
    exp_off = data_off + len(make_b) + len(model_b)
    ifd0 = struct.pack('<H', 3)
    ifd0 += struct.pack('<HHII', 0x010F, 2, len(make_b), data_off)
    ifd0 += struct.pack('<HHII', 0x0110, 2, len(model_b), data_off + len(make_b))
    ifd0 += struct.pack('<HHII', 0x8769, 4, 1, exif_off)
    ifd0 += struct.pack('<I', 0)
    exif = struct.pack('<H', 2)
    exif += struct.pack('<HHII', 0x829A, 5, 1, exp_off)
    exif += struct.pack('<HHIHH', 0x8827, 3, 1, iso, 0)
    exif += struct.pack('<I', 0)
    return b'II*\0' + struct.pack('<I', ifd0_off) + ifd0 + exif + make_b + model_b + struct.pack('<II', *exp)


def _test_read_exif_truncated(check, tmp):
    d = tmp / 'exif_bad'
    d.mkdir()
    cases = {
        'zero.nef': b'',
        'zero.cr3': b'',
        'zero.raf': b'',
        'zero.dng': b'',
        'zero.orf': b'',
        'zero.rw2': b'',
        'short_ii.nef': b'II',
        'short_mm.nef': b'MM',
        'short_hdr.nef': b'II*\x00\x08\x00',
        'short_ifd.nef': b'II*\x00\x08\x00\x00\x00',
        'short_dng.dng': b'II*\x00\x08\x00',
        'short_orf.orf': b'IIRO',
        'short_rw2.rw2': b'IIU\x00',
        'short_cmt1.cr3': b'\x00\x00\x00\x00CMT1II',
        'short_cmt2.cr3': b'\x00\x00\x00\x00CMT2II',
        'short_cmt2b.cr3': b'\x00\x00\x00\x00CMT2II*\x00\x08',
        'short_raf.raf': b'FUJIFILMExif\x00\x00II',
        'short_raf2.raf': b'FUJIFILMExif\x00\x00II*\x00\x08',
    }
    bad = []
    for name, payload in cases.items():
        p = d / name
        p.write_bytes(payload)
        try:
            got = camera.read_exif(p)
            if not isinstance(got, dict):
                bad.append((name, repr(got)))
        except Exception as e:  # noqa: BLE001
            bad.append((name, f'{type(e).__name__}: {e}'))
    good = d / 'valid.nef'
    good.write_bytes(_minimal_tiff_exif())
    ok_valid = camera.read_exif(good).get('camera') == 'Nikon Z 50'
    try:
        rows = camera.scan_camera(d)
        scan_ok = any(g['camera'] == 'Nikon Z 50' for g in rows)
    except Exception as e:  # noqa: BLE001
        scan_ok = False
        bad.append(('scan_camera', f'{type(e).__name__}: {e}'))
    check('camera.read_exif: 0-byte and truncated RAWs (.nef/.cr3/.raf/.dng/.orf/.rw2) do not crash scan',
          not bad and ok_valid and scan_ok, str(bad[:4]) if bad else '')


# ---------------------------------------------------------------- 5. mwlayers.prepare after trees
def _test_mwlayers_little_sky(check):
    h, w = 300, 400
    sl = np.full((h, w, 3), 0.005 + PEDESTAL, np.float32)
    sl[:3, :] = 0.50 + PEDESTAL
    mask = np.zeros((h, w), np.float32)
    mask[:3, :] = 0.95                          # bright top edge (< .99) drives trees() ref
    mask[3:30, :] = 1.0                         # 10,800 px > 2000 before trees(), 0 px left after trees()
    err = None
    try:
        mwlayers.prepare(sl.copy(), sl, mask)
    except Exception as e:  # noqa: BLE001
        err = e
    want = 'không thấy phần trời nào đủ rộng trong ảnh'
    check('mwlayers.prepare: raises RuntimeError instead of IndexError when trees leave too little sky',
          isinstance(err, RuntimeError) and str(err) == want,
          f'{type(err).__name__}: {err}' if err is not None else 'no error raised')


# ---------------------------------------------------------------- GUI helpers (items 2, 4, 6)
class _FakeSettings:
    _store = {}

    def __init__(self, *_):
        pass

    def value(self, k, d=None, **_):
        return self._store.get(k, d)

    def setValue(self, k, v):
        self._store[k] = v


class _Sig:
    def connect(self, _fn):
        pass


def _make_fake_qprocess():
    from PyQt6.QtCore import QProcess

    class FakeQProcess:
        ProcessChannelMode = QProcess.ProcessChannelMode
        ProcessState = QProcess.ProcessState
        started = []

        def __init__(self, _parent=None):
            self.readyReadStandardOutput = _Sig()
            self.finished = _Sig()

        def setWorkingDirectory(self, _d):
            pass

        def setProcessChannelMode(self, _m):
            pass

        def setProcessEnvironment(self, _e):
            pass

        def start(self, exe, args):
            FakeQProcess.started.append((exe, list(args)))

        def state(self):
            return QProcess.ProcessState.NotRunning

        def processId(self):
            return 0

    return FakeQProcess


def _pump(app, sec=0.05):
    t0 = time.time()
    while time.time() - t0 < sec:
        app.processEvents()
        time.sleep(0.005)


def _test_gui_items(check, tmp):
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
    from PyQt6.QtWidgets import QApplication
    from astrostudio import badframes
    from astrostudio.gui import app as app_mod
    from astrostudio.gui.pages import project as proj_page
    from astrostudio.gui.pages import run as run_mod

    qt = QApplication.instance() or QApplication(sys.argv[:1])
    _FakeSettings._store = {}
    old_app = (app_mod.QSettings, app_mod.remember_project, app_mod.recent_projects, app_mod.QFile, app_mod.stackfile)
    old_run_qp = run_mod.QProcess
    old_find_mosaic, old_bad_check = scan.find_mosaic, badframes.check

    recent_list = []
    app_mod.QSettings = _FakeSettings
    app_mod.remember_project = lambda root: None
    app_mod.recent_projects = lambda: list(recent_list)
    w = None
    try:
        w = app_mod.MainWindow()

        # ---------- 2. run.py force_from clears stack_camera & stack_dwarf cache, keeps rawcache & resume
        FakeQP = _make_fake_qprocess()
        run_mod.QProcess = FakeQP

        cam_dir = tmp / 'proj_cam'
        raw = tmp / 'a.nef'
        raw.write_bytes(b'x')
        cam_pl = [{'stage': 'stack_camera', 'params': {'lights': [str(raw)]}}, {'stage': 'combine', 'params': {}}]
        p_cam = project.Project.create(cam_dir, 'Cam', cam_pl)
        c0 = cam_dir / 'cache' / '00_stack_camera'
        c1 = cam_dir / 'cache' / '01_combine'
        for rel in ('stk_cam_01.fits', 'stk_cam_02.fits', 'land_cam.fits', 'land_cam_01.fits', 'ref.fits', 'batches.json',
                    'masters/dark_stacked.fits', 'masters/flat_stacked.fits', 'masters/bias_stacked.fits',
                    'o01/stk_cam_01.fits', 'o01/ref.fits', 'o01/masters/dark_stacked.fits',
                    'rawcache/keep_cam.fits'):
            fp = c0 / rel
            fp.parent.mkdir(parents=True, exist_ok=True)
            fp.write_bytes(b'x')
        (c1 / 'stk_other.fits').parent.mkdir(parents=True, exist_ok=True)
        (c1 / 'stk_other.fits').write_bytes(b'x')
        (cam_dir / 'stk_outside.fits').write_bytes(b'x')
        keys = p_cam.keys()
        p_cam.data['state']['00_stack_camera'] = {'status': 'done', 'key': keys[0], 'art': {}}
        p_cam.data['state']['01_combine'] = {'status': 'done', 'key': keys[1], 'art': {}}
        p_cam.save()

        # 2a: force_from on 01_combine leaves 00_stack_camera cache untouched
        w.open_project(cam_dir)
        w.start_run(start='01_combine', force_from=True)
        if hasattr(w, '_tick'):
            w._tick.stop()
        w.proc = None
        keep_when_later = (c0 / 'stk_cam_01.fits').exists() and (c0 / 'ref.fits').exists()

        # 2b: resume (no force_from) keeps all cached files
        w.proj = project.Project(cam_dir)
        w.proj.data['state'].pop('00_stack_camera', None)
        w.proj.save()
        w.start_run()
        if hasattr(w, '_tick'):
            w._tick.stop()
        w.proc = None
        keep_on_resume = all((c0 / rel).exists() for rel in (
            'stk_cam_01.fits', 'land_cam.fits', 'ref.fits', 'masters/dark_stacked.fits', 'rawcache/keep_cam.fits'))

        # 2c: force_from on 00_stack_camera clears its stack files & masters (incl. mosaic o01), keeps rawcache & outside
        raw.unlink()                             # the disk with the frames is unplugged: the old stack must survive
        project.clear_stack_cache(c0, 'stack_camera', cam_pl[0]['params'])
        check('running again keeps the old stack while its frames are out of reach', (c0 / 'stk_cam_01.fits').exists())
        raw.write_bytes(b'x')
        w.proj = project.Project(cam_dir)
        w.start_run(start='00_stack_camera', force_from=True)
        if hasattr(w, '_tick'):
            w._tick.stop()
        w.proc = None
        gone_cam = [rel for rel in ('stk_cam_01.fits', 'stk_cam_02.fits', 'land_cam.fits', 'land_cam_01.fits',
                                    'ref.fits', 'batches.json', 'masters/dark_stacked.fits', 'masters/flat_stacked.fits',
                                    'masters/bias_stacked.fits', 'o01/stk_cam_01.fits', 'o01/ref.fits',
                                    'o01/masters/dark_stacked.fits') if not (c0 / rel).exists()]
        kept_cam = ((c0 / 'rawcache' / 'keep_cam.fits').exists() and (c1 / 'stk_other.fits').exists()
                    and (cam_dir / 'stk_outside.fits').exists())

        # 2d: force_from on 00_stack_dwarf clears stk_*.fits, ref.fits, calib/*.fits, keeps rawcache
        dw_dir = tmp / 'proj_dwarf'
        p_dw = project.Project.create(dw_dir, 'Dwarf', [
            {'stage': 'stack_dwarf', 'params': {'sessions': [str(tmp)]}}, {'stage': 'combine', 'params': {}},
        ])
        d0 = dw_dir / 'cache' / '00_stack_dwarf'
        for rel in ('stk_Astro1_15s_g60_25C_01.fits', 'ref.fits',
                    'calib/dark_15s_g60_25C.fits', 'calib/master_flat_ir1.fits', 'calib/bias.fits',
                    'rawcache/M31_0001_25C.fits'):
            fp = d0 / rel
            fp.parent.mkdir(parents=True, exist_ok=True)
            fp.write_bytes(b'x')
        p_dw.data['state']['00_stack_dwarf'] = {'status': 'done', 'key': p_dw.keys()[0], 'art': {}}
        p_dw.save()
        w.open_project(dw_dir)
        w.start_run(start='00_stack_dwarf', force_from=True)
        if hasattr(w, '_tick'):
            w._tick.stop()
        w.proc = None
        gone_dw = [rel for rel in ('stk_Astro1_15s_g60_25C_01.fits', 'ref.fits', 'calib/dark_15s_g60_25C.fits',
                                   'calib/master_flat_ir1.fits', 'calib/bias.fits') if not (d0 / rel).exists()]
        kept_dw = (d0 / 'rawcache' / 'M31_0001_25C.fits').exists()
        check('run.py force_from: clears stack_camera/stack_dwarf cache, keeps rawcache & resume files',
              keep_when_later and keep_on_resume and len(gone_cam) == 12 and kept_cam and len(gone_dw) == 5 and kept_dw,
              f'later={keep_when_later} resume={keep_on_resume} cam={len(gone_cam)}/12 kept_cam={kept_cam} '
              f'dw={len(gone_dw)}/5 kept_dw={kept_dw}')

        # ---------- 4. importing._look_for_mosaic skipped for Star Trails (Vệt sao)
        imp_dir = tmp / 'imp_trails'
        imp_dir.mkdir()
        raws = [imp_dir / f'DSC_{i:04d}.nef' for i in range(6)]
        for f in raws:
            f.write_bytes(b'x' * 64)
        mosaic_calls = []
        scan.find_mosaic = lambda *a, **kw: (mosaic_calls.append(1), None)[1]
        badframes.check = lambda *a, **kw: []
        fake_res = {
            'kind': 'camera', 'pano': False, 'target': '', 'stacks': [],
            'groups': [{'folder': str(imp_dir), 'role': 'light', 'camera': 'Nikon Z 50', 'exp': 20.0,
                        'iso': 1600, 'focal': 50.0, 'files': [str(f) for f in raws], 'n': len(raws)}],
        }
        w.i_path.setText(str(imp_dir))
        w._set_import_mode(1, rescan=False)
        w._set_goal(2)                          # Vệt sao
        w._scan_done(dict(fake_res))
        _pump(qt, 0.05)
        trails_skipped = (w._trails_import() and not w._mosaic_busy and w.b_create.isEnabled() and not mosaic_calls)

        w._set_goal(0)                          # Deep-sky: mosaic check MUST run
        w._scan_done(dict(fake_res))
        for _ in range(100):
            _pump(qt, 0.02)
            if mosaic_calls and not w._workers:
                break
        deepsky_ran = bool(mosaic_calls)
        check('importing._look_for_mosaic: skipped for Star Trails, runs for Deep-sky',
              trails_skipped and deepsky_ran, f'trails_skipped={trails_skipped} deepsky_ran={deepsky_ran}')

        # ---------- 4b. 2026-12-24: 35 frames at 50 mm kept 'Tạo dự án' grey for 44 s, also after Pano was chosen
        go = threading.Event()
        scan.find_mosaic = lambda *a, **kw: (mosaic_calls.append(1), go.wait(20), None)[2]

        def settle():
            go.set()
            for _ in range(200):
                _pump(qt, 0.02)
                if not w._mosaic_busy and not w._workers:
                    break
            go.clear()
        w._scan_done(dict(fake_res))
        waits = w._goal() == 0 and w._mosaic_busy and not w.b_create.isEnabled()
        free = []
        for g in (1, 2, 4, 5):
            w._set_goal(g)
            free.append(w._goal() == g and w.b_create.isEnabled())
        w._set_goal(0)
        waits_again = w._mosaic_busy and not w.b_create.isEnabled()
        settle()
        opened = w.b_create.isEnabled()
        check('import: only Deep-sky waits for the mosaic check, every other goal can be created at once',
              waits and all(free) and waits_again and opened, f'{waits} {free} {waits_again} {opened}')
        mosaic_calls.clear()
        w._scan_done({**fake_res, 'pano': True})
        guessed = w._goal() == 5 and w.b_create.isEnabled() and not mosaic_calls
        w._set_goal(0)
        looked = w._mosaic_busy and not w.b_create.isEnabled()
        settle()
        w._set_goal(5)
        w._set_goal(0)
        once = len(mosaic_calls) == 1 and w.b_create.isEnabled()
        check('import: a guessed panorama switched to Deep-sky gets its mosaic check, once', guessed and looked and once,
              f'{guessed} {looked} {once} calls={len(mosaic_calls)}')
        # ---------- 4c. 'Pano / Mosaic' (2026-12-24): several fields move Deep-sky there, once; after that the goal is the user's
        two = {'mosaic': True, 'unsure': False, 'apart': [], 'fields': [1, 2]}
        scan.find_mosaic = lambda *a, **kw: (mosaic_calls.append(1), go.wait(20), two)[2]

        def state():
            return w._goal(), w._mosaic_import(), w._pano_import(), not w.i_join_box.isHidden(), w.i_join.checkedId(), w.i_goal.checkedId()
        mosaic, panorama, deep = (5, True, False, True, 1, 5), (5, False, True, True, 0, 5), (0, False, False, False, 0, 0)
        mosaic_calls.clear()
        w._scan_done(dict(fake_res))
        settle()
        moved = state() == mosaic and w.b_create.isEnabled()
        w._set_goal(0)
        stays = state() == deep and w.b_create.isEnabled() and 'Pano / Mosaic' in w.i_mosaic_help.text()
        w._set_goal(5)
        back = state() == mosaic
        w._set_join(0)
        as_pano = state() == panorama
        check('import: several fields turn Deep-sky into Pano / Mosaic; Deep-sky and Pano can still be chosen',
              moved and stays and back and as_pano and len(mosaic_calls) == 1, f'{moved} {stays} {back} {as_pano} calls={len(mosaic_calls)}')
        w._scan_done({**fake_res, 'pano': True})
        w._set_join(1)                          # by hand, the check still running
        at_once = state() == mosaic and w._mosaic_busy and w.b_create.isEnabled()
        w._set_goal(0)
        settle()
        check('import: a mosaic chosen by hand can be created at once, and leaving it is not undone by the answer',
              at_once and state() == deep and w.b_create.isEnabled(), f'{at_once} {state()}')
        w._scan_done({**fake_res, 'tif': True})
        settle()
        tif = state() == (5, True, False, False, 1, 5) and w.i_goal.button(5).isEnabled() and not w.i_goal.button(2).isEnabled()
        check('import: TIF frames can be a mosaic, never a panorama', tif, str(state()))
        w._scan_done(dict(fake_res))
        w._set_import_mode(0, rescan=False)     # left while the check runs: nothing to create there
        gone = not w.b_create.isEnabled()
        settle()
        check('import: the button stays off with nothing opened, also when an old mosaic answer comes in', gone and not w.b_create.isEnabled())

        # ---------- 6a. delete_project stops and waits for _RecentLoader before moveToTrash
        p_del1 = project.Project.create(tmp / 'del_other', 'DelOther', [{'stage': 'load', 'params': {}}])
        p_del2 = project.Project.create(tmp / 'del_open', 'DelOpen', [{'stage': 'load', 'params': {}}])
        p_keep = project.Project.create(tmp / 'keep_me', 'KeepMe', [{'stage': 'load', 'params': {}}])
        recent_list[:] = [str(p_del1.root), str(p_del2.root), str(p_keep.root)]

        class SlowLoader(proj_page._RecentLoader):
            def run(self):
                t0 = time.time()
                while not self._stop and time.time() - t0 < 2.0:
                    time.sleep(0.01)

        trash_states = []

        class FakeQFile:
            @staticmethod
            def moveToTrash(path):
                live = [t for t in list(w._workers) if isinstance(t, proj_page._RecentLoader) and t.isRunning()]
                cur = getattr(w, '_recent_loader', None)
                if cur is not None and cur.isRunning() and cur not in live:
                    live.append(cur)
                trash_states.append((str(path), len(live)))
                p = Path(path)
                if p.is_dir():
                    import shutil
                    shutil.rmtree(p, ignore_errors=True)
                elif p.exists():
                    p.unlink(missing_ok=True)
                return True, ''

        app_mod.QFile = FakeQFile
        old_ask = w._ask_delete
        w._ask_delete = lambda _root, _name: False
        old_loader_cls = proj_page._RecentLoader
        proj_page._RecentLoader = SlowLoader
        try:
            # delete non-open project while SlowLoader is running
            w.open_project(p_keep.root)
            w._fill_recent()
            _pump(qt, 0.03)
            w.delete_project(p_del1.root)
            # delete currently open project (triggers _close_project -> _fill_recent -> new SlowLoader!)
            w.open_project(p_del2.root)
            w._fill_recent()
            _pump(qt, 0.03)
            w.delete_project(p_del2.root)
        finally:
            w._stop_recent_loader(wait=True)
            proj_page._RecentLoader = old_loader_cls
            w._ask_delete = old_ask
        loader_ok = len(trash_states) >= 2 and all(n_live == 0 for _, n_live in trash_states)
        check('gui/pages/project.py: stops and waits for _RecentLoader before moveToTrash',
              loader_ok, str(trash_states))

        # ---------- 6b. block switch & delete (even with another project open) while stack export writes
        p_a = project.Project.create(tmp / 'exp_a', 'ExpA', [{'stage': 'combine', 'params': {}}])
        p_b = project.Project.create(tmp / 'exp_b', 'ExpB', [{'stage': 'combine', 'params': {}}])
        p_c = project.Project.create(tmp / 'exp_c', 'ExpC', [{'stage': 'combine', 'params': {}}])
        recent_list[:] = [str(p_a.root), str(p_b.root), str(p_c.root)]
        w.open_project(p_a.root)

        started, release = threading.Event(), threading.Event()
        fake_sf = SimpleNamespace(
            source_index=lambda _pl: 0,
            current=lambda _p: ([], False),
            complete=lambda _p: False,
            options=lambda _r: {'kinds': ['fits'], 'dir': ''},
            folder_of=lambda r: Path(r) / 'output',
            export=lambda _p: (started.set(), release.wait(5.0), [])[2],
        )
        app_mod.stackfile = fake_sf
        trashed = []
        asked = []

        class TrackQFile:
            @staticmethod
            def moveToTrash(path):
                trashed.append(str(path))
                return True, ''

        app_mod.QFile = TrackQFile
        w._ask_delete = lambda root, _name: (asked.append(str(root)), False)[1]
        try:
            w._export_stack()
            started.wait(2.0)
            # 1) cannot switch away to p_b while exporting p_a
            w.open_project(p_b.root)
            blocked_switch = w.proj is not None and w.proj.root == p_a.root
            # 2) cannot delete p_a even when another project (p_b) is open
            w.proj = project.Project(p_b.root)
            w.delete_project(p_a.root)
            blocked_delete_other_open = not asked and not trashed and (p_a.root / 'project.json').exists()
            # 3) unrelated project p_c can still be deleted
            w.delete_project(p_c.root)
            unrelated_ok = len(asked) == 1 and len(trashed) >= 1
        finally:
            release.set()
            for t in list(w._workers):
                if t.isRunning():
                    t.wait(5000)
            _pump(qt, 0.05)
            w._ask_delete = old_ask
        # after export finishes, switching works again
        w.open_project(p_b.root)
        after_ok = (not getattr(w, '_stack_busy', False) and getattr(w, '_stack_root', None) is None
                    and w.proj is not None and w.proj.root == p_b.root)
        check('gui/pages/project.py: blocks switch and delete while stack export writes to that project',
              blocked_switch and blocked_delete_other_open and unrelated_ok and after_ok,
              f'switch={blocked_switch} del_other_open={blocked_delete_other_open} '
              f'unrelated={unrelated_ok} after={after_ok}')
    finally:
        if w is not None:
            if hasattr(w, '_tick'):
                w._tick.stop()
            w.proc = None
            w._stop_recent_loader(wait=True)
            for t in list(w._workers):
                if hasattr(t, 'stop'):
                    t.stop()
                if t.isRunning():
                    t.wait(5000)
            w.stars.stop(wait=True)
            w.close()
            _pump(qt, 0.02)
        app_mod.QSettings, app_mod.remember_project, app_mod.recent_projects, app_mod.QFile, app_mod.stackfile = old_app
        run_mod.QProcess = old_run_qp
        scan.find_mosaic, badframes.check = old_find_mosaic, old_bad_check


def _test_dust(check):
    """dust on flat sky and beside a bright core, one spot over the edge: gone, no ring, stars and the rest untouched"""
    from astrostudio import post
    h, w = 500, 800
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    clean = .09 + .6 * np.exp(-np.hypot(xx - 400, yy - 250) / 60)
    clean += np.random.default_rng(3).normal(0, .002, clean.shape)
    stars = sum(.25 * np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / 3) for y, x in ((100, 112), (250, 470), (60, 300)))
    clean = np.repeat(clean[..., None], 3, 2).astype(np.float32)
    dirty, spots = clean.copy(), []
    for x, y in ((110, 100), (480, 250), (798, 400)):
        d = np.hypot(xx - x, yy - y) / 20
        dirty *= (1 - .35 * np.clip(1.25 - d, 0, .5) / .5)[..., None]
        spots.append([x / w, y / h, 28 / h])
    # dust takes a few percent of the light: stretched, that shows on the sky and hardly on a star
    clean, dirty = clean + stars[..., None].astype(np.float32), dirty + stars[..., None].astype(np.float32)
    out = post.remove_dust(dirty, spots)
    far = np.min([np.hypot(xx - x * w, yy - y * h) for x, y, _ in spots], 0) > 28
    soft = lambda a: cv2.GaussianBlur(a, (0, 0), 3)  # noqa: E731
    left = np.abs(soft(out) - soft(clean)) / soft(clean)
    was = np.abs(soft(dirty) - soft(clean)) / soft(clean)
    again = np.abs(soft(post.remove_dust(clean, spots)) - soft(clean)) / soft(clean)
    check('dust: spots gone on flat sky, beside a core and at the edge; nothing else changes',
          was.max() > .3 and left.max() < .08 and again.max() < .06 and np.array_equal(out[far], dirty[far]),
          f'was {was.max():.3f} left {left.max():.3f} on clean {again.max():.3f}')


def _test_export_again(check, tmp):
    """a project of an earlier version (no exported.json) writes over its own files, never over anyone else's"""
    from astrostudio.imageio import write_tif16
    src = tmp / 'in.tif'
    write_tif16(src, np.full((40, 60, 3), .3, np.float32))
    p = project.Project.create(tmp / 'xuat', 'X', [{'stage': 'export', 'params': {'name': 'A'}}])
    real, stages.REGISTRY['export'] = stages.REGISTRY['export'], None

    def export(ctx, q, art):
        return real(ctx, q, {'image': str(src)})
    export.version = real.version
    stages.REGISTRY['export'] = export
    out = p.root / 'output'
    try:
        out.mkdir(exist_ok=True)
        (out / 'A.jpg').write_bytes(b'mine')
        ok1 = p.run() and (out / 'A.jpg').read_bytes() == b'mine' and (out / 'A_v2.jpg').exists()
        rec = p.root / 'cache' / p.stage_id(0) / 'exported.json'
        n = len(list(out.iterdir()))
        rec.unlink()
        p = project.Project(p.root)
        ok2 = p.run(force=True) and len(list(out.iterdir())) == n
        rec.unlink()
        p.force_from(p.stage_id(0))
        ok3 = project.Project(p.root).run() and len(list(out.iterdir())) == n
    finally:
        stages.REGISTRY['export'] = real
    check('export: first run spares files already there; an older project writes over its own', ok1 and ok2 and ok3,
          (ok1, ok2, ok3, sorted(f.name for f in out.iterdir())))


def _test_is_pano(check):
    """which sets of frames are guessed to be a panorama: turned between frames, wide or normal lens (2026-12-24: 50 mm was left out)"""
    rng = np.random.default_rng(11)

    def field(seed, dx=0):
        r = np.random.default_rng(seed)
        img = np.zeros((640, 960), np.float32)
        for x, y, a in zip(r.uniform(0, 1100, 500), r.uniform(0, 640, 500), r.uniform(60, 230, 500)):
            cv2.circle(img, (int(x - dx), int(y)), 3, float(a), -1)
        img = cv2.GaussianBlur(img, (0, 0), 3) + 40 + rng.normal(0, 1, img.shape)
        return cv2.imencode('.jpg', np.clip(img, 0, 255).astype(np.uint8))[1].tobytes()

    def guess(seeds, focal, step=0):
        shots = {f'{i:03d}.nef': field(s, i * step) for i, s in enumerate(seeds)}
        camera.read_exif = lambda f: {'focal': focal, 'date': f'2026:12:24 00:{int(Path(f).stem):02d}:00'}
        camera.embedded_jpeg = lambda f: shots[Path(f).name]
        return scan.is_pano(list(shots))
    old = camera.read_exif, camera.embedded_jpeg
    try:
        turned, same, fields = range(12), [1] * 12, [i // 6 for i in range(24)]
        got = {'14 mm': guess(turned, 14.), '50 mm': guess(turned, 50.), '85 mm': guess(turned, 85.),
               '50 mm, one field': guess(same, 50.), '50 mm, drifting': guess(same, 50., 12), '50 mm, 4 fields x 6': guess(fields, 50.)}
    finally:
        camera.read_exif, camera.embedded_jpeg = old
    want = {'14 mm': True, '50 mm': True, '85 mm': False, '50 mm, one field': False, '50 mm, drifting': False, '50 mm, 4 fields x 6': False}
    check('scan.is_pano: a turned camera up to 60 mm, not one field, a slow drift or a mosaic', got == want, str({k: v for k, v in got.items() if v != want[k]}))


def run(check):
    with tempfile.TemporaryDirectory(prefix='gate_r3_', ignore_cleanup_errors=True) as d:
        tmp = Path(d)
        _test_stages_trails_upright(check, tmp)
        _test_dust(check)
        _test_is_pano(check)
        _test_export_again(check, tmp)
        _test_read_exif_truncated(check, tmp)
        _test_mwlayers_little_sky(check)
        _test_gui_items(check, tmp)


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    fails = []

    def _check(name, ok, note=''):
        print(f"{'PASS' if ok else 'FAIL'}  {name}  {note}", flush=True)
        if not ok:
            fails.append(name)

    run(_check)
    sys.exit(1 if fails else 0)
