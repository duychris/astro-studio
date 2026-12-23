"""Noise reduction and sharpening of our own, the 'denoise' and 'sharpen' stages (they replaced Cosmic Clarity).

No neural network and no training data; nothing here is tuned on another program's pictures. Check with a known answer:
gate/noise_detail.py. Notes: docs/nghien-cuu/khu-nhieu-lam-net.md

Noise: the picture is split into brightness and two colour differences, each into layers by size (1 to about 30 px). The noise of every
layer is measured in the picture itself (stacked frames have blotchy, correlated noise, so no textbook figure fits), then each
detail is kept as far as it stands out of that noise. A second pass uses the first result to judge better.
Sharpening: the star shape is measured in blocks and the light spread is undone towards a narrower round star
(Richardson-Lucy), on the noise-reduced picture, only where there is signal, without dark rings. Nebulae come after star removal."""
import os
import time
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

YCC = np.array([[1, 1, 1], [1, 0, -1], [1, -2, 1]], np.float32) / np.sqrt(np.array([3, 2, 6], np.float32))[:, None]
SIZES = (.6, 1.2, 2.4, 4.8, 9.6, 19.2)         # blur (sigma, px) between the layers
BOOST = (0, .4, 1., 1., .7, .3)               # sharpening of nebula per layer, times 'amount'
MAD = 1.4826


def blur(a, s):
    return cv2.GaussianBlur(a, (0, 0), s, borderType=cv2.BORDER_REFLECT_101)


def filled(rgb):
    """-> the picture with empty pixels (borders of a mosaic or a turned stack) at sky level, and where they are (None: nowhere).
    Left at zero their edge would count as detail and their stillness as a picture without noise."""
    a = np.array(rgb, np.float32)
    empty = a.max(2) <= 0
    if not empty.any() or empty.all():
        return a, None
    a[empty] = np.median(a[~empty][::7], 0)
    return a, empty


def layers(a):
    out, last, have = [], a, 0.
    for s in SIZES:
        nxt = blur(last, float(np.sqrt(s * s - have * have)))
        out.append(last - nxt)
        last, have = nxt, s
    return out, last


def tile_mad(d, tile):
    """Robust scatter per tile"""
    H, W = d.shape
    h, w = max(3, H // tile), max(3, W // tile)
    st = max(1, tile // 48)
    t = np.empty((h, w), np.float32)
    for j in range(h):
        for i in range(w):
            v = d[j * H // h:(j + 1) * H // h:st, i * W // w:(i + 1) * W // w:st]
            t[j, i] = MAD * np.median(np.abs(v - np.median(v)))
    return t


def noise_maps(det, level, tile=64):
    """Noise of each layer as a picture. Finest layer: scatter per tile, held down where texture (a galaxy, dense stars) lifts
    it over what tiles of that brightness usually have at their quietest. Coarser layers: the same map times a ratio, measured
    in the quietest tiles of each brightness: grain by a bright horizon is coarser than on dark land. -> map, ratios (small maps)"""
    H, W = level.shape
    fine = tile_mad(det[0], tile)
    h, w = fine.shape
    lev = cv2.resize(level, (w, h), interpolation=cv2.INTER_AREA)
    seen = fine > 0                                    # not the empty borders
    if seen.sum() < 8:                                 # nothing but one flat colour: no noise
        return np.zeros((H, W), np.float32), [np.ones((h, w), np.float32)] * len(det)
    order = np.argsort(lev[seen])
    f, l = fine[seen][order], lev[seen][order]
    n = max(8, len(f) // 24)
    knots = [(np.median(l[a:a + n]), np.percentile(f[a:a + n], 35)) for a in range(0, len(f) - n + 1, n)]
    kx, ky = np.array(knots).T
    ky = np.maximum.accumulate(ky)                     # more light, more noise
    usual = np.interp(lev, kx, ky).astype(np.float32)
    fine = np.clip(cv2.medianBlur(fine, 3), .6 * usual, 1.35 * usual)
    # pixel by pixel: a star is noisier than the sky of its tile
    full = cv2.resize(fine, (W, H), interpolation=cv2.INTER_LINEAR)
    # photon noise of light beyond the tile's own level: variance grows in step with the light
    k = np.polyfit(kx, ky ** 2, 1)[0] if len(kx) > 2 else 0
    k = max(float(k), 0.)
    over = np.maximum(level - cv2.resize(lev, (W, H), interpolation=cv2.INTER_LINEAR), 0)
    full = np.sqrt(full ** 2 + k * over)
    ratio = [np.ones((h, w), np.float32)]
    for j, d in enumerate(det[1:], 1):
        t = tile_mad(d, max(tile, int(12 * SIZES[j])))
        size = (t.shape[1], t.shape[0])
        some = (t > 0).ravel()
        if not some.any():
            ratio.append(np.zeros((h, w), np.float32))
            continue
        q = (t / cv2.resize(fine, size, interpolation=cv2.INTER_AREA)).ravel()[some]
        v = cv2.resize(level, size, interpolation=cv2.INTER_AREA).ravel()[some]
        o = np.argsort(v)
        parts = np.array_split(o, max(1, min(8, len(o) // 30)))
        at = np.interp(lev, [np.median(v[i]) for i in parts], [np.percentile(q[i], 25) for i in parts])
        ratio.append(at.astype(np.float32))
    return full, ratio


def spread(small, like):
    return cv2.resize(small, (like.shape[1], like.shape[0]), interpolation=cv2.INTER_LINEAR)


def star_places(det, sig, ratio, lead=0):
    """Per layer 0..1: where a star stands. A star kept in the fine layers but not in the coarse ones gets a dark ring, so
    whatever stands out as a point is kept in all layers it reaches."""
    b = det[1] + det[2]
    n = sig * spread(np.hypot(ratio[1], ratio[2]), sig)
    top = (b == cv2.dilate(b, np.ones((3, 3), np.uint8))) & (b > 4.2 * n)
    out = []
    for j in range(5):
        r = int(round(1.5 + 2.2 * SIZES[j]))
        # how far a star reaches grows with its light: coarse layers only for those with something to lose there
        # and the finest one only as far as the star outshines its grain, or a disc of raw grain stays around it
        t = np.where(top & (b > (lead, lead, lead, 5 + lead, 12 + lead)[j] * n), b / n, 0)
        t = t * t / (t * t + (12, 5, 0, 0, 0)[j] ** 2 + 1e-9)
        m = cv2.dilate(t.astype(np.float32), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2))
        out.append(blur(m, max(.8, .6 * SIZES[j])))
    return out


def shrink(det, sig, ratio, strength, guide=None, stars=()):
    """Each layer: keep the part of the local energy that is more than noise"""
    out = []
    for j, d in enumerate(det):
        v = (spread(ratio[j], sig) * sig) ** 2 * strength[j]
        s = 1.1 * SIZES[j] + .5
        if guide is None:
            e = blur(d * d, s)
            g = np.maximum(e - 1.6 * v, 0) / np.maximum(e, 1e-30)
            # one strong pixel (a star's heart) counts by itself
            g = np.maximum(g, np.maximum(1 - 9 * v / np.maximum(d * d, 1e-30), 0))
        else:
            e = blur(guide[j] ** 2, s * .8)
            g = e / np.maximum(e + v, 1e-30)
        if j < len(stars):
            g = np.maximum(g, stars[j])
        out.append(d * g)
    return out


def denoise(rgb, luma=1.0, colour=1.0, keep=0.25, log=print):
    """Linear H x W x 3 -> the same with less noise. luma, colour: strength; keep: share of the fine grain left in, so that the
    sky does not look like plastic. -> (picture, noise it had, per pixel)"""
    t0 = time.time()
    rgb, empty = filled(rgb)
    x = rgb @ YCC.T
    level = blur(x[..., 0], 1.2)

    def split(c):
        det, base = layers(x[..., c])
        return (det, base, *noise_maps(det, level))

    def one(c):
        det, base, sig, ratio = parts[c]
        s = [(luma if c == 0 else 1.5 * colour)] * len(det)
        first = shrink(det, sig, ratio, s, stars=stars[c])
        pilot = layers(sum(first) + base)[0]
        y = sum(shrink(det, sig, ratio, s, pilot, stars[c])) + base
        if c == 0 and keep:
            y = y + keep * (x[..., 0] - y)
        return y, sig, ratio
    with ThreadPoolExecutor(3) as pool:
        parts = list(pool.map(split, range(3)))
        if not parts[0][2].any():
            return (rgb if empty is None else np.where(empty[..., None], 0, rgb).astype(np.float32)), parts[0][2]      # no noise at all
        # stars and nebula are in all three colours alike, noise is not: the colour differences tell how blotchy the noise
        # really is, so a sky full of faint stars is not taken for noise
        if min(np.median(parts[c][2][::8, ::8]) for c in (1, 2)) > .02 * np.median(parts[0][2][::8, ::8]):       # not a grey picture
            parts[0] = (*parts[0][:3], [parts[0][3][0]] + [np.minimum(a, 1.15 * np.minimum(b, c)) for a, b, c in
                                                           zip(parts[0][3][1:], parts[1][3][1:], parts[2][3][1:])])
        s0, sc = pool.map(lambda lead: star_places(parts[0][0], *parts[0][2:], lead), (0, 8))
        stars = [s0, sc, sc]                                                                # faint stars: hardly any colour to save
        res = list(pool.map(one, range(3)))
    out = np.dstack([r[0] for r in res]) @ YCC
    sigma = res[0][1] * spread(np.sqrt(sum(r * r for r in res[0][2])), res[0][1])
    if empty is not None:
        out[empty] = 0
    log(f'   khử nhiễu {time.time() - t0:.1f} s; nhiễu theo cỡ (độ sáng): ' + ' '.join(f'{np.median(r):.2f}' for r in res[0][2]))
    return out.astype(np.float32), sigma


# ---------------------------------------------------------------- sharpening
def star_shape(L, sig, r=10, most=60):
    """Average picture of clear, unburnt, lonely stars: (2r+1)^2 kernel with sum 1, and how many there were.
    None and under 6: too few stars. None and 6 or more: they have no shape in common"""
    H, W = L.shape
    s = blur(L, .8)
    sky = cv2.medianBlur(cv2.resize(L, (W // 4, H // 4), interpolation=cv2.INTER_AREA), 5)
    sky = cv2.resize(cv2.blur(sky, (7, 7)), (W, H), interpolation=cv2.INTER_LINEAR)
    d = s - sky
    top = (d == cv2.dilate(d, np.ones((2 * r + 1, 2 * r + 1), np.uint8))) & (d > 25 * sig) & (L < .5 * max(L.max(), 1e-9))
    y, x = np.nonzero(top)
    ok = (y > r) & (x > r) & (y < H - r - 1) & (x < W - r - 1)
    y, x = y[ok], x[ok]
    if len(y) < 6:
        return None, len(y)
    o = np.argsort(-d[y, x])[:most * 3]
    gy, gx = np.mgrid[-r:r + 1, -r:r + 1]
    rho = np.hypot(gy, gx)
    acc = []
    for a, b in zip(y[o], x[o]):
        v = L[a - r:a + r + 1, b - r:b + r + 1]
        v = v - np.median(v[rho > .8 * r])
        w = np.maximum(v, 0) * (rho < 4)
        t = w.sum()
        cy, cx = (w * gy).sum() / t, (w * gx).sum() / t
        if max(abs(cy), abs(cx)) > 1:
            continue
        m = np.float32([[1, 0, -cx], [0, 1, -cy]])
        v = cv2.warpAffine(v.astype(np.float32), m, (2 * r + 1,) * 2, flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        acc.append(v / v[r - 1:r + 2, r - 1:r + 2].sum())
    if len(acc) < 6:
        return None, len(acc)
    acc = np.array(acc)
    wide = (acc > .5 * acc[:, r, r][:, None, None]).sum((1, 2))
    good = np.abs(wide - np.median(wide)) <= max(2, .35 * np.median(wide))     # galaxies, double stars and hot pixels out
    # lit stones and lamps on the land pass for stars: half stars and half stones leave none near the middle width, and
    # patches of one level (shadows cut off at black) have no light to weigh, so the kernel is nan
    k = np.median(acc[good][:most], 0) if good.any() else np.zeros_like(rho)
    k = np.maximum(k, 0) * np.clip((r - rho) / 2, 0, 1)
    if not k.sum() > 0:
        return None, len(acc)
    return (k / k.sum()).astype(np.float32), int(good.sum())


def width(k):
    """FWHM of a kernel, px"""
    return 2 * np.sqrt((cv2.resize(k, None, fx=8, fy=8, interpolation=cv2.INTER_CUBIC) > .5 * k.max()).sum() / np.pi) / 8


def spread_between(k, target):
    """The blur that turns a round star of FWHM target into k"""
    n = k.shape[0]
    r = n // 2
    y, x = np.mgrid[-r:r + 1, -r:r + 1]
    t = np.exp(-(x * x + y * y) / (2 * (target / 2.3548) ** 2))
    N = 64
    K, T = (np.fft.rfft2(np.fft.ifftshift(np.pad(a, ((N // 2 - r, N // 2 - r - 1),) * 2))) for a in (k, t / t.sum()))
    q = np.fft.fftshift(np.fft.irfft2(K * np.conj(T) / (np.abs(T) ** 2 + 2e-3), s=(N, N)))[N // 2 - r:N // 2 + r + 1, N // 2 - r:N // 2 + r + 1]
    q = np.maximum(q, 0)
    return (q / q.sum()).astype(np.float32)


def bright_stars(d, s, w, top, reach=70):
    """Weight 0..1 for the sharpening round bright stars. The star shape is known out to 10 px only; the light a bright star
    spreads further was taken for detail and drawn together into a wreath 10 to 14 px from it, a circle once the sky is dark.
    So its halo is left as it is, and only the heart is sharpened; a burnt star has no heart to sharpen and is left whole.
    d: light above the darkest sky, s: noise, w: star width, top: light from which a star can
    be burnt; it is when its top is flat, so in a picture without burnt stars the brightest one is sharpened like the others"""
    H, W = d.shape
    f = blur(d, .8)
    n = float(np.median(s)) + 1e-12
    sky = cv2.resize(cv2.medianBlur(cv2.resize(d, (max(1, W // 4), max(1, H // 4)), interpolation=cv2.INTER_AREA), 5), (W, H),
                     interpolation=cv2.INTER_LINEAR)
    size = 2 * int(np.ceil(1.5 * w)) + 1
    y, x = np.nonzero((f == cv2.dilate(f, np.ones((size, size), np.uint8))) & (f - np.minimum(sky, f) > 60 * n))
    out = np.ones((H, W), np.float32)
    a = np.arange(32) * 2 * np.pi / 32
    r = np.arange(reach)[:, None]
    ry, rx = np.rint(r * np.sin(a)).astype(int), np.rint(r * np.cos(a)).astype(int)
    hearts = []
    even = float(np.exp(-np.log(2) * w * w / (w * w + 1.88 ** 2)))        # light half a width out, against the middle, after the blur
    for cy, cx in zip(y, x):
        ring = np.median(f[np.clip(cy + ry, 0, H - 1), np.clip(cx + rx, 0, W - 1)], 1)
        base = ring[-10:].min()
        low = np.flatnonzero(ring - base < 2.5 * n)
        R = float(np.clip(low[0] if len(low) else reach, 4 * w, reach))
        e = int(np.ceil(1.3 * R))
        y0, y1, x0, x1 = max(0, cy - e), min(H, cy + e + 1), max(0, cx - e), min(W, cx + e + 1)
        rho = np.sqrt(np.arange(y0 - cy, y1 - cy, dtype=np.float32)[:, None] ** 2 + np.arange(x0 - cx, x1 - cx, dtype=np.float32) ** 2)
        out[y0:y1, x0:x1] = np.minimum(out[y0:y1, x0:x1], np.clip((rho - R) / (.3 * R), 0, 1))
        flat = (np.interp(w / 2, r[:, 0], ring) - base) / max(ring[0] - base, 1e-12) > even + .3 * (1 - even)
        if not flat or d[max(0, cy - 1):cy + 2, max(0, cx - 1):cx + 2].max() < top:
            hearts.append((cy, cx))
    k = int(np.ceil(3.5 * w))
    g = np.arange(-k, k + 1, dtype=np.float32)
    heart = np.clip((3.5 * w - np.sqrt(g[:, None] ** 2 + g ** 2)) / (2.3 * w), 0, 1)
    for cy, cx in hearts:
        y0, y1, x0, x1 = max(0, cy - k), min(H, cy + k + 1), max(0, cx - k), min(W, cx + k + 1)
        out[y0:y1, x0:x1] = np.maximum(out[y0:y1, x0:x1], heart[y0 - cy + k:y1 - cy + k, x0 - cx + k:x1 - cx + k])
    return out


def sharpen(rgb, sigma, target=.7, amount=1.0, soft=5.0, rounds=14, block=1000, edge=48, log=print):
    """rgb: noise-reduced linear picture; sigma: its noise before that. target: star width aimed at, as a share of the
    present one. soft: light below this many times the noise is left alone, so faint stars do not come forward. Brightness is
    sharpened, the colour of each place stays."""
    t0 = time.time()
    was = rgb
    rgb, empty = filled(rgb)
    H, W = rgb.shape[:2]
    L = rgb.mean(2)
    sig = sigma / np.sqrt(3)                              # of the mean of three colours
    sky = float(np.median(L[::4, ::4]))
    whole, found = star_shape(L[:, :], sig)
    if whole is None and found < 6:
        log('   làm nét: quá ít sao để đo, bỏ qua')
        return was
    ny, nx = max(1, round(H / block)), max(1, round(W / block))
    jobs = [(max(0, j * H // ny - edge), min(H, (j + 1) * H // ny + edge), max(0, i * W // nx - edge), min(W, (i + 1) * W // nx + edge))
            for j in range(ny) for i in range(nx)]
    low = float(np.percentile(L[::4, ::4], .1)) - 5 * float(np.median(sig))
    burnt = .5 * float(L.max()) - low

    def run(b):
        y0, y1, x0, x1 = b
        a, s = L[y0:y1, x0:x1], sig[y0:y1, x0:x1]
        k, n = star_shape(a, s)
        k = whole if k is None else k
        if k is None:                                     # no star shape here nor in the whole picture: left as it is
            return np.zeros_like(a), None
        w = width(k)
        q = spread_between(k, max(1.5, target * w))
        d = np.maximum(a - low, 1e-9)
        # noise is not to be sharpened: differences smaller than it are damped (White 1994, simplified)
        e = d.copy()
        qf = cv2.flip(q, -1)
        q2f = cv2.flip(q[::-1, ::-1], -1)
        for _ in range(rounds):
            m = np.maximum(cv2.filter2D(e, -1, qf, borderType=cv2.BORDER_REFLECT_101), 1e-9)
            diff = d - m
            u = np.minimum((diff / (.7 * s + 1e-12)) ** 2, 1)
            e = e * np.maximum(cv2.filter2D(1 + diff * u / m, -1, q2f, borderType=cv2.BORDER_REFLECT_101), 0)
        # no dark rings: never far below the darkest place close by
        r = int(np.ceil(w * 1.5))
        floor = blur(cv2.erode(blur(d, .8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)), w)
        # and never under 45 % of the light that stood there: burnt stars do not have the shape of the others and got a thin ring
        low_ok = np.minimum(floor, d)
        e = np.where(e < d, np.maximum(e, low_ok + .45 * (d - low_ok)), e)
        # where nothing stands out of the noise nothing is changed
        snr = blur(np.maximum(blur(d, 1.5) - (sky - low), 0), 1.0) / (s + 1e-12)
        g = np.clip((snr - soft) / (3 * soft), 0, 1)
        add = (e - d) * g * g * (3 - 2 * g) * amount * bright_stars(d, s, w, burnt)
        # light is moved, not made: a star's heart gains only what its rim gave
        more, less = np.maximum(add, 0), np.maximum(-add, 0)
        return more * np.minimum(blur(less, w) / np.maximum(blur(more, w), 1e-12), 1) - less, w
    add, weight, wid = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32), []
    n_workers = max(1, min(12, os.cpu_count() or 1, len(jobs)))
    with ThreadPoolExecutor(n_workers) as pool:
        for (y0, y1, x0, x1), (p, w) in zip(jobs, pool.map(run, jobs)):
            up = lambda a, b, m: np.clip(np.minimum(np.arange(b - a) + 1 if a else np.full(b - a, m),  # noqa: E731
                                                    np.arange(b - a)[::-1] + 1 if b < m else np.full(b - a, m)) / (2 * edge), 0, 1)
            f = (up(y0, y1, H)[:, None] * up(x0, x1, W)[None]).astype(np.float32)
            add[y0:y1, x0:x1] += p * f
            weight[y0:y1, x0:x1] += f
            wid += [w] if w else []
    if not wid:
        log('   làm nét: quá ít sao để đo, bỏ qua')
        return was
    add /= np.maximum(weight, 1e-6)
    med = np.median(rgb[::4, ::4], (0, 1)).astype(np.float32)
    over, l0 = rgb - med, L - sky
    # colour of the light above the sky; near the sky level grey, else noise would choose the colour
    s3 = blur(over, .6)
    l3 = np.maximum(blur(l0, .6), 1e-9)[..., None]
    c = np.clip(s3 / l3, 0, 2.5)
    t = np.clip(l3[..., 0] / (6 * sig + 1e-12), 0, 1)[..., None]
    c = 1 + (c - 1) * t
    out = rgb + add[..., None] * c / np.maximum(c.mean(2, keepdims=True), 1e-6)
    log(f'   làm nét {time.time() - t0:.1f} s; cỡ sao đo được {min(wid):.1f} đến {max(wid):.1f} px, {len(jobs)} ô')
    # nothing brighter than white was: the star removal knows burnt stars by that level and leaves them standing otherwise
    out = np.clip(out, 0, rgb.max((0, 1))).astype(np.float32)
    if empty is not None:
        out[empty] = 0
    return out


def sharpen_noisy(rgb, log=print):
    """For a picture whose noise is to stay (noise reduction switched off): the sharpening is worked out without the noise and
    added to the picture as it is"""
    dn, sigma = denoise(rgb, log=lambda *_: None)
    out = np.clip(rgb + (sharpen(dn, sigma, log=log) - dn), 0, np.asarray(rgb).max((0, 1)))
    return out.astype(np.float32)


def run(rgb, luma=1.0, colour=1.0, keep=.25, target=.7, amount=1.0, soft=5.0, log=print):
    """-> (noise-reduced, noise-reduced and sharpened)"""
    dn, sigma = denoise(rgb, luma, colour, keep, log)
    return dn, sharpen(dn, sigma, target, amount, soft, log=log)


def sharpen_nebula(full, starless, amount=.8, log=print):
    """After star removal: nebula and dust stand out more. The same light is added to both pictures, so the stars (their
    difference) stay as they are; with stars in the picture they got dark rings. -> (full, starless)"""
    t0 = time.time()
    a, empty = filled(starless)
    L = a.mean(2)
    det, _ = layers(L)
    sig, ratio = noise_maps(det, blur(L, 1.2))
    add = np.zeros_like(L)
    for j, d in enumerate(det):
        if not BOOST[j]:
            continue
        v = (spread(ratio[j], sig) * sig) ** 2
        e = blur(d * d, 1.5 * SIZES[j] + 1)
        g = np.clip(e / np.maximum(e + 3 * v, 1e-30) * 2 - 1, 0, 1)           # only what is well above the rest of the grain
        # what stands out far more than its surroundings is left of a star or a hard edge: not lifted further
        lim = 2.2 * np.sqrt(np.maximum(blur(e, 6 * SIZES[j] + 4), 1e-30))
        add += amount * BOOST[j] * g * lim * np.tanh(d / lim)
    # a star that was left standing gets no ring either
    b = det[1] + det[2]
    left = (b > 40 * sig * spread(np.hypot(ratio[1], ratio[2]), sig)).astype(np.uint8)
    add *= 1 - blur(cv2.dilate(left, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61))).astype(np.float32), 6)
    med = np.median(a[::4, ::4], (0, 1)).astype(np.float32)
    over = blur(a - med, 3.0)
    l3 = over.mean(2, keepdims=True)
    t = np.clip(l3 / (4 * float(np.median(sig)) + 1e-12), 0, 1)
    c = 1 + (np.clip(over / np.maximum(l3, 1e-9), 0, 2.5) - 1) * t
    # beside something very bright the coarse layers dip: nothing gets darker than the darkest place close by already is
    low = cv2.resize(blur(L, 3), (max(1, L.shape[1] // 4), max(1, L.shape[0] // 4)), interpolation=cv2.INTER_AREA)
    low = spread(blur(cv2.erode(low, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))), 3), L)
    add = np.maximum(add, np.minimum(low - L, 0))
    add = np.maximum(add, -.5 * np.maximum(L, 0))[..., None] * c
    if empty is not None:
        add[empty] = 0
    log(f'   làm nét tinh vân {time.time() - t0:.1f} s')
    return np.maximum(full + add, 0).astype(np.float32), np.maximum(starless + add, 0).astype(np.float32)
