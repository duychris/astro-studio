"""The curves of the finish page, the white point picker, and the two sliders 'Vùng tối', 'Vùng trắng', on a made-up picture.
No data needed; run_gate.py calls run()."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from astrostudio import curves, finishing, nightscape  # noqa: E402


def run(check):
    rng = np.random.default_rng(4)
    y = np.clip(rng.gamma(2., .09, (900, 700, 3)), 0, 1).astype(np.float32)
    ramp = np.repeat(np.linspace(0, 1, 60000, dtype=np.float32).reshape(300, 200, 1), 3, 2)
    sky = np.repeat((np.arange(900) < 500)[:, None], 700, 1).astype(np.float32)
    # nothing drawn: the very same picture
    for name, p in (('none', {}), ('straight', {'curve': {'rgb': curves.LINE, 'g': [[0, 0], [.4, .4], [1, 1]]}}),
                    ('unreadable', {'curve': {'rgb': [[0, 'x'], [1]]}, 'curve_sky': 7, 'curve_land': {'r': [[.5, .5]]}})):
        check(f'curve, {name}: picture untouched', curves.apply(y, p, sky) is y)
    s = {'rgb': [[0, 0], [.25, .15], [.75, .88], [1, 1]]}
    t = curves.lut(s['rgb'])
    at = np.interp([.25, .75], np.linspace(0, 1, len(t)), t)
    check('curve goes through its points, never back down', np.abs(at - [.15, .88]).max() < 1e-3 and (np.diff(t) >= 0).all(), str(at))
    z = curves.apply(ramp, {'curve': s})
    want = np.interp(ramp, np.linspace(0, 1, len(t)), t)
    check('curve: fine enough for 16 bits', np.abs(z - want).max() < 1 / 65535 and z.dtype == np.float32, f'{np.abs(z - want).max():.2e}')
    z = curves.apply(y, {'curve': {'b': [[0, .1], [1, 1]]}})
    check('curve of one channel leaves the other two', np.array_equal(z[..., :2], y[..., :2]) and (z[..., 2] >= y[..., 2] - 1e-6).all())
    z = curves.apply(y, {'curve_sky': s}, sky)
    check('curve of the sky leaves the land', np.array_equal(z[500:], y[500:]) and np.abs(z[:500] - curves.draw(y[:500], s)).max() < 1e-6)
    z = curves.apply(y, {'curve_land': s}, sky)
    check('curve of the land leaves the sky', np.array_equal(z[:500], y[:500]) and not np.array_equal(z[500:], y[500:]))
    tap = {}
    z = curves.apply(y, {'curve_sky': s, 'curve': s, 'tap': tap}, sky)
    check('looking at the picture does not change it', np.array_equal(z, curves.apply(y, {'curve_sky': s, 'curve': s}, sky)))
    h = tap['hist']
    check('histograms: sky and land make up the whole', np.allclose(h['curve_sky'] + h['curve_land'], curves.hist(y)) and h['curve'].shape == (3, 256))
    flip = curves.apply(ramp, {'curve': {'rgb': [[0, 1], [1, 0]]}})
    check('curve may run downwards', np.abs(flip - (1 - ramp)).max() < 1e-5)

    # the picker: the colour that was clicked comes out grey
    grey = {'contrast': .2, 'highlights': 0., 'blacks': .1, 'saturation': .4}
    for rgb in ((.30, .24, .20), (.10, .13, .15), (.5, .5, .5)):
        a = np.full((4, 4, 3), rgb, np.float32)
        temp, tint, reach = curves.white_point(rgb)
        c = nightscape.grade(a, {**grey, 'temp': temp, 'tint_gm': tint})[0, 0]
        check(f'white point {rgb}: grey on a landscape', reach and np.ptp(c) < 2e-3, f'{temp:.2f} {tint:.2f} -> {c}')
    for rgb in ((.30, .27, .26), (.15, .16, .165)):
        temp, tint, reach = curves.white_point(rgb, 'deep')
        c = finishing._develop(np.full((4, 4, 3), rgb, np.float32), {'temp': temp, 'tint_gm': tint, 'saturation': .3})[0, 0]
        check(f'white point {rgb}: grey on deep sky', reach and np.ptp(c) < 4e-3, f'{temp:.2f} {tint:.2f} -> {c}')
    check('white point: says when the sliders do not reach', curves.white_point((.6, .2, .1))[2] is False)
    check('white point: black has no colour', curves.white_point((0, 0, 0)) is None)

    # the two new sliders: right is brighter, nothing turns round, 0 = the same bits
    base = {'temp': 0., 'tint_gm': 0., 'highlights': 0., 'contrast': 0., 'blacks': 0., 'saturation': 0.}
    old = nightscape.grade(y, base)
    check("'Vùng tối', 'Vùng trắng' at 0: same bits", np.array_equal(old, nightscape.grade(y, {**base, 'shadows': 0., 'whites': 0.})))
    g = ramp.reshape(1, -1, 3)
    for k in ('shadows', 'whites'):
        for v in (-1., 1.):
            q = nightscape.grade(g, {**base, k: v})[0, :, 1]
            check(f'{k} {v:+.0f}: right is brighter, no step back', (np.diff(q) >= -1e-6).all() and ((q - g[0, :, 1]) * v >= -1e-6).all()
                  and abs(q - g[0, :, 1]).max() > .05)
    q = nightscape.grade(g, {**base, 'shadows': 1.})[0, :, 1]
    check('shadows leave the bright half alone', np.abs(q - g[0, :, 1])[g[0, :, 1] > .46].max() < 1e-6)
    labels(check)
    blotches(check)


def labels(check):
    """the sRGB label of exported files: it is there, once, it says sRGB, and no pixel moved"""
    import tempfile
    from pathlib import Path

    from astrostudio import icc, imageio
    a = np.random.default_rng(0).random((61, 80, 3)).astype(np.float32)
    x = np.linspace(0, 1, 65536)
    want = np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
    check('profile: the tone curve is that of sRGB', np.abs(imageio._light_curve(icc.srgb()) - want).max() < 2e-5)
    check('profile: red, green and blue add up to white', np.abs(np.sum([icc.PRIMARIES[k] for k in ('rXYZ', 'gXYZ', 'bXYZ')], 0) - icc.D50).max() < 3e-4)
    with tempfile.TemporaryDirectory(prefix='gate_') as d:
        for name, write in (('ảnh.tif', imageio.write_tif16), ('ảnh.jpg', imageio.write_jpg)):
            f = Path(d) / name
            write(f, a)
            had = imageio.imread(f, -1)
            one, two = icc.tag(f), icc.tag(f)
            now = imageio.imread(f, -1)
            check(f'profile in {name[-3:]}: added once, same pixels', one and not two and np.array_equal(had, now) and f.read_bytes().count(icc.srgb()) == 1)
        check('profile in tif: the app reads it back', imageio._icc(Path(d) / 'ảnh.tif') == icc.srgb())
        f = Path(d) / 'cut.tif'
        f.write_bytes(b'II*\0\xff\xff')
        check('profile: a broken file is left alone', icc.tag(f) is False and f.read_bytes() == b'II*\0\xff\xff')


def blotches(check):
    """'Soi loang': an even sky is grey even when the whole picture is orange; a faint patch is plain to see; empty corners stay black"""
    from astrostudio.gui.widgets import _blotch_view, to_qimage

    def look(a):
        q = _blotch_view(to_qimage(a))
        p = q.constBits()
        p.setsize(q.sizeInBytes())
        return np.frombuffer(p, np.uint8).reshape(q.height(), q.bytesPerLine())[:, :q.width() * 3].reshape(q.height(), q.width(), 3).astype(float) / 255
    a = np.ones((400, 600, 3), np.float32) * np.array([.3, .22, .18], np.float32)
    a += np.random.default_rng(1).normal(0, .01, a.shape).astype(np.float32)
    even = np.ptp(look(a)[100:300, 100:500].reshape(-1, 3).mean(0))
    b = a.copy()
    b[:, 400:] *= np.array([1.04, 1., 1.], np.float32)                      # 4 % more red on the right
    v = look(b)
    step = abs(np.subtract(*[(v[50:350, s, 0] - v[50:350, s, 1]).mean() for s in (np.s_[450:580], np.s_[50:350])]))
    b[:80, :120] = 0
    check('blotch view: even sky is grey, a 4 % step shows', even < .02 and step > .06, f'{even:.3f} {step:.3f}')
    check('blotch view: empty corners stay black', look(b)[:60, :90].max() == 0)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    bad = []

    def check(name, ok, note=''):
        print('PASS' if ok else 'FAIL', name, note)
        bad.extend([] if ok else [name])
    run(check)
    print('FAILED' if bad else 'ok')
    sys.exit(bool(bad))
