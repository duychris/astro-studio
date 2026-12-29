"""Panorama, part 3: how the stitched scene is laid out on the picture. The aligned frames know where every point of the
scene is (azimuth, altitude); a View says which point each pixel of the picture shows. So projection, tilt, centre, crop and
size can change without solving or aligning anything again, and the small preview is one remap of the coarse canvas."""
import cv2
import numpy as np

from .panosolve import deg, rad

# key, how far it can show from its centre
PROJ = ('equirect', 'mercator', 'stereo', 'allsky')
DEFAULTS = {'proj': 'auto', 'az': 0.0, 'alt': None, 'roll': 0.0, 'pitch': 0.0, 'frame': 'fill',
            'left': 0.0, 'right': 0.0, 'top': 0.0, 'bottom': 0.0, 'mp': 40.0}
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

    def dirs(self, r0, r1, c0, c1, kind=np.float64):
        """unit vectors in the solved horizon axes for a block of pixels, rows x cols x 3; nan where nothing is shown.
        kind: float32 is exact enough for the small pictures and much faster"""
        x = (self.x0 + (np.arange(c0, c1) + .5) * self.step)[None, :].astype(kind)
        y = (self.y1 - (np.arange(r0, r1) + .5) * self.step)[:, None].astype(kind)
        if self.proj in ('equirect', 'mercator'):
            lat = y if self.proj == 'equirect' else np.arctan(np.sinh(y))
            x, lat = np.broadcast_arrays(x, lat)
            c = np.cos(lat)
            v = np.stack([c * np.sin(x), np.sin(lat), c * np.cos(x)], -1)
            v[(np.abs(x) > np.pi + 1e-6) | (np.abs(lat) > np.pi / 2)] = np.nan
        else:
            x, y = np.broadcast_arrays(x, y)
            r = np.hypot(x, y)
            t = 2 * np.arctan(r / 2) if self.proj == 'stereo' else 2 * np.arcsin(np.minimum(r / 2, 1))
            s = np.sin(t) / np.maximum(r, 1e-12)
            v = np.stack([x * s, y * s, np.cos(t)], -1)
            v[t > (rad(150) if self.proj == 'stereo' else rad(100))] = np.nan
        return v @ (self.axes @ self.turn).astype(kind)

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
    full = v.W * v.H * (s / native) ** 2
    return v.scaled(native * max(1.0, (full / (p['mp'] * 1e6)) ** .5)), p


def covers(cg, covered, v):
    c, r = coarse_at(cg, v.dirs(0, v.H, 0, v.W, np.float32))
    return cv2.remap(covered.astype(np.uint8), c, r, cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT) > 0


def quick(cg, picture, v, width=1200, level=True):
    """The coarse picture (H x W x 3, 0..255) laid out as v would be, with the level horizon drawn on it"""
    v = v.scaled(v.step * max(v.W / width, v.H / width, 1e-9))
    d = v.dirs(0, v.H, 0, v.W, np.float32)
    c, r = coarse_at(cg, d)
    out = cv2.remap(picture, c, r, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    if level:                                           # altitude 0 after the correction by hand
        up = np.nan_to_num(d @ v.turn[2].astype(np.float32), nan=1.0) > 0
        line = cv2.morphologyEx(up.astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((2, 2), np.uint8)) > 0
        dash = ((np.arange(v.W)[None, :] + np.arange(v.H)[:, None]) // 12) % 2 == 0
        out[line & dash & ~np.isnan(d[..., 0])] = (255, 158, 51)
    return out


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


__all__ = ['DEFAULTS', 'PROJ', 'View', 'choose', 'coarse_at', 'covers', 'galactic_grid', 'galactic_latitude', 'plan', 'quick', 'deg']
