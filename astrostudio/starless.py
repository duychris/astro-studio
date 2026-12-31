"""Star removal of our own, the 'starnet' stage (it replaced StarNet2).

The star shape is learned from the picture itself, every star is fitted and its light taken off; only the hearts of
bright stars and places that still differ are filled from their surroundings. No neural network, no training data.
StarNet's output must not be used to tune or check this (its licence forbids it): gate/star_removal.py has made-up stars.
Notes and figures: docs/nghien-cuu/tach-sao.md"""
import os
import time
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np


def _sigma(d):
    m = np.median(d)
    return 1.4826 * float(np.median(np.abs(d - m))) + 1e-12


def pull_push(img, hole, relax=14):
    """Fill hole (bool) with the smoothest surface that meets its rim: Laplace's equation, solved coarse to fine."""
    k = (~hole).astype(np.float32)
    pyr = [(img * k[..., None], k)]
    while min(pyr[-1][1].shape) > 8 and pyr[-1][1].min() < 0.25:
        pyr.append((cv2.pyrDown(pyr[-1][0]), cv2.pyrDown(pyr[-1][1])))
    up = None
    for v, k in pyr[::-1]:
        known = (k > (0.999 if v is pyr[0][0] else 0.2))[..., None]
        val = v / np.maximum(k, 1e-6)[..., None]
        if up is None:
            m = val[known[..., 0]].mean(0) if known.any() else np.zeros(3, np.float32)
            up = np.broadcast_to(m, v.shape).astype(np.float32)
        else:
            up = cv2.pyrUp(up, dstsize=(k.shape[1], k.shape[0]))
        up = np.where(known, val, up).astype(np.float32)
        if not known.all():
            for _ in range(relax):
                up = np.where(known, val, cv2.blur(up, (3, 3))).astype(np.float32)
    return up


def add_grain(filled, src, hole, seed=0):
    """Fine grain copied from the nearest clean place, so a filled star does not show as a smooth disc."""
    hp = src - cv2.GaussianBlur(pull_push(src, hole, 2), (0, 0), 2.0)
    H, W = hole.shape
    rough = grain(hp.mean(2))
    bad = (np.abs(hp.mean(2)) > 3 * rough) | hole             # leftovers of stars and sharp edges are not grain
    bad = cv2.dilate(bad.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    ys, xs = np.nonzero(hole)
    g = np.zeros((len(ys), 3), np.float32)
    todo = np.ones(len(ys), bool)
    rng = np.random.default_rng(seed)
    for i in range(60):
        r, t = 8 + 2.5 * i, rng.uniform(0, 2 * np.pi)
        y = np.clip(ys + int(r * np.sin(t)), 0, H - 1)
        x = np.clip(xs + int(r * np.cos(t)), 0, W - 1)
        ok = todo & ~bad[y, x]
        g[ok] = hp[y[ok], x[ok]] * np.minimum(1, rough[ys[ok], xs[ok]] / rough[y[ok], x[ok]])[:, None]
        todo &= ~ok
        if not todo.any():
            break
    out = filled.copy()
    out[ys, xs] += g
    return out


_RINGS = {}
ROUND = np.eye(2, dtype=np.float32)


def _profile(img, y, x, R, q=24, M=ROUND):
    """Median (q = 24 of 48 directions) brightness on rings 0, 1, 2 ... R-1 px around (y, x); img must be padded by
    at least 2 R. M: 2x2 matrix that turns a circle into the oval the stars have at this place."""
    if R not in _RINGS:
        a = np.arange(48) * 2 * np.pi / 48
        r = np.arange(R)[:, None]
        _RINGS[R] = r * np.sin(a), r * np.cos(a)
    v, u = _RINGS[R]
    s = img[y + np.rint(M[0, 0] * v + M[0, 1] * u).astype(int), x + np.rint(M[1, 0] * v + M[1, 1] * u).astype(int)]
    s = np.partition(s, (q - 1, q), axis=1)
    return (s[:, q - 1] + s[:, q]).astype(np.float64) / 2


def _high_side(img, y, x, r, q=75, M=ROUND):
    """Brightness that a quarter of the ring at radius r exceeds. Around a star it is low even with a neighbour;
    beside a nebula core or on a slope one side stays bright."""
    n = max(8, int(6 * r))
    t = np.arange(n) * 2 * np.pi / n
    v, u = r * np.sin(t), r * np.cos(t)
    s = img[y + np.rint(M[0, 0] * v + M[0, 1] * u).astype(int), x + np.rint(M[1, 0] * v + M[1, 1] * u).astype(int)]
    return float(np.percentile(s, q))


class Shape:
    """Width and oval of the stars, tile by tile: wide lenses stretch and blur them towards the corners."""

    def __init__(self, L, bg, sig, sat, log):
        d = L - bg
        core = cv2.GaussianBlur(d, (0, 0), 0.8)
        H, W = L.shape
        ys, xs = np.nonzero((core == cv2.dilate(core, np.ones((5, 5), np.uint8))) & (core > 12 * sig) & (L < sat))
        ok = (ys > 16) & (xs > 16) & (ys < H - 17) & (xs < W - 17)
        ys, xs = ys[ok], xs[ok]
        self.h, self.w, self.H, self.W = max(1, round(H / 300)), max(1, round(W / 300)), H, W
        tile = (ys * self.h // H) * self.w + xs * self.w // W
        g = np.mgrid[-12:13, -12:13].astype(np.float32)
        fw, C = np.zeros(self.h * self.w), np.zeros((self.h * self.w, 2, 2))
        for n in range(self.h * self.w):
            i = np.nonzero(tile == n)[0]
            i = i[np.argsort(-core[ys[i], xs[i]])][:250]
            r, m = [], []
            for y, x in zip(ys[i], xs[i]):
                p = _profile(d, y, x, 8)
                r50 = _cross(p, .5 * p[0])
                if not 0.4 < r50 < 7.5:
                    continue
                v = np.maximum(d[y - 12:y + 13, x - 12:x + 13] - .3 * p[0], 0) * (np.hypot(*g) < 2.2 * r50 + 2)
                c = np.array([(v * g[0]).sum(), (v * g[1]).sum()]) / v.sum()
                e = g - c[:, None, None]
                r.append(2 * r50)
                m.append([[(v * e[0] ** 2).sum(), (v * e[0] * e[1]).sum()],
                          [(v * e[0] * e[1]).sum(), (v * e[1] ** 2).sum()]] / v.sum())
            if len(r) >= 12:
                fw[n], C[n] = np.median(r), np.median(m, axis=0)
        have = fw > 0
        self.fwhm = float(np.clip(np.median(fw[have]), 1.5, 12)) if have.any() else 3.0
        fw[~have] = self.fwhm
        self.M = np.repeat(ROUND[None], len(fw), 0)
        for n in np.nonzero(have)[0]:
            w, V = np.linalg.eigh(C[n] + 0.08 * np.eye(2))
            ax = np.sqrt(np.maximum(w, 1e-3))
            ax = np.clip(ax / np.sqrt(ax.prod()), 0.6, 1.7)
            self.M[n] = V @ np.diag(ax) @ V.T
        self.fw = np.clip(fw, 0.7 * self.fwhm, 2.2 * self.fwhm)
        oval = [np.linalg.cond(m) for m in self.M]
        log(f'   star width {self.fwhm:.1f} px, {self.fw.min():.1f} to {self.fw.max():.1f} over the picture; '
            f'length / width up to {max(oval):.1f}')

    def blur(self, img, k):
        """Gaussian blur k star widths wide, with the star width of each place."""
        lo, hi = float(self.fw.min()), float(self.fw.max())
        n = int(np.ceil(np.log(hi / lo) / np.log(1.3))) + 1
        if n == 1:
            return cv2.GaussianBlur(img, (0, 0), k * lo)
        steps = np.geomspace(lo, hi, n)
        m = cv2.resize(self.fw.reshape(self.h, self.w).astype(np.float32), (self.W, self.H), interpolation=cv2.INTER_LINEAR)
        at = np.clip(np.log(m / lo) / np.log(steps[1] / lo), 0, n - 1)
        out = np.zeros_like(img)
        for i, s in enumerate(steps):
            out += np.maximum(1 - np.abs(at - i), 0) * cv2.GaussianBlur(img, (0, 0), k * s)
        return out

    def again(self, left, st, psf):
        """Measure once more with the neighbours gone: in a crowd the first look mixes stars. left: no stars in it."""
        r = 12
        gy, gx = (v.ravel() for v in np.mgrid[-r:r + 1, -r:r + 1])
        tile = (st.y * self.h // self.H) * self.w + st.x * self.w // self.W
        ok = (st.snr > 15) & (st.y > r) & (st.x > r) & (st.y < self.H - r - 1) & (st.x < self.W - r - 1)
        got = {}
        for n in range(self.h * self.w):
            i = np.nonzero(ok & (tile == n))[0]
            if len(i) < 12:
                continue
            i = i[np.argsort(-st.snr[i])][:200]
            own = st.amp[i][:, None] * psf(st.rho(gy, gx, i), psf.cls(st.snr[i]), 3)
            v = (left[st.y[i][:, None] + gy, st.x[i][:, None] + gx] + own).mean(2)
            v = v - np.median(v[:, np.hypot(gy, gx) > r - 2], axis=1, keepdims=True)
            v = np.median(v / st.amp[i].mean(1)[:, None], axis=0)
            top = v[np.hypot(gy, gx) < 1.5].max()
            w = np.maximum(v - .2 * top, 0) * (np.hypot(gy, gx) < 2.5 * self.fw[n])
            c = np.array([(w * gy).sum(), (w * gx).sum()]) / w.sum()
            e = np.stack([gy - c[0], gx - c[1]])
            C = (w * e) @ e.T / w.sum()
            a = cv2.resize(v.reshape(2 * r + 1, -1), None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
            got[n] = C, 2 * np.sqrt((a > .5 * top).sum() / 16 / np.pi)
        if not got:
            return
        ratio = np.median([got[n][1] / self.fw[n] for n in got])
        for n, (C, fw) in got.items():
            w, V = np.linalg.eigh(C)
            ax = np.sqrt(np.maximum(w, 1e-3))
            self.M[n] = V @ np.diag(np.clip(ax / np.sqrt(ax.prod()), .55, 1.8)) @ V.T
            self.fw[n] = np.clip(fw / ratio, .6 * self.fwhm, 3 * self.fwhm)

    def at(self, y, x):
        n = min(y * self.h // self.H, self.h - 1) * self.w + min(x * self.w // self.W, self.w - 1)
        return self.fw[n], self.M[n]


def _cross(p, level):
    """Radius where a falling profile first goes under level."""
    i = np.nonzero(p < level)[0]
    if not len(i):
        return float(len(p))
    i = i[0]
    return 0.0 if i == 0 else i - 1 + (p[i - 1] - level) / max(p[i - 1] - p[i], 1e-12)


def find_stars(L, bg, sig, shape, k=5.0, sat=None, bright=False, rgb=None, cores=None, soft=0.0):
    """-> list of (y, x, mask radius, r50, snr, saturated) for peaks shaped like stars.
    bright: only stars far above the grain, followed out into their halo, in each colour of rgb (lenses often
    spread blue wider than the rest).
    soft: blur (px) used first, which lifts faint stars out of the grain.
    cores: list; small galaxies found on the way are added to it as (y, x, radius) and left alone."""
    d = L - bg
    if soft:
        d = cv2.GaussianBlur(d, (0, 0), soft)
        sig = np.maximum(grain(d), sig * 0.5)
    core = d if soft else cv2.GaussianBlur(d, (0, 0), 0.7)
    ys, xs = np.nonzero((core == cv2.dilate(core, np.ones((3, 3), np.uint8))) & (core > (100 if bright else k * 0.6) * sig))
    order = np.argsort(-core[ys, xs])
    out, seen = [], np.zeros(L.shape, bool)
    P = 160
    dp = np.pad(d, P, mode='reflect')
    chans = []
    if bright and rgb is not None:
        for c in range(3):
            e = rgb[..., c] - local_sky(rgb[..., c], 90)
            chans.append((np.pad(e, P, mode='reflect'), grain(e)))
    for i in order:
        y, x = int(ys[i]), int(xs[i])
        if seen[y, x]:
            continue
        s = sig[y, x]
        fw, M = shape.at(y, x)
        fw = np.hypot(fw, 2.355 * soft)
        full = sat is not None and L[max(0, y - 1):y + 2, max(0, x - 1):x + 2].max() > sat
        R = int(np.clip(np.ceil(4 * fw), 7, 20)) if not bright else 80 if full or core[y, x] > 3000 * s else 40
        p = _profile(dp, y + P, x + P, R, M=M)
        low = 0.0
        if not bright:                         # what the star stands on: the lowest ring near it, nebula included
            low = max(p[int(np.ceil(1.2 * fw)):].min(), -s)
            p = p - low
        peak = p[0]
        if peak < k * s:
            continue
        if not bright and p[min(R - 1, int(np.ceil(1.7 * fw)))] - p[min(R - 1, int(np.ceil(3.2 * fw)))] > 0.25 * peak:
            continue                           # still falling well outside a star's edge: the cusp of a galaxy or knot
        r50, r20 = _cross(p, .5 * peak), _cross(p, .2 * peak)
        if bright and not full and r50 > 0.95 * fw + 0.4 and r20 < 1.5 * r50:
            full = True                        # wide with a steep edge: burnt out too, only lower than the brightest (stacks, colours)
        # far above the grain and this narrow it is a star whatever the finer tests say: two in one, or a little out of round
        sure = bright and not full and peak > 300 * s and r20 < 2.2 * fw + .3
        # a star falls off fast: 20 % radius within about 1.8x the 50 % radius. Galaxy cores and nebula knots do not
        if full:
            # burnt out: the flat top says nothing, the edge does. A star's edge stays as sharp as its small sisters'
            if r20 - r50 > 1.0 * fw + 0.3 or r50 > 8 * fw or _high_side(dp, y + P, x + P, 1.6 * r50 + 1.5, M=M) > 0.35 * peak:
                continue
        elif not sure and (r50 > 0.95 * fw + (0.4 if bright else 0) or r20 > 1.8 * max(r50, 0.45 * fw) + 0.5):
            if bright and cores is not None and r20 > 3 * fw and peak > 100 * s and (
                    _high_side(dp, y + P, x + P, 1.5 * r50) < 1.7 * _high_side(dp, y + P, x + P, 1.5 * r50, 25)):
                cores.append((y, x, 2 * r50))  # heart of a large galaxy: later passes must not nibble at it
            continue
        elif not sure and _high_side(dp, y + P, x + P, max(1.3 * fw, r20) + 0.8 if bright else max(1.3 * fw, r20 + 0.5), M=M) - low > 0.5 * peak:
            continue
        floor = max(0.7 * s, 0.002 * peak) if bright else max(0.7 * s, 0.02 * peak)
        end = np.nonzero(p < floor)[0]
        r = float(end[0]) if len(end) else float(len(p))
        rise = np.nonzero(np.diff(p[2:]) > 0.7 * s)[0]        # a neighbour starts
        if len(rise):
            r = min(r, max(rise[0] + 2.0, r20 + 0.5))
        r = max(r + 0.5, 1.5 * r50 + 0.7)
        if soft:
            r = min(r, 1.1 * fw + 0.5)
        if not full:
            r = min(r, max(6 * fw, 2.5 * _cross(p, .05 * peak)))
        for e, es in chans:                    # out to where this colour stops falling or meets its own sky
            q = _profile(e, y + P, x + P, R, M=M)
            q = q - min(np.median(q[-R // 4:]), 0.02 * q[0])
            step = np.convolve(q, np.ones(3) / 3, 'same')
            up = np.r_[np.diff(step), 0] > 0
            stop = np.nonzero((step < 0.5 * es[y, x]) | (up & np.r_[up[1:], True]))[0]     # one ring up is a neighbour
            stop = stop[stop > r50 + 1]
            r = max(r, min(float(stop[0]) if len(stop) else R, 9 * fw if not full else 12 * fw + 2 * r50) + 1)
        out.append((y, x, r, r50, peak / s, full))
        ri = int(max(1, r50 if not full else r20))
        seen[max(0, y - ri):y + ri + 1, max(0, x - ri):x + ri + 1] = True
    if bright:                        # a small galaxy is as sharp as a star at its heart but has wide smooth wings
        w5 = []
        for y, x, *_ in out:
            p = _profile(dp, y + P, x + P, 40, q=12, M=shape.at(y, x)[1])
            w5.append(_cross(p, .05 * p[0]))
        lim = 1.5 * float(np.median(w5)) + 0.5 if len(out) >= 12 else 1e9
        spots = np.array([s[:2] for s in out]).reshape(-1, 2)
        light = np.array([s[4] for s in out])

        def beside(s):                         # a ghost or a spike in the glow of a far brighter star is no galaxy
            return ((np.hypot(spots[:, 0] - s[0], spots[:, 1] - s[1]) < 60) & (light > 5 * s[4])).any()

        def wings(s, w):                       # wide against the stars of that place, and against its own heart
            return w > 2 * shape.at(s[0], s[1])[0] and w > 3.9 * s[3]
        gal = [w > lim and not s[5] and s[4] > 300 and wings(s, w) and not beside(s)   # and even all round: a star in a nebula is not
               and _high_side(dp, s[0] + P, s[1] + P, w) < 1.7 * _high_side(dp, s[0] + P, s[1] + P, w, 25)
               for s, w in zip(out, w5)]

        def crowd(y, x, r):                    # a tight star cluster, not a galaxy: several sharp points in it
            return (np.hypot(spots[:, 0] - y, spots[:, 1] - x) < r).sum() >= 4
        gal = [g and not crowd(s[0], s[1], 2 * w) for s, w, g in zip(out, w5, gal)]
        if cores is not None:
            cores[:] = [c for c in cores if not crowd(*c)]
            cores += [(s[0], s[1], 2 * w) for s, w, g in zip(out, w5, gal) if g]
        out = [s for s, g in zip(out, gal) if not g]
    if bright and len(out) >= 12:              # every star has the same shape, so size follows brightness; one far
        a = np.array([(np.log(q[4]), np.log(q[2])) for q in out])           # wider than its equals sits on a slope
        slope = np.clip(np.polyfit(a[:, 0], a[:, 1], 1)[0], 0.05, 0.5)
        mid = np.median(a[:, 1] - slope * a[:, 0])
        out = [(y, x, min(r, (2.2 if f else 1.4) * float(np.exp(mid + slope * np.log(snr)))), r50, snr, f)
               for y, x, r, r50, snr, f in out]
    return out


def local_sky(L, box):
    """Median surface over about box px."""
    f = max(1, int(round(box / 9)))
    H, W = L.shape
    s = L[:H // f * f, :W // f * f].reshape(H // f, f, W // f, f).transpose(0, 2, 1, 3).reshape(H // f, W // f, f * f)
    s = np.median(s, axis=2).astype(np.float32)
    s = cv2.medianBlur(cv2.medianBlur(s, 5), 5)
    return cv2.GaussianBlur(cv2.resize(s, (W, H), interpolation=cv2.INTER_LINEAR), (0, 0), f)


def grain(d, tile=40):
    """How rough the picture is here: grain and nebula texture together, so texture is not taken for stars."""
    H, W = d.shape
    h, w = max(3, H // tile), max(3, W // tile)
    t = np.array([[_sigma(d[j * H // h:(j + 1) * H // h:2, i * W // w:(i + 1) * W // w:2]) for i in range(w)]
                  for j in range(h)], np.float32)
    return cv2.resize(cv2.medianBlur(t, 3), (W, H), interpolation=cv2.INTER_LINEAR) + 1e-9


RHO = np.arange(0, 6.01, .1)                    # radius in star widths, where the star shape is tabulated


class Psf:
    """How starlight falls off with radius (in star widths, along the local oval), per colour and brightness class,
    learned from the picture's own stars. err: how far single stars stray from it."""
    EDGES = np.array([60., 250.])

    def __init__(self):
        g = (1 + (2 * RHO) ** 2 * (2 ** (1 / 3.) - 1)) ** -3.
        self.p = np.repeat(np.repeat(g[None, None], 3, 0), 3, 1)
        self.err = 0.1 * self.p[:, 0]
        self.table = None

    def cls(self, snr):
        return np.searchsorted(self.EDGES, snr)

    def learn(self, rho, val, noise, cls):
        """rho n x k, val n x k x 3 (star divided by its brightness), noise n (grain / brightness), cls n"""
        self.table = None
        g = self.p[0].copy()
        for c in (0, 1, 2):
            i = cls == c
            if i.sum() < 25:
                if c:
                    self.p[c], self.err[c] = self.p[c - 1], self.err[c - 1]
                continue
            b = np.rint(rho[i] / .1).astype(int).ravel()
            v = val[i].reshape(-1, 3)
            o = np.argsort(b, kind='stable')
            b, v = b[o], v[o]
            cut = np.searchsorted(b, np.arange(len(RHO) + 1))
            q, e = np.full((3, len(RHO)), np.nan), np.full(len(RHO), np.nan)
            for n in range(len(RHO)):
                w = v[cut[n]:cut[n + 1]]
                if len(w) >= 12:
                    q[:, n] = np.median(w, 0)
                    e[n] = 1.4826 * np.median(np.abs(w.mean(1) - q[:, n].mean()))
            ok = np.isfinite(e)
            if ok.sum() < 10:
                continue
            k = np.array([.25, .5, .25])
            for ch in range(3):
                s = np.interp(RHO, RHO[ok], q[ch][ok], right=0)
                s = np.convolve(np.pad(s, 1, mode='edge'), k, 'valid')
                g[ch] = np.maximum(np.minimum.accumulate(s), 0)
            top = g[:, 0].mean()
            if not top > .05:                  # it should be near 1: these were leftovers of brighter stars, dark in the middle
                continue
            self.p[c] = g / top
            e = np.convolve(np.pad(np.interp(RHO, RHO[ok], e[ok], right=0), 1, mode='edge'), k, 'valid')
            e = np.sqrt(np.maximum(e ** 2 - np.median(noise[i]) ** 2, 0)) / top
            self.err[c] = np.maximum.accumulate(e[::-1])[::-1]             # a trusted heart inside an untrusted ring: no

    def __call__(self, rho, cls, ch=None):
        """-> n x k (mean colour) or n x k x 3"""
        if self.table is None:                 # ten steps between the nodes, then simply look up
            at = np.arange((len(RHO) - 1) * 10 + 1) / 10
            v = np.stack([[np.interp(at, np.arange(len(RHO)), q) for q in c] for c in self.p]).astype(np.float32)
            self.table = v.mean(1).ravel(), v.transpose(0, 2, 1).reshape(-1, 3).copy()
        n = (len(RHO) - 1) * 10 + 1
        i = np.minimum(rho * 100 + .5, n - 1).astype(np.int32) + (np.asarray(cls, np.int32) * n)[:, None]
        return self.table[0].take(i) if ch is None else self.table[1].take(i, axis=0)

    def reach(self, c):
        """How far out, in star widths, the light of stars of class c can still be told from the grain."""
        snr = (*self.EDGES, 1e9)[c]
        i = np.nonzero(self.p[c].mean(0) * snr > .1)[0]
        return float(np.clip(RHO[i[-1]] + .1 if len(i) else 1.5, 1.5, 4))


class Stars:
    """Stars as places with sub-pixel centres and local shape."""

    def __init__(self, y, x, shape):
        self.y, self.x = np.asarray(y, int), np.asarray(x, int)
        self.place(shape)
        z = np.zeros(len(self.y), np.float32)
        self.dy, self.dx, self.snr, self.amp = z.copy(), z.copy(), z.copy(), np.zeros((len(z), 3), np.float32)

    def place(self, shape):
        fy = np.clip((self.y + .5) / shape.H * shape.h - .5, 0, shape.h - 1)     # between tile centres: in between
        fx = np.clip((self.x + .5) / shape.W * shape.w - .5, 0, shape.w - 1)
        j, i = np.minimum(fy.astype(int), max(shape.h - 2, 0)), np.minimum(fx.astype(int), max(shape.w - 2, 0))
        fw, M = 0., 0.
        for dj in (0, 1):
            for di in (0, 1):
                n = np.minimum(j + dj, shape.h - 1) * shape.w + np.minimum(i + di, shape.w - 1)
                k = np.abs(1 - dj - (fy - j)) * np.abs(1 - di - (fx - i))
                fw, M = fw + k * shape.fw[n], M + k[:, None, None] * shape.M[n]
        self.fw, self.inv = np.asarray(fw, np.float32), np.linalg.inv(M).astype(np.float32)

    def __len__(self):
        return len(self.y)

    def take(self, i):
        for k, v in vars(self).items():
            setattr(self, k, v[i])
        return self

    def join(self, o):
        for k, v in vars(self).items():
            setattr(self, k, np.concatenate([v, getattr(o, k)]))
        return self

    def rho(self, gy, gx, i=slice(None), slope=False):
        """Radius in star widths; slope: also how it changes as the star's centre moves down and right."""
        u, v = gy.astype(np.float32) - self.dy[i][:, None], gx.astype(np.float32) - self.dx[i][:, None]
        m = self.inv[i] / self.fw[i][:, None, None]
        a, b = m[:, 0, :1] * u + m[:, 0, 1:] * v, m[:, 1, :1] * u + m[:, 1, 1:] * v
        r = np.sqrt(a * a + b * b)
        if not slope:
            return r
        n = np.maximum(r, .05)
        return r, -(a * m[:, 0, :1] + b * m[:, 1, :1]) / n, -(a * m[:, 0, 1:] + b * m[:, 1, 1:]) / n


def _disc(r):
    g = np.mgrid[-r:r + 1, -r:r + 1].reshape(2, -1)
    g = g[:, np.hypot(*g) <= r + .5]
    return g[0], g[1]


WORKERS = max(1, min(8, (os.cpu_count() or 2) // 2))


def _solve(X, W, Y):
    """Weighted least squares for many small problems: X n x k x p, W n x k, Y n x k x c -> n x p x c"""
    XW = X * W[..., None]
    A = np.einsum('nkp,nkq->npq', XW, X)
    A += (1e-6 * np.trace(A, axis1=1, axis2=2) / A.shape[1])[:, None, None] * np.eye(A.shape[1], dtype=A.dtype)
    return np.linalg.solve(A.astype(np.float64), np.einsum('nkp,nkc->npc', XW, Y).astype(np.float64)).astype(np.float32)


def fit(cur, st, psf, own=False, judge=False, move=True, step=700):
    """Brightness, centre and local sky slope of every star. own: st is already subtracted from cur, so each star is
    put back alone first. judge: -> how badly the star shape explains the place next to a blob 1.7 x as wide
    (over 1: rather a blob, as nebula knots are, or two stars in one)."""
    H, W = cur.shape[:2]
    odd = np.zeros(len(st), np.float32)
    order = np.argsort(st.fw)
    def part(a):
        i = order[a:a + step]
        gy, gx = _disc(int(np.ceil(1.7 * st.fw[i].max())))
        yy, xx = np.clip(st.y[i][:, None] + gy, 0, H - 1), np.clip(st.x[i][:, None] + gx, 0, W - 1)
        v = cur[yy, xx]
        cls = psf.cls(st.snr[i])
        if own:
            v = v + st.amp[i][:, None] * psf(st.rho(gy, gx, i), cls, 3)
        L = v.mean(2, keepdims=True)
        s = st.fw[i][:, None]
        one, py, px = np.ones_like(v[..., 0]), (gy / s).astype(np.float32), (gx / s).astype(np.float32)
        if move:
            for _ in range(1 if own else 3):   # stars seen before are nearly in place
                r, ry, rx = st.rho(gy, gx, i, slope=True)
                w = np.exp(-(r / 1.1) ** 2)
                f = psf(r, cls)
                g = (psf(r + .1, cls) - psf(np.abs(r - .1), cls)) / .2
                fy, fx = g * ry, g * rx
                c = _solve(np.stack([f, fy, fx, one, py, px], -1), w, L)[..., 0]
                A = np.maximum(c[:, 0], 1e-9)
                st.dy[i] = np.clip(st.dy[i] + np.clip(c[:, 1] / A, -.3, .3), -.9, .9)
                st.dx[i] = np.clip(st.dx[i] + np.clip(c[:, 2] / A, -.3, .3), -.9, .9)
        r = st.rho(gy, gx, i)
        w = np.exp(-(r / 1.1) ** 2)
        P = psf(r, cls, 3)
        for ch in range(3):
            st.amp[i, ch] = _solve(np.stack([P[..., ch], one, py, px], -1), w, v[..., ch:ch + 1])[:, 0, 0]
        if judge:
            left = []
            for k in (1., 1.7):
                X = np.stack([psf(r / k, cls), one, py, px], -1)
                c = _solve(X, w, L)
                left.append((w * (L - X @ c)[..., 0] ** 2).sum(1))
            odd[i] = left[0] / np.maximum(left[1], 1e-20)
    for a in range(0, len(st), step):
        part(a)
    return odd


def light(st, psf, H, W, i=None):
    """The picture of these stars alone."""
    out = np.zeros((H * W, 3), np.float32)
    i = np.arange(len(st)) if i is None else i
    cls = psf.cls(st.snr)
    far = np.array([psf.reach(c) for c in range(3)])[cls] * st.fw
    i = i[np.argsort(st.y[i] // 300 * 1000 + far[i])]
    def part(a):
        j = i[a:a + 700]
        gy, gx = _disc(int(np.ceil(far[j].max())))
        yy, xx = st.y[j][:, None] + gy, st.x[j][:, None] + gx
        ok = (yy >= 0) & (xx >= 0) & (yy < H) & (xx < W)
        v = st.amp[j][:, None] * psf(st.rho(gy, gx, j), psf.cls(st.snr[j]), 3)
        at = (yy * W + xx)[ok]
        return at, v[ok]
    for at, v in map(part, range(0, len(i), 700)):
        y0, y1 = at.min() // W, at.max() // W + 1
        for c in range(3):
            out[y0 * W:y1 * W, c] += np.bincount(at - y0 * W, v[:, c], (y1 - y0) * W).astype(np.float32)
    return out.reshape(H, W, 3)


def peaks(cur, shape, k):
    """Places that stand out once the picture is weighed with the star's own shape."""
    L = cur.mean(2)
    d = shape.blur(L, .42) - shape.blur(L, .92)
    sig = grain(d)
    y, x = np.nonzero((d == cv2.dilate(d, np.ones((3, 3), np.uint8))) & (d > k * sig))
    return y, x, d[y, x] / sig[y, x]


def on_even(fine, y, x):
    """Which places lie on ground as smooth as most of the block, not on torn edges."""
    return fine[y, x] < 3 * np.percentile(fine[::4, ::4], 25)


def usual(size, i, ground=None):
    """Light in the wider surroundings of a usual star per brightness: galaxies have far more. i: which to ask. ground: on_even();
    the specks beside a wall have none, and with them in it real stars passed for the hearts of galaxies and stayed"""
    if ground is not None and (i & ground).sum() >= 25:
        i = i & ground
    return float(np.median(size[i])) if i.sum() >= 25 else .13


def learn(left, st, psf, fine, even=False):
    """Star shape from the clear, lonely ones; left has all stars taken off. even: not from those on rough ground. Beside a wall that
    drifts through the frame the edges of the frames lie like stairs, specks there pass for stars, and with them in the lesson every
    star seems to stray from the shape: a whole block was filled with the light of the wall (Orion 28/11, 2027-01-01)"""
    H, W = left.shape[:2]
    i = np.nonzero((st.snr > 20) & (st.y > 20) & (st.x > 20) & (st.y < H - 21) & (st.x < W - 21))[0]
    if len(i) < 25:
        return
    if even:
        ok = on_even(fine, st.y[i], st.x[i])
        i = i[ok] if ok.sum() >= 60 else i
    m = np.zeros((H, W), np.float32)
    m[st.y, st.x] = st.amp.mean(1)             # light of neighbours within reach
    near = cv2.blur(m, (9, 9)) * 81
    lone = near[st.y[i], st.x[i]] < 1.1 * st.amp[i].mean(1)
    i = i[lone] if lone.sum() > 60 else i
    i = np.random.default_rng(0).permutation(i)[:3000]
    gy, gx = _disc(int(np.ceil(4 * np.median(st.fw[i]))))
    rho, cls, A = st.rho(gy, gx, i), psf.cls(st.snr[i]), st.amp[i].mean(1)
    v = left[np.clip(st.y[i][:, None] + gy, 0, H - 1), np.clip(st.x[i][:, None] + gx, 0, W - 1)]
    v = v - np.median(v, axis=1, keepdims=True)
    v = v / A[:, None, None] + psf(rho, cls, 3) * (st.amp[i] / A[:, None])[:, None]
    v = v / np.maximum(st.amp[i] / A[:, None], .2)[:, None]                # every star white, its shape is what counts
    psf.learn(rho, v, 1 / st.snr[i], cls)


def hearts(st, psf, H, W):
    """Places where single stars stray from the common shape by more than the grain hides."""
    hole = np.zeros(H * W, bool)
    for c in range(3):
        i = np.nonzero((psf.cls(st.snr) == c) & (st.snr * psf.err[c].max() > .8))[0]
        for a in range(0, len(i), 1500):
            j = i[a:a + 1500]
            gy, gx = _disc(int(np.ceil(3 * st.fw[j].max())))
            yy, xx = st.y[j][:, None] + gy, st.x[j][:, None] + gx
            e = np.interp(st.rho(gy, gx, j), RHO, psf.err[c]) * st.snr[j][:, None]
            ok = (yy >= 0) & (xx >= 0) & (yy < H) & (xx < W) & (e > .8)
            hole[(yy * W + xx)[ok]] = True
    return hole.reshape(H, W)


def _falloff(cur, star, shape, sig):
    """-> (box, radius map, nodes, light above sky per node and colour, scatter per node)"""
    H, W = cur.shape[:2]
    y, x, r, r50, snr, full = star
    s0 = Stars([y], [x], shape)
    R = int(min(max(H, W) // 6, 260, (7 if full and r > 30 else 2.2) * r + 6))
    f = 1 if R < 60 else 2 if R < 130 else 3
    y0, y1, x0, x1 = max(0, y - R), min(H, y + R + 1), max(0, x - R), min(W, x + R + 1)
    box = cur[y0:y1, x0:x1]
    g = np.mgrid[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    far = np.hypot(*g)
    c = far < r50 + 1.5                        # centre of light
    v = box[c].mean(1)
    v = np.maximum(v - .4 * v.max(), 0)
    s0.dy[:], s0.dx[:] = (g[:, c] * v).sum(1) / max(v.sum(), 1e-9)
    m = s0.inv[0]
    out = np.clip(far / (6 * r50 + 6), 0, 1)   # the oval is that of the heart; halos are round
    u, v = g[0] - s0.dy[0], g[1] - s0.dx[0]
    n = np.hypot(m[0, 0] * u + m[0, 1] * v, m[1, 0] * u + m[1, 1] * v) * (1 - out) + np.hypot(u, v) * out
    n = np.minimum(n, R).astype(np.float32)
    nodes = np.unique(np.concatenate([np.arange(0, 12), np.geomspace(12, max(R, 13), 14)]).round(1))
    nodes = nodes[nodes <= R]
    rs, bs = n[::f, ::f].ravel(), box[::f, ::f].reshape(-1, 3)
    o = np.argsort(rs)
    rs, bs = rs[o], bs[o]
    pr, sc = np.zeros((len(nodes), 3)), np.zeros(len(nodes))
    for j, q in enumerate(nodes):
        h = .5 if q < 12 else .12 * q
        a, b = np.searchsorted(rs, (q - h, q + h))
        w = bs[a:b] if b - a >= 3 else bs[max(0, a - 2):b + 2]
        pr[j] = np.sort(w, axis=0)[int(len(w) * (.4 if q > 3 * r50 else .5))]  # neighbours only ever add light
        e = np.sort(np.abs(w.sum(1) / 3 - pr[j].mean()))
        sc[j] = 1.4826 * e[len(e) // 2]
    end, lum = len(nodes) - 1, pr.mean(1)      # the halo ends where it stops falling by more than the grain shows
    for j in range(3, len(nodes)):
        if nodes[j] > max(r, 1.5 * r50) and lum[j - 2] - lum[j] < .15 * sig[y, x]:
            end = j
            break
    p = np.maximum(np.minimum.accumulate(pr[:end + 1] - pr[end], axis=0), 0)
    return box, n, nodes[:end + 1], p, sc[:end + 1], (y0, y1, x0, x1)


def big_stars(cur, stars, shape, sig):
    """Take off bright stars one by one with their own measured fall-off, halo and all, but never more halo than stars
    of that brightness have here (the rest is nebula); -> places of the hearts, too steep to trust the fall-off."""
    hole = np.zeros(cur.shape[:2], bool)
    if not stars:
        return hole
    stars = sorted(stars, key=lambda s: -s[4])
    grid = np.concatenate([np.arange(0, 8, .5), np.geomspace(8, 200, 24)])     # in star widths
    with ThreadPoolExecutor(WORKERS) as pool:  # the common fall-off: plain stars give the heart, burnt out ones the halo
        some = [s for s in stars if s[5]][:80] + [s for s in stars if not s[5]][:200]
        got = list(pool.map(lambda s: _falloff(cur, s, shape, sig)[2:4], some))
    moffat = (1 + (2 * grid) ** 2 * .26) ** -1.6

    def scale(c, common, q=50):                # brightness from the flank, where nothing is burnt out
        i = (c < .5 * c[0]) & (c > .04 * c[0])
        return np.percentile(c[i] / common[i], q) if i.any() else c[0]

    def shared(ch):                            # one colour at a time: lenses spread blue wider
        curves = [np.interp(grid, a / shape.at(s[0], s[1])[0], p[:, ch], right=np.nan) for s, (a, p) in zip(some, got)]
        plain = np.array([c / c[0] for c, s in zip(curves, some) if not s[5] and c[0] > 0]).reshape(-1, len(grid))
        common = moffat.copy()
        if len(plain) >= 8:
            ok = np.isfinite(plain).sum(0) >= 8
            common[ok] = np.nanmedian(plain[:, ok], 0)
            last = np.nonzero(ok & (common > 3e-3))[0][-1]
            common[last + 1:] = common[last] * moffat[last + 1:] / moffat[last]
        for _ in range(3):
            wide = np.array([c / scale(c, common) for c, s in zip(curves, some) if s[5] and c[0] > 0]).reshape(-1, len(grid))
            if len(wide) >= 4:
                ok = (np.isfinite(wide).sum(0) >= 4) & (common < .02)
                common[ok] = np.nanmedian(wide[:, ok], 0)
        return np.maximum(np.minimum.accumulate(common), 1e-9)
    common = [shared(ch) for ch in range(3)]
    for star in stars:
        y, x, r, r50, snr, full = star
        box, n, nodes, p, sc, (y0, y1, x0, x1) = _falloff(cur, star, shape, sig)
        s, lum = sig[y, x], p.mean(1)
        if lum[0] <= 0:
            continue
        q = nodes / shape.at(y, x)[0]
        most = np.stack([scale(np.interp(grid, q, p[:, c], right=0), common[c], 20) * np.interp(q, grid, common[c])
                         for c in range(3)], 1)
        most = (2 if full else 1.2) * (most / np.maximum(p, 1e-12)).max(1)      # one limit for all colours: no tint
        p = np.minimum.accumulate(p * np.where(nodes > 1.5 * r50, np.minimum(1, most), 1)[:, None], axis=0)
        p = np.maximum(p - p[-1], 0)
        for c in range(3):
            box[..., c] -= np.interp(n, nodes, p[:, c], right=0).astype(np.float32)
        lum = p.mean(1)
        bad = np.nonzero((sc > 1.6 * s) & (lum > 3 * s) | (lum > 60 * s))[0]
        rh = nodes[bad[-1]] + .8 if len(bad) else r50
        hole[y0:y1, x0:x1] |= n <= min(max(rh, r50 + .5), r + 1)
    return hole


def calm(left, st, shape, ban):
    """Where stars stand close, many more lie just under the threshold and leave the sky speckled: lower the specks of
    star size that rise above the grain. The grain is measured on the dark side, where no star adds to it."""
    H, W = left.shape[:2]
    crowd = np.zeros((H, W), np.float32)
    np.add.at(crowd, (st.y, st.x), st.fw ** 2)
    crowd = cv2.GaussianBlur(crowd, (0, 0), 12 * shape.fwhm)               # stars per square star width
    crowd = np.clip((crowd - .012) / .02, 0, 1) * (ban == 0)
    if not crowd.any():
        return left
    left = left.copy()
    for _ in range(2):
        for c in range(3):
            d = shape.blur(left[..., c], .42) - shape.blur(left[..., c], .92)
            dark = cv2.GaussianBlur(np.minimum(d, 0) ** 2, (0, 0), 10 * shape.fwhm)
            n = cv2.GaussianBlur((d < 0).astype(np.float32), (0, 0), 10 * shape.fwhm)
            left[..., c] -= 1.8 * crowd * np.maximum(d - CALM * np.sqrt(dark / np.maximum(n, .05)), 0)
    return left


CALM = 1.0


def cusp(l, y, x, fw, sky):
    """How far the light just outside a star's edge stands above that further out, on the darkest side: next to nothing for
    a star, on plain sky or on a slope; a good part of its brightness for the nucleus of a galaxy, which has a glow all round.
    0 where that light goes on far out: a star in a bright nebula. sky: brightness of the empty sky"""
    R = int(10 * fw) + 1
    g = np.mgrid[-R:R + 1, -R:R + 1]
    v = l[np.clip(y + g[0], 0, l.shape[0] - 1), np.clip(x + g[1], 0, l.shape[1] - 1)]
    r = np.hypot(*g) / fw
    edge, far = v[(r > 1.7) & (r < 2.2)], v[(r > 8.5) & (r < 9.5)]
    if np.median(far) - sky > .45 * (np.median(edge) - sky):
        return 0.
    return float(np.percentile(edge, 15) - np.median(v[(r > 3.6) & (r < 4.4)]))


def small_stars(cur, gone0, hole, ban, fine, med, sc, k, nuclei=False, even=False):
    """One block of the picture: find and take off all stars that big_stars left; -> (picture, places to fill, count).
    The star shape is learned here, from this block alone: the corners of a lens draw stars unlike those of the middle.
    gone0: light big_stars took off."""
    H, W = cur.shape[:2]
    hole, ban = hole.copy(), ban.copy()
    L = (cur + gone0).mean(2)
    bg = local_sky(L, 20)
    shape = Shape(L, bg, grain(L - bg), .85 * float(L.max()), lambda s: None)
    psf, st, one = Psf(), Stars([], [], shape), None
    flat = lambda a: np.sinh(pull_push(np.arcsinh((a - med) / sc).astype(np.float32), hole)) * sc + med if hole.any() else a
    for n in range(4):                         # each round sees fainter stars and closer pairs
        left = flat(cur - light(st, psf, H, W))
        y, x, snr = peaks(left, shape, k)
        ok = ~(ban > 0)[y, x] & ~hole[y, x]
        new = Stars(y[ok], x[ok], shape)
        new.snr[:] = snr[ok]
        odd = fit(left, new, psf, judge=True)
        lum = new.amp.mean(1)
        l = left.mean(2)                       # how much the nebula itself waves here
        wide = cv2.GaussianBlur(l, (0, 0), 1.2 * shape.fwhm) - cv2.GaussianBlur(l, (0, 0), 4 * shape.fwhm)
        wave = cv2.GaussianBlur(np.sqrt(np.abs(wide)), (0, 0), 6 * shape.fwhm) ** 2 / .676
        clear = lum / np.maximum(wave[new.y, new.x], 1e-12)
        f = (new.fw / shape.fwhm) ** 2         # wider stars fill the same surroundings more
        size = np.maximum(wide[new.y, new.x], 0) / np.maximum(lum, 1e-12) / (f / (f + 8) - f / (f + 89)) * (1 / 9 - 1 / 90)
        if one is None:
            one = usual(size, (odd < 1) & (new.snr > 8), on_even(fine, new.y, new.x) if even else None)
        good = (odd < np.where(clear > 6, 4, 1)) & (clear > 2) & ((size < 2.5 * one) | (odd < np.where(clear > 10, 1, .7)))   # a tight cluster has light around too
        strong = lum > 100 * fine[new.y, new.x]        # too bright to have been missed before, unless it is no star
        good &= ~strong | (size < 1.8 * one) | (odd < .7)
        for i in np.nonzero(strong & (size > 2.5 * one) & (odd > 1))[0]:
            near = np.hypot(new.y - new.y[i], new.x - new.x[i]) < 8 * new.fw[i]
            if (near & (lum > .1 * lum[i]) & (lum > 25 * fine[new.y, new.x])).sum() >= 4:
                good[i] = True                 # several sharp points together: a star cluster, not a galaxy
                continue
            cv2.circle(ban, (int(new.x[i]), int(new.y[i])), int(4 * new.fw[i]), 1, -1)
        if nuclei and n == 0:                  # the star-like nucleus of a small galaxy: filling it would leave a flat disc
            # also those in doubt now: they would pass for stars in the next round. The brightest are stars with a halo,
            # and where big_stars took one off there is only what it left
            f = lum / fine[new.y, new.x]
            taken = cv2.dilate(((gone0.mean(2) > fine) | hole).astype(np.uint8), np.ones((9, 9), np.uint8))
            for i in np.nonzero((f > 40) & (f < 400) & (size > 2.5 * one) & (odd < 1) & (taken[new.y, new.x] == 0))[0]:
                if cusp(l, new.y[i], new.x[i], new.fw[i], float(np.mean(med))) > .12 * lum[i]:
                    cv2.circle(ban, (int(new.x[i]), int(new.y[i])), int(4 * new.fw[i]), 1, -1)
        good &= ban[new.y, new.x] == 0
        good &= (lum > 1.5 * fine[new.y, new.x]) & (np.hypot(new.dy, new.dx) < 1.2)
        new.snr = lum / fine[new.y, new.x]
        st.join(new.take(np.nonzero(good)[0]))
        for i in range(3):    # close pairs share their light out between them
            left = cur - light(st, psf, H, W)
            if i == 1:
                if n in (0, 1):
                    shape.again(left, st, psf)
                    st.place(shape)
                learn(left, st, psf, fine, even)
                left = cur - light(st, psf, H, W)
            fit(left, st, psf, own=True, move=i == 2)
            st.amp = np.maximum(st.amp, 0)
            st.snr = st.amp.mean(1) / fine[st.y, st.x]
    left = calm(cur - light(st, psf, H, W), st, shape, ban)
    hole |= hearts(st, psf, H, W)
    # second look: where star light was taken and the place still differs from its surroundings, both ways, fill it
    gone = (gone0 + cur - left).mean(2)
    l = flat(left).mean(2)
    d = shape.blur(l, .4) - local_sky(l, 8 * shape.fwhm)
    odd = (np.abs(d) > 3.5 * grain(d)) & (gone > fine) & (np.abs(d) > .02 * gone) & (gone > .5 * np.abs(d))
    d = cv2.GaussianBlur(l, (0, 0), 1.5 * shape.fwhm) - local_sky(l, 25 * shape.fwhm)
    odd |= (d < -3 * grain(d, 80)) & (gone > 2 * fine) & (-d > .02 * gone)                       # pits under halos
    hole |= cv2.dilate(odd.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    return left, hole, len(st)


BLOCK, EDGE = 900, 60


def remove_stars(rgb, k=4.0, log=print, keep=None, progress=lambda pct: None, nuclei=False, even=False):
    """-> (starless, filled places). keep: bool mask of places never touched (the land). nuclei: leave the star-like nucleus
    of a small galaxy where it is (projects made before 2026-12-23 do without). even: see learn() (projects since 2027-01-01)."""
    t0 = time.time()
    rgb = np.asarray(rgb, np.float32)
    H, W = rgb.shape[:2]
    med = np.median(rgb[::4, ::4].reshape(-1, 3), axis=0)
    sc = 3 * max(_sigma(rgb[::4, ::4].mean(2)), 1e-6)
    L = rgb.mean(2)
    sat = 0.85 * float(L.max())
    bg = local_sky(L, 20)
    shape = Shape(L, bg, grain(L - bg), sat, log)
    say = lambda s: log(f'   {s}, {time.time() - t0:.1f} s')
    bg = local_sky(L, 90)
    sig = grain(L - bg)
    cores = []
    big = find_stars(L, bg, sig, shape, 5.0, sat, bright=True, rgb=rgb, cores=cores)
    ban = np.zeros((H, W), np.uint8)
    for y, x, r in cores:
        cv2.circle(ban, (x, y), int(r), 1, -1)
    if keep is not None:
        ban[keep] = 1
    big = [s for s in big if not ban[s[0], s[1]]]
    say(f'{len(big)} bright stars, {len(cores)} galaxy hearts left alone')
    cur = rgb.copy()
    fine = grain(cv2.GaussianBlur(L, (0, 0), .5) - cv2.GaussianBlur(L, (0, 0), 2 * shape.fwhm))
    hole = big_stars(cur, big, shape, fine)
    say('bright stars taken off')
    progress(15)
    jobs = []
    ny, nx = max(1, round(H / BLOCK)), max(1, round(W / BLOCK))
    for r in range(ny):
        for c in range(nx):
            y0, y1 = max(0, r * H // ny - EDGE), min(H, (r + 1) * H // ny + EDGE)
            x0, x1 = max(0, c * W // nx - EDGE), min(W, (c + 1) * W // nx + EDGE)
            if not (ban[y0:y1, x0:x1] > 0).all():
                jobs.append((y0, y1, x0, x1))

    def run(j):
        s = slice(j[0], j[1]), slice(j[2], j[3])
        return small_stars(cur[s], rgb[s] - cur[s], hole[s], ban[s], fine[s], med, sc, k, nuclei, even)
    left, weight, more, count = np.zeros_like(cur), np.zeros((H, W), np.float32), np.zeros((H, W), np.float32), 0
    finished = 0
    with ThreadPoolExecutor(WORKERS) as pool:
        for (y0, y1, x0, x1), (part, fill, n) in zip(jobs, pool.map(run, jobs)):
            # blocks fade into each other over the shared edge
            up = lambda a, b, m: np.clip(np.minimum(np.arange(b - a) + 1 if a else np.full(b - a, m),
                                                    np.arange(b - a)[::-1] + 1 if b < m else np.full(b - a, m)) / (2 * EDGE), 0, 1)
            w = (up(y0, y1, H)[:, None] * up(x0, x1, W)[None]).astype(np.float32)
            left[y0:y1, x0:x1] += part * w[..., None]
            more[y0:y1, x0:x1] += fill * w
            weight[y0:y1, x0:x1] += w
            count += n
            finished += 1
            progress(15 + 75 * finished // len(jobs))
    out = weight < 1e-6
    left = np.where(out[..., None], cur, left / np.maximum(weight, 1e-6)[..., None])
    hole = ((hole | (more > .5 * weight)) & ~out | (hole & out)) & (ban == 0)
    say(f'{count} small stars taken off in {len(jobs)} blocks')
    say(f'{hole.mean() * 100:.1f} % of the picture filled')
    x0 = np.arcsinh((left - med) / sc).astype(np.float32)
    out = np.sinh(add_grain(pull_push(x0, hole), x0, hole)) * sc + med
    out = np.where(hole[..., None], out, left)
    if keep is not None:
        out = np.where(keep[..., None], rgb, out)
    say('done')
    return out.astype(np.float32), hole
