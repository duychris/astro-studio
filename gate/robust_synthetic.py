"""Synthetic robustness checks for imageio Unicode paths, st_flatten_bg, st_combine, st_stack_dwarf and stackfile TIFF tags."""
import json
import re
import struct
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
from astropy.io import fits

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from astrostudio import colour, imageio, project, scan, stackfile, stages  # noqa: E402


def _write_f32_tif(p, a):
    h, w, _ = a.shape
    data = np.ascontiguousarray(a, np.float32).tobytes()
    ifd = 8 + len(data)
    ext = ifd + 2 + 11 * 12 + 4
    tags = [(256, 4, 1, w), (257, 4, 1, h), (258, 3, 3, ext), (259, 3, 1, 1), (262, 3, 1, 2), (273, 4, 1, 8),
            (277, 3, 1, 3), (278, 4, 1, h), (279, 4, 1, len(data)), (284, 3, 1, 1), (339, 3, 3, ext + 6)]
    Path(p).write_bytes(b'II*\0' + struct.pack('<I', ifd) + data + struct.pack('<H', len(tags))
                        + b''.join(struct.pack('<HHII', *t) for t in tags) + struct.pack('<I6H', 0, 32, 32, 32, 3, 3, 3))


def _ifd_tags(path):
    data = Path(path).read_bytes()
    end = '<' if data[:2] == b'II' else '>'
    off = struct.unpack_from(end + 'I', data, 4)[0]
    n = struct.unpack_from(end + 'H', data, off)[0]
    return [struct.unpack_from(end + 'H', data, off + 2 + 12 * i)[0] for i in range(n)]


def _test_imageio(check, tmp):
    rng = np.random.default_rng(1)
    u16 = rng.integers(0, 65536, (48, 64, 3), dtype=np.uint16)
    u8 = rng.integers(0, 256, (48, 64, 3), dtype=np.uint8)
    f32 = rng.uniform(0.05, 0.95, (48, 64, 3)).astype(np.float32)

    # byte-for-byte identity with cv2.imwrite on ASCII paths
    same = {}
    for ext, img, params in (('.tif', u16, ()), ('.jpg', u8, [cv2.IMWRITE_JPEG_QUALITY, 95]), ('.png', u8, ())):
        a, b = tmp / f'cv{ext}', tmp / f'io{ext}'
        cv2.imwrite(str(a), img, list(params)) if params else cv2.imwrite(str(a), img)
        imageio.imwrite(b, img, params)
        same[ext] = a.read_bytes() == b.read_bytes()
    check('imageio: imwrite matches cv2.imwrite byte-for-byte (tif16, jpg95, png)', all(same.values()), str(same))

    # imread matches cv2.imread for 16-bit and 32-bit float TIFF
    f32_p = tmp / 'f32.tif'
    _write_f32_tif(f32_p, f32)
    ok_16 = np.array_equal(imageio.imread(tmp / 'cv.tif', cv2.IMREAD_UNCHANGED),
                           cv2.imread(str(tmp / 'cv.tif'), cv2.IMREAD_UNCHANGED))
    r_cv = cv2.imread(str(f32_p), cv2.IMREAD_UNCHANGED)
    r_io = imageio.imread(f32_p, cv2.IMREAD_UNCHANGED)
    ok_32 = r_io is not None and r_io.dtype == np.float32 and r_io.dtype == r_cv.dtype and np.array_equal(r_io, r_cv)
    check('imageio: imread matches cv2.imread on 16-bit and 32-bit float TIFF', ok_16 and ok_32,
          f'16={ok_16} 32={ok_32}')

    # error handling: imwrite raises OSError, imread returns None
    err_dir = err_ext = False
    try:
        imageio.imwrite(tmp / 'missing_dir' / 'x.png', u8)
    except OSError:
        err_dir = True
    try:
        imageio.imwrite(tmp / 'x.notanext', u8)
    except OSError:
        err_ext = True
    empty = tmp / 'empty.png'
    empty.write_bytes(b'')
    bad = tmp / 'bad.png'
    bad.write_bytes(b'not an image')
    none_ok = all(imageio.imread(p) is None for p in (tmp / 'no_such.png', empty, bad))
    check('imageio: imwrite raises OSError on failure, imread returns None', err_dir and err_ext and none_ok,
          f'dir={err_dir} ext={err_ext} none={none_ok}')

    # non-ASCII (Vietnamese) paths: write/read TIFF, JPG, PNG, scan.tiff_info, project._write_preview
    vn = tmp / 'Ảnh Đêm 1 — Thử nghiệm'
    vn.mkdir()
    rgb = u16[..., ::-1].astype(np.float32) / 65535.0
    t_vn, j_vn, p_vn, f_vn = vn / 'ảnh.tif', vn / 'ảnh.jpg', vn / 'ảnh.png', vn / 'ảnh32.tif'
    imageio.write_tif16(t_vn, rgb)
    imageio.write_jpg(j_vn, rgb, 95)
    imageio.imwrite(p_vn, u8)
    _write_f32_tif(f_vn, f32)
    got_t = imageio.read_tif16(t_vn)
    got_any, bits_any = imageio.read_tiff_any(f_vn)
    got_p = imageio.imread(p_vn, cv2.IMREAD_UNCHANGED)
    info = scan.tiff_info(t_vn)
    project._write_preview(vn, {'image': str(t_vn)}, lambda *_: None)
    prev_ok = (vn / 'preview.jpg').exists() and imageio.imread(vn / 'preview.jpg') is not None
    vn_ok = (np.array_equal(imageio.to_u16(got_t), imageio.to_u16(rgb)) and bits_any == 32
             and np.allclose(got_any, f32, atol=1e-6) and np.array_equal(got_p, u8)
             and j_vn.exists() and imageio.imread(j_vn) is not None
             and info is not None and (info['width'], info['height'], info['bits']) == (64, 48, 16) and prev_ok)
    check('imageio: Vietnamese paths work for read/write, scan.tiff_info and preview', vn_ok)

    # a night landscape: the hills keep their dim light in the preview of the denoise and sharpen steps too
    from astropy.io import fits
    step = tmp / '04_sharpen'
    step.mkdir()
    lin = np.full((3, 120, 160), .0120, np.float32) + np.random.default_rng(5).normal(0, .0008, (3, 120, 160)).astype(np.float32)
    lin[:, :40] = np.linspace(.0024, .0040, 40, dtype=np.float32)[None, :, None]            # FITS rows run upwards: the land
    fits.writeto(step / 'sharp.fits', lin)
    land = {}
    for scene in (False, True):
        project._write_preview(step, {'linear': str(step / 'sharp.fits')}, lambda *_: None, scene=scene)
        land[scene] = float((imageio.imread(step / 'preview.jpg')[-36:-4].max(2) > 3).mean())
    check('preview: the land of a night landscape is not cut to black after the split', land[True] > .8 > land[False], str(land))


def _test_flatten_bg(check, tmp):
    work = tmp / 'Thư mục nền'
    work.mkdir()
    H, W = 384, 480
    rng = np.random.default_rng(2)
    grad = np.linspace(0.04, 0.12, H, dtype=np.float32)[:, None, None]
    img = np.broadcast_to(grad, (H, W, 3)).copy() + rng.normal(0, 1e-4, (H, W, 3)).astype(np.float32)
    img[:2, :] = 0
    img[-2:, :] = 0
    img[:, :2] = 0
    img[:, -2:] = 0
    src = work / 'grad.fits'
    imageio.write_fits_rgb(src, img)
    ctx = stages.Context(root=work, work=work, tools={}, siril=None, log=lambda *_: None)
    out = stages.st_flatten_bg(ctx, {'degree': 2}, {'linear': str(src), 'starless': str(src)})
    res = imageio.load_fits_rgb(out['linear'])
    top = float(np.median(res[20:60, 20:-20]))
    bot = float(np.median(res[-60:-20, 20:-20]))
    check('flatten_bg: vertical gradient with zero border is flattened, not doubled',
          abs(bot - top) < 0.005 and (work / 'removed_model.png').exists() and (work / 'sky_tiles.png').exists(),
          f'top={top:.4f} bot={bot:.4f}')


def _test_combine(check, tmp):
    base = tmp / 'Ghép ảnh'
    base.mkdir()

    def mk(name, arr, cnt=10):
        p = base / name
        fits.writeto(p, arr.astype(np.float32), fits.Header({'STACKCNT': cnt}), overwrite=True)
        return str(p)

    # 1. non-overlapping stacks -> RuntimeError
    a = np.zeros((3, 64, 64), np.float32)
    a[:, :, :24] = 0.1
    b = np.zeros((3, 64, 64), np.float32)
    b[:, :, 40:] = 0.1
    fa, fb = mk('left.fits', a), mk('right.fits', b)
    w1 = base / 'no_ov'
    w1.mkdir()
    ctx = stages.Context(root=base, work=w1, tools={}, siril=None, log=lambda *_: None)
    rt_err = False
    try:
        stages.st_combine(ctx, {'fwhm': [2.0, 2.0]}, {'stacks': [fa, fb], 'stacks_aligned': True})
    except RuntimeError:
        rt_err = True
    except Exception:  # noqa: BLE001
        rt_err = False
    check('combine: non-overlapping stacks raise RuntimeError', rt_err)

    # 2. zero MAD (constant stack) and zero FWHM -> no NaN/Inf/ZeroDivisionError
    rng = np.random.default_rng(3)
    c1 = np.full((3, 64, 64), 0.10, np.float32)
    c2 = (0.12 + rng.normal(0, 1e-3, (3, 64, 64))).astype(np.float32)
    c3 = np.full((3, 64, 64), 0.15, np.float32)
    fc1, fc2, fc3 = mk('c1.fits', c1, 10), mk('c2.fits', c2, 20), mk('c3.fits', c3, 10)
    w2 = base / 'const_fw0'
    w2.mkdir()
    ctx2 = stages.Context(root=base, work=w2, tools={}, siril=None, log=lambda *_: None)
    r1 = stages.st_combine(ctx2, {'fwhm': [0.0, 2.0]}, {'stacks': [fc1, fc2], 'stacks_aligned': True})
    o1 = fits.getdata(r1['linear'])
    w3 = base / 'both_const'
    w3.mkdir()
    ctx3 = stages.Context(root=base, work=w3, tools={}, siril=None, log=lambda *_: None)
    r2 = stages.st_combine(ctx3, {'fwhm': [2.0, 2.0]}, {'stacks': [fc1, fc3], 'stacks_aligned': True})
    o2 = fits.getdata(r2['linear'])
    check('combine: zero MAD and zero FWHM produce finite result',
          np.isfinite(o1).all() and abs(float(np.median(o1)) - 0.12) < 0.01
          and np.isfinite(o2).all() and abs(float(np.median(o2)) - 0.10) < 0.01
          and (w2 / 'coverage.png').exists(),
          f'med1={float(np.median(o1)):.4f} med2={float(np.median(o2)):.4f}')

    # 3. crop loop terminates cleanly when coverage cannot be met, and tiny valid area raises RuntimeError
    w4 = base / 'cov_hi'
    w4.mkdir()
    ctx4 = stages.Context(root=base, work=w4, tools={}, siril=None, log=lambda *_: None)
    r4 = stages.st_combine(ctx4, {'fwhm': [2.0], 'coverage': 1.1}, {'stacks': [fc2], 'stacks_aligned': True})
    o4 = fits.getdata(r4['linear'])
    tiny = np.zeros((3, 64, 64), np.float32)
    tiny[:, 30:34, 30:34] = 0.1
    ft = mk('tiny.fits', tiny, 5)
    w5 = base / 'tiny'
    w5.mkdir()
    ctx5 = stages.Context(root=base, work=w5, tools={}, siril=None, log=lambda *_: None)
    tiny_rt = False
    try:
        stages.st_combine(ctx5, {'fwhm': [2.0]}, {'stacks': [ft], 'stacks_aligned': True})
    except RuntimeError:
        tiny_rt = True
    except Exception:  # noqa: BLE001
        tiny_rt = False
    check('combine: crop loop stops cleanly and zero weight raises RuntimeError',
          o4.ndim == 3 and o4.shape[1] >= 2 and o4.shape[2] >= 2 and tiny_rt,
          f'shape={o4.shape} tiny_rt={tiny_rt}')


def _test_stack_dwarf(check, tmp):
    sess = tmp / 'DWARF_RAW_TELE_M31_EXP_15_GAIN_60_2026'
    sess.mkdir()
    (sess / 'shotsInfo.json').write_text(json.dumps({
        'target': 'M31', 'ir': 'Astro', 'exp': 15, 'gain': 60, 'RA': 0.71, 'DEC': 41.27, 'minTemp': 25, 'maxTemp': 25,
    }), encoding='utf-8')
    for k in (1, 2):
        fits.writeto(sess / f'M31_{k:04d}_25C.fits', np.full((8, 8), 500, np.uint16), overwrite=True)

    def mk_calib(name, dark=True, flat=True, bias=True):
        c = tmp / name
        if dark:
            (c / 'dark' / 'cam_0').mkdir(parents=True)
            fits.writeto(c / 'dark' / 'cam_0' / 'dark_exp_15_gain_60_bin_1_25C_stack_10.fits',
                         np.full((8, 8), 120, np.uint16), overwrite=True)
        if flat:
            (c / 'flat' / 'cam_0').mkdir(parents=True)
            fits.writeto(c / 'flat' / 'cam_0' / 'flat_gain_2_bin_1_ir_1.fits',
                         np.full((8, 8), 20000, np.uint16), overwrite=True)
        if bias:
            (c / 'bias' / 'cam_0').mkdir(parents=True)
            fits.writeto(c / 'bias' / 'cam_0' / 'bias_gain_2_bin_1.fits',
                         np.full((8, 8), 100, np.uint16), overwrite=True)
        return c

    class FakeSiril:
        def __init__(self):
            self.cmds = []

        def run(self, work, cmds, **_):
            work = Path(work)
            self.cmds.extend(cmds)
            for cmd in cmds:
                if cmd.startswith('calibrate light'):
                    for f in sorted(work.glob('light_*.fits')):
                        fits.writeto(work / ('pp_' + f.name), np.ones((3, 8, 8), np.float32) * 0.1, overwrite=True)
                elif cmd.startswith('register pp_light -2pass'):
                    (work / 'pp_light_.seq').write_text("S 'pp_light_' 1 2 2 0 0 0\n", encoding='utf-8')
                elif cmd.startswith('stack r_pp_light'):
                    m = re.search(r'-out=(\S+)', cmd)
                    fits.writeto(work / (m.group(1) + '.fits'), np.ones((3, 8, 8), np.float32) * 0.1, overwrite=True)

    def run_case(tag, params):
        w = tmp / f'dw_{tag}'
        w.mkdir()
        s, logs = FakeSiril(), []
        ctx = stages.Context(root=tmp, work=w, tools={}, siril=s, log=logs.append)
        out = stages.st_stack_dwarf(ctx, {'sessions': [str(sess)], 'prefetch_workers': 0, **params}, {})
        cals = [c for c in s.cmds if c.startswith('calibrate light')]
        return out, cals, logs, w

    # 1. full CALI_FRAME: Siril command matches the original string verbatim
    c_full = mk_calib('cali_full', True, True, True)
    _, cals_full, _, _ = run_case('full', {'calib_dir': str(c_full)})
    want_full = ('calibrate light -dark=../calib/dark_15s_g60_25C.fits -flat=../calib/master_flat_ir1.fits '
                 '-cc=dark 3 3 -cfa -equalize_cfa -debayer -prefix=pp_')
    want_bias = ('calibrate light -bias=../calib/bias.fits -flat=../calib/master_flat_ir1.fits '      # real Siril refuses -cc=dark here
                 '-cfa -equalize_cfa -debayer -prefix=pp_')
    check('stack_dwarf: full calibration keeps exact Siril command',
          cals_full and cals_full[0] == want_full and stages._dwarf_cal_cmd(None, 1, True, True) == want_bias,
          cals_full[0] if cals_full else '')

    # 2. no calib_dir key at all
    out_none, cals_none, logs_none, _ = run_case('none', {})
    check('stack_dwarf: runs without calib_dir (no dark/flat/bias)',
          bool(out_none['stacks']) and cals_none[0] == 'calibrate light -cfa -debayer -prefix=pp_'
          and any('!' in m for m in logs_none), cals_none[0])

    # 3. calib_dir missing flat for this filter
    c_noflat = mk_calib('cali_noflat', dark=True, flat=False, bias=True)
    out_nf, cals_nf, logs_nf, _ = run_case('noflat', {'calib_dir': str(c_noflat)})
    check('stack_dwarf: missing flat warns and continues with dark',
          bool(out_nf['stacks']) and '-flat=' not in cals_nf[0] and '-equalize_cfa' not in cals_nf[0]
          and '-dark=../calib/dark_15s_g60_25C.fits' in cals_nf[0] and any('flat' in m and '!' in m for m in logs_nf),
          cals_nf[0])

    # 4. calib_dir missing bias (both with dark+flat and with flat only)
    c_nobias = mk_calib('cali_nobias', dark=True, flat=True, bias=False)
    out_nb, cals_nb, logs_nb, w_nb = run_case('nobias', {'calib_dir': str(c_nobias)})
    c_flatonly = mk_calib('cali_flatonly', dark=False, flat=True, bias=False)
    out_fo, cals_fo, logs_fo, _ = run_case('flatonly', {'calib_dir': str(c_flatonly)})
    check('stack_dwarf: missing bias warns and continues with available masters',
          bool(out_nb['stacks']) and '-dark=../calib/dark_15s_g60_25C.fits' in cals_nb[0]
          and '-flat=../calib/master_flat_ir1.fits' in cals_nb[0]
          and int(fits.getdata(w_nb / 'calib' / 'master_flat_ir1.fits')[0, 0]) == 20000
          and any('bias' in m and '!' in m for m in logs_nb)
          and bool(out_fo['stacks']) and cals_fo[0] == 'calibrate light -flat=../calib/master_flat_ir1.fits -cfa -equalize_cfa -debayer -prefix=pp_'
          and any('bias' in m and '!' in m for m in logs_fo),
          f'{cals_nb[0]} | {cals_fo[0]}')


def _test_stackfile_tiff_mark(check, tmp):
    rng = np.random.default_rng(4)
    u16 = rng.integers(0, 65536, (40, 50, 3), dtype=np.uint16)
    ok, buf = cv2.imencode('.tif', u16)
    raw = buf.tobytes()
    plain, marked, other, replaced = (tmp / f'{n}.tif' for n in ('plain', 'marked', 'other', 'replaced'))
    plain.write_bytes(raw)
    marked.write_bytes(imageio.set_tiff_software(raw))
    other_buf = imageio.set_tiff_software(raw, 'OtherApp')
    other.write_bytes(other_buf)
    replaced.write_bytes(imageio.set_tiff_software(other_buf))

    t_plain, t_mark, t_rep = _ifd_tags(plain), _ifd_tags(marked), _ifd_tags(replaced)
    pix_same = (np.array_equal(cv2.imdecode(np.fromfile(str(marked), np.uint8), cv2.IMREAD_UNCHANGED), u16)
                and np.array_equal(cv2.imdecode(np.fromfile(str(replaced), np.uint8), cv2.IMREAD_UNCHANGED), u16))
    tags_ok = (t_mark == sorted(t_mark) and len(t_mark) == len(set(t_mark)) and 305 in t_mark and 34675 not in t_mark
               and (set(t_plain) - {305}) <= set(t_mark)
               and t_rep == sorted(t_rep) and t_rep.count(305) == 1 and 34675 not in t_rep)
    prof_ok = (not imageio.has_profile(plain) and not imageio.has_profile(other)
               and imageio.has_profile(marked) and imageio.has_profile(replaced))
    check('tiff software mark: sorted IFD, pixels unchanged, replaces existing 305, no ICC',
          ok and pix_same and tags_ok and prof_ok, f'pix={pix_same} tags={tags_ok} prof={prof_ok}')

    # end-to-end stackfile.export with _real_colours True vs False
    g = rng.uniform(0.02, 0.7, (40, 50, 3)).astype(np.float32)
    made = tmp / 'made.fits'
    imageio.write_fits_rgb(made, g)
    pl = [{'stage': 'combine', 'params': {}}, {'stage': 'mw_split', 'params': {}}]
    results = {}
    for flag in (True, False):
        pr = project.Project.create(tmp / f'proj_{flag}', f'P_{flag}', pl)
        sky = pr.root / 'sky.json'
        sky.write_text(json.dumps({'colour': flag}), encoding='utf-8')
        sid = pr.stage_id(1)
        pr.data['state'][sid] = {'status': 'done', 'key': pr.keys()[1],
                                 'art': {'linear': str(made), 'sky_info': str(sky)}}
        files = stackfile.export(pr, keep_free=0)
        tif = next(f for f in files if f.endswith('_16bit.tif'))
        fts = next(f for f in files if f.endswith('_32bit.fits'))
        results[flag] = (tif, fts)

    tif_t, fts_t = results[True]
    tif_f, fts_f = results[False]
    work = tmp / 'reopen'
    work.mkdir()
    ctx = stages.Context(root=tmp, work=work, tools={}, siril=None, log=lambda *_: None)
    meta = stages.st_load(ctx, {'linear': tif_t}, {})['meta']
    exp_ok = (imageio.has_profile(tif_t) and 34675 not in _ifd_tags(tif_t)
              and imageio.has_profile(fts_t)
              and not imageio.has_profile(tif_f) and not imageio.has_profile(fts_f)
              and np.array_equal(imageio.imread(tif_t, cv2.IMREAD_UNCHANGED), imageio.to_u16(g)[..., ::-1])
              and meta.get('colour_done') is True and colour.find(True, meta, '') is None)
    check('stackfile: real-colour TIFF carries Software mark and avoids double colour matrix', exp_ok)


def run(check):
    with tempfile.TemporaryDirectory(prefix='gate_robust_') as d:
        tmp = Path(d)
        _test_imageio(check, tmp)
        _test_flatten_bg(check, tmp)
        _test_combine(check, tmp)
        _test_stack_dwarf(check, tmp)
        _test_stackfile_tiff_mark(check, tmp)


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
