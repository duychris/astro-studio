"""stack_camera: DSLR / mirrorless RAW (or CFA FITS, or TIFFs already in colour) with any mix of darks, flats, bias, dark-flats.

Masters are built first. Lights are converted, calibrated, registered and stacked; large sets run in
batches registered onto one shared reference frame (bounded disk use), then `combine` merges them.
Recipe follows the case matrix in the astro skill (references/stacking.md)."""
import json
import shutil
from dataclasses import replace
from pathlib import Path

import cv2
import numpy as np
from astropy.io import fits

from . import badframes, camera
from .imageio import TIFF_EXT, has_profile, read_tiff_linear
from .siril import SirilError
from .stages import _chunk, _link_or_copy, stage

ROLE_KEYS = ('lights', 'darks', 'flats', 'bias', 'darkflats')


def _files(v):
    """files and/or folders -> sorted list of RAW / FITS paths; the TIFFs of a folder that has neither"""
    if not v:
        return []
    out = []
    for x in ([v] if isinstance(v, str) else v):
        x = Path(x)
        if x.is_dir():
            out += (sorted(f for f in x.iterdir() if f.suffix.lower() in camera.RAW_EXT + camera.FITS_EXT)
                    or sorted(f for f in x.iterdir() if f.suffix.lower() in TIFF_EXT))
        elif x.exists():
            out.append(x)
    return out


def _put(files, d, start=1):
    """link (same disk) or copy the frames into d with ordered names; FITS frames become light_NNNNN.fits, and so do TIFFs,
    written the way Siril writes a debayered frame: linear, 16-bit, three planes, bottom row first"""
    for i, f in enumerate(files, start):
        if f.suffix.lower() in camera.FITS_EXT:
            _link_or_copy(f, d / f'light_{i:05d}.fits')
        elif f.suffix.lower() in TIFF_EXT:
            a = (np.clip(read_tiff_linear(f), 0, 1) * 65535 + .5).astype(np.uint16)
            fits.writeto(d / f'light_{i:05d}.fits', np.flipud(a).transpose(2, 0, 1), overwrite=True)
        else:
            _link_or_copy(f, d / f'raw_{i:05d}{f.suffix.lower()}')


def _convert_cmds(files, start=1):
    if files[0].suffix.lower() in camera.FITS_EXT + TIFF_EXT:
        return []
    return [f'convert light -start={start} -out=.']


def _clean(d, *patterns):
    for pat in patterns:
        for f in list(d.glob(pat)):
            f.unlink()


def _one_frame(src, out):
    """a calibrated 16-bit frame written the way a stack is: 32-bit, 0..1"""
    with fits.open(src, memmap=False) as hl:
        a, hdr = np.array(hl[0].data), hl[0].header.copy()
    whole = np.issubdtype(a.dtype, np.integer) or a.max() > 2
    for k in ('BZERO', 'BSCALE'):
        hdr.remove(k, ignore_missing=True)
    hdr['STACKCNT'] = 1
    fits.writeto(out, a.astype(np.float32) / (65535 if whole else 1), hdr, overwrite=True)


def _land_how(land_mean):
    # land_mean: a plain mean, like Sequator's frozen ground; clouds drift from frame to frame and a rejection cuts them
    # into blotches with rainbow edges
    return 'rej none -nonorm' if land_mean else 'rej 3 3 -norm=addscale'


def _shot_light(files, cam, siril, log):
    """`as_shot`: a stack in the light of the frames, nothing guessed from its brightest or darkest pixel.
    -> black level and light of a burnt pixel in the numbers of the file, and the light at which each colour is cut, so that a
    burnt pixel is white; None: files that do not tell"""
    ext = files[0].suffix.lower()
    if ext in TIFF_EXT:
        return 0., 65535., None
    if ext not in camera.RAW_EXT:
        return None
    from . import colour
    black = camera.raw_black(files[0])
    black = float((camera.black_level(cam) or 0) if black is None else black)
    white = camera.white_level(files[0], siril) or 16383
    level = .93 * 2 ** next((b for b in (12, 14, 16) if white < 1.25 * 2 ** b), 16) - black
    got = colour.maker(str(files[0]), {'camera': cam}, siril, lambda *_: None)
    log(f'   ánh sáng giữ đúng như file RAW: trừ mức đen {black:.0f} của máy, cháy sáng ở {level + black:.0f}')
    return black, level, level / np.asarray(got[0], np.float32) if got else None


def _cut_burnt(frames, cuts):
    """A lamp in drifting fog is burnt in some frames only. Cut to white frame by frame, as every RAW converter does: the mean of
    readings cut at one number for all three colours is pink. frames: 16-bit, debayered; changed in place"""
    from concurrent.futures import ThreadPoolExecutor

    def one(f):
        with fits.open(f, mode='update', memmap=True, do_not_scale_image_data=True) as hl:
            a, zero = hl[0].data, float(hl[0].header.get('BZERO', 0))
            if a is None or a.ndim != 3 or a.dtype.kind != 'i':
                return
            for ch, cut in zip(a, cuts):
                over = ch > int(cut - zero)
                if over.any():
                    ch[over] = int(cut - zero)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(one, frames))


LIFT = 256                     # added to every reading of darks and lights while they are averaged and taken off each other


def _lift(frames, by):
    """Siril leaves a reading of 0 out of a mean, as an empty point. Cameras that take their black level off themselves (Nikon D4)
    have 0 in over half of the points of a dark: its mean came out twice too high. Taken off night land, as dark as the noise, it
    left most readings below 0, cut to 0 and left out again: red and blue, the weakest, up to 5 times too bright, a purple hill.
    So all frames are lifted first. frames: 16-bit, one channel; written anew, since a frame may be a link to the user's own file"""
    from concurrent.futures import ThreadPoolExecutor

    def one(f):
        with fits.open(f, memmap=False) as hl:
            a, hdr = np.asarray(hl[0].data), hl[0].header.copy()
        for k in ('BZERO', 'BSCALE'):
            hdr.remove(k, ignore_missing=True)
        part = f.with_suffix('.part')
        fits.writeto(part, np.minimum(a.astype(np.int32) + by, 65535).astype(np.uint16), hdr, overwrite=True)
        part.replace(f)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(one, frames))


def _unfold(a, noise, soft=4.):
    """a: the mean of readings that were cut off at 0 by the camera, 3 x h x w -> the light. The mean of noise cut at 0 is .4 of the
    noise and not 0, so the darkest places looked brighter than they are, the weakest colour most. noise: of one reading; soft: how
    many points around one are read together"""
    from math import erf, exp, pi, sqrt
    s = np.linspace(-1.5, 6, 200)
    m = np.array([v * (1 + erf(v / sqrt(2))) / 2 + exp(-v * v / 2) / sqrt(2 * pi) for v in s])
    out = np.empty_like(a)
    for c in range(len(a)):                                 # read off the mean of a few points: one alone is noise itself
        low = cv2.GaussianBlur(a[c], (0, 0), soft) / noise
        out[c] = a[c] + (np.where(low < m[-1], np.interp(low, m, s) - np.maximum(low, m[0]), 0) * noise).astype(np.float32)
    return out


def _in_light(file, black, level, noise=0.):
    """A stack in the numbers of its frames (1 = 65535) -> 0 = no light, 1 = a burnt pixel. Done once, also when a run is resumed"""
    with fits.open(file, memmap=False) as hl:
        hdr, a = hl[0].header.copy(), np.array(hl[0].data, np.float32)
    if hdr.get('ASLIGHT'):
        return
    inside = a.any(0)                                       # 0 in every channel: outside the frames
    a = a * 65535 - np.float32(black)
    if noise and not hdr.get('UNFOLDED'):
        a = _unfold(a, noise)
    a = a / np.float32(level) * inside
    hdr['ASLIGHT'] = True
    part = Path(file).with_suffix('.part')
    fits.writeto(part, a.astype(np.float32), hdr, overwrite=True)
    part.replace(file)


def _colours(hdr):
    """Which colour each reading of a bare frame is, as the 2 x 2 at the start of the file: 0 1 2; None: not a Bayer sensor"""
    name = str(hdr.get('BAYERPAT') or '').strip().upper()
    if len(name) != 4 or set(name) != set('RGB') or hdr.get('XBAYROFF') or hdr.get('YBAYROFF'):
        return None
    at = np.array(['RGB'.index(c) for c in name]).reshape(2, 2)      # the top row of the picture first
    if str(hdr.get('ROWORDER') or 'BOTTOM-UP').strip().upper() == 'TOP-DOWN':
        return at
    return at[[(int(hdr['NAXIS2']) - 1 - r) % 2 for r in (0, 1)]]


def own_land(siril, d, frames, out, dark, flat=None, cuts=None, noise=0., add=0.):
    """The land of a fixed tripod: frames laid on each other and averaged, as with layers in an editor (the owner, 2026-12-24: "siril nó
    chỉ chuyên stack astro - chắc gì đã tốt cho foreground"). All in floating point, so no reading is cut at 0 or left out, and
    a flat divides the light alone. Siril only fills in the two missing colours, once, on the average.
    frames: bare 16-bit files; dark, flat: masters; cuts: the light at which each colour is cut, see _cut_burnt; noise: see _unfold;
    add: written on top, as the other stacks have it. False: not a sensor for this"""
    from concurrent.futures import ThreadPoolExecutor
    hdr = fits.getheader(frames[0])
    at, h, w = _colours(hdr), hdr['NAXIS2'], hdr['NAXIS1']
    m = np.squeeze(fits.getdata(dark)).astype(np.float32) * 65535
    if at is None or hdr['NAXIS'] != 2 or m.shape != (h, w) or h % 2 or w % 2:
        return False
    level = float(np.median(m))
    top = None if cuts is None else np.asarray(cuts, np.float32)[at] + level

    def total(some):
        acc = np.zeros((h, w), np.float32)
        for f in some:
            a = fits.getdata(f, memmap=False).astype(np.float32)
            if top is not None:
                for i in (0, 1):
                    for j in (0, 1):
                        np.minimum(a[i::2, j::2], top[i, j], out=a[i::2, j::2])
            acc += a
        return acc
    with ThreadPoolExecutor(3) as pool:
        a = sum(pool.map(total, (frames[k::3] for k in range(3)))) / len(frames) - m
    base = level if noise else 0.                           # what is left of noise cut at 0 is in the dark too
    warm = m - level
    warm = warm > max(8 * 1.4826 * float(np.median(np.abs(warm[::4, ::4]))), float(np.percentile(warm[::4, ::4], 99)))
    fl = None if flat is None else np.squeeze(fits.getdata(flat)).astype(np.float32)
    for i in (0, 1):
        for j in (0, 1):
            q = a[i::2, j::2].copy()
            near = cv2.medianBlur(q, 5)
            q = np.where(warm[i::2, j::2], near, q)         # a hot point is never as warm in the dark as in the frames
            if noise:
                q = _unfold((q + base)[None], noise, 2.)[0]
            if fl is not None:                              # the way Siril does it: each colour by the middle of the flat
                v = fl[i::2, j::2]
                q = q * float(v[h // 6:h // 3, w // 6:w // 3].mean()) / np.maximum(v, 1e-6)
                if top is not None:                         # a burnt lamp stays white
                    q = np.minimum(q, top[i, j] - level)
            a[i::2, j::2] = q
    sub = Path(d) / 'land_own'
    shutil.rmtree(sub, ignore_errors=True)
    sub.mkdir()
    try:
        low, high = 1024., max(65535., float(a.max()) + 2048)                   # Siril wants 0..1
        for k in ('BZERO', 'BSCALE'):
            hdr.remove(k, ignore_missing=True)
        fits.writeto(sub / 'land.fits', np.clip((a + low) / high, 0, 1).astype(np.float32), hdr)
        siril.run(sub, ['calibrate_single land.fits -debayer -prefix=rgb_'], bits=32, name='land_own.ssf')
        made = sub / 'rgb_land.fits'
        if not made.exists():
            return False
        with fits.open(made, memmap=False) as hl:
            rgb, hdr = np.array(hl[0].data, np.float32), hl[0].header.copy()
        hdr['OWNLAND'], hdr['UNFOLDED'], hdr['STACKCNT'] = True, bool(noise), len(frames)
        fits.writeto(out, ((rgb * high - low + add) / 65535).astype(np.float32), hdr, overwrite=True)
        return True
    except SirilError:                                      # then Siril stacks the land, as before
        return False
    finally:
        shutil.rmtree(sub, ignore_errors=True)


def _rebuild_land(siril, d, frames, good, out, land_mean=False, norm=' -output_norm'):
    """Rebuild a batch's land stack from only the aligned frames `good`, before source frames are unlinked.
    Uses a fresh 1-based contiguous sequence without any stale .seq file. Returns True when rebuilt."""
    if len(good) >= len(frames) or len(good) < 2:
        return False
    sub = Path(d) / 'land_good'
    shutil.rmtree(sub, ignore_errors=True)
    sub.mkdir()
    try:
        for n_, i in enumerate(good, 1):
            _link_or_copy(frames[i], sub / f'land_{n_:05d}.fits')
        siril.run(sub, [f'stack land {_land_how(land_mean)}{norm} -32b -out=land_out'],
                  bits=16, name='land_good.ssf')
        built = sub / 'land_out.fits'
        if not built.exists():
            return False
        built.replace(Path(out))
        return True
    except SirilError:                           # the land made from every frame is still there: better than no picture
        return False
    finally:
        shutil.rmtree(sub, ignore_errors=True)


def _same_batches(ctx, lights, size, land):
    """Free disk decides the batch size, so a run that resumes could cut the frames differently and take the stack of a
    part for the stack of all. The cut is written down: kept while it still fits, else what it made is thrown away."""
    note = ctx.work / 'batches.json'
    key = {'lights': [str(f) for f in lights], 'land_hidden': land}
    try:
        old = json.loads(note.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        old = {}
    if {k: old.get(k) for k in key} == key and old.get('size', 0) <= size:
        return old['size']
    _clean(ctx.work, 'stk_cam_*.fits', 'land_cam*.fits', 'ref.fits')
    note.write_text(json.dumps({**key, 'size': size}), encoding='utf-8')
    return size


def _stack_fields(ctx, p, art, lights):
    """`mosaic`: the frames are sorted by the field they show and each field gets its own stack; `combine` joins them.
    None when they all show one field: then nothing is different from any other set."""
    from . import mosaic
    ctx.log(f'   xem {len(lights)} ảnh chụp mấy ô trời')
    s = mosaic.split(lights, ctx.tools.get('gaia_astro_catalog'), p.get('focal'), p.get('pixelsize'), log=ctx.log)
    for g in s['apart']:
        ctx.log(f"   ! {len(g['files'])} ảnh chụp vùng trời khác, không chạm mosaic ({Path(g['files'][0]).name}…): bỏ qua")
    if s['lost']:
        ctx.log(f"   ! {len(s['lost'])} ảnh ít sao, không rõ thuộc ô nào: bỏ qua "
                f"({', '.join(Path(f).name for f in s['lost'][:3])}{', …' if len(s['lost']) > 3 else ''})")
    if len(s['fields']) < 2:
        ctx.log('   mọi ảnh chụp cùng một ô trời: stack như thường')
        return None
    ctx.log(f"   {len(s['fields'])} ô: " + ', '.join(str(len(g['files'])) for g in s['fields']) + ' ảnh')
    stacks, info, meta = [], [], {}
    q = {k: v for k, v in p.items() if k not in ('mosaic', 'max_frames', 'skip', 'check_frames')}
    for j, g in enumerate(s['fields'], 1):
        ctx.log(f"   -- ô {j}/{len(s['fields'])}: {len(g['files'])} ảnh")
        sub = ctx.work / f'o{j:02d}'
        (sub / 'masters').mkdir(parents=True, exist_ok=True)
        first = ctx.work / 'o01' / 'masters'
        for f in first.glob('*_stacked.fits') if j > 1 else ():      # darks and flats are the same for every field
            if not (sub / 'masters' / f.name).exists():
                _link_or_copy(f, sub / 'masters' / f.name)
        one = st_stack_camera(replace(ctx, work=sub), {**q, 'lights': g['files']}, art)
        meta = meta or one['meta']
        many = len(one['stacks']) > 1
        for i, r in enumerate(one['stacks_info'], 1):
            info.append({**r, 'name': f'Ô {j}' + (f' mẻ {i}' if many else ''), 'ra': g['ra'], 'dec': g['dec']})
        stacks += one['stacks']
    return {'stacks': stacks, 'stacks_aligned': False, 'stacks_info': info, 'meta': meta}


def _own_stack(ctx, d, seq, out):
    """The app's own stack (ownstack.py) of frames that lens.py has aligned -> True when it is there; else Siril stacks them"""
    try:
        from . import ownstack
    except Exception as e:                                  # numba is not there, or may not run on this computer
        ctx.log(f'   ! bộ stack của app không chạy được trên máy này, dùng Siril: {e}')
        return False
    frames = sorted(d.glob(f'r_{seq}_*.fits'))
    if len(frames) < OWN_LEAST:                             # too few to tell what does not belong
        return False
    try:
        lost, facts = ownstack.stack_file(frames, out, lambda v: ctx.log(f'   %% {int(v)} ghép ảnh'))
    except Exception as e:
        ctx.log(f'   ! bộ stack của app gặp lỗi, dùng Siril: {e}')
        return False
    ctx.log(f'   trời: app tự ghép {len(frames)} ảnh, không qua Siril; bỏ {100 * lost:.1f} % số đo lạc; '
            f'ảnh mờ nhất có sao to gấp {facts["soft"].max():.2f} lần ảnh nét nhất')
    return True


OWN_LEAST = 8                  # frames; fewer are left to Siril's median


@stage('stack_camera', version=2)
def st_stack_camera(ctx, p, art):
    lights = _files(p['lights'])
    if p.get('max_frames'):
        lights = lights[:int(p['max_frames'])]
    if not lights:
        raise RuntimeError('không thấy ảnh light nào')
    if p.get('skip'):                                       # frames the user left out
        out = {badframes.same(f) for f in p['skip']}
        left = [f for f in lights if badframes.same(f) not in out]
        if not left:
            raise RuntimeError('mọi ảnh light đều bị bỏ: giữ lại ít nhất một ảnh')
        ctx.log(f'   bỏ {len(lights) - len(left)} ảnh theo lựa chọn, còn {len(left)}')
        lights = left
    found = {}
    if p.get('check_frames') and not p.get('land'):         # only reported: leaving them out is the user's call
        bad = badframes.check(lights, p.get('focal'))
        found = {'suspect': bad}
        if bad:
            ctx.log(f"   ! {len(bad)} ảnh có ánh sáng lạ, nên xem ở trang Kiểm tra khung: "
                    f"{', '.join(Path(b['file']).name for b in bad[:6])}{', …' if len(bad) > 6 else ''}")
    if p.get('mosaic'):
        out = _stack_fields(ctx, p, art, lights)
        if out:
            return {**out, **found}
    cal = {k: _files(p.get(k)) for k in ROLE_KEYS[1:]}
    tif = lights[0].suffix.lower() in TIFF_EXT             # developed by another program: in colour already, its black level is gone
    if tif and any(f.suffix.lower() not in TIFF_EXT for v in (lights, *cal.values()) for f in v):
        raise RuntimeError('ảnh TIF chỉ stack được với dark, flat, bias cũng là TIF')
    ex = {} if lights[0].suffix.lower() in camera.FITS_EXT else camera.read_exif(lights[0])
    cam = p.get('camera') or ex.get('camera') or ''
    masters = ctx.work / 'masters'
    masters.mkdir(exist_ok=True)
    shot = _shot_light(lights, cam, getattr(ctx.siril, 'exe', ''), ctx.log) if p.get('as_shot') else None
    norm = '' if shot else ' -output_norm'
    true = bool(shot and p.get('below_black') and not tif)
    # flats would divide what was added too, unevenly: with them the frames stay as they are
    lift = LIFT if true and (cal['darks'] or cal['bias'] or not shot[0]) and not cal['flats'] else 0
    # half the points of such a dark are the same number, cut off at 0: Siril's usual rejection takes the other half for faults
    cut = true and not shot[0] and bool(cal['darks'] or cal['bias'])
    plain = 'rej s 5 5 -nonorm' if cut else 'rej 3 3 -nonorm'

    def master(kind, files, cal_args='', how=plain):
        out = masters / f'{kind}_stacked.fits'
        if out.exists() or not files:
            return out if out.exists() else None
        d = ctx.work / f'in_{kind}'
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir()
        _put(files, d)
        seq = 'light'
        cmds = _convert_cmds(files)
        if cal_args:
            cmds.append(f'calibrate light {cal_args} -prefix=pp_')
            seq = 'pp_light'
        end = f'stack {seq} {how} -32b -out=../masters/{kind}_stacked'
        ctx.log(f'   master {kind}: {len(files)} frames')
        if true and kind != 'flat':
            if cmds:
                ctx.siril.run(d, cmds, bits=16, name=f'convert_{kind}.ssf')
            _lift(sorted(d.glob('light_*.fit*')), LIFT)
            ctx.siril.run(d, [end], bits=16, name=f'master_{kind}.ssf')
            if out.exists():
                with fits.open(out, memmap=False) as hl:
                    a, hdr = np.array(hl[0].data, np.float32), hl[0].header.copy()
                part = out.with_suffix('.part')
                fits.writeto(part, np.maximum(a - np.float32(LIFT / 65535), 0), hdr, overwrite=True)
                part.replace(out)
        else:
            ctx.siril.run(d, [*cmds, end], bits=16, name=f'master_{kind}.ssf')
        shutil.rmtree(d, ignore_errors=True)
        if not out.exists():
            raise RuntimeError(f'không tạo được master {kind}')
        return out

    m_bias = master('bias', cal['bias'])
    m_dark = master('dark', cal['darks'])
    m_dflat = master('darkflat', cal['darkflats'])
    m_flat = None
    if cal['flats']:
        if m_dflat:
            fcal = '-bias=../masters/darkflat_stacked.fits'
        elif m_bias:
            fcal = '-bias=../masters/bias_stacked.fits'
        elif tif:
            fcal = ''
        else:
            off = None
            if m_dark:
                med = float(np.median(fits.getdata(m_dark)))
                off = int(round(med * 65535 if med <= 1.0 else med))
                src = 'median of the master dark'
            else:
                off = camera.black_level(cam)
                src = f'black level of {cam or "unknown camera"}'
            if off is None:
                ctx.log('   ! flats without bias and unknown black level: flats used uncalibrated')
                fcal = ''
            else:
                ctx.log(f'   flats calibrated with synthetic offset {off} ({src})')
                fcal = f'"-bias=={off}"'
        m_flat = master('flat', cal['flats'], fcal, 'rej 3 3 -norm=mul')
    dark0 = lift + (0. if not shot or m_dark or m_bias else shot[0])   # the black level still in the frames once they are calibrated
    noise = 0.
    if cut:                                      # black taken off in the camera: a dark holds no black level, only noise cut off at 0
        rest = float(np.median(fits.getdata(m_dark or m_bias)[::4, ::4])) * 65535
        dark0, noise = dark0 - (rest if lift else 0), rest / .3989
        ctx.log(f'   máy tự trừ mức đen: nhiễu {noise:.1f} bị máy cắt ở 0, tính lại ánh sáng vùng tối theo đó')

    def cal_cmds():
        """calibration of light_ in the batch folder; returns (commands, resulting sequence name)"""
        a = []
        if m_dark:
            a += ['-dark=../masters/dark_stacked.fits', '-cc=dark 3 3']
        elif m_bias:
            a.append('-bias=../masters/bias_stacked.fits')
        if m_flat:
            a.append('-flat=../masters/flat_stacked.fits')
        if tif:
            return ([f'calibrate light {" ".join(a)} -prefix=pp_'], 'pp_light') if a else ([], 'light')
        if cam.lower().startswith('fujifilm') and (m_dark or m_bias):
            a.append('-fix_xtrans')
        cfa = ['-cfa', '-equalize_cfa'] if m_flat else ['-cfa']
        if m_dark:
            return [f'calibrate light {" ".join(a + cfa)} -debayer -prefix=pp_'], 'pp_light'
        # no darks: find hot/cold pixels on the CFA frames before debayering
        return [f'calibrate light {" ".join(a + cfa)} -prefix=c_',
                'seqfind_cosme_cfa c_light 3 3 -prefix=cc_',
                'calibrate cc_c_light -debayer -prefix=pp_'], 'pp_cc_c_light'

    if tif:
        ctx.log(f'   {len(lights)} ảnh TIF đã có màu sẵn: stack thẳng, không debayer')
    elif not m_dark:
        ctx.log('   no darks: hot pixels are removed by cosmetic correction instead')
    if not m_flat:
        ctx.log('   no flats: vignetting is left to background extraction; dust spots stay')

    n = len(lights)
    rej = 'med -norm=addscale' if n < 8 else ('rej w 3 3 -norm=addscale -weight=wfwhm' if n <= 60
                                              else 'rej g 0.3 0.05 -norm=addscale -weight=wfwhm')
    filt = p.get('stack_filter', '' if n < 15 else '-filter-wfwhm=90% -filter-round=90%')

    # batch size from free disk: a 16-bit debayered frame is ~5-6x the raw file
    for old in [*ctx.work.glob('b_cam_*'), ctx.work / 'refpick']:         # left by a run that was stopped or failed
        shutil.rmtree(old, ignore_errors=True)
    est = lights[0].stat().st_size * (6 if lights[0].suffix.lower() in camera.RAW_EXT else 2 if tif else 3)
    free = shutil.disk_usage(ctx.work).free
    size = int(p.get('batch_size') or max(15, int(free * 0.45 / (2.5 * est))))
    if p.get('land') and not p.get('batch_size') and n * 3 * est <= .7 * free:
        size = max(size, n)                  # with land in the frame one batch is best: it needs three copies of each frame
    size = _same_batches(ctx, lights, size, bool(p.get('land')))
    batches = _chunk(lights, size)
    ctx.log(f'   {cam or "camera"}: {n} lights, {len(batches)} batch(es) of up to {size}; '
            f'darks {len(cal["darks"])}, flats {len(cal["flats"])}, bias {len(cal["bias"])}, '
            f'dark-flats {len(cal["darkflats"])}')

    def make_land(d, frames, j):
        """the app's own stack of the land -> True when it is there"""
        out = ctx.work / f'land_cam_{j:02d}.fits'
        if not (true and m_dark and p.get('land') and p.get('land_mean') and lights[0].suffix.lower() in camera.RAW_EXT):
            return False
        return own_land(ctx.siril, d, frames, out, m_dark, m_flat, shot[2], noise, dark0)

    def prepare(d, files, start, j=0):
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir()
        _put(files, d, start)
        cmds, seq = cal_cmds()
        if _convert_cmds(files):
            ctx.siril.run(d, _convert_cmds(files, start), bits=16, name='convert.ssf')
        _clean(d, 'raw_*')
        if j:
            (ctx.work / f'land_cam_{j:02d}.fits').unlink(missing_ok=True)
            if make_land(d, sorted(d.glob('light_*.fit*')), j):
                ctx.log(f'   mặt đất: app tự lấy trung bình {len(files)} ảnh, không qua Siril')
        if lift:
            _lift(sorted(d.glob('light_*.fit*')), lift)
        if cmds:
            ctx.siril.run(d, cmds, bits=16, name='calibrate.ssf')
            _clean(d, 'light_*', 'c_light_*', 'cc_c_light_*')
        if shot and shot[2] is not None:
            _cut_burnt(sorted(d.glob(f'{seq}_*.fit*')), shot[2] + dark0)
        return seq

    def land_stack(d, seq, j, ref=None):
        """a fixed tripod: the same frames stacked without following the stars keep the land sharp; then the land is
        hidden in every frame, so that lamps on the ground, which do not move, are not taken for stars when they are aligned"""
        if not p.get('land'):
            return []
        out = ctx.work / f'land_cam_{j:02d}.fits'
        if not out.exists():
            how = _land_how(p.get('land_mean'))
            ctx.siril.run(d, [f'stack {seq} {how}{norm} -32b -out=../{out.stem}'], bits=16, name='land.ssf')
        if p.get('lens_align'):                  # own alignment needs the land's outline only, or nothing when it is not found
            return []
        return hide_land(d, seq, out, ref) if out.exists() else []

    def land_outline(d, seq, land_file):
        """-> True where there is land, in the row order of the files; None when no line was found"""
        if p.get('guess_land') is False:         # new projects: the user paints the land, the app does not look for it
            return None
        from scipy.spatial import cKDTree

        from . import milkyway
        from .imageio import load_fits_rgb
        from .widesolve import detect
        frames = sorted(d.glob(f'{seq}_*.fit*'))
        a = load_fits_rgb(land_file)
        h, w = a.shape[:2]

        def stars(f):
            o = load_fits_rgb(f)
            return detect(cv2.resize(o.mean(2), (w // 2, h // 2), interpolation=cv2.INTER_AREA).astype(np.float32) * 65535,
                          5000)[:, :2] * 2
        s0, s1 = stars(frames[len(frames) // 2]), stars(frames[0])
        moving = s0[cKDTree(s1).query(s0)[0] > 4] if len(s1) else s0           # lamps stand still, stars do not
        row, clear = milkyway.skyline(a, moving / [w, h])
        env = milkyway.star_floor(moving, w, h, slack=0)
        if env is not None:                       # hide too much rather than too little: what is hidden only loses stars
            row = np.minimum(row, env)
        known = np.flatnonzero(np.isfinite(row))
        if not len(known):
            ctx.log('   ! không tách được đất trước khi căn sao')
            return None
        # a column where the line was not found takes it from its neighbours, else its land would stay in view
        x = np.interp(np.arange(w), known * w / milkyway.COLS, row[known] * h)
        lift = max(3, int(.012 * h))
        land = np.flipud(np.arange(h)[:, None] > x[None] - lift)                 # FITS rows bottom-up
        if land.mean() > .7:
            ctx.log('   ! không tách được đất trước khi căn sao')
            return None
        ctx.log(f'   đất che {100 * land.mean():.0f} % khung khi đo phép căn sao (đèn dưới đất không bị tưởng là sao)')
        return land

    def land_again(d, frames, files, good, land_file, j):
        """the land from the frames that fit only: the others may be shaken"""
        if not 2 <= len(good) < len(files):
            return False
        if not fits.getheader(land_file).get('OWNLAND'):
            return _rebuild_land(ctx.siril, d, frames, good, land_file, p.get('land_mean'), norm)
        sub = d / 'land_bare'
        shutil.rmtree(sub, ignore_errors=True)
        sub.mkdir()
        try:
            _put([files[i] for i in good], sub)
            ctx.siril.run(sub, _convert_cmds(files), bits=16, name='convert_land.ssf')
            return make_land(d, sorted(sub.glob('light_*.fit*')), j)
        except SirilError:                       # the land made from every frame is still there
            return False
        finally:
            shutil.rmtree(sub, ignore_errors=True)

    def hide_land(d, seq, land_file, ref=None):
        land = land_outline(d, seq, land_file)
        if land is None:
            return []
        frames = sorted(d.glob(f'{seq}_*.fit*'))
        keep = d / 'with_land'
        keep.mkdir(exist_ok=True)
        saved = []
        for f in frames:
            with fits.open(f, memmap=False) as hl:
                hdr, x3 = hl[0].header.copy(), np.array(hl[0].data)
            f.replace(keep / f.name)
            saved.append(keep / f.name)
            for c in range(x3.shape[0] if x3.ndim == 3 else 0):
                x3[c][land] = np.median(x3[c][~land])
            fits.writeto(f, x3, hdr, overwrite=True)
        if ref:                                  # the shared reference takes slot 1, its land hidden like the others'
            first = d / f'{seq}_00001.fits'
            shutil.copyfile(ref, keep / first.name)
            with fits.open(ref, memmap=False) as hl:
                hdr, x3 = hl[0].header.copy(), np.array(hl[0].data)
            for c in range(x3.shape[0]):
                x3[c][land] = np.median(x3[c][~land])
            fits.writeto(first, x3, hdr, overwrite=True)
            saved.append(keep / first.name)
        return saved

    def when(files):
        """time of each frame in seconds, or its place in the row when a file does not tell"""
        from datetime import datetime
        try:
            t = [datetime.strptime(camera.read_exif(f)['date'][:19], '%Y:%m:%d %H:%M:%S').timestamp() for f in files]
            return t if len(set(t)) == len(t) else None
        except (KeyError, ValueError, TypeError, OSError):
            return None

    def lens_align(d, seq, files, j, sky=None):
        """Every frame bent onto the reference by its own stars (lens.py): one flat transform for the whole frame leaves trails
        towards the edges of a wide lens. Writes r_<seq>_*; False = too few frames fit, nothing written.
        sky: what the reference pick of a set in batches found"""
        from concurrent.futures import ThreadPoolExecutor

        from . import lens
        frames = sorted(d.glob(f'{seq}_*.fit*'))
        if len(frames) != len(files):
            return False
        land_file = ctx.work / f'land_cam_{j:02d}.fits'
        land = sky['land'] if sky else land_outline(d, seq, land_file) if land_file.exists() else None
        with ThreadPoolExecutor(3) as pool:
            lists = list(pool.map(lambda f: lens.find_stars(fits.getdata(f), land), frames))
        t = [times[f] for f in files]
        if p.get('guess_land') is False:
            lists = lens.moving_only(lists, t, ctx.log)
        h, w = fits.getheader(frames[0])['NAXIS2'], fits.getheader(frames[0])['NAXIS1']
        if sky:
            ref_stars, t_ref, known = sky['stars'], sky['t'], sky['known']
        else:
            mid = range(len(files) // 3, max(len(files) // 3 + 1, len(files) - len(files) // 3))
            i0 = max(mid, key=lambda i: (len(lists[i]) // 50, -abs(i - len(files) // 2)))
            ref_stars, t_ref, known = lists[i0], t[i0], ()
        if len(ref_stars) < 40:
            return False
        maps, note = lens.follow_stars(ref_stars, lists, t, t_ref, w, h, known, ctx.log)
        good = [i for i, m in enumerate(maps) if m]
        if j == 0:                                         # the reference pick: only its maps are wanted
            return {'land': land, 'stars': ref_stars, 't': t_ref, 'known': [(t[i], maps[i]) for i in good]}
        # a later part has to land on the same reference: whatever fits is used, there is no other way of aligning it
        if len(good) < (3 if sky else max(3, .6 * len(files))):
            ctx.log(f'   ! chỉ {len(good)}/{len(files)} ảnh khớp sao theo cách bù méo ống kính: dùng cách căn thường')
            return False
        ctx.log(f'   căn sao có bù méo ống kính: {len(good)}/{len(files)} ảnh khớp; ' +
                (f'bỏ {", ".join(files[i].name for i in range(len(files)) if not maps[i])}' if len(good) < len(files)
                 else f'ảnh đầu {note[0]} điểm ảnh, ảnh cuối {note[-1]}'))
        if len(good) < len(files) and land_file.exists() and land_again(d, frames, files, good, land_file, j):
            ctx.log(f'   dựng lại ảnh mặt đất từ {len(good)} ảnh khớp sao')
        hot = None
        if not m_dark and land_file.exists():
            ends = min(good, key=lambda i: t[i]), max(good, key=lambda i: t[i])
            hot = lens.hot_points(fits.getdata(land_file, memmap=False), maps[ends[0]], maps[ends[1]], land)
            ctx.log(f'   xoá {cv2.connectedComponents(hot.astype(np.uint8))[0] - 1} điểm nóng đứng yên trên nền trời')
        for n_, i in enumerate(good, 1):
            with fits.open(frames[i], memmap=False) as hl:
                hdr, x3 = hl[0].header.copy(), np.array(hl[0].data)
            fits.writeto(d / f'r_{seq}_{n_:05d}.fits', lens.warp(lens.without(x3, hot), maps[i]), hdr, overwrite=True)
            frames[i].unlink()
        return True

    # without Siril's own registration there are no star sizes to weigh the frames by
    rej_own = rej.replace('wfwhm', 'noise')
    own = bool(p.get('own_stack') and shot)      # in the numbers of the frames, as `as_shot` wants them
    times = {}
    if p.get('land') and p.get('lens_align'):
        t = None if lights[0].suffix.lower() in camera.FITS_EXT else when(lights)
        times = dict(zip(lights, t or [float(i) for i in range(n)]))
    stacks, info = [], []
    if len(batches) == 1:
        out = ctx.work / 'stk_cam_01.fits'
        if n == 1 and not out.exists():              # a field of a mosaic taken with one exposure: nothing to stack
            d = ctx.work / 'b_cam_01'
            seq = prepare(d, lights * 2, 1)             # Siril knows no sequence of one frame: the same frame twice
            _one_frame(d / f'{seq}_00001.fits', out)
            shutil.rmtree(d, ignore_errors=True)
        if not out.exists():
            d = ctx.work / 'b_cam_01'
            seq = prepare(d, lights, 1, 1)
            saved = land_stack(d, seq, 1)
            bent = bool(times) and lens_align(d, seq, lights, 1)
            if not bent:
                if times and (ctx.work / 'land_cam_01.fits').exists():
                    saved = hide_land(d, seq, ctx.work / 'land_cam_01.fits')
                ctx.siril.run(d, [f'register {seq} -2pass'], bits=16, name='register.ssf')
                for f in saved:                          # the alignment was measured on frames without land; it moves the real ones
                    f.replace(d / f.name)
                ctx.siril.run(d, [f'seqapplyreg {seq} -interp=lanczos4 {filt}'.strip()], bits=16, name='applyreg.ssf')
            _clean(d, f'{seq}_*')
            if not (own and bent and _own_stack(ctx, d, seq, out)):
                ctx.siril.run(d, [f'stack r_{seq} {rej_own if bent else rej}{norm} -32b -out=../stk_cam_01'], bits=16, name='stack.ssf')
            shutil.rmtree(d, ignore_errors=True)
        stacks.append(str(out))
        info.append({'file': str(out), 'filter': '', 'frames': n})
    else:
        ref = ctx.work / 'ref.fits'
        sky = None
        if not ref.exists() or times:                    # with times the sample also tells how the sky moved: needed on every run
            k = min(30, n)
            sample = [lights[int(i * (n - 1) / max(1, k - 1))] for i in range(k)]
            d = ctx.work / 'refpick'
            seq = prepare(d, sample, 1)
            if times:
                ctx.siril.run(d, [f'stack {seq} rej none -nonorm{norm} -32b -out=../land_cam_00'], bits=16, name='land.ssf')
                sky = lens_align(d, seq, sample, 0) or None
                (ctx.work / 'land_cam_00.fits').unlink(missing_ok=True)
        if not ref.exists() and sky is None:
            ctx.siril.run(d, [f'register {seq} -2pass'], bits=16, name='register.ssf')
            line = next(l for l in (d / f'{seq}_.seq').read_text().splitlines() if l.startswith("S '"))
            idx = int(line.split()[6]) + 1
            shutil.copyfile(sorted(d.glob(f'{seq}_*.fits'))[idx - 1], ref)
            ctx.log(f'   reference: sample frame {idx} of {k} ({sample[idx - 1].name})')
        shutil.rmtree(ctx.work / 'refpick', ignore_errors=True)
        for j, files in enumerate(batches, 1):
            out = ctx.work / f'stk_cam_{j:02d}.fits'
            if not out.exists():
                ctx.log(f'   batch {j}/{len(batches)}: {len(files)} frames')
                d = ctx.work / f'b_cam_{j:02d}'
                seq = prepare(d, files, 2, j)                     # slot 1 = the shared reference
                saved = land_stack(d, seq, j, ref)
                if times and sky is None and (ctx.work / f'land_cam_{j:02d}.fits').exists():
                    saved = hide_land(d, seq, ctx.work / f'land_cam_{j:02d}.fits', ref)
                (d / f'{seq}_.seq').unlink(missing_ok=True)
                bent = sky is not None and lens_align(d, seq, files, j, sky)
                if sky is not None and not bent:             # another way of aligning means another reference: the parts would not fit
                    raise RuntimeError(f'mẻ {j} có quá ít ảnh khớp sao. Bỏ bớt ảnh mây, ảnh rung rồi chạy lại')
                if bent:
                    pass
                elif saved:                    # measured without the land, then applied to the real frames, onto the reference
                    ctx.siril.run(d, [f'setref {seq} 1', f'register {seq} -2pass'], bits=16, name='register.ssf')
                    for f in saved:
                        f.replace(d / f.name)
                    ctx.siril.run(d, [f'setref {seq} 1', f'seqapplyreg {seq} -interp=lanczos4'], bits=16, name='applyreg.ssf')
                else:
                    shutil.copyfile(ref, d / f'{seq}_00001.fits')
                    ctx.siril.run(d, [f'setref {seq} 1', f'register {seq} -interp=lanczos4'], bits=16, name='register.ssf')
                got = len(list(d.glob(f'r_{seq}_*.fits'))) - (0 if bent else 1)
                if got < len(files):
                    ctx.log(f'   ! mẻ {j}: chỉ canh sao được {got}/{len(files)} ảnh')
                if got < 3:
                    raise RuntimeError(f'mẻ {j} chỉ canh sao được {max(got, 0)}/{len(files)} ảnh. Dọn thêm chỗ trống trên ổ đĩa '
                                       'để ghép một mẻ, hoặc bỏ bớt ảnh mây, ảnh rung')
                _clean(d, f'{seq}_*')
                if not (own and bent and _own_stack(ctx, d, seq, out)):
                    ctx.siril.run(d, [f'stack r_{seq} {rej_own}{norm} -32b -out=../stk_cam_{j:02d}'] if bent else
                                     [f'unselect r_{seq} 1 1',
                                      f'stack r_{seq} {rej}{norm} -32b -filter-included {filt}'
                                      f' -out=../stk_cam_{j:02d}'], bits=16, name='stack.ssf')
                shutil.rmtree(d, ignore_errors=True)
                if not out.exists():
                    raise RuntimeError(f'batch {j} was not stacked')
            stacks.append(str(out))
            info.append({'file': str(out), 'filter': '', 'frames': len(files)})

    land = None
    if p.get('land'):
        parts = [(ctx.work / f'land_cam_{j:02d}.fits', len(b)) for j, b in enumerate(batches, 1)]
        parts = [(f, k) for f, k in parts if f.exists()]
        if parts:
            land = ctx.work / 'land_cam.fits'
            if not land.exists():
                with fits.open(parts[0][0]) as hd:
                    hdr = hd[0].header.copy()
                acc = sum(fits.getdata(f).astype(np.float32) * k for f, k in parts) / sum(k for _, k in parts)
                fits.writeto(land, acc.astype(np.float32), hdr, overwrite=True)
            if shot:
                _in_light(land, dark0, shot[1], noise)
            camera.upright_fits(str(land), p.get('orient'), ctx.log)
        else:
            ctx.log('   ! the land stack was not made: the land comes from the star-aligned stack')
    for s in stacks:
        if shot:
            _in_light(s, dark0, shot[1], noise)
        camera.upright_fits(s, p.get('orient'), ctx.log)
    meta = {'camera': cam, 'focal': p.get('focal') or ex.get('focal'),
            'pixelsize': p.get('pixelsize') or camera.pixel_size(cam), 'sensor': p.get('sensor') or camera.spcc_sensor(cam),
            'exposure': ex.get('exposure'), 'iso': ex.get('iso'), 'target': p.get('target')}
    if p.get('ra') is not None and p.get('dec') is not None:
        meta['ra'], meta['dec'] = float(p['ra']), float(p['dec'])
    elif p.get('target'):
        hit = camera.lookup(p['target'])
        if hit:
            meta['ra'], meta['dec'] = hit[0], hit[1]
            ctx.log(f'   target {p["target"]} -> {hit[2]} RA {hit[0]:.3f} Dec {hit[1]:.3f}')
        else:
            ctx.log(f'   ! target "{p["target"]}" not found in the Messier/NGC/IC catalogues')
    if tif and has_profile(lights[0]):               # real colours already: no camera matrix on top (colour.py)
        meta['colour_done'] = True
    meta['light'] = bool(shot) or None               # 1 = a burnt pixel, 0 = no light
    meta['below_black'] = bool(lift) or None         # its noise goes below 0, nothing was cut off
    meta = {k: v for k, v in meta.items() if v not in (None, '')}
    out = {'stacks': stacks, 'stacks_aligned': True, 'stacks_info': info, 'meta': {**art.get('meta', {}), **meta}, **found}
    if land is not None:
        out['land_stack'] = str(land)
    return out
