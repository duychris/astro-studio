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
            for tok in re.findall(r'(?:M|NGC|IC|Sh2-?)\s?\d+', part, re.I):
                hit = camera.lookup(tok)
                if hit:
                    return hit[2]
    return ''


def scan(folder):
    """-> {'kind': 'camera'|'seestar'|'dwarf'|'none', 'groups': [...], 'sessions': [...], 'calib', 'target'}"""
    folder = Path(folder)
    base = {'groups': [], 'sessions': [], 'calib': None, 'target': ''}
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
    groups = camera.scan_camera(folder)
    if groups:
        lights = [f for g in groups if g['role'] == 'light' for f in g['files'][:1]]
        return {**base, 'kind': 'camera', 'groups': groups, 'target': guess_target(lights + [str(folder)])}
    return {**base, 'kind': 'none'}


def estimate_camera(groups):
    lights = [f for g in groups if g['role'] == 'light' for f in g['files']]
    if not lights:
        return None
    raw = sum(Path(f).stat().st_size for f in lights)
    per = raw / len(lights)
    batch = min(len(lights), 120)
    return {'frames': len(lights), 'input_gb': raw / 1e9, 'peak_gb': 2.5 * batch * per * 6 / 1e9,
            'minutes': len(lights) * 4.0 / 60 + 20}


def estimate(sessions, mb_per_frame=16.6):
    """Dwarf runs: rough disk and time needs (local disk speeds)."""
    frames = sum(s['ok'] + s['failed'] for s in sessions)
    batch = min(160, frames)
    peak_gb = (batch * 50 * 2 + 1000) / 1024
    minutes = frames * 1.1 / 60 + 15
    return {'frames': frames, 'input_gb': frames * mb_per_frame / 1024, 'peak_gb': peak_gb, 'minutes': minutes}
