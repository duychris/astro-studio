"""Build the Mac app and its .dmg, for the chip of the Mac this runs on (Apple or Intel); the owner has none, so GitHub's do it (.github/workflows/mac.yml):

  python3 setup/build_mac.py --native <folder of setup/native.sh> [--out dist] [--sign "Developer ID Application: ..." [--notary]]

  SkyRadar Astro Studio.app/Contents/MacOS/AstroStudio    setup/mac/launcher.c
                            Contents/Resources/           bundle.json, app/astrostudio, python, ffmpeg: laid out as in the Windows folder

Without --sign the app carries a signature of nobody ("ad hoc"): it runs, but the user has to allow it once in System Settings.
--notary: Apple looks at it too, and then it opens like any other. Reads NOTARY_KEY_FILE, NOTARY_KEY_ID, NOTARY_ISSUER (an App Store
Connect API key) from the environment."""
import argparse
import hashlib
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
NAME = 'SkyRadar Astro Studio'
MACOS = '15.0'                                       # what opencv-python 5.1 asks for
PYTHON = {                                           # of python-build-standalone, for each kind of computer
    'aarch64-apple-darwin': '608715a9847420a9928bdf8d2fb8138b85fdd688880a5f957c25513160597255',
    'x86_64-apple-darwin': 'c6383b7e07bfda82bde259e716b1a66b57e794601bc883c4a60a14d5685fa995',
    'x86_64-unknown-linux-gnu': '482ab7e324d42b0701f9ae88a8a86e9591b84a9a89d69e91d760796474609aad'}
PYTHON_URL = 'https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.12.16%2B20261215-{}-install_only_stripped.tar.gz'
INTEL = os.name == 'posix' and os.uname().machine == 'x86_64'
# PyPI has no numba for Intel Macs since 0.63; conda-forge still builds the same version
CONDA = {'osx-64/llvmlite-0.50.0-py312h48412d1_1.conda': 'f71ff2d18867c35bec36d7f2825022ca117ad946707e768edea1d4bfe9cf752f',
         'osx-64/numba-0.68.1-py312h9a5cd42_1.conda': 'bebc61656485b99c8aec5d1f84d96994b0b72d39f337064e0c742f7a0ed2fd52',
         'osx-64/zstd-1.5.7-hbc1a06c_7.conda': '5277886d9704a624dc9b79ac985861e1e431bdb39a57c082507ab577a138ec6c'}         # llvmlite wants it
QT = ('QtCore', 'QtGui', 'QtWidgets', 'sip')          # the app draws with these; the Qt libraries they need are looked up below
QT_PLUGINS = ('platforms', 'styles', 'imageformats', 'iconengines')


def run(*a, **k):
    r = subprocess.run([str(x) for x in a], capture_output=True, text=True, **k)
    if r.returncode:
        sys.exit(f'{" ".join(map(str, a))}\n{r.stdout[-3000:]}{r.stderr[-3000:]}')
    return r.stdout


def fetch(url, want, f):
    with urllib.request.urlopen(url, timeout=60) as r, open(f, 'wb') as o:
        shutil.copyfileobj(r, o)
    if hashlib.sha256(f.read_bytes()).hexdigest() != want:
        sys.exit(f'{url}: not the file that was expected')


def fetch_python(to, kind):
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / 'python.tar.gz'
        fetch(PYTHON_URL.format(kind), PYTHON[kind], f)
        with tarfile.open(f) as t:
            t.extractall(d, filter='tar')
        shutil.move(Path(d) / 'python', to)


def numba_for_intel(site):
    """numba and llvmlite as conda-forge builds them; what they take from conda's own folder is looked up elsewhere from here on"""
    with tempfile.TemporaryDirectory() as d:
        for name, want in CONDA.items():
            f, to = Path(d) / 'package.zip', Path(d) / name.split('/')[1]
            fetch(f'https://conda.anaconda.org/conda-forge/{name}', want, f)
            with zipfile.ZipFile(f) as z:
                z.extractall(to)
            pkg = next(to.glob('pkg-*.tar.zst'))
            run('zstd', '-dq', pkg)
            run('tar', '-xf', pkg.with_suffix(''), '-C', to)
            if (to / 'lib' / 'python3.12').is_dir():
                shutil.copytree(to / 'lib' / 'python3.12' / 'site-packages', site, dirs_exist_ok=True)
            else:
                shutil.copy2(to / 'lib' / 'libzstd.1.dylib', site / 'llvmlite' / 'binding' / 'libzstd.1.dylib')
    for name in ('omppool*.so', 'tbbpool*.so'):           # want LLVM's OpenMP, Intel's TBB; the app starts its threads itself
        for f in (site / 'numba').rglob(name):
            f.unlink()
    for f in [*macho(site / 'numba'), *macho(site / 'llvmlite')]:
        for lib in needs(f):
            if lib.startswith('@rpath/') and Path(lib).name in ('libc++.1.dylib', 'libz.1.dylib'):       # macOS has these
                run('install_name_tool', '-change', lib, f'/usr/lib/{Path(lib).name}', f)
            elif lib == '@rpath/libzstd.1.dylib' and f.name != 'libzstd.1.dylib':
                run('install_name_tool', '-change', lib, '@loader_path/libzstd.1.dylib', f)
        left = [x for x in needs(f) if not x.startswith(('/usr/lib/', '/System/', '@loader_path/libzstd')) and Path(x).name != f.name]
        if left:
            sys.exit(f'{f.name} needs {left}')
        run('codesign', '--force', '-s', '-', f)          # changing it voided its signature


def macho(root):
    """every program and library below root (links left out)"""
    for f in sorted(root.rglob('*')):
        if f.is_file() and not f.is_symlink():
            with open(f, 'rb') as h:
                if h.read(4) in (b'\xcf\xfa\xed\xfe', b'\xca\xfe\xba\xbe'):
                    yield f


def needs(f):
    return [s.split()[0] for s in run('otool', '-L', f).splitlines()[1:] if s.startswith('\t')]


def trim_qt(pyqt):
    """PyQt6 brings all of Qt: keep three modules, a few plugins, and the libraries these use."""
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
        if f.name not in QT_PLUGINS:
            shutil.rmtree(f)

    def used(f):
        return {m[1] for x in needs(f) if (m := re.search(r'/(Qt\w+)\.framework/', x))}
    todo = set().union(*(used(f) for f in [*pyqt.glob('*.so')]))
    keep = set()
    while todo:
        n = todo.pop()
        if n not in keep:
            keep.add(n)
            todo |= used(qt / 'lib' / f'{n}.framework' / 'Versions' / 'A' / n)
    for f in sorted((qt / 'plugins').rglob('*.dylib')):       # a plugin that wants yet another library (Qt Pdf, Qt Virtual Keyboard) goes
        if used(f) - keep - {'QtSvg', 'QtNetwork', 'QtDBus'}:
            f.unlink()
        else:
            keep |= used(f)
    for f in (qt / 'lib').iterdir():
        if f.name.endswith('.framework') and f.name.split('.')[0] not in keep:
            shutil.rmtree(f)
        elif f.name.endswith('.framework'):           # a wheel cannot hold links, and without these codesign takes it for a broken framework
            for at, to in (('Versions/Current', 'A'), (f.stem, f'Versions/Current/{f.stem}'), ('Resources', 'Versions/Current/Resources')):
                if not (f / at).exists() and (f / 'Versions' / 'A' / Path(to).name).exists() | (to == 'A'):
                    (f / at).symlink_to(to)
    print('   Qt:', ' '.join(sorted(keep)), flush=True)


def trim_python(py):
    lib = py / 'lib' / 'python3.12'
    for d in ('test', 'idlelib', 'ensurepip', 'tkinter', 'turtledemo', 'lib2to3'):
        shutil.rmtree(lib / d, ignore_errors=True)
    for f in [*lib.glob('lib-dynload/_tkinter*'), *(py / 'lib').glob('libtcl*'), *(py / 'lib').glob('libtk*'), *(py / 'lib').glob('*.a')]:
        f.unlink()
    for d in [py / 'share', py / 'include', *(py / 'lib').glob('tcl*'), *(py / 'lib').glob('tk*'), *(py / 'lib').glob('itcl*'),
              *(py / 'lib').glob('thread*'), py / 'lib' / 'pkgconfig', *lib.glob('config-3.12*')]:
        if d.is_dir():
            shutil.rmtree(d)
    for f in (py / 'bin').iterdir():
        if f.name != 'python3.12':
            f.unlink()
    site = lib / 'site-packages'
    for d in [*site.glob('pip'), *site.glob('pip-*'), *site.glob('setuptools*'), *site.glob('bin'),
              *(x for n in ('numpy', 'scipy', 'numba', 'llvmlite') for x in sorted((site / n).rglob('tests'), reverse=True))]:
        shutil.rmtree(d, ignore_errors=True)
    for f in site.rglob('*.pyi'):
        f.unlink()


def launcher(py, exe):
    """before trim_python: it takes the headers"""
    lib = py / 'lib' / 'libpython3.12.dylib'
    run('install_name_tool', '-id', '@rpath/libpython3.12.dylib', lib)
    run('codesign', '--force', '-s', '-', lib)                # changing it voided its signature, and the linker looks
    run('clang', '-O2', '-Wall', '-arch', os.uname().machine, f'-mmacosx-version-min={MACOS}', REPO / 'setup' / 'mac' / 'launcher.c', '-o', exe,
        '-I', py / 'include' / 'python3.12', '-L', py / 'lib', '-lpython3.12', '-Wl,-rpath,@executable_path/../Resources/python/lib')


def icon(to):
    with tempfile.TemporaryDirectory() as d:
        s = Path(d) / 'icon.iconset'
        s.mkdir()
        for n in (16, 32, 128, 256):
            for k in (1, 2):
                run('sips', '-z', n * k, n * k, REPO / 'astrostudio' / 'gui' / 'logo.png', '--out', s / f'icon_{n}x{n}{"@2x" if k == 2 else ""}.png')
        shutil.copy2(REPO / 'astrostudio' / 'gui' / 'logo.png', s / 'icon_512x512.png')
        run('iconutil', '-c', 'icns', s, '-o', to)


def info(version):
    ask = 'Astro Studio đọc ảnh và lưu dự án ở nơi bạn chọn. / Astro Studio reads your photos and saves projects where you choose.'
    return {
        'CFBundleName': 'Astro Studio', 'CFBundleDisplayName': NAME, 'CFBundleIdentifier': 'vn.skyradar.astrostudio',
        'CFBundleExecutable': 'AstroStudio', 'CFBundleIconFile': 'icon', 'CFBundlePackageType': 'APPL', 'CFBundleInfoDictionaryVersion': '6.0',
        'CFBundleShortVersionString': version, 'CFBundleVersion': version, 'CFBundleDevelopmentRegion': 'vi', 'CFBundleLocalizations': ['vi', 'en'],
        'LSMinimumSystemVersion': MACOS, 'LSApplicationCategoryType': 'public.app-category.photography', 'NSHighResolutionCapable': True,
        'NSHumanReadableCopyright': 'GPL-3.0-or-later',
        **{f'NS{k}UsageDescription': ask for k in ('DesktopFolder', 'DocumentsFolder', 'DownloadsFolder', 'RemovableVolumes', 'NetworkVolumes')}}


def sign(app, who):
    """Inside out: each library, then the app, whose signature also covers every other file in it."""
    more = ['--options', 'runtime', '--timestamp', '--entitlements', REPO / 'setup' / 'mac' / 'entitlements.plist'] if who != '-' else []
    main = app / 'Contents' / 'MacOS' / 'AstroStudio'
    inner = [f for f in macho(app) if f != main]
    for i in range(0, len(inner), 40):
        run('codesign', '--force', *more, '-s', who, *inner[i:i + 40])
    run('codesign', '--force', *more, '-s', who, app)
    run('codesign', '--verify', '--strict', app)


def notarize(f, staple):
    """Apple's check of f, some minutes; its answer is then fastened to `staple`, so that it also counts without internet"""
    env = os.environ
    key = ('--key', env['NOTARY_KEY_FILE'], '--key-id', env['NOTARY_KEY_ID'], '--issuer', env['NOTARY_ISSUER'])
    d = json.loads(run('xcrun', 'notarytool', 'submit', f, *key, '--wait', '--output-format', 'json'))
    if d.get('status') != 'Accepted':
        sys.exit(f"Apple: {d.get('status')}\n" + run('xcrun', 'notarytool', 'log', d['id'], *key))
    run('xcrun', 'stapler', 'staple', staple)


def git(*a):
    return run('git', *a, cwd=REPO).strip()


def packages(py):
    """name, version and licence of every library in the app"""
    return json.loads(run(py / 'bin' / 'python3.12', '-I', '-c', 'import importlib.metadata as m, json; print(json.dumps(sorted([d.metadata["Name"], d.version, '
                          'd.metadata.get("License-Expression") or (d.metadata.get("License") or "").split("\\n")[0][:60]] for d in m.distributions())))'))


def put_app(res, native, rows):
    """res: the folder with bundle.json, app/astrostudio, python, ffmpeg (tools.BUNDLE)"""
    shutil.copytree(native / 'ffmpeg', res / 'ffmpeg')
    shutil.copytree(REPO / 'astrostudio', res / 'app' / 'astrostudio', ignore=shutil.ignore_patterns('__pycache__', 'libraw'))
    shutil.copytree(native / 'libraw', res / 'app' / 'astrostudio' / 'libraw')
    for f in ('LICENSE', 'THIRD_PARTY.md', 'README.md'):
        shutil.copy2(REPO / f, res / 'app' / f)
    (res / 'app' / 'PACKAGES.txt').write_text('\n'.join(['Python 3.12.16  PSF-2.0', 'LibRaw 0.22.1  LGPL-2.1-only OR CDDL-1.0', 'libjpeg-turbo 3.2.2  IJG AND BSD-3-Clause',
                                                         'FFmpeg 9.1 with x264  GPL-3.0-or-later'] +
                                                        [f'{n} {v}  {lic}' for n, v, lic in rows if n not in ('pip', 'setuptools')]) + '\n', encoding='utf-8')
    (res / 'bundle.json').write_text(json.dumps({'commit': git('rev-parse', 'HEAD'), 'modified': bool(git('status', '--porcelain', 'astrostudio')),
                                                 'built': time.strftime('%Y-%m-%d %H:%M')}, indent=1), encoding='utf-8')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--native', required=True)
    ap.add_argument('--out', default=str(REPO / 'dist'))
    ap.add_argument('--sign', default='-')
    ap.add_argument('--notary', action='store_true')
    a = ap.parse_args()
    if a.notary and a.sign == '-':
        sys.exit('--notary needs --sign')
    if sys.platform != 'darwin':
        sys.exit('needs a Mac')
    native, out, t0 = Path(a.native).resolve(), Path(a.out).resolve(), time.time()
    version = re.search(r"__version__ = '([\d.]+)'", (REPO / 'astrostudio' / '__init__.py').read_text(encoding='utf-8'))[1]
    app = out / f'{NAME}.app'
    if app.exists():
        shutil.rmtree(app)
    res, exe = app / 'Contents' / 'Resources', app / 'Contents' / 'MacOS' / 'AstroStudio'
    res.mkdir(parents=True)
    exe.parent.mkdir()

    print('1/4 Python and libraries', flush=True)
    py = res / 'python'
    fetch_python(py, 'x86_64-apple-darwin' if INTEL else 'aarch64-apple-darwin')
    run(py / 'bin' / 'python3.12', '-I', '-m', 'pip', 'install', '--no-deps', '--only-binary', ':all:', '--no-compile', '--disable-pip-version-check',
        '-r', REPO / 'setup' / 'requirements.txt')
    site = py / 'lib' / 'python3.12' / 'site-packages'
    if INTEL:
        numba_for_intel(site)
    run(py / 'bin' / 'python3.12', '-I', '-m', 'pip', 'check')
    rows = packages(py)
    launcher(py, exe)
    trim_qt(site / 'PyQt6')
    trim_python(py)
    (site / 'astrostudio.pth').write_text('../../../../app\n')           # Resources/app

    print('2/4 LibRaw, FFmpeg, Astro Studio', flush=True)
    put_app(res, native, rows)
    icon(res / 'icon.icns')
    (app / 'Contents' / 'Info.plist').write_bytes(plistlib.dumps(info(version)))
    # compiled once here, and never looked at again: Python must not write into a signed app
    run(py / 'bin' / 'python3.12', '-I', '-m', 'compileall', '-q', '-j', '0', '--invalidation-mode', 'unchecked-hash', py / 'lib' / 'python3.12', res / 'app')

    print('3/4 signature', flush=True)
    sign(app, a.sign)
    if a.notary:
        with tempfile.TemporaryDirectory() as d:
            run('ditto', '-c', '-k', '--keepParent', app, Path(d) / 'app.zip')
            notarize(Path(d) / 'app.zip', app)

    print('4/4 .dmg', flush=True)
    dmg = out / f'SkyRadar-Astro-Studio-{version}-mac-{"intel" if INTEL else "arm64"}.dmg'
    with tempfile.TemporaryDirectory(dir=out) as d:
        run('ditto', app, Path(d) / app.name)
        os.symlink('/Applications', Path(d) / 'Applications')
        for left in (4, 3, 2, 1, 0):                  # "Resource busy" when the system is still looking through the new files
            try:
                run('hdiutil', 'create', '-ov', '-volname', NAME, '-srcfolder', d, '-fs', 'APFS', '-format', 'ULMO', dmg)
                break
            except SystemExit as e:
                if not left or 'busy' not in str(e):
                    raise
                time.sleep(15)
    if a.sign != '-':
        run('codesign', '--force', '--timestamp', '-s', a.sign, dmg)
    if a.notary:
        notarize(dmg, dmg)
    size = sum(f.stat().st_size for f in app.rglob('*') if f.is_file() and not f.is_symlink())
    print(f'{app.name}: {size / 1e6:.0f} MB; {dmg.name}: {dmg.stat().st_size / 1e6:.0f} MB, SHA-256 {hashlib.sha256(dmg.read_bytes()).hexdigest()}; '
          f'{time.time() - t0:.0f} s')


if __name__ == '__main__':
    main()
