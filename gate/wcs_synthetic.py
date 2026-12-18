"""Synthetic check of astrostudio.wcsalign: no data files needed, so run_gate.py runs it on every computer.

Two made-up cameras look at the same stars: different pixel scale (2.3x), rotation (44 deg), mirror image
and lens distortion (SIP). Stars reprojected from one to the other must land where the second camera's own
WCS puts them."""
import sys
from pathlib import Path

import numpy as np
from astropy.wcs import WCS, Sip

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from astrostudio import wcsalign  # noqa: E402


def make_wcs(ra, dec, scale_as, rot_deg, shape, flip=False, sip=0.0):
    H, W = shape
    w = WCS(naxis=2)
    w.wcs.ctype = ['RA---TAN-SIP', 'DEC--TAN-SIP'] if sip else ['RA---TAN', 'DEC--TAN']
    w.wcs.crval = [ra, dec]
    w.wcs.crpix = [W / 2 + 0.5, H / 2 + 0.5]
    s = scale_as / 3600
    t = np.radians(rot_deg)
    cd = s * np.array([[-np.cos(t), np.sin(t)], [np.sin(t), np.cos(t)]])
    if flip:
        cd[:, 0] *= -1
    w.wcs.cd = cd
    if sip:
        a = np.zeros((4, 4))
        b = np.zeros((4, 4))
        a[2, 0], a[0, 2], a[3, 0], a[1, 2] = sip, -0.6 * sip, sip / W, 0.5 * sip / W     # barrel-ish distortion
        b[0, 2], b[2, 0], b[0, 3], b[2, 1] = sip, 0.4 * sip, sip / H, -0.5 * sip / H
        w.sip = Sip(a, b, None, None, w.wcs.crpix)
    w.wcs.set()
    return w


def render(w, shape, ra, dec, flux, fwhm):
    H, W = shape
    x, y = w.all_world2pix(ra, dec, 0)
    img = np.full(shape, 0.05, np.float32)
    s = fwhm / 2.3548
    r = int(4 * s) + 2
    for xi, yi, f in zip(x, y, flux):
        if not (r < xi < W - r - 1 and r < yi < H - r - 1):
            continue
        x0, y0 = int(xi), int(yi)
        gy, gx = np.mgrid[y0 - r:y0 + r + 1, x0 - r:x0 + r + 1]
        img[y0 - r:y0 + r + 1, x0 - r:x0 + r + 1] += f * np.exp(-((gx - xi) ** 2 + (gy - yi) ** 2) / (2 * s * s))
    return img


def run(verbose=False):
    rng = np.random.default_rng(7)
    sa, sb = (600, 900), (420, 560)
    wa = make_wcs(83.80, -5.40, 2.76, -50, sa, sip=2e-6)                 # sharp camera, distorted lens
    wb = make_wcs(83.84, -5.36, 6.33, -94, sb, flip=True)               # wide camera, mirrored
    n = 400
    ra = 83.80 + rng.uniform(-0.45, 0.45, n)
    dec = -5.40 + rng.uniform(-0.45, 0.45, n)
    flux = rng.uniform(0.2, 0.8, n)
    a = render(wa, sa, ra, dec, flux, 3.2)
    b = render(wb, sb, ra, dec, flux, 2.4)
    res = {}
    for name, (img, wi, si, wo, so, fw) in {'sharp -> wide': (a, wa, sa, wb, sb, 2.4),
                                            'wide -> sharp': (b, wb, sb, wa, sa, 3.2)}.items():
        out, ok = wcsalign.reproject(img[None], wi, wo, so)
        x, y = wo.all_world2pix(ra, dec, 0)
        H, W = so
        k = (x > 8) & (y > 8) & (x < W - 9) & (y < H - 9)
        k &= ok[np.clip(y.astype(int), 0, H - 1), np.clip(x.astype(int), 0, W - 1)]
        # only isolated stars: a neighbour inside the centroid box would pull it
        xs, ys = x[k], y[k]
        dd = np.hypot(xs[:, None] - xs[None], ys[:, None] - ys[None]) + np.eye(len(xs)) * 99
        iso = dd.min(1) > 12
        c = wcsalign.centroid(out[0], np.round(xs[iso]).astype(int), np.round(ys[iso]).astype(int), r=max(3, int(fw * 1.5)))
        t = np.stack([xs[iso], ys[iso]], 1)                 # where the output camera's own WCS puts them
        e = np.hypot(*(c - t).T)
        e = e[np.isfinite(e)]
        res[name] = (len(e), float(np.median(e)), float(np.percentile(e, 95)))
        if verbose:
            print(f'{name}: {len(e)} stars, median {np.median(e):.3f} px, 95% {np.percentile(e, 95):.3f} px')
    # identity: the reference grid with scale None is the reference WCS itself
    wf, shf = wcsalign.make_frame(wa, sa)
    res['identity'] = shf == sa and np.allclose(wf.wcs.crpix, wa.wcs.crpix)
    # mosaic frame covers both footprints
    wu, shu = wcsalign.make_frame(wa, sa, [(wb, sb)], mode='union', scale=6.33)
    xs, ys = wcsalign._edge_points(sb)
    ux, uy = wu.wcs_world2pix(*wb.pixel_to_world_values(xs, ys), 0)
    res['union covers'] = bool(ux.min() >= -1 and uy.min() >= -1 and ux.max() <= shu[1] and uy.max() <= shu[0])
    return res


if __name__ == '__main__':
    print(run(verbose=True))
