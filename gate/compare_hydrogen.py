"""Real pictures: how much hydrogen the app finds with no map, with the H-alpha plate of skyplates.bin and with our own drawing
(astrostudio/hydrogen.py). Reads finished projects, writes nothing into them.
python -s gate/compare_hydrogen.py <folder for the pictures> <project folder or solved pair> ...
A pair is 'linear.fits|starless.fits': the linear one solved. Not part of the gate: the pictures lie on the owner's machine only.

  none   the plate says nothing      old   the plate of skyplates.bin ('plates': True)      new   hydrogen.guide(), as projects with 'plates': 2
kept: how much of the light 'old' finds is found too; more: light 'old' does not have, against the same sum. 'old' is not the truth:
in a bright Milky Way it takes starlight behind dust for hydrogen. 'in place' and 'moved': which clouds find() sees, and how many it
sees when the drawing is pushed 7 and 13 degrees along the Milky Way, where there is nothing of the kind."""
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from astrostudio import components, hydrogen, mwlayers, skyplates as sp  # noqa: E402
from astrostudio.imageio import load_fits_rgb  # noqa: E402

PLATE, GUIDE = sp.plate, sp.guide
WAYS = ('none', 'old', 'new')
MOVES = (7, -7, 13)
QUIET = lambda *_: None  # noqa: E731


def use(way):
    other = {'none': lambda gal: np.full(gal.shape[:-1], hydrogen.NONE, np.float32)}.get(way)
    sp.plate = PLATE if other is None else lambda k, gal: other(gal) if k == sp.HYDROGEN else PLATE(k, gal)
    told = {}

    def guide(*a):
        g = check(*a) if way == 'new' else GUIDE(*a)
        told['trust'] = 0. if g is None else g['trust']
        return g
    sp.guide = guide
    return told


def check(*a):
    was, sp.guide = sp.guide, GUIDE                                               # hydrogen.guide() asks it
    g, tried, false = hydrogen.guide(*a), [], []
    sp.guide = was
    for d in MOVES:
        x = hydrogen.find(*a, log=tried.append, drawing=hydrogen.moved(d))
        false += [n for n, v in (x or {}).get('seen', {}).items() if v >= .3]
    seen = {} if g is None else g['seen']
    print('  in place:', ', '.join(f'{n} {v:.2f}' for n, v in seen.items() if v >= .3) or 'none', '| moved:', len(false), 'of', len(tried), *false)
    return g


def art_of(folder):
    st, art = json.loads((folder / 'project.json').read_text(encoding='utf-8'))['state'], {}
    for k in sorted(st):
        art.update(st[k].get('art') or {})
    return art


def milky_way(art):
    """-> (picture to look at, {way: (light of hydrogen, trust)}, 0-1 sky)"""
    sol = json.loads(Path(art['sky_info']).read_text(encoding='utf-8'))
    a, sl = load_fits_rgb(art['linear']), load_fits_rgb(art['starless'])
    mask = cv2.imread(art['sky_mask'], cv2.IMREAD_UNCHANGED)
    mask = (mask if mask.ndim == 2 else mask[..., 0]).astype(np.float32) / np.iinfo(mask.dtype).max
    W = mwlayers.WORK
    small = lambda x: mwlayers._fit(x, W, int(round(W * a.shape[0] / a.shape[1])))  # noqa: E731
    a, sl, mask = small(a), small(sl), small(mask)
    use('none')
    asked, plain = [], sp.guide
    sp.guide = lambda *q: asked.append(q)                                         # all but the hydrogen is the same for every way: made once
    c = mwlayers.prepare(a, sl, mask, sol['sol'], own=True, plates=True, through=bool(sol.get('see_through')))
    sp.guide = plain
    S, s0, first, out = c['S'], c['s0'], c['ha'], {}
    big = lambda x: cv2.resize(x, S.shape[::-1], interpolation=cv2.INTER_LINEAR)  # noqa: E731
    land = (S < .5).astype(np.uint8)
    if c['through']:
        land = cv2.morphologyEx(land, cv2.MORPH_OPEN, np.ones((max(3, int(40 * c['u'])),) * 2, np.uint8))
    low = mwlayers._sm(cv2.distanceTransform(1 - land, cv2.DIST_L2, 5) / S.shape[0], .02, .10) if land.any() else 1
    for way in WAYS:
        told = use(way)
        k = sp.guide(*asked[0])
        ha = first
        if k is not None:                                                         # as mwlayers.prepare lays it in
            less = .01 * s0
            ha = np.maximum(big(k['ha']) * mwlayers._sm(S, .9, .99) + less * mwlayers._sm(big(k['sure']), 0, .5), (first + less * (first > 0)) * big(k['stays']))
            ha = np.maximum(np.where(ha > first, ha * low, ha) - less, 0)
        out[way] = ha / s0, told['trust']
    return c['sl'] / c['s0'], out, c['S']


def deep_sky(linear, starless, head):
    from astropy.io import fits
    full, sl = load_fits_rgb(linear), load_fits_rgb(starless)
    q = max(1, max(sl.shape) // 2000)
    small = lambda x: cv2.resize(x, (x.shape[1] // q, x.shape[0] // q), interpolation=cv2.INTER_AREA)  # noqa: E731
    full, sl = small(full), small(sl)
    ref, h = components.reference(full, sl, QUIET), fits.getheader(head)
    out = {}
    for way in WAYS:
        told = use(way)
        known = sp.guide(sl, lambda w, y: sp.of_header(h, w, y))
        out[way] = components.split(sl, ref, scale=1 / q, known=known)[0] / (ref['noise'][0] * 10), told['trust']
    x = np.maximum(sl - np.float32(ref['b']), 0)
    return x / max(float(np.percentile(x, 99)), 1e-6) * 3 + .4, out, np.ones(sl.shape[:2], np.float32)


def look(x, ha=None):
    v = np.clip(1 - np.exp(-.55 * x), 0, 1) ** .8
    if ha is not None:
        k = np.clip(ha / .12, 0, 1)[..., None]
        v = v.mean(2, keepdims=True) * .55 * (1 - k) + k * np.float32([1, .16, .12])
    return (np.clip(v, 0, 1)[..., ::-1] * 255).astype(np.uint8)


def main(to, names):
    to = Path(to)
    to.mkdir(parents=True, exist_ok=True)
    for name in names:
        t = time.time()
        if '|' in name:
            linear, starless, *head = name.split('|')
            label, got = Path(linear).stem, deep_sky(linear, starless, (head or [linear])[0])
        else:
            label, art = Path(name).name, art_of(Path(name))
            got = milky_way(art) if 'sky_info' in art else deep_sky(art['linear'], art['starless'], art['linear'])
        x, out, S = got
        old = out['old'][0]
        total = float(old.sum()) + 1e-9
        print(f'## {label}  {x.shape[1]}x{x.shape[0]}')
        for way in WAYS:
            ha, trust = out[way]
            print(f"  {way:6s} trust {trust:4.2f}  covers {100 * float((ha > .06).sum()) / max(float((S > .99).sum()), 1):6.3f} % of the sky  "
                  f"kept {100 * float(np.minimum(ha, old).sum()) / total:4.0f} %  more {100 * float(np.maximum(ha - old, 0).sum()) / total:4.0f} %")
        np.savez_compressed(to / f'{label}.npz', x=x.astype(np.float16), S=S.astype(np.float16), **{w: out[w][0].astype(np.float16) for w in WAYS})
        tiles = [look(x)] + [look(x, out[w][0]) for w in WAYS]
        for im, text in zip(tiles, ('picture', 'no map', 'old map', 'new')):
            cv2.putText(im, text, (24, 60), cv2.FONT_HERSHEY_SIMPLEX, 1.6, (255, 255, 255), 3, cv2.LINE_AA)
        sheet = np.vstack([np.hstack(tiles[:2]), np.hstack(tiles[2:])])
        k = 2400 / max(sheet.shape)
        cv2.imwrite(str(to / f'{label}.jpg'), cv2.resize(sheet, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 90])
        print(f'  {time.time() - t:.0f} s', flush=True)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
