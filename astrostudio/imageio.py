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


def autostretch(a, sky=0.2):
    """Linked auto-stretch of a linear RGB image for previews: one black point and one asinh for all channels,
    so colour casts stay visible; the sky median lands near `sky`."""
    lum = a.mean(2)
    med = float(np.median(lum))
    mad = float(np.median(np.abs(lum - med))) * 1.4826
    bp = med - 2.8 * mad
    y = np.clip((a - bp) / max(1e-6, 1 - bp), 0, 1)
    m = float(np.median(np.clip((lum - bp) / max(1e-6, 1 - bp), 0, 1)))
    k = 1.0
    if 0 < m < sky:   # pick k so the sky median lands near `sky`
        lo, hi = 1.0, 1e5
        for _ in range(50):
            k = (lo * hi) ** 0.5
            lo, hi = (k, hi) if np.arcsinh(k * m) / np.arcsinh(k) < sky else (lo, k)
    return np.arcsinh(k * y) / np.arcsinh(k)


TIFF_EXT = ('.tif', '.tiff')


def read_tiff_any(path):
    """8 / 16 / 32-bit TIFF, grey or colour -> (float32 H x W x 3 in [0, 1] top-down, bits per sample)."""
    a = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    if a is None:
        raise ValueError(f'cannot read {path}')
    bits = {np.dtype(np.uint8): 8, np.dtype(np.uint16): 16}.get(a.dtype, 32)
    if a.ndim == 2:
        a = np.stack([a] * 3, -1)
    a = a[..., :3][..., ::-1]                                  # drop alpha, BGR -> RGB
    a = a.astype(np.float32)
    if bits == 8:
        a /= 255.0
    elif bits == 16:
        a /= 65535.0
    elif np.nanmax(a) > 1.5:                                        # float TIFF written on a 0..65535 scale
        a /= 65535.0
    return fill_bad(np.ascontiguousarray(a)), bits


def fill_bad(a):
    """NaN / infinite pixels (DeepSkyStacker leaves some where no frame had data) -> the level around them, in place."""
    for c in range(a.shape[2]) if not np.isfinite(a).all() else ():
        ok = np.isfinite(a[..., c])
        if ok.all() or not ok.any():
            continue
        near = cv2.blur(np.where(ok, a[..., c], 0).astype(np.float32), (31, 31))
        w = cv2.blur(ok.astype(np.float32), (31, 31))
        mid = float(np.median(a[..., c][ok]))
        a[..., c][~ok] = np.where(w > 0.02, near / np.maximum(w, 1e-6), mid)[~ok]
    return a


def write_fits_rgb(path, rgb, header=None):
    """float RGB H x W x 3 top-down -> 32-bit FITS (C, H, W) bottom-up, as Siril writes it."""
    fits.writeto(path, np.flipud(rgb).transpose(2, 0, 1).astype(np.float32), header, overwrite=True)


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
