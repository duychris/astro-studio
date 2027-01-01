"""Pipeline stages. Each stage: fn(ctx, params, art) -> dict of new/changed artifacts.

Artifacts: 'stacks' (list of FITS), 'linear' (FITS), 'starless' (FITS), 'image' (16-bit TIFF),
'meta' (dict: ra/dec in degrees, focal, pixelsize, sensor, spcc_filter, filter), 'outputs' (list)."""
import glob
import json
import os
import re
import shutil
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import cv2
from astropy.io import fits

from . import areas, components, finishing, plaque, post, skyplates, tools
from .imageio import imwrite, load_fits_rgb, read_tif16, to_u16, write_tif16, write_jpg

REGISTRY = {}
FILE_KEYS = ('linear', 'starless', 'image', 'sky_mask', 'pano', 'trail', 'light', 'when', 'noise',
             'timelapse_meta', 'timelapse_schedule', 'video')
LIST_KEYS = ('stacks', 'outputs')


def stage(name, version=1, own=None):
    """own: version for steps with `method: own`, where only those changed; older projects keep what they have"""
    def deco(fn):
        fn.version = version
        fn.own = own
        fn.stage_name = name
        REGISTRY[name] = fn
        return fn
    return deco


def artifact_files(art):
    out = [art[k] for k in FILE_KEYS if art.get(k)]
    for k in LIST_KEYS:
        out += list(art.get(k) or [])
    return out


@dataclass
class Context:
    root: Path
    work: Path
    tools: dict
    log: object


def _need(art, key, stage_name):
    if not art.get(key):
        raise RuntimeError(f'{stage_name} needs "{key}" from an earlier stage')
    return art[key]


def _link_or_copy(src, dst):
    dst = Path(dst)
    if dst.exists():
        dst.unlink()
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def _long(p):
    """Windows long-path form, so deep project folders do not hit the 260-character limit."""
    s = os.path.abspath(str(p))
    return '\\\\?\\' + s if os.name == 'nt' and len(s) > 240 and not s.startswith('\\\\') else s


def _copy_retry(src, dst, log, tries=8):
    """Copy from a NAS share that may drop: retry with back-off, skip when already complete."""
    if Path(dst).exists() and Path(dst).stat().st_size == Path(src).stat().st_size:
        return
    tmp = Path(str(dst) + '.part')                      # never leave a truncated file under the final name
    for r in range(1, tries + 1):
        try:
            shutil.copyfile(_long(src), _long(tmp))
            os.replace(_long(tmp), _long(dst))
            return
        except OSError as e:
            log(f'   copy retry {r} for {Path(src).name}: {e}')
            time.sleep(5 * r)
    raise OSError(f'cannot copy {src} after {tries} tries')


# ---------------------------------------------------------------- input
def _open_single(ctx, src, orient=None):
    """One image opened with 'Mở ảnh' that is not FITS -> 32-bit FITS in the stage folder; the source is only read.
    Camera RAW: opened and debayered by frames.py (no calibration frames). TIFF: read as is, as linear data."""
    from .camera import RAW_EXT
    from .imageio import TIFF_EXT, read_tiff_any, write_fits_rgb
    ext = src.suffix.lower()
    if ext in RAW_EXT:
        from . import frames
        a, h = frames.load(frames.open_raw([src], ctx.work, 'cfa', colour=True)[0])
        out = ctx.work / 'op_cfa.fits'
        frames.save(out, a, h, whole=False)
        (ctx.work / 'cfa_00001.fits').unlink()
        ctx.log(f'   RAW {src.name}: opened without calibration frames')
        from .camera import upright_fits
        upright_fits(out, orient, ctx.log)
        return str(out)
    if ext in TIFF_EXT:
        rgb, bits = read_tiff_any(src)
        out = ctx.work / 'opened.fits'
        write_fits_rgb(out, rgb)
        ctx.log(f'   TIFF {src.name}: {bits}-bit, used as linear data')
        return str(out)
    raise ValueError(f'{src.name}: chỉ mở được FITS, TIFF hoặc RAW máy ảnh')


def _trim_edges(ctx, src):
    """A stack made elsewhere whose borders were covered by fewer frames: they are far noisier than the rest and come out as
    coloured froth. -> the file without them, or src when all of it is equally good. The place in the sky moves along."""
    from .stages_milkyway import stack_edges
    a = load_fits_rgb(src)
    t, b, l, r = stack_edges(a, .08)
    t, b, l, r = (v if v > 8 else 0 for v in (t, b, l, r))           # a few pixels: left to the steps that know empty borders
    if not (t or b or l or r):
        return src
    H, W = a.shape[:2]
    out = _write_like(ctx, 'trim', a[t:H - b, l:W - r], src)
    with fits.open(out, mode='update') as f:
        h = f[0].header
        if 'CRPIX1' in h and 'CRPIX2' in h:
            h['CRPIX1'] -= l
            h['CRPIX2'] -= b                                         # rows are counted from below
    ctx.log(f'   cắt viền ít ảnh chồng: trên {t}, dưới {b}, trái {l}, phải {r} điểm ảnh')
    return out


@stage('load', version=2)
def st_load(ctx, p, art):
    """Start from existing files: linear / starless FITS, batch stacks or a stretched TIFF."""
    out = {}
    for k in ('linear', 'starless', 'image'):
        if p.get(k):
            f = Path(p[k])
            if not f.is_absolute():
                f = ctx.root / f
            if not f.exists():
                raise FileNotFoundError(f)
            out[k] = str(f)
    from .imageio import has_profile
    done = {'colour_done': True} if out.get('linear') and has_profile(out['linear']) else {}
    if out.get('linear') and Path(out['linear']).suffix.lower() not in ('.fit', '.fits', '.fts'):
        out['linear'] = _open_single(ctx, Path(out['linear']), p.get('orient'))
    from .imageio import fits_int32_to_float
    for k in ('linear', 'starless'):
        if out.get(k) and fits_int32_to_float(out[k], ctx.work / f'{k}_float.fits'):
            ctx.log(f'   {Path(out[k]).name}: 32-bit integer FITS, converted to float')
            out[k] = str(ctx.work / f'{k}_float.fits')
    if p.get('trim') and out.get('linear') and not out.get('starless'):
        out['linear'] = _trim_edges(ctx, out['linear'])
    if p.get('stacks'):
        files = []
        for g in p['stacks']:
            files += sorted(glob.glob(g if os.path.isabs(g) else str(ctx.root / g)))
        if not files:
            raise FileNotFoundError(f'no stacks match {p["stacks"]}')
        for i, f in enumerate(files):
            if fits_int32_to_float(f, ctx.work / f'stack_float_{i + 1:02d}.fits'):
                ctx.log(f'   {Path(f).name}: 32-bit integer FITS, converted to float')
                files[i] = str(ctx.work / f'stack_float_{i + 1:02d}.fits')
        out['stacks'] = files
        out['stacks_aligned'] = bool(p.get('aligned', False))
    hdr = {}
    if out.get('linear'):
        # camera facts from the stack's FITS header (kept when camera RAW files are stacked)
        try:
            from astropy.io import fits
            h = fits.getheader(out['linear'])
            for key, name in (('XPIXSZ', 'pixelsize'), ('FOCALLEN', 'focal'), ('INSTRUME', 'camera')):
                if h.get(key):
                    hdr[name] = float(h[key]) if name != 'camera' else str(h[key]).strip()
        except Exception as e:  # noqa: BLE001
            ctx.log(f'   ! could not read FITS header: {e}')
    out['meta'] = {**hdr, **done, **art.get('meta', {}), **p.get('meta', {})}
    if hdr:
        ctx.log('   header: ' + ', '.join(f'{k} {v}' for k, v in hdr.items()))
    ctx.log(f'   loaded {", ".join(k for k in out if k != "meta")}')
    return out


# ---------------------------------------------------------------- Dwarf stacking
DWARF_FILTER_FLAT = {'astro': 1, 'duo': 2, 'dual': 2, 'vis': 0}
DWARF_SPCC_FILTER = {'astro': 'Dwarf Mini Astro'}


def _dwarf_session(folder, include_failed):
    folder = Path(folder)
    info = json.loads((folder / 'shotsInfo.json').read_text(encoding='utf-8'))
    tgt = re.escape(info['target'])
    pat = re.compile(rf'^({"failed_" if include_failed else "(?!)"})?{tgt}_.*\.fits$')
    files = sorted((f for f in folder.iterdir() if pat.match(f.name)), key=lambda f: f.name.replace('failed_', ''))
    return info, files


def _frame_temp(f, info):
    m = re.search(r'_(\d+)C\.fits$', f.name)
    if m:
        return int(m.group(1))
    return (int(info.get('minTemp', 30)) + int(info.get('maxTemp', 30))) // 2


def _dark_list(calib):
    out = []
    for f in sorted(Path(calib, 'dark', 'cam_0').glob('dark_exp_*.fits')):
        m = re.match(r'dark_exp_([\d.]+)_gain_(\d+)_bin_1_(\d+)C_stack_(\d+)', f.name)
        if m:
            out.append({'file': f, 'exp': float(m.group(1)), 'gain': int(m.group(2)), 'temp': int(m.group(3)),
                        'n': int(m.group(4))})
    return out


def _chunk(files, size):
    n = max(1, -(-len(files) // size))
    per = -(-len(files) // n)
    return [files[i * per:(i + 1) * per] for i in range(n) if files[i * per:(i + 1) * per]]


def _dwarf_masters(cdir, dk, ir, has_bias=True, has_flat=True):
    """What frames.calibrate() takes off a Dwarf batch; masters that are missing are left out"""
    return {'dark': cdir / dk if dk else None, 'bias': cdir / 'bias.fits' if has_bias and not dk else None,
            'flat': cdir / f'master_flat_ir{ir}.fits' if has_flat else None}


@stage('stack_dwarf', version=5)
def st_stack_dwarf(ctx, p, art):
    """Calibrate + register every frame onto ONE shared reference + stack per batch.
    Darks are matched per frame by exposure, gain and nearest temperature; flats by filter."""
    calib = Path(p['calib_dir']) if p.get('calib_dir') else None
    if calib is not None and not calib.is_dir():
        ctx.log(f'   ! không thấy thư mục hiệu chuẩn {calib}: chạy không dùng dark, flat, bias')
        calib = None
    elif calib is None:
        ctx.log('   ! không có thư mục hiệu chuẩn (CALI_FRAME): chạy không dùng dark, flat, bias')
    include_failed = p.get('include_failed', True)
    size = int(p.get('batch_size', 160))
    max_frames = int(p.get('max_frames', 0))           # >0 only for quick tests
    filt = p.get('stack_filter', '-filter-wfwhm=90% -filter-round=90%')
    ref_filter = str(p.get('ref_filter', 'Astro')).lower()   # reference + first batches from this filter
    is_ref = lambda name: ref_filter in str(name).lower()
    cdir = ctx.work / 'calib'
    cdir.mkdir(exist_ok=True)
    bias = calib / 'bias' / 'cam_0' / 'bias_gain_2_bin_1.fits' if calib else None
    has_bias = bool(bias and bias.exists())
    if calib is not None and not has_bias:
        ctx.log('   ! thiếu ảnh bias trong CALI_FRAME: bỏ qua bias')
    darks = _dark_list(calib) if calib else []

    groups = {}          # (dark name, flat ir, filter) -> files
    dsrc = {}            # short dark name -> source file
    meta = {}
    for folder in p['sessions']:
        info, files = _dwarf_session(folder, include_failed)
        if max_frames:
            files = files[:max_frames]
        fname = str(info.get('ir', 'Astro'))
        ir = next((v for k, v in DWARF_FILTER_FLAT.items() if k in fname.lower()), 0)
        exp, gain = float(info['exp']), int(info['gain'])
        cands = [d for d in darks if abs(d['exp'] - exp) < 1e-3 and d['gain'] == gain]
        if not cands and calib is not None:
            ctx.log(f'   ! no master dark for {exp:g}s gain {gain}: '
                    f'{"bias only" if has_bias else "no dark or bias"} for {Path(folder).name}')
        for f in files:
            if cands:
                t = _frame_temp(f, info)
                d = min(cands, key=lambda d: (abs(d['temp'] - t), -d['n']))
                dk = f"dark_{d['exp']:g}s_g{d['gain']}_{d['temp']}C.fits"
                dsrc[dk] = d['file']
            else:
                dk = None
            groups.setdefault((dk, ir, fname), []).append(f)
        if not meta or (is_ref(fname) and not is_ref(meta.get('filter'))):
            meta = {'ra': float(info['RA']) * 15.0, 'dec': float(info['DEC']), 'focal': 150.0, 'pixelsize': 2.0,
                    'sensor': 'Sony IMX678', 'target': info.get('target'), 'filter': fname,
                    'spcc_filter': next((v for k, v in DWARF_SPCC_FILTER.items() if k in fname.lower()), None)}
    if not groups:
        raise RuntimeError('no frames found')

    # calibration masters into the stage folder (the source may be a slow share)
    flats_ok = set()
    warned_flat = set()
    for (dk, ir, _), _f in groups.items():
        if dk and not (cdir / dk).exists():
            _copy_retry(dsrc[dk], cdir / dk, ctx.log)
        mf = cdir / f'master_flat_ir{ir}.fits'
        if mf.exists():
            flats_ok.add(ir)
        elif calib is not None:
            fsrc = calib / 'flat' / 'cam_0' / f'flat_gain_2_bin_1_ir_{ir}.fits'
            if fsrc.exists():
                if has_bias:
                    flat = fits.getdata(fsrc).astype(np.int32)
                    b = fits.getdata(bias).astype(np.int32)
                    fits.writeto(mf, np.clip(flat - b, 0, 65535).astype(np.uint16), overwrite=True)
                    ctx.log(f'   master flat ir_{ir} = flat - bias')
                else:
                    _copy_retry(fsrc, mf, ctx.log)
                    ctx.log(f'   ! thiếu ảnh bias: dùng flat ir_{ir} chưa trừ bias')
                flats_ok.add(ir)
            elif ir not in warned_flat:
                ctx.log(f'   ! thiếu ảnh flat ir_{ir}: bỏ qua flat cho bộ lọc này')
                warned_flat.add(ir)
    if has_bias and not (cdir / 'bias.fits').exists():
        _copy_retry(bias, cdir / 'bias.fits', ctx.log)

    def masters(dk, ir):
        return _dwarf_masters(cdir, dk, ir, has_bias, ir in flats_ok)

    # raws fetched for the reference pick are kept and reused by their batch (slow NAS: never fetch twice)
    rawc = ctx.work / 'rawcache'
    rawc.mkdir(exist_ok=True)

    def fetch(src, dst, keep=True):
        c = rawc / re.sub(r'[^\w.-]', '_', Path(src).name)
        if c.exists() and c.stat().st_size != Path(src).stat().st_size:
            c.unlink()                                  # truncated leftover from an interrupted run
        if not c.exists() and keep:
            _copy_retry(src, c, ctx.log)
        if c.exists():
            _link_or_copy(c, dst)
        else:
            _copy_retry(src, dst, ctx.log)

    def drop(src):
        (rawc / re.sub(r'[^\w.-]', '_', Path(src).name)).unlink(missing_ok=True)

    plan = []
    for (dk, ir, fname), files in sorted(groups.items(), key=lambda kv: (not is_ref(kv[0][2]), -len(kv[1]))):
        tag = re.sub(r'[^A-Za-z]', '', fname)[:5] or 'F'
        dshort = dk[5:-5] if dk else ('bias' if has_bias else 'raw')
        for j, c in enumerate(_chunk(files, size), 1):     # names depend only on the group, so adding sessions keeps them
            plan.append({'name': f'{tag}{ir}_{dshort}_{j:02d}', 'files': c, 'dark': dk, 'ir': ir, 'filter': fname})
    for b in plan:
        fl = f'ir_{b["ir"]}' if b['ir'] in flats_ok else 'none'
        ctx.log(f"   plan {b['name']}: {len(b['files'])} frames, dark {b['dark']}, flat {fl}")

    # shared reference: best of up to 40 frames spread over the largest group
    ref = ctx.work / 'ref.fits'
    big = max(groups.items(), key=lambda kv: (is_ref(kv[0][2]), len(kv[1])))
    (dk, ir, _), files = big
    k = min(40, len(files))
    sample = [files[int(i * (len(files) - 1) / max(1, k - 1))] for i in range(k)]

    # cloud-synced folders (Synology Drive / OneDrive): download frames in parallel ahead of use,
    # so batch N is calibrated while batch N+1 is still downloading
    order = ([] if ref.exists() else sample) + [f for b in plan if not (ctx.work / f"stk_{b['name']}.fits").exists()
                                                 for f in b['files']]
    pool = _prefetch(order, int(p.get('prefetch_workers', 6)), rawc, ctx.log)
    try:
        return _stack_batches(ctx, p, art, plan, ref, sample, k, dk, ir, masters, fetch, drop, filt, meta)
    finally:
        if pool:
            pool.shutdown(wait=False, cancel_futures=True)


def _is_placeholder(f):
    try:
        return bool(os.stat(f).st_file_attributes & 0x400000)    # FILE_ATTRIBUTE_RECALL_ON_DATA_ACCESS
    except (OSError, AttributeError):
        return False


def _prefetch(files, workers, rawc, log):
    todo = [f for f in dict.fromkeys(files) if _is_placeholder(f)
            and not (rawc / re.sub(r'[^\w.-]', '_', Path(f).name)).exists()]
    if not todo or workers <= 0:
        return None
    from concurrent.futures import ThreadPoolExecutor
    import threading
    done = [0]
    lock = threading.Lock()
    t0 = time.time()

    def hydrate(f):
        for r in range(1, 9):
            try:
                with open(f, 'rb') as fh:                # reading the whole file makes the sync client download it
                    while fh.read(4 << 20):
                        pass
                break
            except OSError as e:
                if r == 8:
                    log(f'   ! download failed {Path(f).name}: {e}')
                time.sleep(5 * r)
        with lock:
            done[0] += 1
            if done[0] % 20 == 0 or done[0] == len(todo):
                el = time.time() - t0
                log(f'   downloaded {done[0]}/{len(todo)} frames, ~{(len(todo) - done[0]) * el / done[0] / 60:.0f} min left')

    log(f'   downloading {len(todo)} frames from the sync folder ({workers} at a time)')
    pool = ThreadPoolExecutor(max_workers=workers)
    for f in todo:
        pool.submit(hydrate, f)
    return pool


def _stack_batches(ctx, p, art, plan, ref, sample, k, dk, ir, masters, fetch, drop, filt, meta):
    from . import frames

    def clean(some, dk, ir):
        return frames.calibrate(some, lambda f: f.with_name('pp_' + f.name), keep=False, **masters(dk, ir))
    if not ref.exists():
        d = ctx.work / 'refpick'
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir()
        for i, f in enumerate(sample, 1):
            fetch(f, d / f'light_{i:05d}.fits')
        some = clean(sorted(d.glob('light_*.fits')), dk, ir)
        idx = frames.best(frames.measure(some))
        shutil.copyfile(some[idx], ref)
        ctx.log(f'   reference: sample frame {idx + 1} of {k} ({sample[idx].name})')
        shutil.rmtree(d, ignore_errors=True)

    stacks, info_out = [], []
    for b in plan:
        out = ctx.work / f"stk_{b['name']}.fits"
        if out.exists():
            ctx.log(f"   {b['name']} already stacked")
        else:
            d = ctx.work / f"b_{b['name']}"
            shutil.rmtree(d, ignore_errors=True)
            d.mkdir()
            ctx.log(f"   {b['name']}: copying {len(b['files'])} frames")
            for i, f in enumerate(b['files'], 2):          # slot 1 is the shared reference
                fetch(f, d / f'light_{i:05d}.fits', keep=False)
            some = clean(sorted(d.glob('light_*.fits')), b['dark'], b['ir'])     # 16-bit frames: half the disk
            for f in b['files']:
                drop(f)
            al = frames.align(frames.measure([ref, *some]), 0)
            al['maps'][0] = None                           # the reference belongs to one batch only: never counted twice
            use = frames.pick(al, filt)
            ctx.log(f"   {b['name']}: canh sao được {sum(m is not None for m in al['maps'])}/{len(some)} ảnh, dùng {len(use)}")
            if not use:
                raise RuntimeError(f"{b['name']}: không canh được tấm nào theo sao")
            laid = [o for _, o in frames.apply([ref, *some], al, lambda f: f.with_name('r_' + f.name), use)]
            for f in some:
                f.unlink()
            frames.stack(laid, out, lambda v: ctx.log(f'   %% {int(v)} ghép ảnh'), even=True, full=True, log=ctx.log, lean=p.get('lean') or False)
            shutil.rmtree(d, ignore_errors=True)
        stacks.append(str(out))
        info_out.append({'file': str(out), 'filter': b['filter'], 'frames': len(b['files']), 'dark': b['dark']})
    return {'stacks': stacks, 'stacks_aligned': True, 'stacks_info': info_out, 'meta': {**art.get('meta', {}), **meta}}


# ---------------------------------------------------------------- combine batch stacks
def _edge_depth(img, valid):
    """0..1 map of how deep a stack is near its borders, from local noise: (central noise / local noise)^2.
    A batch's outer strip may hold only a few frames (field rotation) yet looks valid. Only areas touching
    the border are reduced, so nebula texture in the middle is never taken for noise."""
    a = img.mean(0).astype(np.float32)
    H, W = a.shape
    hp = np.abs(a - cv2.medianBlur(a, 5))
    med = np.median(a[valid])
    mad = np.median(np.abs(a[valid] - med)) * 1.4826
    use = valid & ~(cv2.dilate((a > med + 8 * mad).astype(np.uint8), np.ones((15, 15), np.uint8)) > 0)
    # land or a tree in front of the sky is darker than any sky and full of edges: not a shallow strip of the stack
    inner = cv2.erode(valid.astype(np.uint8), np.ones((31, 31), np.uint8)) > 0
    land = cv2.morphologyEx(((cv2.GaussianBlur(a, (0, 0), 4) < .6 * med) & inner).astype(np.uint8), cv2.MORPH_OPEN,
                            np.ones((9, 9), np.uint8))
    if land.mean() > .002:
        use &= ~(cv2.dilate(land, np.ones((61, 61), np.uint8)) > 0)
    # lit cloud or a light dome is noisier only because it is bright (photon noise), not because fewer frames cover it
    lit = (cv2.GaussianBlur(a, (0, 0), 8) > 2.5 * med) & inner
    if lit.mean() > .002:
        use &= ~(cv2.dilate(lit.astype(np.uint8), np.ones((61, 61), np.uint8)) > 0)
    w = use.astype(np.float32)
    cnt = cv2.blur(w, (41, 41))
    n = cv2.blur(hp * w, (41, 41)) / np.maximum(cnt, 1e-3)
    good = cnt > 0.1
    mid = np.zeros_like(valid)
    mid[H // 4:3 * H // 4, W // 4:3 * W // 4] = True
    if (good & mid).sum() < 1000:
        return valid.astype(np.float32)
    base = np.median(n[good & mid])
    d = np.where(good, np.clip((base / np.maximum(n, 1e-12)) ** 2, 0, 1), 1).astype(np.float32)
    low = ((d < 0.8) | ~valid).astype(np.uint8)
    _, lab, stat, _ = cv2.connectedComponentsWithStats(low)
    rim = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    rim = rim[rim > 0]
    if land.mean() > .002:          # a shallow strip runs along the border; a few blotches by a tree are not one
        rim = rim[stat[rim, cv2.CC_STAT_AREA] > 5e-4 * H * W]
    edge = np.isin(lab, rim)
    d = np.where(edge, d, 1).astype(np.float32)
    return cv2.GaussianBlur(d, (0, 0), 10) * valid


@stage('combine', version=2)
def st_combine(ctx, p, art):
    """Weighted combine (n / FWHM^2) of batch stacks with feathered valid masks, then crop to
    the area where coverage weight >= `coverage` of max."""
    stacks = list(_need(art, 'stacks', 'combine'))
    sel = p.get('filter') or (art.get('meta') or {}).get('filter')   # never mix filters by default
    if sel and art.get('stacks_info'):
        stacks = [s['file'] for s in art['stacks_info'] if s['filter'] == sel]
    # any camera / night: match by plate solve (stages_wcs.py). 'auto' on batches of one field: they already share a grid
    if p.get('align') == 'wcs' and not (p.get('frame') == 'auto' and art.get('stacks_aligned')):
        from .stages_wcs import combine_wcs
        return combine_wcs(ctx, p, art, stacks)
    from . import frames
    d = ctx.work
    for f in d.glob('*stk_*'):
        f.unlink()
    for i, s in enumerate(stacks, 1):
        _link_or_copy(s, d / f'stk_{i:05d}.fits')
    if len(stacks) == 1 or (art.get('stacks_aligned') and not p.get('register')):
        ps = [str(d / f'stk_{i:05d}.fits') for i in range(1, len(stacks) + 1)]
        ctx.log('   stacks share one reference: no re-registration')
        moved = False
        fw_auto = None
        if not p.get('fwhm'):
            fw_auto = [m['fwhm'] if np.isfinite(m['fwhm']) else 1.0 for m in frames.measure(ps)]       # star width of each stack
    else:
        src = [d / f'stk_{i:05d}.fits' for i in range(1, len(stacks) + 1)]
        ms = frames.measure(src)
        laid = frames.apply(src, frames.align(ms), lambda f: d / f'r_{f.name}')
        moved = True
        if len(laid) < len(src):
            ctx.log(f'   ! {len(src) - len(laid)} stack không canh được theo sao nên không ghép vào')
        ps = [str(o) for _, o in laid]
        fw_auto = [ms[i]['fwhm'] if np.isfinite(ms[i]['fwhm']) else 1.0 for i, _ in laid]
    fw = p.get('fwhm') or fw_auto
    if not fw or len(fw) != len(ps):
        fw = [1.0] * len(ps)
    st = [fits.getdata(q).astype(np.float32) for q in ps]
    hd = [fits.getheader(q) for q in ps]
    cnt = [int(h.get('STACKCNT', 1)) for h in hd]
    val = [np.all(s > 0, 0) for s in st]
    if p.get('dark_land'):                        # night land has pixels at 0 inside the frame: only a solid empty area is border
        val = [cv2.morphologyEx((~np.any(s > 0, 0)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((15, 15), np.uint8),
                                borderType=cv2.BORDER_REPLICATE) == 0 for s in st]
    common = np.logical_and.reduce(val)
    if not common.any():
        raise RuntimeError('các ảnh stack không chồng lên nhau nên không ghép được')
    ref = int(np.argmax(cnt))
    out = np.zeros_like(st[0])
    wsum = np.zeros(st[0].shape[1:], np.float32)
    cinfo = []
    for i, s in enumerate(st):
        n = s.copy()
        for c in range(3):
            a, r = s[c][common], st[ref][c][common]
            ma, mr = np.median(a), np.median(r)
            sa, sr = np.median(np.abs(a - ma)), np.median(np.abs(r - mr))
            n[c] = (s[c] - ma) * (sr / sa) + mr if sa > 0 else s[c] - ma + mr
        wgt = cnt[i] / (fw[i] ** 2 if fw[i] > 0 else 1.0)
        m = cv2.erode(val[i].astype(np.uint8), np.ones((9, 9), np.uint8)).astype(np.float32)
        m = cv2.GaussianBlur(m, (0, 0), 6) * m
        if p.get('edge_depth'):
            c = frames.cover(stacks[i], s.shape[1:]) if p.get('counted') and not moved else None
            m = m * (_edge_depth(s, val[i]) if c is None else c)
        out += n * m * wgt
        wsum += m * wgt
        ctx.log(f'   {Path(ps[i]).name}: {cnt[i]} frames, FWHM {fw[i]:.2f}, weight {wgt:.2f}')
        cinfo.append({'name': Path(ps[i]).stem.replace('r_stk_', '').replace('stk_', ''), 'frames': cnt[i],
                      'fwhm': float(fw[i]), 'weight': float(wgt)})
    good = wsum > 0
    out[:, good] /= wsum[good]
    wmax = wsum.max()
    if not wmax > 0:
        raise RuntimeError('không có vùng ảnh hợp lệ đủ lớn để ghép')
    frac = wsum / wmax
    ok = frac >= float(p.get('coverage', 0.45))
    H, W = ok.shape
    y0, y1, x0, x1 = 0, H, 0, W
    while y1 - y0 > 2 and x1 - x0 > 2:
        sub = ok[y0:y1, x0:x1]
        bad = {'t': 1 - sub[0].mean(), 'b': 1 - sub[-1].mean(), 'l': 1 - sub[:, 0].mean(), 'r': 1 - sub[:, -1].mean()}
        k, v = max(bad.items(), key=lambda kv: kv[1])
        if v == 0:
            break
        if k == 't':
            y0 += 1
        elif k == 'b':
            y1 -= 1
        elif k == 'l':
            x0 += 1
        else:
            x1 -= 1
    ctx.log(f'   crop {x1 - x0} x {y1 - y0} at ({x0}, {y0})')
    h0 = hd[ref]
    h0['STACKCNT'] = sum(cnt)
    dst = d / 'combined.fits'
    fits.writeto(dst, out[:, y0:y1, x0:x1].astype(np.float32), h0, overwrite=True)
    imwrite(d / 'coverage.png', (np.flipud(frac) * 255).astype(np.uint8)[::4, ::4])   # top-down, like the photo
    for f in list(d.glob('stk_*')) + list(d.glob('r_stk_*')):
        f.unlink()
    res = {'linear': str(dst), 'combine_info': cinfo}
    if p.get('dark_land'):
        res['frame'] = [W, H, x0, H - y1]         # the whole frame and where this cut lies in it, top-down: the lens axis is its middle
    if art.get('land_stack'):                    # the land of a fixed tripod, cut the same way
        with fits.open(art['land_stack'], memmap=False) as hl:
            lh, ld = hl[0].header.copy(), np.array(hl[0].data)
        if ld.shape[-2:] == (H, W):
            fits.writeto(d / 'land.fits', ld[..., y0:y1, x0:x1].astype(np.float32), lh, overwrite=True)
            res['land_stack'] = str(d / 'land.fits')
        else:
            ctx.log(f'   ! stack đất {ld.shape[-1]}x{ld.shape[-2]} lệch cỡ stack {W}x{H}: bỏ qua')
            res['land_stack'] = ''
    return res


# ---------------------------------------------------------------- linear processing
def _bge(ctx, p, src, method):
    """'astro': background.py finds the object and removes curved gradients; 'subsky': a plane or a low polynomial"""
    from . import background
    with fits.open(src) as hd:
        raw, hdr = hd[0].data, hd[0].header.copy()
    img = raw.astype(np.float32)
    if np.issubdtype(raw.dtype, np.integer) or img.max() > 2.0:      # 16-bit FITS -> [0, 1], as load_fits_rgb
        img /= 65535.0
    for k in ('BZERO', 'BSCALE'):
        hdr.remove(k, ignore_missing=True)
    mono = img.ndim == 2
    if mono:
        img = img[None]
    if method == 'subsky':
        surf, keep = background.plane(img, int(p.get('degree', 1)), int(p.get('samples', 20)), float(p.get('tolerance', 1.0)), ctx.log)
    else:
        kw = {k: type(v)(p[k]) for k, v in background.DEFAULTS.items() if k in p}
        surf, keep = background.fit(img, log=ctx.log, **kw)
    out = ctx.work / 'bge.fits'
    res = background.remove(img, surf)
    fits.writeto(out, res[0] if mono else res, hdr, overwrite=True)
    model = surf.mean(0)[::-1]
    mm = (model - model.min()) / (np.ptp(model) + 1e-12)
    imwrite(ctx.work / 'removed_model.png',
            cv2.applyColorMap((mm * 255).astype(np.uint8), cv2.COLORMAP_VIRIDIS)[::4, ::4])
    imwrite(ctx.work / 'sky_tiles.png', np.kron(keep[::-1], np.ones((8, 8))).astype(np.uint8) * 255)
    light, colour = background.uneven(res)
    ctx.log(f'   nền còn lệch: sáng {light:.1f} %, màu {colour:.1f} %')
    return {'linear': str(out), 'sky_left': [round(light, 2), round(colour, 2)]}


@stage('bge', version=1)
def st_bge(ctx, p, art):
    """Gradient removal: subsky (plane or low polynomial; safe for big objects) or astro (finds the object, removes curved gradients and
    vignetting). Older projects that ask for GraXpert get astro. dust: nothing here, 'flatten_bg' does it once the stars are out."""
    src = _need(art, 'linear', 'bge')
    method = p.get('method', 'subsky')
    if method == 'dust':
        ctx.log('   giữ bụi: nền sáng được gỡ sau khi tách sao')
        out = ctx.work / 'bge.fits'
        _link_or_copy(src, out)
        return {'linear': str(out)}
    if method == 'graxpert':
        ctx.log('   dự án cũ dùng GraXpert: nay gỡ nền bằng cách của Astro Studio')
        method, p = 'astro', {k: v for k, v in p.items() if k not in ('smoothing', 'degree')}
    return _bge(ctx, p, src, method)


@stage('solve', version=1)
def st_solve(ctx, p, art):
    src = _need(art, 'linear', 'solve')
    fits.getheader(src)                                # a missing or broken input is an error of its own
    meta = dict(art.get('meta', {}))
    if p.get('target') and p['target'] != meta.get('target'):       # named after a failed solve: that name wins
        meta = {k: v for k, v in meta.items() if k not in ('ra', 'dec')}
        meta['target'] = p['target']
    meta.update({k: p[k] for k in ('ra', 'dec', 'focal', 'pixelsize') if k in p})
    meta.pop('solved', None)
    found = dict(meta)
    try:
        out = solve_image(ctx, src, p, found, 'solved')
        h = fits.getheader(out)
        if 'CRVAL1' not in h and 'PC1_1' not in h and 'CD1_1' not in h:
            raise RuntimeError('plate solve wrote no WCS')
        return {'linear': out, 'meta': found}
    except Exception as e:  # noqa: BLE001 - only the colour step wants the position, and it has another way: never stop here
        ctx.log(f'   ! không định vị được sao: {e}')
        ctx.log('   app vẫn chạy tiếp: bước cân màu sẽ dựa vào các sao trong ảnh, không cần vị trí')
        return {'linear': src, 'meta': {**meta, 'solved': False, 'solve_error': str(e)[:600]}}


def solve_image(ctx, src, p, meta, out_name, exact=False):
    """Writes where every pixel of the picture lies on the sky into a copy of the file; returns that. blindsolve.py finds the place,
    helped by the target name or what the file says; platesolve.py makes it exact, lens distortion included. Fills meta ra/dec, and
    focal / pixelsize when they were missing or off. When only the rough place is found (about a pixel or two) it is written
    instead, unless `exact` is asked for: good enough for the colours, not for stacking."""
    from . import platesolve
    h = fits.getheader(src)
    _place_of_target(p, meta)
    near = _near(p, meta, h)
    if near is None:
        ctx.log('   ảnh không ghi toạ độ và chưa có tên đối tượng: app tự dò vị trí trên trời')
    hit, w = _find_position(ctx, src, meta, near)
    if not hit:
        raise RuntimeError('app không tự dò ra ảnh chụp vùng trời nào: ảnh có thể quá ít sao, hoặc sao bị kéo vệt dài')
    if near is not None:
        off = float(np.degrees(np.arccos(np.clip(_vec(*near) @ _vec(hit['ra'], hit['dec']), -1, 1))))
        if off > hit['fov']:
            ctx.log(f"   ! ảnh không chụp {p.get('target') or meta.get('target') or 'toạ độ đã cho'}: "
                    f'tâm ảnh cách đó {off:.0f}°. App dùng vị trí dò được')
    meta['ra'], meta['dec'] = hit['ra'], hit['dec']
    _scale_from_stars(ctx, meta, hit['f'], max(h['NAXIS1'], h['NAXIS2']))
    if w:
        if w['order'] > 1:
            ctx.log(f"   định vị chính xác: {w['stars']} sao, sai số {w['rms']:.2f} px, có đo độ méo ống kính")
        else:
            ctx.log(f"   định vị chính xác: {w['stars']} sao, sai số {w['rms']:.2f} px")
        return _write_wcs(ctx, src, w, out_name)
    if exact or 'wcs' not in hit:
        raise RuntimeError('không định vị được chính xác ảnh này: quá ít sao khớp danh mục')
    ctx.log(f"   ! chỉ định vị được gần đúng ({hit['matched']} sao, sai số {hit['rms']:.1f} px)")
    return _write_wcs(ctx, src, hit['wcs'], out_name)


def _near(p, meta, h):
    """(ra, dec) in degrees that the picture is thought to show, or None"""
    def num(v, hours):
        q = [float(x) for x in re.findall(r'[\d.]+', str(v))]
        if not q:
            raise ValueError(v)
        x = sum(a / 60 ** i for i, a in enumerate(q[:3])) * (-1 if str(v).strip().startswith('-') else 1)
        return x * 15 if hours and len(q) > 1 else x
    got = [str(p['coords']).split(',')] if p.get('coords') else []
    got += [(meta.get('ra'), meta.get('dec')), (h.get('CRVAL1'), h.get('CRVAL2')), (h.get('RA'), h.get('DEC')), (h.get('OBJCTRA'), h.get('OBJCTDEC'))]
    for v in got:
        try:
            ra, dec = num(v[0], True), num(v[1], False)
        except (ValueError, TypeError, IndexError):
            continue
        if abs(dec) <= 90:
            return ra % 360, dec
    return None


_WCS_KEYS = re.compile(r'(WCSAXES|CTYPE\d|CUNIT\d|CRPIX\d|CRVAL\d|CDELT\d|CROTA\d|CD\d_\d|PC\d_\d|PV\d_\d+|LONPOLE|LATPOLE|'
                       r'(A|B|AP|BP)_(ORDER|DMAX|\d_\d)|RADESYS|EQUINOX|PLTSOLVD)$')


def _write_wcs(ctx, src, w, out_name):
    from . import platesolve
    out = ctx.work / f'{out_name}.fits'
    with fits.open(src) as f:
        h, d = f[0].header.copy(), f[0].data
        if np.linalg.det(np.asarray(w['cd'], float)) > 0:         # seen as in a mirror: some cameras write their rows the other way
            ctx.log('   ảnh bị lật như soi gương: app lật lại cho đúng bầu trời')
            d, w = np.ascontiguousarray(d[..., ::-1, :]), platesolve.upright(w, d.shape[-2])
        for k in [k for k in h if _WCS_KEYS.match(k)]:
            del h[k]
        h.update(platesolve.header(w))
        fits.writeto(out, d, h, overwrite=True)
    return str(out)


def _vec(ra, dec):
    ra, dec = np.radians(float(ra)), np.radians(float(dec))
    return np.array([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)])


def _scale_from_stars(ctx, meta, f, long_side):
    """Focal length (mm) and pixel size (um) that agree with f, the focal length in pixels measured on the stars. Only
    their ratio matters to the plate solver; with neither known, a 36 mm wide sensor is assumed."""
    foc, pix = float(meta.get('focal') or 0), float(meta.get('pixelsize') or 0)
    if foc and pix and abs(f * pix / 1000 / foc - 1) <= 0.03:
        return
    if foc and not pix:
        meta['pixelsize'] = round(foc * 1000 / f, 3)
        return
    if not pix:
        pix = meta['pixelsize'] = round(36000 / long_side, 3)
        meta['scale_assumed'] = True
    meta['focal'] = round(f * pix / 1000, 1)
    ctx.log(f"   tiêu cự theo hình sao: {meta['focal']:g} mm" + (' (quy về cảm biến full-frame)'
                                                                  if meta.get('scale_assumed') else ''))


def _find_position(ctx, src, meta, near):
    from . import platesolve
    cat = ctx.tools.get('gaia_astro_catalog')
    if not (cat and Path(cat).exists()):
        raise RuntimeError('máy này chưa có danh mục sao Gaia. Tải ở trang Dự án của app rồi định vị lại')
    d = fits.getdata(src).astype(np.float32)
    scale = float(meta['focal']) * 1000 / float(meta['pixelsize']) if meta.get('focal') and meta.get('pixelsize') else None
    try:
        return platesolve.solve(d, cat, scale, near, ctx.log)
    except ValueError as e:
        ctx.log(f'   ! tự dò vị trí: {e}')
        return None, None


def _place_of_target(p, meta):
    if 'ra' not in meta and (p.get('target') or meta.get('target')):
        from . import camera
        hit = camera.lookup(p.get('target') or meta.get('target'))
        if hit:
            meta['ra'], meta['dec'] = hit[0], hit[1]


@stage('spcc', version=1)
def st_spcc(ctx, p, art):
    if p.get('fringe'):
        art = {**art, 'linear': _no_fringe(ctx, _need(art, 'linear', 'spcc'))}
    out = _balance(ctx, p, art)
    if not p.get('colour'):                      # a RAW of this set, or its folder; older projects have none and stay as they are
        return out
    from . import camera, colour
    m = colour.find(p['colour'], {**art.get('meta', {}), **({'sensor': p['sensor']} if p.get('sensor') else {})}, ctx.log)
    if m is None:
        return out
    with fits.open(out['linear']) as f:
        d, h = np.nan_to_num(f[0].data.astype(np.float32)), f[0].header.copy()
    if d.ndim != 3 or d.shape[0] != 3:
        return out
    dst = ctx.work / 'colour.fits'
    fits.writeto(dst, np.moveaxis(camera.true_sky_colour(np.moveaxis(d, 0, -1), m, p.get('grain') or False), -1, 0), h, overwrite=True)
    return {**out, 'linear': str(dst)}


def _no_fringe(ctx, src):
    """The lens draws red, green and blue at slightly different sizes: red and cyan sides on every star (lens.py)"""
    from . import lens
    rgb = load_fits_rgb(src)
    out, fields = lens.align_colours(rgb, log=ctx.log)
    return src if fields is None else _write_like(ctx, 'fringe', out, src)


def _balance(ctx, p, art):
    src = _need(art, 'linear', 'spcc')
    meta = art.get('meta', {})
    if meta.get('solved') is False:
        ctx.log('   ảnh chưa định vị được: cân màu theo các sao trong ảnh, không dùng danh mục')
        return _star_balance(ctx, src, meta)
    from astropy.wcs import WCS

    from . import spcc
    sensor = p.get('sensor') or meta.get('sensor')
    with fits.open(src) as f:
        d, h = np.nan_to_num(f[0].data.astype(np.float32)), f[0].header.copy()
    if d.ndim != 3 or d.shape[0] != 3:
        return {'linear': src, 'meta': {**meta, 'color_method': 'none'}}
    w = WCS(h, naxis=2)
    ra, dec = (float(v) for v in w.all_pix2world([[(d.shape[2] - 1) / 2, (d.shape[1] - 1) / 2]], 0)[0])
    radius = 1.05 * float(np.hypot(*d.shape[1:]) / 2 * np.sqrt(abs(np.linalg.det(w.pixel_scale_matrix))))
    radius = min(radius, 6.)                     # wide pictures: the stars around the middle are plenty
    try:
        resp = spcc.response(sensor, p.get('filter', meta.get('spcc_filter'))) if sensor else None
    except ValueError as e:
        ctx.log(f'   ! {e}')
        resp = spcc.response(sensor)
    ways = []
    if resp is None:                             # camera not in the sensor list: star colours, seen by a common sensor
        ctx.log(f"   no SPCC sensor profile for {sensor or meta.get('camera') or 'this camera'}: using PCC")
        resp = spcc.response(spcc.TYPICAL)
    else:
        ways.append(('spcc', lambda: spcc.spectra(ctx.tools.get('gaia_photo_catalog'), ra, dec, radius)))
    ways.append(('pcc', lambda: spcc.temperatures(ctx.tools.get('gaia_astro_catalog'), ra, dec, radius)))
    for name, stars in ways:
        try:
            k, _ = spcc.gains(d, w, stars(), resp, ctx.log)
        except spcc.NoSpectra:
            # the star spectra come in 48 sky regions, often only partly installed; the star colours cover the whole sky
            ctx.log('   ! máy chưa có dữ liệu phổ sao (SPCC) cho vùng trời này: cân màu bằng màu sao (PCC)')
        except (RuntimeError, OSError, ValueError, TypeError) as e:
            ctx.log(f'   ! cân màu theo phổ sao (SPCC) không chạy được, thử màu sao (PCC): {e}' if name == 'spcc' else
                    f'   ! cân màu theo danh mục không chạy được: {e}')
        else:
            out = ctx.work / f'{name}.fits'
            fits.writeto(out, spcc.balance(d, k), h, overwrite=True)
            return {'linear': str(out), 'meta': {**meta, 'color_method': name}}
    ctx.log('   app cân màu theo các sao trong ảnh')
    return _star_balance(ctx, src, meta)


def _star_balance(ctx, src, meta):
    """The way out that needs neither position nor catalogue (starcolor.py)"""
    from . import starcolor
    with fits.open(src) as f:
        d, h = np.nan_to_num(f[0].data.astype(np.float32)), f[0].header.copy()
    if d.ndim != 3 or d.shape[0] != 3:
        return {'linear': src, 'meta': {**meta, 'color_method': 'none'}}
    img, gains = starcolor.balance(np.moveaxis(d, 0, -1), ctx.log)
    out = ctx.work / 'stars.fits'
    fits.writeto(out, np.moveaxis(img, -1, 0), h, overwrite=True)
    return {'linear': str(out), 'meta': {**meta, 'color_method': 'stars' if gains is not None else 'sky'}}


@contextmanager
def _guessed_progress(ctx, key, size, label, first):
    """% for a step that shows none of its own: from the size of the job and the speed of
    this computer the last time. first: seconds per unit of size before anything was measured. Never reaches 100."""
    memo = tools.CONFIG_DIR / 'speed.json'
    try:
        known = dict(json.loads(memo.read_text(encoding='utf-8')))
        need = float(known.get(key, first)) * size
    except (OSError, ValueError, TypeError):
        known, need = {}, first * size
    t0, stop, slept = time.time(), threading.Event(), [0.0]

    def tick():
        last, seen = -1, time.time()
        while True:
            now = time.time()
            if now - seen > 60:                  # this wakes up every 2 s: such a gap means the computer was asleep
                slept[0] += now - seen
            seen = now
            x = (now - t0 - slept[0]) / max(need, 1.0)
            pct = int(100 * (0.9 * x if x < 1 else 0.99 - 0.09 * np.exp(1 - x)))          # late: it goes on, ever slower
            if pct != last:
                ctx.log(f'   %% {pct} {label}, ước tính')
                last = pct
            if stop.wait(2.0):
                return
    th = threading.Thread(target=tick, daemon=True)
    th.start()
    try:
        yield
    finally:
        stop.set()
        th.join(3)
    try:
        memo.parent.mkdir(parents=True, exist_ok=True)
        memo.write_text(json.dumps({**known, key: (time.time() - t0 - slept[0]) / size}), encoding='utf-8')
    except OSError:
        pass


def _switched_off(ctx, p, name):
    """'off': true skips the step (the image passes on unchanged); no key = on"""
    if p.get('off'):
        ctx.log(f'   {name} is switched off: the image passes on unchanged')
    return bool(p.get('off'))


def _write_like(ctx, name, rgb, src):
    """rgb as <name>.fits in the stage folder, with the header (place in the sky, camera) of src"""
    from .imageio import write_fits_rgb
    h = fits.getheader(src)
    for k in ('BSCALE', 'BZERO', 'DATAMIN', 'DATAMAX', 'MIPS-HI', 'MIPS-LO'):          # true of the old pixels only
        h.remove(k, ignore_missing=True)
    write_fits_rgb(ctx.work / f'{name}.fits', rgb, h)
    return str(ctx.work / f'{name}.fits')


@stage('denoise', version=1)
def st_denoise(ctx, p, art):
    """detail.py. Projects made with Cosmic Clarity (no 'method' key) keep their finished files; before such a step runs again
    Project.modernise gives it the key, so it and all later steps are done anew."""
    from . import detail
    src = _need(art, 'linear', 'denoise')
    if _switched_off(ctx, p, 'denoise'):
        return {}
    rgb = load_fits_rgb(src)
    with _guessed_progress(ctx, 'denoise', rgb.shape[0] * rgb.shape[1] / 1e6, 'khử nhiễu', 3.0):
        out, noise = detail.denoise(rgb, log=ctx.log)
    np.save(ctx.work / 'noise.npy', noise)
    return {'linear': _write_like(ctx, 'dn', out, src), 'noise': str(ctx.work / 'noise.npy')}


@stage('sharpen', version=1, own=2)
def st_sharpen(ctx, p, art):
    """Stars now; 'nebula' (amount) is done by the star removal step, once the stars are off"""
    from . import detail
    src = _need(art, 'linear', 'sharpen')
    if _switched_off(ctx, p, 'sharpen'):
        return {}
    rgb = load_fits_rgb(src)
    noise = np.load(art['noise']) if art.get('noise') else None         # what the picture had before the noise reduction
    known = noise is not None and noise.shape == rgb.shape[:2]
    with _guessed_progress(ctx, 'sharpen' if known else 'sharpen_noisy', rgb.shape[0] * rgb.shape[1] / 1e6, 'làm nét', 1.0 if known else 4.0):
        out = detail.sharpen(rgb, noise, log=ctx.log) if known else detail.sharpen_noisy(rgb, log=ctx.log)
    if p.get('sky_only') and art.get('sky_mask'):          # it is made for stars: on lit fog it dug pits, on lamps rings
        m = cv2.imdecode(np.fromfile(art['sky_mask'], np.uint8), cv2.IMREAD_GRAYSCALE)
        m = cv2.resize(m, rgb.shape[1::-1], interpolation=cv2.INTER_LINEAR).astype(np.float32)[..., None] / 255
        out = rgb + (out - rgb) * m
    return {'linear': _write_like(ctx, 'sharp', out, src), 'nebula': p.get('nebula', 0.8)}


@stage('starnet', version=1, own=2)
def st_starnet(ctx, p, art):
    """Star removal, starless.py. The name is from the time of StarNet2 and stays, saved projects hold it; like 'denoise' for
    projects without a 'method' key."""
    from . import detail, starless
    from .imageio import write_fits_rgb
    src = _need(art, 'linear', 'starnet')
    full = ctx.work / 'full.fits'
    _link_or_copy(src, full)
    rgb = load_fits_rgb(full)
    H, W = rgb.shape[:2]
    keep = rgb.max(2) <= 0                       # empty borders
    if art.get('sky_mask'):                      # lamps and windows on the land are no stars
        m = cv2.imdecode(np.fromfile(art['sky_mask'], np.uint8), cv2.IMREAD_GRAYSCALE)
        keep |= cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR) < 128
    sl, _ = starless.remove_stars(rgb, log=ctx.log, keep=keep if keep.any() else None, nuclei=bool(p.get('nuclei')), even=bool(p.get('even')),
                                  progress=lambda pct: ctx.log(f'   %% {pct} tách sao'))
    if art.get('nebula'):
        rgb, sl = detail.sharpen_nebula(rgb, sl, art['nebula'], ctx.log)
        full = _write_like(ctx, 'full_sharp', rgb, src)           # full.fits may be the earlier step's own file under a second name
    out = ctx.work / 'starless_full.fits'
    write_fits_rgb(out, sl)
    return {'linear': str(full), 'starless': str(out)}


def fit_background(sl, degree=5, grid=96, protect=2.5):
    """Smooth sky surface per channel, fitted on the starless image: tiles brighter than the surface
    (nebulae, star residue) are rejected over several rounds. Meant for data shot without flats.

    A surface too stiff for this sky gives up the corners: they are rejected like a nebula, and with no tiles there it
    dips and leaves them brighter still. When such a corner turns out to be plain sky, the fit is done again two degrees
    softer; in every other case the result is that of the given degree."""
    m, keep, stiff = _fit_surface(sl, degree, grid, protect)
    if stiff:
        m, keep, _ = _fit_surface(sl, degree + 2, grid, protect)
    return m, keep


def _fit_surface(sl, degree, grid, protect):
    """(surface, tiles used as sky, whether a rejected corner was really sky)"""
    H, W = sl.shape[:2]
    gh, gw = max(12, int(round(grid * H / W))), grid
    ys, xs = np.linspace(0, H, gh + 1).astype(int), np.linspace(0, W, gw + 1).astype(int)
    t = np.array([[np.median(sl[ys[j]:ys[j + 1], xs[i]:xs[i + 1]][::3, ::3], (0, 1)) for i in range(gw)]
                  for j in range(gh)], np.float64)
    cy, cx = (ys[:-1] + ys[1:]) / 2 / H * 2 - 1, (xs[:-1] + xs[1:]) / 2 / W * 2 - 1

    def basis(x, y):
        return np.stack([x ** i * y ** j for i in range(degree + 1) for j in range(degree + 1 - i)], -1)
    X, Y = np.meshgrid(cx, cy)
    A, L = basis(X, Y).reshape(gh * gw, -1), t.mean(2).ravel()

    def clip(keep, sky=False):
        """drop the tiles above the surface, round by round, but never those in 'sky'"""
        for _ in range(12):
            c, *_r = np.linalg.lstsq(A[keep], L[keep], rcond=None)
            r = L - A @ c
            sd = 1.4826 * np.median(np.abs(r[keep] - np.median(r[keep]))) + 1e-12
            # never drop more than 30 % as "object": otherwise a vignetted centre is mistaken for a nebula
            lim = max(protect * sd, float(np.percentile(r, 70)))
            new = (~(r > lim) | sky) & (r > -8 * sd)
            if new.sum() < 4 * A.shape[1] or (new == keep).all():
                break
            keep = new
        return keep, r, sd
    keep, r, sd = clip(L < np.percentile(L, 97))
    # is a rejected area on the border sky after all? Then, taken back, a smooth surface follows it down to the noise and
    # the rest fits as well as before. A nebula has structure: it stays far above.
    n, lab = cv2.connectedComponents((~keep).reshape(gh, gw).astype(np.uint8), connectivity=4)
    rim = np.ones((gh, gw), bool)
    rim[1:-1, 1:-1] = False
    stiff = False
    for q in range(1, n):
        a = (lab == q).ravel()
        if (a & rim.ravel()).sum() < 3 or np.median(r[a]) < 3 * sd:
            continue
        _, r2, sd2 = clip(keep | a, a)
        stiff |= bool(np.median(np.abs(r2[a])) < 1.5 * sd and sd2 < 1.2 * sd)
    coef = np.linalg.lstsq(A[keep], t.reshape(-1, 3)[keep], rcond=None)[0]
    h, w = H // 8, W // 8
    Xs, Ys = np.meshgrid(np.linspace(-1, 1, w), np.linspace(-1, 1, h))
    m = (basis(Xs, Ys) @ coef).astype(np.float32)
    return cv2.resize(m, (W, H), interpolation=cv2.INTER_CUBIC), keep.reshape(gh, gw), stiff


def _dust_shadow(a, cx, cy, r, log=print):
    """(Negative) depth map of one dust shadow: the smoothed image minus what its surroundings predict."""
    H, W = a.shape[:2]
    out = np.zeros_like(a)
    R = int(r * 2.2)
    cx, cy = int(cx), int(cy)
    y0, y1, x0, x1 = max(cy - R, 0), min(cy + R, H), max(cx - R, 0), min(cx + R, W)
    t = a[y0:y1, x0:x1]
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.hypot(xx - cx, yy - cy)
    ring = (d > 1.35 * r) & (d < 2.1 * r)
    u, v = (xx - cx) / r, (yy - cy) / r
    A = np.stack([np.ones_like(u), u, v], -1)
    fade = np.clip((1.45 * r - d) / (0.2 * r), 0, 1)
    for c in range(3):
        q = t[..., c]
        k = ring & (q < np.percentile(q[ring], 90))
        coef = np.linalg.lstsq(A[k], q[k], rcond=None)[0]
        lo = cv2.GaussianBlur(np.minimum(q, np.median(q[ring]) * 1.0 + 3 * q[ring].std()).astype(np.float32), (0, 0), r * 0.06)
        out[y0:y1, x0:x1, c] = np.minimum(lo - A @ coef, 0) * fade
    log(f'   dust at ({cx}, {cy}) r {r:.0f}: depth {-out[y0:y1, x0:x1].mean(2).min():.2e}')
    return out


@stage('flatten_bg', version=2)
def st_flatten_bg(ctx, p, art):
    """Subtract the remaining sky surface (vignetting without flats, light pollution) from the image and its starless layer.
    method 'dust': background.low(), all of the background removal in one; else the curved surface of fit_background().
    lens: what the lens does, measured by background.low(), goes first. The curved surface knows nothing of the area it takes for a
    nebula: M42 of a Sony A7 without flats kept the colour of the lens there, a green patch in the middle"""
    f_full, f_sl = _need(art, 'linear', 'flatten_bg'), _need(art, 'starless', 'flatten_bg')
    sl = load_fits_rgb(f_sl)
    if p.get('method') == 'dust':
        from . import background
        found = background.low(sl, log=ctx.log)
        if found is None:
            ctx.log('   ! ảnh có quá ít nền để đo: giữ nguyên nền')
            found = np.zeros_like(sl), np.zeros((1, 1), bool), np.zeros(3, np.float32)
        model, keep, ped = found                 # each colour keeps its own level
    else:
        lens = None
        if p.get('lens'):
            from . import background
            found = background.lens(sl, fit_background)
            if found is not None:
                lens, at = found
                ctx.log(f'   lens: {100 * float(np.ptp(lens.mean(2))) / max(float(at.mean()), 1e-9):.0f} % of falloff goes first, colour by colour')
        model, keep = fit_background(sl if lens is None else sl - lens, int(p.get('degree', 5)), protect=float(p.get('protect', 2.5)))
        if lens is not None:
            model = model + lens
        ped = float(np.median(model))
    for cx, cy, r in p.get('dust', []):          # sensor dust shadows: [x, y, radius] in image pixels
        model += _dust_shadow(sl - model, cx, cy, r, ctx.log)
    ctx.log(f'   sky surface range {np.ptp(model.mean(2)):.2e}, {keep.mean() * 100:.0f} % of tiles used as sky')
    out = {}
    d = (model - ped).transpose(2, 0, 1)[:, ::-1]
    for key, src in (('linear', f_full), ('starless', f_sl)):
        with fits.open(src) as hd:
            raw, hdr = hd[0].data.astype(np.float32), hd[0].header
        dst = ctx.work / f'{key}.fits'
        fits.writeto(dst, np.clip(raw - d, 0, None).astype(np.float32), hdr, overwrite=True)
        out[key] = str(dst)
    mm = model.mean(2)[::4, ::4]
    imwrite(ctx.work / 'removed_model.png',
            cv2.applyColorMap(((mm - mm.min()) / (np.ptp(mm) + 1e-12) * 255).astype(np.uint8), cv2.COLORMAP_VIRIDIS))
    imwrite(ctx.work / 'sky_tiles.png', keep.astype(np.uint8) * 255)
    return out


# ---------------------------------------------------------------- finishing
def shows_hydrogen(name, p):
    """Does the picture this finishing step makes depend on where hydrogen was found? With its sliders at rest it does not"""
    from .presets import FINISH
    if name == 'mw_layers':
        return bool(p.get('ha_gain') or p.get('ha_hue'))
    p = {**FINISH.get(p.get('preset', ''), {}), **p}
    return name == 'finish' and skyplates.wanted(p) and components.active(p)


@stage('finish', version=2)
def st_finish(ctx, p, art):
    from .presets import FINISH
    full = load_fits_rgb(_need(art, 'linear', 'finish'))
    sl = load_fits_rgb(_need(art, 'starless', 'finish'))
    params = dict(FINISH.get(p.get('preset', ''), {}))
    params.update({k: v for k, v in p.items() if k != 'preset'})
    if params.get('areas'):
        params['areas'] = areas.load(ctx.root, params['areas'], ctx.log)
    if shows_hydrogen('finish', params):
        params['ha_known'] = skyplates.known_hydrogen(sl, art['linear'], ctx.log)
    final, neb = finishing.finish(full, sl, params, log=ctx.log)
    out = ctx.work / 'finish.tif'
    write_tif16(out, final)
    write_jpg(ctx.work / 'preview.jpg', final, 90, 1400)
    write_jpg(ctx.work / 'starless_preview.jpg', neb, 90, 1400)
    return {'image': str(out)}


def _tif_stage(ctx, art, fn, name):
    a = read_tif16(_need(art, 'image', name))
    b = fn(a)
    out = ctx.work / f'{name}.tif'
    write_tif16(out, b)
    write_jpg(ctx.work / 'preview.jpg', b, 90, 1600)
    return {'image': str(out)}


@stage('crop')
def st_crop(ctx, p, art):
    """Fractions of height/width cut from each side."""
    return _tif_stage(ctx, art, lambda a: post.crop_frac(a, p.get('top', 0), p.get('bottom', 0),
                                                          p.get('left', 0), p.get('right', 0)), 'crop')


@stage('dustfix')
def st_dustfix(ctx, p, art):
    def fn(a):
        for cx, cy, r in p['spots']:
            a = post.dustfix(a, int(cx), int(cy), int(r), log=ctx.log)
        return a
    return _tif_stage(ctx, art, fn, 'dustfix')


@stage('devignette')
def st_devignette(ctx, p, art):
    return _tif_stage(ctx, art, lambda a: post.devignette(a, int(p.get('tile', 120)), log=ctx.log), 'devignette')


def _pano_state(ctx, art):
    """where the aligned photos of this project are, how they were laid out, and the panorama they gave"""
    d = json.loads((Path(ctx.root) / 'project.json').read_text(encoding='utf-8'))
    k = next((k for k, s in enumerate(d['pipeline']) if s['stage'] == 'pano_view'), None)
    if k is None or not art.get('pano'):
        raise RuntimeError('chỉ dự án pano mới xuất được từng lớp')
    made = next((r['art'] for n, r in d['state'].items() if n.endswith('pano_view') and (r.get('art') or {}).get('linear')), {})
    return {'folder': Path(art['pano']).parent, 'view': d['pipeline'][k].get('params', {}), 'image': made.get('linear')}


def _covered(pano):
    """where the panorama has a picture at all, from the file it was built into"""
    if not pano['image'] or not Path(pano['image']).is_file():
        raise RuntimeError('không còn ảnh pano đã dựng. Mở trang Kiểm tra khung, bấm Dựng ảnh rồi xuất')
    from .nightscape import PEDESTAL
    none = (load_fits_rgb(pano['image']) <= PEDESTAL + 1e-6).all(-1).astype(np.uint8)
    return cv2.morphologyEx(none, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) == 0        # a black dot in the picture is no hole


@stage('export')
def st_export(ctx, p, art):
    src = _need(art, 'image', 'export')
    outdir = Path(p.get('dir') or 'output')
    if not outdir.is_absolute():
        outdir = ctx.root / outdir
    outdir.mkdir(parents=True, exist_ok=True)
    name = p.get('name', 'final')
    fmts = [k for k in ('tif', 'jpg', 'web') if k in p.get('formats', ('tif', 'jpg', 'web'))]
    if not fmts:
        raise RuntimeError('chưa chọn định dạng tệp nào để xuất')
    more = [k for k in ('parts', 'photos', 'clear') if k in (p.get('layers') or ())]        # a panorama taken apart, for Photoshop
    web_size = p.get('web_size', None)      # None = legacy default (1600 px width), 0 = original, >0 = long edge
    rec_file = ctx.work / 'exported.json'

    def _norm(x):
        try:
            return str(Path(x).resolve()).lower()
        except OSError:
            return str(Path(x)).lower()

    owned, stack_owned, pdata = set(), set(), {}
    try:
        raw = json.loads(rec_file.read_text(encoding='utf-8'))
        if isinstance(raw, list):
            owned.update(_norm(x) for x in raw if isinstance(x, str))
    except (OSError, ValueError, TypeError):
        pass
    if ctx.root:
        try:
            pdata = json.loads((Path(ctx.root) / 'project.json').read_text(encoding='utf-8'))
        except (OSError, ValueError, TypeError):
            pdata = {}
        pdata = pdata if isinstance(pdata, dict) else {}
        if pdata:
            sf = pdata.get('stack_files') or {}
            if isinstance(sf, dict):
                stack_owned.update(_norm(x) for x in (sf.get('last') or []) if isinstance(x, str))
                stack_owned.update(_norm(x) for x in (sf.get('files') or {}) if isinstance(x, str))
            for rec in (pdata.get('state') or {}).values():
                if not isinstance(rec, dict):
                    continue
                for outs in ((rec.get('art') or {}).get('outputs'), rec.get('outputs')):
                    if isinstance(outs, list):
                        owned.update(_norm(x) for x in outs if isinstance(x, str))
    owned -= stack_owned

    def _targets(base):
        out = {}
        if 'tif' in fmts:
            out['tif'] = outdir / f'{base}_16bit.tif'
        if 'jpg' in fmts:
            out['jpg'] = outdir / f'{base}.jpg'
        if 'web' in fmts:
            out['web'] = outdir / f'{base}_preview.jpg'
        if 'parts' in more:
            out.update({k: outdir / f'{base}_{k}.tif' for k in ('troi', 'tien_canh')})
        if 'photos' in more:
            out['photos'] = outdir / f'{base}_layers'
        return out

    def _collides(targets):
        files = [f for t in targets.values() for f in (t.iterdir() if t.is_dir() else [t] if t.exists() else [])]
        return any(_norm(f) not in owned for f in files)

    base = name
    targets = _targets(base)
    if _collides(targets):
        v = 2
        while _collides(_targets(f'{name}_v{v}')):
            v += 1
        base = f'{name}_v{v}'
        targets = _targets(base)
        ctx.log(f'   ! tệp đã có trong thư mục đích, đổi tên thành {base} để không ghi đè')

    cut = p.get('crop')                     # [left, top, right, bottom] parts, set by dragging a frame on the finished picture
    dust = p.get('dust') or []              # [[x, y, r], ...] as fractions of the uncropped picture
    a = read_tif16(src) if (dust or cut or 'jpg' in targets or 'web' in targets) else None
    if dust:
        a = post.remove_dust(a, dust)
    whole = a.shape[1::-1] if a is not None else None
    if cut:
        x0, y0, x1, y1 = post.crop_box(a.shape[1], a.shape[0], cut)
        a = a[y0:y1, x0:x1].copy()

    def _save_jpg(dst, img, q, width=None, long_edge=None):
        if long_edge is None and str(dst).isascii():
            return write_jpg(dst, img, q, width)
        bgr = np.clip(img[..., ::-1], 0, 1)
        h, w = bgr.shape[:2]
        if long_edge and max(h, w) > long_edge:
            s = long_edge / max(h, w)
            bgr = cv2.resize(bgr, (max(1, int(round(w * s))), max(1, int(round(h * s)))), interpolation=cv2.INTER_AREA)
        elif width:
            bgr = cv2.resize(bgr, (width, int(width * h / w)), interpolation=cv2.INTER_AREA)
        ok, buf = cv2.imencode('.jpg', (bgr * 255).round().astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, q])
        if not ok:
            raise RuntimeError(f'không ghi được tệp {dst}')
        buf.tofile(str(dst))

    outputs = []
    small = a                               # what the JPGs show: the picture, with a bar and names when they were asked for
    if plaque.wanted(p.get('plaque')) and ('jpg' in targets or 'web' in targets):
        look = plaque.of_project(p['plaque'], pdata, art, *whole, (x0 / whole[0], y0 / whole[1], x1 / whole[0], y1 / whole[1]) if cut else None)
        ctx.log(f'   ghi lên ảnh JPG: {len(look.marks)} tên vật thể' + ('' if look.kind == 'none' else ', có thanh thông tin'))
        small = look.dress((np.clip(a, 0, 1) * 255).round().astype(np.uint8)).astype(np.float32) / 255
    pano = _pano_state(ctx, art) if more else None
    if 'tif' in targets and 'clear' in more:
        from . import panophotos
        if a is None:
            a = read_tif16(src)
        seen = _covered(pano)
        if cut:
            seen = seen[y0:y1, x0:x1]
        if seen.shape != a.shape[:2]:
            raise RuntimeError('khung pano đã đổi so với ảnh hoàn thiện. Chạy lại rồi xuất')
        a4 = np.dstack([to_u16(a), seen.astype(np.uint16) * 65535])
        panophotos.write_layer(targets['tif'], a.shape[1], a.shape[0], lambda r0, r1: a4[r0:r1])
        outputs.append(str(targets['tif']))
        del a4
    elif 'tif' in targets:
        if cut or dust:
            ok, buf = cv2.imencode('.tif', to_u16(a)[..., ::-1])
            if not ok:
                raise RuntimeError(f"không ghi được tệp {targets['tif']}")
            buf.tofile(str(targets['tif']))
        else:
            shutil.copyfile(src, targets['tif'])
        outputs.append(str(targets['tif']))
    if 'jpg' in targets:
        _save_jpg(targets['jpg'], small, int(p.get('quality', 95)))
        outputs.append(str(targets['jpg']))
    if 'web' in targets:
        if web_size is None:
            _save_jpg(targets['web'], small, 92, width=1600)
        elif int(web_size) <= 0:
            _save_jpg(targets['web'], small, 92, long_edge=0)
        else:
            _save_jpg(targets['web'], small, 92, long_edge=int(web_size))
        outputs.append(str(targets['web']))
    from . import icc
    for o in outputs:
        if not ('clear' in more and o == str(targets.get('tif'))):
            icc.tag(o)
    if 'parts' in more or 'photos' in more:
        from . import panophotos
        ctx.log(f'   {len(outputs)} ảnh đã xong, giờ xuất các lớp cho Photoshop')
        made = panophotos.export_layers(pano['folder'], pano['view'], ctx.root, outdir, base, 'parts' in more, 'photos' in more, 'clear' in more,
                                        (x0, y0, x1, y1) if cut else None, ctx.log, lambda k, what: ctx.log(f'   %% {int(100 * k)} {what}'))
        now = {_norm(o) for o in made}
        for f in (targets['photos'].iterdir() if 'photos' in more else ()):         # layers of an earlier export that are none of this one
            if _norm(f) in owned and _norm(f) not in now:
                f.unlink()
        outputs += made
    owned.update(_norm(o) for o in outputs)
    try:
        tmp = rec_file.with_suffix('.tmp')
        tmp.write_text(json.dumps(sorted(owned), ensure_ascii=False), encoding='utf-8')
        os.replace(tmp, rec_file)
    except OSError:
        pass
    ctx.log(f'   -> {outputs[0]}')
    return {'outputs': outputs}


from . import stages_camera, stages_milkyway, stages_pano, stages_timelapse, stages_trails  # noqa: E402,F401  (registers stack_camera, mw_*, pano*, timelapse*, trails)
