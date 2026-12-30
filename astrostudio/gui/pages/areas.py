"""Finish page, painting a region on the picture. One bar under the picture, three uses:

- the land of a timelapse or a star trail picture: the app finds it by itself, here it is corrected (skymask.corrected());
- single objects of a deep-sky picture, each with a few sliders of its own (areas.py): layer 'Vật';
- the regions of a landscape the app measured (mwlayers.region): the user paints more on or wipes some off, hard strokes, and after
  every stroke the soft edge is made anew from them (mwlayers.repaint). Kept is what was painted, not the mask that came of it.

Nothing changes before 'Áp dụng', and that is one step for undo."""
import hashlib
from types import SimpleNamespace

import cv2
import numpy as np
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QListWidget, QMenu, QPushButton, QSlider, QVBoxLayout, QWidget

from ... import areas, mwlayers, skymask
from ...imageio import autostretch
from ..common import label, seg
from ..i18n import native, tr
from ..landbrush import brighter
from ..pointing import Pointer
from ..theme import C
from ..widgets import ElidedLabel, SliderRow, to_qimage

AREA_LAYER = 5                                       # place of 'Vật' among LAYERS
AREA_SLIDERS = [
    ('ev', tr('Độ sáng vật'), -2.0, 2.0, 2, tr('Chỉ vật đang chọn. Đơn vị EV: +1 là sáng gấp đôi. Nền trời quanh vật và sao giữ nguyên'), (1, 0), 'Exposure'),
    ('sat', tr('Độ bão hoà vật'), -1.0, 1.0, 0, tr('Trái hết: vật đen trắng'), (100, 0), 'Saturation'),
    ('temp', tr('Nhiệt độ màu vật'), -1.0, 1.0, 0, tr('Trái: xanh lạnh · Phải: vàng ấm'), (100, 0), 'Temperature'),
    ('detail', tr('Chi tiết vật'), -1.0, 1.0, 0, tr('Phải: rõ vân khí, dải bụi, nhánh xoắn · Trái: mềm hơn'), (100, 0), 'Clarity'),
    ('soft', tr('Mép mềm'), 0.0, 1.0, 0, tr('Phải: chỗ chỉnh tan dần ra xung quanh · Trái: sát mép vùng đã tô'), (100, 0), 'Feather')]


class AreaMixin:
    _area = None                                     # what is being painted, None = nothing

    # ---------- the bar under the picture
    def _area_tools(self):
        w = self.area_bar = QFrame()
        w.setObjectName('histBar')
        v = QVBoxLayout(w)
        v.setContentsMargins(8, 6, 8, 6)
        v.setSpacing(6)
        rows = QHBoxLayout(), QHBoxLayout()
        for q in rows:
            q.setSpacing(8)
            v.addLayout(q)

        def button(q, text, tip, do):
            b = QPushButton(text)
            b.setToolTip(tip)
            b.clicked.connect(do)
            q.addWidget(b)
            return b
        self.a_said = ElidedLabel('', 'secondary')
        rows[0].addWidget(self.a_said, 1)
        self.a_bright = button(rows[0], tr('Xem sáng hơn'), tr('Chỉ để nhìn rõ mép đất lúc tô. Ảnh của bạn không bị đổi.'), lambda: self._show_final())
        self.a_bright.setCheckable(True)
        button(rows[0], tr('Huỷ'), 'Esc', lambda: self.end_area(False))
        self.a_ok = button(rows[0], tr('Áp dụng'), 'Enter', lambda: self.end_area(True))
        self.a_ok.setObjectName('primary')
        box, self.a_mode = seg([tr('Cọ'), tr('Tẩy')])
        box.setMinimumWidth(2 * max(b.fontMetrics().horizontalAdvance(b.text()) + 26 for b in self.a_mode.buttons()) + 10)
        self.a_mode.idClicked.connect(self._area_mode)
        rows[1].addWidget(box)
        self.a_size = QSlider(Qt.Orientation.Horizontal)
        self.a_size.setRange(8, 300)
        self.a_size.setValue(60)
        self.a_size.setMinimumWidth(36)
        self.a_size.setMaximumWidth(140)
        self.a_size.setAccessibleName(tr('Cỡ cọ'))
        self.a_size.setToolTip(tr('Cỡ cọ. Phím [ và ] cũng đổi cỡ cọ'))
        self.a_size.valueChanged.connect(self.viewer.set_brush)
        rows[1].addWidget(self.a_size, 1)
        self.a_point = Pointer(self.viewer, self.models, self._area_image)
        for b in self.a_point.buttons:
            rows[1].addWidget(b)
        rows[1].addStretch()
        self.a_undo = button(rows[1], tr('Hoàn tác'), native('Ctrl+Z'), self.viewer.land_undo)
        self.a_clear = button(rows[1], tr('Xoá hết'), '', self._area_clear)
        self.a_point.said.connect(self._area_says)
        self.viewer.line_done.connect(self.end_area)
        self.viewer.land_changed.connect(self._area_ui)
        self.viewer.brush_changed.connect(lambda px: self._area and self.a_size.setValue(px))
        w.hide()
        return w

    def _area_says(self, text=''):
        a = self._area
        if a:
            self.a_said.setText(text or (tr('Phần đỏ là vùng được chỉnh. Cọ: tô thêm · Tẩy: bỏ bớt · Mép tự mềm') if a.kind == 'region' else
                                         tr('Phần tô màu là đất. Cọ: thêm đất · Tẩy: trả lại cho trời · Giữ chuột phải để dời ảnh') if a.kind == 'land' else
                                         tr('Tô lên vật muốn chỉnh riêng · Giữ chuột phải để dời ảnh')))

    def _area_mode(self, i):
        self.viewer.erase = bool(i)
        self.viewer.setFocus()

    def _area_ui(self):
        if self._area and self._area.open:
            if self._area.kind == 'region':
                self._region_stroke(self._area)
            self.a_undo.setEnabled(bool(self.viewer.land_steps))

    def _area_clear(self):
        a = self._area
        if a and a.kind in ('land', 'region'):
            a.back = True
            self.viewer.land_set(a.base)
        else:
            self.viewer.land_clear()

    # ---------- begin and end
    def _area_ready(self):
        prev = self.preview.prev if self.preview else None
        return (self.rail.current == 5 and self._mine() and prev is not None and getattr(self, '_last_final', None) is not None
                and self._area is None and self.viewer.crop is None and self.viewer.dust is None)

    def start_land_edit(self):
        """correct what the app took for land"""
        if not self._area_ready():
            return
        self.end_pick()
        self._tl_stop_play()
        self._area = SimpleNamespace(kind='land', open=False, index=None, name='', mask=None, spot=None)
        self._finish_busy()
        self._request_preview()                      # a video is shown as it moves: the land is painted on the photo itself

    def start_region_edit(self, name):
        """correct the mask of a region of the landscape: 'mw', 'ha' or 'sky'"""
        if not self._area_ready():
            return
        self.end_pick()
        self._area = SimpleNamespace(kind='region', name=name, open=False)
        self._finish_busy()
        self._request_preview()                      # the picture may be shown under a red mask already

    def start_area(self, index=None, spot=None):
        """paint an object. index: one that is in the list already; spot: what the catalogue says about it"""
        if not self._area_ready():
            return
        self.end_pick()
        old = self._areas()[index] if index is not None else None
        self._area = SimpleNamespace(kind='object', open=False, index=index, name=old['name'] if old else spot['name'] if spot else '',
                                     mask=self._area_file(old['file']) if old else None, spot=spot)
        self._show_final(keep_view=not self.crop_cut)

    def _area_open(self):
        """the whole picture is on screen: the brush goes on"""
        a, img = self._area, self.viewer.after
        w, h = self.viewer.land_size()
        fit = lambda m: np.uint8(np.clip(cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA), 0, 1) * 255 + .5)  # noqa: E731
        a.open = True
        if a.kind == 'land':
            path, crop = self.preview.paths[-1], self.preview.prev._crop
            a.base = fit(1 - crop(skymask.corrected(path)))
            a.mask = fit(1 - crop(skymask.corrected(path, self.ui_vals.get('land') or '')))
        elif a.kind == 'region':
            self._region_open(a, w, h)
        elif a.mask is not None:
            a.mask = fit(self.preview.prev._crop(a.mask))
        self.viewer.begin_land(a.mask, *((QColor.fromRgbF(*mwlayers.RED), mwlayers.VEIL) if a.kind == 'region' else (QColor(C['accent']),)))
        a.start = a.seen = self.viewer.land_mask()
        self.a_mode.button(0).setChecked(True)
        self.viewer.erase = False
        self.viewer.set_brush(self.a_size.value())
        self.a_bright.setVisible(a.kind == 'land')
        self.a_clear.setText(tr('Xoá hết') if a.kind == 'object' else tr('Về vùng app tìm'))
        for b in self.a_point.buttons:
            b.setVisible(a.kind != 'region')         # it outlines things, and a stretch of sky is none
        self.a_clear.setToolTip(tr('Bỏ mọi chỗ bạn đã sửa. Hoàn tác được.'))
        self._area_shown(True)
        self._area_says()
        self.a_point.enter()
        self._area_ui()
        self.viewer.setFocus()
        if a.kind == 'object' and a.spot:
            o = a.spot
            if not self.a_point.ask(o['x'], o['y'], lambda found: areas.best_piece(found, o['r'], (img.height(), img.width())), self._area_disc):
                self._area_disc()

    def _area_disc(self):
        """no model, or it did not find the thing: as large as the catalogue says, to be corrected with the brush"""
        o, (w, h) = self._area.spot, self.viewer.land_size()
        m = np.zeros((h, w), np.uint8)
        cv2.circle(m, (round(o['x'] * w), round(o['y'] * h)), max(3, round(o['r'] * w)), 255, -1, cv2.LINE_AA)
        self.viewer.land_fill(m)
        self._area_says(tr('Vòng tròn theo cỡ của {name} trong danh mục. Sửa bằng Cọ, Tẩy cho sát vật.').format(name=o['name']))

    def end_area(self, keep):
        a = self._area
        if a is None:
            return
        self._area = None
        mask = self.viewer.land_mask() if a.open and self.viewer.land is not None else None
        if a.open:
            self.a_point.leave()
            self.viewer.end_land()
            self.viewer.erase = False
            self.a_bright.setChecked(False)
            self._area_shown(False)
        if keep and mask is not None and self._mine() and not np.array_equal(mask, a.start):
            {'land': self._keep_land, 'region': self._keep_region, 'object': self._keep_object}[a.kind](a, mask)
        if getattr(self, '_last_final', None) is not None and self.rail.current == 5:
            self._show_final(keep_view=False)
            if self._mine():
                self._finish_busy()
                self._debounce.start()

    def _area_shown(self, on):
        self.area_bar.setVisible(on)
        self.view_bar.setVisible(not on)
        self.land['mw_layers'].tools.setEnabled(not on)
        self._show_next()

    def _area_step(self):
        self._settle.stop()                          # a step of its own for undo
        self._before_edit('area')
        self._settle.stop()

    def _area_save(self, mask, kind):
        """uint8 -> name of the file in the project folder. The name holds what is in it, so an older step of undo keeps its own"""
        name = f'{kind}_{hashlib.sha1(mask.tobytes()).hexdigest()[:10]}.png'
        if not (self.proj.root / name).exists():
            cv2.imencode('.png', mask)[1].tofile(str(self.proj.root / name))
        return name

    def _keep_land(self, a, land):
        if (np.abs(land.astype(int) - a.base) > 40).mean() < 1e-5:
            name = ''                                # as the app had it
        else:
            old = 1 - skymask.corrected(self.preview.paths[-1])
            name = self._area_save(255 - self._uncropped(land, old), 'sky')
        self._area_step()
        self.ui_vals['land'] = name
        self._land_note()

    # ---------- a region of the landscape. a.paint: what was painted, 255 = put in, 0 = taken out, 128 = as the app has it
    def _region_open(self, a, w, h):
        prev, key = self.preview.prev, 'mask_ha' if a.name == 'ha' else 'mask_mw'
        base, S, u = prev.region(a.name, self.ui_vals)
        a.u = u * w / base.shape[1]
        a.app, a.sky = (cv2.resize(x, (w, h), interpolation=cv2.INTER_AREA) for x in (base, S))
        a.base = np.uint8(np.clip(a.app, 0, 1) * 255 + .5)
        a.none = np.full((h, w), 128, np.uint8)
        old = self._area_file(self.ui_vals[key]) if self.ui_vals.get(key) else None
        if old is None:
            a.paint = a.none
        else:
            a.paint = cv2.resize(np.uint8(prev._crop(old) * 255 + .5), (w, h), interpolation=cv2.INTER_NEAREST)
            if a.name == 'sky':                      # the sky is what the Milky Way leaves: painted on one, wiped off the other
                a.paint = 255 - a.paint
        a.steps, a.count, a.back = [], 0, False
        a.mask = self._region_mask(a)

    def _region_mask(self, a):
        if a.paint is a.none:
            return a.base
        return np.uint8(np.clip(mwlayers.repaint(a.app, a.sky, a.paint, a.u), 0, 1) * 255 + .5)

    def _region_stroke(self, a):
        """a stroke ended, or was taken back: what it says is kept hard, the soft edge is made anew"""
        n, now = len(self.viewer.land_steps), self.viewer.land_mask()
        if n < a.count:
            a.paint = a.steps.pop() if a.steps else a.none
        else:
            was, x = a.seen.astype(np.int16), now.astype(np.int16)
            on, off = (x - was > 2) & (2 * (255 - x) < 255 - was), (was - x > 2) & (2 * x < was)
            paint = a.none if a.back else np.where(on, np.uint8(255), np.where(off, np.uint8(0), a.paint)) if on.any() or off.any() else a.paint
            a.steps, a.paint = (a.steps + [a.paint])[-n:] if n else [], paint
            now = self._region_mask(a)
            self.viewer.land_show(now)
        a.count, a.back, a.seen = n, False, now

    def _keep_region(self, a, _):
        key = 'mask_ha' if a.name == 'ha' else 'mask_mw'
        paint = 255 - a.paint if a.name == 'sky' else a.paint
        name = self._area_save(self._uncropped(paint, None, 128, cv2.INTER_NEAREST), key[5:]) if ((paint < 64) | (paint > 191)).any() else ''
        self._area_step()
        self.ui_vals[key] = name
        self._show_region(self.land['mw_layers'])

    def _keep_object(self, a, mask):
        some = (mask > 127).any()
        if not some and a.index is None:
            return
        self._area_step()
        rows = self._areas()
        if not some:
            rows.pop(a.index)
        else:
            file = self._area_save(self._uncropped(mask, None), 'area')
            if a.index is None:
                n = 1 + len(rows)
                rows.append({'name': a.name or tr('Vật {n}').format(n=n), 'file': file})
            else:
                rows[a.index] = {**rows[a.index], 'file': file}
        self.ui_vals['areas'] = rows
        self._area_list(len(rows) - 1 if a.index is None else a.index)

    def _uncropped(self, mask, old, empty=0, how=cv2.INTER_AREA):
        """the mask of the picture before the crop steps of an older project; old: what was there (0..1), None = empty"""
        prev = self.preview.prev
        if not prev.crops:
            return mask
        H, W = prev.full_shape[:2]
        k = min(1., self.viewer.LAND_MAX / max(H, W))
        H, W = round(H * k), round(W * k)
        at = prev._crop(np.arange(H * W).reshape(H, W, 1))
        y, x = divmod(int(at[0, 0, 0]), W)
        out = np.full((H, W), empty, np.uint8) if old is None else np.uint8(cv2.resize(old.astype(np.float32), (W, H), interpolation=cv2.INTER_AREA) * 255 + .5)
        out[y:y + at.shape[0], x:x + at.shape[1]] = cv2.resize(mask, at.shape[1::-1], interpolation=how)
        return out

    def _area_image(self):
        """what the AI model looks at: a deep-sky picture without its stars, which hide the edge of a nebula"""
        if self._area is None:
            return None
        if self._area.kind == 'land':
            return self.viewer.after
        prev = self.preview.prev
        return to_qimage(prev._crop(np.clip(autostretch(prev.sl), 0, 1)))

    def _area_file(self, name):
        m = cv2.imdecode(np.fromfile(str(self.proj.root / name), np.uint8), cv2.IMREAD_GRAYSCALE) if (self.proj.root / name).is_file() else None
        return None if m is None else m.astype(np.float32) / 255

    def _area_picture(self, img):
        """the picture under the paint"""
        return brighter(img) if self._area and self.a_bright.isChecked() else img

    # ---------- the land, on the page of a timelapse or star trails
    def _land_row(self, v, q):
        q.b_land = QPushButton(tr('Sửa vùng đất…'))
        q.b_land.setToolTip(tr('App lấy nhầm trời thành đất, hay sót mái nhà, cành cây? Tô lại ngay trên ảnh, không phải chạy lại.'))
        q.b_land.clicked.connect(self.start_land_edit)
        v.addWidget(q.b_land, 0, Qt.AlignmentFlag.AlignLeft)
        q.land_note = label(tr('Vùng đất đang theo chỗ bạn đã tô.'), 'caption', wrap=True)
        q.land_note.hide()
        v.addWidget(q.land_note)

    def _land_note(self):
        q = self.land.get(self._land())
        if q is not None and hasattr(q, 'land_note'):
            q.land_note.setVisible(bool(self.ui_vals.get('land')))

    # ---------- the objects, on the page of a deep-sky picture
    def _area_panel(self):
        w = self.f_area = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        self.a_list = QListWidget()
        self.a_list.setAccessibleName(tr('Các vật chỉnh riêng'))
        self.a_list.currentRowChanged.connect(lambda _: self._area_rows())
        self.a_list.itemDoubleClicked.connect(lambda _: self.start_area(self.a_list.currentRow()))
        v.addWidget(self.a_list)
        row = QHBoxLayout()
        self.a_names = QPushButton(tr('Chọn theo tên'))
        self.a_names.setToolTip(tr('Tên các tinh vân, thiên hà có trong ảnh, tra theo toạ độ. App khoanh sẵn, bạn sửa lại rồi bấm Áp dụng.'))
        self.a_menu = QMenu(self.a_names)
        self.a_menu.aboutToShow.connect(self._fill_names)
        self.a_names.setMenu(self.a_menu)
        row.addWidget(self.a_names)
        b = QPushButton(tr('Tô trên ảnh…'))
        b.setToolTip(tr('Tô vật bằng cọ, hoặc bấm một cái cho AI khoanh'))
        b.clicked.connect(lambda: self.start_area())
        row.addWidget(b)
        row.addStretch()
        v.addLayout(row)
        self.a_box = QWidget()
        q = QVBoxLayout(self.a_box)
        q.setContentsMargins(0, 0, 0, 0)
        q.setSpacing(8)
        row = QHBoxLayout()
        self.a_name = label('', 'headline')
        row.addWidget(self.a_name, 1)
        for text, tip, do in ((tr('Sửa vùng…'), tr('Tô thêm hoặc tẩy bớt vùng của vật này'), lambda: self.start_area(self.a_list.currentRow())),
                              (tr('Bỏ'), tr('Không chỉnh riêng vật này nữa. Hoàn tác được.'), self._area_remove)):
            b = QPushButton(text)
            b.setToolTip(tip)
            b.setAccessibleName(tip)
            b.clicked.connect(do)
            row.addWidget(b)
        q.addLayout(row)
        self.a_rows = {}
        for key, lab, lo, hi, dec, hint, show, en in AREA_SLIDERS:
            r = SliderRow(f'area_{key}', lab, lo, hi, areas.DEFAULTS[key], decimals=dec, hint=hint, show=show, en=en)
            r.valueChanged.connect(self._slider_changed)
            r.sl.sliderReleased.connect(self._slider_released)
            self.a_rows[f'area_{key}'] = r
            q.addWidget(r)
        v.addWidget(self.a_box)
        self._area_list()
        return w

    def _areas(self):
        return [dict(a) for a in self.ui_vals.get('areas') or ()]

    def _area_list(self, at=None):
        rows, at = self._areas(), self.a_list.currentRow() if at is None else at
        self.a_list.blockSignals(True)
        self.a_list.clear()
        self.a_list.addItems([a['name'] + (' •' if areas.moved(a) else '') for a in rows])
        self.a_list.setCurrentRow(min(max(at, 0), len(rows) - 1))
        self.a_list.blockSignals(False)
        self.a_list.setVisible(bool(rows))
        self.a_list.setFixedHeight(min(max(len(rows), 1), 5) * max(self.a_list.sizeHintForRow(0) if rows else 0, 28) + 10)
        self._area_rows()

    def _area_rows(self):
        """the sliders show the object chosen in the list"""
        i, rows = self.a_list.currentRow(), self._areas()
        self.a_box.setVisible(0 <= i < len(rows))
        if 0 <= i < len(rows):
            self.a_name.setText(rows[i]['name'])
            for k, d in areas.DEFAULTS.items():
                self.a_rows[f'area_{k}'].set_value(rows[i].get(k, d))

    def _area_slid(self, key, val):
        i, rows = self.a_list.currentRow(), self._areas()
        if 0 <= i < len(rows):
            rows[i][key] = val
            self.ui_vals['areas'] = rows
            self.a_list.item(i).setText(rows[i]['name'] + (' •' if areas.moved(rows[i]) else ''))

    def _area_remove(self):
        i, rows = self.a_list.currentRow(), self._areas()
        if self._mine() and 0 <= i < len(rows):
            self._area_step()
            rows.pop(i)
            self.ui_vals['areas'] = rows
            self._area_list(i)
            self._mark_layers()
            self._finish_busy()
            self._debounce.start()

    def _objects(self):
        """-> what the catalogue knows in this picture, or None: its place in the sky is not known"""
        prev = self.preview.prev if self.preview else None
        if prev is None:
            return None
        if not hasattr(prev, 'names'):
            from astropy.io import fits
            head = fits.getheader(self.preview.paths[0])
            prev.names = areas.objects(head, prev.full_shape[:2]) if 'CRVAL1' in head else None
            if prev.names and prev.crops:
                H, W = prev.full_shape[:2]
                at = prev._crop(np.arange(H * W).reshape(H, W, 1))
                (y, x), (h, w) = divmod(int(at[0, 0, 0]), W), at.shape[:2]
                moved = [{**o, 'x': (o['x'] * W - x) / w, 'y': (o['y'] * H - y) / h, 'r': o['r'] * W / w} for o in prev.names]
                prev.names = [o for o in moved if 0 <= o['x'] < 1 and 0 <= o['y'] < 1]
        return prev.names

    def _fill_names(self):
        self.a_menu.clear()
        found = self._objects()
        for o in found or ():
            other = next((x for x in o['alias'].split('/') if ' ' in x or x.isalpha()), '')
            self.a_menu.addAction((o['name'] + (f'  {other}' if other else '')).replace('&', '&&'), lambda o=o: self.start_area(spot=o))
        if not found:
            self.a_menu.addAction(tr('Ảnh xem trước chưa mở xong') if self.preview is None or self.preview.prev is None else
                                  tr('Ảnh chưa định vị theo sao nên chưa tra được tên') if found is None else
                                  tr('Không có vật nào đủ lớn trong danh mục')).setEnabled(False)
