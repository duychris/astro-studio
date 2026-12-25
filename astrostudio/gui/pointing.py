"""One press on a thing in the picture paints the whole thing: a tree, a tent, a galaxy. The AI model of gui/models.py outlines it, the
land brush of the viewer takes it as one step (undo gives it back). The same few buttons stand beside every brush of the app.

With the eraser in hand the press wipes the whole thing. The model has up to three sizes to offer (a window, the house, the street):
'Nhỏ hơn' and 'Lớn hơn' change to the next one."""
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QPushButton

from .i18n import tr


class Pointer(QObject):
    said = pyqtSignal(str)                           # what to tell the user; '' = nothing any more

    def __init__(self, viewer, models, picture):
        """picture: () -> the QImage the model looks at, as large a part of the scene as the viewer shows"""
        super().__init__()
        self.viewer, self.models, self._picture = viewer, models, picture
        self._key, self._found, self._i, self._own, self._pick, self._none, self._image, self._open = None, [], 0, False, None, None, None, False
        self.tap = QPushButton(tr('Khoanh cả vật'))
        self.tap.setCheckable(True)
        self.tap.setToolTip(tr('Bấm một cái lên cây, lều, tinh vân… là AI tô cả vật đó. Đang cầm Tẩy thì xoá cả vật.'))
        self.tap.clicked.connect(self._toggled)
        self.less, self.more = QPushButton(tr('Nhỏ hơn')), QPushButton(tr('Lớn hơn'))
        self.less.setToolTip(tr('AI khoanh rộng quá: lấy vật nhỏ hơn ở chỗ vừa bấm'))
        self.more.setToolTip(tr('AI khoanh hẹp quá: lấy vật lớn hơn ở chỗ vừa bấm'))
        self.less.clicked.connect(lambda: self._other(-1))
        self.more.clicked.connect(lambda: self._other(1))
        self.buttons = self.tap, self.less, self.more
        viewer.tapped.connect(self._tapped)
        viewer.land_changed.connect(self._painted)
        models.pieces.connect(self._answer)
        models.changed.connect(self._show)
        self._show()

    # ---------- what the pages ask
    @property
    def busy(self):
        return self._key is not None

    def enter(self):
        """the brush is on the picture"""
        self._open, self._image = True, None
        self._show()

    def leave(self):
        self._open, self._key, self._found, self._image = False, None, [], None
        self.tap.setChecked(False)
        self._show()

    def ask(self, x, y, pick=None, none=None):
        """as if the user had pressed there. pick: [(score, mask), ...] -> index of the one wanted, or None; none: called when there is none"""
        if not self._open or not self.models.here:
            return False
        self._image = self._image or self._picture()
        if self._image is None:
            return False
        self._key, self._pick, self._none, self._found = object(), pick, none, []
        self.models.point(self._key, self._image, x, y, (self.viewer.land.width(), self.viewer.land.height()))
        self.said.emit(tr('AI đang khoanh vật, vài giây…'))
        self._show()
        return True

    # ---------- inside
    def _toggled(self, on):
        if on and not self.models.here:
            self.tap.setChecked(False)
            return self.models.show()
        self.viewer.set_tap(on)
        self.viewer.setFocus()
        if on:
            self._image = self._image or self._picture()
            if self._image is not None:
                self.models.look(self._image)
        self.said.emit(tr('Bấm lên vật cần khoanh. Kéo để dời ảnh.') if on else '')

    def _tapped(self, x, y):
        if self._open and not self.busy:
            self.ask(x, y)

    def _answer(self, key, found, why):
        if key is not self._key or key is None or not self._open:
            return
        self._key, pick = None, self._pick
        i = pick(found) if pick and found else max(range(len(found)), key=lambda k: found[k][0]) if found else None
        if i is None:
            self._show()
            return self._none() if self._none else self.said.emit(why or tr('AI không khoanh được vật ở đây. Tô bằng Cọ.'))
        self._found, self._i = found, i
        self._fill()

    def _fill(self):
        self._own = True
        self.viewer.land_fill(self._found[self._i][1])
        self._own = False
        self.said.emit(tr('Chưa đúng cỡ thì bấm Nhỏ hơn hoặc Lớn hơn. Chỗ lem thì sửa bằng Cọ, Tẩy.') if len(self._found) > 1 else
                       tr('Chỗ nào lem thì sửa bằng Cọ, Tẩy.'))
        self._show()

    def _other(self, by):
        if 0 <= self._i + by < len(self._found):
            self._own = True
            self.viewer.land_undo()                  # the other size takes the place of this one
            self._own = False
            self._i += by
            self._fill()

    def _painted(self):
        if not self._own and self._open:             # painted on by hand, or undone: the other sizes no longer belong here
            self._found = []
            self._show()

    def _show(self):
        self.tap.setEnabled(self._open)
        self.less.setEnabled(self._open and not self.busy and bool(self._found) and self._i > 0)
        self.more.setEnabled(self._open and not self.busy and self._i + 1 < len(self._found))
