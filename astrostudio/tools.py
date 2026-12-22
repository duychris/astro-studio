"""External tool locations. Paths live in a JSON config (never hard-coded in stages), so a bundled
installer can point them at portable copies without touching the pipeline."""
import json
import os
import shutil
from pathlib import Path

PKG_DIR = Path(__file__).resolve().parent
CONFIG_DIR = Path(os.environ.get('APPDATA', Path.home())) / 'AstroStudio'
CONFIG_FILE = CONFIG_DIR / 'tools.json'
SEEN_FILE = CONFIG_DIR / 'tools_seen.json'          # paths last found in the user's Siril, in case it forgets them

_LOCAL = Path(os.environ.get('LOCALAPPDATA', Path.home()))
# The standalone folder (setup/build_portable.py): <root>/bundle.json, app/astrostudio, python, siril. None = run from the repo
BUNDLE = PKG_DIR.parent.parent if (PKG_DIR.parent.parent / 'bundle.json').is_file() else None
# what the bundled Siril keeps for itself, apart from the Siril the user may have installed
SIRIL_HOME = _LOCAL / 'AstroStudio' / 'siril'
SPCC_DB = 'siril-spcc-database'                      # sensor and filter curves; Siril reads it from its data folder
DEFAULTS = {
    # siril-cli drives calibrate/register/stack/platesolve/spcc and hosts Cosmic Clarity (and, for older
    # projects, StarNet2 and GraXpert)
    'siril_cli': [r'C:\Program Files\Siril\bin\siril-cli.exe', 'siril-cli'],
    # patched Cosmic Clarity script (fixes the carriage-return progress hang); shipped in vendor/
    'cosmic_clarity_script': [str(PKG_DIR / 'vendor' / 'CosmicClarity_Native.py')],
    # Cosmic Clarity's networks (Siril's user-data folder); also holds the CPU/GPU timing the app's estimates use
    'cosmic_clarity_models': [str(_LOCAL / 'siril' / 'cosmic_clarity')],
    # GraXpert is called through Siril's own GraXpert-AI.py script (found on Siril's script path)
    'graxpert_script': ['GraXpert-AI.py'],
    'gaia_astro_catalog': [str(_LOCAL / 'siril' / 'siril_cat_dr4_healpix8_astro.dat')],
    'gaia_photo_catalog': [str(_LOCAL / 'siril' / 'siril_cat1_healpix8_xpsamp')],
    # no default place: taken from the user's own Siril settings (USER_SIRIL) unless tools.json says otherwise
    'starnet_exe': [],
    'starnet_weights': [],
    'graxpert_exe': [],
    'siril_scripts': [],
}
OPTIONAL = ('starnet_exe', 'starnet_weights', 'graxpert_exe', 'siril_scripts', 'graxpert_script')     # fine to be without
# the same facts in the configuration of the Siril the user runs by hand (read only)
USER_SIRIL = {'gaia_astro_catalog': 'catalogue_gaia_astro', 'gaia_photo_catalog': 'catalogue_gaia_photo',
              'starnet_exe': 'starnet_exe', 'starnet_weights': 'starnet_weights', 'graxpert_exe': 'graxpert_path',
              'siril_scripts': 'script_path'}


if BUNDLE:
    DEFAULTS['siril_cli'] = [str(BUNDLE / 'siril' / 'bin' / 'siril-cli.exe')]
    OPTIONAL += ('cosmic_clarity_script', 'cosmic_clarity_models')


def ai_ready():
    """Can the AI steps (sharpen, denoise) run? Not in the standalone folder: they need Siril's own Python with torch, and
    the networks may not be shipped (docs/nghien-cuu/standalone.md)."""
    return BUNDLE is None


def siril_env():
    """Extra environment for siril-cli: the bundled one gets data and settings folders of its own; else nothing."""
    if not BUNDLE:
        return {}
    db = SIRIL_HOME / SPCC_DB
    if not db.is_dir():
        SIRIL_HOME.mkdir(parents=True, exist_ok=True)
        tmp = SIRIL_HOME / f'{SPCC_DB}.{os.getpid()}'
        shutil.copytree(BUNDLE / 'siril' / SPCC_DB, tmp)
        try:
            tmp.rename(db)
        except OSError:                              # another run was first
            shutil.rmtree(tmp, ignore_errors=True)
    # MSYSTEM: Siril then leaves its Python alone. Without it, it takes any Python on the computer and builds an environment
    # from it at the first start, which wants the internet; nothing here runs Siril's Python scripts (ai_ready)
    return {'XDG_DATA_HOME': str(SIRIL_HOME), 'XDG_CONFIG_HOME': str(SIRIL_HOME / 'config'),
            'XDG_CACHE_HOME': str(SIRIL_HOME / 'cache'), 'MSYSTEM': 'UCRT64'}


def siril_share():
    """Candidate folders of Siril's own files (object catalogues), best first."""
    exe = Path(load().get('siril_cli') or '')
    return [exe.parent.parent / 'share' / 'siril', Path(r'C:\Program Files\Siril\share\siril'), Path('/usr/share/siril')]


def _first_existing(cands):
    for c in cands:
        if os.path.isabs(c):
            if os.path.exists(c):
                return c
        else:
            w = shutil.which(c)
            if w:
                return w
            if c.endswith('.py'):          # resolved by Siril at run time
                return c
    return None


def user_siril():
    """Paths set in the user's own Siril, newest 1.x configuration first; {} when Siril was never opened."""
    out = {}
    for f in sorted((_LOCAL / 'siril').glob('config.*.ini'), reverse=True):
        try:
            rows = dict(l.split('=', 1) for l in f.read_text(encoding='utf-8', errors='replace').splitlines() if '=' in l)
        except OSError:
            continue
        for k, name in USER_SIRIL.items():
            v = rows.get(name, '').strip().replace('\\\\', '\\')
            if v and k not in out and (k == 'siril_scripts' or os.path.exists(v)):
                out[k] = v
    return out


def _remember(found):
    """Add what was found before and still exists; keep the result for next time."""
    try:
        old = json.loads(SEEN_FILE.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        old = {}
    new = {**{k: v for k, v in old.items() if k == 'siril_scripts' or os.path.exists(v)}, **found}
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
    if BUNDLE:                                       # tools.json may name the Siril of an earlier, installed setup
        out['siril_cli'] = _first_existing(DEFAULTS['siril_cli'])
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
        elif k == 'siril_scripts':
            rows.append((k, v, True, ''))
        elif os.path.isabs(v):
            note = '' if os.path.exists(v) else 'missing'
            if k == 'gaia_photo_catalog' and not note:
                note = f"{len(list(Path(v).glob('*_xpsamp_*.dat')))}/48 sky regions (PCC is used for the rest)"
            rows.append((k, v, os.path.exists(v), note))
        else:
            rows.append((k, v, True, 'resolved by Siril'))
    return rows
