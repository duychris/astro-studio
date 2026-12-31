"""The app's own stack of frames that are aligned already, for the sky of new Milky Way projects (`own_stack` of stack_camera). Compiled
by numba, which the app cannot do without.

Every frame is brought to the average level of ALL frames, not of the first one, so the colour of the sky is that of the whole set. A
reading that does not belong (aircraft, satellite, hot point) is dropped from all three colours at once: dropped from one only, it leaves
a coloured speck. The rest is averaged by 1 / noise^2, sharper frames counting for more. Trials against Siril: memory/thu-stack-rieng.md"""
import os
import threading
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from astropy.io import fits
from scipy.optimize import least_squares

from . import compiled  # noqa: F401 - sets the folder of numba's cache
from numba import njit

FM = {'reassoc', 'contract', 'arcp', 'nsz'}
P, BLK, ROWS = 64, 48, 16                # points worked on at once; size of a tile of the sky map; rows read at once
STRAY = .1                               # a frame's sky differing by more than this share of its level is a tree or a hill, not sky
KAPPA, TURNS = 3.6, 3                   # a reading this many sigma off is dropped; looked at up to three times
SHARP = 6.                               # how much sharper frames count for more: a few wide frames over land, where the sky is bright
DEEP = 3.                                # and in many frames of a dim object, where every frame is needed against the noise (4 = as Siril's
                                         # wfwhm: same noise, same stars; 3: 5-8 % less noise, stars 2 % wider; 40 Dwarf frames of M42)


def network(n, want):
    """Batcher's merge exchange for n values, only the comparisons that the places in `want` depend on"""
    net, t = [], 1
    while (1 << t) < n:
        t += 1
    p = 1 << (t - 1)
    while p > 0:
        q, r, d = 1 << (t - 1), 0, p
        while True:
            net += [(i, i + d) for i in range(n - d) if i & p == r]
            if q == p:
                break
            d, q, r = q - p, q >> 1, p
        p >>= 1
    need, out = set(want), []
    for i, j in reversed(net):
        if i in need or j in need:
            need |= {i, j}
            out.append((i, j))
    return np.array(out[::-1], np.int32).reshape(-1, 2)


@njit(nogil=True, cache=True)
def be16(src, dst):
    """FITS 16-bit as stored (big-endian, zero at 32768) -> float32"""
    c, r, w = src.shape
    for i in range(c):
        for y in range(r):
            for x in range(w):
                u = src[i, y, x]
                dst[i, y, x] = np.float32((((u << 8) | (u >> 8)) & 0xffff) ^ 0x8000)


@njit(nogil=True, cache=True, fastmath=FM)
def spread(d, use, cnt, n, m, clip, sd, s1, s2):
    """sigma of what counts in each pixel; clip: values beyond 1.5 sigma pulled in, four times"""
    for p in range(m):
        s1[p] = 0.
        s2[p] = 0.
    for k in range(n):
        for p in range(m):
            t = d[k, p] * use[k, p]
            s1[p] += t
            s2[p] += t * t
    for p in range(m):
        a = s1[p] / cnt[p]
        sd[p] = np.sqrt(max(s2[p] / cnt[p] - a * a, np.float32(0.)))
    for _ in range(4 if clip else 0):
        for p in range(m):
            s1[p] = 0.
            s2[p] = 0.
        for k in range(n):
            for p in range(m):
                e = np.float32(1.5) * sd[p]
                t = min(max(d[k, p] * use[k, p], -e), e)
                s1[p] += t
                s2[p] += t * t
        for p in range(m):
            a = s1[p] / cnt[p]
            sd[p] = np.float32(1.134) * np.sqrt(max(s2[p] / cnt[p] - a * a, np.float32(0.)))


@njit(nogil=True, cache=True, fastmath=FM)
def rows(chunk, y0, off, ig, dev, wt, net, clip, kappa, most, scale, out, lost, bend, deep):
    """A few rows of every frame -> their part of the picture. chunk: frames x colours x rows x width; off, ig: what is added to each
    frame and what it is multiplied by; dev: its sky against the middle one, tile by tile, used for the decision only; wt: weights;
    net: comparisons that sort the frames; lost: share of the readings left out; bend, deep: see level_out, one tile = not needed"""
    n, C, R, W = chunk.shape
    F = np.float32
    V = np.empty((C, n, P), F)
    Z = np.empty((C, n, P), F)
    SD = np.empty((C, P), F)
    s = np.empty((n, P), F)
    use = np.empty((n, P), F)
    ok = np.empty((n, P), F)
    new = np.empty((n, P), F)
    med = np.empty(P, F)
    s1 = np.empty(P, F)
    s2 = np.empty(P, F)
    cnt = np.empty(P, F)
    c0 = np.empty(P, F)
    cn = np.empty(P, F)
    one = np.empty(n, F)
    gh, gw = dev.shape[2], dev.shape[3]
    local = gh > 1
    lean = deep.shape[1] > 1
    part = np.ones((n, P), F)
    for r in range(R):
        fy = min(max((y0 + r + F(.5)) / F(BLK) - F(.5), F(0)), F(gh - 1))
        iy = min(int(fy), max(gh - 2, 0))
        ty = F(fy - iy)
        for x0 in range(0, W, P):
            m = min(P, W - x0)
            whole = True
            if lean:
                for k in range(n):
                    for p in range(m):
                        fx = min(max((x0 + p + F(.5)) / F(BLK) - F(.5), F(0)), F(gw - 1))
                        ix = min(int(fx), gw - 2)
                        tx = F(fx - ix)
                        part[k, p] = F(.004) + (deep[k, iy, ix] * (1 - tx) + deep[k, iy, ix + 1] * tx) * (1 - ty) + (deep[k, iy + 1, ix] * (1 - tx) + deep[k, iy + 1, ix + 1] * tx) * ty
            for p in range(m):
                c0[p] = 0.
            for k in range(n):
                for p in range(m):
                    a = F(0)
                    for c in range(C):
                        a += abs(chunk[k, c, r, x0 + p])
                    g = F(1) if a > 0 else F(0)
                    ok[k, p] = g
                    c0[p] += g
            for p in range(m):
                if c0[p] < n:
                    whole = False
            for c in range(C):
                v = V[c]
                z = Z[c]
                for k in range(n):
                    o = off[k, c]
                    f = ig[k]
                    for p in range(m):
                        v[k, p] = chunk[k, c, r, x0 + p] * f + o
                    if lean:
                        for p in range(m):
                            fx = min(max((x0 + p + F(.5)) / F(BLK) - F(.5), F(0)), F(gw - 1))
                            ix = min(int(fx), gw - 2)
                            tx = F(fx - ix)
                            v[k, p] += (bend[k, c, iy, ix] * (1 - tx) + bend[k, c, iy, ix + 1] * tx) * (1 - ty) + (bend[k, c, iy + 1, ix] * (1 - tx) + bend[k, c, iy + 1, ix + 1] * tx) * ty
                    if local:
                        for p in range(m):
                            fx = min(max((x0 + p + F(.5)) / F(BLK) - F(.5), F(0)), F(gw - 1))
                            ix = min(int(fx), gw - 2)
                            tx = F(fx - ix)
                            z[k, p] = v[k, p] - ((dev[k, c, iy, ix] * (1 - tx) + dev[k, c, iy, ix + 1] * tx) * (1 - ty) + (dev[k, c, iy + 1, ix] * (1 - tx) + dev[k, c, iy + 1, ix + 1] * tx) * ty)
                    else:
                        for p in range(m):
                            z[k, p] = v[k, p]
                if whole:
                    for k in range(n):
                        for p in range(m):
                            s[k, p] = z[k, p]
                    for q in range(net.shape[0]):
                        i, j = net[q, 0], net[q, 1]
                        for p in range(m):
                            a, b = s[i, p], s[j, p]
                            s[i, p] = min(a, b)
                            s[j, p] = max(a, b)
                    i, j = (n - 1) // 2, n // 2
                    for p in range(m):
                        med[p] = (s[i, p] + s[j, p]) * F(.5)
                else:
                    for p in range(m):
                        q = 0
                        for k in range(n):
                            if ok[k, p] > 0:
                                one[q] = z[k, p]
                                q += 1
                        if q:
                            t = np.sort(one[:q])
                            med[p] = (t[(q - 1) // 2] + t[q // 2]) * F(.5)
                        else:
                            med[p] = 0.
                for k in range(n):
                    for p in range(m):
                        z[k, p] = (z[k, p] - med[p]) * ok[k, p]
            # one decision for all colours: a reading that does not belong in one of them is dropped from every one, else its colour stays behind
            for k in range(n):
                for p in range(m):
                    use[k, p] = ok[k, p]
            for p in range(m):
                cnt[p] = max(c0[p], F(2))
            for turn in range(most):
                for c in range(C):
                    spread(Z[c], use, cnt, n, m, clip, SD[c], s1, s2)
                for p in range(m):
                    cn[p] = 0.
                for k in range(n):
                    for p in range(m):
                        new[k, p] = use[k, p]
                    for c in range(C):
                        for p in range(m):
                            new[k, p] = new[k, p] if abs(Z[c, k, p]) <= F(kappa) * SD[c, p] + F(1e-9) else F(0)
                    for p in range(m):
                        cn[p] += new[k, p]
                moved = F(0)
                for p in range(m):
                    s1[p] = F(1) if cn[p] >= min(c0[p], F(3)) else F(0)
                for k in range(n):
                    for p in range(m):
                        g = new[k, p] * s1[p] + use[k, p] * (1 - s1[p])
                        moved += use[k, p] - g
                        use[k, p] = g
                if moved == 0:
                    break
                for p in range(m):
                    cnt[p] = max(cn[p], F(2)) if s1[p] > 0 else cnt[p]
            for c in range(C):
                v = V[c]
                for p in range(m):
                    s1[p] = 0.
                    s2[p] = 0.
                    cn[p] = 0.
                for k in range(n):
                    a = wt[k]
                    if lean:
                        for p in range(m):
                            g = use[k, p]
                            s1[p] += v[k, p] * g * a * part[k, p]
                            s2[p] += g * a * part[k, p]
                            cn[p] += g
                        continue
                    for p in range(m):
                        g = use[k, p]
                        s1[p] += v[k, p] * g * a
                        s2[p] += g * a
                        cn[p] += g
                for p in range(m):
                    out[c, y0 + r, x0 + p] = s1[p] / s2[p] * F(scale) if s2[p] > 0 else F(0)
            for p in range(m):
                lost[y0 + r, x0 + p] = (c0[p] - cn[p]) / max(c0[p], F(1))


@njit(nogil=True, cache=True, fastmath=FM)
def few_rows(chunk, y0, off, ig, bend, deep, out):
    """rows() for a handful of frames that cover different parts: too few to tell what does not belong, so the middle one is taken, of
    those that reach so deep into their own picture, over all depths. The plain middle one steps where a frame ends"""
    n, C, R, W = chunk.shape
    gh, gw = deep.shape[1:]
    part, one, order = np.empty(n), np.empty(n), np.empty(n, np.int64)
    for r in range(R):
        fy = min(max((y0 + r + .5) / BLK - .5, 0.), gh - 1.)
        iy = min(int(fy), gh - 2)
        ty = fy - iy
        for x in range(W):
            fx = min(max((x + .5) / BLK - .5, 0.), gw - 1.)
            ix = min(int(fx), gw - 2)
            tx = fx - ix
            a, b, c_, d = (1 - ty) * (1 - tx), (1 - ty) * tx, ty * (1 - tx), ty * tx
            m = 0
            for k in range(n):
                s = 0.
                for c in range(C):
                    s += abs(chunk[k, c, r, x])
                if s > 0:
                    v = .004 + deep[k, iy, ix] * a + deep[k, iy, ix + 1] * b + deep[k, iy + 1, ix] * c_ + deep[k, iy + 1, ix + 1] * d
                    i = m
                    while i > 0 and part[i - 1] > v:                                # sorted by depth
                        part[i], order[i] = part[i - 1], order[i - 1]
                        i -= 1
                    part[i], order[i] = v, k
                    m += 1
            for c in range(C):
                s, low = 0., 0.
                for q in range(m):
                    if part[q] <= low:
                        continue
                    for j in range(q, m):
                        k = order[j]
                        one[j] = chunk[k, c, r, x] * ig[k] + off[k, c] + bend[k, c, iy, ix] * a + bend[k, c, iy, ix + 1] * b + bend[k, c, iy + 1, ix] * c_ + bend[k, c, iy + 1, ix + 1] * d
                    t = np.sort(one[q:m])
                    s += (t[(m - q - 1) // 2] + t[(m - q) // 2]) / 2 * (part[q] - low)
                    low = part[q]
                out[c, y0 + r, x] = s / low if low > 0 else 0.


def level_out(rel, wall=False):
    """Frames turned or moved against each other cover different parts of the picture, and the sky of each leans its own way: where one
    of them ends the level would step. A curved plane for each frame makes them agree wherever they overlap (all planes together are
    nothing: the picture keeps its own slope), and each counts for less towards its own edge. The same rule as in the mobile app
    (Core/core.cpp). rel: frames x colours x tiles, levelled, nan = outside the frame -> what to add to each, 0..1 how deep inside its
    frame each tile lies; None when they all cover the same but for a few points of drift. wall: tiles where the frames differ far
    more than elsewhere are no sky and are left out: a lit wall that moved into a quarter of the picture bent every plane, and the
    far edge came out brighter than the sky beside it"""
    n, c, gh, gw = rel.shape
    seen = np.isfinite(rel).all(1)
    if n < 2 or min(gh, gw) < 4 or (seen.any(0) & ~seen.all(0)).sum() * 33 <= gh * gw:
        return None
    y, x = np.meshgrid((np.arange(gh) + .5) * 2 / gh - 1, (np.arange(gw) + .5) * 2 / gw - 1, indexing='ij')
    base = np.stack([np.ones_like(x), x, y, x * x - 1 / 3, x * y, y * y - 1 / 3], -1)
    step = max(1, int(np.sqrt(gh * gw / 2000)))                             # tiles enough for six numbers
    B = base[::step, ::step].reshape(-1, 6)
    BB = (B[:, :, None] * B[:, None, :]).reshape(-1, 36)
    hold = np.array([1e-4, .003, .003, .02, .02, .02])
    bend = np.zeros((n, c, gh, gw), np.float32)
    for i in range(c):
        d = rel[:, i, ::step, ::step].reshape(n, -1).astype(np.float64)
        on = np.isfinite(d)
        d = np.where(on, d, 0)
        on &= on.sum(0) > 1
        many = np.maximum(on.sum(0), 1)
        there = on
        p, loose = np.zeros((n, 6)), np.inf
        for turn in range(120):
            now = d + p @ B.T
            r = np.where(on, (now * on).sum(0) / many - now, 0)
            if wall and turn % 20 == 0 and there.any():
                known = there.any(0)                                        # every tile is judged anew each time, also those left out before
                far = np.sqrt((np.where(there, (now * there).sum(0) / np.maximum(there.sum(0), 1) - now, 0) ** 2).sum(0) / np.maximum(there.sum(0), 1))
                sky = known & (far < 6 * np.median(far[known]))
                on = there & sky if sky.sum() > .25 * known.sum() else there
                many = np.maximum(on.sum(0), 1)
                r = np.where(on, (now * on).sum(0) / many - now, 0)
            if turn % 20 == 0:
                loose = 4 * 1.4826 * float(np.median(np.abs(r[on]))) + 1e-6 if on.any() else np.inf     # a cloud, or a lamp in one frame, does not bend it
            w = on * np.minimum(1, loose / np.maximum(np.abs(r), 1e-12))
            m = w.sum(1)
            ok = m >= 12
            A = (w @ BB).reshape(n, 6, 6) + np.eye(6) * (hold * np.maximum(m, 1)[:, None])[:, None]
            b = (w * r) @ B - hold * m[:, None] * p
            p[ok] += np.linalg.solve(A[ok], b[ok][..., None])[..., 0]
            p -= p.mean(0)
        bend[:, i] = np.moveaxis(base @ p.T, -1, 0)
    R = max(3., .1 * max(gh, gw))
    deep = np.stack([np.clip((cv2.distanceTransform(s.astype(np.uint8), cv2.DIST_L2, 5) - 1) / R, 0, 1) if not s.all() else np.ones(s.shape, np.float32) for s in seen])
    return bend, deep.astype(np.float32)


class Frames:
    """16-bit FITS (c x h x w), read piece by piece from the disk"""
    def __init__(self, files):
        self.at = []
        for f in files:
            with fits.open(f, memmap=True, do_not_scale_image_data=True) as hl:
                hd = hl[0].header
                if hd['BITPIX'] != 16 or hd.get('BZERO', 0) != 32768 or hd['NAXIS'] != 3:
                    raise ValueError(f'{f}: not a 16-bit colour frame')
                shape = tuple(hd[f'NAXIS{i}'] for i in (3, 2, 1))
                self.at.append((str(f), hl[0]._data_offset))
            if shape != getattr(self, 'shape', shape):
                raise ValueError(f'{f}: another size')
            self.shape = shape
        self.n = len(files)

    def read(self, k, y, y1, dst):
        """no file stays open: the frames are deleted right after"""
        c, h, w = self.shape
        name, at = self.at[k]
        a = np.empty((c, y1 - y, w), np.uint16)
        with open(name, 'rb', buffering=0) as fh:
            for i in range(c):
                fh.seek(at + 2 * w * (i * h + y))
                if fh.readinto(memoryview(a[i]).cast('B')) != a[i].nbytes:
                    raise OSError(f'{name}: cut short')
        be16(a, dst)


RING = np.hypot(*np.mgrid[-8:9, -8:9])
IN, OUT = RING <= 4, (RING > 5.5) & (RING <= 8)
GY, GX = np.mgrid[-8:9, -8:9]


def _boxes(l, q):
    return l[q[:, 1, None, None] + GY, q[:, 0, None, None] + GX]


def _flux(l, q):
    b = _boxes(l, q)
    return b[:, IN].sum(1) - IN.sum() * np.median(b[:, OUT], 1)


def _some_stars(l):
    """clear, unburnt stars of one frame, x y"""
    f = cv2.GaussianBlur(l, (0, 0), 1.2) - cv2.blur(l, (25, 25))
    s = 1.4826 * np.median(np.abs(f[::7, ::7]))
    f[:20] = f[-20:] = 0
    f[:, :20] = f[:, -20:] = 0
    top = f == cv2.dilate(f, np.ones((21, 21), np.uint8))
    y, x = np.nonzero(top & (f > 15 * s) & (cv2.dilate(l, np.ones((5, 5), np.uint8)) < .6 * l.max()))
    i = np.argsort(-f[y, x])[:600]
    return np.stack([x[i], y[i]], 1)


def _softness(l, q):
    """width of the typical star of one frame"""
    return shape_of(l, q)[0]


def shape_of(l, q):
    """width (FWHM) of the typical star at q, and how round it is: 1 = round"""
    b = _boxes(l, q)
    b = b - np.median(b[:, OUT], 1)[:, None, None]
    f = b[:, IN].sum(1)
    if not (f > 0).any():                                                   # the rim of a lit wall, no stars
        return np.nan, np.nan
    b = np.median(b[f > 0] / f[f > 0][:, None, None], 0)
    b = b / b.max()

    def off(v):
        x, y = GX - v[1], GY - v[2]
        return (v[0] * np.exp(-(v[3] * x ** 2 + v[4] * y ** 2 + 2 * v[5] * x * y)) + v[6] - b)[RING <= 6]
    g = least_squares(off, [1, 0, 0, .15, .15, 0, 0]).x
    t, u = (g[3] + g[4]) / 2, np.hypot((g[3] - g[4]) / 2, g[5])
    return 2 * np.sqrt(np.log(2)) / max(g[3] * g[4] - g[5] ** 2, 1e-6) ** .25, float(np.sqrt(max(t - u, 0) / max(t + u, 1e-9)))


def _seen(l, q, f0):
    """-> brightness of one frame's stars against f0, their width; from the stars in sight there: a hill or the edge hides some"""
    if len(q) < 30:
        return 1., np.nan
    k = _flux(l, q) / f0
    ok = np.isfinite(k) & (k > .05)
    m = float(np.median(k[ok])) if ok.sum() >= 20 else np.nan
    ok &= np.abs(k - m) < .4 * m
    return m, _softness(l, q[ok]) if ok.sum() >= 20 else np.nan


def _facts(fr, sharp=SHARP, tell=None, lean=False):
    """offsets n x c, gains, softness, weights, how the sky of each frame differs from place to place. Gains (another ISO, thin cloud) are
    read off the stars, one for all colours; a spread within 5 % is left alone. lean: the last is level_out() of the frames, 2: with its `wall`"""
    from .frames import told
    c, h, w = fr.shape
    ref = np.empty(fr.shape, np.float32)
    fr.read(fr.n // 2, 0, h, ref)
    q0 = _some_stars(ref.mean(0))
    f0 = _flux(ref.mean(0), q0)
    del ref
    gh, gw, q = h // BLK, w // BLK, BLK // 3

    def one(k):
        a = np.empty(fr.shape, np.float32)
        fr.read(k, 0, h, a)
        b = a[:, :gh * BLK:3, :gw * BLK:3].reshape(c, gh, q, gw, q).transpose(0, 1, 3, 2, 4).reshape(c, gh, gw, -1)
        m = np.median(b, -1)
        m[:, (b == 0).all(0).mean(-1) > .02] = np.nan                       # outside the frame
        e = a[:, h // 4:3 * h // 4, w // 4:3 * w // 4]
        d = (e[:, :, 2:] - 2 * e[:, :, 1:-1] + e[:, :, :-2])[:, ::2, ::2]
        return m, 1.4826 * np.median(np.abs(d), (1, 2)) / 6 ** .5, *_seen(a.mean(0), q0, f0)
    with ThreadPoolExecutor(min(6, max(1, int(3e8 // (c * h * w))), os.cpu_count() or 1)) as pool:      # whole frames: about 4 GB at most
        got = list(pool.map(told(one, fr.n, tell), range(fr.n)))
    bg, noise = (np.stack([g[i] for g in got]) for i in (0, 1))
    gain, soft = (np.array([g[i] for g in got], float) for i in (2, 3))
    gain /= gain.mean()
    if not np.isfinite(gain).all() or gain.min() <= .1 or np.abs(gain - 1).max() < .05:
        gain = np.ones(fr.n)
    known = np.isfinite(soft)
    soft = np.where(known, soft, np.median(soft[known])) if known.any() else np.ones(fr.n)
    soft = np.minimum(soft / soft.min(), 3)
    full = np.isfinite(bg).all((0, 1))
    if not full.any():
        raise ValueError('the frames have no place in common')
    lev = np.median(bg[:, :, full], -1)
    off = lev.mean(0) - lev / gain[:, None]
    noise = np.maximum(noise / gain[:, None], 1e-6)
    wt = 1 / (noise / noise.mean(0)).mean(1) ** 2 / soft ** sharp
    # against the middle frame, not the mean: a tree in some frames must not count as sky
    rel = bg / gain[:, None, None, None] + off[:, :, None, None]
    apart = level_out(rel, lean > 1) if lean else None
    if apart:
        rel = rel + apart[0]
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', RuntimeWarning)                      # a tile no frame has
        dev = rel - np.nanmedian(rel, 0)
    dev = np.where(np.isfinite(dev) & (np.abs(dev) < STRAY * lev.mean(0)[None, :, None, None]), dev, 0).astype(np.float32)
    dev = np.stack([[cv2.GaussianBlur(x, (0, 0), 1.) for x in frame] for frame in dev])
    return off, gain, soft, wt / wt.mean(), dev, apart


LOOK = 40.                      # per cent of the time that goes into looking at the frames before the first row is stacked


def stack(files, say=None, sharp=SHARP, lean=False):
    """files: aligned 16-bit colour frames, 0 in every colour = outside the frame -> picture c x h x w in the numbers of the frames,
    share of the readings left out h x w, facts of the frames. say(per cent): how far it is. lean: frames that cover different parts are levelled against each other first,
    see level_out; with fewer than frames.LEAST of them, None when that is not needed"""
    from .frames import LEAST, free_memory
    fr = Frames(files)
    c, h, w = fr.shape
    n = fr.n
    off, gain, soft, wt, dev, apart = _facts(fr, sharp, say and (lambda v: say(LOOK * v)), lean)
    few = n < LEAST
    if few and apart is None:
        return None
    bend, deep = apart or (np.zeros((n, c, 1, 1), np.float32), np.zeros((n, 1, 1), np.float32))
    ig, off, wt = (1 / gain).astype(np.float32), off.astype(np.float32), wt.astype(np.float32)
    net = network(n, {(n - 1) // 2, n // 2})
    out, lost = np.zeros((c, h, w), np.float32), np.zeros((h, w), np.float32)
    mine, done = threading.local(), []

    def strip(y):
        if not hasattr(mine, 'b'):
            mine.b = np.empty((n, c, ROWS, w), np.float32)
        y1 = min(h, y + ROWS)
        b = mine.b[:, :, :y1 - y]
        for k in range(n):
            fr.read(k, y, y1, b[k])
        if few:
            few_rows(np.ascontiguousarray(b), y, off, ig, bend, deep, out)
        else:
            rows(np.ascontiguousarray(b), y, off, ig, dev, wt, net, True, KAPPA, TURNS, 1., out, lost, bend, deep)
        done.append(y)
        if say and len(done) % 24 == 0:
            say(LOOK + (100 - LOOK) * min(1., len(done) * ROWS / h))
    each = 4. * n * c * ROWS * w * 1.5                                      # one thread's rows of all frames, and what it works with
    with ThreadPoolExecutor(int(np.clip(free_memory() / 3 / each, 1, max(1, (os.cpu_count() or 4) - 4)))) as pool:
        list(pool.map(strip, range(0, h, ROWS)))
    return out, lost, {'gain': gain, 'soft': soft, 'weight': wt, 'apart': apart is not None}


def stack_file(files, out, say=None, sharp=SHARP, lean=False):
    """The stack as a file: 32-bit FITS, 1 = 65535. Written whole or not at all -> share left out, facts of the frames. None: see stack()"""
    got = stack(files, say, sharp, lean)
    if got is None:
        return None
    a, lost, facts = got
    hdr = fits.getheader(files[0])
    for k in ('BZERO', 'BSCALE'):
        hdr.remove(k, ignore_missing=True)
    hdr['STACKCNT'], hdr['OWNSTACK'] = len(files), True
    part = Path(out).with_suffix('.part')
    fits.writeto(part, a / np.float32(65535), hdr, overwrite=True)
    part.replace(out)
    return float(lost.mean()), facts
