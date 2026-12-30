"""The frames of a set in the middle of the window, as a photo library shows them: a grid of pictures with what the camera wrote about each,
a tick on those to be stacked and a word on those that look spoilt; one frame large with the others in a strip below it."""
from pathlib import Path

from PyQt6.QtCore import QAbstractListModel, QItemSelectionModel, QModelIndex, QPoint, QPointF, QRect, QRectF, QSize, Qt, QThread, QTimer, pyqtSignal
from PyQt6.QtGui import QActionGroup, QColor, QFont, QFontMetrics, QImage, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import (QAbstractItemView, QCheckBox, QHBoxLayout, QListView, QMenu, QPushButton, QSpinBox, QStyle, QStyledItemDelegate,
                             QVBoxLayout, QWidget)

from .common import Worker, _dur, label, seg
from .i18n import tr
from .landbrush import brighter, first_look
from .theme import C, font
from .widgets import ElidedLabel, ImageViewer

LEAST = 3                       # fewer frames are no stack
KEEP = 400                      # pictures of cells kept ready to paint
SIZES = 150, 208, 320           # width of a cell, about: small, middle, large
NARROW = 640                    # px, below this the buttons take two rows
WORDS = {'broken': tr('File hỏng'), 'light': tr('Ánh sáng lạ'), 'few': tr('Ít sao, có thể do mây'), 'soft': tr('Sao to, có thể mất nét'),
         'long': tr('Sao kéo dài, có thể bị rung'), 'set': tr('Khác thông số')}


def shutter(s):
    """an exposure as cameras write it"""
    s = float(s or 0)
    return '' if s <= 0 else f'1/{round(1 / s)} s' if s < .3 else f'{round(s, 1):g} s'


def facts(e):
    """what the camera wrote about a frame, in one line"""
    return '  '.join(x for x in (shutter(e.get('exposure')), f"ISO {int(e['iso'])}" if e.get('iso') else '',
                                 f"f/{round(float(e['fnumber']), 1):g}" if e.get('fnumber') else '',
                                 f"{round(float(e['focal'])):d} mm" if e.get('focal') else '') if x)


def _roomy(group):
    """the parts of a segmented control as wide as their words, also when they are marked (bold)"""
    for b in group.buttons():
        b.setMinimumWidth(QFontMetrics(font(13, QFont.Weight.DemiBold)).horizontalAdvance(b.text()) + 24)


MOVED = tr('Máy lệch từ tấm này')


class Checker(QThread):
    """reads every frame once: first the thumbnails, for something to look at, then each frame with care"""
    thumb = pyqtSignal(str, object)              # file, QImage
    seen = pyqtSignal(str, object)               # file, framecheck.look()
    turned = pyqtSignal(object)                  # framecheck.moved()
    judged = pyqtSignal(object)                  # framecheck.judge()

    def __init__(self, frames, looks, first=()):
        super().__init__()
        self.frames, self.looks, self.first, self._stop = frames, dict(looks), set(first), False

    def stop(self):
        self._stop = True

    def run(self):
        import os
        from concurrent.futures import ThreadPoolExecutor

        from .. import framecheck
        from .pages.start import tiny
        todo = [f for f, _, _ in self.frames if f not in self.looks]
        todo.sort(key=lambda f: f not in self.first)

        def do(fn, f):
            if self._stop:
                return f, None
            try:
                return f, fn(f)
            except Exception:  # noqa: BLE001 - a broken file has no picture; judge() says so
                return f, None
        with ThreadPoolExecutor(max(1, min(4, (os.cpu_count() or 2) - 2))) as pool:
            for f, img in pool.map(lambda f: do(tiny, f), todo):
                if img is not None and not self._stop:
                    self.thumb.emit(f, img)
            for f, q in pool.map(lambda f: do(framecheck.look, f), todo):
                if q is not None and not self._stop:
                    self.looks[f] = q
                    self.seen.emit(f, q)
        if not self._stop:
            self.turned.emit(framecheck.moved(self.frames, self.looks, lambda: self._stop))
            out = framecheck.judge(self.frames, self.looks, lambda: self._stop)
            if not self._stop:
                self.judged.emit(out)


class _Model(QAbstractListModel):
    def __init__(self, own):
        super().__init__(own)
        self.own, self.rows = own, []            # places in own.frames

    def rowCount(self, _at=QModelIndex()):
        return len(self.rows)

    def data(self, at, role=Qt.ItemDataRole.DisplayRole):
        if not at.isValid() or at.row() >= len(self.rows):
            return None
        f, t, e = self.own.frames[self.rows[at.row()]]
        if role == Qt.ItemDataRole.DisplayRole:
            return Path(f).name
        if role == Qt.ItemDataRole.CheckStateRole:
            return Qt.CheckState.Checked if f in self.own.used else Qt.CheckState.Unchecked
        if role in (Qt.ItemDataRole.ToolTipRole, Qt.ItemDataRole.AccessibleDescriptionRole):
            return '\n'.join(x for x in (Path(f).name, f'{t:%d/%m/%Y %H:%M:%S}' if t else '', facts(e), self.own.word(f)) if x)
        return None

    def show(self, rows):
        self.beginResetModel()
        self.rows = rows
        self.endResetModel()

    def touch(self):
        if self.rows:
            self.dataChanged.emit(self.index(0), self.index(len(self.rows) - 1))


class _Cell(QStyledItemDelegate):
    """picture, tick, warning, name and time, what the camera wrote"""
    LINE = 18

    def __init__(self, own):
        super().__init__(own)
        self.own = own

    def sizeHint(self, _o, _at):
        w = self.own.cell
        return QSize(w, round((w - 16) * 2 / 3) + 16 + (self.LINE if self.own.large else 2 * self.LINE + 4))

    @staticmethod
    def box(rect):
        """where the tick is; the place to press is a little larger"""
        return QRect(rect.x() + 14, rect.y() + 14, 20, 20)

    def paint(self, p, o, at):
        own = self.own
        f, t, e = own.frames[own.model.rows[at.row()]]
        on, why, r = f in own.used, own.word(f, not own.large), QRectF(o.rect).adjusted(2, 2, -2, -2)
        p.save()
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        marked = bool(o.state & QStyle.StateFlag.State_Selected)
        if marked or o.state & QStyle.StateFlag.State_MouseOver:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(C['bg.hover' if marked else 'bg.panel']))
            p.drawRoundedRect(r, 6, 6)
        if at == own.view.currentIndex():
            p.setPen(QPen(QColor(C['accent']), 2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(r.adjusted(1, 1, -1, -1), 6, 6)
        pic = QRectF(r.x() + 6, r.y() + 6, r.width() - 12, (r.width() - 12) * 2 / 3)
        p.fillRect(pic, QColor(C['bg.window']))
        pix = own.pixmap(f)
        if pix is not None:
            k = min(pic.width() / pix.width(), pic.height() / pix.height())
            w, h = pix.width() * k, pix.height() * k
            p.setOpacity(1 if on else .5)
            p.drawPixmap(QRectF(pic.center().x() - w / 2, pic.center().y() - h / 2, w, h), pix, QRectF(pix.rect()))
            p.setOpacity(1)
        b = QRectF(self.box(o.rect))
        p.setPen(QPen(QColor(C['accent'] if on else C['label2']), 1.5))
        p.setBrush(QColor(C['accent.fill']) if on else QColor(24, 24, 24, 170))
        p.drawRoundedRect(b, 4, 4)
        if on:
            p.setPen(QPen(QColor('#FFFFFF'), 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.drawPolyline([QPointF(b.x() + x, b.y() + y) for x, y in ((5, 10.5), (8.5, 14), (15, 6.5))])
        x, w = int(r.x() + 8), int(r.width() - 16)
        if why:
            strip = QRectF(pic.x(), pic.bottom() - 22, pic.width(), 22)
            p.fillRect(strip, QColor(24, 24, 24, 215))
            p.setPen(QColor(C['warn']))
            p.setFont(font(12))
            text = '\u26a0\ufe0e ' + why
            p.drawText(strip.adjusted(6, 0, -6, 0), Qt.AlignmentFlag.AlignVCenter, p.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, int(strip.width()) - 12))
        y = int(pic.bottom() + 3)
        p.setFont(font(12))
        m = p.fontMetrics()
        clock = f'{t:%H:%M:%S}' if t and not own.large else ''            # in the strip there is room for the name alone
        cw = m.horizontalAdvance(clock)
        p.setPen(QColor(C['label2']))
        p.drawText(QRect(x + w - cw, y, cw + 1, self.LINE), Qt.AlignmentFlag.AlignVCenter, clock)
        p.setPen(QColor(C['label'] if on else C['label2']))
        p.drawText(QRect(x, y, w - cw - 8, self.LINE), Qt.AlignmentFlag.AlignVCenter, m.elidedText(Path(f).name, Qt.TextElideMode.ElideMiddle, w - cw - 8))
        if not own.large:
            p.setPen(QColor(C['label2']))
            p.drawText(QRect(x, y + self.LINE, w, self.LINE), Qt.AlignmentFlag.AlignVCenter, m.elidedText(facts(e), Qt.TextElideMode.ElideRight, w))
        p.restore()


class _View(QListView):
    """Space: use or leave out the marked frames. Enter: one frame large, Esc: the grid again"""
    ticked = pyqtSignal(int)                     # a row whose tick was pressed
    opened = pyqtSignal(bool)
    space = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.keep = None                         # the frame that was at the top before the size changed
        self._still = QTimer(self)
        self._still.setSingleShot(True)
        self._still.setInterval(80)
        self._still.timeout.connect(self._back)

    def resizeEvent(self, e):
        if self.keep is None and self.isWrapping():
            box = self.visualRect(self.model().index(0, 0))
            at = self.indexAt(QPoint(box.width() // 2, box.height() // 3))
            self.keep = at.row() if at.isValid() else None
        super().resizeEvent(e)
        self._still.start()

    def _back(self):
        """another number of frames in a row moves them all: go on showing the same ones"""
        at, self.keep = self.keep, None
        if at is not None and self.isWrapping() and at < self.model().rowCount():
            self.scrollTo(self.model().index(at, 0), QAbstractItemView.ScrollHint.PositionAtTop)

    def _on_tick(self, e):
        at = self.indexAt(e.position().toPoint())
        return at if at.isValid() and _Cell.box(self.visualRect(at)).adjusted(-8, -8, 8, 8).contains(e.position().toPoint()) else None

    def mousePressEvent(self, e):
        at = self._on_tick(e) if e.button() == Qt.MouseButton.LeftButton else None
        if at is None:
            return super().mousePressEvent(e)
        if not self.selectionModel().isSelected(at):
            self.selectionModel().setCurrentIndex(at, QItemSelectionModel.SelectionFlag.ClearAndSelect)
        self.ticked.emit(at.row())

    def mouseDoubleClickEvent(self, e):
        if self._on_tick(e) is not None:
            return self.mousePressEvent(e)
        if e.button() == Qt.MouseButton.LeftButton and self.indexAt(e.position().toPoint()).isValid():
            self.opened.emit(True)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Space:
            self.space.emit()
        elif e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.opened.emit(True)
        elif e.key() == Qt.Key.Key_Escape:
            self.opened.emit(False)
        else:
            super().keyPressEvent(e)


class FrameGrid(QWidget):
    """frames: [(file, time or None, EXIF)] in the order of shooting; used: the files that will be stacked. The page that owns it is told
    of every change; it reads the files on a thread of its own, once per file as long as the window is open"""
    changed = pyqtSignal(object)                 # the files to use, a set
    noted = pyqtSignal()                         # how far the check is, or what it found
    left = pyqtSignal()                          # back to the picture

    def __init__(self):
        super().__init__()
        self.setObjectName('frameGrid')
        self.frames, self.used, self.notes, self.jumps = [], set(), {}, set()     # jumps: from these frames on the camera points elsewhere
        self.looks, self.thumbs, self._pix = {}, {}, {}
        self.cell, self.large, self.job, self._work, self.judged = SIZES[1], False, None, [], False
        self.least, self.order, self.light = SIZES[1], 0, False          # the choices of the menu 'Hiển thị'
        self.model = _Model(self)
        self.setMinimumSize(320, 240)
        v = QVBoxLayout(self)
        v.setContentsMargins(12, 10, 12, 10)
        v.setSpacing(8)
        self.narrow = self.low = False               # the buttons above, the line below on rows of their own
        v.addLayout(self._top())
        self.viewer = ImageViewer()
        self.viewer.hide()
        v.addWidget(self.viewer, 1)
        self.one = QWidget()
        h = QHBoxLayout(self.one)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(12)
        self.c_one = QCheckBox(tr('Dùng tấm này'))
        self.c_one.clicked.connect(lambda on: self._set([self._at()], on) if self._at() is not None else None)
        self.o_text = ElidedLabel('', 'secondary')
        h.addWidget(self.c_one)
        h.addWidget(self.o_text, 1)
        self.one.hide()
        v.addWidget(self.one)
        self.view = _View()
        self.view.setObjectName('frames')
        self.view.setAccessibleName(tr('Danh sách ảnh'))
        self.view.setModel(self.model)
        self.view.setItemDelegate(_Cell(self))
        self.view.setViewMode(QListView.ViewMode.IconMode)
        self.view.setResizeMode(QListView.ResizeMode.Adjust)
        self.view.setMovement(QListView.Movement.Static)
        self.view.setUniformItemSizes(True)
        self.view.setMouseTracking(True)
        self.view.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.view.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.view.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.view.setStyleSheet(f"QListView#frames{{background:{C['bg.viewer']};border:none}}")
        self.view.ticked.connect(self._pressed)
        self.view.space.connect(lambda: self._flip(self._at()))
        self.view.opened.connect(self.open_one)
        self.view.selectionModel().currentChanged.connect(lambda *_: self._moved())
        self.view.selectionModel().selectionChanged.connect(lambda *_: self._tell())
        v.addWidget(self.view, 1)
        self.none = label('', 'secondary', wrap=True)
        self.none.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.none.hide()
        v.addWidget(self.none, 1)
        v.addLayout(self._bottom())
        self._wait = QTimer(self, singleShot=True, interval=90)
        self._wait.timeout.connect(self._look)
        self._draw = QTimer(self, singleShot=True, interval=60)
        self._draw.timeout.connect(self.view.viewport().update)

    def _top(self):
        rows = QVBoxLayout()
        rows.setSpacing(8)
        row = QHBoxLayout()
        row.setSpacing(8)
        box, self.g_part = seg([tr('Tất cả'), tr('Đang dùng'), tr('Nên xem lại')])
        self.g_part.idClicked.connect(lambda _i: self._sift())
        row.addWidget(box)
        row.addStretch(1)
        self.w_how = QWidget()
        one, self.r_top, self.r_top2 = row, row, QHBoxLayout()
        row = QHBoxLayout(self.w_how)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        self.b_view = QPushButton(tr('Hiển thị'))
        self.m_view = QMenu(self.b_view)
        self.a_order = self._choices((tr('Xếp theo giờ chụp'), tr('Xếp theo tên'), tr('Xếp theo thông số')), 0, self._sort)
        self.a_size = self._choices((tr('Ảnh nhỏ'), tr('Ảnh vừa'), tr('Ảnh lớn')), 1, self._resized)
        self.a_light = self.m_view.addAction(tr('Làm sáng để dễ xem'))
        self.a_light.setCheckable(True)
        self.a_light.toggled.connect(self._lighten)
        self.b_view.setMenu(self.m_view)
        row.addWidget(self.b_view)
        box, self.g_how = seg([tr('Lưới'), tr('Một ảnh')])
        self.g_how.idClicked.connect(lambda i: self.open_one(i == 1))
        row.addWidget(box)
        self.b_left = QPushButton(tr('Về ảnh đang tô'))
        self.b_left.clicked.connect(self.left)
        self.b_left.hide()
        row.addWidget(self.b_left)
        one.addWidget(self.w_how)
        rows.addLayout(one)
        rows.addLayout(self.r_top2)
        return rows

    def _choices(self, names, on, then):
        """entries of the menu of which one is ticked"""
        group = QActionGroup(self)
        for i, name in enumerate(names):
            a = self.m_view.addAction(name)
            a.setCheckable(True)
            a.setChecked(i == on)
            a.triggered.connect(lambda _=False, i=i: then(i))
            group.addAction(a)
        self.m_view.addSeparator()
        return group.actions()

    def _bottom(self):
        rows, self.r_low, row = QVBoxLayout(), QHBoxLayout(), QHBoxLayout()
        rows.setSpacing(6)
        rows.addLayout(self.r_low)
        rows.addLayout(row)
        row.setSpacing(8)
        self.r_low2 = row
        self.told = ElidedLabel('', 'secondary')
        row.addWidget(self.told, 1)
        self.s_n = QSpinBox()
        self.s_n.setAccessibleName(tr('Số tấm muốn lấy'))
        self.s_n.setSuffix(' ' + tr('tấm'))
        self.b_run = QPushButton(tr('Lấy từ tấm đang chọn'))
        self.b_run.setToolTip(tr('Lấy các tấm chụp liền nhau, từ tấm đang chọn'))
        self.b_run.clicked.connect(lambda: self.take_run(self.s_n.value()))
        row.addWidget(self.s_n)
        row.addWidget(self.b_run)
        self.b_quick = QPushButton(tr('Chọn nhanh'))
        self.m_quick = QMenu(self.b_quick)
        self.a_all = self.m_quick.addAction(tr('Dùng hết'), lambda: self._set(range(len(self.frames)), True))
        self.a_none = self.m_quick.addAction(tr('Bỏ hết'), lambda: self._set(range(len(self.frames)), False))
        self.m_quick.addSeparator()
        self.a_on = self.m_quick.addAction(tr('Dùng các tấm đang bôi đen'), lambda: self._set(self._marked(), True))
        self.a_off = self.m_quick.addAction(tr('Bỏ các tấm đang bôi đen'), lambda: self._set(self._marked(), False))
        self.m_quick.addSeparator()
        self.a_bad = self.m_quick.addAction('', self.drop_noted)
        self.b_quick.setMenu(self.m_quick)
        row.addWidget(self.b_quick)
        self.b_bad = QPushButton()
        self.b_bad.clicked.connect(self.drop_noted)
        self.b_bad.hide()
        row.addWidget(self.b_bad)
        return rows

    # ---------- what is shown
    def open(self, frames, used, part=30):
        """another set, or the same one with other frames in use"""
        new = [f for f, _, _ in frames] != [f for f, _, _ in self.frames]
        moved, self.used = self.used != set(used), set(used)          # chosen on the page, not here
        if new:
            self.halt()
            self.frames, self.notes, self.jumps, self._pix, self.judged = list(frames), {}, set(), {}, False
            names = {f for f, _, _ in frames}
            self.looks, self.thumbs = ({k: q for k, q in d.items() if k in names} for d in (self.looks, self.thumbs))
            self.s_n.setRange(min(LEAST, len(frames)), len(frames))
            self.s_n.setValue(min(part, len(frames)))
            self.g_part.button(0).setChecked(True)
            self.open_one(False)
            self._sift()
        else:
            self._sift(keep=True)
        if not self.judged and not self.busy():
            self._check()
        if new or moved:
            self.go_used()

    def close_set(self):
        self.halt()
        self.frames, self.used, self.notes, self.jumps, self.thumbs, self._pix = [], set(), {}, set(), {}, {}
        self.looks = {}
        self.model.show([])
        self.viewer.set_images(None, None)

    def go_used(self):
        """the first frame in use comes into view"""
        i = next((r for r, k in enumerate(self.model.rows) if self.frames[k][0] in self.used), 0)
        if self.model.rows:
            self.view.selectionModel().setCurrentIndex(self.model.index(i), QItemSelectionModel.SelectionFlag.ClearAndSelect)
            self._to_current(QAbstractItemView.ScrollHint.PositionAtTop)

    def _to_current(self, how):
        """once the cells are in their places"""
        def go():
            if self.view.currentIndex().isValid():
                self.view.scrollTo(self.view.currentIndex(), how)
                self.view.keep = None
        QTimer.singleShot(0, go)

    def _sift(self, keep=False):
        """the frames of the chosen part, in the chosen order; the current one stays current when it is among them"""
        at, part, how = self._at(), self.g_part.checkedId(), self.order
        rows = [i for i, (f, _, _) in enumerate(self.frames) if part == 0 or (f in self.used if part == 1 else f in self.notes)]
        if keep and part == 1 and self.isVisible():
            rows = sorted(set(rows) | set(self.model.rows))      # a frame just left out does not vanish under the pointer
        if how == 1:
            rows.sort(key=lambda i: Path(self.frames[i][0]).name.lower())
        elif how == 2:
            rows.sort(key=lambda i: tuple(float(self.frames[i][2].get(k) or 0) for k in ('exposure', 'iso', 'fnumber', 'focal')))
        if rows != self.model.rows:
            y = self.view.verticalScrollBar().value()
            self.model.show(rows)
            if rows:
                i = rows.index(at) if at in rows else 0
                self.view.selectionModel().setCurrentIndex(self.model.index(i), QItemSelectionModel.SelectionFlag.ClearAndSelect)
            self.view.verticalScrollBar().setValue(y)
        else:
            self.model.touch()
        self.view.setVisible(bool(rows))
        self.none.setVisible(not rows)
        self.none.setText(tr('Không thấy tấm lỗi.') if part == 2 and not self.busy() else tr('App đang soi từng tấm…') if part == 2 else
                          tr('Chưa chọn tấm nào.'))
        self._tell()

    def _tell(self):
        n, all_, bad = len(self.used), len(self.frames), len(self.notes)
        for i, text in enumerate((tr('Tất cả {n}').format(n=all_), tr('Đang dùng {n}').format(n=n), tr('Nên xem lại {n}').format(n=bad) if self.judged else tr('Nên xem lại'))):
            self.g_part.button(i).setText(text)
        for g in (self.g_part, self.g_how):                 # again and again: the style sheet takes it back when it is applied
            _roomy(g)
        light = sum(float(e.get('exposure') or 0) for f, _, e in self.frames if f in self.used)
        self.told.setText(tr('Cần ít nhất {n} tấm để ghép.').format(n=LEAST) if n < min(LEAST, all_) else
                          tr('Tổng phơi {t}').format(t=_dur(light)) if light else '')
        both = sum(f in self.used for f in self.notes)
        for b in (self.b_bad, self.a_bad):
            b.setText(tr('Bỏ {n} tấm nên xem lại').format(n=both))
            b.setVisible(both > 0)
        self._fold()
        some = len(self.view.selectionModel().selectedIndexes()) > 0
        self.a_on.setEnabled(some)
        self.a_off.setEnabled(some)
        i = self._at()
        if i is not None:
            f, t, e = self.frames[i]
            why = self.word(f)
            self.c_one.setChecked(f in self.used)
            self.o_text.setText('   '.join(x for x in (Path(f).name, f'{t:%H:%M:%S}' if t else '', facts(e), '\u26a0\ufe0e ' + why if why else '') if x))

    def _sort(self, i):
        self.order = i
        self._sift()
        self._to_current(QAbstractItemView.ScrollHint.PositionAtCenter)

    def _resized(self, i):
        self.least = SIZES[i]
        self._fit()
        self._to_current(QAbstractItemView.ScrollHint.PositionAtCenter)

    def _fit(self):
        """the cells fill the width: as many in a row as there is room for"""
        if not self.large:
            wide = self.view.width() - self.view.verticalScrollBar().sizeHint().width() - 6
            cell = max(SIZES[0], wide // max(1, round(wide / self.least)))
            if cell != self.cell:
                self.cell = cell
                self.view.doItemsLayout()

    def _lighten(self, on):
        """for the eye only: a dark preview hides a passing cloud"""
        self.light, self._pix = on, {}
        self.view.viewport().update()
        self.viewer.setProperty('file', None)
        self._look()

    def _fold(self):
        """what does not fit beside the rest gets a row of its own"""
        room, narrow = self.width() - 24, self.width() < NARROW
        if narrow != self.narrow:
            self.narrow = narrow
            (self.r_top if narrow else self.r_top2).removeWidget(self.w_how)
            self.r_top2.addWidget(self.w_how, 0, Qt.AlignmentFlag.AlignLeft) if narrow else self.r_top.addWidget(self.w_how)
        need = sum(b.sizeHint().width() + 8 for b in (self.s_n, self.b_run, self.b_quick))
        more = self.b_bad.sizeHint().width() + 8 if self.a_bad.isVisible() else 0
        self.b_bad.setVisible(more > 0 and need + more <= room)          # it is in the menu too
        text = self.told.fontMetrics().horizontalAdvance(self.told.fullText()) + 8
        low = need + more * (not self.b_bad.isHidden()) + text > room
        if low != self.low:
            self.low = low
            (self.r_low2 if low else self.r_low).removeWidget(self.told)
            self.r_low.addWidget(self.told, 1) if low else self.r_low2.insertWidget(0, self.told, 1)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._fold()
        QTimer.singleShot(0, self._fit)

    def open_one(self, on):
        """one frame large and the others in a strip, or the grid"""
        on = on and bool(self.model.rows)
        self.g_how.button(1 if on else 0).setChecked(True)
        if on == self.large:
            return
        self.large = on
        self.viewer.setVisible(on)
        self.one.setVisible(on)
        for a in self.a_size:
            a.setEnabled(not on)
        self.view.setWrapping(not on)
        self.cell = SIZES[0]
        bar = self.view.horizontalScrollBar().sizeHint().height()
        high = self.view.itemDelegate().sizeHint(None, None).height() + bar + 4
        self.view.setMinimumHeight(high if on else 0)
        self.view.setMaximumHeight(high if on else 16777215)
        self.view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff if on else Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.view.doItemsLayout()
        QTimer.singleShot(0, self._fit)
        self._to_current(QAbstractItemView.ScrollHint.PositionAtCenter)
        self.view.setFocus()
        if on:
            self._look()

    # ---------- ticks
    def _at(self):
        r = self.view.currentIndex().row()
        return self.model.rows[r] if 0 <= r < len(self.model.rows) else None

    def _marked(self):
        return [self.model.rows[x.row()] for x in self.view.selectionModel().selectedIndexes()]

    def _pressed(self, row):
        self._flip(self.model.rows[row])

    def _flip(self, i):
        """frame i and those marked together with it"""
        if i is not None:
            some = self._marked()
            self._set(some if i in some else [i], self.frames[i][0] not in self.used)

    def _set(self, which, on):
        names = {self.frames[i][0] for i in which}
        self._use(self.used | names if on else self.used - names)

    def _use(self, used):
        if used != self.used:
            self.used = used
            self._sift(keep=True)
            self.changed.emit(set(used))

    def take_run(self, n):
        """n frames in a row as they were shot, from the current one, and no others"""
        at = min(self._at() or 0, len(self.frames) - n)
        self._use({f for f, _, _ in self.frames[at:at + n]})

    def drop_noted(self):
        self._use({f for f in self.used if f not in self.notes})

    # ---------- the pictures
    def pixmap(self, f):
        p = self._pix.get(f)
        if p is None:
            q = self.looks.get(f)
            img = QImage.fromData(q['small']) if q and q['small'] else self.thumbs.get(f)
            if img is None or img.isNull():
                return None
            if len(self._pix) > KEEP:
                for k in list(self._pix)[:KEEP // 2]:
                    del self._pix[k]
            p = self._pix[f] = QPixmap.fromImage(brighter(img) if self.light else img)
        return p

    def word(self, f, all_=True):
        """what is to be said of a frame; the first thing only where there is no room"""
        why = [WORDS[w] for w in self.notes.get(f, ())] + ([MOVED] if f in self.jumps else [])
        return ', '.join(why if all_ else why[-1:] if f in self.jumps else why[:1])

    def busy(self):
        return self.job is not None

    def progress(self):
        """(frames looked at, all of them)"""
        return len(self.looks), len(self.frames)

    def _check(self):
        if not self.frames:
            return
        j = self.job = Checker(self.frames, self.looks, self.used)

        def got(f, q, where):
            if j is self.job:
                where[f] = q
                self._pix.pop(f, None)
                if not self._draw.isActive():
                    self._draw.start()
                if where is self.looks and (len(self.looks) % 5 == 0 or len(self.looks) == len(self.frames)):
                    self.noted.emit()

        def turned(out):
            if j is self.job:
                self.jumps = set(out)
                self.view.viewport().update()
                self.noted.emit()

        def judged(out):
            if j is self.job:
                self.job, self.notes, self.judged = None, out, True
                self._sift(keep=True)
                self.noted.emit()
        j.thumb.connect(lambda f, img: got(f, img, self.thumbs))
        j.seen.connect(lambda f, q: got(f, q, self.looks))
        j.turned.connect(turned)
        j.judged.connect(judged)
        j.finished.connect(lambda: j in self._work and self._work.remove(j))
        self._work.append(j)
        j.start(QThread.Priority.LowPriority)

    def halt(self):
        """what is being read is of no use any more"""
        if self.job:
            self.job.stop()
        self.job = None

    def wait(self):
        """a thread must not outlive the window"""
        self.halt()
        for w in list(self._work):
            w.stop()
            w.wait(15000)

    def _moved(self):
        self._tell()
        if self.large:
            self._wait.start()

    def _look(self):
        """the current frame large: its small picture at once, the one the camera made as soon as it is read"""
        i = self._at()
        if i is None or not self.large:
            return
        f = self.frames[i][0]
        if self.viewer.property('file') == f and self.viewer.after is not None:
            return
        self.viewer.setProperty('file', f)
        p = self.pixmap(f)
        self.viewer.set_images(p.toImage() if p is not None else None, None)
        w = Worker(lambda f, light=self.light: (lambda a: brighter(a) if light and a is not None else a)(first_look(f)), f)

        def done(img):
            if self.viewer.property('file') == f and img is not None:
                self.viewer.set_images(img, None, unit=1)
        w.done.connect(done)
        w.failed.connect(lambda _m: None)
        w.finished.connect(lambda: w in self._work and self._work.remove(w))
        self._work.append(w)
        w.start()
