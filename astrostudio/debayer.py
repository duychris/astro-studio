"""The two colours a sensor did not measure at each pixel, worked out from the ones around it. Bayer sensors: RCD, "ratio corrected
demosaicing" by Luis Sanz Rodriguez (GPL-3), written anew after its description. X-Trans: colour differences against a green picture that
follows the edges. Compiled by numba (see ownstack.py for where it keeps the result)."""
import numpy as np

from . import compiled  # noqa: F401 - sets the folder of numba's cache
from numba import njit

EDGE = 9                       # pixels at the border that are filled in the simple way


@njit(nogil=True, cache=True, fastmath={'contract', 'arcp', 'nsz'})
def _rcd(a, col, out):
    """a: h x w readings >= 0; col: 2 x 2 of 0 1 2; out: 3 x h x w"""
    F = np.float32
    h, w = a.shape
    eps, eps2, half, quart = F(1e-5), F(1e-10), F(.5), F(.25)
    vh, lpf = np.full((h, w), F(.5)), np.zeros((h, w), F)
    pq = np.full((h, w), F(.5))
    for y in range(h):
        for x in range(w):
            out[col[y & 1, x & 1], y, x] = a[y, x]
    # which way the picture runs: along columns or along rows
    hv, hh = np.zeros((3, w), F), np.zeros(w, F)
    for y in range(3, h - 3):
        r = y % 3
        for x in range(w):
            t = (a[y - 3, x] - a[y - 1, x] - a[y + 1, x] + a[y + 3, x]) - F(3) * (a[y - 2, x] + a[y + 2, x]) + F(6) * a[y, x]
            hv[r, x] = t * t
        if y < 5:
            continue
        m = y - 1                                          # hv now holds rows m-1, m, m+1
        for x in range(3, w - 3):
            t = (a[m, x - 3] - a[m, x - 1] - a[m, x + 1] + a[m, x + 3]) - F(3) * (a[m, x - 2] + a[m, x + 2]) + F(6) * a[m, x]
            hh[x] = t * t
        for x in range(4, w - 4):
            v = max(eps2, hv[0, x] + hv[1, x] + hv[2, x])
            u = max(eps2, hh[x - 1] + hh[x] + hh[x + 1])
            vh[m, x] = v / (v + u)
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if col[y & 1, x & 1] != 1:
                lpf[y, x] = a[y, x] + half * (a[y - 1, x] + a[y + 1, x] + a[y, x - 1] + a[y, x + 1]) + \
                    quart * (a[y - 1, x - 1] + a[y - 1, x + 1] + a[y + 1, x - 1] + a[y + 1, x + 1])
    g = out[1]
    for y in range(5, h - 5):                              # green where red or blue was measured
        for x in range(5, w - 5):
            if col[y & 1, x & 1] == 1:
                continue
            c = a[y, x]
            ns, we = abs(a[y - 1, x] - a[y + 1, x]), abs(a[y, x - 1] - a[y, x + 1])
            gn = eps + ns + abs(c - a[y - 2, x]) + abs(a[y - 1, x] - a[y - 3, x]) + abs(a[y - 2, x] - a[y - 4, x])
            gs = eps + ns + abs(c - a[y + 2, x]) + abs(a[y + 1, x] - a[y + 3, x]) + abs(a[y + 2, x] - a[y + 4, x])
            gw = eps + we + abs(c - a[y, x - 2]) + abs(a[y, x - 1] - a[y, x - 3]) + abs(a[y, x - 2] - a[y, x - 4])
            ge = eps + we + abs(c - a[y, x + 2]) + abs(a[y, x + 1] - a[y, x + 3]) + abs(a[y, x + 2] - a[y, x + 4])
            q = lpf[y, x]
            en = a[y - 1, x] * (q + q) / (eps + q + lpf[y - 2, x])
            es = a[y + 1, x] * (q + q) / (eps + q + lpf[y + 2, x])
            ew = a[y, x - 1] * (q + q) / (eps + q + lpf[y, x - 2])
            ee = a[y, x + 1] * (q + q) / (eps + q + lpf[y, x + 2])
            v, u = (gs * en + gn * es) / (gn + gs), (gw * ee + ge * ew) / (ge + gw)
            d0, d1 = vh[y, x], quart * (vh[y - 1, x - 1] + vh[y - 1, x + 1] + vh[y + 1, x - 1] + vh[y + 1, x + 1])
            d = d1 if abs(half - d0) < abs(half - d1) else d0
            g[y, x] = d * u + (F(1) - d) * v
    dp, dq = np.zeros((h, w), F), np.zeros((h, w), F)
    for y in range(3, h - 3):
        for x in range(3, w - 3):
            if col[y & 1, x & 1] != 1:
                t = (a[y - 3, x - 3] - a[y - 1, x - 1] - a[y + 1, x + 1] + a[y + 3, x + 3]) - F(3) * (a[y - 2, x - 2] + a[y + 2, x + 2]) + F(6) * a[y, x]
                dp[y, x] = t * t
                t = (a[y - 3, x + 3] - a[y - 1, x + 1] - a[y + 1, x - 1] + a[y + 3, x - 3]) - F(3) * (a[y - 2, x + 2] + a[y + 2, x - 2]) + F(6) * a[y, x]
                dq[y, x] = t * t
    for y in range(4, h - 4):
        for x in range(4, w - 4):
            if col[y & 1, x & 1] != 1:
                p = max(eps2, dp[y - 1, x - 1] + dp[y, x] + dp[y + 1, x + 1])
                q = max(eps2, dq[y - 1, x + 1] + dq[y, x] + dq[y + 1, x - 1])
                pq[y, x] = p / (p + q)
    for y in range(7, h - 7):                              # red where blue was measured, and the other way round
        for x in range(7, w - 7):
            k = col[y & 1, x & 1]
            if k == 1:
                continue
            o = out[2 - k]
            d0, d1 = pq[y, x], quart * (pq[y - 1, x - 1] + pq[y - 1, x + 1] + pq[y + 1, x - 1] + pq[y + 1, x + 1])
            d = d1 if abs(half - d0) < abs(half - d1) else d0
            m, n = abs(o[y - 1, x - 1] - o[y + 1, x + 1]), abs(o[y - 1, x + 1] - o[y + 1, x - 1])
            g1 = eps + m + abs(o[y - 1, x - 1] - o[y - 3, x - 3]) + abs(g[y, x] - g[y - 2, x - 2])
            g2 = eps + n + abs(o[y - 1, x + 1] - o[y - 3, x + 3]) + abs(g[y, x] - g[y - 2, x + 2])
            g3 = eps + n + abs(o[y + 1, x - 1] - o[y + 3, x - 3]) + abs(g[y, x] - g[y + 2, x - 2])
            g4 = eps + m + abs(o[y + 1, x + 1] - o[y + 3, x + 3]) + abs(g[y, x] - g[y + 2, x + 2])
            e1, e2 = o[y - 1, x - 1] - g[y - 1, x - 1], o[y - 1, x + 1] - g[y - 1, x + 1]
            e3, e4 = o[y + 1, x - 1] - g[y + 1, x - 1], o[y + 1, x + 1] - g[y + 1, x + 1]
            p, q = (g1 * e4 + g4 * e1) / (g1 + g4), (g2 * e3 + g3 * e2) / (g2 + g3)
            o[y, x] = g[y, x] + (F(1) - d) * p + d * q
    for y in range(EDGE, h - EDGE):                        # red and blue where green was measured
        for x in range(EDGE, w - EDGE):
            if col[y & 1, x & 1] != 1:
                continue
            d0, d1 = vh[y, x], quart * (vh[y - 1, x - 1] + vh[y - 1, x + 1] + vh[y + 1, x - 1] + vh[y + 1, x + 1])
            d = d1 if abs(half - d0) < abs(half - d1) else d0
            c = g[y, x]
            n1, s1 = eps + abs(c - g[y - 2, x]), eps + abs(c - g[y + 2, x])
            w1, e1 = eps + abs(c - g[y, x - 2]), eps + abs(c - g[y, x + 2])
            for k in (0, 2):
                o = out[k]
                ns, we = abs(o[y - 1, x] - o[y + 1, x]), abs(o[y, x - 1] - o[y, x + 1])
                gn, gs = n1 + ns + abs(o[y - 1, x] - o[y - 3, x]), s1 + ns + abs(o[y + 1, x] - o[y + 3, x])
                gw, ge = w1 + we + abs(o[y, x - 1] - o[y, x - 3]), e1 + we + abs(o[y, x + 1] - o[y, x + 3])
                en, es = o[y - 1, x] - g[y - 1, x], o[y + 1, x] - g[y + 1, x]
                ew, ee = o[y, x - 1] - g[y, x - 1], o[y, x + 1] - g[y, x + 1]
                v, u = (gn * es + gs * en) / (gn + gs), (ge * ew + gw * ee) / (ge + gw)
                o[y, x] = c + d * u + (F(1) - d) * v


@njit(nogil=True, cache=True)
def _border(a, col, n, out, edge):
    """means of the same colour among the nearest points, in a frame `edge` wide; col: n x n"""
    h, w = a.shape
    for y in range(h):
        x = 0
        while x < w:
            if edge <= y < h - edge and x == edge:
                x = w - edge
            for c in range(3):
                if col[y % n, x % n] == c:
                    out[c, y, x] = a[y, x]
                    continue
                s, k = 0., 0
                for r in (1, 2):
                    for j in range(max(0, y - r), min(h, y + r + 1)):
                        for i in range(max(0, x - r), min(w, x + r + 1)):
                            if col[j % n, i % n] == c:
                                s += a[j, i]
                                k += 1
                    if k:
                        break
                out[c, y, x] = s / max(k, 1)
            x += 1


@njit(nogil=True, cache=True, fastmath={'contract', 'arcp', 'nsz'})
def _xtrans(a, col, out):
    """green first, from the greens near by, those across an edge counting for less; then the differences to it"""
    F = np.float32
    h, w = a.shape
    g = out[1]
    for y in range(h):
        for x in range(w):
            if col[y % 6, x % 6] == 1:
                g[y, x] = a[y, x]
    for y in range(3, h - 3):
        for x in range(3, w - 3):
            if col[y % 6, x % 6] == 1:
                continue
            top, low, s, k = F(0), F(0), F(0), 0
            for d in range(4):                             # along the row, the column and both diagonals: the flattest way wins
                dy, dx = (0, 1, 1, 1)[d], (1, 0, 1, -1)[d]
                v, u, n1, n2, r1, r2 = F(0), F(0), 0, 0, 0, 0
                for r in range(1, 4):
                    if not n1 and col[(y + r * dy) % 6, (x + r * dx) % 6] == 1:
                        v, n1, r1 = a[y + r * dy, x + r * dx], 1, r
                    if not n2 and col[(y - r * dy) % 6, (x - r * dx) % 6] == 1:
                        u, n2, r2 = a[y - r * dy, x - r * dx], 1, r
                if not (n1 and n2):
                    continue
                m = (v * r2 + u * r1) / (r1 + r2)
                far = F((r1 + r2) * (1 if d < 2 else 1.4142))
                q = F(1) / (F(1e-4) + abs(v - u) / (F(1e-3) + v + u)) / far
                q *= q
                top += q * m
                low += q
                s += m
                k += 1
            g[y, x] = top / low if low > 0 else s / max(k, 1)
    for c in (0, 2):
        o = out[c]
        for y in range(3, h - 3):
            for x in range(3, w - 3):
                if col[y % 6, x % 6] == c:
                    o[y, x] = a[y, x]
                    continue
                top, low = F(0), F(0)
                for j in range(-3, 4):
                    for i in range(-3, 4):
                        if col[(y + j) % 6, (x + i) % 6] == c:
                            r = j * j + i * i
                            q = F(1) / (r * r) / (F(1e-3) + abs(g[y + j, x + i] - g[y, x]) / (F(1e-3) + g[y + j, x + i] + g[y, x]))
                            top += q * (a[y + j, x + i] - g[y + j, x + i])
                            low += q
                o[y, x] = max(F(0), g[y, x] + top / low) if low > 0 else g[y, x]


def debayer(a, colour):
    """a: h x w readings, any scale; colour: the n x n block of 0 1 2 at its first corner -> 3 x h x w, float32, same scale. Readings
    below 0 are taken as 0"""
    a = np.maximum(np.ascontiguousarray(a, np.float32), 0)
    k = np.float32(65535 if a[::16, ::16].max() > 2 else 1)          # the small numbers inside are meant for 0..1
    a = a / k
    col = np.ascontiguousarray(colour, np.int64)
    out = np.zeros((3, *a.shape), np.float32)
    if len(col) == 2:
        _rcd(a, col, out)
    else:
        _xtrans(a, col, out)
    _border(a, col, len(col), out, min(EDGE if len(col) == 2 else 3, min(a.shape) // 2))
    np.maximum(out, 0, out=out)
    return out * k if k != 1 else out
