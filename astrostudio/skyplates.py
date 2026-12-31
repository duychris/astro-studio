"""The sky as it always is, laid under a picture whose place is known: the light of the Milky Way, hydrogen and dust.

skyplates.bin holds four small all-sky plates in galactic coordinates, made by tools/heaven.py of the mobile app; the same bytes
lie behind the list of stars there (Core/sky.cpp, Core/band.cpp, Core/guide.cpp: change both or neither).
  LIGHT  the Milky Way as a camera sees it      WHOLE  the same with its dark lanes closed
  HYDROGEN  H-alpha in rayleighs                DUST   reddening in magnitudes

band()   where the Milky Way is: its known shape, however little of it shows. A mask, never light.
guide()  where hydrogen is known to lie the red light of the picture needs less proof. What is written is measured in the picture;
         nothing of the plate gets into it, and a picture that does not show that hydrogen is left as it is."""
import functools
import struct
import zlib
from pathlib import Path

import cv2
import numpy as np

LIGHT, WHOLE, HYDROGEN, DUST = range(4)
FILE = Path(__file__).with_name('skyplates.bin')
TO_GALACTIC = np.array([[-.0548755604, -.8734370902, -.4838350155], [.4941094279, -.4448296300, .7469822445],
                        [-.8676661490, -.1980763734, .4559837762]])               # J2000 -> galactic, rows: axes
SIDE = 1024                                                                       # the size guide() works at
LANES = .6                                                                        # how far a dark lane belongs to the band around it


@functools.lru_cache(1)
def _sheets():
    b = FILE.read_bytes()
    if b[:4] != b'ASTG' or struct.unpack_from('<i', b, 4)[0] != 1:
        raise RuntimeError(f'{FILE.name}: không đọc được')
    n, at, out = struct.unpack_from('<i', b, 8)[0], 12, []
    for _ in range(n):
        w, h, size, lo, hi = struct.unpack_from('<iiiff', b, at)
        at += 20
        v = np.frombuffer(zlib.decompress(b[at:at + size]), np.uint8).reshape(h, w)
        at += size
        v = np.cumsum(v, 1, dtype=np.uint8)                                       # kept as differences to the left
        out.append((np.c_[v[:, -1:], v, v[:, :1]].astype(np.float32), lo, hi))    # the sky is round
    return out


def of_solution(sol, w, h):
    """-> galactic unit vectors h x w x 3 of a picture solved by widesolve, or of a panorama that kept its grid; None = not known"""
    if 'gal' in sol:
        g = np.dstack([np.float32(sol['gal'][0]), np.float32(sol['gal'][1]), np.sin(np.radians(np.float32(sol['lat'])))])
    elif 'R' in sol:
        from .widesolve import pix2vec
        gw = 192
        gh = max(16, int(round(gw * h / w)))
        y, x = np.mgrid[0:gh, 0:gw].astype(np.float64)
        x0, y0, cw, ch = sol.get('cut') or (0, 0, sol['w'], sol['h'])
        p = np.stack([(x.ravel() + .5) / gw * cw + x0, (y.ravel() + .5) / gh * ch + y0], 1)
        v = pix2vec(p, sol['w'], sol['h'], sol['f'], sol['k1'], sol['k2'], sol['parity']) @ np.array(sol['R']).T
        g = (v @ TO_GALACTIC.T).reshape(gh, gw, 3).astype(np.float32)
    else:
        return None
    return cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)


def of_header(header, w, h):
    """The same for a plate solved FITS whose picture was turned top-down (imageio.load_fits_rgb); None = not solved"""
    from .wcsalign import read_wcs
    wcs = read_wcs(header)
    H, W = header.get('NAXIS2'), header.get('NAXIS1')
    if wcs is None or not H or not W:
        return None
    gw = 96
    gh = max(16, int(round(gw * h / w)))
    y, x = np.mgrid[0:gh, 0:gw]
    a, d = np.radians(wcs.all_pix2world((x.ravel() + .5) / gw * W - .5, H - .5 - (y.ravel() + .5) / gh * H, 0))
    v = np.stack([np.cos(d) * np.cos(a), np.cos(d) * np.sin(a), np.sin(d)], 1)
    if not np.isfinite(v).all():
        return None
    return cv2.resize((v @ TO_GALACTIC.T).reshape(gh, gw, 3).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)


def plate(k, gal):
    """what plate k says of every point of gal"""
    v, lo, hi = _sheets()[k]
    h, w = v.shape[0], v.shape[1] - 2
    lon = np.degrees(np.arctan2(gal[..., 1], gal[..., 0])) % 360
    lat = np.degrees(np.arcsin(np.clip(gal[..., 2] / np.maximum(np.linalg.norm(gal, axis=2), 1e-6), -1, 1)))
    x, y = lon / 360 * w - .5 + 1, np.clip((90 - lat) / 180 * h - .5, 0, h - 1)
    b = cv2.remap(v, x.astype(np.float32), y.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return (lo * np.exp(b * (np.log(hi / lo) / 255))).astype(np.float32)


def _sm(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def _g(a, s):
    return cv2.GaussianBlur(a, (0, 0), max(float(s), .3))


def _by(x, k, s):
    return _g((x * k).astype(np.float32), s) / np.maximum(_g(k, s), 1e-4)


def band(gal, S):
    """Where the Milky Way is, 0-1, its dark lanes with it. S: how much of every point is sky. The picture only says how far out it
    still counts, against the brightest part it holds. None = too little sky"""
    whole = plate(WHOLE, gal)
    v = whole[S > .99]
    if v.size < 500:
        return None
    least, top = min(float(np.percentile(v, 5)), .032), float(np.percentile(v, 97))
    some = float(_sm(top, .034, .046))                                            # away from the plane there is none
    return (some * S * _sm((whole - least) / max(top - least, 1e-4), .1, .48)).astype(np.float32)


def light_of_band(sl, gal, S):
    """Where the Milky Way shows in this picture, point by point: band() says where it lies, how far each star cloud, arm and dark
    lane reaches is measured in the picture, as guide() does for hydrogen. sl: linear picture without its stars, H x W x 3, sky
    level included; S: how much of every point is sky. -> (0-1, the size of S; how surely the picture shows it, 0-1), or None =
    band() has to do.

    The light of the picture is a slow surface (glow of the sky, a town, the lens) and the band as the plate has it; what is left
    over at the size of a cloud or a lane is the picture's own word. What is left over and wider than that is glow the surface did
    not catch, or haze: there the plate is right."""
    h, w = S.shape
    q = max(1., max(h, w) / SIDE)
    W, H = int(round(w / q)), int(round(h / q))
    u = max(W, H) / 1024
    small = lambda x: cv2.resize(x.astype(np.float32), (W, H), interpolation=cv2.INTER_AREA)  # noqa: E731
    a, s, gal = small(sl), small(S), small(gal)
    told = band(gal, s)
    if told is None or not told.max() > .05:
        return None
    a = np.dstack([cv2.medianBlur(np.minimum(cv2.medianBlur(c, 5), c), 5) for c in cv2.split(a)])             # what was left of the stars
    clear = cv2.erode((s > .97).astype(np.float32), np.ones((3, 3), np.uint8)) * (a.min(2) > 0)
    light, whole = plate(LIGHT, gal), plate(WHOLE, gal)

    t = max(4, int(round(10 * u)))
    gw, gh = W // t, H // t
    tile = lambda x: x[:gh * t, :gw * t].reshape(gh, t, gw, t).transpose(0, 2, 1, 3).reshape(gh, gw, t * t)  # noqa: E731
    use = tile(clear).mean(2) > .9
    N = int(use.sum())
    if N < 200:
        return None
    Y, X = np.nonzero(use)
    slow = _terms(2 * (X + .5) / gw - 1, 2 * (Y + .5) / gh - 1)
    top = float(np.percentile(light[s > .97], 97))
    p = tile(light / top).mean(2)
    T = np.c_[slow, p[use]]
    mad = lambda x: 1.4826 * float(np.median(np.abs(x)))  # noqa: E731
    seen, co, much, off = [], [], [], []
    for c in range(3):
        v = np.median(tile(a[..., c]), 2)[use].astype(np.float64)
        wt, unit = np.ones(N), float(np.median(v))
        for _ in range(12):
            k = _fit(T, v, wt)
            if k is None:
                return None
            e = v - T @ k
            wt = 1 / (1 + (e / (3 * max(mad(e), 1e-4 * unit))) ** 2) ** 2
        seen.append(v)
        co.append(k[:10])
        much.append(max(float(k[10]), 0.))
        off.append(max(mad(e), 1e-4 * unit))
    much, off = np.array(much), np.array(off)
    if not much.max() > 0:
        return None
    each = much / off ** 2 / (much ** 2 / off ** 2).sum()                         # the colour that shows it best counts most; 1 = as the plate says

    # as in guide(): the picture has to look more like the plate than like the plate moved about
    e = sum(k * (v - slow @ b) for k, v, b in zip(each, seen, co))
    e = e - slow @ np.linalg.lstsq(slow, e, rcond=None)[0]
    e = np.clip(e, -6 * mad(e), 6 * mad(e))

    def alike(dx, dy):
        v = p[(Y + dy) % gh, (X + dx) % gw]
        v = v - slow @ np.linalg.lstsq(slow, v, rcond=None)[0]
        return float((v * e).sum() / np.sqrt(max((v * v).sum() * (e * e).sum(), 1e-300)))
    here = alike(0, 0)
    chance = np.sqrt(np.mean([alike(gw * i // 4, gh * j // 4) ** 2 for j in range(4) for i in range(4) if i or j]))
    trust = float(_sm(here / max(float(chance), 1 / np.sqrt(N)), 1.2, 2.2) * _sm(here, .1, .3))
    if not trust > .05:
        return None

    yy, xx = np.mgrid[0:H, 0:W]
    A = _terms(2 * (xx + .5) / (gw * t) - 1, 2 * (yy + .5) / (gh * t) - 1)
    own = sum(k * (a[..., c] - A @ co[c]) for c, k in enumerate(each)).astype(np.float32) - light / top
    own = np.clip(own, -1.5, 1.5)
    k = clear + 1e-4 * s
    near, mid = _by(own, k, 2.5 * u), _by(own, k, 9 * u)
    n = max(1, int(8 * u))
    less = lambda x: cv2.resize(x, (max(1, W // n), max(1, H // n)), interpolation=cv2.INTER_AREA)  # noqa: E731
    far = cv2.resize(_g(less(own * k), 75 * u / n) / np.maximum(_g(less(k), 75 * u / n), 1e-4), (W, H), interpolation=cv2.INTER_LINEAR)
    plain = (clear > 0) & (told < .05)                                            # sky without any of it: what is seen there is grain
    grain = max(mad((near - mid)[plain]), 1e-3) if plain.sum() > 500 else .05
    d = (near - mid) ** 2
    own = mid - far + (near - mid) * d / (d + 9 * grain * grain)                  # fine shape only where it stands out of the grain
    # between branches the sky is not seen clearly: the plate again
    sure = trust * _sm(_g(clear, 22 * u), .35, .85)
    e = min(int(36 * u), W // 4, H // 4)                                          # nor at the rim of a stack, where fewer frames lie: what is seen beside it goes on
    own = own[np.clip(yy, e, H - 1 - e), np.clip(xx, e, W - 1 - e)]
    ref = whole[s > .97]
    least, most = min(float(np.percentile(ref, 5)), .032) / top, float(np.percentile(ref, 97)) / top
    own = np.minimum(own, 1.2 * np.maximum(whole / top - least, 0))               # more light than the plate has only where it has some: not a town
    v = light / top + sure * own + LANES * (whole - light) / top                  # the plate knows its lanes: they are half closed
    look = _sm(_g(told, 14 * u), .02, .5)
    m = (_sm((v - least) / max(most - least, 1e-4), .04, .8) * look).astype(np.float32)
    return np.clip(cv2.resize(m, (w, h), interpolation=cv2.INTER_CUBIC), 0, 1) * S, trust


# ---------------------------------------------------------------- hydrogen
def _solve(K, V):
    try:
        return np.linalg.solve(K, V)
    except np.linalg.LinAlgError:
        return None


def _terms(x, y):
    return np.stack([np.ones_like(x), x, y, x * x, x * y, y * y, x ** 3, x * x * y, x * y * y, y ** 3], -1)


def _fit(T, r, wt):
    K, V = (T * wt[:, None]).T @ T, T.T @ (wt * r)
    k = np.arange(1, 10)
    K[k, k] += 1e-3 * wt.sum()
    return _solve(K, V)


def guide(sl, gal_of, land=None, hydrogen=None):
    """sl: linear picture without its stars, H x W x 3, in its true colours. gal_of(w, h): the directions of a w x h copy of it.
    land: 0-1, or None. hydrogen: gal -> what lies where, in place of the plate. -> {'trust': 0-1, 'sure': how surely a point holds hydrogen, 'stays': what is left of any earlier belief,
    'ha': red light of hydrogen, in the units of sl}, maps SIDE points long; None = the picture does not show what the plate has"""
    h, w = sl.shape[:2]
    q = max(1., max(h, w) / SIDE)
    W, H = int(round(w / q)), int(round(h / q))
    if min(W, H) < 64:
        return None
    u = max(W, H) / 1024
    a = cv2.resize(sl.astype(np.float32), (W, H), interpolation=cv2.INTER_AREA)
    a = np.dstack([cv2.medianBlur(np.minimum(cv2.medianBlur(c, 5), c), 5) for c in cv2.split(a)])
    gal = gal_of(W, H)
    if gal is None:
        return None
    out = np.zeros((H, W), bool) if land is None else cv2.resize(land.astype(np.float32), (W, H), interpolation=cv2.INTER_AREA) > 40 / 255
    lit = a[..., 1][(a[..., 1] > 0) & ~out]
    if lit.size < 1000:
        return None
    S = (~out & (a[..., 1] > .25 * np.percentile(lit, 70))).astype(np.float32)
    S = cv2.erode(S, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * max(1, int(3 * u)) + 1,) * 2), borderType=cv2.BORDER_REFLECT)
    if S.mean() < .05:
        return None
    R, G, C = a[..., 0], a[..., 1], plate(HYDROGEN, gal) if hydrogen is None else hydrogen(gal)
    seen = C[S > .5]
    full, none = float(np.percentile(seen, 99.5)), float(np.percentile(seen, 30))
    if not full - none > .5:                                                      # half a rayleigh: nothing to look for here
        return None

    # tiles: R = k G + a slow surface for the glow of the sky + much * plate; those that do not go with it count less and less
    t = max(4, int(round(12 * u)))
    gw, gh = W // t, H // t
    tile = lambda x: x[:gh * t, :gw * t].reshape(gh, t, gw, t).transpose(0, 2, 1, 3).reshape(gh, gw, t * t)  # noqa: E731
    on = tile(S) > .5
    n = on.sum(2)
    use = n * 4 >= t * t * 3
    N = int(use.sum())
    if N < 200:
        return None
    mean = lambda x: ((tile(x) * on).sum(2) / np.maximum(n, 1))[use].astype(np.float64)  # noqa: E731
    r, g, c = mean(R), mean(G), mean(np.minimum(C, full))
    Y, X = np.nonzero(use)
    slow = _terms(2 * (X + .5) / gw - 1, 2 * (Y + .5) / gh - 1)
    g0 = float(np.median(g))
    T = np.c_[slow, g / g0, c / full]
    mad = lambda x: 1.4826 * float(np.median(np.abs(x)))  # noqa: E731

    def robust():
        wt = np.ones(N)
        for _ in range(12):
            co = _fit(T, r, wt)
            if co is None:
                return None, wt
            e = r - T @ co
            wt = 1 / (1 + (e / (3 * max(mad(e), 1e-6 * g0))) ** 2) ** 2
        return co, wt

    co, wt = robust()
    if co is None or not co[11] > 0:
        return None
    much, k = co[11] / full, float(np.clip(co[10] / g0, .2, 5))
    # does the picture show it? as alike as the red left over and the plate are, against the plate shifted about: that is what
    # chance and an uneven sky give
    c11 = _fit(T[:, :11], r, wt)
    if c11 is None:
        return None
    e = r - T[:, :11] @ c11
    e = np.clip(e, -6 * mad(e), 6 * mad(e))                                       # one lamp is no proof
    grid = np.full((gh, gw), np.nan)
    grid[Y, X] = c

    def alike(dx, dy):
        v = grid[(Y + dy) % gh, (X + dx) % gw]
        ok = ~np.isnan(v)
        if ok.sum() < 150:
            return 0.
        fit = _fit(slow[ok], v[ok], np.ones(ok.sum()))                            # the plate loses its slow part too
        if fit is None:
            return 0.
        s = v[ok] - slow[ok] @ fit
        return float((s * e[ok]).sum() / np.sqrt(max((s * s).sum() * (e[ok] ** 2).sum(), 1e-300)))

    here = alike(0, 0)
    chance = [alike(gw * i // 4, gh * j // 4) for j in range(4) for i in range(4) if i or j]
    chance = max(float(np.sqrt(np.mean(np.square(chance)))), 1 / np.sqrt(N))
    trust = float(_sm(here / chance, 2.5, 5.) * _sm(here, .08, .2))
    if not trust > .05:
        return None

    # the red light left in every point, what is noise in it, and how much of it is believed
    yy, xx = np.mgrid[0:H, 0:W]
    co, _ = robust()
    E = (R - _terms(2 * (xx + .5) / (gw * t) - 1, 2 * (yy + .5) / (gh * t) - 1) @ co[:10] - co[10] * G / g0).astype(np.float32)
    # The plate knows all hydrogen that is spread wide. Red spread wide beyond it is glow or the lens and is taken off; where there is
    # less than the plate says nothing is made up
    x = np.where(on, tile(E - much * np.minimum(C, full)), np.nan)
    has = n * 16 >= t * t * 3
    over = np.zeros((gh, gw), np.float32)
    over[has] = np.nanmedian(x[has], 1)
    over = np.where(has, over, _by(over, has.astype(np.float32), 3)).astype(np.float32)
    for _ in range(3):
        over = cv2.medianBlur(over, 5)                                            # what is small is a nebula the plate is too coarse for
    E = E - np.maximum(cv2.resize(_g(over, 1.2), (W, H), interpolation=cv2.INTER_LINEAR), 0)
    wide, fine, P = _by(E, S, max(.8, 5 * u)), _by(E, S, max(.6, 1.2 * u)), _by(C, S, max(.8, 5 * u))
    calm = (S > .5) & (C <= none)

    def noise(v):
        v = v[calm]
        return max(mad(v - np.median(v)), 1e-6 * g0)

    rest = fine - wide
    n1, n2 = noise(wide), noise(rest)
    s = np.maximum(wide, 0)
    p = trust * much * np.maximum(P - none, 0) / n1
    need = 1 + 35 / (1 + p * p) ** 2
    d = s * s
    sharp = d / (d + 16 * n2 * n2)
    sure = _g((d / (d + need * n1 * n1) * S).astype(np.float32), max(.8, 3 * u)) * S
    ha = np.maximum(wide + rest * sharp, 0) * sure / (1 - .05 * min(k, 10.))
    return {'trust': trust, 'sure': sure.astype(np.float32), 'stays': (1 - .5 * trust / (1 + p * p)).astype(np.float32), 'ha': ha.astype(np.float32)}


def wanted(p):
    """Finishing sliders p: is known_hydrogen() to help the Ha / RGB split? 'plates': projects made since 2026-12-29"""
    return bool(p.get('plates')) and p.get('look') == 'clean' and not p.get('ha_local')


def fits_header(path):
    from astropy.io import fits
    return fits.getheader(path)


def known_hydrogen(sl, fits_path, log=lambda *_: None, own=False):
    """guide() for a deep sky picture: what components.split takes as 'known'. None = not solved, or the picture shows none of it.
    own: by our own drawing (hydrogen.py), not by the plate: projects with 'plates' 2"""
    try:
        header = fits_header(fits_path)
        if own:
            from . import hydrogen
        k = (hydrogen.guide if own else guide)(sl, lambda w, h: of_header(header, w, h))
    except Exception as e:  # noqa: BLE001 - a help, never a reason to stop
        log(f'   bản đồ hydro: bỏ qua ({e})')
        return None
    if k is not None:
        log(f'   Ha theo bản đồ hydro: ảnh khớp {100 * k["trust"]:.0f} %')
    return k
