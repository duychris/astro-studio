"""Synthetic checks for camera.scan_camera, land_cam rebuild when lens_align drops frames, and stages_pano.open_align.
Runs standalone (`python -s gate/camera_synthetic.py`) or via `run(check)` from `run_gate.py`."""
import json
import shutil
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
from astropy.io import fits

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from astrostudio import camera, lens, milkyway, stages, stages_camera, stages_pano, widesolve  # noqa: E402


def _jpg_bytes(rgb):
    bgr = np.clip(np.clip(rgb, 0.0, 1.0) ** (1.0 / 2.2) * 255.0, 0, 255).astype(np.uint8)[..., ::-1]
    ok, buf = cv2.imencode('.jpg', bgr)
    assert ok
    return buf.tobytes()


def _test_scan_camera(check, tmp):
    h, w = 160, 240
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.hypot(xx - w / 2, yy - h / 2) / w
    flat_rgb = (np.cos(r * 1.3) ** 4)[..., None] * np.array([0.55, 0.80, 0.65], np.float32)
    dawn_rgb = np.where((yy >= 0.6 * h)[..., None], 0.02,
                        np.clip((0.20 + 0.60 * xx / w)[..., None] * np.array([1.4, 1.0, 0.6], np.float32), 0.0, 1.0))
    flat_jpg, dawn_jpg = _jpg_bytes(flat_rgb), _jpg_bytes(dawn_rgb)
    root = tmp / 'session'
    lights = [root / f'DSC_{i:04d}.NEF' for i in range(1, 16)]
    shorts = [root / f'DSC_{i:04d}.NEF' for i in range(16, 29)]              # 13 frames: first=0, mid=6, last=12
    other = [root / 'other' / f'DSC_{i:04d}.NEF' for i in range(1, 6)]
    named = [root / f'Flat_{i:04d}.NEF' for i in range(1, 6)]
    base_ex = {'camera': 'Nikon Z 6', 'iso': 1600, 'focal': 20.0}

    def scan_with(paths, exif_map, jpg_map):
        old = camera.find_frames, camera.read_exif, camera.embedded_jpeg
        called = []
        camera.find_frames = lambda folder, max_depth=2, exts=None: list(paths)
        camera.read_exif = lambda p: dict(exif_map[str(p)])

        def fake_jpg(p):
            called.append(str(p))
            val = jpg_map[str(p)]
            if isinstance(val, Exception):
                raise val
            return val
        camera.embedded_jpeg = fake_jpg
        try:
            return camera.scan_camera(root), called
        finally:
            camera.find_frames, camera.read_exif, camera.embedded_jpeg = old

    ex_main = {str(f): {**base_ex, 'exposure': 15.0} for f in lights}
    ex_main.update({str(f): {**base_ex, 'exposure': 0.25} for f in shorts})
    picks = [str(shorts[0]), str(shorts[6]), str(shorts[12])]

    # 1a: all 13 dawn frames in same folder as lights -> skip, <=3 sampled from first/mid/last
    rows_a, cal_a = scan_with(lights + shorts, ex_main, {str(f): dawn_jpg for f in shorts})
    role_a = next(g['role'] for g in rows_a if g['exp'] == 0.25)
    ok_a = role_a == 'skip' and 1 <= len(cal_a) <= 3 and set(cal_a) <= set(picks)

    # 1b: first and middle look flat, only last is dawn -> skip after sampling first, middle, last
    jpg_b = {str(f): flat_jpg for f in shorts}
    jpg_b[str(shorts[12])] = dawn_jpg
    rows_b, cal_b = scan_with(lights + shorts, ex_main, jpg_b)
    role_b = next(g['role'] for g in rows_b if g['exp'] == 0.25)
    ok_b = role_b == 'skip' and cal_b == picks
    check('scan_camera: dawn frames in light folder become skip (first/middle/last)',
          ok_a and ok_b, f'all_dawn={role_a} ({len(cal_a)}), last_dawn={role_b} ({len(cal_b)})')

    # 1c: real flats in same folder as lights -> stay flat, exactly first/middle/last sampled
    rows_c, cal_c = scan_with(lights + shorts, ex_main, {str(f): flat_jpg for f in shorts})
    role_c = next(g['role'] for g in rows_c if g['exp'] == 0.25)
    ok_c = role_c == 'flat' and cal_c == picks

    # 1d: unreadable JPEGs in same folder as lights -> keep flat after trying up to 3
    jpg_d = {str(f): None for f in shorts}
    jpg_d[str(shorts[6])] = OSError('unreadable')
    jpg_d[str(shorts[12])] = b'not-a-jpeg'
    rows_d, cal_d = scan_with(lights + shorts, ex_main, jpg_d)
    role_d = next(g['role'] for g in rows_d if g['exp'] == 0.25)
    ok_d = role_d == 'flat' and cal_d == picks

    # 1e: separate folder or named flat -> stay flat without reading any JPEG
    ex_e = {str(f): {**base_ex, 'exposure': 15.0} for f in lights}
    ex_e.update({str(f): {**base_ex, 'exposure': 0.25} for f in other + named})
    rows_e, cal_e = scan_with(lights + other + named, ex_e, {str(f): dawn_jpg for f in other + named})
    roles_e = [g['role'] for g in rows_e if g['exp'] == 0.25]
    ok_e = roles_e == ['flat', 'flat'] and cal_e == []
    check('scan_camera: real/unreadable same-folder flats sampled <=3 and kept; named/separate untouched',
          ok_c and ok_d and ok_e, f'real={role_c}({len(cal_c)}), unread={role_d}({len(cal_d)}), other={roles_e}({len(cal_e)})')


class FakeSiril:
    """Minimal Siril stub that executes convert-free FITS calibrate/register/stack commands and records calls."""

    def __init__(self):
        self.calls = []      # (workdir, cmds, name, fits_names, seq_names)

    def run(self, workdir, commands, bits=32, ext='fits', name='step.ssf', quiet=False):
        wd = Path(workdir)
        fits_seen = sorted(f.name for f in wd.glob('*.fit*'))
        seq_seen = sorted(f.name for f in wd.glob('*.seq'))
        self.calls.append((wd, list(commands), name, fits_seen, seq_seen))
        for cmd in commands:
            toks = cmd.split()
            op = toks[0]
            if op == 'calibrate':
                pref = next(t.split('=', 1)[1] for t in toks if t.startswith('-prefix='))
                seq = toks[1]
                for f in sorted(wd.glob(f'{seq}_*.fits')):
                    shutil.copyfile(f, wd / f'{pref}{f.name}')
                (wd / f'{pref}{seq}_.seq').write_text("S 'fake' 0 0 0 0 0\n", encoding='utf-8')
            elif op == 'seqfind_cosme_cfa':
                pref = next(t.split('=', 1)[1] for t in toks if t.startswith('-prefix='))
                seq = toks[1]
                for f in sorted(wd.glob(f'{seq}_*.fits')):
                    shutil.copyfile(f, wd / f'{pref}{f.name}')
            elif op == 'register':
                seq = toks[1]
                if '-2pass' in toks:
                    (wd / f'{seq}_.seq').write_text("S 'fake' 1 5 5 5 0 0\n", encoding='utf-8')
                else:
                    for f in sorted(wd.glob(f'{seq}_*.fits')):
                        shutil.copyfile(f, wd / f'r_{f.name}')
            elif op == 'seqapplyreg':
                seq = toks[1]
                for f in sorted(wd.glob(f'{seq}_*.fits')):
                    shutil.copyfile(f, wd / f'r_{f.name}')
            elif op == 'stack':
                seq = toks[1]
                out_arg = next(t.split('=', 1)[1] for t in toks if t.startswith('-out='))
                srcs = sorted(wd.glob(f'{seq}_*.fits'))
                assert srcs, f'no frames for {seq} in {wd}'
                arr = np.mean([fits.getdata(f, memmap=False).astype(np.float32) for f in srcs], axis=0)
                fits.writeto(wd / f'{out_arg}.fits', arr, overwrite=True)


def _make_fits(path, val, shape=(3, 32, 32)):
    fits.writeto(path, np.full(shape, val, np.float32), overwrite=True)


def _test_rebuild_land(check, tmp):
    if not hasattr(stages_camera, '_rebuild_land'):
        check('stages_camera._rebuild_land: contiguous subset stack, land_mean, guard rails', False, 'missing _rebuild_land')
    else:
        # 2a: direct unit tests of _rebuild_land
        d = tmp / 'direct'
        d.mkdir()
        # non-1-based numbering (as in multi-batch starting at 2) plus a stale .seq in d
        frames = [d / f'pp_light_{i:05d}.fits' for i in range(2, 7)]
        for f, v in zip(frames, (0.10, 0.90, 0.20, 0.95, 0.30)):
            _make_fits(f, v)
        (d / 'pp_light_.seq').write_text('stale\n', encoding='utf-8')
        out = tmp / 'land_direct.fits'
        _make_fits(out, 0.50)
        siril = FakeSiril()
        rebuilt = stages_camera._rebuild_land(siril, d, frames, [0, 2, 4], out, land_mean=False)
        val_rej = float(fits.getdata(out, memmap=False).mean())
        _, cmds0, name0, files0, seqs0 = siril.calls[-1]
        want_files = ['land_00001.fits', 'land_00002.fits', 'land_00003.fits']
        ok_rej = (rebuilt and abs(val_rej - 0.20) < 1e-5 and files0 == want_files and seqs0 == []
                  and cmds0 == ['stack land rej 3 3 -norm=addscale -output_norm -32b -out=land_out']
                  and name0 == 'land_good.ssf' and not (d / 'land_good').exists())

        # land_mean uses 'rej none -nonorm'
        rebuilt_m = stages_camera._rebuild_land(siril, d, frames, [0, 2], out, land_mean=True)
        val_m = float(fits.getdata(out, memmap=False).mean())
        ok_mean = (rebuilt_m and abs(val_m - 0.15) < 1e-5
                   and siril.calls[-1][1] == ['stack land rej none -nonorm -output_norm -32b -out=land_out'])

        # no dropped frames or <2 matched frames -> 0 extra Siril calls, old land kept
        n_before = len(siril.calls)
        r_all = stages_camera._rebuild_land(siril, d, frames, [0, 1, 2, 3, 4], out, land_mean=False)
        r_one = stages_camera._rebuild_land(siril, d, frames, [0], out, land_mean=False)
        r_zero = stages_camera._rebuild_land(siril, d, frames, [], out, land_mean=False)
        ok_guard = (not r_all and not r_one and not r_zero and len(siril.calls) == n_before
                    and abs(float(fits.getdata(out, memmap=False).mean()) - 0.15) < 1e-5
                    and all(f.exists() for f in frames))
        check('stages_camera._rebuild_land: contiguous subset stack, land_mean, guard rails',
              ok_rej and ok_mean and ok_guard, f'rej={ok_rej} ({val_rej:.3f}), mean={ok_mean}, guard={ok_guard}')

    # 2b: full st_stack_camera flow (single batch drop, all-match, fallback return False, multi-batch)
    def run_stack(tag, vals, drop_times, batch_size=None, land_mean=False):
        src = tmp / f'in_{tag}'
        work = tmp / f'work_{tag}'
        src.mkdir()
        work.mkdir()
        files = []
        for i, v in enumerate(vals):
            f = src / f'f_{i:02d}.fits'
            _make_fits(f, v)
            files.append(f)
        fake = FakeSiril()
        hot_vals = []
        ident = lambda p: p  # noqa: E731
        old = (lens.find_stars, lens.follow_stars, lens.hot_points, lens.warp, widesolve.detect, milkyway.skyline)
        lens.find_stars = lambda planes, hide=None, most=900: np.zeros((50, 2), np.float32)

        def fake_follow(ref, lists, t, t_ref, w, h, known=(), log=print):
            maps = [None if ti in drop_times else ident for ti in t]
            note = ['không khớp' if ti in drop_times else '50 sao, lệch 0.10' for ti in t]
            return maps, note

        def fake_hot(planes, first, last, hide=None, least=12.):
            hot_vals.append(float(planes.mean()))
            return np.zeros(planes.shape[1:], bool)
        lens.follow_stars = fake_follow
        lens.hot_points = fake_hot
        lens.warp = lambda planes, m: planes
        widesolve.detect = lambda *a, **kw: np.zeros((0, 3), np.float32)
        milkyway.skyline = lambda *a, **kw: (np.full(milkyway.COLS, np.nan), np.zeros(milkyway.COLS))
        try:
            ctx = stages.Context(root=work, work=work, tools={}, siril=fake, log=lambda *_: None)
            params = {'lights': [str(f) for f in files], 'land': True, 'lens_align': True, 'land_mean': land_mean}
            if batch_size is not None:
                params['batch_size'] = batch_size
            res = stages_camera.st_stack_camera(ctx, params, {})
        finally:
            lens.find_stars, lens.follow_stars, lens.hot_points, lens.warp, widesolve.detect, milkyway.skyline = old
        land_val = float(fits.getdata(res['land_stack'], memmap=False).mean())
        rebuilds = [c for c in fake.calls if c[2] == 'land_good.ssf']
        return land_val, hot_vals, rebuilds

    # single batch, 1 of 5 bumped (ghost 0.90 dropped) -> land_cam & hot_points both see 0.10
    v1, h1, rb1 = run_stack('drop1', [0.10, 0.10, 0.10, 0.10, 0.90], {4.0}, land_mean=True)
    ok1 = (abs(v1 - 0.10) < 1e-5 and len(h1) == 1 and abs(h1[0] - 0.10) < 1e-5 and len(rb1) == 1
           and rb1[0][1] == ['stack land rej none -nonorm -output_norm -32b -out=land_out']
           and rb1[0][3] == [f'land_{k:05d}.fits' for k in range(1, 5)] and rb1[0][4] == [])

    # single batch, all 5 match -> 0 rebuild calls
    v2, h2, rb2 = run_stack('all5', [0.10, 0.10, 0.10, 0.10, 0.10], set())
    ok2 = abs(v2 - 0.10) < 1e-5 and len(rb2) == 0

    # single batch, lens_align returns False (only 2/5 match) -> fallback, 0 rebuild calls, old land kept
    v3, h3, rb3 = run_stack('fallback', [0.10, 0.10, 0.10, 0.10, 0.90], {2.0, 3.0, 4.0})
    ok3 = abs(v3 - 0.26) < 1e-5 and len(rb3) == 0 and len(h3) == 0

    # multi-batch (2 batches of 4): j==0 untouched, batch 1 drops 1 ghost, batch 2 keeps all 4 -> 1 rebuild total
    v4, h4, rb4 = run_stack('multi', [0.10, 0.10, 0.10, 0.90, 0.10, 0.10, 0.10, 0.10], {3.0}, batch_size=4)
    ok4 = (abs(v4 - 0.10) < 1e-5 and len(rb4) == 1 and len(h4) == 2 and all(abs(x - 0.10) < 1e-5 for x in h4)
           and rb4[0][3] == [f'land_{k:05d}.fits' for k in range(1, 4)] and rb4[0][4] == [])
    check('st_stack_camera: rebuilds land_cam before hot_points/unlink, no extra cmds when all match',
          ok1 and ok2 and ok3 and ok4, f'drop={ok1}({v1:.3f},hot={h1}), all={ok2}, fb={ok3}({v3:.3f}), multi={ok4}({v4:.3f})')


def _test_open_align(check, tmp):
    folder = tmp / 'pano_align'
    folder.mkdir()
    covered = np.ones((8, 12), bool)
    picture = np.arange(8 * 12 * 3, dtype=np.uint8).reshape(8, 12, 3)
    H = np.eye(3, dtype=np.float64)
    coef = np.array([0.1, -0.05, 0.01], np.float64)
    hot = np.zeros((4, 6, 3), np.float32)
    alt_line = np.full(12, 5.0, np.float64)
    feather = np.full(12, 1.0, np.float64)
    alt_land = np.full(12, 4.0, np.float64)
    near = np.zeros((8, 12), np.float32)
    strip0_l, strip0_r = np.zeros(12, np.float64), np.ones(12, np.float64)
    npz = folder / 'align.npz'
    np.savez(npz, covered=covered, picture=picture, H=H, coef=coef, hot=hot, alt_line=alt_line,
             feather=feather, alt_land=alt_land, near=near, strip0_l=strip0_l, strip0_r=strip0_r)
    (folder / 'align.json').write_text(json.dumps({
        'grid': [0.0, 0.5, 0.01, 12, 8], 't_ref': 0.0, 'native': 0.01, 'sat': 1.0,
        'scene': {'centre': [1.0, 0.0, 0.2], 'top': 30.0}, 'spread_deg': 0.1,
        'frames': [], 'strips': [], 'rgb_cam': None,
    }), encoding='utf-8')
    a = stages_pano.open_align(folder)
    try:
        npz.unlink()
        unlinked = not npz.exists()
    except OSError:
        unlinked = False
    arrays_ok = (isinstance(a.z, dict)
                 and np.array_equal(a.covered, covered)
                 and np.array_equal(a.picture, picture)
                 and np.array_equal(a.H, H)
                 and np.array_equal(a.z['alt_line'], alt_line)
                 and np.array_equal(a.z['feather'], feather)
                 and np.array_equal(a.z['coef'], coef)
                 and np.array_equal(a.z['hot'], hot)
                 and np.array_equal(a.z['strip0_l'], strip0_l))
    check('open_align: closes align.npz so it can be deleted while keeping a',
          unlinked and arrays_ok, f'unlinked={unlinked}, z_type={type(a.z).__name__}')


def _test_no_stars(check):
    """cloud from edge to edge: no star at all must read as 'none found', not end the run"""
    from astrostudio import stages_milkyway, widesolve
    y = np.linspace(.02, .2, 400, dtype=np.float32)[:, None] * np.ones((1, 600), np.float32)
    try:
        land = np.repeat(cv2.resize(y, (1200, 800))[..., None], 3, 2)
        land[600:] = .001
        got = (widesolve.detect(y * 65535).shape, stages_milkyway.solve_wide(y * 65535, {}, lambda *_: None)[0],
               np.shape(stages_milkyway.land_line(y, land, 800, 1200)))
        ok = got[0] == (0, 3) and got[1] is None and got[2] == (2, milkyway.COLS)
    except ValueError as e:
        got, ok = str(e), False
    check('a sky with no stars goes on without them', ok, got)


def run(check):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        tmp = Path(d)
        _test_scan_camera(check, tmp)
        _test_rebuild_land(check, tmp)
        _test_open_align(check, tmp)
        _test_no_stars(check)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    fails = []

    def _check(name, ok, note=''):
        print(f"{'PASS' if ok else 'FAIL'}  {name}  {note}", flush=True)
        if not ok:
            fails.append(name)
    run(_check)
    sys.exit(1 if fails else 0)
