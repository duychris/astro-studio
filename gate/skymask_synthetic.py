"""Sky and land told apart by the stars that went by ('by_stars', skymask.py): a beam comes in from the top of the frame, where one
line from left to right cannot tell. Made-up frames of trails_synthetic, no photos needed."""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import trails_synthetic as T  # noqa: E402
from astrostudio import landai, nightscape, presets, preview, skymask, stages_timelapse, stages_trails, timelapse  # noqa: E402


def beams():
    m = np.zeros((T.H, T.W), np.uint8)
    for x0, y0, x1, y1 in ((700, 120, 960, 30), (740, 220, 960, 140), (790, 310, 960, 250)):
        cv2.line(m, (x0, y0), (x1 + 40, y1 - 14), 1, 26)
    return m > 0


def _err(m, land):
    """-> % of the sky lost, % of the land missed"""
    return 100 * float(np.mean(m[~land] < .5)), 100 * float(np.mean(m[land] > .5))


def run(check, tmp):
    tmp = Path(tmp)
    frames, t = T.scene()
    front = beams()
    land = t['land'] | front
    rng = np.random.default_rng(5)
    shut = [np.where(front[..., None], np.float32([24, 40, 28]) + rng.normal(0, 25, f.shape).astype(np.float32), f) for f in frames]
    decode = stages_timelapse._decode
    real, landai.models = landai.models, lambda: []          # the same with and without a model on this computer
    try:
        (tmp / 'a').mkdir()
        old = nightscape.load_mask(T.stack(tmp / 'a', shut)[0]['sky_mask'])
        out, log = T.stack(tmp / 'a', shut, by_stars=True)
        new = nightscape.load_mask(out['sky_mask'])
        a, b = _err(old, land), _err(new, land)
        check('sky by stars: a beam from the top is land, the sky under it stays sky', b[0] < 2 and b[1] < 4 and sum(a) > 3 * sum(b),
              f'sky lost {b[0]:.1f} %, land missed {b[1]:.1f} %; one line: {a[0]:.1f}, {a[1]:.1f}')
        plain = nightscape.load_mask(T.stack(tmp / 'a', frames, by_stars=True)[0]['sky_mask'])
        c = _err(plain, t['land'])
        check('sky by stars: without a beam the line is where the land begins', max(c) < 2, f'{c[0]:.1f}, {c[1]:.1f} %')
        # a camera held upright: the frames lie on their side
        for step, orient, k in (('star_trails', 8, 1), ('timelapse_prep', 8, 1), ('timelapse_prep', 1, 0)):
            lying = [np.ascontiguousarray(np.rot90(f, -k)) for f in shut]
            stages_timelapse._decode = lambda _c, fs, _b, _s, a=lying: (a[int(Path(f).stem[4:])].copy() for f in fs)
            q = T.stack(tmp / 'a', lying, orient=orient, step=step, by_stars=True, **({'upright': True} if step == 'star_trails' else {}))[0]
            m = nightscape.load_mask(q['sky_mask'])
            e = _err(m, land) if m.shape == land.shape else (100, 100)
            check(f'sky by stars: {step}, EXIF {orient}', e[0] < 2 and e[1] < 4, f'sky lost {e[0]:.1f} %, land missed {e[1]:.1f} %')
        # frames without a single star: the old way answers, nothing stops
        flat = [np.maximum(t['base'] + rng.normal(0, 20, t['base'].shape), 0).astype(np.float32) for _ in range(6)]
        m = nightscape.load_mask(T.stack(tmp / 'a', flat, by_stars=True)[0]['sky_mask'])
        check('sky by stars: no star, no stop', m.shape == land.shape)

        # with a model: it knows the land, not the beam, also where the land is as bright as the sky
        P = skymask.Passing()
        lit = [np.where(t['land'][..., None], f + np.float32([250, 420, 300]), f) for f in shut]
        for f in lit:
            P.add(f)
        mean, star = P.maps()
        g = _err(skymask.find(mean, star, ground=(~t['land']).astype(np.float32)), land)
        check('sky by stars: model and stars together', g[0] < 1.5 and g[1] < 1.5, f'sky lost {g[0]:.1f} %, land missed {g[1]:.1f} %')

        # a bare tree: the model takes its whole crown for land; star trails run on behind it, a beam still hides them
        tree = np.zeros((T.H, T.W), np.uint8)
        for x0, y0, x1, y1, wide in ((420, 480, 430, 300, 5), (430, 300, 380, 200, 3), (430, 300, 500, 180, 3), (400, 240, 330, 190, 2), (470, 230, 560, 200, 2)):
            cv2.line(tree, (x0, y0), (x1, y1), 1, wide)
        crown = cv2.morphologyEx(tree, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (121, 121))) > 0
        P = skymask.Passing()
        for f in shut:
            P.add(np.where((tree > 0)[..., None] & ~t['land'][..., None], np.float32(60) + rng.normal(0, 25, f.shape).astype(np.float32), f))
        mean, star = P.maps()
        model = (~(t['land'] | crown)).astype(np.float32)
        a, b = (skymask.find(mean, star, ground=model, through=k) for k in (False, True))
        in_crown = crown & (np.arange(T.H)[:, None] < 330) & ~cv2.dilate(front.astype(np.uint8), np.ones((9, 9))).astype(bool)
        check('sky by stars: trails go on behind a bare tree', a[in_crown].mean() < .1 and b[in_crown].mean() > .9, f'{a[in_crown].mean():.2f} -> {b[in_crown].mean():.2f} sky in the crown')
        check('sky by stars: a beam and the ground stay land behind it', b[front & ~crown].mean() < .1 and b[t['land']].mean() < .02, f'{b[front & ~crown].mean():.2f}, {b[t["land"]].mean():.3f}')

        class There:
            sell, item = True, type('I', (), {'installed': True, 'path': 'x'})
        said, find = [], landai.find_sky
        landai.models = lambda: [There]

        def broken(*_):
            raise MemoryError
        landai.find_sky = broken
        try:
            m = skymask.sky(P, np.mean(lit, 0), said.append)
        finally:
            landai.find_sky, landai.models = find, lambda: []
        check('sky by stars: a model that fails does not stop the run', m is not None and any('AI không chạy' in s for s in said))

        # what the user paints over it
        root = tmp / 'proj'
        d = root / 'cache' / '00_star_trails'
        d.mkdir(parents=True)
        for f in Path(out['sky_mask']).parent.iterdir():
            (d / f.name).write_bytes(f.read_bytes())
        paths = [d / Path(out[k]).name for k in stages_trails.LAYERS]
        mask = nightscape.load_mask(paths[-1])
        small = cv2.resize(mask, (480, 320), interpolation=cv2.INTER_AREA)
        cv2.imencode('.png', np.uint8(small * 255 + .5))[1].tofile(str(root / 'sky_same.png'))
        small[40:80, 40:120] = 0
        cv2.imencode('.png', np.uint8(small * 255 + .5))[1].tofile(str(root / 'sky_more.png'))
        same, more = (skymask.corrected(paths[-1], n) for n in ('sky_same.png', 'sky_more.png'))
        far = np.ones(mask.shape, bool)
        far[70:170, 70:250] = False
        check('land by hand: nothing painted, nothing changes', np.array_equal(skymask.corrected(paths[-1]), mask) and np.array_equal(same, mask))
        check('land by hand: only what was painted changes', more[90:150, 90:230].max() < .01 and np.array_equal(more[far], mask[far]))
        pv = preview.TrailsPreview(*paths, width=480)
        y0 = pv.render({'ground_ev': 1.0})[0]
        y1 = pv.render({'ground_ev': 1.0, 'land': 'sky_more.png'})[0]
        y2 = pv.render({'ground_ev': 1.0, 'land': ''})[0]
        check('land by hand: the preview follows, and goes back', y1[50:70, 50:110].mean() > 1.1 * y0[50:70, 50:110].mean() and np.array_equal(y0, y2))
    finally:
        landai.models, stages_timelapse._decode = real, decode
    p = [presets.template(k, lights=['a.NEF'])[0]['params'].get('by_stars') for k in ('trails', 'timelapse')]
    check('sky by stars: new projects have it', p == [True, True] and timelapse.DEFAULTS['land'] == '')
