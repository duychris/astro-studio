"""'Giữ tiền cảnh': one tick box, and a brush to paint the land to keep over the picture in the viewer."""
import hashlib

import cv2
import numpy as np
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QImage, QTransform
from PyQt6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QPushButton, QSlider, QVBoxLayout, QWidget

from .. import camera
from .common import label, load_qimage, seg
from .i18n import tr
from .theme import C


def first_look(file):
    """the picture a camera file brings along, turned as the camera was held -> QImage or None"""
    if not str(file).lower().endswith(camera.RAW_EXT):
        return load_qimage(file)
    jpg = camera.embedded_jpeg(file)
    img = QImage.fromData(jpg) if jpg else QImage()
    turn = {3: 180, 6: 90, 8: 270}.get(camera.read_exif(file).get('orientation'))
    return None if img.isNull() else img.transformed(QTransform().rotate(turn)) if turn else img


def brighter(img):
    """the picture as the brush page shows it on request: dark land made visible. For the eye only, nothing is saved from it"""
    q = img.convertToFormat(QImage.Format.Format_RGB888)
    w, h, step = q.width(), q.height(), q.bytesPerLine()
    a = np.frombuffer(q.constBits().asarray(step * h), np.uint8).reshape(h, step)[:, :3 * w]
    table = np.round(255 * (np.arange(256) / 255) ** .4).astype(np.uint8)
    b = np.ascontiguousarray(table[a])
    return QImage(b.data, w, h, 3 * w, QImage.Format.Format_RGB888).copy()


class LandBrush(QWidget):
    """Ticked: the user paints the land, and nothing runs before that is done. Not ticked: the whole picture follows the stars."""
    changed = pyqtSignal()

    def __init__(self, viewer):
        super().__init__()
        self.viewer, self.picture, self.mask, self._bright, self._open = viewer, None, None, None, False
        self.single = False                             # one opened picture: nothing is stacked, the land only gets sliders of its own
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        self.tick = QCheckBox(tr('Giữ tiền cảnh'))
        self.tick.setToolTip(tr('Đất lấy từ các ảnh ghép không theo sao nên giữ nét. Bạn tô vùng đất, app không tự đoán.'))
        self.tick.clicked.connect(self._ticked)
        v.addWidget(self.tick)
        self.note = label('', 'caption', wrap=True)
        v.addWidget(self.note)
        self.tools = QWidget()
        t = QVBoxLayout(self.tools)
        t.setContentsMargins(24, 0, 0, 0)               # under the tick box it belongs to
        t.setSpacing(8)
        row = QHBoxLayout()
        box, self.mode = seg([tr('Cọ'), tr('Tẩy')])
        for b, tip in zip(self.mode.buttons(), (tr('Tô thêm vùng đất'), tr('Xoá chỗ tô nhầm'))):
            b.setToolTip(tip)
            b.setAccessibleName(tip)
        self.mode.idClicked.connect(lambda i: setattr(viewer, 'erase', bool(i)))
        row.addWidget(box)
        row.addSpacing(8)
        lab = QLabel(tr('Cỡ cọ'))
        row.addWidget(lab)
        self.size = QSlider(Qt.Orientation.Horizontal)
        self.size.setRange(8, 300)
        self.size.setValue(90)
        self.size.setPageStep(30)
        self.size.setAccessibleName(tr('Cỡ cọ'))
        self.size.setToolTip(tr('Phím [ và ] cũng đổi cỡ cọ'))
        self.size.valueChanged.connect(viewer.set_brush)
        lab.setBuddy(self.size)
        row.addWidget(self.size, 1)
        t.addLayout(row)
        row = QHBoxLayout()
        self.b_undo = QPushButton(tr('Hoàn tác'))
        self.b_undo.setToolTip('Ctrl+Z')
        self.b_undo.clicked.connect(viewer.land_undo)
        self.b_clear = QPushButton(tr('Xoá hết'))
        self.b_clear.setToolTip(tr('Xoá mọi nét đã tô. Hoàn tác được.'))
        self.b_clear.clicked.connect(viewer.land_clear)
        self.b_bright = QPushButton(tr('Xem sáng hơn'))
        self.b_bright.setCheckable(True)
        self.b_bright.setToolTip(tr('Chỉ để nhìn rõ mép đất lúc tô. Ảnh của bạn không bị đổi.'))
        self.b_bright.toggled.connect(lambda _: self._draw(True))
        for b in (self.b_undo, self.b_clear, self.b_bright):
            row.addWidget(b)
        row.addStretch()
        t.addLayout(row)
        v.addWidget(self.tools)
        viewer.land_changed.connect(self._painted)
        viewer.brush_changed.connect(self._sized)
        self._say()

    # ---------- what the pages ask
    def on_screen(self):
        return self._open

    def wanted(self):
        return self.tick.isChecked()

    def share(self):
        return 0. if self.mask is None else float((self.mask > 127).mean())

    def ready(self):
        """nothing to paint, or painted: the project may run"""
        return not self.wanted() or .002 < self.share() < .98

    def reset(self, picture=None, mask=None, on=False):
        """another set of frames, or another project"""
        self.leave()
        self.picture, self.mask, self._bright = picture, mask, None
        self.tick.setChecked(bool(on))
        self._say()

    def name(self):
        """file name of the painted land inside the project folder; '' = no land is kept"""
        return f'land_{hashlib.sha1(self.mask.tobytes()).hexdigest()[:10]}.png' if self.wanted() and self.ready() else ''

    def save(self, folder):
        n = self.name()
        if n:
            cv2.imencode('.png', self.mask)[1].tofile(str(folder / n))
        return n

    def enter(self):
        """the page is on screen: put the brush on the picture -> did it take the viewer?"""
        self._open = self.wanted() and self.picture is not None
        if self._open:
            self._draw(False)
            self.viewer.begin_land(self.mask)
            self.viewer.erase = self.mode.checkedId() == 1
            self.viewer.set_brush(self.size.value())
        self._say()
        return self._open

    def leave(self):
        if self._open:
            self._open = False
            self.viewer.end_land()

    # ---------- inside
    def _ticked(self, on):
        if not on:
            self.leave()
        self._say()
        self.changed.emit()

    def _draw(self, keep):
        if not self._open:
            return
        if self.b_bright.isChecked() and self._bright is None:
            self._bright = brighter(self.picture)
        self.viewer.set_images(self._bright if self.b_bright.isChecked() else self.picture, keep_view=keep)

    def _sized(self, px):
        self.size.blockSignals(True)
        self.size.setValue(px)
        self.size.blockSignals(False)

    def _painted(self):
        if self._open:
            self.mask = self.viewer.land_mask()
            self._say()
            self.changed.emit()

    def _say(self):
        on, s = self.wanted(), self.share()
        self.tools.setVisible(on and self.picture is not None)
        self.b_undo.setEnabled(self._open and bool(self.viewer.land_steps))
        self.b_clear.setEnabled(self.mask is not None and bool(self.mask.any()))
        self.note.setText(
            (tr('Không tích: cả ảnh được chỉnh như bầu trời.') if self.single else
             tr('Không tích: cả ảnh ghép theo sao, không tách và không dán gì. Đất trong khung sẽ hơi nhoè.')) if not on else
            tr('Không có ảnh xem trước để tô. Bỏ tích để chạy.') if self.picture is None else
            tr('Tô kín phần đất cần giữ lên ảnh. Lăn chuột để phóng to, giữ chuột phải để kéo ảnh. Tô xong mới chạy được.') if s <= .002 else
            tr('Đã tô gần hết ảnh, không còn trời để ghép. Tẩy bớt phần trời.') if s >= .98 else
            (tr('Đã tô {p0:.0f} % ảnh. Phần này có thanh trượt riêng ở trang Hoàn thiện.') if self.single else
             tr('Đã tô {p0:.0f} % ảnh. Phần này ghép riêng cho nét, phần còn lại ghép theo sao.')).format(p0=max(1, 100 * s)))
        self.note.setStyleSheet('' if self.ready() else f"color:{C['warn']}")
