"""The star catalogue download against a small server on this computer that misbehaves. No internet, a few seconds."""
import bz2
import hashlib
import http.server
import os
import sys
import tempfile
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from astrostudio import downloads as d  # noqa: E402

RAW = os.urandom(3 << 20) + bytes(3 << 20)
PACKED = bz2.compress(RAW[:2 << 20]) + bz2.compress(RAW[2 << 20:])         # two streams, as some packers write
SEEN = []                                                                 # where each request started


class Server(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        kind, rng = self.path.strip('/'), self.headers.get('Range')
        start = int(rng.split('=')[1].rstrip('-')) if rng else 0
        SEEN.append(start)
        if kind == 'busy' and len(SEEN) == 1:
            return self.send_error(503)
        if kind == 'gone':
            return self.send_error(404)
        if kind == 'whole':                                               # does not know how to continue
            start = 0
        body = bytes(len(PACKED)) if kind == 'bad' else PACKED
        if kind == 'flip':
            body = PACKED[:1000] + bytes([PACKED[1000] ^ 1]) + PACKED[1001:]
        self.send_response(206 if start else 200)
        self.send_header('Content-Length', str(len(body) - start))
        self.end_headers()
        end = min(start + (1 << 20), len(body)) if kind in ('drops', 'whole') and len(SEEN) < 3 else len(body)
        self.wfile.write(body[start:end])

    def log_message(self, *a):
        pass


def checks():
    """(name, ok, info)"""
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Server)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    out = []
    with tempfile.TemporaryDirectory(prefix='gate_dl_') as tmp:
        def item(kind, name=None):
            SEEN.clear()
            return d.Item(f'http://127.0.0.1:{srv.server_port}/{kind}', len(PACKED), len(RAW), hashlib.sha256(PACKED).hexdigest(),
                          str(Path(tmp) / 'thư mục mới'), (name or kind) + '.dat')

        def run(it, **kw):
            try:
                d.fetch(it, wait=0.01, **kw)
                return ''
            except (d.DownloadError, d.Stopped) as e:
                return type(e).__name__

        def clean(it):
            return not [f for f in Path(it.folder).glob(it.path.stem + '*') if f != it.path]

        for kind in ('fine', 'busy', 'drops', 'whole'):
            it = item(kind)
            err = run(it)
            out.append((f'download: {kind}: arrives complete', not err and it.path.read_bytes() == RAW and clean(it), f'{err} {SEEN}'))
            if kind == 'drops':
                out.append(('download: a lost connection is continued, not begun again', len(SEEN) == 3 and SEEN[1] >= 1 << 20, str(SEEN)))
        for kind in ('bad', 'flip'):
            it = item(kind)
            err = run(it)
            out.append((f'download: {kind}: a damaged file is thrown away', err == 'DownloadError' and not it.installed and clean(it), err))
        it = item('gone')
        out.append(('download: a missing file is reported at once', run(it) == 'DownloadError' and len(SEEN) == 1, str(SEEN)))
        it, n = item('fine', 'stop'), []
        err = run(it, progress=lambda a, *_: n.append(a), stop=lambda: len(n) >= 3)
        part = it.fetched
        ok = err == 'Stopped' and 0 < part < it.size and not it.installed
        err = run(it)
        out.append(('download: stopped, then continued', ok and not err and SEEN[-1] == part and it.path.read_bytes() == RAW, f'{part} {SEEN}'))
        it, was = item('fine', 'full'), d.free
        d.free = lambda *_: 1000
        out.append(('download: a full disk is told before anything is fetched', run(it) == 'DownloadError' and not SEEN, str(SEEN)))
        d.free = was
    srv.shutdown()
    return out


if __name__ == '__main__':
    rows = checks()
    for name, ok, info in rows:
        print('PASS ' if ok else 'FAIL ', name, info)
    sys.exit(not all(r[1] for r in rows))
