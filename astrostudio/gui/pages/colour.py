"""Colour & background page: gradient removal, flatten background and camera colour calibration."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QCheckBox, QComboBox, QGridLayout, QPushButton, QSpinBox

from ... import presets
from ..common import label, load_qimage, page
from ..i18n import tr


class ColourPageMixin:
    def _p_color(self):
        sc, v = page(tr('Màu & nền'), tr('Ảnh giữa là phần nền sáng (ô nhiễm ánh sáng, gradient) đã được gỡ. Nếu thấy '
                     'hình tinh vân hay thiên hà trong đó thì là đã gỡ quá tay: tăng độ mượt, giảm bậc hoặc đổi cách gỡ.'))
        g = QGridLayout()
        g.setHorizontalSpacing(8)
        g.setVerticalSpacing(8)
        g.addWidget(label(tr('Cách gỡ nền:')), 0, 0)
        self.c_method = QComboBox()
        self.c_method.addItem(tr('Giữ bụi'), 'dust')
        self.c_method.addItem(tr('Đa thức'), 'subsky')
        self.c_method.addItem(tr('Tự động (Astro Studio)'), 'astro')
        g.addWidget(self.c_method, 0, 1)
        self.c_degree_lbl = label(tr('Bậc đa thức:'))
        g.addWidget(self.c_degree_lbl, 1, 0)
        self.c_degree = QSpinBox()
        self.c_degree.setRange(1, 4)
        self.c_degree.setValue(1)
        g.addWidget(self.c_degree, 1, 1)
        self.c_smooth_lbl = label(tr('Độ mượt:'))
        g.addWidget(self.c_smooth_lbl, 2, 0)
        self.c_smooth = QSpinBox()
        self.c_smooth.setRange(0, 100)
        self.c_smooth.setSingleStep(10)
        self.c_smooth.setSuffix(' %')
        self.c_smooth.setValue(50)
        g.addWidget(self.c_smooth, 2, 1)
        v.addLayout(g)
        self.c_method_help = label('', 'secondary', wrap=True)
        v.addWidget(self.c_method_help)
        self.c_method.currentIndexChanged.connect(self._bge_method_changed)
        self.c_flat = QCheckBox(tr('San nền (ảnh chụp không có flat)'))
        self.c_flat.setToolTip(tr('App tự bật khi ảnh máy ảnh không có flat'))
        v.addWidget(self.c_flat)
        self.c_flat_help = label(tr('Khử tối góc còn sót. Nên tắt nếu tinh vân phủ gần kín khung, vì phần mờ có thể bị trừ theo.'), 'secondary', wrap=True)
        v.addWidget(self.c_flat_help)
        self._bge_method_changed()
        b = QPushButton(tr('Gỡ nền lại và chạy tiếp'))
        b.clicked.connect(self._apply_bge)
        v.addWidget(b, 0, Qt.AlignmentFlag.AlignLeft)
        v.addWidget(label(tr('Định vị & cân màu'), 'headline'))
        self.c_info = label('', 'secondary', wrap=True)
        v.addWidget(self.c_info)
        self.c_true = QCheckBox(tr('Màu thật của máy ảnh'))
        self.c_true.setToolTip(tr('Tách phần màu bị lẫn trong cảm biến, nên tinh vân và sao rực đúng màu'))
        v.addWidget(self.c_true)
        v.addWidget(label(tr('Tắt nếu ảnh đã được phần mềm khác chuyển màu. Bật cho dự án cũ sẽ đổi màu ảnh; các ảnh đã xuất vẫn giữ.'), 'secondary', wrap=True))
        self.b_true = QPushButton(tr('Cân màu lại và chạy tiếp'))
        self.b_true.clicked.connect(self._apply_colour)
        v.addWidget(self.b_true, 0, Qt.AlignmentFlag.AlignLeft)
        v.addStretch()
        return sc

    def _fill_color(self):
        names = [s['stage'] for s in self.proj.data['pipeline']]
        self.stack.widget(4).setEnabled('bge' in names)
        self.stack.widget(4).widget().setVisible(not self._land())       # nothing here applies to a landscape
        kept = tr('Màu giữ đúng như máy chụp hoặc như file gốc. Muốn đổi màu thì chỉnh ở trang Hoàn thiện.')

        def given(stage):
            return self.proj.data['pipeline'][self.proj.index_of(stage)].get('params', {}) if self._has(stage) else {}
        if self._has('mw_split'):
            self.c_info.setText('')
            return self._show(load_qimage(self._stage_dir('mw_split') / 'preview.jpg'),
                              kept if 'ground' in given('mw_split') and not given('mw_split').get('balance') else
                              tr('Ảnh này đã cân màu theo sao lúc tách trời và đất; màu chỉnh ở trang Hoàn thiện.'))
        if self._has('star_trails'):
            self.c_info.setText('')
            return self._show(None, kept if given('star_trails').get('as_shot') else
                              tr('Dự án vệt sao đã cân màu theo sao lúc ghép; màu chỉnh ở trang Hoàn thiện.'))
        if self._is_pano():
            self.c_info.setText('')
            return self._show(None, kept if given('pano_view').get('as_shot') else
                              tr('Dự án pano cân màu theo sao lúc ghép; quầng sáng chỉnh ở trang Hoàn thiện.'))
        dust = presets.keeps_dust(self.proj.data['pipeline'])
        self.c_flat.setChecked('flatten_bg' in names and not dust)
        self.c_flat.setEnabled('starnet' in names and 'finish' in names)
        self.c_true.setEnabled('spcc' in names)
        self.b_true.setEnabled('spcc' in names)
        self.c_true.setChecked('spcc' in names and bool(self.proj.data['pipeline'][names.index('spcc')].get('params', {}).get('colour')))
        d = self._stage_dir('flatten_bg' if dust else 'bge')
        img = load_qimage(d / 'removed_model.png') if d else None
        self._show(img, tr('Phần nền đã gỡ: màu càng vàng là nền càng sáng (đã phóng đại)') if img else tr('Chưa chạy bước gỡ nền'),
                   hist=False)                  # false colours: their histogram says nothing about the picture
        try:
            p = self.proj.data['pipeline'][self.proj.index_of('bge')].get('params', {})
            m = p.get('method', 'subsky')
            m = 'astro' if m == 'graxpert' else m   # older projects: the step now does this for them
            self.c_method.setCurrentIndex(max(0, self.c_method.findData(m)))
            self.c_degree.setValue(int(p.get('degree', 1)) if m == 'subsky' else 1)
            self.c_smooth.setValue(int(round(float(p.get('smoothing', 0.5)) * 100)) if m == 'astro' else 50)
            self._bge_method_changed()
        except KeyError:
            pass
        art = self._art('spcc') or self._art('solve') or {}
        meta = art.get('meta') or {}
        bits = []
        if meta.get('ra') is not None and meta.get('solved') is not False:
            bits.append(tr("Tâm ảnh RA {p0:.3f}°, Dec {p1:.3f}°").format(p0=meta['ra'], p1=meta['dec']))
        if meta.get('sensor'):
            bits.append(tr("Cảm biến {p0}, bộ lọc {p1}").format(p0=meta['sensor'], p1=meta.get('spcc_filter') or meta.get('filter') or '—'))
        st = {sid[3:]: s for sid, s, *_ in self.proj.status()}
        lost = meta.get('solved') is False
        bits.append(tr('Định vị sao: ') + {'done': tr('! không định vị được, đã bỏ qua') if lost else tr('✓ thành công'), 'FAILED': tr('✕ lỗi')}.get(st.get('solve'), tr('○ chưa chạy')))
        how = meta.get('color_method', 'stars' if lost else 'spcc' if meta.get('sensor') else 'pcc')
        bits.append({'pcc': tr('Cân màu theo màu sao (PCC): '), 'stars': tr('Cân màu theo sao trong ảnh: '),
                     'sky': tr('Cân màu theo nền trời: '), 'none': tr('Ảnh đơn sắc, không cân màu: ')}.get(
                         how, tr('Cân màu theo phổ sao (SPCC): ')) + {'done': tr('✓ đã áp dụng'), 'FAILED': tr('✕ lỗi')}.get(st.get('spcc'), tr('○ chưa chạy')))
        self.c_info.setText('\n'.join(bits))

    def _bge_method_changed(self, _=None):
        m = self.c_method.currentData()
        for w in (self.c_degree_lbl, self.c_degree):
            w.setVisible(m == 'subsky')
        for w in (self.c_smooth_lbl, self.c_smooth):
            w.setVisible(m == 'astro')
        for w in (self.c_flat, self.c_flat_help):
            w.setVisible(m != 'dust')
        self.c_method_help.setText({
            'dust': tr('Chỉ gỡ độ dốc của nền trời và độ tối góc của ống kính, đo sau khi đã tách sao. Bụi mờ và tinh vân rộng '
                    'được giữ lại. Nền loang phức tạp thì dùng cách khác.'),
            'astro': tr('Tự tìm vùng tinh vân, thiên hà rồi gỡ ánh sáng đô thị và tối góc quanh nó, kể cả nền cong. '
                     'Chạy vài giây, không cần công cụ ngoài. Tinh vân phủ gần kín khung: tăng độ mượt.'),
            'subsky': tr('Một mặt phẳng hoặc đa thức bậc thấp: an toàn khi vật thể phủ gần kín khung, '
                      'nhưng không gỡ được tối góc hay nền cong.'),
        }.get(m, ''))

    def _apply_bge(self):
        if not self.proj or self.proc:
            return
        i = self.proj.index_of('bge')
        p = self.proj.data['pipeline'][i].setdefault('params', {})
        old = p.get('method', 'subsky')
        p['method'] = self.c_method.currentData() or 'subsky'
        if 'dust' in (old, p['method']):
            if old != p['method']:
                presets.set_ground(self.proj.data['pipeline'], p['method'])
            p = self.proj.data['pipeline'][i]['params']
        if p['method'] == 'subsky':
            p['degree'] = self.c_degree.value()
        elif p['method'] == 'astro':
            # 'degree' and 'smoothing' mean other things to the other method (and to GraXpert, once): never carry them over
            if old != 'astro':
                p.pop('degree', None)
            s = self.c_smooth.value() / 100
            if s == 0.5:
                p.pop('smoothing', None)        # default: no key, so the cache key does not change
            else:
                p['smoothing'] = s
        presets.set_flatten(self.proj.data['pipeline'], self.c_flat.isChecked())
        self.proj.save()
        self.start_run()

    def _apply_colour(self):
        if not self.proj or self.proc:
            return
        pl = self.proj.data['pipeline']
        p = pl[self.proj.index_of('spcc')].setdefault('params', {})
        if not self.c_true.isChecked():
            p.pop('colour', None)
        elif not p.get('colour'):
            lights = pl[0].get('params', {}).get('lights') if pl[0]['stage'] == 'stack_camera' else None
            p['colour'] = str(lights[0]) if lights else True
        self.proj.save()
        self.start_run()
