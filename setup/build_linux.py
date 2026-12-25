"""Build the Linux app: one file, an AppImage for x86-64. Runs on Ubuntu 22.04 (what it is built on is the oldest it runs on); GitHub's does it
(.github/workflows/linux.yml):

  python3 setup/build_linux.py --native <folder of setup/native.sh> [--out dist]

  <out>/AstroStudio.AppDir    AppRun, the menu entry and icon, and usr/: bundle.json, app/astrostudio, python, ffmpeg, laid out as in the Windows folder
  <out>/SkyRadar-Astro-Studio-<version>-linux-x86_64.AppImage

An AppImage is a small program (`RUNTIME`) with a squashfs picture of that folder behind it: opened, it mounts the picture and starts AppRun.
Needs: apt-get install squashfs-tools patchelf, and what Qt's window wants (linux.yml)."""
import argparse
import hashlib
import os
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

from build_mac import NAME, QT, REPO, fetch, fetch_python, packages, put_app, run, trim_python

RUNTIME = ('https://github.com/AppImage/type2-runtime/releases/download/20251108/runtime-x86_64',
           '2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d')
ID = 'vn.skyradar.astrostudio'
PLUGINS = ('platforms', 'platforminputcontexts', 'platformthemes', 'styles', 'imageformats', 'iconengines', 'xcbglintegrations',
           'wayland-decoration-client', 'wayland-graphics-integration-client', 'wayland-shell-integration')
# Qt needs these small libraries and many a Linux lacks some: Debian and its kin put each in a package of its own. They go into the app,
# whichever Qt asks for; libxcb itself, X11, OpenGL, fonts, GLib are the system's own, made to fit its drivers.
OURS = re.compile(r'lib(xcb-(?!dri|glx|present)[\w-]+|xkbcommon[\w-]*|X11-xcb|gthread-2\.0|SM|ICE|uuid|Xau|Xdmcp|bsd|md)\.so')
RUN = '''#!/bin/sh
# nothing of the user's own Python gets in, and nothing is written into the app
here=$(dirname "$(readlink -f "$0")")
unset PYTHONPATH PYTHONHOME PYTHONSTARTUP QT_PLUGIN_PATH QT_QPA_PLATFORM_PLUGIN_PATH
export PYTHONNOUSERSITE=1 PYTHONSAFEPATH=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1
[ "$1" = --python ] && { shift; exec "$here/usr/python/bin/python3.12" "$@"; }
exec "$here/usr/python/bin/python3.12" -s -m astrostudio gui "$@"
'''
MENU = f'''[Desktop Entry]
Type=Application
Name={NAME}
Comment=Astrophotography: stacking and finishing
Comment[vi]=Ghép và hoàn thiện ảnh thiên văn
Exec=AppRun %f
Icon={ID}
Categories=Graphics;Photography;Science;Astronomy;
StartupWMClass={ID}
Terminal=false
'''


def needs(f):
    return re.findall(r'\(NEEDED\).*\[(.+?)\]', run('readelf', '-d', f))


def trim_qt(pyqt):
    """PyQt6 brings all of Qt: keep three modules, the plugins a window needs, and the libraries these use."""
    for f in pyqt.iterdir():
        if f.is_dir() and f.name != 'Qt6':
            shutil.rmtree(f)
        elif f.suffix == '.so' and f.name.split('.')[0] not in QT:
            f.unlink()
    qt = pyqt / 'Qt6'
    for f in qt.iterdir():
        if f.is_dir() and f.name not in ('lib', 'plugins', 'translations'):
            shutil.rmtree(f)
    for f in (qt / 'translations').iterdir():
        if not f.name.startswith('qtbase_'):
            f.unlink()
    for f in (qt / 'plugins').iterdir():
        if f.name not in PLUGINS:
            shutil.rmtree(f)
    for f in (qt / 'plugins').rglob('*.so'):          # a plugin for something the app does not have goes
        if any(re.match(r'libQt6(Pdf|Qml|Quick|VirtualKeyboard|WaylandCompositor|Eglfs|EglFS)', n) for n in needs(f)) or re.search('eglfs|linuxfb|vnc|vk', f.name):
            f.unlink()
    lib, keep = qt / 'lib', set()
    todo = {n for f in [*pyqt.glob('*.so'), *(qt / 'plugins').rglob('*.so')] for n in needs(f)}
    while todo:
        n = todo.pop()
        if n not in keep and (lib / n).exists():
            keep.add(n)
            todo |= set(needs(lib / n))
    for f in lib.iterdir():
        if f.name not in keep:
            shutil.rmtree(f) if f.is_dir() else f.unlink()
    print('   Qt:', ' '.join(sorted(keep)), flush=True)
    took, theirs = {}, set()
    for f in [*pyqt.glob('*.so'), *(qt / 'plugins').rglob('*.so'), *[lib / n for n in keep]]:
        for name, at in re.findall(r'(\S+) => (.+?)(?: \(0x|$)', run('ldd', f), flags=re.M):
            if at == 'not found':
                if OURS.match(name):
                    sys.exit(f'{f.name} needs {name}: install it here')
                theirs.add(f'{name} (only for {f.name})')         # GTK for the GNOME look, say: without it Qt leaves that plugin aside
            elif OURS.match(name):
                took[name] = at
            elif not Path(at).is_relative_to(qt):
                theirs.add(name)
    for n, at in took.items():                        # beside Qt's own, where its plugins look first
        shutil.copy2(at, lib / n)
        run('patchelf', '--set-rpath', '$ORIGIN', lib / n)
    print('   taken along:', ' '.join(sorted(took)), '\n   from the system:', ' '.join(sorted(theirs)), flush=True)
    shutil.copytree('/usr/share/doc/libxcb-cursor0', lib / 'licences' / 'xcb')
    shutil.copytree('/usr/share/doc/libxkbcommon0', lib / 'licences' / 'xkbcommon')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--native', required=True)
    ap.add_argument('--out', default=str(REPO / 'dist'))
    a = ap.parse_args()
    if sys.platform != 'linux' or os.uname().machine != 'x86_64':
        sys.exit('needs Linux on x86-64')
    native, out, t0 = Path(a.native).resolve(), Path(a.out).resolve(), time.time()
    version = re.search(r"__version__ = '([\d.]+)'", (REPO / 'astrostudio' / '__init__.py').read_text(encoding='utf-8'))[1]
    top = out / 'AstroStudio.AppDir'
    if top.exists():
        shutil.rmtree(top)
    res = top / 'usr'
    res.mkdir(parents=True)

    print('1/3 Python and libraries', flush=True)
    py = res / 'python'
    fetch_python(py, 'x86_64-unknown-linux-gnu')
    run(py / 'bin' / 'python3.12', '-I', '-m', 'pip', 'install', '--no-deps', '--only-binary', ':all:', '--no-compile', '--disable-pip-version-check',
        '-r', REPO / 'setup' / 'requirements.txt')
    run(py / 'bin' / 'python3.12', '-I', '-m', 'pip', 'check')
    site = py / 'lib' / 'python3.12' / 'site-packages'
    rows = packages(py)
    trim_qt(site / 'PyQt6')
    trim_python(py)
    (site / 'astrostudio.pth').write_text('../../../../app\n')           # usr/app

    print('2/3 LibRaw, FFmpeg, Astro Studio', flush=True)
    put_app(res, native, rows)
    (top / 'AppRun').write_text(RUN, encoding='utf-8')
    (top / 'AppRun').chmod(0o755)
    (top / f'{ID}.desktop').write_text(MENU, encoding='utf-8')
    shutil.copy2(REPO / 'astrostudio' / 'gui' / 'logo.png', top / f'{ID}.png')
    (top / '.DirIcon').symlink_to(f'{ID}.png')
    for to in (res / 'share' / 'applications', res / 'share' / 'icons' / 'hicolor' / '512x512' / 'apps'):
        to.mkdir(parents=True)
    shutil.copy2(top / f'{ID}.desktop', res / 'share' / 'applications')
    shutil.copy2(top / f'{ID}.png', res / 'share' / 'icons' / 'hicolor' / '512x512' / 'apps')
    # compiled once here: the app is read-only where it runs
    run(py / 'bin' / 'python3.12', '-I', '-m', 'compileall', '-q', '-j', '0', '--invalidation-mode', 'unchecked-hash', py / 'lib' / 'python3.12', res / 'app')

    print('3/3 AppImage', flush=True)
    image = out / f'SkyRadar-Astro-Studio-{version}-linux-x86_64.AppImage'
    with tempfile.TemporaryDirectory(dir=out) as d:
        start, picture = Path(d) / 'runtime', Path(d) / 'app.squashfs'
        fetch(*RUNTIME, start)
        run('mksquashfs', top, picture, '-root-owned', '-noappend', '-comp', 'zstd', '-Xcompression-level', '19', '-b', '1M', '-quiet', '-no-progress')
        with open(image, 'wb') as o:
            for f in (start, picture):
                with open(f, 'rb') as h:
                    shutil.copyfileobj(h, o)
    image.chmod(0o755)
    size = sum(f.stat().st_size for f in top.rglob('*') if f.is_file() and not f.is_symlink())
    print(f'{top.name}: {size / 1e6:.0f} MB; {image.name}: {image.stat().st_size / 1e6:.0f} MB, SHA-256 {hashlib.sha256(image.read_bytes()).hexdigest()}; '
          f'{time.time() - t0:.0f} s')


if __name__ == '__main__':
    main()
