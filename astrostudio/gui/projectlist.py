"""The list of projects: how a row looks and what it says about the project, and the question before one is deleted."""
import os
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import QRect, QRectF, QSize, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen
from PyQt6.QtWidgets import (QAbstractItemView, QDialog, QHBoxLayout, QListWidget, QPushButton, QStyle, QStyledItemDelegate,
                             QVBoxLayout)

from . import motion
from .common import _size, label
from .i18n import tr
from .theme import C, font

THUMB = (72, 48)
INFO = Qt.ItemDataRole.UserRole + 1          # dict: name, kind, state, when, size (bytes or None)


def state_of(root, data):
    """how far the project is, from what is written in it and what lies in its folder"""
    root, state = Path(root), data.get('state') or {}
    sids = [f"{i:02d}_{s.get('stage', '')}" for i, s in enumerate(data.get('pipeline') or [])]
    got = [(state.get(x) or {}).get('status') for x in sids]
    done = sum(x == 'done' for x in got)
    if done and not _any(root / 'cache'):
        return tr('chỉ còn file xuất') if _any(root / 'output') else tr('chưa chạy')
    if 'failed' in got:
        return tr('lỗi ở bước {n}').format(n=got.index('failed') + 1)
    return tr('chưa chạy') if not done else tr('xong') if done == len(sids) else tr('xong {n}/{m} bước').format(n=done, m=len(sids))


def _any(folder):
    try:
        with os.scandir(folder) as it:
            return any(True for _ in it)
    except OSError:
        return False


def when_of(root):
    try:
        return f"{datetime.fromtimestamp(os.path.getmtime(Path(root, 'project.json'))):%d/%m/%Y %H:%M}"
    except OSError:
        return ''


class _Row(QStyledItemDelegate):
    PAD = 8

    def __init__(self, view):
        super().__init__(view)
        self.view = view

    def sizeHint(self, _opt, _index):
        a, b, c = (QFontMetrics(font(px)).height() for px in (13, 12, 11))
        return QSize(120, max(THUMB[1], a + b + c + 4) + 2 * self.PAD)

    def paint(self, p, opt, index):
        info = index.data(INFO)
        if not info:                                             # the line that says there is nothing yet
            return super().paint(p, opt, index)
        r = opt.rect
        on, over = bool(opt.state & QStyle.StateFlag.State_Selected), bool(opt.state & QStyle.StateFlag.State_MouseOver)
        p.save()
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        q = QRectF(r).adjusted(2, 1, -2, -1)
        if on or over:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(C['accent.fill'] if on else C['bg.hover']))
            p.drawRoundedRect(q, 6, 6)
        if on and self.view.hasFocus():
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(C['label']), 1))
            p.drawRoundedRect(q.adjusted(1, 1, -1, -1), 5, 5)
        icon, w, h = index.data(Qt.ItemDataRole.DecorationRole), *THUMB
        box = QRect(r.x() + self.PAD + 2, r.y() + (r.height() - h) // 2, w, h)
        icon.paint(p, box)
        runs = index.data(Qt.ItemDataRole.UserRole) == self.view.running
        x, right = box.right() + 12, r.right() - self.PAD - (26 if runs else 0)
        if runs:
            motion.ring(p, QRectF(right + 6, r.center().y() - 8, 16, 16), motion.turned(), col='#FFFFFF' if on else None)
        bold = font(13)
        bold.setWeight(QFont.Weight.DemiBold)
        lines = [(bold, 'label', info['name'], Qt.TextElideMode.ElideMiddle),
                 (font(12), 'label' if on else 'label2', ', '.join(t for t in (info['kind'], tr('đang chạy') if runs else info['state']) if t),
                  Qt.TextElideMode.ElideRight),
                 (font(11), 'label' if on else 'label2', ', '.join(t for t in (info['when'], info['disk']) if t), Qt.TextElideMode.ElideRight)]
        high = [QFontMetrics(f).height() for f, *_ in lines]
        y = r.y() + (r.height() - sum(high) - 4) // 2
        for (f, col, text, mode), lh in zip(lines, high):
            p.setFont(f)
            p.setPen(QColor(C[col]))
            p.drawText(QRect(x, y, right - x, lh), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                       QFontMetrics(f).elidedText(text, mode, right - x))
            y += lh + 2
        p.restore()


class ProjectList(QListWidget):
    """one press marks a project, two open it; so do Enter and the arrow keys. running: path of the one at work, its ring turns"""

    def __init__(self):
        super().__init__()
        self.running = None
        self.setItemDelegate(_Row(self))
        self.setIconSize(QSize(*THUMB))
        self.setMinimumHeight(230)
        self.setMouseTracking(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setAccessibleName(tr('Tất cả dự án'))
        self._beat = QTimer(self)
        self._beat.setInterval(motion.FRAME)
        self._beat.timeout.connect(self._turn)

    def set_running(self, path):
        self.running = path
        run = path is not None and self.isVisible() and not motion.still()
        if run != self._beat.isActive():
            self._beat.start() if run else self._beat.stop()
        self.viewport().update()

    def _turn(self):
        it = self.at(self.running)
        if it is not None:
            self.viewport().update(self.visualItemRect(it))

    def at(self, path):
        return next((it for it in map(self.item, range(self.count())) if it.data(Qt.ItemDataRole.UserRole) == path), None) if path else None

    def showEvent(self, e):
        super().showEvent(e)
        self.set_running(self.running)

    def hideEvent(self, e):
        super().hideEvent(e)
        self._beat.stop()


class _Choice(QPushButton):
    """a wide button of two lines: what it does, and what comes of it"""

    def __init__(self, title, text, on=True):
        super().__init__()
        self.setMinimumWidth(430)
        self.setEnabled(on)
        self.setAccessibleName(title)
        self.setAccessibleDescription(text)
        v = QVBoxLayout(self)
        v.setContentsMargins(14, 10, 14, 10)
        v.setSpacing(3)
        a, b = label(title), label(text, 'secondary', wrap=True)
        a.setStyleSheet('font-weight:600' + ('' if on else f";color:{C['label3']}"))
        for w in (a, b):
            w.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            v.addWidget(w)
        self.title, self.words = title, text

    def sizeHint(self):
        w = max(430, self.width())
        return QSize(w, self.layout().heightForWidth(w))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.setMinimumHeight(self.layout().heightForWidth(self.width()))


class AskDelete(QDialog):
    """answer: True = the files of the steps go and the exported pictures stay, False = all of it goes, None = nothing"""

    def __init__(self, parent, name, temp, whole, users=()):
        super().__init__(parent)
        self.answer = None
        self.setWindowTitle(tr('Xoá dự án'))
        v = QVBoxLayout(self)
        v.setContentsMargins(20, 18, 20, 16)
        v.setSpacing(12)
        self.title = label(tr('Xoá "{name}"?').format(name=name), None, wrap=True)
        self.title.setStyleSheet('font-size:17px;font-weight:600')
        v.addWidget(self.title)
        self.b_temp = _Choice(tr('Xoá file tạm, giữ file xuất'),
                              tr('Trống ngay {gb}. Muốn chỉnh tiếp phải chạy lại từ ảnh gốc.').format(gb=_size(temp)) if temp else
                              tr('Không còn file tạm.'), bool(temp))
        self.b_all = _Choice(tr('Xoá toàn bộ'), tr('{gb} vào Thùng rác, kể cả ảnh đã xuất. Dọn Thùng rác thì ổ mới trống thêm.').format(gb=_size(whole)))
        self.b_temp.clicked.connect(lambda: self._say(True))
        self.b_all.clicked.connect(lambda: self._say(False))
        v.addWidget(self.b_temp)
        v.addWidget(self.b_all)
        if users:
            w = label(tr('Dự án khác đang dùng ảnh trong này, xoá thì có thể không chạy lại được: {p0}').format(p0=', '.join(users)), 'warnText', wrap=True)
            v.addWidget(w)
        self.users = ', '.join(users)
        row = QHBoxLayout()
        row.addWidget(label(tr('Ảnh gốc vẫn giữ.'), 'secondary'), 1)
        self.b_no = QPushButton(tr('Huỷ'))
        self.b_no.setDefault(True)
        self.b_no.clicked.connect(self.reject)
        for b in (self.b_temp, self.b_all):
            b.setAutoDefault(False)
        row.addWidget(self.b_no)
        v.addLayout(row)
        self.b_no.setFocus()

    def _say(self, keep):
        self.answer = keep
        self.accept()
