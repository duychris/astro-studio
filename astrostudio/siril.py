"""Thin adapter around siril-cli: writes a script, runs it in a working folder, returns the log."""
import re
import threading
import os
import subprocess
import time
from pathlib import Path

from . import tools


class SirilError(RuntimeError):
    pass


# tools.py key -> (section, key) in Siril's configuration file
INIT_KEYS = {'gaia_astro_catalog': ('core', 'catalogue_gaia_astro'), 'gaia_photo_catalog': ('core', 'catalogue_gaia_photo'),
             'starnet_exe': ('core', 'starnet_exe'), 'starnet_weights': ('core', 'starnet_weights'),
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
        rewrites that one at every start, and during a run of ours on 2026-12-18 it fell back to defaults (no StarNet,
        no star catalogues)."""
        if not exe:
            raise SirilError('siril-cli not configured (python -m astrostudio tools)')
        self.exe = exe
        self.log = log
        self.cfg = cfg

    def run(self, workdir, commands, bits=32, ext='fits', name='step.ssf', quiet=False):
        """Run commands in workdir. Always pins requires/bit depth/extension: Siril persists set16bits
        between runs, which once made StarNet write 16-bit files that were then misread."""
        workdir = Path(workdir)
        workdir.mkdir(parents=True, exist_ok=True)
        head = ['requires 1.4.0', f'set{bits}bits', f'setext {ext}']
        (workdir / name).write_text('\n'.join(head + list(commands)) + '\n', encoding='utf-8')
        t0 = time.time()
        # stream the output so the app can show % while long steps (AI sharpen / denoise) run
        # siril-cli buffers its stdout when piped, so live % comes from a file the AI scripts write
        pfile = workdir / 'progress.txt'
        pfile.unlink(missing_ok=True)
        env = dict(os.environ, ASTROSTUDIO_PROGRESS=str(pfile), **tools.siril_env())
        cmd = [self.exe, '-d', str(workdir), '-s', name]
        ini = workdir / 'siril.ini'
        if self.cfg is not None:
            ini.write_text(init_text(self.cfg), encoding='utf-8')       # fresh every time: nothing leaks between runs
            cmd += ['-i', str(ini)]
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', env=env,
                             creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))  # no black window under pythonw
        last = [None, -10]
        stop = threading.Event()

        def report(pct, label):
            if quiet:
                return
            if label != last[0] or abs(pct - last[1]) >= 2 or (pct == 100 and last[1] != 100):
                self.log(f'   %% {pct} {label}'.rstrip())
                last[:] = [label, pct]

        def watch():
            seen = None
            while not stop.wait(0.7):
                try:
                    txt = pfile.read_text(encoding='utf-8').strip()
                except OSError:
                    continue
                if txt and txt != seen:
                    seen = txt
                    pct, _, label = txt.partition(' ')
                    if pct.isdigit():
                        report(int(pct), label)

        th = threading.Thread(target=watch, daemon=True)
        th.start()
        out = p.stdout.read()
        p.wait()
        stop.set()
        th.join(2)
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


# "progress: Photometric color calibration in progress..., 37.00%"  or  "log:   [####------]  20%  Luma stellar"
_PCT_SIRIL = re.compile(r'^progress:\s*(.*?)[,\s]*(\d+(?:\.\d+)?)%')
_PCT_BAR = re.compile(r'^log:\s*\[[#-]+\]\s*(\d+)%\s*(.*)')


def parse_progress(line):
    """(percent, label) from a Siril output line, or None."""
    m = _PCT_BAR.search(line)
    if m:
        return int(m.group(1)), m.group(2).strip()
    m = _PCT_SIRIL.search(line)
    if m:
        return int(float(m.group(2))), m.group(1).strip(' ,.')
    return None


def path_arg(p):
    """Siril script arguments: forward slashes, quoted when they hold spaces."""
    s = str(p).replace('\\', '/')
    return f'"{s}"' if ' ' in s else s


def parse_fwhm(log):
    m = re.findall(r'FWHM\s*[:=]?\s*([0-9.]+)', log)
    return float(m[-1]) if m else None
