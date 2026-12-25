"""Where the core of the Milky Way is in every frame of a timelapse, so that the picture can follow it.

A few frames are plate-solved on the small copies the app already has (widesolve.py, land left out). Between them the
core moves by the Earth's turn, which also covers cloud, moonlight and dawn, when no star can be measured. A tripod that
was touched is found where two solutions do not agree, and the frame it happened at is looked for by halving.

The answer is kept beside timelapse.json (core_path.json): x and y of the core as parts of the width and the height."""
import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

from . import camera, nightscape, timelapse
from .panosolve import MIN_STARS, SID, Rz, lens_of
from .widesolve import build_index, detect, solve_frame, vec2pix

VERSION = 1
CORE = (266.405, -28.936)                 # galactic centre, degrees (J2000)
ANCHORS = 9                               # frames solved at first
MOST = 40                                 # and at most, when the camera moved
TOUCHED = 0.35                            # degrees two solutions may differ before the camera is taken to have moved
SENSORS = (36.0, 23.5, 22.3, 17.3, 13.2)  # long side in mm, for a camera the app has no pixel size of
TRIES = 8000                              # of the solver for one frame and focal length: real frames took 400, drawn ones 5000
HOPELESS = 10                             # searches without one solution, then the set has no stars to go by
WHY = {'time': 'ảnh không ghi giờ chụp nên không tính được đường đi của sao',
       'lens': 'ảnh không ghi tiêu cự ống kính nên không định vị được sao',
       'stars': 'không nhận ra sao trong bộ ảnh này',
       'outside': 'lõi Ngân Hà không nằm trong khung hình của bộ ảnh này'}


def _unit(ra, dec):
    a, d = np.radians(ra), np.radians(dec)
    return np.array([np.cos(d) * np.cos(a), np.cos(d) * np.sin(a), np.sin(d)])


def _angle(A, B):
    """degrees between two orientations"""
    return float(np.degrees(np.arccos(np.clip((np.trace(A.T @ B) - 1) / 2, -1, 1))))


def _focals(info, long_side):
    """focal length in pixels of the small copy, the likeliest first"""
    mm = float(info.get('focal') or 0)
    um = camera.pixel_size(info.get('camera') or '') if info.get('is_raw') else None
    mms = ([um * max(info['width'], info['height']) / 1000.0] if um else []) + list(SENSORS)
    return [mm / s * long_side for s in mms]


class _Solver:
    def __init__(self, info, folder, sky):
        self.info, self.folder = info, Path(folder)
        self.w, self.h = info['proxy_width'], info['proxy_height']
        self.sky = cv2.resize(sky, (self.w, self.h), interpolation=cv2.INTER_AREA) > 0.5
        self.cat, self.index = build_index()
        self.f0 = _focals(info, max(self.w, self.h))
        self.sol, self.xy, self.vain = {}, {}, 0

    def stars(self, j):
        if j not in self.xy:
            a = timelapse.read_proxy(self.folder / 'proxies' / self.info['frames'][j]['proxy']).mean(2) * 65535.0
            if self.sky.any():
                a = np.where(self.sky, a, np.median(a[self.sky]))              # lamps are not stars
            self.xy[j] = detect(a.astype(np.float32))
        return self.xy[j]

    def look(self, js):
        """stars of several frames side by side; solving itself is quick"""
        with ThreadPoolExecutor(4) as ex:
            list(ex.map(self.stars, js))

    def solve(self, j):
        if j not in self.sol:
            xy, s = self.stars(j), None
            if len(xy) >= 20:
                for f in self.f0:
                    if self.vain >= HOPELESS:
                        break
                    s = solve_frame(xy[:150], self.w, self.h, f, self.cat, self.index, (-1,), most=TRIES)     # -1: a photo is not mirrored
                    if s and s['stars'] >= MIN_STARS:
                        break
                    s, self.vain = None, self.vain + 1
            if s:
                f = float(np.median([x['f'] for x in self.sol.values() if x] + [s['f']]))
                if abs(s['f'] / f - 1) > 0.05:                                  # another lens than the frames before: chance
                    s = None
                else:
                    self.f0, self.vain = [f], -10 ** 6                          # it can be done: the others are worth their second
            self.sol[j] = s
        return self.sol[j]


def _between(sa, sb, dt):
    """What the camera did from one solution to the next: 'fixed' on its tripod, 'sky' on a tracker, None: neither"""
    A, B = np.array(sa['R']), np.array(sb['R'])
    fixed, sky = _angle(Rz(SID * dt) @ A, B), _angle(A, B)
    if min(fixed, sky) > TOUCHED:
        return None
    return 'fixed' if fixed <= sky else 'sky'


def find(info, folder, sky, log=lambda *_: None):
    """-> {'ok', 'why', 'x', 'y', 'f' (focal length, of the width), 'cuts' (frames the camera had moved at), 'solved'}"""
    frames = info['frames']
    n = len(frames)
    if not all(f.get('date') for f in frames) or float(frames[-1]['time']) <= float(frames[0]['time']):
        return {'ok': False, 'why': 'time'}
    if not float(info.get('focal') or 0) > 0:
        return {'ok': False, 'why': 'lens'}
    t = np.array([float(f['time']) + float(f.get('exp') or 0) / 2 for f in frames])
    s = _Solver(info, folder, sky)
    first = sorted({int(round(x)) for x in np.linspace(0, n - 1, min(n, ANCHORS))})
    s.look(first)
    if sum(bool(s.solve(j)) for j in first) < 2:                               # cloud: look at more of them
        more = [j for j in sorted({int(round(x)) for x in np.linspace(0, n - 1, min(n, 3 * ANCHORS))}) if j not in s.sol]
        s.look(more)
        for j in more:
            s.solve(j)
    good = sorted(j for j, x in s.sol.items() if x)
    if not good:
        return {'ok': False, 'why': 'stars'}

    # neighbours that do not agree: halve the way between them until the frame the camera moved at is found
    spans, todo = [], [(a, b) for a, b in zip(good, good[1:])][::-1]
    while todo:
        a, b = todo.pop()
        how = _between(s.sol[a], s.sol[b], t[b] - t[a])
        if how is None and b - a > 1 and len(s.sol) < MOST:
            mids = sorted(range(a + 1, b), key=lambda j: abs(2 * j - a - b))[:3]
            m = next((j for j in mids if s.solve(j)), None)
            if m is not None:
                todo += [(m, b), (a, m)]
                continue
        spans.append((a, b, how))
    good = sorted(j for j, x in s.sol.items() if x)

    core = _unit(*CORE)
    cam, turn = np.zeros((n, 3)), np.zeros((n, 3, 3))
    lens = [None] * n
    cuts = []

    def seen(i, a, how='fixed'):
        """the core as the camera sees it in frame i, from the solution of frame a"""
        return (Rz(-SID * (t[i] - t[a]) if how == 'fixed' else 0.0) @ core) @ np.array(s.sol[a]['R'])

    def aimed(i, a, how='fixed'):
        """where the camera pointed in frame i, from the solution of frame a: core @ aimed() is seen()"""
        return Rz(SID * (t[i] - t[a]) if how == 'fixed' else 0.0) @ np.array(s.sol[a]['R'])
    tracker = bool(spans) and sum(how == 'sky' for *_, how in spans) > len(spans) / 2
    for i in range(n):
        if i <= good[0] or i >= good[-1]:
            a = good[0] if i <= good[0] else good[-1]
            cam[i], lens[i] = seen(i, a, 'sky' if tracker else 'fixed'), s.sol[a]
            turn[i] = aimed(i, a, 'sky' if tracker else 'fixed')
    for a, b, how in spans:
        k = (a + b) // 2 + 1
        for i in range(a, b + 1):
            u = (i - a) / (b - a)
            if how is None and b - a <= 3:                                     # touched between these two
                cam[i], turn[i] = seen(i, a if i < k else b), aimed(i, a if i < k else b)
            else:                                                              # agreed, or a head that turns slowly
                v = (1 - u) * seen(i, a, how or 'fixed') + u * seen(i, b, how or 'fixed')
                cam[i] = v / np.linalg.norm(v)
                u1, _, u2 = np.linalg.svd((1 - u) * aimed(i, a, how or 'fixed') + u * aimed(i, b, how or 'fixed'))
                turn[i] = u1 @ u2                                              # the rotation between the two
            lens[i] = s.sol[a if i < k else b]
        if how is None and b - a <= 3:
            cuts.append(k if b - a > 1 else b)
    xy = np.array([vec2pix(c[None], s.w, s.h, **lens_of(q))[0] for c, q in zip(cam, lens)])
    xy = (xy + 0.5) / (s.w, s.h)
    usable = (cam[:, 2] > 0.25) & (np.abs(xy - 0.5) < 1.5).all(1)
    inside = usable & (xy > 0).all(1) & (xy < 1).all(1)
    # every frame's place under the sky, for skyband.py: also when the core itself is out of sight
    sky_of = {'R': [[round(float(v), 7) for v in m.ravel()] for m in turn], 'lens': [{k: float(v) for k, v in lens_of(q).items()} for q in lens]}
    if not inside.any():
        return {'ok': False, 'why': 'outside', 'solved': len(good), **sky_of}
    k = np.arange(n)
    xy = np.stack([np.interp(k, k[usable], xy[usable, c]) for c in (0, 1)], 1)     # far outside: wait at the side it left by
    if cuts:
        where = ', '.join(str(c + 1) for c in cuts)
        log(f'   máy ảnh bị dịch ở khung {where}: khung hình bám theo vị trí mới')
    return {'ok': True, 'why': '', 'x': [round(float(v), 6) for v in xy[:, 0]], 'y': [round(float(v), 6) for v in xy[:, 1]],
            'f': float(np.median([s.sol[j]['f'] for j in good])) / s.w, 'cuts': sorted(set(cuts)),
            'solved': len(good), 'inside': int(inside.sum()), **sky_of}


def _key(info):
    what = [VERSION, info['proxy_width'], info['proxy_height'], info.get('focal'),
            [(f['name'], f['time'], f.get('exp')) for f in info['frames']]]
    return hashlib.sha1(json.dumps(what).encode()).hexdigest()[:16]


def core_path(meta_path, mask_path, info=None, log=lambda *_: None, turns=False):
    """find(), or what it found last time for the same frames. turns: 'R' and 'lens' of every frame are needed too (older answers lack them)"""
    meta_path = Path(meta_path)
    info = info or json.loads(meta_path.read_text(encoding='utf-8'))
    kept, key = meta_path.parent / 'core_path.json', _key(info)
    try:
        out = json.loads(kept.read_text(encoding='utf-8'))
        if out.get('key') == key and not (turns and 'R' not in out and out.get('why') in ('', 'outside')):
            return out
    except (OSError, ValueError, AttributeError):
        pass
    out = {**find(info, meta_path.parent, nightscape.load_mask(mask_path), log), 'key': key}
    try:
        tmp = kept.with_suffix(f'.{os.getpid()}.tmp')
        tmp.write_text(json.dumps(out), encoding='utf-8')
        os.replace(tmp, kept)
    except OSError:                                                            # a full or locked disk: found again next time
        pass
    return out


def say(core):
    """why the core cannot be followed, or ''"""
    return '' if core.get('ok') else WHY.get(core.get('why'), WHY['stars'])
