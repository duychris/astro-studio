"""External tool locations. Paths live in a JSON config (never hard-coded in stages), so a bundled
installer can point them at portable copies without touching the pipeline."""
import json
import os
import shutil
import sys
from pathlib import Path

PKG_DIR = Path(__file__).resolve().parent


def _folders():
    """-> where this system keeps a user's settings, and the larger data that belong to this computer"""
    home, env = Path.home(), os.environ.get
    if os.name == 'nt':
        return Path(env('APPDATA', home)), Path(env('LOCALAPPDATA', home))
    if sys.platform == 'darwin':
        return (home / 'Library' / 'Application Support',) * 2
    return Path(env('XDG_CONFIG_HOME') or home / '.config'), Path(env('XDG_DATA_HOME') or home / '.local' / 'share')


_ROAMING, _LOCAL = _folders()
CONFIG_DIR = _ROAMING / 'AstroStudio'
CONFIG_FILE = CONFIG_DIR / 'tools.json'
SEEN_FILE = CONFIG_DIR / 'tools_seen.json'          # star catalogues last found in the user's own Siril, in case it forgets them

# The standalone folder (setup/build_portable.py): <root>/bundle.json, app/astrostudio, python. None = run from the repo
DATA = PKG_DIR / 'data'                             # catalogues of bright stars and objects, sensor and filter curves
BUNDLE = PKG_DIR.parent.parent if (PKG_DIR.parent.parent / 'bundle.json').is_file() else None
DEFAULTS = {
    # the files Siril's users have: found in its folder, and put there when the app downloads them
    'gaia_astro_catalog': [str(_LOCAL / 'siril' / 'siril_cat_dr4_healpix8_astro.dat')],
    'gaia_photo_catalog': [str(_LOCAL / 'siril' / 'siril_cat1_healpix8_xpsamp')],
    # optional: encodes timelapse frames to MP4 (H.264)
    'ffmpeg': ['ffmpeg'],
}
OPTIONAL = ('gaia_photo_catalog', 'ffmpeg')            # fine to be without
USER_SIRIL = {'gaia_astro_catalog': 'catalogue_gaia_astro', 'gaia_photo_catalog': 'catalogue_gaia_photo'}


if BUNDLE:
    DEFAULTS['ffmpeg'] = [str(BUNDLE / 'ffmpeg' / ('ffmpeg.exe' if os.name == 'nt' else 'ffmpeg')), 'ffmpeg']


def _first_existing(cands):
    for c in cands:
        if os.path.isabs(c):
            if os.path.exists(c):
                return c
        else:
            w = shutil.which(c)
            if w:
                return w
    return None


def user_siril():
    """Where the user's own Siril, if there is one, keeps the star catalogues both can use: they are large, nobody should need them twice"""
    out = {}
    for f in sorted((_LOCAL / 'siril').glob('config.*.ini'), reverse=True):
        try:
            rows = dict(l.split('=', 1) for l in f.read_text(encoding='utf-8', errors='replace').splitlines() if '=' in l)
        except OSError:
            continue
        for k, name in USER_SIRIL.items():
            v = rows.get(name, '').strip().replace('\\\\', '\\')
            if v and k not in out and os.path.exists(v):
                out[k] = v
    return out


def _remember(found):
    """Add what was found before and still exists; keep the result for next time."""
    try:
        old = json.loads(SEEN_FILE.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        old = {}
    new = {**{k: v for k, v in old.items() if k in USER_SIRIL and os.path.exists(v)}, **found}
    if new != old:
        try:
            CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            SEEN_FILE.write_text(json.dumps(new, indent=2), encoding='utf-8')
        except OSError:
            pass
    return new


def load():
    cfg = {}
    if CONFIG_FILE.exists():
        cfg = json.loads(CONFIG_FILE.read_text(encoding='utf-8'))
    out, mine = {}, _remember(user_siril())
    for k, cands in DEFAULTS.items():
        out[k] = cfg.get(k) or _first_existing(cands) or mine.get(k)
    return out


def save(cfg):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(cfg, indent=2), encoding='utf-8')


def check(cfg):
    """Return a list of (name, path, ok, note)."""
    rows = []
    for k, v in cfg.items():
        if v is None:
            rows.append((k, None, k in OPTIONAL, 'not set (optional)' if k in OPTIONAL else 'not found'))
        elif os.path.isabs(v):
            note = '' if os.path.exists(v) else 'missing'
            if k == 'gaia_photo_catalog' and not note:
                note = f"{len(list(Path(v).glob('*_xpsamp_*.dat')))}/48 sky regions (PCC is used for the rest)"
            rows.append((k, v, os.path.exists(v), note))
        else:
            rows.append((k, v, True, ''))
    return rows
