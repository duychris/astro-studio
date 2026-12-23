"""Newer versions of the app: ask the site, check the signature, start the setup file. Nothing about the user is sent.

  studio.skyradar.vn/update.json   {"payload": "<JSON text>", "sig": "<hex>"}, written by setup/release.py
  payload                          version, date, url, size, sha256, notes {vi: [...], en: [...]}

The app runs a program it fetched, so the file must come from the owner and not merely from the site: the payload is
signed (RSA, PKCS#1 v1.5, SHA-256) with a key that stays on the owner's computer, and the payload names the SHA-256 of the
setup file. KEY is the public half. Lost the private half? Copies in use then no longer update by themselves; people fetch
the setup file from PAGE as before."""
import hashlib
import json
import os
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from . import __version__, downloads, tools

PAGE = 'https://studio.skyradar.vn/#cai-dat'
URL = 'https://studio.skyradar.vn/update.json'
KEY = 0                                              # RSA modulus, written by: setup/release.py key
BUNDLE = tools.BUNDLE
FOLDER = tools._LOCAL / 'AstroStudio' / 'updates'
OPEN_MARK = 'SkyRadar.AstroStudio.Open'              # Windows mutex held while the app is open; astro-studio.iss looks for it
_DER = bytes.fromhex('3031300d060960864801650304020105000420')       # "what follows is a SHA-256", part of PKCS#1 v1.5


class UpdateError(RuntimeError):
    """Its text is shown to the user."""


@dataclass(frozen=True)
class Release:
    version: str
    date: str
    item: downloads.Item
    notes: dict = field(default_factory=dict, hash=False)


def number(version):
    """'0.3.10' -> (0, 3, 10, 0), which compares; ValueError for anything else"""
    if not re.fullmatch(r'\d{1,4}(\.\d{1,4}){1,3}', version):
        raise ValueError(version)
    n = [int(x) for x in version.split('.')]
    return tuple(n + [0] * (4 - len(n)))


def signed(payload, sig, key=None):
    key = KEY if key is None else key
    size = (key.bit_length() + 7) // 8
    if size < 256:                                   # no key yet, or one too short to mean anything
        return False
    tail = b'\0' + _DER + hashlib.sha256(payload.encode('utf-8')).digest()
    want = b'\0\1' + b'\xff' * (size - 2 - len(tail)) + tail
    try:
        s = int(sig, 16)
    except (TypeError, ValueError):
        return False
    return 0 < s < key and pow(s, 65537, key) == int.from_bytes(want, 'big')


def read(raw):
    """The release named in update.json; UpdateError when it is damaged or not signed by the owner."""
    try:
        d = json.loads(raw)
        payload, sig = d['payload'], d['sig']
        if not isinstance(payload, str) or not signed(payload, sig):
            raise UpdateError('Thông tin bản mới không đúng chữ ký của tác giả nên app bỏ qua.')
        d = json.loads(payload)
        number(d['version'])
        name = d['url'].rsplit('/', 1)[-1]
        if not re.fullmatch(r'[\w.-]+\.exe', name) or not re.fullmatch(r'[0-9a-f]{64}', d['sha256']):
            raise ValueError(name)
        item = downloads.Item(d['url'], int(d['size']), 0, d['sha256'], str(FOLDER), name, packed=False)
        return Release(d['version'], str(d.get('date', '')), item, dict(d.get('notes') or {}))
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        raise UpdateError('Không đọc được thông tin bản mới. Thử lại sau.') from e


def check():
    """The newer Release, or None when this version is the newest."""
    try:
        with downloads._open(URL, timeout=10) as r:
            raw = r.read(1 << 16)
    except OSError as e:                             # URLError, timeouts, TLS and lost connections all are OSError
        raise UpdateError('Không hỏi được studio.skyradar.vn. Kiểm tra mạng rồi thử lại.') from e
    rel = read(raw)
    return rel if number(rel.version) > number(__version__) else None


def installed():
    """The folder the setup file made; None for a copied folder or the source code, which setup cannot update in place."""
    return BUNDLE if BUNDLE and (BUNDLE / 'unins000.exe').is_file() else None


def tidy(keep=None):
    """Remove fetched files except those of the release `keep`."""
    stay = {keep.item.path, keep.item.part} if keep else set()
    for f in FOLDER.glob('*'):
        if f not in stay and f.suffix in ('.exe', '.part'):
            try:
                f.unlink()
            except OSError:                          # the setup that just opened this app may still be ending
                pass


def command(rel, lang, project=None):
    """Setup shows its progress, waits until this process is gone, then opens the app again on the same project."""
    return [str(rel.item.path), '/SILENT', '/NORESTART', f'/LANG={lang}', f'/DIR={installed()}', f'/WAITPID={os.getpid()}',
            '/REOPEN=1', *([f'/PROJECT={project}'] if project else [])]


def verify(rel):
    """Looked at again right before it is started: the file may have been lying there for days."""
    try:
        good = rel.item.installed and downloads.file_sha256(rel.item.path) == rel.item.sha256
    except OSError:
        good = False
    if not good:
        tidy()
        raise UpdateError('Tệp cài đã tải không còn nguyên vẹn nên app đã bỏ đi. Bấm tải lại.')


def start(cmd):
    subprocess.Popen(cmd, close_fds=True, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS)


_mark = None


def mark_open():
    """Tell setup files that the app is open. Windows takes the mark away when the process ends, however it ends."""
    global _mark
    if os.name == 'nt' and _mark is None:
        import ctypes
        k32 = ctypes.WinDLL('kernel32')
        k32.CreateMutexW.restype = ctypes.c_void_p
        k32.CreateMutexW.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p)
        _mark = k32.CreateMutexW(None, 0, OPEN_MARK)
