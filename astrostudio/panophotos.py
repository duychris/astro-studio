"""Panorama, part 4: the single photos behind an aligned panorama. What pano_align keeps is opened once and used to look at the
picture as it will be built, at any size (Photos.render), to see one photo on its own (Photos.photo), to tell how sharp each one is
(star_sizes) and to hand the photos over as layers (export_layers)."""
import json
import shutil
import threading
import zlib
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np

from . import camera, icc, mwlayers, pano, panoview
from .panosolve import Frame, deg, reach

SOFT = 1.25                     # stars this much larger than in the other photos: a photo out of focus or shaken
MARK = 1600                     # long side of a painted mask


class Stopped(Exception):
    """the picture is not wanted any more"""


def open_photos(folder):
    """the folder of pano_align -> everything render_view needs: a (open_align), frames, lay"""
    from .stages_pano import FRAME_KEYS, open_align
    folder = Path(folder)
    a = open_align(folder)
    d, z, frames = a.data, a.z, []
    for r in d['frames']:
        f = Frame(r['name'], r['t'], None, r['w'], r['h'])
        for k in FRAME_KEYS:
            setattr(f, k, r[k])
        f.file = folder / 'frames' / r['file']
        frames.append(f)
    by = {f.name: f for f in frames}
    lay = pano.Layout.__new__(pano.Layout)
    lay.g, lay.alt_line, lay.feather, lay.alt_land, lay.near = a.cg, z['alt_line'], z['feather'], z['alt_land'], z['near']
    lay.strips = [(by[n], z[f'strip{i}_l'], z[f'strip{i}_r']) for i, n in enumerate(d['strips'])]
    return SimpleNamespace(a=a, frames=frames, lay=lay)


# ---------------------------------------------------------------- what the user painted on single photos
def read_marks(root, names):
    """{photo: file inside the project folder} -> {photo: H x W x 2 float32, drop and keep}. The files are pictures: red = drop, blue = keep"""
    out = {}
    for photo, file in (names or {}).items():
        f = Path(root) / file
        m = cv2.imdecode(np.fromfile(str(f), np.uint8), cv2.IMREAD_COLOR) if f.is_file() else None
        if m is None:
            raise RuntimeError(f'không đọc được vùng Giữ / Bỏ đã tô trên {photo}: thiếu tệp {file}')
        out[photo] = soft_marks(m[..., 2], m[..., 0])
    return out


def soft_marks(drop, keep):
    """a stroke works in full where it was painted and fades out just beside it, so no edge shows"""
    s = max(drop.shape) / 500
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * round(2 * s) + 1,) * 2)
    return np.stack([np.clip(cv2.GaussianBlur(cv2.dilate(np.ascontiguousarray(x), k).astype(np.float32) / 255, (0, 0), s) * 1.02, 0, 1) for x in (drop, keep)], -1)


# ---------------------------------------------------------------- the picture as it will be built, and one photo
class Photos:
    """Copies of the photos in the size a view needs stay in memory, the ones not used for longest go first."""
    ROOM = 1.2e9

    def __init__(self, folder):
        p = open_photos(folder)
        self.a, self.frames, self.lay = p.a, p.frames, p.lay
        self.d, self.hot = p.a.data, p.a.z['hot']
        self.by = {f.name: f for f in self.frames}
        self._kept, self._size, self._lock = OrderedDict(), 0, threading.Lock()
        self._levels, self._matched, self.seen = None, False, {}

    def there(self):
        return all(f.file.is_file() for f in self.frames if f.sol)

    def image(self, f, k=0):
        """photo f, 2^k times smaller: linear light of the sensor, burnt at 'sat'"""
        with self._lock:
            if (f.name, k) in self._kept:
                self._kept.move_to_end((f.name, k))
                return self._kept[f.name, k]
        a = np.load(f.file).astype(np.float32) - self.hot
        a /= f.level
        if k:
            a = cv2.resize(a, (max(8, a.shape[1] >> k), max(8, a.shape[0] >> k)), interpolation=cv2.INTER_AREA)
        with self._lock:
            if k > 1 and (f.name, k) not in self._kept:
                self._kept[f.name, k] = a
                self._size += a.nbytes
            while self._size > self.ROOM:
                self._size -= self._kept.popitem(last=False)[1].nbytes
        return a

    def piece(self, f, k, v):
        """only what View v needs of photo f: read from the disk in a moment, where the whole photo takes most of a second"""
        H, W = self.hot.shape[:2]
        s = v.scaled(max(v.step, v.step * max(v.W, v.H) / 40))
        d = np.nan_to_num(s.dirs(0, s.H, 0, s.W), nan=0.).reshape(-1, 3)
        dg, box = (d @ self.a.H).astype(np.float32), []
        for M in (f.R_sky(), f.R_ground(self.d['t_ref'])):
            pix, ex = pano.project(f, M.astype(np.float32), dg, self.hot)
            p = pix[ex > -.5 * min(1, 60 * s.step)]
            if len(p):
                box.append([*p.min(0), *p.max(0)])
        q = 1 << k
        if box:
            m = 1.6 * s.step / self.a.native + 8 * q                      # a node may lie outside while the pixels beside it are inside
            x0, y0 = np.min(box, 0)[:2] - m
            x1, y1 = np.max(box, 0)[2:] + m
        else:
            x0 = y0 = 0
            x1 = y1 = 16 * q
        x0, y0 = (int(np.clip(t // q * q, 0, n - 8 * q)) for t, n in ((x0, W), (y0, H)))
        x1, y1 = (int(np.clip(-(-t // q) * q, a + 8 * q, n)) for t, a, n in ((x1, x0, W), (y1, y0, H)))
        a = np.load(f.file, mmap_mode='r')
        a = np.array(a[y0:y1, x0:x1]).astype(np.float32) - self.hot[y0:y1, x0:x1]
        a /= f.level
        if k:
            a = a[:a.shape[0] // q * q, :a.shape[1] // q * q]
            a = cv2.resize(a, (a.shape[1] // q, a.shape[0] // q), interpolation=cv2.INTER_AREA)
        return SimpleNamespace(img=a, at=(x0 / q, y0 / q), shape=(H / q, W / q))

    def match(self, log=lambda *_: None, stop=lambda: False):
        """the colour between the photos, reckoned once"""
        def load(f):
            if stop():
                raise Stopped
            return self.image(f)
        if not self._matched:
            pano.match_colours(self.frames, self.a.H, self.d['t_ref'], self.a.z['coef'], self.a.cg, self.a.z['alt_line'], load, log)
            self._matched = True

    def linear(self, v, match=False, marks=None, skip=(), stop=lambda whole: False, frames=None, parts=None, fine=False):
        """View v from the photos, with what pano_view does -> linear picture, sky mask, where something was shot. fine: every pixel read,
        as the build does, also for a small picture. stop(whole): asked now and then; whole: during the work every later view needs too"""
        k = 0 if fine else int(np.clip(np.floor(np.log2(max(v.step / self.a.native, 1) + 1e-6)), 0, 4))

        def on(*_):
            if stop(False):
                raise Stopped

        got = {}

        def fetch(frames):
            def get(f):
                if not stop(False):
                    got[f.name] = self.image(f, k) if k > 1 else self.piece(f, k, v)
            with ThreadPoolExecutor(6) as pool:
                list(pool.map(get, frames))
            on()
        if match:
            self.match(stop=lambda: stop(True))
            on()
        return pano.render_view(frames or self.frames, self.a.H, self.d['t_ref'], self.lay, self.a.z['coef'], v, lambda f: got[f.name], on, lean=True,
                                **({'top': float(self.d['sat'])} if match else {}), marks=marks, skip=skip, ready=fetch, parts=parts)

    def shown(self, x):
        """linear light of the sensor -> the colours of the framing page, 0 .. 1"""
        if self.d.get('maker'):
            top = float(self.d['sat'])
            return mwlayers.srgb(camera.maker_colour(x, *self.d['maker'], top) / np.float32(top))
        if self._levels is None:                                    # older projects: grey sky, brightened (stages_pano._picture)
            v, _ = panoview.plan(self.a.cg, self.a.covered, self.a.scene, {'frame': 'all'}, self.a.native)
            y, sky, cov = self.linear(v.scaled(v.step * v.W / 400))
            self._levels = np.maximum(np.median(y[cov & (sky > .99)], 0), 1e-6).astype(np.float32)
        x = x / self._levels
        if self.d.get('rgb_cam'):
            x = camera.true_colour(x, self.d['rgb_cam'])
        return mwlayers.curve_colour(x, mwlayers.SOFT / .8, 16 * .8 / mwlayers.SOFT)

    def render(self, v, **how):
        """-> uint8 picture of View v, black where nothing was shot"""
        x, _, cov = self.linear(v, **how)
        y = (np.clip(self.shown(x), 0, 1) * 255 + .5).astype(np.uint8)
        y[~cov] = 0
        return y

    def photo(self, name):
        """one whole photo, uint8, the way the sensor lay"""
        return (np.clip(self.shown(self.image(self.by[name])), 0, 1) * 255 + .5).astype(np.uint8)

    def upright(self, name):
        """how many quarter turns (np.rot90) bring the sky side of a photo to the top"""
        f = self.by[name]
        w, h = f.w - 1, f.h - 1
        side = np.array([[w / 2, 0], [w, h / 2], [w / 2, h], [0, h / 2]])
        d = panoview.pix2vec(side, f.w, f.h, **panoview.lens_of(f.sol)) @ (self.a.H @ f.R_ground(self.d['t_ref'])).T
        return int(np.argmax(d[:, 2]))

    def under(self, d):
        """a direction (solved horizon axes) -> [(name, x, y as fractions of that photo)], where it is nearest the middle first.
        Where the panorama shows sky, the photos lie by the stars, else by the land"""
        d = np.asarray(d, float)
        c, _ = panoview.coarse_at(self.a.cg, d[None, None].astype(np.float32))
        sky = deg(np.arcsin(np.clip(d[2], -1, 1))) > np.interp(c[0, 0], np.arange(self.a.cg.W), self.lay.alt_line)
        dg, out = (d @ self.a.H)[None].astype(np.float32), []
        for f in self.frames:
            if not f.sol or sky and not f.short:
                continue
            M = f.R_sky() if sky else f.R_ground(self.d['t_ref'])
            if self.a.H @ M @ [0, 0, 1.] @ d < reach(f):
                continue
            pix, ex = pano.project(f, M.astype(np.float32), dg, np.empty((f.h, f.w)))
            if ex[0] > 0:
                out.append((float(ex[0]), f.name, float((pix[0, 0] + .5) / f.w), float((pix[0, 1] + .5) / f.h)))
        return [o[1:] for o in sorted(out, reverse=True)]


# ---------------------------------------------------------------- how sharp each photo is
def _stars(lum, top, sky):
    """sky: where no land is, 16 times smaller, for lamps are not stars -> x, y, width in pixels (FWHM of a round star with that light and that peak), light. top: burnt"""
    from .widesolve import detect
    xy = detect(lum, n=20000)
    xy = xy[sky[np.clip(xy[:, 1].astype(int) // 16, 0, len(sky) - 1), np.clip(xy[:, 0].astype(int) // 16, 0, sky.shape[1] - 1)]][:6000]
    if len(xy) < 10:
        return np.zeros((0, 4))
    x, y = np.round(xy[:, 0]).astype(int), np.round(xy[:, 1]).astype(int)
    r = 7
    ok = (x > r) & (y > r) & (x < lum.shape[1] - r - 1) & (y < lum.shape[0] - r - 1)
    x, y = x[ok], y[ok]
    win = np.stack([lum[b - r:b + r + 1, a - r:a + r + 1] for a, b in zip(x, y)])
    ring = np.hypot(*np.mgrid[-r:r + 1, -r:r + 1])
    win = win - np.median(win[:, ring > r - 1.5], 1)[:, None, None]
    peak = ((win[:, 1:, 1:] + win[:, 1:, :-1] + win[:, :-1, 1:] + win[:, :-1, :-1]) / 4).max((1, 2))
    light = win[:, ring <= r - 1.5].sum(1)
    ok = (win.max((1, 2)) < .6 * top) & (peak > 0) & (light > 0)
    return np.stack([x, y, np.sqrt(np.maximum(light, 0) / (1.133 * np.maximum(peak, 1e-9))), light], -1)[ok][:400]


def star_sizes(photos, log=lambda *_: None, stop=lambda: False):
    """How wide the stars are in every photo, free of what the lens does towards its corners -> {name: {'px': pixels of the original,
    'soft': how many times wider than in the other photos of the same exposure, only when that is much}}"""
    a, frames = photos.a, [f for f in photos.frames if f.sol]
    scale = 2 * frames[0].w / photos.hot.shape[1]                    # Frame.w is half of the original

    def one(f):
        if f.name not in photos.seen and not stop():
            photos.seen[f.name] = look(f)
        return photos.seen.get(f.name)

    def look(f):
        h, w = photos.hot.shape[:2]
        y, x = np.mgrid[8:h:16, 8:w:16]
        at = np.stack([x, y], -1).reshape(-1, 2) * [f.w / w, f.h / h]
        d = panoview.pix2vec(at, f.w, f.h, **panoview.lens_of(f.sol)) @ (a.H @ f.R_ground(photos.d['t_ref'])).T
        c, _ = panoview.coarse_at(a.cg, d[None].astype(np.float32))
        sky = (deg(np.arcsin(np.clip(d[:, 2], -1, 1))) > np.interp(c[0], np.arange(a.cg.W), a.z['alt_line']) + 1).reshape(x.shape)
        g = np.load(f.file, mmap_mode='r')[..., 1].astype(np.float32) - photos.hot[..., 1]
        s = _stars(np.ascontiguousarray(g), float(photos.d['sat']), sky)
        if not len(s):
            return s
        return np.c_[((s[:, 0] / w - .5) ** 2 * w * w + (s[:, 1] / h - .5) ** 2 * h * h) * 4 / (w * w + h * h), np.log(s[:, 2:])]
    with ThreadPoolExecutor(4) as pool:
        got = list(pool.map(one, frames))
    if any(s is None for s in got):
        raise Stopped                                                # what was measured stays with 'photos'
    use = [i for i, s in enumerate(got) if len(s) >= 12]
    if not use:
        return {}
    who = np.repeat(np.arange(len(use)), [len(got[i]) for i in use])
    r2, size, light = np.concatenate([got[i] for i in use]).T
    A = np.c_[np.eye(len(use))[who], r2, r2 * r2, light - np.median(light)]
    w = np.ones(len(size))
    for _ in range(10):
        q = np.linalg.solve((A * w[:, None]).T @ A + 1e-3 * np.eye(A.shape[1]), (A * w[:, None]).T @ size)
        e = size - A @ q
        w = 1 / (1 + (e / (2 * 1.4826 * np.median(np.abs(e)) + 1e-9)) ** 2)
    own, out = q[:len(use)], {}
    for x in {frames[i].exp for i in use}:
        same = np.array([frames[i].exp == x for i in use])
        mid = np.median(own[same])
        lim = max(np.log(SOFT), 4 * 1.4826 * np.median(np.abs(own[same] - mid))) if same.sum() > 2 else np.inf
        for k in np.nonzero(same)[0]:
            row = out[frames[use[k]].name] = {'px': round(float(np.exp(own[k]) * scale), 2)}
            if own[k] - mid > lim:
                row['soft'] = round(float(np.exp(own[k] - mid)), 2)
    soft = {n: r['soft'] for n, r in out.items() if r.get('soft')}
    log(f'   ! {len(soft)} tấm bị mềm, sao to hơn các tấm khác: ' + ', '.join(f'{n} ({x:.1f} lần)' for n, x in soft.items()) if soft else
        f'   độ nét các tấm đều nhau, sao rộng khoảng {np.median([r["px"] for r in out.values()]):.1f} điểm ảnh')
    return out


def sharpness(folder, photos=None, log=lambda *_: None, stop=lambda: False):
    """star_sizes(), written beside the photos the first time"""
    f = Path(folder) / 'sharp.json'
    try:
        return json.loads(f.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        pass
    out = star_sizes(photos or Photos(folder), log, stop)
    f.write_text(json.dumps(out, ensure_ascii=False), encoding='utf-8')
    return out


# ---------------------------------------------------------------- files for Photoshop
def write_layer(path, W, H, rows, alpha=True, block=128):
    """16-bit TIFF, packed without loss. rows(y0, y1) -> uint16, rows x W x 4 (or 3 without alpha). The alpha is a plain see-through
    layer, the colours are not multiplied by it"""
    import struct
    n, prof, parts = 4 if alpha else 3, icc.srgb(), []

    def pack(y):
        a = np.array(rows(y, min(y + block, H)), np.uint16)
        a[:, 1:] -= a[:, :-1].copy()                                 # neighbours differ little: half the size
        return zlib.compress(a.astype('<u2').tobytes(), 1)
    ys = list(range(0, H, block))
    with open(path, 'wb') as fh, ThreadPoolExecutor(8) as pool:
        fh.write(b'II*\0' + bytes(4))
        for i in range(0, len(ys), 32):
            for b in pool.map(pack, ys[i:i + 32]):
                parts.append((fh.tell(), len(b)))
                fh.write(b + bytes(len(b) % 2))
        if fh.tell() > 2 ** 32 - 2 ** 20:
            raise RuntimeError(f'{Path(path).name} lớn hơn 4 GB, tệp TIF không chứa nổi. Giảm cỡ ảnh pano')

        def put(kind, vals):
            data = struct.pack('<' + kind * len(vals), *vals) if kind != 'B' else vals
            if len(data) <= 4:
                return data.ljust(4, b'\0')
            at = fh.tell()
            fh.write(data + bytes(len(data) % 2))
            return struct.pack('<I', at)
        tags = [(256, 4, 'I', [W]), (257, 4, 'I', [H]), (258, 3, 'H', [16] * n), (259, 3, 'H', [8]), (262, 3, 'H', [2]),
                (273, 4, 'I', [p for p, _ in parts]), (277, 3, 'H', [n]), (278, 4, 'I', [block]), (279, 4, 'I', [s for _, s in parts]),
                (282, 5, 'I', [300, 1]), (283, 5, 'I', [300, 1]), (284, 3, 'H', [1]), (296, 3, 'H', [2]), (317, 3, 'H', [2]),
                *([(338, 3, 'H', [2])] if alpha else []), (339, 3, 'H', [1] * n), (34675, 7, 'B', prof)]
        ent = [struct.pack('<HHI', t, k, len(v) // 2 if k == 5 else len(v)) + put(c, v) for t, k, c, v in tags]
        at = fh.tell()
        fh.write(struct.pack('<H', len(ent)) + b''.join(ent) + bytes(4))
        fh.seek(4)
        fh.write(struct.pack('<I', at))


def _u16(rgb, a):
    return (np.clip(np.concatenate([rgb * (a[..., None] > 0), a[..., None]], -1), 0, 1) * 65535 + .5).astype(np.uint16)


def export_layers(folder, view, root, outdir, base, parts=False, photos=False, clear=False, cut=None, log=print, progress=lambda *_: None):
    """What the panorama is made of, each file as large as the exported picture and lying exactly on it, in the maker's colours and
    not edited. view: parameters of pano_view. cut: pixel box left, top, right, bottom of the export. -> files written
    parts: the sky (photos laid by the stars) and the land (laid by the ground, all round) as two pictures
    photos: every photo as a file of its own, see-through where it has nothing. clear: empty corners see-through in the parts too"""
    ph = Photos(folder)
    if not ph.d.get('maker'):
        raise RuntimeError('dự án này ghép bằng cách cũ, không xuất được từng lớp')
    if not ph.there():
        raise RuntimeError('không còn các tấm đã căn. Mở trang Chạy, chạy lại từ bước căn pano rồi xuất')
    a, d = ph.a, ph.d
    v, _ = panoview.plan(a.cg, a.covered, a.scene, view, a.native)
    v = v.crop(cut[1], cut[3], cut[0], cut[2]) if cut else v
    need, free = layer_bytes(folder, view, v.W, v.H, parts, photos), shutil.disk_usage(outdir).free
    if free < need + 2e9:
        raise RuntimeError(f'ổ đĩa còn {free / 1e9:.0f} GB, các lớp cần khoảng {need / 1e9:.0f} GB. Dọn bớt, chọn thư mục khác hoặc giảm cỡ ảnh pano')
    some, out, match = [f for f in ph.frames if f.sol], [], bool(view.get('match'))
    if match:
        ph.match(log)

    def blocks(r0, r1, c0, c1, side=1536):                             # a photo is read only as far as a block needs it
        return [(r, min(r + side, r1), c, min(c + side, c1)) for r in range(r0, r1, side) for c in range(c0, c1, side)]
    if parts:
        names = {'sky': 'troi', 'ground': 'tien_canh'}
        pics = {m: np.zeros((v.H, v.W, 4), np.uint16) for m in names}
        marks, todo = read_marks(root, view.get('masks')), blocks(0, v.H, 0, v.W)
        for k, b in enumerate(todo):
            got = {}
            ph.linear(v.crop(*b), match, marks, view.get('skip') or (), parts=got, fine=True)
            for m, (x, al) in got.items():
                pics[m][b[0]:b[1], b[2]:b[3]] = _u16(ph.shown(x), al)
            progress((.5 if photos else .9) * (k + 1) / len(todo), 'xuất trời và tiền cảnh')
        for m, name in names.items():
            f, a4 = Path(outdir) / f'{base}_{name}.tif', pics.pop(m)
            if not clear:                                               # black where there is nothing, as in the exported picture
                a4 = (a4[..., :3] * (a4[..., 3:] / np.float32(65535)) + .5).astype(np.uint16)
            write_layer(f, v.W, v.H, lambda y0, y1, a4=a4: a4[y0:y1], alpha=clear)
            out.append(str(f))
    if photos:
        to = Path(outdir) / f'{base}_layers'
        to.mkdir(exist_ok=True)
        for k, f in enumerate(some):
            box = _box(f, v, a.H, d['t_ref'])
            if box is not None:
                y0, y1, x0, x1 = box
                small = np.zeros((y1 - y0, x1 - x0, 4), np.uint16)
                for b in blocks(*box):
                    x, _, cov = ph.linear(v.crop(*b), match, frames=[f], fine=True)
                    small[b[0] - y0:b[1] - y0, b[2] - x0:b[3] - x0] = _u16(ph.shown(x), cov.astype(np.float32))

                def rows(r0, r1, small=small, y0=y0, x0=x0, x1=x1):
                    r = np.zeros((r1 - r0, v.W, 4), np.uint16)
                    a0, a1 = max(r0, y0), min(r1, y0 + len(small))
                    if a1 > a0:
                        r[a0 - r0:a1 - r0, x0:x1] = small[a0 - y0:a1 - y0]
                    return r
                write_layer(to / f'{Path(f.name).stem}.tif', v.W, v.H, rows)
                out.append(str(to / f'{Path(f.name).stem}.tif'))
            progress((.5 if parts else 0) + (.5 if parts else 1) * (k + 1) / len(some), f'xuất từng tấm {k + 1}/{len(some)}')
    log(f'   thêm {len(out)} tệp lớp cho Photoshop')
    return out


def layer_bytes(folder, view, W, H, parts=False, photos=False):
    """about how large those files get, for a picture of W x H"""
    from .stages_pano import open_align
    a = open_align(folder)
    v, _ = panoview.plan(a.cg, a.covered, a.scene, view, a.native)
    n = 2 * 5. * W * H if parts else 0.
    if photos:
        share = W * H / (v.W * v.H)                                  # what the crop leaves
        n += sum(min(6.5 * f['w'] * f['h'] * (a.native / v.step) ** 2 * share, 6.5 * W * H) for f in a.data['frames'] if f.get('sol'))
    return n


def _box(f, v, H, t_ref):
    """rows and columns of View v that photo f can reach, laid by the stars or by the ground; None: nowhere"""
    s = v.scaled(v.step * max(v.W, v.H) / 500)
    d = np.nan_to_num(s.dirs(0, s.H, 0, s.W), nan=0.0)
    see = np.zeros((s.H, s.W), bool)
    for M in (f.R_sky(), f.R_ground(t_ref)):
        see |= d @ (H @ M @ np.array([0, 0, 1.])) > reach(f)
    if not see.any():
        return None
    y, x = np.nonzero(see.any(1))[0], np.nonzero(see.any(0))[0]
    k, m = v.H / s.H, v.W / s.W
    return max(0, int((y[0] - 1) * k)), min(v.H, int((y[-1] + 2) * k) + 1), max(0, int((x[0] - 1) * m)), min(v.W, int((x[-1] + 2) * m) + 1)
