"""Mosaics of the deep sky: tell from the stars whether pictures show one field or several fields side by side, and join
the fields into one picture.

Two uses: stacked pictures that carry a plate solve (`layout`), and the raw frames of one night, straight from the camera
(`split`). Raw frames are compared with each other by star pattern first, which needs neither coordinates nor a focal
length; only when more than one field turns up are the fields looked up on the sky.

Small shifts are no mosaic: dithering, another night framed a little differently, a camera turned about the same centre,
or a long lens inside the field of a short one."""
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from scipy.spatial import cKDTree

from .imageio import TIFF_EXT, imread

APART = 0.30            # centres further apart than this part of the short side: another field
INSIDE = 0.85           # a picture this much inside another one adds no new sky
TOUCH = 0.01            # overlap (part of the smaller picture) from which two fields can be joined
RIM = 0.35              # this part of the short side, from the edge inwards: the sky of a field is less certain there
SAMPLE = 48             # frames looked at while scanning a folder; the stack step looks at all of them
MAX_PIXELS = 100e6      # a bigger mosaic is made on coarser pixels: the later steps hold several copies in memory


# ---------------------------------------------------------------- where pictures lie on the sky
def _vec(ra, dec):
    ra, dec = np.radians(np.asarray(ra, float)), np.radians(np.asarray(dec, float))
    return np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)], -1)


def corners(w, shape):
    """(ra, dec) of the four corners of an H x W picture"""
    H, W = shape
    return np.stack(w.all_pix2world([0, W - 1, W - 1, 0], [0, 0, H - 1, H - 1], 0), 1)


def layout(footprints):
    """footprints: the corners of each picture as (N, 2) ra, dec in degrees, or None where they are not known.
    -> {'mosaic': bool, 'field': number of the field of each picture (None = unknown), 'fields': how many can be joined,
        'apart': pictures that touch nothing of the main group}"""
    known = [i for i, f in enumerate(footprints) if f is not None]
    out = {'mosaic': False, 'field': [None] * len(footprints), 'fields': min(1, len(known)), 'apart': []}
    if not known:
        return out
    v = [_vec(*np.asarray(footprints[i]).T) for i in known]
    # one flat map around the middle; what lies more than 80 degrees from it cannot touch it anyway
    c = np.concatenate(v).mean(0)
    if np.linalg.norm(c) < 0.2:
        c = v[0].mean(0)
    c = c / np.linalg.norm(c)
    e = np.cross([0, 0, 1.0], c) if abs(c[2]) < 0.99 else np.array([1.0, 0, 0])
    e /= np.linalg.norm(e)
    n = np.cross(c, e)
    poly = []
    for q in v:
        z = q @ c
        far = z.min() < 0.17
        p = np.stack([q @ e, q @ n], 1) / np.maximum(z, 0.17)[:, None]
        poly.append(None if far else cv2.convexHull(np.degrees(p).astype(np.float32)))
    area = [0.0 if p is None else cv2.contourArea(p) for p in poly]
    mid = [None if p is None else p[:, 0].mean(0) for p in poly]
    side = [0.0 if p is None else min(cv2.minAreaRect(p)[1]) for p in poly]

    def common(i, j):
        if poly[i] is None or poly[j] is None or min(area[i], area[j]) <= 0:
            return 0.0
        return cv2.intersectConvexConvex(poly[i], poly[j])[0] / min(area[i], area[j])

    def same(i, j):
        k = common(i, j)
        return k >= INSIDE or (k > 0 and np.hypot(*(mid[i] - mid[j])) < APART * min(side[i], side[j]))
    first, field = [], {}
    for i in sorted(range(len(known)), key=lambda i: -area[i]):
        hit = next((k for k, j in enumerate(first) if same(i, j)), None)
        if hit is None:
            hit = len(first)
            first.append(i)
        field[i] = hit
    # fields that touch, directly or through others
    group = list(range(len(first)))
    for a in range(len(known)):
        for b in range(a):
            if common(a, b) >= TOUCH:
                ga, gb = group[field[a]], group[field[b]]
                group = [ga if g == gb else g for g in group]
    count = {g: (group.count(g), sum(group[field[i]] == g for i in field)) for g in set(group)}
    main = max(count, key=lambda g: count[g])
    out['fields'] = count[main][0]
    out['mosaic'] = out['fields'] > 1
    for i, k in enumerate(known):
        out['field'][k] = field[i]
        if group[field[i]] != main:
            out['apart'].append(k)
    return out


def layout_of_stacks(paths):
    """`layout` from the headers of stacked FITS files; those without a plate solve count as unknown"""
    from astropy.io import fits
    from .wcsalign import read_wcs
    feet = []
    for p in paths:
        try:
            h = fits.getheader(p)
            w = read_wcs(h)
            feet.append(None if w is None else corners(w, (h['NAXIS2'], h['NAXIS1'])))
        except Exception:  # noqa: BLE001 - an unreadable file is only unknown here; combining it reports the reason
            feet.append(None)
    return layout(feet)


# ---------------------------------------------------------------- raw frames
def _look(path):
    """A quick picture of one raw frame: (grey picture, picture width / sensor width). Camera files: the preview inside."""
    from . import camera
    if Path(path).suffix.lower() in camera.RAW_EXT:
        jpg = camera.embedded_jpeg(path)
        if not jpg:
            return None
        buf = np.frombuffer(jpg, np.uint8)
        img = cv2.imdecode(buf, cv2.IMREAD_REDUCED_GRAYSCALE_2 | cv2.IMREAD_IGNORE_ORIENTATION)
        if img is not None and max(img.shape) < 1200:
            img = cv2.imdecode(buf, cv2.IMREAD_GRAYSCALE | cv2.IMREAD_IGNORE_ORIENTATION)
        return None if img is None else img.astype(np.float32)
    if Path(path).suffix.lower() in TIFF_EXT:                  # as it is, like the preview of a RAW file
        d = imread(path, cv2.IMREAD_ANYDEPTH)
        if d is None:
            return None
        d = np.nan_to_num(d.astype(np.float32)) * (65535 if d.dtype.kind == 'f' else 1)
    else:
        from astropy.io import fits
        with fits.open(path, memmap=False) as hl:
            d = next(x.data for x in hl if x.header.get('NAXIS', 0) >= 2).astype(np.float32)
        if d.ndim == 3:
            d = d.mean(0)
    H, W = d.shape[0] // 2 * 2, d.shape[1] // 2 * 2            # 2x2 pixels of the colour filter = one grey pixel
    return cv2.resize(d[:H, :W], (W // 2, H // 2), interpolation=cv2.INTER_AREA)


def _frame(path):
    from .blindsolve import detections
    try:
        img = _look(path)
        if img is None:
            return {'file': str(path), 'xy': np.zeros((0, 2)), 'shape': None}
        return {'file': str(path), 'xy': detections(img, 'points', 200)[:, :2], 'shape': img.shape}
    except Exception:  # noqa: BLE001 - a broken file is left to the stack step
        return {'file': str(path), 'xy': np.zeros((0, 2)), 'shape': None}


def _triangles(xy, near=6):
    """Shapes of the triangles each star makes with its neighbours, and their corners in an order the shape fixes"""
    k = min(near + 1, len(xy))
    _, nb = cKDTree(xy).query(xy, k=k)
    a, b = np.triu_indices(k - 1, 1)
    tri = np.concatenate([np.stack([np.full(len(a), i), nb[i, 1:][a], nb[i, 1:][b]], 1) for i in range(len(xy))])
    tri = np.unique(np.sort(tri, 1), axis=0)
    p = xy[tri]
    opp = np.stack([np.hypot(*(p[:, (i + 1) % 3] - p[:, (i + 2) % 3]).T) for i in range(3)], 1)
    o = np.argsort(opp, 1)
    opp = np.take_along_axis(opp, o, 1)
    ok = opp[:, 0] > 12
    return np.take_along_axis(tri, o, 1)[ok], (opp[:, :2] / opp[:, 2:])[ok]


def match(a, b, n=60):
    """The turn and shift that carries the stars of a onto those of b (2 x 3 matrix), or None when they do not agree"""
    A, B = a['xy'], b['xy']
    if min(len(A), len(B)) < 8:
        return None
    for m in (n, 2 * n):
        ta, sa = _triangles(A[:m])
        tb, sb = _triangles(B[:m])
        if not len(ta) or not len(tb):
            continue
        d, j = cKDTree(sb).query(sa, k=3, distance_upper_bound=0.006)
        i, q = np.nonzero(np.isfinite(d))
        if len(i) < 3:
            continue
        vote = np.zeros((min(m, len(A)), min(m, len(B))), int)
        np.add.at(vote, (ta[i].ravel(), tb[j[i, q]].ravel()), 1)
        u, w = np.nonzero((vote >= 3) & (vote == vote.max(1, keepdims=True)) & (vote == vote.max(0, keepdims=True)))
        if len(u) < 4:
            continue
        cv2.setRNGSeed(1)
        M, _ = cv2.estimateAffinePartial2D(A[u], B[w], method=cv2.RANSAC, ransacReprojThreshold=6, maxIters=4000)
        if M is None or not 0.97 < np.sqrt(abs(np.linalg.det(M[:, :2]))) < 1.03:
            continue
        # every star of a that falls inside b counts, found again or not: chance agreements explain only a few of them
        p = A @ M[:, :2].T + M[:, 2]
        h, w_ = b['shape']
        inside = (p[:, 0] > 0) & (p[:, 1] > 0) & (p[:, 0] < w_) & (p[:, 1] < h)
        got = int((cKDTree(B).query(p[inside])[0] < 6).sum()) if inside.any() else 0
        if got >= max(8, 0.3 * inside.sum()):
            return M
    return None


def _shift(M, a, b):
    """distance between the centres of two matched frames, in short sides of b"""
    (ha, wa), (hb, wb) = a['shape'], b['shape']
    c = M[:, :2] @ [wa / 2, ha / 2] + M[:, 2]
    return float(np.hypot(c[0] - wb / 2, c[1] - hb / 2) / min(hb, wb))


def _solve(fr, scale, catalogue, near, log):
    from . import blindsolve
    try:
        img = _look(fr['file'])
        hit = blindsolve.find(img, scale, catalogue, log, near, budget=45)
    except Exception as e:  # noqa: BLE001 - not placing a field is an answer, not a failure
        log(f'   ! {Path(fr["file"]).name}: {e}')
        return None
    if not hit or 'wcs' not in hit:
        return None
    from astropy.wcs import WCS
    w = WCS(naxis=2)
    w.wcs.ctype = ['RA---TAN', 'DEC--TAN']
    w.wcs.crval, w.wcs.cd = hit['wcs']['crval'], hit['wcs']['cd']
    w.wcs.crpix = np.array(hit['wcs']['crpix']) + 1
    return {'ra': hit['ra'], 'dec': hit['dec'], 'f': hit['f'], 'corners': corners(w, img.shape)}


def _scale(path, width, focal=None, pixelsize=None):
    """focal length in pixels of the quick picture, or None"""
    from . import camera
    ex = {}
    ext = Path(path).suffix.lower()
    if ext in camera.RAW_EXT + TIFF_EXT:
        ex = camera.read_exif(path)
        focal, pixelsize = focal or ex.get('focal'), pixelsize or camera.pixel_size(ex.get('camera') or '')
        if ext in TIFF_EXT:
            return float(focal) * 1000 / (float(pixelsize) * 2) if focal and pixelsize else None
    else:
        from astropy.io import fits
        h = fits.getheader(path)
        focal, pixelsize = focal or h.get('FOCALLEN'), pixelsize or h.get('XPIXSZ')
        if focal and pixelsize:
            return float(focal) * 1000 / (float(pixelsize) * 2)
    if not (focal and pixelsize):
        return None
    # the preview may be full, half or quarter size: the sensor is 24 or 36 mm wide in nearly every camera
    best = min((abs(np.log(k * width * pixelsize / 1000 / s)), k) for s in (36, 23.6, 17.3) for k in (1, 2, 4, 8))
    return float(focal) * 1000 / (float(pixelsize) * best[1])


def split(files, catalogue=None, focal=None, pixelsize=None, sample=None, log=print):
    """Sort raw frames by the field they show.

    -> {'mosaic': bool, 'fields': [{'files', 'ra', 'dec'}], 'apart': [the same, for fields that touch nothing],
        'lost': [files], 'unsure': True when fields differ but their places on the sky are not known}
    'fields' is in the order the frames were taken. sample: look at that many frames only, spread over the set."""
    files = [str(f) for f in files]
    pick = files if not sample or len(files) <= sample else [files[int(i)] for i in np.linspace(0, len(files) - 1, sample)]
    with ThreadPoolExecutor(min(6, max(1, (os.cpu_count() or 4) // 2))) as ex:
        frames = list(ex.map(_frame, pick))
    groups, last, lost, prev, jump = [], None, [], None, False
    for fr in frames:                                # the field of the frame before is the likely one
        if fr['shape'] is None or len(fr['xy']) < 8:
            lost.append(fr)
            continue
        for g in sorted(groups, key=lambda g: g is not last):
            M = match(fr, g['rep'])
            if M is not None and _shift(M, fr, g['rep']) <= APART:
                g['frames'].append(fr)
                last = g
                break
        else:
            last = {'rep': fr, 'frames': [fr]}
            groups.append(last)
        if prev and prev[1] is not last:             # did the camera turn, or did the sky drift through a fixed frame?
            M = match(fr, prev[0])
            jump |= M is None or _shift(M, fr, prev[0]) > APART / 2
        prev = (fr, last)
    if len(groups) > 1 and not jump:
        groups = [{'rep': groups[0]['rep'], 'frames': [f for g in groups for f in g['frames']]}]
    out = {'mosaic': False, 'fields': [], 'apart': [], 'lost': [], 'unsure': False}

    def field(g):
        return {'files': [f['file'] for f in g['frames']], 'ra': g.get('ra'), 'dec': g.get('dec')}
    if len(groups) > 1 and catalogue and Path(catalogue).exists():
        log(f'   {len(groups)} hướng chụp khác nhau: định vị từng hướng')
        near = f = None
        for g in sorted(groups, key=lambda g: -len(g['frames'])):
            scale = f or _scale(g['rep']['file'], g['rep']['shape'][1], focal, pixelsize)
            tries = [g['rep'], g['frames'][len(g['frames']) // 2]] if len(g['frames']) > 2 else [g['rep']]
            for fr in tries:
                hit = _solve(fr, scale, catalogue, near, log)
                if hit:
                    g.update(hit)
                    near, f = near or (hit['ra'], hit['dec']), f or hit['f']
                    break
        lay = layout([g.get('corners') for g in groups])
        merged = {}
        for i, g in enumerate(groups):
            k = lay['field'][i]
            if k is None and len(g['frames']) < 3:   # one or two frames that match nothing: cloud or trailed stars
                lost += g['frames']
            elif k is None:
                merged[('?', i)] = g
            elif k in merged:
                merged[k]['frames'] += g['frames']
            else:
                merged[k] = {**g, 'apart': i in lay['apart']}
        good = [g for g in merged.values() if not g.get('apart')]
        # one or two frames beside a long set: the camera was still being pointed. A mosaic has its fields in like numbers, or three frames of each
        most = max((len(g['frames']) for g in good), default=0)
        stray = [g for g in good if len(g['frames']) < 3 and 8 * len(g['frames']) <= most]
        lost += [f for g in stray for f in g['frames']]
        good = [g for g in good if not any(g is s for s in stray)]
        out['mosaic'] = lay['mosaic'] and len(good) > 1
        out['unsure'] = any('ra' not in g for g in good) and len(good) > 1
        out['fields'] = [field(g) for g in good]
        out['apart'] = [field(g) for g in merged.values() if g.get('apart')]
    else:
        big = [g for g in groups if len(g['frames']) >= 3] or groups[:1]
        lost += [f for g in groups if not any(g is b for b in big) for f in g['frames']]
        out['fields'] = [field(g) for g in big]
        out['unsure'] = len(big) > 1
    order = {f: i for i, f in enumerate(files)}
    for g in out['fields'] + out['apart']:
        g['files'].sort(key=order.get)
    # a frame that shows too few stars to tell goes with the frames taken around it; the stack step drops it if it is bad
    for f in sorted((x['file'] for x in lost), key=order.get):
        if not out['fields']:
            out['lost'].append(f)
            continue
        every = [(abs(order[x] - order[f]), i) for i, g in enumerate(out['fields']) for x in g['files']]
        i = min(every)[1]
        before = max((order[x], j) for j, g in enumerate(out['fields']) for x in g['files'] if order[x] < order[f]) \
            if any(order[x] < order[f] for g in out['fields'] for x in g['files']) else (0, i)
        after = min((order[x], j) for j, g in enumerate(out['fields']) for x in g['files'] if order[x] > order[f]) \
            if any(order[x] > order[f] for g in out['fields'] for x in g['files']) else (0, i)
        if before[1] == after[1]:
            out['fields'][before[1]].setdefault('guessed', []).append(f)
        else:
            out['lost'].append(f)
    for g in out['fields']:
        g['files'] = sorted(g['files'] + g.pop('guessed', []), key=order.get)
    return out


# ---------------------------------------------------------------- joining the fields
def refine(lum, w, catalogue):
    """What a plate solve leaves over: a pixel or two in the middle and more in the corners of a wide lens, enough to double
    the stars where two fields meet. Measured on the stars against the catalogue.
    -> (warp for wcsalign.reproject, stars used, median error in px before, after) or None"""
    from . import blindsolve
    from .wcsalign import pixel_scale
    H, W = lum.shape
    area = H * W * (pixel_scale(w) / 3600) ** 2
    ra, dec = w.all_pix2world([[W / 2, H / 2]], 0)[0]
    # about 420 catalogue stars per picture; the size is rounded so that fields of one camera share a list
    v = blindsolve._sky(str(catalogue)).stars(float(f'{area / 6:.1g}')).cone((ra, dec), np.degrees(np.arctan(
        np.radians(np.hypot(H, W) / 2 * pixel_scale(w) / 3600))) * 1.05).v
    x, y = w.wcs_world2pix(np.degrees(np.arctan2(v[:, 1], v[:, 0])) % 360, np.degrees(np.arcsin(v[:, 2])), 0)
    k = (x > -20) & (y > -20) & (x < W + 20) & (y < H + 20)
    if w.sip is not None:
        x, y = w.all_world2pix(np.degrees(np.arctan2(v[k, 1], v[k, 0])) % 360, np.degrees(np.arcsin(v[k, 2])), 0, quiet=True)
        k = np.ones(len(x), bool)
    cat = np.stack([x[k], y[k]], 1)
    cat = cat[np.isfinite(cat).all(1)]
    seen = blindsolve.detections(lum, 'points', 2000)[:, :2]
    if len(cat) < 40 or len(seen) < 40:
        return None

    def terms(p, order):
        a, b = (p[:, 0] - W / 2) / (W / 2), (p[:, 1] - H / 2) / (W / 2)
        return np.stack([a ** i * b ** j for i in range(order + 1) for j in range(order + 1 - i)], 1)
    tree = cKDTree(seen)
    move, coef, order, before = np.zeros_like(cat), None, 0, None
    for order, reach in ((1, 12), (1, 8), (2, 6), (3, 4), (3, 3), (3, 2.5)):
        d, j = tree.query(cat + move, distance_upper_bound=reach)
        ok = np.isfinite(d)
        if ok.sum() < 40:
            return None
        t, diff = terms(cat[ok], order), seen[j[ok]] - cat[ok]
        if before is None:
            before = float(np.median(np.hypot(*diff.T)))
        keep = np.ones(len(t), bool)
        for _ in range(6):
            coef = np.linalg.lstsq(t[keep], diff[keep], rcond=None)[0]
            r = np.hypot(*(diff - t @ coef).T)
            keep = r < max(3 * np.median(r[keep]), 0.3)
        move = terms(cat, order) @ coef
    after, n = float(np.median(r[keep])), int(keep.sum())
    # stars must cover the picture, or the curve runs wild where there are none
    spread = np.histogram2d(cat[ok][keep][:, 0], cat[ok][keep][:, 1], bins=3, range=[[0, W], [0, H]])[0]
    if n < 40 or (spread > 0).sum() < 8 or after > 1.0:
        return None

    def warp(px, py):
        p = np.stack([np.ravel(px), np.ravel(py)], 1)
        q = p + terms(np.clip(p, [-.05 * W, -.05 * H], [1.05 * W, 1.05 * H]), 3) @ coef
        return q[:, 0].reshape(np.shape(px)), q[:, 1].reshape(np.shape(py))
    return warp, n, before, after


def _cells(a, ok, s):
    """median of each s x s cell (NaN where less than half of it holds data)"""
    h, w = ok.shape[0] // s, ok.shape[1] // s
    t = max(1, s // 12)                                    # every t-th pixel is plenty for a median
    cut = lambda x: x[:h * s, :w * s].reshape(h, s, w, s)[:, ::t, :, ::t].transpose(0, 2, 1, 3).reshape(h, w, -1)  # noqa: E731
    k = cut(ok)
    full = k.mean(2) > 0.5
    out = np.full((a.shape[0], h, w), np.nan)
    for c in range(a.shape[0]):
        out[c][full] = np.nanmedian(np.where(k[full], cut(a[c])[full], np.nan), 1)
    return out


def level(maps, boxes, shape, ref, stiff=20.0):
    """Sky levels of all fields at once. maps: (3, h, w) cell medians of each field, NaN = no data; boxes: (row, column) of
    each map on the grid `shape`. -> smooth corrections, one per map, that make the fields agree wherever they overlap and
    bend as little as possible elsewhere. A field gives way near its own rim, where flattening is least certain, and holds
    in its middle: a corner that came out too bright must not lift the good sky of its neighbour. Going around a ring of fields cannot add up an error, as joining one by one does.
    Also the median difference left in the overlaps."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.linalg import splu
    ids, n = [], 0
    for m in maps:
        k = np.isfinite(m).all(0)
        i = np.full(k.shape, -1)
        i[k] = np.arange(n, n + k.sum())
        n += int(k.sum())
        ids.append(i)
    rows, cols, vals, rhs = [], [], [], np.zeros((n, 3))
    diag = np.full(n, 1e-7)
    diag[ids[ref][ids[ref] >= 0]] = 1e-4                       # the overall level is the reference's

    def tie(u, v, weight, d=None):                               # weight * (x_u - x_v - d)^2
        rows.extend((u, v)), cols.extend((v, u)), vals.extend([np.broadcast_to(-weight, len(u)).astype(float)] * 2)
        np.add.at(diag, u, weight), np.add.at(diag, v, weight)
        if d is not None:
            np.add.at(rhs, u, weight * d), np.add.at(rhs, v, -weight * d)
    for i in ids:
        pad = np.pad((i >= 0).astype(np.uint8), 1)
        t = cv2.distanceTransform(pad, cv2.DIST_L2, 5)[1:-1, 1:-1] / (RIM * min(i.shape))
        t = np.clip(t, 0.1, 1) ** 2
        for u, v, tu, tv in ((i[1:], i[:-1], t[1:], t[:-1]), (i[:, 1:], i[:, :-1], t[:, 1:], t[:, :-1])):
            k = (u >= 0) & (v >= 0)
            tie(u[k], v[k], stiff * np.minimum(tu, tv)[k])
    pairs = []
    for a in range(len(maps)):
        for b in range(a):
            y0, x0 = max(boxes[a][0], boxes[b][0]), max(boxes[a][1], boxes[b][1])
            y1 = min(boxes[a][0] + ids[a].shape[0], boxes[b][0] + ids[b].shape[0])
            x1 = min(boxes[a][1] + ids[a].shape[1], boxes[b][1] + ids[b].shape[1])
            if y1 <= y0 or x1 <= x0:
                continue
            sa, sb = ((slice(y0 - q[0], y1 - q[0]), slice(x0 - q[1], x1 - q[1])) for q in (boxes[a], boxes[b]))
            k = (ids[a][sa] >= 0) & (ids[b][sb] >= 0)
            if not k.any():
                continue
            u, v = ids[a][sa][k], ids[b][sb][k]
            d = (maps[b][(slice(None), *sb)][:, k] - maps[a][(slice(None), *sa)][:, k]).T
            tie(u, v, 1.0, d)
            pairs.append((u, v, d))
    A = coo_matrix((np.concatenate([*vals, diag]), (np.concatenate([*rows, np.arange(n)]), np.concatenate([*cols, np.arange(n)]))),
                   (n, n)).tocsc()
    x = splu(A).solve(rhs)
    left = float(np.median(np.concatenate([np.abs(x[u] - x[v] - d).max(1) for u, v, d in pairs]))) if pairs else 0.0
    out = []
    for i in ids:
        k = (i >= 0).astype(np.float32)
        c = np.zeros((3, *i.shape), np.float32)
        c[:, i >= 0] = x[i[i >= 0]].T
        for reach in (2, 8, 40):                                 # carried on past the rim, where cells are half empty
            w = cv2.GaussianBlur(k, (0, 0), reach)
            for q in range(3):
                e = cv2.GaussianBlur(c[q] * k, (0, 0), reach) / np.maximum(w, 1e-9)
                c[q] = np.where((k == 0) & (w > 1e-3), e, c[q])
            k = np.maximum(k, (w > 1e-3).astype(np.float32))
        out.append(c)
    return out, left


def _largest_box(ok):
    """The largest upright box inside a mask: (y0, y1, x0, x1)"""
    H, W = ok.shape
    run = np.zeros(W + 1, int)
    best, box = 0, (0, H, 0, W)
    for y in range(H):
        run[:W] = np.where(ok[y], run[:W] + 1, 0)
        st = []
        for x in range(W + 1):
            s = x
            while st and st[-1][1] >= run[x]:
                s, h = st.pop()
                if h * (x - s) > best:
                    best, box = h * (x - s), (y - h + 1, y + 1, s, x)
            st.append((s, run[x]))
    return box


def join(ctx, p, items):
    """Join plate solved stacks into one picture. items: dicts with 'file', 'src' (the solved file), 'wcs', 'shape', 'scale',
    'frames', 'camera', 'header'. One stack is in memory at a time, on the piece of the mosaic it covers.

    Brightness and colour follow the stars two stacks share, the sky level the empty sky they share. `level_sky` (stacks
    made without flats): each stack's own sky is flattened first, or the dark corners would show as a grid."""
    from astropy.io import fits
    from . import background, frames, wcsalign
    from .stages import _edge_depth
    ref = max(range(len(items)), key=lambda i: (items[i]['frames'], items[i]['shape'][0] * items[i]['shape'][1]))
    if isinstance(p.get('ref'), int) and 0 <= p['ref'] < len(items):
        ref = p['ref']
    first = items[ref]
    scale = min(i['scale'] for i in items) if p.get('scale') == 'finest' else float(p.get('scale') or first['scale'])
    others = [(it['wcs'], it['shape']) for i, it in enumerate(items) if i != ref]
    w_out, (H, W) = wcsalign.make_frame(first['wcs'], first['shape'], others, mode='union', scale=scale)
    if H * W > MAX_PIXELS:
        k = float(np.sqrt(H * W / MAX_PIXELS)) * 1.001
        ctx.log(f'   mosaic {W}x{H} px quá lớn cho các bước sau: thu còn {W / k:.0f}x{H / k:.0f} px')
        scale *= k
        w_out, (H, W) = wcsalign.make_frame(first['wcs'], first['shape'], others, mode='union', scale=scale)
    ctx.log(f'   mosaic {W}x{H} px, {scale:.2f}"/px, màu và độ sáng theo {first.get("name") or Path(first["file"]).stem}')
    s = max(32, int(np.sqrt(sum(it['shape'][0] * it['shape'][1] * (it['scale'] / scale) ** 2 for it in items) / 2e5)))
    H, W = -(-H // s) * s, -(-W // s) * s
    acc = np.zeros((3, H, W), np.float32)
    wsum = np.zeros((H, W), np.float32)
    feet = []
    for it in items:
        x, y = w_out.wcs_world2pix(*it['wcs'].pixel_to_world_values(*wcsalign._edge_points(it['shape'])), 0)
        # whole cells, so that the small sky maps of all fields share one grid
        it['box'] = (max(0, int(y.min()) - 2) // s * s, min(H, -(-(int(y.max()) + 3) // s) * s),
                     max(0, int(x.min()) - 2) // s * s, min(W, -(-(int(x.max()) + 3) // s) * s))
        feet.append(cv2.convexHull(np.stack([x, y], 1).astype(np.float32)))
    todo, done, info = [i for i in range(len(items)) if i != ref], [], []
    maps, boxes, soft, noise = [], [], [], 0.0
    i = ref
    while True:
        it = items[i]
        y0, y1, x0, x1 = it['box']
        a = fits.getdata(it['src']).astype(np.float32)
        if a.ndim == 2:
            a = np.stack([a] * 3)
        # only a solid empty area is border: a few exposures leave single pixels at 0 inside the picture
        valid = cv2.morphologyEx((~np.any(a > 0, 0)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((15, 15), np.uint8),
                                 borderType=cv2.BORDER_REPLICATE) == 0
        # the rim holds only some of the frames (dither, field rotation)
        valid = cv2.erode(valid.astype(np.uint8), np.ones((9, 9), np.uint8), borderValue=0) > 0
        # part of the frames only means another sky level too, which showed as a line where the next field takes over
        depth = frames.cover(it['file'], a.shape[1:]) if p.get('counted') else None
        if depth is None:
            depth = _edge_depth(a, valid)
        full = valid & (depth > 0.8)
        valid = full if full.sum() > 0.8 * valid.sum() else valid & (depth > 0.5)
        del depth, full
        if p.get('level_sky'):
            surf, _ = background.fit(a, log=ctx.log)
            a = background.remove(a, surf) * valid
        nz = wcsalign.noise(a, valid)
        lum = np.where(valid, a.mean(0), 0)
        xs, ys = wcsalign.star_positions(lum, 300)
        fw = wcsalign.fwhm(lum, xs, ys) if len(xs) >= 5 else 3.0
        cat = ctx.tools.get('gaia_astro_catalog')
        fine = refine(lum, it['wcs'], cat) if cat and Path(cat).exists() else None
        name = it.get('name') or Path(it['file']).stem
        ctx.log(f'   {name}: ' + (f'chỉnh vị trí theo {fine[1]} sao Gaia, sai số {fine[2]:.2f} còn {fine[3]:.2f} px' if fine else
                                  'không đủ sao Gaia để chỉnh thêm vị trí'))
        g, ok = wcsalign.reproject(a, it['wcs'], wcsalign.crop_wcs(w_out, x0, y0), (y1 - y0, x1 - x0), valid=valid,
                                   warp=fine and fine[0])
        del a, lum, valid
        have = wsum[y0:y1, x0:x1]
        gain, stars, err = np.ones(3), 0, None
        if done:
            both = ok & (have > 0)
            now = (acc[:, y0:y1, x0:x1] / np.maximum(have, 1e-12)) * (have > 0)
            n = int(both.sum())
            try:
                fit = wcsalign.photometric_fit(g, now.astype(np.float32), both, degree=0)
            except ValueError:
                ctx.log(f'   ! {name}: phần chồng quá nhỏ, bỏ ra ngoài')
                fit = None
            if fit:
                gain, stars = np.diag(fit['M']), int(fit['stars'])
                g = g * gain[:, None, None].astype(np.float32)       # the sky level follows for all fields at once, below
                err = wcsalign.match_error(now, g, valid=both)
                ctx.log(f'   {name}: chồng {100 * n / max(int(ok.sum()), 1):.0f} %, sao lệch '
                        f'{err["median_px"]:.2f} px ({err["stars"]} sao), hệ số màu {np.round(gain, 3).tolist()}' + (f' ({fit["note"]})' if fit['note'] else ''))
        else:
            fit = True
        if fit:
            # soft over a wide strip: the weight grows from the border inwards, so no edge of a stack can be seen
            pad = np.zeros((ok.shape[0] + 2, ok.shape[1] + 2), np.uint8)
            pad[1:-1, 1:-1] = ok
            dist = cv2.distanceTransform(pad, cv2.DIST_L2, 5)[1:-1, 1:-1]
            ramp = float(p.get('feather') or 0.12 * min(it['shape']) * it['scale'] / scale)
            t = np.clip((dist - 4) / ramp, 0, 1)
            m = (t * t * (3 - 2 * t)).astype(np.float32)
            wgt = 1.0 / max((float(np.mean(nz * gain)) * it['scale'] * fw * it['scale']) ** 2, 1e-30)
            if not done:
                w0 = wgt
            m = np.maximum(m, 1e-4 * (dist > 4)) * float(wgt / w0)
            maps.append(_cells(g, ok, s))
            boxes.append((y0 // s, x0 // s))
            soft.append(cv2.resize(m, (m.shape[1] // s, m.shape[0] // s), interpolation=cv2.INTER_AREA))
            noise = max(noise, float((nz * gain).mean()))
            acc[:, y0:y1, x0:x1] += g * m
            wsum[y0:y1, x0:x1] += m
            done.append(i)
            info.append({'name': name, 'frames': it['frames'], 'fwhm': float(fw),
                         'fwhm_arcsec': float(fw * it['scale']), 'scale': float(it['scale']), 'camera': it['camera'],
                         'weight': float(wgt / w0), 'gains': [float(x) for x in gain], 'stars_matched': stars,
                         'offset_px': None if err is None else float(err['median_px']), 'reference': i == ref})
        if not todo:
            break
        i = max(todo, key=lambda j: max((cv2.intersectConvexConvex(feet[j], feet[k])[0] for k in done), default=0))
        todo.remove(i)
    top = max(c['weight'] for c in info)
    for c in info:
        c['weight'] /= top
    good = wsum > 0
    fix, left = level(maps, boxes, (H // s, W // s), 0)
    num, den = np.zeros((3, H // s, W // s), np.float32), np.full((H // s, W // s), 1e-12, np.float32)
    for c, (r0, c0), m in zip(fix, boxes, soft):
        num[:, r0:r0 + m.shape[0], c0:c0 + m.shape[1]] += c * m
        den[r0:r0 + m.shape[0], c0:c0 + m.shape[1]] += m
    ctx.log(f'   cân nền {len(maps)} ảnh cùng lúc: chỗ chồng còn lệch {left / max(noise, 1e-12):.2f} lần nhiễu')
    for c in range(3):
        sky = cv2.resize(num[c] / den, (W, H), interpolation=cv2.INTER_LINEAR)
        acc[c] = np.where(good, np.maximum(acc[c] / np.maximum(wsum, 1e-12) + sky, 1e-7), 0)
    # the largest box without empty corners, found on a small map
    s = max(1, int(np.ceil(max(H, W) / 700)))
    k = cv2.erode(cv2.copyMakeBorder(good.astype(np.uint8), 0, -H % s, 0, -W % s, cv2.BORDER_REPLICATE),
                  np.ones((3, 3), np.uint8), borderValue=1)
    small = k.reshape(k.shape[0] // s, s, k.shape[1] // s, s).min((1, 3)) > 0
    y0, y1, x0, x1 = _largest_box(small) if p.get('crop', True) is not False else (0, small.shape[0], 0, small.shape[1])
    y0, y1, x0, x1 = y0 * s, min(H, y1 * s), x0 * s, min(W, x1 * s)
    kept = float(good[y0:y1, x0:x1].sum() / good.sum())
    ctx.log(f'   cắt viền trống: còn {x1 - x0}x{y1 - y0} px, giữ {100 * kept:.0f} % vùng trời đã chụp')
    return {'data': acc[:, y0:y1, x0:x1], 'wcs': wcsalign.crop_wcs(w_out, x0, y0), 'info': info, 'ref': ref,
            'kept': kept, 'cover': wsum}
