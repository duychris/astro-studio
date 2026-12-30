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
                            ('get_pre_mul', C.c_float, [C.c_void_p, C.c_int]), ('get_color_maximum', C.c_int, [C.c_void_p]),
                            ('subtract_black', None, [C.c_void_p])):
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


def _black(lib, f, four):
    """What LibRaw takes off the readings as their black level, or None when nothing is left above it. four: the open file's own
    memory, a few points of it are asked; it is black-free afterwards"""
    some = four[::7, ::7].astype(np.int32)
    lib.libraw_subtract_black(f)
    left = four[::7, ::7]
    return float(np.median((some - left)[left > 0])) if left.any() else None


def black(path):
    """The black level LibRaw has for this very file: from the notes of the camera, the covered edge of the sensor, or its own table.
    None when it cannot tell"""
    with opened(path) as (lib, f):
        for step in (lib.libraw_unpack, lib.libraw_raw2image):
            code = step(f)
            if code:
                raise ValueError(f'{Path(path).name}: {lib.libraw_strerror(code).decode()}')
        w, h = lib.libraw_get_iwidth(f), lib.libraw_get_iheight(f)
        at = C.cast(f, C.POINTER(C.c_void_p))[0]
        if not at or w < 16 or h < 16:
            return None
        return _black(lib, f, np.ctypeslib.as_array(C.cast(at, C.POINTER(C.c_uint16)), (h, w, 4)))


def _developed(path):
    """-> h x w x 3 or 4 readings above black (float32, as the sensor lies) of a small view, the light above black that is shown white,
    and whether the pixels stand in a diamond (Fujifilm SuperCCD: S3 Pro, S5 Pro). Half the size for Bayer, a third for X-Trans.
    The black level is LibRaw's for this very file: the table in camera.py has one number for each maker (Canon 2048, a 350D has 256)"""
    with opened(path) as (lib, f):
        for step in (lib.libraw_unpack, lib.libraw_raw2image):
            code = step(f)
            if code:
                raise ValueError(f'{Path(path).name}: {lib.libraw_strerror(code).decode()}')
        w, h = lib.libraw_get_iwidth(f), lib.libraw_get_iheight(f)
        at = C.cast(f, C.POINTER(C.c_void_p))[0]
        if not at or w < 16 or h < 16:
            raise ValueError(f'{Path(path).name}: no picture inside')
        four = np.ctypeslib.as_array(C.cast(at, C.POINTER(C.c_uint16)), (h, w, 4))
        which = np.array([[lib.libraw_COLOR(f, y, x) for x in range(12)] for y in range(12)])
        white = lib.libraw_get_color_maximum(f)
        y, x = h // 10, w // 10
        diamond = not (four[:y, :x].any() or four[:y, -x:].any() or four[-y:, :x].any() or four[-y:, -x:].any()) and bool(four.any())
        bayer = (which == np.tile(which[:2, :2], (6, 6))).all()
        if which.max() > 3 or which.min() < 0 or not which.any():
            # every point has all its colours (Foveon, sRAW, linear DNG), or there are none (black and white)
            s = max(1, round(max(h, w) / 3000))
            out = four[:h // s * s, :w // s * s, :3].astype(np.float32).reshape(h // s, s, w // s, s, 3).mean((1, 3))
            if np.median(out) > white:                       # a film scanner's file, LibRaw does not know its scale
                white = float(np.percentile(out, 99.9))
        elif any(lib.libraw_get_rgb_cam(f, i, 3) for i in range(3)) and \
                all(len(set(which[i:i + 2, j:j + 2].ravel())) == 4 for i in range(0, 12, 2) for j in range(0, 12, 2)):
            # cyan, yellow, green, magenta (PowerShot G1, Pro70): one of each in every 2 x 2, and the matrix has a fourth column.
            # In RGB sensors 3 is only the other green
            out = sum(four[y:h // 2 * 2:2, x:w // 2 * 2:2].astype(np.float32) for y, x in np.ndindex(2, 2))
        else:
            n, b = (2, 2) if bayer else (6, 3)
            h, w, block = h // n * n, w // n * n, np.where(which == 3, 1, which)[:n, :n]
            out = np.empty((h // b, w // b, 3), np.float32)
            for c in range(3):
                total, count = np.zeros((h // b, w // b), np.float32), np.zeros((n // b, n // b), np.float32)
                for y, x in np.argwhere(block == c):
                    total[y // b::n // b, x // b::n // b] += four[y:h:n, x:w:n, which[y, x]]
                    count[y // b, x // b] += 1
                out[..., c] = total / np.tile(count, (h // n, w // n))
        black = _black(lib, f, four) or 0.                   # only the number is wanted: LibRaw also cuts at 0, and dark land would come out lighter
        if out.shape[2] == 3 and not out[..., 1:].any():
            out[..., 1:] = out[..., :1]
    return out - black, .93 * (white + 1) - black, diamond


def picture(path, parts=None):
    """The frame as the sensor lies, small (a third of the size, half for Bayer) -> h x w x 3 uint8, sRGB with the maker's colours
    and nothing else done to it. Unlike the JPEG inside, which some cameras have already straightened, it lies on the readings
    point for point. parts: what _developed() gave, when the caller has it"""
    a, top, _ = parts or _developed(path)
    m, wb, _, sun = facts(path, a.shape[2])
    grey = a.shape[2] == 3 and (a[..., 0] == a[..., 1]).all() and (a[..., 0] == a[..., 2]).all()
    if grey:
        m, wb = np.eye(3, dtype=np.float32), np.ones(3, np.float32)
    elif not (np.isfinite(wb).all() and 0 < wb.min() and wb.max() < 12 * wb.min()):          # none, or nonsense (old PowerShots): daylight
        wb = sun if np.isfinite(sun).all() and sun.min() > 0 else np.ones(a.shape[2], np.float32)
    rgb = np.clip(a * (wb / (wb[1] if len(wb) == 3 else wb.min()) / top), 0, 1).astype(np.float32) @ m.T
    v = np.arange(4096, dtype=np.float32) / 4095
    curve = np.rint(255 * np.where(v < .0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - .055)).astype(np.uint8)
    return curve[np.rint(4095 * np.clip(rgb, 0, 1)).astype(np.uint16)]


def shape(path):
    """-> height, width of the frame as the sensor lies; the picture itself is not unpacked"""
    with opened(path) as (lib, f):
        return lib.libraw_get_iheight(f), lib.libraw_get_iwidth(f)


LOOK_MIN = 1000             # px; a smaller preview (640 x 480 in old PowerShots, the thumbnail of a DNG) is too coarse to paint on


@lru_cache(1)
def _look(path, _changed):
    import cv2

    from . import camera
    try:
        h, w = shape(path)
    except (OSError, ValueError):
        h = w = 0
    jpg = camera.embedded_jpeg(path)
    img = cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION) if jpg else None
    if img is not None:
        img = np.ascontiguousarray(img[..., ::-1])
        same = not h or abs(img.shape[1] / img.shape[0] / (w / h) - 1) < .02
        if same and max(img.shape) >= LOOK_MIN and not (h and path.lower().endswith('.raf')):
            return img, False
    try:
        parts = _developed(path)
        if parts[2] and img is not None:
            return img, False
        return picture(path, parts), True
    except (OSError, ValueError):
        return None if img is None else (img, False)


def look(path):
    """What the app shows of a camera file before anything runs, and what the land is painted on -> (h x w x 3 uint8 as the sensor
    lies, True when it was made from the readings), or None when there is nothing to show.
    The camera's own JPEG when it is whole, large enough and shows the frame of the RAW; else the readings. Not for Fujifilm: that JPEG
    is straightened by the camera and the land painted on it would lie up to 60 pixels beside the land (X-T5); nor for a JPEG cut to
    another shape (PowerShot G1 X Mark II: 3:2 of a 4:3 sensor): the painted land is stretched over the whole frame"""
    try:
        s = os.stat(path)
    except OSError:
        return None
    return _look(str(path), (s.st_size, s.st_mtime_ns))


def facts(path, colours=3):
    """-> 3 x 3 camera to sRGB (3 x 4 for a sensor of four colours), white balance as shot, the reading of a burnt pixel, the balance for
    daylight: as LibRaw has them"""
    with opened(path) as (lib, f):
        return (np.array([[lib.libraw_get_rgb_cam(f, i, j) for j in range(colours)] for i in range(3)], np.float32),
                np.array([lib.libraw_get_cam_mul(f, i) for i in range(colours)], np.float32), lib.libraw_get_color_maximum(f),
                np.array([lib.libraw_get_pre_mul(f, i) for i in range(colours)], np.float32))
