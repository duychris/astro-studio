"""Synthetic check of astrostudio.skyplates: the plates say what everybody can look up (and the same numbers as the mobile app's
Tests/plates.cpp), the band is marked by its known shape, hydrogen only comes out where the picture shows it, and projects made
while hydrogen still went by a map run no more again than they have to.
No data files needed. python -s gate/plates_synthetic.py"""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from astrostudio import components, hydrogen as hy, mwlayers, presets, skyplates as sp  # noqa: E402

D = np.pi / 180
QUIET = lambda *_: None  # noqa: E731


def camera(ra, dec, wide, w, h):
    """widesolve's solution of a picture w x h, wide degrees across, north up"""
    a, d = ra * D, dec * D
    z = np.array([np.cos(d) * np.cos(a), np.cos(d) * np.sin(a), np.sin(d)])
    e, n = np.array([-np.sin(a), np.cos(a), 0]), np.array([-np.sin(d) * np.cos(a), -np.sin(d) * np.sin(a), np.cos(d)])
    return {'R': np.stack([e, n, z], 1).tolist(), 'f': w / 2 / np.tan(wide / 2 * D), 'k1': 0., 'k2': 0., 'parity': -1, 'w': w, 'h': h}


def gal_of(ra, dec):
    a, d = np.asarray(ra) * D, np.asarray(dec) * D
    return np.stack([np.cos(d) * np.cos(a), np.cos(d) * np.sin(a), np.sin(d)], -1) @ sp.TO_GALACTIC.T


def value(k, ra, dec):
    return float(sp.plate(k, gal_of([[ra]], [[dec]]).astype(np.float32))[0, 0])


W, H = 1500, 1000
SKY = camera(84, -2, 46, W, H)
#          x, y, degrees, light, in the picture, in the drawing
CLOUDS = [(.25, .3, 1.6, 55, 1, 1), (.7, .25, 2.2, 45, 1, 1), (.45, .7, 1.2, 70, 1, 1), (.15, .75, 1.3, 40, 1, 1), (.6, .5, .9, 80, 1, 1),
          (.85, .7, 1.5, 60, 0, 1), (.4, .15, .6, 700, 1, 0)]


def made_up_drawing():
    """instead of the real one: the clouds of the last column"""
    g = sp.of_solution(SKY, W, H)
    at = [(g[int(c[1] * H), int(c[0] * W)], c[2] * D, c[3]) for c in CLOUDS if c[5]]

    def drawing(gal):
        gal = gal / np.linalg.norm(gal, axis=2, keepdims=True)
        out = np.full(gal.shape[:2], .3, np.float32)
        for v, r, light in at:
            out += light * np.exp(-(np.arccos(np.clip(gal @ (v / np.linalg.norm(v)), -1, 1)) / r) ** 2)
        return out
    return drawing


def picture(seed, hydrogen=1.):
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = (y - H * .55 + (x - W * .5) * .4) / (H * .1625)
    mw = 260 * np.exp(-d * d) * (1 - .5 * np.exp(-d * d * 30))
    g = 700 + 250 * (y / H) ** 2 + 60 * x / W
    a = np.stack([1.15 * g + 1.1 * mw, g + mw, .8 * g + .85 * mw], 2)
    for cx, cy, r, light, here, _ in CLOUDS:
        if here:
            s = light * hydrogen * np.exp(-((x - cx * W) ** 2 + (y - cy * H) ** 2) / (r * D * SKY['f']) ** 2)
            a += s[..., None] * np.array([1, .05, .2])
    a += rng.normal(0, 1.2, a.shape) * np.sqrt(a)
    return a.astype(np.float32) / 65535


def run(check=None):
    """-> [(name, good, info)]; check: run_gate.check, told each of them"""
    res = _run()
    for x in res if check else ():
        check(*x)
    return res


def _run():
    res = []
    ok = lambda name, v, info='': res.append((name, bool(v), info))  # noqa: E731
    v = [value(sp.DUST, 86.7, .1), value(sp.DUST, 192.9, 27.1), value(sp.LIGHT, 270, -28.5), value(sp.LIGHT, 192.9, 27.1)]
    ok('plates: Orion B is dusty, the pole of the galaxy is empty, its middle bright', v[0] > 1 and v[1] < .05 and v[2] > 5 * v[3], np.round(v, 3).tolist())
    ok('plates: light, light without lanes, dust, and no map of hydrogen', len(sp._sheets()) == 3 and not hasattr(sp, 'HYDROGEN'), len(sp._sheets()))
    ok('plates: the round sky has no seam at galactic longitude 0', np.ptp(sp.plate(sp.WHOLE, np.float32([[[1, e, 0] for e in (-.002, -1e-5, 1e-5, .002)]]))) < .02)

    sol = camera(266.4, -28.9, 70, W, H)
    S = np.ones((H, W), np.float32)
    g = sp.of_solution(sol, W, H)
    b = sp.band(g, S)
    lat = np.degrees(np.arcsin(np.clip(g[..., 2], -1, 1)))
    lon = np.degrees(np.arctan2(g[..., 1], g[..., 0]))
    on, off = (np.abs(lat) < 4) & (np.abs(lon) < 25), np.abs(lat) > 25
    ok('band: whole along the middle of the Milky Way, its dark lanes with it, none beside it', b[on].mean() > .9 and b[off].mean() < .03, f'{b[on].mean():.2f} {b[off].mean():.3f}')
    far = sp.band(sp.of_solution(camera(192.9, 27.1, 60, W, H), W, H), S)
    ok('band: none at the pole of the galaxy', far.max() == 0, float(far.max()))
    kept = {'lat': np.round(cv2.resize(lat, (192, 128), interpolation=cv2.INTER_AREA), 2).tolist(),
            'gal': np.round(cv2.resize(g, (192, 128), interpolation=cv2.INTER_AREA)[..., :2].transpose(2, 0, 1), 4).tolist()}
    p = sp.band(sp.of_solution(kept, W, H), S)
    ok('band: a panorama that kept its grid gets the same', np.abs(p - b).mean() < .01, f'{np.abs(p - b).mean():.4f}')
    # a haze that hides it, a black hill nobody painted
    rng = np.random.default_rng(3)
    yy, xx = np.mgrid[0:H, 0:W]
    hill = yy > 760 + 60 * np.sin(xx / 200)
    sl = np.where(hill, .0008, .014 + .0008 * sp.plate(sp.LIGHT, g) / .3)[..., None] * np.ones(3)
    sl = (sl + rng.normal(0, .0003, sl.shape) + mwlayers.PEDESTAL).astype(np.float32)
    dots = np.zeros((H, W), np.float32)
    at = (rng.random((6000, 2)) * [W, H]).astype(int)
    dots[at[:, 1], at[:, 0]] = rng.uniform(.05, .5, len(at))
    st = np.where(hill, 0, cv2.GaussianBlur(dots, (0, 0), 1.))[..., None]
    rgb = (sl + st).astype(np.float32)
    c = mwlayers.prepare(rgb, sl, S, sol, own=True, work=W, plates=True)
    old = mwlayers.prepare(rgb, sl, S, {'lat': lat[::8, ::8].tolist()}, own=True, work=W)
    asis = mwlayers.prepare(rgb, sl, S, sol, own=True, work=W)
    inside = on & ~hill & (yy < 700)
    ok('mw_layers: the band is marked where it hardly shows', c['band'][inside].mean() > .85, f"{c['band'][inside].mean():.2f}, by its light alone {old['band'][inside].mean():.2f}")
    low = hill & (yy > 860)                                    # nobody painted it as land, so the wide soft edge of the band (_feather) still reaches a little into it
    ok('mw_layers: a black hill is left out', c['where'][low].mean() < .01 and c['band'][low].mean() < .1, f"{c['where'][low].mean():.3f}, with the soft edge {c['band'][low].mean():.3f}")
    ok('mw_layers: a project from before the plates keeps its region', not np.array_equal(asis['band'], c['band']) and np.abs(asis['band'] - old['band']).mean() < .02, f"{np.abs(asis['band'] - old['band']).mean():.4f}")
    ok('mw_layers: with every slider at rest the picture is the same', np.array_equal(mwlayers.develop(c, {'unit': 4.}), mwlayers.develop(old, {'unit': 4.})))

    res += _keys()
    try:
        drawing, ask = made_up_drawing(), hy.guide
        hy.guide = lambda sl, gal_of, land=None, log=None: sp.guide(sl, gal_of, land, drawing)
        where = lambda w, h: sp.of_solution(SKY, w, h)  # noqa: E731
        a = picture(1)
        k = hy.guide(a, where)
        ok('hydrogen: the picture shows what is drawn', k is not None and k['trust'] > .6, None if k is None else k['trust'])
        if k is None:
            return res
        h, w = k['ha'].shape
        y, x = np.mgrid[0:h, 0:w]
        spot = lambda i: float(k['ha'][np.hypot(x - CLOUDS[i][0] * w, y - CLOUDS[i][1] * h) < .5 * CLOUDS[i][2] * D * SKY['f'] * w / W].mean()) * 65535  # noqa: E731
        real = .885 * sum(c[3] for c in CLOUDS[:5])
        got = sum(spot(i) for i in range(5))
        ok('hydrogen: weak clouds come out, never brighter than they are', .55 < got / real < 1.15, f'{got / real:.2f}')
        ok('hydrogen: what is only drawn does not', spot(5) < .12 * CLOUDS[5][3], f'{spot(5):.1f}')
        ok('hydrogen: a strong cloud only the picture has comes out too', spot(6) > .6 * CLOUDS[6][3], f'{spot(6):.0f}')
        ok('hydrogen: a picture without any is left alone', all(hy.guide(picture(20 + s, 0.), where) is None for s in range(4)))
        ok('hydrogen: nor does a drawing laid askew say anything', all(
            hy.guide(a, lambda w, h, s=s: sp.of_solution(camera(84 + s[0], -2 + s[1], 46, W, H), w, h)) is None for s in ((7, 6), (-7, 6), (30, 10), (110, 20))))
        ref = {'k': 1.15, 'b': [float(np.percentile(a[..., i], 20)) for i in range(3)], 'noise': [float(np.std(a[:20, :20, i])) for i in range(3)]}
        ha0, rgb0 = components.split(a, ref)
        ha1, rgb1 = components.split(a, ref, known=k)
        ok('deep sky: known clouds are believed', k['sure'][int(.25 * h), int(.7 * w)] > .6 and ha1[int(.25 * H), int(.7 * W)] >= ha0[int(.25 * H), int(.7 * W)])
        ok('deep sky: without it nothing changes', all(np.array_equal(p, q) for p, q in zip(components.split(a, ref, known=None), (ha0, rgb0))))
        # the finishing step itself and its preview, on a plate solved file
        import tempfile
        from types import SimpleNamespace
        from astropy.wcs import WCS
        from astrostudio import finishing, imageio, preview, stages
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            w0 = WCS(naxis=2)
            s = np.degrees(1 / SKY['f'])
            w0.wcs.ctype, w0.wcs.crval, w0.wcs.crpix, w0.wcs.cdelt = ['RA---TAN', 'DEC--TAN'], [84, -2], [W / 2 + .5, H / 2 + .5], [-s, s]
            for name in ('full.fits', 'less.fits'):
                imageio.write_fits_rgb(t / name, a, w0.to_header())
            head = sp.fits_header(t / 'full.fits')
            err = np.abs(sp.of_header(head, 300, 200) - sp.of_solution(SKY, 300, 200)).max()
            ok('deep sky: the place read from the file is the right way up', err < 2e-3, f'{err:.1e}')
            seen = []
            real = finishing.finish
            finishing.finish = lambda *x, **y: (seen.append(x[2].get('ha_known')), real(*x, **y))[1]
            try:
                art = {'linear': str(t / 'full.fits'), 'starless': str(t / 'less.fits')}
                for p in ({'preset': 'clean', 'ha_gain': .5, 'plates': 2}, {'preset': 'clean', 'ha_gain': .5, 'plates': True}, {'preset': 'clean', 'ha_gain': .5, 'plates': True, 'ha_local': True}, {'preset': 'clean', 'plates': True},
                          {'preset': 'nebula', 'ha_gain': .5, 'plates': True}, {'preset': 'clean', 'ha_gain': .5}):
                    stages.st_finish(SimpleNamespace(work=t, log=QUIET), p, art)
            finally:
                finishing.finish = real
            ok('deep sky: the finishing step asks the drawing in projects with plates, old and new alike, for nebulae only, and only when a Ha slider is moved', [x is not None for x in seen] == [True, True, False, False, False, False], [x is not None for x in seen])
            v = preview.FinishPreview(art['linear'], art['starless'], width=750)
            q = {**presets.FINISH['clean'], 'ha_gain': .5, 'plates': True}
            y = v.render(q)[0]
            full = cv2.resize(finishing.finish(a, a, {**q, 'ha_known': seen[0]}, log=QUIET)[0].astype(np.float32), (750, 500), interpolation=cv2.INTER_AREA)
            ok('deep sky: the preview shows what the full render gives', v.ha_known is not None and np.abs(y - full).mean() < .01, f'{np.abs(y - full).mean():.4f}')
    finally:
        hy.guide = ask
    return res


def _keys():
    """a project made while hydrogen went by a map ('plates': True): finishing runs again where that shows, nothing else does"""
    import hashlib
    import json
    import tempfile
    from astrostudio import stages
    from astrostudio.project import Project

    def plain(pl):
        prev, out = '', []
        for s in pl:
            prev = hashlib.sha1(json.dumps([prev, s['stage'], s['params'], stages.REGISTRY[s['stage']].version], sort_keys=True).encode()).hexdigest()[:12]
            out.append(prev)
        return out
    milky = lambda plates, **p: [{'stage': 'mw_split', 'params': plates}, {'stage': 'mw_layers', 'params': p}, {'stage': 'export', 'params': {}}]  # noqa: E731
    deep = lambda plates, **p: [{'stage': 'load', 'params': {}}, {'stage': 'finish', 'params': {'preset': 'clean', **plates, **p}}, {'stage': 'export', 'params': {}}]  # noqa: E731
    old, new, bad = {'plates': True}, {'plates': 2}, []
    with tempfile.TemporaryDirectory() as t:
        for i, (pl, again) in enumerate((
                (milky(old), 3), (milky(old, mw=.5, ha_span=.5), 3), (milky(old, ha_gain=.3), 1), (milky(old, ha_hue=-.2), 1), (milky(new, ha_gain=.3), 3), (milky({}, ha_gain=.3), 3),
                (deep(old), 3), (deep(old, ha_gain=.3), 1), (deep(old, ha_gain=.3, ha_local=True), 3), (deep(new, ha_gain=.3), 3), (deep({}, ha_gain=.3), 3))):
            same = [a == b for a, b in zip(Project.create(Path(t) / str(i), 'x', pl).keys(), plain(pl))]
            if same != [k < again for k in range(3)]:
                bad.append((pl, same))
    return [('older projects: only finishing runs again, and only where the hydrogen shows', not bad, bad or '')]


if __name__ == '__main__':
    bad = 0
    for name, good, info in run():
        print('ok  ' if good else 'FAIL', name, info)
        bad += not good
    sys.exit(bool(bad))
