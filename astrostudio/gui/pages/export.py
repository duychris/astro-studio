"""Export page: destination folder, output formats, web long-edge size, size estimate and exported files."""
import re
from pathlib import Path

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices, QImageReader
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QFileDialog, QGridLayout, QHBoxLayout, QLineEdit, QPushButton,
                             QSizePolicy, QSpinBox)

from ...post import crop_box
from ..common import _short, label, load_qimage, page
from ..i18n import tr

WEB_SIZES = [
    (None, tr('Mặc định (1600 px)')),
    (2048, '2048 px'),
    (4096, '4096 px'),
    (0, tr('Cỡ gốc')),
]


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
        self._export_dir = ''
        self._export_src = None
        self._export_dims = None
        self._export_part = 1.0
        g = QGridLayout()
        g.setHorizontalSpacing(8)
        g.setVerticalSpacing(8)
        g.addWidget(label(tr('Tên tệp:')), 0, 0)
        self.e_name = QLineEdit()
        g.addWidget(self.e_name, 0, 1)
        g.addWidget(label(tr('Chất lượng JPG:')), 1, 0)
        self.e_q = QSpinBox()
        self.e_q.setRange(60, 100)
        self.e_q.setValue(95)
        self.e_q.valueChanged.connect(lambda _: self._update_export_estimate())
        g.addWidget(self.e_q, 1, 1)
        g.addWidget(label(tr('Cỡ JPG web:')), 2, 0)
        self.e_web_size = QComboBox()
        self.e_web_size.setAccessibleName(tr('Cỡ cạnh dài JPG web'))
        self.e_web_size.setToolTip(tr('Cạnh dài tối đa của bản JPG web. Mặc định giữ đúng 1600 px như trước.'))
        for val, text in WEB_SIZES:
            self.e_web_size.addItem(text, val)
        self.e_web_size.currentIndexChanged.connect(lambda _: self._update_export_estimate())
        g.addWidget(self.e_web_size, 2, 1)
        v.addLayout(g)

        v.addWidget(label(tr('Định dạng'), 'headline'))
        self.e_fmts = {}
        for k, text, tip in (('tif', 'TIF 16-bit', tr('Giữ đủ 16-bit màu để chỉnh tiếp trong Photoshop, Lightroom')),
                             ('jpg', tr('JPG gốc'), tr('Độ phân giải đầy đủ, dùng chất lượng JPG ở trên')),
                             ('web', tr('JPG web'), tr('Bản nhẹ để xem nhanh và chia sẻ, theo cỡ cạnh dài đã chọn'))):
            cb = self.e_fmts[k] = QCheckBox(text)
            cb.setChecked(True)
            cb.setToolTip(tip)
            cb.toggled.connect(lambda _: self._export_opts_changed())
            v.addWidget(cb)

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
        b = QPushButton(tr('Mở thư mục'))
        b.clicked.connect(self._open_output)
        row.addWidget(b)
        row.addStretch()
        v.addLayout(row)
        v.addWidget(label(tr('Tệp đã xuất'), 'headline'))
        self.e_files = label(tr('Chưa có.'), 'secondary', wrap=True)
        self.e_files.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)   # a long name must not widen the page
        self.e_files.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        v.addWidget(self.e_files)
        v.addStretch()
        return sc

    def _export_formats(self):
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
        self._update_export_estimate()
        self._show_next()

    def _update_export_estimate(self):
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
        self.e_est.setText(tr('Ước tính: khoảng {p0} ({n} tệp)').format(p0=_est_fmt_size(total), n=len(fmts)))

    def _fill_export(self):
        try:
            ei = self.proj.index_of('export')
        except KeyError:
            return
        rec = self.proj.data['state'].get(self.proj.stage_id(ei), {})
        outs = (rec.get('art') or {}).get('outputs') or []
        ok = rec.get('status') == 'done'
        self.e_files.setText('\n'.join(Path(o).name for o in outs) if ok and outs else tr('Chưa có.'))
        self.e_files.setToolTip('\n'.join(outs) if ok else '')
        prev = (next((o for o in outs if o.endswith('_preview.jpg') and Path(o).exists()), None)
                or next((o for o in outs if o.endswith('.jpg') and Path(o).exists()), None))
        img = load_qimage(prev) if ok and prev else None
        if img is None and ok and outs:
            img = self._latest_preview()
        self._show(img, tr('Ảnh đã xuất') if img else tr('Chưa xuất ảnh'))
        p = self.proj.data['pipeline'][ei].get('params', {})
        self.e_name.setText(p.get('name', 'final'))
        self.e_q.blockSignals(True)
        self.e_q.setValue(int(p.get('quality', 95)))
        self.e_q.blockSignals(False)
        fmts = set(p.get('formats', ('tif', 'jpg', 'web')))
        for k, cb in self.e_fmts.items():
            cb.blockSignals(True)
            cb.setChecked(k in fmts)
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
        if p.get('crop') and self._export_dims:
            x0, y0, x1, y1 = crop_box(*self._export_dims, p['crop'])
            self._export_part = (x1 - x0) * (y1 - y0) / (self._export_dims[0] * self._export_dims[1])
            self._export_dims = x1 - x0, y1 - y0
        self._export_opts_changed()

    def _export(self):
        if not self.proj or self.proc:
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
        ws = self.e_web_size.currentData()
        if ws is None:
            p.pop('web_size', None)
        else:
            p['web_size'] = ws
        self.proj.save()
        self.start_run()

    def _open_output(self):
        if self.proj:
            out = self._export_folder()
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(out if out.exists() else self.proj.root)))
