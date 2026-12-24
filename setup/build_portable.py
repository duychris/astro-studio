"""Build the standalone folder: Astro Studio with its own Python, libraries and Siril; nothing has to be installed first.

  & "$env:LOCALAPPDATA\\siril\\venv\\Scripts\\python.exe" -s setup/build_portable.py [--out dist]

Everything is copied from this computer (the installed Siril, FFmpeg and the Python environment the app runs in); nothing
is downloaded. Nothing the app needs is left out."""
import argparse
import importlib.metadata as md
import json
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
NAME = 'SkyRadar Astro Studio'
# what the app imports (grep over astrostudio/); their own requirements are followed from the package metadata
PACKAGES = ['numpy', 'scipy', 'astropy', 'opencv-python', 'PyQt6', 'certifi', 'numba']
# PyQt6 ships all of Qt; the app draws with these three
QT_MODULES = {'QtCore', 'QtGui', 'QtWidgets', 'sip', '__init__'}
QT_DLLS = re.compile(r'^(Qt6(Core|Gui|Widgets|Svg|Network|DBus)|opengl32sw|msvcp140.*|vcruntime140.*|concrt140|d3dcompiler_47|'
                     r'icu.*|libcrypto.*|libssl.*)\.dll$', re.I)
QT_PLUGINS = {'platforms', 'styles', 'imageformats', 'iconengines'}


def norm(n):
    return re.sub(r'[-_.]+', '-', n).lower()


def closure(names):
    """The packages plus what they require on this computer (extras left out)."""
    out, todo = {}, list(names)
    while todo:
        n = norm(todo.pop())
        if n in out:
            continue
        d = md.distribution(n)
        out[n] = d
        for r in d.requires or []:
            if 'extra ==' in r:
                continue
            req = re.match(r'[A-Za-z0-9._-]+', r).group(0)
            try:
                md.distribution(req)
            except md.PackageNotFoundError:
                continue                              # for another Python version or system
            todo.append(req)
    return out


def keep(rel):
    p = rel.parts
    if '__pycache__' in p or rel.suffix == '.pyi':
        return False
    if p[0] == 'cv2' and p[-1].startswith('opencv_videoio_ffmpeg'):
        return False                                  # video files only
    if p[0] in ('numpy', 'scipy', 'numba', 'llvmlite') and 'tests' in p:
        return False
    if p[0] == 'PyQt6':
        if len(p) == 2:
            return p[1].split('.')[0] in QT_MODULES or p[1] == 'py.typed'
        if p[1] != 'Qt6':
            return False
        if p[2] == 'bin':
            return bool(QT_DLLS.match(p[-1]))
        if p[2] == 'plugins':
            return p[3] in QT_PLUGINS
        return p[2] == 'translations' and p[-1].startswith('qtbase_') or p[2].upper().startswith('LICENSE')
    return True


def copy_all(jobs):
    """Thousands of small files, each looked at by the virus scanner: eight at a time."""
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(lambda j: shutil.copy2(*j), jobs))


def copy_tree(src, dst, drop=()):
    """drop: file or folder names left out at any depth."""
    drop, jobs = {'__pycache__', *drop}, []
    for d, dirs, files in src.walk():
        dirs[:] = [n for n in dirs if n not in drop]
        to = dst / d.relative_to(src)
        to.mkdir(parents=True, exist_ok=True)
        jobs += [(d / f, to / f) for f in files if f not in drop]
    copy_all(jobs)


def copy_packages(dst):
    rows, jobs, made = [], [], set()
    for n, d in sorted(closure(PACKAGES).items()):
        root = Path(d.locate_file(''))
        for f in d.files or []:
            rel = Path(*f.parts)
            if '..' in rel.parts or not keep(rel) or not (root / rel).is_file():      # '..': Scripts\*.exe
                continue
            if rel.parent not in made:
                (dst / rel.parent).mkdir(parents=True, exist_ok=True)
                made.add(rel.parent)
            jobs.append((root / rel, dst / rel))
        rows.append((d.metadata['Name'], d.version, d.metadata.get('License-Expression') or
                     (d.metadata.get('License') or '').split('\n')[0][:60] or
                     '; '.join(c.split('::')[-1].strip() for c in d.metadata.get_all('Classifier') or [] if 'License' in c)))
    copy_all(jobs)
    return rows


def find_ffmpeg(exe):
    """-> (ffmpeg.exe, its version). Only a build that may be given away with a GPL-3 app, has H.264 and brings its licence"""
    exe = Path(exe or shutil.which('ffmpeg') or '')
    if not exe.is_file():
        sys.exit('FFmpeg not found: winget install Gyan.FFmpeg, or give --ffmpeg path\\to\\ffmpeg.exe')
    exe = exe.resolve()                               # winget puts a link on the PATH
    out = subprocess.run([str(exe), '-hide_banner', '-version'], capture_output=True, text=True, encoding='utf-8').stdout
    wrong = [w for w in ('--enable-gpl', '--enable-version3', '--enable-libx264', '--enable-static') if w not in out]
    if wrong or '--enable-nonfree' in out:
        sys.exit(f'{exe}: not a build to give away with this app ({", ".join(wrong) or "--enable-nonfree"})')
    for f in ('LICENSE', 'README.txt'):               # the README says where the source is and which libraries are inside
        if not (exe.parent.parent / f).is_file():
            sys.exit(f'{exe.parent.parent / f} missing: the licence and the source address must go with FFmpeg')
    return exe, out.split()[2]


def size(p):
    return sum(f.stat().st_size for f in p.rglob('*') if f.is_file()) / 1e6


def git(*a):
    return subprocess.run(['git', *a], cwd=REPO, capture_output=True, text=True, encoding='utf-8').stdout.strip()


# What people double-click. A .cmd cannot carry an icon and flashes a black window. The compiler comes with Windows.
LAUNCHER = r"""using System; using System.Diagnostics; using System.IO; using System.Reflection; using System.Text; using System.Windows.Forms;
[assembly: AssemblyTitle("SkyRadar Astro Studio")] [assembly: AssemblyProduct("SkyRadar Astro Studio")]
static class P { [STAThread] static void Main(string[] a) {
  string d = AppDomain.CurrentDomain.BaseDirectory, py = Path.Combine(d, "python", "pythonw.exe");
  var s = new StringBuilder("-m astrostudio gui");
  foreach (string x in a) s.Append(" \"").Append(x.EndsWith("\\") ? x + "\\" : x).Append('"');
  try { Process.Start(new ProcessStartInfo(py, s.ToString()) { WorkingDirectory = d, UseShellExecute = false }); }
  catch (Exception e) { MessageBox.Show("Không mở được app. Thư mục có thể bị thiếu file, hãy chép lại cả thư mục.\n\n" + e.Message, "SkyRadar Astro Studio"); } } }
"""


def launcher(exe):
    csc = Path(os.environ['WINDIR']) / 'Microsoft.NET' / 'Framework64' / 'v4.0.30319' / 'csc.exe'
    src = exe.with_suffix('.cs')
    src.write_text(LAUNCHER, encoding='utf-8-sig')
    try:
        r = subprocess.run([str(csc), '/nologo', '/target:winexe', '/optimize', f'/win32icon:{REPO / "astrostudio" / "gui" / "icon.ico"}',
                            '/reference:System.Windows.Forms.dll', f'/out:{exe}', str(src)], capture_output=True, text=True)
        if r.returncode:
            sys.exit(f'launcher: {r.stdout}{r.stderr}')
    finally:
        src.unlink()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=str(REPO / 'dist'))
    ap.add_argument('--siril', default=r'C:\Program Files\Siril')
    ap.add_argument('--ffmpeg', help='ffmpeg.exe to take along; default: the one on the PATH')
    a = ap.parse_args()
    siril, root = Path(a.siril), Path(a.out).resolve() / NAME
    if not (siril / 'bin' / 'siril-cli.exe').is_file():
        sys.exit(f'Siril not found in {siril}')
    ffmpeg, ffmpeg_version = find_ffmpeg(a.ffmpeg)
    if root.exists():
        if not (root / 'bundle.json').is_file():      # only ever replace a folder this script made
            sys.exit(f'{root} exists and is not a build of this script; choose another --out')
        shutil.rmtree(root)
    t0 = time.time()
    root.mkdir(parents=True)
    (root / 'bundle.json').write_text('{}', encoding='utf-8')     # first: a build cut short can be replaced

    print('1/5 Python', flush=True)
    base = Path(sys.base_prefix)
    py = root / 'python'
    copy_tree(base, py, ('site-packages', 'test', 'idlelib', 'ensurepip', 'tkinter', 'turtledemo', 'tcl', 'libs', 'Scripts', 'Doc',
                         'include', '_tkinter.pyd', 'tcl86t.dll', 'tk86t.dll'))
    # fixed search path: nothing from the user's own Python, PYTHONPATH or the current folder gets in
    (py / f'python{sys.version_info[0]}{sys.version_info[1]}._pth').write_text('Lib\nDLLs\nLib\\site-packages\n..\\app\nimport site\n')

    print('2/5 libraries', flush=True)
    rows = copy_packages(py / 'Lib' / 'site-packages')

    print('3/5 Siril', flush=True)
    dst = root / 'siril'
    for sub in ('bin', 'etc', 'lib'):
        copy_tree(siril / sub, dst / sub)
    copy_tree(siril / 'share', dst / 'share', ('locale', 'man'))
    db = Path(os.environ['LOCALAPPDATA']) / 'siril-spcc-database'
    if not (db / 'osc_sensors').is_dir():
        sys.exit(f'{db} missing: open Siril once so that it fetches its sensor curves')
    copy_tree(db, dst / db.name, ('.git', '.gitlab', '.gitlab-ci.yml'))

    print('4/5 FFmpeg', flush=True)
    (root / 'ffmpeg').mkdir()
    copy_all([(f, root / 'ffmpeg' / f.name) for f in (ffmpeg, ffmpeg.parent.parent / 'LICENSE', ffmpeg.parent.parent / 'README.txt')])

    print('5/5 Astro Studio', flush=True)
    app = root / 'app'
    copy_tree(REPO / 'astrostudio', app / 'astrostudio')
    for f in ('LICENSE', 'THIRD_PARTY.md', 'README.md'):
        shutil.copy2(REPO / f, app / f)
    ver = subprocess.run([str(siril / 'bin' / 'siril-cli.exe'), '--version'], capture_output=True, text=True).stdout.strip()
    (app / 'PACKAGES.txt').write_text('\n'.join([f'Python {sys.version.split()[0]}  PSF-2.0', f'{ver}  GPL-3.0-or-later',
                                                 f'FFmpeg {ffmpeg_version}  GPL-3.0-or-later'] +
                                                [f'{n} {v}  {lic}' for n, v, lic in rows]) + '\n', encoding='utf-8')
    launcher(root / f'{NAME}.exe')
    (root / 'bundle.json').write_text(json.dumps({'commit': git('rev-parse', 'HEAD'), 'modified': bool(git('status', '--porcelain', 'astrostudio')),
                                                  'built': time.strftime('%Y-%m-%d %H:%M')}, indent=1), encoding='utf-8')
    for d in sorted(root.iterdir()):
        if d.is_dir():
            print(f'   {d.name:8s} {size(d):6.0f} MB')
    print(f'{root}: {size(root):.0f} MB in {time.time() - t0:.0f} s')


if __name__ == '__main__':
    main()
