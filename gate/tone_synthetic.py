"""Synthetic check of tone.py: 'Vùng sáng', 'Vùng tối' and 'Khử mù' work on the part of the picture their names say, leave stars and empty sky
alone, and projects made before them do not change. No data files needed. python -s gate/tone_synthetic.py"""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from astrostudio import finishing, mwlayers, tone  # noqa: E402

H, W = 600, 900


def scene():
    """a picture as seen, without stars: a dark sky, a red nebula that fades into it with fine threads, a burnt core. -> neb, stars, mask"""
    rng = np.random.default_rng(5)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.hypot(x - 450, y - 300)
    glow = np.exp(-(r / 95) ** 2)
    threads = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 1.5)
    lum = .21 + .45 * glow * (1 + .12 * threads / threads.std())
    neb = lum[..., None] * np.float32([1, 1, 1]) + (glow * .25)[..., None] * np.float32([1, -.35, .1])
    core = np.clip(1.4 - r / 22, 0, 1)[..., None]
    neb = np.clip(neb + (.94 - neb) * core + rng.normal(0, .002, (H, W, 3)), 0, 1).astype(np.float32)
    stars = np.zeros((H, W), np.float32)
    stars[rng.integers(9, H - 9, 90), rng.integers(9, W - 9, 90)] = 14.
    stars = np.clip(cv2.GaussianBlur(stars, (0, 0), 1.3), 0, 1)
    return neb, np.dstack([stars] * 3).astype(np.float32), np.clip(glow * 3, 0, 1).astype(np.float32)


def run(check):
    neb, stars, m = scene()
    core = {'neb': neb, 'stars': stars, 'm': m}
    r = np.hypot(*(np.mgrid[0:H, 0:W] - np.array([300, 450])[:, None, None]))
    draw = lambda new=True, **v: finishing.post(core, {'local_tone': new, 'star_scale': 1., 'star_color': 1., **v}, lambda *_: None)[0] @ tone.LUM
    dots = stars[..., 0] > .5
    zone = {'sky': (m < .02) & (stars[..., 0] < .01), 'faint': (r > 130) & (r < 150) & (stars[..., 0] < .01), 'body': (r > 60) & (r < 80) & (stars[..., 0] < .01), 'core': r < 8}
    at = lambda y: {k: float(np.median(y[z])) for k, z in zone.items()}
    was = at(draw())
    x = np.linspace(0, 1, 4096)
    bad = [(h, s, sky) for h in (-1, -.5, 0, .5, 1) for s in (-1, -.5, 0, .5, 1) for sky in (.05, .2, .4) for top in (sky + .05, .6, 1.)
           if (np.diff(tone.curve(sky, .01, top, h, s)) < -1e-7).any() or np.abs(tone.curve(sky, .01, top) - x).max() > 1e-6]
    check('tone: the curves only ever rise, and change nothing at 0', not bad, bad[:3])
    for k, v in (('highlights', 0.), ('shadows', 0.), ('dehaze', 0.), ('star_fringe', 0.)):
        check(f'tone: {k} at 0 gives the same bits', np.array_equal(draw(**{k: v}), draw()))
    up, down = at(draw(shadows=1.)), at(draw(shadows=-1.))
    check("tone: 'Vùng tối' to the right shows the faint cloud", up['faint'] > was['faint'] + .4 * (was['faint'] - was['sky']), f"{was['faint']:.3f} -> {up['faint']:.3f}, sky {was['sky']:.3f}")
    check("tone: and does not lift the empty sky into fog", abs(up['sky'] - was['sky']) < .004, f"{was['sky']:.3f} -> {up['sky']:.3f}")
    check("tone: to the left it darkens the sky, not to black", .5 * was['sky'] < down['sky'] < .85 * was['sky'], f"{was['sky']:.3f} -> {down['sky']:.3f}")
    lo, hi = at(draw(highlights=-1.)), at(draw(highlights=1.))
    check("tone: 'Vùng sáng' can be seen both ways", lo['core'] < was['core'] - .25 and hi['body'] > was['body'] + .03, (was, lo, hi))
    check("tone: and leaves the faint half alone", all(abs(a['sky'] - was['sky']) < .004 and abs(a['faint'] - was['faint']) < .01 for a in (lo, hi)))
    check("tone: what was brighter stays brighter", lo['core'] >= lo['body'] - .01 and lo['body'] > lo['faint'] > lo['sky'], lo)
    y = draw(highlights=-1.)
    check('tone: stars stay white', float(np.median(y[dots & (m < .1)])) > .98 * float(np.median(draw()[dots & (m < .1)])))
    pic = finishing.post(core, {'local_tone': True, 'highlights': -1.}, lambda *_: None)[1]
    c = np.median(pic[r < 8], 0)
    check('tone: a burnt core takes the colour around it, no grey hole', c[0] > c[1] + .04, np.round(c, 3))
    z = [at(draw(dehaze=a)) for a in (.5, 1.)]
    check("tone: 'Khử mù' takes the veil off, more with every step", was['sky'] > z[0]['sky'] + .05 > z[1]['sky'] + .1 and z[1]['sky'] > 0, (was['sky'], z[0]['sky'], z[1]['sky']))
    check("tone: and leaves the object", z[1]['body'] - z[1]['sky'] > was['body'] - was['sky'] and z[1]['core'] > .85 * was['core'], (was, z[1]))
    s = np.zeros((40, 200, 3), np.float32)                                       # stars by their heat, blue to red, and a violet rim
    heat = np.array([(.6, .75, 1.), (.85, .9, 1.), (1., 1., 1.), (1., .9, .7), (1., .7, .4)], np.float32)
    for i, h in enumerate(heat):
        s[:, i * 30:i * 30 + 30] = h * .8
    s[:, 150:] = (.7, .4, .9)
    one, half = tone.defringe(s, 1.), tone.defringe(s, .5)
    check("tone: 'Khử viền tím' leaves the colour of every real star", np.array_equal(one[:, :150], s[:, :150]) and tone.defringe(s, 0.) is s)
    check('tone: and takes the violet, halfway at 50', np.allclose(one[0, 160], (.4, .4, .6), atol=1e-6) and np.allclose(half[0, 160], (.55, .4, .75), atol=1e-6), one[0, 160])
    old = {k: draw(False, **{k: v}) for k, v in (('highlights', -1.), ('shadows', 1.))}
    lut = {k: finishing._develop(finishing.post(core, {'star_scale': 1., 'star_color': 1.}, lambda *_: None)[0], {**finishing.DEFAULTS, k: v}, m) @ tone.LUM for k, v in (('highlights', -1.), ('shadows', 1.))}
    check('tone: a project made before it keeps its two sliders', all(np.array_equal(old[k], lut[k]) for k in old))
    big = [cv2.resize(a, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC) for a in (neb, m)]
    d = [np.abs(cv2.resize(f(np.clip(big[0], 0, 1), big[1]), (W, H), interpolation=cv2.INTER_AREA) - f(neb, m))[20:-20, 20:-20] for f in
         (lambda a, b: tone.local(a, b, -.7, .7), lambda a, b: tone.dehaze(a, .7))]
    check('tone: the preview shows what will be exported', max(np.percentile(a, 99.5) for a in d) < .02, [round(float(np.percentile(a, 99.5)), 4) for a in d])
    night(check)


def night(check):
    """the same sliders on a Milky Way over land (mwlayers.develop)"""
    h, w = 400, 600
    y, x = np.mgrid[:h, :w].astype(np.float32)
    rng = np.random.default_rng(4)
    sky = .02 + .02 * np.exp(-((y - .5 * x) / 60) ** 2) + .012 * y / h                     # the band, and haze towards the land
    land = y > 330
    sl = np.repeat(np.where(land, .004 + .003 * (x % 40 > 20), sky)[..., None], 3, 2).astype(np.float32) * (1 + rng.normal(0, .01, (h, w, 1)).astype(np.float32))
    a = sl.copy()
    for cy, cx in zip(rng.integers(10, 300, 60), rng.integers(10, w - 10, 60)):
        a[cy - 2:cy + 3, cx - 2:cx + 3] += np.array([.30, .12, .36], np.float32)            # violet all over: the rim of a lens
    c = mwlayers.prepare(a, sl, (~land).astype(np.float32), None, work=600, own=True)
    draw = lambda **v: mwlayers.develop(c, {**mwlayers.DEFAULTS, **v})  # noqa: E731
    was, clear, none = draw(), draw(dehaze=1.), draw(dehaze=0., star_fringe=0.)
    check('tone, Milky Way: both at 0 give the same bits', np.array_equal(was, none))
    top, bottom = np.s_[20:60, 400:560], np.s_[290:320, 20:120]
    seen = lambda q, at: float(np.median(q[at]))  # noqa: E731
    check("tone, Milky Way: 'Khử mù' darkens the hazy sky, more where the haze is thicker",
          seen(clear, top) < seen(was, top) - .03 and seen(was, bottom) - seen(clear, bottom) >= seen(was, top) - seen(clear, top) - .01 and seen(clear, top) > .005,
          (seen(was, top), seen(clear, top), seen(was, bottom), seen(clear, bottom)))
    check('tone, Milky Way: the land keeps its shape', np.ptp(np.median(clear[340:390], (0, 2))[40:-40]) > .7 * np.ptp(np.median(was[340:390], (0, 2))[40:-40]))
    # highlights and shadows by the light around a point (local_tone): before, the band hardly moved and the empty sky went up with the land
    wide = cv2.GaussianBlur(was.mean(2), (0, 0), 6)
    band = ~land & (wide > np.percentile(wide[~land], 97))                                 # the brightest of the sky: the band down where it is widest
    empty, ground = np.s_[20:60, 430:560], np.s_[345:390, 200:400]
    at = lambda q: np.array([seen(q, z) for z in (band, empty, ground)])  # noqa: E731
    old, one = [at(draw(highlights=-1.)), at(draw(shadows=1.))], at(was)
    new, up = at(draw(local_tone=1., highlights=-1.)), at(draw(local_tone=1., shadows=1.))
    check('tone, Milky Way: the choice alone changes nothing', np.array_equal(was, draw(local_tone=1.)))
    check("tone, Milky Way: 'Vùng sáng' holds the band back and leaves the sky and the land", one[0] - new[0] > max(.05, 2 * (one[0] - old[0][0])) and np.abs(new - one)[1:].max() < .02, (one, old[0], new))
    check("tone, Milky Way: 'Vùng tối' lifts the land and not the empty sky", up[2] > one[2] * 1.4 and up[1] - one[1] < .25 * (old[1][1] - one[1]) and old[1][1] - one[1] > .05, (one, old[1], up))
    peak = lambda q: float(np.median(q.max(2)[dots]))  # noqa: E731
    dots = ((a - sl).max(2) > .2) & (wide < .3)
    check("tone, Milky Way: 'Vùng sáng' leaves the stars their light", peak(draw(local_tone=1., highlights=-1.)) > .97 * peak(was), (peak(was), peak(draw(local_tone=1., highlights=-1.))))
    lut = [tone.night_curve(.15, .2, .5, h, s) for h in (-1., 0., 1.) for s in (-1., 0., 1.)]
    check('tone, Milky Way: what was brighter stays brighter, white stays near white', all((np.diff(q) >= 0).all() and .7 < q[-1] <= 1 for q in lut), [round(float(q[-1]), 2) for q in lut])
    dots = (a - sl).max(2) > .05
    more = lambda q: float(np.median((np.minimum(q[..., 0], q[..., 2]) - q[..., 1])[dots]))  # noqa: E731
    clean = draw(star_fringe=1.)
    check("tone, Milky Way: 'Khử viền tím' takes the violet of the stars and nothing else", more(clean) < .35 * more(was) and more(was) > .05 and
          np.abs(clean - was)[~cv2.dilate(dots.astype(np.uint8), np.ones((15, 15))).astype(bool)].max() < 2e-3, (more(was), more(clean)))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    fails = []

    def show(name, ok, detail=''):
        print(('OK   ' if ok else 'FAIL ') + name + ('' if ok else f'   {detail}'))
        fails.extend([] if ok else [name])
    run(show)
    sys.exit(bool(fails))
