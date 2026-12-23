"""Thin adapter around siril-cli: writes a script, runs it in a working folder, returns the log."""
import re
import os
import subprocess
import time
from pathlib import Path

from . import tools


class SirilError(RuntimeError):
    pass


# tools.py key -> (section, key) in Siril's configuration file
INIT_KEYS = {'gaia_astro_catalog': ('core', 'catalogue_gaia_astro'), 'gaia_photo_catalog': ('core', 'catalogue_gaia_photo'),
             'graxpert_exe': ('core', 'graxpert_path'), 'siril_scripts': ('gui', 'script_path')}


def init_text(cfg):
    """A Siril configuration holding only what the app needs; every other setting is Siril's own default."""
    out = {}
    for k, (sec, name) in INIT_KEYS.items():
        if cfg.get(k):
            out.setdefault(sec, []).append(f"{name}={str(cfg[k])}".replace('\\', '\\\\'))
    return '\n'.join(f'[{sec}]\n' + '\n'.join(rows) + '\n' for sec, rows in out.items())


class Siril:
    def __init__(self, exe, log=print, cfg=None):
        """cfg: tools.load(). Siril then runs on a configuration file of its own, never on the user's: Siril
        rewrites that one at every start, and during a run of ours on 2026-12-18 it fell back to defaults (no
        star catalogues)."""
        if not exe:
            raise SirilError('siril-cli not configured (python -m astrostudio tools)')
        self.exe = exe
        self.log = log
        self.cfg = cfg

    def run(self, workdir, commands, bits=32, ext='fits', name='step.ssf', quiet=False):
        """Run commands in workdir. Always pins requires/bit depth/extension: Siril persists set16bits
        between runs, which once gave 16-bit files that were then misread."""
        workdir = Path(workdir)
        workdir.mkdir(parents=True, exist_ok=True)
        head = ['requires 1.4.0', f'set{bits}bits', f'setext {ext}']
        (workdir / name).write_text('\n'.join(head + list(commands)) + '\n', encoding='utf-8')
        t0 = time.time()
        env = dict(os.environ, **tools.siril_env())
        cmd = [self.exe, '-d', str(workdir), '-s', name]
        ini = workdir / 'siril.ini'
        if self.cfg is not None:
            ini.write_text(init_text(self.cfg), encoding='utf-8')       # fresh every time: nothing leaks between runs
            cmd += ['-i', str(ini)]
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', env=env,
                             creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))  # no black window under pythonw
        out = p.stdout.read()
        p.wait()
        ini.unlink(missing_ok=True)
        (workdir / (name + '.log')).write_text(out, encoding='utf-8')
        errs = [l for l in out.splitlines() if re.search(r'\berror\b|failed|not found|Unknown command', l, re.I)
                and 'Reading sequence failed' not in l]
        if not quiet:
            self.log(f'   siril: {len(commands)} cmd(s) in {time.time() - t0:.1f}s, exit {p.returncode}')
        if p.returncode != 0:
            tail = '\n'.join((errs or out.splitlines())[-8:])
            raise SirilError(f'siril exit {p.returncode} in {workdir}:\n{tail}')
        return out


def path_arg(p):
    """Siril script arguments: forward slashes, quoted when they hold spaces."""
    s = str(p).replace('\\', '/')
    return f'"{s}"' if ' ' in s else s


def parse_fwhm(log):
    m = re.findall(r'FWHM\s*[:=]?\s*([0-9.]+)', log)
    return float(m[-1]) if m else None
