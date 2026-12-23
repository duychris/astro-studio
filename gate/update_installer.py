"""The real setup script (setup/installer/astro-studio.iss) around a tiny stand-in for the app: installed, then updated the way
the app does it. Needs Inno Setup 6. Its own AppId and folders, so the Astro Studio installed here is not touched.
Usage: python -s gate/update_installer.py      (about half a minute; small setup windows appear)"""
import json
import os
import subprocess
import sys
import tempfile
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / 'setup')]
from build_installer import iscc  # noqa: E402
from build_portable import NAME, launcher  # noqa: E402
from astrostudio import downloads, updates  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')
bad = []
# stands in for python\pythonw.exe, which the launcher starts: notes how it was called
STUB = r'''using System; using System.IO;
class P { static void Main(string[] a) { File.WriteAllText(Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "..", "called.txt"), string.Join("|", a)); } }'''


def check(name, ok, info=''):
    print('ok  ' if ok else 'FAIL', name, '' if ok else info, flush=True)
    if not ok:
        bad.append(name)


def wait(fn, sec=30):
    t = time.time()
    while time.time() - t < sec:
        if fn():
            return True
        time.sleep(0.1)
    return False


def bundle(folder, version):
    for d in ('app/astrostudio', 'python/Lib', 'siril/bin'):
        (folder / d).mkdir(parents=True)
    (folder / 'bundle.json').write_text(json.dumps({'version': version}), encoding='utf-8')
    (folder / 'app/astrostudio/version.txt').write_text(version, encoding='utf-8')
    (folder / f'app/astrostudio/only_in_{version}.py').write_text('', encoding='utf-8')
    launcher(folder / f'{NAME}.exe')
    src = folder / 'stub.cs'
    src.write_text(STUB, encoding='utf-8')
    csc = Path(os.environ['WINDIR']) / 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    subprocess.run([str(csc), '/nologo', '/target:winexe', f'/out:{folder / "python" / "pythonw.exe"}', str(src)], check=True, stdout=subprocess.DEVNULL)
    src.unlink()


def shortcuts():
    """of the real app: a trial must leave them alone (one version of this script did not)"""
    return {str(f): f.stat().st_mtime_ns for d in (Path(os.environ['APPDATA']) / 'Microsoft/Windows/Start Menu/Programs', Path.home() / 'Desktop')
            for f in d.glob('*Astro Studio*.lnk')}


mine = shortcuts()
with tempfile.TemporaryDirectory(prefix='gate_setup_', ignore_cleanup_errors=True) as tmp:
    tmp, ident = Path(tmp), str(uuid.uuid4()).upper()
    mark = f'AstroStudio.Gate.{ident}'

    def make(version):
        bundle(tmp / version, version)
        subprocess.run([str(iscc()), '/Qp', f'/DVersion={version}', f'/DSource={tmp / version}', f'/DOut={tmp}', f'/DId={ident}', f'/DMark={mark}',
                        str(ROOT / 'setup' / 'installer' / 'astro-studio.iss')], check=True, stdout=subprocess.DEVNULL)
        return tmp / f'SkyRadar-Astro-Studio-{version}-setup.exe'
    with ThreadPoolExecutor(2) as ex:
        old, new = ex.map(make, ('0.0.1', '0.0.2'))
    app = tmp / 'Cài ở đây'
    version = app / 'app/astrostudio/version.txt'
    called = app / 'called.txt'
    have = lambda: version.read_text(encoding='utf-8') if version.is_file() else None  # noqa: E731
    try:
        r = subprocess.run([str(old), '/VERYSILENT', '/SUPPRESSMSGBOXES', '/TASKS=desktop', f'/DIR={app}'], timeout=60)
        check('a trial makes no shortcuts', shortcuts() == mine)
        check('first installation', r.returncode == 0 and have() == '0.0.1' and (app / 'unins000.exe').is_file(), r.returncode)
        check('an installation without /REOPEN opens nothing', not called.exists())

        # the app: holds the mark and one of its own files, and ends a while after setup was started
        code = ('import sys,time; sys.path.insert(0, sys.argv[1]); from astrostudio import updates as u; u.OPEN_MARK = sys.argv[2]; u.mark_open(); '
                'f = open(sys.argv[3]); print("open", flush=True); sys.stdin.readline()')
        live = subprocess.Popen([sys.executable, '-s', '-c', code, str(ROOT), mark, str(version)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        live.stdout.readline()
        updates.BUNDLE = app
        rel = updates.Release('0.0.2', '', downloads.Item('', new.stat().st_size, 0, downloads.file_sha256(new), str(tmp), new.name, packed=False))
        updates.verify(rel)
        r = subprocess.run([str(new), '/VERYSILENT', '/SUPPRESSMSGBOXES', f'/DIR={app}'], timeout=60)
        check('while the app is open, setup leaves everything alone', r.returncode != 0 and have() == '0.0.1' and
              (app / 'app/astrostudio/only_in_0.0.1.py').exists(), f'{r.returncode} {have()}')
        cmd = updates.command(rel, 'vi', tmp / 'Dự án sao' / 'M42')
        cmd[cmd.index(f'/WAITPID={os.getpid()}')] = f'/WAITPID={live.pid}'
        t = time.time()
        updates.start(cmd)
        time.sleep(2)
        check('started by the app, setup waits for it to end', have() == '0.0.1' and not called.exists(), have())
        live.communicate('\n')
        done = wait(lambda: called.exists() and called.stat().st_size)          # created first, written a moment later
        check('then installs the new version', have() == '0.0.2', have())
        check('files of the old version are gone', not (app / 'app/astrostudio/only_in_0.0.1.py').exists() and (app / 'app/astrostudio/only_in_0.0.2.py').exists())
        want = f'-m|astrostudio|gui|{tmp / "Dự án sao" / "M42"}'
        got = called.read_text(encoding='utf-8') if done else None
        check('and opens the app again on the same project', got == want, f'{got} != {want}')
        print(f'     {time.time() - t:.0f} s')
    finally:
        if (app / 'unins000.exe').is_file():
            time.sleep(1)
            subprocess.run([str(app / 'unins000.exe'), '/VERYSILENT', '/SUPPRESSMSGBOXES'], timeout=60)
            check('uninstalled again', wait(lambda: not (app / 'unins000.exe').exists(), 15))
check('the shortcuts of the real app are as they were', shortcuts() == mine, f'{mine} {shortcuts()}')
print('FAILED: ' + ', '.join(bad) if bad else 'all passed')
sys.exit(bool(bad))
