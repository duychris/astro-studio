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
        camera.find_frames = lambda folder, max_depth=5, exts=None: list(paths)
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


def _make_fits(path, val, shape=(3, 32, 32)):
    fits.writeto(path, np.full(shape, val, np.float32), overwrite=True)


def _test_rebuild_land(check, tmp):
    if not hasattr(stages_camera, '_rebuild_land'):
        check('stages_camera._rebuild_land: contiguous subset stack, land_mean, guard rails', False, 'missing _rebuild_land')
    else:
        # 2a: direct unit tests of _rebuild_land
        d = tmp / 'direct'
        d.mkdir()
        some = [d / f'pp_light_{i:05d}.fits' for i in range(2, 7)]
        for f, v in zip(some, (0.10, 0.90, 0.20, 0.95, 0.30)):
            _make_fits(f, v)
        out = tmp / 'land_direct.fits'
        _make_fits(out, 0.50)
        seen = lambda: float(fits.getdata(out, memmap=False).mean())  # noqa: E731
        ok_mean = stages_camera._rebuild_land(some, [0, 2], out, True, False) and abs(seen() - 0.15) < 1e-5
        ok_rej = stages_camera._rebuild_land(some, [0, 2, 4], out, False, False) and .099 < seen() < .301
        was = seen()
        # no dropped frames or fewer than two that fit: the old land is kept
        ok_guard = (not any(stages_camera._rebuild_land(some, g, out, False, False) for g in ([0, 1, 2, 3, 4], [0], []))
                    and seen() == was and all(f.exists() for f in some))
        check('stages_camera._rebuild_land: contiguous subset stack, land_mean, guard rails',
              ok_rej and ok_mean and ok_guard, f'rej={ok_rej}, mean={ok_mean}, guard={ok_guard}')

    said, shares = [], {}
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
        import engine_synthetic
        rebuilds, hot_vals, real, back = [], [], stages_camera._stack_land, engine_synthetic.no_stars_needed()

        def spy(some, *a):
            rebuilds.append(len(some))
            return real(some, *a)
        stages_camera._stack_land = spy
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
            ctx = stages.Context(root=work, work=work, tools={}, log=said.append)
            params = {'lights': [str(f) for f in files], 'land': True, 'lens_align': True, 'land_mean': land_mean}
            if batch_size is not None:
                params['batch_size'] = batch_size
            said.clear()
            res = stages_camera.st_stack_camera(ctx, params, {})
            shares[tag] = [(int(x.split()[1]), ' '.join(x.split()[2:])) for x in said if x.startswith('   %% ')]
        finally:
            lens.find_stars, lens.follow_stars, lens.hot_points, lens.warp, widesolve.detect, milkyway.skyline = old
            stages_camera._stack_land = real
            back()
        land_val = float(fits.getdata(res['land_stack'], memmap=False).mean())
        return land_val, hot_vals, rebuilds

    # single batch, 1 of 5 bumped (ghost 0.90 dropped) -> land_cam & hot_points both see 0.10. rb: frames in each land stack made
    v1, h1, rb1 = run_stack('drop1', [0.10, 0.10, 0.10, 0.10, 0.90], {4.0}, land_mean=True)
    ok1 = len(h1) == 1 and abs(h1[0] - 0.10) < 1e-5 and rb1 == [5, 4]
    # single batch, all 5 match -> the land is made once
    v2, h2, rb2 = run_stack('all5', [0.10, 0.10, 0.10, 0.10, 0.10], set())
    ok2 = rb2 == [5]
    # single batch, too few follow the stars (2/5) -> another way of aligning, the land stays as it is
    v3, h3, rb3 = run_stack('fallback', [0.10, 0.10, 0.10, 0.10, 0.90], {2.0, 3.0, 4.0})
    ok3 = rb3 == [5] and len(h3) == 0
    # two batches of 4: batch 1 drops 1 ghost, batch 2 keeps all 4 -> 1 rebuild (8: the look for the reference)
    v4, h4, rb4 = run_stack('multi', [0.10, 0.10, 0.10, 0.90, 0.10, 0.10, 0.10, 0.10], {3.0}, batch_size=4)
    ok4 = rb4 == [8, 4, 3, 4] and len(h4) == 2 and all(abs(x - 0.10) < 1e-5 for x in h4)
    check('st_stack_camera: the land is made again before the frames go, only when some do not fit',
          ok1 and ok2 and ok3 and ok4, f'drop={ok1}({v1:.3f},hot={h1},{rb1}), all={ok2}{rb2}, fb={ok3}({v3:.3f}){rb3}, multi={ok4}({v4:.3f}){rb4}')

    kinds = {what for v in shares.values() for _, what in v}
    check('st_stack_camera: tells how far it is at every kind of work, and never goes back', len(shares) == 4 and
          all(v and all(a[0] <= b[0] for a, b in zip(v, v[1:])) and v[0][0] < 20 and 70 < v[-1][0] <= 100 for v in shares.values()) and
          kinds == {what for *_, what in stages_camera._Share.PARTS.values()}, {k: [n for n, _ in v] for k, v in shares.items()})


def _test_lamps(check, tmp):
    """a torch on the grass in one frame of a tripod run: it stays out of the land, with and without darks; nothing else changes"""
    from astrostudio import flashes, frames
    d = tmp / 'lamps'
    d.mkdir()
    rng = np.random.default_rng(8)
    h, w, n, level = 256, 384, 12, 512.
    at = np.array([[0, 1], [1, 2]])
    y, x = np.mgrid[:h, :w].astype(np.float32)
    scene = 400 + 200 * np.sin(x / 60) * np.cos(y / 45)                          # upright, first row on top
    torch = np.where((np.abs(x - 96) < 32) & (np.abs(y - 200) < 28), 6000, 0)
    maps, bare, coloured = [], [], []
    hdr = fits.Header()
    hdr['BAYERPAT'], hdr['XBAYROFF'], hdr['YBAYROFF'], hdr['ROWORDER'] = 'RGGB', 0, 0, 'BOTTOM-UP'
    for i in range(n):
        a = np.rint(level + scene + (torch if i == 4 else 0) + rng.normal(0, 20, (h, w)))
        maps.append(flashes.small(a.astype(np.float32), at))
        bare.append(d / f'light_{i:05d}.fits')
        fits.writeto(bare[-1], a[::-1].astype(np.uint16), hdr)
        coloured.append(d / f'pp_light_{i:05d}.fits')
        fits.writeto(coloured[-1], np.repeat((a[::-1] / 65535).astype(np.float32)[None], 3, 0))
    old = flashes.look, stages_camera.camera.read_exif, stages_camera.camera.raw_black
    try:
        flashes.look = lambda files, tell=None: np.stack([maps[int(Path(f).stem)] for f in files])
        stages_camera.camera.read_exif = lambda f: {'date': f'2026:05:14 00:00:{int(Path(f).stem):02d}'}
        stages_camera.camera.raw_black = lambda *_: level
        said, lights = [], [Path(f'{i}.dng') for i in rng.permutation(n)]          # whatever order they come in
        found = flashes.for_land(lights, said.append)
        none = flashes.for_land(lights[:5], said.append)
    finally:
        flashes.look, stages_camera.camera.read_exif, stages_camera.camera.raw_black = old
    left = [found.get(Path(f'{i}.dng')) for i in range(n)]
    check('land without lamps: the frame with a torch is found, few frames say nothing', [i for i, q in enumerate(left) if q is not None] == [4] and none == {} and len(said) == 1, str(said))
    dark = d / 'dark.fits'
    fits.writeto(dark, np.full((h, w), level / 65535, np.float32))
    spot, away = (np.abs(x - 96) < 24) & (np.abs(y - 200) < 20), x > 300
    for name in ('with darks', 'no darks'):
        got = []
        for q in (None, left):
            out = d / f'{name}{q is not None}.fits'
            if name == 'with darks':
                ok = stages_camera.own_land(bare, out, dark, left=q)
                assert ok is not False
            else:
                stages_camera._stack_land(coloured, out, True, False, q)
            a = fits.getdata(out, memmap=False).astype(np.float32)
            got.append((a.mean(0)[::-1] if a.ndim == 3 else a[::-1]) * 65535 - (0 if name == 'with darks' else level))
        e = [float(np.median((g - scene)[spot])) for g in got]
        check(f'land without lamps, {name}: the torch is gone and the rest is as it was', abs(e[1]) < 25 and e[0] > 300 and np.abs(got[0] - got[1])[away].max() < .1, f'{e[0]:.0f} -> {e[1]:.0f} of {float(scene[spot].mean()):.0f}')
    again = d / 'again.fits'
    fits.writeto(again, np.zeros((3, h, w), np.float32))
    ok = stages_camera._rebuild_land(coloured, [0, 2, 3, 4, 5, 6, 7], again, True, False, left)
    a = fits.getdata(again).astype(np.float32).mean(0)[::-1] * 65535 - level
    check('land without lamps: also when frames that do not fit are left out', ok and abs(float(np.median((a - scene)[spot]))) < 25)


def _test_fuji(check, tmp):
    """a made-up RAF: the JPEG is where the header says, whatever its EXIF holds, and has lost its turn mark; the picture for the brush
    lies on the readings; land hardly above black is not taken for lit"""
    import struct

    from astrostudio import camera, flashes, raw
    pic = np.zeros((90, 120, 3), np.uint8)
    pic[:30] = 200
    rng = np.random.default_rng(3)
    pic[..., 1] += rng.integers(0, 40, pic.shape[:2], np.uint8)
    jpg = _jpg_bytes(pic / 255.)
    thumb = jpg[:900] + b'\xff\xd9' + bytes(2000) + b'\xff\xd8\xff' + bytes(3000)
    exif = b'Exif\0\0II*\0' + struct.pack('<IHHHIHHI', 8, 1, 0x112, 3, 1, 6, 0, 0) + thumb
    whole = jpg[:2] + b'\xff\xe1' + struct.pack('>H', len(exif) + 2) + exif + jpg[2:]
    f = tmp / 'DSCF0001.RAF'
    f.write_bytes((b'FUJIFILMCCD-RAW ' + bytes(68) + struct.pack('>2I', 148, len(whole))).ljust(148, b'\0') + whole + bytes(5000) + jpg[:700] + b'\xff\xd9')
    got = camera.embedded_jpeg(f)
    img = cv2.imdecode(np.frombuffer(got, np.uint8), cv2.IMREAD_COLOR) if got else None
    check('Fujifilm: the preview inside is the one the header names, lying as the sensor does', img is not None and img.shape == pic.shape and
          got.find(struct.pack('<HHIHH', 0x112, 3, 1, 1, 0)) > 0, 'none' if img is None else str(img.shape))
    from astrostudio import timelapse
    told = []
    for auto, by_hand in ((100, 0), (200, 0), (0, 400)):
        note = b'FUJIFILM' + struct.pack('<IH', 12, 2) + struct.pack('<HHIHH', 0x140b, 3, 1, auto, 0) + struct.pack('<HHIHH', 0x1403, 3, 1, by_hand, 0)
        f.write_bytes(b'FUJIFILMCCD-RAW '.ljust(148, b'\0') + b'Exif\0\0II*\0' + struct.pack('<IH', 8, 0) + b'FUJIFILM\0' + bytes(40) + note)
        told.append(camera.read_exif(f).get('held', 0))
    meta = [{'exp': 15., 'iso': 2000, 'fnumber': 2.8, 'lum_sky': .01 * 2 ** (.1 * i - (i >= 6)), 'held': int(i >= 6),
             'ev': timelapse.frame_ev({'exposure': 15., 'iso': 2000, 'fnumber': 2.8, 'held': int(i >= 6)})} for i in range(12)]
    line = np.array(timelapse.compute_deflicker(meta, {'holy_grail': 1.})['final_curve'])
    check('Fujifilm: DR200 and DR400 are read, and a night where the camera changed to DR200 is levelled', told == [0, 1, 2] and
          np.abs(np.diff(line) - .1).max() < .01, f'{told} {np.diff(line).round(2)}')
    at = np.array([[1, 1, 0, 1, 1, 2], [1, 1, 2, 1, 1, 0], [2, 0, 1, 0, 2, 1], [1, 1, 2, 1, 1, 0], [1, 1, 0, 1, 1, 2], [0, 2, 1, 2, 0, 1]])
    a = np.full((180, 240), 1024 + 300, np.uint16)
    a[60:, 150:] = 1024 + 6000
    old = raw._developed, raw.facts, camera.raw_black, camera.read_exif, flashes.look
    try:
        raw._developed = lambda _f: (np.repeat(a[::3, ::3, None].astype(np.float32) - 1024, 3, 2), .93 * 16384 - 1024, False)
        raw.facts = lambda _f, _n=3: (np.eye(3, dtype=np.float32), np.ones(3, np.float32), 16383, np.ones(3, np.float32))
        camera.raw_black = lambda *_: 1024.
        q = raw.picture(f)
        want = [255 * (1.055 * (v / (.93 * 16384 - 1024)) ** (1 / 2.4) - .055) for v in (300, 6000)]
        check('Fujifilm: the picture for the brush lies on the readings, in the light of the frame', q.shape == (60, 80, 3) and
              np.abs(q[:20].astype(float) - want[0]).max() < 1.01 and np.abs(q[20:, 50:].astype(float) - want[1]).max() < 1.01 and
              np.abs(q[20:, :50].astype(float) - want[0]).max() < 1.01, f'{q.shape} {q[5, 5]} {q[40, 70]} {want}')
        n = 24
        maps = np.full((n, 6, 60, 80), 1024 + 150., np.float32) + rng.normal(0, 3, (n, 6, 60, 80))
        maps[:, :, 40:] = 1024 + 26 * np.maximum(rng.normal(1, .3, (n, 6, 20, 80)), .1)
        maps[11, :, 44:54, 20:50] += 90
        maps = maps.astype(np.float32)
        camera.read_exif = lambda f: {'date': f'2026:05:17 00:{int(Path(f).stem):02d}:00'}
        flashes.look = lambda files, tell=None: maps
        lights = [Path(f'{i}.raf') for i in range(n)]
        lit = [{i for i in range(n) if lights[i] in q and q[lights[i]][40:].mean() > .02} for q in (flashes.for_land(lights, lambda *_: None, g) for g in (False, True))]
    finally:
        raw._developed, raw.facts, camera.raw_black, camera.read_exif, flashes.look = old
    check('land without lamps: grain of land hardly above black is no lamp, a torch on it is', len(lit[0]) > 12 and lit[1] == {11}, str([sorted(x) for x in lit]))


def _test_black(check, tmp):
    """new projects take the black level off that the file has, not one number for the maker: a Canon 5D (128, the table says 2048) came
    out black (2026-12-31); older projects keep theirs"""
    import engine_synthetic as K
    from astrostudio import colour, presets, raw
    keep, back = (raw.black, raw.read, camera.read_exif, camera.white_level, colour.maker), K.no_stars_needed()
    f = tmp / 'IMG_0001.CR2'
    f.write_bytes(bytes(4000))
    try:
        got = []
        for cam, real in (('Canon EOS 5D', 128.), ('Canon EOS 5D Mark III', 2145.), ('Fujifilm X-T5', 1020.), ('Nikon D7500', 100.), ('PENTAX K10D', 0.),
                          ('Sigma fp', 256.), ('Canon EOS R6', None)):
            camera.read_exif, raw.black = lambda *_, c=cam: {'camera': c}, lambda *_, b=real: b
            got.append((camera.raw_black(f, True), camera.raw_black(f)))
        check('black level: the file goes before the table, unless they nearly agree; without asking for it nothing changes',
              got == [(128, 2048), (2048, 2048), (1024, 1024), (100, 600), (0, 512), (256, None), (2048, 2048)], str(got))
        new = [presets.template(k, lights=['a.cr2'], **v)[0] for k, v in (('camera', {}), ('camera', {'preset': 'milkyway'}), ('pano', {}), ('trails', {}), ('timelapse', {}))]
        check('black level: every kind of new project made of RAW files asks the file', all(s['params'].get('file_black') is True for s in new))
        rng = np.random.default_rng(4)
        gains = np.array([2., 1., 1.5], np.float32)
        colour.maker, camera.read_exif, camera.white_level = lambda *_: (gains, np.eye(3, dtype=np.float32)), lambda *_: {'camera': 'Canon EOS 5D'}, lambda *_: 3692.
        raw.read = lambda f: (np.load(f), np.array([[0, 1], [1, 2]]))
        at = np.tile([[0, 1], [1, 2]], (48, 72))
        real = np.zeros((96, 144, 3), np.float32) + [60, 140, 80]                # sky, land: readings above black of a night
        real[60:] = [14, 30, 12]
        ask = {k: v for k, v in new[1]['params'].items() if k in ('land', 'land_mean', 'guess_land', 'as_shot', 'below_black', 'file_black')}

        def frames_of(name, light, n, black, noise=3.):
            (tmp / name).mkdir()
            out = []
            for i in range(n):
                a = np.take_along_axis(light, at[..., None], 2)[..., 0] + black + rng.normal(0, noise, at.shape)
                out.append(str(tmp / name / f'f{i}.cr2'))
                with open(out[-1], 'wb') as fh:
                    np.save(fh, np.clip(np.rint(a), 0, 4095).astype(np.uint16))
            return out

        def stacked(name, p):
            (tmp / name).mkdir()
            r = stages_camera.st_stack_camera(stages.Context(root=tmp / name, work=tmp / name, tools={}, log=lambda *_: None), p, {})
            level = .93 * 4096 - raw.black('')
            return r, [np.array([np.median(np.flipud(fits.getdata(q).transpose(1, 2, 0))[box].reshape(-1, 3), 0) for box in (np.s_[8:50, 8:-8], np.s_[70:88, 8:-8])]) * level
                       for q in (r['stacks'][0], r['land_stack'])]
        want = real[[0, -1], 0]
        raw.black = lambda *_: 128.
        lights = frames_of('5d', real, 8, 128)
        r, (sky, land) = stacked('5d_new', {**ask, 'lights': lights})
        check('black level: a Canon 5D without darks keeps its light, sky and land', np.abs(sky - want).max() < 1.5 and np.abs(land - want).max() < 1.5 and
              r['meta'].get('file_black') is True, f'{sky.round(1).tolist()} {land.round(1).tolist()} for {want.tolist()}')
        r, (sky, _) = stacked('5d_old', {**{k: v for k, v in ask.items() if k != 'file_black'}, 'lights': lights})
        check('black level: an older project is stacked as it was', np.abs(sky - want).max() > 100 and 'file_black' not in r['meta'], str(sky.round(1).tolist()))
        raw.black = lambda *_: 0.                                                 # LibRaw says 0, the readings stand 12 above it and are not cut off there
        lights, darks = frames_of('k10d', real, 8, 12), frames_of('k10d_dark', real * 0, 8, 12)
        r, (sky, land) = stacked('k10d_new', {**ask, 'lights': lights, 'darks': darks})
        check('black level: 0, but darks that are not cut off at 0 (Pentax K10D) are taken off as they are', np.abs(sky - want).max() < 1.5 and np.abs(land - want).max() < 1.5,
              f'{sky.round(1).tolist()} {land.round(1).tolist()} for {want.tolist()}')
        # flats, but nothing that takes the black level off the lights: the flat may only lift what the lens made darker
        y, x = np.mgrid[:96, :144]
        fall = (1 - .3 * (((x - 72) / 72) ** 2 + ((y - 48) / 48) ** 2))[..., None]
        raw.black = lambda *_: 128.
        even = np.zeros_like(real) + want[0]
        lights, flats, bias = frames_of('v', even * fall, 8, 128), frames_of('v_flat', np.float64([900, 1800, 1200]) * fall, 6, 128), frames_of('v_bias', real * 0, 8, 128)

        def flat_sky(name, p):
            r, _ = stacked(name, {**p, 'lights': lights, 'flats': flats})
            a = cv2.GaussianBlur(np.flipud(fits.getdata(r['stacks'][0]).transpose(1, 2, 0)).astype(np.float32), (0, 0), 4) * (.93 * 4096 - 128)
            return max(abs(a[i, j] / want[0] - 1).max() for i, j in ((8, 8), (8, -8), (-8, 8), (-8, -8), (48, 72)))
        off = [flat_sky('v_both', {**ask, 'bias': bias}), flat_sky('v_only', ask)]
        check('flats without darks or bias: the sky is as even as with bias', max(off) < .04, np.round(off, 3).tolist())
        # how bright the flats are, of the range of the camera: 1/30 of it leaves coloured corners, and the user is told
        lit = {}
        for name, top in (('v_dim', 120), ('v_fair', 1800)):
            some = frames_of(name + '_flat', np.float64([.5, 1, .7]) * top * fall, 6, 128)
            lit[name] = stacked(name, {**ask, 'bias': bias, 'lights': lights, 'flats': some})[0].get('flat_light')
        check('flats: far too dark is told from bright enough', lit['v_dim'] < stages_camera.DARK_FLAT < lit['v_fair'] and
              abs(lit['v_fair'] / lit['v_dim'] - 15) < 2, str(lit))
        note = {'lift': 0, 'tif': False, 'dark': False, 'bias': False, 'flat': True, 'under': 128., 'cuts': None, 'black': 128., 'noise': 0, 'level': 1.}
        one = cv2.GaussianBlur(np.flipud(stages_camera.one_light(note, tmp / 'v_only', lights[0], tmp / 'v_one').transpose(1, 2, 0)), (0, 0), 6)
        check('flats without darks or bias: one frame taken out again for the trees is even too', max(abs(one[i, j] / want[0] - 1).max() for i, j in ((9, 9), (-9, -9), (48, 72))) < .06,
              str(one[9, 9].round(1).tolist()))
    finally:
        raw.black, raw.read, camera.read_exif, camera.white_level, colour.maker = keep
        back()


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


def _test_embedded_jpeg(check, tmp):
    """The picture inside a RAW file: the photo itself, whole, whatever else is stored in its header or beside it"""
    rng = np.random.default_rng(8)

    def jpg(w, h, quality):
        return cv2.imencode('.jpg', rng.integers(0, 255, (h, w, 3), np.uint8), [cv2.IMWRITE_JPEG_QUALITY, quality])[1].tobytes()

    def part(marker, body):
        return bytes([0xFF, marker]) + (len(body) + 2).to_bytes(2, 'big') + body

    def inside(name, *parts):
        f = tmp / name
        f.write_bytes(b'II*\0' + bytes(200) + bytes(64).join(parts) + bytes(300))
        return camera.embedded_jpeg(f)
    small, preview, full = jpg(96, 64, 60), jpg(320, 200, 80), jpg(640, 480, 60)
    xmp = b'http://ns.adobe.com/xap/1.0/\0<x:xmpmeta xmlns:hdrgm="http://ns.adobe.com/hdr-gain-map/1.0/" hdrgm:Version="1.0"'
    photo = full[:2] + part(0xE1, b'Exif\0\0' + bytes(1500) + small + bytes(30)) + part(0xE1, xmp + b'/>') + full[2:]
    gain = jpg(640, 480, 95)
    by_xmp = gain[:2] + part(0xE1, xmp + b' hdrgm:GainMapMax="2.3"/>') + gain[2:]
    by_iso = gain[:2] + part(0xE2, b'urn:iso:std:iso:ts:21496:-1\0' + bytes(61)) + gain[2:]
    raw = b'\xff\xd8' + part(0xC3, b'\x0e' + bytes(14)) + part(0xDA, bytes(10)) + bytes(2 * len(gain)) + b'\xff\xd9'      # the sensor's own data
    assert len(small) > 1500 and len(gain) > 1.5 * len(photo)
    check('preview in a RAW file: a photo with a thumbnail in its header is not cut off there', inside('a.dng', photo) == photo)
    check('preview in a RAW file: not the gain map of a phone, though it is longer',
          inside('b.dng', photo, by_xmp) == photo and inside('c.dng', photo + by_iso) == photo)
    check('preview in a RAW file: not the raw data, which DNG and CR2 keep as a JPEG too', inside('d.cr2', preview, raw, photo) == photo and inside('e.dng', raw) is None)
    check('preview in a RAW file: of several plain ones the longest, as before', inside('f.nef', small, preview, full) == full and inside('g.nef', full, preview) == full)
    check('preview in a RAW file: three bytes that only look like a start, a broken end',
          inside('h.nef', b'\xff\xd8\xff\x12\x34', full) == full and inside('i.nef', preview, full[:-900]) == preview and inside('j.nef', small) is None)


def _test_preview_upright(check, tmp):
    """Held upright, and both the RAW file and the photo inside it say so: turned once, not twice"""
    from PyQt6.QtGui import QImage

    from astrostudio import mosaic, scan
    from astrostudio.gui.landbrush import first_look
    held = b'II*\0' + (8).to_bytes(4, 'little') + (1).to_bytes(2, 'little') + bytes([0x12, 1, 3, 0, 1, 0, 0, 0, 6, 0, 0, 0]) + bytes(4)
    a = np.random.default_rng(2).integers(0, 60, (900, 1200, 3), np.uint8)
    a[:, :300] += 180                                        # the left of the sensor is the top of the picture
    jpg = cv2.imencode('.jpg', a)[1].tobytes()
    inner = b'Exif\0\0' + held
    got = {}
    for name, photo in (('plain', jpg), ('says so too', jpg[:2] + b'\xff\xe1' + (len(inner) + 2).to_bytes(2, 'big') + inner + jpg[2:])):
        f = tmp / 'upright.dng'
        f.write_bytes(held + bytes(60) + photo)
        rgb, q = scan.preview_rgb(f), first_look(f).convertToFormat(QImage.Format.Format_Grayscale8)
        got[name] = (rgb.shape[:2], float(rgb[:250].mean()) > 2 * float(rgb[-250:].mean()), (q.height(), q.width()),
                     q.pixelColor(450, 100).red() > 150 > q.pixelColor(450, 1100).red(), mosaic._look(f).shape, scan._view(f)[0].shape)
    want = ((1200, 900), True, (1200, 900), True, (900, 1200), (180, 240))
    check('preview of a camera held upright stands upright, on the import page and under the brush; the searches see it as the sensor lay',
          all(v == want for v in got.values()), got)


def _test_look(check, tmp):
    """What is shown of a RAW file and painted on: the JPEG inside when it will do, the readings when it will not, never nothing"""
    from astrostudio import raw
    from astrostudio.gui.landbrush import first_look
    rng = np.random.default_rng(6)

    def jpg(w, h, mode=3):
        return cv2.imencode('.jpg', rng.integers(0, 255, (h, w, 3)[:mode], np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 70])[1].tobytes()

    def file(name, *parts):
        f = tmp / name
        f.write_bytes(b'II*\0' + bytes(200) + bytes(64).join(parts) + bytes(300))
        return f
    grey = jpg(1500, 1000, 2)                                # a PowerShot G3 keeps its readings as a JPEG of one channel
    f = file('g3.crw', grey, jpg(480, 320))
    got = cv2.imdecode(np.frombuffer(camera.embedded_jpeg(f), np.uint8), cv2.IMREAD_UNCHANGED)
    check('preview in a RAW file: not the readings an old PowerShot keeps as a JPEG of one channel', got.shape == (320, 480, 3), got.shape)
    old = raw.shape, raw._developed, raw.facts
    sensor = np.full((1000, 1500, 3), 900., np.float32), 4000, False
    want = {'large, same frame': (file('a.cr2', jpg(1536, 1024)), sensor, (1024, 1536), False),
            'too small': (file('b.cr2', jpg(640, 427)), sensor, (1000, 1500), True),
            'cut to another shape': (file('c.cr2', jpg(1600, 900)), sensor, (1000, 1500), True),
            'none inside': (file('d.cr2'), sensor, (1000, 1500), True),
            'pixels in a diamond': (file('e.raf', jpg(1280, 960)), (sensor[0], 4000, True), (960, 1280), False),
            'small, and readings LibRaw cannot unpack': (file('f.cr2', jpg(640, 427)), None, (427, 640), False)}
    told = {}
    try:
        raw.shape = lambda _f: (2000, 3000)
        raw.facts = lambda _f, _n=3: (np.eye(3, dtype=np.float32), np.ones(3, np.float32), 4095, np.ones(3, np.float32))
        for name, (f, gives, size, made) in want.items():
            def developed(_f, gives=gives):
                if gives is None:
                    raise ValueError('no')
                return gives
            raw._developed = developed
            a = raw.look(f)
            q = first_look(f)
            told[name] = a is not None and (a[0].shape[:2], a[1], (q.height(), q.width())) == (size, made, size)
        nothing = file('g.cr2')
        raw._developed = lambda _f: (_ for _ in ()).throw(ValueError('no'))
        told['nothing at all'] = raw.look(nothing) is None and first_look(nothing) is None and raw.look(tmp / 'gone.cr2') is None
        raw._developed = lambda _f: (np.stack([np.full((8, 8), v, np.float32) for v in (1000, 500, 250, 500)], 2), 1000, False)
        raw.facts = lambda _f, n=3: (np.float32([[1, 0, 0, 0], [0, .5, 0, .5], [0, 0, 1, 0]])[:, :n], np.float32([0, 1, 0, 0])[:n], 1000, np.float32([1, 2, 4, 2])[:n])
        a = raw.picture(nothing)[0, 0]
        told['four colours, no white balance in the file: that of daylight'] = int(a.max()) - int(a.min()) <= 1 and a.min() > 200
    finally:
        raw.shape, raw._developed, raw.facts = old
    check('the picture of a RAW file: the JPEG inside or the readings, as each file needs it', all(told.values()), str(told))


def _test_any_lens(check):
    """A camera whose pixels nobody knows: every angle of view is found, not only those near one of the few that are tried"""
    from astrostudio import stages_milkyway as SM
    cat, index = widesolve.build_index()
    # stars of the catalogue as such a camera sees them, one point in five is a lamp
    rng = np.random.default_rng(4)
    z = np.array([0., -np.cos(np.radians(29)), -np.sin(np.radians(29))])                       # the heart of the Milky Way
    x = np.cross([.3, .2, 1], z) / np.linalg.norm(np.cross([.3, .2, 1], z))
    R = np.stack([x, np.cross(z, x), z], 1)
    w, h, got = 1532, 2040, []
    for f in (.52 * w, .9385 * w, 1.7 * w):
        v = cat[0] @ R
        on = v[:, 2] > .2
        xy = widesolve.vec2pix(v[on], w, h, f, .02)
        keep = (xy > 5).all(1) & (xy < [w - 5, h - 5]).all(1)
        xy = xy[keep][np.argsort(cat[1][on][keep])][:120] + rng.normal(0, .2, (min(120, int(keep.sum())), 2))
        xy = np.insert(xy, np.arange(0, len(xy), 4), rng.random((len(range(0, len(xy), 4)), 2)) * [w, h], 0)
        for off in (1 / 1.095, 1.095):                       # the most a lens can lie beside the nearest try
            s = widesolve.solve_loose(xy, w, h, f * off, cat, index)
            got.append((s['stars'], round(s['f'] / f, 4), round(float(np.degrees(np.arccos(np.clip(np.dot(np.array(s['R'])[:, 2], R[:, 2]), -1, 1)))), 3)))
    check('a lens 9.5 % off the try is located all the same, wide to long', all(n >= SM.ENOUGH and abs(q - 1) < .003 and a < .05 for n, q, a in got), got)
    s = [widesolve.solve_loose(rng.random((150, 2)) * [w, h], w, h, t * w, cat, index) for t in (.52, .9, 1.55)]
    check('points that are no stars are not taken for a place in the sky', all(q is None or q['stars'] < SM.ENOUGH / 2 for q in s), [q and q['stars'] for q in s])
    # the stack of the phone that was lost between two tries
    real = json.loads((Path(__file__).parent / 'x9_stars.json').read_text(encoding='utf-8'))
    xy, by, old = np.array(real['xy']), [], (SM.detect, SM.solve_frame, SM.solve_loose)
    SM.detect = lambda *_: np.c_[xy, np.ones(len(xy))]
    SM.solve_frame = lambda *a: (by.append('frame'), old[1](*a, (-1, 1), 16, 150))[1]          # few tries: quicker, and it is in vain anyway
    SM.solve_loose = lambda *a: (by.append('loose'), old[2](*a))[1]
    half, meta = np.zeros((real['h'], real['w']), np.float32), {'focal': 7.73}
    try:
        s = SM.solve_wide(half, meta, lambda *_: None, lambda *_: None, None, True)[0]
        check('phone stack, pixel size unknown: located', s and s['stars'] > 80 and abs(s['f'] / real['f'] - 1) < .002 and by[-1] == 'loose', (s and s['stars'], len(by)))
        by.clear()
        SM.solve_frame = lambda *a: (by.append('frame'), old[1](*a))[1]
        a, b = (SM.solve_wide(half, {**meta, 'pixelsize': 2.69}, lambda *_: None, lambda *_: None, None, q)[0] for q in (False, True))
        check('pixel size known: found at the first try, the same to the last bit with and without the wider search',
              by == ['frame', 'frame'] and {**a, 'seconds': 0} == {**b, 'seconds': 0}, by)
    finally:
        SM.detect, SM.solve_frame, SM.solve_loose = old


def run(check):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        tmp = Path(d)
        _test_embedded_jpeg(check, tmp)
        _test_look(check, tmp)
        _test_preview_upright(check, tmp)
        _test_scan_camera(check, tmp)
        _test_rebuild_land(check, tmp)
        _test_lamps(check, tmp)
        _test_fuji(check, tmp)
        _test_black(check, tmp)
        _test_open_align(check, tmp)
        _test_no_stars(check)
        _test_any_lens(check)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    fails = []

    def _check(name, ok, note=''):
        print(f"{'PASS' if ok else 'FAIL'}  {name}  {note}", flush=True)
        if not ok:
            fails.append(name)
    run(_check)
    sys.exit(1 if fails else 0)
