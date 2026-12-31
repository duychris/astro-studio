"""Milky Way pano checks on made-up data: no photos needed.

solve(): a tripod sweep over the real bright-star list (it ships with Siril) must give back the zenith.
finish(): a drawn night landscape must keep what nightscape.py promises."""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from astrostudio import nightscape, pano, panosolve, panoview  # noqa: E402
from astrostudio.panosolve import SID, Frame, Rz, rad  # noqa: E402
from astrostudio.widesolve import catalogue, vec2pix  # noqa: E402


def solve(n=7, step=28.0, alt=24.0):
    """-> frames solved of n, error of the found zenith in degrees, worst star error in arcsec"""
    cat, mag, _ = catalogue()
    rng = np.random.default_rng(3)
    ra, dec = rad(265.0), rad(22.0)
    zen = np.array([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)])
    north = np.array([0, 0, 1.0]) - zen[2] * zen
    north /= np.linalg.norm(north)
    east = np.cross(north, zen)
    w, h, f = 4140, 2760, 1610.0
    frames = []
    for i in range(n):
        az, a, t = rad(100 + step * i), rad(alt), 40.0 * i
        hor = np.cos(az) * north + np.sin(az) * east
        fwd, up = np.cos(a) * hor + np.sin(a) * zen, np.cos(a) * zen - np.sin(a) * hor
        cam = np.stack([np.cross(up, fwd), up, fwd], 1)             # camera -> ground (celestial axes at t = 0)
        R = Rz(SID * t) @ cam
        ground_up = cat @ (Rz(SID * t) @ zen)
        v = cat @ R
        k = (v[:, 2] > 0.2) & (ground_up > 0.03) & (mag < 5.6)
        xy = vec2pix(v[k], w, h, f, k1=-0.02, parity=-1, cx=6.0, cy=-12.0)       # no lens sits exactly in the middle
        m = mag[k]
        inside = (xy > 5).all(1) & (xy[:, 0] < w - 5) & (xy[:, 1] < h - 5)
        xy, m = xy[inside] + rng.normal(0, 0.3, (inside.sum(), 2)), m[inside]
        xy = xy[np.argsort(m + rng.normal(0, 0.2, len(m)))]
        if i == 3:                                                   # a town below the horizon, brighter than the stars
            xy = np.concatenate([np.c_[rng.uniform(800, 3000, 25), rng.uniform(2000, 2600, 25)], xy])
        fr = Frame(f'f{i}', t, xy, w, h)
        fr.exp = 20.0
        frames.append(fr)
    quiet = lambda *_: None  # noqa: E731
    lens, t_ref = panosolve.solve_frames(frames, f * 1.04, quiet)
    H, _spread = panosolve.horizon_frame(frames, t_ref, quiet)
    err = np.degrees(np.arccos(np.clip(H[2] @ (Rz(SID * t_ref) @ zen), -1, 1)))
    ok = [x for x in frames if x.sol]
    return len(ok), float(err), max(x.sol['resid_arcsec'] for x in ok)


def near_the_pole(faint):
    """a 50 mm lens on a star tracker: six frames along the southern Milky Way, then one of its own at the south celestial pole, where
    hardly a star is brighter than magnitude 3.5 and the Magellanic Cloud adds points that are no stars -> frames solved of 7, how far off the last one is in degrees"""
    cat, mag, _ = catalogue()
    rng = np.random.default_rng(5)
    w, h, f, frames = 3032, 2020, 4100.0, []
    for i, (ra, dec) in enumerate([(150, -58), (165, -60), (180, -62), (195, -62), (210, -60), (225, -58), (46, -79)]):
        fwd = np.array([np.cos(rad(dec)) * np.cos(rad(ra)), np.cos(rad(dec)) * np.sin(rad(ra)), np.sin(rad(dec))])
        right = np.cross(fwd, [0, 0, 1.0])
        right /= np.linalg.norm(right)
        R = np.stack([right, np.cross(right, fwd), fwd], 1) @ Rz(rad(17.0 * i))
        R[:, 0] *= np.linalg.det(R)
        v = cat @ R
        k = (v[:, 2] > 0.5) & (mag < 6.2)
        xy = vec2pix(v[k], w, h, f, k1=-0.02, parity=-1)
        inside = (xy > 5).all(1) & (xy[:, 0] < w - 5) & (xy[:, 1] < h - 5)
        xy, m = xy[inside] + rng.normal(0, 0.3, (inside.sum(), 2)), mag[k][inside]
        xy = xy[np.argsort(m + rng.normal(0, 0.3, len(m)))]
        if i == 6:                                                   # the clusters of the Large Magellanic Cloud, as bright as its stars
            xy = np.concatenate([np.c_[rng.uniform(2450, 2950, 14), rng.uniform(450, 900, 14)], xy])
        fr = Frame(f'f{i}', 90.0 * i + 900 * (i == 6), xy, w, h)
        fr.exp, fr.fwd = 60.0, fwd
        frames.append(fr)
    panosolve.solve_frames(frames, f * 1.02, lambda *_: None, faint=faint)
    last = frames[-1]
    off = float(np.degrees(np.arccos(np.clip(last.R_sky()[:, 2] @ last.fwd, -1, 1)))) if last.sol else None
    return sum(x.sol is not None for x in frames), off


def stacked_burst(rows=(24.0, 50.0), panels=5, burst=4, step=28.0):
    """Multi-frame-per-panel pano (2 rows x 5 panels x 4 exposures, 3 s burst idle, 30 s pan idle, 60 s row pause),
    with 3/4 of one panel and all 4/4 of another panel blinded by town lights.
    -> (solved, total, n_sweeps, zenith_err_deg, fallback_err_deg, stationary_raised)"""
    cat, mag, _ = catalogue()
    rng = np.random.default_rng(7)
    ra, dec = rad(265.0), rad(22.0)
    zen = np.array([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)])
    north = np.array([0, 0, 1.0]) - zen[2] * zen
    north /= np.linalg.norm(north)
    east = np.cross(north, zen)
    w, h, f, exp = 4140, 2760, 1610.0, 30.0
    frames, t = [], 0.0
    for ri, alt in enumerate(rows):
        if ri:
            t += 60.0
        for pi in range(panels):
            if pi:
                t += 30.0
            az, a = rad(100 + step * pi), rad(alt)
            hor = np.cos(az) * north + np.sin(az) * east
            fwd, up = np.cos(a) * hor + np.sin(a) * zen, np.cos(a) * zen - np.sin(a) * hor
            cam = np.stack([np.cross(up, fwd), up, fwd], 1)
            for bi in range(burst):
                R = Rz(SID * t) @ cam
                ground_up = cat @ (Rz(SID * t) @ zen)
                v = cat @ R
                k = (v[:, 2] > 0.2) & (ground_up > 0.03) & (mag < 5.6)
                xy = vec2pix(v[k], w, h, f, k1=-0.02, parity=-1, cx=6.0, cy=-12.0)
                m = mag[k]
                inside = (xy > 5).all(1) & (xy[:, 0] < w - 5) & (xy[:, 1] < h - 5)
                xy, m = xy[inside] + rng.normal(0, 0.3, (inside.sum(), 2)), m[inside]
                xy = xy[np.argsort(m + rng.normal(0, 0.2, len(m)))]
                # 3/4 of panel 1 and all 4/4 of panel 2 have town lights hiding them from blind solve
                if (ri == 0 and pi == 1 and bi >= 1) or (ri == 0 and pi == 2):
                    xy = np.concatenate([np.c_[rng.uniform(400, 3600, 25), rng.uniform(1900, 2600, 25)], xy])
                fr = Frame(f'r{ri}_p{pi}_b{bi}', t + exp / 2, xy, w, h)
                fr.exp = exp
                frames.append(fr)
                t += exp + 3.0
    quiet = lambda *_: None  # noqa: E731
    lens, t_ref = panosolve.solve_frames(frames, f * 1.04, quiet)
    n_sweeps = max(x.sweep for x in frames) + 1
    H, _ = panosolve.horizon_frame(frames, t_ref, quiet)
    err = float(np.degrees(np.arccos(np.clip(H[2] @ (Rz(SID * t_ref) @ zen), -1, 1))))
    # Fallback: artificially distinct sweeps still recover the zenith across matching exposures
    for k, x in enumerate(frames):
        x.sweep = k
    H_fb, _ = panosolve.horizon_frame(frames, t_ref, quiet)
    fb_err = float(np.degrees(np.arccos(np.clip(H_fb[2] @ (Rz(SID * t_ref) @ zen), -1, 1))))
    # Stationary frames (all pointing at the same spot) must still fail horizon_frame
    stay = []
    for k in range(8):
        fr = Frame(f's{k}', k * 33.0, frames[0].xy, w, h)
        fr.exp, fr.sweep, fr.sol = exp, 0, dict(frames[0].sol)
        stay.append(fr)
    raised = False
    try:
        panosolve.horizon_frame(stay, 0.0, quiet)
    except RuntimeError:
        raised = True
    ok = [x for x in frames if x.sol]
    return len(ok), len(frames), n_sweeps, err, fb_err, raised


def zenith_of_rows(lat=-23.0, held=1):
    """Rows of frames high over the horizon, no land in them, south of the equator, and a last pair after a long pause:
    held: EXIF orientation, 6 and 8 are upright.
    -> error of the zenith in degrees. The two sweeps once came out as opposite poles and cancelled each other"""
    from astrostudio.widesolve import pix2vec
    ra, dec = rad(200.0), rad(lat)
    zen = np.array([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)])
    north = np.array([0, 0, 1.0]) - zen[2] * zen
    north /= np.linalg.norm(north)
    east = np.cross(north, zen)
    rng = np.random.default_rng(5)
    frames, w, h, f, t = [], 3024, 2012, 4200.0, 0.0
    for alt, azs in ((70, range(0, 175, 25)), (45, range(0, 175, 25)), (55, (20, 60))):
        t += 400 if alt == 55 else 0
        for az in azs:
            z, a = rad(az), rad(alt)
            hor = np.cos(z) * north + np.sin(z) * east
            fwd, up = np.cos(a) * hor + np.sin(a) * zen, np.cos(a) * zen - np.sin(a) * hor
            fr = Frame(f'{alt}/{az}', t, np.c_[rng.uniform(0, w, 60), rng.uniform(0, h, 60) + (60 if alt == 70 else -60)], w, h)
            left = np.cross(up, fwd)
            x, y = {1: (left, up), 8: (-up, left), 6: (up, -left)}[held]        # where the left and the top of the RAW picture point
            fr.held = held
            fr.exp, fr.sol = 60.0, {'R': (Rz(SID * t) @ np.stack([x, y, fwd], 1)).tolist(), 'f': f, 'k1': 0.0,
                                    'k2': 0.0, 'parity': -1}
            frames.append(fr)
            t += 90
    panosolve.split_sweeps(frames)
    H, _ = panosolve.horizon_frame(frames, frames[0].t, lambda *_: None)
    return float(np.degrees(np.arccos(np.clip(H[2] @ zen, -1, 1))))


def views():
    """panoview.py on a drawn scene -> facts about every projection"""
    cg = panosolve.Grid(rad(20), rad(240), rad(-35), rad(90), rad(0.2))
    ok = np.zeros((cg.H, cg.W), bool)
    ok[int(20 / .2):int(120 / .2), 40:-40] = True                             # altitude 70 down to -30
    sc = {'centre': [np.cos(rad(130)) * .8, -np.sin(rad(130)) * .8, .6], 'top': 70.0}
    out = {}
    for proj in panoview.PROJ:
        v, _ = panoview.plan(cg, ok, sc, {'proj': proj}, rad(1 / 60))
        c, _ = panoview.plan(cg, ok, sc, {'proj': proj, 'left': .5}, rad(1 / 60))
        a, _ = panoview.plan(cg, ok, sc, {'proj': proj, 'frame': 'all'}, rad(1 / 60))
        s = v.scaled(v.step * v.W / 400)
        d = s.dirs(0, s.H, 0, s.W)
        out[proj] = {'filled': float(panoview.covers(cg, ok, s).mean()), 'cut': c.W * c.step / (v.W * v.step),
                     'all': float(panoview.covers(cg, ok, a.scaled(a.step * a.W / 400)).mean()), 'mp': v.W * v.H / 1e6,
                     'unit': float(np.nanmax(np.abs(np.linalg.norm(d, axis=-1) - 1))),
                     # to the right of the middle is a larger azimuth, up is higher: nothing is mirrored
                     'way': bool(np.cross(d[s.H // 2, s.W // 2], d[s.H // 2, s.W // 2 + 40])[2] < 0)}
    lev = [panoview.plan(cg, ok, sc, {'proj': 'equirect', 'frame': 'all', 'roll': r}, rad(.05))[0] for r in (0, 10)]
    # roll to the right: a point right of the middle that was level now lies lower in the picture
    e = [np.degrees(np.arcsin(v.dirs(v.H // 2, v.H // 2 + 1, v.W - 200, v.W - 199)[0, 0, 2])) for v in lev]
    return out, e


def free():
    """the window that is dragged by hand -> {what: worst error}, in pixels or degrees"""
    cg = panosolve.Grid(rad(20), rad(240), rad(-35), rad(90), rad(0.2))
    ok = np.zeros((cg.H, cg.W), bool)
    ok[int(20 / .2):int(120 / .2), 40:-40] = True
    sc = {'centre': [np.cos(rad(130)) * .8, -np.sin(rad(130)) * .8, .6], 'top': 70.0}
    out = {k: 0. for k in ('there and back', 'fov', 'same picture', 'turned: still straight', 'turned: looks there')}
    for proj in panoview.PROJ:
        base = {'proj': proj, 'roll': 4., 'pitch': -3.}
        v, _ = panoview.plan(cg, ok, sc, base, rad(1 / 60))
        s = v.scaled(v.step * v.W / 200)
        d = s.dirs(0, s.H, 0, s.W)
        x, y = s.pixels(d.reshape(-1, 3))
        gy, gx = np.mgrid[0:s.H, 0:s.W]
        e = np.hypot(x - gx.ravel(), y - gy.ravel())
        out['there and back'] = max(out['there and back'], float(np.nanmax(e)), float(np.isfinite(e).mean() < .9))
        m = v.middle()
        a, b = panoview.fov(v)
        w, h = panoview.extent(proj, m[1], a, b)
        out['fov'] = max(out['fov'], abs(np.degrees(w - v.W * v.step)), abs(np.degrees(h - v.H * v.step)))
        # taking hold of the picture must not change it
        f, _ = panoview.plan(cg, ok, sc, {**base, 'frame': 'free', 'size': [v.W * v.step, v.H * v.step], 'at': list(m)}, rad(1 / 60))
        fs = f.scaled(f.step * f.W / 200)
        q = fs.dirs(0, 1, 0, 1)[0, 0] @ d[0, 0], fs.dirs(fs.H - 1, fs.H, fs.W - 1, fs.W)[0, 0] @ d[-1, -1]
        out['same picture'] = max(out['same picture'], *(float(np.degrees(np.arccos(np.clip(k, -1, 1)))) for k in q))
    for az, roll, pitch, to in ((.3, 4., -3., 1.7), (2., -20., 12., -2.6), (1., 0., 0., 2.), (0., 30., 0., 3.1)):
        a, r, p = panoview.steer(az, roll, pitch, to)
        T, U = panoview._turn(az, roll, pitch), panoview._turn(a, r, p)
        out['turned: still straight'] = max(out['turned: still straight'], float(np.degrees(np.arccos(np.clip(T[2] @ U[2], -1, 1)))))
        f = [k.T @ np.array([np.cos(z), -np.sin(z), 0]) for k, z in ((T, to), (U, a))]
        out['turned: looks there'] = max(out['turned: looks there'], float(np.degrees(np.arccos(np.clip(f[0] @ f[1], -1, 1)))))
    return out


def auto_horizon():
    """What the app chooses by itself, for a low band and for rows up to the zenith -> lowest altitude in the middle of the
    picture, degrees: the horizon must stay in it"""
    out = []
    for top in (40, 90):
        cg = panosolve.Grid(rad(20), rad(320), rad(-35), rad(90), rad(0.2))
        ok = np.zeros((cg.H, cg.W), bool)
        ok[int((90 - top) / .2):int(105 / .2), 40:-40] = True                 # down to -15
        sc = {'centre': [np.cos(rad(170)) * .7, -np.sin(rad(170)) * .7, .7], 'top': float(top)}
        v, _ = panoview.plan(cg, ok, sc, {}, rad(1 / 60))
        out.append(float(np.degrees(np.arcsin(v.dirs(v.H - 1, v.H, v.W // 2, v.W // 2 + 1)[0, 0, 2]))))
    return out


def pits():
    """close_pits(): a square pit is drawn over, a valley and a step stay. -> worst error in degrees of each"""
    x = np.arange(900)
    hills = 500 + 15 * np.sin(x / 70)
    pit = hills.copy()
    pit[300:350] += 18
    step = hills + 20 * (x > 600)
    return [float(np.abs(pano.close_pits(a, 0.1) - b).max() * 0.1) for a, b in ((pit, hills), (hills, hills), (step, step))]


def ridge(gap=pano.GAP):
    """The east six minutes later: the lowest sky was still behind the ridge when the only frame was taken. -> darkest spot
    just over the ridge and brightest just under it, sky = 1. The ridge must not show a second time over itself"""
    from astrostudio.widesolve import pix2vec
    lat, a, z, w, h = rad(23), rad(15), rad(90), 600, 400
    zen, north = np.array([np.cos(lat), 0, np.sin(lat)]), np.array([-np.sin(lat), 0, np.cos(lat)])
    H = np.stack([north, np.cross(zen, north), zen])
    fwd = np.array([np.cos(a) * np.cos(z), -np.cos(a) * np.sin(z), np.sin(a)])
    up = np.array([-np.sin(a) * np.cos(z), np.sin(a) * np.sin(z), np.cos(a)])
    Rh = np.stack([np.cross(fwd, up), up, fwd], 1)
    f = Frame('east', -360.0, None, w, h)
    f.exp, f.sol = 20.0, {'R': (Rz(SID * f.t) @ H.T @ Rh).tolist(), 'f': 420.0, 'k1': 0.0, 'k2': 0.0, 'parity': 1}
    y, x = np.mgrid[0:h, 0:w]
    v = pix2vec(np.c_[x.ravel(), y.ravel()].astype(float), w, h, 420.0) @ Rh.T
    img = np.repeat(np.where(v[:, 2] < np.sin(rad(10)), 200.0, 1000.0).reshape(h, w, 1), 3, 2).astype(np.float32)
    cg = panosolve.make_grid([f], H, 0.0, rad(.1))
    row = int(round((np.degrees(cg.alt1) - 10) / .1))
    lay = pano.Layout(cg, np.full(cg.W, row), np.zeros((cg.H, cg.W), np.float32), np.full(cg.W, .1, np.float32), [])
    pic = panoview.View('equirect', 0.0, 0.0, np.eye(3), rad(80), rad(14), rad(.05), 400, 160)
    out, _, _ = pano.render_view([f], H, 0.0, lay, np.zeros(3), pic, lambda f: img, gap=gap)
    alt = 14 - (np.arange(160) + .5) * .05
    q = out[:, 100:300, 1] / 1000
    return float(q[(alt > 10.4) & (alt < 11.9)].min()), float(q[(alt < 9.6) & (alt > 7)].max())


def same_as_before(n=5):
    """render_view() with the plain projection against render(), on drawn frames: they must agree"""
    rng = np.random.default_rng(1)
    base = cv2.GaussianBlur(rng.random((400, 600, 3)).astype(np.float32), (0, 0), 6) * 4000
    frames = []
    for i in range(n):
        a, z = rad(20), rad(60 + 30 * i)
        fwd, up = np.array([np.cos(a) * np.cos(z), -np.cos(a) * np.sin(z), np.sin(a)]), np.array(
            [-np.sin(a) * np.cos(z), np.sin(a) * np.sin(z), np.cos(a)])
        f = Frame(str(i), 30.0 * i, None, 600, 400)
        f.sol = {'R': np.stack([np.cross(fwd, up), up, fwd], 1).tolist(), 'f': 420.0, 'k1': 0.0, 'k2': 0.0, 'parity': 1}
        f.exp = 20.0
        frames.append(f)
    H, t0, coef = np.eye(3), 60.0, np.zeros(3)
    cg = panosolve.make_grid(frames, H, t0, rad(.2))
    lay = pano.Layout(cg, np.full(cg.W, int(75 / .2)), np.zeros((cg.H, cg.W), np.float32), np.ones(cg.W, np.float32), [])
    g = panosolve.Grid(rad(60), rad(180), rad(-5), rad(35), rad(.1))
    a = pano.render(frames, H, t0, lay, coef, g, lambda f: base)
    v = panoview.View('equirect', 0.0, 0.0, np.eye(3), rad(60) - rad(.05), rad(35) + rad(.05), rad(.1), g.W, g.H)
    b = pano.render_view(frames, H, t0, lay, coef, v, lambda f: base, gap=0)
    both = a[2] & b[2]
    return float(np.abs(a[0] - b[0])[both].max() / base.max()), float(np.abs(a[1] - b[1])[both].max()), float(both.mean())


def chosen():
    """keep, drop and photos left out, on five overlapping photos that are each one plain colour; and the quick way of drawing
    -> {what: worst error, or how much is wrong}"""
    h, w = 400, 600
    frames, tone = [], {}
    for i in range(5):
        a, z = rad(20), rad(60 + 30 * i)
        fwd, up = np.array([np.cos(a) * np.cos(z), -np.cos(a) * np.sin(z), np.sin(a)]), np.array(
            [-np.sin(a) * np.cos(z), np.sin(a) * np.sin(z), np.cos(a)])
        f = Frame(str(i), 0.0, None, w, h)
        f.sol = {'R': np.stack([np.cross(fwd, up), up, fwd], 1).tolist(), 'f': 420.0, 'k1': 0.0, 'k2': 0.0, 'parity': 1}
        f.exp = 20.0
        frames.append(f)
        tone[f.name] = np.full((h, w, 3), 100.0 * (i + 1), np.float32)
    H, coef = np.eye(3), np.zeros(3)
    cg = panosolve.make_grid(frames, H, 0.0, rad(.2))
    lay = pano.Layout(cg, np.full(cg.W, int(75 / .2)), np.zeros((cg.H, cg.W), np.float32), np.ones(cg.W, np.float32), [])
    v = panoview.View('equirect', 0.0, 0.0, np.eye(3), rad(60), rad(35), rad(.1), 1800, 250)
    draw = lambda **k: pano.render_view(frames, H, 0.0, lay, coef, v, lambda f: tone[f.name], gap=0, **k)  # noqa: E731
    plain, _, cov = draw()
    full, none = np.ones((h, w), np.float32), np.zeros((h, w), np.float32)
    drop, keep = {'2': np.dstack([full, none])}, {'2': np.dstack([none, full])}
    mine = draw(skip=['0', '1', '3', '4'])                       # only '2' where it reaches, the others round it
    out, alone, keeps = draw(marks=drop), draw(skip=['2']), draw(marks=keep)
    inner = cv2.erode((np.abs(mine[0][..., 0] - 300) < .5).astype(np.uint8), np.ones((25, 25), np.uint8)) > 0
    others = np.abs(plain[..., 0] - 300) > 1                     # somebody else is there too
    parts = {}
    draw(parts=parts)
    sky, al = parts['sky']
    return {'keep: only that photo': float(np.abs(keeps[0][..., 0] - 300)[inner].max()),
            'drop: nothing of it where others are': float(np.abs(out[0] - alone[0])[others & inner].max()),
            'left out: no hole where it was alone': float((cov & ~alone[2]).mean()),
            'drop: no hole either': float((cov & ~out[2]).mean()),
            'nothing chosen: nothing changes': float(np.abs(draw(marks={}, skip=())[0] - plain).max()),
            'the quick way draws the same': float(np.percentile(np.abs(draw(lean=True)[0] - plain)[cov], 99.9)) / 500,
            'the sky by itself': float(np.abs(sky - plain)[(al > .999) & (v.y1 - np.arange(v.H) * v.step > rad(18))[:, None]].max())}


def levelled():
    """points on a horizon that lies crooked -> degrees they are off afterwards, and how far the view turned away"""
    rng, worst, turned = np.random.default_rng(2), 0., 0.
    for roll, pitch, n in ((7, -4, 9), (-12, 9, 4), (3, 0, 2)):
        T = panoview._turn(1.0, roll, pitch)                      # the horizon the user sees lies level in this one
        z = np.linspace(-.9, .9, n) + rng.normal(0, .05, n)
        pts = np.stack([np.cos(z), -np.sin(z), np.zeros(n)], -1) @ T
        az, r, p, off = panoview.level(1.0, 0.0, 0.0, pts)
        U = panoview._turn(az, r, p)
        worst = max(worst, float(np.degrees(np.abs(np.arcsin(np.clip(pts @ U[2], -1, 1)) - np.arcsin(np.clip(pts @ U[2], -1, 1)).mean()).max())))
        turned = max(turned, abs(float(np.degrees((az - 1.0 + np.pi) % (2 * np.pi) - np.pi))))
    return worst, turned


def layer_file(tmp):
    """a 16-bit picture with a see-through part, written and read back -> same, and as other programs see it"""
    from PIL import Image

    from astrostudio import panophotos
    rng = np.random.default_rng(6)
    a = rng.integers(0, 65536, (301, 407, 4), dtype=np.uint16)
    f = Path(tmp) / 'layer.tif'
    panophotos.write_layer(f, 407, 301, lambda y0, y1: a[y0:y1])
    b = cv2.imdecode(np.fromfile(str(f), np.uint8), cv2.IMREAD_UNCHANGED)
    with Image.open(f) as im:
        info = im.mode, im.size, len(im.info.get('icc_profile') or b'') > 100
    panophotos.write_layer(f, 407, 301, lambda y0, y1: a[y0:y1, :, :3], alpha=False)
    c = cv2.imdecode(np.fromfile(str(f), np.uint8), cv2.IMREAD_UNCHANGED)
    return bool((b[..., [2, 1, 0, 3]] == a).all()), info == ('RGBA', (407, 301), True), bool((c[..., ::-1] == a[..., :3]).all())


def scene(w=1600, seed=1):
    """Linear night landscape and its sky mask: town glow on one side, a bright band, a dark ridge, and mist that is
    as bright as the sky behind it, through which the mask makes a jump."""
    h = w // 2
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) / w
    sky = 0.010 + 0.020 * np.exp(-(0.30 - y).clip(0) / 0.06) * (0.4 + x)
    sky += 0.008 * np.exp(-((y - 0.12 - 0.1 * (x - 0.5)) / 0.025) ** 2)
    rgb = np.dstack([sky * 1.1, sky, sky * 0.85])
    ridge = 0.30 - 0.05 * np.sin(x * 9) * (x < 0.6)
    land = y > ridge
    mist = land & (x >= 0.6)
    rgb[land & ~mist] = (0.0022, 0.0020, 0.0016)
    mask = (~land).astype(np.float32)
    mask[mist & (x < 0.75) & (y < ridge + 0.04)] = 1                # same mist, called sky in one part
    stars = np.zeros((h, w), np.float32)
    n = 1200
    stars[rng.integers(0, int(0.24 * w), n), rng.integers(0, w, n)] = rng.pareto(1.6, n).clip(0, 60) * 0.02
    rgb = rgb + cv2.GaussianBlur(stars, (0, 0), w / 1600)[..., None] * ~land[..., None]
    rgb = rgb + rng.normal(0, 0.0006, rgb.shape)
    return np.clip(rgb + nightscape.PEDESTAL, 0, 1).astype(np.float32), mask, land, mist


def finish():
    rgb, mask, land, mist = scene()
    h, w = mask.shape
    y = nightscape.finish(rgb, mask, {})
    L = y.mean(2)
    med = lambda a, m: float(np.median(a[m]))  # noqa: E731
    yy, xx = np.mgrid[0:h, 0:w] / w
    ridge = 0.30 - 0.05 * np.sin(xx * 9)
    above = (xx < 0.55) & (yy < ridge - 0.004) & (yy > ridge - 0.02)
    below = (xx < 0.55) & (yy > ridge + 0.004) & (yy < ridge + 0.02)
    step = [med(L, mist & (abs(yy - 0.32) < 0.01) & (xx > a) & (xx < a + 0.02)) for a in (0.725, 0.755)]
    top = (yy < 0.05) & (xx < 0.5)
    glow = lambda a: med(a, (yy > 0.2) & (yy < 0.24) & (xx > 0.8)) / med(a, top)  # noqa: E731
    half = nightscape.finish(cv2.resize(rgb, (w // 2, h // 2), interpolation=cv2.INTER_NEAREST),
                             cv2.resize(mask, (w // 2, h // 2), interpolation=cv2.INTER_NEAREST), {})
    full_small = cv2.resize(y, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    up = nightscape.finish(rgb, mask, {'ground_ev': 1.0})
    deep = land & ~mist & (yy > 0.45)
    c = [med(y[..., i], top) for i in range(3)]
    return {'sky': med(L, top), 'colour': c, 'ridge': med(L, below) / med(L, above), 'mist step': abs(step[1] - step[0]),
            'glow': (glow(nightscape.finish(rgb, mask, {'haze': 0.0}).mean(2)), glow(L)),
            'preview': float(np.median(abs(cv2.GaussianBlur(half, (0, 0), 4) - cv2.GaussianBlur(full_small, (0, 0), 4)))),
            'land slider': med(up.mean(2), deep) / med(L, deep),
            'sky kept': abs(med(up.mean(2), top) - med(L, top)), 'range': (float(y.min()), float(y.max())),
            'finite': bool(np.isfinite(y).all())}


if __name__ == '__main__':
    print(finish())
    print(solve())
    print(stacked_burst())
    print(near_the_pole(False), near_the_pole(True))
    print(zenith_of_rows(), views(), same_as_before())
    if len(sys.argv) > 1:
        a, m, *_ = scene()
        cv2.imwrite(sys.argv[1], (nightscape.finish(a, m, {}) * 255).astype(np.uint8)[..., ::-1])


def colours():
    """match_colours on made-up numbers: 12 frames of one sky, each with its own tint, brightness and sloping glow, a lens that
    loses red in the corners, noise, and cloud over a tenth of the spots. -> what is left between frames, what became of the sky"""
    from astrostudio import pano
    rng = np.random.default_rng(4)
    m, n = 900, 12
    az, al = rng.uniform(0, 2.4, m), rng.uniform(.1, 1.2, m)
    d = np.stack([np.cos(al) * np.cos(az), np.cos(al) * np.sin(az), np.sin(al)], -1)
    sky = np.stack([.5 * d[:, 0], .2 * d[:, 2], -.4 * d[:, 0] + .3 * d[:, 1]], -1)                       # a town on one side
    L, xy, r2 = np.full((n, m, 3), np.nan), np.zeros((n, m, 2)), np.zeros((n, m))
    for k in range(n):
        x, y = (az - .2 * k - .1) / .45, (al - (.4 if k % 2 else .85)) / .45
        xy[k], r2[k] = np.stack([x, y], -1), np.clip((x * x + y * y) / 2, 0, 1)
        on = (np.abs(x) < 1) & (np.abs(y) < 1)
        tint = rng.normal(0, .05, 3) + np.stack([x, y], -1) @ rng.normal(0, .04, (2, 3))
        v = sky + tint + np.outer(r2[k], [-.06, 0, .02]) + rng.normal(0, .004, (m, 3))
        v[rng.random(m) < .1] += .4
        L[k, on] = v[on]
    (own, lens, wide), bad = pano.solve_colours(L, xy, r2, d)
    fix = np.stack([pano._lean(xy[k], r2[k]) @ np.concatenate([own[k], lens], 1).T - pano._broad(d) @ wide.T for k in range(n)])
    now, was = np.nanmedian(L + fix, 0), np.nanmedian(L, 0)
    ok = np.isfinite(L).all(2).sum(0) >= 2
    shift = np.linalg.lstsq(pano._broad(d[ok]), (now - was)[ok], rcond=None)[0]
    left = np.nanmedian(np.abs(L + fix - now)[:, ok])
    return {'frames agree': float(left), 'and did not before': float(np.nanmedian(np.abs(L - was)[:, ok])),
            'the sky as a whole keeps its colour': float(np.abs(pano._broad(d[ok]) @ shift).mean()), 'told': bad}


def burnt():
    """a burnt lamp gets one factor for all three colours, a dim one its own"""
    from types import SimpleNamespace

    from astrostudio import pano
    f = SimpleNamespace(even=(np.array([[.1, 0, 0], [0, 0, 0], [-.1, 0, 0]]), np.zeros((3, 2)), np.zeros((3, 9))))
    k = pano.lift(f, np.full((2, 2), 50.), (101, 101), np.tile([1., 0, 0], (2, 1)), np.array([[1., 1, 1], [.1, .1, .1]]), 1.)
    return float(np.ptp(k[0])), float(np.ptp(k[1]))
