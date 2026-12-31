"""framecheck.judge() and framecheck.look() on made-up frames: what is wrong is named, what is usual is not.
    & $py -s gate/framecheck_synthetic.py"""
import sys, tempfile
from datetime import datetime, timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding='utf-8')
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from astrostudio import framecheck as F  # noqa: E402

W, H = 1500, 1000


def sky(seed=0, stars=600, size=1.3, run=0., cloud=1., lamp=False):
    """one dark frame as a camera shows it; run: how far the stars are drawn out, cloud: how much of their light comes through"""
    r = np.random.default_rng(5)                                          # the same stars in every frame
    x, y, f = r.uniform(20, W - 20, stars), r.uniform(20, H - 20, stars), np.minimum(160, 14 / r.uniform(0, 1, stars) ** .8)      # many faint, few bright
    a = np.zeros((H, W), np.float32)
    yy, xx = np.mgrid[-9:10, -9:10]
    for cx, cy, v in zip(x, y, f):
        ix, iy = int(cx), int(cy)
        for s in np.linspace(-run, run, 9 if run else 1):
            p = np.exp(-((xx - (cx - ix) - s) ** 2 + (yy - (cy - iy)) ** 2) / (2 * size ** 2)) * v * cloud / (9 if run else 1)
            y0, x0 = iy - 9, ix - 9
            if 0 <= y0 and y0 + 19 <= H and 0 <= x0 and x0 + 19 <= W:
                a[y0:y0 + 19, x0:x0 + 19] += p
    a += 40 + np.random.default_rng(seed).normal(0, 1.5, a.shape)
    if lamp:
        gy, gx = np.mgrid[0:H, 0:W]
        a += 25 * np.exp(-((gx - 300) ** 2 + (gy - 300) ** 2) / (2 * 160 ** 2))
    return np.clip(a, 0, 255).astype(np.uint8)


def looks(pictures):
    """what look() finds, without files"""
    was, out = F._picture, []
    try:
        for a in pictures:
            F._picture = lambda _p, a=a: cv2.cvtColor(a, cv2.COLOR_GRAY2BGR)
            out.append(F.look(__file__))
    finally:
        F._picture = was
    return out


def frames(n, **odd):
    t = datetime(2026, 6, 1, 1)
    e = {'exposure': 15., 'iso': 3200, 'fnumber': 2.8, 'focal': 20.}
    return [(f'f{i:02d}.nef', t + timedelta(seconds=16 * i), {**e, **odd.get(f'f{i:02d}', {})}) for i in range(n)]


def view(seed=0, dx=0, dy=0, fog=0., empty=False):
    """a frame of the land under a dark sky, small, as glance() gives it: the camera points dx, dy px further"""
    r, g = np.random.default_rng(8), np.random.default_rng(100 + seed)
    big = np.zeros((420, 640), np.float32) + 30
    if not empty:
        ridge = 230 + 40 * np.sin(np.arange(640) / 60) + 12 * np.sin(np.arange(640) / 11)
        rock = cv2.GaussianBlur(r.normal(0, 1, big.shape).astype(np.float32), (0, 0), 2) * 40
        big = np.where(np.arange(420)[:, None] > ridge, np.maximum(4, 14 + rock), big).astype(np.float32)
        for x, y in zip(r.uniform(0, 640, 25), r.uniform(300, 415, 25)):
            cv2.circle(big, (int(x), int(y)), 1, 150, -1)
    a = big[50 + dy:370 + dy, 80 + dx:560 + dx].copy()
    for x, y in zip(r.uniform(0, 480, 90), r.uniform(0, 170, 90)):              # the stars go by, whatever the camera does
        cv2.circle(a, (int(x + 1.5 * seed) % 480, int(y)), 0, 120, -1)
    if fog:
        a += fog * np.abs(cv2.GaussianBlur(g.normal(0, 1, a.shape).astype(np.float32), (0, 0), 40)) * 40
    return cv2.imencode('.jpg', np.clip(a + g.normal(0, 1.5, a.shape), 0, 255).astype(np.uint8), [1, 88])[1].tobytes()


def where(pictures, focal=20.):
    """from which frames on does moved() say that the camera points elsewhere?"""
    fs = [(f'f{i:02d}.nef', None, {'focal': focal}) for i in range(len(pictures))]
    return [int(f[1:3]) for f in F.moved(fs, {f[0]: {'small': p} for f, p in zip(fs, pictures)})]


def knocked():
    """a camera on a tripod that goes on shooting"""
    r = {}
    r['a still camera, the stars go by, mist drifts: nothing said'] = where([view(i, fog=1.) for i in range(24)]) == []
    for at in (4, 12, 21):
        r[f'knocked at frame {at}: that frame is named'] = where([view(i, *((9, 3) if i >= at else (0, 0))) for i in range(24)]) == [at]
    r['a small knock is seen too'] = where([view(i, 3 if i >= 12 else 0) for i in range(24)]) == [12]
    r['knocked twice'] = where([view(i, 0 if i < 9 else 8 if i < 17 else -6) for i in range(24)]) == [9, 17]
    r['one frame shaken, then as before: the camera did not move'] = where([view(i, 9 if i == 12 else 0) for i in range(24)]) == []
    for v in (1, 2, 4):
        r[f'on a tracker the land goes by, {v} px a frame: nothing said'] = where([view(i, v * i - 40) for i in range(20)]) == []
    r['turned again and again: it is meant'] = where([view(i, 15 * (i // 4) - 40) for i in range(24)]) == []
    r['no land and no light, only noise: nothing said'] = where([view(i, empty=True) for i in range(24)]) == []
    r['a long lens: not asked'] = where([view(i, 9 if i >= 12 else 0) for i in range(24)], 200.) == []
    r['too few frames: no opinion'] = where([view(i, 9 if i >= 4 else 0) for i in range(7)]) == []
    fs = [(f'f{i:02d}.nef', None, {'focal': 20.}) for i in range(24)]
    q = {f[0]: {'small': view(i, 9 if i >= 12 else 0)} for i, f in enumerate(fs)}
    r['stopped: no answer on that either'] = F.moved(fs, q, lambda: True) == []
    q['f03.nef'] = {'small': None}
    r['a broken file among them: still seen'] = F.moved(fs, q) == ['f12.nef']
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'x.jpg'
        cv2.imencode('.jpg', sky(1))[1].tofile(str(p))
        r['glance() gives the small picture'] = max(cv2.imdecode(np.frombuffer(F.glance(p), np.uint8), 0).shape) == F.SHOW
    return r


def run():
    r, n = {}, 20
    good = looks([sky(i) for i in range(n)])
    names = [f'f{i:02d}.nef' for i in range(n)]
    base = dict(zip(names, good))
    keep, F.broken = F.broken, lambda f: f in cut
    cut = set()
    try:
        r['stars are found and measured'] = 200 < good[0]['stars'] < 700 and 1 < good[0]['size'] < 2.5
        r['the small picture is a JPEG'] = cv2.imdecode(np.frombuffer(good[0]['small'], np.uint8), 1).shape[1] == F.SHOW
        r['a clean set: nothing said'] = F.judge(frames(n), base) == {}
        for key, name, kw in (('few', 'a cloud', {'cloud': .12}), ('soft', 'out of focus', {'size': 2.4}), ('long', 'the camera was touched', {'run': 4.}),
                              ('light', 'a lamp', {'lamp': True})):
            got = F.judge(frames(n), {**base, 'f09.nef': looks([sky(9, **kw)])[0]})
            r[f'{name}: this frame and no other'] = list(got) == ['f09.nef'] and key in got['f09.nef']
        # clouds for a third of the night: the frames next to them are clouded too
        seen = lambda part: F.judge([(f'n{i:02d}.nef', i, {}) for i in range(len(part))], {f'n{i:02d}.nef': {**good[i % n], 'stars': int(s)} for i, s in enumerate(part)})  # noqa: E731
        r['clouds that stay for long are told, the thin start and end of them not'] = sorted(k for k, w in seen(
            [900, 950, 930, 910, 820, 700, 520, 480, 420, 400, 410, 470, 500, 530, 700, 850] + [1300, 1350, 1400, 1380, 1420, 1400, 1390, 1410, 1400] * 2).items() if w == ['few']) \
            == [f'n{i:02d}.nef' for i in range(6, 14)]
        r['a target that sinks to the horizon is no cloud'] = seen(np.linspace(1500, 640, 36)) == {}
        r['other settings'] = F.judge(frames(n, f04={'iso': 800}), base) == {'f04.nef': ['set']}
        r['half the set shot otherwise: no word'] = F.judge(frames(n, **{f'f{i:02d}': {'iso': 800} for i in range(10)}), base) == {}
        cut.add('f11.nef')
        short = {**good[11], 'bytes': good[11]['bytes'] // 2}
        r['a file cut short'] = F.judge(frames(n), {**base, 'f11.nef': short}) == {'f11.nef': ['broken']}
        cut.clear()
        r['a small file that can be read is no broken file'] = F.judge(frames(n), {**base, 'f11.nef': short}) == {}
        r['zeros at the end of a file'] = F.judge(frames(n), {**base, 'f11.nef': {**good[11], 'empty': True}}) == {'f11.nef': ['broken']}
        # mist lit from below: another patch of light in every frame, always in the same quarter of the picture
        q = {k: {**v, 'map': v['map'].copy()} for k, v in base.items()}
        rng = np.random.default_rng(3)
        for v in q.values():
            m = v['map']
            k = m.shape[0] * 3 // 4
            m[k:] += cv2.GaussianBlur(rng.normal(0, 1, m[k:].shape).astype(np.float32), (0, 0), 3) * 2
        r['drifting mist: nothing said'] = F.judge(frames(n), q) == {}
        q['f09.nef']['map'][4:16, 6:20] += .4
        r['... and the lamp above it is still seen'] = list(F.judge(frames(n), q)) == ['f09.nef']
        r['stopped: no answer'] = F.judge(frames(n), {**base, 'f11.nef': short}, lambda: True) == {}
        r['three frames: no opinion'] = F.judge(frames(3), base) == {}
    finally:
        F.broken = keep
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'x.nef'
        p.write_bytes(b'II*\0' + bytes(100_000))
        a = F.look(p)
        r['a file that is no picture'] = a['small'] is None and a['empty'] and F.broken(p)
    return r


if __name__ == '__main__':
    res = {**run(), **knocked()}
    for k, ok in res.items():
        print('ok  ' if ok else 'FAIL', k)
    sys.exit(0 if all(res.values()) else 1)
