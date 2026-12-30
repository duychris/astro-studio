"""Export page: destination folder, output formats, web long-edge size, size estimate and exported files."""
import json
import re
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer, QUrl
from PyQt6.QtGui import QDesktopServices, QImage, QImageReader
from PyQt6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QFileDialog, QGridLayout, QHBoxLayout, QLineEdit, QListWidget, QMenu, QPushButton,
                             QSizePolicy, QSpinBox, QVBoxLayout, QWidget)

from ... import plaque, skynames, timelapse, video
from ...post import crop_box, remove_dust
from ...project import Project
from ..common import _qimage_rgb, _short, app_attr, label, load_qimage, page, recent_projects, settings
from ..i18n import LANG, engine_text, tr
from ..widgets import to_qimage
from .finish import VID_ASPECT

WEB_SIZES = [
    (None, tr('Mặc định (1600 px)')),
    (2048, '2048 px'),
    (4096, '4096 px'),
    (0, tr('Cỡ gốc')),
]
VID_RES = [
    ('720p', tr('720p (xem nhanh)')),
    ('1080p', '1080p Full HD'),
    ('4k', '4K UHD'),
    ('orig', tr('Cỡ gốc')),
]
VID_FPS = [(24, '24 fps'), (25, '25 fps'), (30, '30 fps'), (60, '60 fps')]
VID_QUALITY = [
    ('high', tr('Cao')),
    ('normal', tr('Chuẩn')),
    ('web', tr('Nhẹ')),
]

BARS = [('none', tr('Không')), ('light', tr('Trắng')), ('dark', tr('Đen')), ('frame', tr('Khung'))]
LOGOS = [('app', tr('Của app')), ('own', tr('Của tôi')), ('none', tr('Không'))]


def _est_fmt_size(n):
    if n >= 1e9:
        return f'{n / 1e9:.1f} GB'
    if n >= 1e6:
        return f'{n / 1e6:.1f} MB' if n < 10e6 else f'{n / 1e6:.0f} MB'
    return f'{max(n / 1e3, 1):.0f} KB'


def _jpg_bpp(quality):
    t = max(0.0, min(1.0, (quality - 60) / 35.0))
    extra = 0.42 * max(0.0, (quality - 95) / 5.0)
    return 0.08 + 0.45 * (t ** 2) + extra


def _image_dims(path):
    """Read (width, height) from image header without decoding pixels, or None."""
    if not path or not Path(path).is_file():
        return None
    r = QImageReader(str(path))
    sz = r.size()
    if sz.isValid() and sz.width() > 0 and sz.height() > 0:
        return sz.width(), sz.height()
    return None


class ExportPageMixin:
    def _p_export(self):
        sc, v = page(tr('Xuất ảnh'), tr('TIF 16-bit để chỉnh tiếp (Photoshop, Lightroom), JPG để chia sẻ.'))
        self.e_title = sc.widget().findChildren(type(label('')))[0]
        self.e_subtitle = sc.widget().findChildren(type(label('')))[1]
        self._export_dir = ''
        self._export_src = None
        self._export_dims = None
        self._export_part = 1.0
        self._vid_meta = None
        self._vid_mp4 = None
        self._export_live = False                        # the picture shown is drawn from the sliders: no file has it yet
        g = QGridLayout()
        g.setHorizontalSpacing(8)
        g.setVerticalSpacing(8)
        g.addWidget(label(tr('Tên tệp:')), 0, 0)
        self.e_name = QLineEdit()
        g.addWidget(self.e_name, 0, 1)
        v.addLayout(g)

        # --- still image options
        self.e_still_box = QWidget()
        sv = QVBoxLayout(self.e_still_box)
        sv.setContentsMargins(0, 0, 0, 0)
        sv.setSpacing(10)
        sg = QGridLayout()
        sg.setHorizontalSpacing(8)
        sg.setVerticalSpacing(8)
        sg.addWidget(label(tr('Chất lượng JPG:')), 0, 0)
        self.e_q = QSpinBox()
        self.e_q.setRange(60, 100)
        self.e_q.setValue(95)
        self.e_q.valueChanged.connect(lambda _: self._update_export_estimate())
        sg.addWidget(self.e_q, 0, 1)
        sg.addWidget(label(tr('Cỡ JPG web:')), 1, 0)
        self.e_web_size = QComboBox()
        self.e_web_size.setAccessibleName(tr('Cỡ cạnh dài JPG web'))
        self.e_web_size.setToolTip(tr('Cạnh dài tối đa của bản JPG web. Mặc định giữ đúng 1600 px như trước.'))
        for val, text in WEB_SIZES:
            self.e_web_size.addItem(text, val)
        self.e_web_size.currentIndexChanged.connect(lambda _: self._update_export_estimate())
        sg.addWidget(self.e_web_size, 1, 1)
        sv.addLayout(sg)

        sv.addWidget(label(tr('Định dạng'), 'headline'))
        self.e_fmts = {}
        for k, text, tip in (('tif', 'TIF 16-bit', tr('Giữ đủ 16-bit màu để chỉnh tiếp trong Photoshop, Lightroom')),
                             ('jpg', tr('JPG gốc'), tr('Độ phân giải đầy đủ, dùng chất lượng JPG ở trên')),
                             ('web', tr('JPG web'), tr('Bản nhẹ để xem nhanh và chia sẻ, theo cỡ cạnh dài đã chọn'))):
            cb = self.e_fmts[k] = QCheckBox(text)
            cb.setChecked(True)
            cb.setToolTip(tip)
            cb.toggled.connect(lambda _: self._export_opts_changed())
            sv.addWidget(cb)
        self._bar_box(sv)
        self.e_layer_box = QWidget()                     # panoramas only: what it was joined from
        lv = QVBoxLayout(self.e_layer_box)
        lv.setContentsMargins(0, 6, 0, 0)
        lv.setSpacing(10)
        lv.addWidget(label(tr('Lớp cho Photoshop'), 'headline'))
        self.e_layers = {}
        for k, text, tip in (('parts', tr('Trời và tiền cảnh thành hai ảnh riêng'), tr('Hai tệp TIF nằm khít lên ảnh chính. Trời ghép theo sao, tiền cảnh ghép theo mặt đất.')),
                             ('photos', tr('Từng tấm thành lớp'), tr('Mỗi tấm gốc một tệp TIF, đã uốn vào đúng chỗ trong pano, phần còn lại trong suốt.')),
                             ('clear', tr('Chỗ trống trong suốt'), tr('Góc không có ảnh thành trong suốt thay vì đen, ở tệp TIF 16-bit và hai ảnh riêng.'))):
            cb = self.e_layers[k] = QCheckBox(text)
            cb.setToolTip(tip)
            cb.toggled.connect(lambda _: self._export_opts_changed())
            lv.addWidget(cb)
        lv.addWidget(label(tr('Các lớp giữ màu máy chụp, chưa có chỉnh sửa ở trang Hoàn thiện.'), 'caption', wrap=True))
        sv.addWidget(self.e_layer_box)
        v.addWidget(self.e_still_box)

        # --- timelapse video options
        self.e_vid_box = QWidget()
        vv = QVBoxLayout(self.e_vid_box)
        vv.setContentsMargins(0, 0, 0, 0)
        vv.setSpacing(10)
        vg = QGridLayout()
        vg.setHorizontalSpacing(8)
        vg.setVerticalSpacing(8)
        vg.addWidget(label(tr('Độ phân giải:')), 0, 0)
        self.e_vid_res = QComboBox()
        self.e_vid_res.setAccessibleName(tr('Độ phân giải video'))
        for val, text in VID_RES:
            self.e_vid_res.addItem(text, val)
        self.e_vid_res.setCurrentIndex(1)
        self.e_vid_res.currentIndexChanged.connect(lambda _: self._update_export_estimate())
        vg.addWidget(self.e_vid_res, 0, 1)
        vg.addWidget(label(tr('Tỉ lệ khung:')), 1, 0)
        self.e_vid_aspect = QComboBox()
        self.e_vid_aspect.setAccessibleName(tr('Tỉ lệ khung video'))
        for val, text in VID_ASPECT:
            self.e_vid_aspect.addItem(text, val)
        self.e_vid_aspect.currentIndexChanged.connect(lambda _: self._export_aspect_changed())
        vg.addWidget(self.e_vid_aspect, 1, 1)
        vg.addWidget(label(tr('Tốc độ khung:')), 2, 0)
        self.e_vid_fps = QComboBox()
        self.e_vid_fps.setAccessibleName(tr('Tốc độ khung hình'))
        for val, text in VID_FPS:
            self.e_vid_fps.addItem(text, val)
        self.e_vid_fps.setCurrentIndex(2)
        self.e_vid_fps.currentIndexChanged.connect(lambda _: self._update_export_estimate())
        vg.addWidget(self.e_vid_fps, 2, 1)
        vg.addWidget(label(tr('Chất lượng:')), 3, 0)
        self.e_vid_q = QComboBox()
        self.e_vid_q.setAccessibleName(tr('Chất lượng nén video'))
        for val, text in VID_QUALITY:
            self.e_vid_q.addItem(text, val)
        self.e_vid_q.setCurrentIndex(1)
        self.e_vid_q.currentIndexChanged.connect(lambda _: self._update_export_estimate())
        vg.addWidget(self.e_vid_q, 3, 1)
        vv.addLayout(vg)
        self.e_keep_frames = QCheckBox(tr('Giữ chuỗi ảnh đã chỉnh'))
        self.e_keep_frames.setToolTip(tr('Lưu thêm từng khung hình JPG đã chỉnh trong thư mục con để dựng lại bằng phần mềm khác.'))
        self.e_keep_frames.toggled.connect(lambda _: self._update_export_estimate())
        vv.addWidget(self.e_keep_frames)
        self._nights_box(vv)
        self.e_vid_warn = label(tr('Chưa tìm thấy FFmpeg trên máy: cần cài FFmpeg để xuất file MP4.'), 'caption', wrap=True)
        self.e_vid_warn.hide()
        vv.addWidget(self.e_vid_warn)
        self.e_vid_box.hide()
        v.addWidget(self.e_vid_box)

        v.addWidget(label(tr('Thư mục lưu'), 'headline'))
        self.e_dir_lbl = label(tr('output của dự án'), 'secondary')
        self.e_dir_lbl.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        v.addWidget(self.e_dir_lbl)
        row = QHBoxLayout()
        b = QPushButton(tr('Chọn thư mục…'))
        b.clicked.connect(self._pick_export_dir)
        row.addWidget(b)
        self.b_export_home = QPushButton(tr('Về mặc định'))
        self.b_export_home.setToolTip(tr('Lưu vào thư mục output của dự án'))
        self.b_export_home.clicked.connect(lambda: self._set_export_dir(''))
        self.b_export_home.hide()
        row.addWidget(self.b_export_home)
        row.addStretch()
        v.addLayout(row)

        self.e_est = label('', 'caption', wrap=True)
        v.addWidget(self.e_est)

        row = QHBoxLayout()
        self.b_export = b = QPushButton(tr('Xuất ảnh'))
        b.setObjectName('primary')
        b.clicked.connect(self._export)
        row.addWidget(b)
        self.b_open_vid = QPushButton(tr('Mở video'))
        self.b_open_vid.clicked.connect(self._open_video)
        self.b_open_vid.hide()
        row.addWidget(self.b_open_vid)
        b = QPushButton(tr('Mở thư mục'))
        b.clicked.connect(self._open_output)
        row.addWidget(b)
        row.addStretch()
        v.addLayout(row)
        self.b_export_tl = QPushButton(tr('Tạo Timelapse từ bộ ảnh này…'))
        self.b_export_tl.setToolTip(tr('Tạo dự án timelapse mới dùng lại đúng bộ ảnh gốc của dự án vệt sao này.'))
        self.b_export_tl.clicked.connect(self.create_timelapse_from_trails)
        self.b_export_tl.hide()
        v.addWidget(self.b_export_tl, 0, Qt.AlignmentFlag.AlignLeft)
        v.addWidget(label(tr('Tệp đã xuất'), 'headline'))
        self.e_files = label(tr('Chưa có.'), 'secondary', wrap=True)
        self.e_files.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)   # a long name must not widen the page
        self.e_files.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        v.addWidget(self.e_files)
        v.addStretch()
        return sc

    # ---------- a bar with the facts below the JPG, and the names on it (plaque.py)
    def _bar_box(self, v):
        self.e_bar_box = QWidget()
        b = QVBoxLayout(self.e_bar_box)
        b.setContentsMargins(0, 6, 0, 0)
        b.setSpacing(8)
        b.addWidget(label(tr('Ghi lên ảnh JPG'), 'headline'))
        g = QGridLayout()
        g.setHorizontalSpacing(8)
        g.setVerticalSpacing(8)
        g.setColumnStretch(1, 1)
        self.e_bar = QComboBox()
        for val, text in BARS:
            self.e_bar.addItem(text, val)
        self.e_bar.setToolTip(tr('Thêm một thanh dưới ảnh: tên ảnh, máy chụp, tiêu cự, số tấm, ISO, ngày, nơi chụp, người chụp. Tệp TIF giữ nguyên.'))
        g.addWidget(label(tr('Thanh thông tin:')), 0, 0)
        g.addWidget(self.e_bar, 0, 1)
        self.e_title_text, self.e_site, self.e_by, self.e_logo = QLineEdit(), QLineEdit(), QLineEdit(), QComboBox()
        for val, text in LOGOS:
            self.e_logo.addItem(text, val)
        self.e_bar_rows = []
        for i, (text, w) in enumerate(((tr('Tên ảnh:'), self.e_title_text), (tr('Nơi chụp:'), self.e_site), (tr('Người chụp:'), self.e_by), (tr('Logo:'), self.e_logo)), 1):
            t = label(text)
            w.setAccessibleName(text.rstrip(':'))
            g.addWidget(t, i, 0)
            g.addWidget(w, i, 1)
            self.e_bar_rows += [t, w]
        self.b_logo = QPushButton(tr('Chọn ảnh logo…'))
        self.b_logo.clicked.connect(self._pick_logo)
        g.addWidget(self.b_logo, 5, 1)
        b.addLayout(g)
        self.e_names = QCheckBox(tr('Ghi tên vật thể lên ảnh'))
        self.e_names.setToolTip(tr('Tên thiên hà, tinh vân, cụm sao và sao sáng, kèm vòng tròn đúng cỡ. Chỉ có khi app đã định vị được ảnh.'))
        b.addWidget(self.e_names)
        self.e_names_no = label(tr('Chưa ghi được tên vật thể: app chưa định vị được ảnh này trên bầu trời.'), 'caption', wrap=True)
        b.addWidget(self.e_names_no)
        v.addWidget(self.e_bar_box)
        self._bar_timer = QTimer(self)                   # typing: the picture follows once the hand rests
        self._bar_timer.setSingleShot(True)
        self._bar_timer.setInterval(250)
        self._bar_timer.timeout.connect(self._show_bar)
        self._bar_place, self._bar_facts, self._bar_marks, self._bar_plain = None, {}, [], None
        self.e_bar.currentIndexChanged.connect(lambda _: self._bar_changed())
        self.e_logo.currentIndexChanged.connect(lambda _: self._bar_changed(logo=True))
        self.e_names.toggled.connect(lambda _: self._bar_changed())
        for w in (self.e_title_text, self.e_site, self.e_by):
            w.textChanged.connect(lambda _: self._bar_timer.start())

    def _bar_params(self):
        """what the export is to write on the JPG; None = nothing"""
        p = {'kind': self.e_bar.currentData() or 'none', 'names': self.e_names.isChecked() and self._bar_place is not None, 'logo': self.e_logo.currentData() or 'app',
             'by': self.e_by.text().strip(), 'site': self.e_site.text().strip(), 'title': self.e_title_text.text().strip(), 'lang': LANG}
        if p['logo'] == 'own' and plaque.LOGO_FILE.is_file():
            p['stamp'] = plaque.LOGO_FILE.stat().st_mtime_ns               # another picture under the same name is another export
        return p if plaque.wanted(p) else None

    def _bar_changed(self, logo=False):
        if logo and self.e_logo.currentData() == 'own' and not plaque.LOGO_FILE.is_file():
            self._pick_logo()
        self._bar_layout()
        self._show_bar()

    def _bar_layout(self):
        on = self.e_bar.currentData() not in (None, 'none')
        for w in self.e_bar_rows:
            w.setVisible(on)
        self.b_logo.setVisible(on and self.e_logo.currentData() == 'own')
        self.e_names.setVisible(self._bar_place is not None)
        self.e_names_no.setVisible(self._bar_place is None and on)

    def _pick_logo(self):
        f, _ = QFileDialog.getOpenFileName(self, tr('Chọn ảnh logo'), '', tr('Ảnh') + ' (*.png *.jpg *.jpeg *.webp *.bmp *.svg)')
        if f and not plaque.keep_logo(f):
            self.e_names_no.setText(tr('Không đọc được ảnh logo này.'))
            self.e_names_no.show()
        elif f:
            self._show_bar()
        if not plaque.LOGO_FILE.is_file():               # none chosen: back to the app's
            self.e_logo.blockSignals(True)
            self.e_logo.setCurrentIndex(0)
            self.e_logo.blockSignals(False)
            self._bar_layout()

    def _fill_bar(self, p, art, dims, crop):
        """the person's taste is the same for all pictures made after it was chosen; an older project keeps what it was exported with"""
        try:
            taste = json.loads(settings().value('plaque', '') or '{}')
        except (TypeError, ValueError):
            taste = {}
        own = p.get('plaque')
        if own is None:
            own = {k: taste[k] for k in ('logo', 'by') if k in taste}
            if taste.get('since') and str(self.proj.data.get('created', '')) >= taste['since']:
                own.update(kind=taste.get('kind', 'none'), names=taste.get('names', False))
        self._bar_place = skynames.of_art(art, *dims, crop) if dims else None
        self._bar_facts = plaque.facts(self.proj.data, art) if dims else {}
        self._bar_marks = skynames.marks(self._bar_place, LANG) if self._bar_place else []
        self._bar_subject = skynames.subject(self._bar_place, LANG) if self._bar_place else ''
        self.e_title_text.setPlaceholderText(self._bar_subject or tr('Dải Ngân Hà'))
        for w, v in ((self.e_title_text, own.get('title', '')), (self.e_site, own.get('site', '')), (self.e_by, own.get('by', ''))):
            w.blockSignals(True)
            w.setText(v)
            w.blockSignals(False)
        for w, v in ((self.e_bar, own.get('kind', 'none')), (self.e_logo, own.get('logo', 'app'))):
            w.blockSignals(True)
            w.setCurrentIndex(max(0, w.findData(v)))
            w.blockSignals(False)
        self.e_names.blockSignals(True)
        self.e_names.setChecked(bool(own.get('names')))
        self.e_names.blockSignals(False)
        self._bar_layout()

    def _keep_bar(self, p):
        b = self._bar_params()
        was = p.pop('plaque', None)
        if b or was:
            p['plaque'] = b or {'kind': 'none'}
        try:
            old = json.loads(settings().value('plaque', '') or '{}')
        except (TypeError, ValueError):
            old = {}
        now = {'kind': (b or {}).get('kind', 'none'), 'names': bool((b or {}).get('names')), 'logo': self.e_logo.currentData(), 'by': self.e_by.text().strip()}
        if b:
            now['since'] = old.get('since') or datetime.now().isoformat(timespec='seconds')
        settings().setValue('plaque', json.dumps(now))

    def _show_bar(self):
        """the picture as it will be exported, drawn on its small copy"""
        self._bar_timer.stop()
        if self._bar_plain is None or self._is_video_export() or not self.proj:
            return
        b = self._bar_params()
        jpg = self.e_fmts['jpg'].isChecked() or self.e_fmts['web'].isChecked()
        if not b or not jpg:
            if self._bar_shown:
                self._bar_shown = False
                self._show(self._bar_plain, tr('Xem thử ảnh xuất'))
            return
        a = plaque.Plaque(b, self._bar_facts, self._bar_subject, self._bar_marks).dress(plaque.pixels(self._bar_plain))
        self._bar_shown = True
        self._show(QImage(a.tobytes(), a.shape[1], a.shape[0], 3 * a.shape[1], QImage.Format.Format_RGB888).copy(), tr('Xem thử ảnh xuất'), rgb=_qimage_rgb(self._bar_plain))

    def _plain_copy(self, crop, dust=()):
        """a small copy of the finished picture, its dust removed and cut as the export does it"""
        f = self._export_src and Path(self._export_src).with_name('preview.jpg')
        img = load_qimage(f) if f else None
        if img is not None and dust:
            img = to_qimage(remove_dust(plaque.pixels(img) / 255, dust))
        if img is not None and crop:
            x0, y0, x1, y1 = crop_box(img.width(), img.height(), crop)
            img = img.copy(x0, y0, x1 - x0, y1 - y0)
        return img

    def _draw_edits(self):
        """The sliders were moved since the finish step last ran: the picture is drawn from them, as on the finish page, and comes
        through _export_drawn. -> False when there is nothing to draw it from"""
        self._export_live = True
        self._enter_finish()
        self._export_live = self.preview is not None
        if self._export_live and self.preview.prev is None:                # still opening; what is in view is the picture before the edits
            self._show(None, tr('Đang dựng ảnh xem thử…'))
        return self._export_live

    def _export_drawn(self):
        if not self._export_live:
            return
        final = remove_dust(self._last_final, self.dust_spots) if self.dust_spots else self._last_final
        img = to_qimage(final)
        img = img if self._windowed() else self._cut(img)
        if self._is_video_export():
            return self._show(img, tr('Xem trước video'))
        self._bar_plain, self._bar_shown = img, True     # shown with the bar, or as it is
        self._show_bar()

    def _show_still(self, p, outs, made):
        """The picture as it would be exported now. made: the last export is that already, so its file is shown"""
        edited = self._edited()
        if edited and self._draw_edits():
            return
        self._bar_plain = self._plain_copy(p.get('crop'), p.get('dust') or ())
        if self._bar_plain is not None and not made and not edited:        # another crop, or dust: only the export has to run
            self._bar_shown = True
            return self._show_bar()
        f = (next((o for o in outs if o.endswith('_preview.jpg') and Path(o).exists()), None)
             or next((o for o in outs if o.endswith('.jpg') and Path(o).exists()), None))
        img = load_qimage(f) if f else None
        if img is None and outs:
            img = self._latest_preview()
        self._show(img, (tr('Ảnh đã xuất') if made else tr('Ảnh đã xuất lần trước')) if img else tr('Chưa xuất ảnh'))
        if self._bar_params() and not (made and p.get('plaque') == self._bar_params()):
            self._show_bar()

    # ---------- several nights in one film. _nights: folders of timelapse projects in the order they play, '' is this one
    def _nights_box(self, v):
        self._nights, self._night_info = [''], {}
        v.addWidget(label(tr('Nối nhiều đêm'), 'headline'))
        v.addWidget(label(tr('Mỗi đêm là một dự án timelapse đã chạy xong bước Hoàn thiện, giữ màu đã chỉnh ở dự án đó. '
                             'Chuyển động và khung hình lấy theo dự án này.'), 'caption', wrap=True))
        self.e_nights = QListWidget()
        self.e_nights.setAccessibleName(tr('Các đêm theo thứ tự phát'))
        self.e_nights.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.e_nights.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.e_nights.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.e_nights.currentRowChanged.connect(lambda _: self._night_buttons())
        v.addWidget(self.e_nights)
        row = QHBoxLayout()
        self.b_night_add = QPushButton(tr('Thêm đêm…'))
        self.b_night_add.clicked.connect(self._night_menu)
        row.addWidget(self.b_night_add)
        self.b_night_up, self.b_night_down, self.b_night_out = (QPushButton(x) for x in (tr('Lên'), tr('Xuống'), tr('Bỏ đêm')))
        for b, tip, act in ((self.b_night_up, tr('Phát đêm này sớm hơn'), lambda: self._move_night(-1)),
                            (self.b_night_down, tr('Phát đêm này muộn hơn'), lambda: self._move_night(1)),
                            (self.b_night_out, tr('Bỏ đêm này khỏi video. Dự án của nó giữ nguyên.'), self._drop_night)):
            b.setToolTip(tip)
            b.clicked.connect(act)
            row.addWidget(b)
        row.addStretch()
        v.addLayout(row)
        self.e_join_box = QWidget()
        row = QHBoxLayout(self.e_join_box)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(label(tr('Chuyển cảnh (khung):')))
        self.e_join = QSpinBox()
        self.e_join.setRange(0, 240)
        self.e_join.setValue(24)
        self.e_join.setAccessibleName(tr('Số khung chuyển cảnh giữa hai đêm'))
        self.e_join.setToolTip(tr('Hai đêm hoà vào nhau trong chừng này khung. 0: cắt thẳng. Nhiều nhất một phần ba đêm ngắn nhất.'))
        self.e_join.valueChanged.connect(lambda _: self._update_export_estimate())
        self.e_join.editingFinished.connect(self._save_nights)
        row.addWidget(self.e_join)
        row.addStretch()
        v.addWidget(self.e_join_box)
        self.e_night_note = label('', 'caption', wrap=True)
        self.e_night_note.hide()
        v.addWidget(self.e_night_note)

    def _own_frames(self):
        """frames of this project that go into the video"""
        fin = self.proj.data['pipeline'][self.proj.index_of('timelapse_finish')].get('params', {}) if self.proj else {}
        return len(timelapse.kept((self._vid_meta or {}).get('frames') or [], fin))

    def _look_at_night(self, folder):
        """-> (name, frames, what is wrong with it or '')"""
        from ... import stages_timelapse
        if not folder:
            return self.proj.data.get('name', '') if self.proj else '', self._own_frames(), ''
        try:
            g = stages_timelapse.open_night(folder)
            return g.name, g.n, ''
        except (RuntimeError, OSError, ValueError, KeyError) as e:
            return Path(folder).name, 0, engine_text(str(e))

    def _show_nights(self, current=None):
        self._night_info = {f: self._look_at_night(f) for f in self._nights}
        many = len(self._nights) > 1
        self.e_nights.blockSignals(True)
        self.e_nights.clear()
        for i, f in enumerate(self._nights):
            name, n, wrong = self._night_info[f]
            self.e_nights.addItem(f'{i + 1}. {name} · ' + (tr('chưa sẵn sàng') if wrong else tr('{n} khung').format(n=n)) + ('' if f else ' · ' + tr('dự án này')))
            self.e_nights.item(i).setToolTip(wrong or f or str(self.proj.root if self.proj else ''))
        if current is not None:
            self.e_nights.setCurrentRow(current)
        self.e_nights.blockSignals(False)
        rows = min(len(self._nights), 5)
        self.e_nights.setFixedHeight(rows * max(self.e_nights.sizeHintForRow(0), 24) + 4)
        for w in (self.e_nights, self.e_join_box, self.b_night_up, self.b_night_down, self.b_night_out):
            w.setVisible(many)
        self._night_note([w for _, _, w in self._night_info.values() if w])
        self._night_buttons()
        self._update_export_estimate()

    def _night_note(self, wrong):
        self.e_night_note.setText('\n'.join(wrong))
        self.e_night_note.setVisible(bool(wrong))

    def _night_buttons(self):
        i = self.e_nights.currentRow()
        self.b_night_up.setEnabled(i > 0)
        self.b_night_down.setEnabled(0 <= i < len(self._nights) - 1)
        self.b_night_out.setEnabled(i >= 0 and bool(self._nights[i]))

    def _night_menu(self):
        m = QMenu(self)
        for f in self._more_nights():
            m.addAction(Path(f).name, lambda f=f: self.add_night(f)).setToolTip(f)
        if m.actions():
            m.addSeparator()
        m.addAction(tr('Chọn thư mục dự án…'), self._pick_night)
        m.setToolTipsVisible(True)
        m.exec(self.b_night_add.mapToGlobal(self.b_night_add.rect().bottomLeft()))

    def _more_nights(self):
        """timelapse projects opened lately that are not in the film yet"""
        here = {str(Path(f or self.proj.root).resolve()).lower() for f in self._nights}
        out = []
        for f in app_attr('recent_projects', recent_projects)():
            try:
                if str(Path(f).resolve()).lower() not in here and any(s['stage'] == 'timelapse_finish' for s in Project(f).data['pipeline']):
                    out.append(str(f))
            except (OSError, ValueError, KeyError):
                continue
        return out

    def _pick_night(self):
        d = QFileDialog.getExistingDirectory(self, tr('Chọn dự án timelapse để nối'), str(self.proj.root.parent))
        if d:
            self.add_night(d)

    def add_night(self, folder):
        """a project not ready is not taken in: it says what is missing"""
        folder = str(Path(folder).resolve())
        if folder.lower() in {str(Path(f or self.proj.root).resolve()).lower() for f in self._nights}:
            return self._night_note([tr('Đêm này đã có trong video.')])
        wrong = self._look_at_night(folder)[2]
        if wrong:
            return self._night_note([wrong])
        self._nights.append(folder)
        self._nights_changed(len(self._nights) - 1)

    def _move_night(self, d):
        i = self.e_nights.currentRow()
        if 0 <= i < len(self._nights) and 0 <= i + d < len(self._nights):
            self._nights[i], self._nights[i + d] = self._nights[i + d], self._nights[i]
            self._nights_changed(i + d)

    def _drop_night(self):
        i = self.e_nights.currentRow()
        if 0 <= i < len(self._nights) and self._nights[i]:
            del self._nights[i]
            self._nights_changed(min(i, len(self._nights) - 1))

    def _nights_changed(self, current):
        self._show_nights(current)
        self._save_nights()

    def _put_nights(self, p):
        """into the parameters of the export. The stamp changes when a joined night was finished again"""
        from ... import stages_timelapse
        if len(self._nights) < 2:
            p.pop('nights', None)
            p.pop('join', None)
            return
        p['nights'] = [{'project': f, 'stamp': stages_timelapse.night_stamp(f)} if f else {'project': ''} for f in self._nights]
        p['join'] = self.e_join.value()

    def _save_nights(self):
        """kept at once, a list takes work to make. While a run has the project open it waits for the export button"""
        if not self.proj or self.proc or not self._is_video_export() or any(w for _, _, w in self._night_info.values()):
            return
        self.proj = Project(self.proj.root)
        p = self.proj.data['pipeline'][self.proj.index_of('timelapse_export')].setdefault('params', {})
        was = dict(p)
        self._put_nights(p)
        if p != was:
            self.proj.save()
            self.update_rail()

    def _export_aspect_changed(self):
        if self._mine():                                 # the finish page draws the same shape
            self.vid_aspect = self.e_vid_aspect.currentData() or 'fill'
            self._dirty = True
            self._commit_finish()
        self._update_export_estimate()

    def _is_video_export(self):
        return bool(self.proj) and self._has('timelapse_export')

    def _export_formats(self):
        if self._is_video_export():
            return ['mp4']
        return [k for k in ('tif', 'jpg', 'web') if self.e_fmts[k].isChecked()]

    def _export_folder(self):
        if not self.proj:
            return Path()
        d = self._export_dir.strip()
        if not d:
            return self.proj.root / 'output'
        p = Path(d)
        return p if p.is_absolute() else self.proj.root / p

    def _set_export_dir(self, folder):
        self._export_dir = str(folder).strip() if folder else ''
        if self.proj and self._export_dir:
            try:
                if Path(self._export_dir).resolve() == (self.proj.root / 'output').resolve():
                    self._export_dir = ''
            except OSError:
                pass
        self._refresh_export_dir_label()

    def _refresh_export_dir_label(self):
        folder = self._export_folder()
        text = _short(folder) if self._export_dir else tr('output của dự án')
        self.e_dir_lbl.setText(self.e_dir_lbl.fontMetrics().elidedText(text, Qt.TextElideMode.ElideMiddle, 290))
        self.e_dir_lbl.setToolTip(str(folder))
        self.b_export_home.setVisible(bool(self._export_dir))

    def _pick_export_dir(self):
        if not self.proj:
            return
        start = self._export_folder()
        if not start.exists():
            start = self.proj.root
        d = QFileDialog.getExistingDirectory(self, tr('Chọn thư mục xuất ảnh'), str(start))
        if d:
            self._set_export_dir(str(Path(d)))

    def _export_opts_changed(self):
        self.e_q.setEnabled(self.e_fmts['jpg'].isChecked())
        self.e_web_size.setEnabled(self.e_fmts['web'].isChecked())
        self.e_layers['clear'].setEnabled(self.e_fmts['tif'].isChecked() or self.e_layers['parts'].isChecked())
        self.e_bar_box.setEnabled(self.e_fmts['jpg'].isChecked() or self.e_fmts['web'].isChecked())
        self._show_bar()
        self._update_export_estimate()
        self._show_next()

    def _vid_rate(self):
        """what one pixel took in the last export of this project, or None"""
        try:
            f = Path(self.proj.root) / 'cache' / self.proj.stage_id(self.proj.index_of('timelapse_export')) / 'rate.json'
            return json.loads(f.read_text(encoding='utf-8'))
        except (OSError, ValueError, KeyError, AttributeError):
            return None

    def _update_export_estimate(self):
        if self._is_video_export():
            if not self._vid_meta:
                self.e_est.setText(tr('Ước tính dung lượng sẽ hiện sau khi chuẩn bị timelapse.'))
                return
            from ...stages_timelapse import join_length
            counts = [n for _, n, _ in self._night_info.values() if n] or [self._own_frames()]
            n = join_length(counts, self.e_join.value())[1]
            sw, sh = self._vid_meta.get('width', 1920), self._vid_meta.get('height', 1080)
            res = self.e_vid_res.currentData() or '1080p'
            asp = self.e_vid_aspect.currentData() or 'fill'
            fps = int(self.e_vid_fps.currentData() or 30)
            qual = self.e_vid_q.currentData() or 'normal'
            ow, oh = video.target_size(sw, sh, res=res, aspect=asp)
            dur = n / max(fps, 1)
            lo, hi = video.estimate_bytes(n, ow, oh, quality=qual, known=self._vid_rate())
            if self.e_keep_frames.isChecked():
                lo, hi = (x + n * ow * oh * 0.28 for x in (lo, hi))
            size = _est_fmt_size(hi) if lo == hi else tr('{a} đến {b}').format(a=_est_fmt_size(lo), b=_est_fmt_size(hi))
            self.e_est.setText(tr('{w}×{h} · {n} khung · khoảng {dur:.1f} giây · ước tính {sz}').format(
                w=ow, h=oh, n=n, dur=dur, sz=size))
            return
        fmts = self._export_formats()
        if not fmts:
            self.e_est.setText(tr('Chọn ít nhất một định dạng để xuất.'))
            return
        src = self._export_src
        if not src or not Path(src).is_file():
            self.e_est.setText(tr('Ước tính dung lượng sẽ hiện sau khi hoàn thiện ảnh.'))
            return
        total = 0.0
        tif_bytes = Path(src).stat().st_size * self._export_part
        dims = self._export_dims
        w, h = dims if dims else (0, 0)
        px = (w * h) if dims else (tif_bytes / 6.0)
        if 'tif' in fmts:
            total += tif_bytes
        if 'jpg' in fmts:
            total += px * _jpg_bpp(self.e_q.value())
        if 'web' in fmts:
            ws = self.e_web_size.currentData()
            if ws is None:
                ww, wh = (1600, int(1600 * h / w)) if dims and w > 0 else (1600, 1067)
                wpx = ww * wh
            elif ws == 0:
                wpx = px
            else:
                if dims and max(w, h) > ws:
                    s = ws / max(w, h)
                    wpx = max(1, round(w * s)) * max(1, round(h * s))
                elif dims:
                    wpx = px
                else:
                    wpx = min(px, ws * ws * 0.67)
            total += wpx * _jpg_bpp(92)
        n, more = len(fmts), self._export_layers()
        if dims and ('parts' in more or 'photos' in more):
            total += self._layer_bytes(w, h, 'parts' in more, 'photos' in more)
            n += 2 * ('parts' in more) + ('photos' in more) * sum(bool(f.get('stars')) for f in (self._art('pano_align') or {}).get('pano_info') or [])
        self.e_est.setText(tr('Ước tính: khoảng {p0} ({n} tệp)').format(p0=_est_fmt_size(total), n=n))

    def _can_layer(self):
        """a panorama joined in the maker's colours, the way projects are made now"""
        return self._has('pano_align') and bool(self.proj.data['pipeline'][self.proj.index_of('pano_view')].get('params', {}).get('as_shot'))

    def _export_layers(self):
        if not self.proj or not self._can_layer():
            return []
        return [k for k, cb in self.e_layers.items() if cb.isChecked() and cb.isEnabled()]

    def _layer_bytes(self, w, h, *which):
        from ... import panophotos
        f = Path((self._art('pano_align') or {}).get('pano', ''))
        try:
            return panophotos.layer_bytes(f.parent, self.proj.data['pipeline'][self.proj.index_of('pano_view')].get('params', {}), w, h, *which)
        except (OSError, RuntimeError, ValueError, KeyError):
            return 0.

    @staticmethod
    def _told(outs):
        """the files by name, the photos of a panorama as one line"""
        single = [Path(o) for o in outs if Path(o).parent.name.endswith('_layers')]
        return [Path(o).name for o in outs if Path(o) not in single] + ([tr('{p0}: {p1} tấm').format(p0=single[0].parent.name, p1=len(single))] if single else [])

    def _fill_export(self):
        vid = self._is_video_export()
        self.e_title.setText(tr('Xuất video') if vid else tr('Xuất ảnh'))
        self.e_subtitle.setText(tr('Xuất video MP4 (H.264) sẵn sàng chia sẻ, có thể giữ thêm chuỗi ảnh đã chỉnh.') if vid
                                else tr('TIF 16-bit để chỉnh tiếp (Photoshop, Lightroom), JPG để chia sẻ.'))
        self.e_still_box.setVisible(not vid)
        self.e_vid_box.setVisible(vid)
        self.b_export.setText(tr('Xuất video') if vid else tr('Xuất ảnh'))
        self.b_export_tl.setVisible(bool(self.proj) and self._has('star_trails'))
        est_name = self._export_stage()
        try:
            ei = self.proj.index_of(est_name)
        except KeyError:
            return
        self._export_live = False
        self._commit_finish()                                # edits made while a run had the project open
        rec = self.proj.data['state'].get(self.proj.stage_id(ei), {})
        outs = (rec.get('art') or {}).get('outputs') or []
        ok = rec.get('status') == 'done'
        self.e_files.setText('\n'.join(self._told(outs)) if ok and outs else tr('Chưa có.'))
        self.e_files.setToolTip('\n'.join(outs) if ok else '')
        self._vid_mp4 = next((o for o in outs if o.lower().endswith('.mp4') and Path(o).exists()), None) if vid and ok else None
        self.b_open_vid.setVisible(bool(self._vid_mp4))
        p = self.proj.data['pipeline'][ei].get('params', {})
        if vid:
            self.e_name.setText(p.get('name', 'timelapse'))
            for cb, key, default in ((self.e_vid_res, 'res', '1080p'), (self.e_vid_aspect, 'aspect', 'fill'),
                                     (self.e_vid_fps, 'fps', 30), (self.e_vid_q, 'quality', 'normal')):
                idx = cb.findData(p.get(key, default))
                cb.blockSignals(True)
                cb.setCurrentIndex(idx if idx >= 0 else 0)
                cb.blockSignals(False)
            self.e_keep_frames.blockSignals(True)
            self.e_keep_frames.setChecked(bool(p.get('keep_frames', False)))
            self.e_keep_frames.blockSignals(False)
            self._set_export_dir(p.get('dir', ''))
            self.e_vid_warn.setVisible(video.find_ffmpeg() is None)
            self._vid_meta = None
            prep_art = self._art('timelapse_prep') or {}
            mp = prep_art.get('timelapse_meta')
            if mp and Path(mp).is_file():
                try:
                    self._vid_meta = json.loads(Path(mp).read_text(encoding='utf-8'))
                except (OSError, ValueError):
                    pass
            self.e_join.blockSignals(True)
            self.e_join.setValue(int(p.get('join', 24)))
            self.e_join.blockSignals(False)
            folders = [str(x.get('project') or '') for x in p.get('nights') or []]
            self._nights = folders if len(folders) > 1 and '' in folders else ['']
            self._show_nights()
            if not (self._edited() and self._draw_edits()):
                img = self._latest_preview()
                self._show(img, tr('Xem trước video') if img else tr('Chưa xuất video'))
            self._update_export_estimate()
            self._show_next()
            return
        self.e_name.setText(p.get('name', 'final'))
        self.e_q.blockSignals(True)
        self.e_q.setValue(int(p.get('quality', 95)))
        self.e_q.blockSignals(False)
        fmts = set(p.get('formats', ('tif', 'jpg', 'web')))
        for k, cb in self.e_fmts.items():
            cb.blockSignals(True)
            cb.setChecked(k in fmts)
            cb.blockSignals(False)
        self.e_layer_box.setVisible(self._can_layer())
        for k, cb in self.e_layers.items():
            cb.blockSignals(True)
            cb.setChecked(k in (p.get('layers') or ()))
            cb.blockSignals(False)
        ws = p.get('web_size', None)
        idx = self.e_web_size.findData(ws)
        self.e_web_size.blockSignals(True)
        self.e_web_size.setCurrentIndex(idx if idx >= 0 else 0)
        self.e_web_size.blockSignals(False)
        self._set_export_dir(p.get('dir', ''))
        prev_art = self._art('export', -1) or {}
        src = prev_art.get('image')
        self._export_src = src if src and Path(src).is_file() else None
        self._export_dims = _image_dims(self._export_src)
        self._export_part = 1.0
        whole, box = self._export_dims, None
        if p.get('crop') and self._export_dims:
            x0, y0, x1, y1 = crop_box(*self._export_dims, p['crop'])
            box = x0 / whole[0], y0 / whole[1], x1 / whole[0], y1 / whole[1]
            self._export_part = (x1 - x0) * (y1 - y0) / (self._export_dims[0] * self._export_dims[1])
            self._export_dims = x1 - x0, y1 - y0
        self._bar_plain, self._bar_shown = None, False                     # nothing is drawn until all fields are filled
        self._fill_bar(p, prev_art, whole, box)
        self._export_opts_changed()
        self._show_still(p, outs if ok else [], self.proj.status()[ei][1] == 'done')

    def _export(self):
        if not self.proj or self.proc:
            return
        if self._is_video_export():
            self._show_nights(self.e_nights.currentRow())        # another project may have changed since
            if any(w for _, _, w in self._night_info.values()):
                return
            ei = self.proj.index_of('timelapse_export')
            p = self.proj.data['pipeline'][ei].setdefault('params', {})
            p['name'] = re.sub(r'[\\/:*?"<>|]', '_', self.e_name.text().strip() or 'timelapse')
            p['res'] = self.e_vid_res.currentData() or '1080p'
            p['aspect'] = self.e_vid_aspect.currentData() or 'fill'
            p['fps'] = int(self.e_vid_fps.currentData() or 30)
            p['quality'] = self.e_vid_q.currentData() or 'normal'
            self._put_nights(p)
            if self.e_keep_frames.isChecked():
                p['keep_frames'] = True
            else:
                p.pop('keep_frames', None)
            if self._export_dir:
                p['dir'] = self._export_dir
            else:
                p.pop('dir', None)
            self.proj.save()
            self.start_run()
            return
        fmts = self._export_formats()
        if not fmts:
            return
        ei = self.proj.index_of('export')
        p = self.proj.data['pipeline'][ei].setdefault('params', {})
        p['name'] = re.sub(r'[\\/:*?"<>|]', '_', self.e_name.text().strip() or 'final')
        p['quality'] = self.e_q.value()
        if self._export_dir:
            p['dir'] = self._export_dir
        else:
            p.pop('dir', None)
        if fmts != ['tif', 'jpg', 'web']:
            p['formats'] = fmts
        else:
            p.pop('formats', None)
        if self._export_layers():
            p['layers'] = self._export_layers()
        else:
            p.pop('layers', None)
        ws = self.e_web_size.currentData()
        if ws is None:
            p.pop('web_size', None)
        else:
            p['web_size'] = ws
        self._keep_bar(p)
        self.proj.save()
        self.start_run()

    def _open_video(self):
        if self._vid_mp4 and Path(self._vid_mp4).exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._vid_mp4)))

    def _open_output(self):
        if self.proj:
            out = self._export_folder()
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(out if out.exists() else self.proj.root)))
