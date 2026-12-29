"""What is in a picture whose place in the sky is known: the names of nebulae, clusters, galaxies and bright stars, where they stand
and how large they are. The same table and the same rules as the mobile app (Heaven.kt there: change both or neither).

data/objects.tsv comes from OpenNGC (CC BY-SA 4.0), see THIRD_PARTY.md. Nothing here changes a picture."""
import functools
import json
from pathlib import Path

import numpy as np

from . import skyplates

FILE = Path(__file__).with_name('data') / 'objects.tsv'
VI = Path(__file__).with_name('data') / 'names_vi.json'
SOLVED, PLATE = 192, 96                      # how wide the grids of directions in skyplates.py are: taken as they are, a stretched one is bent between its points

STARS = (                                 # name, right ascension, declination, magnitude, rank
    ('Sirius', 101.29, -16.72, -1.4, 4.4), ('Canopus', 95.99, -52.7, -0.6, 3.6), ('Arcturus', 213.92, 19.18, -0.1, 3.1),
    ('Alpha Centauri', 219.9, -60.83, -0.0, 3.0), ('Vega', 279.23, 38.78, 0.0, 3.0), ('Capella', 79.17, 46.0, 0.1, 2.9),
    ('Rigel', 78.63, -8.2, 0.2, 2.8), ('Procyon', 114.83, 5.22, 0.4, 2.6), ('Achernar', 24.43, -57.24, 0.5, 2.5),
    ('Betelgeuse', 88.79, 7.41, 0.5, 2.5), ('Hadar', 210.96, -60.37, 0.6, 2.4), ('Altair', 297.7, 8.87, 0.8, 2.2), ('Acrux', 186.65, -63.1, 0.8, 2.2),
    ('Aldebaran', 68.98, 16.51, 0.9, 2.1), ('Antares', 247.35, -26.43, 1.1, 1.9), ('Spica', 201.3, -11.16, 1.0, 2.0),
    ('Pollux', 116.33, 28.03, 1.2, 1.8), ('Fomalhaut', 344.41, -29.62, 1.2, 1.8), ('Deneb', 310.36, 45.28, 1.2, 1.8),
    ('Mimosa', 191.93, -59.69, 1.2, 1.8), ('Regulus', 152.09, 11.97, 1.4, 1.6), ('Castor', 113.65, 31.89, 1.6, 1.4),
    ('Gacrux', 187.79, -57.11, 1.6, 1.4), ('Shaula', 263.4, -37.1, 1.6, 1.4), ('Bellatrix', 81.28, 6.35, 1.6, 1.4),
    ('Elnath', 81.57, 28.61, 1.6, 1.4), ('Alnilam', 84.05, -1.2, 1.7, 1.3), ('Alnitak', 85.19, -1.94, 1.7, 1.3), ('Mintaka', 83.0, -0.3, 2.2, 0.8),
    ('Saiph', 86.94, -9.67, 2.1, 0.9), ('Polaris', 37.95, 89.26, 2.0, 1.0), ('Dubhe', 165.93, 61.75, 1.8, 1.2), ('Merak', 165.46, 56.38, 2.3, 0.7),
    ('Alkaid', 206.89, 49.31, 1.9, 1.1), ('Mizar', 200.98, 54.93, 2.2, 0.8), ('Alioth', 193.51, 55.96, 1.8, 1.2), ('Algol', 47.04, 40.96, 2.1, 0.9),
    ('Mirfak', 51.08, 49.86, 1.8, 1.2), ('Hamal', 31.79, 23.46, 2.0, 1.0), ('Schedar', 10.13, 56.54, 2.2, 0.8), ('Caph', 2.29, 59.15, 2.3, 0.7),
    ('Denebola', 177.26, 14.57, 2.1, 0.9), ('Alphard', 141.9, -8.66, 2.0, 1.0), ('Sadr', 305.56, 40.26, 2.2, 0.8),
    ('Albireo', 292.68, 27.96, 3.0, 0.0), ('Rasalhague', 263.73, 12.56, 2.1, 0.9), ('Nunki', 283.82, -26.3, 2.0, 1.0),
    ('Kochab', 222.68, 74.16, 2.1, 0.9), ('Alpheratz', 2.1, 29.09, 2.1, 0.9), ('Mirach', 17.43, 35.62, 2.1, 0.9), ('Almach', 30.97, 42.33, 2.1, 0.9),
    ('Markab', 346.19, 15.21, 2.5, 0.5), ('Scheat', 345.94, 28.08, 2.4, 0.6), ('Enif', 326.05, 9.88, 2.4, 0.6),
)
ENGLISH = {'IC 434': 'IC 434', 'NGC 2237': 'Rosette Nebula', 'NGC 1909': 'Witch Head Nebula'}         # where the catalogue is misleading


class Thing:
    """Something in the sky that has a name. size: degrees"""
    __slots__ = ('id', 'name', 'star', 'ra', 'dec', 'size', 'mag', 'rank')

    def __init__(self, *v):
        for k, x in zip(self.__slots__, v, strict=True):
            setattr(self, k, x)

    @property
    def both(self):
        return self.name if self.star or self.name == self.id or self.id.startswith('ESO') or self.id in self.name else f'{self.id} {self.name}'


class Mark:
    """One of them in a picture. x, r: parts of its width, y: of its height, as it is cropped"""
    __slots__ = ('thing', 'x', 'y', 'r')

    def __init__(self, thing, x, y, r):
        self.thing, self.x, self.y, self.r = thing, x, y, r


@functools.lru_cache(1)
def _vi():
    return json.loads(VI.read_text(encoding='utf-8'))


@functools.lru_cache(2)
def things(lang='vi'):
    vi, here = lang == 'vi', _vi()
    out = [Thing(a, here['stars'].get(a, a) if vi else a, True, ra, dec, 0., mag, rank) for a, ra, dec, mag, rank in STARS]
    for line in FILE.read_text(encoding='utf-8').splitlines():
        c = line.split('\t')
        if line.startswith('#') or len(c) != 8:
            continue
        ra, dec, size, mag, rank = map(float, c[3:])
        known = here['things'].get(c[0])
        out.append(Thing(c[0], (known if vi else ENGLISH.get(c[0])) or c[1] or c[0], False, ra, dec, size / 60, mag, rank + bool(known)))
    return out


def _vec(ra, dec):
    a, d = np.radians(ra), np.radians(dec)
    return skyplates.TO_GALACTIC @ np.array([np.cos(d) * np.cos(a), np.cos(d) * np.sin(a), np.sin(d)])


def _apart(a, b):
    return float(np.degrees(np.arccos(np.clip(a @ b / max(np.linalg.norm(a) * np.linalg.norm(b), 1e-9), -1, 1))))


class Place:
    """Where a picture points. gal: directions of a small copy of it. sky: 0-1, of any size, or None"""

    def __init__(self, gal, sky=None, crop=None):
        n = np.linalg.norm(gal, axis=2, keepdims=True)
        self.g = np.where(n > .9, gal / np.maximum(n, 1e-6), 0).astype(np.float64)       # a panorama says nothing beyond its edge
        self.sky, (self.h, self.w) = sky, gal.shape[:2]
        self.box = tuple(crop or (0., 0., 1., 1.))

    def at(self, x, y):
        """the direction at a point of the cropped picture; None = none"""
        x0, y0, x1, y1 = self.box
        c = (x0 + x * (x1 - x0)) * self.w - .5
        r = (y0 + y * (y1 - y0)) * self.h - .5
        v = self.g[int(np.clip(round(r), 0, self.h - 1)), int(np.clip(round(c), 0, self.w - 1))]
        return v if v.any() else None

    def spot(self, v):
        """a direction -> x, y in the cropped picture, and how many of its widths a radian is there; None = not in the picture"""
        i = int((self.g @ v).argmax())
        r, c = np.clip(i // self.w, 1, self.h - 2), np.clip(i % self.w, 1, self.w - 2)
        a, l, t = self.g[r, c], self.g[r, c + 1] - self.g[r, c - 1], self.g[r + 1, c] - self.g[r - 1, c]
        if not (a.any() and self.g[r, c + 1].any() and self.g[r, c - 1].any() and self.g[r + 1, c].any() and self.g[r - 1, c].any()):
            return None
        J = np.stack([l, t], 1) / 2
        d, *_ = np.linalg.lstsq(J, v - a, rcond=None)
        cell = float(np.linalg.norm(J, axis=0).max())
        if np.abs(d).max() > 1.6 or np.linalg.norm(a + J @ d - v) > cell or cell > .2:
            return None
        x, y = (c + d[0] + .5) / self.w, (r + d[1] + .5) / self.h
        x0, y0, x1, y1 = self.box
        if self.sky is not None:
            h, w = self.sky.shape
            if self.sky[min(int(max(y, 0) * h), h - 1), min(int(max(x, 0) * w), w - 1)] < .5:
                return None                  # behind the land
        return (x - x0) / (x1 - x0), (y - y0) / (y1 - y0), 1 / max(float(np.linalg.norm(J[:, 0])) * self.w * (x1 - x0), 1e-9)

    def view(self):
        """the middle of it, and how wide it is in degrees"""
        m = self.at(.5, .5)
        if m is None:
            m = self.g[self.g.any(2)].mean(0)
        far = [[_apart(e, m) for e in (self.at(*p), self.at(*q)) if e is not None] for p, q in (((0, .5), (1, .5)), ((.5, 0), (.5, 1)))]
        return m / max(np.linalg.norm(m), 1e-9), max(sum(f) for f in far)


def of_art(art, w, h, crop=None):
    """-> Place of the finished picture of w x h points from what the steps before it left, or None"""
    import cv2
    def tall(gw):
        return gw, max(16, int(round(gw * h / w)))
    sky = None
    try:
        if art.get('sky_info'):
            sol = json.loads(Path(art['sky_info']).read_text(encoding='utf-8')).get('sol')
            gal = skyplates.of_solution(sol, *tall(SOLVED)) if sol else None
            if gal is not None and art.get('sky_mask'):
                m = cv2.imdecode(np.fromfile(art['sky_mask'], np.uint8), cv2.IMREAD_UNCHANGED)
                sky = cv2.resize(m, tall(384), interpolation=cv2.INTER_AREA).astype(np.float32) / np.iinfo(m.dtype).max
        elif art.get('linear') and not art.get('trail'):
            gal = skyplates.of_header(skyplates.fits_header(art['linear']), *tall(PLATE))
        else:
            gal = None
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return None if gal is None or not np.isfinite(gal).all() else Place(gal, sky, crop)


def marks(p, lang='vi'):
    """The named things in the picture, the best known first"""
    wide, out = p.view()[1], []
    for t in things(lang):
        if t.star:
            if wide < 8 or t.mag > (1.7 if wide > 45 else 2.7):
                continue
        elif t.size < wide * (.003 if t.rank > 5.5 else .006) or wide > 25 and t.rank < 3.8:
            continue
        q = p.spot(_vec(t.ra, t.dec))
        if q is None or not (.01 <= q[0] <= .99 and .01 <= q[1] <= .99):
            continue
        out.append(Mark(t, q[0], q[1], np.radians(t.size / 2) * q[2]))
    out.sort(key=lambda m: -m.thing.rank)
    seen = set()
    return [m for m in out if not (m.thing.name in seen or seen.add(m.thing.name))]          # some have several numbers for one name


def subject(p, lang='vi'):
    """What the picture is of, in a few words"""
    vi = lang == 'vi'
    m, wide = p.view()
    al = [e for e in marks(p, lang) if not e.thing.star]
    if wide > 25:
        if _apart(m, _vec(266.4, -28.9)) < wide * .45:
            return _vi()['core'] if vi else 'Milky Way core'
        big = [e for e in al if e.thing.size > .08 * wide and abs(e.x - .5) < .3 and abs(e.y - .5) < .3]
        if big:
            return big[0].thing.name
        if abs(np.degrees(np.arcsin(np.clip(m[2], -1, 1)))) < 12:
            return _vi()['band'] if vi else 'Milky Way'
    elif al:
        # the best known of what lies near the middle and is neither lost in the picture nor far larger than it
        def score(e):
            return e.thing.rank - 6 * np.hypot(e.x - .5, e.y - .5) + 1.5 * min(1., e.thing.size / wide / .15) - (3 if e.thing.size > 2 * wide else 0)
        best = max(al, key=score)
        if score(best) > 1:
            return best.thing.both
    from astropy import units
    from astropy.coordinates import SkyCoord, get_constellation
    x, y, z = skyplates.TO_GALACTIC.T @ m
    c = SkyCoord(np.degrees(np.arctan2(y, x)) % 360 * units.deg, np.degrees(np.arcsin(np.clip(z, -1, 1))) * units.deg)
    if vi:
        short = str(get_constellation(c, short_name=True))
        return _vi()['constellation'].format(c=_vi()['constellations'].get(short, short))
    return str(get_constellation(c))
