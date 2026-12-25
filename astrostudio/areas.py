"""Single objects of a deep-sky picture, chosen by the user and adjusted alone: M31 brighter, the sky and M110 as they are.

An area is a dict in the parameters of 'finish': {'name', 'file' (mask in the project folder, 8 bit, 255 = the object, of the whole
picture before any crop), and the sliders of DEFAULTS that were moved}. Only the starless layer is changed, so the stars in front of a
galaxy keep their light and size. With every slider at 0 nothing changes, not a single value.

objects() names what the picture shows, from its place in the sky and the catalogue the app has; that also tells the AI model
(landai.py) where to look and how large the thing is."""
import re
from pathlib import Path

import cv2
import numpy as np

DEFAULTS = {'ev': 0.0, 'sat': 0.0, 'temp': 0.0, 'detail': 0.0, 'soft': .3}
MOVES = ('ev', 'sat', 'temp', 'detail')           # 'soft' alone changes nothing
SOFT = .03                                        # of the width: how far a mask fades out at soft = 1
DETAIL = .004                                     # of the width: what counts as fine structure
LEAST = .012                                      # of the width: a smaller object is not worth a name in the list
MOST = 40


def moved(a):
    return any(abs(float(a.get(k) or 0)) > 1e-9 for k in MOVES)


def clean(areas):
    """what a project may hold, without what says nothing"""
    out = []
    for a in areas or ():
        if isinstance(a, dict) and a.get('file'):
            out.append({'name': str(a.get('name') or ''), 'file': Path(str(a['file'])).name,
                        **{k: round(float(a[k]), 4) for k, v in DEFAULTS.items() if k in a and abs(float(a[k]) - v) > 1e-9}})
    return out


def load(root, areas, log=lambda *_: None):
    """-> the areas with their masks (float32, 0..1) under 'm', for finishing.post(); None when no slider was moved"""
    out = []
    for a in clean(areas):
        if moved(a) and not (Path(root) / a['file']).is_file():
            log(f"   ! mất tệp vùng chọn {a['file']}, vật này không được chỉnh riêng")
        elif moved(a):
            m = cv2.imdecode(np.fromfile(str(Path(root) / a['file']), np.uint8), cv2.IMREAD_GRAYSCALE)
            if m is None:
                raise RuntimeError(f"không đọc được vùng chọn {a['file']}")
            out.append({**a, 'm': m.astype(np.float32) / 255})
    return out or None


def feather(m, size, soft):
    """the mask at the size of the picture, fading out on both sides of its edge"""
    m = cv2.resize(m, size, interpolation=cv2.INTER_AREA if size[0] < m.shape[1] else cv2.INTER_LINEAR)
    s = max(.0008, SOFT * float(soft)) * size[0]
    s = min(s, max(.5, .35 * np.sqrt(float(m.sum()) / np.pi)))                    # a small object must not melt away
    return np.clip(cv2.GaussianBlur(m, (0, 0), s), 0, 1)


def apply(neb, areas, sky=None):
    """neb: the starless layer after its stretch, 0..1; areas: from load(); sky: bool, where the picture shows empty sky"""
    h, w = neb.shape[:2]
    level = None
    for a in areas or ():
        if not moved(a) or 'm' not in a:
            continue
        v = {**DEFAULTS, **a}
        m = feather(a['m'], (w, h), v['soft'])[..., None]
        y = neb
        if v['ev']:                                      # the light above the sky: the sky inside the edge stays where it is
            if level is None:
                px = neb[::4, ::4][sky[::4, ::4]] if sky is not None and sky[::4, ::4].sum() > 200 else neb[::4, ::4].reshape(-1, 3)
                level = np.median(px, 0) if sky is not None else np.percentile(px, 25, 0)
            over = np.clip(np.maximum(y - level, 0) / np.maximum(1 - level, 1e-6), 0, 1)
            top, g = np.maximum(over.max(2, keepdims=True), 1e-6), 2. ** float(v['ev'])
            y = np.minimum(y, level) + (1 - level) * over * (((1 - (1 - top) ** g) / top) if g > 1 else g)       # three colours by the same factor
        if v['detail']:
            lum = y.mean(2)
            fine = lum - cv2.GaussianBlur(lum, (0, 0), DETAIL * w)
            y = y * np.clip(1 + 1.4 * float(v['detail']) * fine / np.maximum(lum, .02), .2, 3)[..., None]
        if v['temp']:
            t = .25 * float(v['temp'])
            k = np.float32([1 + t, 1, 1 - t])
            lum = y.mean(2, keepdims=True)
            y = y * k
            y = y * lum / np.maximum(y.mean(2, keepdims=True), 1e-6)
        if v['sat']:
            lum = y.mean(2, keepdims=True)
            y = lum + (y - lum) * (1 + float(v['sat']))
        neb = np.clip(neb + (np.clip(y, 0, 1) - neb) * m, 0, 1).astype(np.float32)
    return neb


# ---------------------------------------------------------------- names
def objects(header, shape):
    """header: of the picture as FITS (rows from the bottom), with its place in the sky; shape: (h, w)
    -> [{'name', 'alias', 'x', 'y' (0..1 from the top left), 'r' (radius, share of the width)}], Messier first, then by size; [] = place not known"""
    from astropy.wcs import WCS

    from . import camera
    if 'CRVAL1' not in header or 'TAN' not in str(header.get('CTYPE1')):
        return []
    h, w = shape
    wcs = WCS(header, naxis=2)
    scale = float(np.sqrt(abs(np.linalg.det(wcs.pixel_scale_matrix))))                      # degrees a pixel
    rows = [r for r in camera.catalogue_objects() if r[3] / 60 / scale > LEAST * w]
    if not rows:
        return []
    ra, dec = (np.array([r[i] for r in rows], float) for i in (1, 2))
    ra0, dec0 = (float(q) for q in wcs.all_pix2world([[(w - 1) / 2, (h - 1) / 2]], 0)[0])
    a, d, a0, d0 = (np.radians(q) for q in (ra, dec, ra0, dec0))
    near = np.sin(d) * np.sin(d0) + np.cos(d) * np.cos(d0) * np.cos(a - a0) > np.cos(np.radians(min(80, .6 * scale * np.hypot(h, w))))
    rows, ra, dec = [r for r, k in zip(rows, near) if k], ra[near], dec[near]
    if not rows:
        return []
    x, y = wcs.wcs_world2pix(ra, dec, 0)                                                    # without the bend of the lens: near enough to point at
    out = []
    for (name, _, _, size, alias), px, py in zip(rows, x, y):
        if 0 <= px < w and 0 <= py < h:
            out.append({'name': name, 'alias': alias, 'x': float((px + .5) / w), 'y': float(1 - (py + .5) / h), 'r': size / 60 / scale / 2 / w})
    out.sort(key=lambda o: (not re.match(r'M\d', o['name']), -o['r']))
    seen, kept = [], []
    for o in out:                                                                           # M31 and NGC 224 are one thing
        if all(np.hypot(o['x'] - q['x'], (o['y'] - q['y']) * h / w) > .3 * min(o['r'], q['r']) or not .4 < o['r'] / q['r'] < 2.5 for q in seen):
            kept.append(o)
        seen.append(o)
    return kept[:MOST]


def best_piece(found, r, shape):
    """found: [(score, uint8 mask), ...] of landai.pieces_at(); which of them is as large as the catalogue
    says (r: radius, share of the width; shape: of the picture), or None when none is near it"""
    h, w = shape
    want = np.pi * r * r * w / h                                                            # share of the picture, seen face-on
    share = [max((m > 127).mean(), 1e-6) for _, m in found]
    good = [i for i, s in enumerate(share) if want / 12 < s < 3 * want]           # a galaxy seen from the side covers far less than its circle
    return min(good, key=lambda i: abs(np.log(share[i] / want)) - found[i][0]) if good else None
