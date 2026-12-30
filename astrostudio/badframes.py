"""Frames spoilt by light that is not sky: a lamp shining into the lens, a lit band, a torch, a passing cloud.

Each frame's empty-sky map is compared with the frames most like it, taken shortly before or after. What the lens does (dark
corners) and what is in the sky (nebulae) is in both and drops out; light that came into one frame only stays. Satellites and
planes are too thin to show here: rejection while stacking takes care of them."""
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

CELLS = 60               # cells along the long side of the map
NEAR = 8                 # frames before and after to pick companions from
LIKE = 4                 # companions
LEVEL = 0.02             # light added, as part of the sky level of the preview, before a frame is worth a word
STRONG = 4.0             # ... and this many times the usual difference between two frames
AREA = 0.02              # ... over this part of the picture
RESTLESS = 0.02          # usual difference between two frames from which a set is not one series of the same sky
MANY = 0.5               # more frames than this flagged: the set is like that, no single frame is to blame


def sky_map(img):
    """Star-proof brightness of each cell of a grey picture; the level of the whole frame is taken out."""
    s = max(4, max(img.shape) // CELLS)
    h, w = img.shape[0] // s, img.shape[1] // s
    t = max(1, s // 10)
    a = img[:h * s, :w * s].reshape(h, s, w, s)[:, ::t, :, ::t].transpose(0, 2, 1, 3).reshape(h, w, -1)
    m = np.percentile(a, 40, axis=2).astype(np.float32)
    return m / max(float(np.median(m)), 1e-3), float(np.median(m))


@lru_cache(8)
def _slopes(h, w):
    y, x = np.mgrid[-1:1:h * 1j, -1:1:w * 1j]
    return np.stack([np.ones_like(x), x, y, x * x, x * y, y * y], -1)


def _smooth_part(d, keep):
    """broad slope of a map (order 2), from the cells in `keep`"""
    A = _slopes(*d.shape)
    B, v = A[keep], d[keep].astype(np.float64)
    try:
        c = np.linalg.solve(B.T @ B, B.T @ v)              # several times as fast as lstsq, to the same digits
    except np.linalg.LinAlgError:                          # the cells kept lie in one line
        c = np.linalg.lstsq(B, v, rcond=None)[0]
    return A @ c


def _extra(a, b):
    """what map a has over map b, broad slope removed (sky glow changes slowly during the night); (map, spread)"""
    d = a - b                          # light adds up; a ratio would blow up the noise of dark corners
    d = cv2.medianBlur(d.astype(np.float32), 3)
    keep = np.ones(d.shape, bool)
    for _ in range(4):
        r = d - _smooth_part(d, keep)
        m = float(np.median(r[keep]))
        sd = 1.4826 * float(np.median(np.abs(r[keep] - m))) + 1e-4
        new = np.abs(r - m) < 2.5 * sd
        if new.mean() < 0.4 or (new == keep).all():
            break
        keep = new
    return r - m, sd


def _companions(maps, i, leave=(), known=None):
    """the frames most like frame i, taken shortly before or after: at most LIKE, and only those about as close as the closest.
    known: how much two frames differ, kept from one call to the next; it is the same both ways"""
    a, known = maps[i], {} if known is None else known

    def apart(j):
        at = min(i, j), max(i, j)
        if at not in known:
            known[at] = float(np.sqrt(np.mean(_extra(a, maps[j])[0] ** 2)))
        return known[at]
    # by all that differs, not the robust spread: a nebula in one of them only means another field of a mosaic
    near = [(apart(j), j) for j in range(max(0, i - NEAR), min(len(maps), i + NEAR + 1))
            if j != i and j not in leave and maps[j] is not None and maps[j].shape == a.shape]
    near.sort()
    return [j for s, j in near[:LIKE] if s < 1.6 * near[0][0] or j in [q for _, q in near[:2]]]


def _compare(maps, i, leave=(), known=None):
    """frame i against its companions: (map of the light it has more, spread, how far the companions differ) or None"""
    near = _companions(maps, i, leave, known) if maps[i] is not None else []
    if len(near) < 2:
        return None                                                   # two frames that differ: nobody knows which one is bad
    ref = np.stack([maps[j] for j in near])
    mid = np.median(ref, 0)
    d, sd = _extra(maps[i], mid)
    # where the companions differ among themselves too (a tree in the wind, a bright star) nothing can be said
    # (one of them may be spoilt itself, so from three on the largest difference is left out)
    apart = np.sort(np.stack([np.abs(_extra(r, mid)[0]) for r in ref]), 0)
    return d, sd, cv2.dilate(apart[-2 if len(near) > 2 else -1].astype(np.float32), np.ones((3, 3)))


def _judge(seen, usual):
    """the strongest patch of extra light, or None"""
    d, _, loose = seen
    lit = ((d > max(LEVEL, 3 * usual)) & (d > 1.5 * loose)).astype(np.uint8)
    lit = cv2.morphologyEx(lit, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    k, lab, stat, _ = cv2.connectedComponentsWithStats(lit, connectivity=8)
    best = None
    for q in range(1, k):
        x, y, w, h, area = (int(v) for v in stat[q])
        top = float(np.percentile(d[lab == q], 75))
        if area >= AREA * d.size and top >= max(LEVEL, STRONG * usual) and (best is None or top * area ** .5 > best[0]):
            best = (top * area ** .5, top, (x, y, w, h))
    if not best:
        return None
    x, y, w, h = best[2]
    H, W = d.shape
    band = (w > .4 * W and w > 2.5 * h) or (h > .4 * H and h > 2.5 * w)
    return {'why': 'band' if band else 'glow', 'strength': round(best[1], 4),
            'box': (x / W, y / H, (x + w) / W, (y + h) / H)}


def check_maps(maps):
    """maps: list of sky maps or None -> per frame None or {'why': 'band'|'glow', 'strength', 'box': (x0, y0, x1, y1) 0..1}.
    Nothing is reported for a set whose frames differ too much from each other (a panorama, a walk through the garden)."""
    known = {}
    seen = {i: c for i in range(len(maps)) if (c := _compare(maps, i, known=known))}
    if not seen:
        return [None] * len(maps)
    usual = float(np.median([c[1] for c in seen.values()]))           # not the frame's own: a spoilt one is restless itself
    if usual > RESTLESS:
        return [None] * len(maps)
    out = [_judge(seen[i], usual) if i in seen else None for i in range(len(maps))]
    bad = {i for i, r in enumerate(out) if r}
    if len(bad) > MANY * len(seen):
        return [None] * len(maps)
    # a spoilt frame can put a clean neighbour in a bad light: look at the suspects again without the other suspects
    for i in sorted(bad, key=lambda i: out[i]['strength']):
        c = _compare(maps, i, bad - {i}, known)
        if c:
            out[i] = _judge(c, usual)
            if not out[i]:
                bad.discard(i)
    return out


def _map(path):
    from .mosaic import _look
    try:
        img = _look(path)
        return None if img is None else sky_map(img)[0]
    except Exception:  # noqa: BLE001 - a broken file is left to the stack step
        return None


def same(path):
    """one spelling per file, to compare paths from the project file with paths from the disk"""
    return str(path).replace('\\', '/').lower()


def worth_checking(files, focal=None):
    """Deep-sky sets only: with a wide lens the land, the sea and people with lamps change from frame to frame anyway."""
    from . import camera
    from .scan import PANO_FOCAL, TIFF_EXT
    files = [Path(f) for f in files]
    if len(files) < 3:
        return False
    if not focal and files[0].suffix.lower() in camera.RAW_EXT + TIFF_EXT:
        focal = camera.read_exif(files[0]).get('focal')
    return not 0 < (focal or 0) <= PANO_FOCAL


def check(files, focal=None):
    """-> [{'file', 'why', 'strength', 'box'}] for the frames that look spoilt. About 0.1 s a frame."""
    from concurrent.futures import ThreadPoolExecutor
    files = [str(f) for f in files]
    if not worth_checking(files, focal):
        return []
    with ThreadPoolExecutor(4) as pool:
        maps = list(pool.map(_map, files))
    return [{'file': f.replace('\\', '/'), **r} for f, r in zip(files, check_maps(maps)) if r]


def picture(bad):
    """the frame of one check() entry as 8-bit RGB, brightened, with the suspicious part framed"""
    from .mosaic import _look
    img = _look(bad['file'])
    if img is None:
        return None
    h, w = img.shape
    k = min(1.0, 1600 / w)
    img = cv2.resize(img, (round(w * k), round(h * k)), interpolation=cv2.INTER_AREA)
    lo, mid = np.percentile(img, 0.5), float(np.median(img))
    g = np.clip((img - lo) / max(4 * (mid - lo), 1), 0, 1)
    rgb = np.repeat((g * 255).astype(np.uint8)[..., None], 3, 2)
    h, w = g.shape
    if bad.get('box'):
        x0, y0, x1, y1 = bad['box']
        cv2.rectangle(rgb, (int(x0 * w) + 2, int(y0 * h) + 2), (int(x1 * w) - 3, int(y1 * h) - 3), (255, 176, 64), 3)
    return rgb.copy()
