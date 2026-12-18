"""Image I/O helpers. FITS from Siril is (C, H, W) stored bottom-up; working arrays are H x W x 3 RGB top-down."""
import numpy as np
import cv2
from astropy.io import fits


def load_fits_rgb(path):
    raw = fits.getdata(path)
    a = raw.astype(np.float32)
    if np.issubdtype(raw.dtype, np.integer) or a.max() > 2.0:   # 16-bit FITS -> [0, 1]
        a /= 65535.0
    if a.ndim == 2:
        a = np.stack([a] * 3)
    return np.flipud(np.transpose(a, (1, 2, 0))).copy()


def read_tif16(path):
    """-> float32 RGB in [0, 1]"""
    a = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    if a is None:
        raise FileNotFoundError(path)
    return a[..., ::-1].astype(np.float32) / 65535


def to_u16(rgb):
    # truncation (not rounding) matches the scripts the approved finals were made with
    return (np.clip(rgb, 0, 1) * 65535).astype(np.uint16)


def write_tif16(path, rgb):
    cv2.imwrite(str(path), to_u16(rgb)[..., ::-1])


def write_jpg(path, rgb, quality=95, width=None):
    bgr = np.clip(rgb[..., ::-1], 0, 1)
    if width:
        bgr = cv2.resize(bgr, (width, int(width * bgr.shape[0] / bgr.shape[1])), interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(path), (bgr * 255).round().astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, quality])
