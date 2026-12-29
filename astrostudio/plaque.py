"""The bar with the facts below an exported JPG, and the names on the picture. The same measures as the mobile app (Plaque.kt there:
change both or neither). Off unless asked for: without it the exported picture is what it always was.

Letters are drawn by Qt into small tiles and laid on the picture here, so a panorama wider than Qt can paint gets them too."""
import os
import re
import sys
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

from . import tools

KINDS, LOGOS = ('none', 'light', 'dark', 'frame'), ('app', 'own', 'none')
LOGO_FILE = tools.CONFIG_DIR / 'logo.png'                                # the person's own
_kept = []


def wanted(p):
    """p: the parameter 'plaque' of the export"""
    return bool(p) and (p.get('kind', 'none') in KINDS[1:] or bool(p.get('names')))


# ---------------------------------------------------------------- the facts
def tidy(name):
    """'NIKON CORPORATION NIKON Z 6' says it twice"""
    w = [x for x in str(name or '').split() if x.upper() not in ('CORPORATION', 'CORP.', 'CO.,LTD.', 'IMAGING')]
    return ' '.join(w[1:] if len(w) > 2 and w[0].lower() == w[1].lower() else w)


def _short(v):
    return f'{v:.1f}'.removesuffix('.0')


def numbers(f, lang='vi'):
    out, used, s = [], int(f.get('frames') or 0), float(f.get('exposure') or 0)
    if f.get('focal'):
        out.append(f'{round(f["focal"])}mm')
    if f.get('fnumber'):
        out.append('f/' + _short(f['fnumber']))
    if s > 0:
        one = _short(s) + 's' if s >= .4 else f'1/{round(1 / s)}s'
        out.append(f'{used} × {one}' if used > 1 else one)
    elif used > 1:
        out.append(f'{used} tấm' if lang == 'vi' else f'{used} frames')
    if f.get('iso'):
        out.append(f'ISO {round(f["iso"])}')
    return '   '.join(out)


def _first(params):
    """the first photo a project was made from"""
    for k in ('lights', 'sessions', 'stacks', 'linear'):
        v = params.get(k)
        while isinstance(v, (list, tuple, dict)) and v:
            v = next(iter(v.values())) if isinstance(v, dict) else v[0]
        if isinstance(v, str) and v:
            p = Path(v)
            if p.is_dir():
                from .camera import find_frames
                p = next(iter(find_frames(p, max_depth=1)), p)
            if p.is_file():
                return p
    return None


def _num(v):
    try:
        v = float(v)
        return v if np.isfinite(v) and v > 0 else None
    except (TypeError, ValueError):
        return None


def facts(project, art):
    """camera, focal (mm), fnumber, exposure (s), iso, frames, date: as far as the files say so. project: the data of project.json"""
    from . import camera, skyplates, timelapse
    params = ((project.get('pipeline') or [{}])[0]).get('params') or {}
    meta, out, first = art.get('meta') or {}, {}, _first(params)

    def head(h):
        for k, names in (('exposure', ('EXPTIME', 'EXPOSURE')), ('iso', ('ISOSPEED',)), ('focal', ('FOCALLEN',)), ('fnumber', ('FNUMBER', 'FOCRATIO')),
                         ('frames', ('STACKCNT', 'NCOMBINE'))):
            v = next((x for x in (_num(h.get(n)) for n in names) if x), None)
            if v:
                out.setdefault(k, v)
        if h.get('INSTRUME'):
            out.setdefault('camera', str(h['INSTRUME']).strip())
        if h.get('DATE-OBS'):
            out.setdefault('date', str(h['DATE-OBS']))
    try:
        if first is not None and first.suffix.lower() not in camera.FITS_EXT:
            ex = timelapse.read_exif_any(first)
            out.update({k: _num(ex.get(k)) for k in ('exposure', 'iso', 'focal', 'fnumber') if _num(ex.get(k))})
            out.update({k: ex[k] for k in ('camera', 'date') if ex.get(k)})
        elif first is not None:
            head(skyplates.fits_header(first))
    except (OSError, ValueError, TypeError):
        pass
    counts = [art.get('combine_info'), art.get('stacks_info')]
    n = next((sum(int(_num(i.get('frames')) or 0) for i in c) for c in counts if isinstance(c, list) and c), 0)
    n = n or int(_num((art.get('trails_info') or {}).get('frames')) or 0) or sum(bool(f.get('stars', True)) for f in art.get('pano_info') or [])
    if n:
        out['frames'] = n
    try:
        if art.get('linear'):
            head(skyplates.fits_header(art['linear']))
    except (OSError, ValueError, TypeError):
        pass
    for k in ('camera', 'focal'):
        if meta.get(k):
            out.setdefault(k, meta[k])
    return out


def day(date):
    """'2026:12:29 20:01:00' or '2026-12-29T20:01:00' -> 29/12/2026"""
    m = re.match(r'\s*(\d{4})[-:/](\d{1,2})[-:/](\d{1,2})', str(date or ''))
    try:
        return '{0.day}/{0.month}/{0.year}'.format(datetime(*map(int, m.groups()))) if m else ''
    except ValueError:
        return ''


# ---------------------------------------------------------------- drawing
def _qt():
    """Qt draws letters only while an application exists. The engine has none: one without windows is made, and kept"""
    from PyQt6.QtGui import QGuiApplication
    if QGuiApplication.instance() is None:
        import locale
        was = os.environ.get('QT_QPA_PLATFORM')
        if sys.platform != 'win32':                                      # Windows finds its fonts only through its own platform, which shows nothing by itself
            os.environ['QT_QPA_PLATFORM'] = 'offscreen'
        try:
            _kept.append(QGuiApplication(['astrostudio']))
        finally:
            if sys.platform != 'win32':
                os.environ.pop('QT_QPA_PLATFORM', None)
                if was is not None:
                    os.environ['QT_QPA_PLATFORM'] = was
        locale.setlocale(locale.LC_NUMERIC, 'C')                         # Qt takes the user's: '1,5' would no longer be read as a number by C code


def pixels(q):
    """QImage -> 8-bit RGB"""
    from PyQt6.QtGui import QImage
    q = q.convertToFormat(QImage.Format.Format_RGB888)
    b = q.constBits()
    b.setsize(q.sizeInBytes())
    return np.frombuffer(b, np.uint8).reshape(q.height(), q.bytesPerLine())[:, :3 * q.width()].reshape(q.height(), q.width(), 3).copy()


def _array(q):
    """QImage -> premultiplied RGBA 0-1"""
    from PyQt6.QtGui import QImage
    q = q.convertToFormat(QImage.Format.Format_RGBA8888_Premultiplied)
    b = q.constBits()
    b.setsize(q.sizeInBytes())
    return np.frombuffer(b, np.uint8).reshape(q.height(), q.bytesPerLine())[:, :4 * q.width()].reshape(q.height(), q.width(), 4).astype(np.float32) / 255


def _lay(out, tile, x, y):
    """a premultiplied RGBA tile over the 8-bit picture, cut at its edges"""
    x, y = round(x), round(y)
    h, w = tile.shape[:2]
    a, b, c, d = max(x, 0), max(y, 0), min(x + w, out.shape[1]), min(y + h, out.shape[0])
    if c <= a or d <= b:
        return
    t, to = tile[b - y:d - y, a - x:c - x], out[b:d, a:c]
    to[:] = np.clip(to * (1 - t[..., 3:]) + t[..., :3] * 255 + .5, 0, 255).astype(np.uint8)


class Words:
    FAMILIES = {'darwin': ['Helvetica Neue', 'Helvetica'], 'win32': ['Segoe UI', 'Arial']}.get(sys.platform, ['Inter', 'Noto Sans', 'Ubuntu', 'DejaVu Sans', 'Liberation Sans'])

    def __init__(self, text, size, weight, grey, alpha=1.):
        from PyQt6.QtGui import QFont, QFontMetricsF
        self.text, self.size, self.grey, self.alpha = text, size, grey, alpha
        self.font = QFont()
        self.font.setFamilies(self.FAMILIES)
        self.font.setPixelSize(max(1, round(size)))
        self.font.setWeight(QFont.Weight(weight))
        self.font.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
        m = QFontMetricsF(self.font)
        self.up, self.height, self.width = m.ascent(), m.ascent() + m.descent(), m.horizontalAdvance(text) if text else 0.

    def draw(self, out, x, y, shadow=False):
        if not self.text:
            return
        from PyQt6.QtCore import QPointF
        from PyQt6.QtGui import QColor, QImage, QPainter
        e = int(self.size) + 2                                           # room for the shadow and for what leans out of its box
        q = QImage(int(self.width) + 2 * e, int(self.height) + 2 * e, QImage.Format.Format_RGBA8888_Premultiplied)
        q.fill(0)
        p = QPainter(q)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
        p.setFont(self.font)
        p.setPen(QColor.fromRgbF(self.grey, self.grey, self.grey, self.alpha))
        p.drawText(QPointF(e, e + self.up), self.text)
        p.end()
        t = _array(q)
        if shadow:
            dark = np.zeros_like(t)
            dark[..., 3] = np.minimum(cv2.GaussianBlur(t[..., 3], (0, 0), max(self.size * .15, .5)) * 1.5, .9)
            _lay(out, dark, x - e, y - e)
        _lay(out, t, x - e, y - e)


def _own_logo(kind):
    if kind != 'own' or not LOGO_FILE.is_file():
        return None
    from PyQt6.QtGui import QImage
    q = QImage(str(LOGO_FILE))
    return None if q.isNull() else _array(q)


def keep_logo(path):
    """The person's own logo, kept small. False = not a picture"""
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QImage
    q = QImage(str(path))
    if q.isNull():
        return False
    if max(q.width(), q.height()) > 800:
        q = q.scaled(800, 800, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    LOGO_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = LOGO_FILE.with_suffix('.tmp')
    if not q.save(str(tmp), 'PNG'):
        return False
    os.replace(tmp, LOGO_FILE)
    return True


def _app_logo(q, dark, ink):
    """the app's mark: a star with four points on the path it leaves behind"""
    from PyQt6.QtCore import QPointF, QRectF, Qt
    from PyQt6.QtGui import QColor, QImage, QPainter, QPen, QPolygonF
    n = max(4, round(q))
    im = QImage(n, n, QImage.Format.Format_RGBA8888_Premultiplied)
    im.fill(0)
    p = QPainter(im)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(QColor(0x9A, 0xA8, 0xFF) if dark else QColor(0x4B, 0x59, 0xC9), n * .055)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    for k, a, b in ((.46, .15, 1.35), (.33, .35, 1.2)):                  # clockwise from the right, in half turns
        p.drawArc(QRectF(n / 2 - n * k, n / 2 - n * k, 2 * n * k, 2 * n * k), round(-a * 180 * 16), round(-(b - a) * 180 * 16))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor.fromRgbF(ink, ink, ink))
    t = np.arange(8) * np.pi / 4 - np.pi / 2
    d = n * np.where(np.arange(8) % 2 == 0, .36, .085)
    p.drawPolygon(QPolygonF([QPointF(x, y) for x, y in zip(n * .62 + np.cos(t) * d, n * .38 + np.sin(t) * d, strict=True)]))
    p.end()
    return _array(im)


class Plaque:
    """p: the parameter 'plaque'. title: when the person gave none"""

    def __init__(self, p, known, title='', marks=()):
        self.kind, self.lang = p.get('kind', 'none'), p.get('lang', 'vi')
        self.title = (p.get('title') or '').strip() or title
        self.marks = marks if p.get('names') else ()
        self.logo = p.get('logo', 'app')
        self.camera, self.numbers = tidy(known.get('camera')), numbers(known, self.lang)
        self.line = '  ·  '.join(x for x in (day(known.get('date')), (p.get('site') or '').strip(), (p.get('by') or '').strip()) if x)
        self.dark = self.kind == 'dark'
        self.ink, self.dim = (.96, .62) if self.dark else (.08, .42)

    def dress(self, im):
        """8-bit RGB -> the same with its bar. The picture itself is not touched where no name stands"""
        _qt()
        h, w = im.shape[:2]
        u = min((w * h) ** .5, w * 1.25)                                 # tall and wide pictures get a bar in proportion
        rim = round(u * .04) if self.kind == 'frame' else 0
        bar = {'none': 0, 'frame': round(u * .18)}.get(self.kind, round(u * .115))
        out = np.full((h + rim + bar, w + 2 * rim, 3), round((.05 if self.dark else 1.) * 255), np.uint8)
        out[rim:rim + h, rim:rim + w] = im
        if self.marks:
            self._names(out[rim:rim + h, rim:rim + w], u)
        if self.kind == 'frame':
            self._middle(out[rim + h:])
        elif bar:
            self._sides(out[rim + h:])
        return out

    def _logo_size(self, h):
        if self.logo == 'app':
            return h, h
        own = _own_logo(self.logo)
        if own is None:
            return 0., 0.
        k = min(h / own.shape[0], h * 3.2 / own.shape[1])
        return own.shape[1] * k, own.shape[0] * k

    def _put_logo(self, out, x, y, w, h):
        own = _own_logo(self.logo)
        if own is None:
            tile = _app_logo(min(w, h), self.dark, self.ink)
        else:
            n = max(1, round(w)), max(1, round(h))
            tile = np.clip(cv2.resize(own, n, interpolation=cv2.INTER_AREA if n[0] < own.shape[1] else cv2.INTER_CUBIC), 0, 1)
        _lay(out, tile, x, y)

    def _sides(self, out):
        """What on the left, how on the right, the logo before it"""
        h, w = out.shape[:2]
        pad, mid, two = h * .34, h / 2, bool(self.title and self.camera)

        def lines(k):
            return (Words(self.title or self.camera, h * .235 * k, 600, self.ink), Words(self.camera if two else '', h * .165 * k, 400, self.dim),
                    Words(self.numbers, h * .205 * k, 600, self.ink), Words(self.line, h * .155 * k, 400, self.dim))
        mw, mh = self._logo_size(h * .44)
        gap = h * .2
        t = lines(1)
        words, room = max(t[0].width, t[1].width) + max(t[2].width, t[3].width), w - 2 * pad - (mw + 2 * gap if mw else 0) - h * .4
        if words > room:
            t = lines(max(.45, room / words))

        def stack(a, b, x):
            q = b.height + h * .03 if b.text else 0
            y = mid - (a.height + q) / 2
            a.draw(out, x, y)
            b.draw(out, x, y + a.height + h * .03)
        stack(t[0], t[1], pad)
        has, right = bool(t[2].text or t[3].text), w - pad - max(t[2].width, t[3].width)
        if has:
            stack(*((t[2], t[3]) if t[2].text else (t[3], t[2])), right)
        if mw:
            if has:
                bar = np.zeros((max(1, round(h * .46)), max(1, round(h * .012)), 4), np.float32) + np.float32([self.dim] * 3 + [1]) * .45
                _lay(out, bar, right - gap, mid - h * .23)
            self._put_logo(out, (right - 2 * gap if has else w - pad) - mw, mid - mh / 2, mw, mh)

    def _middle(self, out):
        """All in the middle below a picture with a rim"""
        h, w = out.shape[:2]

        def fit(s, size, weight, grey):
            a = Words(s, size, weight, grey)
            return Words(s, size * w * .9 / a.width, weight, grey) if a.width > w * .9 else a
        mw, mh = self._logo_size(h * .22)
        rows = [r for r in (fit(self.title, h * .155, 600, self.ink), fit(self.numbers, h * .108, 500, self.ink),
                            fit('  ·  '.join(x for x in (self.camera, self.line) if x), h * .095, 400, self.dim)) if r.text]
        gap = h * .025
        y = h * .48 - (mh + (2 * gap if mh else 0) + sum(r.height for r in rows) + gap * max(len(rows) - 1, 0)) / 2
        if mh:
            self._put_logo(out, w / 2 - mw / 2, y, mw, mh)
            y += mh + 2 * gap
        for r in rows:
            r.draw(out, w / 2 - r.width / 2, y)
            y += r.height + gap

    def _names(self, out, u):
        """Names beside what they belong to; one that would cover another is left out"""
        h, w = out.shape[:2]
        size, taken = max(u * .0165, 7), []
        for m in self.marks:
            if len(taken) >= 24:
                break
            x, y, star = m.x * w, m.y * h, m.thing.star
            ring = float(np.clip(m.r * w, u * .012, u * .3))
            t = Words(m.thing.name, size * .9 if star else size, 500, 1., .92)
            off, s = u * .009 if star else ring, size * .4
            for a, b in ((x + off * .72 + s, y + off * .72), (x - off * .72 - s - t.width, y + off * .72),
                         (x + off * .72 + s, y - off * .72 - t.height), (x - t.width / 2, y + off + size * .3)):
                c, d = a + t.width, b + t.height
                if a >= size and b >= size and c <= w - size and d <= h - size and \
                        not any(a < r + size * .3 and l - size * .3 < c and b < e + size * .2 and o - size * .2 < d for l, o, r, e in taken):
                    break
            else:
                continue
            taken.append((a, b, c, d))
            if not star:
                taken.append((x - size / 2, y - size / 2, x + size / 2, y + size / 2))
                self._ring(out, x, y, ring, max(1., u * .0011))
            t.draw(out, a, b, shadow=True)

    @staticmethod
    def _ring(out, x, y, r, line):
        n = int(np.ceil(r + line)) + 2
        a, b = int(np.floor(x)) - n, int(np.floor(y)) - n
        i = np.arange(2 * n + 1, dtype=np.float32)
        away = np.hypot(i[None] + a + .5 - x, i[:, None] + b + .5 - y)
        k = np.clip(line / 2 + .5 - np.abs(away - r), 0, 1)[..., None] * .55
        _lay(out, np.repeat(k, 4, 2), a, b)


def of_project(p, project, art, w, h, crop=None):
    """-> Plaque for a picture of w x h points of this project, its names and title looked up"""
    from . import skynames
    lang, place = p.get('lang', 'vi'), None
    if p.get('names') or p.get('kind', 'none') != 'none' and not (p.get('title') or '').strip():
        place = skynames.of_art(art, w, h, crop)
    return Plaque(p, facts(project, art), skynames.subject(place, lang) if place else '', skynames.marks(place, lang) if place and p.get('names') else ())
