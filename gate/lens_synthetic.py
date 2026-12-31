"""Check of astrostudio/lens.py and of the halos in detail.sharpen on made-up stars, where the answer is known. About 20 s.

    python -s gate/lens_synthetic.py"""
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from astrostudio import detail, lens, milkyway, starless  # noqa: E402
from astrostudio.widesolve import vec2pix  # noqa: E402

W, H, F = 1500, 1000, 620.                 # a very wide lens, 100 degrees across


def put(img, xy, flux, s=1.1):
    """stars as small round spots, in place"""
    a = np.arange(-6, 7)
    for (x, y), f in zip(xy, flux):
        i, j = int(round(x)), int(round(y))
        if 7 <= i < img.shape[1] - 7 and 7 <= j < img.shape[0] - 7:
            img[j - 6:j + 7, i - 6:i + 7] += f * np.exp(-((a + i - x) ** 2 + (a + j - y)[:, None] ** 2) / (2 * s * s))
    return img


def frames(n=21, step=.24, seed=3):
    """Sky turning `step` degrees between frames behind a lens that bends (k1), above still lamps; one hot pixel cluster"""
    rng = np.random.default_rng(seed)
    v = rng.normal(size=(9000, 3))
    v = v[v[:, 2] > .4 * np.linalg.norm(v, axis=1)]
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    flux = .02 + .3 * rng.pareto(2.2, len(v)).clip(0, 3)
    axis = np.array([.5, .7, .5]) / np.linalg.norm([.5, .7, .5])
    lamps = np.c_[rng.uniform(20, W - 20, 60), rng.uniform(20, .22 * H, 60)]           # rows bottom-up: land first
    hot = np.c_[rng.uniform(100, W - 100, 12), rng.uniform(.4 * H, H - 100, 12)].round()
    out, where = [], []
    for k in range(n):
        q = v @ Rotation.from_rotvec(np.radians(step) * (k - n // 2) * axis).as_matrix().T
        q = np.where(q[:, 2:] > .25, q, np.nan)
        p = np.full((len(v), 2), np.nan)
        ok = np.isfinite(q[:, 0])
        p[ok] = vec2pix(q[ok], W, H, F, k1=-.06, k2=.01)
        where.append(p)
        ok &= np.isfinite(p[:, 0]) & (np.nan_to_num(p[:, 1]) > .25 * H)
        L = put(np.full((H, W), .05, np.float32), p[ok], flux[ok])
        put(L, lamps, np.full(60, .6))
        put(L, hot, np.full(12, .25), .6)
        x3 = np.stack([L + rng.normal(0, .002, L.shape) for _ in range(3)])
        out.append((x3.clip(0, 1) * 65535).astype(np.uint16))
    return out, where, hot


def wall():
    """milkyway.lens_shade: a dark wall on one side, its edge smeared by a stack that follows the stars, is no dark corner of the lens"""
    H, W = 800, 1200
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    q = np.hypot(x - W / 2, y - H / 2) / np.hypot(W / 2, H / 2)
    noise = np.random.default_rng(2).normal(1, .03, (H, W))
    edge = np.clip((x - W * (.8 - .1 * y / H)) / (.14 * W), 0, 1)
    dark = 1 - .85 * edge * edge * (3 - 2 * edge)
    fall, sky, m = np.exp(-(.3 * q ** 2 + .25 * q ** 4)), .01 * (1 + 1.5 * (y / H) ** 2), np.ones((H, W), np.float32)
    out = {}
    for name, a in (('wall', sky * fall * dark), ('plain', sky * fall), ('town', sky * fall * (1 + 3 * np.exp(-np.hypot(x / W, (y - H) / H) / .2)))):
        a = (a * noise).astype(np.float32)
        out[name] = [milkyway.lens_shade(a, m, None, k) for k in (False, True)]
    left = [float(abs((g * fall)[4:H // 2, :W // 2] / (g * fall)[H // 2 - 5:H // 2 + 5, W // 2 - 5:W // 2 + 5].mean() - 1).max()) for g in out['wall']]
    return left, all(np.array_equal(*out[k]) for k in ('plain', 'town'))


def follow():
    """-> frames that fit, worst error towards the edges (px), the same for the best flat transform, hot points found, stars lost"""
    F_, where, hot = frames()
    hide = np.zeros((H, W), bool)
    hide[:int(.25 * H)] = True
    n, mid = len(F_), len(F_) // 2
    S = [lens.find_stars(f, hide) for f in F_]
    maps, _ = lens.follow_stars(S[mid], S, list(range(n)), mid, W, H)
    bent, flat = [], []
    for k in (0, n - 1):
        a, b = where[mid], where[k]
        inside = lambda p: (np.nan_to_num(p) > [15, .27 * H]).all(1) & (np.nan_to_num(p) < [W - 15, H - 15]).all(1)  # noqa: E731
        ok = inside(a) & inside(b)
        edge = np.hypot(*(a[ok] - [W / 2, H / 2]).T) > .38 * np.hypot(W, H)
        bent.append(np.percentile(np.hypot(*(maps[k](a[ok]) - b[ok]).T)[edge], 90) if maps[k] else 99)
        M, _ = cv2.findHomography(a[ok], b[ok])
        q = np.c_[a[ok], np.ones(ok.sum())] @ M.T
        flat.append(np.percentile(np.hypot(*(q[:, :2] / q[:, 2:] - b[ok]).T)[edge], 90))
    land = np.mean([f.astype(np.float32) for f in F_], 0)
    found = lens.hot_points(land, maps[0], maps[-1], hide) if maps[0] and maps[-1] else np.zeros((H, W), bool)
    hit = np.mean([found[int(y), int(x)] for x, y in hot])
    return sum(m is not None for m in maps), n, float(max(bent)), float(max(flat)), float(hit), \
        cv2.connectedComponents(found.astype(np.uint8))[0] - 1


def corners(dark=.12, n=9, step=1.2, seed=8):
    """The same sky behind a lens that leaves the corners in the dark: only star lists, no pictures.
    -> worst corner error (px) with a bend for each frame, with one for all, the middle with one for all, still mount left alone"""
    rng = np.random.default_rng(seed)
    v = rng.normal(size=(26000, 3))
    v = v[v[:, 2] > .3 * np.linalg.norm(v, axis=1)]
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    flux = .02 + .3 * rng.pareto(2.2, len(v)).clip(0, 3)
    axis = np.array([.5, .7, .5]) / np.linalg.norm([.5, .7, .5])
    where, few, every = [], [], []
    for k in range(n):
        q = v @ Rotation.from_rotvec(np.radians(step) * (k - n // 2) * axis).as_matrix().T
        p = np.full((len(v), 2), np.nan)
        ok = q[:, 2] > .25
        p[ok] = vec2pix(q[ok], W, H, F, k1=-.09, k2=.02)
        where.append(p)
        i = np.flatnonzero((np.nan_to_num(p, nan=-1) > 5).all(1) & (np.nan_to_num(p, nan=1e6) < [W - 5, H - 5]).all(1))
        r = np.hypot(*(p[i] - [W / 2, H / 2]).T) / (np.hypot(W, H) / 2)
        light = flux[i] * np.where(r > .7, dark, 1)
        o = i[np.argsort(-light)]
        few.append(p[o[:900]] + rng.normal(0, .15, (min(900, len(o)), 2)))
        every.append(p[o] + rng.normal(0, .2, (len(o), 2)))
    mid = n // 2
    maps, _ = lens.follow_stars(few[mid], few, list(range(n)), mid, W, H)
    one = lens.one_lens(every[mid], every, maps, W, H, lambda *_: None)

    def off(ms, lo, hi):
        bad = []
        for k in (0, n - 1):
            a, b = where[mid], where[k]
            ok = (np.nan_to_num(a, nan=-1) > 5).all(1) & (np.nan_to_num(a, nan=1e6) < [W - 5, H - 5]).all(1)
            ok &= (np.nan_to_num(b, nan=-1) > 5).all(1) & (np.nan_to_num(b, nan=1e6) < [W - 5, H - 5]).all(1)
            r = np.hypot(*(a - [W / 2, H / 2]).T) / (np.hypot(W, H) / 2)
            ok &= (np.nan_to_num(r) >= lo) & (np.nan_to_num(r) < hi)
            bad.append(np.percentile(np.hypot(*(ms[k](a[ok]) - b[ok]).T), 95) if ms[k] else 99)
        return float(max(bad))
    still = [lens.Map(np.eye(3), np.zeros((15, 2)), W, H, 4)] * n
    same = lens.one_lens(every[mid], [every[mid]] * n, still, W, H, lambda *_: None)
    return off(maps, .85, 1.1), off(one, .85, 1.1), off(one, 0, .5), all(a is b for a, b in zip(same, still))


def fringes():
    """Red drawn 0.1 % larger, blue 0.05 % smaller -> error of the red centres before and after (px, towards the edges)"""
    rng = np.random.default_rng(5)
    xy = np.c_[rng.uniform(10, W - 10, 2500), rng.uniform(10, H - 10, 2500)]
    fl, mid = .04 + .2 * rng.pareto(2.5, 2500).clip(0, 3), np.array([W / 2, H / 2])
    a = np.dstack([put(np.full((H, W), .03, np.float32), mid + (xy - mid) * k, fl, 1.3) + rng.normal(0, .001, (H, W)) for k in (1.001, 1, .9995)])
    a = a.astype(np.float32)
    b, _ = lens.align_colours(a, log=lambda *_: None)

    def off(p):
        q, r, bl = lens.colour_offsets(p)
        e = np.hypot(*(q - mid).T) > .35 * np.hypot(W, H)
        return max(np.hypot(*np.median((d * np.sign(q - mid))[e], 0)) for d in (r, bl))
    same, f = lens.align_colours(np.dstack([a[..., 1]] * 3) + rng.normal(0, .001, a.shape).astype(np.float32), log=lambda *_: None)
    return float(off(a)), float(off(b)), f is None


def halo():
    """Bright and burnt stars with wide halos in photon noise: grain 8 to 18 px from them after sharpening against before, and
    the hollow in the heart of burnt ones; width of ordinary stars before and after -> (grain ratio, heart / rim, widths)"""
    rng = np.random.default_rng(7)
    n = 900
    L = np.full((n, n), .02, np.float32)
    big = [(150 + 200 * i, 150 + 200 * j) for i in range(4) for j in range(4)]
    small = rng.uniform(10, n - 10, (900, 2))
    small = small[[min(np.hypot(*(p - b)) for b in big) > 32 for p in small]]
    put(L, small, .01 + .04 * rng.pareto(2., len(small)).clip(0, 6), 1.25)
    y, x = np.mgrid[:n, :n]
    for i, (a, b) in enumerate(big):
        L += ((1.5, 5., 15.)[i % 3] * (1 + ((x - a) ** 2 + (y - b) ** 2) / 4.) ** -2.1).astype(np.float32)
    # the camera records the noise of the light and clips; stacking leaves blotchy grain
    g = np.stack([cv2.GaussianBlur(rng.normal(size=(n, n)), (0, 0), .7) for _ in range(3)], 2)
    a = np.clip(L[..., None] + g / g.std() * np.sqrt(6e-7 + 3e-5 * L[..., None]), 0, 1).astype(np.float32)
    quiet = lambda *_: None  # noqa: E731
    dn, s = detail.denoise(a, log=quiet)
    sh = detail.sharpen(dn, s, log=quiet)
    fine = lambda p: p.mean(2) - cv2.GaussianBlur(p.mean(2), (0, 0), 1.5)  # noqa: E731
    f0, f1, grain, heart = fine(dn), fine(sh), [], []
    for a_, b in big:
        rho = np.hypot(x - a_, y - b)
        m = (rho > 8) & (rho < 18)
        grain.append(f1[m].std() / f0[m].std())
        v = sh.mean(2)
        heart.append(v[rho < 1.6].min() / v[(rho > 1.6) & (rho < 4)].max())
    k0, k1 = (detail.star_shape(p.mean(2), s / 3 ** .5)[0] for p in (dn, sh))
    return float(max(grain)), float(min(heart)), detail.width(k0), detail.width(k1)


def cast():
    """A sky with cyan corners and a red middle, a warm band across it, orange land below -> spread of red / green over the sky
    before and after, share of the band's own colour left, change of brightness, change of the land"""
    y, x = np.mgrid[:H, :W].astype(np.float32)
    r2 = ((x - W / 2) ** 2 + (y - H / 2) ** 2) / (W ** 2 + H ** 2) * 4
    sky = np.clip((.75 * H - y) / 3, 0, 1).astype(np.float32)
    band = np.exp(-((y - .3 * H - .15 * x) / 60) ** 2)
    a = .05 * (1 - .4 * r2)[..., None] * np.dstack([1.05 - .15 * r2 + .3 * band, np.ones((H, W)) + .15 * band, .8 + .05 * band])
    a = (a * sky[..., None] + np.array([.2, .1, .05]) * (1 - sky[..., None]) + np.random.default_rng(2).normal(0, .001, a.shape)).astype(np.float32)
    b = a * lens.even_sky(a, sky, log=lambda *_: None)
    s = (cv2.erode(sky, np.ones((31, 31))) > .99) & (band < .02)          # away from the skyline: the 25 px mean below would mix in land
    rg = [cv2.blur(p[..., 0], (25, 25))[s] / cv2.blur(p[..., 1], (25, 25))[s] for p in (a, b)]
    own = [np.median(p[..., 0][band > .95] / p[..., 1][band > .95]) / np.median(p[..., 0][s] / p[..., 1][s]) - 1 for p in (a, b)]
    lum = [p @ [.25, .5, .25] for p in (a, b)]
    return *(float(np.ptp(np.percentile(v, [2, 98]))) for v in rg), float(own[1] / own[0]), \
        float(np.abs(lum[1] / np.maximum(lum[0], .01) - 1)[s].mean()), float(np.abs(b - a)[sky == 0].max())


def circled(finder=None):
    """Bright stars that are three times wider on the left than on the right, some clipped low, and one real galaxy -> stars taken
    for galaxies (they stayed in the starless picture and came out with a circle drawn round them), galaxy recognised"""
    find = finder or starless
    rng = np.random.default_rng(9)
    h, w = 1000, 1500
    L = np.full((h, w), .01, np.float32)
    y, x = np.mgrid[-40:41, -40:41].astype(np.float32)
    n = 6000
    px, py = rng.uniform(45, w - 45, n), rng.uniform(45, h - 45, n)
    fl = np.minimum(.004 * (1 + rng.pareto(1.1, n)), .9)
    far = np.hypot(px - 1100, py - 500) > 60
    for a, b, f in zip(px[far], py[far], fl[far]):
        i, j = int(a), int(b)
        s = 3.4 - 2.3 * a / w                                     # half-width
        L[j - 40:j + 41, i - 40:i + 41] += f * (1 + ((x + i - a) ** 2 + (y + j - b) ** 2) / (s * s / .38)) ** -3.
    L[:, :500] = np.minimum(L[:, :500], .55)                      # burnt lower than the brightest star of the picture
    r = np.hypot(x, y)
    L[460:541, 1060:1141] += .3 * np.exp(-(r / 1.5) ** 2) + .09 * np.exp(-r / 5)
    L += rng.normal(0, 2e-4, L.shape).astype(np.float32)
    rgb = np.dstack([L] * 3)
    sat, bg = .85 * float(L.max()), find.local_sky(L, 20)
    shape = find.Shape(L, bg, find.grain(L - bg), sat, lambda *_: None)
    bg, cores = find.local_sky(L, 90), []
    find.find_stars(L, bg, find.grain(L - bg), shape, 5., sat, bright=True, rgb=rgb, cores=cores)
    real = [np.hypot(c[0] - 500, c[1] - 1100) < 4 for c in cores]
    return len(cores) - sum(real), any(real)


def ringed():
    """A star the removal missed, alone in dark sky, through the dark finish -> how far a ring stands above the sky around it (0-255)"""
    from astrostudio import finishing
    from astrostudio.presets import FINISH
    rng = np.random.default_rng(4)
    y, x = np.mgrid[:600, :600].astype(np.float32)
    a = np.full((600, 600, 3), .02, np.float32) + rng.normal(0, 1e-4, (600, 600, 3)).astype(np.float32)
    r = np.hypot(x - 300, y - 300)
    a += (.7 * (1 + (r / 2.2) ** 2) ** -4.)[..., None].astype(np.float32)
    f = finishing.finish(a, a.copy(), dict(FINISH['clean']), log=lambda *_: None)[0].mean(2) * 255
    ring = [float(np.median(f[(r >= k) & (r < k + 2)])) for k in range(12, 60, 2)]
    return max(ring) - float(np.median(f[r > 120]))


if __name__ == '__main__':
    print('ringed: a ring %.1f above the sky' % ringed())
    print('circled: %d stars taken for galaxies, the galaxy found %s' % circled())
    print('cast: spread %.3f -> %.3f, band colour kept %.2f, brightness %.3f, land %.6f' % cast())
    print('follow: fit %d/%d, bent %.2f px, flat %.2f px, hot found %.2f, marked %d' % follow())
    print('dark corners: a bend for each frame %.2f px, one lens %.2f px, middle %.2f px, still mount left alone %s' % corners())
    print('wall: corners off by %.2f, with the wall left out %.2f; no wall, nothing changes %s' % (*wall()[0], wall()[1]))
    print('fringes: %.2f -> %.2f px, grey picture untouched %s' % fringes())
    print('halo: grain x%.2f, heart/rim %.2f, width %.2f -> %.2f' % halo())
