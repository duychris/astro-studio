"""The Linux app as a user meets it (.github/workflows/linux.yml), under an X server without a screen:

  <file>.AppImage --python gate/linux_window.py <file>.AppImage <folder for pictures>

1. a project from a made-up picture runs to the end;  2. the window opens on it, Vietnamese and English, and stays open;  3. pictures of the screen;
4. Stop ends the engine and what it started;  5. where there is weston: the window opens on Wayland too."""
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mac_window import APP, OUT, bad, ok, sky

GRAB = 'import sys; from PyQt6.QtGui import QGuiApplication; a = QGuiApplication([]); a.primaryScreen().grabWindow(0).save(sys.argv[1])'


def astro(*args, **env):
    return subprocess.run([sys.executable, '-s', *map(str, args)], env={**os.environ, **env}, capture_output=True, text=True)


def window(name, proj, seconds=25, **env):
    """the app opened as a user does, by its file; -> what it printed"""
    with open(OUT / f'{name}.txt', 'w+') as log:
        p = subprocess.Popen([str(APP), str(proj)], env={**os.environ, **env}, stdout=log, stderr=log, start_new_session=True)
        time.sleep(seconds)
        alive = p.poll() is None
        if 'WAYLAND_DISPLAY' not in env:
            astro('-c', GRAB, OUT / f'{name}.png')
        try:
            os.killpg(p.pid, 9)
        except ProcessLookupError:
            pass
        log.seek(0)
        said = log.read()
    ok(f'the window opens and stays ({name})', alive and 'Traceback' not in said, said[-900:])
    if not alive:                                    # what the system lacks
        qt = Path(sys.prefix) / 'lib/python3.12/site-packages/PyQt6'
        out = subprocess.run(['ldd', *map(str, [*qt.glob('*.so'), *(qt / 'Qt6/plugins/platforms').glob('*.so')])], capture_output=True, text=True).stdout
        print('missing:', sorted({x.split()[0] for x in out.splitlines() if 'not found' in x}))
    return said


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    print(next((x.split('=')[1].strip('"\n') for x in open('/etc/os-release') if x.startswith('PRETTY_NAME')), ''), flush=True)
    tmp = Path(tempfile.mkdtemp())
    proj = tmp / 'Trời thử'
    sky(tmp / 'sky.tif')
    for args in (('new', proj, '--linear', tmp / 'sky.tif'), ('run', proj)):
        r = astro('-m', 'astrostudio', *args)
    ok('a project runs to the end', r.returncode == 0 and any((proj / 'output').glob('*.tif')), r.stdout[-1500:] + r.stderr[-1500:] if r.returncode else '')
    made = cv2.imdecode(np.fromfile(next((proj / 'output').glob('*.jpg')), np.uint8), 1)
    cv2.imwrite(str(OUT / 'result.jpg'), made)
    ok('the picture has light in it', 5 < np.median(made) < 120 and np.percentile(made, 99) > 100, str(np.percentile(made, [1, 50, 99])))
    for lang in ('vi', 'en'):
        window(lang, proj, ASTRO_LANG=lang)
        shot = cv2.imread(str(OUT / f'{lang}.png'))
        if shot is None:
            ok(f'a picture of the screen ({lang})', False)
            continue
        h, w = shot.shape[:2]
        ok(f'the picture is in the window ({lang})', shot[int(h * .3):int(h * .6), int(w * .2):int(w * .5)].max() > 100)
    if shutil.which('weston'):
        run = tmp / 'run'
        run.mkdir(mode=0o700)
        on = {'XDG_RUNTIME_DIR': str(run), 'WAYLAND_DISPLAY': 'wayland-7'}
        w = subprocess.Popen(['weston', '--backend=headless', '--socket=wayland-7', '--idle-time=0'], env={**os.environ, **on}, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
        time.sleep(3)
        said = window('wayland', proj, **on, QT_QPA_PLATFORM='wayland')
        ok('Wayland itself, not X11 instead', 'Could not' not in said, said[-600:])
        w.kill()

    code = ('from astrostudio.winjob import kill_children_with_me; kill_children_with_me(); import subprocess; '
            'p = subprocess.Popen(["sleep", "300"]); print(p.pid, flush=True); p.wait()')
    p = subprocess.Popen([sys.executable, '-s', '-c', code], env={**os.environ, 'ASTRO_OWN_GROUP': '1'}, stdout=subprocess.PIPE, text=True)
    child = int(p.stdout.readline())
    from astrostudio.winjob import stop_tree
    stop_tree(p.pid)
    p.wait(10)
    time.sleep(1)
    said = Path(f'/proc/{child}/stat')               # in a container nobody may collect it: dead all the same
    ok('Stop ends the engine and its helper', not said.exists() or said.read_text().split(') ')[1][0] == 'Z')
    print('FAILED: ' + ', '.join(bad) if bad else 'all good')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
