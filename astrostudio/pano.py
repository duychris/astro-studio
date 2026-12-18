"""Milky Way panorama, research prototype (feature 1). No GPS: see memory/pano-khong-dung-gps.md.

1. Every frame is plate-solved (widesolve.py); frames whose brightest points are town lights are solved again,
   guided by the orientation predicted from their neighbours in the same sweep.
2. Sweeps are found from pauses in the capture times. The pan axis of each sweep comes from the rotation between
   consecutive frames once the Earth's turn (sidereal rate x time difference) is taken out.
3. Render: equirectangular azimuth / altitude. 'sky' samples each frame with its star solution (sharp stars);
   'ground' rotates that solution back by the Earth's turn since the reference time (sharp ground).
4. Sky / ground: wherever several frames overlap, measure how much they disagree under each alignment (detail at
   0.15-0.5 deg, relative to the local level so vignetting cancels). Stars agree under 'sky', ridges and lights
   under 'ground'. One line across the pano splits the two (dynamic programming), then settles on the skyline
   edge, with town lights kept below it. The two renders are blended along that line.

Verified on 14 frames (Nikon Z 8, 14 mm, 2 sweeps x 7, 15 deg steps, 6.5 min): all 14 solved; the line follows the
ridges across the whole pano with no hand input; stars stay round and the ridge sharp. To do: parallax in the near
foreground (the camera did not turn about its lens), black level and colour, full resolution, the horizon (the
two sweeps' pan axes differ by 16 deg, so the mean is only a first guess for the zenith), a pipeline stage and the
Import screen.

Run: python -m astrostudio.pano <folder of half-size .npy + solve.json> <folder of the RAW files> [deg per px]"""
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


def seam(cost, reach, lam):
    """Cheapest left-to-right path through cost (rows x columns), moving at most reach rows per column, lam per
    row moved. Returns the row of the path in every column."""
    Hh, W = cost.shape
    acc = cost[:, 0].astype(np.float64)
    back = np.zeros((Hh, W), np.int16)
    for x in range(1, W):
        best = np.full(Hh, np.inf)
        arg = np.zeros(Hh, np.int16)
        for dy in range(-reach, reach + 1):
            prev = np.roll(acc, dy)
            if dy > 0:
                prev[:dy] = np.inf
            elif dy < 0:
                prev[dy:] = np.inf
            c = prev + lam * abs(dy)
            better = c < best
            best[better] = c[better]
            arg[better] = dy
        acc = best + cost[:, x]
        back[:, x] = arg
    path = np.zeros(W, int)
    path[-1] = int(np.argmin(acc))
    for x in range(W - 1, 0, -1):
        path[x - 1] = path[x] - back[path[x], x]
    return path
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

# render: equirectangular az / alt
step_deg = float(sys.argv[3]) if len(sys.argv) > 3 else 0.1
step = np.radians(step_deg)
src_scale = 1.0 if step_deg < 0.06 else 0.5          # .npy frames are ~0.035 deg / px
cs = [H @ ground_R(n) @ np.array([0, 0, 1.0]) for n in names if sol[n]]
azs = np.degrees(np.unwrap([np.arctan2(-c[1], c[0]) for c in cs]))
az0, az1 = np.radians(azs.min() - 45), np.radians(azs.max() + 45)
alt0, alt1 = np.radians(-30), np.radians(75)
W, Hh = int((az1 - az0) / step), int((alt1 - alt0) / step)
AZ, ALT = np.meshgrid(az0 + np.arange(W) * step, alt1 - np.arange(Hh) * step)
dirs_h = np.stack([np.cos(ALT) * np.cos(AZ), -np.cos(ALT) * np.sin(AZ), np.sin(ALT)], -1).reshape(-1, 3)
dirs_g = (dirs_h @ H).astype(np.float32)               # horizon -> ground frame (H orthonormal)
del dirs_h, AZ, ALT
print('canvas', W, Hh, f'{step_deg} deg/px')
frames = {}
for n in names:
    if sol[n]:
        a = np.load(os.path.join(D, n + '.npy')).astype(np.float32)
        frames[n] = a if src_scale == 1.0 else cv2.resize(a, None, fx=src_scale, fy=src_scale,
                                                         interpolation=cv2.INTER_AREA)
renders = {}
for mode in ('sky', 'ground'):
    acc = np.zeros((Hh, W, 3), np.float32)
    wsum = np.zeros((Hh, W), np.float32)
    s1 = np.zeros((Hh, W), np.float32)
    s2 = np.zeros((Hh, W), np.float32)
    sv = np.zeros((Hh, W), np.float32)
    nf = np.zeros((Hh, W), np.uint8)
    for n, small in frames.items():
        M = (np.array(sol[n]['R']) if mode == 'sky' else ground_R(n)).astype(np.float32)
        cam = dirs_g @ M                                   # world -> camera (M^T applied to row vectors)
        ok = cam[:, 2] > 0.45
        h, w = small.shape[:2]
        pix = np.full((len(cam), 2), -10.0, np.float32)
        pix[ok] = vec2pix(cam[ok].astype(np.float64), w / src_scale, h / src_scale, sol[n]['f'], sol[n]['k1'],
                          sol[n]['k2'], sol[n]['parity']) * src_scale
        del cam
        pix = np.nan_to_num(pix, nan=-10)
        inside = ok & (pix[:, 0] > 1) & (pix[:, 0] < w - 2) & (pix[:, 1] > 1) & (pix[:, 1] < h - 2)
        samp = cv2.remap(small, pix[:, 0].reshape(Hh, W), pix[:, 1].reshape(Hh, W), cv2.INTER_LINEAR,
                         borderMode=cv2.BORDER_CONSTANT)
        ex = np.minimum.reduce([pix[:, 0], w - 1 - pix[:, 0], pix[:, 1], h - 1 - pix[:, 1]]) / (0.15 * w)
        wt = np.where(inside, np.clip(ex, 0, 1) ** 2, 0).astype(np.float32).reshape(Hh, W)
        del pix, ok, inside
        acc += samp * wt[..., None]
        wsum += wt
        lum = samp.mean(2)
        # fine detail (stars, ridge edges) relative to the local level, so lens vignetting (2+ stops in the
        # corners at 14 mm) does not make the same star look different from frame to frame
        ins = (wt > 0).astype(np.float32)
        sig = 1.0 / step_deg
        level = cv2.GaussianBlur(lum * ins, (0, 0), sig) / np.maximum(cv2.GaussianBlur(ins, (0, 0), sig), 1e-3)
        # band 0.15-0.5 deg: the solves agree to ~0.03 deg, so the sky frames match there, while stars in the
        # ground-aligned frames move 0.1 deg per 27 s step and ~1 deg between the sweeps
        g = (cv2.GaussianBlur(lum, (0, 0), 0.15 / step_deg) - cv2.GaussianBlur(lum, (0, 0), 0.5 / step_deg)) \
            / np.maximum(level, 1e-4)
        wv = np.where(ex.reshape(Hh, W) > 0.1, wt, 0)       # frame borders would read as false detail
        s1 += wv * g
        s2 += wv * g * g
        sv += wv
        nf += wv > 0
        del samp, lum, g, wt, wv, ex, ins, level
    img = acc / np.maximum(wsum, 1e-6)[..., None]
    # how much the frames disagree; needs 3+ frames (the top and side edges of the pano have fewer)
    var = np.where(nf >= 3, s2 / np.maximum(sv, 1e-6) - (s1 / np.maximum(sv, 1e-6)) ** 2, 0)
    renders[mode] = (img, var)
    del acc, s1, s2
    print('rendered', mode, flush=True)
del dirs_g, frames

# sky / ground mask: where the frames agree better when aligned on the stars, it is sky
cover = wsum > 0

# boundary path: for every column the split that puts the most sky evidence above and ground evidence below,
# kept continuous across columns (dynamic programming)
r2 = max(3, int(round(0.5 / step_deg)))
vs2 = cv2.blur(renders['sky'][1], (r2, r2))
vg2 = cv2.blur(renders['ground'][1], (r2, r2))
floor = float(np.median((vg2 + vs2)[cover]))           # smooth areas (haze, cloud) carry little evidence
ev = np.where(cover, (vg2 - vs2) / (vg2 + vs2 + 2 * floor), 0).astype(np.float32)
ev0 = ev
# smooth along the horizon: ridges and the horizon run sideways and survive, lone star blobs average out
ev = cv2.blur(ev, (max(3, int(round(1.5 / step_deg))), 1))
below = np.cumsum(ev[::-1], 0)[::-1]                  # sum of evidence from row y down
above = np.cumsum(ev, 0) - ev                           # sum of evidence above row y
split = (above - below) / r2                           # high: sky above y, ground from y down (1 ~ one feature)
rows = np.arange(Hh)[:, None]
# where nothing tells sky from ground the path just runs on; outside the pano it does not matter
cost = np.where(cover, -split, 0.0)
reach = max(2, int(round(0.3 / step_deg)))             # steepest step per column
path = seam(cost, reach, 0.01)
# columns with no evidence at all (the side edges, seen by fewer than 3 frames): a faint pull to the usual horizon
# height keeps the line level there instead of wandering off
has_ev = (np.abs(ev) > 0.2).sum(0) > 0
if has_ev.any():
    y_med = float(np.median(path[has_ev]))
    path = seam(cost + 0.002 * step_deg * np.abs(rows - y_med), reach, 0.01)

# the evidence is blurred sideways, so the line runs a little above the ridge and cuts through its peaks: settle
# it onto the skyline itself, the strongest bright-sky-over-dark-land edge from 1.5 deg above to 5 deg below
# (where there is none, it stays where it was)
base = renders['ground'][0].mean(2)                     # the land is sharp here; the sky near it is smooth haze
Ls = cv2.GaussianBlur(base, (0, 0), max(0.7, 0.1 / step_deg))     # wide enough to skip single stars
edge = np.zeros_like(Ls)
edge[1:-1] = np.maximum(0, Ls[:-2] - Ls[2:]) / (cv2.GaussianBlur(Ls, (0, 0), 0.5 / step_deg)[1:-1] + 1e-4)
win = (rows >= path[None, :] - int(round(1.5 / step_deg))) & (rows <= path[None, :] + int(round(5.0 / step_deg))) \
    & cover
edge /= max(np.percentile(edge[win], 99), 1e-6)
cost2 = np.where(win, -np.minimum(edge, 1.0), 1e3)
cost2[path, np.arange(W)] -= 0.05                         # weak edges: keep the first line
# lights on the land (bright, compact, and sharper when aligned on the ground) must stay below the line
lvl = cv2.GaussianBlur(base, (0, 0), 1.0 / step_deg)
lit = (cv2.GaussianBlur(base, (0, 0), max(0.7, 0.05 / step_deg)) > 2.5 * lvl) & (ev0 < -0.2) & cover
lit = cv2.dilate(lit.astype(np.uint8), np.ones((2 * int(round(0.3 / step_deg)) + 1,) * 2, np.uint8)) > 0
first_lit = np.where(lit.any(0), np.argmax(lit, 0), Hh)
cost2 = np.where(rows >= first_lit[None, :], 1e3, cost2)
path = seam(cost2, reach, 0.02)
sky = ((rows < path[None, :]) & cover).astype(np.float32)
mask = cv2.GaussianBlur(sky, (0, 0), max(1.0, 0.15 / step_deg))[..., None]
blend = renders['sky'][0] * mask + renders['ground'][0] * (1 - mask)

# quick look: neutral sky background, asinh stretch (the real look comes from the normal finishing steps)
skypx = (sky > 0.5) & cover
bk = np.percentile(blend[cover], 1, axis=0)
med = np.median(blend[skypx], axis=0) - bk
gain = med.mean() / np.maximum(med, 1e-6)


def look(x):
    y = (x - bk) * gain
    m = y[cover].mean(1)
    lo, hi = np.percentile(m, 2), np.percentile(m, 99.8)
    y = np.clip((y - lo) / (hi - lo), 0, 1)
    out = (np.arcsinh(y * 25) / np.arcsinh(25) * 255).astype(np.uint8)
    out[~cover] = 0
    return out[..., ::-1]


tag = f'{step_deg:g}'.replace('.', 'p')
for name, x in (('sky', renders['sky'][0]), ('ground', renders['ground'][0]), ('blend', blend)):
    cv2.imwrite(os.path.join(D, f'pano_{name}_{tag}.jpg'), look(x), [cv2.IMWRITE_JPEG_QUALITY, 90])
cv2.imwrite(os.path.join(D, f'pano_mask_{tag}.png'), (sky * 255).astype(np.uint8))
print('wrote', tag)
