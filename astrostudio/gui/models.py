"""AI models in the window: a list with what each one does and its size, one button to fetch it. The app is complete without them.

Models is what the window shares: the downloads (they go on when the list is closed) and the thread that runs a model, so
the seconds it takes never hold up the window."""
import queue
import threading

import cv2
import numpy as np
from PyQt6.QtCore import QObject, Qt, pyqtSignal
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import QDialog, QHBoxLayout, QProgressBar, QPushButton, QVBoxLayout, QWidget

from .. import landai
from .common import label
from .data import Download, _size
from .i18n import tr
from .theme import C

DOES = {'sam2.1-tiny': tr('Tô sẵn vùng đất khi bạn tích "Giữ tiền cảnh": nó tìm bầu trời, phần còn lại là đất. Bạn sửa lại bằng Cọ hoặc Tẩy. '
                          'Cây trơ cành thì nó lấy cả tán, gồm cả trời giữa các cành. '
                          'Nút "Khoanh cả vật": bấm một cái là nó tô cả cây, cái lều hay tinh vân. Timelapse và vệt sao cũng nhờ nó tìm mép đất.')}


class ModelData(Download):
    FROM = 'huggingface.co'

    def __init__(self, parent, model):
        super().__init__(parent, model.item)
        self.model = model

    def remove(self):
        for f in (self.item.path, self.item.part):
            try:
                f.unlink(missing_ok=True)
            except OSError as e:
                self.error = tr('Không xoá được: {e}').format(e=e.strerror or e)
        self.changed.emit()


class Models(QObject):
    changed = pyqtSignal()                           # a download moved, ended, or a model was removed
    found = pyqtSignal(object, object, str)          # key of the question, mask of the sky or None, what went wrong
    pieces = pyqtSignal(object, object, str)         # key, [(score, mask), ...] of what stands at the point, what went wrong

    def __init__(self, parent=None):
        super().__init__(parent)
        self.all = [ModelData(self, m) for m in landai.models()]
        for d in self.all:
            d.changed.connect(self.changed)
        self._jobs, self._thread, self._window = queue.Queue(), None, None

    @property
    def here(self):
        """the first model on this computer"""
        return next((d for d in self.all if d.item.installed), None)

    @property
    def coming(self):
        return next((d for d in self.all if d.job), None)

    def show(self):
        if not self._window:
            self._window = ModelWindow(self, self.parent())
        self._window.open_up()

    # ---------- the thread. One at a time, in the order asked; of the picture last pressed on what the model saw is kept (17 MB)
    def find_sky(self, key, image, size):
        """image: QImage as the user sees it, not brightened; size: (w, h) of the mask wanted. The answer comes as found()"""
        self._put('sky', key, self._small(image), size)

    def look(self, image):
        """the user is about to press on things in this picture: have the slow half done already"""
        self._put('look', image.cacheKey(), self._small(image))

    def point(self, key, image, x, y, size):
        """what stands at x, y (0..1) of this picture? The answer comes as pieces()"""
        self._put('point', key, image.cacheKey(), self._small(image), x, y, size)

    @staticmethod
    def _small(image):
        q = image.scaled(landai.SIDE, landai.SIDE, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        q = q.convertToFormat(QImage.Format.Format_RGB888)
        a = np.frombuffer(q.constBits().asarray(q.sizeInBytes()), np.uint8).reshape(q.height(), -1)[:, :3 * q.width()]
        return a.reshape(q.height(), q.width(), 3).copy()

    def _put(self, *job):
        if not self._thread:
            self._thread = threading.Thread(target=self._work, daemon=True)
            self._thread.start()
        self._jobs.put((job[0], str(self.here.item.path), *job[1:]))

    def close(self):
        for d in self.all:
            d.stop()
        if self._thread:
            self._jobs.put(None)

    def wait(self):
        for d in self.all:                           # at most 30 s, the network call; what was fetched stays
            if d.job:
                d.job.wait()
        if self._thread:
            self._thread.join(20)

    def _work(self):
        sam, seen = None, None                       # what was seen: of which picture, by which model
        while (job := self._jobs.get()) is not None:
            why, got, (kind, file, key, *rest) = '', None, job
            try:
                if kind == 'sky':
                    got = landai.find_sky(file, *rest)
                else:
                    pic, rgb = (key, rest[0]) if kind == 'look' else rest[:2]
                    if seen != (file, pic):
                        sam, seen = sam if sam and sam.file == file else landai.Sam(file), None
                        sam.look(rgb)
                        seen = file, pic
                    got = sam.pieces_at(*rest[2:]) if kind == 'point' else None
            except cv2.error as e:
                why = tr('Model AI chạy bị lỗi: {e}').format(e=e.err or e)
            except Exception as e:  # noqa: BLE001 - shown to the user
                why = tr('Model AI chạy bị lỗi: {e}').format(e=e or type(e).__name__)
            try:
                if kind == 'sky':
                    self.found.emit(key, got, why)
                elif kind == 'point':
                    self.pieces.emit(key, got or [], why)
            except RuntimeError:                     # the window is gone
                return


class ModelRow(QWidget):
    def __init__(self, models, d):
        super().__init__()
        self.models, self.d = models, d
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setObjectName('notice')
        m = d.model
        v = QVBoxLayout(self)
        v.setContentsMargins(16, 8, 16, 14)
        v.setSpacing(8)
        row = QHBoxLayout()
        row.addWidget(label(m.name, 'headline'), 1)
        self.size = label(_size(d.item.size), 'headline')
        row.addWidget(self.size)
        v.addLayout(row)
        v.addWidget(label(DOES[m.key], wrap=True))
        if not m.sell:
            v.addWidget(label(tr('Không dùng được cho ảnh bán hay chụp thuê.'), 'noticeError', wrap=True))
        w = label(tr('Của {by}, giấy phép {licence}. {link}').format(
            by=m.by, licence=m.licence, link=f'<a style="color:{C["accent"]}" href="{m.page}">{tr("Trang của model")}</a>'), 'secondary', wrap=True)
        w.setOpenExternalLinks(True)
        w.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse | Qt.TextInteractionFlag.LinksAccessibleByKeyboard)
        v.addWidget(w)
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(6)
        self.bar.setAccessibleName(tr('Tiến độ tải {p0}').format(p0=m.name))
        v.addWidget(self.bar)
        row = QHBoxLayout()
        row.setSpacing(12)
        self.go = QPushButton()
        self.go.setObjectName('primary')
        self.go.clicked.connect(d.start)
        self.halt = QPushButton(tr('Dừng tải'))
        self.halt.clicked.connect(lambda: d.stop())
        self.gone = QPushButton(tr('Xoá khỏi máy'))
        self.gone.clicked.connect(d.remove)
        self.note = label('', 'secondary', wrap=True)
        for b in (self.go, self.halt, self.gone):
            row.addWidget(b)
        row.addWidget(self.note, 1)
        v.addLayout(row)
        d.changed.connect(self.refresh)
        self.refresh()

    def refresh(self):
        d, i = self.d, self.d.item
        busy, here, got = d.job is not None, i.installed, i.fetched
        self.bar.setVisible(busy)
        self.bar.setValue(int(d.part * 1000))
        self.go.setText(tr('Tải tiếp') if got else tr('Tải'))
        self.go.setAccessibleName(tr('Tải {p0}, {p1}').format(p0=d.model.name, p1=_size(i.size)))
        self.go.setVisible(not busy and not here)
        self.halt.setVisible(busy)
        self.halt.setEnabled(busy and not d.job._halt)
        self.gone.setVisible(here and not busy)
        self.note.setText(d.text if busy else d.error or (tr('Đã có trên máy, dùng được ngay.') if here else tr('Đã tải {p0} / {p1}, phần này được giữ.').format(
            p0=_size(got), p1=_size(i.size)) if got else ''))
        self.note.setStyleSheet(f"color:{C['err']}" if d.error and not busy else '')


class ModelWindow(QDialog):
    """Not modal: a download may run while the user goes on."""

    def __init__(self, models, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr('Model AI tải thêm'))
        v = QVBoxLayout(self)
        v.setContentsMargins(20, 16, 20, 16)
        v.setSpacing(12)
        v.addWidget(label(tr('Model chạy ngay trên máy bạn, ảnh không gửi đi đâu. Không tải thì app vẫn đủ dùng.'), wrap=True))
        self.rows = [ModelRow(models, d) for d in models.all]
        for r in self.rows:
            v.addWidget(r)
        v.addStretch()
        row = QHBoxLayout()
        row.addStretch()
        b = QPushButton(tr('Đóng'))
        b.clicked.connect(self.close)
        row.addWidget(b)
        v.addLayout(row)
        self.setFixedWidth(480)

    def open_up(self):
        self.show()
        self.raise_()
        self.activateWindow()
