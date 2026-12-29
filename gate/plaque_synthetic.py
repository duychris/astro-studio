"""Names and the info bar on exported JPGs (skynames.py, plaque.py): python -s gate/plaque_synthetic.py [folder for pictures]
Places against astropy's own arithmetic, what stands behind the land, the facts of the files, and that nothing changes unless asked for."""
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cv2
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from astrostudio import plaque, skynames, stages, widesolve
from astrostudio.imageio import write_tif16
from astrostudio.skyplates import TO_GALACTIC


def run(check, show=None):
    root = Path(tempfile.mkdtemp())
    # ---- a plate solved deep sky picture, turned by 30 degrees, against all_world2pix
    W, H = 1500, 1000
    w = WCS(naxis=2)
    s, t = 2.2 / W, np.radians(30)
    w.wcs.crval, w.wcs.crpix, w.wcs.ctype = [10.9, 41.1], [W / 2 + 60, H / 2 - 25], ['RA---TAN', 'DEC--TAN']
    w.wcs.cd = np.array([[-s * np.cos(t), s * np.sin(t)], [s * np.sin(t), s * np.cos(t)]])
    h = w.to_header()
    h['STACKCNT'], h['EXPTIME'], h['FOCALLEN'], h['INSTRUME'], h['DATE-OBS'] = 120, 20., 250., 'Seestar S50', '2026-09-11T22:09:07'
    f = root / 'deep.fits'
    rng = np.random.default_rng(1)
    pic = np.clip(.12 + .02 * rng.standard_normal((H, W, 3)), 0, 1).astype(np.float32)
    fits.writeto(f, np.flipud(pic).transpose(2, 0, 1), h)
    art = {'linear': str(f), 'image': str(root / 'finish.tif'), 'meta': {}}
    write_tif16(art['image'], pic)
    p = skynames.of_art(art, W, H)
    got = {m.thing.id: m for m in skynames.marks(p)}

    def true(t):
        x, y = w.all_world2pix(t.ra, t.dec, 0)
        return (x + .5) / W, (H - .5 - y) / H

    off = max(np.hypot((m.x - true(m.thing)[0]) * W, (m.y - true(m.thing)[1]) * H) for m in got.values())
    check('M 31, M 32 and M 110 stand where the plate solution has them', {'M 31', 'M 32', 'M 110'} <= set(got) and off < 1, f'at most {off:.2f} points off, of {W}')
    check('a ring is as wide as the catalogue says', abs(got['M 110'].r * W * s * 60 * 2 / (got['M 110'].thing.size * 60) - 1) < .01)
    check('the title', skynames.subject(p) == 'M 31 Thiên hà Tiên Nữ' and skynames.subject(p, 'en') == 'M 31 Andromeda Galaxy')
    crop = (.3, .2, .9, .95)
    c = {m.thing.id: m for m in skynames.marks(skynames.of_art(art, W, H, crop))}
    m, n = got['M 31'], c['M 31']
    check('a cropped picture', abs(crop[0] + n.x * .6 - m.x) < 1e-6 and abs(crop[1] + n.y * .75 - m.y) < 1e-6 and abs(n.r * .6 - m.r) < 1e-6 and len(c) <= len(got))

    # ---- a wide picture with a bent lens, the core of the Milky Way above a dark land
    w1, h1, foc = 1200, 800, 700.
    z = np.array([np.cos(np.radians(-28.9)) * np.cos(np.radians(266.4)), np.cos(np.radians(-28.9)) * np.sin(np.radians(266.4)), np.sin(np.radians(-28.9))])
    x = np.cross([0, 0, 1], z)
    x /= np.linalg.norm(x)
    sol = {'R': np.stack([x, np.cross(z, x), z], 1).tolist(), 'f': foc, 'k1': -.04, 'k2': .01, 'parity': 1, 'w': w1, 'h': h1}
    mask = np.ones((h1, w1), np.float32)
    mask[560:] = 0
    cv2.imwrite(str(root / 'mask.png'), (mask * 65535).astype(np.uint16))
    (root / 'sky.json').write_text(json.dumps({'sol': sol}))
    wide = {'sky_info': str(root / 'sky.json'), 'sky_mask': str(root / 'mask.png'), 'linear': str(f)}
    q = skynames.of_art(wide, w1, h1)
    al, off = skynames.marks(q), 0
    for m in al:                                                     # the way back: the point the app gives points at the object
        v = widesolve.pix2vec(np.array([[m.x * w1, m.y * h1]]), w1, h1, foc, -.04, .01, 1) @ np.array(sol['R']).T
        a, d = np.radians(m.thing.ra), np.radians(m.thing.dec)
        off = max(off, float(np.degrees(np.arccos(np.clip(v[0] @ [np.cos(d) * np.cos(a), np.cos(d) * np.sin(a), np.sin(d)] / np.linalg.norm(v[0]), -1, 1)))) * foc / 57.3)
    check('names in a wide picture with a bent lens', len(al) >= 5 and off < 2, f'{len(al)} names, at most {off:.2f} points off, of {w1}')
    check('nothing behind the land is named', all(m.y * h1 < 563 for m in al))
    check('the core of the Milky Way', skynames.subject(q) == 'Lõi Ngân Hà')
    check('trails and a picture that was not located have no names', skynames.of_art({'trail': 'x', 'linear': str(f)}, W, H) is None and skynames.of_art({}, W, H) is None)
    g = (np.stack(np.broadcast_arrays(np.zeros((2, 2)), 1., 0.), 2) @ TO_GALACTIC.T)
    check('a panorama says nothing beyond its edge', skynames.Place(np.zeros((40, 60, 3))).at(.5, .5) is None and g.shape == (2, 2, 3))

    # ---- the facts
    data = {'pipeline': [{'stage': 'load', 'params': {'linear': str(f)}}, {'stage': 'export', 'params': {}}], 'state': {}}
    k = plaque.facts(data, art)
    check('facts of a FITS', plaque.numbers(k) == '250mm   120 × 20s' and k['camera'] == 'Seestar S50' and plaque.day(k['date']) == '11/9/2026', plaque.numbers(k))
    check('short exposures, aperture, ISO', plaque.numbers({'focal': 14, 'fnumber': 2.8, 'exposure': .005, 'iso': 3200}) == '14mm   f/2.8   1/200s   ISO 3200')
    check('the camera is not named twice', plaque.tidy('NIKON CORPORATION NIKON Z 6') == 'NIKON Z 6' and plaque.tidy('Canon EOS R') == 'Canon EOS R')

    # ---- the bar itself
    im = (pic * 255).round().astype(np.uint8)
    for kind in ('none', 'light', 'dark', 'frame'):
        for lang in ('vi', 'en'):
            a = plaque.of_project({'kind': kind, 'names': False, 'lang': lang, 'site': 'Tà Xùa', 'by': 'Ẩn danh'}, data, art, W, H).dress(im)
            rim = round((W * H) ** .5 * .04) if kind == 'frame' else 0
            check(f'{kind} {lang}: the picture itself is not touched', np.array_equal(a[rim:rim + H, rim:rim + W], im), a.shape)
            if kind != 'none':
                below = a[rim + H:].astype(int)
                check(f'{kind} {lang}: something is written, none of it cut off', np.ptp(below) > 150 and all(np.ptp(e) < 3 for e in (below[:3], below[-3:], below[:, :3], below[:, -3:])))
            if show and lang == 'vi':
                b = plaque.of_project({'kind': kind, 'names': True, 'site': 'Tà Xùa', 'by': 'Ẩn danh'}, data, art, W, H).dress(im)
                cv2.imwrite(str(show / f'plaque_{kind}.png'), b[..., ::-1])
    gold = lambda a: int((np.ptp(a[H:].astype(int), axis=2) > 60).sum())  # noqa: E731    only a logo has colour below the picture
    seen = {(k, l): gold(plaque.of_project({'kind': k, 'logo': l}, data, art, W, H).dress(im)) for k in ('light', 'dark') for l in ('app', 'none')}
    check("the app's own logo is on the bar, and none when none is asked for", min(seen['light', 'app'], seen['dark', 'app']) > 500 and not seen['light', 'none'] and not seen['dark', 'none'], seen)
    for shape in ((400, 3000), (3000, 500), (64, 64)):
        a = np.full((*shape, 3), 40, np.uint8)
        for kind in ('light', 'frame'):
            b = plaque.Plaque({'kind': kind, 'by': 'Một cái tên khá là dài để thử'}, k, 'Chòm sao Tam Giác Phương Nam rất dài').dress(a)
            check(f'{shape} {kind}', b.shape[0] > shape[0] and np.ptp(b[-round(b.shape[0] - shape[0]) // 2 * 2:].astype(int)) > 60, b.shape)

    # ---- the export: as before without it, only the JPGs with it
    (root / 'project.json').write_text(json.dumps(data))
    made = {}
    for name, more in (('plain', {}), ('off', {'plaque': {'kind': 'none', 'names': False}}), ('bar', {'plaque': {'kind': 'light', 'names': True}}), ('small', {'plaque': {'kind': 'light'}, 'web_size': 900})):
        (root / name).mkdir()
        ctx = stages.Context(root=root, work=root / name, tools={}, log=lambda *_: None)
        out = stages.st_export(ctx, {'name': name, 'dir': str(root / name), **more}, art)['outputs']
        made[name] = {('tif' if o.endswith('.tif') else 'web' if 'preview' in o else 'jpg'): Path(o).read_bytes() for o in out}
    size = {n: {k: cv2.imdecode(np.frombuffer(v, np.uint8), 1).shape for k, v in m.items() if k != 'tif'} for n, m in made.items()}
    check('switched off, every file is the same byte by byte', made['plain'] == made['off'])
    check('the TIF never changes', made['plain']['tif'] == made['bar']['tif'])
    check('the JPGs have the bar', size['bar']['jpg'][0] > H and size['bar']['jpg'][1] == W and size['bar']['web'][1] == 1600, size['bar'])
    check('the web size still is the longest side, bar and all', max(size['small']['web']) == 900, size['small']['web'])


if __name__ == '__main__':
    bad = []

    def told(name, ok, info=''):
        print('PASS ' if ok else 'FAIL ', name, info)
        if not ok:
            bad.append(name)
    run(told, Path(sys.argv[1]) if len(sys.argv) > 1 else None)
    print(f'{len(bad)} failed' if bad else 'all good')
    sys.exit(bool(bad))
