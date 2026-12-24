"""Frame check & panorama framing page: stack QC, suspect frames, skyline check and pano projection."""
import math
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QHeaderView, QPushButton, QTableWidget, QTableWidgetItem,
                             QVBoxLayout, QWidget)

from ... import nightscape, presets
from ..common import BadFrames, label, load_qimage, page, seg
from ..i18n import tr
from ..landbrush import LandBrush, first_look
from ..widgets import SliderRow, to_qimage
from .finish import PCT


class FramingPageMixin:
    QC_HELP = (tr('Các stack và trọng số khi ghép. Stack có sao to, mờ (FWHM cao) thì trọng số thấp hơn.'),
               tr('Từng khung của pano: số sao dùng để định vị và sai số. Khung ít sao vẫn ghép được nhờ khung bên cạnh.'),
               tr('Chọn phần đất cần giữ nét khi ghép.'),
               tr('Thông tin của chuỗi ảnh. Vạch cam là ranh giới trời và đất: vệt sao chỉ nằm phía trên vạch.'))

    # ---------- pano framing: projection, straightening, crop, size; the picture follows at once, the full one on request
    PROJ = [('auto', tr('Tự chọn'), tr('App chọn theo phần trời đã chụp.')),
            ('equirect', tr('Trải phẳng'), tr('Chân trời thẳng. Hợp với pano rộng và thấp; gần đỉnh trời bị kéo ngang.')),
            ('mercator', tr('Giữ hình dạng'), tr('Chân trời thẳng, chòm sao và Dải Ngân Hà không bị bẹt. Phần trên cao to ra.')),
            ('stereo', tr('Mắt cá mềm'), tr('Chân trời cong, trời cao tự nhiên hơn. Hợp với pano nhiều tầng.')),
            ('allsky', tr('Toàn bầu trời'), tr('Đỉnh trời ở giữa, chân trời chạy vòng quanh. Hợp khi chụp gần kín bầu trời.'))]
    SIZES = [(12.0, tr('Nhỏ, 12 MP')), (24.0, tr('Vừa, 24 MP')), (40.0, tr('Lớn, 40 MP')), (80.0, tr('Rất lớn, 80 MP'))]
    FRAMING = [('az', tr('Hướng nhìn'), -180.0, 180.0, 0, tr('Đơn vị độ. Kéo phải: nhìn sang phải'), (1, 0)),
               ('alt', tr('Độ cao tâm ảnh'), -10.0, 90.0, 0, tr('Đơn vị độ. 0: chân trời ở giữa · 90: đỉnh trời ở giữa'), (1, 0)),
               ('roll', tr('Nghiêng chân trời'), -45.0, 45.0, 1, tr('Đơn vị độ. Kéo phải: bên phải ảnh hạ xuống'), (1, 0)),
               ('pitch', tr('Cong chân trời'), -45.0, 45.0, 1, tr('Đơn vị độ. Kéo phải: giữa ảnh nhô lên, hai đầu hạ xuống'), (1, 0)),
               ('left', tr('Cắt bên trái'), 0.0, 0.8, 0, tr('Phần trăm bề ngang'), PCT), ('right', tr('Cắt bên phải'), 0.0, 0.8, 0, tr('Phần trăm bề ngang'), PCT),
               ('top', tr('Cắt phía trên'), 0.0, 0.8, 0, tr('Phần trăm chiều cao'), PCT), ('bottom', tr('Cắt phía dưới'), 0.0, 0.8, 0, tr('Phần trăm chiều cao'), PCT)]

    def _p_qc(self):
        sc, v = page(tr('Kiểm tra khung'))
        self.q_sub = label(self.QC_HELP[0], 'secondary', wrap=True)
        v.addWidget(self.q_sub)
        self.q_table = QTableWidget(0, 4)
        self.q_table.setHorizontalHeaderLabels(['Stack', 'Frame', 'FWHM', tr('Trọng số')])
        self.q_table.verticalHeader().hide()
        self.q_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        hh = self.q_table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for c in (1, 2, 3):                     # numbers take what they need, the name gets the rest
            hh.setSectionResizeMode(c, QHeaderView.ResizeMode.ResizeToContents)
        self.q_table.setMinimumHeight(220)
        v.addWidget(self.q_table)
        self.q_note = label('', 'caption', wrap=True)
        v.addWidget(self.q_note)
        self.q_bad = BadFrames()
        self.q_bad.help.setText(tr('Có ánh sáng lạ mà các ảnh chụp cạnh nó không có, nên có thể để lại vạch hay mảng sáng trong ảnh cuối. '
                                'Bấm vào một ảnh để xem, tích để bỏ. Stack lại chạy từ đầu.'))
        self.q_bad.looked.connect(self._show_bad)
        self.q_restack = QPushButton(tr('Stack lại'))
        self.q_restack.clicked.connect(self._restack)
        self.q_bad.changed.connect(self._restack_ui)
        self.q_bad.layout().addWidget(self.q_restack, 0, Qt.AlignmentFlag.AlignLeft)
        v.addWidget(self.q_bad)
        self.q_land = LandBrush(self.viewer, self.models)
        self.q_land.changed.connect(self._land_qc_changed)
        self.q_land_old = label(tr('Dự án này làm theo cách cũ: app tự đoán vùng đất, tự cân màu và kéo sáng. Bấm nút dưới để ghép lại '
                                   'theo cách mới: chỉ giữ vùng bạn tô, màu và độ sáng đúng như máy chụp.'), 'secondary', wrap=True)
        self.q_land_go = QPushButton(tr('Lưu và ghép lại'))
        self.q_land_go.clicked.connect(self._apply_land)
        for x in (self.q_land_old, self.q_land):
            x.hide()
            v.addWidget(x)
        self.q_land_go.hide()
        v.addWidget(self.q_land_go, 0, Qt.AlignmentFlag.AlignLeft)
        self._land_of = None                    # the project the brush was filled for
        self.q_pano = QWidget()
        pv = QVBoxLayout(self.q_pano)
        pv.setContentsMargins(0, 12, 0, 0)
        pv.setSpacing(12)
        pv.addWidget(label(tr('Chân trời'), 'headline'))
        self.q_roll = SliderRow('roll', tr('Nghiêng chân trời'), -10.0, 10.0, 0.0, decimals=1,
                                hint=tr('Đơn vị độ. Kéo phải: bên phải ảnh hạ xuống'))
        self.q_pitch = SliderRow('pitch', tr('Cong chân trời'), -10.0, 10.0, 0.0, decimals=1,
                                 hint=tr('Đơn vị độ. Kéo phải: giữa ảnh nhô lên, hai đầu hạ xuống'))
        pv.addWidget(self.q_roll)
        pv.addWidget(self.q_pitch)
        pv.addWidget(label(tr('Chỉ cần chỉnh khi chân trời bị nghiêng hoặc uốn cong. Ghép lại chạy từ đầu bước Ghép pano.'),
                           'caption', wrap=True))
        b = QPushButton(tr('Ghép lại'))
        b.clicked.connect(self._apply_pano)
        pv.addWidget(b, 0, Qt.AlignmentFlag.AlignLeft)
        pv.addWidget(label(tr('Dự án này ghép bằng cách cũ, chỉ có một kiểu trải ảnh. Cách mới cho chọn kiểu chiếu, khung hình, cỡ ảnh '
                           'và chỉnh riêng từng vùng. App căn lại từ ảnh RAW; ảnh đã xuất vẫn giữ.'), 'secondary', wrap=True))
        b = QPushButton(tr('Chuyển sang cách mới'))
        b.clicked.connect(self._upgrade_pano)
        pv.addWidget(b, 0, Qt.AlignmentFlag.AlignLeft)
        self.q_pano.hide()
        v.addWidget(self.q_pano)
        self.q_view = self._p_framing()
        self.q_view.hide()
        v.insertWidget(v.indexOf(self.q_table), self.q_view)
        v.addStretch()
        self.q_scroll = sc
        return sc

    def _p_framing(self):
        box = QWidget()
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 0, 0, 12)
        v.setSpacing(12)
        self.w_rows, self._pano_align = {}, (None, None)

        def rows(*keys):
            for key, lab, lo, hi, dec, hint, show in self.FRAMING:
                if key in keys:
                    w = self.w_rows[key] = SliderRow(key, lab, lo, hi, 0.0, decimals=dec, hint=hint, show=show)
                    w.valueChanged.connect(lambda key, _: self._framing_changed(key))
                    v.addWidget(w)
        v.addWidget(label(tr('Kiểu chiếu'), 'headline'))
        self.w_proj = QComboBox()
        self.w_proj.setAccessibleName(tr('Kiểu chiếu của pano'))
        for key, name, _ in self.PROJ:
            self.w_proj.addItem(name, key)
        self.w_proj.activated.connect(lambda _: self._framing_changed())
        v.addWidget(self.w_proj)
        self.w_hint = label('', 'caption', wrap=True)
        v.addWidget(self.w_hint)
        rows('az', 'alt', 'roll', 'pitch')
        v.addWidget(label(tr('Khung hình'), 'headline'))
        b, self.w_frame = seg([tr('Không viền đen'), tr('Giữ hết ảnh')])
        self.w_frame.idClicked.connect(lambda _: self._framing_changed())
        v.addWidget(b)
        rows('left', 'right', 'top', 'bottom')
        v.addWidget(label(tr('Ảnh xuất'), 'headline'))
        self.w_size = QComboBox()
        self.w_size.setAccessibleName(tr('Cỡ ảnh pano'))
        for mp, name in self.SIZES:
            self.w_size.addItem(name, mp)
        self.w_size.activated.connect(lambda _: self._framing_changed())
        v.addWidget(self.w_size)
        self.w_flat = QCheckBox(tr('San nền trời'))
        self.w_flat.setToolTip(tr('Bớt loang màu và chênh sáng giữa các vùng trời. Tắt để giữ đúng ánh trời máy ghi được. '
                               'Ảnh xem nhanh ở trang này không thể hiện tuỳ chọn này.'))
        self.w_flat.clicked.connect(lambda _: self._framing_changed())
        v.addWidget(self.w_flat)
        self._framing_timer = QTimer(self)
        self._framing_timer.setSingleShot(True)
        self._framing_timer.setInterval(15)
        self._framing_timer.timeout.connect(self._draw_framing)
        return box

    def _release_pano_align(self):
        if hasattr(self, '_framing_timer'):
            self._framing_timer.stop()
        _, a = getattr(self, '_pano_align', (None, None))
        if a is not None and getattr(a, 'z', None) is not None:
            try:
                a.z.close()
            except Exception:  # noqa: BLE001
                pass
        self._pano_align = (None, None)

    def _set_framing(self, p):
        from ... import panoview
        d = {**panoview.DEFAULTS, **p}
        self.w_proj.setCurrentIndex(max(0, self.w_proj.findData(d['proj'])))
        self._alt_auto = d['alt'] is None               # follows the picture until the slider is moved
        for k, w in self.w_rows.items():
            w.set_value(d[k] or 0.0)
        self.w_frame.button(int(d['frame'] == 'all')).setChecked(True)
        i = min(range(len(self.SIZES)), key=lambda j: abs(self.SIZES[j][0] - d['mp']))
        self.w_size.setCurrentIndex(i)
        self.w_flat.setChecked(bool(d.get('flatten', True)))
        self.w_flat.setVisible(not self._pano_kept().get('as_shot'))         # a new project keeps the sky as it was shot

    def _framing(self):
        """what the controls say, as parameters of 'pano_view': only what differs from the defaults"""
        from ... import panoview
        p = {k: round(w.value(), 4) for k, w in self.w_rows.items()}
        if self._alt_auto or not self._uses_alt():
            p.pop('alt')
        p.update(proj=self.w_proj.currentData(), frame='all' if self.w_frame.checkedId() else 'fill', mp=self.w_size.currentData())
        kept = self._pano_kept()
        out = {**{k: x for k, x in p.items() if x != panoview.DEFAULTS[k]}, **kept}
        return out if self.w_flat.isChecked() or kept.get('as_shot') else {**out, 'flatten': False}

    def _pano_kept(self):
        """the parameters of 'pano_view' that have no control of their own"""
        if not self.proj or not any(s['stage'] == 'pano_view' for s in self.proj.data['pipeline']):
            return {}
        had = self.proj.data['pipeline'][self.proj.index_of('pano_view')].get('params', {})
        return {k: had[k] for k in ('even', 'whole', 'as_shot') if k in had}

    def _uses_alt(self):
        from ... import panoview
        a, p = self._pano_align[1], self.w_proj.currentData()
        return (panoview.choose(a.scene) if p == 'auto' and a else p) == 'stereo'

    def _framing_changed(self, key=None):
        if key == 'alt':
            self._alt_auto = False
        if not self._framing_timer.isActive():           # left to run out, so the picture follows the drag
            self._framing_timer.start()

    def _draw_framing(self):
        from ... import panoview
        a = self._pano_align[1]
        if a is None or self.rail.current != 2:
            return
        self.w_hint.setText(next(h for k, _, h in self.PROJ if k == self.w_proj.currentData()))
        self.w_rows['alt'].setVisible(self._uses_alt())
        try:
            view, q = panoview.plan(a.cg, a.covered, a.scene, self._framing(), a.native)
        except (RuntimeError, ValueError):
            self.w_info.setText(tr('Không còn phần ảnh nào trong khung này. Giảm bớt mức nghiêng hoặc mức cắt.'))
            self.w_apply.setEnabled(False)
            return self._show_next()
        if self._alt_auto and self._uses_alt():
            self.w_rows['alt'].set_value(math.degrees(view.alt))
        pic = a.picture
        if self._framing().get('even'):
            if not hasattr(a, 'even'):
                from ...stages_pano import even_picture
                try:
                    a.even = even_picture(a)
                except Exception:                           # only a preview: an uneven one is better than no page
                    a.even = a.picture
            pic = a.even
        rgb = panoview.quick(a.cg, pic, view)
        name = next(n for k, n, _ in self.PROJ if k == q['proj'])
        new = self._framing() != self.proj.data['pipeline'][self.proj.index_of('pano_view')].get('params', {})
        self.w_info.setText(tr('Ảnh xuất {p0}×{p1}, {p2:.0f} MP. ').format(p0=view.W, p1=view.H, p2=view.W * view.H / 1e6)
                            + (tr('Khung này chưa được dựng.') if new else tr('Đây là khung đang dùng.')))
        self.w_apply.setEnabled(self.proc is None and new)
        self._show_next()
        import numpy as np
        self._show(to_qimage(rgb.astype(np.float32) / 255), tr('{name}, xem nhanh · nét đứt cam: đường chân trời ngang').format(name=name))

    def _apply_framing(self):
        if not self.proj or self.proc:
            return
        self.proj.data['pipeline'][self.proj.index_of('pano_view')]['params'] = self._framing()
        self.proj.save()
        self.rail.select(3)
        self.start_run()

    def _upgrade_pano(self):
        """an older pano project gets the steps of a new one. Its steps are kept under 'old_pipeline', its pictures by a new name"""
        if not self.proj or self.proc:
            return
        old = self.proj.data['pipeline']
        p = old[self.proj.index_of('pano')].get('params', {})
        if not all(Path(f).exists() for f in p.get('lights', [])):
            return self.q_note.setText(tr('Không tìm thấy ảnh RAW gốc của dự án này. Nối lại ổ đĩa hoặc trả thư mục ảnh về chỗ cũ rồi thử lại.'))
        pl = presets.template('pano', lights=p['lights'], pixelsize=p.get('pixelsize'), focal=p.get('focal'))
        name = next((s.get('params', {}).get('name', 'final') for s in old if s['stage'] == 'export'), 'final')
        n = 2
        while list((self.proj.root / 'output').glob(f'{name}_v{n}*')):
            n += 1
        pl[-1]['params'] = {'name': f'{name}_v{n}'}
        self._stop_preview()
        self.ui_vals = {}
        self.proj.data.update(old_pipeline=old, pipeline=pl)
        self.proj.save()
        self.open_project(self.proj.root)
        self.rail.select(3)
        self.start_run()

    def _apply_pano(self):
        if not self.proj or self.proc:
            return
        p = self.proj.data['pipeline'][self.proj.index_of('pano')].setdefault('params', {})
        for k, w in (('roll', self.q_roll), ('pitch', self.q_pitch)):
            x = round(w.box.value(), 2)
            if x:
                p[k] = x
            else:
                p.pop(k, None)              # 0 = no key, so the earlier cache key comes back
        self.proj.save()
        self.rail.select(3)
        self.start_run()

    def _fill_qc_pano(self):
        self.q_table.setHorizontalHeaderLabels([tr('Khung'), tr('Lượt'), tr('Sao'), tr('Sai số')])
        new = self._has('pano_align')
        first = 'pano_align' if new else 'pano'
        p = self.proj.data['pipeline'][self.proj.index_of(first)].get('params', {})
        self.q_roll.set_value(p.get('roll', 0))
        self.q_pitch.set_value(p.get('pitch', 0))
        art = self._art(first) or {}
        rows = art.get('pano_info') or []
        for j, f in enumerate(rows):
            self.q_table.insertRow(j)
            name = f"{Path(f['name']).stem}\n{f['exp']:g}s · {tr('chỉ mặt đất') if f['layer'] == 'đất' else tr('trời và đất')}"
            self.q_table.setRowHeight(j, 44)
            err = f.get('resid_arcsec')
            for c, x in enumerate((name, f['sweep'], f.get('stars', tr('không rõ')), f'{err / 60:.1f}′' if err else '—')):
                self.q_table.setItem(j, c, QTableWidgetItem(str(x)))
        if not rows:
            self.q_view.setEnabled(False)
            self.w_foot.setEnabled(False)
            self.w_apply.setEnabled(False)
            self.q_note.setText(tr('Chưa ghép pano. Bấm "Chạy tất cả" trước.'))
            return self._show(None, tr('Chưa có ảnh pano'))
        if new:
            from ...stages_pano import open_align
            lost = [f['name'] for f in rows if not f.get('stars')]
            self.q_note.setText(tr('Sai số tính bằng phút cung, càng nhỏ càng khớp.')
                                + (tr(' Không định vị được nên bỏ: {p0}.').format(p0=", ".join(lost)) if lost else ''))
            f = Path(art.get('pano', ''))
            if not f.is_file():
                self.q_view.setEnabled(False)
                self.w_foot.setEnabled(False)
                self.w_apply.setEnabled(False)
                return self._show(None, tr('Tệp trung gian không còn. Bấm "Chạy tất cả" để tạo lại.'))
            key = (str(f), f.stat().st_mtime)
            if self._pano_align[0] != key:
                self._release_pano_align()
                self._pano_align = (key, open_align(f.parent))
            self.q_view.setEnabled(True)
            self.w_foot.setEnabled(True)
            self._set_framing(self.proj.data['pipeline'][self.proj.index_of('pano_view')].get('params', {}))
            return self._draw_framing()
        self.q_note.setText(tr('Sai số tính bằng phút cung, càng nhỏ càng khớp. Vạch cam trên ảnh giữa là ranh giới app '
                            'dùng để tách trời và đất.'))
        self._show_line('pano', art, tr('Pano đã ghép, chưa chỉnh màu'))

    def _fill_qc_trails(self):
        self.q_table.hide()
        art = self._art('star_trails') or {}
        t = art.get('trails_info')
        if not t:
            self.q_note.setText(tr('Chưa ghép vệt sao. Bấm "Chạy tất cả" trước.'))
            return self._show(None, tr('Chưa có ảnh vệt sao'))
        out = [tr('{n} ảnh trong {m:.0f} phút: vệt dài khoảng {d:.0f}°.').format(n=t['frames'], m=t['minutes'], d=t['degrees']),
               tr('Máy nghỉ khoảng {s:.1f} giây giữa hai ảnh.').format(s=t['pause'])]
        if t['pause'] > .6 * t['exposure']:
            out.append(tr('Nghỉ lâu như vậy vệt có thể bị đứt: lần sau tắt khử nhiễu phơi sáng lâu trong máy.'))
        if t['holes']:
            out.append(tr('Có {n} chỗ máy ngừng chụp lâu hơn, vệt hở ở đó.').format(n=t['holes']))
        if t['removed']:
            out.append(tr('Đã xoá {n} vệt vệ tinh, máy bay.').format(n=len(t['removed'])))
        self.q_note.setText('\n'.join(out))
        self._show_line('star_trails', art, tr('Vệt sao đã ghép, chưa chỉnh màu'))

    # ---------- the land to keep: painted by the user, never looked for
    def _land_params(self):
        return self.proj.data['pipeline'][self.proj.index_of('mw_split')].setdefault('params', {})

    def _land_picture(self):
        """what the brush paints on: the whole frame, uncut, as shot"""
        if self._has('stack_camera'):
            f = next(iter(self.proj.data['pipeline'][self.proj.index_of('stack_camera')].get('params', {}).get('lights') or []), None)
            return first_look(f) if f and Path(f).exists() else None
        d = self._stage_dir('load')
        return load_qimage(d / 'preview.jpg') if d else None

    def _fill_land(self):
        """the tick box as the project has it; what the user has painted since stays until it is applied"""
        name = self._land_params().get('ground')
        if self._land_of != (str(self.proj.root), name):
            import cv2
            import numpy as np
            f = self.proj.root / name if name else None
            mask = cv2.imdecode(np.fromfile(str(f), np.uint8), cv2.IMREAD_GRAYSCALE) if f and f.exists() else None
            self.q_land.single = not self._has('stack_camera')
            self.q_land.reset(self._land_picture(), mask, bool(name))
            self._land_of = (str(self.proj.root), name)
        elif self.q_land.picture is None:
            self.q_land.picture = self._land_picture()
        self._land_go_ui()

    def _land_go_ui(self):
        self.q_land_go.setEnabled(self.proc is None and self.q_land.ready() and self.q_land.name() != self._land_params().get('ground'))

    def _land_qc_changed(self):
        self._land_go_ui()
        if not self.q_land.on_screen():
            self._fill_qc_mw()

    def _land_missing(self):
        """the box is ticked and nothing is painted yet: the project must not run"""
        return self._has('mw_split') and self._land_of is not None and self._land_of[0] == str(self.proj.root) and not self.q_land.ready()

    def _apply_land(self):
        if not self.proj or self.proc or not self.q_land.ready():
            return
        presets.keep_land(self.proj.data['pipeline'], self.q_land.save(self.proj.root))
        self.proj.save()
        self._land_of = (str(self.proj.root), self._land_params()['ground'])
        self.rail.select(3)
        self.start_run()

    def _fill_qc_mw(self):
        self.q_table.hide()
        self._fill_land()
        if self.q_land.on_screen() or self.q_land.enter():
            self.q_note.setText('')
            return self._caption(tr('Tô vùng đất cần giữ'))
        art = self._art('mw_split') or {}
        if not art.get('sky_mask'):
            self.q_note.setText(tr('Chưa tách trời và đất. Bấm "Chạy tất cả" trước.'))
            first = self._stage_dir('load') or self._stage_dir('combine')       # one opened picture, or a camera stack
            img = load_qimage(first / 'preview.jpg') if first else None
            return self._show(img, tr('Ảnh chưa chỉnh (kéo sáng tự động)') if img else tr('Chưa có ảnh: bấm "Chạy tất cả"'))
        self.q_note.setText(tr('App đã định vị được sao nên biết Dải Ngân Hà nằm ở đâu.') if art.get('meta', {}).get('solved') else
                            tr('App không định vị được sao nên tìm Dải Ngân Hà theo độ sáng. Ảnh vẫn chỉnh được bình thường.'))
        if self._land_params().get('ground') == '':
            img = load_qimage(self._stage_dir('mw_split') / 'preview.jpg')
            return self._show(img, tr('Ảnh đã ghép, chưa chỉnh gì') if img else tr('Không có ảnh xem nhanh'))
        self._show_line('mw_split', art, tr('Ảnh đã mở, chưa chỉnh màu'))

    def _show_line(self, stage, art, caption):
        f = self._stage_dir(stage) / 'preview.jpg'
        if f.exists() and Path(art['sky_mask']).exists():
            import cv2
            import numpy as np
            rgb = cv2.imdecode(np.fromfile(str(f), np.uint8), cv2.IMREAD_COLOR)[..., ::-1].astype(np.float32) / 255
            rgb = nightscape.draw_line(rgb, nightscape.load_mask(art['sky_mask']))
            return self._show(to_qimage(rgb), caption, rgb=rgb)
        self._show(None, tr('Không có ảnh xem nhanh'))

    def _fill_bad(self):
        """the frames the stack step found suspicious, and those left out already (ticked)"""
        self.q_bad.hide()
        bad, skip = self._bad_frames()
        if bad:
            self.q_bad.fill(sorted(bad, key=lambda b: b['file']), skip)
            self._skip_now = set(skip)
            self._restack_ui()
            self.q_bad.show()

    def _bad_frames(self):
        """-> the frames to list, and which of them are left out already"""
        if not self._has('stack_camera'):
            return [], []
        p = self.proj.data['pipeline'][self.proj.index_of('stack_camera')].get('params', {})
        skip = list(p.get('skip') or [])
        bad = [b for b in (self._art('stack_camera') or {}).get('suspect') or [] if b['file'] not in skip]
        return bad + [{'file': f, 'why': 'skip'} for f in skip], skip

    def _restack_ui(self):
        """nothing to do until the ticks differ from what was stacked"""
        self.q_restack.setEnabled(self.proc is None and set(self.q_bad.ticked()) != self._skip_now)

    def _restack(self):
        if not self.proj or self.proc:
            return
        p = self.proj.data['pipeline'][self.proj.index_of('stack_camera')].setdefault('params', {})
        p['skip'] = self.q_bad.ticked()
        if not p['skip']:
            p.pop('skip')
        self.proj.save()
        self.rail.select(3)
        self.start_run()

    def _fill_qc(self):
        self._fill_bad()
        self.q_table.setRowCount(0)
        pano = self._is_pano()
        mw = self._has('mw_split')
        self.q_sub.setText(tr('Chọn cách trải pano lên ảnh. Ảnh giữa đổi theo ngay; các tấm không phải căn lại.') if self._has('pano_align')
                           else self.QC_HELP[3 if self._has('star_trails') else 2 if mw else int(pano)])
        self.q_pano.setVisible(self._has('pano'))
        self.q_land.setVisible(mw)
        self.q_land_go.setVisible(mw)
        self.q_land_old.setVisible(mw and 'ground' not in self._land_params())
        if not mw:
            self.q_land.leave()
        self.q_view.setVisible(self._has('pano_align'))
        if self._has('star_trails'):
            return self._fill_qc_trails()
        if mw:
            return self._fill_qc_mw()
        if pano:
            self.q_table.show()
            return self._fill_qc_pano()
        self.q_table.setHorizontalHeaderLabels(['Stack', 'Frame', 'FWHM', tr('Trọng số')])
        art = self._art('combine') or self._art('stack_dwarf') or {}
        info = art.get('combine_info') or art.get('stacks_info') or []
        for j, s in enumerate(info):
            r = self.q_table.rowCount()
            self.q_table.insertRow(r)
            name = s.get('name') or Path(s.get('file', f'stack {j + 1}')).stem.replace('stk_', '')
            if s.get('camera'):
                name = f"{name}{tr(' (mốc)') if s.get('reference') else ''}\n{s['camera']}"
                self.q_table.setRowHeight(r, 44)
            self.q_table.setItem(r, 0, QTableWidgetItem(str(name)))
            self.q_table.setItem(r, 1, QTableWidgetItem(str(s.get('frames', ''))))
            # stacks from different cameras: star size in arcsec, the only unit they share
            fw = f"{s['fwhm_arcsec']:.1f}″" if isinstance(s.get('fwhm_arcsec'), (int, float)) else None
            for col, k in ((2, 'fwhm'), (3, 'weight')):
                x = s.get(k)
                txt = fw if (k == 'fwhm' and fw) else (f'{x:.2f}' if isinstance(x, (int, float)) else '—')
                self.q_table.setItem(r, col, QTableWidgetItem(txt))
        d = self._stage_dir('combine')
        cov = load_qimage(d / 'coverage.png') if d else None
        offs = [s['offset_px'] for s in info if isinstance(s.get('offset_px'), (int, float))]
        single = 'combine' not in [s['stage'] for s in self.proj.data['pipeline']]
        self.q_table.setVisible(not single)
        if single:
            self.q_note.setText(tr('Dự án này mở từ một ảnh đã stack sẵn nên không có stack nào để kiểm tra. Ảnh giữa là ảnh đã mở.'))
            img = load_qimage(self._stage_dir('load') / 'preview.jpg')
            return self._show(img, tr('Ảnh đã mở (kéo sáng tự động, chưa xử lý)') if img else tr('Chưa mở ảnh'))
        if self.q_table.rowCount() == 0:
            self.q_note.setText(tr('Chưa có stack nào. Bấm "Chạy tất cả" để stack trước.'))
        elif offs:
            self.q_note.setText(tr('Ghép theo toạ độ sao (plate solve): sau khi khớp, sao của các stack lệch nhau '
                                '{p0:.2f} px (trung vị). Trọng số tính theo nhiễu và độ nét đo bằng giây cung, '
                                'nên so được giữa các máy. Ảnh giữa: độ phủ sau khi ghép.').format(p0=max(offs)))
            mo = art.get('mosaic') or {}
            if mo:
                out = mo['of'] - mo.get('used', 1)
                self.q_note.setText(tr("Mosaic {p0} ô, giữ {p1:.0f} % vùng trời đã chụp sau khi cắt viền trống. "
                                    'Sao của các ô lệch nhau nhiều nhất {p2:.2f} px. Ảnh giữa: độ phủ sau khi ghép.').format(p0=mo['fields'], p1=100 * mo.get('kept', 1), p2=max(offs))
                                    + (tr(' {out} stack không ghép vào được, xem lý do ở nhật ký trang Chạy.').format(out=out) if out else ''))
        else:
            self.q_note.setText(tr('Ảnh giữa: độ phủ sau khi ghép (càng sáng càng nhiều khung chồng lên). Viền được cắt ở '
                                'vùng phủ dưới 45%.') if cov else '')
        self._show(cov, tr('Độ phủ của ảnh ghép') if cov else tr('Chưa có ảnh độ phủ'))
