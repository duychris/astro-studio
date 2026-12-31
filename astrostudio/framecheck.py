"""One look at every frame of a set before it is stacked: a small picture to show, and what is wrong with it compared with the frames
shot around it. Works on the picture the camera put into the file, so a frame takes a fraction of a second. Only reports: which frames
are left out is the user's choice."""
from pathlib import Path

import cv2
import numpy as np

from . import badframes, camera

SHOW = 480                      # px, long side of the small picture
TILE = 420                      # px, the places where stars are looked at: three by three over the frame
AROUND = 7                      # frames before and after to compare with
FEW = .6                        # share of the usual number of stars from which a frame counts as clouded
FEWEST = .35                    # ... the same against the better frames of the whole set: clouds may stay for long
SOFT = 1.3                      # stars this many times as large as usual
LONG = 1.35                     # ... or this many times as long for their width
LIGHT = 1.35                    # the whole frame this many times as bright as usual
MANY = .5                       # more of the set than this: the set is like that, no frame is to blame
MOVING = .012                   # part of the sky level by which a place that is never still changes from frame to frame
DOUBTS = 24                     # files read to the end at most: one takes a second
JUMP = 1.5                      # px of the small picture, about 3 thousandths of the frame: less is wind, or the stars going by
SURE = .08                      # so much better the land has to fit after that jump than without it
LIKE = .3                       # ... and so well at least: two pictures of noise fit anywhere a little
WIDEST = 60                     # mm: with a longer lens there is seldom land to go by, and moving the frame a little is on purpose


def _picture(path):
    """-> the frame in colour (b, g, r) as the sensor lies, or None"""
    p = Path(path)
    if p.suffix.lower() in camera.RAW_EXT:
        jpg = camera.embedded_jpeg(p)
        if not jpg:                                         # some DNG files, old cameras: made from the readings
            from . import raw
            got = raw.look(p)
            return None if got is None else np.ascontiguousarray(got[0][..., ::-1])
        return cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
    from .scan import preview_rgb
    a = preview_rgb(p)
    return None if a is None else np.ascontiguousarray((np.clip(a, 0, 1) * 255 if a.dtype.kind == 'f' else a).astype(np.uint8)[..., ::-1])


def _stars(grey):
    """-> number of stars in nine places of the frame, their size and how long they are for their width (nan: too few)"""
    h, w = grey.shape
    n, size, long_ = 0, [], []
    yy, xx = np.mgrid[-6:7, -6:7]
    win = np.exp(-(yy ** 2 + xx ** 2) / (2 * 3. ** 2))
    for cy in (1, 3, 5):
        for cx in (1, 3, 5):
            y0, x0 = (int(np.clip(s * c // 6 - TILE // 2, 0, max(0, s - TILE))) for s, c in ((h, cy), (w, cx)))
            a = grey[y0:y0 + TILE, x0:x0 + TILE].astype(np.float32)
            d = a - cv2.medianBlur(a, 5) if max(h, w) < 1500 else a - cv2.GaussianBlur(a, (0, 0), 6)
            s = cv2.GaussianBlur(d, (0, 0), 1.)
            sd = 1.4826 * float(np.median(np.abs(s - np.median(s)))) + .15
            top = (s == cv2.dilate(s, np.ones((9, 9), np.uint8))) & (s > 7 * sd)
            top[:7], top[-7:], top[:, :7], top[:, -7:] = False, False, False, False
            ys, xs = np.nonzero(top)
            n += len(ys)
            k = np.argsort(-s[ys, xs])[:40]
            if not len(k):
                continue
            c = a[ys[k][:, None, None] + yy, xs[k][:, None, None] + xx]
            c = c[c.max((1, 2)) <= 250]                              # burnt: its shape says nothing
            rim = np.concatenate([c[:, 0], c[:, -1], c[:, :, 0], c[:, :, -1]], 1)
            c = np.clip(c - np.median(rim, 1)[:, None, None], 0, None) * win
            t = c.sum((1, 2))
            c, t = c[t > 0], t[t > 0]
            my, mx = (c * yy).sum((1, 2)) / t, (c * xx).sum((1, 2)) / t
            v, u = yy - my[:, None, None], xx - mx[:, None, None]
            p, q, r = (c * v * v).sum((1, 2)) / t, (c * v * u).sum((1, 2)) / t, (c * u * u).sum((1, 2)) / t
            half, off = (p + r) / 2, np.sqrt((p - r) ** 2 / 4 + q * q)
            e0, e1 = half - off, half + off
            good = e0 > 1e-3
            size.extend((e0 * e1)[good] ** .25)
            long_.extend((e1 / np.maximum(e0, 1e-3))[good] ** .5)
    ok = len(size) >= 12
    return n, float(np.median(size)) if ok else np.nan, float(np.median(long_)) if ok else np.nan


def look(path):
    """-> {'small': a JPEG (bytes) as the camera was held, or None, 'stars', 'size', 'long', 'level', 'map', 'bytes', 'empty'}"""
    out = {'small': None, 'stars': 0, 'size': np.nan, 'long': np.nan, 'level': np.nan, 'map': None, 'bytes': 0, 'empty': False}
    try:
        with open(path, 'rb') as fh:
            out['bytes'] = fh.seek(0, 2)
            fh.seek(max(0, out['bytes'] - 65536))
            out['empty'] = not any(fh.read())                        # copied half way: the rest of the file is zeros
        a = _picture(path)
        k = {3: 2, 6: -1, 8: 1}.get(camera.read_exif(path).get('orientation'), 0) if Path(path).suffix.lower() in camera.RAW_EXT else 0
        a = np.ascontiguousarray(np.rot90(a, k)) if k and a is not None else a
    except Exception:  # noqa: BLE001 - a broken file: that is what is being looked for
        a = None
    if a is None or min(a.shape[:2]) < 64:
        return out
    k = min(1., SHOW / max(a.shape[:2]))
    out['small'] = cv2.imencode('.jpg', cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tobytes()
    grey = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY)
    out['stars'], out['size'], out['long'] = _stars(grey)
    s = max(1, max(grey.shape) // 2000)
    out['map'], out['level'] = badframes.sky_map(grey[::s, ::s])
    return out


def glance(path):
    """-> the small picture alone (a JPEG, bytes) as the sensor lies, or None: for moved(), many times faster than look()"""
    p, a = Path(path), None
    if p.suffix.lower() in camera.RAW_EXT:
        jpg = camera.embedded_jpeg(p)
        for how in (cv2.IMREAD_REDUCED_GRAYSCALE_4, cv2.IMREAD_GRAYSCALE) if jpg else ():
            a = cv2.imdecode(np.frombuffer(jpg, np.uint8), how | cv2.IMREAD_IGNORE_ORIENTATION)
            if a is not None and max(a.shape) >= SHOW:
                break
    elif p.suffix.lower() in ('.jpg', '.jpeg', '.png'):
        a = cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_GRAYSCALE | cv2.IMREAD_IGNORE_ORIENTATION)
    else:
        a = _picture(p)
    if a is None or min(a.shape[:2]) < 64:
        return None
    k = min(1., SHOW / max(a.shape[:2]))
    return cv2.imencode('.jpg', cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tobytes()


def broken(path):
    """can the readings of this RAW or FITS file not be read to the end?"""
    p = Path(path)
    try:
        if p.suffix.lower() in camera.FITS_EXT:
            from astropy.io import fits
            with fits.open(p, memmap=False) as hl:
                return not any(x.data is not None for x in hl)
        from . import raw
        return raw.read(p) is None
    except Exception:  # noqa: BLE001
        return True


def _against(v, i):
    """v[i] as a multiple of what the frames shot around it show"""
    near = np.array([v[j] for j in range(max(0, i - AROUND), min(len(v), i + AROUND + 1)) if j != i])
    near = near[np.isfinite(near)]
    m = float(np.median(near)) if len(near) >= 3 else np.nan
    return v[i] / m if m > 0 else np.nan


def _dip(v, i):
    """v[i] as a multiple of what the set showed both before and after it, however long ago. Clouds that stay for half an hour are the
    usual picture for the frames next to it; a target that sinks to the horizon loses stars too, but no better frames follow"""
    sides = [np.sort(s[np.isfinite(s)])[-3:] for s in (v[:i], v[i + 1:])]
    if min(len(s) for s in sides) < 3:
        return np.nan
    m = min(float(np.median(s)) for s in sides)
    return v[i] / m if m > 0 else np.nan


def _odd_set(facts):
    """which frames were shot with another exposure, ISO, aperture or focal length than most of them"""
    out = set()
    for key in ('exposure', 'iso', 'fnumber', 'focal'):
        v = [round(float(e.get(key) or 0), 4) for e in facts]
        usual = max(set(v), key=v.count)
        if usual and v.count(usual) > .7 * len(v):
            out |= {i for i, x in enumerate(v) if x and abs(x - usual) > .05 * usual}
    return out


def _still(maps):
    """maps without what is never still in this set (mist lit from below, drifting clouds, the sea): there every frame looks as usual"""
    some = [m for m in maps if m is not None]
    if len(some) < 8 or len({m.shape for m in some}) > 1:
        return maps
    a = np.stack(some)
    step = np.median(np.abs(a[1:] - a[:-1]), 0)
    moving = cv2.dilate((step > max(MOVING, 3 * float(np.median(step)))).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    usual = np.median(a, 0)
    return [None if m is None else np.where(moving, usual, m) for m in maps]


def judge(frames, looks, stop=lambda: False):
    """frames: [(file, time, EXIF)] in the order of shooting, looks: {file: look(file)} -> {file: [why, ...]}, the worst first.
    'broken': cannot be read to the end, 'light': light the frames around it do not have, 'few': few stars left (clouds), 'soft': large stars,
    'long': stars drawn out (the camera was touched), 'set': shot with other settings"""
    fs = [f for f, _, _ in frames]
    q = [looks.get(f) for f in fs]
    if len(fs) < 4 or any(x is None for x in q):
        return {}
    v = {k: np.array([x[k] for x in q], float) for k in ('stars', 'size', 'long', 'level', 'bytes')}
    found = {k: set() for k in ('broken', 'light', 'few', 'soft', 'long', 'set')}
    usual = float(np.median(v['bytes']))
    loose = max(6 * float(np.median(np.abs(v['bytes'] - usual))), .01 * usual)
    doubt = [i for i, x in enumerate(q) if x['small'] is None or x['empty'] or v['bytes'][i] < usual - loose]
    for i in sorted(doubt, key=lambda i: v['bytes'][i])[:DOUBTS]:
        if stop():
            return {}
        if q[i]['empty'] or broken(fs[i]):
            found['broken'].add(i)
    found['set'] = _odd_set([e for _, _, e in frames])
    fine = [i for i in range(len(fs)) if i not in found['broken'] and i not in found['set']]
    starry = np.median(v['stars'][fine]) >= 40 if fine else False
    best = float(np.percentile(v['stars'][fine], 75)) if fine else 0
    told = set(fine)
    maps = badframes.check_maps(_still([x['map'] if i in told else None for i, x in enumerate(q)]))
    for i in fine:
        if maps[i] or _against(v['level'], i) > LIGHT:
            found['light'].add(i)
        if starry and (_against(v['stars'], i) < FEW or _dip(v['stars'], i) < FEW or v['stars'][i] < FEWEST * best):
            found['few'].add(i)
        for key, most in (('size', SOFT), ('long', LONG)):
            if _against(v[key], i) > most:
                found['soft' if key == 'size' else 'long'].add(i)
    out = {}
    for why, at in found.items():
        if why == 'broken' or len(at) <= MANY * len(fs):
            for i in at:
                out.setdefault(fs[i], []).append(why)
    return out


def _scene(small):
    """edges of the land and the like: no brightness, a lamp or a star counts no more than anything else"""
    a = cv2.imdecode(np.frombuffer(small, np.uint8), cv2.IMREAD_GRAYSCALE).astype(np.float32)
    a = cv2.GaussianBlur(np.log(a + 8), (0, 0), .8)
    return np.clip(a - cv2.GaussianBlur(a, (0, 0), 8), -.4, .4)


def _alike(a, b):
    a, b = a - a.mean(), b - b.mean()
    return float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum() + 1e-9))


def _jump(a, b, win):
    """-> how far b lies from a in px, how well they fit as they are, and how well after that"""
    (dx, dy), _ = cv2.phaseCorrelate(a * win, b * win)
    h, w = a.shape
    x, y, plain = round(dx), round(dy), _alike(a, b)
    if abs(x) > w // 3 or abs(y) > h // 3:
        return 0., plain, plain
    fit = _alike(a[max(0, -y):h - max(0, y), max(0, -x):w - max(0, x)], b[max(0, y):h - max(0, -y), max(0, x):w - max(0, -x)])
    return float(np.hypot(dx, dy)), plain, fit


def _middle(scenes):
    return scenes[0] if len(scenes) == 1 else np.median(np.stack(scenes), 0).astype(np.float32)


def _rests(scenes, far, win):
    """these frames in a row do not move themselves: on a tracker the land goes by all the time, and that is no jump"""
    n = len(scenes) // 2
    own, plain, fit = _jump(_middle(scenes[:n]), _middle(scenes[n:]), win)
    return own < max(.6, .25 * far) or fit - plain < .02


def moved(frames, looks, stop=lambda: False):
    """frames, looks: as in judge() -> the files from which on the camera points elsewhere, though it never stopped shooting: a tripod that
    was knocked or sank. The land of the frames before and after does not lie on one another. Stars, fog and lamps change from frame to frame, so
    the middle of some frames before is held against the middle of some after. Several jumps: it is meant (dither, panorama)"""
    frames = [x for x in frames if (looks.get(x[0]) or {}).get('small')]           # a broken file has no picture
    small = [looks[f]['small'] for f, _, _ in frames]
    if len(small) < 8 or max(float(e.get('focal') or 0) for _, _, e in frames) > WIDEST:
        return []
    kept, k = {}, 4

    def scene(i):
        if i not in kept:
            for j in [j for j in kept if j < i - 2 * k]:
                del kept[j]
            kept[i] = _scene(small[i])
        return kept[i]
    win, out = None, []
    for i in range(3, len(small) - 2):
        if stop():
            return []
        near = [scene(j) for j in range(max(0, i - k), min(len(small), i + k))]
        if len({a.shape for a in near}) > 1:                         # held upright and lying: another set, scan.py says so
            continue
        if win is None or win.shape != near[0].shape:
            win = cv2.createHanningWindow(near[0].shape[::-1], cv2.CV_32F)
        n = i - max(0, i - k)
        far, plain, fit = _jump(near[n - 1], near[n], win)           # one frame against the next: cheap, and enough where nothing happens
        if far < JUMP and plain > .5:
            continue
        far, plain, fit = _jump(_middle(near[:n]), _middle(near[n:]), win)
        if far > JUMP and fit > LIKE and fit - plain > SURE and _rests(near[:n], far, win) and _rests(near[n:], far, win):
            if out and i - out[-1][0] <= k:                          # the same jump, seen from the frames beside it
                if plain < out[-1][1]:
                    out[-1] = i, plain
            else:
                out.append((i, plain))
    return [frames[i][0] for i, _ in out] if len(out) <= max(2, len(small) // 40) else []
