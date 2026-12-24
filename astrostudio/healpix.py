"""Which patch of the sky (HEALPix, nested numbering) a direction falls in: the star catalogue files are sorted that way.
After Gorski et al. 2005."""
import numpy as np


def _spread(v):
    v = v.astype(np.int64)
    for s, m in ((8, 0x00ff00ff), (4, 0x0f0f0f0f), (2, 0x33333333), (1, 0x55555555)):
        v = (v | v << s) & m
    return v


def patch(ra, dec, level):
    """degrees -> patch number"""
    ra, dec = np.broadcast_arrays(np.atleast_1d(np.asarray(ra, float)), np.atleast_1d(np.asarray(dec, float)))
    n = 1 << level
    z, tt = np.sin(np.radians(dec)), (ra % 360) / 90.
    za = np.abs(z)
    a, b = n * (.5 + tt), n * z * .75                      # the belt around the equator
    jp, jm = np.floor(a - b).astype(np.int64), np.floor(a + b).astype(np.int64)
    fp, fm = jp // n, jm // n
    face = np.where(fp == fm, fp % 4 + 4, np.where(fp < fm, fp % 4, fm % 4 + 8))
    x, y = jm % n, n - jp % n - 1
    nt = np.minimum(tt.astype(np.int64), 3)                # the caps around the poles
    tp, q = tt - nt, n * np.sqrt(np.maximum(3 * (1 - za), 0))
    cp, cm = np.minimum((tp * q).astype(np.int64), n - 1), np.minimum(((1 - tp) * q).astype(np.int64), n - 1)
    cap = za > 2 / 3
    face = np.where(cap, np.where(z >= 0, nt, nt + 8), face)
    x = np.where(cap, np.where(z >= 0, n - cm - 1, cp), x)
    y = np.where(cap, np.where(z >= 0, n - cp - 1, cm), y)
    return face * n * n + _spread(x) + 2 * _spread(y)


def around(ra, dec, radius, level=8):
    """numbers of the patches that a circle on the sky touches, degrees"""
    step = np.linspace(-radius, radius, max(3, int(np.ceil(2 * radius / (20 / (1 << level))))))
    dd, rr = (g.ravel() for g in np.meshgrid(dec + step, step))
    ok = np.abs(dd) <= 90
    dd, rr = dd[ok], rr[ok]
    return np.unique(patch(ra + rr / np.maximum(np.cos(np.radians(dd)), .01), dd, level))


def gaia(catalogue, ra, dec, radius):
    """The stars of the plate solver's catalogue within radius degrees, brightest first: records, ra, dec, magnitude"""
    from .blindsolve import HEAD, NPIX, REC
    end = np.memmap(catalogue, '<u4', 'r', offset=HEAD, shape=(NPIX,))
    stars = np.memmap(catalogue, REC, 'r', offset=HEAD + 4 * NPIX)
    s = np.concatenate([np.array(stars[int(end[k - 1]) if k else 0:int(end[k])]) for k in around(ra, dec, radius)])
    s = s[np.argsort(s['mag'], kind='stable')]
    k = 360 / 2 ** 31
    a, d = s['ra'] * k % 360, s['dec'] * k
    near = np.hypot((((a - ra) + 180) % 360 - 180) * np.cos(np.radians(d)), d - dec) < radius
    return s[near], a[near], d[near], s['mag'][near] / 1000
