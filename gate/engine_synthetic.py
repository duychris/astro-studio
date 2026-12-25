"""The app's own engine on made-up frames and skies: reading and developing RAW, darks and flats, laying frames on each other, the exact
position in the sky with a bent lens, the balance from the spectra of stars, the plane under a deep-sky picture."""
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from astrostudio import background, blindsolve, debayer, frames, healpix, platesolve, raw, sensor, spcc, stages, tools  # noqa: E402

QUIET = lambda *_: None  # noqa: E731


def no_stars_needed():
    """frames are taken as they lie: for made-up frames without stars. -> function that takes this back"""
    keep = frames.measure, frames.align
    frames.measure = lambda files, hide=None, tell=None: [{'xy': np.zeros((9, 3)), 'fwhm': 2., 'round': .9, 'shape': (1, 1)} for _ in files]
    frames.align = lambda ms, ref=None: {'ref': ref or 0, 'maps': [np.eye(3)] * len(ms), 'fwhm': [2.] * len(ms), 'wfwhm': [2.] * len(ms),
                                         'round': [.9] * len(ms)}

    def back():
        frames.measure, frames.align = keep
    return back


def field(h, w, xy, light, fw=2.6, sky=0.):
    a = np.full((h, w), sky, np.float32)
    s = fw / 2.3548
    y, x = np.mgrid[-8:9, -8:9]
    for (u, v), f in zip(xy, light):
        i, j = int(round(u)), int(round(v))
        if 9 < i < w - 9 and 9 < j < h - 9:
            a[j - 8:j + 9, i - 8:i + 9] += f * np.exp(-((x + i - u) ** 2 + (y + j - v) ** 2) / (2 * s * s))
    return a


def _raw(check):
    lib = raw.library()
    check('engine: LibRaw is there', bool(lib))
    try:
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / 'x.nef'
            f.write_bytes(b'nothing' * 50)
            raw.read(f)
        ok = False
    except ValueError:
        ok = True
    check('engine: a broken RAW file is an error in words', ok)
    rng = np.random.default_rng(1)
    h, w = 240, 300
    true = np.stack([field(h, w, np.c_[rng.uniform(10, w - 10, 60), rng.uniform(10, h - 10, 60)], rng.uniform(500, 9000, 60), 3., 1500.)] * 3)
    true *= np.float32([.6, 1, .8])[:, None, None]
    for name, at in (('Bayer', np.array([[0, 1], [1, 2]])),
                     ('X-Trans', np.array([[1, 2, 1, 1, 0, 1], [0, 1, 0, 2, 1, 2], [1, 2, 1, 1, 0, 1], [1, 0, 1, 1, 2, 1], [2, 1, 2, 0, 1, 0], [1, 0, 1, 1, 2, 1]]))):
        n = len(at)
        full = np.tile(at, (h // n + 1, w // n + 1))[:h, :w]
        a = np.take_along_axis(true, full[None], 0)[0]
        got = debayer.debayer(np.rint(a).astype(np.uint16), at)
        e = np.abs(got - true)[:, 8:-8, 8:-8]
        check(f'engine: {name}: the missing colours', e.mean() < 40 and np.percentile(e, 99) < 700, f'mean {e.mean():.1f}, 99 % {np.percentile(e, 99):.0f}')
        flat = debayer.debayer(np.rint(np.take_along_axis(np.float32([900, 1500, 1200])[:, None, None] * np.ones((3, h, w), np.float32), full[None], 0)[0]).astype(np.uint16), at)
        check(f'engine: {name}: a plain area stays plain', np.abs(flat - np.float32([900, 1500, 1200])[:, None, None])[:, 6:-6, 6:-6].max() < 1.5)
    keep, raw.read = raw.read, lambda f: (np.full((40, 60), 900, np.uint16), np.array([[0, 1], [1, 2]]))
    try:
        got = [*frames.colour_frames(['a.nef', 'b.nef', 'c.nef']), sensor.both('a.nef')[1]]
    finally:
        raw.read = keep
    check('engine: colour frames lie plainly in memory, as OpenCV wants them', len(got) == 4 and all(a.shape == (40, 60, 3) and a.flags.c_contiguous for a in got))


def _calibrate(check, tmp):
    rng = np.random.default_rng(2)
    h, w, at = 200, 260, np.array([[0, 1], [1, 2]])
    full = np.tile(at, (h // 2, w // 2))
    y, x = np.mgrid[:h, :w]
    fall = 1 - .5 * (((x - w / 2) / w) ** 2 + ((y - h / 2) / h) ** 2)
    hot = np.zeros((h, w))
    hot[rng.integers(4, h - 4, 40), rng.integers(4, w - 4, 40)] = 5000
    hdr = fits.Header({'BAYERPAT': 'RGGB', 'ROWORDER': 'TOP-DOWN'})

    def shoot(name, light, n, warm=1.):
        out = []
        for i in range(n):
            a = 600 + np.float32([.6, 1, .8])[full] * light * fall + hot * warm + rng.normal(0, 8, (h, w))
            out.append(tmp / f'{name}_{i}.fits')
            fits.writeto(out[-1], np.clip(np.rint(a), 0, 65535).astype(np.uint16), hdr, overwrite=True)
        return out
    dark = frames.average(shoot('d', 0, 12), tmp / 'dark.fits')
    flat = frames.average(frames.calibrate(shoot('f', 20000, 6, 0), lambda f: tmp / f'p{f.name}', take=600, colour=False), tmp / 'flat.fits', norm='mul')
    got = frames.load(frames.calibrate(shoot('l', 2000, 1), lambda f: tmp / f'c{f.name}', dark=dark, flat=flat)[0])[0][:, 6:-6, 6:-6]
    lev = np.median(got, (1, 2))
    check('engine: darks and flats leave an even picture in the colours of the sensor',
          abs(lev / lev[1] - [.6, 1, .8]).max() < .01 and max(np.ptp(cv2.GaussianBlur(p, (0, 0), 12)) / m for p, m in zip(got, lev)) < .02 and got.max() < 2300,
          f'{(lev / lev[1]).round(3)}, brightest {got.max():.0f}')
    same = [tmp / f's{i}.fits' for i in range(9)]
    for i, f in enumerate(same):
        a = np.full((3, 80, 90), 1000., np.float32) + rng.normal(0, 10, (3, 80, 90))
        a[:, 40, i * 5 + 5] = 30000
        frames.save(f, a, fits.Header())
    m = frames.load(frames.average(same, tmp / 'mean.fits'))[0]
    check('engine: a mean without the readings that belong to one frame', np.abs(m - 1000).max() < 30, f'{np.abs(m - 1000).max():.1f}')
    for i, f in enumerate(same):
        frames.save(f, np.full((3, 80, 90), 1000. + i, np.float32), fits.Header())
    m = frames.load(frames.average(same[:4], tmp / 'even.fits', norm='add', median=True, zero=False))[0]
    check('engine: frames without any detail are averaged too', np.abs(m - 1000).max() < 2, float(np.abs(m - 1000).max()))


def _lay(check, tmp):
    rng = np.random.default_rng(3)
    h, w = 700, 900
    xy, f = np.c_[rng.uniform(-80, w + 80, 260), rng.uniform(-80, h + 80, 260)], 10 ** rng.uniform(3, 4.5, 260)
    files, truth = [], []
    for i in range(10):
        a, s = np.radians(.35 * i), 6.5 * i
        R = np.array([[np.cos(a), -np.sin(a), s], [np.sin(a), np.cos(a), -.6 * s], [1e-7 * i, 0, 1]])
        q = np.c_[xy, np.ones(len(xy))] @ R.T
        p = np.stack([field(h, w, q[:, :2] / q[:, 2:], f * k, 2.6, 800.) for k in (.7, 1, .8)]) + rng.normal(0, 25, (3, h, w))
        files.append(tmp / f'lay_{i:02d}.fits')
        frames.save(files[-1], p, fits.Header())
        truth.append(R)
    al = frames.align(frames.measure(files), 0)
    g = np.array([[80, 80], [820, 80], [450, 350], [80, 620], [820, 620.]])
    off = max(np.hypot(*(frames._on(H, g) - frames._on(R, g)).T).max() if H is not None else 99 for H, R in zip(al['maps'], truth))
    check('engine: frames that turn and drift are laid on each other', off < .15, f'at most {off:.3f} px off')
    laid = [o for _, o in frames.apply(files, al, lambda f: tmp / f'r_{f.name}')]
    a = frames.load(frames.stack(laid, tmp / 'laid.fits'))[0]
    one = frames.load(files[0])[0]
    s1, s0 = frames.stars(a), frames.stars(one)
    check('engine: the stack is as sharp as a frame and less noisy', s1[1] < 1.12 * s0[1] and a[1, 200:500, 300:600][a[1, 200:500, 300:600] < 850].std() < 13,
          f'stars {s0[1]:.2f} -> {s1[1]:.2f} px')
    odd = tmp / 'odd.fits'
    frames.save(odd, field(h, w, np.c_[rng.uniform(0, w, 200), rng.uniform(0, h, 200)], 10 ** rng.uniform(3, 4.5, 200), 2.6, 800.)[None].repeat(3, 0), fits.Header())
    check('engine: a frame of another field is not laid', frames.align(frames.measure([files[0], odd]), 0)['maps'][1] is None)
    ms = frames.measure(files[:4])
    ms[2]['fwhm'] = 9.
    check('engine: a blurred frame is no reference and is left out',
          frames.best(ms) != 2 and 2 not in frames.pick(frames.align(ms, 0), '-filter-wfwhm=75%'))


def _solve(check, tmp):
    rng = np.random.default_rng(4)
    h, w = 1200, 1800
    # the truth: a picture whose lens bends it by some pixels in the corners
    true = {'crval': [83., -5.], 'crpix': [899.5, 599.5], 'cd': [[-.0025, .0004], [.0004, .0025]], 'order': 3,
            'A': {(2, 0): 2e-6, (0, 2): 1e-6, (3, 0): 6e-9, (1, 2): 6e-9}, 'B': {(1, 1): 1.5e-6, (0, 3): 6e-9, (2, 1): 6e-9}}
    W = WCS(platesolve.header(true), naxis=2)
    px = np.c_[rng.uniform(5, w - 5, 420), rng.uniform(5, h - 5, 420)]
    sky = W.all_pix2world(px, 0)
    v = blindsolve._unit(np.radians(sky[:, 0]), np.radians(sky[:, 1]))
    seen = np.r_[px[:330] + rng.normal(0, .08, (330, 2)), np.c_[rng.uniform(0, w, 60), rng.uniform(0, h, 60)]]
    rough = {'crval': [83.004, -5.003], 'crpix': [899.5, 599.5], 'cd': [[-.002502, .0004], [.0004, .002503]]}
    got = platesolve.exact(seen, (h, w), rough, v)
    g = np.stack(np.meshgrid(np.linspace(20, w - 20, 9), np.linspace(20, h - 20, 7)), -1).reshape(-1, 2)

    def off(wcs, at=g):
        return np.hypot(*(WCS(platesolve.header(wcs), naxis=2).all_world2pix(W.all_pix2world(g, 0), 0) - at).T)
    e = off(got) if got else np.array([99.])
    check('engine: the exact position, bent lens included', e.max() < .35 and np.median(e) < .06, f'{np.median(e):.3f} px, worst {e.max():.3f}')
    e = off(platesolve.upright(true, h), np.c_[g[:, 0], h - 1 - g[:, 1]])
    check('engine: a picture turned top to bottom keeps its place', e.max() < .01, f'{e.max():.4f} px')
    check('engine: stars that fit nothing give no position', platesolve.exact(np.c_[rng.uniform(0, w, 300), rng.uniform(0, h, 300)], (h, w), rough, v[:40]) is None)
    n = stages._near({'coords': '00:42:44,+41:16:09'}, {}, {}), stages._near({}, {}, {'OBJCTRA': '05 35 17', 'OBJCTDEC': '-05 23 28'}), stages._near({}, {}, {})
    check('engine: coordinates in the usual ways of writing', np.allclose(n[0], (10.6833, 41.2692), atol=1e-3) and np.allclose(n[1], (83.8208, -5.3911), atol=1e-3) and n[2] is None, n)
    cat = tools.load().get('gaia_astro_catalog')
    if cat and Path(cat).exists():
        end = np.fromfile(cat, '<u4', blindsolve.NPIX, offset=blindsolve.HEAD).astype(np.int64)
        i = np.sort(rng.integers(0, end[-1], 3000))
        s = np.memmap(cat, blindsolve.REC, 'r', offset=blindsolve.HEAD + 4 * blindsolve.NPIX)[i]
        k = 360 / 2 ** 31
        hit = healpix.patch(s['ra'] * k, s['dec'] * k, 8) == np.searchsorted(end, i, side='right')
        check('engine: stars lie in the patches the catalogue file puts them in', hit.mean() > .99, f'{hit.mean():.4f}')      # stars move: a few have left


def _colours(check, tmp):
    rng = np.random.default_rng(6)
    h, w, n = 900, 1200, 260
    W = WCS(platesolve.header({'crval': [83., -5.], 'crpix': [599.5, 449.5], 'cd': [[-.001, 0], [0, .001]]}), naxis=2)
    px = np.c_[rng.uniform(20, w - 20, n), rng.uniform(20, h - 20, n)]
    sky, teff = W.all_pix2world(px, 0), rng.uniform(3500, 11000, n)
    flux = spcc.bodies(teff)
    resp = spcc.response('Sony IMX571')
    want = np.array(flux, float) @ (resp * spcc.NM).T
    white = spcc.white() @ (resp * spcc.NM).T
    losses = np.array([.55, 1, .8])                          # what this telescope and sky take off
    amp = 10 ** rng.uniform(-2.2, -.6, n)
    img = np.stack([field(h, w, px, amp * want[:, c] / want[:, 1] * losses[c], 2.8, b) for c, b in enumerate((.02, .03, .025))]) + rng.normal(0, 2e-4, (3, h, w)).astype(np.float32)
    stars = sky[:, 0], sky[:, 1], -2.5 * np.log10(amp) + 5, flux
    k, used = spcc.gains(img.astype(np.float32), W, stars, resp, QUIET)
    truth = 1 / (losses * white / white[1])
    check('engine: the balance from star spectra', np.abs(k / truth - 1).max() < .015 and used > 100, f'{k.round(3)} for {truth.round(3)}, {used} stars')
    out = spcc.balance(img.astype(np.float32), k)
    m = np.median(out, (1, 2))
    check('engine: the sky of a balanced picture is grey', np.ptp(m) < 2e-4, m.round(5).tolist())
    check('engine: the sensors and filters are there', len(spcc._curves('osc_sensors')) > 40
          and spcc.response('Sony IMX678', 'Dwarf Mini Astro') is not None and spcc.response('no such') is None)
    keep = spcc.spectra, spcc.temperatures

    def none(*_):
        raise spcc.NoSpectra('none here')
    spcc.spectra, spcc.temperatures = none, lambda *_: stars
    try:
        f = tmp / 'c.fits'
        fits.writeto(f, img.astype(np.float32), W.to_header(), overwrite=True)
        ctx = stages.Context(root=tmp, work=tmp, tools={}, log=QUIET)
        r = [stages.st_spcc(ctx, {}, {'linear': str(f), 'meta': m})['meta']['color_method'] for m in ({'sensor': 'Sony IMX571'}, {'camera': 'unknown'})]
        check('no star spectra for this sky region, or no curves of the sensor: PCC instead', r == ['pcc', 'pcc'], r)
        spcc.temperatures = none
        r = stages.st_spcc(ctx, {}, {'linear': str(f), 'meta': {}})['meta']['color_method']
        check('no catalogue at all: the stars of the picture', r == 'stars', r)
    finally:
        spcc.spectra, spcc.temperatures = keep


def _plane(check):
    rng = np.random.default_rng(7)
    h, w = 800, 1100
    y, x = np.mgrid[:h, :w]
    tilt = (.02 + .01 * x / w - .006 * y / h).astype(np.float32)
    galaxy = .05 * np.exp(-(((x - 550) / 230) ** 2 + ((y - 400) / 90) ** 2))
    img = np.stack([tilt * k + galaxy for k in (1, 1.2, .9)]).astype(np.float32) + rng.normal(0, 5e-4, (3, h, w)).astype(np.float32)
    s, _ = background.plane(img, 1, log=QUIET)
    e = np.abs(s - np.stack([tilt * k for k in (1, 1.2, .9)])).max()
    check('engine: a plane under a big galaxy', e < 4e-4, f'{e:.1e} of 1.6e-2')


def run(check):
    with tempfile.TemporaryDirectory(prefix='gate_engine_', ignore_cleanup_errors=True) as d:
        tmp = Path(d)
        _raw(check)
        _calibrate(check, tmp)
        _lay(check, tmp)
        _solve(check, tmp)
        _colours(check, tmp)
        _plane(check)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    bad = []

    def _check(name, ok, note=''):
        print(f"{'PASS' if ok else 'FAIL'}  {name}  {note}", flush=True)
        bad.append(name) if not ok else None
    run(_check)
    sys.exit(1 if bad else 0)
