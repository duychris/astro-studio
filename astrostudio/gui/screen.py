"""The colours of the screen a picture is shown on. What the app holds and saves is sRGB; a wide screen shows the same numbers
stronger, and with a gamma of its own. Photos, Lightroom and Photoshop translate by the profile Windows keeps for the screen, so
the app does as well: only what is painted, never the picture, the histogram or a file. A Mac translates by itself once it is told
that the window holds sRGB."""
import ctypes
import sys
from ctypes import wintypes as wt
from functools import lru_cache
from pathlib import Path

from PyQt6.QtGui import QColorSpace, QGuiApplication, QImage, QSurfaceFormat


class _Monitor(ctypes.Structure):
    _fields_ = [('size', wt.DWORD), ('area', wt.RECT), ('work', wt.RECT), ('flags', wt.DWORD), ('device', wt.WCHAR * 32)]


class _Ask(ctypes.Structure):                       # DISPLAYCONFIG_DEVICE_INFO_HEADER, then room for either answer
    _fields_ = [('type', wt.UINT), ('size', wt.UINT), ('adapter', wt.BYTE * 8), ('id', wt.UINT), ('body', wt.BYTE * 64)]


def _windows_translates(device):
    """HDR, or Windows' own colour management, is on for this screen: Windows takes a window for sRGB and translates it itself"""
    u = ctypes.windll.user32
    n, m = wt.UINT(), wt.UINT()
    if u.GetDisplayConfigBufferSizes(2, ctypes.byref(n), ctypes.byref(m)):
        return False
    paths, modes = (wt.BYTE * (72 * n.value))(), (wt.BYTE * (64 * m.value))()
    if u.QueryDisplayConfig(2, ctypes.byref(n), paths, ctypes.byref(m), modes, None):
        return False
    raw = bytes(paths)
    for k in range(n.value):
        path = raw[72 * k:72 * k + 72]              # source: adapter 0-7, id 8-11; target: adapter 20-27, id 28-31
        q = _Ask(type=1, size=84)                   # the name of the source
        q.adapter[:], q.id = (wt.BYTE * 8).from_buffer_copy(path), int.from_bytes(path[8:12], 'little')
        if u.DisplayConfigGetDeviceInfo(ctypes.byref(q)) or bytes(q.body).decode('utf-16-le', 'replace').split('\0')[0] != device:
            continue
        q = _Ask(type=9, size=32)                   # its advanced colour state
        q.adapter[:], q.id = (wt.BYTE * 8).from_buffer_copy(path, 20), int.from_bytes(path[28:32], 'little')
        return not u.DisplayConfigGetDeviceInfo(ctypes.byref(q)) and bool(q.body[0] & 2)
    return False


def tell_mac():
    """before the first window: what this app paints is sRGB"""
    if sys.platform == 'darwin':
        f = QSurfaceFormat.defaultFormat()
        f.setColorSpace(QColorSpace(QColorSpace.NamedColorSpace.SRgb))
        QSurfaceFormat.setDefaultFormat(f)


def profile_of(widget):
    """the file of the profile of the screen this widget is on, '' when there is nothing to translate"""
    if sys.platform != 'win32' or QGuiApplication.platformName() != 'windows':        # or no real window, as in the checks
        return ''
    try:
        u, g = ctypes.windll.user32, ctypes.windll.gdi32
        u.MonitorFromWindow.argtypes, u.MonitorFromWindow.restype = [wt.HWND, wt.DWORD], wt.HMONITOR
        u.GetMonitorInfoW.argtypes = [wt.HMONITOR, ctypes.c_void_p]
        g.CreateDCW.argtypes, g.CreateDCW.restype = [wt.LPCWSTR, wt.LPCWSTR, wt.LPCWSTR, ctypes.c_void_p], wt.HDC
        g.GetICMProfileW.argtypes, g.DeleteDC.argtypes = [wt.HDC, ctypes.POINTER(wt.DWORD), wt.LPWSTR], [wt.HDC]
        mon = _Monitor(size=ctypes.sizeof(_Monitor))
        if not u.GetMonitorInfoW(u.MonitorFromWindow(int(widget.window().winId()), 2), ctypes.byref(mon)):
            return ''
        dc = g.CreateDCW(mon.device, None, None, None)
        if not dc:
            return ''
        n, name = wt.DWORD(520), ctypes.create_unicode_buffer(520)
        ok = g.GetICMProfileW(dc, ctypes.byref(n), name)
        g.DeleteDC(dc)
        return name.value if ok and not _windows_translates(mon.device) else ''
    except (AttributeError, OSError, ValueError):   # a Windows without one of these
        return ''


@lru_cache(8)
def transform(profile):
    """sRGB -> that screen; None: show the numbers as they are"""
    if not profile:
        return None
    try:
        to = QColorSpace.fromIccProfile(Path(profile).read_bytes())
    except OSError:
        return None
    srgb = QColorSpace(QColorSpace.NamedColorSpace.SRgb)
    if not to.isValid() or not to.isValidTarget():
        return None
    t = srgb.transformationToColorSpace(to)
    return None if t.isIdentity() else t


def translated(img, t):
    """a copy of the picture in the colours of the screen"""
    if t is None or img is None or img.isNull():
        return img
    F = QImage.Format
    out = img.convertToFormat(F.Format_ARGB32 if img.hasAlphaChannel() else F.Format_RGB32)
    out.applyColorTransform(t)
    return out
