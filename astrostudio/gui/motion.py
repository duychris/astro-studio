"""Things that move while the app is at work, so the eye finds them: a turning ring, a breathing dot, a bar with a gleam running
along it, a light passing over the picture. Nothing moves on a computer set to show no animation: the same signs stand still."""
import math
import sys
import time

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen
from PyQt6.QtWidgets import QApplication, QCheckBox, QLabel, QPushButton, QSizePolicy, QWidget

from .theme import C, font

FRAME = 40              # ms between two pictures; a ring this small needs no more
_still = None


def still(ask=False):
    """the computer is set to show no animation (Windows: Settings, Accessibility, Visual effects; macOS: Reduce motion)"""
    global _still
    if _still is None or ask:
        _still = False
        try:
            if sys.platform == 'win32':
                import ctypes
                on = ctypes.c_int(1)
                ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(on), 0)      # SPI_GETCLIENTAREAANIMATION
                _still = not on.value
            elif sys.platform == 'darwin':
                import subprocess
                r = subprocess.run(['/usr/bin/defaults', 'read', 'com.apple.universalaccess', 'reduceMotion'], capture_output=True, text=True, timeout=2)
                _still = r.stdout.strip() == '1'
        except Exception:  # noqa: BLE001 - not knowing means: as usual
            _still = False
    return _still


def ring(p, r, turn, line=2.0, track='#5B5B5B', col=None):
    """a ring with a bright quarter; turn: 0..1, None = standing still"""
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(Qt.BrushStyle.NoBrush)
    q = r.adjusted(line / 2, line / 2, -line / 2, -line / 2)
    p.setPen(QPen(QColor(track), line))
    p.drawEllipse(q)
    p.setPen(QPen(QColor(col or C['accent']), line, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawArc(q, int((90 - 360 * (turn or 0)) * 16), -(180 if turn is None else 100) * 16)
    p.restore()


def turned(period=.9):
    """where a ring stands now, 0..1; every ring on screen turns together"""
    return None if still() else time.monotonic() / period % 1


class _Moving(QWidget):
    """repaints itself while it is in sight and the app may move things"""

    def __init__(self):
        super().__init__()
        self._beat = QTimer(self)
        self._beat.setInterval(FRAME)
        self._beat.timeout.connect(self.update)
        self.on = True

    def _go(self):
        run = self.on and self.isVisible() and not still()
        if run != self._beat.isActive():
            self._beat.start() if run else self._beat.stop()

    def run(self, on):
        if self.on != bool(on):
            self.on = bool(on)
            self._go()
            self.update()

    def showEvent(self, e):
        super().showEvent(e)
        self._go()

    def hideEvent(self, e):
        super().hideEvent(e)
        self._beat.stop()


class Spinner(_Moving):
    def __init__(self, size=16, line=2.0, col=None, track='#5B5B5B'):
        super().__init__()
        self.setFixedSize(size, size)
        self._line, self._col, self._track = line, col, track

    def paintEvent(self, _):
        ring(QPainter(self), QRectF(self.rect()), turned() if self.on else None, self._line, self._track, self._col)


def at_work(text):
    """a line that ends in … says that the app is doing it now"""
    return text.endswith('…')


class WorkLabel(QLabel):
    """a line of text with a ring turning in front of it for as long as it tells of something going on (see at_work)"""
    ROOM = 22

    def __init__(self, text='', kind='secondary'):
        super().__init__()
        self.setObjectName(kind)
        self.setIndent(0)
        self.setWordWrap(True)
        self._beat = QTimer(self)
        self._beat.setInterval(FRAME)
        self._beat.timeout.connect(self.update)
        self.setText(text)

    def setText(self, text):
        super().setText(text)
        self.setContentsMargins(self.ROOM if at_work(text) else 0, 0, 0, 0)
        self._go()

    def _go(self):
        run = at_work(self.text()) and self.isVisible() and not still()
        if run != self._beat.isActive():
            self._beat.start() if run else self._beat.stop()

    def showEvent(self, e):
        super().showEvent(e)
        self._go()

    def hideEvent(self, e):
        super().hideEvent(e)
        self._beat.stop()

    def paintEvent(self, e):
        super().paintEvent(e)
        if at_work(self.text()):
            h = self.fontMetrics().height()
            ring(QPainter(self), QRectF(0, max(0, (h - 14) / 2) if self.height() > 1.8 * h else (self.height() - 14) / 2, 14, 14), turned())


class Bar(_Moving):
    """how far something is, 0..1; None: at work, no telling how far. A gleam runs along it while it is at work."""

    def __init__(self, height=8):
        super().__init__()
        self.setFixedHeight(height)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.value = None

    def set(self, value):
        if value != self.value:
            self.value = value
            self.setAccessibleDescription('' if value is None else f'{int(value * 100)}%')
            self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        r = QRectF(self.rect())
        rad = r.height() / 2
        p.setBrush(QColor('#454545'))
        p.drawRoundedRect(r, rad, rad)
        now = 0 if still() else time.monotonic()
        if self.value is None:
            w = r.width() * .3
            x = r.width() * .35 if still() else (r.width() + w) * (now / 1.4 % 1) - w
            f = QRectF(x, r.y(), w, r.height()).intersected(r)
        else:
            f = QRectF(r.x(), r.y(), max(r.height(), r.width() * min(max(self.value, 0), 1)) if self.value > 0 else 0, r.height())
        if f.width() <= 0:
            return
        c = QColor(C['accent'])
        c.setAlphaF(1. if self.on else .5)
        p.setBrush(c)
        p.drawRoundedRect(f, rad, rad)
        if self.on and not still() and self.value is not None:
            x = f.x() + f.width() * (2 * _ease(now / 1.5 % 1) - 1)
            g = QLinearGradient(x, 0, x + f.width(), 0)
            for at, a in ((0, 0), (.5, 190), (1, 0)):
                g.setColorAt(at, QColor(255, 255, 255, a))
            p.setBrush(g)
            p.drawRoundedRect(f, rad, rad)


def _ease(t):
    return t * t * (3 - 2 * t)


class RunChip(QPushButton):
    """In the header of every page while something runs: what, how far, and a click goes there."""

    def __init__(self):
        super().__init__()
        self.value, self._text = 0., ''
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._beat = QTimer(self)
        self._beat.setInterval(FRAME)
        self._beat.timeout.connect(self.update)

    def tell(self, text, value):
        self.value = value
        if text != self._text:
            self._text = text
            self.setAccessibleName(text)
            self.updateGeometry()
        self.update()

    def text(self):
        return self._text

    def sizeHint(self):
        self.ensurePolished()
        return QSize(self.fontMetrics().horizontalAdvance(self._text) + 46, 32)

    minimumSizeHint = sizeHint

    def showEvent(self, e):
        super().showEvent(e)
        if not still():
            self._beat.start()

    def hideEvent(self, e):
        super().hideEvent(e)
        self._beat.stop()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(.5, .5, -.5, -.5)
        p.setPen(QPen(QColor(C['accent'] if self.hasFocus() else '#4A4A4A'), 1))
        p.setBrush(QColor(C['bg.hover'] if self.underMouse() else C['bg.control']))
        p.drawRoundedRect(r, 6, 6)
        p.save()
        p.setClipRect(QRectF(1, r.height() - 3, (r.width() - 1) * min(max(self.value, 0), 1), 4))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(C['accent']))
        p.drawRoundedRect(r.adjusted(.5, .5, -.5, -.5), 5, 5)
        p.restore()
        dot(p, QPointF(17, r.center().y()))
        p.setPen(QColor(C['label']))
        p.setFont(self.font())
        p.drawText(r.adjusted(32, 0, -12, 0), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self._text)


def dot(p, at, rad=4.5):
    a = 1. if still() else .65 + .35 * math.cos(time.monotonic() / 1.3 * 2 * math.pi)
    c = QColor(C['accent'])
    c.setAlphaF(a)
    p.save()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(c)
    p.drawEllipse(at, rad * (.75 + .25 * a), rad * (.75 + .25 * a))
    p.restore()


def sweep(p, r):
    """a light passing down the picture and up again: the app is looking at it"""
    p.save()
    p.setClipRect(r)
    if still():
        p.fillRect(r, QColor(154, 168, 255, 40))
    else:
        t = time.monotonic() / 1.7 % 2
        t = _ease(t if t < 1 else 2 - t)
        h = r.height() * .22
        y = r.y() - .6 * h + (r.height() + .2 * h) * t
        g = QLinearGradient(0, y, 0, y + h)
        g.setColorAt(0, QColor(154, 168, 255, 0))
        g.setColorAt(1, QColor(154, 168, 255, 128))
        p.fillRect(QRectF(r.x(), y, r.width(), h), g)
        p.fillRect(QRectF(r.x(), y + h - 2, r.width(), 2), QColor(C['accent']))
    p.restore()


class FrameStrip(QWidget):
    """Small looks at the frames of the set: the ones already taken in are lit, the one at work has a frame around it."""
    clicked = pyqtSignal()
    CELL = 50

    def __init__(self):
        super().__init__()
        self.setFixedHeight(self.CELL + 4)
        self.pics, self.done, self.on = [], 0., True
        self._beat = QTimer(self)
        self._beat.setInterval(80)
        self._beat.timeout.connect(self.update)

    def fill(self, pics):
        self.pics = [q for q in pics if q is not None and not q.isNull()]
        self.update()

    def tell(self, done, on=True):
        self.done, self.on = done, on
        run = on and bool(self.pics) and self.isVisible() and not still()
        if run != self._beat.isActive():
            self._beat.start() if run else self._beat.stop()
        self.update()

    def hideEvent(self, e):
        super().hideEvent(e)
        self._beat.stop()

    def paintEvent(self, _):
        if not self.pics:
            return
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        gap, h = 4, self.CELL
        wide = [max(24, min(80, h * q.width() / q.height())) for q in self.pics]
        n = 0
        while n < len(wide) and sum(wide[:n + 1]) + gap * n <= self.width() - 4:
            n += 1
        pick = [int(i * len(self.pics) / n) for i in range(n)] if n else []
        now, x = min(int(self.done * n), n - 1), 2.
        for k, i in enumerate(pick):
            r = QRectF(x, 2, wide[i], h)
            at_work = k == now and self.on and self.done < 1
            p.setOpacity(1. if k < now or self.done >= 1 else (1. if still() else .775 + .225 * math.cos(time.monotonic() / .7 * math.pi)) if at_work else .28)
            q, s = self.pics[i], max(r.width() / self.pics[i].width(), h / self.pics[i].height())
            w, t = r.width() / s, h / s
            p.drawImage(r, q, QRectF((q.width() - w) / 2, (q.height() - t) / 2, w, t))
            p.setOpacity(1.)
            if at_work:
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QPen(QColor(C['accent']), 2))
                p.drawRoundedRect(r, 3, 3)
            x += wide[i] + gap


class Switch(QCheckBox):
    """a check box drawn as a switch: the name on the left, the switch at the right edge"""

    def __init__(self, text):
        super().__init__(text)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMinimumHeight(32)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def hitButton(self, pos):
        return self.rect().contains(pos)

    def paintEvent(self, _):
        p = QPainter(self)
        on, w, h = self.isChecked(), 40, 22
        r = QRectF(self.width() - w - 2, (self.height() - h) / 2, w, h)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(C['label'] if self.hasFocus() else '#8A8A8A' if not on else C['accent.fill']), 1.5 if self.hasFocus() else 1))
        p.setBrush(QColor(C['accent.fill'] if on else C['track']))
        p.drawRoundedRect(r, h / 2, h / 2)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor('#FFFFFF' if self.isEnabled() else C['label3']))
        p.drawEllipse(QRectF(r.right() - 19 if on else r.x() + 3, r.y() + 3, 16, 16))
        g = QFont(self.font())
        g.setWeight(QFont.Weight.DemiBold)
        p.setFont(g)
        p.setPen(QColor(C['label'] if self.isEnabled() else C['label3']))
        p.drawText(QRectF(0, 0, r.x() - 8, self.height()), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                   p.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideRight, int(r.x() - 8)))


def call(window):
    """the job is done and the user is in another window: the button of the app on the taskbar flashes"""
    if not window.isActiveWindow():
        QApplication.alert(window)
