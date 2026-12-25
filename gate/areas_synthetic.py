"""Single deep-sky objects with sliders of their own (astrostudio/areas.py): at 0 not a value changes, only the painted place moves,
the colour stays when it is made brighter, and the names lie where the sky says. A made-up picture; no project, no AI model."""
from pathlib import Path

import cv2
import numpy as np
from astropy.io import fits

from astrostudio import areas, camera, finishing

H, W = 400, 600


def run(check, d):
    root = Path(d)
    yy, xx = np.mgrid[:H, :W].astype(np.float32)
    blob = lambda x, y, s: np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * s * s))[..., None]
    rng = np.random.default_rng(3)
    neb = np.clip(.12 + .5 * blob(400, 200, 40) * np.float32([1, .45, .55]) + .4 * blob(120, 100, 25) + rng.normal(0, .003, (H, W, 3)), 0, 1).astype(np.float32)
    mask = np.uint8(np.hypot(xx - 400, yy - 200) < 80) * 255
    cv2.imencode('.png', mask)[1].tofile(str(root / 'area_a.png'))
    sky = (blob(400, 200, 40) + blob(120, 100, 25))[..., 0] < .02
    one = lambda **k: areas.apply(neb, areas.load(root, [{'name': 'a', 'file': 'area_a.png', **k}]), sky)
    check('object: no slider moved, nothing is loaded', areas.load(root, [{'name': 'a', 'file': 'area_a.png', 'soft': .8}]) is None)
    check('object: sliders at 0 change not one value', one(ev=0., sat=0., temp=0., detail=0., soft=.9) is neb)
    far = np.hypot(xx - 400, yy - 200) > 130
    core = np.hypot(xx - 400, yy - 200) < 30
    out = {k: one(**{k: v}) for k, v in (('ev', 1.), ('sat', .6), ('temp', .6), ('detail', .8))}
    check('object: the rest of the picture keeps every value', all(np.array_equal(o[far], neb[far]) for o in out.values()))
    check('object: every slider does something inside', all(abs(o[core] - neb[core]).max() > .004 for o in out.values()))
    over = lambda a: np.median(a[core], 0) - np.median(neb[sky], 0)
    a, b = over(neb), over(out['ev'])
    check('object: brighter by EV, colours in the same proportion', b.min() / a.min() > 1.2 and np.ptp(b / a) < .03 * (b / a).mean(), f'{b / a}')
    low = over(one(ev=-1.))
    check('object: -1 EV is half the light over the sky', np.allclose(low / a, .5, atol=.03), f'{low / a}')
    ring = sky & (np.hypot(xx - 400, yy - 200) < 60 + 80) & ~far
    check('object: the sky inside the edge stays', abs(np.median(out['ev'][ring]) - np.median(neb[ring])) < .004)
    check('object: colour sliders keep the brightness', all(abs(out[k][core].mean() - neb[core].mean()) < .006 for k in ('sat', 'temp')),
          [round(float(out[k][core].mean() - neb[core].mean()), 4) for k in ('sat', 'temp')])
    said = []
    check('object: a lost mask is said, the picture is still made', areas.load(root, [{'name': 'a', 'file': 'gone.png', 'ev': 1.}], said.append) is None and len(said) == 1)
    check('object: a path in a recipe cannot leave the project', areas.clean([{'file': '../../x/area_a.png', 'ev': 1}])[0]['file'] == 'area_a.png')
    check('object: older projects have none', finishing.DEFAULTS['areas'] is None)

    ra, dec, _ = camera.lookup('M31')
    head = fits.Header()
    for k, v in (('CTYPE1', 'RA---TAN'), ('CTYPE2', 'DEC--TAN'), ('CRPIX1', 200.5), ('CRPIX2', 300.5), ('CRVAL1', ra), ('CRVAL2', dec),
                 ('CD1_1', -.008), ('CD1_2', 0.), ('CD2_1', 0.), ('CD2_2', .008)):
        head[k] = v
    got = areas.objects(head, (H, W))
    m31 = next((o for o in got if o['name'] == 'M31'), None)
    check('names: M31 where the sky puts it, once', m31 is not None and abs(m31['x'] * W - 200.5) < 2 and abs(m31['y'] * H - 100) < 2
          and sum(o['name'] in ('M31', 'NGC224') for o in got) == 1, got[:3])
    check('names: none without a place in the sky', areas.objects(fits.Header(), (H, W)) == [])
    disc = lambda r: (.9, np.uint8(np.hypot(xx - 300, yy - 200) < r) * 255)
    check('names: the outline as large as the catalogue says is taken', areas.best_piece([disc(5), disc(60), disc(190)], .1, (H, W)) == 1)
    check('names: none near that size, none taken', areas.best_piece([disc(3), disc(250)], .1, (H, W)) is None)
