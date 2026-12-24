"""What the sensor itself measured. Working out the two missing colours of every pixel (debayering) gives small sharp stars too much
red and blue, so the colour of star trails is read from the bare frame. Measured on 2026-12-24, camera colours balanced as shot, against green:
Nikon D4 0.85 / 1.11 on the bare sensor, 0.98 / 1.20 after debayering; Nikon Z 6II 1.00 / 1.33 and 1.02 / 1.55."""
import cv2
import numpy as np

from . import camera, raw


def both(file):
    """One RAW frame -> bare (height x width) and with all colours (x 3), top row first, 65535 = 1; None: it cannot be read"""
    from .debayer import debayer
    try:
        a, colours = raw.read(file)
        return a.astype(np.float32) / 65535, np.ascontiguousarray(np.moveaxis(debayer(a, colours), 0, -1)) / 65535
    except (OSError, ValueError):
        return None


def readings(file):
    """-> the bare frame, and for R, G, B which pixels (row, column) of every 2 x 2 block were really measured.
    None: no RAW file, or another kind of sensor"""
    try:
        a, colours = raw.read(file)
    except (OSError, ValueError):
        return None
    if colours.shape != (2, 2):
        return None
    return a.astype(np.float32) / 65535, [[(int(y), int(x)) for y, x in np.argwhere(colours == c)] for c in range(3)]


def turned(sites, shape, turn):
    """readings()' places after the picture (shape: as the sensor lies) was turned by np.rot90(picture, turn)"""
    if not turn:
        return sites
    out = []
    for some in sites:
        a = np.zeros((4 + shape[0] % 2, 4 + shape[1] % 2), bool)          # odd sizes shift the pattern as the whole picture does
        for y, x in some:
            a[y::2, x::2] = True
        out.append([(int(y), int(x)) for y, x in np.argwhere(np.rot90(a, turn)[:2, :2])])
    return out


def burnt_level(file, stack):
    """Older projects scale a stack until its brightest pixel is 1, and debayering lets a lamp overshoot: how bright the picture comes out
    would hang on that one pixel (Nikon D4, 2026-12-24: 35 % too dark). file: one RAW frame of the set. -> the value that a burnt pixel
    has in this stack, from the brightness of broad areas in both; None: they do not fit together"""
    got = both(file)
    if got is None:
        return None
    black = camera.raw_black(file)
    if black is None:
        black = camera.black_level(camera.read_exif(file).get('camera', '')) or 0.
    white = camera.white_level(file) or float(got[0].max()) * 65535
    level = .93 * 2 ** next((b for b in (12, 14, 16) if white < 1.25 * 2 ** b), 16) - black

    def areas(a):
        h, w = (n // 64 for n in a.shape[:2])
        return np.quantile(cv2.resize(a[:h * 64, :w * 64, 1].astype(np.float32), (w, h), interpolation=cv2.INTER_AREA), np.linspace(.1, .9, 17))
    one, all_ = (areas(got[1]) * 65535 - black) / level, areas(stack)
    if one.min() <= 0 or all_.min() <= 0:
        return None
    k = all_ / one
    return float(np.median(k)) if k.max() < 3 * k.min() else None
