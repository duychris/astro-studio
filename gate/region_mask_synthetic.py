"""The Milky Way region as the picture shows it (skyplates.light_of_band), and what a user paints on a region (mwlayers.painted): a made-up
night over the real sky maps, with a dark lane the maps do not have, a town and a hill. No data files needed.
python -s gate/region_mask_synthetic.py"""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
from astrostudio import mwlayers as M, skyplates as sp  # noqa: E402
from plates_synthetic import camera  # noqa: E402

W, H = 960, 640


def run(ok):
    sol = camera(266.4, -28.9, 70, W, H)
    g = sp.of_solution(sol, W, H)
    rng = np.random.default_rng(8)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    light, S = sp.plate(sp.LIGHT, g), np.ones((H, W), np.float32)
    told = sp.band(g, S)
    y0, x0 = (int(v) for v in np.argwhere(cv2.erode((told > .97).astype(np.uint8), np.ones((103, 103), np.uint8), borderValue=0))[0])
    lane = np.exp(-(((xx - x0) / 17) ** 2 + ((yy - y0) / 38) ** 2))                    # a dark lane the plate does not have
    lone = np.exp(-(np.hypot(xx - W + 128, yy - 96) / 22) ** 2)                         # and a cloud it does not have either: the app leaves it out, the user puts it in
    town = .02 * np.exp(-np.hypot(xx, yy - H) / (.35 * W))
    hill = yy > H - 58 + 19 * np.sin(xx / 96)
    shape = lambda band: np.where(hill, .0008, .012 + town + .012 * band * light / .3 + .004 * lone)  # noqa: E731
    lin = lambda band: (shape(band)[..., None] * np.float32([1, 1, .9]) + rng.normal(0, .0004, (H, W, 3)) + M.PEDESTAL).astype(np.float32)  # noqa: E731
    sl = lin(1 - .75 * lane)
    dots = np.zeros((H, W), np.float32)
    at = (rng.random((3000, 2)) * [W, H]).astype(int)
    dots[at[:, 1], at[:, 0]] = rng.uniform(.05, .5, len(at))
    rgb = (sl + np.where(hill, 0, cv2.GaussianBlur(dots, (0, 0), 1.))[..., None]).astype(np.float32)
    m = (~hill).astype(np.float32)
    how = {'own': True, 'through': True, 'plates': True, 'work': W}
    c = M.prepare(rgb, sl, m, sol, **how, seen=True)
    ok('closer band: the picture shows what the plate has', c['lit'] is not None)
    if c['lit'] is None:
        return
    was, now = c['band'], M.masked(c, {'mw_seen': 1})['band']
    core = (told > .97) & (lane < .01) & ~hill & (yy < H - 102) & (light > np.percentile(light[told > .97], 60))
    off = (told < .01) & ~hill
    ok('closer band: a dark lane only the picture shows is left out, the star clouds are in', now[y0, x0] < .55 * now[core].mean() and now[core].mean() > .85 and was[y0, x0] > .9,
       f'lane {now[y0, x0]:.2f}, was {was[y0, x0]:.2f}; clouds {now[core].mean():.2f}')
    ok('closer band: the town and the land are not in it', now[off & (town > .008)].mean() < .05 and now[hill].max() < .01, f'{now[off & (town > .008)].mean():.3f} {now[hill].max():.3f}')
    ok('closer band: light far from the Milky Way is not taken for it', now[96, W - 128] < .05, f'{now[96, W - 128]:.3f}')
    ok('closer band: no wide stripe beside it', now[off].mean() < .6 * was[off].mean(), f'{was[off].mean():.3f} -> {now[off].mean():.3f}')
    slope = float(np.percentile(np.hypot(*np.gradient(cv2.GaussianBlur(now, (0, 0), 2)))[cv2.erode((~hill).astype(np.uint8), np.ones((53, 53), np.uint8)) > 0], 99.9)) * W
    ok('closer band: it fades, no hard edge', slope < 60, f'from 1 to 0 over {100 / slope:.1f} % of the width')
    none = M.prepare(*(lin(np.zeros((H, W))),) * 2, m, sol, **how, seen=True)
    ok('closer band: haze that hides it: as before', none['lit'] is None and M.masked(none, {'mw_seen': 1})['band'] is not None and np.array_equal(M.masked(none, {'mw_seen': 1})['band'], none['band']))
    plain, S1 = M.prepare(rgb, sl, m, sol, **how), {'unit': 4., 'mw': .6, 'mw_sat': .4, 'bg_sat': -.4, 'own_band': True}
    ok('closer band: a project that did not ask for it keeps its picture to the bit', M.masked(c, {}) is c and np.array_equal(M.develop(c, S1), M.develop(plain, S1)))
    ok('closer band: with every slider at rest the picture is the same', np.array_equal(M.develop(c, {'unit': 4., 'mw_seen': 1}), M.develop(plain, {'unit': 4.})))

    u, e = c['u'], np.full((H, W), 128, np.uint8)
    keep, put = M.painted(e, (W, H), u)
    ok('painted: nothing painted, nothing changed', keep.min() > .999 and put.max() < 1e-6)
    r = 26
    cv2.circle(e, (x0, y0 + 96), r, 0, -1)
    cv2.circle(e, (W - 128, 96), r, 255, -1)
    q = M.masked(c, {'mw_seen': 1, 'mask_mw': 'x', 'masks': {'mw': e}})
    b = q['band']
    ring = lambda x, y, k: (np.abs(np.hypot(xx - x, yy - y) - k) < 2)  # noqa: E731
    ok('painted: what is wiped is out to its rim, what is put in is in', b[np.hypot(xx - x0, yy - y0 - 96) < .8 * r].max() < .05 and b[np.hypot(xx - W + 128, yy - 96) < .8 * r].min() > .95)
    fade = [float(b[ring(W - 128, 96, k * r)].mean()) for k in (1, 1.6, 2.2, 3.2)]
    ok('painted: the edge fades outside the paint, evenly', all(p > s + .1 for p, s in zip(fade, fade[1:3])) and fade[0] > .8 and fade[3] < .05, np.round(fade, 2).tolist())
    far = np.minimum(np.hypot(xx - x0, yy - y0 - 96), np.hypot(xx - W + 128, yy - 96)) > 4 * r
    ok('painted: elsewhere the region is as it was', np.abs(b - now)[far].max() < .01, f'{np.abs(b - now)[far].max():.4f}')
    wide = lambda n: float(M.painted(cv2.circle(np.full((H, W), 128, np.uint8), (W // 2, H // 2), n, 255, -1), (W, H), u)[1].sum() ** .5 / n)  # noqa: E731
    ok('painted: a dab gets a narrow edge, a broad stroke a wide one', abs(wide(20) / wide(60) - 1) < .15, f'{wide(20):.2f} {wide(60):.2f}')
    p = {**S1, 'mw_seen': 1, 'mask_mw': 'x', 'mask_ha': 'y', 'ha_gain': .8, 'masks': {'mw': e, 'ha': e}}
    few = M.prepare(rgb, sl, m, sol, **{**how, 'work': 640}, seen=True)          # worked out small, as for a picture of 40 million points
    small, full = M.develop(few, p), cv2.resize(M.develop(few, p, (rgb, sl, m)), (few['W'], few['H']), interpolation=cv2.INTER_AREA)
    off = float(np.abs(full - small).mean())
    ok('painted: the full render shows what the preview shows', off < .006, f'{off:.4f}')
    d = np.abs(M.develop(few, {**p, 'mask_mw': '', 'mask_ha': ''}) - small).mean(2)
    k = few['W'] / W
    here, there = (float(d[int((y - 13) * k):int((y + 13) * k), int((x - 13) * k):int((x + 13) * k)].mean()) for x, y in ((x0, y0 + 96), (W - 128, 96)))
    ok('painted: and the picture follows the paint', min(here, there) > .008 > 20 * float(np.median(d)), f'{here:.3f} {there:.3f}, elsewhere {np.median(d):.5f}')
    y1, x1 = 96, W - 128
    ha = M.masked(c, p)
    ok('painted: hydrogen put in is the red light of the picture, none is made up', np.all(ha['ha'] <= np.maximum(c['ha'], c['ha_all']) + 1e-7) and M.region(ha, 'ha')[y1, x1] > .95 and ha['ha'][y0 + 96, x0] < 1e-4)
    said = []
    ok('painted: a lost file is said, the region of the app is used', M.load_masks('.', {'mask_mw': 'gone.png'}, said.append) is None and said)

    spans(ok, c, now, light, hill, S1, (rgb, sl, m), few)


def at_rest(c):
    """where the light let in by the slider is that of before"""
    return c['ha_more'] <= c['ha'] * 1.001


def spans(ok, c, now, light, hill, S1, full, few):
    """the strength of a mask ('mw_span', 'ha_span'): dust leaves first, objects last, and nothing jumps"""
    H, W, s0 = *now.shape, c['s0']
    yy, xx = np.mgrid[0:H, 0:W]
    blob = lambda x, y, r, v: v * np.exp(-(np.hypot(xx - x, yy - y) / r) ** 2)  # noqa: E731
    glow, cloud, core = (int(W * .3), int(H * .3)), (int(W * .5), int(H * .4)), (int(W * .7), int(H * .3))
    ha = (blob(*glow, 90, .03) + blob(*cloud, 50, .12) + blob(*core, 25, .9)) * s0 * ~hill
    unsure = ha + blob(int(W * .15), int(H * .5), 60, .05) * s0 * ~hill
    c = {**c, 'ha': ha.astype(np.float32), 'ha_all': unsure.astype(np.float32), 'ha_more': unsure.astype(np.float32)}
    c.pop('chosen', None)
    at = lambda q, p: float(q['ha'][p[1], p[0]] / c['ha'][p[1], p[0]])  # noqa: E731
    get = lambda **k: M.masked({**c}, {'mw_seen': 1, **k})  # noqa: E731
    ok('strength: at rest the regions are as they were, to the bit', np.array_equal(get(mw_span=0, ha_span=0)['band'], now) and np.array_equal(get(mw_span=0.)['ha'], c['ha']))
    ks = np.round(np.arange(-1, 1.01, .1), 2)
    A = [get(mw_span=k, ha_span=k) for k in ks]
    band, red = (np.float32([q['band'].mean() for q in A]), np.float32([M.region(q, 'ha').mean() for q in A]))
    for name, v, half in (('Milky Way', band, now.mean()), ('Ha', red, M.region(c, 'ha').mean())):
        d = np.diff(v)
        ok(f'strength, {name}: further right always holds more', d.min() > -1e-4 * half, ' '.join(f'{x:.2f}' for x in v / half))
        ok(f'strength, {name}: evenly, no step jumps', d.max() < .3 * (v[-1] - v[0]), f'largest of 20 steps {100 * d.max() / (v[-1] - v[0]):.0f} % of the way')
        ok(f'strength, {name}: every step shows, none is dead', d.min() > .008 * (v[-1] - v[0]), f'smallest {100 * d.min() / (v[-1] - v[0]):.1f} %')
        ok(f'strength, {name}: the far left leaves a little, the far right adds', 0 < v[0] < .35 * half and v[-1] > 1.1 * half, f'{v[0] / half:.2f} {v[-1] / half:.2f}')
    gone = [next((k for k in ks[::-1] if k <= 0 and at(get(ha_span=k), p) < .5), -2) for p in (glow, cloud, core)]
    ok('strength, Ha: the faint glow leaves first, then the cloud, the bright core stays', gone[0] > gone[1] > gone[2] == -2, ' '.join(f'{x:.1f}' for x in gone))
    bright, faint = now * (light > np.percentile(light[now > .5], 80)) * (now > .5) > 0, (now > .3) & (light < np.percentile(light[now > .3], 20))
    q = get(mw_span=-.5)['band'] / np.maximum(now, 1e-3)
    ok('strength, Milky Way: its faint parts leave before its bright clouds', q[faint].mean() < .6 * q[bright].mean(), f'{q[faint].mean():.2f} {q[bright].mean():.2f}')
    ok('strength: the land never comes in', max(max(q['band'][hill].max(), q['ha'][hill].max()) for q in A) < .02)
    few_ha, most_ha = M.develop(get(), {'unit': 4., 'mw_seen': 1, 'ha_gain': -1}), M.develop(get(), {'unit': 4., 'mw_seen': 1, 'ha_gain': -1, 'ha_span': 1})
    ok('strength, Ha: far right, no more red is taken away than there is', np.abs(few_ha - most_ha)[at_rest(c)].max() < .02, f'{np.abs(few_ha - most_ha)[at_rest(c)].max():.4f}')
    tiny = np.abs(get(mw_span=-.02)['band'] - now).max(), np.abs(get(mw_span=.02)['band'] - now).max()
    ok('strength: a touch of the slider is a touch, both ways', max(tiny) < .15, np.round(tiny, 3).tolist())
    ok('strength: with the other sliders at rest the picture is the same', np.array_equal(M.develop(c, {'unit': 4., 'mw_seen': 1}), M.develop(c, {'unit': 4., 'mw_seen': 1, 'mw_span': -.5, 'ha_span': .5})))
    for k in (-.6, .6):
        p = {**S1, 'mw_seen': 1, 'mw_span': k, 'ha_span': k, 'ha_gain': .5}
        big = cv2.resize(M.develop(few, p, full), (few['W'], few['H']), interpolation=cv2.INTER_AREA)
        off = float(np.abs(big - M.develop(few, p)).mean())
        ok(f'strength {k:+}: the full render shows what the preview shows', off < .006, f'{off:.4f}')


if __name__ == '__main__':
    bad = []
    run(lambda name, v, info='': (print('ok  ' if v else 'FAIL', name, info), v or bad.append(name)))
    sys.exit(bool(bad))
