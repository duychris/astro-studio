"""Export page: output file name, JPEG quality and list of exported files."""
import re
from pathlib import Path

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import QGridLayout, QHBoxLayout, QLineEdit, QPushButton, QSizePolicy, QSpinBox

from ..common import label, load_qimage, page
from ..i18n import tr


class ExportPageMixin:
    def _p_export(self):
        sc, v = page(tr('Xuất ảnh'), tr('TIF 16-bit để chỉnh tiếp (Photoshop, Lightroom), JPG để chia sẻ.'))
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
        g.addWidget(self.e_q, 1, 1)
        v.addLayout(g)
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
        prev = next((o for o in outs if o.endswith('_preview.jpg')), None)
        img = load_qimage(prev) if ok else None
        self._show(img, tr('Ảnh đã xuất') if img else tr('Chưa xuất ảnh'))
        p = self.proj.data['pipeline'][ei].get('params', {})
        self.e_q.setValue(int(p.get('quality', 95)))

    def _export(self):
        if not self.proj or self.proc:
            return
        ei = self.proj.index_of('export')
        p = self.proj.data['pipeline'][ei].setdefault('params', {})
        p['name'] = re.sub(r'[\\/:*?"<>|]', '_', self.e_name.text().strip() or 'final')
        p['quality'] = self.e_q.value()
        self.proj.save()
        self.start_run()

    def _open_output(self):
        if self.proj:
            out = self.proj.root / 'output'
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(out if out.exists() else self.proj.root)))
