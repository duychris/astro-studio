"""Reusable widgets: before/after image viewer, RGB histogram strip, labelled slider, step rail."""
import sys
import time

import cv2
import numpy as np
from PyQt6.QtCore import QEvent, QObject, QPointF, QRectF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QConicalGradient, QFont, QImage, QLinearGradient, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (QAbstractSpinBox, QCheckBox, QComboBox, QDoubleSpinBox, QHBoxLayout, QLabel, QPushButton, QSizePolicy,
                             QSlider, QVBoxLayout, QWidget)

from . import motion, screen
from .i18n import LANG, tr
from .theme import C, font


def to_qimage(rgb):
    """float RGB [0,1] (H x W x 3) -> QImage (copied)."""
    a = np.ascontiguousarray((np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8))
    h, w = a.shape[:2]
    return QImage(a.data, w, h, 3 * w, QImage.Format.Format_RGB888).copy()


def _clip_overlay(img):
    """8-bit preview copy: any channel >= 254 painted red, all channels <= 1 painted blue."""
    rgb = img.convertToFormat(QImage.Format.Format_RGB888)
    h, w, stride = rgb.height(), rgb.width(), rgb.bytesPerLine()
    ptr = rgb.constBits()
    ptr.setsize(rgb.sizeInBytes())
    a = np.frombuffer(ptr, np.uint8).reshape(h, stride)[:, :w * 3].reshape(h, w, 3).copy()
    hi = (a >= 254).any(axis=2)
    lo = (a <= 1).all(axis=2)
    a[lo] = (32, 104, 255)
    a[hi] = (255, 36, 36)
    a = np.ascontiguousarray(a)
    return QImage(a.data, w, h, 3 * w, QImage.Format.Format_RGB888).copy()


def _blotch_view(img):
    """Soi loang: the stars smoothed away, light and dark pulled far apart, and every colour that differs from the usual colour of
    this picture made strong. An even sky comes out grey; a patch, a step between two frames or a cast in a corner stands out."""
    rgb = img.convertToFormat(QImage.Format.Format_RGB888)
    h, w, stride = rgb.height(), rgb.width(), rgb.bytesPerLine()
    ptr = rgb.constBits()
    ptr.setsize(rgb.sizeInBytes())
    a = np.frombuffer(ptr, np.uint8).reshape(h, stride)[:, :w * 3].reshape(h, w, 3)
    k = max(1, round(max(h, w) / 700))
    a = cv2.resize(a.astype(np.float32), (max(1, w // k), max(1, h // k)), interpolation=cv2.INTER_AREA) / 255
    on = (a.max(2) > .004).astype(np.float32)                              # not the empty corners
    s = max(1.5, max(a.shape[:2]) / 200)
    part = np.maximum(cv2.GaussianBlur(on, (0, 0), s), 1e-3)
    soft = cv2.GaussianBlur(cv2.medianBlur(a, 5) * on[..., None], (0, 0), s) / part[..., None]
    lum, m = soft.mean(2), on > 0
    if m.sum() < 50:
        return img
    lo, mid, hi = np.percentile(lum[m], (5, 50, 95))
    tint = (soft - lum[..., None]) / np.maximum(lum, .03)[..., None]
    tint -= np.median(tint[m], 0)
    gain = np.clip(.3 / max(float(np.percentile(np.abs(tint[m]).max(1), 95)), 1e-3), .3, 6)         # a colourful picture needs less
    y = .45 + .3 * np.clip((lum - mid) / max(hi - lo, .02), -1, 1)
    out = np.clip(y[..., None] + gain * tint, 0, 1) * on[..., None]
    return to_qimage(cv2.resize(out, (w, h), interpolation=cv2.INTER_LINEAR))


class ImageViewer(QWidget):
    """Shows 'after' with an optional 'before' on the left of a draggable vertical split.
    Wheel = zoom about the pointer, drag = pan, double-click = fit. Hold '\\' to see 'before' alone."""
    hovered = pyqtSignal(object)          # (x, y, r, g, b) on the 8-bit displayed image, or None
    crop_changed = pyqtSignal()
    crop_done = pyqtSignal(bool)          # Enter: True, Esc: False
    dust_changed = pyqtSignal()
    dust_radius_changed = pyqtSignal(float)
    dust_done = pyqtSignal(bool)          # Enter: True, Esc: False
    clip_toggled = pyqtSignal()
    tapped = pyqtSignal(float, float)     # set_tap(): a press on the picture, 0..1 of its width and height
    land_changed = pyqtSignal()           # a stroke of the land brush ended, or was taken back
    brush_changed = pyqtSignal(int)
    turned = pyqtSignal(str, object)      # 'look', 'roll': (where the drag began, where it is, went sideways) as fractions; 'end'
    picked = pyqtSignal(object)           # (x, y) as fractions of the picture, None: Esc
    clicked = pyqtSignal(float, float)    # a place of the panorama, as fractions, touched without dragging it
    moved = pyqtSignal()                  # another part of the picture is on screen, or in another size
    line_changed = pyqtSignal()
    line_done = pyqtSignal(bool)          # Enter: True, Esc: False

    def __init__(self):
        super().__init__()
        self.after = self.before = None
        self.draft = False
        self.split = 0.5          # fraction of the view width
        self.show_split = False
        self.show_clip = self.show_blotch = False
        self._clip_img = self._blotch_img = None
        self.zoom = None          # None = fit
        self.offset = QPointF(0, 0)
        self._drag = None
        self._hold_before = False
        self._last_pos = None
        self.unit = None
        self.empty_text = tr('Chưa có ảnh')
        self.crop = None          # QRectF as fractions of the picture while the frame is being dragged
        self.crop_ratio = None    # width / height in pixels, None = free
        self.dust = None          # [[x, y, r], ...] as fractions of (W, H, min(W, H)) while placing dust circles
        self.dust_r = 0.025       # brush radius as fraction of min(W, H)
        self.land = None          # QImage the size of the painted mask while the land brush is on: opaque = land
        self.land_steps = []      # what it was before each stroke
        self.tap = False          # a press asks for the whole thing there, see set_tap()
        self.land_lock = False    # the paint is shown, the brush is away: a drag moves the picture
        self._search = QTimer(self)                   # runs while something here moves: the app looks for something, opens or draws a picture
        self._search.setInterval(motion.FRAME)
        self._search.timeout.connect(self.update)
        self.searching = False
        self.brush, self.erase = 90, False            # brush width on screen, so zooming in makes it finer
        self.turn = False         # a drag turns the panorama instead of moving its picture
        self.pick = False         # the next click names a point of the picture
        self.ink = None           # colour of the brush, None: the accent colour
        self.veil = None          # how much of the picture the paint hides, None: as the colour needs
        self.line = None          # [[x, y], ...] as fractions while the points of the horizon are being set
        self.spot = None          # (x, y) as fractions: the place that was clicked
        self.detail = None        # (QImage, QRectF as fractions): a sharper piece laid over the picture
        self.busy = ''            # said in the corner of the picture
        self._press = self._was = None
        self._screen = self._to_screen = None       # the screen the window is on, and sRGB -> its colours
        self._shown = {}          # pictures translated for it, by cacheKey: only for painting
        self.brand = None         # (QPixmap, name, slogan): start screen, until a project is open
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMinimumSize(320, 240)
        self.setAccessibleName(tr('Ảnh xem trước'))

    def set_images(self, after=None, before=None, keep_view=True, unit=None, draft=False):
        """unit: size of this picture / size of the real one; None when it is not known (no % is shown then)
        draft: a smaller copy that stands in for the picture while a slider moves"""
        if keep_view and self.zoom is not None and self.after is not None and after is not None:
            self.zoom *= self.after.width() / after.width()       # same part, same size, when the full render comes in
        self.unit, self.draft = unit, draft
        self.detail = None
        self.after = after
        self.before = before
        if after is None:
            self._shown = {}
        self._clip_img = self._blotch_img = None
        self.show_split = before is not None and self.show_split
        if not keep_view:
            self.zoom = None
            self.offset = QPointF(0, 0)
        if after is None:
            self._last_pos = None
            self.hovered.emit(None)
        elif self._last_pos is not None and self.underMouse():
            self.hovered.emit(self._pixel_at(self._last_pos))
        self.update()

    def set_split(self, on):
        self.show_split = bool(on) and self.before is not None
        self.update()

    def set_clip(self, on):
        on = bool(on)
        if self.show_clip != on:
            self.show_clip = on
            self._clip_img = None
            self.update()

    def set_blotch(self, on):
        if self.show_blotch != bool(on):
            self.show_blotch = bool(on)
            self._blotch_img = None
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

    def set_detail(self, img, rect):
        self.detail = (img, QRectF(rect)) if img is not None else None
        self.update()

    def set_busy(self, text):
        if self.busy != text:
            self.busy = text
            self.update()

    def set_searching(self, on):
        """a light passes over the picture while the app looks for something in it"""
        self.searching = bool(on)
        self.update()

    def set_land_lock(self, on):
        self.land_lock = bool(on)
        if self.land is not None:
            self.setCursor(self._land_cursor())
            self.update()

    def look_closer(self, zoom):
        """that size, about the middle of the window"""
        if self.after is not None:
            _, s = self._geom()
            self.zoom, self.offset = zoom, self.offset * (zoom / s)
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

    def changeEvent(self, e):
        if e.type() == QEvent.Type.ActivationChange:         # another profile may have been chosen in Windows meanwhile
            self._screen = None
        super().changeEvent(e)

    def _look_up_screen(self):
        if self._screen is not self.screen():
            self._screen = self.screen()
            t = screen.transform(screen.profile_of(self))
            if t is not self._to_screen:
                self._to_screen, self._shown = t, {}

    def on_screen(self, img):
        """the picture as this screen has to be given it, so that it looks as in Photos or Lightroom"""
        if self._to_screen is None:
            return img
        k = img.cacheKey()
        out = self._shown.pop(k, None)
        self._shown[k] = out if out is not None else screen.translated(img, self._to_screen)       # last used goes last
        while len(self._shown) > 3:                          # after, before and the detail
            del self._shown[next(iter(self._shown))]
        return self._shown[k]

    def _keep_moving(self):
        on = (self.searching or bool(self.busy) if self.after is not None else motion.at_work(self.empty_text) and not self.brand) and not motion.still()
        if on != self._search.isActive():
            self._search.start() if on else self._search.stop()

    def hideEvent(self, e):
        super().hideEvent(e)
        self._search.stop()                          # the next painting starts it again

    def paintEvent(self, _):
        self._look_up_screen()
        self._keep_moving()
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(C['bg.viewer']))
        if self.after is None and self.brand:
            return self._paint_brand(p)
        if self.after is None:
            p.setPen(QColor(C['label3']))
            p.setFont(font(13))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self.empty_text)
            if motion.at_work(self.empty_text):
                h = p.fontMetrics().boundingRect(self.rect(), Qt.AlignmentFlag.AlignCenter, self.empty_text).height()
                motion.ring(p, QRectF(self.width() / 2 - 13, (self.height() - h) / 2 - 42, 26, 26), motion.turned(), 2.5)
            return
        r, s = self._geom()
        if self._was != (r, self.width(), self.height()):
            self._was = r, self.width(), self.height()
            self.moved.emit()
        smooth = s < 1.0 or self.draft or self.turn and s * (self.unit or 1) < 1.5       # the pixels of a draft are not those of the picture
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, smooth)
        if self._hold_before and self.before is not None:
            src = self.before
        elif self.show_clip:
            if self._clip_img is None:
                self._clip_img = _clip_overlay(self.after)
            src = self._clip_img
        elif self.show_blotch:
            if self._blotch_img is None:
                self._blotch_img = _blotch_view(self.after)
            src = self._blotch_img
        else:
            src = self.after
        p.drawImage(r, self.on_screen(src))
        if self.detail and src is self.after:
            img, q = self.detail
            p.drawImage(QRectF(r.x() + q.x() * r.width(), r.y() + q.y() * r.height(), q.width() * r.width(), q.height() * r.height()), self.on_screen(img))
        if self.show_split and not self._hold_before and self.before is not None:
            x = self.width() * self.split
            clip = QRectF(0, 0, x, self.height())
            p.save()
            p.setClipRect(clip)
            p.drawImage(r, self.on_screen(self.before))
            p.restore()
            p.setPen(QPen(QColor(C['label']), 1))
            p.drawLine(QPointF(x, 0), QPointF(x, self.height()))
            # grip with labels
            p.setBrush(QColor(C['bg.panel']))
            p.drawRoundedRect(QRectF(x - 10, self.height() / 2 - 16, 20, 32), 4, 4)
            p.setFont(font(11))
            p.setPen(QColor(C['label2']))
            p.drawText(QRectF(x - 80, 8, 72, 20), Qt.AlignmentFlag.AlignRight, tr('Trước'))
            p.drawText(QRectF(x + 8, 8, 72, 20), Qt.AlignmentFlag.AlignLeft, tr('Sau'))
        if self.crop is not None:
            self._paint_crop(p, r)
        if self.dust is not None:
            self._paint_dust(p, r)
        if self.land is not None:
            self._paint_land(p, r)
        if self.searching:
            motion.sweep(p, r)
        if self.line is not None:
            self._paint_line(p, r)
        if self.spot is not None:
            self._paint_spot(p, QPointF(r.x() + self.spot[0] * r.width(), r.y() + self.spot[1] * r.height()))
        if self.unit or self.busy:
            p.setFont(font(11))
            p.setPen(QColor(C['label2']))
            size = f'{s * self.unit * 100:.0f}%' if self.unit else ''
            x = 8 + (p.fontMetrics().horizontalAdvance(size) + 10 if size else 0)
            p.drawText(QRectF(8, self.height() - 22, 400, 18), Qt.AlignmentFlag.AlignLeft, size)
            if self.busy:
                motion.ring(p, QRectF(x, self.height() - 21, 13, 13), motion.turned())
                p.drawText(QRectF(x + 19, self.height() - 22, 400, 18), Qt.AlignmentFlag.AlignLeft, self.busy)

    # ---------- crop frame
    HANDLES = ('lt', 't', 'rt', 'r', 'rb', 'b', 'lb', 'l')
    CROP_MIN = 0.05

    def begin_crop(self, rect, ratio=None):
        self.crop, self.crop_ratio = QRectF(rect), ratio
        self.fit()
        self.setFocus()

    def end_crop(self):
        self.crop = self._drag = None
        self.update()

    def set_crop(self, rect):
        self.crop = QRectF(rect)
        self.crop_changed.emit()
        self.update()

    def set_crop_ratio(self, ratio):
        """the largest frame of that shape inside the present one, about its middle"""
        self.crop_ratio = ratio
        if ratio and self.crop is not None and self.after is not None:
            k = ratio * self.after.height() / self.after.width()         # the same shape in fractions
            c, w, h = self.crop.center(), self.crop.width(), self.crop.height()
            w, h = (w, w / k) if w / h < k else (h * k, h)
            self.set_crop(QRectF(c.x() - w / 2, c.y() - h / 2, w, h))

    def _crop_px(self, r=None):
        r = r or self._geom()[0]
        c = self.crop
        return QRectF(r.x() + c.x() * r.width(), r.y() + c.y() * r.height(), c.width() * r.width(), c.height() * r.height())

    def _handle_at(self, pos):
        c = self._crop_px()
        near = min(12.0, c.width() / 3, c.height() / 3)
        x = 'l' if abs(pos.x() - c.left()) <= near else 'r' if abs(pos.x() - c.right()) <= near else ''
        y = 't' if abs(pos.y() - c.top()) <= near else 'b' if abs(pos.y() - c.bottom()) <= near else ''
        inside = c.adjusted(-near, -near, near, near).contains(pos)
        return (x + y or 'move') if inside else None

    def _drag_crop(self, kind, start, d):
        """start: the frame when the drag began, d: how far the pointer has gone, both as fractions"""
        l, t, r, b = start.left(), start.top(), start.right(), start.bottom()
        if kind == 'move':
            x = min(max(l + d.x(), 0.0), 1.0 - start.width())
            y = min(max(t + d.y(), 0.0), 1.0 - start.height())
            return self.set_crop(QRectF(x, y, start.width(), start.height()))
        m = self.CROP_MIN
        if 'l' in kind:
            l = min(max(l + d.x(), 0.0), r - m)
        if 'r' in kind:
            r = max(min(r + d.x(), 1.0), l + m)
        if 't' in kind:
            t = min(max(t + d.y(), 0.0), b - m)
        if 'b' in kind:
            b = max(min(b + d.y(), 1.0), t + m)
        if self.crop_ratio:
            k = self.crop_ratio * self.after.height() / self.after.width()
            across, down = kind in ('l', 'r'), kind in ('t', 'b')
            cx, cy = start.center().x(), start.center().y()
            # room from the side that stands still; a side alone grows evenly about its middle
            room_w = 2 * min(cx, 1 - cx) if down else r if 'l' in kind else 1 - l
            room_h = 2 * min(cy, 1 - cy) if across else b if 't' in kind else 1 - t
            w = r - l if across else (b - t) * k if down else max(r - l, (b - t) * k)
            w = min(max(w, m, m * k), room_w, room_h * k)
            h = w / k
            l, r = (cx - w / 2, cx + w / 2) if down else (r - w, r) if 'l' in kind else (l, l + w)
            t, b = (cy - h / 2, cy + h / 2) if across else (b - h, b) if 't' in kind else (t, t + h)
        self.set_crop(QRectF(l, t, r - l, b - t))

    def _paint_crop(self, p, r):
        c = self._crop_px(r)
        shade = QPainterPath()
        shade.addRect(r)
        hole = QPainterPath()
        hole.addRect(c)
        p.fillPath(shade.subtracted(hole), QColor(0, 0, 0, 160))
        p.setPen(QPen(QColor(255, 255, 255, 90), 1))
        for i in (1, 2):
            p.drawLine(QPointF(c.x() + c.width() * i / 3, c.top()), QPointF(c.x() + c.width() * i / 3, c.bottom()))
            p.drawLine(QPointF(c.left(), c.y() + c.height() * i / 3), QPointF(c.right(), c.y() + c.height() * i / 3))
        p.setPen(QPen(QColor(C['label']), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(c)
        p.setPen(QPen(QColor(C['bg.viewer']), 1))
        p.setBrush(QColor(C['label']))
        for h in self.HANDLES:
            x = c.left() if 'l' in h else c.right() if 'r' in h else c.center().x()
            y = c.top() if 't' in h else c.bottom() if 'b' in h else c.center().y()
            p.drawRect(QRectF(x - 5, y - 5, 10, 10))

    # ---------- dust spots
    DUST_MIN, DUST_MAX = 0.005, 0.15

    def begin_dust(self, spots, radius=0.025):
        self.dust = [list(s) for s in spots]
        self.dust_r = min(max(float(radius), self.DUST_MIN), self.DUST_MAX)
        self.setFocus()
        self.update()

    def end_dust(self):
        self.dust = self._drag = None
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.update()

    def set_dust_radius(self, radius):
        r = min(max(float(radius), self.DUST_MIN), self.DUST_MAX)
        if abs(r - self.dust_r) > 1e-6:
            self.dust_r = r
            self.update()

    def clear_dust(self):
        if self.dust is not None and self.dust:
            self.dust = []
            self.dust_changed.emit()
            self.update()

    def _dust_hit(self, pos, r=None):
        if self.dust is None or self.after is None or pos is None:
            return None
        r = r or self._geom()[0]
        short = min(r.width(), r.height())
        for i in range(len(self.dust) - 1, -1, -1):
            sx, sy, sr = self.dust[i]
            cx, cy = r.left() + sx * r.width(), r.top() + sy * r.height()
            if ((pos.x() - cx) ** 2 + (pos.y() - cy) ** 2) ** 0.5 <= max(sr * short, 6.0):
                return i
        return None

    def _paint_dust(self, p, r):
        short = min(r.width(), r.height())
        hit = self._dust_hit(self._last_pos, r) if self._last_pos is not None else None
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(Qt.BrushStyle.NoBrush)
        for i, (sx, sy, sr) in enumerate(self.dust):
            c = QPointF(r.left() + sx * r.width(), r.top() + sy * r.height())
            rad = max(sr * short, 3.0)
            p.setPen(QPen(QColor(0, 0, 0, 170), 2.5))
            p.drawEllipse(c, rad, rad)
            p.setPen(QPen(QColor(C['err'] if i == hit else C['accent']), 1.3))
            p.drawEllipse(c, rad, rad)
        if self._last_pos is not None and hit is None and r.contains(self._last_pos):
            rad = max(self.dust_r * short, 3.0)
            p.setPen(QPen(QColor(0, 0, 0, 140), 2.0))
            p.drawEllipse(self._last_pos, rad, rad)
            p.setPen(QPen(QColor(C['label']), 1.0, Qt.PenStyle.DashLine))
            p.drawEllipse(self._last_pos, rad, rad)
        p.restore()

    # ---------- points along the horizon
    def begin_line(self):
        self.line = []
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setFocus()
        self.update()

    def end_line(self):
        self.line = self._drag = None
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.update()

    def _line_px(self, r):
        return [QPointF(r.x() + x * r.width(), r.y() + y * r.height()) for x, y in self.line]

    def _line_click(self, pos):
        """a point more, or the one under the pointer less"""
        r, _ = self._geom()
        near = [i for i, q in enumerate(self._line_px(r)) if (q - pos).manhattanLength() < 14]
        if near:
            self.line.pop(near[-1])
        elif r.contains(pos):
            self.line.append([(pos.x() - r.x()) / r.width(), (pos.y() - r.y()) / r.height()])
        else:
            return
        self.line_changed.emit()
        self.update()

    def _paint_line(self, p, r):
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        at = sorted(self._line_px(r), key=lambda q: q.x())
        for colour, width in ((QColor(0, 0, 0, 170), 3.), (QColor(C['accent']), 1.3)):
            p.setPen(QPen(colour, width))
            p.setBrush(Qt.BrushStyle.NoBrush)
            for a, b in zip(at, at[1:]):
                p.drawLine(a, b)
            for q in at:
                p.drawEllipse(q, 6, 6)

    def _paint_spot(self, p, q):
        """a ring with four marks, open in the middle so the place itself stays in sight"""
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(Qt.BrushStyle.NoBrush)
        for colour, width in ((QColor(0, 0, 0, 170), 3.5), (QColor(C['label']), 1.5)):
            p.setPen(QPen(colour, width))
            p.drawEllipse(q, 11, 11)
            for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                p.drawLine(QPointF(q.x() + 11 * x, q.y() + 11 * y), QPointF(q.x() + 17 * x, q.y() + 17 * y))

    # ---------- turning a panorama by hand
    def set_turn(self, on):
        if self.turn != bool(on):
            self.turn = bool(on)
            self.setCursor(Qt.CursorShape.OpenHandCursor if on else Qt.CursorShape.ArrowCursor)

    def _larger(self):
        """zoomed in: part of the picture is out of sight, so a drag moves it"""
        r, _ = self._geom()
        return r.width() > self.width() + 1 or r.height() > self.height() + 1

    def _turn_kind(self, e):
        if e.button() == Qt.MouseButton.RightButton or e.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            return 'roll'
        return 'look' if e.button() == Qt.MouseButton.LeftButton and not self._larger() else None

    def _turning(self, pos):
        """the first few pixels decide whether the drag goes sideways or up"""
        kind, start, side = self._drag
        d = pos - start
        if side is None:
            if max(abs(d.x()), abs(d.y())) < 6:
                return
            side = abs(d.x()) >= abs(d.y())
            self._drag = (kind, start, side)
        r, _ = self._geom()
        at = [((q.x() - r.left()) / r.width(), (q.y() - r.top()) / r.height()) for q in (start, pos)]
        self.turned.emit(kind, (*at, side))

    # ---------- a point of the picture
    def set_pick(self, on):
        self.pick = bool(on) and self.after is not None
        self.setCursor(Qt.CursorShape.CrossCursor if self.pick else Qt.CursorShape.ArrowCursor)
        if self.pick:
            self.setFocus()

    # ---------- land brush: left button paints, right or middle button moves the picture
    LAND_MAX, LAND_UNDO = 1600, 12

    def set_tap(self, on):
        """a press on the picture asks for the whole thing at that place (tapped) instead of painting a dab"""
        self.tap = bool(on)
        if self.land is not None:
            self.setCursor(self._land_cursor())
            self.update()

    def _land_cursor(self):
        return Qt.CursorShape.ArrowCursor if self.land_lock else Qt.CursorShape.CrossCursor if self.tap else Qt.CursorShape.BlankCursor

    def land_fill(self, mask):
        """mask: uint8 the size of the land: painted with the brush in hand, or wiped with the eraser, as one step"""
        self._land_step()
        a = np.ascontiguousarray(mask)
        paint = QImage(self.land.size(), QImage.Format.Format_ARGB32_Premultiplied)
        paint.fill(QColor(self.ink or C['accent']))
        paint.setAlphaChannel(QImage(a.data, a.shape[1], a.shape[0], a.shape[1], QImage.Format.Format_Grayscale8))
        p = QPainter(self.land)
        if self.erase:
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationOut)
        p.drawImage(0, 0, paint)
        p.end()
        self.land_changed.emit()
        self.update()

    def land_size(self):
        k = min(1., self.LAND_MAX / max(self.after.width(), self.after.height()))
        return max(1, round(self.after.width() * k)), max(1, round(self.after.height() * k))

    def _land_paint(self, mask):
        a = np.ascontiguousarray(mask)
        paint = QImage(self.land.size(), QImage.Format.Format_ARGB32_Premultiplied)
        paint.fill(QColor(self.ink or C['accent']))
        paint.setAlphaChannel(QImage(a.data, a.shape[1], a.shape[0], a.shape[1], QImage.Format.Format_Grayscale8))
        return paint.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)

    def begin_land(self, mask=None, ink=None, veil=None):
        """mask: what is painted already, uint8; or a QImage of what this gave, in several colours. ink: colour of the brush.
        veil: how much of the picture the paint hides, 0-1"""
        w, h = self.land_size()
        self.land, self.land_steps = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied), []
        self.land.fill(Qt.GlobalColor.transparent)
        self.ink, self.veil = ink, veil
        if isinstance(mask, QImage):
            self.land = mask.scaled(w, h).convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
        elif mask is not None:
            a = np.ascontiguousarray(mask)
            paint = QImage(self.land)
            paint.fill(QColor(ink or C['accent']))
            paint.setAlphaChannel(QImage(a.data, a.shape[1], a.shape[0], a.shape[1], QImage.Format.Format_Grayscale8).scaled(w, h))
            self.land = paint.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
        self.setCursor(self._land_cursor())
        self.update()

    def end_land(self):
        self.land = self._drag = self.ink = None
        self.land_steps, self.tap, self.land_lock = [], False, False
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.update()

    def land_mask(self):
        """uint8, 255 = land"""
        a = self.land.convertToFormat(QImage.Format.Format_Alpha8)
        return np.frombuffer(a.constBits().asarray(a.bytesPerLine() * a.height()), np.uint8).reshape(a.height(), -1)[:, :a.width()].copy()

    def _land_step(self):
        self.land_steps = self.land_steps[1 - self.LAND_UNDO:] + [self.land.copy()]

    def land_undo(self):
        if self.land is not None and self.land_steps:
            self.land = self.land_steps.pop()
            self.land_changed.emit()
            self.update()

    def land_clear(self):
        if self.land is not None:
            self._land_step()
            self.land.fill(Qt.GlobalColor.transparent)
            self.land_changed.emit()
            self.update()

    def land_set(self, mask):
        """what is painted from now on, as one step the user can take back. mask: uint8 the size of land_mask()"""
        self._land_step()
        self.land = self._land_paint(mask)
        self.land_changed.emit()
        self.update()

    def land_show(self, mask):
        """what the last stroke came to: it belongs to that step, and nobody is told"""
        self.land = self._land_paint(mask)
        self.update()

    def set_brush(self, px):
        self.brush = int(min(max(px, 8), 300))
        self.update()

    def _stroke(self, a, b):
        r, _ = self._geom()
        k = self.land.width() / r.width()
        p = QPainter(self.land)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.erase:
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
        p.setPen(QPen(QColor(self.ink or C['accent']), max(1., self.brush * k), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        a, b = (a - r.topLeft()) * k, (b - r.topLeft()) * k
        p.drawLine(a, b) if a != b else p.drawPoint(a)
        p.end()
        self.update()

    def _paint_land(self, p, r):
        p.setOpacity(self.veil or (.35 if self.ink and self.ink != QColor(C['accent']) else .5))             # red and blue hide more of a dark photo than the accent colour does
        p.drawImage(r, self.land)
        p.setOpacity(1)
        if self._last_pos is not None and self.underMouse() and not self.tap and not self.land_lock and not (self._drag and self._drag[0] == 'pan'):
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setBrush(Qt.BrushStyle.NoBrush)
            for colour, width in ((QColor(0, 0, 0, 200), 3), (QColor(C['label']), 1)):       # seen on dark and on bright parts
                p.setPen(QPen(colour, width, Qt.PenStyle.DashLine if self.erase and width == 1 else Qt.PenStyle.SolidLine))
                p.drawEllipse(self._last_pos, self.brush / 2, self.brush / 2)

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

    def _pixel_at(self, pos):
        if self.after is None or pos is None:
            return None
        r, _ = self._geom()
        if not r.contains(pos):
            return None
        src = self.before if (self._hold_before and self.before is not None) else self.after
        if self.show_split and not self._hold_before and self.before is not None and pos.x() < self.width() * self.split:
            src = self.before
        ix = int((pos.x() - r.left()) / max(r.width(), 1e-6) * src.width())
        iy = int((pos.y() - r.top()) / max(r.height(), 1e-6) * src.height())
        if not (0 <= ix < src.width() and 0 <= iy < src.height()):
            return None
        c = src.pixelColor(ix, iy)
        return ix, iy, c.red(), c.green(), c.blue()

    def mousePressEvent(self, e):
        x = e.position().x()
        self._press = e.position() if self.turn and self.after is not None and e.button() == Qt.MouseButton.LeftButton else None
        if self.line is not None:
            self._drag = ('line' if e.button() == Qt.MouseButton.LeftButton else 'pan', e.position())
            return
        if self.land is not None:
            if e.button() == Qt.MouseButton.LeftButton and self.tap and not self.land_lock:
                self._drag = ('tap', e.position())
            elif e.button() == Qt.MouseButton.LeftButton and not self.land_lock:
                self._land_step()
                self._drag = ('land', e.position())
                self._stroke(e.position(), e.position())
            else:
                self._drag = ('pan', e.position())
                self.setCursor(Qt.CursorShape.ClosedHandCursor)
            return
        if self.crop is not None and self.after is not None:
            h = self._handle_at(e.position())
            if h:
                self._drag = ('crop', e.position(), h, QRectF(self.crop))
                return
        if self.dust is not None and self.after is not None and e.button() == Qt.MouseButton.LeftButton:
            self._drag = ('dust', e.position(), e.position())
            return
        if self.pick and e.button() == Qt.MouseButton.LeftButton:
            self._drag = ('pick', e.position())
            return
        if self.turn and self.after is not None and (kind := self._turn_kind(e)):
            self._drag = (kind, e.position(), None)
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            return
        self._drag = ('split' if self._near_split(x) else 'pan', e.position())

    def mouseMoveEvent(self, e):
        pos = e.position()
        self._last_pos = pos
        x = pos.x()
        if self.land is not None:
            if self._drag and self._drag[0] == 'land':
                self._stroke(self._drag[1], pos)
                self._drag = ('land', pos)
                return
            if self._drag and self._drag[0] == 'tap':
                if (pos - self._drag[1]).manhattanLength() <= 5:
                    return
                self._drag = ('pan', self._drag[1])          # moving the picture to find the thing
            self.update()
        elif self.line is not None:
            if self._drag and self._drag[0] == 'line':
                if (pos - self._drag[1]).manhattanLength() <= 5:
                    return
                self._drag = ('pan', self._drag[1])          # moving the picture to find the horizon
        elif self.crop is not None and self.after is not None:
            if self._drag and self._drag[0] == 'crop':
                _, start, kind, rect = self._drag
                r, _ = self._geom()
                self._drag_crop(kind, rect, QPointF((pos.x() - start.x()) / r.width(), (pos.y() - start.y()) / r.height()))
                return
            h = self._handle_at(pos) if not self._drag else None
            S = Qt.CursorShape
            self.setCursor({'move': S.SizeAllCursor, 'l': S.SizeHorCursor, 'r': S.SizeHorCursor, 't': S.SizeVerCursor, 'b': S.SizeVerCursor,
                            'lt': S.SizeFDiagCursor, 'rb': S.SizeFDiagCursor, 'rt': S.SizeBDiagCursor,
                            'lb': S.SizeBDiagCursor}.get(h, S.ArrowCursor))
        elif self.dust is not None and self.after is not None:
            if self._drag and self._drag[0] == 'dust':
                if (pos - self._drag[2]).manhattanLength() > 5:
                    self._drag = ('pan', self._drag[1])
                else:
                    self.hovered.emit(self._pixel_at(pos))
                    self.update()
                    return
            if not self._drag:
                self.setCursor(Qt.CursorShape.PointingHandCursor if self._dust_hit(pos) is not None
                               else Qt.CursorShape.CrossCursor)
                self.update()
        elif self.turn and self.after is not None:
            if self._drag and self._drag[0] in ('look', 'roll'):
                self._turning(pos)
                return
            self.setCursor(Qt.CursorShape.OpenHandCursor)
        elif self.pick:
            if self._drag and self._drag[0] == 'pick':
                if (pos - self._drag[1]).manhattanLength() <= 5:
                    return
                self._drag = ('pan', self._drag[1])          # moving the picture to find the place
        else:
            self.setCursor(Qt.CursorShape.SplitHCursor if self._near_split(x) or (self._drag and self._drag[0] == 'split')
                           else Qt.CursorShape.ArrowCursor)
        if self._drag:
            kind, start = self._drag[:2]
            if kind == 'split':
                self.split = min(max(x / max(1, self.width()), 0.02), 0.98)
            elif self.after is not None:
                if self.zoom is None:
                    _, s = self._geom()
                    self.zoom = s
                self.offset += pos - start
                self._drag = (kind, pos)
            self.update()
        self.hovered.emit(self._pixel_at(pos))

    def leaveEvent(self, e):
        self._last_pos = None
        self.hovered.emit(None)
        if self.dust is not None:
            self.update()
        super().leaveEvent(e)

    def mouseReleaseEvent(self, e):
        if self._drag and self._drag[0] == 'dust' and self.dust is not None and self.after is not None:
            pos = e.position()
            self._drag = None
            r, _ = self._geom()
            hit = self._dust_hit(pos, r)
            if hit is not None:
                self.dust.pop(hit)
                self.dust_changed.emit()
                self.update()
            elif r.contains(pos):
                fx = min(max((pos.x() - r.left()) / max(r.width(), 1e-6), 0.0), 1.0)
                fy = min(max((pos.y() - r.top()) / max(r.height(), 1e-6), 0.0), 1.0)
                self.dust.append([round(fx, 5), round(fy, 5), round(self.dust_r, 5)])
                self.dust_changed.emit()
                self.update()
            return
        was, self._drag = self._drag, None
        press, self._press = self._press, None
        if was and was[0] == 'line' and self.after is not None:
            return self._line_click(was[1])
        if press is not None and self.turn and was and (was[0] == 'pan' or was[0] == 'look' and was[2] is None) and (e.position() - press).manhattanLength() < 5:
            r, _ = self._geom()
            if r.contains(press):
                self.clicked.emit((press.x() - r.x()) / r.width(), (press.y() - r.y()) / r.height())
        if was and was[0] in ('look', 'roll'):
            self.setCursor(Qt.CursorShape.OpenHandCursor)
            self.turned.emit('end', None)
            return
        if was and was[0] == 'pick' and self.after is not None:
            r, _ = self._geom()
            if r.contains(was[1]):
                self.picked.emit(((was[1].x() - r.left()) / r.width(), (was[1].y() - r.top()) / r.height()))
            return
        if self.land is not None:
            self.setCursor(self._land_cursor())
            if was and was[0] == 'land':
                self.land_changed.emit()
            elif was and was[0] == 'tap':
                r, _ = self._geom()
                if r.contains(was[1]):
                    self.tapped.emit((was[1].x() - r.x()) / r.width(), (was[1].y() - r.y()) / r.height())

    def mouseDoubleClickEvent(self, _):
        if self.crop is None and self.dust is None and self.land is None and self.line is None and not self.pick:        # two quick dabs of the brush are not a wish to zoom out
            self.fit()

    def wheelEvent(self, e):
        if self.after is None or not e.angleDelta().y():
            return
        if self.dust is not None and not (e.modifiers() & Qt.KeyboardModifier.ControlModifier):
            f = 1.15 ** (e.angleDelta().y() / 120)
            self.set_dust_radius(self.dust_r * f)
            self.dust_radius_changed.emit(self.dust_r)
            return
        r, s = self._geom()
        f = 1.25 ** (e.angleDelta().y() / 120)           # a touchpad sends many small steps, a wheel one of 120
        ns = min(max(s * f, 0.05), max(8.0, 2 / (self.unit or 1)) if self.turn or self.line is not None else 8.0)
        pos = e.position()
        # keep the image point under the pointer fixed
        rel = (pos - r.topLeft()) / s
        self.zoom = ns
        new_tl = pos - rel * ns
        W, H = self.width(), self.height()
        self.offset = QPointF(new_tl.x() - (W - self.after.width() * ns) / 2,
                              new_tl.y() - (H - self.after.height() * ns) / 2)
        self._last_pos = pos
        self.hovered.emit(self._pixel_at(pos))
        self.update()

    def keyPressEvent(self, e):
        done = e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Escape)
        if done and (self.line is not None or self.ink is not None):
            self.line_done.emit(e.key() != Qt.Key.Key_Escape)
        elif self.crop is not None and e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Escape):
            self.crop_done.emit(e.key() != Qt.Key.Key_Escape)
        elif self.dust is not None and e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Escape):
            self.dust_done.emit(e.key() != Qt.Key.Key_Escape)
        elif self.pick and e.key() == Qt.Key.Key_Escape:
            self.picked.emit(None)
        elif e.key() == Qt.Key.Key_J and not e.modifiers() and not e.isAutoRepeat():
            self.clip_toggled.emit()
        elif self.land is not None and e.key() in (Qt.Key.Key_BracketLeft, Qt.Key.Key_BracketRight):
            self.set_brush(self.brush * (1.2 if e.key() == Qt.Key.Key_BracketRight else 1 / 1.2))
            self.brush_changed.emit(self.brush)
        elif e.key() == Qt.Key.Key_Backslash and not e.isAutoRepeat():
            self._hold_before = True
            if self._last_pos is not None and self.underMouse():
                self.hovered.emit(self._pixel_at(self._last_pos))
            self.update()
        else:
            super().keyPressEvent(e)

    def keyReleaseEvent(self, e):
        if e.key() == Qt.Key.Key_Backslash and not e.isAutoRepeat():
            self._hold_before = False
            if self._last_pos is not None and self.underMouse():
                self.hovered.emit(self._pixel_at(self._last_pos))
            self.update()
        else:
            super().keyReleaseEvent(e)


class Histogram(QWidget):
    """RGB histogram strip of the displayed image (the design's signature element)."""

    def __init__(self):
        super().__init__()
        self.h = None
        self.log_scale = False
        self.setFixedHeight(56)
        self.setAccessibleName('Histogram RGB')

    def set_log(self, on):
        self.log_scale = bool(on)
        self.update()

    def set_image(self, rgb):
        if rgb is None:
            self.h = None
        else:
            a = (np.clip(rgb[::2, ::2], 0, 1) * 255).astype(np.uint8)
            self.h = [np.bincount(a[..., c].ravel(), minlength=256).astype(np.float32) for c in range(3)]
            sky = [np.argmax(x[8:]) + 8 for x in self.h]
            self.setToolTip(tr('Đỉnh nền trời (R, G, B): ') + ', '.join(str(int(v)) for v in sky))
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(C['bg.viewer']))
        if self.h is None:
            return
        W, H = self.width(), self.height() - 6
        if self.log_scale:
            ys = [np.log1p(x) for x in self.h]
            top = max(float(max(y[2:254].max() for y in ys)), 1.0)
        else:
            ys = self.h
            top = max(float(np.percentile(np.concatenate([x[2:254] for x in self.h]), 99.5)), 1.0)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        for x, col in zip(ys, ('#FF6B6B', '#5FD38D', '#6FA8FF')):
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


class DeflickerPlot(QWidget):
    """Compact luminance curve plot for timelapse deflicker, Holy Grail steps, keyframes and playhead."""

    def __init__(self):
        super().__init__()
        self.raw = []
        self.final = []
        self.steps = []
        self.keyframes = []
        self.cursor = 0
        self.setFixedHeight(78)
        self.setAccessibleName(tr('Biểu đồ độ sáng timelapse'))

    def set_data(self, raw=(), final=(), steps=(), keyframes=(), cursor=0):
        self.raw = list(raw or ())
        self.final = list(final or ())
        self.steps = list(steps or ())
        self.keyframes = list(keyframes or ())
        self.cursor = int(cursor or 0)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        r = self.rect()
        p.fillRect(r, QColor(C['bg.viewer']))
        p.setPen(QPen(QColor(C['line']), 1))
        p.drawRect(r.adjusted(0, 0, -1, -1))
        n = len(self.raw)
        if n < 2:
            p.setPen(QColor(C['label3']))
            p.setFont(font(11))
            p.drawText(r, Qt.AlignmentFlag.AlignCenter, tr('Chưa có dữ liệu'))
            return
        vals = list(self.raw) + list(self.final)
        lo, hi = min(vals), max(vals)
        pad = max((hi - lo) * 0.14, 0.2)
        lo -= pad
        hi += pad
        W, H = r.width() - 8, r.height() - 10
        x_of = lambda i: 4.0 + i * W / max(n - 1, 1)  # noqa: E731
        y_of = lambda v: 5.0 + (1.0 - (v - lo) / max(hi - lo, 1e-6)) * H  # noqa: E731
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        # Holy Grail step markers
        p.setPen(QPen(QColor(224, 162, 60, 120), 1, Qt.PenStyle.DashLine))
        for si in self.steps:
            sx = x_of(si)
            p.drawLine(QPointF(sx, 2), QPointF(sx, r.height() - 2))
        # raw luminance (muted)
        path_raw = QPainterPath(QPointF(x_of(0), y_of(self.raw[0])))
        for i in range(1, n):
            path_raw.lineTo(QPointF(x_of(i), y_of(self.raw[i])))
        p.setPen(QPen(QColor(180, 180, 190, 150), 1.2))
        p.drawPath(path_raw)
        # corrected luminance (accent)
        if len(self.final) == n:
            path_fin = QPainterPath(QPointF(x_of(0), y_of(self.final[0])))
            for i in range(1, n):
                path_fin.lineTo(QPointF(x_of(i), y_of(self.final[i])))
            p.setPen(QPen(QColor(C['accent']), 1.8))
            p.drawPath(path_fin)
        # keyframe diamonds
        p.setBrush(QColor('#E0A23C'))
        p.setPen(Qt.PenStyle.NoPen)
        for ki in self.keyframes:
            kx = x_of(max(0, min(n - 1, int(ki))))
            d = QPainterPath()
            d.moveTo(kx, 2)
            d.lineTo(kx + 4, 6)
            d.lineTo(kx, 10)
            d.lineTo(kx - 4, 6)
            d.closeSubpath()
            p.drawPath(d)
        # playhead
        cx = x_of(max(0, min(n - 1, self.cursor)))
        p.setPen(QPen(QColor(C['label']), 1))
        p.drawLine(QPointF(cx, 1), QPointF(cx, r.height() - 1))


def _swipe_sign():
    """+1 when two fingers moving right come in as a positive wheel step (the Windows default), -1 when the user has
    reversed the touchpad direction in Settings: the handle must follow the fingers either way"""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\PrecisionTouchPad') as k:
            return -1 if winreg.QueryValueEx(k, 'ScrollDirection')[0] else 1
    except (ImportError, OSError):
        return 1


class Swipe:
    """Two fingers on a touchpad: sideways moves the slider under the pointer, up and down scrolls the page. The
    start of the movement decides, and it stays decided until the fingers rest: a swipe is never perfectly straight.
    Windows sends the sideways and the up-down part as separate events, so the first one alone says nothing."""
    GAP = 0.25              # seconds without a step: a new swipe
    SURE = 12               # units moved before the direction counts (a wheel notch is 120)
    PX = 0.4                # pixels of the handle for one unit

    def __init__(self):
        self.last, self.row, self.sideways = 0.0, None, None
        self.dx = self.dy = 0

    def step(self, row, e):
        """True when the step belongs to the slider"""
        d, now = e.angleDelta(), time.monotonic()
        if now - self.last > self.GAP:
            self.row, self.sideways, self.dx, self.dy = row, None, 0, 0
        self.last = now
        dx = d.x()
        if self.sideways is None:
            self.dx, self.dy = self.dx + dx, self.dy + d.y()
            if max(abs(self.dx), abs(self.dy)) < self.SURE:
                return False
            self.sideways = abs(self.dx) > abs(self.dy)
            if self.sideways:
                tilt = self.dx % 120 == 0                # a mouse wheel pushed sideways: right is negative
                self.sign = -1 if tilt else (1 if e.inverted() else -1) if sys.platform == 'darwin' else _swipe_sign()
                self.x, dx = row.sl._x(row.sl.value()), self.dx
        if not self.sideways:
            return False
        if self.row is row and row.isEnabled():
            sl = row.sl
            self.x = min(max(self.x + self.sign * dx * self.PX, sl.EDGE), sl.width() - sl.EDGE)
            sl.setValue(sl._pos(self.x))
        return True


_swipe = Swipe()


class SliderRow(QWidget):
    """Label and number on one line, slider under them. A slider that has a zero in the middle fills from that zero, the
    others from the left; a small notch marks the default, and double-click goes back to it.
    show (a, b): the person sees a * value + b, so 0.25 can read 25, and a value that grows the wrong way can be turned
    round; value(), set_value() and the signal keep to the engine's own value."""
    valueChanged = pyqtSignal(str, float)

    def __init__(self, key, label, lo, hi, value, default=None, decimals=2, hint='', show=(1, 0), en=''):
        super().__init__()
        self.show_as = show
        lo, hi = sorted((self._shown(lo), self._shown(hi)))
        self.key, self.lo, self.hi, self.decimals = key, lo, hi, decimals
        self.default = value if default is None else default
        self.steps = 1000
        en = '' if LANG == 'en' else en                  # the label says it already
        self.hint = f'{en}. {hint}' if en and hint else en or hint
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        top = QHBoxLayout()
        self.lab = QLabel(label)
        top.addWidget(self.lab)
        top.addStretch()
        self.box = QDoubleSpinBox()
        self.box.setRange(lo, hi)
        self.box.setDecimals(decimals)
        self.box.setSingleStep(max((hi - lo) / 100, 10 ** -decimals))
        self.box.setFixedWidth(64)
        self.box.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.box.setButtonSymbols(QDoubleSpinBox.ButtonSymbols.NoButtons)
        self.box.setKeyboardTracking(False)              # a typed number counts when it is complete (Enter, Tab)
        self.box.setAccessibleName(label)
        top.addWidget(self.box)
        v.addLayout(top)
        self.sl = _Slider(origin=self._to_pos(0.0) if lo < 0 < hi else 0)
        self.sl.ramp = RAMPS.get(key)
        self.sl.setRange(0, self.steps)
        self.sl.setSingleStep(self.steps // 100)
        self.sl.setPageStep(self.steps // 10)
        self.sl.setAccessibleName(label)
        self.lab.setBuddy(self.box)
        v.addWidget(self.sl)
        self.sl.valueChanged.connect(self._from_slider)
        self.box.valueChanged.connect(self._from_box)
        self.sl.reset.connect(lambda: self.set_value(self.default, emit=True))
        self.set_value(value)
        self.set_default(self.default)

    def _shown(self, x):
        a, b = self.show_as
        return round(a * float(x) + b, 6) + 0.0          # + 0.0: never "-0"

    def _stored(self, y):
        a, b = self.show_as
        return round((y - b) / a, 6) + 0.0

    def _to_pos(self, x):
        return int(round((x - self.lo) / (self.hi - self.lo) * self.steps))

    def _from_slider(self, pos):
        x = self._shown(self.default) if pos == self.sl.tick else self.lo + (self.hi - self.lo) * pos / self.steps
        self.box.blockSignals(True)
        self.box.setValue(x)
        self.box.blockSignals(False)
        self._mark()
        self.valueChanged.emit(self.key, self.value())

    def _from_box(self, x):
        self.sl.blockSignals(True)
        self.sl.setValue(self._to_pos(x))
        self.sl.blockSignals(False)
        self._mark()
        self.valueChanged.emit(self.key, self.value())

    def set_value(self, x, emit=False):
        for w in (self.sl, self.box):
            w.blockSignals(True)
        self.box.setValue(self._shown(x))
        self.sl.setValue(self._to_pos(self._shown(x)))
        for w in (self.sl, self.box):
            w.blockSignals(False)
        self._mark()
        if emit:
            self.valueChanged.emit(self.key, self.value())

    def set_why(self, text):
        """a grey slider says what wakes it; '' = its usual tip"""
        for w in (self, self.lab, self.box, self.sl):
            w.setToolTip(text)
        if not text:
            self.set_default(self.default)

    def text_of(self, x):
        """an engine value the way the box shows it"""
        return f'{self._shown(x):.{self.decimals}f}'

    def set_default(self, d):
        self.default = float(d)
        self.sl.tick = self._to_pos(self._shown(d))
        value = f'{self._shown(d):.{self.decimals}f}'
        tip = tr('Mặc định: {value}. Nhấp đúp để trả về').format(value=value)
        self.sl.setToolTip(f'{self.hint}\n{tip}' if self.hint else tip)
        self.lab.setToolTip(self.sl.toolTip())
        self._mark()

    def is_default(self):
        return abs(self.box.value() - round(self._shown(self.default), self.decimals)) < 0.5 * 10 ** -self.decimals

    def _mark(self):
        """A changed value stands out, so one look down the panel tells what has been moved."""
        on = not self.is_default()
        if self.box.property('changed') != on:
            self.box.setProperty('changed', on)
            self.box.style().unpolish(self.box)
            self.box.style().polish(self.box)
        self.sl.update()

    def value(self):
        return self._stored(self.box.value())

    def wheelEvent(self, e):
        e.setAccepted(_swipe.step(self, e))             # not taken: the page behind scrolls


# sliders between two colours have those colours on their line, left to right as the picture turns
WARMTH, TINT = ('#3D7BFF', '#8FA6C8', '#C9C4B8', '#E3C35C', '#FFB300'), ('#2FB457', '#8DB795', '#C4C4C4', '#CF93C0', '#E0409F')
RAMPS = {**dict.fromkeys(('temp', 'sky_temp', 'ground_temp', 'cool'), WARMTH), **dict.fromkeys(('tint_gm', 'sky_tint', 'ground_tint'), TINT)}


class SwitchRow(QCheckBox):
    """A tick box that sits among the sliders of a page and answers to the same calls: 0 = off, 1 = on."""
    valueChanged = pyqtSignal(str, float)

    def __init__(self, key, label, value=0.0, hint=''):
        super().__init__(label)
        self.key, self.default = key, float(value)
        self.setToolTip(hint)
        self.setAccessibleDescription(hint)
        self.set_value(value)
        self.toggled.connect(lambda on: self.valueChanged.emit(self.key, float(on)))

    def value(self):
        return float(self.isChecked())

    def set_value(self, x, emit=False):
        same = self.isChecked() == bool(x)
        self.blockSignals(not emit)
        self.setChecked(bool(x))
        self.blockSignals(False)
        if emit and same:
            self.valueChanged.emit(self.key, self.value())

    def is_default(self):
        return self.value() == self.default


class _Slider(QSlider):
    """Press anywhere on the line and the handle goes there and follows; near the default it catches."""
    reset = pyqtSignal()
    EDGE = 8                                             # half a handle: the line ends where the handle can go

    def __init__(self, origin=0):
        super().__init__(Qt.Orientation.Horizontal)
        self.origin, self.tick, self._grab, self.ramp = origin, None, None, None
        self.setFixedHeight(22)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)

    def _x(self, pos):
        return self.EDGE + (self.width() - 2 * self.EDGE) * pos / max(1, self.maximum())

    def _pos(self, x):
        p = int(round((x - self.EDGE) / max(1, self.width() - 2 * self.EDGE) * self.maximum()))
        if self.tick is not None and abs(self._x(p) - self._x(self.tick)) < 3:
            return self.tick
        return min(max(p, 0), self.maximum())

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        on, y = self.isEnabled(), self.height() / 2
        if self.tick is not None:
            p.setPen(QPen(QColor(C['label3' if on else 'track']), 1))
            x = round(self._x(self.tick)) + 0.5
            p.drawLine(QPointF(x, y - 7), QPointF(x, y + 7))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(C['track' if on else 'line']))
        if self.ramp and on:
            g = QLinearGradient(self.EDGE, 0, self.width() - self.EDGE, 0)
            for i, c in enumerate(self.ramp):
                g.setColorAt(i / (len(self.ramp) - 1), QColor(c))
            p.setBrush(g)
            p.drawRoundedRect(QRectF(self.EDGE - 3, y - 3, self.width() - 2 * self.EDGE + 6, 6), 3, 3)
        else:
            p.drawRoundedRect(QRectF(self.EDGE - 2, y - 2, self.width() - 2 * self.EDGE + 4, 4), 2, 2)
        x, x0 = self._x(self.value()), self._x(self.origin)
        if on and abs(x - x0) > 0.5 and not self.ramp:
            p.setBrush(QColor(C['accent']))
            p.drawRect(QRectF(min(x, x0), y - 2, abs(x - x0), 4))
        if self.hasFocus() and on:
            p.setBrush(QColor(C['bg.window']))
            p.setPen(QPen(QColor(C['accent']), 2))
            p.drawEllipse(QPointF(x, y), 9.0, 9.0)
            p.setPen(Qt.PenStyle.NoPen)
        hot = self.underMouse() or self._grab is not None
        if self.ramp and on and not self.hasFocus():       # a dark ring, or the handle is lost on a bright line
            p.setBrush(QColor(C['bg.panel']))
            p.drawEllipse(QPointF(x, y), 8.5, 8.5)
        p.setBrush(QColor(C['label3'] if not on else '#FFFFFF' if hot else C['label']))
        p.drawEllipse(QPointF(x, y), 6.5 if hot and on else 6.0, 6.5 if hot and on else 6.0)

    def mousePressEvent(self, e):
        if e.button() != Qt.MouseButton.LeftButton:
            return
        x = e.position().x()
        h = self._x(self.value())
        self._grab = x - h if abs(x - h) <= self.EDGE else 0.0       # taken by the handle: it must not jump
        self.setSliderDown(True)
        if not self._grab:
            self.setValue(self._pos(x))

    def mouseMoveEvent(self, e):
        if self._grab is not None:
            self.setValue(self._pos(e.position().x() - self._grab))

    def mouseReleaseEvent(self, _):
        self._grab = None
        self.setSliderDown(False)
        self.update()

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.reset.emit()


class WheelGuard(QObject):
    """The wheel scrolls the panel. Without this it changes whatever slider, number or list is under the pointer."""

    def eventFilter(self, w, e):
        if e.type() == QEvent.Type.Wheel:
            e.ignore()                                   # not for this widget: Qt hands it to the page behind
            return True
        return False

    def protect(self, root):
        for kind in (QSlider, QAbstractSpinBox, QComboBox):
            for w in root.findChildren(kind) + ([root] if isinstance(root, kind) else []):
                w.installEventFilter(self)


STATE_STYLE = {  # icon, colour, accessible word
    'todo': ('○', 'label3', tr('chưa chạy')), 'running': ('◐', 'accent', tr('đang chạy')), 'done': ('✓', 'ok', tr('xong')),
    'stale': ('●', 'warn', tr('cần chạy lại')), 'failed': ('✕', 'err', tr('lỗi')), 'off': ('–', 'label3', ''),
}


class ElidedLabel(QLabel):
    """Single-line label that elides with '…' when narrower than its text, keeping the full text in its tooltip."""

    def __init__(self, text='', kind=None, mode=Qt.TextElideMode.ElideRight):
        super().__init__('')
        self._full = ''
        self._mode = mode
        self.setIndent(0)
        if kind:
            self.setObjectName(kind)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        if text:
            self.setText(text)

    def fullText(self):
        return self._full

    def setText(self, text):
        self._full = text or ''
        self.setToolTip(self._full)
        self._sync()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._sync()

    def _sync(self):
        w = max(0, self.contentsRect().width())
        elided = self.fontMetrics().elidedText(self._full, self._mode, w) if w > 0 else self._full
        super().setText(elided)


class StepRail(QWidget):
    """Numbered step list with a status icon + word per step (never colour alone)."""
    selected = pyqtSignal(int)

    def __init__(self, names):
        super().__init__()
        self.setObjectName('stepRail')
        self.names = names
        self.order = tuple(range(len(names)))       # the pages listed, by index; the others have no row
        self.home = 3                               # the row lit while one of the others is open
        self.states = ['todo'] * len(names)
        self.notes = [''] * len(names)
        self.current = 0
        self.compact = False
        self.bars = {}                              # page -> why it cannot be opened now; a press on it only says so
        self._told = None                           # the page whose reason is being shown
        self._beat = QTimer(self)                   # turns the ring of the step that runs
        self._beat.setInterval(motion.FRAME)
        self._beat.timeout.connect(self.update)
        self.setMinimumWidth(56)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName(tr('Các bước'))
        self.donate = None

    def add_donate(self, clicked):
        """A quiet button at the foot of the column, apart from the steps. A real button: keyboard and screen reader reach it."""
        b = self.donate = QPushButton(self)
        b.setObjectName('donate')
        b.setAccessibleName(tr('Ủng hộ tác giả'))
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.clicked.connect(lambda: clicked())
        self._place_donate()

    def _place_donate(self):
        b = self.donate
        if b is None:
            return
        compact = self.width() < 120
        b.setText('♡' if compact else '♡   ' + tr('Ủng hộ tác giả'))
        if b.property('compact') != compact:
            b.setProperty('compact', compact)
            b.style().unpolish(b)
            b.style().polish(b)
        b.setGeometry(8, self.height() - 52, self.width() - 16, 44)
        b.setVisible(b.y() >= self._row(len(self.order) - 1).bottom() + 8)      # a low window: the steps come first

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._place_donate()

    def sizeHint(self):
        return QSize(56 if self.compact else 208, 400)

    def set_state(self, i, state, note=''):
        self.states[i] = state
        self.notes[i] = note
        run = 'running' in self.states and not motion.still()
        if run != self._beat.isActive():
            self._beat.start() if run else self._beat.stop()
        self.update()

    def set_bars(self, bars):
        self.bars = dict(bars)
        if self._told not in self.bars:
            self._told = None
        self.update()

    def _press(self, i):
        """the user asks for a page: open it, or say what comes first"""
        if i not in self.bars:
            return self.select(i)
        self._told = i
        self.setAccessibleDescription(f'{self.names[i]}: {self.bars[i]}')
        self.update()

    def select(self, i):
        self.current, self._told = i, None
        self.update()
        self.selected.emit(i)

    def set_order(self, order):
        self.order = tuple(order)
        self._place_donate()
        self.update()

    def _row(self, i):
        return QRectF(8, 12 + i * 52, self.width() - 16, 46)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor(C['bg.window']))
        compact = self.width() < 120
        lit = self.current if self.current in self.order else self.home
        for k, i in enumerate(self.order):
            name = self.names[i]
            r = self._row(k)
            if i == lit:
                p.setBrush(QColor(C['bg.hover']))
                p.setPen(Qt.PenStyle.NoPen)
                p.drawRoundedRect(r, 8, 8)
            icon, col, word = STATE_STYLE[self.states[i]]
            barred = i in self.bars
            p.setFont(font(15))
            p.setPen(QColor(C[col]))
            if self.states[i] == 'running':             # a ring that turns, instead of a sign
                icon = ''
                motion.ring(p, QRectF(r.center().x() - 7, r.y() + 25, 14, 14) if compact else QRectF(r.x() + 10, r.center().y() - 8, 16, 16), motion.turned())
            if compact:                                 # the number tells the steps apart, the sign under it how far they are
                p.drawText(QRectF(r.x(), r.y() + 22, r.width(), 20), Qt.AlignmentFlag.AlignCenter, icon)
                p.setFont(font(13, 600 if i == lit else 400))
                p.setPen(QColor(C['label3' if barred else 'label']))
                p.drawText(QRectF(r.x(), r.y() + 4, r.width(), 20), Qt.AlignmentFlag.AlignCenter, str(k + 1))
                continue
            p.drawText(QRectF(r.x() + 6, r.y(), 24, r.height()), Qt.AlignmentFlag.AlignCenter, icon)
            p.setFont(font(13, 600 if i == lit else 400))
            p.setPen(QColor(C['label3' if barred else 'label']))
            note = self.bars[i] if self._told == i else self.notes[i] or word
            p.drawText(QRectF(r.x() + 36, r.y() + 5 if note else r.y(), r.width() - 40, 20 if note else r.height()),
                       Qt.AlignmentFlag.AlignLeft if note else Qt.AlignmentFlag.AlignVCenter, f'{k + 1}  {name}')
            p.setFont(font(11))
            p.setPen(QColor(C[col] if self.states[i] in ('failed', 'stale') else C['label2' if self._told == i or self.states[i] == 'running' else 'label3']))
            p.drawText(QRectF(r.x() + 36 + 14, r.y() + 25, r.width() - 54, 16), Qt.AlignmentFlag.AlignLeft,
                       p.fontMetrics().elidedText(note, Qt.TextElideMode.ElideRight, int(r.width() - 54)))

    def mousePressEvent(self, e):
        for k, i in enumerate(self.order):
            if self._row(k).contains(e.position()):
                self._press(i)
                return

    def mouseMoveEvent(self, e):
        for k, i in enumerate(self.order):
            if self._row(k).contains(e.position()):
                _, _, word = STATE_STYLE[self.states[i]]
                note = self.bars.get(i) or self.notes[i] or word
                tip = f'{k + 1}  {self.names[i]} — {note}' if note else f'{k + 1}  {self.names[i]}'
                if self.toolTip() != tip:
                    self.setToolTip(tip)
                return
        if self.toolTip():
            self.setToolTip('')

    def keyPressEvent(self, e):
        k = self.order.index(self.current if self.current in self.order else self.home)
        if e.key() == Qt.Key.Key_Down:
            self._press(self.order[min(k + 1, len(self.order) - 1)])
        elif e.key() == Qt.Key.Key_Up:
            self._press(self.order[max(k - 1, 0)])
        else:
            super().keyPressEvent(e)


class HueBands(QWidget):
    """Lightroom-style colour targets for the nebula-colour mixer: 8 round swatches, one selected.
    Selection is shown by a ring and by the band name below, never by colour alone; an edited band gets a dot."""
    bandChanged = pyqtSignal(str)
    BANDS = [('red', tr('Đỏ'), '#E5534B'), ('orange', tr('Cam'), '#E8893A'), ('yellow', tr('Vàng'), '#E3C64A'),
             ('green', tr('Lục'), '#5FBF6A'), ('teal', tr('Lam ngọc'), '#45C1C1'), ('blue', tr('Lam'), '#5A8CF0'),
             ('purple', tr('Tím'), '#9A6BEA'), ('magenta', tr('Hồng tím'), '#E05BC6')]

    def __init__(self, bands=None):
        super().__init__()
        self.BANDS = bands or self.BANDS
        self.current = self.BANDS[0][0]
        self.edited = set()
        self.setMinimumHeight(30)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self.setAccessibleName(tr('Dải màu'))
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
            if col:
                p.setBrush(QColor(col))
            else:                                                # every colour at once
                g = QConicalGradient(c, 0)
                for i in range(7):
                    g.setColorAt(i / 6, QColor.fromHsv(i * 60 % 360, 150, 225))
                p.setBrush(g)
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
        self.setAccessibleDescription(tr('Đang chọn: {p0}. Mũi tên trái/phải để đổi.').format(p0=self.name()))
