"""Synthetic check of the 'dust' way to take the background off (background.low), the same scenes as the mobile app's Tests/more.cpp,
'dusty': a slope, a lens without flats, faint dust wider than half the picture; the spot of a lens in the middle, a nebula or a galaxy
there; and the whole step on files. No data files needed. python -s gate/dust_synthetic.py"""
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from astrostudio import background, presets, stages  # noqa: E402
from astrostudio.imageio import load_fits_rgb, write_fits_rgb  # noqa: E402

W, H = 1800, 1200
QUIET = lambda *_: None  # noqa: E731
Y, X = np.mgrid[0:H, 0:W].astype(np.float64)
WAVY = np.maximum(0, .6 + .6 * np.sin(X / 98 + 2 * np.sin(Y / 158)) * np.sin(Y / 71 + X / 225))


def dusty_field(seed=7):
    """-> (picture without stars, the dust alone), in readings of 65535"""
    rng = np.random.default_rng(seed)
    u, v = (X - 900) / 1082, (Y - 600) / 1082
    q = u * u + v * v
    f = 1 - .3 * (.75 * q + .25 * q * q)
    dust = 150 * WAVY * (np.exp(-((X - 1150) / 800) ** 2 - ((Y - 500) / 330) ** 2) + np.exp(-((X - 250) / 330) ** 2 - ((Y - 1000) / 420) ** 2))
    a = f * (1200 * (1 + .05 * u) + dust)
    return (a[..., None] + rng.normal(0, 10, (H, W, 3))).astype(np.float32), dust


def left(a, dust, most=np.inf):
    """how much of the dust is left in a"""
    k = np.zeros((H, W), bool)
    k[30:-30:7, 30:-30:7] = True
    k &= dust < most
    return float(np.polyfit(dust[k], a[..., 1][k], 1)[0])


def middle_scene(kind, seed=11):
    """kind 0: a lens that throws a faint spot on the middle; 1: a nebula there; 2: a galaxy; 3: one that fills the frame"""
    rng, L = np.random.default_rng(seed), np.hypot(W, H) / 2
    u, v = (X - W / 2) / L, (Y - H / 2) / L
    q = u * u + v * v
    R = np.sqrt(q)
    e = np.hypot(.8 * u + .6 * v, 3 * (.8 * v - .6 * u))
    d = [0 * R, (220 * np.exp(-(R / .3) ** 4) * (1 - .7 * np.exp(-(R / .1) ** 2)) + 60 * np.exp(-(R / .45) ** 2)) * (.75 + .25 * WAVY),
         9000 * np.exp(-e / .02) + 500 * np.exp(-e / .16), 9000 * np.exp(-e / .02) + 300 * np.exp(-e / .3)][kind]
    a = (1 - .62 * q + .05 * q * q) * (1200 * (1 + .05 * u) + d) + 60 * np.exp(-q / .08)
    return (a[..., None] + rng.normal(0, 8, (H, W, 3))).astype(np.float32), d, R


def off(a, m, ped):
    return a - m + np.asarray(ped, np.float32)


def corner_scene(kind, seed=5):
    """kind 'town': a dome of light over one corner; 'red', 'cloud': a nebula of hydrogen and an uneven cloud of dust in the same place.
    A small nebula stands in the middle of each -> (picture, what lies in the corner)"""
    rng, d = np.random.default_rng(seed), np.hypot(X - W, Y - H)
    dome = 260 * np.exp(-(d / 420) ** 2)
    c = {'town': dome[..., None] * [.6, 1, .85], 'red': dome[..., None] * [3.5, .6, .8], 'cloud': (dome * 2 * WAVY)[..., None] * [1, 1, 1]}[kind]
    a = 1000 * (1 + .04 * (X / W - .5)) + 500 * np.exp(-((X - 800) / 70) ** 2 - ((Y - 500) / 70) ** 2)
    return (a[..., None] + c + rng.normal(0, 8, (H, W, 3))).astype(np.float32), c


def lamp_scene(lit, seed=6):
    """A roof in a corner, 20 times as bright as the sky, a small nebula where its light ends. lit: the roof throws light on the sky; else a
    faint cloud lies beside it, as bright far from the roof as near it -> (picture, that light or cloud, nebula, roof)"""
    rng, d = np.random.default_rng(seed), np.maximum(300 - X - .8 * Y, 0)
    roof, far = d > 0, np.maximum(X + .8 * Y - 300, 0) / 1.28
    c = 900 * np.exp(-(far / 250) ** 1.5) if lit else 130 * np.clip((900 - far) / 120, 0, 1) * (.7 + .3 * np.sin(X / 90) * np.sin(Y / 70))
    neb = 500 * np.exp(-((X - 950) / 60) ** 2 - ((Y - 420) / 60) ** 2)
    a = np.where(roof, 20000, 1000 * (1 + .04 * (X / W - .5)) + c + neb)
    return (a[..., None] + rng.normal(0, 8, (H, W, 3))).astype(np.float32), c, neb, roof


def lamps(check):
    """background.fit, glow: a lit roof in the corner throws light on the sky; it goes, a nebula in it and a cloud beside a roof stay"""
    for lit in (True, False):
        a, c, neb, roof = lamp_scene(lit)
        x, left_, core = a.transpose(2, 0, 1) / 65535, [], []
        near = (c > .25 * c[~roof].max()) & (cv2.dilate(roof.astype(np.uint8), np.ones((91, 91), np.uint8)) == 0) & (neb < 5)
        for how in ({}, {'glow': True}):
            s, _ = background.fit(x, log=QUIET, **how)
            y = background.remove(x, s).transpose(1, 2, 0).mean(2) * 65535
            y -= np.median(y[900:1150, 1300:1700])
            left_.append(float(y[near].mean() / c[near].mean()))
            ring = (np.hypot(X - 950, Y - 420) > 150) & (np.hypot(X - 950, Y - 420) < 190)
            core.append(float((np.median(y[410:430, 940:960]) - np.median(y[ring])) / 500))
        if lit:
            check('automatic background: the light a lit roof throws on the sky goes', left_[1] < .15 < .5 < left_[0], f'{100 * left_[0]:.0f} % left without the rule, {100 * left_[1]:.0f} % with it')
            check('automatic background: and a nebula at its end stays', core[1] > .85, f'{100 * core[1]:.0f} %')
        else:
            check('automatic background: a cloud beside a roof is no such light, it stays as it was', left_[0] == left_[1], f'{100 * left_[1]:.0f} % left')


def corners(check):
    """background.fit, glow: smooth light in a corner is the sky's, a nebula there is not"""
    for kind in ('town', 'red', 'cloud'):
        a, c = corner_scene(kind)
        x = a.transpose(2, 0, 1) / 65535
        kept = []
        for how in ({}, {'glow': True}):
            s, _ = background.fit(x, log=QUIET, **how)
            y = background.remove(x, s).transpose(1, 2, 0) * 65535
            here = (slice(H - 60, H - 10), slice(W - 60, W - 10))
            kept.append(float((y[here] - np.median(y[100:300, 100:500], (0, 1))).max(-1).mean() / c[here].max(-1).mean()))
        if kind == 'town':
            check('automatic background: the light of a town in a corner goes', kept[1] < .2 < kept[0], f'{100 * kept[0]:.0f} % left without the rule, {100 * kept[1]:.0f} % with it')
        else:
            check(f'automatic background: what is in the corner is no town ({kind}), it stays as it was', kept[0] == kept[1], f'{100 * kept[1]:.0f} % left')
    lamps(check)
    pl = presets.linear_chain('astro')
    check('automatic background: new projects take the corners along, a project made before keeps its picture', pl[0]['params'].get('glow') is True and background.DEFAULTS['glow'] is False)


def run(check):
    corners(check)
    a, dust = dusty_field()
    m, has, ped = background.low(a / 65535, log=QUIET)
    new = off(a, m * 65535, ped * 65535)
    old = [stages.fit_background(a / 65535)[0] * 65535, background.fit((a / 65535).transpose(2, 0, 1), log=QUIET)[0].transpose(1, 2, 0) * 65535]
    k0 = [left(off(a, x, np.median(x)), dust) for x in old]
    k1 = left(new, dust)
    check('keep dust: wide faint dust stays when the sky is taken off', k1 > .8 and k1 > k0[0] + .1, f'{100 * k1:.0f} % of its light; the curved surface keeps {100 * k0[0]:.0f} %, the automatic one {100 * k0[1]:.0f} %')
    mid = lambda x, y: float((new[y:y + 40, x:x + 40, 1] - dust[y:y + 40, x:x + 40]).mean())  # noqa: E731
    c = max(abs(mid(20, 20) - mid(100, 580)), abs(mid(1740, 1140) - mid(1700, 580)), abs(mid(20, 1140) - mid(100, 580)))
    check('keep dust: and the corners are even', c < 25, f'{c:.0f} of a sky of 1200')
    for kind, name in enumerate(('the spot a lens throws on the middle goes, and the corners are even', 'a nebula in the middle stays', 'and so does a galaxy')):
        a, d, R = middle_scene(kind)
        m, _, ped = background.low(a / 65535, log=QUIET)
        y = off(a, m * 65535, ped * 65535)
        if kind == 0:
            sky, far, near = (float(np.median(y[..., 1][k])) for k in ((R > .55) & (R < .75), R > .88, R < .15))
            check(f'keep dust: {name}', abs(far - sky) < 6 and abs(near - sky) < 18, f'corners {far - sky:.1f}, middle {near - sky:.1f} of 1200')
        else:
            k = left(y, d, 600)
            check(f'keep dust: {name}', k > (.8 if kind == 1 else .85), f'{100 * k:.0f} %')
    # a yellow galaxy keeps its colour: the surface may not bend differently for each colour under it
    a, d, R = middle_scene(3)
    t = np.float32([1.25, 1, .7])
    lit = d * (1 - .62 * R ** 2 + .05 * R ** 4)
    a = (a + lit[..., None] * (t - 1)).astype(np.float32)
    m, _, ped = background.low(a / 65535, log=QUIET)
    y = off(a, m * 65535, ped * 65535) - ped * 65535
    k = (d > 45) & (d < 300)
    got = [float(np.median((y[..., c] - y[..., 1])[k] / lit[k])) for c in (0, 2)]              # against green: the spot of the lens has no colour
    check('keep dust: a galaxy in the middle keeps its colour', abs(got[0] - .25) < .03 and abs(got[1] + .3) < .03, f'red {got[0]:+.3f} of +0.25, blue {got[1]:+.3f} of -0.30')
    # a lens that darkens each colour its own way, as a Sony A7 without flats did to M42: nothing green in the middle, nothing purple around it
    a, dust = dusty_field()
    q = ((X - 900) ** 2 + (Y - 600) ** 2) / 1082 ** 2
    lens = np.stack([1 + .13 * (q - .33), 1 - .13 * (q - .33), 1 + .02 * (q - .33)], -1).astype(np.float32)
    a = a * lens
    m, _, ped = background.low(a / 65535, log=QUIET)
    y = off(a, m * 65535, ped * 65535) - ped * 65535
    rings = [(q >= lo ** 2) & (q < hi ** 2) & (dust < 30) for lo, hi in ((0, .3), (.3, .6), (.6, .85), (.85, 1.01))]
    worst = max(abs(float(np.median(y[..., c][k] - y[..., 1][k]))) for k in rings for c in (0, 2))
    check('keep dust: a lens that darkens each colour its own way leaves no tint, and the dust stays', worst < 4 and left(y, dust) > .8, f'{worst:.1f} of a sky of 1200, {100 * left(y, dust):.0f} % of the dust')
    # the same with a colour that comes to a point in the middle, as it really did
    a, dust = dusty_field()
    r = np.sqrt(q)
    sharp = np.stack([1 - .07 + .1 * r + .06 * q, 1 + .07 - .1 * r - .06 * q, 1 + 0 * q], -1).astype(np.float32)
    m, _, ped = background.low(a * sharp / 65535, log=QUIET)
    y = off(a * sharp, m * 65535, ped * 65535) - ped * 65535
    rings = [(r >= lo) & (r < hi) & (dust < 15) for lo, hi in ((0, .15), (.15, .3), (.3, .6), (.6, .85), (.85, 1.01))]
    worst = max(abs(float(np.median(y[..., c][k] - y[..., 1][k]))) for k in rings for c in (0, 2))
    check('keep dust: nor when the tint comes to a point in the middle', worst < 5, f'{worst:.1f} of a sky of 1200')
    # brown dust over half the picture under that lens. Where it hides the bare sky, a little of its colour goes with the lens
    brown, lit = np.float32([1.4, 1, .6]), dust * (1 - .3 * (.75 * q + .25 * q * q))
    a = ((a + lit[..., None] * (brown - 1)) * sharp).astype(np.float32)
    m, _, ped = background.low(a / 65535, log=QUIET)
    y = off(a, m * 65535, ped * 65535) - ped * 65535
    k = dust > 60
    got = [float(np.median((y[..., c] - y[..., 1])[k] / lit[k])) for c in (0, 2)]
    check('keep dust: brown dust stays brown', .32 < got[0] < .48 and -.48 < got[1] < -.32, f'red {got[0]:+.2f} of +0.40, blue {got[1]:+.2f} of -0.40')
    a, d, R = middle_scene(3)
    f = 1 - .62 * R ** 2 + .05 * R ** 4
    a = (a + (d * f)[..., None] * (t - 1)) * lens
    m, _, ped = background.low(a.astype(np.float32) / 65535, log=QUIET)
    y = off(a, m * 65535, ped * 65535) - ped * 65535
    k = (d > 45) & (d < 300)
    miss = [float(np.median((y[..., c] - y[..., 1])[k] / (d * f)[k] - (t[c] * lens[..., c] - lens[..., 1])[k])) for c in (0, 2)]
    check('keep dust: nor does such a lens take the colour of a galaxy in the middle', max(map(abs, miss)) < .05, f'red {miss[0]:+.3f}, blue {miss[1]:+.3f} off')
    # one level for each colour, an empty border, and hardly a picture at all
    a, dust = dusty_field()
    a = a * np.float32([1.3, 1, .7])
    a[:, :150] = 0
    m, has, ped = background.low(a / 65535, log=QUIET)
    y = off(a, m * 65535, ped * 65535)[:, 200:]
    was, now = np.median(a[:, 200:], (0, 1)), np.median(y, (0, 1))
    check('keep dust: every colour keeps its level, an empty border does not count', np.abs(now / was - 1).max() < .03 and not has[:, 0].any() and left(np.pad(y, ((0, 0), (200, 0), (0, 0))), np.pad(dust[:, 200:], ((0, 0), (200, 0)))) > .7,
          np.round(now / was, 3).tolist())
    b = np.zeros_like(a)
    b[:60, :60] = 1000
    check('keep dust: hardly any picture, nothing is done', background.low(b / 65535, log=QUIET) is None)
    _steps(check)
    _lens_first(check)


def _lens_first(check):
    """flatten_bg with 'lens', the usual way of new projects without flats: the curved surface takes a nebula for what it is and knows
    nothing of the sky under it, so the colour of the lens stayed there (M42 of a Sony A7, 2026-12-31: a green patch in the middle)"""
    def level(a, **p):
        with tempfile.TemporaryDirectory(prefix='lens_', ignore_cleanup_errors=True) as t:
            t = Path(t)
            write_fits_rgb(t / 'a.fits', np.clip(a / 65535, 0, 1).astype(np.float32))
            out = stages.st_flatten_bg(SimpleNamespace(work=t / 'w', log=QUIET, root=t), p, dict.fromkeys(('linear', 'starless'), str(t / 'a.fits'))) if not (t / 'w').mkdir() else 0
            return load_fits_rgb(out['starless']) * 65535
    rng = np.random.default_rng(5)
    r = np.hypot(X - 900, Y - 600) / 1082
    sharp = np.stack([1 - .07 + .1 * r + .06 * r * r, 1 + .07 - .1 * r - .06 * r * r, 1 + 0 * r], -1)
    neb = 260 * np.exp(-(((X - 640) / 230) ** 2 + ((Y - 640) / 200) ** 2) ** 2) * (.55 + .45 * WAVY)              # grey, reaching into the middle
    sky = ((1 - .4 * (.75 * r ** 2 + .25 * r ** 4)) * 1200 + 60 * np.exp(-(r / .3) ** 2))[..., None] * sharp
    a = sky + neb[..., None] + rng.normal(0, 8, (H, W, 3))
    old, new = (y - np.median(y[r > .5]) - neb[..., None] for y in (level(a), level(a, lens=True)))
    green = [[float(np.median((y[..., 1] - (y[..., 0] + y[..., 2]) / 2)[(r >= q) & (r < q + .15)])) for q in np.arange(0, .95, .15)] for y in (old, new)]
    check('lens first: no green patch in the middle, with a nebula there', green[0][0] > 15 and max(map(abs, green[1])) < 3, f'green in the middle {green[0][0]:.1f} -> {green[1][0]:.1f} of a sky of 1200')
    k = neb > 40
    kept = float(np.polyfit(neb[k][::9], (new.mean(2) + neb)[k][::9], 1)[0])
    check('lens first: and the nebula stays', kept > .95, f'{100 * kept:.0f} % of its light')
    a, d, R = middle_scene(2)
    t = np.float32([1.25, 1, .7])
    lit = (d * (1 - .62 * R ** 2 + .05 * R ** 4))[..., None]
    a = a + lit * (t - 1)
    k = (d > 100) & (d < 1500)
    off_by = [np.median((y - np.median(y[d < 8], 0) - lit * t)[k], 0) for y in (level(a), level(a, lens=True))]
    check('lens first: a galaxy in the middle keeps its light and its colour, no worse than before', np.abs(off_by[1]).max() < np.abs(off_by[0]).max() + 1 and np.ptp(off_by[1]) < 4,
          f'off by {np.round(off_by[0], 1).tolist()} -> {np.round(off_by[1], 1).tolist()}, a sky of 1200')
    s = np.clip(a / 65535, 0, 1).astype(np.float32)
    m = stages.fit_background(s)[0]
    check('lens first: without the key the step is what it was', np.abs(level(a) - np.clip(s - (m - float(np.median(m))), 0, None) * 65535).max() < .02)
    has = lambda p: next((s['params'] for s in p if s['stage'] == 'flatten_bg'), None)  # noqa: E731
    pl = presets.template('camera', lights=['a'])
    was = presets.template('camera', lights=['a'], flatten=False)
    next(s for s in was if s['stage'] == 'finish')['params'].pop('keep_light')                 # as saved before 2026-12-31
    check('lens first: new projects without flats have it, older ones and those with flats do not', has(pl) == {'lens': True} and has(presets.set_flatten(was, True)) == {}
          and has(presets.template('camera', lights=['a'], flats=['f'])) is None and has(presets.set_flatten(presets.set_flatten(pl, False), True)) == {'lens': True})


def _steps(check):
    """the pipeline: where the work is done, what the picture keeps, and the way back"""
    names = lambda p: [s['stage'] for s in p]  # noqa: E731
    at = lambda p, n: next(s['params'] for s in p if s['stage'] == n)  # noqa: E731
    pl, old = presets.template('linear', linear='a', bge='dust'), presets.template('linear', linear='a', bge='subsky')
    i = names(pl).index('flatten_bg')
    check('keep dust: the background goes once the stars are out, and nothing else levels it', names(pl)[i - 1:i + 2] == ['starnet', 'flatten_bg', 'finish'] and at(pl, 'flatten_bg') == {'method': 'dust'}
          and at(pl, 'finish')['flatten'] is False and at(pl, 'bge') == {'method': 'dust'})
    same = presets.set_flatten(presets.template('linear', linear='a', bge='dust'), True) == presets.set_flatten(presets.template('linear', linear='a', bge='dust'), False) == pl
    check('keep dust: the curved surface is never put on top', same and names(presets.template('camera', lights=['a'], bge='dust')).count('flatten_bg') == 1)
    back = presets.set_ground(presets.template('linear', linear='a', bge='dust'), 'subsky')
    check('keep dust: back to the polynomial, the project is as if it had never been', back == old and presets.set_ground(presets.template('linear', linear='a', bge='subsky'), 'dust') == pl)
    a, dust = dusty_field(3)
    with tempfile.TemporaryDirectory(prefix='dust_', ignore_cleanup_errors=True) as t:
        t = Path(t)
        rng = np.random.default_rng(1)
        st = np.zeros((H, W), np.float32)
        st[rng.integers(9, H - 9, 300), rng.integers(9, W - 9, 300)] = 9e4
        st = cv2.GaussianBlur(st, (0, 0), 1.4)[..., None]
        write_fits_rgb(t / 'full.fits', np.clip((a + st) / 65535, 0, 1))
        write_fits_rgb(t / 'less.fits', a / 65535)
        ctx = SimpleNamespace(work=t, log=QUIET, root=t)
        first = stages.st_bge(ctx, {'method': 'dust'}, {'linear': str(t / 'full.fits')})
        check('keep dust: the first step leaves the picture as it is', np.array_equal(load_fits_rgb(first['linear']), load_fits_rgb(t / 'full.fits')))
        out = stages.st_flatten_bg(ctx, {'method': 'dust'}, {'linear': str(t / 'full.fits'), 'starless': str(t / 'less.fits')})
        full, sl = (load_fits_rgb(out[k]) for k in ('linear', 'starless'))
        gone = [np.abs((load_fits_rgb(t / f) - g) - (load_fits_rgb(t / 'less.fits') - sl)).max() for f, g in (('full.fits', full), ('less.fits', sl))]
        check('keep dust: the picture and its starless layer lose the same', max(gone) < 1e-6 and left(sl * 65535, dust) > .8, f'{100 * left(sl * 65535, dust):.0f} % of the dust left')


if __name__ == '__main__':
    bad = []

    def check(name, ok, info=''):
        print('PASS ' if ok else 'FAIL ', name, info)
        if not ok:
            bad.append(name)
    run(check)
    sys.exit(bool(bad))
