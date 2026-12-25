"""Run page: stage status table, stack export box, step switches, subprocess run & progress."""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

from PyQt6.QtCore import QProcess, QProcessEnvironment, Qt, QTimer, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (QCheckBox, QFileDialog, QHBoxLayout, QHeaderView, QLineEdit, QPushButton,
                             QSizePolicy, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from ... import presets, stackfile
from ...project import Project
from ..common import (PKG_ROOT, STAGE_NAMES, STAGE_WEIGHT, Worker, _dur, _plain_error, _qcolor, _set_prop,
                      _short, app_attr, label, page, settings)
from ..data import DataBox
from ..i18n import engine_text, tr


class RunPageMixin:
    def _p_run(self):
        sc, v = page(tr('Chạy'), tr('Bước đã xong được giữ lại. Đổi thiết lập của bước nào thì chỉ chạy lại từ bước đó.'))
        self.r_list = QTableWidget(0, 3)
        self.r_list.setHorizontalHeaderLabels([tr('Bước'), tr('Trạng thái'), tr('Thời gian')])
        self.r_list.verticalHeader().hide()
        self.r_list.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for k in (1, 2):
            self.r_list.horizontalHeader().setSectionResizeMode(k, QHeaderView.ResizeMode.ResizeToContents)
        self.r_list.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.r_list.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.r_list.setMinimumHeight(330)
        v.addWidget(self.r_list)
        self.r_err = QWidget()
        self.r_err.setObjectName('banner')
        eh = QVBoxLayout(self.r_err)
        eh.setContentsMargins(12, 8, 12, 8)
        self.r_err_text = label('', 'bannerText', wrap=True)
        self.r_err_text.setMinimumWidth(1)          # one long word must not push the page out of the panel
        eh.addWidget(self.r_err_text)
        self.r_fix = QWidget()                      # only when the star-finding step found nothing
        self.r_fix.setObjectName('plain')
        rh = QHBoxLayout(self.r_fix)
        rh.setContentsMargins(0, 4, 0, 0)
        self.r_target = QLineEdit()
        self.r_target.setPlaceholderText(tr('Đối tượng, vd. M42'))
        self.r_target.setAccessibleName(tr('Tên đối tượng để định vị sao'))
        self.r_target.returnPressed.connect(self._solve_again)
        rh.addWidget(self.r_target, 1)
        b = QPushButton(tr('Định vị lại'))
        b.clicked.connect(self._solve_again)
        rh.addWidget(b)
        eh.addWidget(self.r_fix)
        self.r_err.hide()
        v.addWidget(self.r_err)
        self.r_bad = QWidget()                      # only when frames deserve a look
        self.r_bad.setObjectName('banner')
        bv = QVBoxLayout(self.r_bad)
        bv.setContentsMargins(12, 8, 12, 8)
        self.r_bad_text = label('', 'bannerText', wrap=True)
        bv.addWidget(self.r_bad_text)
        b = QPushButton(tr('Xem các ảnh này'))
        b.clicked.connect(lambda: self.rail.select(2))
        bv.addWidget(b, 0, Qt.AlignmentFlag.AlignLeft)
        _set_prop(self.r_bad, 'mild', True)
        _set_prop(self.r_bad_text, 'mild', True)
        self.r_bad.hide()
        v.addWidget(self.r_bad)
        self.r_data = DataBox(self.stars)
        v.addWidget(self.r_data)
        # the stack or panorama as files, there before the editing steps begin
        self.r_stack = QWidget()
        self.r_stack.setObjectName('plain')
        sv = QVBoxLayout(self.r_stack)
        sv.setContentsMargins(0, 0, 0, 0)
        sv.setSpacing(8)
        self.r_stack_head = label('', 'headline')
        sv.addWidget(self.r_stack_head)
        row = QHBoxLayout()
        self.r_stack_kinds = {}
        for k, text, tip in (('fits', 'FITS 32-bit', tr('Đầy đủ dữ liệu nhất, cho Siril, PixInsight')),
                             ('tif', 'TIF 16-bit', tr('Cho Photoshop, Lightroom')), ('jpg', tr('JPG nhỏ'), tr('Đã kéo sáng, để xem nhanh'))):
            cb = self.r_stack_kinds[k] = QCheckBox(text)
            cb.setToolTip(tip)
            cb.clicked.connect(lambda _=False: self._set_stack_options())
            row.addWidget(cb)
        row.addStretch()
        sv.addLayout(row)
        self.r_stack_dir = label('', 'secondary')
        self.r_stack_dir.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        sv.addWidget(self.r_stack_dir)
        row = QHBoxLayout()
        self.b_stack_home = QPushButton(tr('Về mặc định'))
        self.b_stack_home.setToolTip(tr('Lưu vào thư mục output của dự án'))
        self.b_stack_home.clicked.connect(lambda: self._set_stack_options(''))
        b = QPushButton(tr('Đổi nơi lưu…'))
        b.clicked.connect(self._pick_stack_dir)
        row.addWidget(b)
        row.addWidget(self.b_stack_home)
        row.addStretch()
        sv.addLayout(row)
        self.r_stack_note = label('', 'secondary', wrap=True)
        self.r_stack_note.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)     # long file names
        self.r_stack_note.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        sv.addWidget(self.r_stack_note)
        row = QHBoxLayout()
        self.b_stack = QPushButton(tr('Xuất ảnh đã ghép'))
        self.b_stack.setToolTip(tr('Lưu ảnh ngay sau khi ghép, chưa chỉnh gì'))
        self.b_stack.clicked.connect(self._export_stack)
        row.addWidget(self.b_stack)
        self.b_stack_dir = QPushButton(tr('Mở thư mục'))
        self.b_stack_dir.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(
            str(Path(app_attr('stackfile', stackfile).current(self.proj)[0][0]).parent))))
        row.addWidget(self.b_stack_dir)
        row.addStretch()
        sv.addLayout(row)
        v.addWidget(self.r_stack)
        self.r_ns_head = label(tr('Khử nhiễu và làm nét'), 'headline')
        v.addWidget(self.r_ns_head)
        self.r_ns = {}
        row = QHBoxLayout()
        for step in ('denoise', 'sharpen'):
            cb = self.r_ns[step] = QCheckBox(STAGE_NAMES[step])
            cb.clicked.connect(lambda on, s=step: self._toggle_step(s, on))
            row.addWidget(cb)
            row.addSpacing(12)
        row.addStretch()
        v.addLayout(row)
        self.r_ns_help = label(tr('Mỗi bước mất khoảng một phút với ảnh 24 MP. Tắt bước nào thì app bỏ qua bước đó và chạy lại các bước sau.'),
                               'caption', wrap=True)
        v.addWidget(self.r_ns_help)
        self.r_old_head = label(tr('Dự án cũ'), 'headline')       # made with Cosmic Clarity or StarNet2, which are gone
        v.addWidget(self.r_old_head)
        self.r_old_help = label(tr('Dự án này khử nhiễu, làm nét hoặc tách sao bằng Cosmic Clarity, StarNet2. App không dùng hai công cụ đó nữa. '
                                'Kết quả đã có vẫn dùng được; muốn làm lại bằng cách của Astro Studio thì bấm nút dưới, ảnh sẽ khác đi đôi chút. '
                                'Ảnh đã xuất vẫn giữ.'), 'secondary', wrap=True)
        v.addWidget(self.r_old_help)
        self.b_old = QPushButton(tr('Đổi sang cách của Astro Studio'))
        self.b_old.clicked.connect(self._own_steps)
        v.addWidget(self.b_old, 0, Qt.AlignmentFlag.AlignLeft)
        row = QHBoxLayout()
        b = self.b_from = QPushButton(tr('Chạy lại từ bước đã chọn'))
        b.setToolTip(tr('Chọn một dòng trong bảng trên trước'))
        b.setEnabled(False)
        b.clicked.connect(self._run_from_selected)
        self.r_list.itemSelectionChanged.connect(lambda: self.b_from.setEnabled(bool(self.r_list.selectedItems()) and self.proc is None))
        row.addWidget(b)
        self.b_colour = QPushButton(tr('Màu & nền…').replace('&', '&&'))
        self.b_colour.setToolTip(tr('Đổi cách gỡ nền, tắt San nền hoặc cân màu lại'))
        self.b_colour.clicked.connect(lambda: self.rail.select(4))
        row.addWidget(self.b_colour)
        row.addStretch()
        v.addLayout(row)
        v.addStretch()
        return sc

    def _fill_run(self):
        rows = self.proj.status()
        self.b_colour.setVisible(self._has('bge') and not self._land())       # that page has nothing for a landscape
        self.r_list.setRowCount(0)
        self._run_row = None
        err, solve = '', False
        lost = (self._art('solve') or {}).get('meta', {}).get('solved') is False     # the run went on without the position
        for sid, s, sec, e in rows:
            r = self.r_list.rowCount()
            self.r_list.insertRow(r)
            self.r_list.setItem(r, 0, QTableWidgetItem(f'{int(sid[:2]) + 1}  {STAGE_NAMES.get(sid[3:], sid[3:])}'))
            word = {'done': tr('✓ xong'), 'FAILED': tr('✕ lỗi'), 'stale': tr('● cần chạy lại'), 'todo': tr('○ chưa chạy')}[s]
            if s == 'done' and self.proj.data['pipeline'][r].get('params', {}).get('off'):
                word, sec = tr('– đã tắt'), ''
            if s == 'done' and lost and sid[3:] == 'solve':
                s, word = 'stale', tr('! bỏ qua')
            if self.proc and sid == getattr(self, '_running_sid', None):
                word = tr('◐ đang chạy')
                self._run_row = r
            it = QTableWidgetItem(word)
            it.setForeground(_qcolor({'done': 'ok', 'FAILED': 'err', 'stale': 'warn'}.get(s, 'label2')))
            self.r_list.setItem(r, 1, it)
            self.r_list.setItem(r, 2, QTableWidgetItem(_dur(float(sec)) if sec not in ('', None) else ''))
            if s == 'FAILED':
                solve = sid[3:] == 'solve'
                err = tr('{p0} bị lỗi: {p1}').format(p0=STAGE_NAMES.get(sid[3:], sid), p1=_plain_error(e)) + ('' if solve else
                      tr('\nSửa nguyên nhân rồi bấm "Chạy tất cả": các bước đã xong được giữ, app chạy tiếp từ bước lỗi.'))
        _set_prop(self.r_err, 'mild', lost and not err)
        _set_prop(self.r_err_text, 'mild', lost and not err)
        if lost and not err:
            solve = True
            err = (tr('Chưa định vị được sao trong ảnh này. App vẫn chạy tiếp và cân màu theo các sao trong ảnh. '
                   'Muốn màu chuẩn hơn: nhập tên đối tượng rồi bấm "Định vị lại".'))
            if self._no_stars():                 # the picture is fine: there was nothing to compare it with
                solve = not self.stars.missing
                err = (tr('Lần chạy trước chưa có danh mục sao nên app cân màu theo các sao trong ảnh. ') +
                       (tr('Tải danh mục ở dưới rồi định vị lại để có màu chuẩn hơn.') if self.stars.missing else
                        tr('Danh mục đã có: bấm "Định vị lại" để có màu chuẩn hơn.')))
        gone = self.proj.missing()
        if gone and not err and not self.proc:
            solve = False
            _set_prop(self.r_err, 'mild', True)
            _set_prop(self.r_err_text, 'mild', True)
            err = self._gone_text()
        self.r_err_text.setText(err)
        self.r_fix.setVisible(solve)
        self.r_data.quiet = bool(err) and self._no_stars()
        self.r_data.refresh()
        QTimer.singleShot(0, self._fit_panel)
        self.r_err.setVisible(bool(err))
        bad, skip = self._bad_frames()
        n = len(bad) - len(skip)
        self.r_bad_text.setText(tr('{n} ảnh có ánh sáng lạ, có thể để lại vạch hay mảng sáng trong ảnh cuối.').format(n=n))
        self.r_bad.setVisible(n > 0)
        self._fill_stack()
        self._fill_steps()

    def _fill_stack(self, note=''):
        """the 'stack as files' part of the run page"""
        sf = app_attr('stackfile', stackfile)
        i = sf.source_index(self.proj.data['pipeline'])
        self.r_stack.setVisible(i is not None)
        if i is None:
            return
        pano = self.proj.data['pipeline'][i]['stage'].startswith('pano')
        what = 'pano' if pano else tr('ảnh đã stack')
        files, fresh = sf.current(self.proj)
        ready = self.proj.status()[i][1] == 'done'
        busy = getattr(self, '_stack_busy', False)
        opt, folder = sf.options(self.proj.root), sf.folder_of(self.proj.root)
        for k, cb in self.r_stack_kinds.items():
            cb.setChecked(k in opt['kinds'])
        text = tr('Lưu vào: {p0}').format(p0=_short(folder) if opt["dir"] else tr("output của dự án"))
        self.r_stack_dir.setText(self.r_stack_dir.fontMetrics().elidedText(text, Qt.TextElideMode.ElideMiddle, 290))
        self.r_stack_dir.setToolTip(str(folder))
        self.b_stack_home.setVisible(bool(opt['dir']))
        if not note:
            if busy:
                note = tr('Đang xuất…')
            elif not opt['kinds']:
                note = tr('Không chọn loại tệp nào: app không xuất ở bước này.')
            elif files:
                note = '\n'.join(Path(f).name for f in files if Path(f).parent == Path(files[0]).parent) + (
                    tr('\nFITS và TIF chưa kéo sáng nên mở ra nhìn tối.') if fresh else tr('\nĐây là bản trước khi đổi thiết lập.'))
            elif ready:
                note = tr('Chưa có tệp {what}.').format(what=what)
            else:
                note = tr('Ghép xong là app xuất ngay các tệp đã chọn, chưa chỉnh gì, rồi chạy tiếp.')
        self.r_stack_head.setText(tr('Pano đã ghép') if pano else tr('Ảnh đã stack'))
        self.r_stack_note.setText(note)
        self.r_stack_note.setToolTip('\n'.join(files))
        self.b_stack.setText(tr('Xuất pano đã ghép') if pano else tr('Xuất ảnh đã stack'))
        self.b_stack.setVisible(ready and bool(opt['kinds']) and not sf.complete(self.proj))
        self.b_stack.setEnabled(self.proc is None and not busy)        # a run writes project.json itself
        self.b_stack_dir.setVisible(bool(files))

    def _set_stack_options(self, folder=None):
        """tick boxes and folder; kept for this project and as the start of the next new one"""
        if not self.proj:
            return
        sf = app_attr('stackfile', stackfile)
        kinds = [k for k, cb in self.r_stack_kinds.items() if cb.isChecked()]
        folder = sf.options(self.proj.root)['dir'] if folder is None else folder
        sf.set_options(self.proj.root, kinds, folder)
        settings().setValue('stack_export', json.dumps([kinds, folder]))
        self._fill_stack()

    def _pick_stack_dir(self):
        if self.proj:
            sf = app_attr('stackfile', stackfile)
            d = QFileDialog.getExistingDirectory(self, tr('Nơi lưu ảnh đã ghép'), str(sf.folder_of(self.proj.root)))
            if d:
                self._set_stack_options(str(Path(d)))

    def _export_stack(self):
        if not self.proj or self.proc or getattr(self, '_stack_busy', False):
            return
        sf = app_attr('stackfile', stackfile)
        proj, root = Project(self.proj.root), self.proj.root
        self._stack_busy = True
        self._stack_root = root

        def end(files=None, error=''):
            self._stack_busy = False
            self._stack_root = None
            if files:
                p = Project(root)                    # other settings may have been saved meanwhile
                p.data['stack_files'] = proj.data['stack_files']
                p.save()
            if self.proj and self.proj.root == root:
                if files:
                    self.proj.data['stack_files'] = proj.data['stack_files']
                self._fill_stack(tr('Không xuất được: {error}').format(error=error) if error else '')
                self.h_status.setText('' if error else tr('Đã xuất vào {p0}').format(p0=sf.folder_of(root)))
        w = Worker(sf.export, proj)
        w.done.connect(lambda files: end(files))
        w.failed.connect(lambda m: end(error=m.split(': ', 1)[-1]))
        self._keep(w)
        self._fill_stack()

    def _no_stars(self):
        """The last run could not place the picture because there was no star catalogue then"""
        return 'danh mục sao' in ((self._art('solve') or {}).get('meta', {}).get('solve_error') or '')

    def _stars_arrived(self):
        self.say(tr('Đã có danh mục sao Gaia'))
        if self.proj and self.rail.current == 3:
            self._fill_run()

    def _solve_again(self):
        from ... import camera
        name = self.r_target.text().strip()
        if not self.proj or self.proc:
            return
        if not name:
            if self._no_stars():                 # nothing to name: the catalogue came after the run
                self.start_run(start=self.proj.stage_id(self.proj.index_of('solve')), force_from=True)
            return
        if not camera.lookup(name):
            self.r_err_text.setText(tr('Không có "{name}" trong danh mục Messier/NGC/IC. Thử tên khác, vd. M42 hay NGC 7000.').format(name=name))
            return
        self.proj.data['pipeline'][self.proj.index_of('solve')].setdefault('params', {})['target'] = name
        self.proj.save()
        self.start_run()

    # ---------- noise reduction and sharpening: switches; steps of older projects
    def _step_params(self, step):
        """The step's params dict (live, in the project), or None when the pipeline has no such step."""
        try:
            return self.proj.data['pipeline'][self.proj.index_of(step)].setdefault('params', {})
        except KeyError:
            return None

    def _fill_steps(self):
        idle, ps = self.proc is None, {s: self._step_params(s) for s in self.r_ns}
        for w in (self.r_ns_head, self.r_ns_help):
            w.setVisible(any(p is not None for p in ps.values()))
        for step, cb in self.r_ns.items():
            cb.setVisible(ps[step] is not None)
            cb.setChecked(ps[step] is not None and not ps[step].get('off'))
            cb.setEnabled(idle)
        for w in (self.r_old_head, self.r_old_help, self.b_old):
            w.setVisible(bool(self.proj.old_steps()))
        self.b_old.setEnabled(idle)

    def _own_steps(self):
        if self.proj and not self.proc:
            presets.modernise(self.proj.data['pipeline'])
            self.proj.save()
        self._fill_run()
        self.update_rail()

    def _toggle_step(self, step, on):
        p = self._step_params(step) if self.proj and not self.proc else None
        if p is None:
            return self._fill_run()
        if on:
            p.pop('off', None)              # on = no key at all, so the earlier cache key comes back
        else:
            p['off'] = True
        self.proj.save()
        self._fill_run()
        self.update_rail()

    def _run_from_selected(self):
        r = self.r_list.currentRow()
        if r >= 0:
            self.start_run(start=self.proj.stage_id(r), force_from=True)

    def start_run(self, start=None, force_from=False):
        if not self.proj or self.proc:
            return
        if getattr(self, '_stack_busy', False):        # both write project.json
            return self.say(tr('Đang xuất ảnh đã ghép. Chờ xong rồi bấm chạy lại.'))
        if self._land_missing():
            self.rail.select(2)
            return self.say(tr('Đã tích "Giữ tiền cảnh" nhưng chưa tô xong vùng đất. Tô lên ảnh, hoặc bỏ tích, rồi bấm lại.'), error=True)
        self._commit_finish()
        self._leave_photos()
        self._close_photos()                           # the run may write those files anew
        args = ['-s', '-u', '-m', 'astrostudio', 'run', str(self.proj.root)]
        if start is not None and force_from:
            # drop this stage and every stage after it, and clear reusable stack files of this stage
            self.proj.force_from(start)
        self.proj.modernise()                          # as the engine will do: the step list must show the same steps
        rows = self.proj.status()
        self._run_total = sum(r[1] != 'done' for r in rows) or len(rows)
        self._run_done = 0
        self._running_sid = None
        # weight each pending step by how long it took last time, else by a typical duration
        self._w = {}
        for sid, st, sec, _err in rows:
            if st != 'done':
                self._w[sid] = float(sec) if isinstance(sec, (int, float)) and sec else STAGE_WEIGHT.get(sid[3:], 1.0)
        self._w_total = sum(self._w.values()) or 1.0
        self._w_done = 0.0
        self._sub, self._sub_label, self._stage_t0, self._real_pct = 0.0, '', time.time(), False
        self._real_t0, self._real_s0 = time.time(), 0.0
        if not hasattr(self, '_tick'):
            self._tick = QTimer(self)
            self._tick.setInterval(1000)
            self._tick.timeout.connect(self._tick_progress)
        self._tick.start()
        self.proc = QProcess(self)
        self.proc.setWorkingDirectory(str(PKG_ROOT))
        self.proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        env = QProcessEnvironment.systemEnvironment()      # processEnvironment() is empty until set
        env.insert('PYTHONIOENCODING', 'utf-8')
        self.proc.setProcessEnvironment(env)
        self.proc.readyReadStandardOutput.connect(self._on_output)
        self.proc.finished.connect(self._on_finished)
        self.proc.start(sys.executable, args)
        self.b_runall.setEnabled(False)
        for b in self._apply_btns:
            b.setEnabled(False)
        self.b_stop.setEnabled(True)
        self.h_prog.setRange(0, 1000)
        self.h_prog.setValue(0)
        self.h_prog.show()
        self.h_pct.setText('0%')
        self.h_pct.show()
        self.h_status.setText(tr('Đang chuẩn bị…'))
        self.update_rail(running_sid='')

    def stop_run(self):
        if self.proc and self.proc.state() != QProcess.ProcessState.NotRunning:
            pid = self.proc.processId()
            # kill the whole tree: the engine may have started helpers (FFmpeg)
            subprocess.run(['taskkill', '/F', '/T', '/PID', str(pid)], capture_output=True,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            self.h_status.setText(tr('Đã dừng. Bước đang chạy dở sẽ chạy lại từ đầu lần sau.'))

    def _on_output(self):
        if self.proc is None:
            return
        data = bytes(self.proc.readAllStandardOutput()).decode('utf-8', errors='replace')
        for line in data.splitlines():
            if not line.strip():
                continue
            line = engine_text(line)
            self.log.appendPlainText(line)
            self._set_log_last(line)
            m = re.search(r'\] -- (\d\d_\w+)(: cached, skip)?', line)
            if m:
                if m.group(2):
                    continue
                self._running_sid = m.group(1)
                self._sub, self._sub_label, self._stage_t0, self._real_pct = 0.0, '', time.time(), False
                self._real_t0, self._real_s0 = time.time(), 0.0
                self._set_run_status()
                self.update_rail(running_sid=self._running_sid)
                if self.rail.current == 3:
                    self._fill_run()
            elif '   done in ' in line:
                self._run_done += 1
                self._w_done += self._w.get(self._running_sid, 0.0)
                self._sub, self._sub_label = 0.0, ''
                self.update_rail(running_sid=self._running_sid)
                self._running_sid = None
                if self.rail.current in (3, 0):
                    self.refresh_step()
                elif self.rail.current not in (1, 5):     # import and finish pages keep their own image
                    img = self._latest_preview()
                    if img is not None:
                        self._show(img, self._preview_caption(''))
            elif re.search(r'\] !! \d\d_\w+ failed', line):
                self.h_status.setText(tr('Có lỗi, xem trang Chạy'))
            else:
                q = re.search(r'\]\s+%% (\d+)\s*(.*)$', line)
                p = re.search(r'(\d+)\s*/\s*(\d+)\s*(frame|frames|file)', line)
                if q:
                    self._sub, self._sub_label = min(int(q.group(1)) / 100, 1.0), q.group(2).strip()
                    if not self._real_pct:                  # time left is measured from the first real %
                        self._real_t0, self._real_s0 = time.time(), self._sub
                    self._real_pct = True
                    self._set_run_status()
                elif p and int(p.group(2)) > 0:
                    self._sub, self._sub_label = min(int(p.group(1)) / int(p.group(2)), 1.0), ''
                    if not self._real_pct:
                        self._real_t0, self._real_s0 = time.time(), self._sub
                    self._real_pct = True
                    self._set_run_status()
            self._update_total()

    def _update_total(self):
        cur = self._w.get(self._running_sid, 0.0) if self._running_sid else 0.0
        frac = min((self._w_done + self._sub * cur) / self._w_total, 1.0)
        self.h_prog.setValue(int(frac * 1000))
        self.h_pct.setText(f'{int(frac * 100)}%')

    def _tick_progress(self):
        """Steps that report no %: estimate from the last run's duration."""
        if not self.proc or not self._running_sid:
            return
        if not self._real_pct:
            exp = self._w.get(self._running_sid, 0.0)
            if exp > 0:
                self._sub = min(0.95, (time.time() - self._stage_t0) / exp)
        self._set_run_status()
        self._update_total()

    def _set_run_status(self):
        sid = self._running_sid
        if not sid:
            return
        name = STAGE_NAMES.get(sid[3:], sid)
        parts = [tr('Đang chạy: {name}').format(name=name)]
        if self._sub > 0:
            parts[0] += f' {"" if self._real_pct else "~"}{int(self._sub * 100)}%'
        if self._sub_label:
            parts.append(self._sub_label)
        el = time.time() - getattr(self, '_real_t0', self._stage_t0)
        gained = self._sub - getattr(self, '_real_s0', 0.0)
        if self._real_pct and gained > 0.05 and self._sub < 1 and el > 15:
            left = el / gained * (1 - self._sub)
            parts.append(tr('còn ~{p0} phút').format(p0=max(1, round(left / 60))) if left >= 60 else tr('sắp xong'))
        self.h_status.setText(' · '.join(parts) + tr('  (bước {p0}/{p1})').format(p0=self._run_done + 1, p1=self._run_total))
        r = getattr(self, '_run_row', None)
        if r is not None and r < self.r_list.rowCount() and self._sub > 0:
            it = self.r_list.item(r, 1)
            if it is not None and it.text().startswith('◐'):
                it.setText(tr('◐ đang chạy {p0}{p1}%').format(p0="" if self._real_pct else "~", p1=int(self._sub * 100)))

    def _on_finished(self, code, _status):
        self.proc = None
        self._running_sid = None
        self.b_stop.setEnabled(False)
        self.b_runall.setEnabled(True)
        self.h_prog.hide()
        self.h_pct.hide()
        if hasattr(self, '_tick'):
            self._tick.stop()
        ok = code == 0
        if self.proj:
            self.proj = Project(self.proj.root)     # the run wrote its results from another process
        for b in self._apply_btns:
            b.setEnabled(True)
        rows = self.proj.status() if self.proj else []
        failed = any(r[1] == 'FAILED' for r in rows)
        if ok and not failed:
            self.h_status.setText(tr('Đã xong tất cả các bước'))
        elif failed:
            self.h_status.setText(tr('Có bước bị lỗi, xem trang Chạy'))
        else:
            last = self.log_last.text()
            self.h_status.setText(tr('Chạy bị ngắt (mã {code}): {p1}').format(code=code, p1=last[-120:]) if last else tr('Chạy bị ngắt (mã {code})').format(code=code))
        self.update_rail()
        self.refresh_step()
