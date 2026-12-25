"""The Milky Way in a timelapse: one mask and one measured light for the whole film, that drift with the sky.

The camera stands still and the sky turns, so a mask drawn on one photo is wrong on the next. Here the band is measured on a map of
the sky itself (galactic longitude and latitude) from a dozen of the darkest frames, the way mwlayers.py does it for one picture,
and laid into every frame by where the camera pointed (skytrack.py). Measured once, it cannot flicker, and it holds the light of
many frames, so the sliders bring up the band and not its noise:

  frame + mask * seen * (how much * the band's own light)

'seen' is how much of the band shows through at that place and time: nothing where a cloud passes in front.
All of it is kept beside timelapse.json (sky_band.npz). With every slider at 0 nothing is read and nothing changes."""
import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d

from . import milkyway, mwlayers, nightscape, skytrack, timelapse
from .widesolve import pix2vec

VERSION = 1
SLIDERS = ('mw', 'mw_detail', 'mw_sat')
STEP = .15                       # degrees between two points of the map
HIGH = 36.0                      # degrees from the galactic plane it reaches to
FRAMES = 14                      # photos it is measured on
WIDE = 960                       # width they are measured at
GRID = 160                       # width of the grid the map is looked up on in a frame
SEEN = 96                        # width at which it is told how much of the band shows through
LIFT, COLOUR, RELIEF = 2.2, 1.6, 2.2          # what the sliders do at the far right, times the light of the band
LEAST = .3                       # of its light a point keeps, whatever the sliders say
WHY = {**skytrack.WHY, 'outside': 'Dải Ngân Hà không nằm trong khung hình của bộ ảnh này',
       'faint': 'không tách được Dải Ngân Hà khỏi nền trời trong bộ ảnh này'}
_z = milkyway.POLE / np.linalg.norm(milkyway.POLE)
_x = skytrack._unit(*skytrack.CORE)
_x = _x - _z * (_x @ _z)
_x = _x / np.linalg.norm(_x)
GAL = np.stack([_x, np.cross(_z, _x), _z], 1)                                   # equatorial @ GAL = galactic x, y, z


def moved(p):
    return any(abs(float(p.get(k) or 0)) > 1e-6 for k in SLIDERS)


def _lb(turn, info, i, gw, gh):
    """galactic longitude (-180..180) and latitude of a gw x gh grid over frame i, degrees"""
    w, h = info['proxy_width'], info['proxy_height']
    y, x = np.mgrid[0:gh, 0:gw].astype(np.float64)
    p = np.stack([(x.ravel() + .5) / gw * w - .5, (y.ravel() + .5) / gh * h - .5], 1)
    v = pix2vec(p, w, h, **turn['lens'][i]) @ np.reshape(turn['R'][i], (3, 3)).T @ GAL
    lat = np.degrees(np.arcsin(np.clip(v[:, 2], -1, 1)))
    lon = np.degrees(np.arctan2(v[:, 1], v[:, 0]))
    return lon.reshape(gh, gw).astype(np.float32), lat.reshape(gh, gw).astype(np.float32)


def _to_map(turn, info, i, l0, nl, nb):
    """-> for every point of the map its place in frame i, 0..1 of the width and height; outside: -1"""
    from .widesolve import vec2pix
    w, h = info['proxy_width'], info['proxy_height']
    b, a = np.mgrid[0:nb, 0:nl].astype(np.float64)
    a, b = np.radians(l0 + a.ravel() * STEP), np.radians(-HIGH + b.ravel() * STEP)
    v = np.stack([np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), np.sin(b)], 1) @ GAL.T @ np.reshape(turn['R'][i], (3, 3))
    q = (vec2pix(v, w, h, **turn['lens'][i]) + .5) / (w, h)
    q[(v[:, 2] < .1) | (q < 0).any(1) | (q > 1).any(1)] = -1
    return q.astype(np.float32).reshape(nb, nl, 2)


def _starless(a):
    """The frame without its stars: what is left is smooth at the size of a star, and that is all that is measured here"""
    m = np.float32(cv2.medianBlur(np.ascontiguousarray(a.astype(np.float32)), 5))
    for _ in range(2):
        m = cv2.medianBlur(np.minimum(a, m) if _ == 0 else m, 5)
    return m


def _one(folder, info, turn, i, sky, ev0):
    """What a frame says: (light of the band alone, its mask before it is softened, where it is worth something), on the frame"""
    a = timelapse.read_proxy(folder / 'proxies' / info['frames'][i]['proxy']) * np.float32(2.0 ** (ev0 - (info['frames'][i].get('ev') or ev0)))
    H = round(WIDE * a.shape[0] / a.shape[1])
    a = cv2.resize(a, (WIDE, H), interpolation=cv2.INTER_AREA)
    S = cv2.resize(sky, (WIDE, H), interpolation=cv2.INTER_AREA)
    sl, u = _starless(a), WIDE / mwlayers.WORK
    lat = cv2.resize(_lb(turn, info, i, 96, max(8, round(96 * H / WIDE)))[1], (WIDE, H), interpolation=cv2.INTER_CUBIC)
    near = 1 - mwlayers._sm(np.abs(lat), 11, 24)
    up = cv2.distanceTransform((S >= .5).astype(np.uint8), cv2.DIST_L2, 5)
    if (S < .5).any():
        near = near * mwlayers._sm(up / H, .01, .12)
    near = (near * S).astype(np.float32)
    if near.mean() < .01:
        return None
    model = mwlayers.sky_surface(sl, S, near, np.maximum(a - sl, 0).mean(2))
    if model is None:
        return None
    raw = np.maximum(sl.mean(2), 1e-6)
    r = mwlayers._gm(raw, S, 8 * u) / np.maximum(model[0].mean(2), 1e-6)
    near = (near * mwlayers._sm(r, .4, .7) * (1 - mwlayers._sm(r, 3.5, 5))).astype(np.float32)
    band = mwlayers._band(sl, S, near, lat, model, u)
    clear = cv2.erode((S > .99).astype(np.uint8), np.ones((9, 9), np.uint8))
    if (S < .5).any():
        clear = clear * (up / H > .03)
    return (sl - model[0]).astype(np.float32), band, clear.astype(np.float32)


def _measure(info, folder, sky, turn, log):
    frames = info['frames']
    n, ev = len(frames), [f.get('ev') for f in frames]
    ev0 = float(np.median([e for e in ev if e is not None])) if any(e is not None for e in ev) else 0.0
    dark = np.array([f['lum_sky'] * 2.0 ** (ev0 - (e if e is not None else ev0)) for f, e in zip(frames, ev)])
    # dusk, dawn and the Moon hide the band: the darker half of the night, spread over the film
    gh = max(8, round(GRID * info['proxy_height'] / info['proxy_width']))
    inside = np.array([np.mean(np.abs(_lb(turn, info, i, 24, 16)[1]) < 12) for i in range(n)])
    if inside.max() < .03:
        return {'why': 'outside'}
    fit = np.flatnonzero((dark <= 1.35 * np.percentile(dark, 20)) & (inside > .3 * inside.max()))
    if len(fit) == 0:
        return {'why': 'faint'}
    pick = sorted({int(fit[int(round(k))]) for k in np.linspace(0, len(fit) - 1, min(len(fit), FRAMES))})
    # the part of the band the film ever shows
    lon = np.concatenate([_lb(turn, info, i, 24, 16)[0][np.abs(_lb(turn, info, i, 24, 16)[1]) < HIGH] for i in range(0, n, max(1, n // 12))] or [np.zeros(1)])
    mid = float(np.degrees(np.angle(np.exp(1j * np.radians(lon)).mean())))
    off = (lon - mid + 180) % 360 - 180
    l0, l1 = mid + float(off.min()) - 4, mid + float(off.max()) + 4
    nl, nb = int((l1 - l0) / STEP) + 1, int(2 * HIGH / STEP) + 1

    def work(i):
        got = _one(folder, info, turn, i, sky, ev0)
        if got is None:
            return None
        q = _to_map(turn, info, i, l0, nl, nb)
        own, band, clear = got
        H, W = band.shape
        at = lambda x: cv2.remap(x, q[..., 0] * W - .5, q[..., 1] * H - .5, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)  # noqa: E731
        k = (at(clear) > .9) & (q[..., 0] >= 0)
        return np.where(k[..., None], at(own), np.nan).astype(np.float32), np.where(k, at(band), np.nan).astype(np.float32)
    with ThreadPoolExecutor(3) as ex:
        got = [x for x in ex.map(work, pick) if x is not None]
    if not got:
        return {'why': 'faint'}
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', RuntimeWarning)                            # places no frame saw
        own, band = np.nanmedian([x[0] for x in got], 0), np.nanmedian([x[1] for x in got], 0)     # a cloud or a plane is in few of them
    k = np.isfinite(band).astype(np.float32)
    own, band = np.nan_to_num(own), np.nan_to_num(band)
    if k.mean() < .01 or float((band > .5).mean()) < .002:
        return {'why': 'faint'}
    # softened as the band of a single picture is (mwlayers._feather), in degrees here
    on = (band > .5).astype(np.uint8)
    soft = float(np.clip(.95 * cv2.distanceTransform(on, cv2.DIST_L2, 5).max() * STEP, 4., 9.)) / STEP
    b = mwlayers._gm(band, k, soft)
    b = b / np.hypot(mwlayers._gm(b, band * k + 1e-4, soft), .14 * max(float(b.max()), 1e-3))
    own = np.stack([mwlayers._gm(own[..., c], k, .25 / STEP) for c in range(3)], 2)
    edge = mwlayers._sm(mwlayers._gm(k, np.ones_like(k), 1.5 / STEP), .02, .5)       # where the film never looked nothing is known
    own = np.where(k[..., None] > 0, own, np.stack([mwlayers._gm(own[..., c], k, 3 / STEP) for c in range(3)], 2)) * edge[..., None]
    b = np.clip(b, 0, 1) * (1 - mwlayers._sm(np.abs(np.linspace(-HIGH, HIGH, nb)), 22, 34))[:, None]
    log(f'   Dải Ngân Hà: đo trên {len(got)} khung tối nhất')
    return {'own': own.astype(np.float32), 'band': b.astype(np.float32), 'l0': l0, 'ev0': ev0, 'gh': gh}


class Band:
    """The band of a timelapse, ready to be laid into its frames. ok, why: could it be found"""

    def __init__(self, meta_path, mask_path, info=None, log=lambda *_: None):
        self.meta_path = Path(meta_path)
        self.info = info or json.loads(self.meta_path.read_text(encoding='utf-8'))
        self.turn = skytrack.core_path(self.meta_path, mask_path, self.info, log, turns=True)
        self.ok, self.why = 'R' in self.turn, self.turn.get('why') or ''
        if not self.ok:
            return
        sky = nightscape.load_mask(mask_path)
        kept = self.meta_path.parent / 'sky_band.npz'
        mark = cv2.resize(sky, (64, 43), interpolation=cv2.INTER_AREA)
        key = hashlib.sha1(f"{VERSION}{self.turn['key']}{np.uint8(mark * 20).tobytes().hex()}".encode()).hexdigest()[:16]
        d = self._kept(kept, key)
        if d is None:
            d = _measure(self.info, self.meta_path.parent, sky, self.turn, log)
            if 'own' in d:
                d['fine'] = self._fine(d['own'])
                self._take(d)
                d['seen'] = self._through(self.meta_path.parent, sky)
            self._keep(kept, key, d)
        self.ok, self.why = 'own' in d, str(d.get('why') or '')
        if self.ok:
            self._take(d)

    def _take(self, d):
        self.own, self.band, self.fine, self.l0, self.ev0 = d['own'], d['band'], d['fine'], float(d['l0']), float(d['ev0'])
        self.gh, self.seen = int(d['gh']), d.get('seen')

    @staticmethod
    def _fine(own):
        """lanes and star clouds against the glow they lie in"""
        return (own - cv2.GaussianBlur(own, (0, 0), 2.5 / STEP)).astype(np.float32)

    @staticmethod
    def _kept(file, key):
        try:
            with np.load(file) as z:
                if str(z['key']) != key:
                    return None
                if 'own' not in z:
                    return {'why': str(z['why'])}
                own = z['own'].astype(np.float32) * float(z['unit'])
                return {'own': own, 'fine': Band._fine(own), 'band': z['band'].astype(np.float32) / 255, 'seen': z['seen'].astype(np.float32) / 100,
                        **{k: z[k][()] for k in ('l0', 'ev0', 'gh')}}
        except (OSError, ValueError, KeyError, EOFError):
            return None
        except Exception:  # noqa: BLE001 - half a file: measured again
            return None

    @staticmethod
    def _keep(file, key, d):
        if 'own' in d:
            unit = max(float(np.abs(d['own']).max()), 1e-9)
            d = {'own': np.float16(d['own'] / unit), 'unit': unit, 'band': np.uint8(d['band'] * 255 + .5), 'seen': np.uint8(np.clip(d['seen'], 0, 2) * 100 + .5),
                 'l0': d['l0'], 'ev0': d['ev0'], 'gh': d['gh']}
        tmp = file.with_name(f'{file.stem}.{os.getpid()}.tmp.npz')
        try:
            np.savez_compressed(tmp, key=key, **d)
            os.replace(tmp, file)
        except OSError:                                                         # a full or locked disk: measured again next time
            tmp.unlink(missing_ok=True)

    # ---------- a frame
    def _grid(self, i, gw):
        gh = max(4, round(gw * self.info['proxy_height'] / self.info['proxy_width']))
        lon, lat = _lb(self.turn, self.info, i, gw, gh)
        return ((lon - self.l0) % 360) / STEP, (lat + HIGH) / STEP

    @staticmethod
    def _grow(x, w, h):
        """a map of places at another size: places run on evenly, so this is exact enough and quick"""
        return cv2.resize(x.astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)

    def _lay(self, maps, i, w, h):
        """maps over the sky -> as frame i shows them, w x h"""
        x, y = self._grid(i, GRID)
        jump = float(np.ptp(x)) > 300 / STEP                                    # the seam of the map runs through: no blending across it
        x, y = (x, y) if (w, h) == x.shape[::-1] else self._grid(i, w) if jump and w <= 1400 else (self._grow(x, w, h), self._grow(y, w, h))
        return [cv2.remap(m, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0) for m in maps]

    def _through(self, folder, sky):
        """How much of the band shows in every frame, on a small grid: the light of the frame goes up and down with that of the band
        where it is seen, and does not where a cloud, dawn or the Moon hides it. Evened out over a few frames, so nothing blinks"""
        n = len(self.info['frames'])
        w, h = SEEN, max(4, round(SEEN * self.info['proxy_height'] / self.info['proxy_width']))
        S = (cv2.resize(sky, (w, h), interpolation=cv2.INTER_AREA) > .99).astype(np.float32)
        far, near = .11 * w, .07 * w

        def work(i):
            f = self.info['frames'][i]
            a = timelapse.read_proxy(folder / 'proxies' / f['proxy']).mean(2)
            a = cv2.medianBlur(cv2.resize(a, (4 * w, 4 * h), interpolation=cv2.INTER_AREA), 5)
            a = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA) * np.float32(2.0 ** (self.ev0 - (f.get('ev') or self.ev0)))
            m = cv2.resize(self._lay([self.own.mean(2)], i, 4 * w, 4 * h)[0], (w, h), interpolation=cv2.INTER_AREA)
            a, m = (x - mwlayers._gm(x, S, far) for x in (a, m))
            return mwlayers._gm(a * m, S, near) * mwlayers._gm(S, np.ones_like(S), near), mwlayers._gm(m * m, S, near) * mwlayers._gm(S, np.ones_like(S), near)
        with ThreadPoolExecutor(4) as ex:
            got = list(ex.map(work, range(n)))
        am, mm = (gaussian_filter1d(np.stack([g[k] for g in got]), 3.0, axis=0, mode='nearest') for k in (0, 1))
        floor = .05 * float(np.percentile(mm.max((1, 2)), 90)) + 1e-20
        whole = np.clip(am.sum((1, 2)) / np.maximum(mm.sum((1, 2)), 1e-20), 0, 1.2)[:, None, None]      # where the band has no shape, the frame decides
        return np.clip((am + floor * whole) / (mm + floor), 0, 1.2).astype(np.float32)

    def mask(self, i, sky):
        """the band in frame i, 0..1, as large as sky (1 = sky): what the sliders reach"""
        h, w = sky.shape[:2]
        return np.clip(self._lay([self.band], i, w, h)[0], 0, 1) * sky

    def add(self, x, i, sky, p, gain=1.0):
        """x: frame i, linear -> with the band as the sliders want it. gain: per colour, what was done to x since it was read"""
        if not moved(p):
            return x
        h, w = x.shape[:2]
        s = min(1.0, timelapse.PROXY_WIDTH / w)
        sw, sh = max(1, round(w * s)), max(1, round(h * s))
        own, fine, band = self._lay([self.own, self.fine, self.band], i, sw, sh)
        lift, colour, relief = float(p.get('mw') or 0), float(p.get('mw_sat') or 0), float(p.get('mw_detail') or 0)
        lift = LIFT * lift if lift > 0 else lift
        light = np.maximum(own, 0)
        more = lift * light + (RELIEF if relief > 0 else 1.) * relief * fine
        if colour:
            grey = light.mean(2, keepdims=True)
            more = more + (COLOUR if colour > 0 else 1.) * colour * (1 + max(lift, -1.)) * (light - grey)
        k = np.clip(band, 0, 1) * cv2.resize(self.seen[i], (sw, sh), interpolation=cv2.INTER_CUBIC)
        f = self.info['frames'][i]
        more = more * k[..., None] * np.float32(2.0 ** ((f.get('ev') or self.ev0) - self.ev0)) * np.asarray(gain, np.float32)
        if (sw, sh) != (w, h):
            more = cv2.resize(more, (w, h), interpolation=cv2.INTER_LINEAR)
        S = sky if sky.ndim == 3 else sky[..., None]
        return np.maximum(x + more.astype(np.float32) * S, np.minimum(x, LEAST * x))


def say(band):
    """why the band cannot be adjusted, or ''"""
    return '' if band.ok else WHY.get(band.why, WHY['stars'])
