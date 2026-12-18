"""Milky Way pano checks on made-up data: no photos needed.

solve(): a tripod sweep over the real bright-star list (it ships with Siril) must give back the zenith.
finish(): a drawn night landscape must keep what nightscape.py promises."""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from astrostudio import nightscape, panosolve  # noqa: E402
from astrostudio.panosolve import SID, Frame, Rz, rad  # noqa: E402
from astrostudio.widesolve import catalogue, vec2pix  # noqa: E402


def solve(n=7, step=28.0, alt=24.0):
    """-> frames solved of n, error of the found zenith in degrees, worst star error in arcsec"""
    cat, mag, _ = catalogue()
    rng = np.random.default_rng(3)
    ra, dec = rad(265.0), rad(22.0)
    zen = np.array([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)])
    north = np.array([0, 0, 1.0]) - zen[2] * zen
    north /= np.linalg.norm(north)
    east = np.cross(north, zen)
    w, h, f = 4140, 2760, 1610.0
    frames = []
    for i in range(n):
        az, a, t = rad(100 + step * i), rad(alt), 40.0 * i
        hor = np.cos(az) * north + np.sin(az) * east
        fwd, up = np.cos(a) * hor + np.sin(a) * zen, np.cos(a) * zen - np.sin(a) * hor
        cam = np.stack([np.cross(up, fwd), up, fwd], 1)             # camera -> ground (celestial axes at t = 0)
        R = Rz(SID * t) @ cam
        ground_up = cat @ (Rz(SID * t) @ zen)
        v = cat @ R
        k = (v[:, 2] > 0.2) & (ground_up > 0.03) & (mag < 5.6)
        xy = vec2pix(v[k], w, h, f, k1=-0.02, parity=-1, cx=6.0, cy=-12.0)       # no lens sits exactly in the middle
        m = mag[k]
        inside = (xy > 5).all(1) & (xy[:, 0] < w - 5) & (xy[:, 1] < h - 5)
        xy, m = xy[inside] + rng.normal(0, 0.3, (inside.sum(), 2)), m[inside]
        xy = xy[np.argsort(m + rng.normal(0, 0.2, len(m)))]
        if i == 3:                                                   # a town below the horizon, brighter than the stars
            xy = np.concatenate([np.c_[rng.uniform(800, 3000, 25), rng.uniform(2000, 2600, 25)], xy])
        fr = Frame(f'f{i}', t, xy, w, h)
        fr.exp = 20.0
        frames.append(fr)
    quiet = lambda *_: None  # noqa: E731
    lens, t_ref = panosolve.solve_frames(frames, f * 1.04, quiet)
    H, _spread = panosolve.horizon_frame(frames, t_ref, quiet)
    err = np.degrees(np.arccos(np.clip(H[2] @ (Rz(SID * t_ref) @ zen), -1, 1)))
    ok = [x for x in frames if x.sol]
    return len(ok), float(err), max(x.sol['resid_arcsec'] for x in ok)


def scene(w=1600, seed=1):
    """Linear night landscape and its sky mask: town glow on one side, a bright band, a dark ridge, and mist that is
    as bright as the sky behind it, through which the mask makes a jump."""
    h = w // 2
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) / w
    sky = 0.010 + 0.020 * np.exp(-(0.30 - y).clip(0) / 0.06) * (0.4 + x)
    sky += 0.008 * np.exp(-((y - 0.12 - 0.1 * (x - 0.5)) / 0.025) ** 2)
    rgb = np.dstack([sky * 1.1, sky, sky * 0.85])
    ridge = 0.30 - 0.05 * np.sin(x * 9) * (x < 0.6)
    land = y > ridge
    mist = land & (x >= 0.6)
    rgb[land & ~mist] = (0.0022, 0.0020, 0.0016)
    mask = (~land).astype(np.float32)
    mask[mist & (x < 0.75) & (y < ridge + 0.04)] = 1                # same mist, called sky in one part
    stars = np.zeros((h, w), np.float32)
    n = 1200
    stars[rng.integers(0, int(0.24 * w), n), rng.integers(0, w, n)] = rng.pareto(1.6, n).clip(0, 60) * 0.02
    rgb = rgb + cv2.GaussianBlur(stars, (0, 0), w / 1600)[..., None] * ~land[..., None]
    rgb = rgb + rng.normal(0, 0.0006, rgb.shape)
    return np.clip(rgb + nightscape.PEDESTAL, 0, 1).astype(np.float32), mask, land, mist


def finish():
    rgb, mask, land, mist = scene()
    h, w = mask.shape
    y = nightscape.finish(rgb, mask, {})
    L = y.mean(2)
    med = lambda a, m: float(np.median(a[m]))  # noqa: E731
    yy, xx = np.mgrid[0:h, 0:w] / w
    ridge = 0.30 - 0.05 * np.sin(xx * 9)
    above = (xx < 0.55) & (yy < ridge - 0.004) & (yy > ridge - 0.02)
    below = (xx < 0.55) & (yy > ridge + 0.004) & (yy < ridge + 0.02)
    step = [med(L, mist & (abs(yy - 0.32) < 0.01) & (xx > a) & (xx < a + 0.02)) for a in (0.725, 0.755)]
    top = (yy < 0.05) & (xx < 0.5)
    glow = lambda a: med(a, (yy > 0.2) & (yy < 0.24) & (xx > 0.8)) / med(a, top)  # noqa: E731
    half = nightscape.finish(cv2.resize(rgb, (w // 2, h // 2), interpolation=cv2.INTER_NEAREST),
                             cv2.resize(mask, (w // 2, h // 2), interpolation=cv2.INTER_NEAREST), {})
    full_small = cv2.resize(y, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    up = nightscape.finish(rgb, mask, {'ground_ev': 1.0})
    deep = land & ~mist & (yy > 0.45)
    c = [med(y[..., i], top) for i in range(3)]
    return {'sky': med(L, top), 'colour': c, 'ridge': med(L, below) / med(L, above), 'mist step': abs(step[1] - step[0]),
            'glow': (glow(nightscape.finish(rgb, mask, {'haze': 0.0}).mean(2)), glow(L)),
            'preview': float(np.median(abs(cv2.GaussianBlur(half, (0, 0), 4) - cv2.GaussianBlur(full_small, (0, 0), 4)))),
            'land slider': med(up.mean(2), deep) / med(L, deep),
            'sky kept': abs(med(up.mean(2), top) - med(L, top)), 'range': (float(y.min()), float(y.max())),
            'finite': bool(np.isfinite(y).all())}


if __name__ == '__main__':
    print(finish())
    print(solve())
    if len(sys.argv) > 1:
        a, m, *_ = scene()
        cv2.imwrite(sys.argv[1], (nightscape.finish(a, m, {}) * 255).astype(np.uint8)[..., ::-1])
