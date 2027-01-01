"""Regression gate: run before every commit that touches the engine.

    & $py -s gate/run_gate.py            # quick: rules + approved M31 and Orion finishing (about 2 min)
    & $py -s gate/run_gate.py --full     # also the whole M31 chain from the batch stacks (about 5 min)

The approved images must come out unchanged when new parameters are at their defaults.
Large inputs live in gate/data/ on the owner's PC only (see gate/README.md); without them only the rules run.
"""
import contextlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
from astropy.io import fits

GATE = Path(__file__).resolve().parent
ROOT = GATE.parent
# a second working folder of the repo (git worktree) has no gate/data: point ASTRO_GATE_DATA at the real one
DATA = Path(os.environ.get('ASTRO_GATE_DATA') or GATE / 'data')
sys.path.insert(0, str(ROOT))

from astrostudio import blindsolve, camera, colour, detail, finishing, imageio, presets, scan, stackfile, stages, tools  # noqa: E402
from astrostudio.project import Project  # noqa: E402

fails = []


def check(name, ok, note=''):
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {note}", flush=True)
    if not ok:
        fails.append(name)


def rules():
    def names(pl):
        return [s['stage'] for s in pl]
    t = presets.template
    check('camera without flats gets flatten_bg', 'flatten_bg' in names(t('camera', lights=['a'])))
    check('camera with flats does not', 'flatten_bg' not in names(t('camera', lights=['a'], flats=['f'])))
    check('explicit off wins', 'flatten_bg' not in names(t('camera', lights=['a'], flatten=False)))
    check('dwarf / linear do not', 'flatten_bg' not in names(t('dwarf', sessions=['x'], calib_dir='c'))
          + names(t('linear', linear='x')))
    fin = {k: next(s['params'] for s in t('camera', lights=['a'], **kw) if s['stage'] == 'finish')
           for k, kw in (('new', {}), ('nebula', {'preset': 'nebula'}))}
    check('new projects take the dark-sky look; the bright one keeps its flat-sky values',
          fin == {'new': {'preset': 'clean', 'plates': 2, 'keep_light': True, 'local_tone': True}, 'nebula': {'preset': 'nebula', 'plates': 2, 'keep_light': True, 'local_tone': True, **presets.FLAT_SKY_FINISH}}, fin)
    fi = {'type': 'fits', 'iso': 1600, 'flat_used': False}
    check('an opened camera stack gets flatten_bg; smart telescopes, flats and TIFF do not',
          [scan.needs_flatten({**fi, **x}) for x in ({}, {'iso': 0}, {'flat_used': True}, {'type': 'tiff'})] ==
          [True, False, False, False])
    off = presets.set_flatten(t('camera', lights=['a']), False)
    check('switching flatten_bg off restores the pipeline', off == t('camera', lights=['a'], flatten=False))
    missing = finishing.POST_KEYS - set(finishing.DEFAULTS)
    check('POST_KEYS are all in DEFAULTS', not missing, str(missing or ''))
    check('new projects: noise first, then sharpening, then stars, all our own', [s['stage'] for s in t('linear', linear='x')
          if s['params'].get('method') == 'own'] == ['denoise', 'sharpen', 'starnet'])
    ctx = stages.Context(root=None, work=None, tools={}, log=lambda *_: None)
    check('a switched-off step passes the image on unchanged',
          all(stages.REGISTRY[s](ctx, {'off': True}, {'linear': 'x.fits'}) == {} for s in ('sharpen', 'denoise')))
    check('the tool check lists every tool', len(tools.check(tools.load())) == len(tools.DEFAULTS))

    # finding the place in the sky may fail, the project may not: colours then come from the picture's own stars
    with tempfile.TemporaryDirectory() as d:
        c = stages.Context(root=Path(d), work=Path(d), tools={}, log=lambda *_: None)
        g = np.random.default_rng(3)
        for name, n_star in (('stars', 60), ('empty', 0)):
            im = np.zeros((700, 1000), np.float32)
            im[g.integers(20, 680, n_star), g.integers(20, 980, n_star)] = g.uniform(1, 8, n_star)
            im = cv2.GaussianBlur(im, (0, 0), 1.6)[None] * np.array([1.8, 1.0, 0.6], np.float32)[:, None, None]
            im = im + np.array([.03, .02, .025])[:, None, None] + g.normal(0, 3e-4, (3, 700, 1000))
            fits.writeto(Path(d) / f'{name}.fits', im.astype(np.float32), overwrite=True)
            a = stages.st_solve(c, {}, {'linear': str(Path(d) / f'{name}.fits'), 'meta': {}})
            b = stages.st_spcc(c, {}, a)
            o = fits.getdata(b['linear'], memmap=False)
            sky = np.median(o, (1, 2))
            ok = a['meta']['solved'] is False and np.ptp(sky) < 1e-3 * sky.mean() + 1e-5
            if n_star:
                q = (o - sky[:, None, None])[:, im.sum(0) > 0.3].mean(1)
                ok = ok and abs(q[0] / q[1] / 1.07 - 1) < 0.06 and abs(q[2] / q[1] / 0.9 - 1) < 0.06
            check(f'no position in the sky ({name}): the project goes on, with neutral colours', ok, b['meta'].get('color_method'))
    # the 'clean' look on a synthetic noisy sky with a red nebula and stars
    rng = np.random.default_rng(1)
    yy, xx = np.mgrid[:600, :900]
    sky = 0.01 + 4e-4 * cv2.GaussianBlur(rng.normal(size=(600, 900, 3)), (0, 0), 1.5) * 5
    neb = np.exp(-((xx - 450) ** 2 + (yy - 300) ** 2) / (2 * 60 ** 2))[..., None] * np.array([0.06, 0.02, 0.03])
    sl = (sky + neb).astype(np.float32)
    st = np.zeros((600, 900), np.float32)
    st[40::80, 40::80] = 12
    full = np.clip(sl + cv2.GaussianBlur(st, (0, 0), 1.6)[..., None], 0, 1)
    out = {k: finishing.finish(full, sl, {**finishing.DEFAULTS, **presets.FINISH[k]}, log=lambda *_: None)[0]
           for k in ('nebula', 'clean')}
    a, b = (out[k][60:100, 60:100].std() / out[k][280:320, 430:470].mean() for k in ('nebula', 'clean'))
    c = out['clean']
    check('clean look: dark sky, far less blotchy', np.median(c[60:100, 60:100]) < 0.12 and b < 0.5 * a, f'{b:.4f} against {a:.4f}')
    core, star = c[280:320, 430:470].mean((0, 1)), c[40, 40]
    check('clean look: the nebula keeps its colour, bright stars stay white', core[0] > 1.5 * core[1] and star.min() > 0.8,
          f'nebula {core.round(2)}, star {star.round(2)}')
    # a picture that says nothing about where it points: found by its stars alone, and noise is not "found"
    cat = tools.load().get('gaia_astro_catalog')
    if cat and Path(cat).exists():
        w, h, f = 1800, 1200, 900 / np.tan(np.radians(15))
        sky_ = blindsolve.Sky(cat)
        stars = sky_.stars(600)
        c = blindsolve._unit(np.array([1.9]), np.array([-0.6]))[0]
        u = np.cross(c, [0.3, 0.1, 1.0]) / np.linalg.norm(np.cross(c, [0.3, 0.1, 1.0]))
        q = stars.v @ np.stack([u, np.cross(c, u), c], 1)
        front = q[:, 2] > 0.5
        xy = np.stack([q[front, 0] / q[front, 2] * f + 899.5, 599.5 - q[front, 1] / q[front, 2] * f], 1)
        xy = xy[np.argsort(stars.rank[front], kind='stable')]
        xy = xy[((xy > 0) & (xy < [w, h])).all(1)] + rng.normal(0, .3, (int(((xy > 0) & (xy < [w, h])).all(1).sum()), 2))
        r = blindsolve.locate(xy[rng.random(len(xy)) > .2], w, h, f * 1.04, stars) or {'ra': 0, 'dec': 0}
        check('a picture without coordinates is found by its stars', abs(r['ra'] - np.degrees(1.9)) < 0.3 and
              abs(r['dec'] + np.degrees(0.6)) < 0.3, r)
        check('random dots are not "found"', blindsolve.locate(rng.random((150, 2)) * [w, h], w, h, f, stars) is None)
        # nor its focal length (TIFFs record nothing): the same stars, focal length guessed 22 % off, wide tolerance
        g = blindsolve.locate(xy[rng.random(len(xy)) > .2], w, h, f * 1.22, stars, tol=blindsolve.WIDE_TOL) or {'ra': 0, 'f': 0}
        check('an unknown focal length is found too', abs(g['ra'] - np.degrees(1.9)) < 0.3 and abs(g['f'] / f - 1) < 0.02, g)
        check('random dots are not "found" without a focal length either',
              blindsolve.locate(rng.random((150, 2)) * [w, h], w, h, f, stars, tol=blindsolve.WIDE_TOL) is None)
    bad = np.full((80, 80, 3), 0.1, np.float32)
    bad[20:24, 20:24] = np.nan
    bad[60, 60, 1] = np.inf
    check('broken (NaN) pixels are filled from around them', np.allclose(imageio.fill_bad(bad), 0.1, atol=1e-4))
    # matching stacks by plate solve: synthetic cameras, no data files needed
    import wcs_synthetic
    r = wcs_synthetic.run()
    for name in ('sharp -> wide', 'wide -> sharp'):
        n, med, p95 = r[name]
        check(f'plate-solve match {name}', n >= 50 and p95 < 0.05, f'{n} stars, 95 % within {p95:.3f} px')
    check('plate-solve match keeps the reference grid', r['identity'])
    check('plate-solve mosaic frame covers every stack', r['union covers'])
    # mosaics: which pictures are fields side by side, and joining them; made-up skies, no data files needed
    import mosaic_synthetic
    r = mosaic_synthetic.run()
    note = r.pop('notes')
    for name, ok in r.items():
        check(f'mosaic: {name}', ok, note if 'step' in name else '')
    import badframes_synthetic
    for name, ok in badframes_synthetic.run().items():
        check(f'stray light: {name}', ok)
    import framecheck_synthetic
    for name, ok in {**framecheck_synthetic.run(), **framecheck_synthetic.knocked()}.items():
        check(f'look at every frame: {name}', ok)
    cam = t('camera', lights=['a'])
    check('stray light is only reported, frames are left out when asked', 'skip' not in cam[0]['params'] and
          t('camera', lights=['a'], skip=['b'])[0]['params']['skip'] == ['b'])
    check('mosaic is off unless asked for', 'mosaic' not in cam[0]['params'] and 'align' not in cam[1]['params'])
    cam = t('camera', lights=['a'], mosaic=True)
    check('mosaic: a stack per field, joined by plate solve', cam[0]['params']['mosaic'] and cam[1]['params']['frame'] == 'auto')
    import download_synthetic
    import update_synthetic
    for name, ok, info in download_synthetic.checks() + update_synthetic.checks():
        check(name, ok, info if not ok else '')
    # Ha / RGB split: synthetic frame, no data files needed
    import components_synthetic
    c = components_synthetic.run()
    check('Ha split finds the Ha', abs(c['ha found'] - 1) < 0.05, f"{c['ha found']:.3f} of the true Ha")
    check('Ha split leaves blue reflection nebula alone', c['ha in reflection'] < 0.02 and
          abs(c['rgb in reflection'] - 1) < 0.05, f"Ha {c['ha in reflection']:.3f}, RGB {c['rgb in reflection']:.3f}")
    check('Ha slider at -1 removes the Ha', c['ha removed'] < 0.03, f"{c['ha removed']:.3f} left")
    check('Ha / RGB sliders at 0 change nothing', c['identity'])
    check('Ha / RGB sliders keep stars and sky', c['stars kept'] < 1e-6 and c['sky kept'] < 0.5,
          f"sky moved {c['sky kept']:.2f} x noise")
    # Milky Way pano: made-up sweep over the real star list, and a drawn night landscape
    import pano_synthetic
    n, err, worst = pano_synthetic.solve()
    check('pano: every frame solved and the zenith found', n == 7 and err < 0.05, f'{n}/7 frames, zenith off by {err:.4f} deg')
    check('pano: one lens model fits every star', worst < 60, f'worst frame {worst:.0f} arcsec (star noise alone: 45)')
    c = pano_synthetic.finish()
    check('pano finish: cool sky at the approved brightness', 0.14 < c['sky'] < 0.27 and c['colour'][2] > c['colour'][0] >
          c['colour'][1], f"sky {c['sky']:.3f}")
    check('pano finish: ridges stay darker than the sky behind them', c['ridge'] < 0.8, f"{c['ridge']:.2f} x the sky")
    check('pano finish: the mask leaves no step in mist', c['mist step'] < 0.02, f"{c['mist step']:.4f}")
    check('pano finish: town glow reduced, not removed', 1 < c['glow'][1] < 0.8 * c['glow'][0],
          f"{c['glow'][0]:.2f} -> {c['glow'][1]:.2f} x the sky")
    check('pano finish: the preview shows what the full render gives', c['preview'] < 0.01, f"{c['preview']:.4f}")
    check('pano finish: the land slider leaves the sky alone', c['land slider'] > 1.2 and c['sky kept'] < 1e-4)
    err = max(pano_synthetic.zenith_of_rows(held=h) for h in (1, 6, 8))
    check('pano: one zenith from rows of pure sky, south of the equator', err < 0.5, f'off by {err:.2f} deg')
    n_ok, n_tot, n_sw, b_err, fb_err, raised = pano_synthetic.stacked_burst()
    check('pano+stack: multi-frame bursts solved across blinded panels, zenith found',
          n_ok == n_tot and n_sw <= 2 and b_err < 0.5 and fb_err < 0.5 and raised,
          f'{n_ok}/{n_tot} solved, {n_sw} sweeps, zenith off {b_err:.3f} deg, fallback off {fb_err:.3f} deg, stationary raised={raised}')
    was, now = pano_synthetic.near_the_pole(False), pano_synthetic.near_the_pole(True)
    check('pano: a frame without bright stars is placed by fainter ones (new projects)', was == (6, None) and now[0] == 7 and now[1] < .1, f'{was} -> {now}')
    vs, lev = pano_synthetic.views()
    for k, x in vs.items():
        check(f'pano view: {k} fills the frame, is not mirrored, crops and keeps to the size', x['filled'] > 0.99 and x['way'] and
              x['all'] <= 1 and x['unit'] < 1e-6 and abs(x['cut'] - 0.5) < 0.02 and x['mp'] < 41, str(x))
    check('pano view: straightening to the right lowers the right side', lev[1] > lev[0] + 3, str(lev))
    for k, e in pano_synthetic.free().items():
        check(f'pano, free frame: {k}', e < (.6 if k == 'same picture' else .02), f'{e:.4f}')
    q = pano_synthetic.colours()
    check('pano, colour between photos: the steps go', q['frames agree'] < .3 * q['and did not before'], str(q))
    check('pano, colour between photos: the sky as a whole keeps its colour', q['the sky as a whole keeps its colour'] < .01, str(q))
    q = pano_synthetic.burnt()
    check('pano, colour between photos: a burnt lamp stays white', q[0] < 1e-6 < q[1], str(q))
    low = pano_synthetic.auto_horizon()
    check('pano view: the automatic choice keeps the horizon in the picture', max(low) < -5, str([round(x, 1) for x in low]))
    hi, lo = pano_synthetic.ridge()
    check('pano: a ridge shows once, also where the sky over it had not risen yet', hi > 0.9 and lo < 0.3, f'{hi:.2f} over, {lo:.2f} under')
    e = pano_synthetic.pits()
    check('pano: a square pit in the skyline is closed, valleys and steps stay', e[0] < 0.25 and e[1] == 0 and e[2] == 0, str(e))
    d, dm, n = pano_synthetic.same_as_before()
    check('pano view: the plain projection gives what the older step gave', d < 0.002 and dm < 1e-3 and n > 0.5, f'{d:.5f} {dm:.5f} {n:.2f}')
    for k, e in pano_synthetic.chosen().items():
        check(f'pano, photos chosen by hand: {k}', e < (.005 if 'quick' in k else .5 if 'keep' in k or 'itself' in k else 1e-3), f'{e:.4f}')
    off, turned = pano_synthetic.levelled()
    check('pano: points clicked along the horizon make it level', off < .2, f'{off:.3f} deg, view turned {turned:.1f}')
    with tempfile.TemporaryDirectory() as d:
        same, seen, plain = pano_synthetic.layer_file(d)
    check('pano: a layer for Photoshop reads back the same', same and seen and plain, f'{same} {seen} {plain}')
    import lens_synthetic
    fit, n, bent, flat, hit, marked = lens_synthetic.follow()
    check('lens: stars followed to the edges of a very wide frame', fit == n and bent < .35 and bent < .5 * flat,
          f'{fit}/{n} frames, {bent:.2f} px at the edges, {flat:.2f} with one flat transform')
    check('lens: still hot pixels found, star lines left alone', hit == 1 and marked < 100, f'{hit:.0%} found, {marked} marked for 12 real ones')
    old, new, middle, still = lens_synthetic.corners()
    check('lens: one bend for all frames holds in dark corners, a mount that follows is left alone',
          new < .35 and new < .3 * old and middle < .2 and still, f'{old:.2f} -> {new:.2f} px in the corners, {middle:.2f} in the middle')
    (before, after), same = lens_synthetic.wall()
    check('dark corners: a wall on one side that nobody painted is not the lens; without a wall nothing changes', before > .3 and after < .05 and same, f'corners off by {before:.2f} -> {after:.2f}')
    before, after, same = lens_synthetic.fringes()
    check('lens: red and cyan sides of stars closed, a grey picture untouched', before > .5 and after < .1 and same, f'{before:.2f} -> {after:.2f} px')
    c0, c1, kept, lum, land = lens_synthetic.cast()
    check('sky colour: cyan corners and red middle gone, the band keeps its colour, land and brightness stay',
          c1 < .35 * c0 and kept > .6 and lum < .05 and land == 0, f'spread {c0:.3f} -> {c1:.3f}, band {kept:.0%}, brightness {lum:.1%}')
    wrong, found = lens_synthetic.circled()
    check('star removal: no star kept as a galaxy (it gets a circle round it), a real galaxy is kept', wrong == 0 and found, f'{wrong} stars')
    ring = lens_synthetic.ringed()
    check('dark finish: no ring round a star left in the starless picture', ring < 1.5, f'{ring:.1f} of 255 above the sky')
    grain, heart, w0, w1 = lens_synthetic.halo()
    check('sharpen: no ring round bright stars, no hollow in burnt ones, stars still smaller', grain < 1.15 and heart > .95 and w1 < .85 * w0,
          f'grain x{grain:.2f}, heart/rim {heart:.2f}, width {w0:.2f} -> {w1:.2f} px')
    check('pano template', names(t('pano', lights=['a'])) == ['pano_align', 'pano_view', 'denoise', 'sharpen', 'starnet', 'mw_layers', 'export'])


def sliders(tmp):
    """The finishing sliders: defaults, extremes, and the preview telling the truth."""
    from astrostudio.gui import app as gui
    from astrostudio.preview import FinishPreview
    rng = np.random.default_rng(3)
    h, w = 1000, 3000
    yy, xx = np.mgrid[:h, :w].astype(np.float32)
    blob = np.exp(-((xx - 1500) ** 2 + (yy - 500) ** 2) / (2 * 160 ** 2))[..., None]
    sl = (0.01 + blob * np.array([0.05, 0.02, 0.03]) + rng.normal(0, 3e-4, (h, w, 3))).astype(np.float32)
    dots = np.zeros((h, w), np.float32)
    dots[rng.integers(10, h - 10, 900), rng.integers(10, w - 10, 900)] = rng.uniform(1, 30, 900)
    full = sl + cv2.GaussianBlur(dots, (0, 0), 1.8)[..., None] * 0.9
    quiet = {'log': lambda *_: None}
    rows = {s[0]: s for s in gui.SLIDERS}
    out, crash = [], []
    f2, s2 = full[300:700:2, 1300:1700:2], sl[300:700:2, 1300:1700:2]
    for name in gui.PRESETS:
        base = gui.ui_from_params(gui.preset_params(name))
        out += [(name, k) for k, r in rows.items() if base.get(k) is not None and not r[2] <= base[k] <= r[3]]
        same = gui.params_from_ui(base)
        out += [(name, k, 'changed') for k, v in gui.preset_params(name).items() if same.get(k) != v]
        for k, r in rows.items():
            for v in r[2:4]:
                ui = {**base, 'hsl': {'red': [v, v, v]}} if k.startswith('hsl') else {**base, k: v}
                try:
                    ok = np.isfinite(finishing.finish(f2, s2, gui.params_from_ui(ui), **quiet)[0]).all()
                except Exception:  # noqa: BLE001
                    ok = False
                if not ok:
                    crash.append((name, k, v))
    check('sliders: every preset value is inside its slider and survives it', not out, out or '')
    check('sliders: no end of any slider breaks the picture', not crash, crash or '')
    check('sliders: each one belongs to a layer', set(sum(gui.GROUPS.values(), [])) == set(rows))
    # right is brighter: the number on screen may run against the engine's own value (a < 0)
    wrong = []
    for name in gui.PRESETS:
        base = gui.ui_from_params(gui.preset_params(name))
        for k in ('exposure', 'shadows', 'whites', 'blacks', 'bg_dark', 'obj_lift', 'star_scale', 'small_keep'):
            lo, hi = sorted(rows[k][2:4], key=lambda v, a=rows[k][7][0]: a * v)
            dim, bright = (finishing.finish(full[::2, ::2], sl[::2, ::2], gui.params_from_ui({**base, k: v}), **quiet)[0].mean()
                           for v in (lo, hi))
            wrong += [] if bright > dim else [(name, k)]
    check('sliders: right is brighter for every light slider', not wrong, wrong or '')
    # surface blur: faint texture goes, a clear edge and its colour stay, stars untouched
    pic = np.full((600, 1200, 3), 0.12, np.float32)
    pic[:, 600:] = (0.6, 0.15, 0.2)
    pic += rng.normal(0, 0.01, (600, 1200, 1)).astype(np.float32)              # light and dark mottling, not coloured
    soft = finishing.surface_blur(pic, 1.0)
    check('surface blur: faint texture goes', soft[:, 100:500].std(0).mean() < 0.5 * pic[:, 100:500].std(0).mean())
    check('surface blur: a clear edge and its colour stay', np.abs(soft[:, 601:604].mean((0, 1)) - (0.6, 0.15, 0.2)).max() < 0.02
          and np.abs(soft[:, 596:599].mean((0, 1)) - 0.12).max() < 0.02)
    clean = gui.preset_params('clean')
    core, lay = finishing.finish_core(f2, s2, clean, **quiet), [{}, {}, {}]
    pics = [finishing.post(core, {**clean, **x}, layers=y, **quiet)[0] for x, y in zip(({}, {'soft_edge': 1.0}, {'soft': 1.0}), lay)]
    check('surface blur: off at 0, whatever the edge slider says', np.array_equal(pics[0], pics[1]) and not np.array_equal(pics[0], pics[2]))
    check('surface blur: stars are left alone', np.array_equal(lay[0]['stars'], lay[2]['stars']))
    hue = np.arange(0, 360, 0.5)
    total = sum(finishing._band_weight(hue, b) for b in finishing.HSL_BANDS)
    check('sliders: no hue is left between two colour bands', np.abs(total - 1).max() < 1e-6)
    paths = [str(tmp / f'{n}.fits') for n in ('full', 'starless')]
    for p, a in zip(paths, (full, sl)):
        imageio.write_fits_rgb(p, a)
    prev, light = FinishPreview(*paths), {}
    for v in (0.0, 1.0):
        p = {**gui.preset_params('clean'), 'star_reduce': v}
        big = finishing.finish_core(full, sl, p, **quiet)
        lay = {}
        finishing.post(big, p, layers=lay, **quiet)
        light[v] = lay['stars'].mean(), prev.render(p, 'stars')[0].mean()
    a, b = (light[1.0][i] / light[0.0][i] for i in (0, 1))
    check('sliders: shrinking stars shows in the preview as in the full render', a < 0.8 and b < 0.8 and abs(a - b) < 0.25,
          f'star light left: {a:.2f} full, {b:.2f} preview')


def flatten():
    """The sky surface on made-up skies: corners end level, nebulae stay."""
    H, W = 900, 1350
    y, x = np.mgrid[0:H, 0:W]
    u, v = x / W * 2 - 1, y / H * 2 - 1
    rng = np.random.default_rng(1)
    noise = rng.normal(0, 0.0008, (H, W))
    tex = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 16)
    tex = 1 + 0.5 * tex / tex.std()
    skies = {'flat': 0 * u, 'dark corners': -0.006 * (u * u + v * v) ** 1.5,
             'bright corners': 0.004 * (1 - np.exp(-((u + 0.1) ** 2 + v ** 2) / 0.25))}
    nebula = {'no nebula': 0 * u, 'nebula in the frame': 0.01 * np.exp(-((u + 0.4) ** 2 + (v - 0.1) ** 2) / 0.02) * tex}
    edge = {'nebula on the edge': 0.004 * np.exp(-((u + 1) ** 2 / 0.06 + (v - 0.1) ** 2 / 0.1)) * tex}
    worst, kept = 0.0, 1.0
    for sn, s in skies.items():
        for o in {**nebula, **(edge if sn != 'bright corners' else {})}.values():
            img = np.repeat((0.06 + s + o + noise)[..., None], 3, 2).astype(np.float32)
            e = stages.fit_background(img)[0].mean(2) - s
            e -= np.median(e)
            a, b = H // 6, W // 6
            worst = max([worst] + [abs(e[q].mean()) for q in (np.s_[:a, :b], np.s_[:a, -b:], np.s_[-a:, :b], np.s_[-a:, -b:])])
            if o.any():
                big = o > 0.3 * o.max()
                kept = min(kept, 1 - (e[big] / o[big]).mean())
    check('flatten_bg: bright and dark corners end level', worst < 5e-4, f'worst corner {worst:.1e}')
    check('flatten_bg: nebulae stay', kept > 0.8, f'{kept * 100:.0f} % of the light left')


def cloud_over_hill():
    """The skyline under lit cloud: cloud with no stars right above a dark hill is sky, fog behind a ridge is not."""
    from astrostudio import milkyway as M
    rng = np.random.default_rng(7)
    w, h = 800, 1200
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    hill = 800 + 25 * np.sin(x[0] / 130)

    def scene(lit, extra):
        a = .012 + .004 * y / h + lit
        a = np.where(y > hill, .0010, a) + extra
        a = cv2.GaussianBlur(a.astype(np.float32), (0, 0), 1) + rng.normal(0, .0002, (h, w))
        return np.repeat(a[..., None], 3, 2).astype(np.float32)
    across = np.exp(-((x - 400) / 110) ** 4)
    pt = rng.random((420, 2)) * [w, h]
    pt = pt[pt[:, 1] < np.where(np.abs(pt[:, 0] - 400) < 130, 690, hill[pt[:, 0].astype(int)] - 15)]
    cloud = scene(.014 * across * M._sm(y, 712, 730), 0)
    fog = scene(0, np.where(y > hill + 60, .014 * M._sm(y, hill + 60, hill + 75) * (1 - M._sm(y, hill + 150, hill + 165)), 0))
    err = {}
    for name, a in (('cloud', cloud), ('fog', fog)):
        for new in (False, True):
            row, _ = M.skyline(a, pt / [w, h], cloud=new)
            err[name, new] = float(np.percentile(np.abs(row * h - hill), 99))
    check('milky way: lit cloud right above a hill is sky', err['cloud', True] < 8 < err['cloud', False], err)
    check('milky way: fog under a ridge is still land', err['fog', True] < 8 and err['fog', False] < 8, err)


def milkyway_scene():
    """One picture of the Milky Way with land: a made-up scene with a ridge, a tree and a band whose places are known."""
    from astrostudio import milkyway as M
    rng = np.random.default_rng(5)
    w, h = 1500, 1000
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    ridge = 720 + 60 * np.sin(x[0] / 170) + 25 * np.sin(x[0] / 61)
    sky = .10 + .08 * (y / h) ** 2 + .05 * np.exp(-((y - .5 * x - 60) / 90) ** 2)
    land = y > ridge
    tree = (np.abs(x - 1000) < 22) & (y > ridge[1000] - 150) & ~land
    sl = np.where(land | tree, .006, sky)[..., None] * np.array([1, .97, .95], np.float32)
    sl = np.repeat(sl.mean(2)[..., None], 3, 2) * np.array([1, .97, .95], np.float32) + rng.normal(0, .002, (h, w, 3)) + M.PEDESTAL
    stars = np.zeros((h, w), np.float32)
    pt = (rng.random((900, 2)) * [w, h]).astype(int)
    pt = pt[~(land | tree)[pt[:, 1], pt[:, 0]]]
    stars[pt[:, 1], pt[:, 0]] = 10 ** rng.uniform(0, 1.3, len(pt))
    rgb = (sl + cv2.GaussianBlur(stars, (0, 0), 1.2)[..., None]).astype(np.float32)
    sl = np.maximum(sl, 0).astype(np.float32)
    row, clear = M.skyline(rgb, pt[:400] / [w, h])
    col = np.abs(np.arange(M.COLS) / M.COLS * w - 1000) > 60                # the line need not follow the tree
    off = np.abs(row * h - np.interp(np.arange(M.COLS) / M.COLS * w, x[0], ridge))[col]
    check('milky way: the skyline is found', np.percentile(off, 95) < 12, f'95 % within {np.percentile(off, 95):.1f} px of {h}')
    mask = M.line_mask(row, clear, w, h)
    core = M.prepare(rgb, sl, mask)
    q = {k: M.develop(core, {'style': k}) for k in M.STYLES}
    s = q['slate'].mean(2)
    cut = np.s_[int(ridge[1000]) - 120:int(ridge[1000]) - 60]
    check('milky way: a tree on the ridge stays dark', s[cut][:, 995:1005].mean() < .6 * s[cut][:, 900:950].mean(),
          f'{s[cut][:, 995:1005].mean():.3f} against {s[cut][:, 900:950].mean():.3f}')
    r = {k: np.median(v[:200, 900:], (0, 1)) for k, v in q.items()}
    check('milky way: the looks differ and none has a red sky', r['blue'][2] > 1.3 * r['blue'][0] and
          all(v[0] <= v[2] + .01 for v in r.values()), {k: np.round(v, 2).tolist() for k, v in r.items()})
    g = np.median(M.develop(core, {'style': 'blue', 'tint': 0})[:200, 900:], (0, 1))
    check('milky way: without tint the sky is grey', np.ptp(g) < .02, np.round(g, 3).tolist())
    full = M.develop(core, {'style': 'slate'}, (rgb, sl))
    check('milky way: the preview shows what the full render gives', np.abs(cv2.blur(full, (9, 9)) - cv2.blur(q['slate'], (9, 9))).mean() < .01)
    check('milky way template', [x['stage'] for x in presets.template('milkyway', linear='a')] ==
          ['load', 'mw_split', 'denoise', 'sharpen', 'starnet', 'mw_layers', 'export'])
    fn = M.develop(core, {'style': 'natural'}, (rgb, sl))
    check('milky way, natural colour: the preview shows what the full render gives',
          np.abs(cv2.resize(fn, q['natural'].shape[1::-1], interpolation=cv2.INTER_AREA) - q['natural']).mean() < .01)
    # a sky that mw_split made level: one background, one curve for sky and land
    far = (y > ridge - 70) & ~land
    lin = np.where(land, .008, np.where(far, .06, .10 + .03 * np.exp(-((y - .5 * x - 60) / 90) ** 2)))[..., None]
    lsl = (lin * np.array([1, 1, 1], np.float32) + rng.normal(0, .001, (h, w, 3)) + M.PEDESTAL).astype(np.float32)
    lrgb = (lsl + cv2.GaussianBlur(stars, (0, 0), 1.2)[..., None]).astype(np.float32)
    up = M.line_mask((ridge - 70)[(np.arange(M.COLS) * w / M.COLS).astype(int)] / h, np.ones(M.COLS), w, h)
    core = M.prepare(lrgb, lsl, up, flat=True)
    small, big = M.develop(core, {'style': 'natural'}), M.develop(core, {'style': 'natural'}, (lrgb, lsl))
    v = cv2.resize(big, (w, h), interpolation=cv2.INTER_AREA).mean(2)
    # column by column: the sky right above the ranges, the far range, the near land
    sk = v[:480]
    ab, fr, nr = (np.array([np.median(v[int(r) + p:int(r) + q, i]) for i, r in enumerate(ridge)]) for p, q in ((-115, -85), (-45, -25), (60, 100)))
    check('milky way, level sky: no dead black, corners as bright as the middle', np.percentile(sk, 1) > .08 and
          .8 < np.median(v[20:90, -120:-20]) / np.median(v[300:400, 1200:1300]) < 1.25, f'{np.percentile(sk, 1):.2f}')
    check('milky way, level sky: sky, far range and near land keep their order',
          np.percentile(fr / ab, 98) < .85 and np.percentile(nr / fr, 98) < .7, [round(float(np.median(q)), 3) for q in (ab, fr, nr)])
    dim = np.median(M.develop(core, {'style': 'natural', 'sky_ev': -1})[:480]) / np.median(small[:480])
    check('milky way, level sky: the brightness slider is not undone by the automatic level', .4 < dim < .85, f'-1 EV: x{dim:.2f}')
    check('milky way, level sky: the preview shows what the full render gives',
          np.abs(cv2.resize(big, small.shape[1::-1], interpolation=cv2.INTER_AREA) - small).mean() < .01)
    check('new milky way projects start neutral: no slider set', next(s for s in presets.template('milkyway', linear='a')
                                                                              if s['stage'] == 'mw_layers')['params'] == {'mw_seen': 1.0, 'local_tone': 1.0})
    regions(lrgb, lsl, up)
    milkyway_region()
    sky_glow()


def regions(rgb, sl, mask):
    """mwlayers: at the defaults one curve and nothing else; every slider acts, and only in its own region."""
    from astrostudio import mwlayers as R
    h, w = mask.shape
    y, x = np.mgrid[0:h, 0:w]
    rgb, sl = rgb.copy(), sl.copy()
    glow = np.exp(-((x - 500) ** 2 + (y - 310) ** 2) / 300).astype(np.float32)                      # a hydrogen cloud in the band
    for a in (rgb, sl):
        a *= np.array([1.06, 1, .94], np.float32)                                                     # a grey picture has no colour to edit
        a[..., 0] += .08 * glow
    rgb[..., 2] += .3 * (rgb - sl)[..., 2]                                                          # blue stars
    c = R.prepare(rgb, sl, mask)
    base = R.develop(c, {})
    check('regions: at the defaults the picture is the file under one curve',
          np.abs(base - np.minimum(R.curve(rgb - .002, c['s0'], c['white']), 1)).max() < 1e-5)
    kept, lin = R.develop(c, {'keep_colour': True}), np.maximum(rgb - .002, 0)
    lum = lin @ np.array([.25, .5, .25], np.float32)
    use = (lum > .5 * c['s0']) & (kept.max(2) < .98) & (lin.min(2) > 0)
    drift = np.abs(kept / kept.sum(2, keepdims=True) - lin / lin.sum(2, keepdims=True))[use].max()
    check('regions: the curve of new projects keeps the colours and the brightness of a grey', drift < 1e-3 and kept.max() <= 1 + 1e-6 and
          np.abs(R.curve_colour(np.full((1, 3), .05, np.float32), c['s0'], c['white']) - R.curve(.05, c['s0'], c['white'])).max() < 1e-4, f'{drift:.5f}')
    check('regions: the hydrogen cloud is found', c['has_ha'])
    d, dl = rgb.copy(), sl.copy()
    for a in (d, dl):
        a[..., 0] -= .08 * glow
        a += (np.array([.08, .035, .005], np.float32) * glow[..., None])                              # starlight reddened by dust
    found = float(R.prepare(d, dl, mask)['ha'].sum() / max(c['ha'].sum(), 1e-9))
    check('regions: starlight reddened by dust is not taken for hydrogen', found < .1, f'{found:.3f} of the hydrogen cloud')
    S, land = c['S'] == 1, c['S'] == 0
    # a ridge smeared by a tracking mount: whatever the sliders do, the edge runs evenly from sky to land
    yy = np.mgrid[0:900, 0:700][0].astype(np.float32)
    al = np.clip((640 - yy) / 60 + .5, 0, 1)                                                        # sky share, 60 px wide
    q = (.1 * al + .01 * (1 - al) + .002)[..., None] * np.ones(3, np.float32)
    e = R.prepare(q, q, (yy < 625).astype(np.float32))
    rim = 0.
    for p in ({'ground_ev': 2.}, {'sky_ev': -1.}, {'sky_ev': 1.}):
        v = R.develop(e, p)[540:760, 100:600].mean((1, 2))
        rim = max(rim, float(np.maximum(v[1:] - np.minimum.accumulate(v)[:-1], 0).max() / v[0]))
    check('regions: no bright or dark rim along a smeared ridge', rim < .03, f'{rim:.3f} of the sky')
    H = np.arange(0, 360, .5)
    check('regions: every hue belongs to one colour range', np.abs(sum(R.hue_weight(H, h) for h in R.HUES) - 1).max() < 1e-6)
    chart, L = np.zeros((40, 60, 3), np.float32), np.full((40, 60), .2, np.float32)
    chart[:, :30], chart[:, 30:] = (.05, -.02, -.03), (-.03, -.02, .05)                               # red beside blue
    k = R._saturation({**R.DEFAULTS, 'bg_sat_red': 1.}, 'bg_sat', chart, L)
    q = R._band_saturation({**R.DEFAULTS, 'mw_sat_red': 1.}, chart, L)
    check('regions: a colour range leaves the other colours alone', all(x[:, :30].min() > 1 and np.abs(x[:, 30:]).max() < 1e-6 for x in (k, q)))
    band = lambda **q: R._band_saturation({**R.DEFAULTS, **q}, chart, L)  # noqa: E731
    check('regions: the colour of the Milky Way goes far, and starts gently', abs(band(mw_sat=1.) + 1 - R.BAND_COLOUR) < 1e-4 and band(mw_sat=.2) < .4 and band(mw_sat=-1.) == -1)
    q = band(mw_sat=1., mw_sat_red=-1.)
    check('regions: one colour of the Milky Way turned off is off, however strong the rest', np.abs(q[:, :30] + 1).max() < 1e-4 and np.abs(q[:, 30:] + 1 - R.BAND_COLOUR).max() < 1e-3)
    rng = np.random.default_rng(5)
    r = 1 + rng.normal(0, .02, (100, 100))
    r[:20] = 2
    g = R._above(r, r < 1.5, 1.)
    check('regions: the guard keeps the background, not the light over it', g[:20].min() == 1 and g[20:].mean() < .05)
    bad, idle, off = [], [], 0.
    for k, d in R.DEFAULTS.items():
        if k.endswith('_guard') or k.rsplit('_', 1)[-1] in R.HUES or k.startswith('bge') or k in R.CHOICES or k in R.SPANS:             # hue by hue: checked above; bge: sky_glow(); no sliders: plates_synthetic
            continue
        p = {k: {'cool': 1.5, 'stars': .3, 'small_stars': 0.}.get(k, .8)}
        q = R.develop(c, p)
        diff = np.abs(q - base).max(2)
        if diff.max() < .01:
            idle.append(k)
        whole = k in ('exposure', 'contrast', 'highlights', 'shadows', 'whites', 'blacks', 'temp', 'tint_gm', 'saturation', 'dehaze')
        if not whole and diff[S if k.startswith('ground') else land].max() > 1e-6:
            bad.append(k)
        off = max(off, float(np.abs(R.develop(c, p, (rgb, sl)) - q).mean()))
    check('regions: every slider changes the picture', not idle, idle)
    check('regions: sky sliders leave the land alone, land sliders the sky', not bad, bad)
    check('regions: the preview shows what the full render gives', off < .004, f'{off:.4f}')


def milkyway_region():
    """mwlayers: which part of the sky counts as the Milky Way, and that it has no edge to see. A made-up sky with a town's glow over
    one side, a band with a dark lane, stars, a dark hill with fog lit from below: once painted as land, once not."""
    from astrostudio import mwlayers as R
    rng = np.random.default_rng(11)
    h, w = 720, 1080
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    wave = cv2.resize(rng.normal(0, 1, (9, 13)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    axis = (x - w / 2) * .8 + (y - h / 2) * .6
    d = axis + 18 * wave                                                                            # distance from the middle of the band
    mw = .5 * np.exp(-(d / 75) ** 2) * (1 - .75 * np.exp(-((d - 15) / 16) ** 2))
    glow = np.stack([.9 * np.exp(-x / 260), 1.6 * np.exp(-x / 300), .5 * np.exp(-x / 280)], 2)      # green, brightest at the left
    sky = .03 * (np.array([.9, 1, 1.05], np.float32) * (1 + glow) + mw[..., None] * np.array([1.2, 1, .7], np.float32))
    pts = np.zeros((h, w), np.float32)
    p = (rng.random((9000, 2)) * [w, h]).astype(int)
    pts[p[:, 1], p[:, 0]] = 10 ** rng.uniform(-1, .7, len(p))
    hill = y > 600 + 40 * np.sin(x / 110)
    fog = hill & (y > 660) & (x > 600)
    st = np.where(hill, 0, cv2.GaussianBlur(pts, (0, 0), 1.))[..., None]
    sl = np.where(hill[..., None], .004, sky) + np.where(fog, .2, 0)[..., None]
    sl = (sl + rng.normal(0, .0004, (h, w, 3)) + R.PEDESTAL).astype(np.float32)
    rgb = (sl + st).astype(np.float32)
    sol = {'lat': (cv2.resize(axis, (90, 60)) * .09).tolist()}
    how = {'unit': 4.}
    core, plain, high = ~hill & (np.abs(d) < 45) & (y < 540), ~hill & (np.abs(d) > 260) & (y < 540), y < 485      # open sky: over the hill it fades on purpose, within a tenth of the height
    slope = lambda b: float(np.percentile(np.hypot(*np.gradient(cv2.GaussianBlur(b, (0, 0), 2)))[high], 99.9)) * w  # noqa: E731
    for name, m in (('land painted', (~hill).astype(np.float32)), ('land not painted', np.ones((h, w), np.float32))):
        c = R.prepare(rgb, sl, m, sol, work=w, own=True)
        b = c['band']
        check(f'milky way region, {name}: the glow and the land are not in it', b[core].mean() > .8 and b[plain].mean() < .07 and b[fog].mean() < .05,
              f'band {b[core].mean():.2f}, sky {b[plain].mean():.3f}, fog {b[fog].mean():.3f}')
        check(f'milky way region, {name}: it fades out, no edge', slope(b) < 7, f'from 1 to 0 over {100 / slope(b):.1f} % of the width')
        ya, yb = (R.develop(c, {**how, **q}) for q in ({}, {'mw_sat': 1., 'mw': .5}))
        off = np.abs(cv2.GaussianBlur(yb - ya, (0, 0), 6))
        check(f'milky way region, {name}: its sliders leave the empty sky alone', off[plain].max() < .012 < .03 < off[core].mean(1).max(),
              f'{255 * off[plain].max():.1f}/255 there, {255 * off[core].mean(1).max():.0f}/255 in the band')
        full = np.abs(R.develop(c, {**how, 'mw_sat': 1., 'mw': .5}, (rgb, sl)) - yb).mean()
        check(f'milky way region, {name}: the preview shows what the full render gives', full < .004, f'{full:.4f}')
    # the surface of the sky ran away in red over a corner only the band covers: a red cloud that is not there
    Y, X = np.mgrid[0:40, 0:64] / np.array([40, 64])[:, None, None]
    front = np.log(.03 * np.stack([.9 - .1 * X, np.ones((40, 64)), 1.02 + .05 * Y], 2))
    share = .3 * np.exp(-((Y - .1 - .3 * X) / .25) ** 2)
    tiles = np.exp(front) * (1 + share[..., None] * np.array([1.12, 1, .92]))
    plain, clear = share < .06, np.ones((40, 64), bool)
    away = np.stack([-.4 * np.clip(1 - np.hypot(X, Y) / .5, 0, 1), np.zeros((40, 64)), np.zeros((40, 64))], 2)
    tone = lambda q: q[..., 0] - q[..., 1]  # noqa: E731
    bad, kept = R._front_colour(tiles, front + away, clear, plain), R._front_colour(tiles, front, clear, plain)
    off = float(np.abs(tone(bad) - tone(front))[:8, :8].max())
    check('milky way region: the sky under the band cannot have a colour nobody sees', off < .2 < .3 < np.abs(tone(away)[:8, :8]).max(), f'red off by {100 * off:.0f} %, was {100 * np.abs(tone(away)[:8, :8]).max():.0f} %')
    check('milky way region: a sky that fits what is seen stays as fitted', np.abs(kept - front).max() < .01, f'{np.abs(kept - front).max():.4f}')
    old = R.prepare(rgb, sl, m, sol, work=w)
    check('milky way region: projects from before the painted land keep theirs', old['model'] is None and slope(old['band']) > 14)
    few = R.prepare(rgb, sl, np.where((x < 90) & (y < 90), 1, 0).astype(np.float32), sol, work=w, own=True)
    # colour of the band: none where there is no light, little on the blue side unless asked for, and a ceiling
    sky1, (yy1, xx1) = np.ones((400, 800), np.float32), np.mgrid[0:400, 0:800].astype(np.float32)
    off0 = {**R.DEFAULTS}
    paint = lambda rgb1, r1, **q: R._band_colour(np.float32([[rgb1]]), np.float32([[r1]]), np.float32([[1.]]), {**off0, **q})[0, 0]  # noqa: E731
    warm, blue = (.1, 0, -.1), (-.1, 0, .1)
    check('milky way region: a dark lane is given no colour', np.abs(paint(blue, .9)).max() < 1e-6 and np.abs(paint(warm, .9)).max() < 1e-6)
    check('milky way region: the core goes warm, not blue, unless blue is asked for', paint(warm, 1.5)[0] > .09 and paint(blue, 1.5)[2] < .03 < .09 < paint(blue, 1.5, mw_sat_blue=1.)[2])
    top = paint((9., 0, -9.), 1.5)
    check('milky way region: its colour has a ceiling', np.sqrt((top ** 2).sum()) < R.BAND_FULL * 1.01 and top[0] == -top[2], f'{np.sqrt((top ** 2).sum()):.2f}')
    # a sky that is not grey, and in it a lane at .8 of its light and of its very colour: the slider must leave it as it is
    tone = np.float32([.7, 1., .87])
    lane = np.tile(tone, (400, 800, 1)) * (1 - .2 * np.exp(-((yy1 - 200) / 60) ** 2))[..., None] * .03
    front = np.tile(tone, (400, 800, 1)) * .03
    k = {'S': sky1, 'u': 1., 's0': .027, 'band': sky1, 'where': sky1, 'near': sky1, 'D': lane.mean(2), 'around': front.mean(2), 'layers': (), 'model': (front,),
         'C': lane - lane.mean(2, keepdims=True), 'Ca': 0 * lane, 'ha': 0 * sky1, 'Lg': lane.mean(2), 'alone': front.mean(2)}
    d1 = R._maps(k, {**off0, 'mw_sat': 1.})[1]
    check('milky way region: a lane darker than the sky does not turn blue', np.abs(d1).max() < 1e-4 * .03, f'{np.abs(d1).max() / .03:.5f} of the sky')
    cream = lane + np.float32([1.2, 1., .7]) * .01                              # the band's own light on top of that sky
    k2 = {**k, 'D': cream.mean(2), 'C': cream - cream.mean(2, keepdims=True), 'Lg': cream.mean(2), 'around': front.mean(2)}
    left = (cream + R._maps(k2, {**off0, 'bg_sat': -1.})[1])[5, 5] - .03 * tone.mean()
    check('milky way region: a grey sky is grey in front of the band too, the band keeps its own colour', np.abs(left - np.float32([1.2, 1., .7]) * .01).max() < 4e-4, np.round(left * 100, 3).tolist())
    # the Milky Way slider in new projects raises the band's own light, not the grey sky in front of it: as bright as before, but coloured
    k3 = {**k2, 'layers': R._layers(k2['D'], k2['around'], sky1, 1.)}
    def lit(**q):
        G, more = R._maps(k3, {**off0, 'mw': 1., **q})[:2]
        return ((cream if more is None else cream + more) * G)[5, 5]
    gone = lambda v: 1 - v.min() / v.max()  # noqa: E731
    was, now, grey = lit(), lit(own_band=True), lit(own_band=True, mw_sat=-1.)
    check('milky way region: raised light has the colour of the band', gone(now) > 1.3 * gone(was) and gone(now) < gone(np.float32([1.2, 1., .7])) and now.argmin() == 2, f'{100 * gone(was):.0f} -> {100 * gone(now):.0f} %')
    check('milky way region: it is as bright as it was', abs(now.mean() / was.mean() - 1) < 1e-3, f'{now.mean() / was.mean():.4f}')
    check('milky way region: colour at the far left is still grey', gone(grey) < .01, f'{100 * gone(grey):.1f} %')
    at0, plain0 = R._maps(k3, {**off0, 'own_band': True}), {**k3, 'D': front.mean(2), 'C': front - front.mean(2, keepdims=True), 'layers': R._layers(front.mean(2), front.mean(2), sky1, 1.)}
    more = R._maps(plain0, {**off0, 'mw': 1., 'own_band': True})[1]
    check('milky way region: nothing where there is no band, or with the slider at 0', at0[0] is None and at0[1] is None and (more is None or np.abs(more).max() < 1e-7))
    # a narrow bright core beside a wide pale end (the first soft mask left .24 of the core): the mask must be whole on both, fade slowly and leave the far sky alone
    shape = np.zeros_like(sky1)
    shape[:, :260], shape[160:240, 260:560] = 1, 1
    soft = R._feather(cv2.GaussianBlur(shape, (0, 0), 6), sky1, np.full_like(sky1, 400), .5)
    check('milky way region: the soft mask is whole on the narrow core too', soft[200, 480] > .6 and soft[200, 100] > .9 and soft[200, 780] < .1
          and np.abs(np.diff(soft, axis=0)).max() < .03, f'core {soft[200, 480]:.2f}, wide end {soft[200, 100]:.2f}, far {soft[200, 780]:.2f}')
    # the sliders of the band: its glow comes forward more than its grain, lanes do not go to black, a hard edge is not driven on
    glow = np.exp(-((yy1 - 200) / 90) ** 2)
    light = 1 + .4 * glow * (1 + .1 * np.sin(xx1 / 2.5)) - .5 * np.exp(-((xx1 - 400) / 14) ** 2) * glow
    k = {'layers': R._layers(light, np.ones_like(light), sky1, 1.), 'near': sky1}
    check('milky way region: the layers of light add up to the whole', np.abs(sum(k['layers']) - np.log(light)).max() < 1e-4)
    g = np.log(light) + R._glow(k, 1.)
    wave = lambda x: float(np.ptp(x[200, 600:700]))  # noqa: E731
    rise = lambda x: float(x[200, 600:700].mean() - x[5, 600:700].mean())  # noqa: E731
    check('milky way region: the slider raises the glow, not the grain', rise(g) > 2.4 * rise(np.log(light)) and wave(g) / wave(np.log(light)) < .8 * rise(g) / rise(np.log(light)),
          f'glow x{rise(g) / rise(np.log(light)):.2f}, grain x{wave(g) / wave(np.log(light)):.2f}')
    d1 = R._relief(k, 1.)
    check('milky way region: more detail has a limit at a hard edge', .05 < np.abs(d1).max() < sum(q * m for q, m in R.BAND_RELIEF) and np.allclose(R._relief(k, -1.), -d1))
    check('milky way region: too little sky to tell, still a picture', few['model'] is None and np.isfinite(R.develop(few, {**how, 'mw': 1., 'mw_sat': 1.})).all())


def sky_glow():
    """mwlayers: background extraction (where the Milky Way is: milkyway_region()). A made-up sky with a town's glow over one side, a band with a
    dark lane, stars, a dark hill with fog lit from below: once painted as land, once not."""
    from astrostudio import mwlayers as R
    rng = np.random.default_rng(11)
    h, w = 720, 1080
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    wave = cv2.resize(rng.normal(0, 1, (9, 13)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    d = ((x - w / 2) * .8 + (y - h / 2) * .6) + 18 * wave                                           # distance from the axis of the band
    mw = .5 * np.exp(-(d / 75) ** 2) * (1 - .75 * np.exp(-((d - 15) / 16) ** 2))
    glow = np.stack([.9 * np.exp(-x / 260), 1.6 * np.exp(-x / 300), .5 * np.exp(-x / 280)], 2)      # green, brightest at the left
    sky = .03 * (np.array([.9, 1, 1.05], np.float32) * (1 + glow) + mw[..., None] * np.array([1.2, 1, .7], np.float32))
    pts = np.zeros((h, w), np.float32)
    p = (rng.random((9000, 2)) * [w, h]).astype(int)
    pts[p[:, 1], p[:, 0]] = 10 ** rng.uniform(-1, .7, len(p))
    hill = y > 600 + 40 * np.sin(x / 110)
    fog = hill & (y > 660) & (x > 600)
    st = np.where(hill, 0, cv2.GaussianBlur(pts, (0, 0), 1.))[..., None]
    sl = np.where(hill[..., None], .004, sky) + np.where(fog, .2, 0)[..., None]
    sl = (sl + rng.normal(0, .0004, (h, w, 3)) + R.PEDESTAL).astype(np.float32)
    rgb = (sl + st).astype(np.float32)
    sol = {'lat': (cv2.resize(((x - w / 2) * .8 + (y - h / 2) * .6), (90, 60)) * .09).tolist()}
    how = {'unit': 4.}
    on = {**how, 'bge': 1.}
    free = ~hill & (np.abs(d) > 260) & (y < 560)
    even = lambda q: max(float(q[free][:, i].std() / q[free][:, i].mean()) for i in range(3))  # noqa: E731
    linear = lambda c, q: c['sl'] + (R.levelled(c, 1.)['off'] if q.get('bge') else 0)  # noqa: E731
    for name, m in (('land painted', (~hill).astype(np.float32)), ('land not painted', np.ones((h, w), np.float32))):
        c = R.prepare(rgb, sl, m, sol, work=w, own=True)
        a, b = linear(c, how), linear(c, on)
        check(f'sky glow, {name}: background extraction evens the sky', even(cv2.GaussianBlur(b, (0, 0), 4)) < .07 < .3 < even(a),
              f'{even(a):.2f} -> {even(cv2.GaussianBlur(b, (0, 0), 4)):.3f}')
        core = ~hill & (np.abs(d) < 60) & (y < 560)
        kept = float((b[core].mean(0) - np.median(b[free], 0)).mean() / (.03 * mw[core].mean()))
        check(f'sky glow, {name}: the Milky Way keeps its light', .8 < kept < 1.25, f'{100 * kept:.0f} %')
        ya, yb = R.develop(c, how), R.develop(c, on)
        off = np.abs(yb - ya).max(2)
        dark = hill & ~fog & (y > 660)
        land = c['S'] == 0                                       # past the soft edge between sky and land
        check(f'sky glow, {name}: the land is not blackened or lit', (land[hill].mean() > .8 and off[land].max() == 0 and off[fog].max() < 1 / 255) if 'not' not in name else
              .6 < float(b[dark].mean() / a[dark].mean()) < 1.15 and .8 < float(b[fog].mean() / a[fog].mean()) < 1.1,
              f'hill {b[dark].mean() / a[dark].mean():.2f}, fog {b[fog].mean() / a[fog].mean():.2f}')
        half = R.develop(c, {**on, 'bge_amount': .5})
        check(f'sky glow, {name}: the amount works, 0 = off', np.abs(R.develop(c, {**on, 'bge_amount': 0.}) - ya).max() == 0 and
              ya[free].mean() > half[free].mean() > yb[free].mean())
        full = np.abs(R.develop(c, on, (rgb, sl)) - yb).mean()
        check(f'sky glow, {name}: the preview shows what the full render gives', full < .004, f'{full:.4f}')
    few = R.prepare(rgb, sl, np.where((x < 90) & (y < 90), 1, 0).astype(np.float32), sol, work=w, own=True)
    check('sky glow: too little sky, nothing is touched', np.array_equal(R.develop(few, on), R.develop(few, how)) and
          not few['model'] and few['glow'] is False)


def camera_colours():
    """colour.py: the matrix of a camera, and what it does to a picture"""
    m = np.array([[1.6, -.4, -.2], [-.14, 1.5, -.36], [.02, -.41, 1.39]], np.float32)
    g = camera.true_colour(np.full((4, 4, 3), .3, np.float32), m, .3)
    check('camera colours: grey stays grey, no matrix without a RAW', np.abs(g - .3).max() < 1e-4 and camera.colour_matrix('a.fits') is None and
          camera.colour_matrix('a.NEF') is None)
    sky = np.random.default_rng(0).normal(.02, .001, (90, 90, 3)).astype(np.float32)
    sky[::30, ::30] = .9                                                                         # stars
    sky[40:50, 40:50] += np.array([.02, .005, .005], np.float32)
    z = camera.true_sky_colour(sky, m)
    check('camera colours: deep sky keeps its background, a red nebula gets redder', np.abs(np.median(z, (0, 1)) - .02).max() < 2e-4 and
          np.ptp(z[42:48, 42:48].mean((0, 1))) > 1.3 * np.ptp(sky[42:48, 42:48].mean((0, 1))))
    dso = next(s['params'] for s in presets.template('camera', lights=['a.NEF']) if s['stage'] == 'spcc')
    check('camera colours: every kind of new project uses them', dso.get('colour') == 'a.NEF' and
          all(any(s['params'].get('colour') for s in presets.template(k, **kw)) for k, kw in (
              ('linear', {'linear': 'x.fits'}), ('milkyway', {'linear': 'x.tif'}), ('stacks', {'stacks': ['x.fits']}),
              ('dwarf', {'sessions': ['x'], 'calib_dir': 'y'}))))
    patch = np.full((120, 120, 3), .02, np.float32) + np.random.default_rng(1).normal(0, 1e-4, (120, 120, 3)).astype(np.float32)
    patch[::40, ::40] = .9
    old, teal = patch.copy(), patch.copy()
    old[30:90, 30:90] += np.array([.0101, .01, .0082], np.float32)
    teal[30:90, 30:90] += np.array([.004, .01, .009], np.float32)
    f = lambda a: (camera.true_sky_colour(a, m)[50:70, 50:70] - .02).mean((0, 1))  # noqa: E731
    fringe = camera.true_colour(np.array([[.1, .14, .32]], np.float32), m)[0]
    check('camera colours: the violet fringe of a star is no bluer than a hot star', fringe[2] < 2.7 * fringe[0], np.round(fringe, 3).tolist())
    check('camera colours: a galaxy does not turn green, oxygen stays teal', f(old)[0] > f(old)[1] > f(old)[2] and
          f(teal)[1] > 1.8 * max(f(teal)[0], 1e-9), np.round([f(old), f(teal)], 4).tolist())
    # a galaxy that fills the frame: its own light is no noise, so the rim loses at least half its green too. Its colour after the
    # balance and its noise are those of M31 of a Dwarf 3 (2026-12-31), where the rim went from 8.2 to -0.9 % and from 5.4 to -4.8 %
    H, W = 1440, 2400                                          # wide against the 24 px between two points of the measure, as a real one is
    yy, xx = np.mgrid[:H, :W]
    disc = np.maximum(np.exp(-np.hypot((xx - 1200) / 260, (yy - 720) / 156)) * .004 - 4e-5, 0)[..., None]
    rng = np.random.default_rng(2)
    blot = cv2.GaussianBlur(rng.normal(0, 1, (H, W, 3)).astype(np.float32), (0, 0), 10)              # a stack has fine grain and wide blotches
    wide = (.02 + disc * np.array([1.015, 1, .89]) + rng.normal(0, 5e-5, (H, W, 3)) + blot / blot.std() * 2e-5).astype(np.float32)
    rim, corner = (disc[..., 0] > .0002) & (disc[..., 0] < .0004), disc[..., 0] == 0
    light = lambda z: z[rim].mean(0, dtype=float) - z[corner].mean(0, dtype=float)  # noqa: E731   32 bits lose the light in so long a sum
    green = lambda v: float(v[1] / np.sqrt(v[0] * v[2]) * np.exp(np.interp(np.log(v[2] / v[0]), [-1.15, -.40, .14], [-.31, -.10, .04]) / 2) - 1)  # noqa: E731
    was, now = (green(light(camera.true_sky_colour(wide, colour.TYPICAL, k))) for k in (False, True))
    check('camera colours: nor does the rim of one that fills the frame', was > .08 and -.05 < now < .5 * was, f'green over starlight {100 * was:.1f} % -> {100 * now:.1f} %')
    # the picture says which camera: that matrix adds more green, and the rim of M31 of a Dwarf 3 stayed green in the finished picture
    named = colour.by_sensor('Sony IMX678')
    was, half, now, plain = [green(light(camera.true_sky_colour(wide, named, k))) for k in (False, True, 2)] + [green(light(camera.true_sky_colour(wide, colour.TYPICAL, 2)))]
    check('camera colours: nor with the matrix of a named camera', was > .12 and abs(now) < .04 and abs(plain) < .04, f'{100 * was:.1f} % -> {100 * half:.1f} % -> {100 * now:.1f} %, average matrix {100 * plain:.1f} %')
    oxy = wide + (np.exp(-np.hypot(xx - 190, yy - 180) / 60)[..., None] * np.array([.0008, .003, .0027])).astype(np.float32)
    k = np.hypot(xx - 190, yy - 180) < 35
    x = [(camera.true_sky_colour(oxy, colour.TYPICAL, g) - .02)[k].mean(0) for g in (False, True, 2)]
    check('camera colours: and oxygen beside it stays teal', all(np.abs(v / x[0] - 1)[1:].max() < .03 and v[1] > 1.8 * max(v[0], 1e-9) for v in x[1:]), np.round(x, 5).tolist())
    # M42 without flats: hydrogen in a sky the lens made green in the middle. The first cure for M31 turned it magenta
    # (as measured there, over the middle value of the frame: red over green .88, blue over red 1.03)
    r2 = np.minimum(np.hypot((xx - 1200) / 1200, (yy - 720) / 720) ** 2, 1.5)
    red = np.exp(-(np.hypot(xx - 1000, yy - 800) / 330) ** 4)
    glow = (1.5 - r2)[..., None] * np.array([.0022, .0028, .00255]) + red[..., None] * np.array([.00013, .00001, .00001])
    glow = (.02 + glow @ np.linalg.inv(colour.TYPICAL).T + rng.normal(0, 5e-5, (H, W, 3)) + blot / blot.std() * 2e-5).astype(np.float32)
    lost = [camera.true_sky_colour(glow, colour.TYPICAL, g)[red > .5][:, 1].mean(dtype=float) for g in (False, True, 2)]
    check('camera colours: hydrogen in a sky the lens made green does not turn magenta', max(abs(v - lost[0]) for v in lost) < 3e-5, f'green changed by {1e5 * (lost[1] - lost[0]):+.1f}e-5 and {1e5 * (lost[2] - lost[0]):+.1f}e-5, the hydrogen has 13e-5 of red')
    # a warm star in there kept its light but lost the green around it: a violet ring, 12 to 18 px out
    for cy, cx in ((700, 900), (820, 1100), (900, 960), (560, 1500), (300, 420)):
        glow += (np.exp(-(np.hypot(xx - cx, yy - cy) / 2.2) ** 2)[..., None] * np.array([.3, .27, .2])).astype(np.float32)
    x = [camera.true_sky_colour(glow, colour.TYPICAL, g)[..., 1] for g in (False, True, 2)]
    ring = np.min([np.mean((v - x[0])[(q > 10) & (q < 20)]) for cy, cx in ((700, 900), (820, 1100), (900, 960), (560, 1500), (300, 420)) for q in [np.hypot(xx - cx, yy - cy)] for v in x[1:]])
    check('camera colours: nor does a star in it get a violet ring', ring > -3e-5, f'green around the stars changed by {1e5 * ring:+.1f}e-5')
    check('camera colours: an empty sky is left as it was', max(np.abs(camera.true_sky_colour(patch, m, g) - camera.true_sky_colour(patch, m)).max() for g in (True, 2)) < 2e-5)
    check('camera colours: new projects measure it that way', dso.get('grain') == 2)
    check('camera colours: unknown camera, finished picture', np.allclose(colour.find(True, {}, lambda *_: None), colour.TYPICAL) and
          colour.find(True, {'colour_done': True}, lambda *_: None) is None and np.abs(colour.TYPICAL.sum(1) - 1).max() < 1e-5)
    check('camera colours: astronomy cameras by name', [colour.chip(n) for n in ('ZWO ASI2600MC Pro', 'Seestar S50', 'Nikon D600', 'Sony ILCE-7')] ==
          ['Sony IMX571', 'ZWO Seestar S50', None, None])
    burnt, blue = camera.true_colour(np.array([[1, .9, .8], [.02, .05, .3]], np.float32), m, 1.)
    check('camera colours: a burnt lamp keeps its colour, a deep blue one does not turn violet', np.abs(burnt - [1, .9, .8]).max() < 1e-4 and
          blue.min() >= 0 and blue[0] <= blue[1] < blue[2], np.round([burnt, blue], 3).tolist())


def milkyway_split(tmp):
    """The mw_split step itself, run the way a project runs it, on a made-up fixed-tripod stack with a pink lamp."""
    from astrostudio import stages_milkyway as SM
    lum, line = np.full((1000, 800), .01, np.float32), np.full(800, .7, np.float32)
    lum[:700] = .1
    line[300:380] = .78
    lit, valley = lum.copy(), lum.copy()
    lit[730:780, 300:380] = .2                                                # a tent under the ridge
    valley[:780, 300:380] = .1                                                # sky down to the valley floor
    check('mw_split: a tent lit under the ridge is land', SM.no_pits(line, lit).max() < .71)
    check('mw_split: a real valley stays sky', np.array_equal(SM.no_pits(line, valley), line))
    odd = [k for k, f in stages.REGISTRY.items() if not f.__name__.startswith('st_')]
    check('every step name leads to a step function', not odd, str(odd or ''))
    rng = np.random.default_rng(7)
    w, h = 1500, 1000
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    land = y > 720 + 60 * np.sin(x / 170)
    corner = 1 - .6 * ((x / w - .5) ** 2 + (y / h - .5) ** 2) / .5         # vignetting: no flats
    a = np.where(land, .01, .10 * corner)[..., None] * np.array([1, .97, .95], np.float32)
    pts = np.zeros((h, w), np.float32)
    pt = (rng.random((900, 2)) * [w, h]).astype(int)
    pt = pt[~land[pt[:, 1], pt[:, 0]]]
    pts[pt[:, 1], pt[:, 0]] = 10 ** rng.uniform(0, 1, len(pt))
    a = (a + cv2.GaussianBlur(pts, (0, 0), 1.2)[..., None] + rng.normal(0, .001, (h, w, 3))).astype(np.float32)
    a[900:912, 700:712] = (1, .6, 1)                                         # green burnt first: a pink lamp
    imageio.write_fits_rgb(tmp / 'mw.fits', np.clip(a, 0, 1))
    params = {'lamps': True, 'flatten': True, 'fringe': True, 'whole': True, 'colour': 'a.NEF'}       # as projects before 2026-12-23 have it
    ctx = stages.Context(root=tmp, work=tmp, tools={}, log=lambda *_: None)
    f = str(tmp / 'mw.fits')
    solve, SM.solve_frame = SM.solve_frame, lambda *_: None                  # made-up stars match no catalogue: skip the search
    try:
        out = stages.REGISTRY['mw_split'](ctx, params, {'linear': f, 'land_stack': f, 'meta': {'focal': 14.0}})
    finally:
        SM.solve_frame = solve
    # a town on the land outshines every star: not located, so searched once more without the land, guessed (above) or painted
    cv2.imencode('.png', cv2.dilate(land.astype(np.uint8), np.ones((25, 25), np.uint8)) * 255)[1].tofile(str(tmp / 'land_t.png'))
    deep = stages.Context(root=tmp, work=tmp / 'cache' / 't', tools={}, log=lambda *_: None)
    deep.work.mkdir(parents=True)
    wide, seen, how = SM.solve_wide, [], []
    SM.solve_wide = lambda half, *q: (seen.append(half[450:456, 350:356].max() / np.median(half)), how.append(q[-1]), (None, np.zeros((0, 3))))[2]
    try:
        for name, q, want in (('older project', {**params, 'sky_first': False}, 1), ('land found by the app', {**params, 'sky_first': True}, 2),
                              ('land painted by the user', {'ground': 'land_t.png', 'colour': True, 'sky_first': True}, 2),
                              ('no land painted', {'ground': '', 'colour': True, 'sky_first': True}, 1)):
            seen.clear()
            stages.REGISTRY['mw_split'](deep, q, {'linear': f, 'land_stack': f, 'meta': {'focal': 14.0}})
            check(f'mw_split, not located, {name}: searched {want} time(s)' + (', then with its lamps hidden' if want == 2 else ''),
                  len(seen) == want and seen[0] > 5 and seen[-1] == (1 if want == 2 else seen[0]), np.round(seen, 1).tolist())
        older, how[:] = not any(how), []
        stages.REGISTRY['mw_split'](deep, {'ground': 'land_t.png', 'colour': True, 'sky_first': True, 'any_lens': True}, {'linear': f, 'land_stack': f, 'meta': {'focal': 14.0}})
        check('mw_split: every lens is searched for in new projects only, both times', older and how == [True, True], how)
    finally:
        SM.solve_wide = wide
    q = imageio.load_fits_rgb(out['linear'])
    check('mw_split hands on a picture, a sky mask and the skyline', q.ndim == 3 and
          all(Path(out[k]).exists() for k in ('linear', 'sky_mask', 'sky_info')))
    k = q.shape[0] / h
    lamp = q[int(904 * k):int(908 * k), int(704 * k):int(708 * k)].mean((0, 1))
    check('mw_split: a pink lamp turns warm white', lamp[0] >= lamp[1] >= lamp[2] > .5 * lamp[0], np.round(lamp, 2).tolist())
    lum = q.mean(2)
    r = float(np.median(lum[10:80, 10:80]) / np.median(lum[300:400, 700:800]))
    check('mw_split: dark corners are evened out', .85 < r < 1.15, f'corner / middle {r:.2f} (was {.10 * float(corner[45, 45]) / (.10 * float(corner[350, 750])):.2f})')


def as_shot(tmp):
    """The highest rule of the app (AGENTS.md 0.1): with every slider at 0 the picture is the stack itself. Nothing darker, nothing
    brighter, no colour of our own, no land that was not painted. New projects only; older ones keep what they were made with."""
    from astrostudio import milkyway, mwlayers, nightscape, sensor, stages_milkyway as SM
    rng = np.random.default_rng(3)
    w, h = 1500, 1000
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    hill = y > 720 + 60 * np.sin(x / 170)
    lens = 1 - .55 * ((x - w / 2) ** 2 + (y - h / 2) ** 2) / ((w / 2) ** 2 + (h / 2) ** 2)           # round, as lenses are
    flat = np.where(hill[..., None], np.array([.004, .005, .003], np.float32), np.array([.030, .036, .033], np.float32))
    pts = np.zeros((h, w, 3), np.float32)
    at = (rng.random((700, 2)) * [w, h]).astype(int)
    at = at[~hill[at[:, 1], at[:, 0]]]
    pts[at[:, 1], at[:, 0]] = 10 ** rng.uniform(0, .8, (len(at), 1)) * rng.uniform(.6, 1, (len(at), 3)) * (1, .8, .65)      # warm stars
    scene = flat + cv2.GaussianBlur(pts, (0, 0), 1.2)
    scene[900:912, 700:712] = (.9, .5, .8)                                                      # a pink lamp in the valley: it is pink
    noise = rng.normal(0, 3e-4, (h, w, 3)).astype(np.float32)
    even, dim = np.maximum(scene + noise, 0).astype(np.float32), np.maximum(scene * lens[..., None] + noise, 0).astype(np.float32)
    for name, a in (('even', even), ('dim', dim), ('still', even * .5)):                          # the land stack on another scale
        imageio.write_fits_rgb(tmp / f'{name}.fits', a)
    cv2.imencode('.png', cv2.dilate(hill.astype(np.uint8), np.ones((25, 25), np.uint8)) * 255)[1].tofile(str(tmp / 'land_x.png'))
    ctx = stages.Context(root=tmp, work=tmp / 'cache' / 'x', tools={}, log=lambda *_: None)
    ctx.work.mkdir(parents=True)

    def split(name, meta=None, **p):
        out = stages.REGISTRY['mw_split'](ctx, {'ground': '', 'colour': True, **p}, {'linear': str(tmp / f'{name}.fits'), 'land_stack': str(tmp / 'still.fits'), 'meta': {'focal': 14., **(meta or {})}})
        how = SM.how_shown(out['sky_info'])
        return (imageio.load_fits_rgb(out['linear']) - milkyway.PEDESTAL) * how['unit'], out, how

    def off(a, b, part):
        """how far a is from b, in 1/255 of the screen, 99 % of the part"""
        return 255 * float(np.percentile(np.abs(mwlayers.srgb(a) - mwlayers.srgb(b))[part], 99))
    pl = presets.template('camera', lights=['a.NEF'], preset='milkyway')
    p = {s['stage']: s['params'] for s in pl}
    check('as shot: a new Milky Way project guesses no land and touches no light or colour', p['mw_split'] == {'ground': '', 'fringe': True, 'colour': 'a.NEF', 'own_band': True, 'see_through': 4, 'sky_first': True, 'any_lens': True, 'plates': 2, 'flatten': True, 'walls': True, 'balance': ['a.NEF']}
          and p['stack_camera'].get('guess_land') is False and p['mw_layers'] == {'mw_seen': 1.0, 'local_tone': 1.0}, p['mw_split'])
    check('as shot: corners, noise and sharpness are looked after without being asked', p['mw_split'].get('flatten') and not p['denoise'].get('off') and not p['sharpen'].get('off'))
    every, solve, SM.solve_frame = np.ones((h, w), bool), SM.solve_frame, lambda *_: None
    try:
        q, out, how = split('even')
        check('as shot: nothing painted, the picture is the stack', off(q, even, every) < .5, f'{off(q, even, every):.2f} of 255')
        check('as shot: nothing painted, no pixel counts as land', float(nightscape.load_mask(out['sky_mask']).min()) > .999)
        final = mwlayers.finish(imageio.load_fits_rgb(out['linear']), imageio.load_fits_rgb(out['linear']), nightscape.load_mask(out['sky_mask']), None, how)
        d = 255 * float(np.percentile(np.abs(final - mwlayers.srgb(even)), 99))
        check('as shot: sliders at 0 show the stack', d < 1.5, f'{d:.2f} of 255')
        check('as shot: only new projects say that the slider raises the band alone', 'own_band' not in how and split('even', own_band=True)[2].get('own_band') is True)
        check('as shot: a file that comes with its colours is not balanced', set(how) == {'keep_colour', 'unit'} and 'star_wb' not in mwlayers.DEFAULTS)
        q, out, _ = split('even', ground='land_x.png')
        m = nightscape.load_mask(out['sky_mask'])
        land, sky = m < .01, m > .99
        k = q[land].mean(0) / even[land].mean(0)
        check('as shot: painted land is as bright as the stack and has its colour', abs(k - 1).max() < .02, np.round(k, 3).tolist())
        check('as shot: land is not darker anywhere', float((q[land] < even[land] * .95 - .001).mean()) < .001)
        check('as shot: painting land changes nothing in the sky', off(q, even, sky) < .5)
        q, _, _ = split('dim', flatten=True)
        near = (np.hypot(x - w / 2, y - h / 2) < 120) & ~hill
        g = q[near].mean() / dim[near].mean()
        check('as shot: corner removal leaves the middle alone', abs(g - 1) < .03, f'x{g:.3f}')
        big = lambda a, c: cv2.GaussianBlur(a, (0, 0), 12)[c]  # noqa: E731
        up = big(q.mean(2), ~hill) / big(dim.mean(2), ~hill)
        check('as shot: corner removal darkens nothing', up.min() > .985, f'{up.min():.3f}')
        tint = [big(q[..., c], ~hill) / big(q[..., 1], ~hill) / (big(dim[..., c], ~hill) / big(dim[..., 1], ~hill)) for c in (0, 2)]
        check('as shot: corner removal changes no colour', max(float(np.abs(t - 1).max()) for t in tint) < .02)
        corner = [float(np.median(a[20:90, 20:90].mean(1)) / np.median(a[330:400, 700:800].mean(1))) for a in (dim.mean(2), q.mean(2))]
        check('as shot: corner removal does take the dark corners off', corner[0] < .65 and .88 < corner[1] < 1.08, np.round(corner, 2).tolist())
        gains, mat = np.array([2., 1., 1.5]), np.array([[1.5, -.4, -.1], [-.2, 1.5, -.3], [0, -.5, 1.5]])
        # the RAW frame: 14 bits, black level 600; an older stack is scaled to the brightest pixel, here to 0.65 of the light
        level, keep = .93 * 2 ** 14 - 600, (colour.maker, sensor.both, camera.raw_black, camera.white_level)
        colour.maker, camera.raw_black, camera.white_level = lambda *_: (gains, mat), lambda *_: 600., lambda *_: 16383
        try:
            sensor.both = lambda *_: (even[..., 1] * level / 65535, (even * level + 600) / 65535)
            imageio.write_fits_rgb(tmp / 'scaled.fits', even * .65)
            q, _, _ = split('scaled', colour='a.NEF')
            (tmp / 'b.NEF').touch()              # the balance by the stars, with and without painted land
            sites, readings = [[(0, 0)], [(0, 1), (1, 0)], [(1, 1)]], sensor.readings
            sensor.readings = lambda *_: (np.full((h, w), .05, np.float32), sites)
            try:
                by_star = [split('scaled', colour='a.NEF', balance=[str(tmp / 'b.NEF')], ground=g)[0] for g in ('', 'land_x.png')]
            finally:
                sensor.readings = readings
            check('as shot: a new project from RAW runs with no land painted, and with land', all(np.isfinite(x).all() for x in by_star) and off(by_star[0], q, every) < .5)
        finally:
            colour.maker, sensor.both, camera.raw_black, camera.white_level = keep
        soft = every & (even.max(2) < .2)
        k = np.median(q[soft & ~hill], 0) / np.median(np.maximum((even * gains) @ mat.T, 0)[soft & ~hill], 0)
        check('as shot: a stack of RAW frames is as bright as one frame', abs(k - 1).max() < .02, np.round(k, 3).tolist())
        check('as shot: a RAW has the balance of the camera and the matrix of its maker, nothing else',
              off(q, np.maximum((even * gains) @ mat.T, 0).astype(np.float32), soft & ~hill) < .8)
    finally:
        SM.solve_frame = solve
    grey = camera.maker_colour(np.full((2, 2, 3), .1, np.float32) / np.array([2., 1., 1.5], np.float32), gains, mat, 1.)
    check('as shot: what the camera balanced to grey is grey', np.allclose(grey, .1, atol=1e-4))
    log = lambda *_: None  # noqa: E731
    dn, n0 = detail.denoise(even, log=log)
    sh = detail.sharpen(dn, n0, log=log)
    for name, a, b in (('noise reduction', dn, even), ('sharpening', sh, dn)):
        k = np.array([[np.median(a[c][:, i]) / np.median(b[c][:, i]) for i in range(3)] for c in (~hill, hill)])
        check(f'as shot: {name} leaves brightness and colour alone', abs(k - 1).max() < .015, np.round(k, 3).tolist())


def sky_and_land_balance():
    """The owner, 2026-12-24: "Trời cân màu theo sao, đất thì cân riêng". A made-up RAW frame: stars whose colour is known on a teal sky,
    a green land under them, lamps and plants on it."""
    from types import SimpleNamespace as N
    from astrostudio import sensor, starwhite as W
    rng = np.random.default_rng(5)
    H, V, burnt = 1200, 1800, 16000.
    y, x = np.mgrid[:H, :V]
    hill = y > 800
    sun = np.array([.5, 1, .66], np.float32)                 # what a star like the sun leaves in R, G, B of this sensor
    scene = np.where(hill[..., None], np.array([18., 40, 20], np.float32), np.array([150., 360, 210], np.float32))      # both greenish after 1.7, 1, 1.7
    scene[1000:1100, 200:600] = (12, 60, 14)                 # a meadow
    pts = np.zeros((H, V, 3), np.float32)
    at = np.stack([rng.integers(20, V - 20, 500), rng.integers(20, 780, 500)], 1)
    heat = rng.normal(0, .18, 500)[:, None]                  # blue ones and orange ones around the middle
    pts[at[:, 1], at[:, 0]] = 10 ** rng.uniform(4.3, 5.6, (500, 1)) * sun * (1 / W.TYPICAL[0], 1, 1 / W.TYPICAL[1]) * np.exp(heat * (-1, 0, 1))
    light = np.minimum(scene + cv2.GaussianBlur(pts, (0, 0), 1.6), burnt)
    lamps = np.zeros((H, V, 3), np.float32)
    for lx, ly in zip(rng.integers(40, V - 40, 900), rng.integers(840, H - 40, 900)):
        lamps[ly, lx] = np.array([9e4, 6e4, 5e3])            # a town, far more orange points than there are stars
    town = np.minimum(light + cv2.GaussianBlur(lamps, (0, 0), 1.6), burnt)
    sites = [[(0, 0)], [(0, 1), (1, 0)], [(1, 1)]]
    c = np.where(y % 2 == 0, np.where(x % 2 == 0, 0, 1), np.where(x % 2 == 0, 1, 2))

    def bare(a):
        return np.clip(np.take_along_axis(a, c[..., None], 2)[..., 0] + rng.normal(0, 8, (H, V)) + 1008, 0, 65535).astype(np.float32) / 65535
    with tempfile.TemporaryDirectory() as d:
        for n in ('b.nef', 'a.nef', 'c.NEF', 'd.nef', 'e.nef', 'notes.txt'):
            (Path(d) / n).touch()
        check('balance: a folder of lights gives its first, middle and last RAW', [f.name for f in W.some([d])] == ['a.nef', 'c.NEF', 'e.nef'] and [f.name for f in W.some([d], 1)] == ['a.nef'])
    said, kept = [], (sensor.readings, W.some, W.camera.white_level, W.camera.raw_black, W.camera.orientation)
    W.some, W.camera.white_level, W.camera.raw_black = lambda f: list(f), lambda *_: burnt + 1008, lambda *_: 1008
    ctx = N(log=said.append)

    def mask(w, h):
        return cv2.resize((~hill).astype(np.float32), (w, h), interpolation=cv2.INTER_AREA)
    try:
        W.camera.orientation, sensor.readings = lambda *_: None, lambda *_: (bare(town), sites)
        star = W.by_stars(ctx, ['a'], mask)
        off = np.abs(star * sun / sun[1] - 1).max()
        check('balance: a star like the sun is white, lamps on the land are no stars', off < .03, f'{star} off {off:.3f}')
        turned = np.rot90(town, -1)                          # held upright: the sensor lies on its side
        W.camera.orientation = lambda *_: 8
        side = np.rot90(c, -1)
        sensor.readings = lambda *_: (np.clip(np.take_along_axis(turned, side[..., None], 2)[..., 0] + 1008, 0, 65535).astype(np.float32) / 65535,
                                      sensor.turned(sites, (H, V), -1))
        got = W.by_stars(ctx, ['a'], mask)
        check('balance: the land is found in a frame that lies on its side', got is not None and np.abs(got / star - 1).max() < .02, got)
        W.camera.orientation, sensor.readings = lambda *_: None, lambda *_: (bare(np.where(hill[..., None], light, scene)), sites)
        check('balance: too few stars, nothing is guessed', W.by_stars(ctx, ['a'], mask) is None)
        sensor.readings = lambda *_: None
        check('balance: a sensor of another kind, nothing is guessed', W.by_stars(ctx, ['a'], mask) is None)
    finally:
        sensor.readings, W.some, W.camera.white_level, W.camera.raw_black, W.camera.orientation = kept
    light[1150:1160, 1000:1010] = burnt                      # a burnt lamp
    shot, matrix = np.array([1.7, 1, 1.7], np.float32), np.array([[1.7, -.6, -.1], [-.15, 1.5, -.35], [0, -.4, 1.4]], np.float32)
    m = cv2.GaussianBlur((~hill).astype(np.float32), (0, 0), 3)
    old = W.camera.maker_colour(light / burnt, shot, matrix, 1.)
    new = W.develop(light / burnt, (shot, matrix), 1., m, star, np.array([2.2, 1, 1.3]), said.append)
    lum = lambda a: a @ W.LUM
    for name, part in (('sky', np.s_[20:760]), ('land', np.s_[1110:1190, 20:900])):
        k = float(np.median(lum(new[part])) / np.median(lum(old[part])))
        check(f'balance: the {name} is as bright as before', abs(k - 1) < .01, f'{k:.3f}')
    green = lambda a, part: float(np.log(np.median(a[part][..., 1]) / np.sqrt(np.median(a[part][..., 0]) * np.median(a[part][..., 2]))))
    hillside, meadow = np.s_[1110:1190, 20:900], np.s_[1010:1090, 210:590]
    check('balance: the green cast on the land goes, no pink comes', -.02 < green(new, hillside) < .06 < green(old, hillside), (green(old, hillside), green(new, hillside)))
    check('balance: a meadow stays green', green(new, meadow) > .3, green(new, meadow))
    lamp = new[1153:1157, 1003:1007].reshape(-1, 3).mean(0)
    check('balance: a burnt lamp stays white', np.ptp(lamp) < .01 and lamp.min() > .98, lamp)
    pink = W.cast(np.where(hill[..., None], np.array([.02, .017, .02], np.float32), .1).astype(np.float32), hill.astype(np.float32))
    mixed = np.full((H, V, 3), .02, np.float32)
    mixed[::2, :, 1] *= 1.3                                  # half of it greener, half not: colours of things, no cast
    mixed = cv2.resize(mixed[:40, :40], (V, H), interpolation=cv2.INTER_NEAREST)
    check('balance: a pink cast goes the same way, colours of things do not', pink > 1.1 and abs(W.cast(mixed, np.ones((H, V), np.float32)) - 1) < .02, pink)
    red = W.develop(light / burnt, (shot, matrix), 1., m, star * [.5, 1, 1], np.array([2.2, 1, 1.3]), said.append)
    check('balance: a camera without its red filter is noticed', any('đổi kính lọc' in s for s in said) and red[hillside][..., 0].mean() < new[hillside][..., 0].mean())
    same = W.develop(light / burnt, (shot, matrix), 1., np.ones((H, V), np.float32), None, None, said.append)
    check('balance: no stars and no land, the picture is as shot', np.abs(same - old).max() < 1e-6)


def dark_land(tmp):
    """Land as dark as the noise keeps its colour. A Nikon D4 takes its black level off itself and cuts at 0; a mean that leaves
    the 0 out is too bright, and the owner's hills came out purple (2026-12-24: "Sao tiền cảnh bị hồng tím thế kia?")"""
    import engine_synthetic as K
    from astropy.io import fits
    from astrostudio import camera, colour, presets, raw as R, stages, stages_camera as SC
    rng, gains = np.random.default_rng(3), np.array([2., 1., 1.5], np.float32)
    H, W, noise = 240, 320, 10.
    # in sensor counts, top row first: sky, land, black land, a lamp
    real = np.zeros((H, W, 3), np.float32) + [150, 280, 170]
    real[120:], real[180:], real[140:150, 40:50] = [10, 20, 11], [4, 12, 5], 16000
    y, x = np.mgrid[:H, :W]
    fall = (1 - .9 * (((x - W / 2) / W) ** 2 + ((y - H / 2) / H) ** 2)).astype(np.float32)
    warm = np.zeros((H, W), np.float32)
    warm[rng.integers(0, H, 60), rng.integers(0, W, 60)] = 900
    at = np.where(y % 2 == 0, np.where(x % 2 == 0, 0, 1), np.where(x % 2 == 0, 1, 2))                     # RGGB

    def bare(light, hot=1., black=0):
        a = np.take_along_axis(light, at[..., None], 2)[..., 0] + warm * hot + black + rng.normal(0, noise, (H, W))
        return np.clip(np.rint(a), 0, 16383).astype(np.uint16)

    keep, back = (camera.raw_black, camera.white_level, colour.maker, camera.read_exif, R.read), K.no_stars_needed()
    R.read = lambda f: (np.load(f), np.array([[0, 1], [1, 2]]))
    camera.white_level, colour.maker = lambda *_: 16383., lambda *_: (gains, np.eye(3, dtype=np.float32))
    camera.read_exif = lambda *_: {'camera': 'x'}
    ask = {s['stage']: s['params'] for s in presets.template('camera', preset='milkyway', lights=['a.nef'])}['stack_camera']
    check('dark land: a new Milky Way project asks for it', ask.get('below_black') is True)
    ask = {k: v for k, v in ask.items() if k in ('land', 'land_mean', 'guess_land', 'as_shot', 'below_black')}
    try:
        for name, black, flats in (('a camera that cuts its black off', 0, False), ('a black level of 600', 600, False), ('with flats', 0, True)):
            camera.raw_black = lambda *_, b=black: b
            d = tmp / f'dark{black}{flats}'
            sets = {'lights': [bare(real * (fall[..., None] if flats else 1), .9, black) for _ in range(24)],
                    'darks': [bare(real * 0, 1., black) for _ in range(24)],
                    'flats': [bare(np.zeros_like(real) + fall[..., None] * [3000, 6000, 4000], 0., black) for _ in range(4)] if flats else []}
            p = dict(ask)
            for k, v in sets.items():
                (d / k).mkdir(parents=True)
                for i, a in enumerate(v):
                    with open(d / k / f'f{i:02d}.nef', 'wb') as fh:
                        np.save(fh, a)
                if v:
                    p[k] = [str(f) for f in sorted((d / k).glob('*.nef'))]
            (d / 'w').mkdir()
            r = SC.st_stack_camera(stages.Context(root=d / 'w', work=d / 'w', tools={}, log=lambda *_: None), p, {})
            level = SC._shot_light([Path(p['lights'][0])], 'x', lambda *_: None)[1]
            for part, f in (('land', r['land_stack']), ('sky', r['stacks'][0])):
                if flats and part == 'sky':                      # with flats nothing is added below the black
                    continue
                a = np.flipud(fits.getdata(f).transpose(1, 2, 0)) * level
                for where, box, least in (('land', np.s_[155:175, 80:300], 1.), ('black land', np.s_[190:235, 20:300], 1.2)):
                    got, want = np.median(a[box].reshape(-1, 3), 0) if part == 'land' else a[box].reshape(-1, 3).mean(0), real[box][0, 0]
                    check(f'dark land, {name}: {where} of the {part} stack has its own colour', abs(got - want).max() < least,
                          f'{np.round(got, 1).tolist()} for {want.tolist()}')
                if part == 'land':
                    dots = a[185:235, 10:310]
                    check(f'dark land, {name}: no hot points left, the lamp is as bright as it was',
                          dots.max() < 30 and abs(a[143:147, 43:47, 1].mean() / (level / gains[1]) - 1) < .02, f'{dots.max():.0f}, {a[143:147, 43:47].mean((0, 1))}')
                    check(f'dark land, {name}: the app stacks the land itself', bool(fits.getheader(f).get('OWNLAND')))
    finally:
        camera.raw_black, camera.white_level, colour.maker, camera.read_exif, R.read = keep
        back()


def own_stack(tmp):
    """The stack of aligned frames: colour and brightness of the frames as they were, nothing that crossed
    a single frame, no coloured specks, clean edges"""
    from astropy.io import fits
    from astrostudio import frames
    rng, n, H, W, BAR = np.random.default_rng(5), 12, 330, 460, np.float32([2400, 3000, 2700])
    yy, xx = np.mgrid[:H, :W].astype(np.float32)
    stars = np.zeros((H, W), np.float32)
    for x, y, f in zip(rng.uniform(25, W - 25, 160), rng.uniform(25, H - 25, 160), rng.uniform(1500, 12000, 160)):
        stars += f * np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / 4)
    d, files = tmp / 'b', []
    d.mkdir()
    sky = np.linspace(.8, 1.2, n)                                                      # the sky gets brighter through the night
    for i in range(n):
        a = stars[None] + BAR[:, None, None] * sky[i] + rng.normal(0, 60, (3, H, W))
        if i == 4:
            a[:, :, 200:206] += 6000                                                   # an aircraft
        if i == 7:
            a[0, 60:64, 60:64] += 900                                                  # seen in red only
        a[:, yy > H - 20 - i] = 0                                                      # the frame ends here
        files.append(d / f'r_x_{i + 1:05d}.fits')
        fits.writeto(files[-1], np.clip(a, 0, 65535).round().astype(np.uint16), fits.Header({'ROWORDER': 'BOTTOM-UP'}))
    out, log = tmp / 'own.fits', []
    frames.stack(files, out, log=log.append)
    check('own stack: it runs on this computer', out.is_file() and not list(tmp.glob('*.part')), ' | '.join(log[-1:]))
    a, hdr = fits.getdata(out) * 65535, fits.getheader(out)
    plain = np.median((stars < 1) & (yy < H - 60))
    bare = (stars < 1) & (yy < H - 60)
    got = np.array([c[bare].mean() for c in a])
    check('own stack: sky colour and light are the average of all frames', plain == 1 and np.abs(got / BAR - 1).max() < .002, np.round(got / BAR, 4).tolist())
    peak = stars > 2000
    check('own stack: stars keep their light', abs(float(((a.mean(0) - BAR.mean())[peak] / stars[peak]).mean()) - 1) < .01)
    streak = bare & (xx >= 200) & (xx < 206)
    check('own stack: nothing left of an aircraft', abs(a[:, streak].mean() - got.mean()) < 12, f'{a[:, streak].mean() - got.mean():.1f} of 6000')
    check('own stack: a reading in one colour leaves no coloured speck', abs((a[0] - a[1])[60:64, 60:64].mean() - (BAR[0] - BAR[1])) < 30)
    check('own stack: less noise than a frame, nearly as little as can be', a[1][bare].std() < 60 / n ** .5 * 1.25, f'{a[1][bare].std():.1f}, at best {60 / n ** .5:.1f}')
    rim = (stars < 1) & (yy > H - 30) & (yy <= H - 21)
    check('own stack: no step where some frames end', np.abs(a[:, rim].mean(1) / BAR - 1).max() < .01 and not a[:, H - 1].any(), np.round(a[:, rim].mean(1) / BAR, 4).tolist())
    check('own stack: the file says how many frames', hdr['STACKCNT'] == n and hdr['ROWORDER'] == 'BOTTOM-UP' and hdr['BITPIX'] == -32)
    shutil.rmtree(d)
    check('own stack: no frame is held open', not d.exists())
    d.mkdir()
    for i in range(9):
        (d / f'r_x_{i:05d}.fits').write_bytes(b'broken')
    try:
        frames.stack(sorted(d.glob('*.fits')), tmp / 'new.fits')
        fault = False
    except (OSError, RuntimeError, ValueError, TypeError):
        fault = True
    check('own stack: a fault is told and leaves nothing behind', fault and not list(tmp.glob('new*')))


def light_of_the_frames(tmp):
    """A landscape stack keeps the light of its RAW frames: black level off (a Nikon Z6 without darks came out purple in the dark,
    2026-12-24), a lamp that is burnt in some frames only stays white, dark corners go although land lies opposite"""
    import engine_synthetic as K
    from astropy.io import fits
    from astrostudio import colour, milkyway, raw as R, stages, stages_camera as SC
    black, level, gains = 1008., .93 * 16384 - 1008, np.array([2., 1., 1.5], np.float32)
    keep, back = (camera.raw_black, camera.white_level, colour.maker, camera.read_exif, R.read), K.no_stars_needed()
    R.read = lambda f: (np.load(f), np.array([[0, 1], [1, 2]]))
    camera.raw_black, camera.white_level = lambda *_: black, lambda *_: 16383.
    colour.maker, camera.read_exif = lambda *_: (gains, np.eye(3, dtype=np.float32)), lambda *_: {'camera': 'x'}
    at = {s['stage']: s['params'] for s in presets.template('camera', preset='milkyway', lights=['a.nef'])}
    check('light: a new Milky Way project asks for the light of the frames', at['stack_camera'].get('as_shot') is True)
    try:
        for with_dark in (False, True):
            real = np.zeros((64, 96, 3), np.float32) + [.05, .06, .07]          # sky, white balanced
            real[40:] = [.004, .003, .002]                                      # dark land
            src = tmp / f'src{with_dark}'
            src.mkdir()
            files, mean = [], 0
            for i in range(6):
                a = real.copy()
                a[48:56, 38:46] = 5. if i % 2 else .3                           # a white lamp, burnt in half of the frames
                mean = mean + np.minimum(a, 1) / 6
                raw = np.clip(np.rint(black + a / gains * level), 0, 16383).astype(np.uint16)
                raw = np.take_along_axis(raw, np.tile([[0, 1], [1, 2]], (32, 48))[..., None], 2)[..., 0]      # one colour for each pixel
                files.append(src / f'f{i}.nef')
                with open(files[-1], 'wb') as fh:
                    np.save(fh, raw)
            night = src / 'dark.nef'
            with open(night, 'wb') as fh:
                np.save(fh, np.full((64, 96), int(black), np.uint16))
            work = tmp / f'w{with_dark}'
            work.mkdir()
            ctx = stages.Context(root=work, work=work, tools={}, log=lambda *_: None)
            p = {'lights': [str(f) for f in files], **{k: v for k, v in at['stack_camera'].items() if k in ('land', 'land_mean', 'guess_land', 'as_shot')}}
            r = SC.st_stack_camera(ctx, {**p, **({'darks': [str(night)]} if with_dark else {})}, {})
            word = 'with darks' if with_dark else 'black level 1008, no darks'
            for name, f in (('sky', r['stacks'][0]), ('land', r['land_stack'])):
                a = np.flipud(fits.getdata(f).transpose(1, 2, 0)) * gains
                e = [abs(np.median(a[k].reshape(-1, 3), 0) / np.median(mean[k].reshape(-1, 3), 0) - 1).max() for k in (np.s_[:38], np.s_[42:48], np.s_[50:54, 40:44])]
                check(f'light: {name} stack, {word}: sky, land and a flickering lamp as in the frames', r['meta'].get('light') and e[0] < .01 and e[1] < .04 and e[2] < .01,
                      np.round(e, 3).tolist())
    finally:
        camera.raw_black, camera.white_level, colour.maker, camera.read_exif, R.read = keep
        back()
    rng = np.random.default_rng(1)
    for (H, W), land, hill, sky in (((800, 1200), .4, 0, 'brighter downwards'), ((800, 1200), .55, 0, 'brighter downwards'),
                                    ((1200, 800), 0, .2, 'brighter downwards'), ((1200, 800), .2, 0, 'three times brighter on the left'),
                                    ((800, 1200), .3, 0, 'the Milky Way across')):
        y, x = np.mgrid[0:H, 0:W]
        q = np.hypot(x - W / 2, y - H / 2) / np.hypot(W / 2, H / 2)
        m = (y < H * (1 - land)).astype(np.float32)
        lat = ((x - W / 2 + (y - H / 2) * .5) / 24).astype(np.float32)
        glow = {'b': 1 + 3 * (y / H) ** 2, 't': 1 + 2 * (1 - x / W), 'M': 1 + .8 * np.exp(-(lat / 6) ** 2)}[sky[0] if sky[0] in 'bM' else ('M' if 'Milky' in sky else 't')]
        for name, fall in (('a lens with dark corners', np.exp(-(.7 * q ** 2 + .69 * q ** 4))), ('a lens without them', np.ones((H, W)))):
            a = np.where(m > 0, .01 * glow, .002)
            a[y > H * (1 - hill * x / W)] = .0005                               # a hill nobody painted counts as sky
            g = milkyway.lens_shade((a * fall * rng.normal(1, .03, (H, W))).astype(np.float32), m, lat if 'Milky' in sky else None)
            e = (g * fall / (g * fall)[H // 2 - 5:H // 2 + 5, W // 2 - 5:W // 2 + 5].mean())[4:H // 2]
            check(f'corner removal, {W} x {H}, land {100 * land:.0f} %{", a hill not painted" if hill else ""}, sky {sky}, {name}: no arc, corners even',
                  abs(e - 1).max() < .1, f'{e.min():.2f} to {e.max():.2f}')


def as_shot_more(tmp):
    """The same rule for star trails, timelapse and panoramas"""
    import types

    import trails_synthetic as T
    from astrostudio import colour as C, milkyway, mwlayers, nightscape, stages_pano, stages_timelapse as TL, timelapse, trails
    gains, mat = [2., 1., 1.5], [[1.5, -.4, -.1], [-.2, 1.5, -.3], [0, -.5, 1.5]]
    at = {k: {s['stage']: s['params'] for s in presets.template(k, lights=['a'])} for k in ('trails', 'timelapse', 'pano')}
    own = [at['trails']['star_trails'], at['timelapse']['timelapse_prep'], at['pano']['pano_align'], at['pano']['pano_view']]
    check('as shot: trails, timelapse and panorama of a new project add no colour and no light',
          all(p.get('as_shot') and not p.get('even') for p in own) and not at['trails']['trails_finish'] and not at['timelapse']['timelapse_finish'] and at['pano']['mw_layers'] == {'mw_seen': 1.0, 'local_tone': 1.0}
          and not at['pano']['denoise'].get('off') and not at['pano']['sharpen'].get('off'))
    check('as shot: trails and timelapse offer no balance on the stars', 'star_wb' not in trails.DEFAULTS and 'star_wb' not in timelapse.DEFAULTS)
    frames, truth = T.scene()
    sat = .93 * 2 ** next(b for b in (12, 14, 16) if T.TOP + T.BLACK < 1.25 * 2 ** b) - T.BLACK
    real = lambda a: camera.maker_colour(np.maximum(a, 0), gains, mat, sat) / sat  # noqa: E731
    keep = C.maker, milkyway.lens_shade, TL._decode, timelapse.read_exif_any
    C.maker = lambda *_: (gains, mat)
    TL._decode = lambda ctx, fs, black, size: (frames[int(f.stem[4:])].copy() for f in fs)
    timelapse.read_exif_any = lambda f: camera.read_exif(f)
    here = np.zeros((T.H, T.W), bool)
    here[20:-20, 20:-20] = True
    smooth = lambda a: cv2.GaussianBlur(a, (0, 0), 6)  # noqa: E731
    try:
        for shade in (False, True):
            milkyway.lens_shade = keep[1] if shade else lambda lum, m, lat=None: np.ones(m.shape, np.float32)
            word = 'with corner removal' if shade else 'without corner removal'
            work = tmp / f'more{shade}'
            work.mkdir()
            out, _ = T.stack(work, frames, as_shot=True)
            c = T.layers(out)
            mean = real(np.mean(frames, 0))
            y, want = trails.finish(c, {}), mwlayers.srgb(mean)
            land = truth['land'] & here & (mean.max(2) < .5)
            calm = ~truth['land'] & here & (c.trail.max(2) < 1e-4)
            for name, part in (('sky', calm), ('land', land)):
                k = np.array([np.median(y[part][:, i]) / np.median(want[part][:, i]) for i in range(3)])
                if not shade:
                    check(f'as shot: trails, sliders at 0, the {name} is the plain mean of the frames', abs(k - 1).max() < .03, np.round(k, 3).tolist())
                else:
                    check(f'as shot: trails {word}, the {name} is not darker and keeps its colour', k.min() > .98 and np.ptp(k) < .02, np.round(k, 3).tolist())
            out, _ = T.stack(work, frames[:8], step='timelapse_prep', as_shot=True)
            info = json.loads(Path(out['timelapse_meta']).read_text(encoding='utf-8'))
            sky = nightscape.load_mask(out['sky_mask'])
            lin = timelapse.read_proxy(Path(out['timelapse_meta']).parent / 'proxies' / info['frames'][3]['proxy'])
            y = timelapse.develop_frame(lin, sky, info, {})
            want = mwlayers.srgb(cv2.resize(real(frames[3]), (lin.shape[1], lin.shape[0]), interpolation=cv2.INTER_AREA))
            d = 255 * np.abs(smooth(y) - smooth(want))[here]
            k = (smooth(y) / np.maximum(smooth(want), 1e-4))[here & (want.max(2) < .5)]
            check(f'as shot: timelapse {word}, a frame looks as the camera shot it', np.percentile(d, 99) < 1.5 if not shade else k.min() > .97, f'{np.percentile(d, 99):.2f} of 255, x{k.min():.3f}')
        rng = np.random.default_rng(5)
        h, w = 700, 1000
        amp, col = np.zeros((h, w), np.float32), np.ones((h, w, 3), np.float32)
        for y0, x0 in rng.integers(5, [h - 5, w - 65], (900, 2)):                # short level trails, white, some redder, some bluer
            amp[y0 - 1:y0 + 2, x0:x0 + 60], col[y0 - 1:y0 + 2, x0:x0 + 60] = rng.uniform(.02, .2), (np.exp(v := rng.normal(0, .15)), 1, np.exp(-v))
        true = amp[..., None] * col
        sites = [[(0, 0)], [(0, 1), (1, 0)], [(1, 1)]]
        wrong = true * np.array([1.3, 1, 1.35], np.float32)                                  # as debayering tints small stars
        bare = wrong / 30
        for ch, at in enumerate(sites):
            for y0, x0 in at:
                bare[y0::2, x0::2, ch] = true[y0::2, x0::2, ch] / 30
        got = trails.sensor_colour(wrong, bare + .05 + rng.normal(0, 1e-4, bare.shape).astype(np.float32), sites, np.ones((h, w), bool), 1.)
        on = amp > 0
        k = [a[on].mean(0) / a[on].mean(0)[1] for a in (wrong, got, true)]
        check('as shot: trails have the colours the sensor measured, not those of the debayering', abs(k[1] / k[2] - 1).max() < .04 < abs(k[0] / k[2] - 1).max(), np.round(k, 2).tolist())
        check('as shot: one star stays redder or bluer than the next', np.corrcoef(got[on][:, 0] / got[on][:, 2], true[on][:, 0] / true[on][:, 2])[0, 1] > .98)
        check('as shot: trails keep their brightness', np.abs(got[on] @ [.25, .5, .25] / (wrong[on] @ [.25, .5, .25]) - 1).max() < 1e-3)
        from astrostudio import sensor
        ok = True
        for shape in ((6, 8), (7, 8), (6, 9), (7, 9)):
            for turn in (None, 1, 2, -1):
                for at, now in zip(sites, sensor.turned(sites, shape, turn)):
                    a, b = np.zeros(shape, bool), np.zeros(np.rot90(np.zeros(shape), turn or 0).shape, bool)
                    for y0, x0 in at:
                        a[y0::2, x0::2] = True
                    for y0, x0 in now:
                        b[y0::2, x0::2] = True
                    ok &= np.array_equal(np.rot90(a, turn or 0), b)
        check('as shot: the places the sensor measured turn with a portrait picture', ok)
        work = tmp / 'held'
        work.mkdir()
        early, late = (T.layers(T.stack(work, frames[:8], orient=8, as_shot=True, **more)[0]) for more in ({'upright': True}, {}))
        d = 255 * np.abs(trails.finish(early, {}) - trails.finish(late, {}))
        check('as shot: portrait trails turned first look like those turned last', d.shape[0] > d.shape[1] and np.percentile(d, 95) < 3, f'{np.percentile(d, 95):.2f} of 255')
        work = tmp / 'view'
        work.mkdir()
        a, cov = np.maximum(np.mean(frames, 0), 0).astype(np.float32), np.ones((T.H, T.W), bool)
        ctx = types.SimpleNamespace(work=work, log=lambda *_: None)
        out = stages_pano._as_shot(ctx, a, (~truth['land']).astype(np.float32), cov, {'sat': sat, 'maker': [gains, mat]}, np.zeros((4, 4)), {})
        from astrostudio import stages_milkyway as SM, stackfile
        how, lin = SM.how_shown(out['sky_info']), imageio.load_fits_rgb(out['linear'])
        y = mwlayers.finish(lin, lin, nightscape.load_mask(out['sky_mask']), {'lat': np.zeros((4, 4)).tolist()}, how)
        d = 255 * float(np.percentile(np.abs(y - mwlayers.srgb(real(a))), 99))
        check('as shot: panorama, sliders at 0 show the joined frames', d < 1.5, f'{d:.2f} of 255')
        check('as shot: the stack files are as bright as the stack', stackfile._unit(out, 'pano_view') == how['unit'])
    finally:
        C.maker, milkyway.lens_shade, TL._decode, timelapse.read_exif_any = keep


def camera_landscape(tmp):
    """Camera RAW of the Milky Way above land: a portrait shot stands upright, a tree does not crop the frame."""
    from astropy.io import fits
    d = np.arange(2 * 3 * 4, dtype=np.float32).reshape(2, 3, 4)            # FITS: channels, rows bottom-up, columns
    f = tmp / 'turn.fits'
    seen = np.flipud(d[0])                                                  # as the picture is seen
    for o, want in ((8, np.rot90(seen, 1)), (6, np.rot90(seen, -1)), (3, np.rot90(seen, 2))):
        fits.writeto(f, d, overwrite=True)
        camera.upright_fits(f, o)
        camera.upright_fits(f, o)                                           # a second call must not turn it again
        check(f'portrait / upside-down shot stands upright (EXIF {o})', np.array_equal(np.flipud(fits.getdata(f)[0]), want))
    rng = np.random.default_rng(3)
    H, W = 600, 900
    img = .04 + rng.normal(0, .002, (3, H, W)).astype(np.float32)
    img[:, :, :120] = .004 + rng.normal(0, .004, (3, H, 120))               # a dark, rough tree trunk on one side
    img[:, :25, 150:600:40] = .01                                            # blurred twigs touching the top
    dd = stages._edge_depth(img, np.ones((H, W), bool))
    check('a tree at the edge is not taken for a thin stack border', dd[50:-50, 60:-50].min() > .65, f'{dd[50:-50, 60:-50].min():.2f}')
    ctx, seen = SimpleNamespace(work=tmp / 'cut'), []
    ctx.work.mkdir()
    for size, land in ((30, True), (35, True), (18, True), (18, False)):   # free disk, and so the cut, differs between runs
        got = stages.stages_camera._same_batches(ctx, ['a', 'b'], size, land)
        seen.append((got, (ctx.work / 'stk_cam_01.fits').exists()))
        (ctx.work / 'stk_cam_01.fits').write_bytes(b'x')
    check('a run that resumes never takes a part for the whole stack',
          seen == [(30, False), (30, True), (18, False), (18, False)], str(seen))
    pl = presets.template('camera', lights=['a.NEF'], preset='milkyway')
    check('camera RAW as a Milky Way landscape', [s['stage'] for s in pl] ==
          ['stack_camera', 'combine', 'mw_split', 'denoise', 'sharpen', 'starnet', 'mw_layers', 'export'])


def wide_files(tmp):
    """32-bit files as DeepSkyStacker saves them, integer or float, open at the same brightness."""
    import struct
    g = np.random.default_rng(0).uniform(.05, .95, (60, 80, 3)).astype(np.float32)
    u = (g.astype(np.float64) * 4294967295).astype(np.uint32)

    def tif(p, a, kind):
        h, w, _ = a.shape
        data = a.tobytes()
        ifd = 8 + len(data)
        ext = ifd + 2 + 11 * 12 + 4
        tags = [(256, 4, 1, w), (257, 4, 1, h), (258, 3, 3, ext), (259, 3, 1, 1), (262, 3, 1, 2), (273, 4, 1, 8), (277, 3, 1, 3),
                (278, 4, 1, h), (279, 4, 1, len(data)), (284, 3, 1, 1), (339, 3, 3, ext + 6)]
        p.write_bytes(b'II*\0' + struct.pack('<I', ifd) + data + struct.pack('<H', len(tags))
                      + b''.join(struct.pack('<HHII', *t) for t in tags) + struct.pack('<I6H', 0, 32, 32, 32, *[kind] * 3))
    planes = lambda a: np.flipud(a).transpose(2, 0, 1)  # noqa: E731
    tif(tmp / 'float.tif', g, 3)
    tif(tmp / 'int.tif', u, 1)
    hdr = fits.Header({'FOCALLEN': 135.0, 'CRVAL1': 83.8})
    fits.writeto(tmp / 'float.fits', planes(g), hdr)
    fits.writeto(tmp / 'int.fits', planes(u), hdr)
    fits.writeto(tmp / 'narrow.fits', planes((g * 65535).astype(np.int32)), hdr)
    work = tmp / 'wide'
    work.mkdir()
    ctx = stages.Context(root=tmp, work=work, tools={}, log=lambda *_: None)
    err, kept = {}, True
    for n in ('float.tif', 'int.tif', 'float.fits', 'int.fits', 'narrow.fits'):
        out = stages.REGISTRY['load'](ctx, {'linear': str(tmp / n)}, {})
        err[n] = float(np.abs(fits.getdata(out['linear']) - planes(g)).max())
        kept &= n.endswith('.tif') or fits.getheader(out['linear']).get('CRVAL1') == 83.8
    out = stages.REGISTRY['load'](ctx, {'stacks': [str(tmp / 'float.fits'), str(tmp / 'int.fits')]}, {})
    err['stacks'] = max(float(np.abs(fits.getdata(f) - planes(g)).max()) for f in out['stacks'])
    err['load_fits_rgb'] = float(np.abs(imageio.load_fits_rgb(tmp / 'int.fits') - g).max())
    check('32-bit integer and float files open at the same brightness', kept and max(err.values()) < 2e-5,
          ', '.join(f'{k} {v:.1e}' for k, v in err.items()))


def star_trails(tmp):
    """Many frames from a fixed tripod -> trails, on made-up frames (trails_synthetic.py)"""
    import trails_synthetic
    from astrostudio import trails
    tmp = tmp / 'trails'
    tmp.mkdir()
    trails_synthetic.run(check, tmp)
    pl = presets.template('trails', lights=['a'], darks=['d'], clean=False)
    check('trails template', [s['stage'] for s in pl] == ['star_trails', 'trails_finish', 'export'] and not pl[1]['params']
          and pl[0]['params'] == {'lights': ['a'], 'darks': ['d'], 'fringe': True, 'as_shot': True, 'upright': True, 'by_stars': True, 'plain': True, 'file_black': True, 'clean': False})
    check('trail styles: each one found again from its sliders', all(trails.style_of(trails.style_values(n)) == n for n in trails.STYLES)
          and trails.style_of({}) == 'full' and trails.style_of({'comet': .33}) is None)


def stack_files(tmp):
    """A finished stack is written to output/ before the editing steps, and never over a file the user changed."""
    t, src = presets.template, stackfile.source_index
    pls = {'camera': t('camera', lights=['a']), 'land': t('camera', lights=['a'], preset='milkyway'), 'pano': t('pano', lights=['a']), 'trails': t('trails', lights=['a']),
           'stacks': t('stacks', stacks=['a', 'b']), 'one picture': t('linear', linear='x'), 'one mw': t('milkyway', linear='x')}
    got = {k: (None if src(p) is None else p[src(p)]['stage']) for k, p in pls.items()}
    check('which step ends with the finished stack', got == {'camera': 'combine', 'land': 'mw_split', 'pano': 'pano_view', 'trails': 'star_trails',
                                                            'stacks': 'combine', 'one picture': None, 'one mw': None}, str(got))
    g = np.random.default_rng(1).uniform(.02, .6, (60, 80, 3)).astype(np.float32)
    made = tmp / 'made.fits'
    imageio.write_fits_rgb(made, g)
    real = {k: stages.REGISTRY[k] for k in ('mw_split', 'starnet')}

    def split(ctx, p, art):
        (ctx.work / 'sky.json').write_text('{"colour": true}')
        return {'linear': str(made), 'sky_info': str(ctx.work / 'sky.json'), 'meta': {'focal': 20.0, 'pixelsize': 5.9}}

    def broken(ctx, p, art):
        raise RuntimeError('stop here')
    split.version = broken.version = 1
    keep = stackfile.KEEP_FREE
    try:
        stages.REGISTRY.update(mw_split=split, starnet=broken)
        one = stages.REGISTRY['combine']
        stages.REGISTRY['combine'] = split
        pl = [{'stage': s, 'params': {}} for s in ('combine', 'mw_split', 'starnet')]
        p = Project.create(tmp / 'Dải Ngân Hà', 'Đêm 1', pl)
        stackfile.KEEP_FREE = 0
        p.run()                                       # the step after the stack fails: the files are there all the same
        out = tmp / 'Dải Ngân Hà' / 'output'
        names = sorted(f.name for f in out.iterdir())
        check('the stack is exported before the next step starts', names == ['Đêm 1_stack_16bit.tif', 'Đêm 1_stack_32bit.fits',
                                                                          'Đêm 1_stack_preview.jpg'], str(names))
        f = out / 'Đêm 1_stack_32bit.fits'
        tif = cv2.imdecode(np.fromfile(str(out / names[0]), np.uint8), cv2.IMREAD_UNCHANGED)[..., ::-1] / 65535
        check('exported FITS and TIFF hold the stack unchanged', np.array_equal(imageio.load_fits_rgb(f), g) and np.abs(tif - g).max() < 2e-5)
        work = tmp / 'again'
        work.mkdir()
        ctx = stages.Context(root=tmp, work=work, tools={}, log=lambda *_: None)
        meta = stages.REGISTRY['load'](ctx, {'linear': str(f)}, {})['meta']
        check('opened again, it knows its lens and is not colour-corrected twice',
              (meta.get('focal'), meta.get('pixelsize'), meta.get('colour_done')) == (20.0, 5.9, True), str(meta))
        check('the project knows the files are up to date', stackfile.current(Project(p.root)) == (p.data['stack_files']['last'], True))
        p.run(start='mw_split', force=True)
        same = len(list(out.iterdir())) == 3
        (out / names[0]).write_bytes(b'edited by the user')
        p.run(start='mw_split', force=True)
        check('a rerun replaces its own files, but an edited one stays and the new export is _v2', same and
              (out / names[0]).read_bytes() == b'edited by the user' and (out / 'Đêm 1_stack_v2_16bit.tif').exists(),
              str(sorted(x.name for x in out.iterdir())))
        def full(ctx, p, art):                        # as OpenCV hands it over when memory runs out in the middle of its work
            try:
                raise MemoryError('Unable to allocate 153. MiB')
            except MemoryError as e:
                raise SystemError('<built-in function resize> returned a result with an exception set') from e
        full.version = 1
        stages.REGISTRY['starnet'] = full
        p.run(start='starnet', force=True)
        got = [r.get('error', '') for r in p.data['state'].values() if r['status'] == 'failed']
        check('out of memory is called by its name', len(got) == 1 and got[0].startswith('MemoryError'), str(got))
        stages.REGISTRY['starnet'] = broken
        n, away = len(list(out.iterdir())), tmp / 'nơi khác'
        away.mkdir()
        stackfile.set_options(p.root, [])
        p.run(start='mw_split', force=True)
        none = len(list(out.iterdir())) == n
        stackfile.set_options(p.root, ['tif'], str(away))
        want = stackfile.complete(p)
        p.run(start='mw_split', force=True)
        check('only the chosen kinds, into the chosen folder, or none at all', none and not want and stackfile.complete(p) and
              [f.name for f in away.iterdir()] == ['Đêm 1_stack_16bit.tif'] and len(list(out.iterdir())) == n)
        stackfile.set_options(p.root, ['fits', 'jpg'])
        stackfile.KEEP_FREE = 1e18
        shutil.rmtree(out)
        p.run(start='mw_split', force=True)
        st = [r[1] for r in p.status()]
        check('a full disk skips the export, not the run', not list(out.glob('*')) and st[1] == 'done', str(st))
    finally:
        stackfile.KEEP_FREE = keep
        stages.REGISTRY.update(real, combine=one)


def own_stars(tmp):
    """'starnet' (starless.py): stars gone, land untouched."""
    rng = np.random.default_rng(7)
    H = W = 480
    yy, xx = np.mgrid[:H, :W].astype(np.float32)
    sky = np.repeat((.01 + .004 * np.exp(-np.hypot(xx - 240, yy - 160) / 60))[..., None], 3, 2)
    a, spots = sky.copy(), [(int(y), int(x)) for y, x in rng.uniform(12, W - 12, (150, 2))]
    for (y, x), f in zip(spots, np.minimum(.01 * rng.pareto(1., 150) + .01, .9)):
        a += (f * np.exp(-((yy - y) ** 2 + (xx - x) ** 2) / 2.6))[..., None]
    a = np.clip(a + rng.normal(0, 3e-4, a.shape), 0, 1).astype(np.float32)
    mask = np.full((H, W), 255, np.uint8)
    mask[380:] = 0
    imageio.write_fits_rgb(tmp / 'own.fits', a)
    cv2.imwrite(str(tmp / 'own_mask.png'), mask)
    lines = []
    (tmp / 'own').mkdir()
    ctx = SimpleNamespace(work=tmp / 'own', log=lines.append)
    got = stages.REGISTRY['starnet'](ctx, {'method': 'own'}, {'linear': str(tmp / 'own.fits'), 'sky_mask': str(tmp / 'own_mask.png')})
    b = imageio.load_fits_rgb(got['starless'])
    left = [abs(cv2.GaussianBlur(b - sky, (0, 0), 1)[y, x]).mean() > 1.5e-3 for y, x in spots if y < 370]
    check('own star removal: stars gone, sky kept', sum(left) <= 3 and np.median(np.abs(b - sky)[:370]) < 4e-4, f'{sum(left)} of {len(left)} left')
    kinds = [presets.template(k, **a) for k, a in (('linear', {'linear': 'x.fits'}), ('milkyway', {'linear': 'x.fits'}), ('pano', {'lights': ['a']}),
                                                   ('stacks', {'stacks': ['a', 'b']}), ('camera', {'lights': ['a']}),
                                                   ('camera', {'lights': ['a'], 'preset': 'milkyway'}))]
    check('new projects take our own star removal', all(s['params'].get('method') == 'own' for pl in kinds for s in pl if s['stage'] == 'starnet'))
    check('own star removal: land untouched', np.array_equal(b[382:], a[382:]))
    check('own star removal: % shown', any('%% 1' in x or '%% 5' in x for x in lines), lines[-3:])
    from astrostudio import starless
    psf = starless.Psf()
    rho = np.repeat(np.linspace(0, 6, 241)[None], 60, 0)
    ring = np.repeat(np.exp(-(rho - 2) ** 2)[..., None], 3, 2) * (rho > .3)[..., None]       # what a badly removed bright star leaves
    psf.learn(rho, ring, np.full(60, .01), np.repeat([0, 1], 30))
    check('own star removal: a ring without a heart is not taken for the shape of a star',
          np.isfinite(psf.p).all() and np.isfinite(psf.err).all() and np.allclose(psf.p[:, :, 0], 1), psf.p[:, 0, 0])
    # a lit wall that drifts through the frame leaves torn stairs beside it; specks there are no stars to learn from (Orion 28/11)
    rng, (H, W) = np.random.default_rng(13), (700, 800)          # 13: without 'even' it goes wrong by far (stray 2.7), so on every computer; 11 was .44 on Windows, .28 on Linux
    yy, xx = np.mgrid[:H, :W].astype(np.float32)
    sky = np.full((H, W), .03, np.float32)
    for k in range(6):
        e = 150 + k * 45 - .05 * yy
        torn = rng.random((H, W)) < .15 * np.exp(-np.abs(xx - e) / 9)
        sky += .0012 * (6 - k) / 6 * (xx < e) + .016 * (6 - k) / 6 * torn
    sky = np.where(xx < 120 - .05 * yy, .4, sky).astype(np.float32)
    a, n = sky.copy(), 900
    for y, x, f in zip(rng.integers(12, H - 12, n), rng.integers(12, W - 12, n), np.minimum(.0012 * (rng.pareto(1., n) + 1), .3)):
        r = slice(max(0, y - 12), y + 13), slice(max(0, x - 12), x + 13)
        a[r] += f * np.exp(-((yy[r] - y) ** 2 + (xx[r] - x) ** 2) / 2.9)
    a = (np.repeat(a[..., None], 3, 2) + rng.normal(0, 1.2e-4, (H, W, 3))).astype(np.float32)
    was, spoilt = starless.hearts, []
    starless.hearts = lambda st, psf, H, W: spoilt.append(float(psf.err.max())) or was(st, psf, H, W)
    try:
        off, on = ((np.abs(starless.remove_stars(a, log=lambda *_: None, even=q)[0].mean(2) - sky)[:, 330:] > 6e-4).mean() * 100 for q in (False, True))
    finally:
        starless.hearts = was
    check('own star removal: torn stairs beside a wall do not spoil the shape of the stars', spoilt[1] < .4 < spoilt[0] and on < .4 * off,
          f'stray {spoilt[0]:.2f} -> {spoilt[1]:.2f}, sky off {off:.1f} -> {on:.1f} %')
    size, ground = np.r_[np.full(300, .002), rng.normal(.11, .01, 60)], np.r_[np.zeros(300, bool), np.ones(60, bool)]
    got = [starless.usual(size, np.ones(360, bool), g) for g in (None, ground)]
    check('own star removal: specks do not lower the halo a usual star has', got[0] < .01 and abs(got[1] - .11) < .01, got)


def seen_by_eye(tmp):
    """What a close look at finished pictures of four real data sets turned up (2026-12-23); every cure is off in older projects."""
    rng = np.random.default_rng(3)
    quiet = SimpleNamespace(work=tmp, log=lambda *_: None)
    # a small galaxy with a star-like nucleus, among stars as bright
    H = W = 600
    yy, xx = np.mgrid[:H, :W].astype(np.float32)
    r = np.hypot(xx - 300, yy - 300)
    glow = .01 + .02 * np.exp(-r / 8)
    a = glow + .01 * np.exp(-(r / 1.7) ** 2)
    spots = [(y, x) for y, x in rng.integers(20, H - 20, (160, 2)) if np.hypot(y - 300, x - 300) > 70]
    for y, x in spots:
        a += .03 * np.exp(-((yy - y) ** 2 + (xx - x) ** 2) / 1.7 ** 2)
    a = np.repeat(a[..., None], 3, 2) + rng.normal(0, 1e-4, (H, W, 3))
    imageio.write_fits_rgb(tmp / 'nucleus.fits', a.astype(np.float32))
    off, on = (imageio.load_fits_rgb(stages.REGISTRY['starnet'](quiet, {'method': 'own', **q}, {'linear': str(tmp / 'nucleus.fits')})['starless']).mean(2)
               for q in ({}, {'nuclei': True}))
    left = sum(on[y, x] - glow[y, x] > .003 for y, x in spots)
    check('nucleus of a small galaxy stays, stars as bright go', on[300, 300] > .95 * a[300, 300].mean() and left == 0,
          f'{on[300, 300]:.4f} of {a[300, 300].mean():.4f} (without: {off[300, 300]:.4f}), {left} stars left')
    # a stack whose borders were covered by fewer frames
    a = np.full((500, 700, 3), .02) + rng.normal(0, 1e-4, (500, 700, 3))
    a[:25] += rng.normal(0, 6e-4, (25, 700, 3))
    a[:, -30:] += rng.normal(0, 6e-4, (500, 30, 3))
    mark = a[100, 200].copy()
    imageio.write_fits_rgb(tmp / 'edges.fits', a.astype(np.float32), fits.Header({'CRPIX1': 200., 'CRPIX2': 300.}))
    f = stages.REGISTRY['load'](quiet, {'linear': str(tmp / 'edges.fits'), 'trim': True}, {})['linear']
    b, h = imageio.load_fits_rgb(f), fits.getheader(f)
    top, low = 500 - b.shape[0], 500 - int(h['CRPIX2'] - 300 + 500)
    check('thin borders of a stack are cut off, its place in the sky moves along', 25 <= top < 36 and 30 <= 700 - b.shape[1] < 41 and
          np.allclose(b[100 - top, 200], mark, atol=1e-6) and h['CRPIX1'] == 200 and low == 0, (b.shape, h['CRPIX1'], h['CRPIX2']))
    imageio.write_fits_rgb(tmp / 'even.fits', a[40:, :-40].astype(np.float32))
    f = stages.REGISTRY['load'](quiet, {'linear': str(tmp / 'even.fits'), 'trim': True}, {})['linear']
    check('an even stack is not cut', f == str(tmp / 'even.fits'), f)
    # sharpening stops at the skyline
    a = np.full((600, 800, 3), .02) + rng.normal(0, 2e-4, (600, 800, 3))
    yy, xx = np.mgrid[:600, :800].astype(np.float32)
    for y, x, f in zip(rng.uniform(15, 585, 120), rng.uniform(15, 785, 120), rng.uniform(.05, .4, 120)):
        a += (f * np.exp(-((yy - y) ** 2 + (xx - x) ** 2) / 4.5))[..., None]
    m = np.full((600, 800), 255, np.uint8)
    m[300:] = 0
    cv2.imwrite(str(tmp / 'half.png'), m)
    imageio.write_fits_rgb(tmp / 'fog.fits', a.astype(np.float32))
    art = {'linear': str(tmp / 'fog.fits'), 'sky_mask': str(tmp / 'half.png')}
    guess, stages._guessed_progress = stages._guessed_progress, lambda *_: contextlib.nullcontext()
    try:
        every, sky = (imageio.load_fits_rgb(stages.REGISTRY['sharpen'](quiet, {'method': 'own', 'nebula': 0, **q}, art)['linear'])
                      for q in ({}, {'sky_only': True}))
    finally:
        stages._guessed_progress = guess
    src = imageio.load_fits_rgb(tmp / 'fog.fits')
    check('sharpening for stars leaves the land alone', np.allclose(sky[302:], src[302:], atol=1e-6) and np.allclose(sky[:298], every[:298], atol=1e-6)
          and np.abs(every[302:] - src[302:]).max() > .01)
    check('pixel size of the Nikon D4 is known when the RAW file does not say it', camera.pixel_size('Nikon D4') == camera.pixel_size('Nikon D4S') == 7.3)


def noise_and_detail(tmp):
    """'denoise' and 'sharpen' (detail.py) through the stages: less noise, narrower stars, empty borders and header kept, and
    projects from the time of Cosmic Clarity and StarNet2."""
    rng = np.random.default_rng(11)
    H, W = 600, 800
    yy, xx = np.mgrid[:H, :W].astype(np.float32)
    clean = np.full((H, W), .02, np.float32) + .02 * np.exp(-((xx - 560) ** 2 + (yy - 300) ** 2) / 9000)
    for y, x, f in zip(rng.uniform(15, H - 15, 80), rng.uniform(120, W - 15, 80), rng.uniform(.05, .4, 80)):
        clean += f * np.exp(-((yy - y) ** 2 + (xx - x) ** 2) / 4.5)
    a = (np.repeat(clean[..., None], 3, 2) + rng.normal(0, 1e-3, (H, W, 3))).astype(np.float32)
    a[:, :100] = 0
    h = fits.Header({'OBJCTRA': '05 35 17'})
    src = tmp / 'noisy.fits'
    imageio.write_fits_rgb(src, a, h)
    ctx = SimpleNamespace(work=tmp / 'nd', log=lambda *_: None)
    ctx.work.mkdir()
    guess, stages._guessed_progress = stages._guessed_progress, lambda *_: contextlib.nullcontext()    # keeps no speed on file
    try:
        one = stages.REGISTRY['denoise'](ctx, {'method': 'own'}, {'linear': str(src)})
        two = stages.REGISTRY['sharpen'](ctx, {'method': 'own'}, one)
        dn, sh = (imageio.load_fits_rgb(r['linear']) for r in (one, two))
        alone = imageio.load_fits_rgb(stages.REGISTRY['sharpen'](ctx, {'method': 'own'}, {'linear': str(src)})['linear'])
    finally:
        stages._guessed_progress = guess
    sky = (cv2.GaussianBlur(clean, (0, 0), 3) < .0203) & (xx > 130)
    n = [float((i.mean(2) - clean)[sky].std()) for i in (a, dn, sh, alone)]
    check('noise reduction: under half the noise is left', n[1] < .5 * n[0], f'{n[1] / n[0]:.2f} of it')
    check('sharpening: adds no noise, also without noise reduction', n[2] < 1.1 * n[1] and n[3] < 1.1 * n[0])
    peak = clean > .15
    check('sharpening: stars are narrower and none is above white', sh.mean(2)[peak].mean() > 1.05 * dn.mean(2)[peak].mean() and sh.max() <= dn.max() + 1e-6)
    check('noise reduction, sharpening: empty borders and the header stay', not dn[:, :100].any() and not sh[:, :100].any()
          and fits.getheader(two['linear']).get('OBJCTRA') == '05 35 17')
    grey = np.repeat(a[..., :1], 3, 2)
    odd = [detail.denoise(x, log=lambda *_: None)[0] for x in (grey, np.full((300, 300, 3), .1, np.float32), np.zeros((300, 300, 3), np.float32))]
    check('noise reduction: grey, flat and empty pictures', all(np.isfinite(x).all() for x in odd) and odd[0][..., 1][sky].std() < .7 * grey[..., 1][sky].std())
    # the window reads project.json while a run writes it
    p = Project.create(tmp / 'busy', 'busy', [{'stage': 'load', 'params': {}}])
    code = f"import sys; sys.path.insert(0, {str(ROOT)!r}); from astrostudio.project import Project; p = Project({str(p.root)!r}); [p.save() for _ in range(1500)]"
    run, reads, why = subprocess.Popen([sys.executable, '-s', '-c', code]), 0, ''
    while run.poll() is None and not why:
        try:
            Project(p.root)
            reads += 1
        except Exception as e:  # noqa: BLE001
            why = repr(e)
    check('project.json can be read while a run writes it', not why and run.wait() == 0 and reads > 50, why or f'{reads} reads')
    # an older project: finished steps stay, the ones that run again change to ours together with what follows them
    old = [{'stage': 'load', 'params': {}}, {'stage': 'sharpen', 'params': {'stellar': .4}}, {'stage': 'denoise', 'params': {'lite': True, 'off': True}},
           {'stage': 'starnet', 'params': {}}, {'stage': 'finish', 'params': {}}]
    p = Project.create(tmp / 'older', 'older', old)

    def done(k):
        for i, key in enumerate(p.keys()[:k]):
            p.data['state'][p.stage_id(i)] = {'status': 'done', 'key': key, 'art': {}}
    done(4)
    first = p.modernise(3), [s['stage'] for s in p.data['pipeline']], len(p.old_steps())
    check('older project: finished steps are left as they are', first == (3, ['load', 'sharpen', 'denoise', 'starnet', 'finish'], 2), first)
    done(3)
    p.data['state'].pop('03_starnet')
    p.modernise()
    check('older project: only the step that runs again changes', [s['params'].get('method') for s in p.data['pipeline'][1:4]] == [None, None, 'own'])
    p.data['pipeline'][3]['params'] = {}
    p.data['state'] = {}
    p.modernise()
    check('older project: run again, all three are ours, noise first, switched off stays off', [(s['stage'], s['params']) for s in p.data['pipeline'][1:4]] ==
          [('denoise', {'method': 'own', 'off': True}), ('sharpen', {'method': 'own'}), ('starnet', {'method': 'own'})], p.data['pipeline'][1:4])
    p.data['pipeline'][1:3] = [{'stage': 'sharpen', 'params': {}}, {'stage': 'denoise', 'params': {}}]
    i = p.modernise(2)
    check('older project: begun at its noise step, sharpening is redone too', (i, [s['stage'] for s in p.data['pipeline'][1:3]], p.old_steps()) ==
          (1, ['denoise', 'sharpen'], []), i)


def sharpen_land():
    """Blocks of land where the star shape cannot be measured (a user's picture of the Milky Way over a stone pier, 0.3.3: the
    width came out as 0 and OpenCV stopped the run): 'stones', as many small stars as round lit stones; 'shadows', patches of one level."""
    def night(kind):
        rng = np.random.default_rng(4)
        H, W = 1600, 700
        st, big = np.zeros((2, H, W), np.float32)
        y, x = (v.ravel() for v in np.mgrid[60:700:80, 40:680:60])
        st[y, x] = rng.uniform(.3, 3, y.size)
        a = np.full((H, W), .02, np.float32)
        a[752:] = .003
        if kind == 'stones':
            y, x = (v.ravel() for v in np.mgrid[900:1540:120, 60:660:140])
            st[y[::2], x[::2]], big[y[1::2], x[1::2]] = .3, 3
        else:
            for i in (930, 1150, 1370):
                for j in (120, 350, 580):
                    cv2.circle(a, (j, i), 75, 0, -1)
        a += cv2.GaussianBlur(st, (0, 0), 1.2) + cv2.GaussianBlur(big, (0, 0), 4)
        a[1590:1595, 30:35] = .9                                          # a lamp
        a = np.repeat(a[..., None], 3, 2)
        return np.where(a > 0, np.maximum(a + rng.normal(0, 5e-5, a.shape), 1e-6), 0).astype(np.float32)
    for kind in ('stones', 'shadows'):
        a, why = night(kind), ''
        noise = np.full(a.shape[:2], 5e-5, np.float32)
        with np.errstate(all='ignore'):
            k, n = detail.star_shape(detail.filled(a)[0][752:].mean(2), noise[752:] / 3 ** .5)
            try:
                out, alone = (detail.sharpen(i, noise[-len(i):], log=lambda *_: None) for i in (a, a[752:]))
            except cv2.error as e:
                why = str(e)[-90:].strip()
        check(f'sharpening, {kind} on the land: no star shape there, taken from the whole picture', not why and k is None and n >= 6
              and np.isfinite(out).all() and out[:700].max() > 1.05 * a[:700].max(), why or f'{n} samples')
        check(f'sharpening, {kind} and nothing else: the picture stays as it is', not why and np.array_equal(alone, a[752:]), why)


def chain(tmp, name, ref, limit):
    """Run gate/<name>.json and compare its 16-bit TIF with the approved one (limit in 1/65535 steps)."""
    text = (GATE / f'{name}.json').read_text(encoding='utf-8').replace('{GATE_DATA}', DATA.as_posix())
    p = Project.create(tmp / name, name, json.loads(text))
    p.run()
    out = next((tmp / name / 'output').glob('*_16bit.tif'))
    a = cv2.imread(str(out), cv2.IMREAD_UNCHANGED).astype(np.int32)
    b = cv2.imread(str(DATA / 'approved' / ref), cv2.IMREAD_UNCHANGED).astype(np.int32)
    if limit is None and max(abs(p - q) for p, q in zip(a.shape, b.shape)) <= 2:       # the crop may round the other way
        a, b = (x[:min(len(a), len(b)), :min(a.shape[1], b.shape[1])] for x in (a, b))
    if a.shape != b.shape:
        return check(name, False, f'shape {a.shape} vs {b.shape}')
    if limit is None:                   # approved with tools the app no longer has: the same picture to the eye, not to the pixel
        p = 20 * np.log10(65535 / np.sqrt(np.mean((cv2.blur(a.astype(np.float32), (5, 5)) - cv2.blur(b.astype(np.float32), (5, 5))) ** 2)))
        return check(f'{name}: runs through, close to the approved image', p > 30, f'PSNR {p:.1f} dB')
    d = int(np.abs(a - b).max())
    check(f'{name} = approved image', d <= limit, f'max difference {d}/65535 (limit {limit})')


if __name__ == '__main__':
    rules()
    for m in ('engine_synthetic', 'robust_synthetic', 'camera_synthetic', 'round3_synthetic', 'speed_synthetic', 'timelapse_synthetic', 'timelapse_nights', 'autotune_synthetic', 'curves_synthetic', 'plates_synthetic', 'hydrogen_synthetic', 'region_mask_synthetic', 'dust_synthetic', 'objmask_synthetic', 'keeplight_synthetic', 'tone_synthetic', 'lean_synthetic', 'plaque_synthetic', 'seethrough_synthetic'):
        __import__(m).run(check)
    with tempfile.TemporaryDirectory(prefix='gate_', ignore_cleanup_errors=True) as d:
        __import__('skymask_synthetic').run(check, d)
        __import__('areas_synthetic').run(check, d)
        __import__('skyband_synthetic').run(check, d)
    flatten()
    milkyway_scene()
    cloud_over_hill()
    sharpen_land()
    camera_colours()
    with tempfile.TemporaryDirectory(prefix='gate_', ignore_cleanup_errors=True) as d:
        wide_files(Path(d))
        stack_files(Path(d))
        star_trails(Path(d))
        own_stars(Path(d))
        noise_and_detail(Path(d))
        seen_by_eye(Path(d))
        sliders(Path(d))
        camera_landscape(Path(d))
        milkyway_split(Path(d))
        as_shot(Path(d))
    with tempfile.TemporaryDirectory(prefix='gate_', ignore_cleanup_errors=True) as d:
        as_shot_more(Path(d))
        light_of_the_frames(Path(d))
        dark_land(Path(d))
        own_stack(Path(d))
        sky_and_land_balance()
    if not (DATA / 'approved').exists():
        print('SKIP  image checks: gate/data/ is not on this computer')
    else:
        tmp = Path(tempfile.mkdtemp(prefix='gate_'))          # short path: Windows tools fail past 260 characters
        try:
            chain(tmp, 'm31_fast', 'M31_16bit.tif', 0)
            chain(tmp, 'orion', 'Orion_16bit.tif', 2)
            if '--full' in sys.argv:
                chain(tmp, 'm31_full', 'M31_16bit.tif', None)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    print(f'\n{len(fails)} failed' if fails else '\nall passed')
    sys.exit(1 if fails else 0)
