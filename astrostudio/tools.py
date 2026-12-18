"""External tool locations. Paths live in a JSON config (never hard-coded in stages), so a bundled
installer can point them at portable copies without touching the pipeline."""
import json
import os
import shutil
from pathlib import Path

PKG_DIR = Path(__file__).resolve().parent
CONFIG_DIR = Path(os.environ.get('APPDATA', Path.home())) / 'AstroStudio'
CONFIG_FILE = CONFIG_DIR / 'tools.json'

_LOCAL = Path(os.environ.get('LOCALAPPDATA', Path.home()))
DEFAULTS = {
    # siril-cli drives calibrate/register/stack/platesolve/spcc and hosts StarNet2, GraXpert and Cosmic Clarity
    'siril_cli': [r'C:\Program Files\Siril\bin\siril-cli.exe', 'siril-cli'],
    # patched Cosmic Clarity script (fixes the carriage-return progress hang); shipped in vendor/
    'cosmic_clarity_script': [str(PKG_DIR / 'vendor' / 'CosmicClarity_Native.py')],
    # Cosmic Clarity's networks (Siril's user-data folder); also holds the CPU/GPU timing the app's estimates use
    'cosmic_clarity_models': [str(_LOCAL / 'siril' / 'cosmic_clarity')],
    # GraXpert is called through Siril's own GraXpert-AI.py script (found on Siril's script path)
    'graxpert_script': ['GraXpert-AI.py'],
    'gaia_astro_catalog': [str(_LOCAL / 'siril' / 'siril_cat_dr4_healpix8_astro.dat')],
    'gaia_photo_catalog': [str(_LOCAL / 'siril' / 'siril_cat1_healpix8_xpsamp')],
}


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


def load():
    cfg = {}
    if CONFIG_FILE.exists():
        cfg = json.loads(CONFIG_FILE.read_text(encoding='utf-8'))
    out = {}
    for k, cands in DEFAULTS.items():
        out[k] = cfg.get(k) or _first_existing(cands)
    return out


def save(cfg):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(cfg, indent=2), encoding='utf-8')


def check(cfg):
    """Return a list of (name, path, ok, note)."""
    rows = []
    for k, v in cfg.items():
        if v is None:
            rows.append((k, None, False, 'not found'))
        elif os.path.isabs(v):
            rows.append((k, v, os.path.exists(v), '' if os.path.exists(v) else 'missing'))
        else:
            rows.append((k, v, True, 'resolved by Siril'))
    return rows
