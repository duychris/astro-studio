"""'Giữ tiền cảnh': one tick box, and a brush for the land to keep, over the picture in the viewer. With an AI model on this computer
(gui/models.py) ticking the box paints the land: the model finds the sky, the rest is land, the brush corrects it. Without one the
user paints all of it."""
import hashlib

import cv2
import numpy as np
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QImage, QTransform
from PyQt6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QPushButton, QSlider, QVBoxLayout, QWidget

from .. import camera, raw
from .common import label, load_qimage, seg
from .data import _size
from .i18n import native, tr
from .pointing import Pointer
from .theme import C


def first_look(file):
    """the picture a camera file brings along, turned as the camera was held -> QImage or None. Fujifilm: made from the readings,
    the JPEG inside is straightened by the camera and the land painted on it would lie up to 60 pixels beside the land (X-T5)"""
    if not str(file).lower().endswith(camera.RAW_EXT):
        return load_qimage(file)
    img = QImage()
    if str(file).lower().endswith('.raf'):
        try:
            a = raw.picture(file)
            img = QImage(a.tobytes(), a.shape[1], a.shape[0], 3 * a.shape[1], QImage.Format.Format_RGB888).copy()
        except (OSError, ValueError):
            pass
    if img.isNull():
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

    def __init__(self, viewer, models):
        super().__init__()
        # _key: the question the model is busy with; _auto: ticked, and the model has not painted this picture yet
        self.models, self._key, self._auto, self._why = models, None, False, ''
        self.viewer, self.picture, self.mask, self._bright, self._open = viewer, None, None, None, False
        self.single = False                             # one opened picture: nothing is stacked, the land only gets sliders of its own
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        self.tick = QCheckBox(tr('Giữ tiền cảnh'))
        self.tick.setToolTip(tr('Đất lấy từ các ảnh ghép không theo sao nên giữ nét. Có model AI thì app tô sẵn vùng đất, bạn sửa lại bằng Cọ hoặc Tẩy.'))
        self.tick.clicked.connect(self._ticked)
        v.addWidget(self.tick)
        self.note = label('', 'caption', wrap=True)
        v.addWidget(self.note)
        self.tools = QWidget()
        t = QVBoxLayout(self.tools)
        t.setContentsMargins(24, 0, 0, 0)               # under the tick box it belongs to
        t.setSpacing(8)
        self.hint = label('', 'secondary', wrap=True)
        t.addWidget(self.hint)
        self.b_ai = QPushButton()
        self.b_ai.clicked.connect(self._ai_pressed)
        t.addWidget(self.b_ai, 0, Qt.AlignmentFlag.AlignLeft)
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
        self.pointer = Pointer(viewer, models, lambda: self.picture)
        self.pointer.said.connect(self._pointed)
        row = QHBoxLayout()
        for b in self.pointer.buttons:
            row.addWidget(b)
        row.addStretch()
        t.addLayout(row)
        row = QHBoxLayout()
        self.b_undo = QPushButton(tr('Hoàn tác'))
        self.b_undo.setToolTip(native('Ctrl+Z'))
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
        models.changed.connect(self._look)
        models.found.connect(self._found)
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
        self._auto, self._why = bool(on) and not self.share(), ''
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
            self.pointer.enter()
        self._look()
        return self._open

    def leave(self):
        if self._open:
            self._open = False
            self.pointer.leave()
            self.viewer.end_land()
            if self._key:                               # the answer will come too late; back on the page it is asked again
                self._key, self._auto = None, not self.share()

    # ---------- the model finds the sky, on a thread of its own; everything else is painted as land
    def _look(self):
        """the picture has come on screen, or a model has arrived or gone"""
        if self._auto and self._open and self.models.here:
            self._ask()
        self._say()

    def _ask(self):
        self._auto, self._why, self._key = False, '', object()
        self.models.find_sky(self._key, self.picture, (self.viewer.land.width(), self.viewer.land.height()))

    def _ai_pressed(self):
        if not self.models.here:
            return self.models.show()
        self._ask()
        self._say()

    def _found(self, key, sky, why):
        if key is not self._key or not key:
            return
        self._key, some = None, sky is not None and (sky < 128).mean() > .002
        if some:
            self.viewer.land_set(255 - sky)
        self._why = why or (tr('AI tô phần không phải trời. Chỗ nào lem thì sửa bằng Cọ hoặc Tẩy.') if some else
                            tr('AI không thấy đất trong ảnh này. Có đất thì tô bằng Cọ.') if sky is not None else
                            tr('AI không tìm ra bầu trời trong ảnh này. Tô đất bằng Cọ.'))
        self._say()

    # ---------- inside
    def _pointed(self, text):
        self._why = text
        self._say()

    def _ticked(self, on):
        if not on:
            self.leave()
        self._auto, self._why = on and not self.share(), ''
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
            self._why = ''
            self._say()
            self.changed.emit()

    def _say(self):
        on, s, here, coming = self.wanted(), self.share(), self.models.here, self.models.coming
        self.tools.setVisible(on and self.picture is not None)
        self.b_undo.setEnabled(self._open and bool(self.viewer.land_steps))
        self.b_clear.setEnabled(self.mask is not None and bool(self.mask.any()))
        self.b_ai.setText(tr('AI tô lại') if here and s else tr('AI tô đất') if here else tr('Xem và tải…'))
        self.b_ai.setAccessibleName(tr('AI tìm bầu trời rồi tô phần còn lại') if here else tr('Mở danh sách model AI'))
        self.b_ai.setToolTip(tr('Thay mọi nét đã tô. Hoàn tác được.') if here and s else '')
        self.b_ai.setEnabled(self._open and not self._key and not self.pointer.busy)
        hint = self._why if here or self._why else tr('Đang tải model. {p0}').format(p0=coming.text) if coming else \
            tr('Có model AI thì app tô sẵn phần đất. Tải một lần, {p0}.').format(p0=_size(self.models.all[0].item.size))
        self.hint.setText(hint)
        self.hint.setVisible(bool(hint))
        self.note.setText(
            (tr('Không tích: cả ảnh được chỉnh như bầu trời.') if self.single else
             tr('Không tích: cả ảnh ghép theo sao, không tách và không dán gì. Đất trong khung sẽ hơi nhoè.')) if not on else
            tr('Không có ảnh xem trước để tô. Bỏ tích để chạy.') if self.picture is None else
            tr('AI đang tìm mép trời, vài giây…') if self._key else
            tr('Tô kín phần đất cần giữ lên ảnh. Lăn chuột để phóng to, giữ chuột phải để kéo ảnh. Tô xong mới chạy được.') if s <= .002 else
            tr('Đã tô gần hết ảnh, không còn trời để ghép. Tẩy bớt phần trời.') if s >= .98 else
            (tr('Đã tô {p0:.0f} % ảnh. Phần này có thanh trượt riêng ở trang Hoàn thiện.') if self.single else
             tr('Đã tô {p0:.0f} % ảnh. Phần này ghép riêng cho nét, phần còn lại ghép theo sao.')).format(p0=max(1, 100 * s)))
        self.note.setStyleSheet('' if self.ready() or self._key else f"color:{C['warn']}")
