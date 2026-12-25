"""The Mac app as a user meets it (a Mac only, .github/workflows/mac.yml):

  <app>/Contents/Resources/python/bin/python3.12 gate/mac_window.py "<name>.app" <folder for pictures>

1. a project from a made-up picture runs to the end;  2. the app opens on it from the Dock's side ("open"), under its own name, and stays open;
3. pictures of the whole screen, Vietnamese and English;  4. nothing was written into the app: its signature still holds;
5. Stop ends the engine and what it started."""
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np

APP, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
PY = APP / 'Contents' / 'Resources' / 'python' / 'bin' / 'python3.12'
ENV = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}
bad = []


def ok(name, good, note=''):
    print(f"{'ok  ' if good else 'FAIL'} {name}  {note}", flush=True)
    if not good:
        bad.append(name)


def sky(f, w=2400, h=1600):
    rng = np.random.default_rng(3)
    a = rng.normal(1500, 60, (h, w, 3)).astype(np.float32)
    for x, y, s in zip(rng.uniform(20, w - 20, 1500), rng.uniform(20, h - 20, 1500), rng.pareto(1.3, 1500) * 1500):
        cv2.circle(a, (int(x * 16), int(y * 16)), 20, tuple(float(min(s, 50000) * k) for k in rng.uniform(.8, 1.2, 3)), -1, cv2.LINE_AA, 4)
    y, x = np.mgrid[0:h, 0:w]
    a = cv2.GaussianBlur(a, (0, 0), 1.2) + (np.exp(-((x - w / 2) ** 2 + (y - h / 2) ** 2) / 2 / 180 ** 2) * 2500)[..., None] * np.float32([.6, .7, 1.3])
    cv2.imwrite(str(f), np.clip(a, 0, 65535).astype(np.uint16))


def pids():
    return subprocess.run(['pgrep', '-x', 'AstroStudio'], capture_output=True, text=True).stdout.split()


def close():
    for p in pids():
        os.kill(int(p), signal.SIGTERM)
    time.sleep(2)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp())
    proj = tmp / 'Trời thử'
    sky(tmp / 'sky.tif')
    for args in (['new', proj, '--linear', tmp / 'sky.tif'], ['run', proj]):
        r = subprocess.run([PY, '-s', '-m', 'astrostudio', *args], env=ENV, cwd=tmp, capture_output=True, text=True)
    ok('a project runs to the end', r.returncode == 0 and any((proj / 'output').glob('*.tif')), r.stdout[-1500:] + r.stderr[-1500:] if r.returncode else '')
    for lang in ('vi', 'en'):
        subprocess.run(['open', '-n', '--env', f'ASTRO_LANG={lang}', str(APP), '--args', str(proj)], check=True)
        time.sleep(25)
        ok(f'open, under its own name ({lang})', len(pids()) == 1, str(pids()))
        subprocess.run(['screencapture', '-x', str(OUT / f'window-{lang}.png')])
        close()
    ok('nothing was written into the app', subprocess.run(['codesign', '--verify', '--strict', str(APP)], capture_output=True).returncode == 0)

    code = ('from astrostudio.winjob import kill_children_with_me; kill_children_with_me(); import subprocess; '
            'p = subprocess.Popen(["/bin/sleep", "300"]); print(p.pid, flush=True); p.wait()')
    p = subprocess.Popen([PY, '-s', '-c', code], env={**ENV, 'ASTRO_OWN_GROUP': '1'}, stdout=subprocess.PIPE, text=True)
    child = int(p.stdout.readline())
    from astrostudio.winjob import stop_tree
    stop_tree(p.pid)
    p.wait(10)
    time.sleep(1)
    ok('Stop ends the engine and its helper', subprocess.run(['ps', '-p', str(child)], capture_output=True).returncode != 0)
    print('FAILED: ' + ', '.join(bad) if bad else 'all good')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
