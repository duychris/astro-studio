"""Camera RAW files read with LibRaw (astrostudio/libraw, its own library, called through its C interface). One lens file, one
frame: the readings as the sensor made them, black level included, and which colour each one is."""
import contextlib
import ctypes as C
import os
from functools import lru_cache
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent / 'libraw'


@lru_cache(1)
def library():
    """LibRaw with its functions declared; OSError when it cannot be loaded"""
    folder = Path(os.environ.get('ASTRO_LIBRAW') or HERE)
    dll = sorted(folder.glob('libraw*.dll')) + sorted(folder.glob('libraw*.so*')) + sorted(folder.glob('libraw*.dylib'))
    if not dll:
        raise OSError(f'LibRaw not found in {folder}')
    with os.add_dll_directory(str(folder)) if hasattr(os, 'add_dll_directory') else contextlib.nullcontext():
        lib = C.CDLL(str(dll[0]))
    for name, res, args in (('init', C.c_void_p, [C.c_uint]), ('open_buffer', C.c_int, [C.c_void_p, C.c_char_p, C.c_size_t]),
                            ('unpack', C.c_int, [C.c_void_p]), ('raw2image', C.c_int, [C.c_void_p]), ('close', None, [C.c_void_p]),
                            ('strerror', C.c_char_p, [C.c_int]), ('version', C.c_char_p, []), ('COLOR', C.c_int, [C.c_void_p, C.c_int, C.c_int]),
                            ('get_iwidth', C.c_int, [C.c_void_p]), ('get_iheight', C.c_int, [C.c_void_p]),
                            ('get_rgb_cam', C.c_float, [C.c_void_p, C.c_int, C.c_int]), ('get_cam_mul', C.c_float, [C.c_void_p, C.c_int]),
                            ('get_pre_mul', C.c_float, [C.c_void_p, C.c_int]), ('get_color_maximum', C.c_int, [C.c_void_p])):
        fn = getattr(lib, 'libraw_' + name)
        fn.restype, fn.argtypes = res, args
    return lib


def version():
    return library().libraw_version().decode()


@contextlib.contextmanager
def opened(path):
    """-> library, handle of an opened file"""
    lib = library()
    data = Path(path).read_bytes()                          # any file name works this way, long ones and Vietnamese ones too
    h = lib.libraw_init(0)
    try:
        code = lib.libraw_open_buffer(h, data, len(data))
        if code:
            raise ValueError(f'{Path(path).name}: {lib.libraw_strerror(code).decode()}')
        yield lib, h
    finally:
        lib.libraw_close(h)


def read(path):
    """-> readings h x w (uint16, top row first, as the sensor lies), the colour of each (0 1 2 = R G B) as the 2 x 2 (Bayer) or
    6 x 6 (X-Trans) block that repeats from the top left corner. ValueError: not a file LibRaw can read, or no such sensor"""
    with opened(path) as (lib, f):
        for step in (lib.libraw_unpack, lib.libraw_raw2image):
            code = step(f)
            if code:
                raise ValueError(f'{Path(path).name}: {lib.libraw_strerror(code).decode()}')
        w, h = lib.libraw_get_iwidth(f), lib.libraw_get_iheight(f)
        at = C.cast(f, C.POINTER(C.c_void_p))[0]            # the first field of LibRaw's structure: four values for every pixel
        if not at or w < 16 or h < 16:
            raise ValueError(f'{Path(path).name}: no picture inside')
        four = np.ctypeslib.as_array(C.cast(at, C.POINTER(C.c_uint16)), (h, w, 4))
        which = np.array([[lib.libraw_COLOR(f, y, x) for x in range(12)] for y in range(12)])
        if which.max() > 3 or which.min() < 0:
            raise ValueError(f'{Path(path).name}: not a one-shot colour sensor')
        out = np.empty((h, w), np.uint16)
        n = 2 if (which == np.tile(which[:2, :2], (6, 6))).all() else 6
        for y in range(n):
            for x in range(n):
                out[y::n, x::n] = four[y::n, x::n, which[y, x]]
    colour = np.where(which == 3, 1, which)[:n, :n]
    if set(colour.ravel()) != {0, 1, 2}:
        raise ValueError(f'{Path(path).name}: not a one-shot colour sensor')
    return out, colour


def picture(path):
    """The frame as the sensor lies, small (a third of the size, half for Bayer) -> h x w x 3 uint8, sRGB with the maker's colours
    and nothing else done to it. Unlike the JPEG inside, which some cameras have already straightened, it lies on the readings
    point for point"""
    from . import camera
    a, at = read(path)
    m, wb, white, _ = facts(path)
    n = len(at)
    b, black = 3 if n == 6 else 2, float(camera.raw_black(path) or 0)
    h, w = a.shape[0] // n * n, a.shape[1] // n * n
    level = .93 * (white + 1) - black
    rgb = np.empty((h // b, w // b, 3), np.float32)
    for c in range(3):
        total, count = np.zeros((h // b, w // b), np.float32), np.zeros((n // b, n // b), np.float32)
        for y, x in np.argwhere(at == c):
            total[y // b::n // b, x // b::n // b] += a[y:h:n, x:w:n]
            count[y // b, x // b] += 1
        rgb[..., c] = total / np.tile(count, (h // n, w // n)) - black
    rgb = np.clip(rgb * (wb / wb[1] / level), 0, 1) @ m.T
    rgb = np.clip(rgb, 0, 1)
    return np.rint(255 * np.where(rgb < .0031308, 12.92 * rgb, 1.055 * rgb ** (1 / 2.4) - .055)).astype(np.uint8)


def facts(path):
    """-> 3 x 3 camera to sRGB, white balance as shot, the reading of a burnt pixel, the balance for daylight: as LibRaw has them"""
    with opened(path) as (lib, f):
        return (np.array([[lib.libraw_get_rgb_cam(f, i, j) for j in range(3)] for i in range(3)], np.float32),
                np.array([lib.libraw_get_cam_mul(f, i) for i in range(3)], np.float32), lib.libraw_get_color_maximum(f),
                np.array([lib.libraw_get_pre_mul(f, i) for i in range(3)], np.float32))
