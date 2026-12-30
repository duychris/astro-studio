"""Trees before the sky (seethrough.py), with a known answer: a drawn landscape under a turning sky, shot from a tripod and from a
star tracker. Run by run_gate.py; alone: python -s gate/seethrough_synthetic.py"""
import json
import sys
import tempfile
import types
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

W, H, N, STEP = 900, 600, 10, 130.          # size, frames, seconds between them


def _sol():
    a, d = np.radians(266.), np.radians(-24.)
    z = np.array([np.cos(d) * np.cos(a), np.cos(d) * np.sin(a), np.sin(d)])
    y = np.array([-np.sin(d) * np.cos(a), -np.sin(d) * np.sin(a), np.cos(d)])
    return {'R': np.stack([np.cross(y, z), y, z], 1).tolist(), 'f': 300., 'k1': 0., 'k2': 0., 'parity': -1, 'w': W // 2, 'h': H // 2}


def _scene():
    """-> sky, share of the sky that comes through the land, light of the land; the boxes looked at"""
    rng = np.random.default_rng(11)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    sky = (.03 + .012 * y / H + .012 * np.exp(-((x - 520 + .3 * y) / 90) ** 2))[..., None] * np.float32([1, 1.1, .95])
    pts = np.zeros((H, W), np.float32)
    at = (rng.random((900, 2)) * [W, H]).astype(int)
    pts[at[:, 1], at[:, 0]] = 10 ** rng.uniform(-.8, .8, len(at))
    smooth = sky
    sky = sky + cv2.GaussianBlur(pts, (0, 0), 1.1)[..., None]
    t = np.ones((H * 2, W * 2), np.float32)                                     # drawn twice as large: thin branches
    ridge = lambda q: 470 + 18 * np.sin(q / 90)  # noqa: E731
    far = np.array([[q * 2, 2 * (430 + .25 * abs(q - 760))] for q in range(600, W + 1, 5)] + [[2 * W, 2 * H], [1200, 2 * H]], np.int32)
    cv2.fillPoly(t, [far], .8)                                                  # a mountain in haze, nearly as bright as the sky
    near = np.array([[q * 2, 2 * ridge(q)] for q in range(0, W + 1, 5)] + [[2 * W, 2 * H], [0, 2 * H]], np.int32)

    def branch(px, py, a, ln, th):
        qx, qy = px + ln * np.cos(a), py - ln * np.sin(a)
        cv2.line(t, (int(px), int(py)), (int(qx), int(qy)), 0., max(1, int(th)), cv2.LINE_AA)
        if ln > 16:
            for da in (rng.uniform(.25, .6), -rng.uniform(.25, .6)):
                branch(qx, qy, a + da, ln * rng.uniform(.68, .82), th * .66)
    branch(500, 950, np.pi / 2, 190, 22)
    cv2.fillPoly(t, [near], 0.)
    t = cv2.resize(t, (W, H), interpolation=cv2.INTER_AREA)
    land = np.zeros((H, W, 3), np.float32) + [.0025, .0035, .0015]
    land += rng.normal(0, 3e-4, (H, W, 1)).astype(np.float32)
    land[t > .5] = 0
    haze = (y > 430) & (x > 600) & (np.abs(t - .8) < .02)
    land[haze] = .8 * smooth[haze]                                              # haze is light of its own: no star comes through a mountain
    t[haze] = 0.
    land[520:540, 640:660] = (.3, .25, .1)                                      # a lamp on the ground
    return sky.astype(np.float32), t, land, haze


def _shoot(tmp, tracker):
    """the frames, the stacks the camera step would hand on, the painted land, the right answer"""
    from astrostudio import seethrough, stages_camera
    sky, t, land, haze = _scene()
    sol, times = _sol(), np.arange(N) * STEP
    ref = N // 2
    note = {'files': [str(tmp / f'{i:02d}.nef') for i in range(N)], 't': times.tolist(), 'w': W, 'h': H, 'orient': None,
            'maps': [{'H': np.eye(3).tolist(), 'c': np.zeros((3, 2)).tolist(), 'deg': 1}] * N}
    (tmp / 'frames.json').write_text(json.dumps(note), encoding='utf-8')
    sh = seethrough.Shots(tmp / 'frames.json', [W, H, 0, 0], W, H, sol, Path(note['files'][0]))
    flip = lambda p: np.stack([p[:, 0], H - 1 - p[:, 1]], 1)  # noqa: E731
    if not tracker:                                                             # the stars move through the frames
        sh.maps = [lambda p, i=i: flip(sh.land(flip(p), times[ref] - times[i])) for i in range(N)]
    look = lambda a, fn, m=cv2.INTER_CUBIC: cv2.remap(a, *cv2.split(sh.field(fn, (0, H))), m, borderMode=cv2.BORDER_REPLICATE)  # noqa: E731
    rng = np.random.default_rng(5)
    frames, sight = [], []
    for i in range(N):
        if tracker:                                                             # the land moves
            q = [look(v, lambda p: sh.land(p, times[ref] - times[i]), cv2.INTER_LINEAR) for v in (t, land)]
            f = sky * q[0][..., None] + q[1] * (1 - (q[0] > .9)[..., None])
        else:
            q = [t, land]
            f = look(sky, lambda p: sh.land(p, times[i] - times[ref])) * t[..., None] + land * (1 - (t > .9)[..., None])
        sight.append((q[0], f.copy()))
        frames.append((f + rng.normal(0, 8e-4, f.shape)).astype(np.float32))
    stages_camera.one_light = lambda note_, home, f, d: np.flipud(frames[int(Path(f).stem)]).transpose(2, 0, 1).copy()
    still = np.mean(frames, 0, dtype=np.float32)
    on_stars = np.stack([sh.light(i, (0, H))[0] for i in range(N)])
    a = np.sort(on_stars, 0)[2:-2].mean(0)
    p = (cv2.morphologyEx((sight[0][0] < .9).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((45, 45), np.uint8)))     # the crown painted whole
    m = 1 - cv2.GaussianBlur(cv2.dilate(p, np.ones((9, 9), np.uint8)).astype(np.float32), (0, 0), 2)
    return sh, a.astype(np.float32), still, m, sight, haze, ref


def run(check, only=''):
    from astrostudio import camera, lens, seethrough, stages_camera, stages_milkyway
    from astropy.io import fits
    keep = stages_camera.one_light
    with tempfile.TemporaryDirectory(prefix='gate_see_') as d:
        d = Path(d)
        try:
            for name, tracker in (('tripod', False), ('tracker', True)):
                if only and name != only:
                    continue
                tmp = d / name
                tmp.mkdir()
                sh, a, still, m, sight, haze, ref = _shoot(tmp, tracker)
                said = []
                ctx = types.SimpleNamespace(work=tmp, log=said.append)
                drift, way = sh.land_drift(m)
                check(f'trees, {name}: how it was shot is seen from the frames', (drift > .8 * way) == tracker and way > 40, f'land {drift:.1f}, stars {way:.1f} px')
                got = seethrough.rebuild(ctx, sh, a, still, m)
                check(f'trees, {name}: rebuilt', got is not None, ' | '.join(said))
                if got is None:
                    continue
                out, share = got
                k = next((int(Path(w).stem) for s in said for w in s.replace(',', ' ').split() if w.endswith('.nef')), ref) if tracker else ref
                t, truth = sight[k]
                crown = cv2.dilate((t < .6).astype(np.uint8), np.ones((31, 31), np.uint8)) > 0
                crown[430:] = False
                was = a if tracker else stages_milkyway.with_land(a, still, m)
                off = lambda v: float(np.abs(cv2.GaussianBlur(v, (0, 0), 1) - cv2.GaussianBlur(truth, (0, 0), 1)).mean(2)[crown].mean()) / .035  # noqa: E731
                now, old = off(out), off(was)
                check(f'trees, {name}: sky and branches as they were', now < .06 and now < .6 * old, f'{100 * now:.1f} % off, before {100 * old:.1f} %')
                e = np.abs(share - t)
                check(f'trees, {name}: branches are land, gaps are sky', e[crown].mean() < .1 and share[crown & (t > .99)].mean() > .93 and share[crown & (t < .02)].mean() < .15,
                      f'{e[crown].mean():.3f}; gaps {share[crown & (t > .99)].mean():.2f}, branches {share[crown & (t < .02)].mean():.2f}')
                ground = cv2.erode((t < .02).astype(np.uint8), np.ones((25, 25), np.uint8)) > 0
                ground[:500] = False
                check(f'trees, {name}: ground and lamp are land', share[ground].max() < .02, f'{share[ground].max():.3f}')
                lamp = np.abs(out[ground] - truth[ground]).mean() / truth[ground].mean()
                check(f'trees, {name}: ground keeps its light', lamp < .25, f'{lamp:.3f}')
                if not tracker:
                    deep = cv2.erode(haze.astype(np.uint8), np.ones((21, 21), np.uint8)) > 0
                    check('trees, tripod: a mountain in haze is land', share[deep].mean() < .2, f'{share[deep].mean():.2f}')
                far = cv2.dilate((m < .99).astype(np.uint8), np.ones((3, 3), np.uint8), iterations=90) == 0
                check(f'trees, {name}: nothing changes away from the land', far.any() and np.array_equal(out[far], a[far]) and share[far].min() == 1)
                check(f'trees, {name}: nothing is left on the disk', not (tmp / 'see_through').exists())
                eased(check, name, seethrough, ctx, sh, a, still, m, out, truth, off)
                sh.sol = None
                check(f'trees, {name}: stars not recognised, the older way is taken', seethrough.rebuild(ctx, sh, a, still, m) is None)
        finally:
            stages_camera.one_light = keep
        edge(check)
        if not only or only == 'tripod':
            beams(check, seethrough)
            foggy(check, seethrough)
        patched(check, seethrough)
        # points of the upright picture against a file turned upright by the camera step
        rng = np.random.default_rng(1)
        for o in (None, 3, 6, 8):
            v = rng.random((3, 40, 64)).astype(np.float32)
            f = d / f'o{o}.fits'
            fits.writeto(f, v)
            camera.upright_fits(str(f), o)
            up = np.flip(fits.getdata(f, memmap=False), 1)
            hh, ww = up.shape[1:]
            note = {'files': ['a', 'b', 'c'], 't': [0, 1, 2], 'w': 64, 'h': 40, 'orient': o, 'maps': []}
            (d / 'n.json').write_text(json.dumps(note), encoding='utf-8')
            sh = seethrough.Shots(d / 'n.json', [ww, hh, 5, 3], ww - 9, hh - 7, None)
            p = np.stack([rng.integers(0, ww - 9, 50), rng.integers(0, hh - 7, 50)], 1).astype(float)
            q = sh._to_file(p)
            i, j = q.astype(int), p.astype(int)
            check(f'trees: a camera held as {o} finds its points', sh.fits() and np.array_equal(v[:, i[:, 1], i[:, 0]], up[:, j[:, 1] + 3, j[:, 0] + 5])
                  and np.allclose(sh._from_file(q), p))


def eased(check, name, seethrough, ctx, sh, a, still, m, out, truth, off):
    """projects made since 2026-12-25: a scrap of cloud only the older stack has goes, the join is led over"""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    open_ = cv2.erode((m > .99).astype(np.uint8), np.ones((3, 3), np.uint8), iterations=int(.05 * W)) > 0
    rows = np.flatnonzero(open_[:, :30].all(1) & (y[:, 0] > 380))
    r0 = int(rows[len(rows) // 2])
    scrap = np.exp(-((y - r0) / 6) ** 2 - (x / 14) ** 2)[..., None] * .03
    got = seethrough.rebuild(ctx, sh, a + scrap, still, m, ease=True)[0]
    check(f'trees, {name}, eased: as good as before', off(got) < 1.1 * off(out) + .005, f'{100 * off(got):.1f} % off, {100 * off(out):.1f} %')
    wide = [cv2.GaussianBlur(v, (0, 0), 12)[(y < r0 - 60) & open_] for v in (got, a, truth)]
    e = [float(np.percentile(np.abs(v / wide[2] - 1), 99)) for v in wide[:2]]
    check(f'trees, {name}, eased: the open sky is not led astray', e[0] < e[1] + .01, f'{100 * e[1]:.1f} % off, now {100 * e[0]:.1f} %')
    level = seethrough.rebuild(ctx, sh, a, still, m, ease=True, even=True)
    check(f'trees, {name}, corners evened out: as good as before', level is not None and off(level[0]) < 1.1 * off(out) + .005, f'{100 * off(level[0]):.1f} % off, {100 * off(out):.1f} %')
    left = float(np.median((got - a)[r0 - 5:r0 + 6, :10])) / float(np.median(scrap[r0 - 5:r0 + 6, :10]))
    check(f'trees, {name}, eased: a scrap of cloud of a few frames goes', left < .25, f'{100 * left:.0f} % left')


def beams(check, seethrough):
    """beams with light on them in a corner the lens makes dark (Fujifilm X-T5, 18 mm): the sky between them is all sky, they are none"""
    from astrostudio import milkyway
    w, h = 2000, 1336
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.hypot(x - w / 2, y - h / 2) / np.hypot(w / 2, h / 2)
    lens_ = 1 - .74 * r ** 2.5
    t, light = np.ones((h, w), np.float32), np.zeros((h, w), np.float32)
    for k in range(5):                                                          # two faces each, one lit
        q = y - (90 + 125 * k) + .45 * (x - 1560 - 60 * k)
        on = x > 1560 + 60 * k
        for a, b, v in ((-24, 0, .3), (0, 24, .17)):
            s = (q >= a) & (q < b) & on
            t[s], light[s] = 0, v
    t[h - 90:], light[h - 90:] = 0, .08
    t, light = (cv2.GaussianBlur(v, (0, 0), 1.2) for v in (t, light))
    lum = (.03 * (t * (1 + .3 * y / h) + light) * lens_ + np.random.default_rng(2).normal(0, 1.5e-4, (h, w))).astype(np.float32)
    m = 1 - cv2.dilate((t < .5).astype(np.uint8), np.ones((15, 15), np.uint8)).astype(np.float32)
    g = milkyway.lens_shade(lum, m)
    n = np.ones((7, 7), np.uint8)
    gap, wood = (cv2.erode((v & (y < h - 200) & (x > 1500)).astype(np.uint8), n) > 0 for v in (t > .99, (t < .01) & (light > .28)))
    was, now = seethrough.through(lum, m)[1], seethrough.through(lum, m, g)[1]
    low = lambda v: float(np.percentile(v[gap], 1))  # noqa: E731
    check('trees: open sky between beams in a dark corner is sky', low(now) > .95 and low(was) < .9, f'{low(now):.2f}, before {low(was):.2f}')
    b = np.ones((300, 400), np.float32)                                         # a bright strip of cloud, a lamp on dark land
    b[150:] = .1
    b += .8 * np.exp(-((np.mgrid[0:300, 0:400][0] - 80) / 12.) ** 2)
    b[200:206, 100:108] = 3
    q = seethrough._glow(b, b > 1.35)
    check('trees: a bright cloud is no lamp', bool(q[80, 200]) and not q[202, 103])
    check('trees: a lit beam lets no sky through', float(now[wood].mean()) < .03 and float(was[wood].mean()) > .06, f'{float(now[wood].mean()):.3f}, before {float(was[wood].mean()):.3f}')


def foggy(check, seethrough):
    """a town under lit fog between two ridges, painted as land: its lamps are no stars, the fog stays land (Nikon D4, 2026-12-30)"""
    w, h = 1600, 1066
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    g = np.random.default_rng(7)
    sky = .02 * (1 + .25 * y / h)
    far = np.interp(x[0], [0, 420, 620, 900, 1150, w], [430, 560, 640, 645, 600, 560])                 # the outline: ridge, open valley, ridge
    slope = np.interp(x[0], [0, 500, w], [700, 760, 1010])                                              # dark land in front
    land = y > far
    haze = land & (y > 640)
    lum = np.where(land, .8 * sky, sky)
    glow = .02 * (1.3 + 3.2 * np.exp(-((x - 980) / 330) ** 2 - ((y - 820) / 110) ** 2))
    lum = np.where(haze, glow, lum)
    lum = np.where(y > slope, .0025, lum).astype(np.float32)
    lum = cv2.GaussianBlur(lum, (0, 0), 1.5)
    dots = np.zeros((h, w), np.float32)
    for k in range(900):                                                                                # stars
        a, b = g.integers(5, w - 5), g.integers(5, 640)
        dots[b, a] += 0 if land[b, a] else g.uniform(.1, .5)
    for k in range(260):                                                                                # lamps of the town
        a, b = int(g.normal(980, 230)), int(g.normal(830, 60))
        if 5 < a < w - 5 and 660 < b < slope[a] - 12:
            dots[b, a] += g.uniform(.3, 2.)
    lum = (lum + cv2.GaussianBlur(dots, (0, 0), 1.) + g.normal(0, 1.5e-4, (h, w))).astype(np.float32)
    m, flat = 1 - land.astype(np.float32), np.ones((h, w), np.float32)
    fog = cv2.erode((haze & (y < slope - 25)).astype(np.uint8), np.ones((25, 25), np.uint8)) > 0
    was, now = (float((seethrough.through(lum, m, flat, t)[1][fog] > .5).mean()) for t in (False, True))
    check('trees: lit fog over a town stays land, no box of sky in it', now < .002 and was > .05, f'{100 * now:.1f} % taken for sky, before {100 * was:.1f} %')


def patched(check, seethrough):
    """a scrap taken out where the older stack is brighter by the glow of a town: no dent, no rim"""
    h, w = 700, 1000
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    g = np.random.default_rng(4)
    clean = (.2 + .1 * y / h)[..., None] * np.ones(3, np.float32)
    want = clean * (1.02 + .05 * (1 - x / w))[..., None]
    scrap = (np.exp(-((y - 420) / 9) ** 2 - (x / 22) ** 2) * .06)[..., None]
    r, c = (v + g.normal(0, .0015, v.shape).astype(np.float32) for v in (want + scrap, clean))
    touched = (y > 640).astype(np.uint8)
    odd = seethrough._strays(r, c, touched)
    out = seethrough._patch(r, c, touched, odd)
    e = np.abs(cv2.GaussianBlur((out - want) / want, (0, 0), 3)).max(2)[330:510, :120].max()
    was = np.abs(cv2.GaussianBlur((r * (1 - odd[..., None]) + c * odd[..., None] - want) / want, (0, 0), 3)).max(2)[330:510, :120].max()
    check('trees, eased: a scrap taken out leaves no dent in the glow of a town', odd.any() and e < .012 and was > .03, f'{100 * e:.1f} % off, a plain exchange {100 * was:.1f} %')


def edge(check):
    """the finishing sliders beside a trunk: the sky there is dimmed by the branch, not another sky"""
    from astrostudio import mwlayers
    y, x = np.mgrid[0:600, 0:900].astype(np.float32)
    sky = (.03 + .2 * np.exp(-((y - 480) / 130) ** 2))[..., None] * np.float32([1.1, 1., .8])     # town light low down
    t = np.clip((np.abs(x - 450) - 12) / 20, 0, 1)
    t[y > 540] = 0
    a = sky * t[..., None] + .002 * (1 - t[..., None]) + mwlayers.PEDESTAL
    p = {'unit': 1.5, 'see_through': True}
    still = mwlayers.finish(a, a, t, None, p)
    check('trees, finishing: sliders at 0 change nothing', float(np.abs(still - mwlayers.srgb(np.maximum(a - mwlayers.PEDESTAL, 0), 1.5)).max()) < 2e-3)
    for name, q in (('haze', {'haze': 1.}), ('background extraction', {'bge': 1.}), ('background extraction and haze', {'bge': 1., 'haze': 1., 'sky_ev': -.4}),
                    ('sky darker, land lifted', {'sky_ev': -.6, 'ground_shadows': .8}), ('less colour', {'bg_sat': -.6})):
        out = mwlayers.finish(a, a, t, None, {**p, **q}).mean(2)[400:480]
        far, beside = out[:, 520:560].mean(1), out[:, 455:500].max(1)
        check(f'trees, finishing, {name}: no bright line along a trunk', float((beside / far).max()) < 1.03, f'{float((beside / far).max()):.3f}')


if __name__ == '__main__':
    bad = []

    def told(what, ok, more=''):
        print('PASS' if ok else 'FAIL', what, more)
        bad.extend([] if ok else [what])
    from astrostudio import stages  # noqa: F401
    run(told)
    sys.exit(bool(bad))
