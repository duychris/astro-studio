"""Fast finishing preview: the finish step on a downsized copy, with pixel radii scaled and the black
point taken from the full-size image, so slider moves render in about a second."""
import copy
import json
import threading
import time

import cv2
import numpy as np

from . import areas, cleanlook, components, finishing, flashes, milkyway, mwlayers, nightscape, post, skyband, skymask, skyplates, skytrack, timelapse, trails, video
from .imageio import load_fits_rgb


def _shrink(a, width):
    h, w = a.shape[:2]
    if w <= width:
        return a.copy(), 1.0
    s = width / w
    # point sampling, not averaging: keeps the per-pixel noise of the full image, so the black-point clip
    # and the stretch give the same sky brightness as the full render (averaging made skies ~13 % darker)
    return cv2.resize(a, (width, int(round(h * s))), interpolation=cv2.INTER_NEAREST), s


def _smaller(x, f, size):
    """what a picture was prepared into, at 1/f of the size: every map of size = (h, w) in it, in dicts and tuples too"""
    if isinstance(x, dict):
        return {k: _smaller(v, f, size) for k, v in x.items()}
    if isinstance(x, tuple):
        return tuple(_smaller(v, f, size) for v in x)
    if not isinstance(x, np.ndarray) or x.shape[:2] != tuple(size):
        return x
    h, w = size
    y = cv2.resize(x.astype(np.float32), (max(1, round(w / f)), max(1, round(h / f))), interpolation=cv2.INTER_AREA)
    return y > .5 if x.dtype == bool else y


class Live:
    """The picture that follows the hand. While a slider moves a smaller copy is drawn, 1/2 to 1/4 of the size: the largest this
    computer draws in LIVE ms. The hand rests, and render() draws the fine one.
    A preview gives: render(), slow(), and smaller(f) -> the same preview at 1/f of its size.
    tap: what the last picture was before its curves and its white balance (curves.py)"""
    LIVE, SMALLEST = 90, 4
    tap = None
    _size = 1                                            # 1/_size is drawn in the drag that goes on

    def draft(self, params, view='final'):
        """-> the picture, and whether it is the fine one already"""
        took, copies = self.__dict__.setdefault('_took', {}), self.__dict__.setdefault('_copies', {})
        heavy = bool(self.slow(params, view))
        f = max(self._size, 2 if heavy else 1)
        while f < self.SMALLEST and took.get((f, heavy), 0) > self.LIVE:
            f += 1
        self._size = f                                   # never larger again in the same drag: sharp, soft, sharp would flicker
        if f == 1:
            return self.fine(params, view, rest=False), True
        new = f not in copies
        if new:
            copies[f] = self.smaller(f)
        q = copies[f]
        cold = bool(q.slow(params, view))                # its first half may be old where that of the large one is not
        y, _ = q.render(params, view)
        self.last_ms, self.tap = q.last_ms, q.tap
        if not new:                                      # the first one also gets things ready: no measure of the next
            took[f, cold] = q.last_ms
        return y, False

    def fine(self, params, view='final', rest=True):
        took = self.__dict__.setdefault('_took', {})
        heavy = bool(self.slow(params, view))
        y, _ = self.render(params, view)
        if rest:                                         # the drag is over; a size that was a little too slow gets another try
            self._size = 1
            for k in took:
                took[k] *= .9
        took[1, heavy] = self.last_ms
        return y


class FinishPreview(Live):
    root = None                                          # project folder: where the masks of 'areas' lie

    def __init__(self, linear_path, starless_path, width=1200, crops=()):
        self.crops = crops
        full = load_fits_rgb(linear_path)
        sl = load_fits_rgb(starless_path)
        self.full_shape = full.shape
        self.anchor = finishing.anchors(sl)
        self.full, self.scale = _shrink(full, width)
        self.sl, _ = _shrink(sl, width)
        self._lock = threading.RLock()                   # the reference is measured beside the drawing
        self._big = (full, sl)        # kept until the Ha / RGB reference is measured on the full-size pair
        self._stars = self._star_pixels(full, sl)
        self.ha_ref = self.ha_known = None
        self.own_map = False                               # set by the window: hydrogen by hydrogen.py
        self._linear = linear_path
        self._clean = self._core_key = self._split_key = self._big_last = self._big_key = self._of = None
        self.width = width
        self.last_ms = 0

    @staticmethod
    def _star_pixels(full, sl):
        """The pixels a star was taken from (a few % of the image), to tell big stars from small ones at full size:
        on the small copy both are one pixel wide."""
        d = (full - sl).max(2)
        x = d[::4, ::4]
        med = float(np.median(x))
        idx = np.flatnonzero(d > med + 8 * float(np.median(np.abs(x - med))) + 1e-6)
        return d.shape, idx, full.reshape(-1, 3)[idx], sl.reshape(-1, 3)[idx]

    def _big_stars(self, core):
        """found on the full-size picture, which takes seconds: kept as long as the stars are drawn the same way"""
        key = tuple(float(core.get(k, 0)) for k in ('star_off', 'star_k', 'bp', 'star_toe'))
        if self._big_last is None or key != self._big_key:
            self._big_last, self._big_key = self._find_big(core), key
        return self._big_last

    def _find_big(self, core):
        shape, idx, f, b = self._stars
        if 'star_off' in core:                             # the 'clean' look
            ls = finishing._asinh((f - b).max(1) - core['star_off'], core['star_k'], 0.0) ** 1.1
        else:
            fs, ss = (finishing._asinh(x, core['star_k'], core['bp']) for x in (f, b))
            ls = np.clip(1 - (1 - fs) / np.clip(1 - ss, 1e-4, None), 0, 1).max(1)
            ls = (ls - core['star_toe']) / (1 - core['star_toe'])
        on = np.zeros(shape[0] * shape[1], np.uint8)
        on[idx] = ls > 0.25
        big = finishing.big_stars(on.reshape(shape))
        return (cv2.resize(big.astype(np.float32), self.full.shape[1::-1], interpolation=cv2.INTER_AREA) > 0.02).astype(np.uint8)

    def ensure_ref(self):
        """Star colour, sky pedestal and noise for the Ha / RGB split: measured on the full-size images, like the
        full render, then the big arrays are let go. A few seconds; the window has it done while nothing is asked for."""
        if self.ha_ref is None and self._of is not None:
            self.ha_ref, self.ha_known = self._of.ensure_ref(), self._of.ha_known
        if self.ha_ref is None:
            self._clean_pair()
            with self._lock:
                if self.ha_ref is None:
                    self.ha_known = skyplates.known_hydrogen(self._big[1], self._linear, own=self.own_map)        # first: whoever sees ha_ref does not wait here
                    self.ha_ref = components.reference(*self._big, log=lambda *_: None)
                    self._big = None
        return self.ha_ref

    def _clean_pair(self):
        """The small pair for the 'clean' look: averaged, since that look has no noise-based clip and point sampling
        would show noise the full render smooths away. Its noise figures come from the full-size pair."""
        if self._clean is None and self._of is not None:
            self._clean = [cv2.resize(x, self.full.shape[1::-1], interpolation=cv2.INTER_AREA) for x in self._of._clean_pair()]
        if self._clean is None:                          # asked before the lock: ensure_ref holds it for seconds, and drawing must not wait
            with self._lock:
                if self._clean is None:
                    full, sl = self._big
                    size = self.full.shape[1::-1]
                    self.anchor['clean'] = cleanlook.measure(full, sl)
                    self._clean = [cv2.resize(x, size, interpolation=cv2.INTER_AREA) for x in (full, sl)]
        return self._clean

    VIEWS = ('final', 'ha', 'rgb', 'sky', 'stars')

    def render(self, params, view='final'):
        """view: final image, or one layer alone (ha, rgb, sky, stars) with the sliders applied; mask: the object in red"""
        t0 = time.time()
        p = {**params, 'tap': (tap := {})}
        p['scale'] = self.scale
        pair = self._clean_pair() if p.get('look') == 'clean' else (self.full, self.sl)
        p['anchor'] = self.anchor
        if view in ('ha', 'rgb'):
            y = self._crop(self._layer(p, view, pair[1]))
            self.last_ms = int((time.time() - t0) * 1000)
            return y, y
        if components.active(p):
            p['ha_ref'] = self.ensure_ref()
            if skyplates.wanted(p):
                p['ha_known'] = self.ha_known
        key = self._key(p)
        if key != self._core_key:
            self._core = finishing.finish_core(*pair, p, log=lambda *_: None)
            self._core_key = key
            if self._of is not None:                       # a smaller copy: the same stars as on the main one
                big = self._of._big_last
                if big is not None:
                    self._core['big_stars'] = cv2.resize(big, self.full.shape[1::-1], interpolation=cv2.INTER_NEAREST)
            elif self.scale < 1:
                self._core['big_stars'] = self._big_stars(self._core)
        lay = {}
        if p.get('areas'):
            p['areas'] = self._masks(p['areas'])
        final, neb = finishing.post(self._core, p, log=lambda *_: None, layers=lay)
        if view == 'sky':
            final = finishing.sky_view(final, self._core)
        elif view == 'mask':
            final = finishing.mask_view(final, self._core)
        elif view == 'stars':
            final = lay['stars']
        self._tapped(tap)
        self.last_ms = int((time.time() - t0) * 1000)
        return self._crop(final), self._crop(neb)

    def _masks(self, wanted):
        """the objects with sliders of their own, their masks at the size of this preview and kept"""
        kept, size = self.__dict__.setdefault('_area_masks', {}), self.full.shape[1::-1]
        out = []
        for a in areas.clean(wanted) if self.root else ():
            if areas.moved(a) and (a['file'], size) not in kept:
                got = areas.load(self.root, [a])
                kept[a['file'], size] = cv2.resize(got[0]['m'], size, interpolation=cv2.INTER_AREA) if got else None
            m = kept.get((a['file'], size))
            if m is not None:
                out.append({**a, 'm': m})
        return out

    @staticmethod
    def _key(p):
        return json.dumps({k: v for k, v in p.items() if k not in finishing.POST_KEYS and k != 'anchor'}, sort_keys=True, default=str)

    def _layer(self, p, view, sl):
        """The Ha or RGB part alone. The split is kept, so its sliders only scale it."""
        ref = self.ensure_ref()
        key = (skyplates.wanted(p), bool(p.get('ha_local')), float(p.get('ha_cut') or 1.0), float(p.get('ha_span') or 0))
        if key != self._split_key:
            self._split = components.split(sl, ref, local=key[1], scale=self.scale, cut=key[2], known=self.ha_known if key[0] else None, strength=key[3])
            self._split_key = key
        part = components.adjust_ha(self._split[0], p) if view == 'ha' else components.adjust_rgb(self._split[1], p)
        return finishing.part_view(part, ref, p, self.anchor, float(p.get('rgb_sat') or 0) if view == 'rgb' else 0.0)

    def slow(self, params, view='final'):
        """does this need the first half again (about 2 s)?"""
        if view in ('ha', 'rgb'):
            return False
        p = {**params, 'scale': self.scale}
        if components.active(p):
            p['ha_ref'] = self.ha_ref
            if skyplates.wanted(p):
                p['ha_known'] = self.ha_known
        return self._key(p) != self._core_key

    def smaller(self, f):
        q = copy.copy(self)
        size = (max(1, self.full.shape[1] // f), max(1, self.full.shape[0] // f))
        q.full, q.sl = (cv2.resize(x, size, interpolation=cv2.INTER_NEAREST) for x in (self.full, self.sl))
        q.scale, q._stars, q._big, q._of = self.scale / f, None, None, self
        q._clean = q._core_key = q._split_key = None
        return q

    def _tapped(self, tap):
        if 'raw' in tap:
            tap['raw'] = self._crop(tap['raw'])
        self.tap = tap

    def _crop(self, a):
        for c in self.crops:
            a = post.crop_frac(a, *(c.get(k, 0) for k in ('top', 'bottom', 'left', 'right')))
        return a

    def linear_view(self):
        """Plain auto-stretched view of the linear image (the 'before' side)."""
        x = self.full
        med = np.median(x, (0, 1))
        mad = np.median(np.abs(x - med), (0, 1)) * 1.4826
        y = np.clip((x - med + 2 * mad) / (np.percentile(x, 99.8, (0, 1)) - med + 1e-9), 0, 1)
        return self._crop(np.arcsinh(y * 100) / np.arcsinh(100))


class PanoPreview(Live):
    """Same idea for a night landscape ('pano_finish'): linear pano + sky mask."""
    VIEWS = ('final', 'line')

    def __init__(self, linear_path, mask_path, width=1600, crops=()):
        self.crops = crops
        full = load_fits_rgb(linear_path)
        self.full_shape = full.shape
        # averaged, unlike the deep-sky preview: there is no noise-based clip here, and point sampling shows
        # far more noise than the exported picture has
        h, w = full.shape[:2]
        self.scale = min(1.0, width / w)
        self.full = full if w <= width else cv2.resize(full, (width, round(h * self.scale)), interpolation=cv2.INTER_AREA)
        # after a new stitch the picture may still be the old denoised one, a few pixels different in size
        self.mask = cv2.resize(nightscape.load_mask(mask_path), self.full.shape[1::-1], interpolation=cv2.INTER_AREA)
        self.width = width
        self.last_ms = 0

    ensure_ref = staticmethod(lambda: None)          # nothing to measure ahead of time
    slow = staticmethod(lambda *_: False)
    _crop = FinishPreview._crop
    linear_view = FinishPreview.linear_view
    _tapped = FinishPreview._tapped

    def smaller(self, f):
        q = copy.copy(self)
        q.full, q.mask = _smaller((self.full, self.mask), f, self.mask.shape)
        q._core_key = None
        return q

    def render(self, params, view='final'):
        """view: the picture, or the picture with the line between sky and land drawn on it"""
        t0 = time.time()
        key = [params.get(k, nightscape.DEFAULTS[k]) for k in nightscape.CORE_KEYS]
        if key != getattr(self, '_core_key', None):
            self._core, self._core_key = nightscape.prepare(self.full, self.mask, params), key
        y = nightscape.develop(self._core, params)
        if view == 'line':
            y = nightscape.draw_line(y, self.mask)
        self.last_ms = int((time.time() - t0) * 1000)
        y = self._crop(y)
        return y, y


class MilkyWayPreview:
    """One picture of the Milky Way above a landscape ('mw_finish'). Worked out at milkyway.WORK, the size the full
    render uses for everything smooth. That takes seconds, so a small copy answers first."""
    QUICK = 1000
    VIEWS = ('final', 'line')

    def __init__(self, linear, starless, mask, info, crops=()):
        from .stages_milkyway import load_inputs
        self.crops = crops
        self._inputs = load_inputs(linear, starless, mask, info)
        rgb, _, m = self._inputs[:3]
        h, w = m.shape
        self.full_shape = rgb.shape
        self.scale = min(1.0, milkyway.WORK / w)
        size = (min(milkyway.WORK, w), int(round(min(milkyway.WORK, w) * h / w)))
        self.full = cv2.resize(rgb, size, interpolation=cv2.INTER_AREA)
        self.mask = cv2.resize(m, size, interpolation=cv2.INTER_AREA)
        self._small = milkyway.prepare(*self._inputs, work=self.QUICK)
        self._core = None
        self.last_ms = 0

    ensure_ref = staticmethod(lambda: None)
    _crop = FinishPreview._crop
    linear_view = FinishPreview.linear_view
    _tapped = FinishPreview._tapped

    def slow(self, params, view='final'):
        return self._core is None or not milkyway.ready(self._core, params)

    def _draw(self, core, params, view):
        t0 = time.time()
        y = milkyway.develop(core, params)
        if view == 'line':
            y = nightscape.draw_line(y, self.mask)
        self.last_ms = int((time.time() - t0) * 1000)
        y = self._crop(y)
        return y, y

    def draft(self, params, view='final'):
        return self._draw(self._small, params, view)[0], False

    def fine(self, params, view='final'):
        return self.render(params, view)[0]

    def render(self, params, view='final'):
        if self._core is None:
            self._core = milkyway.prepare(*self._inputs)
            self._inputs = None                          # the full-size pictures are not needed any more
        return self._draw(self._core, params, view)


class LayersPreview(Live):
    """The same picture edited region by region ('mw_layers'). view: the picture, or one region laid over it in red"""
    root = None                                          # project folder: what the user painted on the regions lies there
    VIEWS = ('final', *mwlayers.REGIONS)
    no_sky = property(lambda self: any(c.get('glow') is False for c in (self._core, self._core.get('chosen', (0, {}))[1])))     # background extraction was asked for, with too little sky to do it

    def __init__(self, linear, starless, mask, info, crops=(), width=1600):
        from .stages_milkyway import how_shown, load_inputs
        self.crops = crops
        self.how = how_shown(info)
        rgb, sl, m, sol, flat = load_inputs(linear, starless, mask, info)
        h, w = m.shape
        self.full_shape = rgb.shape
        self.scale = min(1.0, width / w)
        self.full = cv2.resize(rgb, (min(width, w), int(round(min(width, w) * h / w))), interpolation=cv2.INTER_AREA)
        self._core = mwlayers.prepare(rgb, sl, m, sol, flat, work=width, own=bool(self.how['unit']), through=bool(self.how.get('see_through')),
                                      plates=self.how.get('plates') or False, seen=bool(self.how.get('plates')))
        self.can_see = bool(self._core['lit'])         # the band is known point by point: a project from before may ask for it
        self.has_ha = self._core['has_ha']
        self.has_land = bool(m.min() < .5)
        self.last_ms = 0

    ensure_ref = staticmethod(lambda: None)
    slow = staticmethod(lambda *_: False)
    _crop = FinishPreview._crop
    linear_view = FinishPreview.linear_view
    _tapped = FinishPreview._tapped

    def smaller(self, f):
        q, c = copy.copy(self), self._core
        q._core = _smaller({k: v for k, v in c.items() if k not in ('lev', 'chosen')}, f, (c['H'], c['W']))      # these are worked out again at the new size
        h, w = q._core['S'].shape
        q._core.update(W=w, H=h, u=c['u'] * w / c['W'])
        return q

    def render(self, params, view='final'):
        t0, tap = time.time(), {}
        y = self._crop(mwlayers.develop(self._core, self._painted({**params, **self.how, 'tap': tap}), view=view))
        self._tapped(tap)
        self.last_ms = int((time.time() - t0) * 1000)
        return y, y

    def _painted(self, params):
        """the values with what the user painted on the regions; the files are read once"""
        names = tuple(params.get(k) or '' for k in ('mask_mw', 'mask_ha'))
        if not any(names) or not self.root:
            return params
        kept = self.__dict__.setdefault('_paint', {})
        if names not in kept:
            kept[names] = mwlayers.load_masks(self.root, params)
        return {**params, 'masks': kept[names]}

    def region(self, name, params):
        """a region as the app finds it, nothing painted on it; how much of every point is sky; the unit of size there (see repaint)"""
        c = mwlayers.masked(self._core, {k: params.get(k) for k in ('mw_seen', *mwlayers.SPANS)})
        return self._crop(mwlayers.region(c, name)), self._crop(c['S']), c['u']


class TrailsPreview(Live):
    """Star trails ('trails_finish'). view: the picture, or 'line' = with the border between sky and land"""
    VIEWS = ('final', 'line')

    def __init__(self, *paths, crops=(), width=1600):
        from .stages_trails import open_layers
        self.crops, self._paths, self._width, self._land_file = crops, paths, width, ''
        self._c = open_layers(*paths, width=width)
        h, w = nightscape.load_mask(paths[-1]).shape
        self.full_shape = (h, w, 3)
        self.scale = min(1.0, width / w)
        self.full = self._c.mean + self._c.trail
        self.last_ms = 0

    ensure_ref = staticmethod(lambda: None)
    slow = staticmethod(lambda *_: False)
    _crop = FinishPreview._crop
    linear_view = FinishPreview.linear_view
    _tapped = FinishPreview._tapped

    def smaller(self, f):
        q = copy.copy(self)
        q._c = self._c.smaller(f)
        return q

    def _fit(self, params):
        """the land was corrected by hand: the layers are taken apart anew, a few seconds"""
        name = params.get('land') or ''
        if name != self._land_file:
            from .stages_trails import open_layers
            self._c, self._land_file = open_layers(*self._paths, width=self._width, land=name), name
            self.__dict__.pop('_copies', None)

    def draft(self, params, view='final'):
        self._fit(params)
        return super().draft(params, view)

    def render(self, params, view='final'):
        self._fit(params)
        t0, tap = time.time(), {}
        y = trails.develop(self._c, {**params, 'tap': tap})
        self._tapped(tap)
        if view == 'line':
            y = nightscape.draw_line(y, self._c.sky)
        y = self._crop(y)
        self.last_ms = int((time.time() - t0) * 1000)
        return y, y


class TimelapsePreview(Live):
    """Fast timeline preview for timelapse ('timelapse_finish') backed by 16-bit linear proxies.
    view 'mw': the picture dimmed where the sliders of the Milky Way do not reach"""
    VIEWS = ('final', 'line', 'mw')
    CACHE = 768e6                                # bytes of proxies kept in memory, about 115 frames of 3:2

    def __init__(self, meta_path, mask_path, crops=()):
        from collections import OrderedDict
        from pathlib import Path
        self.crops = crops
        self.meta_path = Path(meta_path)
        self.info = json.loads(self.meta_path.read_text(encoding='utf-8'))
        self.proxy_dir = self.meta_path.parent / 'proxies'
        self.frames = self.info['frames']
        self.frame_count = len(self.frames)
        self.full_shape = (self.info['height'], self.info['width'], 3)
        self.scale = min(1.0, self.info['proxy_width'] / max(self.info['width'], 1))
        self.mask_path, self._land_file = Path(mask_path), None
        self._fit({})
        self.full = timelapse.read_proxy(self.proxy_dir / self.frames[0]['proxy']) if self.frames else np.zeros((16, 16, 3), np.float32)
        self._cache = OrderedDict()
        self._df_key = None
        self._df = None
        self._fog = None
        self._trail_key = None
        self._trail = None
        self._max_cache = max(8, int(self.CACHE / max(self.info['proxy_width'] * self.info['proxy_height'] * 6, 1)))
        self._of, self._f = None, 1                      # a smaller copy: of which preview, and how much smaller
        self._core = self._boxes = self._boxes_key = self._band = self._lamps = None
        self.window = None                               # part of the photo last drawn (x, y, w, h of 1) when it is not all of it
        self.last_ms = 0

    ensure_ref = staticmethod(lambda: None)
    slow = staticmethod(lambda *_: False)
    _crop = FinishPreview._crop
    linear_view = FinishPreview.linear_view
    _tapped = FinishPreview._tapped

    def _fit(self, params):
        """the sky of the run, with what the user painted over it"""
        name = params.get('land') or ''
        if name != self._land_file:
            sky = skymask.corrected(self.mask_path, name)
            self.sky = cv2.resize(sky, (self.info['proxy_width'], self.info['proxy_height']), interpolation=cv2.INTER_AREA)
            self._land_file = name
            self.__dict__.pop('_copies', None)

    def draft(self, params, view='final'):
        self._fit(params)
        return super().draft(params, view)

    @staticmethod
    def wants_band(params):
        return any(skyband.moved(q) for q in (params, *(k['vals'] for k in timelapse.clean_keyframes(params.get('keyframes')))))

    def frame_info(self, idx):
        i = max(0, min(self.frame_count - 1, int(idx)))
        return self.frames[i]

    def smaller(self, f):
        q = copy.copy(self)
        q._of, q._f, q._trail, q._trail_key = self, f, None, None
        q.sky = _smaller(self.sky, f, self.sky.shape)
        return q

    def _get_proxy(self, idx):
        if self._of is not None:
            return _smaller(self._of._get_proxy(idx), self._f, self._of.sky.shape)
        if idx in self._cache:
            self._cache.move_to_end(idx)
        else:
            self._cache[idx] = timelapse.read_proxy_u16(self.proxy_dir / self.frames[idx]['proxy'])
            if len(self._cache) > self._max_cache:
                self._cache.popitem(last=False)
        return timelapse.proxy_linear(self._cache[idx])

    def _deflicker(self, params):
        if self._of is not None:
            df, self._df_key = self._of._deflicker(params), self._of._df_key
            return df
        key = tuple(round(float(params.get(k, timelapse.DEFAULTS[k]) or 0.0), 4)
                    for k in ('deflicker', 'deflicker_smooth', 'holy_grail', 'deflicker_wb')) + (self.gone(params),)
        if key != self._df_key:
            self._df = timelapse.compute_deflicker(self.frames, params)
            self._df_key = key
        return self._df

    def fogged(self):
        """the frames 'drop_fog' leaves out"""
        top = self._of or self
        if top._fog is None:
            top._fog = timelapse.fogged(self.frames)
        return top._fog

    def gone(self, params):
        """the frames that do not go into the video"""
        return frozenset(timelapse.left_out(self.frames, params, self.fogged() if params.get('drop_fog') else ()))

    def lamps(self, load=True, params=None):
        """what 'drop_lamps' mends (flashes.Steady); the first time takes a few seconds. load=False: only if it is known already.
        params: the frames taken out there lend nothing"""
        top = self._of or self
        if top._lamps is None and load:
            top._lamps = flashes.Steady(top.meta_path, top.info, nightscape.load_mask(top.mask_path), top.fogged())
        if top._lamps is not None and params is not None:
            gone = {*top.fogged(), *timelapse.clean_cut(params.get('cut'))}
            if gone != top._lamps.gone:
                top._lamps.borrow(gone)
            top._lamps.beam = int(params.get('drop_lamps') or 0) > 1
        return top._lamps

    def _mended(self, idx, steady):
        """a frame as shot, without what a lamp lit on the land when that was asked for"""
        a = self._get_proxy(idx)
        return a if steady is None or idx not in steady.lender else steady.mend(idx, a, self._get_proxy(steady.lender[idx]), self.sky)

    def _at(self, params):
        """how far along the video each frame is"""
        gone = self.gone(params)
        return timelapse.along(self.frame_count, [i for i in range(self.frame_count) if i not in gone])

    def curves(self, params):
        return self._deflicker(params)

    def core(self, load=True):
        """where the core of the Milky Way is; the first time takes a few seconds. load=False: only if it is known already"""
        top = self._of or self
        if top._core is None and load:
            top._core = skytrack.core_path(top.meta_path, top.mask_path, top.info)
        return top._core

    def band(self, load=True):
        """the Milky Way of these frames (skyband.Band); the first time takes half a minute. load=False: only if it is known already"""
        top = self._of or self
        if top._band is None and load:
            top._band = skyband.Band(top.meta_path, top.mask_path, top.info)
        return top._band

    def _shown(self, params, idx, w, h):
        """-> (width, height, box) of what the video shows of this w x h frame, None: the frame as it is.
        _aspect, _crop: the shape of the video and the crop, both parameters of the export"""
        aspect, crop = params.get('_aspect') or 'fill', params.get('_crop')
        core = self.core() if params.get('track_core') else None
        core = core if core and core['ok'] else None
        if core is None and aspect != 'tall':
            return None
        l, t, r, b = crop or (0.0,) * 4
        W, H = video.target_size(self.full_shape[1] * (1 - l - r), self.full_shape[0] * (1 - t - b), '1080p', aspect)
        ow, oh = (max(2, round(h * W / H)), h) if W * h < H * w else (w, max(2, round(w * H / W)))
        if core is None:
            return ow, oh, timelapse.ken_burns_box(w, h, W / H, self._at(params)[idx], params, crop)
        top = self._of or self
        key = (W / H, tuple(crop or ()), *(params.get(k, timelapse.DEFAULTS[k]) for k in ('track_zoom', 'kb_zoom', 'kb_ease')), self.gone(params))
        if top._boxes_key != key:
            top._boxes = timelapse.track_boxes(core, *self.full_shape[1::-1], W / H, params, crop, self._at(params))
            top._boxes_key = key
        fx, fy = w / self.full_shape[1], h / self.full_shape[0]
        return ow, oh, top._boxes[idx] * (fx, fy, fx, fy)

    def render(self, params, view='final'):
        """'_whole': the photo as it is, without the movement of the video: the land is painted on it"""
        self._fit(params)
        if params.get('_whole'):
            params = {**params, 'track_core': 0, '_aspect': 'fill', 'kb_zoom': 0.0, 'kb_pan_x': 0.0, 'kb_pan_y': 0.0}
        if params.get('track_core'):
            self.core()                                  # not counted as drawing time: it is found once
        band = self.band() if view == 'mw' or self.wants_band(params) else None
        band = band if band is not None and band.ok else None
        steady = self.lamps(params=params) if params.get('drop_lamps') else None
        t0 = time.time()
        idx = max(0, min(self.frame_count - 1, int(params.get('_frame', 0) or 0)))
        df = self._deflicker(params)
        fp = timelapse.resolve_frame_params(params, idx, self.frame_count)
        mode = params.get('trail_mode', 'none')
        st = None
        if mode != 'none':
            tkey = (mode, int(params.get('trail_len', 20) or 20), round(float(params.get('trail_fade', 0.0) or 0.0), 4),
                    self._df_key, None if steady is None else steady.gone)
            # kept: the trail of the frames before this one. develop_frame adds this one to a copy, so drawing the same
            # frame again (a slider moved) starts from the same trail, and the next frame goes on from it
            t = self._trail
            if t is None or self._trail_key != tkey or t.frame_idx >= idx or (mode == 'comet' and t.frame_idx < idx - 1 - tkey[1]):
                t = timelapse.TrailState(mode, tkey[1], tkey[2], self.info.get('own'))
                t.frame_idx = max(0, idx - tkey[1]) - 1 if mode == 'comet' else -1
                of = self._of
                if of is not None and of._trail_key == tkey and t.frame_idx < of._trail.frame_idx < idx:
                    t.acc, t.frame_idx = _smaller(of._trail.acc, self._f, of.sky.shape), of._trail.frame_idx      # not every frame again
                self._trail, self._trail_key = t, tkey
            gone = self.gone(params)
            for j in range(t.frame_idx + 1, idx):
                if j not in gone:
                    t.add(self._get_proxy(j) * np.float32(2.0 ** df['ev'][j]) * np.asarray(df['wb'][j], np.float32),
                          steady.hide(j, self.sky.shape) if steady else None)
                t.frame_idx = j
            st = t.copy()
        lin, tap = self._mended(idx, steady), {}
        fp['tap'] = tap
        y = timelapse.develop_frame(lin, self.sky, self.info, fp, df_ev=df['ev'][idx], df_wb=df['wb'][idx], trail_state=st,
                                    band=band, frame=idx, hide=steady.hide(idx, self.sky.shape) if steady else None)
        if view == 'mw':
            y = y * (.25 + .75 * (band.mask(idx, self.sky) if band else np.zeros_like(self.sky)))[..., None]
        part = self._shown(params, idx, y.shape[1], y.shape[0])
        (self._of or self).window = None if part is None else tuple(v / s for v, s in zip(part[2], (y.shape[1], y.shape[0]) * 2))
        if part:
            y, tap['raw'] = (timelapse.warp_box(a, part[2], *part[:2]) for a in (y, tap['raw']))
        elif timelapse.has_motion(params):
            t = self._at(params)[idx]
            y = timelapse.ken_burns_warp(y, t, y.shape[1], y.shape[0], params)
            tap['raw'] = timelapse.ken_burns_warp(tap['raw'], t, y.shape[1], y.shape[0], params)
        self._tapped(tap)
        if view == 'line':
            sky_draw = timelapse.warp_box(self.sky, part[2], *part[:2]) if part else \
                self.sky if not timelapse.has_motion(params) else timelapse.ken_burns_warp(
                self.sky, self._at(params)[idx], y.shape[1], y.shape[0], params)
            y = nightscape.draw_line(y, sky_draw)
        y = self._crop(y)
        self.last_ms = int((time.time() - t0) * 1000)
        return y, y
