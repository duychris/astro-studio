"""Updates of the app: signature, versions, the fetched file and the release script, against a small server on this
computer and a key made for the test. No internet, a few seconds."""
import contextlib
import hashlib
import http.server
import json
import os
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / 'setup')]
import release as R  # noqa: E402
from astrostudio import __version__, downloads as D, updates as U  # noqa: E402

SETUP = os.urandom(3 << 20)
NEXT = '.'.join(map(str, (*U.number(__version__)[:2], U.number(__version__)[2] + 1)))
NOTES = {'vi': ['Ghép nhanh hơn', 'Sửa lỗi "vệt sao" & <b>pano</b>'], 'en': ['Faster stacking', 'Fixed "star trails" & <b>panoramas</b>']}


class Site:
    """studio.skyradar.vn on this computer: .text is update.json, .setup the file under /tai/"""

    def __init__(self, folder):
        site = self
        self.seen, self.text, self.setup, self.slow, self.cut = [], None, SETUP, 0, 0

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                site.seen.append((self.path, dict(self.headers)))
                r = self.headers.get('Range')
                start = int(r[6:-1]) if r else 0
                body = site.setup if self.path.startswith('/tai/') else site.text if self.path == '/update.json' else None
                if body is None:
                    return self.send_error(404)
                self.send_response(206 if start else 200)
                self.send_header('Content-Length', str(len(body) - start))
                self.end_headers()
                end = len(body)
                if site.cut and self.path.startswith('/tai/'):
                    end, site.cut = start + site.cut, 0
                with contextlib.suppress(OSError):
                    for i in range(start, end, 1 << 17):
                        self.wfile.write(body[i:min(end, i + (1 << 17))])
                        if site.slow:
                            threading.Event().wait(site.slow)

            def log_message(self, *a):
                pass
        self.srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.url = f'http://127.0.0.1:{self.srv.server_port}'
        self.folder, self.key = Path(folder), Path(folder) / 'key' / 'test.pem'
        self.module = self.folder / 'updates.py'
        self.module.write_text('KEY = 0      # test\n', encoding='utf-8')
        with contextlib.redirect_stdout(None):
            R.make_key(self.key, self.module)
        self.public = int(self.module.read_text(encoding='utf-8').split()[2], 16)

    def offer(self, version, notes=NOTES, key=None):
        f = self.folder / f'SkyRadar-Astro-Studio-{version}-setup.exe'
        f.write_bytes(self.setup)
        host, R.HOST = R.HOST, self.url
        self.text = R.manifest(f, version, notes, key or self.key, mac=version, linux=version).encode('utf-8')
        R.HOST = host

    @contextlib.contextmanager
    def used_by_app(self):
        old = U.URL, U.KEY, U.FOLDER
        U.URL, U.KEY, U.FOLDER = self.url + '/update.json', self.public, self.folder / 'thư mục tải'
        try:
            yield self
        finally:
            U.URL, U.KEY, U.FOLDER = old
            self.srv.shutdown()


def checks():
    """(name, ok, info)"""
    out = []

    def ok(name, good, info=''):
        out.append((f'update: {name}', bool(good), str(info)))

    def error(fn, *a, kind=U.UpdateError):
        try:
            fn(*a)
            return ''
        except (kind, SystemExit) as e:
            return str(e)

    ok('versions are compared as numbers', U.number('0.3.10') > U.number('0.3.9') > U.number('0.3') and U.number('1.0') == U.number('1.0.0'))
    with tempfile.TemporaryDirectory(prefix='gate_up_') as tmp, Site(tmp).used_by_app() as site:
        ok('the key is made once and never replaced', 'is there already' in error(R.make_key, site.key, site.module) and
           'missing' in error(R.make_key, Path(tmp) / 'other.pem', site.module))
        site.offer(NEXT)
        rel = U.check()
        ok('a newer version is offered, with what is new', rel and rel.version == NEXT and rel.notes == NOTES)
        head = site.seen[-1][1]
        ok('the question tells the site nothing', head.get('User-Agent') == 'AstroStudio' and __version__ not in str(head) and
           set(head) <= {'Accept-Encoding', 'Host', 'User-Agent', 'Connection'}, head)
        for v in (__version__, '0.0.9'):
            site.offer(v)
            ok(f'{"the same" if v == __version__ else "an older"} version is not', U.check() is None)

        site.offer(NEXT)
        good = json.loads(site.text)
        fake = json.dumps({**json.loads(good['payload']), 'sha256': '0' * 64})
        strange = Path(tmp) / 'strange.pem'
        R.ssl('genrsa', '-out', strange, '3072')
        bad = {'another setup file under the old signature': json.dumps({**good, 'payload': fake}),
               'signed with another key': json.dumps({**good, 'sig': R.sign(good['payload'], strange)}),
               'no signature': json.dumps({'payload': good['payload'], 'sig': ''}), 'signature 0': json.dumps({**good, 'sig': '0'}),
               'signature 1': json.dumps({**good, 'sig': '1'}), 'signature + key': json.dumps({**good, 'sig': hex(int(good['sig'], 16) + U.KEY)}),
               'a web page instead': '<!DOCTYPE html>', 'cut short': site.text[:300].decode('utf-8', 'ignore'), 'a list': '[]'}
        for name, text in bad.items():
            site.text = text.encode('utf-8')
            why = error(U.check)
            ok(f'refused: {name}', why, why)
        site.text = json.dumps(good).encode('utf-8')
        key, U.KEY = U.KEY, 0
        ok('refused: an app without a key', error(U.check))
        U.KEY = key
        for url in ('https://x/..\\evil.exe', 'https://x/setup.bat', 'https://x/'):
            p = json.dumps({**json.loads(good['payload']), 'url': url})
            ok(f'refused: file name in {url}', error(U.read, json.dumps({'payload': p, 'sig': R.sign(p, site.key)})))
        site.text = None
        ok('no answer is told in words', 'studio.skyradar.vn' in error(U.check))

        site.text = json.dumps(good).encode('utf-8')
        site.cut, site.seen = 1 << 20, []
        D.fetch(rel.item, wait=0.01)
        ok('a lost connection is continued, the file arrives whole', rel.item.installed and rel.item.path.read_bytes() == SETUP and
           len(site.seen) == 2 and 'Range' in site.seen[1][1] and not rel.item.part.exists(), site.seen)
        ok('an intact file may start', not error(U.verify, rel))
        cmd = U.command(rel, 'vi', 'D:/Ảnh sao/M42')
        ok('setup is told whom to wait for and what to open again', f'/WAITPID={os.getpid()}' in cmd and '/PROJECT=D:/Ảnh sao/M42' in cmd, cmd)
        rel.item.path.write_bytes(SETUP[:-1] + bytes([SETUP[-1] ^ 1]))
        ok('a file changed since is refused and removed', error(U.verify, rel) and not rel.item.path.exists())
        site.setup = SETUP[:5] + bytes([SETUP[5] ^ 1]) + SETUP[6:]
        ok('a file that is not the signed one is thrown away', error(D.fetch, rel.item, kind=D.DownloadError) and not rel.item.path.exists()
           and not rel.item.part.exists())
        for name in ('cũ.exe', 'cũ.exe.part', rel.item.file, 'của người khác.txt'):
            (U.FOLDER / name).write_bytes(b'x')
        U.tidy(rel)
        left = sorted(f.name for f in U.FOLDER.iterdir())
        ok('setup files of other versions are cleaned up', left == sorted((rel.item.file, 'của người khác.txt')), left)

        for where in ('en/index.html', 'index.html'):
            html = (ROOT / 'site' / 'public' / where).read_text(encoding='utf-8')
            new = R.page(html, rel, where)
            ok(f'the download page follows: {where}', new.count(rel.item.file) == 2 and new.count(rel.item.sha256) == 1 and f'<small id="win">{NEXT}, 3 MB' in new and new.count('mac-arm64') == html.count('mac-arm64')
               and len(new.splitlines()) == len(html.splitlines()) and sum(a != b for a, b in zip(html.splitlines(), new.splitlines())) == 3)
        ok('a changed download page is noticed', 'instead of' in error(R.page, html.replace('id="sha-win"', 'id="sum"'), rel))
        own = ROOT / 'site' / 'public' / 'update.json'
        ok('update.json in the repo is signed with the key in the app', not own.exists() or U.signed(*map(json.loads(
            own.read_text(encoding='utf-8')).get, ('payload', 'sig')), key=key_in_app()))
    return out


def key_in_app():
    line = next(x for x in (ROOT / 'astrostudio' / 'updates.py').read_text(encoding='utf-8').splitlines() if x.startswith('KEY = '))
    return int(line.split()[2], 0)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    rows = checks()
    for name, good, info in rows:
        print('PASS ' if good else 'FAIL ', name, '' if good else info)
    sys.exit(not all(r[1] for r in rows))
