"""Draw the app icon: the SkyRadar ring and star over the Milky Way. Writes astrostudio/gui/icon.ico.
  python -s setup/make_icon.py
Everything is drawn here, no picture is read. Up to 40 px a simpler drawing is used: thicker ring, larger star, no dust or
small stars, which would only be noise at that size. The owner chose it 2026-12-22 out of three."""
import math
import os
import struct
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QGuiApplication, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF, QRadialGradient

app = QGuiApplication([])
OUT = Path(__file__).resolve().parent.parent / 'astrostudio' / 'gui' / 'icon.ico'
N = 1024
SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)

def fbm(n, seed, base=4, octaves=7, gain=0.55):
    g = np.random.default_rng(seed); out = np.zeros((n, n), np.float32); a = 1
    for o in range(octaves):
        k = base * 2 ** o + 3
        out += a * cv2.resize(g.standard_normal((k, k)).astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC); a *= gain
    out -= out.min(); return out / out.max()

def sky(n, small=False, seed=5):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    top, bot = np.array([10, 14, 40.]), np.array([34, 52, 112.])
    c = top + (bot - top) * (y ** 1.2)[..., None]
    w = (fbm(n, seed + 1, 3, 5) - .5) * .16
    d = ((x - .5) * .62 + (y - .5) * .78) + w                       # distance from the band, which climbs to the right
    along = (x - .5) * .78 - (y - .5) * .62
    core = np.exp(-(along + .12) ** 2 / .11)
    glow = np.exp(-d ** 2 / (2 * .13 ** 2)); f = .45 + .9 * fbm(n, seed, 4)
    band = glow * (f if not small else 1) * (.45 + .55 * core)
    c += band[..., None] * np.array([150, 122, 108.]) * 1.05
    c += (np.exp(-d ** 2 / (2 * .06 ** 2)) * core * (f if not small else .9))[..., None] * np.array([92, 62, 26.])
    if not small:
        dust = np.exp(-(d + .015) ** 2 / (2 * .035 ** 2)) * np.clip((fbm(n, seed + 3, 5) - .42) * 5, 0, 1)
        c *= 1 - .72 * dust[..., None]
        ha = np.exp(-d ** 2 / (2 * .09 ** 2)) * np.clip((fbm(n, seed + 7, 9) - .66) * 6, 0, 1)
        c += ha[..., None] * np.array([120, 22, 62.])
        g = np.random.default_rng(seed); s = np.zeros((n, n), np.float32)
        for i in range(420):
            px, py = g.uniform(0, n, 2); r = g.choice([1.1, 1.6, 2.4, 3.6], p=[.55, .28, .13, .04]) * n / 1024
            cv2.circle(s, (int(px * 16), int(py * 16)), int(r * 16), float(g.uniform(.45, 1)), -1, cv2.LINE_AA, 4)
        c += cv2.GaussianBlur(s, (0, 0), .8)[..., None] * 215
    return np.clip(c, 0, 255).astype(np.uint8)

def qimg(rgb): return QImage(rgb.tobytes(), rgb.shape[1], rgb.shape[0], rgb.shape[1] * 3, QImage.Format.Format_RGB888).copy()

def gold(a, b, stops=((0, '#FFE9AE'), (.35, '#E3B75C'), (.7, '#B27F2C'), (1, '#8A5D1B'))):
    g = QLinearGradient(QPointF(*a), QPointF(*b)); [g.setColorAt(t, QColor(c)) for t, c in stops]; return g

def star5(p, cx, cy, R, r):
    pts = [(cx + (R if i % 2 == 0 else r) * math.sin(i * math.pi / 5), cy - (R if i % 2 == 0 else r) * math.cos(i * math.pi / 5)) for i in range(10)]
    p.setPen(Qt.PenStyle.NoPen)
    for i in range(10):
        a, b = pts[i], pts[(i + 1) % 10]; m = math.atan2((a[1] + b[1]) / 2 - cy, (a[0] + b[0]) / 2 - cx)
        lit = .5 + .5 * math.cos(m - math.radians(-125)); lit = lit * .45 + (.55 if i % 2 else 0)      # one side of each arm lit
        c = np.array([122, 78, 22]) * (1 - lit) + np.array([255, 226, 150]) * lit
        q = QColor(*[int(v) for v in c]); p.setBrush(q); p.setPen(QPen(q, .8)); p.drawPolygon(QPolygonF([QPointF(cx, cy), QPointF(*a), QPointF(*b)]))

def glow(p, cx, cy, R, c, a=200):
    g = QRadialGradient(QPointF(cx, cy), R); q = QColor(c); q.setAlpha(a); g.setColorAt(0, q); q.setAlpha(int(a * .3)); g.setColorAt(.4, q); q.setAlpha(0); g.setColorAt(1, q)
    p.setPen(Qt.PenStyle.NoPen); p.setBrush(g); p.drawEllipse(QPointF(cx, cy), R, R)

def ring(p, cx, cy, R, w):
    p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(QColor(0, 0, 0, 90), w * 1.5)); p.drawEllipse(QPointF(cx, cy + w * .2), R, R)
    p.setPen(QPen(QBrush(gold((cx - R, cy - R), (cx + R, cy + R))), w)); p.drawEllipse(QPointF(cx, cy), R, R)
    p.setPen(QPen(QColor(255, 240, 200, 150), w * .12)); p.drawEllipse(QPointF(cx, cy), R - w * .42, R - w * .42)

def draw(small):
    n = N; im = QImage(n, n, QImage.Format.Format_ARGB32_Premultiplied); im.fill(0); p = QPainter(im)
    p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
    plate = QPainterPath(); plate.addRoundedRect(QRectF(0, 0, n, n), n * .225, n * .225); p.setClipPath(plate); c = n / 2; s = qimg(sky(n, small))
    p.drawImage(0, 0, s)
    p.fillRect(0, 0, n, n, QColor(6, 9, 26, 120)); cp = QPainterPath(); R = n * (.40 if not small else .41); cp.addEllipse(QPointF(c, c), R, R)
    p.save(); p.setClipPath(cp, Qt.ClipOperation.IntersectClip); p.drawImage(0, 0, s); p.restore()
    ring(p, c, c, R, n * (.05 if not small else .085)); glow(p, c, c, n * .34, '#FFE2A0', 110)
    star5(p, c, c * 1.015, n * (.27 if not small else .31), n * (.112 if not small else .135))
    p.setClipping(False); p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(QColor(255, 255, 255, 38), n * .008)); p.drawPath(plate); p.end()
    b = im.convertToFormat(QImage.Format.Format_RGBA8888); ptr = b.constBits(); ptr.setsize(b.sizeInBytes()); return np.frombuffer(ptr, np.uint8).reshape(n, n, 4).copy()

def shrink(a, k):
    f = a.astype(np.float32); al = f[..., 3:] / 255; f = np.dstack([f[..., :3] * al, al * 255]); f = cv2.resize(f, (k, k), interpolation=cv2.INTER_AREA)
    al = np.maximum(f[..., 3:] / 255, 1e-4); return np.clip(np.dstack([f[..., :3] / al, f[..., 3:]]) + .5, 0, 255).astype(np.uint8)

def entry(a):
    """One picture of an .ico: PNG at 256 px, else the plain bitmap every Windows program can read."""
    k = a.shape[0]
    bgra = cv2.cvtColor(a, cv2.COLOR_RGBA2BGRA)
    if k == 256:
        return cv2.imencode('.png', bgra)[1].tobytes()
    mask = np.packbits(np.pad(a[..., 3] == 0, ((0, 0), (0, -k % 32))), axis=1)[::-1].tobytes()
    return struct.pack('<IiiHHIIiiII', 40, k, 2 * k, 1, 32, 0, 0, 0, 0, 0, 0) + bgra[::-1].tobytes() + mask


def main():
    big, small = draw(False), draw(True)
    data = [entry(shrink(small if k <= 40 else big, k)) for k in SIZES]
    out, at = struct.pack('<HHH', 0, 1, len(data)), 6 + 16 * len(data)
    for k, d in zip(SIZES, data):
        out += struct.pack('<BBBBHHII', k % 256, k % 256, 0, 0, 1, 32, len(d), at)
        at += len(d)
    OUT.write_bytes(out + b''.join(data))
    print(OUT, f'{at / 1000:.0f} kB')


if __name__ == '__main__':
    main()
