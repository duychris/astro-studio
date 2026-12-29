"""Panorama, part 3: how the stitched scene is laid out on the picture. The aligned frames know where every point of the
scene is (azimuth, altitude); a View says which point each pixel of the picture shows. So projection, tilt, centre, crop and
size can change without solving or aligning anything again, and the small preview is one remap of the coarse canvas."""
import re

import cv2
import numpy as np

from .panosolve import deg, lens_of, pix2vec, rad

# key, how far it can show from its centre
PROJ = ('equirect', 'mercator', 'stereo', 'allsky')
DEFAULTS = {'proj': 'auto', 'az': 0.0, 'alt': None, 'roll': 0.0, 'pitch': 0.0, 'frame': 'fill',
            'left': 0.0, 'right': 0.0, 'top': 0.0, 'bottom': 0.0, 'mp': 40.0, 'size': None, 'at': None}
# frame 'free': a window the user drags over the scene, black where nothing was shot. size: [width, height], at: [x, y] of its
# middle, both on the projection plane (radians at the centre), so nothing jumps when the look turns. The crop is not read then
EDGE = {'equirect': (np.pi, np.pi / 2), 'mercator': (np.pi, float(np.arcsinh(np.tan(rad(85))))), 'stereo': (5.2, 5.2), 'allsky': (1.5, 1.5)}
ROUND = ('stereo', 'allsky')
_boxes = {}
PLAN = 0.3                      # degrees per pixel of the small canvas that finds the frame


def _axes(az, alt):
    """right, up, forward of a look towards azimuth az and altitude alt, in horizon axes (north, west, zenith)"""
    ca, sa, cz, sz = np.cos(alt), np.sin(alt), np.cos(az), np.sin(az)
    return np.array([[-sz, -cz, 0], [-sa * cz, sa * sz, ca], [ca * cz, -ca * sz, sa]])


def _turn(az, roll, pitch):
    """matrix T: directions of the straightened scene = T @ directions as they were solved. Same sense as panosolve.tilt"""
    from scipy.spatial.transform import Rotation
    fwd = np.array([np.cos(az), -np.sin(az), 0])
    right = np.cross(fwd, [0, 0, 1.0])
    return Rotation.from_rotvec(fwd * rad(roll)).as_matrix() @ Rotation.from_rotvec(right * rad(pitch)).as_matrix()


class View:
    """x0, y1: left and top edge on the projection plane, step: size of a pixel there (radians at the centre)"""

    def __init__(self, proj, az, alt, turn, x0, y1, step, W, H):
        self.proj, self.az, self.alt, self.turn = proj, az, alt, np.asarray(turn)
        self.x0, self.y1, self.step, self.W, self.H = x0, y1, step, int(W), int(H)
        self.axes = _axes(az, alt if proj == 'stereo' else 0.0)
        if proj == 'allsky':                         # lying down, feet towards az: that horizon is at the bottom
            r, u, f = self.axes
            self.axes = np.array([r, -f, u])

    def dirs(self, r0, r1, c0, c1, kind=np.float64, cut=True):
        """unit vectors in the solved horizon axes for a block of pixels, rows x cols x 3; nan where nothing is shown.
        kind: float32 is exact enough for the small pictures and much faster. cut: False goes on past the edge instead of nan"""
        x = (self.x0 + (np.arange(c0, c1) + .5) * self.step)[None, :].astype(kind)
        y = (self.y1 - (np.arange(r0, r1) + .5) * self.step)[:, None].astype(kind)
        if self.proj in ('equirect', 'mercator'):
            lat = y if self.proj == 'equirect' else np.arctan(np.sinh(y))
            x, lat = np.broadcast_arrays(x, lat)
            c = np.cos(lat)
            v = np.stack([c * np.sin(x), np.sin(lat), c * np.cos(x)], -1)
            far = (np.abs(x) > np.pi + 1e-6) | (np.abs(lat) > np.pi / 2)
        else:
            x, y = np.broadcast_arrays(x, y)
            r = np.hypot(x, y)
            t = 2 * np.arctan(r / 2) if self.proj == 'stereo' else 2 * np.arcsin(np.minimum(r / 2, 1))
            s = np.sin(t) / np.maximum(r, 1e-12)
            v = np.stack([x * s, y * s, np.cos(t)], -1)
            far = t > (rad(150) if self.proj == 'stereo' else rad(100))
        if cut:
            v[far] = np.nan
        return v @ (self.axes @ self.turn).astype(kind)

    def pixels(self, d):
        """the way back: directions (N x 3) in the solved horizon axes -> column, row; nan where they are not shown"""
        a, b, c = (np.asarray(d) @ (self.axes @ self.turn).T).T
        if self.proj in ROUND:
            k = 2 / np.maximum(1 + c, 1e-9) if self.proj == 'stereo' else np.sqrt(2 / np.maximum(1 + c, 1e-9))
            x, y = a * k, b * k
            far = c < np.cos(rad(150 if self.proj == 'stereo' else 100))
        else:
            x, lat = np.arctan2(a, c), np.arcsin(np.clip(b, -1, 1))
            far = np.abs(lat) > rad(89)
            y = lat if self.proj == 'equirect' else np.arcsinh(np.tan(np.where(far, 0, lat)))
        x, y = (np.where(far, np.nan, v) for v in (x, y))
        return (x - self.x0) / self.step - .5, (self.y1 - y) / self.step - .5

    def middle(self):
        """the middle of the picture on the projection plane"""
        return self.x0 + self.W * self.step / 2, self.y1 - self.H * self.step / 2

    def crop(self, r0, r1, c0, c1):
        return View(self.proj, self.az, self.alt, self.turn, self.x0 + c0 * self.step, self.y1 - r0 * self.step, self.step,
                    c1 - c0, r1 - r0)

    def scaled(self, step):
        k = self.step / step
        return View(self.proj, self.az, self.alt, self.turn, self.x0, self.y1, step, max(16, round(self.W * k)),
                    max(16, round(self.H * k)))


def coarse_at(cg, d):
    """directions (rows x cols x 3) -> column, row on the coarse azimuth / altitude canvas; far outside where nan"""
    x, y, z = (d[..., i].astype(np.float32) for i in range(3))              # cg.rowcol(), in single precision: 4 times faster
    c = (cv2.phase(x, -y) - np.float32(cg.az0)) % np.float32(2 * np.pi)
    c = np.where(c > cg.W * cg.step + 0.2, c - np.float32(2 * np.pi), c) / np.float32(cg.step)
    r = np.float32(cg.alt1) - np.arcsin(np.clip(z, -1, 1))
    r /= np.float32(cg.step)
    bad = np.isnan(d[..., 0])
    c[bad], r[bad] = -1e4, -1e4
    return c, r


def choose(scene):
    """the projection that suits what was shot: a band along the horizon, or several rows up into the sky. Both keep the
    horizon straight and the whole arch in the picture; the round ones lose them when cropped, so they are only by choice"""
    return 'equirect' if scene['top'] < 60 else 'mercator'


def fov(v):
    """how much the picture shows, degrees across and up through its middle"""
    w, h, y = v.W * v.step, v.H * v.step, v.middle()[1]
    if v.proj == 'stereo':
        return tuple(float(deg(4 * np.arctan(k / 4))) for k in (w, h))
    if v.proj == 'allsky':
        return tuple(float(deg(4 * np.arcsin(min(k / 4, 1)))) for k in (w, h))
    lat = (lambda k: np.clip(k, -np.pi / 2, np.pi / 2)) if v.proj == 'equirect' else lambda k: np.arctan(np.sinh(k))
    return float(min(deg(w), 360.)), float(deg(lat(y + h / 2) - lat(y - h / 2)))


def extent(proj, y, across, up):
    """the size on the plane that shows so many degrees about a middle at height y: the way back from fov()"""
    a, b = (rad(min(max(float(k), 5.), 360.)) for k in (across, up))
    if proj in ROUND:
        a, b = (4 * np.tan(min(k, rad(276)) / 4) if proj == 'stereo' else 4 * np.sin(min(k, rad(194)) / 4) for k in (a, b))
    elif proj == 'mercator':
        lo, hi = 0., 2 * (EDGE[proj][1] + abs(y))
        for _ in range(50):
            m = (lo + hi) / 2
            lo, hi = (m, hi) if np.arctan(np.sinh(y + m / 2)) - np.arctan(np.sinh(y - m / 2)) < b else (lo, m)
        b = hi
    return [float(min(k, 2 * e)) for k, e in zip((a, b), EDGE[proj])]


def height(proj, alt):
    """altitude (radians) -> height on the plane of a projection with a level horizon"""
    return float(alt) if proj == 'equirect' else float(np.arcsinh(np.tan(np.clip(alt, -rad(80), rad(80)))))


def steer(az, roll, pitch, to):
    """Look towards azimuth 'to' instead of az and leave the scene as straight as it is. Roll and pitch are measured at the middle
    of the picture, so they change with it. Radians for az, degrees for the rest -> az, roll, pitch"""
    if not roll and not pitch:
        return to, 0., 0.
    T = _turn(az, roll, pitch)
    up, a = T[2], to
    for _ in range(8):
        f = np.array([np.cos(a), -np.sin(a), 0])
        r, p = -np.arcsin(np.clip(up @ np.cross(f, [0, 0, 1.]), -1, 1)), np.arctan2(up @ f, up[2])
        R = T @ _turn(a, deg(r), deg(p)).T               # what is left between the two is a turn about the zenith
        a = to + np.arctan2(R[1, 0], R[0, 0])
    return float(a), float(deg(r)), float(deg(p))


def level(az, roll, pitch, dirs, spread=.15, lift=2., trust=12.):
    """Straighten the scene along points the user clicked on the horizon (N x 3, solved axes): they come to lie at one height, close
    to 0 when the points leave that open, and the look stays where it is. spread, lift, trust in degrees: how well one clicks, how far
    a far ridge stands over the true horizon, how far off the scene may be now. Same units as steer() -> az, roll, pitch, how far off
    the points still are (degrees)"""
    d = np.asarray(dirs, float)
    T = _turn(az, roll, pitch)
    up, h = T[2], 0.
    for _ in range(12):                                  # n = up turned a little, height h: least squares, with what is likely as further rows
        e1 = np.cross(up, [1., 0, 0] if abs(up[0]) < .9 else [0, 1., 0])
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(up, e1)
        off = T[2] - up
        A = np.vstack([np.c_[d @ e1, d @ e2, -np.ones(len(d))] / rad(spread), [[0, 0, 1 / rad(lift)], [1 / rad(trust), 0, 0], [0, 1 / rad(trust), 0]]])
        b = np.r_[-(d @ up) / rad(spread), 0, off @ e1 / rad(trust), off @ e2 / rad(trust)]
        x, y, h = np.linalg.lstsq(A, b, rcond=None)[0]
        up = up + x * e1 + y * e2
        up /= np.linalg.norm(up)
    a, ahead = az, np.array([np.cos(az), -np.sin(az), 0]) @ T
    for _ in range(8):
        f = np.array([np.cos(a), -np.sin(a), 0])
        r, p = -np.arcsin(np.clip(up @ np.cross(f, [0, 0, 1.]), -1, 1)), np.arctan2(up @ f, up[2])
        g = _turn(a, deg(r), deg(p)) @ ahead
        a += (np.arctan2(-g[1], g[0]) - a + np.pi) % (2 * np.pi) - np.pi
    return float(a), float(deg(r)), float(deg(p)), float(np.sqrt(np.mean(deg(np.arcsin(np.clip(d @ up, -1, 1)) - h) ** 2)))


def grab(v, start, now):
    """'stereo': where to look so that what lay at 'start' of view v lies at 'now', both on the plane -> azimuth, altitude in radians
    of the straightened scene. The way up stays up, so close to the zenith it is as near as can be"""
    def ray(p, az=0., alt=0.):
        return View('stereo', az, alt, np.eye(3), p[0] - v.step / 2, p[1] + v.step / 2, v.step, 1, 1).dirs(0, 1, 0, 1)[0, 0]
    d, k = ray(start, v.az, v.alt), ray(now)             # looking north and level: k = north, west, up
    size, lift = np.hypot(k[2], k[0]), np.arctan2(k[2], k[0])
    a = np.arcsin(np.clip(d[2] / max(size, 1e-9), -1, 1))
    alt = min((a - lift, np.pi - a - lift), key=lambda x: abs((x - v.alt + np.pi) % (2 * np.pi) - np.pi))
    alt = float(np.clip((alt + np.pi) % (2 * np.pi) - np.pi, -np.pi / 2, np.pi / 2))
    e = ray(now, 0., alt)
    return float(np.arctan2(-d[1], d[0]) - np.arctan2(-e[1], e[0])), alt


def ray(v, x, y):
    """the direction (solved horizon axes) at a place of the picture given as fractions; nan where nothing is shown"""
    return View(v.proj, v.az, v.alt, v.turn, v.x0 + (x * v.W - .5) * v.step, v.y1 - (y * v.H - .5) * v.step, v.step, 1, 1).dirs(0, 1, 0, 1)[0, 0]


def look(v):
    """azimuth and altitude (radians, straightened scene) of the middle of the picture"""
    x, y = v.middle()
    d = View(v.proj, v.az, v.alt, np.eye(3), x - v.step / 2, y + v.step / 2, v.step, 1, 1).dirs(0, 1, 0, 1)[0, 0]
    return float(np.arctan2(-d[1], d[0])), float(np.arcsin(np.clip(d[2], -1, 1)))


def edges(data, H, n=10):
    """align.json -> [(name, points along the edge of that photo as directions, N x 3)], solved horizon axes"""
    from .panosolve import Frame
    out = []
    for f in data['frames']:
        if not f.get('sol'):
            continue
        w, h, t = f['w'], f['h'], np.linspace(0, 1, n, endpoint=False)
        e = np.concatenate([np.stack(k, 1) for k in ((t * w, 0 * t), (0 * t + w, t * h), (w - t * w, 0 * t + h), (0 * t, h - t * h))])
        fr = Frame(f['name'], f['t'], None, w, h)
        fr.sol = f['sol']
        out.append((f['name'], pix2vec(np.vstack([e, e[:1]]), w, h, **lens_of(fr.sol)) @ (np.asarray(H) @ fr.R_ground(data['t_ref'])).T))
    return out


def outline(img, v, frames, chosen=None):
    """The edge of every photo on a picture laid out as v, with the last digits of its name. Photos taken again from the same
    place are drawn once. chosen: the name of the one to point out"""
    seen, k = [], max(1, round(v.W / 1200))
    for name, d in sorted(frames, key=lambda f: f[0] == chosen):                    # the chosen one last, on top
        c = d.mean(0) / np.linalg.norm(d.mean(0))
        if name != chosen and any(c @ s > np.cos(rad(1.)) for s in seen):
            continue
        seen.append(c)
        x, y = v.pixels(d)
        ink, wide = ((255, 158, 51), 2 * k) if name == chosen else ((154, 168, 255), k)
        for i in range(len(x) - 1):
            p = np.array([x[i], y[i], x[i + 1], y[i + 1]])
            if np.isfinite(p).all() and abs(p[2] - p[0]) < v.W / 4 and np.abs(p).max() < 4 * max(v.W, v.H):       # not round the back
                cv2.line(img, *(tuple(int(q * 16) for q in p[j:j + 2]) for j in (0, 2)), ink, wide, cv2.LINE_AA, 4)
        x, y = (q[0] for q in v.pixels(c[None]))
        text = (re.findall(r'\d+', name) or [name])[-1][-4:]
        if np.isfinite(x + y) and 0 < x < v.W and 0 < y < v.H:
            at = int(x) - 5 * k * len(text), int(y) + 6 * k
            cv2.putText(img, text, at, cv2.FONT_HERSHEY_SIMPLEX, .5 * k, (0, 0, 0), 3 * k, cv2.LINE_AA)
            cv2.putText(img, text, at, cv2.FONT_HERSHEY_SIMPLEX, .5 * k, ink, k, cv2.LINE_AA)
    return img


def _centre(p, scene):
    c = np.array(scene['centre'], float)
    az = np.arctan2(-c[1], c[0]) + rad(p['az'])
    alt = np.arcsin(np.clip(c[2] / np.linalg.norm(c), -1, 1)) if p['alt'] is None else rad(p['alt'])
    return az, float(np.clip(alt, -np.pi / 2, np.pi / 2))


def plan(cg, covered, scene, params, native):
    """The picture the options ask for. cg, covered: coarse canvas and where it holds something; native: radians per pixel
    of the frames, no picture is made finer than that. -> View, options in full"""
    from .pano import biggest_rectangle
    p = {**DEFAULTS, **{k: v for k, v in params.items() if v is not None}}
    if p['proj'] not in PROJ:
        p['proj'] = choose(scene)
    az, alt = _centre(p, scene)
    if p['frame'] == 'free' and p['size']:
        return _window(cg, covered, native, p, az, alt), p
    x, y0, y1 = {'equirect': (np.pi, -rad(35), np.pi / 2), 'mercator': (np.pi, -rad(35), np.arcsinh(np.tan(rad(80)))),
                 'stereo': (5.2, -5.2, 5.2), 'allsky': (1.5, -1.5, 1.5)}[p['proj']]
    s = rad(PLAN) * (2 if p['proj'] == 'stereo' else 1)
    v = View(p['proj'], az, alt, _turn(az, p['roll'], p['pitch']), -x, y1, s, 2 * x / s, (y1 - y0) / s)
    key = id(covered), p['proj'], az, alt, p['roll'], p['pitch'], p['frame']
    if key not in _boxes:                               # the crop sliders ask for the same one again and again
        ok = covers(cg, covered, v)
        if not ok.any():
            raise RuntimeError('không có phần ảnh nào nằm trong khung đã chọn')
        r, c = np.nonzero(ok.any(1))[0], np.nonzero(ok.any(0))[0]
        box = r[0], r[-1] + 1, c[0], c[-1] + 1
        if p['frame'] == 'fill':
            small = cv2.erode(ok[box[0]:box[1], box[2]:box[3]].astype(np.uint8), np.ones((3, 3), np.uint8), borderValue=0) > 0
            a = biggest_rectangle(small)
            if (a[1] - a[0]) * (a[3] - a[2]) > 100:
                box = box[0] + a[0], box[0] + a[1], box[2] + a[2], box[2] + a[3]
        _boxes.clear()
        _boxes[key] = box
    box = _boxes[key]
    h, w = box[1] - box[0], box[3] - box[2]
    cut = [float(np.clip(p[k], 0, .9)) for k in ('top', 'bottom', 'left', 'right')]
    for i in (0, 2):                                    # at least a tenth of the picture stays
        t = cut[i] + cut[i + 1]
        if t > .9:
            cut[i], cut[i + 1] = cut[i] * .9 / t, cut[i + 1] * .9 / t
    v = v.crop(box[0] + int(h * cut[0]), box[1] - int(h * cut[1]), box[2] + int(w * cut[2]), box[3] - int(w * cut[3]))
    return sized(v, native, p['mp']), p


def sized(v, native, mp):
    """as large as the picture will be made: no finer than the photos, no more than mp million pixels"""
    return v.scaled(native * max(1.0, (v.W * v.H * (v.step / native) ** 2 / (mp * 1e6)) ** .5))


def wider(cg, covered, scene, params, native, v):
    """what the crop tool cuts from: everything that was shot and all of v, the picture as params have it now, laid out as v is"""
    a, _ = plan(cg, covered, scene, {k: x for k, x in params.items() if k not in ('size', 'at', 'left', 'right', 'top', 'bottom')} | {'frame': 'all'}, native)
    x0, y1 = min(a.x0, v.x0), max(a.y1, v.y1)
    x1, y0 = max(q.x0 + q.W * q.step for q in (a, v)), min(q.y1 - q.H * q.step for q in (a, v))
    return View(v.proj, v.az, v.alt, v.turn, x0, y1, a.step, round((x1 - x0) / a.step), round((y1 - y0) / a.step))


def place(v, wide):
    """where v lies on wide: left, top, right, bottom as fractions"""
    w, h = wide.W * wide.step, wide.H * wide.step
    x, y = (v.x0 - wide.x0) / w, (wide.y1 - v.y1) / h
    return tuple(float(min(max(k, 0.), 1.)) for k in (x, y, x + v.W * v.step / w, y + v.H * v.step / h))


def piece(wide, l, t, r, b):
    """the way back from place()"""
    return View(wide.proj, wide.az, wide.alt, wide.turn, wide.x0 + l * wide.W * wide.step, wide.y1 - t * wide.H * wide.step, wide.step,
                max(1, round((r - l) * wide.W)), max(1, round((b - t) * wide.H)))


def _window(cg, covered, native, p, az, alt):
    """the View of frame 'free'"""
    lx, ly = EDGE[p['proj']]
    w, h = (float(np.clip(k, rad(3), 2 * e)) for k, e in zip(p['size'], (lx, ly)))
    x, y = (float(np.clip(k, -e, e)) for k, e in zip(p['at'] or (0, 0), (lx, ly)))
    s = w / max(16, round(w / min(rad(PLAN), max(w, h) / 200)))
    v = View(p['proj'], az, alt, _turn(az, p['roll'], p['pitch']), x - w / 2, y + h / 2, s, round(w / s), max(16, round(h / s)))
    if not covers(cg, covered, v.scaled(3 * s)).any():                              # a coarse look is enough for yes or no
        raise RuntimeError('không có phần ảnh nào nằm trong khung đã chọn')
    return sized(v, native, p['mp'])


def covers(cg, covered, v):
    c, r = coarse_at(cg, v.dirs(0, v.H, 0, v.W, np.float32))
    return cv2.remap(covered.astype(np.uint8), c, r, cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT) > 0


def quick(cg, picture, v, width=1200, level=True):
    """The coarse picture (H x W x 3, 0..255) laid out as v would be, with the level horizon drawn on it"""
    v = v.scaled(v.step * max(v.W / width, v.H / width, 1e-9))
    d = v.dirs(0, v.H, 0, v.W, np.float32)
    c, r = coarse_at(cg, d)
    out = cv2.remap(picture, c, r, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    return horizon(out, v, d) if level else out


def horizon(img, v, d=None):
    """draws where altitude 0 lies after the correction by hand. img: a picture laid out as v"""
    d = v.dirs(0, v.H, 0, v.W, np.float32) if d is None else d
    up = np.nan_to_num(d @ v.turn[2].astype(np.float32), nan=1.0) > 0
    line = cv2.morphologyEx(up.astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((2, 2), np.uint8)) > 0
    dash = ((np.arange(v.W)[None, :] + np.arange(v.H)[:, None]) // 12) % 2 == 0
    img[line & dash & ~np.isnan(d[..., 0])] = (255, 158, 51)
    return img


def galactic_latitude(v, H, pole, cols=192):
    """Degrees from the plane of the Milky Way on a small copy of the picture. H: ground frame -> horizon axes"""
    s = v.scaled(v.step * v.W / cols)
    d = np.nan_to_num(s.dirs(0, s.H, 0, s.W), nan=0.0) @ np.asarray(H)
    return np.degrees(np.arcsin(np.clip(d @ pole, -1, 1)))


def galactic_grid(v, H, cols=192):
    """The same grid as two more axes: towards the middle of the Milky Way and 90 degrees along it, for skyplates.of_solution"""
    from .skyplates import TO_GALACTIC
    s = v.scaled(v.step * v.W / cols)
    d = np.nan_to_num(s.dirs(0, s.H, 0, s.W), nan=0.0) @ np.asarray(H)
    return np.round((d @ TO_GALACTIC.T)[..., :2].transpose(2, 0, 1), 4).tolist()


__all__ = ['DEFAULTS', 'PROJ', 'View', 'choose', 'coarse_at', 'covers', 'edges', 'extent', 'fov', 'galactic_grid', 'galactic_latitude', 'grab', 'horizon', 'look', 'outline', 'plan',
           'quick', 'steer', 'deg']
