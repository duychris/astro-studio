"""The curve of the finish page: drawn by hand over the histogram of the picture it works on. The engine half is ../curves.py."""
import copy

import numpy as np
from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QHBoxLayout, QPushButton, QSizePolicy, QVBoxLayout, QWidget

from .. import curves
from .common import FoldHead, label, seg
from .i18n import tr
from .theme import C

INK = {'rgb': C['label'], 'r': '#FF6B6B', 'g': '#5FD38D', 'b': '#6FA8FF'}      # the colours of the histogram under the picture
NAMES = {'rgb': 'RGB', 'r': tr('Đỏ'), 'g': tr('Lục'), 'b': tr('Lam')}


class CurvePlot(QWidget):
    """Click = a new point that follows the pointer, drag = move, double-click or drag far out = away with it.
    Keys: arrows move the chosen point (Shift: further), Page Up / Page Down choose, + adds one, Delete removes."""
    moved = pyqtSignal(list)                # the points now
    let_go = pyqtSignal()
    chosen = pyqtSignal(object)             # (x, y) of the point in hand, None = none
    PAD, HIT, OUT = 8, 14, 36               # px: room for a point on the edge, how near counts, how far outside throws a point away

    def __init__(self):
        super().__init__()
        self.channel, self.pts, self.others, self.hist = 'rgb', [list(p) for p in curves.LINE], {}, None
        self.at, self._held, self._hover = None, None, None
        self.setFixedHeight(216)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.CrossCursor)

    def show_curve(self, curve, channel):
        """the points of the page, unless a hand holds one"""
        if self._held is not None:
            return
        c = curves.clean(curve) or {}
        pts = [list(p) for p in c.get(channel, curves.LINE)]
        if channel != self.channel or pts != self.pts:
            self.at = None if channel != self.channel or len(pts) != len(self.pts) else self.at
        self.channel, self.pts, self.others = channel, pts, {k: p for k, p in c.items() if k != channel}
        self._tell()

    def set_hist(self, h):
        self.hist = h
        self.update()

    # ---------- where things are
    def _box(self):
        return QRectF(self.rect()).adjusted(self.PAD, self.PAD, -self.PAD, -self.PAD)

    def _px(self, x, y):
        r = self._box()
        return QPointF(r.left() + x * r.width(), r.bottom() - y * r.height())

    def _val(self, pos):
        r = self._box()
        return (pos.x() - r.left()) / r.width(), (r.bottom() - pos.y()) / r.height()

    def _near(self, pos):
        d = [(self._px(*p) - pos) for p in self.pts]
        d = [(v.x() ** 2 + v.y() ** 2) ** .5 for v in d]
        i = int(np.argmin(d))
        return i if d[i] <= self.HIT else None

    # ---------- the points
    def _tell(self):
        self.chosen.emit(tuple(self.pts[self.at]) if self.at is not None else None)
        text = tr('Kênh {p0}, {n} điểm.').format(p0=NAMES[self.channel], n=len(self.pts))
        if self.at is not None:
            text += ' ' + tr('Vào {p0} · Ra {p1}').format(p0=round(self.pts[self.at][0] * 255), p1=round(self.pts[self.at][1] * 255))
        self.setAccessibleDescription(text)
        self.update()

    def _set(self, i, x, y):
        """a point stays between its neighbours; the first and the last may leave the corner, not trade places"""
        lo = self.pts[i - 1][0] + curves.GAP if i else 0.
        hi = self.pts[i + 1][0] - curves.GAP if i < len(self.pts) - 1 else 1.
        new = [round(min(max(x, lo), hi), 4), round(min(max(y, 0.), 1.), 4)]
        if new != self.pts[i]:
            self.pts[i] = new
            self.moved.emit(copy.deepcopy(self.pts))
        self._tell()

    def _add(self, x, y=None):
        """-> its place, None when there is no room for one more"""
        if len(self.pts) >= curves.MOST or any(abs(p[0] - x) < curves.GAP for p in self.pts) or not 0 <= x <= 1:
            return None
        if y is None:
            y = float(np.interp(x, np.linspace(0, 1, curves.N), curves.lut(self.pts)))
        i = sum(p[0] < x for p in self.pts)
        self.pts.insert(i, [round(x, 4), round(min(max(y, 0.), 1.), 4)])
        self.at = i
        self.moved.emit(copy.deepcopy(self.pts))
        self._tell()
        return i

    def _drop(self, i):
        """the two ends stay: without them there is no curve"""
        if i is None or i in (0, len(self.pts) - 1):
            return False
        self.pts.pop(i)
        self.at = None
        self.moved.emit(copy.deepcopy(self.pts))
        self._tell()
        return True

    # ---------- pointer
    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.RightButton:
            if self._drop(self._near(e.position())):
                self.let_go.emit()
            return
        if e.button() != Qt.MouseButton.LeftButton:
            return
        i = self._near(e.position())
        if i is None:
            x, y = self._val(e.position())
            i = self._add(min(max(x, 0.), 1.), y)
        if i is not None:
            self.at = i
            self._held = [i, list(self.pts[i])]
            self._tell()

    def mouseMoveEvent(self, e):
        pos = e.position()
        if self._held is None:
            near = self._near(pos)
            if near != self._hover:
                self._hover = near
                self.setCursor(Qt.CursorShape.SizeAllCursor if near is not None else Qt.CursorShape.CrossCursor)
                self.update()
            return
        i, was = self._held
        out = self.OUT
        away = not QRectF(self.rect()).adjusted(-out, -out, out, out).contains(pos)
        if i is None:                                    # thrown out, and maybe brought back
            if not away:
                j = self._add(min(max(self._val(pos)[0], 0.), 1.), self._val(pos)[1])
                self._held[0] = j
            return
        if away and self._drop(i):
            self._held[0] = None
            return
        self._set(i, *self._val(pos))

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and self._held is not None:
            self._held = None
            self.let_go.emit()

    def mouseDoubleClickEvent(self, e):
        i = self._near(e.position())
        self._held = None
        if self._drop(i):
            self.let_go.emit()
        elif i is not None:                              # an end goes back to its corner
            self._set(i, *(curves.LINE[0] if i == 0 else curves.LINE[1]))
            self.let_go.emit()

    def leaveEvent(self, e):
        self._hover = None
        self.update()
        super().leaveEvent(e)

    # ---------- keys
    def keyPressEvent(self, e):
        k, K, n = e.key(), Qt.Key, len(self.pts)
        step = (10 if e.modifiers() & Qt.KeyboardModifier.ShiftModifier else 1) / 255
        move = {K.Key_Left: (-step, 0), K.Key_Right: (step, 0), K.Key_Up: (0, step), K.Key_Down: (0, -step)}.get(k)
        if move:
            if self.at is None:
                self.at = 0
                return self._tell()
            x, y = self.pts[self.at]
            self._set(self.at, x + move[0], y + move[1])
        elif k in (K.Key_PageUp, K.Key_PageDown):
            self.at = (0 if k == K.Key_PageUp else n - 1) if self.at is None else min(max(self.at + (1 if k == K.Key_PageUp else -1), 0), n - 1)
            self._tell()
        elif k in (K.Key_Plus, K.Key_Equal, K.Key_Insert):
            i = min(self.at or 0, n - 2)
            self._add((self.pts[i][0] + self.pts[i + 1][0]) / 2)
        elif k in (K.Key_Delete, K.Key_Backspace) and self.at is not None:
            self._drop(self.at)
        else:
            super().keyPressEvent(e)

    def focusInEvent(self, e):
        super().focusInEvent(e)
        self.update()

    def focusOutEvent(self, e):
        super().focusOutEvent(e)
        self.update()

    # ---------- drawing
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self.isEnabled():
            p.setOpacity(.45)
        r = self._box()
        p.fillRect(self.rect(), QColor(C['bg.viewer']))
        if self.hist is not None:
            self._paint_hist(p, r)
        p.setPen(QPen(QColor(255, 255, 255, 26), 1))
        for i in range(5):
            p.drawLine(QPointF(r.left() + r.width() * i / 4, r.top()), QPointF(r.left() + r.width() * i / 4, r.bottom()))
            p.drawLine(QPointF(r.left(), r.top() + r.height() * i / 4), QPointF(r.right(), r.top() + r.height() * i / 4))
        p.setPen(QPen(QColor(255, 255, 255, 60), 1, Qt.PenStyle.DashLine))
        p.drawLine(self._px(0, 0), self._px(1, 1))
        for k, pts in self.others.items():
            self._paint_line(p, pts, INK[k], .45, 1)
        self._paint_line(p, self.pts, INK[self.channel], 1, 2)
        for i, pt in enumerate(self.pts):
            big = 6 if i == self.at else 5.5 if i == self._hover else 4.5
            p.setPen(QPen(QColor(C['bg.viewer']), 1.5))
            p.setBrush(QColor(INK[self.channel]))
            p.drawEllipse(self._px(*pt), big, big)
            if i == self.at:
                p.setPen(QPen(QColor(C['accent']), 2))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawEllipse(self._px(*pt), big + 3, big + 3)
        p.setPen(QPen(QColor(C['accent'] if self.hasFocus() else C['line']), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(QRectF(self.rect()).adjusted(.5, .5, -.5, -.5), 4, 4)

    def _paint_line(self, p, pts, colour, alpha, width):
        t = curves.lut(pts, 257)
        c = QColor(colour)
        c.setAlphaF(alpha)
        path = QPainterPath(self._px(0, float(t[0])))
        for i in range(1, 257):
            path.lineTo(self._px(i / 256, float(t[i])))
        p.setPen(QPen(c, width))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)

    def _paint_hist(self, p, r):
        """square root, or the sky alone would fill the plot; one channel chosen = that one alone"""
        h = np.sqrt(self.hist)
        top = max(float(h[:, 2:254].max()), 1.)
        for i, k in enumerate('rgb'):
            if self.channel not in ('rgb', k):
                continue
            c = QColor(INK[k])
            c.setAlpha(60)
            path = QPainterPath(QPointF(r.left(), r.bottom()))
            for j in range(256):
                path.lineTo(QPointF(r.left() + j * r.width() / 255, r.bottom() - min(h[i, j] / top, 1.) * r.height() * .92))
            path.lineTo(QPointF(r.right(), r.bottom()))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(c)
            p.drawPath(path)


class CurveBox(QWidget):
    """The plot, which channel it bends, and for a picture with land which part of it"""
    changed = pyqtSignal(str, object)       # which curve (curves.KEYS), its channels or None when it is straight
    let_go = pyqtSignal()
    PARTS = [('curve', tr('Cả ảnh')), ('curve_sky', tr('Trời')), ('curve_land', tr('Đất'))]

    def __init__(self, parts=False, fold=False):
        super().__init__()
        self.vals, self.hists = {}, {}
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 8, 0, 0)
        v.setSpacing(8)
        h = QHBoxLayout()
        self.head = FoldHead(tr('Đường cong')) if fold else label(tr('Đường cong'), 'headline')
        if not fold:
            self.head.setStyleSheet('padding-top: 0px;')
        h.addWidget(self.head, 1)
        self.b_reset = QPushButton(tr('Về thẳng'))
        self.b_reset.setObjectName('small')
        self.b_reset.setToolTip(tr('Bỏ mọi điểm của đường này'))
        self.b_reset.clicked.connect(self._reset)
        h.addWidget(self.b_reset)
        v.addLayout(h)
        self.body = QWidget()                   # all but the name
        v.addWidget(self.body)
        v = QVBoxLayout(self.body)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        self.part = None
        if parts:
            box, self.part = seg([x[1] for x in self.PARTS])
            for b, (_, name) in zip(self.part.buttons(), self.PARTS):
                b.setToolTip(tr('Đường cong của {name}').format(name=name.lower()))
            self.part.idClicked.connect(lambda _: self._show())
            v.addWidget(box)
        box, self.ch = seg([NAMES[k] for k in curves.CHANNELS])
        for b, k in zip(self.ch.buttons(), curves.CHANNELS):
            b.setToolTip(tr('Cả ba kênh màu') if k == 'rgb' else tr('Chỉ kênh {p0}').format(p0=NAMES[k]))
        self.ch.idClicked.connect(lambda _: self._show())
        v.addWidget(box)
        self.plot = CurvePlot()
        self.plot.setAccessibleName(tr('Đường cong'))
        self.plot.setToolTip(tr('Bấm để thêm điểm, kéo để chỉnh, nhấp đúp để bỏ'))
        self.plot.moved.connect(self._moved)
        self.plot.let_go.connect(self.let_go)
        self.plot.chosen.connect(self._read)
        v.addWidget(self.plot)
        self.read = label('', 'caption')
        v.addWidget(self.read)
        self._show()

    @property
    def key(self):
        return self.PARTS[max(0, self.part.checkedId())][0] if self.part else 'curve'

    @property
    def channel(self):
        return curves.CHANNELS[max(0, self.ch.checkedId())]

    def edited(self):
        return any(curves.clean(c) for c in self.vals.values())

    def set_values(self, vals):
        self.vals = {k: curves.clean(vals.get(k)) for k in curves.KEYS}
        self._show()

    def set_hists(self, hists):
        self.hists = hists or {}
        self.plot.set_hist(self.hists.get(self.key))

    def _show(self):
        cur = self.vals.get(self.key) or {}
        self.plot.show_curve(cur, self.channel)
        self.plot.set_hist(self.hists.get(self.key))
        self._marks()

    def _marks(self):
        """a dot where something is bent, as on the tabs of the page"""
        cur = self.vals.get(self.key) or {}
        for b, k in zip(self.ch.buttons(), curves.CHANNELS):
            b.setText(NAMES[k] + (' •' if k in cur else ''))
        if self.part:
            for b, (k, name) in zip(self.part.buttons(), self.PARTS):
                b.setText(name + (' •' if self.vals.get(k) else ''))
        self.b_reset.setEnabled(self.channel in cur)

    def _put(self, pts):
        c = dict(self.vals.get(self.key) or {})
        c[self.channel] = pts
        self.vals[self.key] = curves.clean(c)
        self._marks()
        self.changed.emit(self.key, copy.deepcopy(self.vals[self.key]))

    def _moved(self, pts):
        self._put(pts)

    def _reset(self):
        self._put(curves.LINE)
        self._show()
        self.let_go.emit()

    def _read(self, pt):
        self.read.setText(tr('Vào {p0} · Ra {p1}').format(p0=round(pt[0] * 255), p1=round(pt[1] * 255)) if pt
                          else tr('Bấm để thêm điểm, kéo để chỉnh, nhấp đúp để bỏ'))


