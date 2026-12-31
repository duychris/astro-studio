"""Colour & background page: gradient removal, flatten background and camera colour calibration."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QCheckBox, QComboBox, QGridLayout, QPushButton, QSpinBox

from ... import presets
from ..common import label, load_qimage, page
from ..i18n import tr


class ColourPageMixin:
    def _p_color(self):
        sc, v = page(tr('Màu & nền'), tr('Ảnh giữa là phần nền đã gỡ. Nếu thấy hình tinh vân hay thiên hà trong đó thì đã gỡ quá tay, nên tăng độ mượt hoặc giảm bậc.'))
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
        self.c_flat.setToolTip(tr('Tự bật khi không có flat'))
        v.addWidget(self.c_flat)
        self.c_flat_help = label(tr('Khử tối góc còn sót. Nên tắt khi tinh vân phủ gần kín khung.'), 'secondary', wrap=True)
        v.addWidget(self.c_flat_help)
        self._bge_method_changed()
        b = QPushButton(tr('Gỡ nền lại và chạy tiếp'))
        b.clicked.connect(self._apply_bge)
        v.addWidget(b, 0, Qt.AlignmentFlag.AlignLeft)
        v.addWidget(label(tr('Định vị & cân màu'), 'headline'))
        self.c_info = label('', 'secondary', wrap=True)
        v.addWidget(self.c_info)
        self.c_true = QCheckBox(tr('Màu thật của máy ảnh'))
        self.c_true.setToolTip(tr('Tách màu bị lẫn trong cảm biến, tinh vân và sao đúng màu hơn'))
        v.addWidget(self.c_true)
        v.addWidget(label(tr('Tắt nếu phần mềm khác đã chuyển màu ảnh. Bật cho dự án cũ thì màu ảnh sẽ đổi.'), 'secondary', wrap=True))
        self.b_true = QPushButton(tr('Cân màu lại và chạy tiếp'))
        self.b_true.clicked.connect(self._apply_colour)
        v.addWidget(self.b_true, 0, Qt.AlignmentFlag.AlignLeft)
        v.addStretch()
        return sc

    def _fill_color(self):
        names = [s['stage'] for s in self.proj.data['pipeline']]
        self.stack.widget(4).setEnabled('bge' in names)
        self.stack.widget(4).widget().setVisible(not self._land())       # nothing here applies to a landscape
        kept = tr('Màu giữ như ảnh gốc, chỉnh ở Hoàn thiện.')

        def given(stage):
            return self.proj.data['pipeline'][self.proj.index_of(stage)].get('params', {}) if self._has(stage) else {}
        if self._has('mw_split'):
            self.c_info.setText('')
            return self._show(load_qimage(self._stage_dir('mw_split') / 'preview.jpg'),
                              kept if 'ground' in given('mw_split') and not given('mw_split').get('balance') else
                              tr('Đã cân màu lúc tách trời và đất, chỉnh tiếp ở Hoàn thiện.'))
        if self._has('star_trails'):
            self.c_info.setText('')
            return self._show(None, kept if given('star_trails').get('as_shot') else
                              tr('Đã cân màu lúc ghép, chỉnh tiếp ở Hoàn thiện.'))
        if self._is_pano():
            self.c_info.setText('')
            return self._show(None, kept if given('pano_view').get('as_shot') else
                              tr('Đã cân màu lúc ghép, chỉnh tiếp ở Hoàn thiện.'))
        dust = presets.keeps_dust(self.proj.data['pipeline'])
        # 'dust' has no flattening of its own and hides the box: whoever goes back to another way without flats gets it again
        first = self.proj.data['pipeline'][0]
        bare = first['stage'] == 'stack_camera' and not first.get('params', {}).get('flats')
        self.c_flat.setChecked(bare if dust else 'flatten_bg' in names)
        self.c_flat.setEnabled('starnet' in names and 'finish' in names)
        self.c_true.setEnabled('spcc' in names)
        self.b_true.setEnabled('spcc' in names)
        self.c_true.setChecked('spcc' in names and bool(self.proj.data['pipeline'][names.index('spcc')].get('params', {}).get('colour')))
        d = self._stage_dir('flatten_bg' if dust else 'bge')
        img = load_qimage(d / 'removed_model.png') if d else None
        self._show(img, tr('Phần nền đã gỡ, phóng đại lên. Càng vàng là nền càng sáng') if img else tr('Chưa chạy bước gỡ nền'),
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
            'dust': tr('Chỉ gỡ dốc sáng và tối góc, giữ bụi mờ và tinh vân rộng. Nền loang phức tạp thì dùng cách khác.'),
            'astro': tr('Chừa tinh vân, thiên hà ra rồi gỡ ánh đèn và tối góc. Tinh vân phủ gần kín khung thì tăng độ mượt.'),
            'subsky': tr('An toàn khi vật phủ gần kín khung, nhưng không gỡ được tối góc hay nền cong.'),
        }.get(m, ''))

    def _apply_bge(self):
        if not self.proj or self.proc:
            return
        i = self.proj.index_of('bge')
        p = self.proj.data['pipeline'][i].setdefault('params', {})
        old = p.get('method', 'subsky')
        new = self.c_method.currentData() or 'subsky'
        if 'dust' in (old, new) and old != new:
            presets.set_ground(self.proj.data['pipeline'], new)      # while the project still says how it was
        p['method'] = new
        if p['method'] == 'subsky':
            p['degree'] = self.c_degree.value()
            p.pop('glow', None)
        elif p['method'] == 'astro':
            # 'degree' and 'smoothing' mean other things to the other method (and to GraXpert, once): never carry them over
            if old != 'astro':
                p.pop('degree', None)
                p['glow'] = True                # see background._corner_glow; a project that was on this way already keeps its picture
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
