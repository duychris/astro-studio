"""The stacked picture (or the joined panorama) as files of its own in output/, written before any editing: a 32-bit FITS, a 16-bit TIFF
(both linear, nothing stretched) and a small stretched JPG to look at. It is no pipeline step, so no cache key changes."""
import json
import os
import re
import shutil
from pathlib import Path

import cv2
import numpy as np
from astropy.io import fits

from . import icc
from .imageio import TIFF_COLOR_MARK, autostretch, load_fits_rgb, set_tiff_software, to_u16

KEEP_FREE = 3e9                 # bytes the later steps still need: with less left, a run does not write these files by itself
SUFFIX = {'fits': '_32bit.fits', 'tif': '_16bit.tif', 'jpg': '_preview.jpg'}


class DiskFull(OSError):
    pass


def options(root):
    """{'kinds': which files to write (none = no export), 'dir': folder, '' = output/ of the project}. A file of its own beside
    project.json: a run keeps project.json in memory, and the choice may change while it runs."""
    try:
        d = json.loads((Path(root) / 'stack_export.json').read_text(encoding='utf-8'))
        return {'kinds': [k for k in SUFFIX if k in d['kinds']], 'dir': str(d.get('dir') or '')}
    except (OSError, ValueError, KeyError, TypeError):
        return {'kinds': list(SUFFIX), 'dir': ''}


def set_options(root, kinds, folder=''):
    f = Path(root) / 'stack_export.json'
    tmp = f.with_suffix('.tmp')
    tmp.write_text(json.dumps({'kinds': list(kinds), 'dir': str(folder)}, ensure_ascii=False), encoding='utf-8')
    os.replace(tmp, f)


def folder_of(root):
    d = options(root)['dir']
    return Path(d) if d else Path(root) / 'output'


def source_index(pipeline):
    """Index of the step whose 'linear' is the finished stack or panorama; None when the project started from one picture"""
    names = [s['stage'] for s in pipeline]
    for n in ('pano_view', 'pano', 'star_trails'):
        if n in names:
            return names.index(n)
    if 'combine' in names:      # above a landscape the sharp land joins the sky one step later
        return names.index('mw_split') if 'mw_split' in names else names.index('combine')
    return None


def _stamp(f):
    s = os.stat(f)
    return [s.st_size, s.st_mtime_ns]


def _untouched(rec):
    """are these files just as the app wrote them (or gone)? Then they may be replaced"""
    return all(not Path(f).exists() or _stamp(f) == list(s) for f, s in rec.items())


def base_name(outdir, name, kind, rec):
    """<name>_<kind>, or _v2, _v3... when files of that name are not the app's own or were changed since"""
    n = 1
    while True:
        base = f'{name}_{kind}' + (f'_v{n}' if n > 1 else '')
        old = [str(outdir / (base + s)) for s in SUFFIX.values()]
        if all(not Path(f).exists() or f in rec for f in old) and _untouched({f: rec[f] for f in old if f in rec}):
            return base
        n += 1


def _put(dst, write):
    """write beside, then swap in: a run stopped half-way leaves no broken file"""
    tmp = dst.with_name(dst.name + '.part')
    try:
        write(tmp)
        os.replace(tmp, dst)
    finally:
        tmp.unlink(missing_ok=True)


def export(proj, keep_free=0):
    """Writes the files of a finished stack; -> their paths. The record goes into proj.data['stack_files'] (the caller saves)."""
    kinds = options(proj.root)['kinds']
    if not kinds:
        return []
    i = source_index(proj.data['pipeline'])
    if i is None:
        raise RuntimeError('dự án này mở từ một ảnh có sẵn, không có bước ghép')
    state = proj.data['state'].get(proj.stage_id(i), {})
    art = state.get('art', {}) if state.get('status') == 'done' else {}
    src = art.get('linear')
    if not src or not Path(src).exists():
        raise RuntimeError('chưa có ảnh ghép, hoặc tệp trung gian đã bị xoá')
    with fits.open(src) as h:
        hdr, points = h[0].header.copy(), h[0].size
    outdir = folder_of(proj.root)
    outdir.mkdir(parents=True, exist_ok=True)
    need = points * (4 * ('fits' in kinds) + 2 * ('tif' in kinds)) + 5e6
    if shutil.disk_usage(outdir).free < need + keep_free:
        raise DiskFull(f'ổ đĩa còn ít chỗ (cần khoảng {need / 1e9:.1f} GB)')
    stage = proj.data['pipeline'][i]['stage']
    rec = dict(proj.data.get('stack_files', {}).get('files', {}))
    name = re.sub(r'[\\/:*?"<>|]', '_', proj.data['name']).strip(' .') or 'anh'
    base = base_name(outdir, name, 'pano' if stage.startswith('pano') else 'stack', rec)
    out = {k: outdir / (base + SUFFIX[k]) for k in kinds}
    meta = art.get('meta', {})
    for key, k in (('FOCALLEN', 'focal'), ('XPIXSZ', 'pixelsize'), ('INSTRUME', 'camera')):       # so that 'Mở ảnh' knows the lens
        if meta.get(k) and not hdr.get(key):
            try:
                hdr[key] = meta[k]
            except ValueError:                                 # a header takes plain ASCII only
                pass
    real = _real_colours(art, stage)
    if real:
        hdr['ASTCOLOR'] = (True, 'camera colours already turned into sRGB')
    a = load_fits_rgb(src)
    unit = _unit(art, stage)
    if unit:                                                       # as the stack is: without the pedestal and the scale the app works with
        from .mwlayers import srgb
        from .nightscape import PEDESTAL
        a = np.clip((a if stage == 'star_trails' else a - PEDESTAL) * np.float32(unit), 0, 1)

    def small(f):
        step = max(1, a.shape[1] // 1600)
        s = cv2.resize(a, (a.shape[1] // step, a.shape[0] // step), interpolation=cv2.INTER_AREA)
        s = ((srgb(s) if unit else np.clip(autostretch(s, plain=True), 0, 1)) * 255).astype(np.uint8)
        ok, buf = cv2.imencode('.jpg', s[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
        if not ok:
            raise OSError(f'cannot encode {f}')
        buf.tofile(str(f))
        icc.tag(f)                                                 # the TIFF and FITS hold light as it is, not sRGB: no label

    def tif(f):
        ok, buf = cv2.imencode('.tif', to_u16(a)[..., ::-1])
        if not ok:
            raise OSError(f'cannot encode {f}')
        if real:
            Path(f).write_bytes(set_tiff_software(buf.tobytes(), TIFF_COLOR_MARK))
        else:
            buf.tofile(str(f))

    write = {'fits': lambda f: fits.writeto(f, np.flipud(a).transpose(2, 0, 1), hdr, overwrite=True),
             'tif': tif, 'jpg': small}
    for k in kinds:
        _put(out[k], write[k])
    files = [str(f) for f in out.values()]
    old = proj.data.get('stack_files', {})
    also = [f for f in old.get('last', []) if old.get('key') == state.get('key') and f not in files and Path(f).exists()]
    proj.data['stack_files'] = {'key': state.get('key'), 'last': files + also,
                                'files': {**{f: s for f, s in rec.items() if Path(f).exists()}, **{f: _stamp(f) for f in files}}}
    return files


def _unit(art, stage):
    """see stages_milkyway.shown_as_shot; None for every other kind of picture"""
    if stage == 'star_trails':
        info = art.get('trails_info') or {}
        return float(info.get('unit', 1)) if info.get('own') else None
    if stage not in ('mw_split', 'pano_view') or not art.get('sky_info'):
        return None
    from .stages_milkyway import shown_as_shot
    try:
        return shown_as_shot(art['sky_info'])
    except (OSError, ValueError, KeyError):
        return None


def _real_colours(art, stage):
    """was the camera's colour matrix applied to this picture? (mw_split and pano_view note it in sky.json)"""
    if stage == 'star_trails':
        return True
    if stage not in ('mw_split', 'pano_view') or not art.get('sky_info'):
        return False
    try:
        return bool(json.loads(Path(art['sky_info']).read_text(encoding='utf-8')).get('colour'))
    except (OSError, ValueError):
        return False


def current(proj):
    """-> (files of the last export that still exist, do they show the stack as it is now?)"""
    d = proj.data.get('stack_files') or {}
    files = [f for f in d.get('last', []) if Path(f).exists()]
    i = source_index(proj.data['pipeline'])
    return files, bool(files) and i is not None and d.get('key') == proj.keys()[i]


def complete(proj):
    """is every kind of file asked for there, in the folder asked for, and up to date?"""
    files, fresh = current(proj)
    there = [Path(f).name for f in files if Path(f).parent == folder_of(proj.root)]
    return fresh and all(any(n.endswith(SUFFIX[k]) for n in there) for k in options(proj.root)['kinds'])
