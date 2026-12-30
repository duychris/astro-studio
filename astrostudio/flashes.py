"""Light that comes into a few frames of a fixed-tripod run only: a torch on the grass, a head lamp in front of the tree, a car.

The land of such a run is the mean of all frames, and a mean takes everything in: one frame with a torch in it is fifty times
brighter than the others and lit the whole land of the picture (OPPO Find X9 Ultra, 2026-12-25: trunk 30 % too bright, grass 60 %).
A trail picture keeps the brightest moment of every point, so there a lamp stays as a blob.

Small maps of all frames are made first. A block that is brighter than in the frames shortly before and after is left out of that
frame, and of that frame only; so is, for the land, a block that shows something else than most of the run (a tent put up anew).
The rest of the frame counts as before: no frame is dropped, no colour or brightness is changed. What was left out is not lost for
the user, the layer of light painting still has it."""
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

from .trails import _sm

BLOCK = 32                      # pixels of the photo in one point of a map
NEAR = 7                        # frames before and after that a frame is compared with
LIT = (.18, .4)                 # so much more light than they have: from here on it counts less, from there on not at all
OTHER = (.2, .4)                # and so far from the middle of the whole run: something was moved
SPOT = .01                      # of the picture: as much light makes a frame worth a word
ALIVE = (.05, .12)              # what changes by so much from one frame to the next few, all night long: fog over a town, not a lamp
OFTEN = (.25, .45)              # nor is what stands out in so many of the frames
LEAST = 7                       # frames; with fewer nobody knows which one is the odd one


def small(a, at):
    """a: bare readings h x w, at: the colour of each (raw.read) -> 6 x H x W: for R, G, B the middle of every block and its dark
    end. Stars change neither; light on thin branches in front of the sky lifts the dark end"""
    n, out = len(at), []
    b = max(1, BLOCK // n)
    for c in range(3):
        y, x = np.argwhere(at == c)[0]
        g = a[y::n, x::n]
        h, w = g.shape[0] // b, g.shape[1] // b
        q = g[:h * b, :w * b].reshape(h, b, w, b).transpose(0, 2, 1, 3).reshape(h, w, -1)
        q = np.partition(q, (q.shape[-1] // 10, q.shape[-1] // 2), -1)
        out += [q[..., q.shape[-1] // 2], q[..., q.shape[-1] // 10]]
    h, w = min(o.shape[0] for o in out), min(o.shape[1] for o in out)
    return np.stack([o[:h, :w] for o in out]).astype(np.float32)


def look(files, tell=lambda *_: None):
    """RAW files -> their maps, n x 6 x H x W, or None when one cannot be read"""
    from . import raw
    done = []

    def one(f):
        a = small(*raw.read(f))
        done.append(1)
        tell(len(done), len(files))
        return a
    try:
        with ThreadPoolExecutor(4) as pool:
            maps = list(pool.map(one, files))
        return np.stack(maps)
    except (OSError, ValueError):
        return None


def _still(m, floor):
    """H x W, 1 where the scene keeps still but for a few frames, 0 where it is always on the move (drifting fog, clouds lit from
    below): there every frame is brighter than its neighbours somewhere, and left out block by block the fog gets square holes
    (Nikon D4 above a town, 2026-12-26). Measured on patches of blocks, the grain of a single one is as large"""
    q = np.log(m[:, ::2] + floor[:, ::2])
    k = min(NEAR - 1, len(q) // 2)
    d = q[k:] - q[:-k]
    d -= np.median(d, (2, 3), keepdims=True)
    d = np.stack([[cv2.GaussianBlur(x, (0, 0), 2) for x in f] for f in d])
    return 1 - cv2.GaussianBlur(cv2.dilate(_sm(np.median(np.abs(d), 0).max(0), *ALIVE).astype(np.float32), np.ones((5, 5), np.uint8)), (0, 0), 1.5)


def _around(m, i):
    """what the frames before and after show; always as many frames on both sides as there are"""
    lo = int(np.clip(i - NEAR, 0, max(0, len(m) - 2 * NEAR - 1)))
    return np.median(m[lo:lo + 2 * NEAR + 1], 0)


def veil(maps, lit, black=0.):
    """A lamp in the mist in front of the camera lays an even light over the sky: it lifts the dark and the middle of a block alike,
    while light on grass or a branch goes with what it falls on. An even light can be taken off, and the stars of that frame stay
    (left out, two such frames cut every trail in two; where the map had a hole the lamp came through as an orange patch: Nikon D4,
    2026-12-26). -> (for every frame None or 3 x H x W, the light to take off; lit without what is dealt with by that)"""
    m, off, lit = np.maximum(maps - np.float32(black), 1), [None] * len(maps), lit.copy()
    soft = lambda x: np.stack([cv2.GaussianBlur(c, (0, 0), 1) for c in x])  # noqa: E731
    for i in np.flatnonzero((lit > .5).mean((1, 2)) > SPOT):
        near = _around(m, i)
        d, usual = soft(m[i] - near), soft(near)
        mid, dark = d[::2], d[1::2]
        rise = (mid / usual[::2]).max(0)
        k = (dark.sum(0) / np.maximum(mid.sum(0), 1e-3)).astype(np.float32)
        even = _sm(k, .7, .85) * (1 - _sm(k, 1.2, 1.4)) * (mid.sum(0) > 0)
        even = cv2.GaussianBlur(cv2.erode(even.astype(np.float32), np.ones((3, 3), np.uint8)), (0, 0), .8)
        off[i] = (np.maximum(mid, 0) * even * _sm(rise, .04, .12)).astype(np.float32)
        lit[i] *= 1 - even
    return off, lit


def find(maps, black=0., grain=False):
    """-> (lit, other), each n x H x W, 0..1: light the frames around do not have; something else than in most of the run.
    None: too few frames to tell. grain: small blocks of dark land jump about by themselves, light has to stand out of that too"""
    n = len(maps)
    if n < LEAST:
        return None
    m = np.maximum(maps - np.float32(black), 1)
    floor = np.float32(.02 * np.median(m[:, ::2], (0, 2, 3)))                    # of the readings: what is darker is noise
    floor = np.repeat(floor, 2)[None, :, None, None]
    lit, near = np.zeros((n, *m.shape[2:]), np.float32), np.empty_like(m)
    for i in range(n):
        near[i] = _around(m, i)
        d = (m[i] - near[i]) / (near[i] + floor[0])
        lit[i] = np.max([cv2.GaussianBlur(x, (0, 0), .8) for x in d], 0)
    if grain:
        mid = np.median(lit, 0)
        lit = np.maximum(lit - mid - 4 * 1.4826 * np.median(np.abs(lit - mid), 0), 0) * (lit > LIT[0])
    usual = np.median(m, 0)
    q = (near[:, ::2] + floor[:, ::2]) / (usual[::2] + floor[0, ::2])
    q /= np.maximum(np.median(q, (2, 3), keepdims=True), 1e-6)                   # the night itself grows lighter or darker
    other = np.abs(np.log(np.maximum(q, 1e-6))).max(1)
    grow = np.ones((3, 3), np.uint8)
    lit, other = _sm(lit, *LIT), _sm(np.stack([cv2.GaussianBlur(x, (0, 0), .8) for x in other]), *OTHER)
    still = _still(m, floor)
    lit = lit * still * (1 - _sm(cv2.GaussianBlur((lit > .5).mean(0).astype(np.float32), (0, 0), 1), *OFTEN))
    return tuple(np.stack([cv2.dilate(x.astype(np.float32), grow) for x in a]) for a in (lit, other * still))


def full(a, shape, turn=0):
    """a map at the size of the photo; the last blocks reach to its edge. turn: quarter turns the photo had since it was read"""
    h, w = shape[1::-1] if turn % 2 else shape[:2]
    b = BLOCK
    M = np.array([[1 / b, 0, .5 / b - .5], [0, 1 / b, .5 / b - .5]], np.float32)
    a = cv2.warpAffine(a.astype(np.float32), M, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    return np.ascontiguousarray(np.rot90(a, turn)) if turn else a


class Mean:
    """mean of frames in which every block has its own weight. The weights are added up small, the light at full size"""

    def __init__(self, turn=0, flip=False):
        """turn: see full(); flip: the frames are FITS files, last row first"""
        self.sum, self.weight, self.n, self.turn, self.flip = None, 0., 0, turn, flip

    def _full(self, w):
        shape = self.sum.shape
        planes = len(shape) == 3 and shape[0] < 5                                 # a FITS has its colours first
        k = full(w, shape[1:] if planes else shape, self.turn)
        k = k[::-1] if self.flip else k
        return k if len(shape) == 2 else k[None] if planes else k[..., None]

    def add(self, f, out=None):
        """out: what to leave out of this frame, a map 0..1, or None"""
        if self.sum is None:
            self.sum = np.zeros_like(f, np.float32)
        if out is None or not out.any():
            self.sum += f
            self.n += 1
        else:
            w = np.maximum(1 - out, 1e-4)
            self.sum += f * self._full(w)
            self.weight = self.weight + w
        return self

    def result(self):
        return self.sum / (np.float32(max(self.n, 1)) if np.ndim(self.weight) == 0 else self._full(self.weight + self.n))


def joined(parts):
    """several Mean, each over a part of the frames -> the mean of all"""
    a = parts[0]
    for b in parts[1:]:
        a.sum += b.sum
        a.weight, a.n = a.weight + b.weight, a.n + b.n
    return a.result()


def note(lit, log):
    some = int(((lit > .5).mean((1, 2)) > SPOT).sum())
    if some:
        log(f'   {some} tấm có đèn rọi vào cảnh: chỉ bỏ phần bị sáng, phần còn lại vẫn dùng')


def for_land(files, log, grain=False, own_black=False):
    """RAW files in any order -> {file: what stays out of the land of this frame}; {} when there is nothing, or no telling.
    grain: see find(); without it land hardly above black looked lit in 41 of 45 frames without any lamp (Fuji X-T5, 2026-12-26). own_black: see camera.raw_black"""
    from . import camera
    if len(files) < LEAST:
        return {}
    try:
        t = [camera.read_exif(f).get('date') or '' for f in files]
    except OSError:
        return {}
    files = [f for _, f in sorted(zip(t, files), key=lambda v: (v[0], str(v[1])))]
    maps = look(files)
    found = None if maps is None else find(maps, camera.raw_black(files[0], own_black) or 0., grain)
    if found is None:
        return {}
    note(found[0], log)
    return {f: q for f, q in zip(files, np.maximum(*found)) if q.any()}


def land_mean(files, left, out):
    """frames.average() without rejection, but every frame without what is lit in it. files: calibrated FITS, in the order of left"""
    from . import frames

    def total(part):
        acc = Mean(flip=True)
        for f, q in part:
            acc.add(frames.load(f)[0], q)
        return acc
    first, hdr = frames.load(files[0])
    pairs, k = list(zip(files, left)), min(3, len(files), frames._workers(first.size, 4))
    with ThreadPoolExecutor(k) as pool:
        a = joined(list(pool.map(total, (pairs[i::k] for i in range(k)))))
    hdr['STACKCNT'] = len(files)
    frames.save(out, a, hdr, whole=False)


class Steady:
    """The same for a video ('drop_lamps' of timelapse_finish): where a lamp lit the land of a frame, that part of the land is shown
    as it was in a frame close by. The sky of the frame stays; a trail of stars does not take the lamp in either.
    beam: the light that shines up from the land into the sky goes too, and so do lit twigs in front of it (see _sky).
    meta_path: timelapse.json of the run. The maps are made from its proxies once and kept beside them"""
    GRID = 128                                      # blocks along the longer side

    def __init__(self, meta_path, info, sky, gone=(), beam=False):
        """sky: 1 = sky, any size; gone: frames that are not shown, they lend nothing"""
        self.dir, self.frames, self.beam = Path(meta_path).parent, info['frames'], beam
        self.lit = self._maps(info)
        n = 0 if self.lit is None else len(self.lit)
        area = [float((q > .5).mean()) for q in self.lit] if n else []
        self.on = {i for i in range(n) if .001 < area[i] < .5}                       # over half of the picture: the night itself, a cloud
        self._land = land = 1 - cv2.resize(sky.astype(np.float32), self.lit.shape[:0:-1], interpolation=cv2.INTER_AREA) if n else 0
        self.borrow(gone)

    def borrow(self, gone=()):
        """who lends to whom. gone: see __init__"""
        n, land = 0 if self.lit is None else len(self.lit), self._land
        self.gone, self.lender = frozenset(gone), {}                                # frame with a lamp on its land -> the one that lends
        for i in sorted(self.on):
            if float(((self.lit[i] > .5) & (land > .5)).mean()) < .001:
                continue
            want = max(float(self.lit[i].sum()), 1e-6)
            near = sorted((j for j in range(n) if j != i and j not in gone), key=lambda j: (abs(j - i), j > i))
            both = {j: float((self.lit[j] * self.lit[i]).sum()) / want for j in near}
            j = next((j for most in (.02, .1) for j in near if both[j] < most), None)          # dark where this one is lit
            if j is not None:
                self.lender[i] = j

    def _maps(self, info):
        from . import timelapse
        kept = self.dir / 'lamps.npz'
        key = '|'.join(['3', str(self.GRID), str(NEAR), *(str(f['name']) for f in self.frames)])
        try:
            with np.load(kept) as z:
                if str(z['key']) == key:
                    return z['lit'].astype(np.float32) / 255 if z['lit'].size else None
        except (OSError, ValueError, KeyError):
            pass
        b = max(8, round(max(info['proxy_width'], info['proxy_height']) / self.GRID))

        def one(f):
            a = timelapse.read_proxy(self.dir / 'proxies' / f['proxy']) * np.float32(2. ** -float(f.get('ev') or 0))
            h, w = a.shape[0] // b, a.shape[1] // b
            q = np.sort(a[:h * b, :w * b].reshape(h, b, w, b, 3).transpose(0, 2, 4, 1, 3).reshape(h, w, 3, -1), -1)
            return np.stack([q[..., c, k] for c in range(3) for k in (q.shape[-1] // 2, q.shape[-1] // 10)])
        with ThreadPoolExecutor(4) as pool:
            maps = np.stack(list(pool.map(one, self.frames)))
        maps *= np.float32(1e4 / max(float(np.median(maps[:, ::2])), 1e-9))           # find() counts in readings of a sensor
        level = np.median(maps[:, ::2], (1, 2, 3), keepdims=True)
        found = [find(m, grain=True) for m in (maps, maps * (np.median(level) / np.maximum(level, 1e-3)).astype(np.float32))]
        # a frame that is brighter all over flickers, no lamp does that: only what stands out by itself and against its own frame
        lit = np.zeros(0, np.uint8) if found[0] is None else (np.minimum(found[0][0], found[1][0]) * 255 + .5).astype(np.uint8)
        try:
            tmp = self.dir / f'lamps.{os.getpid()}.npz'
            np.savez_compressed(tmp, key=key, lit=lit)
            os.replace(tmp, kept)
        except OSError:                                                             # a full or locked disk: made again next time
            pass
        return lit.astype(np.float32) / 255 if lit.size else None

    def hide(self, i, shape):
        """0..1, h x w: what a lamp lit in frame i; None: nothing"""
        return cv2.resize(self.lit[i], shape[1::-1], interpolation=cv2.INTER_LINEAR) if i in self.on else None

    def mend(self, i, a, other, sky):
        """a: frame i, linear, other: the frame that lends, both as shot; sky: 1 = sky"""
        hide = self.hide(i, a.shape)
        w = (hide * (1 - sky))[..., None].astype(np.float32)
        ev = [float(self.frames[k].get('ev') or 0) for k in (i, self.lender[i])]
        b = other * np.float32(2. ** (ev[0] - ev[1]))
        out = a + (b - a) * w
        if self.beam:
            thin, near = self._sky(a, b, hide, sky)
            if thin is not None:
                out += (b * near - a) * (hide * thin)[..., None]
        return out

    WORK = 1024                                     # px along the longer side: a beam and its surroundings are measured on a copy of this size

    def _sky(self, a, b, hide, sky):
        """a: the frame, b: the one that lends, as bright. -> (0..1, h x w: how much of the sky is to be mended, or None: nothing;
        how much brighter the sky of a is than that of b, for each colour).
        Twigs are too thin for the outline of the land: near it a lit place is mended as far as it is brighter than in the frame that
        lends. A beam that goes on from there goes as a whole: cut off above the twigs it would end in the air. A cloud never becomes
        twice as bright from one frame to the next, so what does is a beam. The clear sky around says how bright the mended sky has to
        be, and its tint: the lamp or drifting cloud may have changed all of it a little."""
        h, w = a.shape[:2]
        s = min(1., self.WORK / max(h, w))
        W, H = max(16, round(w * s)), max(16, round(h * s))
        fit = lambda x, at=(W, H): cv2.resize(x.astype(np.float32), at, interpolation=cv2.INTER_AREA)  # noqa: E731
        A, B, lit, ground = fit(a), fit(b), fit(hide), 1 - fit(sky)
        gh, gw = self.lit.shape[1:]
        soft = lambda x: cv2.GaussianBlur(x @ np.float32([.25, .5, .25]), (0, 0), max(1.2 * W / 1024, .6))  # noqa: E731
        p, q = soft(A), soft(B)
        q = np.maximum(q, max(.02 * float(np.median(q)), 1e-7))
        clear = (ground < .02) & (lit < .02)
        up = float(np.clip(np.median(p[clear] / q[clear]), .5, 8)) if clear.sum() > 200 else 1.
        cell = lambda n: cv2.getStructuringElement(cv2.MORPH_RECT, (2 * n + 1,) * 2)  # noqa: E731
        near = cv2.dilate(fit((ground > .3).astype(np.float32), (gw, gh)), cell(10)) > 0
        hot = fit((p > 2 * up * q).astype(np.float32), (gw, gh)) > .5
        n, part = cv2.connectedComponents(hot.astype(np.uint8), connectivity=4)
        starts = np.setdiff1d(np.unique(part[near & hot]), [0])
        beam = cv2.dilate(np.isin(part, starts).astype(np.uint8), cell(4)) > 0
        reach = cv2.GaussianBlur((near | beam).astype(np.float32), (0, 0), 1)
        reach = cv2.resize(reach, (W, H), interpolation=cv2.INTER_LINEAR)
        thin = np.where(reach > .004, reach * _sm(p / (q * up), 1.2, 1.6), 0).astype(np.float32)
        if not (thin * lit * (1 - ground) > .02).any():
            return None, None
        # the light of the sky around, from far to near, each as far as there is clear sky to read it from
        ok = (clear & (thin < .02)).astype(np.float32)
        m = fit(ok, (gw, gh))
        pa, pb = (fit(x * ok[..., None], (gw, gh)) for x in (A, B))
        r = np.ones((gh, gw, 3), np.float32) * np.float32(pa.sum((0, 1)) / np.maximum(pb.sum((0, 1)), 1e-6) if m.sum() > 1 else up)
        for far in (16, 6, 2):
            x, y, k = (cv2.GaussianBlur(v, (0, 0), far) for v in (pa, pb, m))
            r += _sm(k, .02, .3).astype(np.float32)[..., None] * (x / np.maximum(y, 1e-7) - r)
        big = lambda x: cv2.resize(x, (w, h), interpolation=cv2.INTER_LINEAR)  # noqa: E731
        return big(thin) * sky.astype(np.float32), big(np.clip(r, .1, 10))

    def mended(self, frames, which, sky):
        """frames: pictures one after the other, which: the number of each in the run -> the same, mended. Only frames that are
        still needed are held"""
        order = {k: i for i, k in enumerate(which)}
        last = {}
        for i, j in self.lender.items():
            if i in order and j in order:
                last[j] = max(last.get(j, 0), order[i])
        held, wait = {}, []
        for k, a in zip(which, frames):
            if k in last:
                held[k] = a
            wait.append((k, a))
            while wait:
                i, b = wait[0]
                j = self.lender.get(i)
                j = j if j in order else None
                if j is not None and j not in held:
                    break                                                           # it is lent by a frame still to come
                wait.pop(0)
                yield b if j is None else self.mend(i, b, held[j], sky)
                held = {q: v for q, v in held.items() if last[q] > order[i]}
        for _, b in wait:
            yield b
