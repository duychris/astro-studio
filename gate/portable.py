"""Check the standalone folder made by setup/build_portable.py, or the Mac app made by setup/build_mac.py, about a minute:

  python -s gate/portable.py [folder] [--image picture.tif]

1. its Python takes nothing from outside the folder;  2. no Siril in it or used by it: the app reads RAW with its own LibRaw, knows the camera sensors, and stacks by itself (numba);
3. it writes a video with its own FFmpeg, whose licence is beside it;  4. with an empty user profile and no other Python in reach, all of this still works;
5. the window opens.  With --image: also runs a whole project on that picture in the empty profile (minutes)."""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
WIN = os.name == 'nt'
PROBE = r'''
import json, sys, os
import cv2, scipy.ndimage, scipy.optimize, astropy.io.fits, astropy.wcs
from PyQt6 import QtWidgets
from astrostudio import tools, camera, colour, ownstack, presets, raw, spcc, video
import numpy as np, subprocess
from pathlib import Path
import tempfile
root = str(tools.BUNDLE)
cfg = tools.load()
ff = video.find_ffmpeg(cfg)
mp4 = Path(tempfile.mkdtemp()) / 'thử.mp4'
with video.VideoWriter(mp4, 320, 180, fps=24, cfg=cfg) as vw:
    for i in range(12):
        vw.write(np.full((180, 320, 3), i / 12, np.float32))
rng, few = np.random.default_rng(1), Path(tempfile.mkdtemp())
for i in range(9):
    a = rng.normal(3000, 60, (3, 200, 300)); a[:, 100, 150] += 9000 * (i == 4)
    astropy.io.fits.writeto(few / f'r_{i}.fits', a.round().astype(np.uint16))
own = ownstack.stack(sorted(few.glob('*.fits')))[0]
seen = subprocess.run([str(ff), '-hide_banner', '-i', str(mp4), '-map', '0:v', '-f', 'null', '-'], capture_output=True, text=True, encoding='utf-8', errors='replace').stderr
mods = {n: getattr(m, '__file__', None) for n, m in list(sys.modules.items())}
print('@@' + json.dumps({
    'ffmpeg': str(ff), 'video': 'Video: h264' in seen and 'frame=   12' in seen,
    'stack': [float(own.mean()), float(own.std()), float(own[:, 100, 150].max())], 'compiled': os.environ['NUMBA_CACHE_DIR'],
    'root': root, 'raw': raw.version(), 'path': sys.path,
    'outside': sorted(f for f in mods.values() if f and not os.path.abspath(f).startswith(root)),
    'sensors': len(spcc.response('Sony IMX571')[1]), 'objects': len(camera._catalog()), 'curves': str(colour._database()),
    'own': [s['params'].get('off') for s in presets.linear_chain() if s['stage'] in ('sharpen', 'denoise')]}))
'''


def clean_env(home):
    """This computer's environment with an empty user profile and without the Python installed here."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('PYTHON', 'MSYS', 'XDG_', 'VIRTUAL_ENV'))}
    if not WIN:
        home.mkdir(parents=True, exist_ok=True)
        return {**env, 'PATH': '/usr/bin:/bin', 'HOME': str(home), 'PYTHONIOENCODING': 'utf-8', 'PYTHONDONTWRITEBYTECODE': '1'}
    win = os.environ['SystemRoot']
    for d in ('Local', 'Roaming'):
        (home / d).mkdir(parents=True, exist_ok=True)
    env.update(PATH=f'{win}\\System32;{win}', USERPROFILE=str(home), LOCALAPPDATA=str(home / 'Local'), APPDATA=str(home / 'Roaming'),
               PYTHONIOENCODING='utf-8')
    return env


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('folder', nargs='?', default=str(REPO / 'dist' / 'SkyRadar Astro Studio'))
    ap.add_argument('--image')
    a = ap.parse_args()
    root, bad = Path(a.folder).resolve(), []
    if root.suffix == '.app':
        root = root / 'Contents' / 'Resources'
    py = str(root / 'python' / ('python.exe' if WIN else 'bin/python3.12'))

    def ok(name, good, note=''):
        print(f"{'ok  ' if good else 'FAIL'} {name}  {note}")
        if not good:
            bad.append(name)

    with tempfile.TemporaryDirectory(prefix='portable_', ignore_cleanup_errors=True) as tmp:
        env = clean_env(Path(tmp) / 'Hồ sơ trống')
        if WIN:
            env['PYTHONPATH'] = str(REPO)             # must be ignored; on the Mac the launcher takes it away
        r = subprocess.run([py, '-c', PROBE], env=env, cwd=tmp, capture_output=True, text=True, encoding='utf-8', timeout=180)
        line = next((s for s in r.stdout.splitlines() if s.startswith('@@')), None)
        if not line:
            print(r.stdout[-1500:], r.stderr[-3000:])
            sys.exit('FAIL the folder\'s Python does not run')
        d = json.loads(line[2:])
        ok('only its own files are loaded', not d['outside'], str(d['outside'][:3] or ''))
        ok('no Siril in it', not any(root.rglob('siril*.exe' if WIN else 'siril*cli*')) and not (root / 'siril').exists())
        ok('its own LibRaw', d['raw'].startswith('0.22'), d['raw'])
        ok('the app stacks by itself, compiled into the user\'s folder', abs(d['stack'][0] - 3000) < 3 and d['stack'][1] < 25 and d['stack'][2] < 3120
           and Path(d['compiled']).is_relative_to(Path(tmp)) and any(Path(d['compiled']).rglob('*.nbc')), str([round(v, 1) for v in d['stack']]))
        ok('its own FFmpeg writes a video', Path(d['ffmpeg']).is_relative_to(root) and d['video'], d['ffmpeg'])
        ok('the licence and source address of FFmpeg', 'GNU GENERAL PUBLIC LICENSE' in (root / 'ffmpeg' / 'LICENSE').read_text(encoding='utf-8')
           and 'Source Code: https://' in (root / 'ffmpeg' / 'README.txt').read_text(encoding='utf-8'))
        ok('camera sensors for SPCC', d['sensors'] > 0, f"{d['sensors']} points")
        ok('object names', d['objects'] > 1000, str(d['objects']))
        ok('sensitivity curves', Path(d['curves']).is_relative_to(root))
        ok('noise reduction and sharpening on in new projects', d['own'] == [None, None])
        code = ('import sys; from PyQt6.QtWidgets import QApplication; app = QApplication(["x"]); from astrostudio.gui import app as g, theme; '
                'theme.apply(app); w = g.MainWindow(); w.show(); app.processEvents(); print("opened", w.windowTitle()); '
                'sys.stdout.flush(); import os; os._exit(0)')
        r = subprocess.run([py, '-c', code], env={**env, 'QT_QPA_PLATFORM': 'offscreen'}, cwd=tmp, capture_output=True, text=True,
                           encoding='utf-8', errors='replace', timeout=120)
        ok('the window opens', 'opened' in r.stdout and 'Traceback' not in r.stderr, f'exit {r.returncode} {r.stderr[-600:]}')
        if a.image and not bad:
            p = str(Path(tmp) / 'thử')
            for args in (['new', p, '--linear', a.image], ['run', p]):
                r = subprocess.run([py, '-m', 'astrostudio', *args], env=env, cwd=tmp)
            ok('a whole project, empty profile', r.returncode == 0 and bool(list((Path(p) / 'output').glob('final*.tif'))),
               ', '.join(f.name for f in (Path(p) / 'output').glob('*')))
    print('FAILED: ' + ', '.join(bad) if bad else 'all good')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
