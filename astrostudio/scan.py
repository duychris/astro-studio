"""Find data in a folder the user drops in, for the Import screen.

Main path: camera RAW (DSLR / mirrorless) with optional darks / flats / bias / dark-flats.
Options: Dwarf 3 sessions (shotsInfo.json + CALI_FRAME) and Seestar sub folders (CFA FITS)."""
import json
import os
import re
from pathlib import Path

from . import camera
from .stages import DWARF_FILTER_FLAT, _dark_list, _frame_temp

FITS_EXT = camera.FITS_EXT


def find_calib(start):
    """CALI_FRAME next to the Dwarf sessions, searched upwards a few levels."""
    p = Path(start)
    for _ in range(4):
        c = p / 'CALI_FRAME'
        if c.is_dir():
            return c
        p = p.parent
    return None


def dwarf_sessions(folder):
    folder = Path(folder)
    if (folder / 'shotsInfo.json').exists():
        return [folder]
    return sorted(d for d in folder.iterdir() if d.is_dir() and (d / 'shotsInfo.json').exists())


def describe_session(folder, calib=None):
    folder = Path(folder)
    try:
        info = json.loads((folder / 'shotsInfo.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        # cloud placeholder not downloaded yet, or damaged: fall back to the folder name
        # DWARF_RAW_TELE_<target>_EXP_<s>_GAIN_<g>_<date>
        m = re.match(r'DWARF_RAW_(?:TELE|WIDE)_(.+?)_EXP_([\d.]+)_GAIN_(\d+)', folder.name)
        info = {'target': m.group(1), 'exp': m.group(2), 'gain': m.group(3)} if m else {}
    tgt = info.get('target', '')
    names = [f.name for f in folder.iterdir() if f.suffix.lower() in FITS_EXT]
    ok = [n for n in names if n.startswith(f'{tgt}_')]
    failed = [n for n in names if n.startswith(f'failed_{tgt}_')]
    temps = [int(m.group(1)) for n in ok + failed for m in [re.search(r'_(\d+)C\.fits$', n)] if m]
    fname = str(info.get('ir') or '')
    cam = 'wide' if 'WIDE' in folder.name.upper() else 'tele'
    row = {'folder': str(folder), 'name': folder.name, 'target': tgt, 'camera': cam, 'filter': fname or '—',
           'exp': float(info.get('exp', 0)), 'gain': int(info.get('gain', 0)), 'ok': len(ok),
           'failed': len(failed), 'temp': (min(temps), max(temps)) if temps else None, 'flat': None, 'darks': []}
    if calib and cam == 'tele':
        ir = next((v for k, v in DWARF_FILTER_FLAT.items() if k in fname.lower()), 0)
        row['flat'] = f'ir_{ir}'
        cands = [d for d in _dark_list(calib) if abs(d['exp'] - row['exp']) < 1e-3 and d['gain'] == row['gain']]
        used = set()
        for n in ok + failed:
            if cands:
                t = _frame_temp(Path(n), info)
                d = min(cands, key=lambda d: (abs(d['temp'] - t), -d['n']))
                used.add(f"{d['exp']:g}s g{d['gain']} {d['temp']}C")
        row['darks'] = sorted(used)
    return row


def seestar_groups(folder):
    """Seestar: '<target>_sub' folders of 'Light_<target>_<exp>s_<filter>_<date>.fit' CFA frames."""
    folder = Path(folder)
    cands = [folder] + [d for d in folder.iterdir() if d.is_dir()]
    out = []
    for d in cands:
        subs = sorted(d.glob('Light_*.fit*'))
        if subs and (d.name.endswith('_sub') or len(subs) >= 5):
            m = re.match(r'Light_(.+?)_([\d.]+)s_', subs[0].name)
            out.append({'folder': str(d), 'role': 'light', 'camera': 'Seestar', 'exp': float(m.group(2)) if m else 0,
                        'iso': 0, 'focal': None, 'files': [str(f) for f in subs], 'n': len(subs),
                        'target': m.group(1).replace('_', ' ') if m else ''})
    return out


def guess_target(paths):
    """Object name from folder/file names that the catalogues know (e.g. 'M42_Orion' -> M42). One digit before it: the name of a
    camera ('7m3', 'R6m2'), no object; a date ('20241101M42') may stand there."""
    for p in paths:
        for part in [Path(p).stem, Path(p).name] + [q.name for q in Path(p).parents][:3]:
            for tok in re.findall(r'(?<![a-z])(?<!(?<!\d)\d)(?:M|NGC|IC|Sh2-?)\s?\d+(?!\d)', part, re.I):
                hit = camera.lookup(tok)
                if hit:
                    return hit[2]
    return ''


# ---------------------------------------------------------------- one already-stacked image ("Mở ảnh")
STACK_NAME = re.compile(r'stack|result|final|integrat|autosave', re.I)
CALIB_NAME = re.compile(r'dark|flat|bias|offset', re.I)
SUB_NAME = re.compile(r'^(r|pp|bkg|a)_', re.I)        # Siril sequence frames (registered, preprocessed…)


def fits_info(path):
    """Header facts of one FITS image, without reading pixels. None if it is not a readable image."""
    from astropy.io import fits
    p = Path(path)
    try:
        h = fits.getheader(p)
        if h.get('NAXIS', 0) < 2:
            h = fits.getheader(p, 1)
    except (OSError, ValueError, IndexError):
        return None
    if h.get('NAXIS', 0) < 2:
        return None
    ch = int(h['NAXIS3']) if h['NAXIS'] >= 3 else 1
    frames = int(h.get('STACKCNT') or h.get('NCOMBINE') or 0)

    def num(k):
        try:
            return float(h.get(k) or 0) or None
        except (TypeError, ValueError):
            return None
    return {'file': str(p), 'name': p.name, 'width': int(h['NAXIS1']), 'height': int(h['NAXIS2']), 'channels': ch,
            'frames': frames, 'camera': str(h.get('INSTRUME') or '').strip(), 'pixelsize': num('XPIXSZ'),
            'focal': num('FOCALLEN'), 'object': str(h.get('OBJECT') or '').strip(),
            'program': str(h.get('PROGRAM') or h.get('SWCREATE') or h.get('CREATOR') or '').strip(),
            'cfa': bool(str(h.get('BAYERPAT') or '').strip()) and ch == 1,
            'stacked': frames > 1 or ch == 3, 'mb': p.stat().st_size / 1e6, 'mtime': p.stat().st_mtime,
            'type': 'fits', 'bits': abs(int(h.get('BITPIX') or 0)), 'exp': num('EXPTIME') or 0,
            'iso': int(num('ISOSPEED') or 0), 'date': str(h.get('DATE-OBS') or '').strip(), 'flat_used': any('flat' in str(x).lower() for x in h.get('HISTORY', [])),
            'stretched': False}


def needs_flatten(info):
    """One opened picture: switch 'flatten_bg' on? Yes for an ordinary camera (only those have an ISO speed; Dwarf, Seestar
    and astro cameras do not) unless the file says a flat was used. The owner chose this on 2026-12-19."""
    return info['type'] == 'raw' or bool(info['type'] == 'fits' and info.get('iso') and not info.get('flat_used'))


def stacked_fits(folder, limit=400):
    """Already-stacked images in a folder: FITS named like a result ('stack', 'result', 'final'…) or whose
    header says so (frame count, or 3 colour planes — raw subs are 1 plane). Calibration masters left out."""
    out = []
    files = [f for f in camera.find_frames(folder) if f.suffix.lower() in FITS_EXT]
    for f in files[:limit]:
        if CALIB_NAME.search(f.stem) or SUB_NAME.match(f.name):
            continue
        info = fits_info(f)
        if info and (info['stacked'] or STACK_NAME.search(f.stem)):
            out.append(info)
    return sorted(out, key=lambda i: -i['mtime'])


TIFF_EXT = ('.tif', '.tiff')
IMAGE_EXT = ('.jpg', '.jpeg', '.tif', '.tiff')
OPEN_EXT = FITS_EXT + TIFF_EXT + camera.RAW_EXT        # what 'Mở ảnh' takes


def _blank_info(p, kind):
    st = p.stat()
    return {'file': str(p), 'name': p.name, 'type': kind, 'width': 0, 'height': 0, 'channels': 0, 'bits': 0,
            'frames': 0, 'camera': '', 'pixelsize': None, 'focal': None, 'object': '', 'program': '', 'cfa': False,
            'stacked': False, 'stretched': False, 'exp': 0, 'iso': 0, 'mb': st.st_size / 1e6, 'mtime': st.st_mtime}


def tiff_info(path):
    """Size and bit depth of a TIFF. 8-bit is taken as an already-processed (stretched) picture."""
    import cv2
    import numpy as np
    from .imageio import imread
    p = Path(path)
    a = imread(p, cv2.IMREAD_UNCHANGED)
    if a is None:
        return None
    info = _blank_info(p, 'tiff')
    bits = {np.dtype(np.uint8): 8, np.dtype(np.uint16): 16}.get(a.dtype, 32)
    info.update(width=a.shape[1], height=a.shape[0], channels=1 if a.ndim == 2 else min(3, a.shape[2]), bits=bits,
                stretched=bits == 8)
    return info


def raw_info(path):
    """One camera RAW frame: EXIF facts; pixel size from the camera table."""
    p = Path(path)
    ex = camera.read_exif(p)
    info = _blank_info(p, 'raw')
    cam = ex.get('camera', '')
    info.update(camera=cam, focal=ex.get('focal') or None, exp=float(ex.get('exposure') or 0), iso=int(ex.get('iso') or 0),
                pixelsize=camera.pixel_size(cam) if cam else None, frames=1, channels=3)
    return info


def open_image(path):
    """'Mở ảnh': one image -> {'kind': 'linear', 'file': info, 'target'}. A stacked FITS or TIFF, or a single camera
    RAW frame (debayered by the load step). A folder gives its newest stacked FITS.
    Raises ValueError with a message for the user."""
    p = Path(path)
    ext = p.suffix.lower()
    if p.is_dir():
        found = stacked_fits(p)
        if not found:
            raise ValueError('Thư mục này không có file FITS đã stack. Chọn thẳng file ảnh.')
        info = found[0]
    elif ext in FITS_EXT:
        info = fits_info(p)
    elif ext in TIFF_EXT:
        info = tiff_info(p)
    elif ext in camera.RAW_EXT:
        info = raw_info(p)
    else:
        raise ValueError(f'{p.name}: chỉ mở được ảnh FITS, TIFF hoặc RAW máy ảnh.')
    if not info:
        raise ValueError(f'{p.name}: không đọc được ảnh trong file này.')
    hit = camera.lookup(info['object']) if info['object'] else None
    tgt = hit[2] if hit else guess_target([info['file']])
    return {'kind': 'linear', 'groups': [], 'sessions': [], 'calib': None, 'stacks': [], 'file': info, 'target': tgt}


def preview_rgb(path, width=1600):
    """Small H x W x 3 view for the Import screen only (not used by any step): linear data auto-stretched,
    a RAW frame as raw.look() has it, an 8-bit TIFF as it is."""
    import numpy as np
    p = Path(path)
    ext = p.suffix.lower()
    if ext in camera.RAW_EXT:
        from . import raw
        got = raw.look(p)
        if got is None:
            return None
        img = got[0]
        s = max(1, img.shape[1] // width)
        img = np.rot90(img[::s, ::s], {3: 2, 6: -1, 8: 1}.get(camera.read_exif(p).get('orientation'), 0))   # as the camera was held
        return np.ascontiguousarray(img, dtype=np.float32) / 255.0
    if ext in TIFF_EXT:
        from .imageio import read_tiff_any
        rgb, bits = read_tiff_any(p)
        s = max(1, rgb.shape[1] // width)
        a = rgb[::s, ::s]
        if bits == 8:                                          # a finished picture: show it as it is
            return np.ascontiguousarray(a, dtype=np.float32)
    else:
        from astropy.io import fits
        with fits.open(p, memmap=True) as hl:
            hdu = next(x for x in hl if x.header.get('NAXIS', 0) >= 2)
            d = hdu.data
            s = max(1, d.shape[-1] // width)
            a = np.array(d[..., ::s, ::s], dtype=np.float32)
        a = a[:3] if a.ndim == 3 else np.stack([a] * 3)
        if len(a) < 3:
            a = np.concatenate([a] + [a[-1:]] * (3 - len(a)))
        a = np.flipud(np.transpose(a, (1, 2, 0)))             # FITS rows run bottom-up
    a = np.nan_to_num(a)
    med = np.median(a, (0, 1))
    mad = np.median(np.abs(a - med), (0, 1)) * 1.4826
    y = np.clip((a - med + 2 * mad) / (np.percentile(a, 99.8, (0, 1)) - med + 1e-9), 0, 1)
    return np.ascontiguousarray(np.arcsinh(y * 100) / np.arcsinh(100), dtype=np.float32)


PANO_FOCAL = 35             # mm; up to here a set is a landscape: no mosaic check, no check for spoilt frames
PANO_LONGEST = 60           # mm; longer lenses: a moved frame means a mosaic or a new target, not a Milky Way pano


def _view(path):
    """The camera's own preview as local detail only (no brightness gradient, no level rows), 240 px wide.
    -> (detail, how well that detail repeats in independent pixels: low = the picture is only noise)"""
    import cv2
    import numpy as np
    jpg = camera.embedded_jpeg(path)
    img = cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_REDUCED_GRAYSCALE_4 | cv2.IMREAD_IGNORE_ORIENTATION) if jpg else None
    if img is None:
        return None
    size = (240, max(8, round(240 * img.shape[0] / img.shape[1])))

    def detail(a):
        a = np.log(cv2.resize(a, size, interpolation=cv2.INTER_AREA).astype(np.float32) + 8)
        a = cv2.GaussianBlur(a, (0, 0), 1.2)
        a = a - cv2.GaussianBlur(a, (0, 0), 10)
        a = a - a.mean(1, keepdims=True)                      # level bands (horizon, glow) look the same everywhere
        return a / np.sqrt(cv2.GaussianBlur(a * a, (0, 0), 15) + 1e-4)
    own = float(np.corrcoef(detail(img[::2]).ravel(), detail(img[1::2]).ravel())[0, 1])
    return detail(img), own


def is_pano(files, most=14):
    """True when a set shot with a wide or normal lens was made by turning the camera between frames: the view of one
    frame is not found in the next one even after allowing a shift of 8 %. A mosaic with several frames of each field
    stays under the 60 % of turned pairs."""
    import numpy as np
    files = [str(f) for f in files if Path(f).suffix.lower() in camera.RAW_EXT]
    if not 4 <= len(files) <= 120:
        return False
    ex = [camera.read_exif(f) for f in files[:200]]
    focal = [float(e.get('focal') or 0) for e in ex]
    if not all(0 < f <= PANO_LONGEST for f in focal) or max(focal) > 1.05 * min(focal):
        return False
    order = sorted(range(len(files)), key=lambda i: (ex[i].get('date', ''), files[i]))
    pick = order if len(order) <= most else [order[int(round(k))] for k in np.linspace(0, len(order) - 1, most)]
    views = [_view(files[i]) for i in pick]
    moved = told = 0
    for a, b in zip(views, views[1:]):
        far = _apart(a, b)
        told += far is not None
        moved += bool(far)
    return bool(told >= 3 and moved >= 0.6 * told)


def find_mosaic(groups, focal=None, pixelsize=None):
    """Do the lights show several fields side by side? A sample of the frames is compared by star pattern (a few seconds).
    -> mosaic.split's answer, or None where the question does not arise: a wide lens drifts through the sky on a fixed
    tripod and has the pano box."""
    from . import mosaic, tools
    lights = [g for g in groups if g['role'] == 'light']
    files = [f for g in lights for f in g['files']]
    if len(files) < 2 or any(0 < (g.get('focal') or 0) <= PANO_FOCAL for g in lights):
        return None
    return mosaic.split(files, tools.load().get('gaia_astro_catalog'), focal, pixelsize, sample=mosaic.SAMPLE,
                        log=lambda m: None)


BLANK = {'groups': [], 'sessions': [], 'calib': None, 'target': '', 'stacks': [], 'pano': False}


def refusal(path):
    """what to tell about a file the app cannot start from; it never looks at the folder around it instead"""
    p = Path(path)
    if p.suffix.lower() in ('.jpg', '.jpeg'):
        return f'{p.name} là ảnh JPG. App cần ảnh RAW, FITS hoặc TIF. Muốn làm timelapse từ JPG thì kéo cả thư mục vào.'
    return f'{p.name}: app không đọc được loại file này. App cần ảnh RAW, FITS hoặc TIF.'


def scan(folder, tick=None):
    """'Stack': -> {'kind': 'camera'|'seestar'|'dwarf'|'none', 'groups': [...], 'sessions': [...], 'calib', 'target',
    'stacks': already-stacked FITS found (left out of the groups; the Import screen offers them for 'Mở ảnh'),
    'takes': see takes()}. tick(done, all) is told while the frames are read; it may raise to stop."""
    folder = Path(folder)
    base = {**BLANK}
    if folder.is_file():
        raise ValueError(refusal(folder))
    sess = dwarf_sessions(folder)
    if sess:
        calib = find_calib(sess[0].parent)
        rows = [describe_session(s, calib) for s in sess]
        tgt = next((r['target'] for r in rows if r['camera'] == 'tele'), '')
        return {**base, 'kind': 'dwarf', 'sessions': rows, 'calib': str(calib) if calib else None, 'target': tgt}
    ss = seestar_groups(folder)
    if ss:
        return {**base, 'kind': 'seestar', 'groups': ss, 'target': ss[0].get('target', '')}
    stacks = stacked_fits(folder)
    groups = camera.scan_camera(folder, skip=[s['file'] for s in stacks], tick=tick)
    if groups:
        return _camera({**base, 'kind': 'camera', 'groups': groups, 'stacks': stacks}, folder)
    tifs = [] if stacks else scan_tiffs(folder)        # pictures beside a stacked FITS are most likely looks at it
    if tifs:
        lights = [g['files'][0] for g in tifs if g['role'] == 'light']
        return {**base, 'kind': 'camera', 'tif': True, 'groups': tifs, 'target': guess_target(lights + [str(folder)])}
    imgs = [] if stacks else scan_images(folder)
    if imgs:
        return {**base, 'kind': 'images', 'groups': imgs}
    return {**base, 'kind': 'none', 'stacks': stacks}


def _camera(r, folder, split=True):
    """target, panorama and takes of a set of camera frames. split: False = they are one take already"""
    first = [f for g in r['groups'] if g['role'] == 'light' for f in g['files'][:1]]
    every = [f for g in r['groups'] if g['role'] == 'light' for f in g['files']]
    r = {**r, 'target': guess_target(first + [str(folder)]), 'pano': is_pano(every)}
    sets = takes(r['groups'], r['pano']) if split else []
    if len(sets) == 1 and 2 * sets[0]['n'] > len(every) > sets[0]['n']:                                   # one real set: the test shots around it are left out, the list still has them
        keep, groups = set(sets[0]['files']), []
        for g in r['groups']:
            a, b = ([f for f in g['files'] if f in keep], [f for f in g['files'] if f not in keep]) if g['role'] == 'light' else (g['files'], [])
            groups += [{**g, 'files': x, 'n': len(x), 'role': role} | ({'focal': sets[0]['focal']} if role == 'light' else {})
                       for x, role in ((a, g['role']), (b, 'skip')) if x]
        r = {**r, 'groups': groups, 'loose': len(every) - sets[0]['n']}
    sets = sets if len(sets) > 1 else []
    odd = other_size([f for g in r['groups'] if g['role'] == 'light' for f in g['files']]) if split and not sets else {}
    if odd:                                      # a few frames of a second body: they cannot be laid on the others. The list still has them
        r = {**r, 'groups': [{**g, 'role': 'skip'} if g['role'] == 'light' and g.get('camera') in odd else g for g in r['groups']],
             'loose': r.get('loose', 0) + sum(g['n'] for g in r['groups'] if g['role'] == 'light' and g.get('camera') in odd)}
    return {**r, 'takes': sets, 'groups': r['groups'] if sets else own_darks(r['groups'])}


def other_size(files, like=()):
    """RAW frames of several cameras -> {camera: its first file} of those whose frames have another size than those of the camera most of
    them come from, or that `like` come from. {} for one camera, and where a file does not tell"""
    from . import raw
    by = [{}, {}]
    for some, out in zip((files, like), by):
        for f in some:
            if Path(f).suffix.lower() in camera.RAW_EXT:
                out.setdefault(camera.read_exif(f).get('camera') or '', []).append(f)
    by, most = by[0], by[1] or by[0]
    if len({*by, *most}) < 2:
        return {}
    try:
        size = {c: raw.shape(v[0]) for c, v in {**by, **most}.items()}
    except (OSError, ValueError):
        return {}
    main = max(most, key=lambda c: len(most[c]))
    return {c: v[0] for c, v in by.items() if size[c] != size[main]}


def calibration(paths, role):
    """Files or folders the user names as darks, flats or the like -> groups as scan() makes them, all in that role"""
    out = []
    for home in dict.fromkeys(p if Path(p).is_dir() else str(Path(p).parent) for p in paths):
        files = None if home in paths else [p for p in paths if str(Path(p).parent) == home]
        out += [{**g, 'role': role, 'hand': 1, 'n': len(g['files'])} for g in camera.scan_camera(home, files=files)]
    return out


def own_darks(groups):
    """Darks the app found by looking serve only lights of the same exposure and ISO: others would take off a wrong pattern. They are
    left out, not lost ('skip'). What a name or the user called a dark stays one, unless better ones lie beside it: a 30 s frame or a
    bias in the folder of the 120 s darks."""
    count = {}
    for g in groups:
        if g['role'] == 'light':
            count[g['exp'], g['iso']] = count.get((g['exp'], g['iso']), 0) + len(g['files'])
    if not count:
        return groups
    exp, iso = max(count, key=count.get)
    fits = {id(g) for g in groups if g['role'] == 'dark' and g['iso'] == iso and abs(g['exp'] - exp) <= .1 * exp}
    return [{**g, 'role': 'skip'} if g['role'] == 'dark' and id(g) not in fits and (fits or g.get('seen') and not g.get('hand'))
            else g for g in groups]


def sittings(files):
    """RAW frames of one camera shot one after another with one lens, in the order of shooting -> [take]. The next one starts after a
    longer rest, in another folder after a short one, and where the photographer stopped the rhythm to set another exposure or ISO or
    to turn the camera. A change without a stop belongs to the set (bracketing, a time-lapse into the dawn). Frames without a date
    stay together."""
    import numpy as np
    rows, known = _in_order(files)
    rest = [(b[0] - a[0]).total_seconds() - a[3] for a, b in zip(rows, rows[1:])] if known else []
    usual = float(np.median(rest)) if rest else 0.0

    def beat(i):
        """the usual rest around the one before frame i: a card holds sets of different rhythm"""
        near = rest[max(0, i - 5):i - 1] + rest[i:i + 4]
        m = float(np.median(near)) if near else usual
        return m if sum(abs(x - m) <= max(2, .1 * m) for x in near) >= 5 else usual

    sets, stops = [], []
    for i, r in enumerate(rows):
        gap, tact = (rest[i - 1], beat(i)) if known and i else (0.0, usual)
        same = bool(i) and r[4].get('focal') == rows[i - 1][4].get('focal')
        away = bool(i) and Path(r[2]).parent != Path(rows[i - 1][2]).parent
        stop = gap > tact + 2
        reset = stop and gap > tact + 3 + .07 * rows[i - 1][3] and _reset(rows[i - 1], r)        # cameras keep 30 s for 32
        if i and not known or same and gap <= max(tact + 30, 60) and not (away and gap > tact + 8) and not reset:
            if stop:
                stops[-1].append(len(sets[-1]))
            sets[-1].append(r)
        else:
            sets.append([r])
            stops.append([])
    return [_take(x) for s, at in zip(sets, stops) for x in _turned(s, at)]


def _in_order(files):
    """-> [(time or None, name, file, exposure, EXIF)] in the order of shooting, are all times known"""
    from datetime import datetime
    rows = []
    for f in files:
        e = camera.read_exif(f)
        try:
            t = datetime.strptime(e['date'], '%Y:%m:%d %H:%M:%S')
        except (KeyError, ValueError):
            t = None
        rows.append((t, Path(f).name, str(f), float(e.get('exposure') or 0), e))
    known = all(r[0] for r in rows)
    return sorted(rows, key=lambda r: (r[0] or datetime.min, r[1]) if known else (datetime.min, r[1])), known


def by_time(files):
    """frames in the order of shooting -> [(file, time or None, EXIF)]. FITS: what its header says of them"""
    from datetime import datetime
    raws = [f for f in files if not str(f).lower().endswith(camera.FITS_EXT)]
    out = [(r[2], r[0], r[4]) for r in _in_order(raws)[0]]
    for f in sorted((f for f in files if str(f).lower().endswith(camera.FITS_EXT)), key=lambda f: Path(f).name):
        i = fits_info(f) or {}
        try:
            t = datetime.fromisoformat(i.get('date') or '')
        except ValueError:
            t = None
        out.append((str(f), t, {'exposure': i.get('exp'), 'iso': i.get('iso'), 'focal': i.get('focal')}))
    return sorted(out, key=lambda x: x[1].replace(tzinfo=None)) if out and all(x[1] for x in out) else out


def _reset(a, b):
    """another exposure or ISO, by more than half a stop"""
    x, y = [(max(r[3], 1e-4), max(float(r[4].get('iso') or 0), 1)) for r in (a, b)]
    return any(max(p, q) > 1.45 * min(p, q) for p, q in zip(x, y))


def panoramas(files):
    """(panoramas among these RAW frames of one camera as takes, the other files). A panorama is shot with one setting and one lens,
    in one folder, with a stop to turn the camera again and again but no long rest"""
    rows, known = _in_order(files)
    if not known:
        return [], [r[2] for r in rows]
    parts = []
    for a, b in zip([None, *rows], rows):
        rest = (b[0] - a[0]).total_seconds() - a[3] if a else 0
        if a and rest <= 1200 and a[4].get('focal') == b[4].get('focal') and Path(a[2]).parent == Path(b[2]).parent and not _reset(a, b):
            parts[-1].append((rest, b))
        else:
            parts.append([(0, b)])

    def turned(p):                                       # one frame of every stop: a field may have been taken several times
        return is_pano([r[2] for i, (x, r) in enumerate(p) if x > 2 or not i])
    wide, left = [], []
    for p in parts:
        at = [0] + [i for i, (x, _) in enumerate(p) if i and x > 2] + [len(p)]
        size = [b - a for a, b in zip(at, at[1:])]
        most, heap = max(10, 2 * sorted(size)[len(size) // 2]), []
        for a, b in [*zip(at, at[1:]), (0, 0)]:
            if 0 < b - a <= most:
                heap += p[a:b]
                continue
            (wide if heap and turned(heap) else left).append([r for _, r in heap])       # a run much longer than its neighbours is a set
            left.append([r for _, r in p[a:b]])
            heap = []
    return [_take(p) for p in wide], [r[2] for p in left for r in p]


def _turned(rows, stops, least=5):
    """One sitting cut where the camera was turned at a stop. Only between runs of some length: single frames each at another place
    are a panorama, and so are runs of one length side by side"""
    cuts, last = [], 0
    if not 0 < float(rows[0][4].get('focal') or 0) <= PANO_LONGEST:
        return [rows]
    for i in stops:
        if i - last >= least and len(rows) - i >= least and _apart(_view(rows[i - 1][2]), _view(rows[i][2])):
            cuts.append(i)
            last = i
    parts = [rows[a:b] for a, b in zip([0, *cuts], [*cuts, len(rows)])]
    size = [len(p) for p in parts]
    return [rows] if len(parts) >= 4 and max(size) - min(size) <= 1 else parts


def _apart(a, b):
    """two views (_view) of which one is not found in the other, even after allowing a shift of 8 % -> True, False, None: cannot tell"""
    import cv2
    if not a or not b or min(a[1], b[1]) < 0.7 or a[0].shape != b[0].shape:
        return None
    my, mx = int(0.08 * a[0].shape[0]), int(0.08 * a[0].shape[1])
    return bool(cv2.matchTemplate(b[0], a[0][my:-my, mx:-mx], cv2.TM_CCOEFF_NORMED).max() < 0.58)


def tidy(groups):
    """For a list to read: long exposures timed by hand differ by some seconds, and a group for each says nothing. Groups of one
    folder, role, camera and lens whose exposures are nearly the same become one, with 'exps' and 'isos' for what lies in it."""
    out = []
    for g in groups:
        same = next((x for x in out if g['exp'] >= 20 and g['role'] not in ('dark', 'darkflat') and all(x.get(k) == g.get(k) for k in ('folder', 'role', 'camera', 'focal', 'temp'))
                     and max(x['exps'][1], g['exp']) <= 1.12 * min(x['exps'][0], g['exp'])), None)
        if same:
            same['files'] = sorted(same['files'] + g['files'])
            same.update(n=same['n'] + g['n'], exps=(min(same['exps'][0], g['exp']), max(same['exps'][1], g['exp'])), isos=sorted({*same['isos'], g['iso']}))
        else:
            out.append({**g, 'files': list(g['files']), 'exps': (g['exp'], g['exp']), 'isos': [g['iso']]})
    return out


def _take(rows):
    mid = sorted(rows, key=lambda r: r[3])[len(rows) // 2]
    e = rows[0][4]
    return {'files': [r[2] for r in rows], 'n': len(rows), 'camera': e.get('camera', ''), 'focal': e.get('focal'), 'exp': mid[3],
            'exps': (min(r[3] for r in rows), max(r[3] for r in rows)), 'iso': int(mid[4].get('iso') or 0),
            'start': rows[0][0], 'end': rows[-1][0]}


def takes(groups, pano=False, least=5):
    """The sets of lights in a folder that cannot make one picture together, as on a memory card: other cameras, lenses, exposures and
    sittings (see sittings; the frames of a panorama belong together all the same). With a longer lens the sittings that show one
    piece of sky are one set, however many nights they took. Largest first. Fewer than `least` frames are test shots, no set."""
    by = {}
    for g in groups:
        if g['role'] == 'light':
            by.setdefault(g.get('camera') or '', []).extend(f for f in g['files'] if Path(f).suffix.lower() in camera.RAW_EXT)
    out = []
    for cam, files in by.items():
        if files:
            wide, rest = ([_whole(files)], []) if pano else panoramas(files)
            out += [t for t in wide + (_one_sky(sittings(rest)) if rest else []) if t['n'] >= least]
    return sorted(out, key=lambda t: -t['n'])


def _whole(files):
    """these RAW frames as one take"""
    return _take([(None, Path(f).name, str(f), float(e.get('exposure') or 0), e) for f in files for e in [camera.read_exif(f)]])


def _one_sky(sets, most=40):
    """Sittings through a longer lens (or one that tells no focal length) joined where they show the same piece of sky or pieces
    that overlap: nights of one object, exposures of several lengths, a mosaic. Found by the pattern of the stars. Where no stars
    are seen the sitting goes with the one before it if the settings are the same."""
    from concurrent.futures import ThreadPoolExecutor

    from . import mosaic
    long = [t for t in sets if not 0 < (t['focal'] or 0) <= PANO_FOCAL]
    if len(long) < 2:
        return sets
    asked = sorted(long, key=lambda t: -t['n'])[:most]
    with ThreadPoolExecutor(4) as pool:
        sky = {id(t): s for t, s in zip(asked, pool.map(lambda t: mosaic._frame(t['files'][len(t['files']) // 2]), asked))}
    heaps, last = [], None                               # [sittings, their frames looked at]
    for t in long:
        fr = sky.get(id(t))
        seen = bool(fr) and fr['shape'] is not None and len(fr['xy']) >= 8
        mine = [h for h in heaps if h[0][0]['focal'] == t['focal'] and any(mosaic.match(fr, o) is not None for o in h[1])] if seen else []
        if not mine and not seen and last and last[0][-1]['focal'] == t['focal'] and (last[0][-1]['exp'], last[0][-1]['iso']) == (t['exp'], t['iso']):
            mine = [last]
        home = mine[0] if mine else [[], []]
        for h in mine[1:]:                               # this sitting is the bridge between two that had nothing in common
            home[0], home[1] = home[0] + h[0], home[1] + h[1]
        heaps = [h for h in heaps if not any(h is m for m in mine)] + [home]
        home[0].append(t)
        home[1] += [fr] * seen
        last = home
    return [t for t in sets if 0 < (t['focal'] or 0) <= PANO_FOCAL] + [joined(h[0]) for h in heaps]


def joined(parts):
    """several takes as one"""
    parts = sorted(parts, key=lambda t: (t['start'] is not None, t['start']) if t['start'] else (False,))
    big = max(parts, key=lambda t: t['n'])
    return {**big, 'files': [f for t in parts for f in t['files']], 'n': sum(t['n'] for t in parts), 'start': parts[0]['start'],
            'end': max((t['end'] for t in parts if t['end']), default=None), 'parts': len(parts),
            'exps': (min(t['exps'][0] for t in parts), max(t['exps'][1] for t in parts))}


def _with(r, take):
    """the groups of one take: its lights, and the darks, flats and bias of the same camera"""
    keep, cam = set(take['files']), take['camera']
    groups, homes = [], {str(Path(f).parent) for f in keep}
    for g in r['groups']:
        if g['role'] == 'light':
            files = [f for f in g['files'] if f in keep]
        elif g['role'] == 'skip':                       # short frames of dusk and dawn belong to a timelapse of the same folder
            files = g['files'] if g['folder'] in homes and (g.get('camera') or '') == cam else []
        else:
            files = g['files'] if (g.get('camera') or cam) == cam else []
        if files:                                       # a group of a card may hold several focal lengths
            groups.append({**g, 'files': files, 'n': len(files)} | ({'focal': take['focal']} if g['role'] == 'light' else {}))
    return _of_this_night(groups, take, homes, {g['folder'] for g in r['groups'] if g['role'] == 'light'} - homes)


def _of_this_night(groups, take, homes, others=()):
    """A folder with several nights holds darks, flats and bias of each: only those that lie nearest to the lights are used, of those as
    near as each other the ones of the same days. Flats of another night have other dust, darks another warmth. Frames the user named stay.
    others: folders of other lights. A flat that lies nearer to those was shot through their lens, so it is none of ours at all."""
    def near(g, places=homes):
        return max((len(os.path.commonprefix([Path(g['folder']).parts, Path(h).parts])) for h in places), default=0)

    def days(g):
        """days between the frames and the lights, 0 = within a day of them; None: no date to go by"""
        t = _in_order(g['files'][:1])[0][0][0]
        if t is None or not take.get('start') or not take.get('end'):
            return None
        return int(max((take['start'] - t).total_seconds(), (t - take['end']).total_seconds(), 0) // 86400)
    out = [g for g in groups if g['role'] in ('flat', 'darkflat') and not g.get('hand') and near(g, others) > near(g)]
    for role in ('dark', 'flat', 'bias', 'darkflat'):
        mine = [g for g in groups if g['role'] == role and not g.get('hand') and not any(g is x for x in out)]
        if len({g['folder'] for g in mine}) > 1:
            best = max(map(near, mine))
            away = [g for g in mine if near(g) < best]
            rest = [(g, days(g)) for g in mine if near(g) == best]
            told = [d for _, d in rest if d is not None]
            away += [g for g, d in rest if told and d is not None and d > min(told)]
            out += away
    return [g for g in groups if not any(g is x for x in out)]


def beside(groups, take=None):
    """The darks, flats and bias among the groups, one entry for each kind, camera, exposure and ISO, as takes() gives the lights.
    take: only what is used together with it"""
    out = {}
    for g in own_darks(_with({'groups': groups}, take)) if take else groups:
        if g['role'] in ('dark', 'flat', 'bias', 'darkflat') or g['role'] == 'skip' and g.get('hand') and not take:
            s = out.setdefault((g['role'], g.get('camera') or '', g['exp'], g['iso'], g.get('hand')), {**g, 'files': [], 'n': 0})
            s['files'] = s['files'] + g['files']
            s['n'] = len(s['files'])
    return list(out.values())


def recast(r, files, role):
    """The user says what these frames are -> r with their groups in that role ('hand') and the takes that are left or came new"""
    mine, groups = set(files), []
    turn = 1 + max((g.get('hand') or 0 for g in r['groups']), default=0)          # each word of the user can be taken back by itself
    for g in r['groups']:
        a, b = [f for f in g['files'] if f in mine], [f for f in g['files'] if f not in mine]
        groups += [{**g, 'files': b, 'n': len(b)}] * bool(b) + [{**g, 'files': a, 'n': len(a), 'role': role, 'hand': turn}] * bool(a)
    sets = [t for t in r['takes'] if not mine & set(t['files'])]
    if role == 'light':
        sets.append(joined(sittings(sorted(files))))
    return {**r, 'groups': groups, 'takes': sets}


def only(r, take, folder=None):
    """the answer of scan() cut down to one take, with the darks, flats and bias of the same camera"""
    groups = _with(r, take)
    left = sum(g['n'] for g in r['groups'] if g['role'] in ('light', 'skip')) - sum(g['n'] for g in groups if g['role'] in ('light', 'skip'))
    new = _camera({**r, 'groups': groups}, folder or Path(take['files'][0]).parent, split=False)
    return {**new, 'takes': [], 'take': take, 'left': left}


def scan_paths(paths, tick=None):
    """What was dropped or chosen, one path or several -> as scan() or open_image(), or {'kind': 'stacks', 'files'} for stacked FITS
    to combine. From a few RAW frames the whole take they belong to is found: 'picked' holds the ones given, 'whole' its size.
    Raises ValueError with a message for the user; a file that cannot be read never brings in the folder around it."""
    paths = [Path(p) for p in paths]
    gone = next((p for p in paths if not p.exists()), None)
    if gone:
        raise ValueError(f'Không thấy {gone.name}. File hay thư mục này có thể đã bị đổi chỗ.')
    dirs, files = [p for p in paths if p.is_dir()], [p for p in paths if p.is_file()]
    if len(dirs) == 1 and not files:
        return scan(dirs[0], tick)
    if dirs:                                                  # lights, darks and flats dropped as folders of their own
        files = [f for d in dirs for f in camera.find_frames(d)] + [f for f in files if f.suffix.lower() in camera.RAW_EXT + FITS_EXT]
        groups = camera.scan_camera(dirs[0].parent, tick=tick, files=files)
        return _camera({**BLANK, 'kind': 'camera', 'groups': groups}, dirs[0]) if groups else {**BLANK, 'kind': 'none'}
    ext = lambda e: [f for f in files if f.suffix.lower() in e]  # noqa: E731
    raws, tifs, fits_ = ext(camera.RAW_EXT), ext(TIFF_EXT), ext(FITS_EXT)
    if raws:
        return _around(raws, tick)
    if len(fits_) == 1 or len(tifs) == 1 and not fits_:
        return open_image((fits_ or tifs)[0])
    if fits_:
        info = [fits_info(f) for f in fits_]
        if any(i and (i['stacked'] or STACK_NAME.search(Path(i['file']).stem)) for i in info):
            return {**BLANK, 'kind': 'stacks', 'files': [str(f) for f in fits_]}
        groups = camera.scan_camera(fits_[0].parent, tick=tick, files=fits_)
        return _camera({**BLANK, 'kind': 'camera', 'groups': groups}, fits_[0].parent)
    if tifs:
        if len(tifs) < 3:
            raise ValueError('Ghép ảnh TIF cần ít nhất 3 tấm. Muốn mở một ảnh đã ghép thì chọn đúng một tấm.')
        groups = camera.scan_camera(tifs[0].parent, tick=tick, files=tifs)
        return {**BLANK, 'kind': 'camera', 'tif': True, 'groups': groups, 'target': guess_target(tifs[:1])}
    pics = ext(IMAGE_EXT)
    if len(pics) >= 5:
        return {**BLANK, 'kind': 'images', 'groups': _sequence(sorted(pics))}
    raise ValueError(refusal(files[0]))


def _around(raws, tick=None):
    """chosen RAW frames, and the rest of the take they come from"""
    home = raws[0].parent
    if camera.guess_role(home.name) == 'light' and camera.guess_role(raws[0].name) in (None, 'light'):
        home = home.parent                                    # lights/ beside darks/ and flats/
        files = camera.find_frames(home, 1, camera.RAW_EXT)
    else:
        files = camera.find_frames(home, 0, camera.RAW_EXT)
    mine = {str(f) for f in raws}
    row = sorted({*map(str, files), *mine})                   # in a row, as shot: camera.capped looks into runs of black frames
    r = {**BLANK, 'kind': 'camera', 'groups': camera.scan_camera(home, tick=tick, files=row)}
    for g in r['groups']:
        g['files'].sort()
        if mine & set(g['files']):
            g['role'] = 'light'                               # chosen by hand: a picture, whatever its exposure looks like
    ex = [camera.read_exif(f) for f in raws]
    cam, focal = ex[0].get('camera', ''), ex[0].get('focal')
    same = [f for g in r['groups'] if g['role'] == 'light' and (g.get('camera') or '') == cam for f in g['files']
            if camera.read_exif(f).get('focal') == focal]
    sets = _one_sky(sittings(same))
    whole = [f for t in sets if mine & set(t['files']) for f in t['files']]
    whole += sorted(mine - set(whole))
    take = {**next(t for t in sets if mine & set(t['files'])), 'files': whole, 'n': len(whole)}
    return {**only(r, take, home), 'picked': sorted(mine), 'whole': len(whole), 'left': 0}


def scan_tiffs(folder, least=3):
    """TIFF frames to stack, developed from RAW by another program or a phone, grouped like camera frames. Empty for fewer
    than `least` lights, and for a folder that is mostly JPG (a sequence for a timelapse)."""
    groups = camera.scan_camera(folder, exts=TIFF_EXT)
    lights = [Path(f) for g in groups if g['role'] == 'light' for f in g['files']]
    jpgs = sum(f.suffix.lower() in ('.jpg', '.jpeg') for f in Path(folder).iterdir())
    if len(lights) < max(least, jpgs):
        return []
    for g in groups:                                   # a burst is numbered 1, 2 … 10: in the order it was shot
        g['files'].sort(key=lambda f: [int(x) if x.isdigit() else x.lower() for x in re.split(r'(\d+)', Path(f).name)])
    return groups


def scan_images(folder, least=5):
    """JPG/TIF sequence folder for timelapse when no RAW frames are present."""
    folder = Path(folder)
    files = sorted(f for f in folder.iterdir() if f.is_file() and f.suffix.lower() in IMAGE_EXT)
    return _sequence(files) if len(files) >= least else []


def _sequence(files):
    """finished pictures in a row, for a timelapse"""
    from . import timelapse
    ex0 = timelapse.read_exif_any(files[0])
    return [{'folder': str(Path(files[0]).parent), 'role': 'light', 'camera': ex0.get('camera', ''), 'exp': float(ex0.get('exposure') or 0),
             'iso': int(ex0.get('iso') or 0), 'focal': ex0.get('focal'), 'files': [str(f) for f in files], 'n': len(files),
             'date': ex0.get('date', '')}]


def timelapse_runs(files, least=5):
    """Group continuous timelapse frames allowing gradual exposure/ISO changes (Holy Grail).
    Splits only on long pauses or camera/focal changes."""
    from datetime import datetime
    import numpy as np
    from . import timelapse
    exif = {Path(f): timelapse.read_exif_any(f) for f in files}
    when, dated = timelapse.shot_times(files, exif)
    rows = [(when[Path(f)], Path(f).name, str(f), float(exif[Path(f)].get('exposure') or 0) if dated else 0.0,
             exif[Path(f)].get('camera', ''), exif[Path(f)].get('focal')) for f in files]
    rows.sort(key=lambda r: r[:3])
    if not rows:
        return []
    gaps = [b[0] - a[0] - a[3] for a, b in zip(rows, rows[1:]) if a[4] == b[4] and a[5] == b[5]]
    usual = float(np.median(gaps)) if gaps else 0.0
    limit = usual + 30.0            # a longer stop is another set: on the D4 nights the camera had been turned in some of them
    runs = []
    for i, r in enumerate(rows):
        same_cam = i > 0 and r[4] == rows[i - 1][4] and r[5] == rows[i - 1][5]
        gap = (r[0] - rows[i - 1][0] - rows[i - 1][3]) if i > 0 else 0.0
        if i and same_cam and gap <= limit:
            runs[-1].append(r)
        else:
            runs.append([r])
    out = [{'files': [r[2] for r in x], 'start': datetime.fromtimestamp(x[0][0]), 'end': datetime.fromtimestamp(x[-1][0]),
            'exp': x[0][3], 'focal': x[0][5]} for x in runs if len(x) >= least]
    return sorted(out, key=lambda x: -len(x['files']))


def estimate_timelapse(files):
    """Rough disk and time needs for a timelapse sequence."""
    n = len(files)
    raw = sum(Path(f).stat().st_size for f in files)
    is_raw = any(Path(f).suffix.lower() in camera.RAW_EXT for f in files[:3])
    # per frame, 1280 x 853: 13.1 MB of float32 waiting for the colours of the whole set, 5.3 MB as a proxy (measured, D4)
    peak = (n * 13.2e6 + (raw / max(n, 1)) * 16 * 6) / 1e9 if is_raw else n * 5.5e6 / 1e9
    # preparing plus a 1080p export; D4, 18.5 MB a frame: 2.5 s and 4.2 s
    minutes = (raw / 1e9 * (2.8 + 3.8) + 0.8) if is_raw else (n * 0.06 + 0.3)
    return {'frames': n, 'input_gb': raw / 1e9, 'peak_gb': max(peak, 0.3), 'minutes': minutes}


def estimate_pano(files):
    """Rough disk and time needs of a Milky Way pano (measured: 14 frames of 45 MP, 19 min on a laptop CPU)."""
    n = len(files)
    raw = sum(Path(f).stat().st_size for f in files)
    return {'frames': n, 'input_gb': raw / 1e9, 'peak_gb': (n * 110e6 + 4 * 400e6) * 1.15 / 1e9 + 1.0,
            'minutes': n * 0.3 + 8}


def trail_runs(files, least=5):
    """Frames shot one right after the other with the same settings belong together; the camera may have been turned between
    two such runs. -> [{'files', 'start', 'end' (datetime), 'exp', 'focal'}], the longest first"""
    from datetime import datetime

    import numpy as np
    rows = []
    for f in files:
        e = camera.read_exif(f)
        try:
            t = datetime.strptime(e['date'], '%Y:%m:%d %H:%M:%S')
        except (KeyError, ValueError):
            continue
        rows.append((t, Path(f).name, str(f), float(e.get('exposure') or 0), e.get('focal'), e.get('iso')))
    rows.sort()
    same = [a[3:] == b[3:] for a, b in zip(rows, rows[1:])]
    rest = [(b[0] - a[0]).total_seconds() - a[3] for a, b in zip(rows, rows[1:])]
    usual = {}                                            # long-exposure noise reduction pauses as long as the exposure
    for k in {r[3:] for r in rows}:
        x = [p for p, s, a in zip(rest, same, rows) if s and a[3:] == k]
        usual[k] = float(np.median(x)) if x else 0.0
    runs = []
    for i, r in enumerate(rows):
        if i and same[i - 1] and rest[i - 1] <= usual[r[3:]] + 8:
            runs[-1].append(r)
        else:
            runs.append([r])
    out = [{'files': [r[2] for r in x], 'start': x[0][0], 'end': x[-1][0], 'exp': x[0][3], 'focal': x[0][4]} for x in runs if len(x) >= least]
    return sorted(out, key=lambda x: -len(x['files']))


def estimate_trails(files):
    """Rough disk and time needs of star trails (measured: 105 frames of 16 MP on a laptop CPU)."""
    n = len(files)
    raw = sum(Path(f).stat().st_size for f in files)
    per = raw / n
    return {'frames': n, 'input_gb': raw / 1e9, 'peak_gb': (16 * per * 6 + 5 * per * 11) / 1e9, 'minutes': raw / 1e9 * 2.4 + 1.5}


def estimate_camera(groups):
    lights = [f for g in groups if g['role'] == 'light' for f in g['files']]
    if not lights:
        return None
    raw = sum(Path(f).stat().st_size for f in lights)
    per = raw / len(lights)
    batch = min(len(lights), 120)
    grow = 2 if Path(lights[0]).suffix.lower() in TIFF_EXT else 6          # a RAW file has one colour a pixel, packed
    return {'frames': len(lights), 'input_gb': raw / 1e9, 'peak_gb': 2.5 * batch * per * grow / 1e9,
            'minutes': len(lights) * 4.0 / 60 + 20}


def estimate(sessions, mb_per_frame=16.6):
    """Dwarf runs: rough disk and time needs (local disk speeds)."""
    frames = sum(s['ok'] + s['failed'] for s in sessions)
    batch = min(160, frames)
    peak_gb = (batch * 50 * 2 + 1000) / 1024
    minutes = frames * 1.1 / 60 + 15
    return {'frames': frames, 'input_gb': frames * mb_per_frame / 1024, 'peak_gb': peak_gb, 'minutes': minutes}
