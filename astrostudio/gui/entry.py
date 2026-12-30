"""The middle of the window before there is a picture: where to put the photos, how far the app is in reading them, which of the
sets it found to take, and what is wrong with what it was given. Also the cards with a picture that the pages use."""
from pathlib import Path

from PyQt6.QtCore import QPointF, QRect, QRectF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QImage, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (QApplication, QComboBox, QFrame, QGridLayout, QHBoxLayout, QPushButton, QScrollArea, QSizePolicy, QStackedWidget,
                             QVBoxLayout, QWidget)

from . import motion
from .. import camera
from .common import label
from .i18n import engine_text, tr
from .theme import C, font

GOAL_PICS = Path(__file__).with_name('goals.jpg')       # one tile per goal, from the pictures in docs/screens


def goal_picture(i):
    """tile i of goals.jpg; the goals are numbered as in GOALS (pages/importing.py)"""
    if not hasattr(goal_picture, 'sheet'):
        goal_picture.sheet = QImage(str(GOAL_PICS))
    s = goal_picture.sheet
    h = s.height() // 6
    return s.copy(QRect(0, i * h, s.width(), h)) if h else QImage()


def cover(p, r, img, radius=0., opacity=1.):
    """the picture fills r, cut at the longer sides"""
    p.save()
    path = QPainterPath()
    path.addRoundedRect(r, radius, radius)
    p.setClipPath(path, Qt.ClipOperation.IntersectClip)
    p.fillRect(r, QColor(C['bg.viewer']))
    if img is not None and not img.isNull():
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.setOpacity(opacity)
        k = max(r.width() / img.width(), r.height() / img.height())
        w, h = r.width() / k, r.height() / k
        p.drawImage(r, img, QRectF((img.width() - w) / 2, (img.height() - h) / 2, w, h))
    p.restore()


class PicCard(QPushButton):
    """A picture with a name under it, one of several to choose from. `bar` says why it cannot be chosen now: the card is dim, and a
    press on it asks for the reason (refused) instead of choosing."""
    refused = pyqtSignal(str)
    chosen = pyqtSignal()                      # pressed twice: this one, and go on
    PAD = 8

    def __init__(self, name, lines=(), img=None, aspect=132 / 232, big=13):
        super().__init__()
        self.setText(name)
        self.lines, self.img, self.aspect, self.big, self._why = list(lines), img, aspect, big, ''
        self.peers = [self]                     # cards that stand side by side are of one height
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setAccessibleName(name)
        self.setAccessibleDescription('. '.join(self.lines))
        self._fit()

    def bar(self, why):
        if why != self._why:
            self._why = why
            self.setToolTip(why)
            self.setAccessibleDescription(why or '. '.join(self.lines))
            self.update()

    def why(self):
        return self._why

    def _fonts(self):
        a = font(self.big)
        a.setWeight(QFont.Weight.DemiBold)
        return a, font(11)

    def _heights(self, w):
        a, b = self._fonts()
        flags = Qt.TextFlag.TextWordWrap | Qt.AlignmentFlag.AlignLeft
        room = QRect(0, 0, max(20, w - 2 * self.PAD), 1000)
        return QFontMetrics(a).boundingRect(room, flags, self.text()).height(), [QFontMetrics(b).boundingRect(room, flags, t).height() for t in self.lines]

    def height_for(self, w):
        one, rest = self._heights(w)
        return int(w * self.aspect) + 6 + one + sum(rest) + 2 * len(rest) + 8

    def _fit(self):
        w = max(self.width(), 60)
        self.setFixedHeight(max(c.height_for(w) for c in self.peers))

    def setFixedHeight(self, h):
        if h != self.minimumHeight() or h != self.maximumHeight():
            super().setFixedHeight(h)

    def sizeHint(self):
        return QSize(120, self.minimumHeight())

    def minimumSizeHint(self):
        return QSize(60, self.minimumHeight())

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._fit()

    def event(self, e):
        if e.type() == e.Type.MouseButtonPress and self._why:
            self.refused.emit(self._why)
            return True
        return super().event(e)

    def keyPressEvent(self, e):
        if self._why and e.key() in (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter):
            return self.refused.emit(self._why)
        super().keyPressEvent(e)

    def mouseDoubleClickEvent(self, e):
        super().mouseDoubleClickEvent(e)
        self.chosen.emit()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        on, dim = self.isChecked(), bool(self._why) or not self.isEnabled()
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        over = self.underMouse() and not dim
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(C['bg.control'] if over else C['bg.panel']))
        p.drawRoundedRect(r, 8, 8)
        h = int(self.width() * self.aspect)
        path = QPainterPath()
        path.addRoundedRect(r, 8, 8)
        p.save()
        p.setClipPath(path)
        cover(p, QRectF(r.x(), r.y(), r.width(), h), self.img, 0, .35 if dim else 1.)
        p.restore()
        p.setBrush(Qt.BrushStyle.NoBrush)
        focus = self.hasFocus()
        p.setPen(QPen(QColor(C['accent'] if on or focus else '#6A6A6A' if over else '#4A4A4A'), 2 if on else 1))
        p.drawRoundedRect(r, 8, 8)
        a, b = self._fonts()
        one, rest = self._heights(self.width())
        w, y = self.width() - 2 * self.PAD, h + 6
        flags = Qt.TextFlag.TextWordWrap | Qt.AlignmentFlag.AlignLeft
        p.setFont(a)
        p.setPen(QColor(C['label3' if dim else 'label']))
        p.drawText(QRect(self.PAD, y, w, one + 2), flags, self.text())
        y += one + 2
        p.setFont(b)
        p.setPen(QColor(C['label3' if dim else 'label2']))
        for t, k in zip(self.lines, rest):
            p.drawText(QRect(self.PAD, y, w, k + 2), flags, t)
            y += k + 2


class Icon(QWidget):
    """'in': an arrow into a tray; 'warn': a triangle with an exclamation mark"""

    def __init__(self, kind, size=56, col='label2'):
        super().__init__()
        self.kind, self.col = kind, col
        self.setFixedSize(size, size)
        self._beat = QTimer(self)
        self._beat.setInterval(motion.FRAME)
        self._beat.timeout.connect(self.update)
        self.lively = False

    def showEvent(self, e):
        super().showEvent(e)
        if self.lively and not motion.still():
            self._beat.start()

    def hideEvent(self, e):
        super().hideEvent(e)
        self._beat.stop()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.scale(self.width() / 24, self.height() / 24)
        p.setPen(QPen(QColor(C[self.col]), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        if self.kind == 'warn':
            p.drawPolygon(QPointF(12, 4), QPointF(2.8, 20), QPointF(21.2, 20))
            p.drawLine(QPointF(12, 10), QPointF(12, 14.5))
            p.drawPoint(QPointF(12, 17.4))
            return
        import math
        import time
        d = math.sin(time.monotonic() * math.pi / .7) * 1.1 if self._beat.isActive() else 0
        p.drawPolyline(QPointF(4, 17), QPointF(4, 21), QPointF(20, 21), QPointF(20, 17))
        p.drawLine(QPointF(12, 3 + d), QPointF(12, 15 + d))
        p.drawPolyline(QPointF(7.5, 10.5 + d), QPointF(12, 15 + d), QPointF(16.5, 10.5 + d))


class _Frame(QWidget):
    """a dashed frame around what lies in it"""

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor('#5A5A5A'), 2, Qt.PenStyle.DashLine))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(2, 2, -2, -2), 12, 12)


def _middle(w, width, height=0):
    """w in the middle of a page, no wider than width"""
    page = QWidget()
    v = QVBoxLayout(page)
    v.setContentsMargins(16, 16, 16, 16)
    h = QHBoxLayout()
    w.setMaximumWidth(width)
    w.setMinimumHeight(height)
    h.addStretch(1)
    h.addWidget(w, 100)
    h.addStretch(1)
    v.addStretch(1)
    v.addLayout(h)
    v.addStretch(1)
    return page


def _center(v, w):
    v.addWidget(w, 0, Qt.AlignmentFlag.AlignHCenter)


def big(text, px=20):
    w = label(text, None, wrap=True)
    f = font(px)
    f.setWeight(QFont.Weight.DemiBold)
    w.setFont(f)
    w.setStyleSheet(f'font-size:{px}px;font-weight:600')
    return w


def role_box(role, fn):
    """light, dark, flat …: what some frames are. fn(role) hears of a change by the user"""
    b = QComboBox()
    for k in camera.ROLES:
        b.addItem(engine_text(camera.ROLE_VI[k]), k)
    b.setCurrentIndex(camera.ROLES.index(role))
    b.setAccessibleName(tr('Loại ảnh'))
    b.setMinimumHeight(28)
    b.activated.connect(lambda _: fn(b.currentData()))
    return b


class EntryView(QStackedWidget):
    """One of four: 'drop' (nothing yet), 'trouble' (it was given something it cannot use), 'scan' (reading), 'takes' (which set?)"""
    files = pyqtSignal()
    folder = pyqtSignal()
    stopped = pyqtSignal()
    picked = pyqtSignal(int, bool)             # a card, and whether it is to be added to those chosen already (Ctrl)
    cast = pyqtSignal(list, str)               # files, what the user says they are
    used = pyqtSignal()
    joined = pyqtSignal()
    NAMES = ('drop', 'scan', 'takes')

    def __init__(self):
        super().__init__()
        self.setObjectName('entry')
        self.setMinimumSize(320, 240)
        self.addWidget(self._drop())
        self.addWidget(self._scan())
        self.addWidget(self._takes())

    def _drop(self):
        f = _Frame()
        v = QVBoxLayout(f)
        v.setContentsMargins(24, 32, 24, 28)
        v.setSpacing(12)
        v.addStretch()
        self.d_icon, self.d_warn = Icon('in'), Icon('warn', 40, 'warn')
        _center(v, self.d_icon)
        _center(v, self.d_warn)
        self.d_title = big('')
        self.d_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(self.d_title)
        self.d_text = label('', 'secondary', wrap=True)
        self.d_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(self.d_text)
        self.d_more = label(tr('Kéo ảnh khác vào, hoặc'))
        self.d_more.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(self.d_more)
        self.b_files = QPushButton(tr('Chọn ảnh…'))
        self.b_files.setObjectName('primary')
        self.b_files.setMinimumSize(140, 34)
        self.b_files.clicked.connect(self.files)
        _center(v, self.b_files)
        self.b_folder = QPushButton(tr('Chọn cả thư mục…'))
        self.b_folder.setObjectName('link')
        self.b_folder.setCursor(Qt.CursorShape.PointingHandCursor)
        self.b_folder.clicked.connect(self.folder)
        _center(v, self.b_folder)
        w = label(tr('RAW, FITS, TIF, Dwarf 3, Seestar'), 'note', wrap=True)
        w.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(w)
        v.addStretch()
        return _middle(f, 620, 380)

    def _scan(self):
        f = QWidget()
        v = QVBoxLayout(f)
        v.setSpacing(12)
        row = QHBoxLayout()
        row.setSpacing(10)
        self.s_spin = motion.Spinner(20, 2.4)
        row.addWidget(self.s_spin)
        self.s_title = big('', 17)
        row.addWidget(self.s_title, 1)
        v.addLayout(row)
        self.s_bar = motion.Bar()
        self.s_bar.setAccessibleName(tr('Đọc ảnh'))
        v.addWidget(self.s_bar)
        row = QHBoxLayout()
        self.s_count = label('', 'secondary')
        row.addWidget(self.s_count, 1)
        self.b_stop = QPushButton(tr('Dừng'))
        self.b_stop.clicked.connect(self.stopped)
        row.addWidget(self.b_stop)
        v.addLayout(row)
        self.s_note = label('', 'note', wrap=True)
        v.addWidget(self.s_note)
        return _middle(f, 460)

    def _takes(self):
        self.t_body = QWidget()
        v = QVBoxLayout(self.t_body)
        v.setContentsMargins(24, 24, 24, 24)
        v.setSpacing(14)
        v.addStretch(1)
        self.t_title = big('')
        v.addWidget(self.t_title)
        self.b_side = QPushButton('')
        self.b_side.setObjectName('link')
        self.b_side.setCursor(Qt.CursorShape.PointingHandCursor)
        self.b_side.clicked.connect(lambda: self.widget(2).ensureWidgetVisible(self.t_side))
        v.addWidget(self.b_side, 0, Qt.AlignmentFlag.AlignLeft)
        box = QWidget()
        self.t_grid = QGridLayout(box)
        self.t_grid.setContentsMargins(0, 0, 0, 0)
        self.t_grid.setSpacing(12)
        v.addWidget(box)
        self.t_note = label('', 'note', wrap=True)
        v.addWidget(self.t_note)
        self.b_join = QPushButton('')
        self.b_join.setObjectName('link')
        self.b_join.setCursor(Qt.CursorShape.PointingHandCursor)
        self.b_join.clicked.connect(self.joined)
        v.addWidget(self.b_join, 0, Qt.AlignmentFlag.AlignLeft)
        self.t_side = QWidget()
        s = QVBoxLayout(self.t_side)
        s.setContentsMargins(0, 8, 0, 0)
        s.setSpacing(6)
        head = label(tr('Dark, flat trong thư mục này'))
        head.setStyleSheet('font-weight:600')
        s.addWidget(head)
        s.addWidget(label(tr('Dùng cho các lượt cùng máy. Dark app tự nhận thì phải cùng giờ phơi và ISO.'), 'note', wrap=True))
        self.t_rows = QGridLayout()
        self.t_rows.setHorizontalSpacing(12)
        self.t_rows.setVerticalSpacing(6)
        self.t_rows.setColumnStretch(1, 1)
        s.addLayout(self.t_rows)
        v.addWidget(self.t_side)
        v.addStretch(2)
        self.t_cards, self._cols = [], 0
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.Shape.NoFrame)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        sc.setWidget(self.t_body)
        return sc

    # ---------- what the pages say
    def show_drop(self, title='', text=''):
        """title: what was wrong with the last thing dropped"""
        self.d_icon.setVisible(not title)
        self.d_warn.setVisible(bool(title))
        self.d_more.setVisible(bool(title))
        self.d_title.setText(title or tr('Kéo ảnh vào đây'))
        self.d_text.setText(text or tr('hoặc'))
        self.setCurrentIndex(0)

    def show_scan(self, name, dropped=''):
        self.s_title.setText(tr('Đang đọc {name}').format(name=name))
        self.s_note.setText(tr('Đã bỏ lần đọc {name}.').format(name=dropped) if dropped else '')
        self.tell_scan(0, 0)
        self.setCurrentIndex(1)

    def tell_scan(self, done, all_):
        self.s_bar.set(done / all_ if done < all_ else None)
        self.s_count.setText(tr('Đang tìm ảnh…') if not all_ else tr('Đã đọc {n} / {m} ảnh').format(n=done, m=all_) if done < all_ else
                             tr('Đã đọc {n} ảnh, đang tách lượt chụp…').format(n=all_))

    def show_takes(self, title, cards, at, note, join, side=()):
        """cards: [(name, [lines], QImage)]; at: the ones marked; join: text of the way out, '' = there is none;
        side: darks, flats and the like, [(text, role, files)]"""
        for c in self.t_cards:
            self.t_grid.removeWidget(c)
            c.setParent(None)
            c.deleteLater()
        self.t_cards = []
        for i, (name, lines, img) in enumerate(cards):
            c = PicCard(name, lines, img, .75, 17)
            c.clicked.connect(lambda _=False, i=i: self.picked.emit(i, bool(QApplication.keyboardModifiers() & Qt.KeyboardModifier.ControlModifier)))
            c.chosen.connect(self.used)
            self.t_cards.append(c)
        self.mark(at)
        while self.t_rows.count():
            w = self.t_rows.takeAt(0).widget()
            w.setParent(None)
            w.deleteLater()
        for i, (text, role, files) in enumerate(side):
            self.t_rows.addWidget(role_box(role, lambda k, f=files: self.cast.emit(f, k)), i, 0)
            self.t_rows.addWidget(label(text, wrap=True), i, 1)
        self.t_side.setVisible(bool(side))
        got = ', '.join(f'{sum(len(f) for _, r, f in side if r == k)} {k}' for k in camera.ROLES[1:-1] if any(r == k for _, r, _ in side))
        self.b_side.setText(tr('Có {what}, xem cuối trang').format(what=got))
        self.b_side.setVisible(bool(got))
        self.t_title.setText(title)
        self.t_note.setText(note)
        self.t_note.setVisible(bool(note))
        self.b_join.setText(join)
        self.b_join.setVisible(bool(join))
        self._cols = 0
        self._lay_cards()
        self.setCurrentIndex(2)

    def mark(self, at):
        for i, c in enumerate(self.t_cards):
            c.setChecked(i in at)

    def _lay_cards(self):
        n = len(self.t_cards)
        if not n:
            return
        room = min(self.width() - 48, 860)
        cols = max(1, min(n, room // 190))
        if n in (4, 6) and cols in (3, 5) and n % cols:
            cols = n // 2 if n // 2 <= cols else cols
        if cols == self._cols:
            return
        self._cols = cols
        for c in self.t_cards:
            self.t_grid.removeWidget(c)
        for i, c in enumerate(self.t_cards):
            self.t_grid.addWidget(c, i // cols, i % cols, Qt.AlignmentFlag.AlignTop)
            c.setMaximumWidth(280)
            c.peers = self.t_cards[i // cols * cols:i // cols * cols + cols]
        for k in range(self.t_grid.columnCount()):
            self.t_grid.setColumnStretch(k, int(k < cols))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._lay_cards()


class DropCover(QWidget):
    """over the middle of the window while something is held above it"""

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        v = QVBoxLayout(self)
        v.addStretch()
        i = Icon('in', 64, 'accent')
        i.lively = True
        _center(v, i)
        self.text = big(tr('Thả để nhập'))
        self.text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        v.addWidget(self.text)
        v.addStretch()
        self.hide()

    def cover(self, on):
        if on:
            self.setGeometry(self.parentWidget().rect())
            self.raise_()
        self.setVisible(on)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(12, 12, -12, -12)
        p.setBrush(QColor(34, 38, 68, 225))
        p.setPen(QPen(QColor(C['accent']), 3, Qt.PenStyle.DashLine))
        p.drawRoundedRect(r, 12, 12)
