"""stack_camera: DSLR / mirrorless RAW (or CFA FITS, or TIFFs already in colour) with any mix of darks, flats, bias, dark-flats.

Masters are built first. Lights are opened, calibrated, laid on each other and stacked (frames.py, ownstack.py); large sets run
in batches laid onto one shared reference frame (bounded disk use), then `combine` merges them."""
import json
import shutil
import threading
from dataclasses import replace
from pathlib import Path

import cv2
import numpy as np
from astropy.io import fits

from . import badframes, camera, flashes, frames, scan
from .imageio import TIFF_EXT, has_profile, read_tiff_linear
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


class _Share:
    """How far a set of batches is, for the window. Every kind of work has its own stretch of a batch, and every batch its own of the
    whole, by its frames: the number never goes back. sizes: frames of each batch. The stretches are the time that 11 RAW files of
    24 MP took (2026-12-25)"""
    PARTS = {'open': (0, 4, 'mở ảnh gốc'), 'clean': (4, 45, 'hiệu chỉnh từng ảnh'), 'land': (45, 56, 'ghép mặt đất'),
             'stars': (56, 61, 'tìm sao'), 'lay': (61, 86, 'xếp các ảnh chồng khít theo sao'), 'stack': (86, 100, 'ghép ảnh')}

    def __init__(self, log, sizes):
        self.log, self.sizes, self.at, self.last, self.lock = log, sizes, 0, (-1, ''), threading.Lock()

    def __call__(self, part, v=0.):
        lo, hi, what = self.PARTS[part]
        before, all_ = sum(self.sizes[:self.at]), max(1, sum(self.sizes))
        k = int((100 * before + (lo + (hi - lo) * min(max(v, 0.), 1.)) * self.sizes[self.at]) / all_)
        with self.lock:                                    # frames are worked on by several threads
            if k >= self.last[0] + (0 if what != self.last[1] else 2):
                self.last = k, what
                self.log(f'   %% {k} {what}')


def _put(files, d, start=1, tell=None):
    """The frames as d/light_NNNNN.fits, 16-bit: a FITS frame is linked (same disk) or copied, a RAW file opened as the sensor read
    it, a TIFF written linear in three planes, bottom row first"""
    if files[0].suffix.lower() in camera.RAW_EXT:
        return frames.open_raw(files, d, 'light', start, tell=tell)
    out = []
    for i, f in enumerate(files, start):
        out.append(d / f'light_{i:05d}.fits')
        if f.suffix.lower() in TIFF_EXT:
            a = (np.clip(read_tiff_linear(f), 0, 1) * 65535 + .5).astype(np.uint16)
            fits.writeto(out[-1], np.flipud(a).transpose(2, 0, 1), overwrite=True)
        else:
            _link_or_copy(f, out[-1])
        if tell:
            tell(len(out) / len(files))
    return out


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


def _stack_land(some, out, land_mean, full, left=None):
    """The frames as they lie, not following the stars. land_mean: a plain mean, like Sequator's frozen ground; clouds drift from frame
    to frame and a rejection cuts them into blotches with rainbow edges. full: see frames.finish. left: what stays out of each frame
    (flashes.py), or None"""
    if land_mean and left:
        flashes.land_mean(some, left, out)
    else:
        frames.average(some, out, clip=0. if land_mean else 3., norm=None if land_mean else 'add', zero=False)
    if full:
        frames.finish(out, False, True)


def _shot_light(files, cam, log, own_black=False):
    """`as_shot`: a stack in the light of the frames, nothing guessed from its brightest or darkest pixel.
    -> black level and light of a burnt pixel in the numbers of the file, and the light at which each colour is cut, so that a
    burnt pixel is white; None: files that do not tell. own_black: see camera.raw_black"""
    ext = files[0].suffix.lower()
    if ext in TIFF_EXT:
        return 0., 65535., None
    if ext not in camera.RAW_EXT:
        return None
    from . import colour
    black = camera.raw_black(files[0], own_black)
    black = float((camera.black_level(cam) or 0) if black is None else black)
    white = camera.white_level(files[0]) or 16383
    level = .93 * 2 ** next((b for b in (12, 14, 16) if white < 1.25 * 2 ** b), 16) - black
    got = colour.maker(str(files[0]), {'camera': cam}, lambda *_: None)
    log(f'   ánh sáng giữ đúng như file RAW: trừ mức đen {black:.0f} của máy, cháy sáng ở {level + black:.0f}')
    return black, level, level / np.asarray(got[0], np.float32) if got else None


def _cut_burnt(some, cuts):
    """A lamp in drifting fog is burnt in some frames only. Cut to white frame by frame, as every RAW converter does: the mean of
    readings cut at one number for all three colours is pink. some: 16-bit files in colour; changed in place"""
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
        list(pool.map(one, some))


def _cut_at_zero(files):
    """files: darks or bias. Did the camera take its black level off itself, so that the noise below it is gone (Nikon D4: over half of the
    points are 0)? A black level of 0 alone does not say so: a Pentax K10D or a Sony A350 stands a few numbers above it"""
    from . import raw
    try:
        return bool((raw.read(files[0])[0][::3, ::3] == 0).mean() > .2)
    except (OSError, ValueError):                           # no RAW file: as before
        return True


LIFT = 256                     # added to every reading of the lights before the dark is taken off


def _lift(some, by):
    """Cameras that take their black level off themselves (Nikon D4) have 0 in over half of the points of a dark. Taken off night land,
    as dark as the noise, it leaves most readings below 0: cut to 0, red and blue, the weakest, came out up to 5 times too bright, a
    purple hill. So the lights are lifted first. some: 16-bit files, one channel; written anew, since a file may be a link to the user's own"""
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
        list(pool.map(one, some))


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


def own_land(some, out, dark, flat=None, cuts=None, noise=0., add=0., left=None):
    """The land of a fixed tripod: frames laid on each other and averaged, as with layers in an editor. All in floating point, so no
    reading is cut at 0 or left out, and a flat divides the light alone. The two missing colours are filled in once, on the average.
    some: bare 16-bit files; dark, flat: masters; cuts: the light at which each colour is cut, see _cut_burnt; noise: see _unfold;
    add: written on top, as the other stacks have it; left: what stays out of each frame (flashes.py). False: not a sensor for this"""
    from concurrent.futures import ThreadPoolExecutor

    from .debayer import debayer
    hdr = fits.getheader(some[0])
    at, h, w = _colours(hdr), hdr['NAXIS2'], hdr['NAXIS1']
    m = np.squeeze(fits.getdata(dark)).astype(np.float32) * 65535
    if at is None or hdr['NAXIS'] != 2 or m.shape != (h, w) or h % 2 or w % 2:
        return False
    level = float(np.median(m))
    top = None if cuts is None else np.asarray(cuts, np.float32)[at] + level

    def total(part):
        acc = flashes.Mean(flip=True)
        for f, q in part:
            a = fits.getdata(f, memmap=False).astype(np.float32)
            if top is not None:
                for i in (0, 1):
                    for j in (0, 1):
                        np.minimum(a[i::2, j::2], top[i, j], out=a[i::2, j::2])
            acc.add(a, q)
        return acc
    pairs = list(zip(some, left or [None] * len(some)))
    with ThreadPoolExecutor(3) as pool:
        a = flashes.joined(list(pool.map(total, (pairs[k::3] for k in range(min(3, len(pairs))))))) - m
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
            if fl is not None:                              # each colour by the middle of the flat
                v = fl[i::2, j::2]
                q = q * float(v[h // 6:h // 3, w // 6:w // 3].mean()) / np.maximum(v, 1e-6)
                if top is not None:                         # a burnt lamp stays white
                    q = np.minimum(q, top[i, j] - level)
            a[i::2, j::2] = q
    low = 1024.                                             # readings below 0 are kept through the debayering, which takes none
    rgb = debayer(a + low, at) - low
    for k in ('BZERO', 'BSCALE', 'BAYERPAT', 'XBAYROFF', 'YBAYROFF'):
        hdr.remove(k, ignore_missing=True)
    hdr['OWNLAND'], hdr['UNFOLDED'], hdr['STACKCNT'] = True, bool(noise), len(some)
    fits.writeto(out, ((rgb + add) / 65535).astype(np.float32), hdr, overwrite=True)
    return True


def one_light(note, home, file, d):
    """One light frame calibrated as the stack had it -> 3 x h x w as it lies in the files, light: 0 = none, 1 = a burnt pixel.
    note: what st_stack_camera wrote into frames.json, in folder home; d: a folder for its files, removed again"""
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    try:
        some = _put([Path(file)], d)
        if note['lift']:
            _lift(some, note['lift'])
        m = {k: home / 'masters' / f'{k}_stacked.fits' if note[k] else None for k in ('dark', 'bias', 'flat')}
        if not note['tif'] or any(m.values()):
            some = frames.calibrate(some, lambda f: d / f'pp_{f.name}', dark=m['dark'], bias=None if m['dark'] else m['bias'], flat=m['flat'],
                                    search=not m['dark'] and not note['tif'], keep=False, under=note.get('under') or 0.)
        if note['cuts']:
            _cut_burnt(some, np.array(note['cuts']))
        a = fits.getdata(some[0], memmap=False).astype(np.float32) - np.float32(note['black'])
        if note['noise']:
            a = _unfold(a, note['noise'])
        return a / np.float32(note['level'])
    finally:
        shutil.rmtree(d, ignore_errors=True)


def _rebuild_land(some, good, out, land_mean=False, full=True, left=None):
    """The land stack of a batch again, from only the aligned frames `good`, before the frames are deleted. True when rebuilt"""
    if len(good) >= len(some) or len(good) < 2:
        return False
    try:
        _stack_land([some[i] for i in good], out, land_mean, full, left and [left[i] for i in good])
        return True
    except (OSError, RuntimeError, ValueError):  # the land made from every frame is still there: better than no picture
        return False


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
    _clean(ctx.work, 'stk_cam_*.fits', 'land_cam*.fits', 'ref.fits', 'maps_*.json')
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


def _join(ctx, some, out, full, share, wide=False, lean=False):
    """aligned frames -> the stack; full: see frames.finish"""
    share('stack')
    frames.stack(some, out, lambda v: share('stack', v / 100), full=full, log=ctx.log, wide=wide, lean=lean)
    if lean:
        frames.count_cover(some, out)


DARK_FLAT = .1                  # of the range of the camera. Sony A7 III, flats at 1/8000 s: 18 % was fine, 0.7 to 8 % left coloured corners


def _flat_light(master, raw):
    """how bright the middle of the flats is, 1 = a burnt pixel; None: the file does not say what burnt is"""
    white = camera.white_level(raw) if raw.suffix.lower() in camera.RAW_EXT else None
    if not white:
        return None
    a = fits.getdata(master)
    h, w = a.shape[-2:]
    mid = float(np.median(a[..., int(.45 * h):int(.55 * h), int(.45 * w):int(.55 * w)]))
    black = camera.raw_black(raw, True) or 0
    return mid * (65535 if mid <= 1 else 1) / max(white - black, 1)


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
    for kind, files in (('light', lights), *((k[:-1] if k != 'bias' else k, v) for k, v in cal.items() if v)):
        odd = scan.other_size(files, () if kind == 'light' else lights)
        if odd:                                            # said at once and in words, not by numpy after a minute of work
            name, first = next(iter(odd.items()))
            raise RuntimeError(f'ảnh {kind} của {name} (ví dụ {Path(first).name}) có cỡ khung khác các ảnh còn lại nên không ghép chung được. '
                               'Bỏ các ảnh đó ra ở trang Nhập ảnh rồi chạy lại')
    ex = {} if lights[0].suffix.lower() in camera.FITS_EXT else camera.read_exif(lights[0])
    cam = p.get('camera') or ex.get('camera') or ''
    masters = ctx.work / 'masters'
    masters.mkdir(exist_ok=True)
    own_black = bool(p.get('file_black'))        # new projects: the black level of the file itself, not one number for the maker
    shot = _shot_light(lights, cam, ctx.log, own_black) if p.get('as_shot') else None
    full = not shot                              # older projects: the stack is scaled to 0..1
    true = bool(shot and p.get('below_black') and not tif)
    # flats would divide what was added too, unevenly: with them the frames stay as they are
    lift = LIFT if true and (cal['darks'] or cal['bias'] or not shot[0]) and not cal['flats'] else 0
    # half the points of such a dark are the same number, cut off at 0: the usual rejection takes the other half for faults
    cut = true and not shot[0] and bool(cal['darks'] or cal['bias'])
    if cut and camera.raw_black(lights[0]):      # 0 is LibRaw's word for this file, the table had another number
        cut = _cut_at_zero(cal['darks'] or cal['bias'])

    def master(kind, files, bias=None, take=0.):
        out = masters / f'{kind}_stacked.fits'
        if out.exists() or not files:
            return out if out.exists() else None
        d = ctx.work / f'in_{kind}'
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir()
        ctx.log(f'   master {kind}: {len(files)} frames')
        some = _put(files, d)
        if bias or take:
            some = frames.calibrate(some, lambda f: d / f'pp_{f.name}', bias=bias, take=take, colour=False, keep=False)
        if kind == 'flat':
            frames.average(some, out, norm='mul')
        else:
            frames.average(some, out, clip=5. if cut else 3., winsor=not cut)
        shutil.rmtree(d, ignore_errors=True)
        if not out.exists():
            raise RuntimeError(f'không tạo được master {kind}')
        return out

    m_bias = master('bias', cal['bias'])
    m_dark = master('dark', cal['darks'])
    m_dflat = master('darkflat', cal['darkflats'])
    m_flat = None
    if cal['flats']:
        fcal = {}
        if m_dflat or m_bias:
            fcal = {'bias': m_dflat or m_bias}
        elif not tif:
            off = None
            if m_dark:
                med = float(np.median(fits.getdata(m_dark)))
                off = int(round(med * 65535 if med <= 1.0 else med))
                src = 'median of the master dark'
            else:
                off = camera.raw_black(cal['flats'][0], True) if own_black and cal['flats'][0].suffix.lower() in camera.RAW_EXT else camera.black_level(cam)
                src = f'black level of {cam or "unknown camera"}'
            if off is None:
                ctx.log('   ! flats without bias and unknown black level: flats used uncalibrated')
            else:
                ctx.log(f'   flats calibrated with synthetic offset {off} ({src})')
                fcal = {'take': off}
        m_flat = master('flat', cal['flats'], **fcal)
        lit = _flat_light(m_flat, cal['flats'][0]) if fcal else None
        if lit is not None:
            found['flat_light'] = round(lit, 4)
            if lit < DARK_FLAT:
                ctx.log(f'   ! flat quá tối, chỉ {100 * lit:.1f} % dải sáng của máy: góc ảnh dễ lệch sáng và loang màu. Lần sau chụp flat sáng khoảng một nửa')
    under = 0.
    if own_black and m_flat and not m_dark and not m_bias and lights[0].suffix.lower() in camera.RAW_EXT:
        # nothing took the black level off the lights: divided by the flat with it, dark corners came out nearly 4 times too bright
        under = float(shot[0] if shot else camera.raw_black(lights[0], True) or 0)
        if under:
            ctx.log(f'   có flat mà không có dark, bias: flat chỉ bù phần ánh sáng trên mức đen {under:.0f} của máy')
    dark0 = lift + (0. if not shot or m_dark or m_bias else shot[0])   # the black level still in the frames once they are calibrated
    noise = 0.
    if cut:                                      # black taken off in the camera: a dark holds no black level, only noise cut off at 0
        rest = float(np.median(fits.getdata(m_dark or m_bias)[::4, ::4])) * 65535
        dark0, noise = dark0 - (rest if lift else 0), rest / .3989
        ctx.log(f'   máy tự trừ mức đen: nhiễu {noise:.1f} bị máy cắt ở 0, tính lại ánh sáng vùng tối theo đó')


    if tif:
        ctx.log(f'   {len(lights)} ảnh TIF đã có màu sẵn: stack thẳng, không debayer')
    elif not m_dark:
        ctx.log('   no darks: hot pixels are removed by cosmetic correction instead')
    if not m_flat:
        ctx.log('   no flats: vignetting is left to background extraction; dust spots stay')

    n = len(lights)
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

    lamps = {}
    if p.get('lamps_out') and p.get('land') and p.get('land_mean') and lights[0].suffix.lower() in camera.RAW_EXT and \
            not (ctx.work / 'land_cam.fits').exists():
        lamps = flashes.for_land(lights, ctx.log, int(p['lamps_out']) > 1, own_black)            # a torch, a car: only where they lit the land, only in those frames

    def left_out(files):
        return [lamps.get(f) for f in files] if any(lamps.get(f) is not None for f in files) else None

    def make_land(some, j, files):
        """the app's own stack of the land -> True when it is there"""
        out = ctx.work / f'land_cam_{j:02d}.fits'
        if not (true and m_dark and p.get('land') and p.get('land_mean') and lights[0].suffix.lower() in camera.RAW_EXT):
            return False
        return own_land(some, out, m_dark, m_flat, shot[2], noise, dark0, left_out(files))

    def prepare(d, files, start, j=0):
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir()
        some = _put(files, d, start, lambda v: share('open', v))
        if j:
            (ctx.work / f'land_cam_{j:02d}.fits').unlink(missing_ok=True)
            if make_land(some, j, files):
                ctx.log(f'   mặt đất: app lấy trung bình {len(files)} ảnh')
        if lift:
            _lift(some, lift)
        if tif and not (m_dark or m_bias or m_flat):
            return 'light'
        # without darks, hot and cold points are looked for in each frame, before the missing colours are worked out
        share('clean')
        some = frames.calibrate(some, lambda f: d / f'pp_{f.name}', dark=m_dark, bias=None if m_dark else m_bias, flat=m_flat,
                                search=not m_dark and not tif, keep=False, tell=lambda v: share('clean', v), under=under)
        if shot and shot[2] is not None:
            _cut_burnt(some, shot[2] + dark0)
        return 'pp_light'

    def land_stack(d, seq, j, files, ref=None):
        """a fixed tripod: the same frames stacked without following the stars keep the land sharp; then the land is
        hidden in every frame, so that lamps on the ground, which do not move, are not taken for stars when they are aligned"""
        if not p.get('land'):
            return []
        out = ctx.work / f'land_cam_{j:02d}.fits'
        if not out.exists():
            share('land')
            _stack_land(sorted(d.glob(f'{seq}_*.fits')), out, p.get('land_mean'), full, left_out(files))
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
        some = sorted(d.glob(f'{seq}_*.fit*'))
        a = load_fits_rgb(land_file)
        h, w = a.shape[:2]

        def stars(f):
            o = load_fits_rgb(f)
            return detect(cv2.resize(o.mean(2), (w // 2, h // 2), interpolation=cv2.INTER_AREA).astype(np.float32) * 65535,
                          5000)[:, :2] * 2
        s0, s1 = stars(some[len(some) // 2]), stars(some[0])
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

    def land_again(d, some, files, good, land_file, j):
        """the land from the frames that fit only: the others may be shaken"""
        if not 2 <= len(good) < len(files):
            return False
        if not fits.getheader(land_file).get('OWNLAND'):
            return _rebuild_land(some, good, land_file, p.get('land_mean'), full, left_out(files))
        sub = d / 'land_bare'
        shutil.rmtree(sub, ignore_errors=True)
        sub.mkdir()
        try:
            return make_land(_put([files[i] for i in good], sub), j, [files[i] for i in good])
        except (OSError, RuntimeError, ValueError):      # the land made from every frame is still there
            return False
        finally:
            shutil.rmtree(sub, ignore_errors=True)

    def hide_land(d, seq, land_file, ref=None):
        land = land_outline(d, seq, land_file)
        if land is None:
            return []
        some = sorted(d.glob(f'{seq}_*.fit*'))
        keep = d / 'with_land'
        keep.mkdir(exist_ok=True)
        saved = []
        for f in some:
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
        some = sorted(d.glob(f'{seq}_*.fit*'))
        if len(some) != len(files):
            return False
        land_file = ctx.work / f'land_cam_{j:02d}.fits'
        land = sky['land'] if sky else land_outline(d, seq, land_file) if land_file.exists() else None
        share('stars')

        def stars(f):
            a = fits.getdata(f)
            return lens.find_stars(a, land), lens.all_stars(a, land) if p.get('one_lens') else None
        with ThreadPoolExecutor(3) as pool:
            lists = list(pool.map(frames.told(stars, len(some), lambda v: share('stars', v)), some))
        lists, every = [a for a, _ in lists], [b for _, b in lists]
        t = [times[f] for f in files]
        if p.get('guess_land') is False:
            lists = lens.moving_only(lists, t, ctx.log)
            every = lens.moving_only(every, t, lambda *_: None) if p.get('one_lens') else every
        h, w = fits.getheader(some[0])['NAXIS2'], fits.getheader(some[0])['NAXIS1']
        if sky:
            ref_stars, ref_every, t_ref, known = sky['stars'], sky['every'], sky['t'], sky['known']
        else:
            mid = range(len(files) // 3, max(len(files) // 3 + 1, len(files) - len(files) // 3))
            i0 = max(mid, key=lambda i: (len(lists[i]) // 50, -abs(i - len(files) // 2)))
            ref_stars, ref_every, t_ref, known = lists[i0], every[i0], t[i0], ()
        if len(ref_stars) < 40:
            return False
        maps, note = lens.follow_stars(ref_stars, lists, t, t_ref, w, h, known, ctx.log)
        if p.get('one_lens'):
            maps = lens.one_lens(ref_every, every, maps, w, h, ctx.log)
        good = [i for i, m in enumerate(maps) if m]
        if j == 0:                                         # the reference pick: only its maps are wanted
            return {'land': land, 'stars': ref_stars, 'every': ref_every, 't': t_ref, 'known': [(t[i], maps[i]) for i in good]}
        # a later part has to land on the same reference: whatever fits is used, there is no other way of aligning it
        if len(good) < (3 if sky else max(3, .6 * len(files))):
            ctx.log(f'   ! chỉ {len(good)}/{len(files)} ảnh khớp sao theo cách bù méo ống kính: dùng cách căn thường')
            return False
        ctx.log(f'   căn sao có bù méo ống kính: {len(good)}/{len(files)} ảnh khớp; ' +
                (f'bỏ {", ".join(files[i].name for i in range(len(files)) if not maps[i])}' if len(good) < len(files)
                 else f'ảnh đầu {note[0]} điểm ảnh, ảnh cuối {note[-1]}'))
        if len(good) < len(files) and land_file.exists() and land_again(d, some, files, good, land_file, j):
            ctx.log(f'   dựng lại ảnh mặt đất từ {len(good)} ảnh khớp sao')
        hot = None
        if not m_dark and land_file.exists():
            ends = min(good, key=lambda i: t[i]), max(good, key=lambda i: t[i])
            hot = lens.hot_points(fits.getdata(land_file, memmap=False), maps[ends[0]], maps[ends[1]], land)
            ctx.log(f'   xoá {cv2.connectedComponents(hot.astype(np.uint8))[0] - 1} điểm nóng đứng yên trên nền trời')
        for n_, i in enumerate(good, 1):
            with fits.open(some[i], memmap=False) as hl:
                hdr, x3 = hl[0].header.copy(), np.array(hl[0].data)
            fits.writeto(d / f'r_{seq}_{n_:05d}.fits', lens.warp(lens.without(x3, hot), maps[i]), hdr, overwrite=True)
            some[i].unlink()
            share('lay', n_ / len(good))
        if real_times:                           # where each frame lay: seethrough.py lays them again near trees
            (ctx.work / f'maps_{j:02d}.json').write_text(json.dumps({
                'files': [str(files[i]) for i in good], 't': [t[i] for i in good], 'w': w, 'h': h,
                'maps': [{'H': maps[i].H.tolist(), 'c': maps[i].c.tolist(), 'deg': maps[i].deg} for i in good]}), encoding='utf-8')
        return True

    def follow(d, seq, saved, ref=None):
        """Every frame laid on one of them (ref None: the best) or on the first, which is ref, by one flat transform. saved: the frames
        as they were before their land was hidden: measured without the land, moved with it -> (names of those that fit, facts)"""
        some = sorted(d.glob(f'{seq}_*.fits'))
        al = frames.align(frames.measure(some, tell=lambda v: share('stars', v)), None if ref is None else 0)
        for f in saved:
            f.replace(d / f.name)
        return some, al

    def laid(some, al, only, d):
        return [o for _, o in frames.apply(some, al, lambda f: d / f'r_{f.name}', only, keep=False,
                                          tell=lambda v: share('lay', v))]

    times, real_times = {}, False
    if p.get('land') and p.get('lens_align'):
        t = None if lights[0].suffix.lower() in camera.FITS_EXT else when(lights)
        times, real_times = dict(zip(lights, t or [float(i) for i in range(n)])), t is not None
    stacks, info = [], []
    share = _Share(ctx.log, [len(b) for b in batches])
    if len(batches) == 1:
        out = ctx.work / 'stk_cam_01.fits'
        if n == 1 and not out.exists():              # a field of a mosaic taken with one exposure: nothing to stack
            d = ctx.work / 'b_cam_01'
            seq = prepare(d, lights, 1)
            _one_frame(d / f'{seq}_00001.fits', out)
            shutil.rmtree(d, ignore_errors=True)
        if not out.exists():
            d = ctx.work / 'b_cam_01'
            seq = prepare(d, lights, 1, 1)
            saved = land_stack(d, seq, 1, lights)
            bent = bool(times) and lens_align(d, seq, lights, 1)
            if not bent:
                if times and (ctx.work / 'land_cam_01.fits').exists():
                    saved = hide_land(d, seq, ctx.work / 'land_cam_01.fits')
                some, al = follow(d, seq, saved)
                use = frames.pick(al, filt)
                ctx.log(f"   canh sao được {sum(H is not None for H in al['maps'])}/{n} ảnh, dùng {len(use)}")
                laid(some, al, use, d)
            _clean(d, f'{seq}_*')
            _join(ctx, sorted(d.glob(f'r_{seq}_*.fits')), out, full, share, bool(shot), p.get('lean') or False)
            shutil.rmtree(d, ignore_errors=True)
        stacks.append(str(out))
        info.append({'file': str(out), 'filter': '', 'frames': n})
    else:
        ref = ctx.work / 'ref.fits'
        sky = None
        if not ref.exists() or times:                    # with times the sample also tells how the sky moved: needed on every run
            k = min(30, n)
            share.sizes = [k, *share.sizes]                  # the sample is work of its own
            sample = [lights[int(i * (n - 1) / max(1, k - 1))] for i in range(k)]
            d = ctx.work / 'refpick'
            seq = prepare(d, sample, 1)
            if times:
                _stack_land(sorted(d.glob(f'{seq}_*.fits')), ctx.work / 'land_cam_00.fits', True, full)
                sky = lens_align(d, seq, sample, 0) or None
                (ctx.work / 'land_cam_00.fits').unlink(missing_ok=True)
        if not ref.exists() and sky is None:
            some = sorted(d.glob(f'{seq}_*.fits'))
            idx = frames.best(frames.measure(some)) + 1
            shutil.copyfile(some[idx - 1], ref)
            ctx.log(f'   reference: sample frame {idx} of {k} ({sample[idx - 1].name})')
        shutil.rmtree(ctx.work / 'refpick', ignore_errors=True)
        for j, files in enumerate(batches, 1):
            share.at = len(share.sizes) - len(batches) + j - 1
            out = ctx.work / f'stk_cam_{j:02d}.fits'
            if not out.exists():
                ctx.log(f'   batch {j}/{len(batches)}: {len(files)} frames')
                d = ctx.work / f'b_cam_{j:02d}'
                seq = prepare(d, files, 2, j)                     # slot 1 = the shared reference
                saved = land_stack(d, seq, j, files, ref)
                if times and sky is None and (ctx.work / f'land_cam_{j:02d}.fits').exists():
                    saved = hide_land(d, seq, ctx.work / f'land_cam_{j:02d}.fits', ref)
                bent = sky is not None and lens_align(d, seq, files, j, sky)
                if sky is not None and not bent:             # another way of aligning means another reference: the parts would not fit
                    raise RuntimeError(f'mẻ {j} có quá ít ảnh khớp sao. Bỏ bớt ảnh mây, ảnh rung rồi chạy lại')
                if bent:
                    got = len(list(d.glob(f'r_{seq}_*.fits')))
                else:
                    if not saved:
                        shutil.copyfile(ref, d / f'{seq}_00001.fits')
                    some, al = follow(d, seq, saved, ref)
                    got = sum(H is not None for H in al['maps'][1:])
                if got < len(files):
                    ctx.log(f'   ! mẻ {j}: chỉ canh sao được {got}/{len(files)} ảnh')
                if got < 3:
                    raise RuntimeError(f'mẻ {j} chỉ canh sao được {max(got, 0)}/{len(files)} ảnh. Dọn thêm chỗ trống trên ổ đĩa '
                                       'để ghép một mẻ, hoặc bỏ bớt ảnh mây, ảnh rung')
                if not bent:                                 # the reference itself has its place in its own batch
                    al['maps'][0] = None
                    laid(some, al, frames.pick(al, filt), d)
                _clean(d, f'{seq}_*')
                _join(ctx, sorted(d.glob(f'r_{seq}_*.fits')), out, full, share, bool(shot), p.get('lean') or False)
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
    meta['file_black'] = own_black or None           # for the stars that set the white balance: they are measured in the RAW files again
    meta = {k: v for k, v in meta.items() if v not in (None, '')}
    out = {'stacks': stacks, 'stacks_aligned': True, 'stacks_info': info, 'meta': {**art.get('meta', {}), **meta}, **found}
    if land is not None:
        out['land_stack'] = str(land)
    parts = [ctx.work / f'maps_{j:02d}.json' for j in range(1, len(batches) + 1)]
    if shot and p.get('land') and all(f.exists() for f in parts):
        got = [json.loads(f.read_text(encoding='utf-8')) for f in parts]
        note = ctx.work / 'frames.json'
        note.write_text(json.dumps({
            **{k: sum((g[k] for g in got), []) for k in ('files', 't', 'maps')}, 'w': got[0]['w'], 'h': got[0]['h'], 'first': str(_files(p['lights'])[0]), 'orient': p.get('orient'),
            'tif': tif, 'lift': lift, 'black': dark0, 'level': shot[1], 'noise': noise, 'dark': bool(m_dark), 'bias': bool(m_bias),
            'flat': bool(m_flat), **({'under': under} if under else {}), 'cuts': None if shot[2] is None else [float(v) for v in shot[2] + dark0]}), encoding='utf-8')
        out['frames_note'] = str(note)
    return out
