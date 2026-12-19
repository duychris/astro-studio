"""Reusable widgets: before/after image viewer, RGB histogram strip, labelled slider, step rail."""
import numpy as np
from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (QDoubleSpinBox, QHBoxLayout, QLabel, QSlider, QVBoxLayout, QWidget)

from .theme import C, font


def to_qimage(rgb):
    """float RGB [0,1] (H x W x 3) -> QImage (copied)."""
    a = np.ascontiguousarray((np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8))
    h, w = a.shape[:2]
    return QImage(a.data, w, h, 3 * w, QImage.Format.Format_RGB888).copy()


class ImageViewer(QWidget):
    """Shows 'after' with an optional 'before' on the left of a draggable vertical split.
    Wheel = zoom about the pointer, drag = pan, double-click = fit. Hold '\\' to see 'before' alone."""

    def __init__(self):
        super().__init__()
        self.after = self.before = None
        self.split = 0.5          # fraction of the view width
        self.show_split = False
        self.zoom = None          # None = fit
        self.offset = QPointF(0, 0)
        self._drag = None
        self._hold_before = False
        self.empty_text = 'Chưa có ảnh'
        self.brand = None         # (QPixmap, name, slogan): start screen, until a project is open
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMinimumSize(320, 240)
        self.setAccessibleName('Ảnh xem trước')

    def set_images(self, after=None, before=None, keep_view=True):
        self.after = after
        self.before = before
        self.show_split = before is not None and self.show_split
        if not keep_view:
            self.zoom = None
        self.update()

    def set_split(self, on):
        self.show_split = bool(on) and self.before is not None
        self.update()

    def fit(self):
        self.zoom = None
        self.offset = QPointF(0, 0)
        self.update()

    def actual_size(self):
        if self.after is not None:
            self.zoom = 1.0
            self.offset = QPointF(0, 0)
            self.update()

    def _geom(self):
        img = self.after
        W, H = self.width(), self.height()
        if self.zoom is None:
            s = min(W / img.width(), H / img.height()) * 0.98
        else:
            s = self.zoom
        w, h = img.width() * s, img.height() * s
        return QRectF((W - w) / 2 + self.offset.x(), (H - h) / 2 + self.offset.y(), w, h), s

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(C['bg.viewer']))
        if self.after is None and self.brand:
            return self._paint_brand(p)
        if self.after is None:
            p.setPen(QColor(C['label3']))
            p.setFont(font(13))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self.empty_text)
            return
        r, s = self._geom()
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, s < 1.0)
        src = self.before if (self._hold_before and self.before is not None) else self.after
        p.drawImage(r, src)
        if self.show_split and not self._hold_before and self.before is not None:
            x = self.width() * self.split
            clip = QRectF(0, 0, x, self.height())
            p.save()
            p.setClipRect(clip)
            p.drawImage(r, self.before)
            p.restore()
            p.setPen(QPen(QColor(C['label']), 1))
            p.drawLine(QPointF(x, 0), QPointF(x, self.height()))
            # grip with labels
            p.setBrush(QColor(C['bg.panel']))
            p.drawRoundedRect(QRectF(x - 10, self.height() / 2 - 16, 20, 32), 4, 4)
            p.setFont(font(11))
            p.setPen(QColor(C['label2']))
            p.drawText(QRectF(x - 80, 8, 72, 20), Qt.AlignmentFlag.AlignRight, 'Trước')
            p.drawText(QRectF(x + 8, 8, 72, 20), Qt.AlignmentFlag.AlignLeft, 'Sau')
        p.setFont(font(11))
        p.setPen(QColor(C['label3']))
        p.drawText(QRectF(8, self.height() - 22, 200, 18), Qt.AlignmentFlag.AlignLeft, f'{s * 100:.0f}%')

    def _paint_brand(self, p):
        logo, name, slogan = self.brand
        w, size = self.width(), 144
        y = max(16, self.height() // 2 - 150)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.drawPixmap(QRectF((w - size) / 2, y, size, size), logo, QRectF(logo.rect()))
        y += size + 20
        for text, px, weight, colour, h in ((name, 24, 600, 'label', 34), (slogan, 14, 400, 'label2', 24),
                                            (self.empty_text, 13, 400, 'label3', 72)):
            f = font(px)
            f.setWeight(QFont.Weight(weight))
            p.setFont(f)
            p.setPen(QColor(C[colour]))
            p.drawText(QRectF(16, y, w - 32, h), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, text)
            y += h

    def _near_split(self, x):
        return self.show_split and abs(x - self.width() * self.split) < 10

    def mousePressEvent(self, e):
        x = e.position().x()
        self._drag = ('split' if self._near_split(x) else 'pan', e.position())

    def mouseMoveEvent(self, e):
        x = e.position().x()
        self.setCursor(Qt.CursorShape.SplitHCursor if self._near_split(x) or (self._drag and self._drag[0] == 'split')
                       else Qt.CursorShape.ArrowCursor)
        if not self._drag:
            return
        kind, start = self._drag
        if kind == 'split':
            self.split = min(max(x / max(1, self.width()), 0.02), 0.98)
        elif self.after is not None:
            if self.zoom is None:
                _, s = self._geom()
                self.zoom = s
            self.offset += e.position() - start
            self._drag = (kind, e.position())
        self.update()

    def mouseReleaseEvent(self, _):
        self._drag = None

    def mouseDoubleClickEvent(self, _):
        self.fit()

    def wheelEvent(self, e):
        if self.after is None:
            return
        r, s = self._geom()
        f = 1.25 if e.angleDelta().y() > 0 else 0.8
        ns = min(max(s * f, 0.05), 8.0)
        pos = e.position()
        # keep the image point under the pointer fixed
        rel = (pos - r.topLeft()) / s
        self.zoom = ns
        new_tl = pos - rel * ns
        W, H = self.width(), self.height()
        self.offset = QPointF(new_tl.x() - (W - self.after.width() * ns) / 2,
                              new_tl.y() - (H - self.after.height() * ns) / 2)
        self.update()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Backslash and not e.isAutoRepeat():
            self._hold_before = True
            self.update()
        else:
            super().keyPressEvent(e)

    def keyReleaseEvent(self, e):
        if e.key() == Qt.Key.Key_Backslash and not e.isAutoRepeat():
            self._hold_before = False
            self.update()
        else:
            super().keyReleaseEvent(e)


class Histogram(QWidget):
    """RGB histogram strip of the displayed image (the design's signature element)."""

    def __init__(self):
        super().__init__()
        self.h = None
        self.setFixedHeight(56)
        self.setAccessibleName('Histogram RGB')

    def set_image(self, rgb):
        if rgb is None:
            self.h = None
        else:
            a = (np.clip(rgb[::2, ::2], 0, 1) * 255).astype(np.uint8)
            self.h = [np.bincount(a[..., c].ravel(), minlength=256).astype(np.float32) for c in range(3)]
            sky = [np.argmax(x[8:]) + 8 for x in self.h]
            self.setToolTip('Đỉnh nền trời (R, G, B): ' + ', '.join(str(int(v)) for v in sky))
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(C['bg.viewer']))
        p.setPen(QPen(QColor(C['line']), 1))
        p.drawLine(0, 0, self.width(), 0)
        if self.h is None:
            return
        W, H = self.width(), self.height() - 6
        top = max(float(np.percentile(np.concatenate([x[2:254] for x in self.h]), 99.5)), 1.0)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        for x, col in zip(self.h, ('#FF6B6B', '#5FD38D', '#6FA8FF')):
            path = QPainterPath(QPointF(0, H + 4))
            for i in range(256):
                path.lineTo(QPointF(i * W / 255, H + 4 - min(x[i] / top, 1.0) * (H - 4)))
            path.lineTo(QPointF(W, H + 4))
            c = QColor(col)
            c.setAlpha(70)
            p.setBrush(c)
            c2 = QColor(col)
            c2.setAlpha(200)
            p.setPen(QPen(c2, 1))
            p.drawPath(path)


class SliderRow(QWidget):
    """Label on top, slider with a tick at the preset default, numeric field on the right.
    Double-click the slider to return to the default."""
    valueChanged = pyqtSignal(str, float)

    def __init__(self, key, label, lo, hi, value, default=None, decimals=2, hint=''):
        super().__init__()
        self.key, self.lo, self.hi = key, lo, hi
        self.default = value if default is None else default
        self.steps = 1000
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(2)
        top = QHBoxLayout()
        self.lab = QLabel(label + ':')
        top.addWidget(self.lab)
        top.addStretch()
        self.box = QDoubleSpinBox()
        self.box.setRange(lo, hi)
        self.box.setDecimals(decimals)
        self.box.setSingleStep((hi - lo) / 100)
        self.box.setFixedWidth(76)
        self.box.setButtonSymbols(QDoubleSpinBox.ButtonSymbols.NoButtons)
        self.box.setAccessibleName(label)
        top.addWidget(self.box)
        v.addLayout(top)
        self.sl = _TickSlider(Qt.Orientation.Horizontal)
        self.sl.setRange(0, self.steps)
        self.sl.setAccessibleName(label)
        self.sl.setToolTip(hint or label)
        v.addWidget(self.sl)
        self.sl.valueChanged.connect(self._from_slider)
        self.box.valueChanged.connect(self._from_box)
        self.sl.reset.connect(lambda: self.set_value(self.default, emit=True))
        self.set_value(value)
        self.set_default(self.default)

    def _to_pos(self, x):
        return int(round((x - self.lo) / (self.hi - self.lo) * self.steps))

    def _from_slider(self, pos):
        x = self.lo + (self.hi - self.lo) * pos / self.steps
        self.box.blockSignals(True)
        self.box.setValue(x)
        self.box.blockSignals(False)
        self.valueChanged.emit(self.key, self.box.value())

    def _from_box(self, x):
        self.sl.blockSignals(True)
        self.sl.setValue(self._to_pos(x))
        self.sl.blockSignals(False)
        self.valueChanged.emit(self.key, x)

    def set_value(self, x, emit=False):
        for w in (self.sl, self.box):
            w.blockSignals(True)
        self.box.setValue(float(x))
        self.sl.setValue(self._to_pos(float(x)))
        for w in (self.sl, self.box):
            w.blockSignals(False)
        if emit:
            self.valueChanged.emit(self.key, self.box.value())

    def set_default(self, d):
        self.default = d
        self.sl.tick = self._to_pos(d) / self.steps
        self.sl.update()

    def value(self):
        return self.box.value()


class _TickSlider(QSlider):
    reset = pyqtSignal()

    def __init__(self, o):
        super().__init__(o)
        self.tick = None
        self.setMinimumHeight(20)

    def paintEvent(self, e):
        super().paintEvent(e)
        if self.tick is None:
            return
        p = QPainter(self)
        p.setPen(QPen(QColor(C['label2']), 1))
        x = 6 + self.tick * (self.width() - 12)
        p.drawLine(QPointF(x, self.height() - 4), QPointF(x, self.height()))

    def mouseDoubleClickEvent(self, e):
        self.reset.emit()


STATE_STYLE = {  # icon, colour, accessible word
    'todo': ('○', 'label3', 'chưa chạy'), 'running': ('◐', 'accent', 'đang chạy'), 'done': ('✓', 'ok', 'xong'),
    'stale': ('●', 'warn', 'cần chạy lại'), 'failed': ('✕', 'err', 'lỗi'), 'off': ('–', 'label3', ''),
}


class StepRail(QWidget):
    """Numbered step list with a status icon + word per step (never colour alone)."""
    selected = pyqtSignal(int)

    def __init__(self, names):
        super().__init__()
        self.setObjectName('stepRail')
        self.names = names
        self.states = ['todo'] * len(names)
        self.notes = [''] * len(names)
        self.current = 0
        self.compact = False
        self.setMinimumWidth(56)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName('Các bước')

    def sizeHint(self):
        return QSize(56 if self.compact else 208, 400)

    def set_state(self, i, state, note=''):
        self.states[i] = state
        self.notes[i] = note
        self.update()

    def select(self, i):
        self.current = i
        self.update()
        self.selected.emit(i)

    def _row(self, i):
        return QRectF(8, 12 + i * 52, self.width() - 16, 46)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor(C['bg.window']))
        compact = self.width() < 120
        for i, name in enumerate(self.names):
            r = self._row(i)
            if i == self.current:
                p.setBrush(QColor(C['bg.hover']))
                p.setPen(Qt.PenStyle.NoPen)
                p.drawRoundedRect(r, 8, 8)
            icon, col, word = STATE_STYLE[self.states[i]]
            p.setFont(font(15))
            p.setPen(QColor(C[col]))
            p.drawText(QRectF(r.x() + 6, r.y(), 24, r.height()), Qt.AlignmentFlag.AlignCenter, icon)
            if compact:
                continue
            p.setFont(font(13, 600 if i == self.current else 400))
            p.setPen(QColor(C['label']))
            p.drawText(QRectF(r.x() + 36, r.y() + 5, r.width() - 40, 20), Qt.AlignmentFlag.AlignLeft,
                       f'{i + 1}  {name}')
            p.setFont(font(11))
            p.setPen(QColor(C[col] if self.states[i] in ('failed', 'stale') else C['label3']))
            p.drawText(QRectF(r.x() + 36 + 14, r.y() + 25, r.width() - 54, 16), Qt.AlignmentFlag.AlignLeft,
                       self.notes[i] or word)

    def mousePressEvent(self, e):
        for i in range(len(self.names)):
            if self._row(i).contains(e.position()):
                self.select(i)
                return

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Down:
            self.select(min(self.current + 1, len(self.names) - 1))
        elif e.key() == Qt.Key.Key_Up:
            self.select(max(self.current - 1, 0))
        else:
            super().keyPressEvent(e)


class HueBands(QWidget):
    """Lightroom-style colour targets for the nebula-colour mixer: 8 round swatches, one selected.
    Selection is shown by a ring and by the band name below, never by colour alone; an edited band gets a dot."""
    bandChanged = pyqtSignal(str)
    BANDS = [('red', 'Đỏ', '#E5534B'), ('orange', 'Cam', '#E8893A'), ('yellow', 'Vàng', '#E3C64A'),
             ('green', 'Lục', '#5FBF6A'), ('teal', 'Lam ngọc', '#45C1C1'), ('blue', 'Lam', '#5A8CF0'),
             ('purple', 'Tím', '#9A6BEA'), ('magenta', 'Hồng tím', '#E05BC6')]

    def __init__(self):
        super().__init__()
        self.current = 'red'
        self.edited = set()
        self.setMinimumHeight(30)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self.setAccessibleName('Dải màu')
        self._update_tip()

    def _cells(self):
        n = len(self.BANDS)
        w = min(36.0, self.width() / n)
        return [QRectF(i * w, 0, w, self.height()) for i in range(n)]

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        for (key, name, col), r in zip(self.BANDS, self._cells()):
            c = r.center()
            rad = 9.0
            if key == self.current:
                p.setPen(QPen(QColor(C['label']), 2))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawEllipse(c, rad + 4, rad + 4)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(col))
            p.drawEllipse(c, rad, rad)
            if key in self.edited:
                p.setBrush(QColor(C['label']))
                p.drawEllipse(QPointF(c.x() + rad * 0.75, c.y() - rad * 0.75), 2.5, 2.5)

    def mousePressEvent(self, e):
        for (key, *_), r in zip(self.BANDS, self._cells()):
            if r.contains(e.position()):
                self.select(key)

    def mouseMoveEvent(self, e):
        for (key, name, _), r in zip(self.BANDS, self._cells()):
            if r.contains(e.position()):
                self.setToolTip(name)

    def keyPressEvent(self, e):
        keys = [b[0] for b in self.BANDS]
        i = keys.index(self.current)
        if e.key() in (Qt.Key.Key_Right, Qt.Key.Key_Down):
            self.select(keys[(i + 1) % len(keys)])
        elif e.key() in (Qt.Key.Key_Left, Qt.Key.Key_Up):
            self.select(keys[(i - 1) % len(keys)])
        else:
            super().keyPressEvent(e)

    def select(self, key):
        if key != self.current:
            self.current = key
            self._update_tip()
            self.update()
            self.bandChanged.emit(key)

    def name(self, key=None):
        return {k: n for k, n, _ in self.BANDS}[key or self.current]

    def set_edited(self, keys):
        self.edited = set(keys)
        self.update()

    def _update_tip(self):
        self.setAccessibleDescription(f'Đang chọn: {self.name()}. Mũi tên trái/phải để đổi.')
