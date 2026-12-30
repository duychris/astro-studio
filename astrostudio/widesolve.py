"""Blind plate solve of very wide frames (14-24 mm lenses, 60-110 deg fields) that need no Gaia catalogue.

Star-tracker style: a scale-free index of bright-star triangles (side ratios, so the focal length need only be
known within ~12 %), image triangles from the brightest detections, a vote by how many of the 60 brightest
detections land on a catalogue star, then a least-squares fit of rotation, focal length and radial distortion.
No starting coordinates. Catalogue: the named-star list put together by Siril's makers (data/catalogue/stars.csv, ~3600 stars to mag ~6.5).

Used by panosolve.py (the 'pano' stage).
Verified on 14 frames of a Nikon Z 8 + 14 mm pano: 10 solve blind (90-120 stars, 66-106" on 8.7 um pixels,
f 14.40 mm, about 1.5 s each); the 4 frames with bright town lights solve when guided by their neighbours
(panosolve.py)."""
import time
import numpy as np
import cv2
from scipy.spatial import cKDTree
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation


def catalogue():
    import csv

    from . import tools
    with open(tools.DATA / 'catalogue' / 'stars.csv', encoding='utf-8') as fh:
        rows = list(csv.DictReader(fh))
    ra = np.radians([float(r['ra']) for r in rows])
    dec = np.radians([float(r['dec']) for r in rows])
    v = np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)], 1)
    return v, np.array([float(r['mag']) for r in rows]), [r['name'] for r in rows]


def detect(lum, n=150):
    small = cv2.resize(lum, None, fx=1 / 8, fy=1 / 8, interpolation=cv2.INTER_AREA)
    bg = cv2.resize(cv2.medianBlur(small.astype(np.float32), 5), lum.shape[::-1], interpolation=cv2.INTER_LINEAR)
    d = lum - cv2.GaussianBlur(bg, (0, 0), 8)
    sd = 1.4826 * np.median(np.abs(d - np.median(d)))
    sm = cv2.GaussianBlur(d, (0, 0), 1.2)
    peak = (sm == cv2.dilate(sm, np.ones((9, 9), np.uint8))) & (sm > 8 * sd)
    peak[:6], peak[-7:], peak[:, :6], peak[:, -7:] = False, False, False, False
    ys, xs = np.nonzero(peak)
    if not len(ys):                              # cloud, fog: the callers know what to do without stars
        return np.zeros((0, 3))
    gy, gx = np.mgrid[-4:5, -4:5]
    win = np.stack([d[y - 4:y + 5, x - 4:x + 5] for y, x in zip(ys, xs)]).clip(0)
    f = win.sum((1, 2)) + 1e-9
    cx, cy = (win * gx).sum((1, 2)) / f, (win * gy).sum((1, 2)) / f
    sxx = (win * (gx - cx[:, None, None]) ** 2).sum((1, 2)) / f
    syy = (win * (gy - cy[:, None, None]) ** 2).sum((1, 2)) / f
    rnd = np.maximum(sxx, syy) / np.maximum(1e-6, np.minimum(sxx, syy))
    out = np.stack([xs + cx, ys + cy, f], 1)[rnd < 3]
    return out[np.argsort(-out[:, 2])][:n]


def detect_trails(lum, length, n=150):
    """Like detect, for long exposures whose stars are short lines of about `length` pixels: the middle of each line
    (= the star at mid exposure)."""
    small = cv2.resize(lum, None, fx=1 / 8, fy=1 / 8, interpolation=cv2.INTER_AREA)
    bg = cv2.resize(cv2.medianBlur(small.astype(np.float32), 5), lum.shape[::-1], interpolation=cv2.INTER_LINEAR)
    d = cv2.GaussianBlur(lum - cv2.GaussianBlur(bg, (0, 0), 8), (0, 0), 1.0)
    sd = 1.4826 * np.median(np.abs(d - np.median(d)))
    k, lab, st, _ = cv2.connectedComponentsWithStats((d > 6 * sd).astype(np.uint8), connectivity=8)
    out = []
    for i in np.argsort(-st[1:, cv2.CC_STAT_AREA])[:20000] + 1:
        x, y, w, h, a = st[i]
        span = np.hypot(w, h)
        if not 0.5 * length < span < 2.0 * length + 6 or a < length or a > 0.5 * span * span + 2 * span:
            continue
        m = np.where(lab[y:y + h, x:x + w] == i, d[y:y + h, x:x + w], 0)
        f = m.sum()
        out.append((x + (m.sum(0) * np.arange(w)).sum() / f, y + (m.sum(1) * np.arange(h)).sum() / f, f))
    out = np.array(out).reshape(-1, 3)
    return out[np.argsort(-out[:, 2])][:n]


def pix2vec(xy, w, h, f, k1=0.0, k2=0.0, parity=1, k3=0.0, cx=0.0, cy=0.0, p1=0.0, p2=0.0):
    """cx, cy: optical axis off the middle of the picture, in pixels; p1, p2: tangential distortion"""
    x, y = (xy[:, 0] - (w - 1) / 2 - cx) / f, (xy[:, 1] - (h - 1) / 2 - cy) / f
    r2 = x * x + y * y
    s = 1 + r2 * (k1 + r2 * (k2 + r2 * k3))
    v = np.stack([parity * (x / s + p1 * (r2 + 2 * x * x) + 2 * p2 * x * y),
                  -(y / s + p2 * (r2 + 2 * y * y) + 2 * p1 * x * y), np.ones_like(x)], 1)  # camera: x right, y up, z forward
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def vec2pix(v, w, h, f, k1=0.0, k2=0.0, parity=1, k3=0.0, cx=0.0, cy=0.0, p1=0.0, p2=0.0):
    """inverse of pix2vec (distortion inverted by fixed-point iteration); v in camera frame, z > 0"""
    z = np.maximum(v[:, 2], 1e-6)
    x, y = np.clip(parity * v[:, 0] / z, -3, 3), np.clip(-v[:, 1] / z, -3, 3)
    xd, yd = x.copy(), y.copy()
    for _ in range(8):
        r2 = np.minimum(xd * xd + yd * yd, 4.0)
        s = 1 + r2 * (k1 + r2 * (k2 + r2 * k3))
        tx, ty = p1 * (r2 + 2 * xd * xd) + 2 * p2 * xd * yd, p2 * (r2 + 2 * yd * yd) + 2 * p1 * xd * yd
        xd, yd = np.clip((x - tx) * s, -3, 3), np.clip((y - ty) * s, -3, 3)
    return np.stack([xd * f + (w - 1) / 2 + cx, yd * f + (h - 1) / 2 + cy], 1)


def kabsch(a, b):
    u, s, vt = np.linalg.svd(a.T @ b)
    d = np.sign(np.linalg.det(vt.T @ u.T))
    return vt.T @ np.diag([1, 1, d]) @ u.T


def ang(a, b):
    return np.arccos(np.clip((a * b).sum(-1), -1, 1))


def sorted_tri(v, i, j, k):
    s = np.stack([ang(v[j], v[k]), ang(v[i], v[k]), ang(v[i], v[j])], 1)     # side opposite i, j, k
    opp = np.stack([i, j, k], 1)
    o = np.argsort(s, 1)
    return np.take_along_axis(s, o, 1), np.take_along_axis(opp, o, 1)


def tri_index(cv_, max_side, min_side):
    tree = cKDTree(cv_)
    nbrs = tree.query_ball_point(cv_, 2 * np.sin(max_side / 2))
    S, V = [], []
    for i in range(len(cv_)):
        nb = np.array([j for j in nbrs[i] if j > i], int)
        if len(nb) < 2:
            continue
        a, b = np.triu_indices(len(nb), 1)
        s, o = sorted_tri(cv_, np.full(len(a), i), nb[a], nb[b])
        keep = (s[:, 2] <= max_side) & (s[:, 0] >= min_side)
        S.append(s[keep])
        V.append(o[keep])
    S, V = np.concatenate(S), np.concatenate(V)
    return cKDTree(np.stack([S[:, 0] / S[:, 2], S[:, 1] / S[:, 2]], 1)), S, V


def solve_frame(xy, w, h, f0, cat, index, parities=(-1, 1), n_img=16, most=None):
    """most: give up on a side after this many tries. A frame that can be solved needs few, one that cannot takes 10 s without"""
    cv_, cmag, _ = cat
    tidx, TS, TV = index
    full = cKDTree(cv_[cmag < 6.0])
    fullv = cv_[cmag < 6.0]
    best = None
    t = time.time()
    for parity in parities:
        tries = 0
        iv = pix2vec(xy, w, h, f0, parity=parity)
        top = iv[:n_img]
        a, b, c = np.array([(a, b, c) for a in range(n_img) for b in range(a + 1, n_img) for c in range(b + 1, n_img)]).T
        s, o = sorted_tri(top, a, b, c)
        ok = (s[:, 0] > np.radians(5)) & (s[:, 2] < np.radians(50)) & (np.diff(s, axis=1).min(1) > 0.03 * s[:, 2])
        for si, oi in zip(s[ok], o[ok]):
            key = [si[0] / si[2], si[1] / si[2]]
            for q in tidx.query_ball_point(key, 0.008):
                if abs(TS[q, 2] / si[2] - 1) > 0.12:          # focal length within 12 % of EXIF
                    continue
                tries += 1
                R = kabsch(top[oi] * 1.0, cv_[TV[q]])
                dd, _ = full.query(iv[:60] @ R.T, distance_upper_bound=np.radians(0.6))
                n = int(np.isfinite(dd).sum())
                if best is None or n > best[0]:
                    best = (n, parity, R)
            if best and best[0] >= 30 or most and tries >= most:
                break
        if best and best[0] >= 30:
            break
    if not best:
        return None
    return _refined(xy, w, h, f0 * TS[0, 2] / TS[0, 2], *best, full, fullv, t)      # the same to the last bit as it always was


def solve_loose(xy, w, h, f0, cat, index, parities=(-1, 1), n_img=16, enough=30):
    """solve_frame for a lens nobody knows. There every triangle is laid on the stars with the focal length f0, and with one 4 % off
    the stars far from the triangle already miss theirs. Here each triangle says itself how long the lens is, so one try finds
    anything within 12 % of f0. Same answer as solve_frame() gives, or None."""
    cv_, cmag, _ = cat
    tidx, TS, TV = index
    fullv = cv_[cmag < 6.0]
    full = cKDTree(fullv)
    near = np.radians(0.6)
    t = time.time()
    best = (0, 1, None, f0)
    a, b, c = np.array([(a, b, c) for a in range(n_img) for b in range(a + 1, n_img) for c in range(b + 1, n_img)]).T
    for parity in parities:
        s, o = sorted_tri(pix2vec(xy[:n_img], w, h, f0, parity=parity), a, b, c)
        ok = (s[:, 0] > np.radians(5)) & (s[:, 2] < np.radians(50)) & (np.diff(s, axis=1).min(1) > 0.03 * s[:, 2])
        s, o = s[ok], o[ok]
        if not len(s):
            continue
        hits = tidx.query_ball_point(s[:, :2] / s[:, 2:], 0.008)
        i = np.repeat(np.arange(len(s)), [len(q) for q in hits])
        q = np.concatenate([np.asarray(q, int) for q in hits])
        long = s[i, 2] / TS[q, 2]                               # how much longer the lens is than f0
        keep = np.abs(1 / long - 1) <= 0.12
        i, q, f = i[keep], q[keep], f0 * long[keep]
        for at in range(0, len(f), 1000):
            part = slice(at, at + 1000)
            x = (xy[:60, 0] - (w - 1) / 2) / f[part, None]
            y = (xy[:60, 1] - (h - 1) / 2) / f[part, None]
            v = np.stack([parity * x, -y, np.ones_like(x)], 2)
            v /= np.linalg.norm(v, axis=2, keepdims=True)
            u, _, vt = np.linalg.svd(np.take_along_axis(v, o[i[part]][:, :, None], 1).transpose(0, 2, 1) @ cv_[TV[q[part]]])
            u[:, :, 2] *= np.sign(np.linalg.det(u @ vt))[:, None]
            R = (u @ vt).transpose(0, 2, 1)                     # as kabsch() does it
            on = v @ R.transpose(0, 2, 1)
            few = np.isfinite(full.query(on[:, :n_img], distance_upper_bound=near)[0]).sum(1)
            good = np.nonzero(few >= 7)[0]                      # chance puts 5 of 16 on a star
            if not len(good):
                continue
            n = np.isfinite(full.query(on[good], distance_upper_bound=near)[0]).sum(1)
            k = int(n.argmax())
            if n[k] > best[0]:
                best = (int(n[k]), parity, R[good[k]], float(f[part][good[k]]))
            if best[0] >= enough:
                break
        if best[0] >= enough:
            break
    if best[2] is None:
        return None
    n, parity, R, f = best
    return _refined(xy, w, h, f, n, parity, R, full, fullv, t)


def _refined(xy, w, h, f, n, parity, R, full, fullv, t):
    """rotation, focal length and radial distortion fitted to all matches"""
    k1, k2 = 0.0, 0.0
    for it, rad in enumerate((0.6, 0.3, 0.15, 0.08, 0.06)):
        dd, ii = full.query(pix2vec(xy, w, h, f, k1, k2, parity) @ R.T, distance_upper_bound=np.radians(rad))
        m = np.isfinite(dd)
        src, dst = xy[m], fullv[ii[m]]

        def res(p):
            Rm = Rotation.from_rotvec(p[:3]).as_matrix() @ R
            return (pix2vec(src, w, h, p[3], p[4], p[5], parity) @ Rm.T - dst).ravel()

        sol = least_squares(res, [0, 0, 0, f, k1, k2], loss='soft_l1', f_scale=np.radians(0.03))
        R = Rotation.from_rotvec(sol.x[:3]).as_matrix() @ R
        f, k1, k2 = sol.x[3:]
    r = np.degrees(np.linalg.norm(res(np.r_[0, 0, 0, f, k1, k2]).reshape(-1, 3), axis=1)) * 3600
    c = R @ np.array([0, 0, 1.0])
    return {'R': R.tolist(), 'f': float(f), 'k1': float(k1), 'k2': float(k2), 'parity': parity, 'stars': int(m.sum()),
            'resid_arcsec': float(np.median(r)), 'ra': float(np.degrees(np.arctan2(c[1], c[0])) % 360),
            'dec': float(np.degrees(np.arcsin(c[2]))), 'votes': n, 'seconds': round(time.time() - t, 1)}


def build_index():
    cat = catalogue()
    br = cat[1] < 3.5
    tree, S, V = tri_index(cat[0][br], np.radians(50), np.radians(5))
    return cat, (tree, S, np.nonzero(br)[0][V])       # triangle vertices as full-catalogue indices
