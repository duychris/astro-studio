"""Panorama, part 1: where every photo of a fixed-tripod pano points. No GPS: see memory/pano-khong-dung-gps.md.

1. solve_frames: every frame is plate-solved (widesolve.py). Frames whose brightest points are town lights are solved
   again, guided by the orientation predicted from their neighbours in the same sweep.
2. Sweeps are found from pauses in the capture times. The pan axis of each sweep comes from the rotation between
   consecutive frames once the Earth's turn (sidereal rate x time difference) is taken out: that is the zenith.
3. Canvas: equirectangular azimuth / altitude. The 'sky' alignment samples each frame with its star solution (sharp
   stars); the 'ground' alignment turns that solution back by the Earth's turn since the reference time (sharp land).

pano.py builds the picture from this; the pipeline stage is stages_pano.py."""
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

from .widesolve import build_index, kabsch, pix2vec, solve_frame, sorted_tri, tri_index, vec2pix

SID = 2 * np.pi / 86164.0905          # sidereal rate, rad / s
LENS = ('f', 'k1', 'k2', 'parity', 'k3', 'cx', 'cy', 'p1', 'p2')          # arguments of pix2vec / vec2pix
MIN_STARS = 30                        # a blind 'solution' on fewer stars is noise
deg, rad = np.degrees, np.radians


def Rz(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


class Frame:
    """One photo. xy: star candidates in the pixels of the 'solve' image (size w x h, about half of the original)."""

    def __init__(self, name, t, xy, w, h):
        self.name, self.t, self.xy, self.w, self.h = name, t, xy, w, h
        self.sol, self.sweep, self.gain, self.img = None, 0, 1.0, None
        self.exp, self.level, self.short, self.weight = 0.0, 1.0, True, 1.0      # set by stages_pano._prepare
        self.held = 1                                      # EXIF orientation: which side of the RAW picture was up

    def R_sky(self):
        return np.array(self.sol['R'])

    def R_ground(self, t_ref):
        """camera -> ground frame (= celestial axes at t_ref)"""
        return Rz(-SID * (self.t - t_ref)) @ self.R_sky()


def lens_of(sol):
    return {k: sol[k] for k in LENS if k in sol}


def refine_all(frames, cat, log=print):
    """One lens for the whole set (focal length, distortion, optical axis off the middle of the picture) and the
    orientation of every frame, fitted together on all stars. Without it the corners of neighbouring frames miss each
    other by several pixels and their stars come out double."""
    v, mag, _ = cat
    fs = [f for f in frames if f.sol]
    tree = cKDTree(v)
    free = ('f', 'k1', 'k2', 'k3', 'cx', 'cy', 'p1', 'p2')
    unit = np.array([fs[0].sol['f'], 0.01, 0.01, 0.01, 1.0, 1.0, 0.001, 0.001])          # comparable step sizes
    par = fs[0].sol['parity']
    lens = {k: float(np.median([f.sol.get(k, 0.0) for f in fs])) for k in free}
    R = [f.R_sky() for f in fs]
    for px in (12.0, 8.0, 5.0, 3.0, 2.0, 2.0):
        pairs = []
        for f, Rf in zip(fs, R):
            xy = f.xy[:, :2]
            d, i = tree.query(pix2vec(xy, f.w, f.h, parity=par, **lens) @ Rf.T, distance_upper_bound=px / lens['f'])
            m = np.isfinite(d)
            pairs.append((xy[m], v[i[m]]))
        n = np.cumsum([0] + [len(a) for a, _ in pairs])

        def res(p):
            le = dict(zip(free, p[:8] * unit))
            out = []
            for k, ((xy, w), f) in enumerate(zip(pairs, fs)):
                M = Rotation.from_rotvec(p[8 + 3 * k:11 + 3 * k]).as_matrix() @ R[k]
                out.append((pix2vec(xy, f.w, f.h, parity=par, **le) @ M.T - w) * le['f'])       # in pixels
            return np.concatenate(out).ravel()

        sp = np.zeros((3 * n[-1], 8 + 3 * len(fs)), int)
        sp[:, :8] = 1
        for k in range(len(fs)):
            sp[3 * n[k]:3 * n[k + 1], 8 + 3 * k:11 + 3 * k] = 1
        s = least_squares(res, np.r_[[lens[k] for k in free] / unit, np.zeros(3 * len(fs))], jac_sparsity=sp,
                          loss='soft_l1', f_scale=0.7, x_scale='jac')
        lens = dict(zip(free, (s.x[:8] * unit).tolist()))
        R = [Rotation.from_rotvec(s.x[8 + 3 * k:11 + 3 * k]).as_matrix() @ R[k] for k in range(len(fs))]
    e = np.linalg.norm(res(np.r_[[lens[k] for k in free] / unit, np.zeros(3 * len(fs))]).reshape(-1, 3), axis=1)
    for k, f in enumerate(fs):
        mine = e[n[k]:n[k + 1]]
        f.sol.update(lens, R=R[k].tolist(), stars=len(mine), resid_arcsec=float(deg(np.median(mine) / lens['f']) * 3600))
    log(f"   ống kính chung cho cả bộ: tâm quang học lệch ({lens['cx']:+.0f}, {lens['cy']:+.0f}) điểm ảnh; sao còn lệch "
        f"{np.median(e):.2f} điểm ảnh, 95 % dưới {np.percentile(e, 95):.2f}")
    return {**lens, 'parity': par}


def _pan_angle(a, b):
    """Angle (rad) the camera turned in the ground frame between two solved frames."""
    rv = Rotation.from_matrix(b.R_ground(a.t) @ a.R_ground(a.t).T).as_rotvec()
    return float(np.linalg.norm(rv))


def split_sweeps(frames):
    """A sweep ends where the camera rested much longer than usual between two exposures, or where the exposure time
    changes (a second round shot longer, for the land). frame.t is the middle of the exposure."""
    if len(frames) < 2:
        for f in frames:
            f.sweep = 0
        return 1 if frames else 0
    idle = np.array([b.t - a.t - (a.exp + b.exp) / 2 for a, b in zip(frames, frames[1:])], float)
    pan = [idle[k] for k, (a, b) in enumerate(zip(frames, frames[1:]))
           if a.sol and b.sol and max(a.exp, b.exp) <= 1.5 * min(a.exp, b.exp) and _pan_angle(a, b) > rad(5)]
    med = float(np.median(pan)) if pan else float(np.median(idle))
    thr = 2.5 * max(med, 0) + 5
    s = 0
    for k, f in enumerate(frames):
        if k:
            e0, e1 = sorted((frames[k - 1].exp, f.exp))
            if idle[k - 1] > thr or e1 > 1.5 * e0:
                s += 1
        f.sweep = s
    return s + 1


def _guided_guesses(frames, i, t_ref):
    """Candidate ground-frame orientations for unsolved frame i: burst neighbours first, then interpolated or
    extrapolated positions between distinct-pointing panels in the same sweep."""
    sw = frames[i].sweep
    out = []
    for j in (i - 1, i + 1):
        if 0 <= j < len(frames) and frames[j].sol and frames[j].sweep == sw:
            out.append(frames[j].R_ground(t_ref))

    def collect(start, step):
        res = []
        j = start
        while 0 <= j < len(frames) and frames[j].sweep == sw and len(res) < 2:
            if frames[j].sol and (not res or _pan_angle(frames[res[-1]], frames[j]) > rad(5)):
                res.append(j)
            j += step
        return res

    prev = collect(i - 1, -1)
    nxt = collect(i + 1, 1)
    if prev and nxt:
        a, b = prev[0], nxt[0]
        ra_ = Rotation.from_matrix(frames[a].R_ground(t_ref))
        rb_ = Rotation.from_matrix(frames[b].R_ground(t_ref))
        rv = (rb_ * ra_.inv()).as_rotvec()
        ang = np.linalg.norm(rv)
        fracs = []
        if b - a <= 4:
            fracs.append((i - a) / (b - a))
        if rad(15) < ang < rad(120):
            if all(abs(q - 0.5) > 0.05 for q in fracs):
                fracs.append(0.5)
            if ang > rad(50):
                for q in (1 / 3, 2 / 3):
                    if all(abs(p - q) > 0.05 for p in fracs):
                        fracs.append(q)
        for q in fracs:
            out.append((Rotation.from_rotvec(rv * q) * ra_).as_matrix())
    for pair in (prev, nxt):
        if len(pair) == 2:
            p1, p2 = pair
            r1 = Rotation.from_matrix(frames[p1].R_ground(t_ref))
            r2 = Rotation.from_matrix(frames[p2].R_ground(t_ref))
            rv = (r1 * r2.inv()).as_rotvec()
            if rad(5) < np.linalg.norm(rv) < rad(70):
                out.append((Rotation.from_rotvec(rv) * r1).as_matrix())
    return out


def _refine_guided(fr, R, lens, tree, fullv):
    for r in (2.0, 1.0, 0.5, 0.25, 0.12, 0.08):
        v = pix2vec(fr.xy, fr.w, fr.h, **lens)
        dd, ii = tree.query(v @ R.T, distance_upper_bound=rad(r))
        m = np.isfinite(dd)
        if m.sum() < 8:
            return None
        src, dst = v[m], fullv[ii[m]]

        def res(p):
            return (src @ (Rotation.from_rotvec(p).as_matrix() @ R).T - dst).ravel()

        s = least_squares(res, [0, 0, 0], loss='soft_l1', f_scale=rad(0.03))
        R = Rotation.from_rotvec(s.x).as_matrix() @ R
    r = deg(np.linalg.norm(src @ R.T - dst, axis=1)) * 3600
    c = R @ np.array([0, 0, 1.0])
    return {'R': R.tolist(), **lens, 'stars': int(m.sum()), 'resid_arcsec': float(np.median(r)),
            'ra': float(deg(np.arctan2(c[1], c[0])) % 360), 'dec': float(deg(np.arcsin(c[2]))), 'guided': True}


def _faint_index(cat, side=25.0):
    """Triangles of stars down to magnitude 4.5 (solve_frame knows those down to 3.5): (tree of their three sides in degrees, stars)"""
    near = cat[0][cat[1] < 4.5]
    _, S, V = tri_index(near, rad(side), rad(4))
    return cKDTree(deg(S)), near[V]


def _solve_known(fr, lens, faint, tree, fullv, n=20):
    """A frame that shows a part of the sky without bright stars, such as the south celestial pole: three stars above magnitude 3.5 in
    40 x 28 degrees make one triangle, and one of them is not among the 16 brightest points. The lens is known from the other
    frames, so a triangle fits to a tenth of a degree and fainter stars can be used without false matches."""
    if len(fr.xy) < n:
        return None
    v = pix2vec(fr.xy, fr.w, fr.h, **lens)
    a, b, c = np.array([(a, b, c) for a in range(n) for b in range(a + 1, n) for c in range(b + 1, n)]).T
    s, o = sorted_tri(v, a, b, c)
    s = deg(s)
    ok = (s[:, 0] > 4) & (s[:, 2] < 25) & (np.diff(s, axis=1).min(1) > 0.3)           # the order of the sides must be certain
    best = (0, None)
    for corners, hits in zip(o[ok], faint[0].query_ball_point(s[ok], 0.15)):
        for q in hits:
            R = kabsch(v[corners], faint[1][q])
            m = int(np.isfinite(tree.query(v[:60] @ R.T, distance_upper_bound=rad(0.3))[0]).sum())       # chance: 2 of 60
            if m > best[0]:
                best = (m, R)
        if best[0] >= 30:
            break
    sol = _refine_guided(fr, best[1], lens, tree, fullv) if best[0] >= 12 else None
    return sol if sol and sol['stars'] >= MIN_STARS else None


def solve_frames(frames, f0, log=print, progress=lambda *_: None, faint=False):
    """Fills frame.sol. f0: focal length in pixels of the solve image. faint: frames that nothing else can place are tried with
    fainter stars. Returns (lens, t_ref)."""
    cat, index = build_index()
    for k, fr in enumerate(frames):
        s = solve_frame(fr.xy[:150], fr.w, fr.h, f0, cat, index) if len(fr.xy) >= 20 else None
        fr.sol = s if s and s['stars'] >= MIN_STARS else None
        progress(k + 1, len(frames))
    good = [f for f in frames if f.sol]
    if len(good) >= 4:                          # one lens: a solution with another focal length is a false match
        f_med = np.median([f.sol['f'] for f in good])
        for f in good:
            if abs(f.sol['f'] / f_med - 1) > 0.03:
                f.sol = None
        good = [f for f in good if f.sol]
    if len(good) < 2:
        raise RuntimeError('không định vị được sao trong bộ ảnh pano này: cần ít nhất hai tấm có trời sao rõ')
    lens = {k: float(np.median([f.sol[k] for f in good])) for k in ('f', 'k1', 'k2')}
    lens['parity'] = 1 if np.mean([f.sol['parity'] for f in good]) > 0 else -1
    t_ref = float(np.median([f.t for f in frames]))
    n_sweeps = split_sweeps(frames)
    log(f'   {len(good)}/{len(frames)} tấm tự định vị được; {n_sweeps} lượt xoay')
    fullv = cat[0][cat[1] < 6.0]
    tree = cKDTree(fullv)
    left = [i for i, f in enumerate(frames) if not f.sol]
    while left:                                 # a frame solved this way can guide the next one out
        done = []
        for i in left:
            fr = frames[i]
            for Rg in _guided_guesses(frames, i, t_ref):
                R0 = Rz(SID * (fr.t - t_ref)) @ Rg
                sol = _refine_guided(fr, R0, lens, tree, fullv)
                if sol and sol['stars'] >= 15:
                    fr.sol = sol
                    done.append(i)
                    log(f"   {fr.name}: định vị theo tấm bên cạnh, {sol['stars']} sao")
                    break
        left = [i for i, f in enumerate(frames) if not f.sol]
        if left and not done and faint:
            index = _faint_index(cat)
            for i in left:
                frames[i].sol = _solve_known(frames[i], lens, index, tree, fullv)
                if frames[i].sol:
                    done.append(i)
                    log(f"   {frames[i].name}: định vị theo sao mờ, {frames[i].sol['stars']} sao")
            faint, left = False, [i for i, f in enumerate(frames) if not f.sol]                # once: the lens does not change
        if not done:
            break
    for i in left:
        log(f'   {frames[i].name}: ! không định vị được, bỏ tấm này')
    return refine_all(frames, cat, log), t_ref


def horizon_frame(frames, t_ref, log=print):
    """ground frame -> horizon axes (rows: north, west, zenith), from the pan axis of each sweep."""
    axes = {}
    ok = [f for f in frames if f.sol]
    for a, b in zip(ok, ok[1:]):
        if a.sweep != b.sweep:
            continue
        rv = Rotation.from_matrix(b.R_ground(t_ref) @ a.R_ground(t_ref).T).as_rotvec()
        if np.linalg.norm(rv) > rad(5):                   # a real pan step
            axes.setdefault(a.sweep, []).append(rv / np.linalg.norm(rv))
    if not axes:
        for a, b in zip(ok, ok[1:]):
            e0, e1 = sorted((a.exp, b.exp))
            if e1 > 1.5 * e0:
                continue
            rv = Rotation.from_matrix(b.R_ground(t_ref) @ a.R_ground(t_ref).T).as_rotvec()
            if np.linalg.norm(rv) > rad(5):
                axes.setdefault(0, []).append(rv / np.linalg.norm(rv))
    per = []

    def stars_up(f):
        """from the picture centre towards its stars: roughly up, whichever way the camera was held. Says something only
        when there is land in the frame"""
        v = pix2vec(f.xy, f.w, f.h, **lens_of(f.sol))
        return f.R_ground(t_ref) @ (v.mean(0) - [0, 0, 1.0])

    def picture_up(f):
        """the side that was up when the photo was taken, from the way the camera says it was held"""
        side = {3: (0, 1), 6: (-1, 0), 8: (1, 0)}.get(f.held, (0, -1))                # pixels: x right, y down
        mid = np.array([f.w / 2, f.h / 2])
        v = pix2vec(np.array([mid + np.array(side) * f.h / 4, mid]), f.w, f.h, **lens_of(f.sol))
        v = v[0] - v[1]
        return f.R_ground(t_ref) @ (v / np.linalg.norm(v))

    for s, v in sorted(axes.items()):
        ref = v[int(np.argmax([sum(abs(x @ y) for y in v) for x in v]))]
        v = np.array([x if x @ ref > 0 else -x for x in v])
        m = np.median(v, 0)
        per.append(m / np.linalg.norm(m))
    if per:
        # one zenith for the whole set: every axis is turned to the side of the longest sweep, then the set says which end
        # is up. Decided sweep by sweep, a sweep of pure sky could come out upside down and cancel the others
        first = per[int(np.argmax([len(axes[s]) for s in sorted(axes)]))]
        per = [m if m @ first > 0 else -m for m in per]
        zen = np.mean(per, 0)
        zen /= np.linalg.norm(zen)
        top = np.mean([picture_up(f) for f in ok], 0) @ zen
        if abs(top) < 0.25:                                # the camera did not know (pointed at the zenith): the stars tell
            top = np.sum([stars_up(f) for f in ok], 0) @ zen
        if top < 0:
            per = [-m for m in per]
    for s, m in zip(sorted(axes), per):
        log(f'   lượt {s + 1}: trục xoay Dec {deg(np.arcsin(m[2])):+.1f}°')
    if not per:
        raise RuntimeError('không thấy bước xoay nào giữa các tấm: đây có phải bộ ảnh pano không?')
    zen = np.mean(per, 0)
    zen /= np.linalg.norm(zen)
    spread = max(deg(np.arccos(np.clip(p @ zen, -1, 1))) for p in per)
    pole = np.array([0, 0, 1.0])
    north = pole - (pole @ zen) * zen
    north /= np.linalg.norm(north)
    return np.stack([north, np.cross(zen, north), zen]), spread


def tilt(H, frames, t_ref, roll, pitch):
    """Hand correction of the zenith: roll turns the pano about its middle, pitch lifts the middle (a horizon that
    bulges or sags). Degrees."""
    if not roll and not pitch:
        return H
    c = np.mean([H @ f.R_ground(t_ref) @ [0, 0, 1.0] for f in frames if f.sol], 0)
    fwd = np.array([c[0], c[1], 0]) / np.hypot(c[0], c[1])
    right = np.cross(fwd, [0, 0, 1.0])
    return Rotation.from_rotvec(fwd * rad(roll)).as_matrix() @ Rotation.from_rotvec(right * rad(pitch)).as_matrix() @ H


class Grid:
    """Azimuth grows to the right, altitude up; step in radians per pixel."""

    def __init__(self, az0, az1, alt0, alt1, step):
        self.az0, self.alt1, self.step = az0, alt1, step
        self.W, self.H = int(round((az1 - az0) / step)), int(round((alt1 - alt0) / step))

    def dirs(self, r0, r1, c0, c1):
        """unit vectors in horizon axes for a block of pixels, (rows * cols) x 3"""
        az = self.az0 + np.arange(c0, c1) * self.step
        alt = (self.alt1 - np.arange(r0, r1) * self.step)[:, None]
        ca = np.cos(alt)
        return np.stack([ca * np.cos(az), -ca * np.sin(az), np.broadcast_to(np.sin(alt), (r1 - r0, c1 - c0))],
                        -1).reshape(-1, 3)

    def rowcol(self, v):
        az = np.arctan2(-v[:, 1], v[:, 0])
        c = (az - self.az0) % (2 * np.pi)
        c = np.where(c > self.W * self.step + 0.2, c - 2 * np.pi, c) / self.step
        return (self.alt1 - np.arcsin(np.clip(v[:, 2], -1, 1))) / self.step, c


def reach(fr):
    """cosine of the angle from the middle of the picture to its corners, with a little to spare"""
    if not hasattr(fr, '_reach'):
        c = pix2vec(np.array([[0, 0], [fr.w - 1, 0], [0, fr.h - 1], [fr.w - 1, fr.h - 1]], float), fr.w, fr.h, **lens_of(fr.sol))
        fr._reach = float(np.cos(min(np.arccos(np.clip(c[:, 2].min(), -1, 1)) + rad(1.5), rad(85))))
    return fr._reach


def make_grid(frames, H, t_ref, step, alt_lo=-35.0, alt_hi=80.0):
    cs = [H @ f.R_ground(t_ref) @ [0, 0, 1.0] for f in frames if f.sol]
    az = np.unwrap([np.arctan2(-c[1], c[0]) for c in cs])
    az0, az1 = az.min() - rad(48), az.max() + rad(48)
    if az1 - az0 > 2 * np.pi:
        mid = (az0 + az1) / 2
        az0, az1 = mid - np.pi, mid + np.pi
    return Grid(az0, az1, rad(alt_lo), rad(alt_hi), step)


def project(fr, M, d, img):
    """Directions d (N x 3) -> pixels of img, and the distance to the frame edge / short side. M: camera -> axes of d."""
    cam = d @ M
    h, w = img.shape[:2]
    pix = np.full((len(cam), 2), -10.0, np.float32)
    ok = cam[:, 2] > max(0.35, reach(fr))
    p = vec2pix(cam[ok], fr.w, fr.h, **lens_of(fr.sol))
    pix[ok] = np.nan_to_num((p + 0.5) * [w / fr.w, h / fr.h] - 0.5, nan=-10)
    ex = np.minimum.reduce([pix[:, 0], w - 1 - pix[:, 0], pix[:, 1], h - 1 - pix[:, 1]]) / min(w, h)
    return pix, ex
