"""Which sum first gives "not a number" when stars are taken off on a Mac: gate/mac_probe.py <app> <folder>"""
import subprocess
import sys
import tempfile
import threading
import traceback
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mac_window as M
import cv2
import numpy as np

import astrostudio.starless as S
from astrostudio import detail
from astrostudio.imageio import load_fits_rgb

lock, seen = threading.Lock(), {}


def flat(a):
    for x in a:
        if isinstance(x, np.ndarray) and x.dtype.kind == 'f':
            yield x
        elif isinstance(x, (tuple, list)):
            yield from flat(x)


def bad(a):
    return sum(np.count_nonzero(~np.isfinite(x)) for x in flat(a))


def watch(owner, name, label=None):
    old, label = getattr(owner, name), label or name

    def new(*a, **k):
        was = bad([*a, *k.values()])
        r = old(*a, **k)
        now = bad([r])
        if now and not was:
            with lock:
                seen[label] = seen.get(label, 0) + 1
                if seen[label] <= 3:
                    print(f'### {label}: clean in, {now} not finite out', [(x.shape, x.dtype.str, float(np.min(x)) if x.size else None, float(np.max(x)) if x.size else None)
                                                                             for x in flat(a)][:6], flush=True)
                    print(''.join(traceback.format_stack(limit=5)[:-1]), flush=True)
                    np.savez(M.OUT / f'{label}-{seen[label]}.npz', *[x for x in flat(a)], out=list(flat([r]))[0])
        return r
    setattr(owner, name, new)


warnings.simplefilter('always')
told = set()


def show(msg, kind, file, line, *a):
    with lock:
        if (file, line) not in told:
            told.add((file, line))
            print(f'!!! {msg} {Path(file).name}:{line}', flush=True)


warnings.showwarning = show
M.OUT.mkdir(parents=True, exist_ok=True)
tmp = Path(tempfile.mkdtemp())
M.sky(tmp / 'sky.tif')
subprocess.run([M.PY, '-s', '-m', 'astrostudio', 'new', tmp / 'p', '--linear', tmp / 'sky.tif'], env=M.ENV, cwd=tmp)
subprocess.run([M.PY, '-s', '-m', 'astrostudio', 'run', tmp / 'p'], env=M.ENV, cwd=tmp, capture_output=True)
rgb = load_fits_rgb(tmp / 'p' / 'cache' / '05_sharpen' / 'sharp.fits')
print('in', bad([rgb]), rgb.shape)
np.show_config()
for n in ('pull_push', 'add_grain', 'local_sky', 'grain', '_solve', 'light', 'big_stars', '_falloff', 'calm', 'small_stars'):
    watch(S, n)
for n in ('GaussianBlur', 'blur', 'pyrUp', 'pyrDown', 'resize', 'medianBlur'):
    watch(cv2, n)
for n in ('sinh', 'arcsinh', 'interp', 'einsum', 'hypot'):
    watch(np, n)
watch(np.linalg, 'solve', 'linalg.solve')
sl, hole = S.remove_stars(rgb)
print('stars off:', bad([sl]), 'not finite')
r2, s2 = detail.sharpen_nebula(rgb, np.where(np.isfinite(sl), sl, rgb), .8, print)
print('nebula:', bad([r2]), bad([s2]), 'counts', seen)
