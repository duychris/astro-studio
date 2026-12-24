"""Panorama, part 2: one picture from the solved frames (panosolve.py). Stage: stages_pano.py.

1. match_brightness: lens vignetting and frame-to-frame brightness, from the same spots seen by several frames.
2. coarse + find_skyline, on a small canvas: wherever several frames overlap, stars agree under the 'sky' alignment,
   ridges and lights under 'ground'. One line across the pano splits the two, then settles on the skyline edge.
3. render, full size. Sky layer: mean of the short exposures, leaving out what was land in each one (no ghost ridges).
   Ground layer: mean of every frame where they agree (far land, cloud); where they do not (near ground shifts from
   frame to frame, because the camera does not turn about its lens) one frame per strip, joined along the least
   visible seam. Longer exposures of the same scene, shot for the land, count more there and never enter the sky."""
import threading

import numpy as np
import cv2

from .panosolve import SID, Rz, deg, make_grid, project, rad, reach


def _smooth(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def _solved(frames):
    return [f for f in frames if f.sol]


# ---------------------------------------------------------------- 1. brightness
def vignette(pix, shape, coef):
    """Brightness the lens keeps at each pixel (1 in the middle), from match_brightness."""
    h, w = shape[:2]
    r2 = ((pix[:, 0] - (w - 1) / 2) ** 2 + (pix[:, 1] - (h - 1) / 2) ** 2) / ((w * w + h * h) / 4)
    r2 = np.clip(r2, 0, 1)
    return np.exp(coef[0] * r2 + coef[1] * r2 ** 2 + coef[2] * r2 ** 3).astype(np.float32)


def match_brightness(frames, H, t_ref, grid_step=1.5, log=print):
    """Vignetting of the lens (one curve for all frames) and a brightness factor per frame, so that a spot of the scene
    has the same value in every frame that sees it. Returns the curve; sets frame.gain."""
    ok = _solved(frames)
    g = make_grid(frames, H, t_ref, rad(grid_step), alt_hi=75)
    d = g.dirs(0, g.H, 0, g.W) @ H
    L, R2 = np.full((len(ok), len(d)), np.nan), np.zeros((len(ok), len(d)))
    for k, f in enumerate(ok):
        a = f.img
        h, w = a.shape[:2]
        sm = cv2.GaussianBlur(np.minimum(a[..., 1], np.percentile(a[..., 1], 99.5)), (0, 0), 0.012 * min(h, w))
        pix, ex = project(f, f.R_ground(t_ref), d, a)
        v = cv2.remap(sm, pix[:, 0:1], pix[:, 1:2], cv2.INTER_LINEAR)[:, 0]
        use = (ex > 0.02) & (v > 0)
        L[k, use] = np.log(v[use])
        R2[k] = ((pix[:, 0] - (w - 1) / 2) ** 2 + (pix[:, 1] - (h - 1) / 2) ** 2) / ((w * w + h * h) / 4)
    rows, rhs = [], []
    for i in range(len(ok)):
        for j in range(i + 1, len(ok)):
            m = np.isfinite(L[i]) & np.isfinite(L[j])
            if m.sum() < 20:
                continue
            A = np.zeros((m.sum(), 3 + len(ok)))
            for q in range(3):
                A[:, q] = R2[i, m] ** (q + 1) - R2[j, m] ** (q + 1)
            A[:, 3 + i], A[:, 3 + j] = 1, -1
            rows.append(A)
            rhs.append(L[i, m] - L[j, m])
    if not rows:
        return np.zeros(3)
    A, b = np.concatenate(rows), np.concatenate(rhs)
    reg = np.zeros((3 + len(ok),) * 2)
    reg[3:, 3:] = np.eye(len(ok)) * 0.005 * len(b) / len(ok)      # frames stay near 1 unless the data insist
    reg[:3, :3] = np.eye(3) * 1e-4 * len(b)
    w_ = np.ones(len(b))
    for _ in range(15):
        Aw = (A * w_[:, None]).T
        x = np.linalg.solve(Aw @ A + reg, Aw @ b)
        r = b - A @ x
        s = 1.4826 * np.median(np.abs(r)) + 1e-6
        w_ = 1 / (1 + (r / (2 * s)) ** 2)
    coef = x[:3]
    for k, f in enumerate(ok):
        f.gain = float(np.exp(-np.clip(x[3 + k] - np.median(x[3:]), -0.7, 0.7)))
    log(f'   tối góc của ống kính: góc ảnh còn {np.exp(coef.sum()) * 100:.0f} % độ sáng; các tấm lệch nhau '
        f'{100 * 1.4826 * np.median(np.abs(b)):.0f} %, sau khi cân còn {100 * s:.1f} %')
    return coef


# ---------------------------------------------------------------- 1b. colour, only when asked for ('match' of pano_view)
def _lean(xy, r2):
    """what one frame may be corrected by: a factor and a slope each way; then what the lens does, the same in every frame"""
    return np.stack([np.ones_like(r2), xy[..., 0], xy[..., 1], r2, r2 * r2], -1)


def _broad(d):
    """the slowest changes over the whole sky, of a direction (east-west, height, and their squares)"""
    x, y, z = d[..., 0], d[..., 1], d[..., 2]
    return np.stack([np.ones_like(x), x, y, z, x * y, y * z, x * z, x * x - y * y, 3 * z * z - 1], -1)


def solve_colours(L, xy, r2, d):
    """L: log light of every spot of the sky in every frame, frames x spots x 3, nan where not seen. Finds the factor and slope
    per frame and colour that make the frames agree. Whatever that would change over the sky as a whole is taken out again
    (_broad), so the light of a town, the band and the colour of the picture stay: only the steps between frames go.
    Returns (frames x 3 colours x 3, 3 colours x 2, 3 colours x 9), and the disagreement before and after."""
    from scipy.sparse import coo_matrix
    n, m = L.shape[:2]
    seen = np.isfinite(L).all(2)
    seen &= seen.sum(0) >= 2
    fr, sp = np.nonzero(seen)
    own, lens, wide = np.zeros((n, 3, 3)), np.zeros((3, 2)), np.zeros((3, 9))
    if len(fr) < 50:
        return (own, lens, wide), (0., 0.)
    B = _lean(xy[fr, sp], r2[fr, sp])
    N, M = 3 * n + 2, len(fr)
    col = np.concatenate([fr[:, None] * 3 + np.arange(3), np.tile([3 * n, 3 * n + 1], (M, 1))], 1)
    A = coo_matrix((B.ravel(), (np.repeat(np.arange(M), 5), col.ravel())), shape=(M, N)).tocsr()
    G = coo_matrix((np.ones(M), (sp, np.arange(M))), shape=(m, M)).tocsr()
    hold = np.concatenate([np.tile([3e-3, 1e-2, 1e-2], n), [1e-2, 1e-2]]) * M / n              # near no change unless the frames insist
    few = _broad(d)
    bad = [0., 0.]
    for c in range(3):
        y = L[fr, sp, c]
        w = np.ones(M)
        for k in range(15):
            tot = np.maximum(G @ w, 1e-9)
            GA = G @ A.multiply(w[:, None]).tocsr()
            Gy = G @ (w * y)
            S = (A.T @ A.multiply(w[:, None]).tocsr() - GA.T @ GA.multiply(1 / tot[:, None]).tocsr()).toarray()
            b = A.T @ (w * y) - GA.T @ (Gy / tot)
            x = np.linalg.solve(S + np.diag(hold), -b)
            z = y + A @ x
            r = z - ((G @ (w * z)) / tot)[sp]
            if not k:
                bad[0] = max(bad[0], float(np.median(np.abs(y - ((G @ y) / np.maximum(G @ np.ones(M), 1))[sp]))))
            q = 1.4826 * np.median(np.abs(r)) + 1e-6
            w = 1 / (1 + (r / (2 * q)) ** 2)                                                   # cloud, planes and lights count little
        bad[1] = max(bad[1], float(np.median(np.abs(r))))
        own[:, c], lens[c] = x[:3 * n].reshape(n, 3), x[3 * n:]
        cnt = np.asarray(G @ np.ones(M))
        on = cnt > 0
        mean = (G @ (A @ x))[on] / cnt[on]
        F = few[on]
        wide[c] = np.linalg.solve(F.T @ F + np.eye(9) * 1e-3 * on.sum(), F.T @ mean)
    return (own, lens, wide), tuple(bad)


def match_colours(frames, H, t_ref, coef, cg, alt_line, load, log=print):
    """Reads the sky every frame saw and settles the colour between frames (solve_colours); sets frame.even = what 'lift' needs."""
    from concurrent.futures import ThreadPoolExecutor

    from .panoview import coarse_at
    ok = _solved(frames)
    az, al = np.meshgrid(np.radians(np.arange(0, 360, 2.0)), np.radians(np.arange(1, 90, 2.0)))
    keep = np.random.default_rng(0).random(az.shape) < np.cos(al)                               # as many spots per patch of sky everywhere
    az, al = az[keep], al[keep]
    d = np.stack([np.cos(al) * np.cos(az), np.cos(al) * np.sin(az), np.sin(al)], -1).astype(np.float32)
    cc, _ = coarse_at(cg, d[None])
    d = d[deg(al) > np.interp(cc[0], np.arange(cg.W), alt_line) + 2]
    dg = (d @ H).astype(np.float32)

    def one(f):
        img = load(f)
        h, w = img.shape[:2]
        q = max(2, round(min(h, w) / 250))
        near = np.stack([img[i::q, j::q][:h // q, :w // q] for i in (0, q // 2) for j in (0, q // 2)] + [img[q // 4::q, q // 4::q][:h // q, :w // q]])
        sm = cv2.GaussianBlur(cv2.medianBlur(np.median(near, 0).astype(np.float32), 5), (0, 0), 3)       # no stars left
        pix, ex = project(f, f.R_sky().astype(np.float32), dg, img)
        v = cv2.remap(sm, ((pix[:, 0:1] + .5) / q - .5).astype(np.float32), ((pix[:, 1:2] + .5) / q - .5).astype(np.float32), cv2.INTER_LINEAR)[:, 0]
        v = v * (f.gain / vignette(pix, img.shape, coef))[:, None]
        v[(ex < .03) | (v.min(1) <= 0)] = np.nan
        return (np.log(v), *_place(pix, img.shape))
    with ThreadPoolExecutor(4) as pool:
        L, xy, r2 = map(np.stack, zip(*pool.map(one, ok)))
    (own, lens, wide), bad = solve_colours(L, xy, r2, d)
    for k, f in enumerate(ok):
        f.even = own[k], lens, wide
    log(f'   cân màu giữa các tấm: chỗ hai tấm chồng nhau lệch {100 * bad[0]:.1f} %, sau khi cân còn {100 * bad[1]:.1f} %')
    return bad


def _place(pix, shape):
    """pixels -> where in the frame (-1 .. 1 each way), and the distance from the middle squared (1 in the corners)"""
    h, w = shape[:2]
    x, y = pix[:, 0] / (w - 1) * 2 - 1, pix[:, 1] / (h - 1) * 2 - 1
    return np.stack([x, y], -1), np.clip((x * x * w * w + y * y * h * h) / (w * w + h * h), 0, 1)


def lift(f, pix, shape, d, light, top):
    """factor per pixel and colour for one frame (match_colours). Burnt lights get the same factor in every colour: white stays white"""
    own, lens, wide = f.even
    xy, r2 = _place(pix, shape)
    e = _lean(np.clip(xy, -1, 1), r2) @ np.concatenate([own, lens], 1).T - _broad(d) @ wide.T
    e = np.clip(e, -.4, .4)
    white = _smooth(light.max(1), .8 * top, .95 * top)[:, None]
    return np.exp(e + (e.mean(1, keepdims=True) - e) * white).astype(np.float32)


# ---------------------------------------------------------------- 2. coarse pass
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


def coarse(frames, H, t_ref, g, coef, progress=lambda *_: None):
    """Both alignments on a small canvas. Returns {mode: (mean rgb, disagreement)}, {mode: covered}, and the luminance
    and edge distance of every frame under the ground alignment."""
    ok = _solved(frames)
    sd = deg(g.step)
    d = (g.dirs(0, g.H, 0, g.W) @ H).astype(np.float32)          # horizon -> ground frame
    out, cover, single, n = {}, {}, {}, 0
    for mode in ('sky', 'ground'):
        use = [f for f in ok if f.short or mode == 'ground']
        acc = np.zeros((g.H, g.W, 3), np.float32)
        wsum, s1, s2, sv = (np.zeros((g.H, g.W), np.float32) for _ in range(4))
        nf = np.zeros((g.H, g.W), np.uint8)
        for f in use:
            M = (f.R_sky() if mode == 'sky' else f.R_ground(t_ref)).astype(np.float32)
            pix, ex = project(f, M, d, f.img)
            v = vignette(pix, f.img.shape, coef)
            samp = cv2.remap(f.img, pix[:, 0].reshape(g.H, g.W), pix[:, 1].reshape(g.H, g.W), cv2.INTER_LINEAR,
                             borderMode=cv2.BORDER_CONSTANT) * (f.gain / v).reshape(g.H, g.W, 1)
            ex = ex.reshape(g.H, g.W)
            wt = np.where(ex > 0, np.clip(ex / 0.15, 0, 1) ** 2, 0).astype(np.float32)
            acc += samp * wt[..., None]
            wsum += wt
            lum = samp.mean(2)
            if mode == 'ground':
                single[f.name] = (lum, ex.astype(np.float32))
            n += 1
            progress(n, len(ok) + sum(f.short for f in ok))
            if not f.short:
                continue                                          # trailed stars would read as disagreement
            # fine detail (stars, ridge edges) relative to the local level
            ins = (wt > 0).astype(np.float32)
            level = cv2.GaussianBlur(lum * ins, (0, 0), 1 / sd) / np.maximum(cv2.GaussianBlur(ins, (0, 0), 1 / sd), 1e-3)
            # band 0.15-0.5 deg: the solves agree to ~0.03 deg, so the sky frames match there, while stars in the
            # ground-aligned frames move 0.1 deg per 27 s step
            dt = (cv2.GaussianBlur(lum, (0, 0), 0.15 / sd) - cv2.GaussianBlur(lum, (0, 0), 0.5 / sd)) \
                / np.maximum(level, 1e-4)
            wv = np.where(ex > 0.02, wt, 0)                       # frame borders would read as false detail
            s1 += wv * dt
            s2 += wv * dt * dt
            sv += wv
            nf += wv > 0
        need = 3 if sum(f.short for f in ok) >= 3 else 2
        sv = np.maximum(sv, 1e-6)
        out[mode] = (acc / np.maximum(wsum, 1e-6)[..., None], np.where(nf >= need, s2 / sv - (s1 / sv) ** 2, 0))
        cover[mode] = wsum > 0
    return out, cover, single


DARK = (0.8, 1.4)             # land is darker than the sky above by this much (natural log): none .. full evidence


def find_skyline(renders, cover, sd):
    """Row of the sky / ground line in every column of the coarse canvas (sd: degrees per pixel), how much the frames
    disagree under the ground alignment (1 = as much as haze does), and how clear the edge is in every column (0..1).

    Two kinds of evidence: details that stay put under the 'sky' or the 'ground' alignment, and land that is clearly
    darker than the sky above it. Bright land (a sea of clouds, town light) says nothing by its brightness."""
    Hh, W = cover.shape
    r2 = max(3, int(round(0.5 / sd)))
    rows = np.arange(Hh)[:, None]
    vs2 = cv2.blur(renders['sky'][1], (r2, r2))
    vg2 = cv2.blur(renders['ground'][1], (r2, r2))
    floor = float(np.median((vg2 + vs2)[cover])) + 1e-12   # smooth areas (haze, cloud) carry little evidence
    ev0 = np.where(cover, (vg2 - vs2) / (vg2 + vs2 + 2 * floor), 0).astype(np.float32)
    # smooth along the horizon: ridges run sideways and survive, lone star blobs average out
    ev1 = cv2.blur(ev0, (max(3, int(round(1.5 / sd))), 1))
    ev1 = np.sign(ev1) * np.maximum(np.abs(ev1) - 0.25, 0) / 0.75          # thin clouds that hang still are not land
    base = renders['ground'][0].mean(2)                     # the land is sharp here; the sky near it is smooth haze
    Ls = cv2.GaussianBlur(base, (0, 0), max(0.7, 0.1 / sd))     # wide enough to skip single stars

    # the sky only gets brighter towards the horizon, so a place much darker than the brightest one above it is land
    ins = cover.astype(np.float32)
    wide = cv2.GaussianBlur(np.minimum(base, 3 * Ls) * ins, (0, 0), 1 / sd) \
        / np.maximum(cv2.GaussianBlur(ins, (0, 0), 1 / sd), 0.2)
    ref = np.maximum.accumulate(wide, 0)
    dark = np.clip((np.log(np.maximum(ref, 1e-3) / np.maximum(Ls, 1e-3)) - DARK[0]) / (DARK[1] - DARK[0]), 0, 1)

    def split(ev):
        """low: 'sky' evidence above row y, 'ground' evidence from y down"""
        below = np.cumsum(ev[::-1], 0)[::-1]
        return (below - (np.cumsum(ev, 0) - ev)) / r2

    # the first kind is blurred over about a degree: take its best value within that reach, so that it picks the ridge
    # and the edge below finds the exact row
    k = 2 * int(round(1.2 / sd)) + 1
    cost = cv2.erode(split(np.where(cover, ev1, 0)).astype(np.float32), np.ones((k, 1), np.uint8)).astype(np.float64)
    cost += split(np.where(cover, -dark, 0))
    reach = max(2, int(round(0.6 / sd)))                   # steepest step per column
    has = (np.abs(ev1) + dark > 0.2).sum(0) > 0
    path = seam(cost, reach, 0.3)
    level = np.median(path[has]) if has.any() else Hh / 2
    # within the part where that evidence says nothing, the line belongs on the strongest bright-sky-over-dark-land
    # edge; faint edges (the top of a cloud bank) do not count. No edge either (haze, outside the pano): stay level
    edge = np.zeros_like(Ls)
    edge[1:-1] = np.maximum(0, Ls[:-2] - Ls[2:]) / (np.abs(cv2.GaussianBlur(Ls, (0, 0), 0.5 / sd)[1:-1]) + 1e-4)
    near = (np.abs(rows - path[None, :]) <= int(round(10 / sd))) & cover
    if near.any():
        edge /= max(np.percentile(edge[near], 99.5), 1e-6)
    cost += np.where(cover, -1.5 * np.clip(edge - 0.15, 0, 0.6) / 0.6, 0) + 0.002 * sd * np.abs(rows - level)
    # lights on the land (bright, compact, sharper when aligned on the ground) must stay below the line
    lvl = cv2.GaussianBlur(base, (0, 0), 1.0 / sd)
    lit = (cv2.GaussianBlur(base, (0, 0), max(0.7, 0.05 / sd)) > 2.5 * lvl) & (ev0 < -0.2) & near
    lit = cv2.dilate(lit.astype(np.uint8), np.ones((2 * int(round(0.3 / sd)) + 1,) * 2, np.uint8)) > 0
    cost += np.where(np.cumsum(lit, 0) > 0, 5.0, 0)
    path = seam(cost, reach, 0.3)
    crisp = cv2.dilate(edge, np.ones((2 * max(1, int(round(0.2 / sd))) + 1, 1), np.uint8))[path, np.arange(W)]
    return path, vg2 / floor, crisp


def find_strips(frames, H, t_ref, g, single, path, landed=False):
    """Near ground, one frame per strip: from the sweep that covers the land best (longest exposure among near equals),
    and between each pair of neighbours the column (per row) where they differ least.
    Returns [(frame, left column per row, right column per row)]."""
    ok = _solved(frames)
    land = np.arange(g.H)[:, None] > path[None, :]
    area = {}
    for s in {f.sweep for f in ok}:
        cov = np.zeros(land.shape, bool)
        for f in ok:
            if f.sweep == s:
                cov |= single[f.name][1] > 0.02
        area[s] = int((cov & land).sum())
    most = max(area.values())
    expo = {s: max(f.exp for f in ok if f.sweep == s) for s in area}
    pick = max((s for s in area if area[s] > 0.8 * most), key=lambda s: (round(expo[s]), area[s]))
    fr = [f for f in ok if f.sweep == pick]
    if landed:                                      # several rows of frames: only those that see a good piece of land
        see = {f.name: int(((single[f.name][1] > 0.02) & land).sum()) for f in ok}
        fr = [f for f in ok if see[f.name] > 0.25 * max(see.values())]
    cen = {f.name: H @ f.R_ground(t_ref) @ [0, 0, 1.0] for f in fr}
    col = {f.name: float(g.rowcol(cen[f.name][None])[1][0]) for f in fr}
    fr.sort(key=lambda f: col[f.name])
    keep = [fr[0]]
    for f in fr[1:]:
        if col[f.name] - col[keep[-1].name] > rad(4) / g.step:       # the same view twice: one is enough
            keep.append(f)
    cuts, s = [], max(0.6, 0.1 / deg(g.step))
    for a, b in zip(keep, keep[1:]):
        (la, ea), (lb, eb) = single[a.name], single[b.name]
        c0, c1 = max(0, int(col[a.name])), min(g.W, int(col[b.name]) + 1)
        x, y = (np.log(np.maximum(cv2.GaussianBlur(v[:, c0:c1], (0, 0), s), 1.0)) for v in (la, lb))
        dif = np.abs(x - y) + np.abs(cv2.Sobel(x - y, cv2.CV_32F, 1, 0)) + np.abs(cv2.Sobel(x - y, cv2.CV_32F, 0, 1))
        dif = np.minimum(cv2.GaussianBlur(dif, (0, 0), s), 3.0)
        mid = np.abs(np.linspace(-1, 1, c1 - c0))[None] * 0.02           # no difference: stay in the middle
        bad = (ea[:, c0:c1] <= 0.02) | (eb[:, c0:c1] <= 0.02)
        cuts.append(c0 + seam((np.where(bad, 10.0, dif) + mid).T, 2, 0.02).astype(np.float32))
    lefts = [np.full(g.H, -1e6, np.float32)] + cuts
    rights = cuts + [np.full(g.H, 1e6, np.float32)]
    return list(zip(keep, lefts, rights))


def biggest_rectangle(ok):
    """Largest all-true rectangle of a boolean image: (row0, row1, col0, col1)."""
    h, w = ok.shape
    run = np.zeros(w + 1, int)
    best = (0, 0, 0, 0, 0)
    for y in range(h):
        run[:w] = np.where(ok[y], run[:w] + 1, 0)
        st = []
        for x, hx in enumerate(run.tolist()):
            s = x
            while st and st[-1][1] >= hx:
                s, hh = st.pop()
                if hh * (x - s) > best[0]:
                    best = (hh * (x - s), y - hh + 1, y + 1, s, x)
            st.append((s, hx))
    return best[1:]


# ---------------------------------------------------------------- 3. full-size pass
def close_pits(path, sd, wide=9.0, wall=0.35):
    """Pits in the skyline with an upright wall on both sides are no valleys: lamps or a glow on the land looked like sky
    there. -> the line, drawn straight over them. sd: degrees per pixel; wide, wall: degrees"""
    y = np.asarray(path, np.float64).copy()
    k = max(1, int(round(0.2 / sd)))
    step = (y[k:] - y[:-k]) * sd                                           # down is positive
    x = 0
    while x < len(step):
        if step[x] > wall:
            a = x
            far = min(len(step), x + int(wide / sd))
            up = [q for q in range(x + 1, far) if step[q] < -wall]
            up = [q for q in up if abs(y[min(q + k, len(y) - 1)] - y[a]) * sd < 1.5]      # back to about the same height
            if up:
                b = up[0]
                while b + 1 < len(step) and step[b + 1] < -wall:
                    b += 1
                b = min(b + k, len(y) - 1)
                y[a:b + 1] = np.minimum(y[a:b + 1], np.linspace(y[a], y[b], b + 1 - a))
                x = b
        x += 1
    return y


class Layout:
    """What the coarse pass decided, for the full-size pass to follow."""

    def __init__(self, g, path, differ, crisp, strips):
        self.g, self.strips = g, strips
        sd = deg(g.step)
        line = (deg(g.alt1) - path * sd).astype(np.float32)                    # degrees, per coarse column
        # where there is no edge (cloud meeting haze) the two layers melt into each other over a couple of degrees
        soft = 1 - _smooth(cv2.GaussianBlur(crisp.astype(np.float32)[None], (0, 0), 1 / sd)[0], 0.15, 0.4)
        self.alt_line = line + (cv2.GaussianBlur(line[None], (0, 0), 3 / sd)[0] - line) * soft
        self.feather = 0.1 + 1.2 * soft
        k = 2 * int(round(0.15 / sd)) + 1
        self.alt_land = cv2.dilate(self.alt_line[None], np.ones((1, k), np.uint8))[0] + 0.1     # with a small margin
        # 1 where the frames disagree under the ground alignment: near land that shifts from frame to frame
        k = 2 * int(round(0.4 / sd)) + 1
        near = cv2.dilate(_smooth(differ, 3, 8).astype(np.float32), np.ones((k, k), np.uint8))
        self.near = np.clip(cv2.GaussianBlur(near, (0, 0), 1.0 / sd) * 1.6, 0, 1)


def render(frames, H, t_ref, lay, coef, g, load, progress=lambda *_: None, block=384):
    """Full-size pano. load(frame) -> H x W x 3 float32 (black level and hot pixels already taken out).
    Returns (rgb float32, sky weight 0..1 float32, covered bool)."""
    ok = _solved(frames)
    cg = lay.g
    ratio = g.step / cg.step                         # fine pixel -> coarse pixel
    cols = np.arange(g.W) * ratio + (g.az0 - cg.az0) / cg.step
    row_c = np.arange(g.H) * ratio + (cg.alt1 - g.alt1) / cg.step
    alt = deg(g.alt1 - np.arange(g.H) * g.step)
    line = np.interp(cols, np.arange(cg.W), lay.alt_line)
    sky_acc, gnd_acc, one_acc = (np.zeros((g.H, g.W, 3), np.float32) for _ in range(3))
    sky_w, gnd_w, one_w = (np.zeros((g.H, g.W), np.float32) for _ in range(3))
    strip = {f.name: (le, ri) for f, le, ri in lay.strips}
    fea = np.interp(cols, np.arange(cg.W), lay.feather)
    sky_end = int(np.searchsorted(-alt, -((line - fea).min() - 0.1)))       # below this row there is no sky
    gnd_top = int(np.searchsorted(-alt, -((line + fea).max() + 0.1)))       # above this row there is no land
    fe = 0.2 / deg(cg.step)                                         # half width of a seam, coarse pixels
    for k, f in enumerate(ok):
        img = load(f)
        for mode in ('sky', 'ground'):
            if mode == 'sky' and not f.short:
                continue
            r0, r1 = (0, min(sky_end, g.H)) if mode == 'sky' else (max(0, gnd_top), g.H)
            M = f.R_sky() if mode == 'sky' else f.R_ground(t_ref)
            axis = H @ M @ np.array([0, 0, 1.0])
            for y in range(r0, r1, block):
                y1 = min(y + block, r1)
                front = (g.dirs(y, y1, 0, g.W) @ axis) > max(0.3, reach(f))
                cs = np.nonzero(front.reshape(y1 - y, g.W).any(0))[0]
                if not len(cs):
                    continue
                c0, c1 = cs[0], cs[-1] + 1
                dg = (g.dirs(y, y1, c0, c1) @ H).astype(np.float32)
                pix, ex = project(f, M.astype(np.float32), dg, img)
                if not (ex > 0).any():
                    continue
                shp = (y1 - y, c1 - c0)
                v = vignette(pix, img.shape, coef).reshape(shp)
                samp = cv2.remap(img, pix[:, 0].reshape(shp), pix[:, 1].reshape(shp), cv2.INTER_CUBIC,
                                 borderMode=cv2.BORDER_REPLICATE) * (f.gain / v)[..., None]
                ex = ex.reshape(shp)
                wt = np.where(ex > 0, np.clip(ex / 0.15, 0, 1) ** 2, 0) * v * v * f.weight     # dark corners: noisier
                if mode == 'sky':
                    # leave out what was land when this frame was taken; where every frame had land, the frame nearest
                    # in time to the reference has the ridge almost in place
                    dl = dg @ Rz(SID * (f.t - t_ref)) @ H.T                # rows: the Earth's turn since t_ref undone
                    _, cc = cg.rowcol(dl)
                    a = deg(np.arcsin(np.clip(dl[:, 2], -1, 1))).reshape(shp)
                    lim = np.interp(cc, np.arange(cg.W), lay.alt_land).reshape(shp)
                    keep = 1e-3 * np.exp(-((f.t - t_ref) / 40) ** 2) + 1e-7
                    wt = (wt * (_smooth(a, lim, lim + 0.2) + keep)).astype(np.float32)
                    sky_acc[y:y1, c0:c1] += samp * wt[..., None]
                    sky_w[y:y1, c0:c1] += wt
                else:
                    wt = wt.astype(np.float32)
                    gnd_acc[y:y1, c0:c1] += samp * wt[..., None]
                    gnd_w[y:y1, c0:c1] += wt
                    if f.name in strip:
                        le, ri = (np.interp(row_c[y:y1], np.arange(cg.H), q)[:, None] for q in strip[f.name])
                        cc = cols[None, c0:c1]
                        ws = (_smooth(cc, le - fe, le + fe) * (1 - _smooth(cc, ri - fe, ri + fe))
                              * _smooth(ex, 0.0, 0.03)).astype(np.float32)
                        one_acc[y:y1, c0:c1] += samp * ws[..., None]
                        one_w[y:y1, c0:c1] += ws
        del img
        progress(k + 1, len(ok))
    gnd = gnd_acc / np.maximum(gnd_w, 1e-9)[..., None]
    near = cv2.remap(lay.near, *np.meshgrid(cols.astype(np.float32), row_c.astype(np.float32)), cv2.INTER_LINEAR,
                     borderMode=cv2.BORDER_REPLICATE)
    near = (near * _smooth(one_w, 0.3, 0.9)).astype(np.float32)[..., None]
    gnd += (one_acc / np.maximum(one_w, 1e-6)[..., None] - gnd) * near
    del gnd_acc, one_acc
    sky = sky_acc / np.maximum(sky_w, 1e-12)[..., None]
    m = _smooth(alt[:, None], line - fea, line + fea).astype(np.float32)
    m = np.where(sky_w > 0, m, 0)
    m = np.where(gnd_w > 0, m, 1).astype(np.float32)
    out = sky * m[..., None] + gnd * (1 - m[..., None])
    return out, m, (sky_w > 0) & (m > 0) | (gnd_w > 0)


TILE = 512


GAP = 3.0                    # degrees over the skyline where the land layer may stand in for sky no frame has seen


FAINT = 1e-6                    # what is left of a photo where the user dropped it: seen only where no other photo has anything


def _chosen(frames, H, t_ref, lay, v, tiles, marks):
    """how far each place of the picture belongs to photos the user painted 'keep' on -> {'sky', 'ground'}: 0 .. 1; None: nowhere"""
    from .panoview import coarse_at
    out = None
    for f in frames:
        if f.name not in marks or not marks[f.name][..., 1].any():
            continue
        out = out or {m: np.zeros((v.H, v.W), np.float32) for m in ('sky', 'ground')}
        for mode in ('sky', 'ground') if f.short else ('ground',):
            for (y, y1, x, x1), mid, size, *_ in tiles:
                M = f.R_sky() if mode == 'sky' else f.R_ground(t_ref)
                if np.arccos(np.clip(H @ M @ [0, 0, 1.0] @ mid, -1, 1)) >= size + np.arccos(reach(f)):
                    continue
                dg = (np.nan_to_num(v.dirs(y, y1, x, x1).reshape(-1, 3), nan=0.0) @ H).astype(np.float32)
                pix, ex = project(f, M.astype(np.float32), dg, marks[f.name])
                k = _mark(marks[f.name], pix, (y1 - y, x1 - x))[..., 1] * _smooth(ex, 0, .03).reshape(y1 - y, x1 - x)
                if mode == 'sky':                          # land in that photo is not sky, painted or not
                    dl = dg @ Rz(SID * (f.t - t_ref)) @ H.T
                    c, _ = coarse_at(lay.g, dl[None])
                    lim = np.interp(c[0], np.arange(lay.g.W), lay.alt_land)
                    k = k * _smooth(deg(np.arcsin(np.clip(dl[:, 2], -1, 1))), lim, lim + .2).reshape(k.shape)
                np.maximum(out[mode][y:y1, x:x1], k, out=out[mode][y:y1, x:x1])
    return out


def _mark(m, pix, shape):
    """what is painted at pixels of a photo as large as m: drop, keep"""
    return cv2.remap(m, pix[:, 0].reshape(shape), pix[:, 1].reshape(shape), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)


class Lean:
    """The way from the picture to a photo bends so little that every 8th pixel is enough, those between lie on straight lines.
    For looking only: the build reckons every pixel"""

    def __init__(self, v):
        self.n = n = next(n for n in (8, 4, 2, 1) if n * v.step < .025 or n == 1)
        self.H, self.W = v.H, v.W
        ny, nx = (-(-k // n) + 2 for k in (v.H, v.W))                   # one row and column more on every side
        q = type(v)(v.proj, v.az, v.alt, v.turn, v.x0 - n * v.step, v.y1 + n * v.step, v.step * n, nx, ny)
        self.nodes = q.dirs(0, ny, 0, nx, cut=False).astype(np.float32)
        self.dirs = self.fill(self.nodes, (0, ny, 0, nx))[1]
        if np.isnan(q.dirs(0, ny, 0, nx)).any():                        # the round edge of the sky
            self.dirs[np.isnan(v.dirs(0, v.H, 0, v.W, np.float32)[..., 0])] = np.nan

    def fill(self, a, at):
        """values at the nodes of rows at[0]:at[1], columns at[2]:at[3] -> the pixels between them, and the values there"""
        n = self.n
        big = cv2.resize(a, (a.shape[1] * n, a.shape[0] * n), interpolation=cv2.INTER_LINEAR) if n > 1 else a
        y, x = n * (at[0] - 1), n * (at[2] - 1)
        box = max(y, 0), min(y + big.shape[0], self.H), max(x, 0), min(x + big.shape[1], self.W)
        return box, big[box[0] - y:box[1] - y, box[2] - x:box[3] - x]


def render_view(frames, H, t_ref, lay, coef, v, load, progress=lambda *_: None, gap=GAP, top=None, marks=None, skip=(), parts=None, ready=None, lean=False):
    """render(), for any View (panoview.py) instead of the azimuth / altitude canvas. Tiles run side by side.
    gap: 0 leaves sky that no frame has seen as render() does. top: a burnt pixel; given when match_colours has been run
    marks: {photo: H x W x 2 float32, drop and keep as painted, 0 .. 1}. skip: names of photos used only where no other has anything
    parts: a dict that gets 'sky' and 'ground', each (picture, where it holds something 0 .. 1). ready(frames): those that will be read
    lean: quicker and very nearly the same, to look at (Lean). load may then give a part of a photo: .img, .at = its first column and
    row, .shape = of the whole photo"""
    import os
    from concurrent.futures import ThreadPoolExecutor

    from .panoview import coarse_at
    ok, cg = _solved(frames), lay.g
    xs = np.arange(cg.W)
    strip = {f.name: (le, ri) for f, le, ri in lay.strips}
    fe = 0.2 / deg(cg.step)
    acc = {m: np.zeros((v.H, v.W, 3), np.float32) for m in ('sky', 'ground', 'one')}
    wsum = {m: np.zeros((v.H, v.W), np.float32) for m in acc}
    tiles, eased = [], Lean(v) if lean else None

    def dirs(box):
        return eased.dirs[box[0]:box[1], box[2]:box[3]] if lean else v.dirs(*box)
    for y in range(0, v.H, TILE):
        for x in range(0, v.W, TILE):
            box = y, min(y + TILE, v.H), x, min(x + TILE, v.W)
            d = dirs(box)
            see = ~np.isnan(d[..., 0])
            if not see.any():
                continue
            cc, _ = coarse_at(cg, d)
            alt = deg(np.arcsin(np.clip(d[..., 2], -1, 1)))
            up, fea = np.interp(cc, xs, lay.alt_line), np.interp(cc, xs, lay.feather)
            mid = np.nanmean(d.reshape(-1, 3), 0)
            mid /= max(np.linalg.norm(mid), 1e-9)
            size = float(np.arccos(np.clip(np.nanmin(d.reshape(-1, 3) @ mid), -1, 1)))
            tiles.append((box, mid, size, bool((alt > up - fea - .1)[see].any()), bool((alt < up + fea + max(gap, .1))[see].any())))

    marks, skip = marks or {}, set(skip or ())
    locks = {m: threading.Lock() for m in acc}
    chosen = _chosen(ok, H, t_ref, lay, v, tiles, marks) if marks else None
    tiny = (1e-20, 1e-20) if marks or skip else (1e-9, 1e-12)

    def share(f, pix, img, box, mode):
        """what the user wants of this photo here: 0 .. 1"""
        y, y1, x, x1 = box
        drop = keep = np.float32(0)
        if f.name in marks:
            m = marks[f.name]
            k = np.float32([m.shape[1] / img.shape[1], m.shape[0] / img.shape[0]])
            drop, keep = np.moveaxis(_mark(m, ((pix + .5) * k - .5).astype(np.float32), (y1 - y, x1 - x)), -1, 0)
        s = (1 - drop) * (keep if f.name in skip else 1)
        return s if chosen is None else s * (1 - chosen[mode][y:y1, x:x1] * (1 - keep))

    def quick(f, img, mode):
        """one() for the whole picture, with all but the photo itself and the edge of the land reckoned at the nodes"""
        e, factor, land, size = eased, f.weight, None, eased.nodes.shape[:2]
        M = f.R_sky() if mode == 'sky' else f.R_ground(t_ref)
        d = e.nodes.reshape(-1, 3)
        pix, ex = project(f, M.astype(np.float32), d @ H.astype(np.float32), img)
        ex = ex.reshape(size)
        if not (ex > 0).any():
            return
        rows, cols = (np.nonzero((ex > 0).any(k))[0] for k in (1, 0))
        at = max(rows[0] - 2, 0), min(rows[-1] + 3, size[0]), max(cols[0] - 2, 0), min(cols[-1] + 3, size[1])
        cell = np.s_[at[0]:at[1], at[2]:at[3]]
        pix, ex, d = (q.reshape(*size, -1)[cell] for q in (pix, ex, d))
        shape, pix, d = ex.shape[:2], np.ascontiguousarray(pix).reshape(-1, 2), np.ascontiguousarray(d).reshape(-1, 3)
        k = vignette(pix, img.shape, coef)
        box, px = e.fill(pix.reshape(*shape, 2), at)
        y, y1, x, x1 = box
        if mode == 'sky':
            back = H @ Rz(SID * (f.t - t_ref)) @ H.T
            was = (d @ back.T.astype(np.float32)).reshape(*shape, 3)
            lim = np.interp(coarse_at(cg, was)[0], xs, lay.alt_land)
            keep = 1e-3 * np.exp(-((f.t - t_ref) / 40) ** 2) + 1e-7
            if (was[..., 2] < np.sin(np.radians(np.minimum(lim + .3 + deg(v.step) * e.n, 90)))).any():
                dl = cv2.transform(eased.dirs[y:y1, x:x1], back)
                lim = np.interp(coarse_at(cg, dl)[0], xs, lay.alt_land)
                land = (_smooth(deg(np.arcsin(np.clip(np.nan_to_num(dl[..., 2]), -1, 1))), lim, lim + .2) + keep).astype(np.float32)
            else:
                factor = f.weight * (1 + keep)
        ex = e.fill(ex[..., 0].astype(np.float32), at)[1]
        g, w = (e.fill(q.astype(np.float32).reshape(shape), at)[1] for q in (f.gain / k, k * k * factor))
        x0, y0 = getattr(img, 'at', (0, 0))
        samp = cv2.remap(getattr(img, 'img', img), px - np.float32([x0, y0]), None, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        if top:
            fix = np.log(lift(f, pix, img.shape, d, np.zeros_like(d), top)).astype(np.float32).reshape(*shape, 3)
            fix, light = e.fill(fix, at)[1].copy(), samp.max(-1)
            if light.max() > .8 * top:
                fix += (fix.mean(-1, keepdims=True) - fix) * _smooth(light, .8 * top, .95 * top)[..., None]
            samp *= np.exp(fix)
        samp *= g[..., None]
        wt = np.clip(ex / np.float32(.15), 0, 1) ** 2 * w
        if land is not None:
            wt *= land
        want = share(f, px.reshape(-1, 2), img, box, mode) if marks or skip else None
        if want is not None:
            wt = (wt * np.maximum(want, FAINT)).astype(np.float32)
        part, sl = samp * wt[..., None], np.s_[y:y1, x:x1]
        with locks[mode]:
            acc[mode][sl] += part
            wsum[mode][sl] += wt
        if mode == 'ground' and f.name in strip:
            cc, rc = coarse_at(cg, eased.dirs[sl])
            le, ri = (np.interp(rc, np.arange(cg.H), q) for q in strip[f.name])
            ws = _smooth(cc, le - fe, le + fe) * (1 - _smooth(cc, ri - fe, ri + fe)) * _smooth(ex, 0.0, 0.03)
            ws = (ws if want is None else ws * want).astype(np.float32)
            with locks['one']:
                acc['one'][sl] += samp * ws[..., None]
                wsum['one'][sl] += ws

    def one(f, img, box, mode):
        y, y1, x, x1 = box
        shp = (y1 - y, x1 - x)
        d = v.dirs(*box)
        M = f.R_sky() if mode == 'sky' else f.R_ground(t_ref)
        dg = (np.nan_to_num(d.reshape(-1, 3), nan=0.0) @ H).astype(np.float32)
        pix, ex = project(f, M.astype(np.float32), dg, img)
        if not (ex > 0).any():
            return
        k = vignette(pix, img.shape, coef).reshape(shp)
        samp = cv2.remap(img, pix[:, 0].reshape(shp), pix[:, 1].reshape(shp), cv2.INTER_CUBIC,
                         borderMode=cv2.BORDER_REPLICATE)
        fix = lift(f, pix, img.shape, np.nan_to_num(d.reshape(-1, 3)), samp.reshape(-1, 3), top).reshape(*shp, 3) if top else None
        samp *= (f.gain / k)[..., None]
        if fix is not None:
            samp *= fix
        ex = ex.reshape(shp)
        wt = np.where(ex > 0, np.clip(ex / 0.15, 0, 1) ** 2, 0) * k * k * f.weight
        if mode == 'sky':                            # as in render(): leave out what was land when the frame was taken
            dl = dg @ Rz(SID * (f.t - t_ref)) @ H.T
            _, cc = cg.rowcol(dl)
            a = deg(np.arcsin(np.clip(dl[:, 2], -1, 1))).reshape(shp)
            lim = np.interp(cc, xs, lay.alt_land).reshape(shp)
            keep = 1e-3 * np.exp(-((f.t - t_ref) / 40) ** 2) + 1e-7
            wt = wt * (_smooth(a, lim, lim + 0.2) + keep)
        want = share(f, pix, img, box, mode) if marks or skip else None
        if want is not None:
            wt = wt * np.maximum(want, FAINT)
        wt = wt.astype(np.float32)
        acc[mode][y:y1, x:x1] += samp * wt[..., None]
        wsum[mode][y:y1, x:x1] += wt
        if mode == 'ground' and f.name in strip:
            cc, rc = coarse_at(cg, d)
            le, ri = (np.interp(rc, np.arange(cg.H), q) for q in strip[f.name])
            ws = (_smooth(cc, le - fe, le + fe) * (1 - _smooth(cc, ri - fe, ri + fe)) * _smooth(ex, 0.0, 0.03)).astype(np.float32)
            if want is not None:
                ws = (ws * want).astype(np.float32)
            acc['one'][y:y1, x:x1] += samp * ws[..., None]
            wsum['one'][y:y1, x:x1] += ws
    with ThreadPoolExecutor(max(1, min(8, (os.cpu_count() or 4) - 2))) as pool:
        work = []
        for f in ok:
            jobs = []
            for mode in ('sky', 'ground'):
                if mode == 'sky' and not f.short:
                    continue
                axis = H @ (f.R_sky() if mode == 'sky' else f.R_ground(t_ref)) @ np.array([0, 0, 1.0])
                for box, mid, size, sky, land in tiles:
                    if (sky if mode == 'sky' else land or parts is not None) and np.arccos(np.clip(axis @ mid, -1, 1)) < size + np.arccos(reach(f)):
                        jobs.append((box, mode))
            work.append((f, jobs))
        if ready:
            ready([f for f, jobs in work if jobs])
        if lean:
            for j in [pool.submit(quick, f, load(f), m) for f, jobs in work for m in sorted({m for _, m in jobs})]:
                j.result()
                try:
                    progress(0, 1)
                except BaseException:                    # not wanted any more: what has not begun yet need not begin
                    pool.shutdown(cancel_futures=True)
                    raise
            work = []
        for k, (f, jobs) in enumerate(work):
            if jobs:
                img = load(f)
                for j in [pool.submit(one, f, img, *job) for job in jobs]:
                    j.result()
                del img
            progress(k + 1, len(ok))
    out = np.zeros((v.H, v.W, 3), np.float32)
    mask, cov = np.zeros((v.H, v.W), np.float32), np.zeros((v.H, v.W), bool)
    if parts is not None:
        parts.update({m: (np.zeros_like(out), np.zeros_like(mask)) for m in ('sky', 'ground')})
    for box, *_ in tiles:
        y, y1, x, x1 = box
        sl = np.s_[y:y1, x:x1]
        d = dirs(box)
        cc, rc = coarse_at(cg, d)
        sw, gw, ow = (wsum[m][sl] for m in ('sky', 'ground', 'one'))
        gnd = acc['ground'][sl] / np.maximum(gw, tiny[0])[..., None]
        near = cv2.remap(lay.near, cc, rc, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        near = (near * _smooth(ow, 0.3, 0.9)).astype(np.float32)[..., None]
        gnd += (acc['one'][sl] / np.maximum(ow, 1e-6)[..., None] - gnd) * near
        sky = acc['sky'][sl] / np.maximum(sw, tiny[1])[..., None]
        if parts is not None:
            for m, pic, a in (('sky', sky, _smooth(sw, 0, 1e-2)), ('ground', gnd, gw > 0)):
                parts[m][0][sl], parts[m][1][sl] = pic, a
        alt = deg(np.arcsin(np.clip(np.nan_to_num(d[..., 2], nan=-1.0), -1, 1)))
        up, fea = np.interp(cc, xs, lay.alt_line), np.interp(cc, xs, lay.feather)
        m = np.where(sw > 0, _smooth(alt, up - fea, up + fea), 0)
        # below the skyline only the land layer counts: the star-aligned one holds the land too, but a little to the side
        cov[sl] = (gw > 0) | (sw > 0) & (alt > up - fea - 0.3)
        # just over the ridge there can be sky that was still behind it when its frame was taken: there the star-aligned
        # layer holds only the ridge itself, out of place. The land layer has the ridge right and real sky over it
        blind = (1 - _smooth(sw, 1.5e-3, 1e-2)) * (1 - _smooth(alt, up + gap - 1, up + gap)) * (gw > 0) if gap else 0.0
        m = np.where(gw > 0, m, cov[sl]).astype(np.float32)
        a = (m * (1.0 - blind)).astype(np.float32)[..., None]
        out[sl] = sky * a + gnd * (1 - a)
        mask[sl] = m
    out[~cov] = 0
    return out, mask, cov


def star_white_balance(rgb, sky, sat, log=print):
    """Gains (R, G, B) that make the typical star white: median colour of unsaturated stars in the sky part."""
    G = rgb[..., 1]
    bg = cv2.resize(cv2.medianBlur(cv2.resize(G, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA), 5),
                    G.shape[::-1], interpolation=cv2.INTER_LINEAR)
    d = cv2.GaussianBlur(G - bg, (0, 0), 1.0)
    use = sky > 0.99
    if use.sum() < 1000:
        return np.ones(3, np.float32)
    sd = 1.4826 * float(np.median(np.abs(d[use])))
    peak = (d == cv2.dilate(d, np.ones((11, 11), np.uint8))) & (d > 15 * sd) & use & (G < 0.5 * sat)
    peak[:8], peak[-8:], peak[:, :8], peak[:, -8:] = False, False, False, False
    ys, xs = np.nonzero(peak)
    o = np.argsort(-d[ys, xs])[:1500]
    fl = []
    for y, x in zip(ys[o], xs[o]):
        t = rgb[y - 7:y + 8, x - 7:x + 8]
        ring = np.median(np.concatenate([t[0], t[-1], t[:, 0], t[:, -1]]), 0)
        fl.append((t[4:11, 4:11] - ring).sum((0, 1)))
    fl = np.array(fl).reshape(-1, 3)
    fl = fl[(fl > 0).all(1)]
    if len(fl) < 30:
        log('   ! quá ít sao để cân trắng: giữ màu gốc của máy')
        return np.ones(3, np.float32)
    g = np.array([np.median(fl[:, 1] / fl[:, 0]), 1.0, np.median(fl[:, 1] / fl[:, 2])], np.float32)
    log(f'   cân trắng theo {len(fl)} sao: R x{g[0]:.2f}, B x{g[2]:.2f}')
    return g
