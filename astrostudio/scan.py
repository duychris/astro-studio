"""Find data in a folder the user drops in, for the Import screen.

Main path: camera RAW (DSLR / mirrorless) with optional darks / flats / bias / dark-flats.
Options: Dwarf 3 sessions (shotsInfo.json + CALI_FRAME) and Seestar sub folders (CFA FITS)."""
import json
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
    """Object name from folder/file names that the catalogues know (e.g. 'M42_Orion' -> M42)."""
    for p in paths:
        for part in [Path(p).stem, Path(p).name] + [q.name for q in Path(p).parents][:3]:
            for tok in re.findall(r'(?<![a-z])(?:M|NGC|IC|Sh2-?)\s?\d+(?!\d)', part, re.I):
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
            'iso': int(num('ISOSPEED') or 0), 'flat_used': any('flat' in str(x).lower() for x in h.get('HISTORY', [])),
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
    a RAW frame shows the camera's own embedded JPEG, an 8-bit TIFF as it is."""
    import numpy as np
    p = Path(path)
    ext = p.suffix.lower()
    if ext in camera.RAW_EXT:
        import cv2
        jpg = camera.embedded_jpeg(p)
        img = cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION) if jpg else None
        if img is None:
            return None
        s = max(1, img.shape[1] // width)
        img = np.rot90(img[::s, ::s], {3: 2, 6: -1, 8: 1}.get(camera.read_exif(p).get('orientation'), 0))   # as the camera was held
        return np.ascontiguousarray(img[..., ::-1], dtype=np.float32) / 255.0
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
    import cv2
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
        if not a or not b or min(a[1], b[1]) < 0.7 or a[0].shape != b[0].shape:
            continue
        my, mx = int(0.08 * a[0].shape[0]), int(0.08 * a[0].shape[1])
        told += 1
        moved += cv2.matchTemplate(b[0], a[0][my:-my, mx:-mx], cv2.TM_CCOEFF_NORMED).max() < 0.58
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


def scan(folder):
    """'Stack': -> {'kind': 'camera'|'seestar'|'dwarf'|'none', 'groups': [...], 'sessions': [...], 'calib', 'target',
    'stacks': already-stacked FITS found (left out of the groups; the Import screen offers them for 'Mở ảnh')}"""
    folder = Path(folder)
    base = {'groups': [], 'sessions': [], 'calib': None, 'target': '', 'stacks': [], 'pano': False}
    if folder.is_file():
        folder = folder.parent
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
    groups = camera.scan_camera(folder, skip=[s['file'] for s in stacks])
    if groups:
        lights = [f for g in groups if g['role'] == 'light' for f in g['files'][:1]]
        every = [f for g in groups if g['role'] == 'light' for f in g['files']]
        return {**base, 'kind': 'camera', 'groups': groups, 'target': guess_target(lights + [str(folder)]),
                'stacks': stacks, 'pano': is_pano(every)}
    tifs = [] if stacks else scan_tiffs(folder)        # pictures beside a stacked FITS are most likely looks at it
    if tifs:
        lights = [g['files'][0] for g in tifs if g['role'] == 'light']
        return {**base, 'kind': 'camera', 'tif': True, 'groups': tifs, 'target': guess_target(lights + [str(folder)])}
    imgs = [] if stacks else scan_images(folder)
    if imgs:
        return {**base, 'kind': 'images', 'groups': imgs}
    return {**base, 'kind': 'none', 'stacks': stacks}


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
    if len(files) < least:
        return []
    from . import timelapse
    ex0 = timelapse.read_exif_any(files[0])
    return [{'folder': str(folder), 'role': 'light', 'camera': ex0.get('camera', ''), 'exp': float(ex0.get('exposure') or 0),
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
