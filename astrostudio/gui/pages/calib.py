"""Darks and flats on the import page: which ones will be used, adding some from elsewhere, leaving some out. The list of groups under
'Chi tiết' says the same with more words; both work on the groups of the scan."""
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QFileDialog, QGridLayout, QHBoxLayout, QMenu, QPushButton, QTableWidgetItem, QWidget

from ... import camera, scan
from ..common import Worker, engine_text, label
from ..i18n import tr

KINDS = 'dark', 'flat', 'darkflat', 'bias'
EXTS = camera.RAW_EXT + camera.FITS_EXT


class CalibMixin:
    def _part_calib(self):
        from .importform import _bold, _column
        self.i_calib = QWidget()
        v = _column(self.i_calib, 6)
        v.addWidget(_bold(tr('Dark và flat')))
        self.i_cal_rows = QWidget()
        self.i_cal_grid = QGridLayout(self.i_cal_rows)
        self.i_cal_grid.setContentsMargins(0, 0, 0, 0)
        self.i_cal_grid.setHorizontalSpacing(10)
        self.i_cal_grid.setVerticalSpacing(4)
        self.i_cal_grid.setColumnStretch(0, 1)
        v.addWidget(self.i_cal_rows)
        self.i_cal_note, self.i_cal_err = label('', 'note', wrap=True), label('', 'warnNote', wrap=True)
        v.addWidget(self.i_cal_note)
        v.addWidget(self.i_cal_err)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.b_cal = {}
        for role, text in (('dark', tr('Thêm dark')), ('flat', tr('Thêm flat'))):
            b = self.b_cal[role] = QPushButton(text)
            m = QMenu(b)
            m.addAction(tr('Chọn ảnh…'), lambda role=role: self._pick_calib(role, False))
            m.addAction(tr('Chọn cả thư mục…'), lambda role=role: self._pick_calib(role, True))
            b.setMenu(m)
            row.addWidget(b)
        row.addStretch(1)
        v.addLayout(row)
        self.i_calib.hide()
        return self.i_calib

    def _calib_asked(self):
        """does what is on the page use darks and flats, frame by frame?"""
        r = self.scan_result or {}
        return r.get('kind') == 'camera' and not r.get('tif') and not self._pano_import()

    def _tell_calib(self, words):
        """words: what is missing and what the app does about it"""
        on = self._calib_asked()
        self.i_calib.setVisible(on)
        if not on:
            return
        rows = self._groups_with_roles(whole=True)
        light = [g for g in rows if g['role'] == 'light']
        sets = {}
        for i, g in enumerate(rows):
            was = g['role'] if g['role'] in KINDS else g.get('was') or ('dark' if g['role'] == 'skip' and g.get('seen') else None)
            if was:
                k = was, g['role'] == 'skip', g.get('camera') or '', g['exp'], g['iso']
                sets.setdefault(k, []).append(i)
        while self.i_cal_grid.count():
            w = self.i_cal_grid.takeAt(0).widget()
            w.hide()
            w.deleteLater()
        for at, ((role, off, cam, exp, iso), idx) in enumerate(sorted(sets.items(), key=lambda x: (x[0][1], KINDS.index(x[0][0]), x[0][3]))):
            n = sum(rows[i]['n'] for i in idx)
            text = ', '.join(x for x in (f'{n} {engine_text(role)}', self._shot(exp), f'ISO {iso}' if iso else '') if x)
            odd = self._calib_odd(role, cam, exp, iso, light)
            seen = any(rows[i].get('seen') and not rows[i].get('hand') for i in idx)
            more = tr('không dùng: {why}').format(why=odd) if off and odd else tr('không dùng') if off else odd or (tr('tự nhận vì ảnh đen') if seen else '')
            lab = label(text + (f'\n{more}' if more else ''), 'secondary' if off else 'warnText' if odd else None, wrap=True)
            lab.setToolTip('\n'.join(sorted({rows[i]['folder'] for i in idx})))
            b = QPushButton(tr('Dùng') if off else tr('Không dùng'))
            b.setAccessibleName(f"{tr('Dùng') if off else tr('Không dùng')} {text}")
            b.clicked.connect(lambda _=False, idx=idx, role=role, off=off: QTimer.singleShot(0, lambda: self._use_calib(idx, role, off)))
            self.i_cal_grid.addWidget(lab, at, 0)
            self.i_cal_grid.addWidget(b, at, 1, Qt.AlignmentFlag.AlignTop)
        self.i_cal_rows.setVisible(bool(sets))
        self.i_cal_note.setText(words)
        self.i_cal_note.setVisible(bool(words))
        self.i_cal_err.setVisible(bool(self.i_cal_err.text()))

    @staticmethod
    def _shot(exp):
        if not exp:
            return ''
        return f'{exp:g} s' if exp >= .3 else f'1/{round(1 / exp)} s'

    @staticmethod
    def _calib_odd(role, cam, exp, iso, light):
        """why these do not fit the photos, '' when they do"""
        cams = {g.get('camera') or '' for g in light} - {''}
        if cam and cams and cam not in cams:
            return tr('khác máy ({cam})').format(cam=cam)
        if role == 'dark' and light:
            best = max(light, key=lambda g: g['n'])
            if exp and best['exp'] and abs(exp - best['exp']) > .1 * best['exp'] or iso and best['iso'] and iso != best['iso']:
                return tr('khác giờ phơi hoặc ISO')
        return ''

    def _use_calib(self, idx, role, on):
        """leave some out, or take them back"""
        groups = (self.scan_result or {}).get('groups', [])
        if idx and idx[-1] >= len(groups):
            return
        self.i_cal_err.setText('')
        for i in idx:
            cb = self.i_table.cellWidget(i, 0)
            groups[i]['was'] = role
            cb.blockSignals(True)
            cb.setCurrentIndex(camera.ROLES.index(role if on else 'skip'))
            cb.blockSignals(False)
        self._update_estimate()

    # ---------- more of them
    def _pick_calib(self, role, folder):
        r = self.scan_result or {}
        near = next((g['folder'] for g in r.get('groups', []) if g['role'] == role), None) or \
            next((str(Path(g['folder']).parent) for g in r.get('groups', []) if g['role'] == 'light'), '')
        name = engine_text(role)
        if folder:
            got = QFileDialog.getExistingDirectory(self, tr('Chọn thư mục {role}').format(role=name), near)
            got = [got] if got else []
        else:
            got = QFileDialog.getOpenFileNames(self, tr('Chọn ảnh {role}').format(role=name), near,
                                               tr('Ảnh RAW, FITS') + ' (' + ' '.join(f'*{e}' for e in EXTS) + ')')[0]
        if got:
            self.add_calib(got, role)

    def add_calib(self, paths, role):
        """files or folders; read on a thread"""
        r = self.scan_result
        if not r or not self._calib_asked():
            return
        self.i_cal_err.setText(tr('Đang đọc {role}…').format(role=engine_text(role)))
        self.i_cal_err.show()
        w = Worker(scan.calibration, [str(p) for p in paths], role)
        w.done.connect(lambda new: r is self.scan_result and self._calib_read(new, role))
        w.failed.connect(lambda e: r is self.scan_result and (self.i_cal_err.setText(e), self.i_cal_err.show()))
        self._keep(w)

    def _calib_read(self, new, role):
        r, name = self.scan_result, engine_text(role)
        rows, mine = self._groups_with_roles(whole=True), {f for g in new for f in g['files']}
        light = {f for g in rows if g['role'] == 'light' for f in g['files']}
        if not new:
            self.i_cal_err.setText(tr('Không thấy ảnh RAW hay FITS.'))
            return self.i_cal_err.show()
        if len(light - mine) < 1:
            self.i_cal_err.setText(tr('Đây là ảnh đang chọn để ghép, không dùng làm {role} được.').format(role=name))
            return self.i_cal_err.show()
        self.i_cal_err.setText('')
        out = []
        for g in rows:                                  # a frame is one thing only
            files = [f for f in g['files'] if f not in mine]
            if files:
                out.append({**g, 'files': files, 'n': len(files)})
        r['groups'] = out + new
        self._fill_groups(r['groups'])
        self._update_estimate()

    # ---------- the list under 'Chi tiết'
    def _fill_groups(self, groups):
        from .start import each
        t = self.i_table
        t.blockSignals(True)
        t.setRowCount(0)
        for gr in groups:
            row = t.rowCount()
            t.insertRow(row)
            t.setCellWidget(row, 0, self._role_box(gr['role']))
            iso = gr.get('isos') or [gr['iso']]
            info = ', '.join(x for x in (each(*gr.get('exps', (gr['exp'],))), 'ISO ' + tr(' và ').join(str(x) for x in iso) if any(iso) else '') if x)
            fn = Path(gr['folder']).name
            fn = fn if len(fn) <= 30 else '…' + fn[-29:]
            it = QTableWidgetItem(f"{fn}\n{info or tr('không ghi thời gian phơi')}")
            it.setToolTip('\n'.join(x for x in (gr['folder'], gr['camera']) if x))
            t.setItem(row, 1, it)
            t.setItem(row, 2, QTableWidgetItem(str(gr['n'])))
            t.setRowHeight(row, 44)
        t.blockSignals(False)
