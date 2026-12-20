"""White balance from the picture's own stars, for pictures whose place in the sky is unknown: no catalogue, no
coordinates. The typical field star has nearly the same colour everywhere, so the median star of the picture is brought to
that colour (REF, measured on stacks calibrated with Gaia star colours) and the sky background is made neutral. Coarser
than SPCC / PCC, but the picture can always be finished."""
import cv2
import numpy as np

from . import blindsolve

REF = (1.07, 1.0, 0.90)               # flux of the median field star after a Gaia calibration: 7 stacks gave R 0.89-1.15, B 0.68-0.99
MIN_STARS = 12


def star_fluxes(img, n=1500):
    """Background-subtracted (R, G, B) sums of round, unsaturated stars in a linear H x W x 3 picture."""
    h, w = img.shape[:2]
    lum = img.mean(2)
    xy = blindsolve.detections(lum, 'points', n)
    if len(xy) < MIN_STARS:
        xy = blindsolve.detections(lum, 'blobs', n)
    r = max(4, int(round(max(h, w) / 1000)))
    x, y = np.round(xy[:, 0]).astype(int), np.round(xy[:, 1]).astype(int)
    m = (x > 2 * r) & (x < w - 2 * r - 1) & (y > 2 * r) & (y < h - 2 * r - 1)
    x, y = x[m], y[m]
    if not len(x):
        return np.zeros((0, 3))
    gy, gx = np.mgrid[-2 * r:2 * r + 1, -2 * r:2 * r + 1]
    d = np.hypot(gx, gy)
    box = img[y[:, None, None] + gy, x[:, None, None] + gx]
    ring = np.median(box[:, (d > 1.4 * r) & (d <= 2 * r)], 1)
    star = box[:, d <= r]
    top = star.max((1, 2))
    f = (star - ring[:, None]).sum(1)
    full = np.percentile(img[::4, ::4].max(2), 99.99)
    ok = (top < 0.8 * max(full, top.max() * 0.5)) & (f > 0).all(1)
    return f[ok]


def balance(img, log=print):
    """(balanced picture, gains) for a linear H x W x 3 picture; gains are None when there are too few stars, and then
    only the sky background is made neutral."""
    s = img[::7, ::7].reshape(-1, 3)
    s = s[(s > 0).all(1)] if (s > 0).all(1).sum() > 100 else s
    sky = np.median(s, 0)
    f = star_fluxes(img)
    gains = None
    if len(f) >= MIN_STARS:
        col = np.median(f / f.sum(1, keepdims=True), 0)
        gains = np.array(REF) / col
        gains = gains / gains.max()
        log(f'   cân màu theo {len(f)} sao trong ảnh: R {gains[0]:.3f}, G {gains[1]:.3f}, B {gains[2]:.3f}')
    else:
        log(f'   ! chỉ có {len(f)} sao đo được màu: chỉ cân nền trời về xám')
    k = np.ones(3) if gains is None else gains
    out = (img - sky) * k + (sky * k).mean()
    return out.astype(np.float32), gains
