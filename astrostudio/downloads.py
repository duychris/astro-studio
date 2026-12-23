"""Downloads that survive a lost connection: the star catalogue for a computer that has none, and the setup file of a newer
version (updates.py). None starts by itself: the window offers it, the user presses the button.

The catalogue is one file, Zenodo record 24910089 ("Siril Astrometry Catalogue extracted from Gaia DR4"). It lands where Siril itself
looks, so an installed Siril and Astro Studio share it. The star spectra by sky region (SPCC) are not offered: the owner
dropped them 2026-12-22, they only help cameras in Siril's sensor list."""
import bz2
import hashlib
import os
import shutil
import ssl
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from . import tools

SPARE = 1 << 30                 # bytes left free on the drive, whatever is fetched


class Stopped(Exception):
    pass


class DownloadError(RuntimeError):
    """Its text is shown to the user."""


@dataclass(frozen=True)
class Item:
    url: str
    size: int                   # bytes to fetch
    unpacked: int               # bytes on disk, about
    sha256: str
    folder: str
    file: str
    packed: bool = True         # bz2: unpacked when it is here; False: kept as it came

    @property
    def path(self):
        return Path(self.folder) / self.file

    @property
    def installed(self):
        try:
            n = self.path.stat().st_size
            return n > 0 if self.packed else n == self.size
        except OSError:
            return False

    @property
    def part(self):
        return Path(self.folder) / (self.file + ('.bz2.part' if self.packed else '.part'))

    @property
    def fetched(self):
        """Bytes already here from an earlier, unfinished download."""
        try:
            return min(self.part.stat().st_size, self.size)
        except OSError:
            return 0


def star_catalogue(cfg=None):
    path = Path((cfg or tools.load()).get('gaia_astro_catalog') or tools.DEFAULTS['gaia_astro_catalog'][0])
    return Item('https://zenodo.org/records/24910089/files/siril_cat_dr4_healpix8_astro.dat.bz2', 1206137332, 1522472224,
                '973d39824dee3f6e458258a625a1bbb7933c65748eee5173528703beb9c10eb3', str(path.parent), path.name)


def need(item):
    """Free bytes wanted: the packed file and the unpacked one stand side by side for a moment."""
    return 0 if item.installed else item.unpacked + item.size - item.fetched


def free(folder):
    p = Path(folder)
    while not p.exists() and p != p.parent:
        p = p.parent
    return shutil.disk_usage(p).free


def size_text(n):
    return (f'{n / 1e9:.1f} GB' if n >= 1e9 else f'{max(1, round(n / 1e6))} MB').replace('.', ',')


@lru_cache(1)
def _tls():
    ctx = ssl.create_default_context()
    try:                        # a fresh Windows fetches root certificates only when its own programs ask for them
        import certifi
        ctx.load_verify_locations(certifi.where())
    except ImportError:
        pass
    return ctx


def _open(url, start=0, timeout=30):
    # the name says nothing about the user or the version; without one, Cloudflare turns Python away (403)
    req = urllib.request.Request(url, headers={'User-Agent': 'AstroStudio', **({'Range': f'bytes={start}-'} if start else {})})
    return urllib.request.urlopen(req, timeout=timeout, **({'context': _tls()} if url.startswith('https') else {}))


def file_sha256(path, stop=lambda: False, progress=lambda done: None):
    sha, done = hashlib.sha256(), 0
    with open(path, 'rb') as f:
        while chunk := f.read(1 << 20):
            if stop():
                raise Stopped
            sha.update(chunk)
            done += len(chunk)
            progress(done)
    return sha.hexdigest()


def fetch(item, progress=lambda done, total, what: None, stop=lambda: False, tries=6, wait=3.0):
    """Fetch, check and (if packed) unpack one item. What was fetched before a stop or a lost connection is kept and continued.
    The file appears under its own name only when complete, so nobody reads or starts half a file."""
    if item.installed:
        return item.path
    folder = Path(item.folder)
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        raise DownloadError(f'Không tạo được thư mục {folder}: {e.strerror or e}') from e
    if free(folder) < need(item) + SPARE:
        raise DownloadError(f'Ổ đĩa không đủ chỗ: cần {size_text(need(item) + SPARE)}, đang trống {size_text(free(folder))}. '
                            'Dọn bớt rồi tải tiếp, phần đã tải vẫn giữ.')
    part, left, last = item.part, tries, ''
    while item.fetched < item.size:
        if stop():
            raise Stopped
        have = item.fetched
        try:
            with _open(item.url, have) as r:
                if have and r.status != 206:                 # the server does not continue files: from the start
                    have = 0
                with open(part, 'ab' if have else 'wb') as f:
                    while chunk := r.read(1 << 18):
                        f.write(chunk)
                        have += len(chunk)
                        progress(have, item.size, 'fetch')
                        if stop():
                            raise Stopped
                        left = tries                         # it works again: a long download may drop many times
            if have > item.size:
                part.unlink()
                raise DownloadError('Tệp trên máy chủ khác với tệp app đang chờ. Cần bản app mới hơn.')
            if have < item.size:
                raise ConnectionError('cut short')
        except urllib.error.HTTPError as e:
            if e.code in (403, 404, 410):
                raise DownloadError(f'Máy chủ không cho tải tệp này (mã {e.code}). Thử lại sau.') from e
            last = f'mã {e.code}'
        except (urllib.error.URLError, ConnectionError, TimeoutError, ssl.SSLError) as e:
            last = str(getattr(e, 'reason', e))
        except OSError as e:
            if e.errno == 28:
                raise DownloadError('Ổ đĩa đầy. Dọn bớt rồi tải tiếp, phần đã tải vẫn giữ.') from e
            last = str(e)
        if item.fetched < item.size:
            left -= 1
            if left <= 0:
                raise DownloadError(f'Mất kết nối tới máy chủ ({last}). Kiểm tra mạng rồi bấm tải tiếp, phần đã tải vẫn giữ.')
            progress(item.fetched, item.size, 'retry')
            t = time.time()
            while time.time() - t < wait * (tries - left):
                if stop():
                    raise Stopped
                time.sleep(0.1)

    if not item.packed:
        good = file_sha256(part, stop, lambda done: progress(done, item.size, 'check')) == item.sha256
        if good:
            os.replace(part, item.path)
            return item.path
        part.unlink(missing_ok=True)
        raise DownloadError('Tệp tải về bị hỏng nên app đã bỏ đi. Bấm tải lại.')

    sha, tmp, done = hashlib.sha256(), item.path.with_suffix('.unpack'), 0
    try:
        z = bz2.BZ2Decompressor()
        with open(part, 'rb') as f, open(tmp, 'wb') as o:    # checked and unpacked in one pass
            while chunk := f.read(1 << 20):
                if stop():
                    raise Stopped
                sha.update(chunk)
                done += len(chunk)
                while chunk:
                    if z.eof:                                # a file packed in several streams
                        z = bz2.BZ2Decompressor()
                    o.write(z.decompress(chunk))
                    chunk = z.unused_data if z.eof else b''
                progress(done, item.size, 'unpack')
        if sha.hexdigest() != item.sha256 or not z.eof:
            raise ValueError
        os.replace(tmp, item.path)
    except (ValueError, EOFError) as e:
        part.unlink(missing_ok=True)
        raise DownloadError('Tệp tải về bị hỏng nên app đã bỏ đi. Bấm tải lại.') from e
    except OSError as e:
        if e.errno == 28:
            raise DownloadError('Ổ đĩa đầy khi giải nén. Dọn bớt rồi tải tiếp, phần đã tải vẫn giữ.') from e
        if not e.errno and 'Invalid data stream' in str(e):  # damaged in a way bz2 notices first
            part.unlink(missing_ok=True)
            raise DownloadError('Tệp tải về bị hỏng nên app đã bỏ đi. Bấm tải lại.') from e
        raise
    finally:
        tmp.unlink(missing_ok=True)
    part.unlink(missing_ok=True)
    return item.path

