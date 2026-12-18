"""Milky Way panorama, research prototype (feature 1). No GPS: see memory/pano-khong-dung-gps.md.

1. Every frame is plate-solved (widesolve.py); frames whose brightest points are town lights are solved again,
   guided by the orientation predicted from their neighbours in the same sweep.
2. Sweeps are found from pauses in the capture times. The pan axis of each sweep comes from the rotation between
   consecutive frames once the Earth's turn (sidereal rate x time difference) is taken out.
3. Render: equirectangular azimuth / altitude. 'sky' samples each frame with its star solution (sharp stars);
   'ground' rotates that solution back by the Earth's turn since the reference time (sharp ground).

Verified on 14 frames (Nikon Z 8, 14 mm, 2 sweeps x 7, 15 deg steps, 6.5 min): all 14 solved; 'sky' gives sharp
stars and a doubled ridge, 'ground' a sharp ridge and short star trails, as expected. To do: sky / ground mask and
blend, black level and colour, full resolution, the horizon (the two sweeps' pan axes differ by 16 deg, so the
mean is only a first guess for the zenith), a pipeline stage and the Import screen.

Run: python -m astrostudio.pano <folder of half-size .npy + solve.json> <folder of the RAW files>"""
import json
import os
import sys
import numpy as np
import cv2
from scipy.spatial import cKDTree
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation, Slerp

sys.stdout.reconfigure(encoding='utf-8')
from .widesolve import catalogue, detect, pix2vec, vec2pix  # noqa: E402
from . import camera  # noqa: E402
from datetime import datetime  # noqa: E402

D, SRC = sys.argv[1], sys.argv[2]
SID = 2 * np.pi / 86164.0905          # sidereal rate, rad / s
sol = json.load(open(os.path.join(D, 'solve.json')))
names = sorted(sol)
for n in names:
    if sol[n] and sol[n]['stars'] < 30:
        sol[n] = None                                   # a blind 'solution' on a handful of stars is noise
good = [n for n in names if sol[n]]
lens = {k: float(np.median([sol[n][k] for n in good])) for k in ('f', 'k1', 'k2')}
print('lens from solved frames:', {k: round(v, 4) for k, v in lens.items()}, f"({lens['f'] * 8.7e-3:.2f} mm)")

# capture times (EXIF, 1 s resolution) -> mid exposure
T = {}
for n in names:
    e = camera.read_exif(os.path.join(SRC, n + '.NEF'))
    T[n] = datetime.strptime(e['date'], '%Y:%m:%d %H:%M:%S').timestamp() + e['exposure'] / 2
t_ref = float(np.median(list(T.values())))
# sweeps: a pause much longer than the usual step starts a new one
gaps = np.diff([T[n] for n in names])
sweep, s_ = {}, 0
for k, n in enumerate(names):
    if k and gaps[k - 1] > 1.6 * np.median(gaps):
        s_ += 1
    sweep[n] = s_
print('sweeps:', [[n[-4:] for n in names if sweep[n] == s] for s in range(s_ + 1)])

cat_v, cat_m, cat_n = catalogue()
fullv = cat_v[cat_m < 6.0]
tree = cKDTree(fullv)


def Rz(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def ground_R(n):
    """camera -> ground frame (= celestial axes at t_ref)"""
    return Rz(-SID * (T[n] - t_ref)) @ np.array(sol[n]['R'])


def refine_guided(n, R0, w, h, xy):
    R, par = R0, -1
    for rad in (2.0, 1.0, 0.5, 0.25, 0.12, 0.08):
        dd, ii = tree.query(pix2vec(xy, w, h, lens['f'], lens['k1'], lens['k2'], par) @ R.T,
                            distance_upper_bound=np.radians(rad))
        m = np.isfinite(dd)
        if m.sum() < 8:
            return None
        src, dst = xy[m], fullv[ii[m]]

        def res(p):
            return (pix2vec(src, w, h, lens['f'], lens['k1'], lens['k2'], par) @ (Rotation.from_rotvec(p).as_matrix() @ R).T
                    - dst).ravel()

        s = least_squares(res, [0, 0, 0], loss='soft_l1', f_scale=np.radians(0.03))
        R = Rotation.from_rotvec(s.x).as_matrix() @ R
    r = np.degrees(np.linalg.norm(res([0, 0, 0]).reshape(-1, 3), axis=1)) * 3600
    c = R @ np.array([0, 0, 1.0])
    return {'R': R.tolist(), **lens, 'parity': par, 'stars': int(m.sum()), 'resid_arcsec': float(np.median(r)),
            'ra': float(np.degrees(np.arctan2(c[1], c[0])) % 360), 'dec': float(np.degrees(np.arcsin(c[2]))), 'guided': True}


# guided solves: predict the ground-frame orientation from neighbours in the same sweep, then back to the sky
for n in names:
    if n in good:
        continue
    i = names.index(n)
    nb = [m for m in names[max(0, i - 3):i + 4] if m in good and m != n and sweep[m] == sweep[n]]
    if len(nb) < 2:
        print(n, 'no neighbours')
        continue
    a, b = sorted(nb, key=lambda m: abs(names.index(m) - i))[:2]
    ia, ib = names.index(a), names.index(b)
    ra_, rb_ = Rotation.from_matrix(ground_R(a)), Rotation.from_matrix(ground_R(b))
    rel = rb_ * ra_.inv()                     # step from a to b
    frac = (i - ia) / (ib - ia)
    G = (Rotation.from_rotvec(rel.as_rotvec() * frac) * ra_).as_matrix()
    R0 = Rz(SID * (T[n] - t_ref)) @ G
    arr = np.load(os.path.join(D, n + '.npy')).astype(np.float32)
    h, w = arr.shape[:2]
    xy = detect(arr.mean(2), n=400)[:, :2]
    s = refine_guided(n, R0, w, h, xy)
    print(n, 'guided from', a, b, '->', f"{s['stars']} stars, {s['resid_arcsec']:.0f}″" if s else 'failed')
    if s:
        sol[n] = s
json.dump(sol, open(os.path.join(D, 'solve2.json'), 'w'), indent=1)

# vertical axis of the pano head: rotation axis between consecutive frames of a sweep, in the ground frame
axes = []
for a, b in zip(names, names[1:]):
    if not (sol[a] and sol[b]) or sweep[a] != sweep[b]:
        continue
    rel = Rotation.from_matrix(ground_R(b) @ ground_R(a).T)
    rv = rel.as_rotvec()
    if np.linalg.norm(rv) > np.radians(8):            # a real pan step, not the jump back between sweeps
        ax = rv / np.linalg.norm(rv)
        axes.append((sweep[a], ax if ax[2] > 0 else -ax))
        print(f'{a}->{b}: pan {np.degrees(np.linalg.norm(rv)):.1f}°, axis Dec {np.degrees(np.arcsin(ax[2])):+.2f}°')
per = []
for s in sorted({s for s, _ in axes}):
    m = np.mean([a for ss, a in axes if ss == s], 0)
    per.append(m / np.linalg.norm(m))
    print(f'sweep {s}: pan axis RA {np.degrees(np.arctan2(m[1], m[0])) % 360:.2f}°, Dec {np.degrees(np.arcsin(per[-1][2])):+.2f}°')
if len(per) > 1:
    print(f'angle between sweep axes: {np.degrees(np.arccos(np.clip(per[0] @ per[1], -1, 1))):.2f}°')
axes = np.array(per)
zen = axes.mean(0)
zen /= np.linalg.norm(zen)
lat = np.degrees(np.arcsin(zen[2]))
spread = np.degrees(np.arccos(np.clip(axes @ zen, -1, 1))).max()
print(f'zenith: RA {np.degrees(np.arctan2(zen[1], zen[0])) % 360:.2f}°, Dec (= latitude) {lat:+.2f}°, spread {spread:.2f}°')

# horizon frame: z = zenith, x = north (pole projected on the horizon), y = west (right-handed)
pole = np.array([0, 0, 1.0])
north = pole - (pole @ zen) * zen
north /= np.linalg.norm(north)
west = np.cross(zen, north)
H = np.stack([north, west, zen])                       # ground frame -> horizon (rows)

for n in names:
    if sol[n]:
        c = H @ ground_R(n) @ np.array([0, 0, 1.0])
        up = H @ ground_R(n) @ np.array([0, 1.0, 0])
        az = np.degrees(np.arctan2(-c[1], c[0])) % 360         # from north through east
        alt = np.degrees(np.arcsin(c[2]))
        print(f'{n}: az {az:6.1f}°, alt {alt:+5.1f}°, camera up-vector alt {np.degrees(np.arcsin(up[2])):+.0f}°')

# render: equirectangular az / alt, 0.1 deg per px
step = np.radians(0.1)
cs = [H @ ground_R(n) @ np.array([0, 0, 1.0]) for n in names if sol[n]]
azs = np.degrees(np.unwrap([np.arctan2(-c[1], c[0]) for c in cs]))
az0, az1 = np.radians(azs.min() - 55), np.radians(azs.max() + 55)
alt0, alt1 = np.radians(-35), np.radians(85)
W, Hh = int((az1 - az0) / step), int((alt1 - alt0) / step)
AZ, ALT = np.meshgrid(az0 + np.arange(W) * step, alt1 - np.arange(Hh) * step)
dirs_h = np.stack([np.cos(ALT) * np.cos(AZ), -np.cos(ALT) * np.sin(AZ), np.sin(ALT)], -1).reshape(-1, 3)
dirs_g = dirs_h @ H                                     # horizon -> ground frame (H orthonormal)
print('canvas', W, Hh)
for mode in ('sky', 'ground'):
    acc = np.zeros((Hh * W, 3), np.float32)
    wsum = np.zeros(Hh * W, np.float32)
    for n in names:
        if not sol[n]:
            continue
        R = np.array(sol[n]['R'])
        M = (R if mode == 'sky' else ground_R(n))
        cam = dirs_g @ M                                   # world -> camera (M^T applied to row vectors)
        ok = cam[:, 2] > 0.45
        arr = np.load(os.path.join(D, n + '.npy')).astype(np.float32)
        small = cv2.resize(arr, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
        h, w = small.shape[:2]
        pix = np.full((len(cam), 2), -1.0, np.float32)
        pix[ok] = vec2pix(cam[ok], w * 2, h * 2, sol[n]['f'], sol[n]['k1'], sol[n]['k2'], sol[n]['parity']) / 2
        inside = ok & (pix[:, 0] > 1) & (pix[:, 0] < w - 2) & (pix[:, 1] > 1) & (pix[:, 1] < h - 2)
        mx = pix[:, 0].reshape(Hh, W)
        my = pix[:, 1].reshape(Hh, W)
        mx, my = np.nan_to_num(mx, nan=-10), np.nan_to_num(my, nan=-10)
        samp = cv2.remap(small, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT).reshape(-1, 3)
        ex = np.minimum.reduce([pix[:, 0], w - 1 - pix[:, 0], pix[:, 1], h - 1 - pix[:, 1]]) / (0.15 * w)
        wt = np.where(inside, np.clip(ex, 0, 1) ** 2, 0).astype(np.float32)
        acc += samp * wt[:, None]
        wsum += wt
    img = (acc / np.maximum(wsum, 1e-6)[:, None]).reshape(Hh, W, 3)
    lum = img.mean(2)[wsum.reshape(Hh, W) > 0]
    bp = np.percentile(lum, 5)
    y = np.clip((img - bp) / (np.percentile(lum, 99.7) - bp), 0, 1)
    out = (np.arcsinh(y * 30) / np.arcsinh(30) * 255).astype(np.uint8)
    cv2.imwrite(os.path.join(D, f'pano_{mode}.jpg'), out[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 88])
    print('wrote', mode)
