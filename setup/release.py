"""Send a new version to people: sign it, put it on the download page, and the copies in use offer it.

  python -s setup/release.py key           once: make the signing key and write its public half into astrostudio/updates.py
  python -s setup/release.py prepare       after build_portable.py and build_installer.py: checks, then writes
                                           site/public/update.json and the links, size and SHA-256 in site/public/index.html
  python -s setup/release.py publish       PUBLIC: uploads the setup file to R2, puts the page online, then asks the site
                                           the way the app does

Before `prepare`: raise __version__ in astrostudio/__init__.py and write what is new in setup/release_notes.json.
The private key stays in %USERPROFILE%\\.astro-studio\\release.pem, never in the repo. Keep a copy somewhere safe: without
it, copies in use refuse every later version."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
from astrostudio import __version__, downloads, updates  # noqa: E402

PRIVATE = Path.home() / '.astro-studio' / 'release.pem'
NOTES = REPO / 'setup' / 'release_notes.json'
SITE = REPO / 'site'
BUCKET = 'astro-studio-releases'
HOST = 'https://studio.skyradar.vn'


def openssl():
    """The one that comes with Git for Windows, when none is on the path."""
    git = shutil.which('git')
    near = [p / d / 'openssl.exe' for p in (Path(git).resolve().parents if git else []) for d in ('ucrt64/bin', 'mingw64/bin', 'usr/bin')]
    found = shutil.which('openssl') or next((str(p) for p in near if p.is_file()), None)
    return found or sys.exit('openssl not found: it comes with Git for Windows')


def ssl(*a, data=None):
    r = subprocess.run([openssl(), *map(str, a)], input=data, capture_output=True)
    if r.returncode:
        sys.exit(f'openssl {a[0]}: {r.stderr.decode(errors="replace")}')
    return r.stdout


def public(private):
    """the modulus, which is what updates.KEY holds"""
    return int(ssl('rsa', '-in', private, '-noout', '-modulus').decode().strip().split('=')[1], 16)


def sign(payload, private):
    return ssl('dgst', '-sha256', '-sign', private, data=payload.encode('utf-8')).hex()


def make_key(private=PRIVATE, module=REPO / 'astrostudio' / 'updates.py'):
    if private.exists():
        sys.exit(f'{private} is there already. A new key would lock out every copy that knows the old one.')
    text = module.read_text(encoding='utf-8')
    if not re.search(r'^KEY = 0 ', text, re.M):
        sys.exit(f'{module.name} already has a public key, but {private} is missing: get it back from the safe copy')
    private.parent.mkdir(parents=True, exist_ok=True)
    ssl('genrsa', '-out', private, '3072')
    module.write_text(re.sub(r'^KEY = 0 ', lambda _: f'KEY = {public(private):#x} ', text, flags=re.M), encoding='utf-8', newline='\n')
    print(f'private key: {private}\n  copy it somewhere safe, and never into the repo\npublic key:  written to {module.name}; build again')


def manifest(setup, version, notes, private, date=None, mac=None, linux=None):
    """mac, linux: the versions whose files are on the site; copies on those systems are told of these only"""
    sha = downloads.file_sha256(setup)
    payload = json.dumps({'version': version, 'date': date or time.strftime('%Y-%m-%d'), 'url': f'{HOST}/tai/{setup.name}',
                          'size': setup.stat().st_size, 'sha256': sha, 'notes': notes, **{k: v for k, v in (('mac', mac), ('linux', linux)) if v}}, ensure_ascii=False)
    return json.dumps({'payload': payload, 'sig': sign(payload, private)}, ensure_ascii=False, indent=1) + '\n'


def on_page(html, end):
    """the version of the file for another system that the page offers, None when it has none"""
    m = re.search(rf'/tai/SkyRadar-Astro-Studio-([\d.]+)-{re.escape(end)}"', html)
    return m and m[1]


def page(html, rel, where='index.html'):
    """The download page for the new version on Windows; what it says of the Mac is written by hand. Each place must be found as often as expected, or the page was changed."""
    v, mb = r'\d+(?:\.\d+)+', f'{rel.item.size / 1e6:.0f} MB'
    for pattern, new, n in ((rf'/tai/SkyRadar-Astro-Studio-{v}-setup\.exe', f'/tai/{rel.item.file}', 2),
                            (rf'<small id="win">{v}, \d+ MB', f'<small id="win">{rel.version}, {mb}', 1),
                            (r'(File \.exe |A )\d+ MB(?=, Unsigned| \.exe)', rf'\g<1>{mb}', 1),
                            (rf'-setup\.exe">(Tải bản|Download) {v}</a>', rf'-setup.exe">\g<1> {rel.version}</a>', 1),
                            (r'id="sha-win">[0-9a-f]{64}<', f'id="sha-win">{rel.item.sha256}<', 1)):
        html, got = re.subn(pattern, new, html)
        if got != n:
            sys.exit(f'site/public/{where}: {got} instead of {n} times: {pattern}')
    return html


def built():
    """The setup file of this version, checked against what the build says about itself."""
    setup = REPO / 'dist' / f'SkyRadar-Astro-Studio-{__version__}-setup.exe'
    root = REPO / 'dist' / 'SkyRadar Astro Studio'
    if not setup.is_file():
        sys.exit(f'{setup} missing: run setup/build_portable.py and setup/build_installer.py')
    inside = (root / 'app' / 'astrostudio' / 'updates.py').read_text(encoding='utf-8')
    if inside != (REPO / 'astrostudio' / 'updates.py').read_text(encoding='utf-8'):
        sys.exit('the build carries another updates.py: build again')
    if f"'{__version__}'" not in (root / 'app' / 'astrostudio' / '__init__.py').read_text(encoding='utf-8'):
        sys.exit('the build is of another version: build again')
    if json.loads((root / 'bundle.json').read_text(encoding='utf-8')).get('modified'):
        sys.exit('the build was made from uncommitted code: commit, then build again')
    return setup


def prepare():
    if not PRIVATE.is_file():
        sys.exit(f'{PRIVATE} missing: run setup/release.py key (first release) or get it back from the safe copy')
    if public(PRIVATE) != updates.KEY:
        sys.exit('the private key does not belong to KEY in astrostudio/updates.py')
    notes = json.loads(NOTES.read_text(encoding='utf-8'))
    if notes.pop('version') != __version__:
        sys.exit(f'{NOTES.name} is not about {__version__}')
    if not notes.get('vi') or not notes.get('en'):
        sys.exit(f'{NOTES.name}: say what is new, in vi and en')
    out = SITE / 'public' / 'update.json'
    if out.is_file() and updates.number(updates.read(out.read_text(encoding='utf-8')).version) > updates.number(__version__):
        sys.exit('the site already has a newer version')
    vi = (SITE / 'public' / 'index.html').read_text(encoding='utf-8')
    text = manifest(built(), __version__, notes, PRIVATE, mac=on_page(vi, 'mac-arm64.dmg'), linux=on_page(vi, 'linux-x86_64.AppImage'))
    rel = updates.read(text)                         # as the app will
    pages = {where: page((SITE / 'public' / where).read_text(encoding='utf-8'), rel, where) for where in ('index.html', 'en/index.html')}
    out.write_text(text, encoding='utf-8', newline='\n')
    for where, html in pages.items():
        (SITE / 'public' / where).write_text(html, encoding='utf-8', newline='\n')
    print(f'{rel.version}: {rel.item.size / 1e6:.0f} MB, SHA-256 {rel.item.sha256}\nlook at site/public/index.html and en/index.html, then: setup/release.py publish')


def remote(url):
    """(size, SHA-256) of a file on the site, fetched whole"""
    with downloads._open(url) as r:
        size, sha = int(r.headers['Content-Length']), hashlib.sha256()
        while chunk := r.read(1 << 20):
            sha.update(chunk)
        return size, sha.hexdigest()


def publish():
    rel = updates.read((SITE / 'public' / 'update.json').read_text(encoding='utf-8'))
    setup = built()
    if rel.version != __version__ or downloads.file_sha256(setup) != rel.item.sha256:
        sys.exit('site/public/update.json is not about this build: run prepare')
    npx = shutil.which('npx') or sys.exit('npx not found (Node.js)')

    def wrangler(*a):
        if subprocess.run([npx, 'wrangler', *map(str, a)], cwd=SITE).returncode:
            sys.exit(f'wrangler {a[0]} failed; people still see the version before')
    try:
        there = remote(rel.item.url)
    except OSError:
        there = None                                 # not up yet
    if there and there != (rel.item.size, rel.item.sha256):
        sys.exit(f'{rel.item.file} on the site is another file. Never replace one people may have: raise the version')
    if not there:
        wrangler('r2', 'object', 'put', f'{BUCKET}/{rel.item.file}', '--remote', '--file', setup)
        if remote(rel.item.url) != (rel.item.size, rel.item.sha256):
            sys.exit('the file on the site differs from the one built; the page was not changed')
    wrangler('deploy')                               # page and update.json change together, after the file is there
    for _ in range(12):
        try:
            with downloads._open(updates.URL, timeout=10) as r:
                if updates.read(r.read()).version == __version__:
                    print(f'{__version__} is out: {rel.item.url}')
                    return
        except (OSError, updates.UpdateError):
            pass
        time.sleep(5)
    sys.exit(f'deployed, but {updates.URL} does not show {__version__} after a minute: look at it by hand')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('what', choices=('key', 'prepare', 'publish'))
    {'key': make_key, 'prepare': prepare, 'publish': publish}[ap.parse_args().what]()
