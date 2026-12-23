"""Pack dist/SkyRadar Astro Studio into one setup file: dist/SkyRadar-Astro-Studio-<version>-setup.exe

  python -s setup/build_portable.py        first, the folder
  python -s setup/build_installer.py       then this

Needs Inno Setup 6 (winget install JRSoftware.InnoSetup). Nothing is signed: Windows may warn when it is opened."""
import os
import re
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ROOT = REPO / 'dist' / 'SkyRadar Astro Studio'


def iscc():
    for d in (os.environ.get('LOCALAPPDATA', '') + r'\Programs', os.environ.get('ProgramFiles(x86)', ''), os.environ.get('ProgramFiles', '')):
        p = Path(d) / 'Inno Setup 6' / 'ISCC.exe'
        if p.is_file():
            return p
    sys.exit('Inno Setup 6 not found: winget install JRSoftware.InnoSetup')


def main():
    if not (ROOT / 'bundle.json').is_file():
        sys.exit(f'{ROOT} missing: run setup/build_portable.py first')
    version = re.search(r"__version__ = '([^']+)'", (ROOT / 'app' / 'astrostudio' / '__init__.py').read_text(encoding='utf-8')).group(1)
    t = time.time()
    # compiled ahead, so that the first start is not the slow one
    subprocess.run([str(ROOT / 'python' / 'python.exe'), '-m', 'compileall', '-q', '-j', '0', str(ROOT / 'app'), str(ROOT / 'python' / 'Lib')],
                   stdout=subprocess.DEVNULL)
    r = subprocess.run([str(iscc()), '/Qp', f'/DVersion={version}', f'/DSource={ROOT}', f'/DOut={ROOT.parent}',
                        str(REPO / 'setup' / 'installer' / 'astro-studio.iss')])
    if r.returncode:
        sys.exit(f'Inno Setup failed ({r.returncode})')
    f = ROOT.parent / f'SkyRadar-Astro-Studio-{version}-setup.exe'
    print(f'{f}: {f.stat().st_size / 1e6:.0f} MB in {time.time() - t:.0f} s')


if __name__ == '__main__':
    main()
