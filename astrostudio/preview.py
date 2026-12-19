"""Fast finishing preview: the finish step on a downsized copy, with pixel radii scaled and the black
point taken from the full-size image, so slider moves render in about a second."""
import json
import time

import cv2
import numpy as np

from . import cleanlook, components, finishing, nightscape, post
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
        self.ha_ref = None
        self._clean = None
        self.width = width
        self.last_ms = 0

    def ensure_ref(self):
        """Star colour, sky pedestal and noise for the Ha / RGB split: measured on the full-size images, like the
        full render, then the big arrays are let go. A few seconds; the preview thread runs it while idle."""
        if self.ha_ref is None:
            self._clean_pair()
            self.ha_ref = components.reference(*self._big, log=lambda *_: None)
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
        p['layers'] = view in ('ha', 'rgb')
        if components.active(p) or p['layers']:
            p['ha_ref'] = self.ensure_ref()
        key = json.dumps({k: v for k, v in p.items() if k not in finishing.POST_KEYS and k != 'anchor'}, sort_keys=True, default=str)
        if key != getattr(self, '_core_key', None):
            self._core = finishing.finish_core(*pair, p, log=lambda *_: None)
            self._core_key = key
        lay = {}
        final, neb = finishing.post(self._core, p, log=lambda *_: None, layers=lay)
        if view in ('ha', 'rgb'):
            final = finishing.part_view(self._core, view)
        elif view == 'sky':
            final = finishing.sky_view(final, self._core)
        elif view == 'stars':
            final = lay['stars']
        self.last_ms = int((time.time() - t0) * 1000)
        return self._crop(final), self._crop(neb)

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
