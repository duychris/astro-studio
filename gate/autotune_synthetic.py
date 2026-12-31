"""The 'Tự động' buttons (autotune.py) on made-up pictures whose levels are known. run_gate.py calls run(check).
Alone: python -s gate/autotune_synthetic.py [deep] [mw] [trails]"""
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parent.parent)]
from astrostudio import autotune as A, finishing, mwlayers, trails  # noqa: E402
from astrostudio.imageio import write_fits_rgb  # noqa: E402


def lum(y):
    return y @ A.LUM


def deep(tmp, core=.05, wide=15):
    """a nebula with a bright core in an even sky, with stars -> the preview of the page, the full pair, the object"""
    from astrostudio.preview import FinishPreview
    rng = np.random.default_rng(4)
    h, w = 600, 1000
    y, x = np.mgrid[:h, :w].astype(np.float32)
    r2 = (x - 510) ** 2 + (y - 300) ** 2
    blob = (.004 * np.exp(-r2 / (2 * 113 ** 2)) + core * np.exp(-r2 / (2 * wide ** 2)))[..., None]
    sl = (.01 + blob * np.array([1.2, .8, .9]) + rng.normal(0, 2e-4, (h, w, 3))).astype(np.float32)
    dots = np.zeros((h, w), np.float32)
    dots[rng.integers(10, h - 10, 250), rng.integers(10, w - 10, 250)] = rng.uniform(1, 20, 250)
    full = sl + cv2.GaussianBlur(dots, (0, 0), 1.6)[..., None] * .9
    write_fits_rgb(tmp / 'full.fits', full)
    write_fits_rgb(tmp / 'sl.fits', sl)
    return FinishPreview(tmp / 'full.fits', tmp / 'sl.fits'), full, sl


class Bands:
    """a Milky Way over hills, as the page would open it"""
    how = {'keep_colour': True, 'unit': None}
    _crop = staticmethod(lambda a: a)

    def __init__(self, cast=(1, 1, 1), land=.012, hills=None, own=False, light=1., corner=1., fog=None):
        self.how = {'keep_colour': True, 'unit': light if own else None}
        rng = np.random.default_rng(5)
        w, h = 900, 600
        y, x = np.mgrid[:h, :w].astype(np.float32)
        ridge = 420 + 30 * np.sin(x[0] / 105)
        s = (.05 + .035 * np.exp(-((y - .5 * x + 45) / 52) ** 2))
        on = y > ridge
        land = np.where(y < ridge + 60, land if hills is None else hills, land)          # far hills in haze, brighter than the ground
        sl = np.where(on, land, s)[..., None] * np.where(on[..., None], 1., np.array(cast)) + rng.normal(0, 8e-4, (h, w, 3)) + mwlayers.PEDESTAL
        sl[..., 0] *= np.where((x > 780) & (y < 130), corner, 1.)                       # where the lens loses red
        if fog is not None:
            sl = np.where((on & (x > 450))[..., None], np.array(fog, np.float32), sl)      # fog lit by the lamps of a town
        self.mask = cv2.GaussianBlur((~on).astype(np.float32), (0, 0), 1)
        self._core = mwlayers.prepare(sl.astype(np.float32), sl.astype(np.float32), self.mask, None, work=900, own=own)

    def render(self, p, view='final'):
        y = mwlayers.develop(self._core, {**p, **self.how})
        return y, y


class Paths:
    _crop = staticmethod(lambda a: a)

    def __init__(self):
        rng = np.random.default_rng(6)
        h, w = 600, 900
        y, x = np.mgrid[:h, :w].astype(np.float32)
        sky = (y < 430).astype(np.float32)
        mean = (np.where(sky > 0, .03, .0015)[..., None] * np.array([1.25, 1., .8]) + rng.normal(0, 3e-4, (h, w, 3))).astype(np.float32)
        trail = np.zeros((h, w, 3), np.float32)
        for r in rng.uniform(40, 420, 60):
            cv2.circle(trail, (450, 200), int(r), (float(rng.uniform(.03, .2)),) * 3, 1, cv2.LINE_AA)
        trail *= sky[..., None]
        self._c = trails.Layers(mean + trail, trail, mean, np.full((h, w), .5, np.float32), sky)


def zero(stage, g):
    return {x: 0.0 for x in A.GROUPS[stage][g]}


def deep_sky(check, tmp):
    from astrostudio.gui.pages import finish as page
    ui0 = page.ui_from_params(page.preset_params('clean'))

    def press(prev, g, ui, keys=None, cut=None):
        return A.group(prev, 'finish', g, {**page.params_from_ui(ui), 'cool': ui.get('cool', 0.0)}, zero('finish', g), keys, cut)

    prev, full, sl = deep(tmp)
    prev.render(page.params_from_ui(ui0))
    basic = ('exposure', 'contrast', 'highlights', 'shadows')
    a = press(prev, 'light', ui0, basic)
    ui = {**ui0, **a}
    b = press(prev, 'light', ui, basic)
    check('auto, deep sky: only the sliders in sight are answered', set(a) == set(basic), a)
    check('auto, deep sky: pressing twice is pressing once', a == b, (a, b))
    c = press(prev, 'light', {**ui0, 'exposure': 1.6, 'contrast': -.7, 'shadows': .5}, basic)
    check('auto, deep sky: where the sliders stood before does not matter', a == c, (a, c))
    y = finishing.finish(full, sl, page.params_from_ui(ui), log=lambda *_: None)[0]
    m = finishing.finish_core(full, sl, page.params_from_ui(ui), log=lambda *_: None)['m']
    sky0, sky = (float(np.median(lum(v)[m < .1])) * 255 for v in (finishing.finish(full, sl, page.params_from_ui(ui0), log=lambda *_: None)[0], y))
    check('auto, deep sky: the object comes up, the sky of the full picture stays dark', a['exposure'] > .1 and sky0 < sky < 31, f'{sky0:.1f} -> {sky:.1f} of 255, {a}')
    hot, *_ = deep(tmp, core=.9)
    q = press(hot, 'light', {**ui0, 'obj_lift': 1.0}, basic)
    check('auto, deep sky: a burnt core is pulled back', q['highlights'] < -.05, q)
    burnt, *_ = deep(tmp, core=.9, wide=12)
    full_set = basic + ('whites', 'blacks')
    ui = {**ui0, 'obj_lift': 1.0}
    q = press(burnt, 'light', ui, full_set)
    probe = A.Deep(burnt, page.params_from_ui(ui))
    top = lambda p: float(np.percentile(probe.shot({**page.params_from_ui(ui), 'cool': ui['cool'], **p})[probe.obj] @ A.LUM, 99.5)) * 255  # noqa: E731
    check('auto, deep sky: with all sliders in sight the white point takes what the highlights leave', q['highlights'] == -.45 and q['whites'] < 0
          and top({}) > 230 and abs(top(q) - 215) < 4, f'{top({}):.0f} -> {top(q):.0f} of 255, {q}')
    ui = {**ui0, '_rest': {**ui0.get('_rest', {}), 'sky_target': .17}}          # what the older looks ask for
    probe = A.Deep(prev, page.params_from_ui(ui))
    dim = lambda p: float(np.median(probe.shot({**page.params_from_ui(ui), 'cool': ui['cool'], **p})[probe.sky] @ A.LUM)) * 255  # noqa: E731
    for keys, name, sign in ((basic, 'shadows', -1), (full_set, 'blacks', 1)):
        q = press(prev, 'light', ui, keys)
        check(f'auto, deep sky: a sky the stretch left too bright is taken down by {name}', q[name] * sign > .05 and q['exposure'] <= 0
              and dim({}) > 36 and 30 < dim(q) < 35.5 and abs(q[name]) <= .6, f'{dim({}):.0f} -> {dim(q):.0f} of 255, {q}')
    check('auto, deep sky: a grey sky needs no colour', not any(press(prev, 'colour', ui0).values()), press(prev, 'colour', ui0))
    blue = {**ui0, 'cool': 1.2}
    check('auto, deep sky: a sky made blue on purpose is not undone by the colour of the whole picture', not any(press(prev, 'colour', blue).values()),
          press(prev, 'colour', blue))
    s = press(prev, 'sky', blue)
    check('auto, deep sky: the button of the sky makes it grey', abs(s['cool']) < .1, s)
    lit = {**ui0, 'exposure': 2.0}
    s = press(prev, 'sky', lit)
    was, now = (float(np.median(lum(prev.render(page.params_from_ui(q))[0])[prev._core['m'] < .1])) * 255 for q in (lit, {**lit, **s}))
    check('auto, deep sky: a sky too bright goes back into its range', was > 38 and 30 < now < 36, f'{was:.0f} -> {now:.0f} of 255, {s}')
    new = {**ui0, 'keep_light': True}                       # its sky is meant to be lighter: the owner's choice, 2026-12-31
    prev.render(page.params_from_ui(new))
    s, q = press(prev, 'sky', new), press(prev, 'light', new, full_set)
    was, now = (float(np.median(lum(prev.render(page.params_from_ui(v))[0])[prev._core['m'] < .1])) * 255 for v in (new, {**new, **q}))
    check('auto, deep sky: the lighter sky of keep_light is not darkened again', 48 < was < 62 and not s['bg_dark'] and now > was - 1.5 and now < 66 and q['blacks'] == 0,
          f'{was:.0f} -> {now:.0f} of 255, {s}, {q}')
    prev.render(page.params_from_ui(ui0))
    s = {'temp': .4, 'tint_gm': -.3}
    check('auto, deep sky: colour starts from its own zero', press(prev, 'colour', {**ui0, **s}) == press(prev, 'colour', ui0))
    away = press(prev, 'light', ui0, basic, cut=[.78, 0, 0, 0])
    check('auto, deep sky: only what will be exported is measured', away != a, away)
    check('auto: the tint of the sky is the one the page writes', all(page.params_from_ui({**ui0, 'cool': v})['tint'] == A.sky_tint(v) for v in (-1.5, 0, .7, 2)))


def milky_way(check, tmp):
    d0 = mwlayers.DEFAULTS
    mw = lambda prev, g, p=None: A.group(prev, 'mw_layers', g, {**d0, **(p or {})}, zero('mw_layers', g))  # noqa: E731
    P = Bands(cast=(1.12, 1.0, .9))
    on = A.Bands(P, d0).sky
    w = mw(P, 'whole')
    z = lambda p: A.Bands(P, d0).shot({**d0, **p})[on]  # noqa: E731
    v = np.median(z(w), 0)
    check('auto, Milky Way: the sky gets the level of the samples', abs(float(np.median(z(w) @ A.LUM)) * 255 - 58) < 9, f'{np.median(z(w) @ A.LUM) * 255:.0f} of 255, {w}')
    check('auto, Milky Way: a warm sky turns grey', np.ptp(np.median(z({}), 0)) / v.mean() > .1 and np.ptp(v) / v.mean() < .04, np.round(v * 255, 1).tolist())
    check('auto, Milky Way: pressing twice is pressing once', mw(P, 'whole', w) == w, (w, mw(P, 'whole', w)))
    s = mw(P, 'sky')
    check('auto, Milky Way: what the sky has put right is not put right twice', abs(mw(P, 'whole', s)['bg_sat'] - s['bg_sat']) < .04 and s['bg_sat'] < -.3, (s, mw(P, 'whole', s)))
    dark = mw(P, 'whole', {'sky_ev': -1.0})
    check('auto, Milky Way: a sky made darker on purpose stays darker', dark['exposure'] <= max(w['exposure'], 0) + .02, (dark, w))
    check('auto, Milky Way: a noisy sky is smoothed, a quiet one is not asked twice', 0 <= s['bg_smooth'] <= .8 and mw(P, 'sky', s) == s, (s, mw(P, 'sky', s)))
    hill = A.Bands(P, d0).land
    check('auto, Milky Way: a grey sky leaves the colour of the land alone', w['temp'] == w['tint_gm'] == 0 > w['bg_sat'] and
          float(np.abs(np.ptp(np.median(A.Bands(P, d0).shot({**d0, **w, 'exposure': 0})[hill], 0) / np.median(A.Bands(P, d0).shot(d0)[hill], 0)))) < .02, w)
    # Nikon D4 at 14 mm, 2026-12-24: a green corner made the whole sky pink, and the fog over the town pinker still
    pink = lambda v, on: float(np.median((v[on][:, 1] - (v[on][:, 0] + v[on][:, 2]) / 2) / v[on].mean(1)))  # noqa: E731
    for name, bad in (('a green corner', Bands(cast=(.95, 1.12, .97), corner=.6)), ('fog under street lamps', Bands(cast=(.86, 1.12, .95), corner=.6, fog=(.16, .14, .09)))):
        q, pr = mw(bad, 'whole'), A.Bands(bad, d0)
        v = pr.shot({**d0, **q})
        lit = pr.land & (v @ A.LUM > 1.3 * float(np.median(v[pr.sky] @ A.LUM)))
        got = [pink(v, pr.sky)] + ([pink(v, lit)] if 'fog' in name else [])
        check(f'auto, Milky Way: {name} does not turn the picture pink', min(got) > -.05 and pink(v, pr.sky) < pink(pr.shot(d0), pr.sky), (np.round(got, 3).tolist(), q))
        check(f'auto, Milky Way: {name}, pressing twice is pressing once', mw(bad, 'whole', q) == q)
    black = Bands(land=.013)
    g = mw(black, 'land')
    pr = A.Bands(black, d0)
    y = pr.shot({**d0, **g}) @ A.LUM
    check('auto, Milky Way: land gone to black shows again', g['ground_ev'] > .2 and np.median(y[pr.land]) * 255 > 14, (g, round(float(np.median(y[pr.land])) * 255)))
    hazy = Bands(land=.013, hills=.036)
    q = mw(hazy, 'land')
    pr = A.Bands(hazy, d0)
    r0, r1 = (float(np.median(y[pr.ridge]) / np.median(y[pr.over])) for y in (pr.shot(d0) @ A.LUM, pr.shot({**d0, **q}) @ A.LUM))
    check('auto, Milky Way: hills in haze stop the brightening before they reach the sky over them', 0 < q['ground_ev'] < g['ground_ev'] and r0 < r1 < .82,
          (q, f'{r0:.2f} -> {r1:.2f} of the sky'))
    q = mw(Bands(land=.013, hills=.045), 'land')
    check('auto, Milky Way: hills as bright as that already are not brightened at all', q['ground_ev'] == 0, q)
    check('auto, Milky Way: land that shows is left alone', mw(Bands(land=.03), 'land')['ground_ev'] == 0)
    empty = Bands()
    empty._core = {**empty._core, 'S': np.zeros_like(empty._core['S'])}
    check('auto: no sky at all leaves every slider at rest', not any(mw(empty, 'sky').values()) and not any(mw(empty, 'whole').values()))


def star_trails(check, tmp):
    d1 = trails.DEFAULTS
    tr = lambda g, p=None: A.group(T, 'trails_finish', g, {**d1, **(p or {})}, zero('trails_finish', g))  # noqa: E731
    T = Paths()
    b = tr('balance')
    pr = A.Paths(T, d1)
    v = np.median(pr.shot({**d1, **b})[pr.sky], 0)
    check('auto, star trails: the sky turns grey', np.ptp(v) / v.mean() < .05, (b, np.round(v * 255, 1).tolist()))
    after = tr('whole', b)
    now = float(np.median(pr.shot({**d1, **b, **after})[pr.sky] @ A.LUM)) * 255
    check('auto, star trails: a dark picture gets the level of the samples', after['exposure'] > .3 and abs(now - 58) < 4, f'{now:.0f} of 255, {after}')
    check('auto, star trails: and is not balanced twice', abs(after['temp']) < .04 and abs(after['tint_gm']) < .04, after)
    check('auto, star trails: pressing twice is pressing once', tr('balance', b) == b and tr('whole', {**b, **after}) == after)


def shown_as_shot(check, _tmp):
    """new night landscapes open with the colours of the camera; Auto may balance them, that is what the button is pressed for"""
    v, q = Bands((1.35, 1, .8), own=True, light=.5), {}

    def cast(p):
        r, g, b = np.median(np.asarray(v.render(p)[0], np.float32)[(v.mask > .99) & (v._core['where'] < .05)], 0)
        return abs(r - b) / ((r + g + b) / 3)
    for g in ('sky', 'land', 'whole'):
        q |= A.group(v, 'mw_layers', g, q, zero('mw_layers', g))
    check('auto, as shot: the white balance is set too', cast(q) < .06 < .25 < cast({}), f'{cast({}):.2f} -> {cast(q):.3f}')
    check('auto, as shot: a dark picture gets lighter', q['exposure'] + q['sky_ev'] > .3, q)
    check('auto, as shot: pressing twice is pressing once', A.group(v, 'mw_layers', 'whole', q, zero('mw_layers', 'whole')) == {k: q[k] for k in A.GROUPS['mw_layers']['whole']})
    for p in ({'mw': .5}, {'mw_detail': .5}, {'mw': .4, 'bge': 1., 'bge_amount': .7}):      # 0.3.9 stopped here: the layers of the band kept their full size
        for g in ('whole', 'sky', 'land'):
            v.render({**mwlayers.DEFAULTS, **p})                                 # as in the window: the picture is drawn first
            got = A.group(v, 'mw_layers', g, {**mwlayers.DEFAULTS, **p}, zero('mw_layers', g))
            check(f'auto, as shot: {g} is measured with {p}', set(got) == set(A.GROUPS['mw_layers'][g]) and np.isfinite(list(got.values())).all(), got)
    t = Paths()
    t._c.own = True
    b = A.group(t, 'trails_finish', 'balance', {}, zero('trails_finish', 'balance'))
    check('auto, as shot: star trails too', abs(b['sky_temp']) > .05, b)


PARTS = {'deep': deep_sky, 'mw': milky_way, 'trails': star_trails, 'as_shot': shown_as_shot}


def run(check, parts=tuple(PARTS)):
    with tempfile.TemporaryDirectory(prefix='gate_', ignore_cleanup_errors=True) as d:
        for x in parts:
            PARTS[x](check, Path(d))


if __name__ == '__main__':
    bad = []

    def check(name, ok, note=''):
        print('PASS' if ok else 'FAIL', name, note if note != '' else '')
        bad.extend([] if ok else [name])
    run(check, sys.argv[1:] or tuple(PARTS))
    sys.exit(1 if bad else 0)
