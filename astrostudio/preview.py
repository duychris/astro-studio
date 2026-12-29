"""Fast finishing preview: the finish step on a downsized copy, with pixel radii scaled and the black
point taken from the full-size image, so slider moves render in about a second."""
import copy
import json
import time

import cv2
import numpy as np

from . import cleanlook, components, finishing, milkyway, mwlayers, nightscape, post, skyplates, timelapse, trails
from .imageio import load_fits_rgb


def _shrink(a, width):
    h, w = a.shape[:2]
    if w <= width:
        return a.copy(), 1.0
    s = width / w
    # point sampling, not averaging: keeps the per-pixel noise of the full image, so the black-point clip
    # and the stretch give the same sky brightness as the full render (averaging made skies ~13 % darker)
    return cv2.resize(a, (width, int(round(h * s))), interpolation=cv2.INTER_NEAREST), s


class FinishPreview:
    def __init__(self, linear_path, starless_path, width=1200, crops=()):
        self.crops = crops
        full = load_fits_rgb(linear_path)
        sl = load_fits_rgb(starless_path)
        self.full_shape = full.shape
        self.anchor = finishing.anchors(sl)
        self.full, self.scale = _shrink(full, width)
        self.sl, _ = _shrink(sl, width)
        self._big = (full, sl)        # kept until the Ha / RGB reference is measured on the full-size pair
        self._stars = self._star_pixels(full, sl)
        self.ha_ref = self.ha_known = None
        self._linear = linear_path
        self._clean = self._quick = self._core_key = self._split_key = self._big_last = None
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
        full render, then the big arrays are let go. A few seconds; the preview thread runs it while idle."""
        if self.ha_ref is None:
            self._clean_pair()
            self.ha_ref = components.reference(*self._big, log=lambda *_: None)
            self.ha_known = skyplates.known_hydrogen(self._big[1], self._linear)
            self._big = None
        return self.ha_ref

    def _clean_pair(self):
        """The small pair for the 'clean' look: averaged, since that look has no noise-based clip and point sampling
        would show noise the full render smooths away. Its noise figures come from the full-size pair."""
        if self._clean is None:
            full, sl = self._big
            size = self.full.shape[1::-1]
            self._clean = [cv2.resize(x, size, interpolation=cv2.INTER_AREA) for x in (full, sl)]
            self.anchor['clean'] = cleanlook.measure(full, sl)
        return self._clean

    VIEWS = ('final', 'ha', 'rgb', 'sky', 'stars')

    def render(self, params, view='final'):
        """view: final image, or one layer alone (ha, rgb, sky, stars) with the sliders applied"""
        t0 = time.time()
        p = dict(params)
        p['scale'] = self.scale
        pair = self._clean_pair() if p.get('look') == 'clean' else (self.full, self.sl)
        p['anchor'] = self.anchor
        if view in ('ha', 'rgb'):
            y = self._crop(self._layer(p, view, pair[1]))
            self.last_ms = int((time.time() - t0) * 1000)
            return y, y
        if components.active(p):
            p['ha_ref'] = self.ensure_ref()
            if p.get('look') == 'clean' and not p.get('ha_local'):
                p['ha_known'] = self.ha_known
        key = self._key(p)
        if key != self._core_key:
            self._core = finishing.finish_core(*pair, p, log=lambda *_: None)
            self._core_key = key
            if self._stars is None:                        # the quick copy: same stars as on the main one
                if self._big_last is not None:
                    self._core['big_stars'] = self._big_last
            elif self.scale < 1:
                self._core['big_stars'] = self._big_last = self._big_stars(self._core)
        lay = {}
        final, neb = finishing.post(self._core, p, log=lambda *_: None, layers=lay)
        if view == 'sky':
            final = finishing.sky_view(final, self._core)
        elif view == 'stars':
            final = lay['stars']
        self.last_ms = int((time.time() - t0) * 1000)
        return self._crop(final), self._crop(neb)

    @staticmethod
    def _key(p):
        return json.dumps({k: v for k, v in p.items() if k not in finishing.POST_KEYS and k != 'anchor'}, sort_keys=True, default=str)

    def _layer(self, p, view, sl):
        """The Ha or RGB part alone. The split is kept, so its sliders only scale it."""
        ref = self.ensure_ref()
        key = (p.get('look') == 'clean', bool(p.get('ha_local')), float(p.get('ha_cut') or 1.0))
        if key != self._split_key:
            self._split = components.split(sl, ref, local=key[1], scale=self.scale, cut=key[2], known=self.ha_known if key[0] and not key[1] else None)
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
            if p.get('look') == 'clean' and not p.get('ha_local'):
                p['ha_known'] = self.ha_known
        return self._key(p) != self._core_key

    def quick(self, params, view='final'):
        """The same picture at half the size, a quarter of the work: shown while a slow slider is moving."""
        if self._quick is None:
            q = self._quick = copy.copy(self)
            size = (max(1, self.full.shape[1] // 2), max(1, self.full.shape[0] // 2))
            q.full, q.sl = (cv2.resize(x, size, interpolation=cv2.INTER_NEAREST) for x in (self.full, self.sl))
            q._clean = [cv2.resize(x, size, interpolation=cv2.INTER_AREA) for x in self._clean_pair()]
            q.scale, q._stars, q._big, q._quick = self.scale / 2, None, None, None
            q._core_key = q._split_key = None
        q = self._quick
        q.ha_ref = self.ensure_ref() if components.active(params) else self.ha_ref
        q.ha_known = self.ha_known
        q._big_last = None if self._big_last is None else cv2.resize(self._big_last, q.full.shape[1::-1], interpolation=cv2.INTER_NEAREST)
        out = q.render(params, view)
        self.last_ms = q.last_ms
        return out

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


class PanoPreview:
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
    slow = staticmethod(lambda *_: False)            # fast enough to need no quick copy
    _crop = FinishPreview._crop
    linear_view = FinishPreview.linear_view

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

    def quick(self, params, view='final'):
        return self._draw(self._small, params, view)

    def render(self, params, view='final'):
        if self._core is None:
            self._core = milkyway.prepare(*self._inputs)
            self._inputs = None                          # the full-size pictures are not needed any more
        return self._draw(self._core, params, view)


class LayersPreview:
    """The same picture edited region by region ('mw_layers'). view: the picture, or one region with the rest dark"""
    VIEWS = ('final', *mwlayers.REGIONS)

    def __init__(self, linear, starless, mask, info, crops=(), width=1600):
        from .stages_milkyway import how_shown, load_inputs
        self.crops = crops
        self.how = how_shown(info)
        rgb, sl, m, sol, flat = load_inputs(linear, starless, mask, info)
        h, w = m.shape
        self.full_shape = rgb.shape
        self.scale = min(1.0, width / w)
        self.full = cv2.resize(rgb, (min(width, w), int(round(min(width, w) * h / w))), interpolation=cv2.INTER_AREA)
        self._core = mwlayers.prepare(rgb, sl, m, sol, flat, work=width, own=bool(self.how['unit']))
        self.has_ha = self._core['has_ha']
        self.has_land = bool(m.min() < .5)
        self.last_ms = 0

    ensure_ref = staticmethod(lambda: None)
    slow = staticmethod(lambda *_: False)
    _crop = FinishPreview._crop
    linear_view = FinishPreview.linear_view
    no_sky = property(lambda self: self._core['model'] is False)           # background extraction was asked for, with too little sky to do it

    def render(self, params, view='final'):
        t0 = time.time()
        y = self._crop(mwlayers.develop(self._core, {**params, **self.how}, view=view))
        self.last_ms = int((time.time() - t0) * 1000)
        return y, y


class TrailsPreview:
    """Star trails ('trails_finish'). view: the picture, or 'line' = with the border between sky and land"""
    VIEWS = ('final', 'line')

    def __init__(self, *paths, crops=(), width=1600):
        from .stages_trails import open_layers
        self.crops = crops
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

    def render(self, params, view='final'):
        t0 = time.time()
        y = trails.develop(self._c, params)
        if view == 'line':
            y = nightscape.draw_line(y, self._c.sky)
        y = self._crop(y)
        self.last_ms = int((time.time() - t0) * 1000)
        return y, y


class TimelapsePreview:
    """Fast timeline preview for timelapse ('timelapse_finish') backed by 16-bit linear proxies."""
    VIEWS = ('final', 'line')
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
        sky = nightscape.load_mask(mask_path)
        self.sky = cv2.resize(sky, (self.info['proxy_width'], self.info['proxy_height']), interpolation=cv2.INTER_AREA)
        self.full = timelapse.read_proxy(self.proxy_dir / self.frames[0]['proxy']) if self.frames else np.zeros((16, 16, 3), np.float32)
        self._cache = OrderedDict()
        self._df_key = None
        self._df = None
        self._trail_key = None
        self._trail = None
        self._max_cache = max(8, int(self.CACHE / max(self.info['proxy_width'] * self.info['proxy_height'] * 6, 1)))
        self.last_ms = 0

    ensure_ref = staticmethod(lambda: None)
    slow = staticmethod(lambda *_: False)
    _crop = FinishPreview._crop
    linear_view = FinishPreview.linear_view

    def frame_info(self, idx):
        i = max(0, min(self.frame_count - 1, int(idx)))
        return self.frames[i]

    def _get_proxy(self, idx):
        if idx in self._cache:
            self._cache.move_to_end(idx)
        else:
            self._cache[idx] = timelapse.read_proxy_u16(self.proxy_dir / self.frames[idx]['proxy'])
            if len(self._cache) > self._max_cache:
                self._cache.popitem(last=False)
        return timelapse.proxy_linear(self._cache[idx])

    def _deflicker(self, params):
        key = tuple(round(float(params.get(k, timelapse.DEFAULTS[k]) or 0.0), 4)
                    for k in ('deflicker', 'deflicker_smooth', 'holy_grail', 'deflicker_wb'))
        if key != self._df_key:
            self._df = timelapse.compute_deflicker(self.frames, params)
            self._df_key = key
        return self._df

    def curves(self, params):
        return self._deflicker(params)

    def render(self, params, view='final'):
        t0 = time.time()
        idx = max(0, min(self.frame_count - 1, int(params.get('_frame', 0) or 0)))
        df = self._deflicker(params)
        fp = timelapse.resolve_frame_params(params, idx, self.frame_count)
        mode = params.get('trail_mode', 'none')
        st = None
        if mode != 'none':
            tkey = (mode, int(params.get('trail_len', 20) or 20), round(float(params.get('trail_fade', 0.0) or 0.0), 4),
                    self._df_key)
            # kept: the trail of the frames before this one. develop_frame adds this one to a copy, so drawing the same
            # frame again (a slider moved) starts from the same trail, and the next frame goes on from it
            t = self._trail
            if t is None or self._trail_key != tkey or t.frame_idx >= idx or (mode == 'comet' and t.frame_idx < idx - 1 - tkey[1]):
                t = timelapse.TrailState(mode, tkey[1], tkey[2], self.info.get('own'))
                t.frame_idx = max(0, idx - tkey[1]) - 1 if mode == 'comet' else -1
                self._trail, self._trail_key = t, tkey
            for j in range(t.frame_idx + 1, idx):
                t.add(self._get_proxy(j) * np.float32(2.0 ** df['ev'][j]) * np.asarray(df['wb'][j], np.float32))
                t.frame_idx = j
            st = t.copy()
        lin = self._get_proxy(idx)
        y = timelapse.develop_frame(lin, self.sky, self.info, fp, df_ev=df['ev'][idx], df_wb=df['wb'][idx], trail_state=st)
        if timelapse.has_motion(params):
            t = idx / max(self.frame_count - 1, 1)
            y = timelapse.ken_burns_warp(y, t, y.shape[1], y.shape[0], params)
        if view == 'line':
            sky_draw = self.sky if not timelapse.has_motion(params) else timelapse.ken_burns_warp(
                self.sky, idx / max(self.frame_count - 1, 1), y.shape[1], y.shape[0], params)
            y = nightscape.draw_line(y, sky_draw)
        y = self._crop(y)
        self.last_ms = int((time.time() - t0) * 1000)
        return y, y
