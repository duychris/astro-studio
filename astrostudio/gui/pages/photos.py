"""The photos behind the panorama, on the framing page: a sharp preview made from the photos themselves, which photo lies where one
clicks, painting 'keep' or 'drop' on a photo, how sharp each one is, and levelling along points set on the horizon."""
import hashlib
import math
import threading
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
from PyQt6.QtCore import QRectF, Qt, QThread, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QImage
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QPushButton, QSlider, QTableWidgetItem, QWidget

from ... import panophotos, panoview
from ..common import engine_text, label, seg
from ..i18n import native, tr
from ..pointing import Pointer
from ..theme import C
from ..widgets import ElidedLabel, to_qimage

DROP, KEEP = QColor(255, 0, 0), QColor(0, 140, 255)            # red and blue channel are what is stored


class PhotoThread(QThread):
    """Reads the photos and draws from them. Only the last view asked for counts."""
    opened = pyqtSignal(bool)
    drawn = pyqtSignal(object, object)          # key, uint8 picture
    single = pyqtSignal(str, object)            # name, uint8 picture
    sharp = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, folder, root):
        super().__init__()
        self.folder, self.root, self.photos = Path(folder), Path(root), None
        self._cond, self._view, self._name, self._end, self._marks = threading.Condition(), None, None, False, {}

    def draw(self, key, view, how):
        with self._cond:
            self._view = key, view, how
            self._cond.notify()

    def open_one(self, name):
        with self._cond:
            self._name = name
            self._cond.notify()

    def stop(self):
        with self._cond:
            self._end = True
            self._cond.notify()

    def _marked(self, names):
        for photo, file in names:
            if file not in self._marks:
                self._marks[file] = panophotos.read_marks(self.root, {photo: file})[photo]
        return {photo: self._marks[file] for photo, file in names}

    def run(self):
        try:
            self.photos = panophotos.Photos(self.folder)
            there = self.photos.there()
        except Exception as e:  # noqa: BLE001 - an old or broken cache: the page goes on without this
            self.failed.emit(engine_text(f'{type(e).__name__}: {e}'))
            there = False
        self.opened.emit(there)
        measured = False
        while there:
            with self._cond:
                if not (self._end or self._view or self._name) and measured:
                    self._cond.wait()
                if self._end:
                    return
                job, self._view = self._view, None
                name, self._name = self._name, None
            try:
                if name:
                    self.single.emit(name, self.photos.photo(name))
                if job:
                    key, view, how = job
                    self.drawn.emit(key, self.photos.render(view, match=how['match'], marks=self._marked(how['marks']), skip=how['skip'],
                                                            stop=lambda whole: self._end or self._view is not None and not whole))
                elif not name and not measured:
                    self.sharp.emit(panophotos.sharpness(self.folder, self.photos, stop=lambda: bool(self._end or self._view or self._name)))
                    measured = True
            except panophotos.Stopped:
                pass
            except Exception as e:  # noqa: BLE001 - shown to the user
                measured = measured or not (job or name)
                self.failed.emit(engine_text(f'{type(e).__name__}: {e}'))


class PhotoPageMixin:
    def _photo_bar(self):
        """a row under the picture with one of three things in it: the photo that was clicked, the brush, the horizon points"""
        self._photos, self._ready = None, False       # the thread, and whether it has the photos
        self._masks, self._skip, self._sizes = {}, set(), {}
        self._card, self._photo, self._to_open = None, None, None
        self._detail = self._asked = None
        self._off = None                              # how far the clicked points still are from one line
        w = self.photo_bar = QFrame()
        w.setObjectName('histBar')
        h = QHBoxLayout(w)
        h.setContentsMargins(8, 6, 8, 6)

        def row():
            x = QWidget()
            q = QHBoxLayout(x)
            q.setContentsMargins(0, 0, 0, 0)
            q.setSpacing(8)
            h.addWidget(x)
            return x, q

        def button(q, text, tip, do, name=''):
            b = QPushButton(text)
            b.setToolTip(tip)
            b.setAccessibleName(name or text)
            b.clicked.connect(do)
            q.addWidget(b)
            return b
        self.k_card, q = row()
        self.k_text = ElidedLabel('', 'secondary')
        q.addWidget(self.k_text, 1)
        self.k_prev = button(q, '‹', tr('Tấm trước ở chỗ này'), lambda: self._card_step(-1), tr('Tấm trước ở chỗ này'))
        self.k_next = button(q, '›', tr('Tấm sau ở chỗ này'), lambda: self._card_step(1), tr('Tấm sau ở chỗ này'))
        for b in (self.k_prev, self.k_next):
            b.setFixedWidth(32)
        self.k_open = button(q, tr('Mở tấm này'), tr('Xem riêng tấm này, tô phần muốn giữ hoặc bỏ'), lambda: self._open_photo())
        self.k_skip = button(q, tr('Bỏ tấm này'), tr('Không dùng tấm này, trừ chỗ không còn tấm nào khác. Bấm lại để dùng.'), lambda: self._skip_photo())
        self.k_skip.setCheckable(True)
        button(q, '×', tr('Đóng'), lambda: self._close_card(), tr('Đóng')).setFixedWidth(32)

        self.k_paint, q = row()
        q.setDirection(QHBoxLayout.Direction.TopToBottom)        # two rows: the brush, and the AI model that outlines whole things
        q.setSpacing(6)
        rows = QHBoxLayout(), QHBoxLayout()
        for x in rows:
            x.setSpacing(8)
            q.addLayout(x)
        self.k_point = Pointer(self.viewer, self.models, lambda: self.viewer.after)
        for b in self.k_point.buttons:
            rows[1].addWidget(b)
        self.k_said = ElidedLabel('', 'caption')
        self.k_point.said.connect(self.k_said.setText)
        rows[1].addWidget(self.k_said, 1)
        q = rows[0]
        box, self.k_mode = seg([tr('Bỏ'), tr('Giữ'), tr('Tẩy')])
        for b, tip in zip(self.k_mode.buttons(), (tr('Tô đỏ: chỗ này lấy từ tấm khác. Dùng cho máy bay, đèn xe, người đi qua'),
                                                  tr('Tô xanh: chỗ này chỉ lấy từ tấm này'), tr('Xoá nét đã tô'))):
            b.setToolTip(tip)
            b.setAccessibleName(tip)
        box.setMinimumWidth(3 * max(b.fontMetrics().horizontalAdvance(b.text()) + 26 for b in self.k_mode.buttons()) + 12)     # a narrow window takes it from the slider
        self.k_mode.idClicked.connect(lambda _: self._ink())
        q.addWidget(box)
        self.k_size = QSlider(Qt.Orientation.Horizontal)
        self.k_size.setRange(8, 300)
        self.k_size.setValue(60)
        self.k_size.setMinimumWidth(36)
        self.k_size.setMaximumWidth(160)
        self.k_size.setAccessibleName(tr('Cỡ cọ'))
        self.k_size.setToolTip(tr('Cỡ cọ. Phím [ và ] cũng đổi cỡ cọ'))
        self.k_size.valueChanged.connect(self.viewer.set_brush)
        q.addWidget(self.k_size, 1)
        q.addStretch()
        self.k_undo = button(q, tr('Hoàn tác'), native('Ctrl+Z'), self.viewer.land_undo)
        self.k_clear = button(q, tr('Xoá hết'), tr('Xoá mọi nét đã tô. Hoàn tác được.'), self.viewer.land_clear)
        button(q, tr('Huỷ'), 'Esc', lambda: self._end_paint(False))
        self.k_done = button(q, tr('Xong'), 'Enter', lambda: self._end_paint(True))

        self.k_level, q = row()
        self.k_points = ElidedLabel('', 'secondary')
        q.addWidget(self.k_points, 1)
        button(q, tr('Xoá hết'), tr('Bỏ mọi điểm đã bấm'), self._clear_line)
        button(q, tr('Huỷ'), 'Esc', lambda: self._end_level(False))
        self.k_level_ok = button(q, tr('Áp dụng'), 'Enter', lambda: self._end_level(True))
        for b in (self.k_done, self.k_level_ok):
            b.setObjectName('primary')
        for x in (self.k_card, self.k_paint, self.k_level):
            x.hide()
        w.hide()
        self._detail_timer = QTimer(self)
        self._detail_timer.setSingleShot(True)
        self._detail_timer.setInterval(180)
        self._detail_timer.timeout.connect(self._want_detail)
        v = self.viewer
        v.moved.connect(self._detail_soon)
        v.clicked.connect(self._place_clicked)
        v.line_changed.connect(self._line_said)
        v.line_done.connect(lambda ok: self._end_level(ok) if v.line is not None else self._end_paint(ok))
        v.land_changed.connect(self._paint_ui)
        v.brush_changed.connect(lambda px: self._photo and self.k_size.setValue(px))
        return w

    def _bar_shows(self, x=None):
        for q in (self.k_card, self.k_paint, self.k_level):
            q.setVisible(q is x)
        self.photo_bar.setVisible(x is not None)

    # ---------- the thread
    def _open_photos(self, folder):
        if self._photos is not None and self._photos.folder == Path(folder) or self.proc is not None:
            return
        self._close_photos()
        t = self._photos = PhotoThread(folder, self.proj.root)
        t.opened.connect(self._photos_open)
        t.drawn.connect(self._drawn)
        t.single.connect(self._photo_read)
        t.sharp.connect(self._sharp_known)
        t.failed.connect(self._photos_failed)
        t.start()

    def _close_photos(self):
        """before the project runs, closes or goes: nothing may hold its files"""
        t, self._photos, self._ready = getattr(self, '_photos', None), None, False
        self._detail = self._asked = self._card = self._to_open = None
        self._sizes = {}
        if t is None:
            return
        self._detail_timer.stop()
        self.viewer.set_busy('')
        self.viewer.set_detail(None, QRectF())
        self.viewer.spot = None
        for sig in (t.opened, t.drawn, t.single, t.sharp, t.failed):
            sig.disconnect()
        t.stop()
        if not t.wait(5000):
            self._workers.append(t)
            t.finished.connect(lambda: self._workers.remove(t) if t in self._workers else None)

    def _photos_open(self, there):
        self._ready = there
        if there:
            self._detail_soon()

    def _photos_failed(self, why):
        self._asked = self._to_open = None
        self.viewer.set_busy('')
        self.say(why, error=True)

    # ---------- the sharp preview
    def _how(self):
        return {'match': self.w_match.isChecked(), 'marks': tuple(sorted(self._masks.items())), 'skip': tuple(sorted(self._skip))}

    def _detail_soon(self):
        if self._ready and self.rail.current == 2 and self._photo is None:
            self._detail_timer.start()

    def _want_detail(self):
        """the part on screen, drawn from the photos: when it is looked at closer than the quick picture is fine, or when the quick
        picture cannot show what was chosen"""
        if not self._ready or self.proc or self._hold or self._photo or not self._framing_shown() or self.viewer.after is None:
            return
        base, how, r = self._wide or self._pv, self._how(), self.viewer._geom()[0]
        see = r.intersected(QRectF(self.viewer.rect()))
        if see.isEmpty():
            return
        px = base.step * base.W / (r.width() * self.viewer.devicePixelRatioF())
        if not any(how.values()) and px > .9 * self._pano_align[1].cg.step and r.width() < 1.15 * self.viewer.after.width():
            self._detail = self._asked = None
            self.viewer.set_busy('')
            return self.viewer.set_detail(None, QRectF())
        v = base.scaled(px) if px > base.step else base
        l, t, x, y = ((see.left() - r.left()) / r.width(), (see.top() - r.top()) / r.height(), see.width() / r.width(), see.height() / r.height())
        c0, r0 = max(0, int((l - .04 * x) * v.W)), max(0, int((t - .04 * y) * v.H))
        c1, r1 = min(v.W, int((l + 1.04 * x) * v.W) + 1), min(v.H, int((t + 1.04 * y) * v.H) + 1)
        key = self._look(base), tuple(how.items()), round(v.step, 12), (r0, r1, c0, c1)
        if self._detail and self._detail[0] == key:
            return self._place_detail()
        if self._asked == key:
            return
        self._asked = key
        self._piece = v.crop(r0, r1, c0, c1), QRectF(c0 / v.W, r0 / v.H, (c1 - c0) / v.W, (r1 - r0) / v.H)
        self.viewer.set_busy(tr('Đang vẽ từ ảnh gốc…'))
        self._photos.draw(key, self._piece[0], how)

    @staticmethod
    def _look(v):
        return v.proj, v.az, v.alt, v.turn.tobytes(), v.x0, v.y1, v.step, v.W, v.H

    def _drawn(self, key, rgb):
        if key != self._asked:
            return
        self._asked = None
        self._detail = key, *self._piece, rgb
        self.viewer.set_busy('')
        self._place_detail()

    def _place_detail(self):
        """lay it over the quick picture, with the lines and the light the page shows"""
        if self._photo or self._pv is None or not self._detail:
            return
        (look, how, *_), v, rect, rgb = self._detail
        if look != self._look(self._wide or self._pv) or how != tuple(self._how().items()):
            return
        a, rgb = self._pano_align[1], rgb.copy()
        if getattr(a, 'even', a.picture) is not a.picture:              # older projects: the sky brought to grey
            x, y = (panoview.quick(a.cg, q, v, max(v.W, v.H), level=False).astype(np.float32) for q in (a.even, a.picture))
            x, y = (cv2.resize(q, (v.W, v.H)) for q in (x, y))
            rgb = np.clip(rgb * (x + 1) / (y + 1), 0, 255).astype(np.uint8)
        if self.w_bright.value() > 0:
            rgb = cv2.LUT(rgb, self._light(self.w_bright.value()))
        if self.w_line.isChecked():
            rgb = panoview.horizon(rgb, v)
        self.viewer.set_detail(to_qimage(self._outlined(rgb, v).astype(np.float32) / 255), rect)

    @staticmethod
    def _light(x):
        return (255 * (np.arange(256) / 255) ** (1 / (1 + 2 * x)) + .5).astype(np.uint8)

    def _outlined(self, rgb, v):
        """the edges of all photos, or only of the one in the card"""
        a, name = self._pano_align[1], self._card['name'] if self._card else None
        if not self.w_edges.isChecked() and not name:
            return rgb
        if not hasattr(a, 'edges'):
            a.edges = panoview.edges(a.data, a.H)
        return panoview.outline(rgb, v, a.edges if self.w_edges.isChecked() else [e for e in a.edges if e[0] == name], name)

    # ---------- which photo lies there
    def _place_clicked(self, x, y):
        if not self._ready or not self._framing_shown() or self._wide is not None:
            return
        d = panoview.ray(self._pv, x, y)
        found = self._photos.photos.under(d) if np.isfinite(d).all() else []
        if not found:
            return self._close_card()
        self._card = {'d': d, 'found': found, 'i': 0, 'name': found[0][0]}
        self._card_said()

    def _card_step(self, k):
        c = self._card
        if c and c['found']:
            c['i'] = (c['i'] + k) % len(c['found'])
            c['name'] = c['found'][c['i']][0]
            self._card_said()

    def _row_clicked(self):
        """a line of the table is the same as a click on that photo, without a place"""
        i = self.q_table.currentRow() if self.q_table.selectedItems() else -1
        if self._photo or self.viewer.line is not None or not self._has('pano_align') or not 0 <= i < len(self._pano_names):
            return
        self._card = {'d': None, 'found': [], 'i': 0, 'name': self._pano_names[i]}
        self._card_said()

    def _close_card(self):
        if self._card:
            self._card = None
            self._bar_shows()
            self.q_table.blockSignals(True)
            self.q_table.clearSelection()
            self.q_table.blockSignals(False)
            self._framing_timer.start()

    def _card_said(self):
        c = self._card
        f = next(f for f in self._pano_align[1].data['frames'] if f['name'] == c['name'])
        said = [Path(c['name']).stem]
        if c['found']:
            said.append(tr('tấm {p0} trong {p1} tấm ở chỗ này').format(p0=c['i'] + 1, p1=len(c['found'])))
        said += [f"{datetime.fromtimestamp(f['t'] - f['exp'] / 2):%H:%M:%S}", f"{f['exp']:g} s"]
        if self._sizes.get(c['name'], {}).get('soft'):
            said.append(tr('sao to gấp {p0:.1f} lần tấm khác').format(p0=self._sizes[c['name']]['soft']))
        if c['name'] in self._masks:
            said.append(tr('đã tô'))
        self.k_text.setText(' · '.join(said))
        many = len(c['found']) > 1
        self.k_prev.setVisible(many)
        self.k_next.setVisible(many)
        self.k_open.setEnabled(bool(self._ready and f.get('sol')))
        self.k_skip.setEnabled(bool(f.get('sol')))
        off = c['name'] in self._skip
        self.k_skip.setChecked(off)
        self.k_skip.setText(tr('Dùng lại') if off else tr('Bỏ tấm này'))
        self._bar_shows(self.k_card)
        i = self._pano_names.index(c['name'])
        self.q_table.blockSignals(True)
        self.q_table.selectRow(i)
        self.q_table.blockSignals(False)
        self._framing_timer.start()

    def _skip_photo(self):
        name = self._card['name']
        self._skip ^= {name}
        if len(self._skip) >= sum(bool(f.get('sol')) for f in self._pano_align[1].data['frames']) - 1:
            self._skip.discard(name)                     # at least two photos make a panorama
        self._framing_changed('photos')
        self._card_said()
        self._rows_said()

    # ---------- painting on one photo
    def _open_photo(self):
        if self._ready and self._card and not self.proc:
            self._to_open = self._card['name']
            self.viewer.set_busy(tr('Đang mở {p0}…').format(p0=Path(self._to_open).stem))
            self._photos.open_one(self._to_open)

    def _photo_read(self, name, rgb):
        if name != self._to_open or not self._framing_shown():
            return
        self._to_open, self._photo = None, name
        self._turned_by = self._photos.photos.upright(name)
        self.viewer.set_busy('')
        self.viewer.set_turn(False)
        at = next((q[1:] for q in self._card['found'] if q[0] == name), None) if self._card else None
        self._show(to_qimage(np.rot90(rgb, self._turned_by).astype(np.float32) / 255), tr('{p0}: màu máy chụp, chưa chỉnh. Giữ chuột phải để kéo ảnh.').format(p0=name))
        self.viewer.spot = self._spun(*at, self._turned_by) if at else None
        self.viewer.begin_land(self._stored_marks(name), DROP)
        self.viewer.set_brush(self.k_size.value())
        self.k_said.setText('')
        self.k_point.enter()
        self.k_mode.button(0).setChecked(True)
        self._ink()
        self._bar_shows(self.k_paint)
        self.b_crop.hide()
        self._paint_ui()
        self.viewer.setFocus()
        self._show_next()

    @staticmethod
    def _spun(x, y, k):
        """a place of the photo after np.rot90(photo, k)"""
        for _ in range(k % 4):
            x, y = y, 1 - x
        return x, y

    def _stored_marks(self, name):
        f = self.proj.root / self._masks[name] if name in self._masks else None
        m = cv2.imdecode(np.fromfile(str(f), np.uint8), cv2.IMREAD_COLOR) if f and f.is_file() else None
        if m is None:
            return None
        keep, drop = (np.rot90(m[..., i], self._turned_by).astype(np.float32) / 255 for i in (0, 2))
        a = np.maximum(keep, drop)
        out = np.stack([c * 255 for c in (keep, keep * KEEP.greenF(), drop, a)], -1).astype(np.uint8)
        return QImage(out.tobytes(), out.shape[1], out.shape[0], out.shape[1] * 4, QImage.Format.Format_ARGB32_Premultiplied).copy()

    def _painted_marks(self):
        """-> H x W x 3 uint8 (blue = keep, red = drop) the way the sensor lay, or None: nothing painted"""
        q = self.viewer.land.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
        a = np.frombuffer(q.constBits().asarray(q.bytesPerLine() * q.height()), np.uint8).reshape(q.height(), -1, 4)[:, :q.width()]
        a = np.rot90(a, -self._turned_by)
        out = np.stack([a[..., 0], np.zeros_like(a[..., 0]), a[..., 2]], -1)
        return out if (out > 127).any() else None

    def _ink(self):
        i = self.k_mode.checkedId()
        self.viewer.erase = i == 2
        self.viewer.ink = KEEP if i == 1 else DROP
        self.viewer.setFocus()

    def _paint_ui(self):
        if self._photo:
            self.k_undo.setEnabled(bool(self.viewer.land_steps))
            self.k_clear.setEnabled(self._painted_marks() is not None)

    def _end_paint(self, keep):
        name = self._photo
        if not name:
            return
        m = self._painted_marks() if keep else None
        self._photo = None
        self.k_point.leave()
        self.viewer.end_land()
        self.viewer.erase = False
        if keep:
            had = self._masks.get(name)
            if m is None:
                self._masks.pop(name, None)
            else:
                file = f'marks_{Path(name).stem}_{hashlib.sha1(m.tobytes()).hexdigest()[:10]}.png'
                if not (self.proj.root / file).exists():
                    cv2.imencode('.png', m)[1].tofile(str(self.proj.root / file))
                self._masks[name] = file
            if self._masks.get(name) != had:
                self._fr_settle.stop()                   # a step of its own
                self._note_step()
                self._fr_settle.stop()
        self.viewer.fit()
        self.viewer.spot = None
        if self.rail.current == 2 and self._pano_align[1] is not None:
            self._rows_said()
            if self._card:
                self._card_said()
            else:
                self._bar_shows()
            self._draw_framing()

    # ---------- the horizon, point by point
    def _start_level(self):
        if self.viewer.line is not None:
            return self._end_level(False)
        if not self._framing_shown() or self._wide is not None:
            return
        self._close_card()
        self.viewer.set_turn(False)
        self.viewer.begin_line()
        self.b_crop.hide()
        self._bar_shows(self.k_level)
        self._line_said()
        self._show_next()

    def _clear_line(self):
        if self.viewer.line:
            self.viewer.line = []
            self.viewer.update()
        self._line_said()
        self.viewer.setFocus()

    def _line_said(self):
        n = len(self.viewer.line or [])
        self.k_points.setText(tr('Bấm vài điểm dọc chân trời, càng cách xa nhau càng chuẩn. Bấm lại điểm cũ để bỏ.') if not n else
                              tr('Đã có {p0} điểm. Cần ít nhất 2.').format(p0=n) if n < 2 else tr('Đã có {p0} điểm. Bấm Áp dụng để cân.').format(p0=n))
        self.k_level_ok.setEnabled(n >= 2)

    def _end_level(self, keep):
        pts = self.viewer.line
        if pts is None or keep and len(pts) < 2:
            return
        self.viewer.end_line()
        self._bar_shows()
        if keep:
            az, roll, pitch, off = panoview.level(*self._pose(), [panoview.ray(self._pv, *p) for p in pts])
            if max(abs(roll), abs(pitch)) > 45:
                self.say(tr('Các điểm này không nằm trên một chân trời. Chưa đổi gì.'), error=True)
            else:
                self._fr_settle.stop()                   # a step of its own
                self._put(az=math.degrees(az - self._az0()), roll=roll, pitch=pitch)
                self._framing_changed()
                self._fr_settle.stop()
                self._off = off
        if self._framing_shown():
            self._draw_framing()

    def _leave_photos(self):
        """back to the plain framing page: what was painted is kept, points not yet applied are dropped"""
        self._end_paint(True)
        self._end_level(False)
        self._to_open = None

    # ---------- how sharp
    def _sharp_known(self, sizes):
        self._sizes = sizes
        self._rows_said()
        if self._card and not self._photo:
            self._card_said()

    def _rows_said(self):
        """what is known of each photo, in the table"""
        for i, name in enumerate(self._pano_names):
            it = self.q_table.item(i, 0)
            if it is None:
                return
            s, first = self._sizes.get(name, {}), it.data(Qt.ItemDataRole.UserRole)
            it.setText(first + (' · ' + tr('đã bỏ') if name in self._skip else ' · ' + tr('đã tô') if name in self._masks else ''))
            cell = QTableWidgetItem((f"{s['px']:.1f}" + ('\n' + tr('mềm') if s.get('soft') else '')) if s else '—')
            if s.get('soft'):
                cell.setForeground(QColor(C['warn']))
            self.q_table.setItem(i, 4, cell)
        soft = [Path(n).stem for n, s in self._sizes.items() if s.get('soft')]
        self.q_note.setText(self._note_text + (' ' + tr('Tấm bị mềm hoặc rung, sao to hơn hẳn: {p0}. Bấm vào dòng đó để mở xem hoặc bỏ.').format(p0=', '.join(soft)) if soft else ''))
