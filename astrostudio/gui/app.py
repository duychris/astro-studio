"""SkyRadar Astro Studio main window: step rail | image viewer + histogram | step panel, with a collapsible log.
Layout, colours and states follow docs/design-v0.2.md. Step pages live in gui/pages/, shared helpers in gui/common.py."""
import os
import sys
from pathlib import Path

from PyQt6.QtCore import QEventLoop, QFile, QProcess, QSettings, Qt, QTimer, QUrl
from PyQt6.QtGui import QAction, QActionGroup, QDesktopServices, QFont, QFontMetrics, QIcon, QImage, QKeySequence, QPixmap
from PyQt6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel, QMainWindow, QMessageBox, QPlainTextEdit,
                             QProgressBar, QPushButton, QScrollArea, QSizePolicy, QSlider, QSplitter, QStackedWidget,
                             QToolButton, QVBoxLayout, QWidget)

from .. import APP_NAME, __version__, cleanlook, milkyway, mwlayers, nightscape, presets, scan, stackfile, timelapse, trails, updates
from ..project import OWN, Project, running, to_remove
from . import donate, i18n, screen, theme
from .about import About
from .common import (ICON, LOGO, PKG_ROOT, SLOGAN, STAGE_NAMES, STAGE_WEIGHT, STEPS, TOOL_NAMES, BadFrames,
                     PreviewThread, Worker, _dur, _fits_thumb, _log_summary, _plain_error, _qcolor, _qimage_rgb,
                     _set_main, _set_prop, _short, _size, _solve_state, label, load_qimage, page, recent_projects,
                     remember_project, seg, settings, steady, with_banner)
from .data import StarData
from .models import Models
from .update import Updates, wanted
from .i18n import tr
from .pages.colour import ColourPageMixin
from .pages.export import ExportPageMixin
from .pages.finish import (BASE, COOL, EV, FLIP, GROUPS, GUARD, HUE_BANDS, LAND, LAYERS, MW_NAME, MW_SLIDERS,
                           MW_STYLES, PANO_SLIDERS, PCT, PRESETS, REGION_SLIDERS, REGION_VIEWS, SLIDERS, TRAIL_SLIDERS,
                           TRAIL_STYLES, UI_ONLY, FinishPageMixin, hue_rows, params_from_ui, preset_params,
                           ui_from_params)
from .pages.framing import FramingPageMixin
from .pages.importing import ImportPageMixin
from .pages.photos import PhotoPageMixin
from .pages.project import ProjectPageMixin
from .pages.run import RunPageMixin
from .theme import C
from .widgets import ElidedLabel, Histogram, ImageViewer, StepRail, WheelGuard


MAC = sys.platform == 'darwin'

__all__ = [
    'APP_NAME', 'BASE', 'BadFrames', 'COOL', 'EV', 'FLIP', 'GROUPS', 'GUARD', 'HUE_BANDS', 'ICON', 'LAND', 'LAYERS',
    'LOGO', 'MW_NAME', 'MW_SLIDERS', 'MW_STYLES', 'MainWindow', 'OWN', 'PANO_SLIDERS', 'PCT', 'PKG_ROOT', 'PRESETS',
    'PreviewThread', 'Project', 'QFile', 'QSettings', 'REGION_SLIDERS', 'REGION_VIEWS', 'SLIDERS', 'SLOGAN',
    'STAGE_NAMES', 'STAGE_WEIGHT', 'STEPS', 'TOOL_NAMES', 'TRAIL_SLIDERS', 'TRAIL_STYLES', 'UI_ONLY', 'Worker',
    'catch_errors', 'cleanlook', 'hue_rows', 'label', 'load_qimage', 'main', 'milkyway', 'mwlayers', 'nightscape',
    'page', 'params_from_ui', 'preset_params', 'presets', 'recent_projects', 'remember_project', 'running', 'scan',
    'seg', 'stackfile', 'steady', 'to_remove', 'trails', 'ui_from_params', 'with_banner',
]


class MainWindow(ProjectPageMixin, ImportPageMixin, FramingPageMixin, PhotoPageMixin, RunPageMixin, ColourPageMixin,
                 FinishPageMixin, ExportPageMixin, QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(1440, 900)
        self.setMinimumSize(960, 600)
        self.proj = None
        self.proc = None
        self.restart = False             # main() opens the app again after this window closed
        self.setup = None                # main() starts this setup file after this window closed
        self.preview = None
        self.ui_vals = {}
        self._reset_edits()
        self._wheel = WheelGuard(self)
        self.scan_result = None
        self._import_note = ''
        self._import_view = None        # (image, caption, rgb) shown in the centre on the Import step
        self._workers = []
        self._run_total = 0
        self.stars = StarData(self)          # the star catalogue: missing, on its way, or here
        self.stars.arrived.connect(self._stars_arrived)
        self.models = Models(self)           # AI models the user may fetch, and the thread they run on
        self.updates = Updates(self)         # a newer version of the app; main() asks, not the window: gates open windows too
        self.updates.told.connect(self._update_told)
        self._build()
        self._wheel.protect(self)
        self._menus()
        self.setAcceptDrops(True)       # drop a FITS file (Mở ảnh) or a folder (Stack) anywhere in the window
        for i in range(len(STEPS)):
            self.rail.set_state(i, 'off', tr('mở hoặc tạo dự án') if i == 0 else '')
        self._show_steps()
        self.rail.select(0)

    # ---------- layout
    def _build(self):
        root = QWidget()
        v = QVBoxLayout(root)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        v.addWidget(self._header())
        self.split = QSplitter(Qt.Orientation.Horizontal)
        self.rail = StepRail(STEPS)
        self.rail.setMinimumWidth(208)
        self.rail.selected.connect(self._on_step)
        if donate.enabled():
            self.rail.add_donate(self.donate)
        self.split.addWidget(self.rail)

        center = QWidget()
        cv = QVBoxLayout(center)
        cv.setContentsMargins(0, 0, 0, 0)
        cv.setSpacing(0)
        self.viewer = ImageViewer()
        self.viewer.brand = (QPixmap(LOGO), APP_NAME, SLOGAN)
        self.viewer.setAccessibleDescription(f'{APP_NAME}. {SLOGAN}')
        self.viewer.hovered.connect(self._set_probe)
        cv.addWidget(self.viewer, 1)
        self.tl_bar = self._timeline_bar()
        self.tl_bar.hide()
        cv.addWidget(self.tl_bar)
        cv.addWidget(self._photo_bar())
        cv.addWidget(self._area_tools())
        self.view_bar = self._view_bar()
        cv.addWidget(self.view_bar)
        self.hist_bar = self._hist_bar()
        cv.addWidget(self.hist_bar)
        self.viewer.clip_toggled.connect(self.b_clip.toggle)
        self.split.addWidget(center)

        self.stack = QStackedWidget()
        self.stack.setObjectName('panel')
        self.stack.setMinimumWidth(300)
        foot = self._next_bar()                 # one footer bar shared by every page (actions + next step)
        for build in (self._p_project, self._p_import, self._p_qc, self._p_run, self._p_color, self._p_finish,
                      self._p_export):
            self.stack.addWidget(build())
        self.side = QWidget()                   # the page and, under it, the single footer bar
        sv = QVBoxLayout(self.side)
        sv.setContentsMargins(0, 0, 0, 0)
        sv.setSpacing(0)
        sv.addWidget(self.stack, 1)
        sv.addWidget(foot)
        self.split.addWidget(self.side)
        self.split.setSizes([208, 900, 340])
        self.split.setStretchFactor(1, 1)
        self.split.setCollapsible(1, False)
        v.addWidget(self.split, 1)
        v.addWidget(self._log_panel())
        self.setCentralWidget(root)
        if donate.enabled():
            self.donate_card = donate.DonateCard(self.rail.donate, self)

    def _next_bar(self):
        w = self.n_bar = QFrame()
        w.setObjectName('footer')
        fv = QVBoxLayout(w)
        fv.setContentsMargins(16, 8, 16, 10)
        fv.setSpacing(6)
        line_h = 2 * QFontMetrics(theme.font(11)).lineSpacing() + 2
        self.f_status = label('', 'caption', wrap=True)
        self.f_status.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.f_status.setMinimumHeight(line_h)
        self.f_status.hide()
        fv.addWidget(self.f_status)
        self.w_info = label('', 'caption', wrap=True)
        self.w_info.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.w_info.setMinimumHeight(line_h)
        self.w_info.hide()
        fv.addWidget(self.w_info)
        self.f_edit_bar = QWidget()
        eh = QHBoxLayout(self.f_edit_bar)
        eh.setContentsMargins(0, 0, 0, 0)
        eh.setSpacing(4)
        self.b_undo = QPushButton(tr('Hoàn tác'))
        self.b_undo.setToolTip(tr('Bỏ chỉnh sửa vừa rồi (Ctrl+Z)'))
        self.b_undo.clicked.connect(self.undo)
        self.b_redo = QPushButton(tr('Làm lại'))
        self.b_redo.setToolTip(tr('Khôi phục chỉnh sửa vừa hoàn tác (Ctrl+Y)'))
        self.b_redo.clicked.connect(self.redo)
        self.b_reset = QPushButton(tr('Về mặc định'))
        self.b_reset.setToolTip(tr('Trả mọi thanh về mặc định. Có thể hoàn tác.'))
        self.b_reset.clicked.connect(self._defaults)
        self.b_recipes = QPushButton(tr('Công thức'))
        self.b_recipes.setToolTip(tr('Lưu hoặc áp dụng công thức chỉnh thanh trượt'))
        self.b_recipes.clicked.connect(self._show_recipes_menu)
        for b in (self.b_undo, self.b_redo, self.b_reset, self.b_recipes):
            b.setStyleSheet('padding: 0 6px;')
            eh.addWidget(b)
        eh.addStretch()
        self.f_edit_bar.hide()
        fv.addWidget(self.f_edit_bar)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.n_note = label('', 'secondary', wrap=True)
        self.n_note.ensurePolished()
        self.n_note.setMinimumHeight(2 * self.n_note.fontMetrics().lineSpacing() + 2)     # the bar must not move when it changes
        row.addWidget(self.n_note, 1)
        self.w_foot = QWidget()
        wh = QHBoxLayout(self.w_foot)
        wh.setContentsMargins(0, 0, 0, 0)
        wh.setSpacing(6)
        self.w_reset = QPushButton(tr('Về mặc định'))
        self.w_reset.clicked.connect(lambda: (self._set_framing({k: x for k, x in self._framing().items() if k in ('masks', 'skip')}), self._framing_changed()))
        self.w_apply = QPushButton(tr('Dựng ảnh'))
        self.w_apply.setObjectName('primary')
        self.w_apply.setToolTip(tr('Không phải căn lại các tấm: chạy từ bước Dựng khung hình'))
        self.w_apply.clicked.connect(self._apply_framing)
        wh.addWidget(self.w_reset)
        wh.addWidget(self.w_apply)
        self.w_foot.hide()
        row.addWidget(self.w_foot)
        self.b_apply = QPushButton(tr('Lưu và xuất'))
        self.b_apply.setObjectName('primary')
        self.b_apply.setToolTip(tr('Chỉnh ảnh gốc đúng như bản xem trước rồi xuất tệp (Ctrl+R)'))
        self.b_apply.clicked.connect(self.apply_finish)
        self.b_apply.hide()
        row.addWidget(self.b_apply)
        self._n_stretch = QWidget()
        self._n_stretch.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self._n_stretch.hide()
        row.addWidget(self._n_stretch, 1)
        self.b_next = QPushButton()
        self.b_next.clicked.connect(self.go_next)
        row.addWidget(self.b_next)
        fv.addLayout(row)
        self._undo_btns = [self.b_undo]
        self._redo_btns = [self.b_redo]
        self._reset_btns = [self.b_reset]
        self._apply_btns = [self.b_apply]
        self._show_undo()
        w.hide()
        return w

    def _header(self):
        w = QWidget()
        w.setObjectName('header')
        h = QHBoxLayout(w)
        h.setContentsMargins(16, 8, 12, 8)
        h.setSpacing(12)
        logo = QLabel()
        pix = QPixmap(LOGO).scaled(112, 112, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        pix.setDevicePixelRatio(4)                  # 28 px, sharp on high-density screens
        logo.setPixmap(pix)
        logo.setToolTip(f'{APP_NAME}\n{SLOGAN}')
        logo.setAccessibleName(APP_NAME)
        h.addWidget(logo)
        self.h_name = label(tr('Chưa mở dự án'), 'headline')
        self.h_name.setStyleSheet('padding-top:0')
        h.addWidget(self.h_name)
        self.h_status = label('', 'secondary')
        h.addWidget(self.h_status)
        self.h_prog = QProgressBar()
        self.h_prog.setFixedWidth(180)
        self.h_prog.setTextVisible(False)
        self.h_prog.hide()
        h.addWidget(self.h_prog)
        self.h_pct = label('', 'secondary')
        self.h_pct.setMinimumWidth(40)
        self.h_pct.setAccessibleName(tr('Tiến độ tổng'))
        h.addWidget(self.h_pct)
        h.addStretch()
        self.b_stop = QPushButton(tr('Dừng'))
        self.b_stop.setToolTip(tr('Dừng bước đang chạy (Shift+F5). Các bước đã xong vẫn giữ.'))
        self.b_stop.clicked.connect(self.stop_run)
        self.b_stop.setEnabled(False)
        self.b_stop.hide()
        h.addWidget(self.b_stop)
        self.b_runall = QPushButton(tr('Chạy tất cả'))
        self.b_runall.setToolTip(tr('Chạy mọi bước chưa xong (F5)'))
        self.b_runall.clicked.connect(lambda: self.start_run())
        self.b_runall.setEnabled(False)
        self.b_runall.hide()
        self._run_btns = [self.b_runall]        # the main action until the run is done, then "next" is
        h.addWidget(self.b_runall)
        return w

    def _view_bar(self):
        w = QWidget()
        w.setStyleSheet(f"background:{C['bg.viewer']}")
        h = QHBoxLayout(w)
        h.setContentsMargins(8, 4, 8, 4)
        h.setSpacing(8)
        self.v_caption = ElidedLabel('', 'caption')
        h.addWidget(self.v_caption, 1)
        self.v_probe = label('', 'probe')
        self.v_probe.setToolTip(tr('Toạ độ và giá trị R G B (0–255) của ảnh xem trước 8 bit, không phải ảnh gốc.'))
        self.v_probe.setAccessibleName(tr('Toạ độ và màu điểm ảnh dưới con trỏ'))
        self.v_probe.hide()
        h.addWidget(self.v_probe)
        self.b_split = QPushButton(tr('Trước / sau'))
        self.b_split.setCheckable(True)
        self.b_split.setToolTip(tr('So sánh trước/sau (giữ phím \\ để xem riêng ảnh trước)'))
        self.b_split.toggled.connect(self.viewer.set_split)
        h.addWidget(self.b_split)
        self.b_crop = QPushButton(tr('Cắt'))
        self.b_crop.setToolTip(tr('Kéo khung để cắt ảnh khi xuất. Ảnh gốc không bị cắt, lúc nào cũng mở rộng lại được.'))
        self.b_crop.clicked.connect(self.start_crop)
        self.b_crop.hide()
        h.addWidget(self.b_crop)
        self.b_dust = QPushButton(tr('Xoá bụi'))
        self.b_dust.setToolTip(tr('Đánh dấu vết bụi trên ảnh để xoá khi xuất. Ảnh gốc không bị sửa.'))
        self.b_dust.clicked.connect(self.start_dust)
        self.b_dust.hide()
        h.addWidget(self.b_dust)
        b_fit = QPushButton(tr('Vừa khung'))
        b_fit.setToolTip(i18n.native('Ctrl+0'))
        b_fit.clicked.connect(self.viewer.fit)
        h.addWidget(b_fit)
        b_100 = QPushButton('100%')
        b_100.setToolTip(tr('Ctrl+1. Ở trang Hoàn thiện: xem ảnh gốc của lần xuất gần nhất'))
        b_100.clicked.connect(self.view_actual)
        h.addWidget(b_100)
        self._view_tools = [self.v_caption, self.b_split, b_fit, b_100]
        self.crop_bar = self._crop_tools()
        self.viewer.picked.connect(self._picked)
        self.viewer.turned.connect(self._turned)
        self.crop_bar.hide()
        h.addWidget(self.crop_bar, 1)
        self.dust_bar = self._dust_tools()
        self.dust_bar.hide()
        h.addWidget(self.dust_bar, 1)
        return w

    def _timeline_bar(self):
        w = QFrame()
        w.setObjectName('histBar')
        h = QHBoxLayout(w)
        h.setContentsMargins(8, 4, 8, 4)
        h.setSpacing(6)
        self._tl_play_timer = QTimer(self)
        self._tl_play_timer.setInterval(85)
        self._tl_play_timer.timeout.connect(self._tl_step_play)
        self._tl_has_hg = False
        self.b_tl_play = QPushButton(tr('▶ Phát'))
        self.b_tl_play.setCheckable(True)
        self.b_tl_play.setMinimumWidth(78)
        self.b_tl_play.setToolTip(tr('Phát / tạm dừng xem trước chuỗi khung timelapse'))
        self.b_tl_play.toggled.connect(self._tl_toggle_play)
        h.addWidget(self.b_tl_play)
        self.tl_slider = QSlider(Qt.Orientation.Horizontal)
        self.tl_slider.setRange(0, 0)
        self.tl_slider.setAccessibleName(tr('Vị trí khung timelapse'))
        self.tl_slider.valueChanged.connect(self._tl_scrub)
        self.tl_slider.sliderReleased.connect(self._request_preview)
        h.addWidget(self.tl_slider, 1)
        self.tl_info = label('', 'caption')
        self.tl_info.setMinimumWidth(140)
        h.addWidget(self.tl_info)
        self.b_kf_prev = QPushButton('◀')
        self.b_kf_prev.setFixedWidth(28)
        self.b_kf_prev.setStyleSheet('padding: 0;')
        self.b_kf_prev.setToolTip(tr('Mốc chỉnh màu trước'))
        self.b_kf_prev.clicked.connect(lambda: self._tl_jump_kf(-1))
        h.addWidget(self.b_kf_prev)
        self.b_kf_add = QPushButton(tr('+ Mốc'))
        self.b_kf_add.setToolTip(tr('Lưu các thanh màu hiện tại làm mốc Holy Grail tại khung này. '
                                      'Đã có mốc thì kéo thanh màu ở khung khác sẽ tự thêm mốc ở khung đó.'))
        self.b_kf_add.clicked.connect(self._tl_toggle_kf)
        h.addWidget(self.b_kf_add)
        self.b_kf_next = QPushButton('▶')
        self.b_kf_next.setFixedWidth(28)
        self.b_kf_next.setStyleSheet('padding: 0;')
        self.b_kf_next.setToolTip(tr('Mốc chỉnh màu tiếp theo'))
        self.b_kf_next.clicked.connect(lambda: self._tl_jump_kf(1))
        h.addWidget(self.b_kf_next)
        self.tl_kf_lbl = label('', 'caption')
        h.addWidget(self.tl_kf_lbl)
        return w

    def _tl_frame(self):
        return int(self.tl_slider.value()) if hasattr(self, 'tl_slider') else 0

    def _tl_toggle_play(self, on):
        self.b_tl_play.setText(tr('⏸ Dừng') if on else tr('▶ Phát'))
        if on:
            self._tl_play_timer.start()
        else:
            self._tl_play_timer.stop()
            self._tl_sync_rows()

    def _tl_sync_rows(self):
        """with keyframes in use the colour sliders show what the frame under the cursor gets from them"""
        q = self.land.get('timelapse_finish')
        if q is None or self._land() != 'timelapse_finish' or not timelapse.clean_keyframes(self.ui_vals.get('keyframes')):
            return
        fp = timelapse.resolve_frame_params(self.ui_vals, self._tl_frame(), self.tl_slider.maximum() + 1)
        for k in timelapse.GRADE_KEYS:
            if k in q.rows:
                q.rows[k].set_value(fp[k])
                self.ui_vals[k] = fp[k]

    def _tl_stop_play(self):
        if hasattr(self, '_tl_play_timer'):
            self._tl_play_timer.stop()
        if hasattr(self, 'b_tl_play') and self.b_tl_play.isChecked():
            self.b_tl_play.blockSignals(True)
            self.b_tl_play.setChecked(False)
            self.b_tl_play.setText(tr('▶ Phát'))
            self.b_tl_play.blockSignals(False)

    def _tl_step_play(self):
        mx = self.tl_slider.maximum()
        if mx <= 0:
            self._tl_stop_play()
            return
        prev = self.preview.prev if self.preview and self.preview.stage == 'timelapse_finish' else None
        gone = prev.gone(self.ui_vals) if prev is not None else ()
        nxt = (self.tl_slider.value() + 1) % (mx + 1)
        while nxt in gone:                              # as the video will show it
            nxt = (nxt + 1) % (mx + 1)
        self.tl_slider.setValue(nxt)

    def _tl_scrub(self, idx):
        if self._land() != 'timelapse_finish':
            return
        if not self.b_tl_play.isChecked():
            self._tl_sync_rows()
        self._refresh_tl_ui()
        self._request_preview(live=self.b_tl_play.isChecked() or self.tl_slider.isSliderDown())

    def _tl_toggle_kf(self):
        if self._land() != 'timelapse_finish' or not self._mine():
            return
        cur = self._tl_frame()
        kfs = timelapse.clean_keyframes(self.ui_vals.get('keyframes'))
        self._before_edit('keyframes')
        if any(kf['frame'] == cur for kf in kfs):
            kfs = [kf for kf in kfs if kf['frame'] != cur]
        else:
            fp = timelapse.resolve_frame_params(self.ui_vals, cur, self.tl_slider.maximum() + 1)
            vals = {k: float(fp[k]) for k in timelapse.GRADE_KEYS}
            kfs.append({'frame': cur, 'vals': vals})
            kfs = timelapse.clean_keyframes(kfs)
        self.ui_vals['keyframes'] = kfs
        self._refresh_tl_ui()
        self._request_preview()

    def _tl_jump_kf(self, delta):
        kfs = [kf['frame'] for kf in timelapse.clean_keyframes(self.ui_vals.get('keyframes'))]
        if not kfs:
            return
        cur = self._tl_frame()
        if delta > 0:
            nxt = next((x for x in kfs if x > cur), kfs[0])
        else:
            nxt = next((x for x in reversed(kfs) if x < cur), kfs[-1])
        self.tl_slider.setValue(nxt)

    def _refresh_tl_ui(self):
        on = bool(self.proj) and self.rail.current == 5 and self._land() == 'timelapse_finish'
        self.tl_bar.setVisible(on)
        if not on:
            return
        prev = self.preview.prev if self.preview and self.preview.stage == 'timelapse_finish' else None
        n = getattr(prev, 'frame_count', 0)
        if n > 0 and self.tl_slider.maximum() != n - 1:
            self.tl_slider.blockSignals(True)
            self.tl_slider.setRange(0, n - 1)
            if self.tl_slider.value() == 0:
                self.tl_slider.setValue(n // 2)
            self.tl_slider.blockSignals(False)
            self._tl_sync_rows()
            self._request_preview()                     # the first request was sent before the slider had its frames
        cur = self._tl_frame()
        kfs = timelapse.clean_keyframes(self.ui_vals.get('keyframes'))
        kf_frames = [kf['frame'] for kf in kfs]
        on_kf = cur in kf_frames
        self.b_kf_add.setText(tr('Xoá mốc') if on_kf else tr('+ Mốc'))
        self.b_kf_prev.setEnabled(bool(kfs))
        self.b_kf_next.setEnabled(bool(kfs))
        self.tl_kf_lbl.setText(tr('{n} mốc').format(n=len(kfs)) if kfs else '')
        if prev is not None and n > 0:
            fm = prev.frame_info(cur)
            t_str = (fm.get('date') or '').split(' ')[-1]
            exp = fm.get('exp') or 0
            e_str = f'{exp:g}s' if exp >= 1 else (f'1/{round(1 / exp)}s' if exp > 0 else '')
            i_str = f"ISO {fm['iso']}" if fm.get('iso') else ''
            out = '' if cur not in prev.gone(self.ui_vals) else tr('bỏ bằng tay, không vào video') if cur in timelapse.clean_cut(self.ui_vals.get('cut')) else tr('sương, không vào video')
            parts = [tr('Khung {i}/{n}').format(i=cur + 1, n=n), out or t_str, *(() if out else (e_str, i_str))]
            self.tl_info.setText(' · '.join(x for x in parts if x))
            df = prev.curves(self.ui_vals)
            self._tl_has_hg = bool(df.get('has_hg'))
            q = self.land.get('timelapse_finish')
            if q and q.df_plot is not None:
                q.df_plot.set_data(df['raw_curve'], df['final_curve'], df['steps'], kf_frames, cur)
            if q and q.fog_note is not None:
                self._tl_fog_note(prev)
                self._tl_cut_note(n, cur)
            if q and q.hg_note is not None:
                q.hg_note.setVisible(q.group.checkedId() == 1 and self._tl_has_hg)
        else:
            self.tl_info.setText('')

    def _hist_bar(self):
        w = QFrame()
        w.setObjectName('histBar')
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 8, 0)
        h.setSpacing(8)
        self.hist = Histogram()
        h.addWidget(self.hist, 1)
        self.b_clip = QPushButton(tr('Báo cháy'))
        self.b_clip.setCheckable(True)
        self.b_clip.setToolTip(tr('Tô đỏ điểm cháy sáng (≥254) và tô lam điểm chết đen (≤1) trên ảnh xem trước (phím J). Không ảnh hưởng ảnh xuất.'))
        self.b_clip.setAccessibleName(tr('Báo cháy sáng và chết đen'))
        self.b_clip.toggled.connect(self.viewer.set_clip)
        self.b_blotch = QPushButton(tr('Soi loang'))
        self.b_blotch.setCheckable(True)
        self.b_blotch.setToolTip(tr('Phóng đại chênh lệch màu để tìm chỗ loang, vệt ghép, góc ám màu (phím L). Chỗ xám là đúng màu chung của ảnh. Không ảnh hưởng ảnh xuất.'))
        self.b_blotch.toggled.connect(self.viewer.set_blotch)
        self.b_clip.toggled.connect(lambda on: on and self.b_blotch.setChecked(False))          # one way of looking at a time
        self.b_blotch.toggled.connect(lambda on: on and self.b_clip.setChecked(False))
        h.addWidget(self.b_blotch, 0, Qt.AlignmentFlag.AlignVCenter)
        h.addWidget(self.b_clip, 0, Qt.AlignmentFlag.AlignVCenter)
        v = settings().value('hist_log', False)
        log_on = v in (True, 'true', 'True', 1, '1')
        box, self.h_scale = seg(['Log', tr('Tuyến tính')], checked=0 if log_on else 1)
        fm = QFontMetrics(theme.font(13, QFont.Weight.DemiBold))
        for b, tip in zip(self.h_scale.buttons(), (tr('Thang logarit: dễ thấy vùng mờ và sao yếu'),
                                                   tr('Thang tuyến tính: đúng tỉ lệ số điểm ảnh'))):
            b.setToolTip(tip)
            b.setStyleSheet(f'padding: 0 10px; min-width: {fm.horizontalAdvance(b.text()) + 6}px;')     # room for the bold, chosen state
        self.h_scale.idClicked.connect(self._set_hist_scale)
        self.hist.set_log(log_on)
        h.addWidget(box, 0, Qt.AlignmentFlag.AlignVCenter)
        return w

    def _set_hist_scale(self, i):
        on = i == 0
        self.hist.set_log(on)
        settings().setValue('hist_log', on)

    def _set_probe(self, info):
        if info is None:
            self.v_probe.clear()
            self.v_probe.hide()
            return
        x, y, r, g, b = info
        self.v_probe.setText(tr('{x}, {y} · R {r} G {g} B {b} (xem trước 8 bit)').format(x=x, y=y, r=r, g=g, b=b))
        self.v_probe.show()

    def _sync_view_bars(self):
        has_img = self.viewer.after is not None
        self.view_bar.setVisible(has_img and not (self._area and self._area.open))
        self.hist_bar.setVisible(has_img and self.hist.h is not None)

    def _log_panel(self):
        w = QWidget()
        w.setObjectName('logPanel')
        v = QVBoxLayout(w)
        v.setContentsMargins(8, 4, 8, 4)
        v.setSpacing(4)
        top = QHBoxLayout()
        self.b_log = QToolButton()
        self.b_log.setText(tr('▸ Nhật ký'))
        self.b_log.setCheckable(True)
        self.b_log.setAccessibleName(tr('Mở rộng nhật ký'))
        self.b_log.setStyleSheet(f"QToolButton{{border:none;color:{C['label2']};padding:4px}}")
        self.b_log.toggled.connect(self._toggle_log)
        top.addWidget(self.b_log)
        self.log_last = ElidedLabel('', 'caption')
        top.addWidget(self.log_last, 1)
        v.addLayout(top)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setFont(theme.font(11, family=theme.MONO))
        self.log.setMaximumBlockCount(5000)
        self.log.setFixedHeight(180)
        self.log.hide()
        v.addWidget(self.log)
        return w

    def _set_log_last(self, line):
        self.log_last.setText(_log_summary(line))

    def _toggle_log(self, on):
        self.log.setVisible(on)
        self.b_log.setText(('▾' if on else '▸') + tr(' Nhật ký'))
        self.log_last.setVisible(not on)

    def _menus(self):
        mb = self.menuBar()

        def act(menu, text, fn, key=None):
            a = QAction(text, self)
            if key:
                a.setShortcut(QKeySequence(key))
            a.triggered.connect(fn)
            menu.addAction(a)
            return a
        m = mb.addMenu(tr('&Tệp'))
        act(m, tr('Dự án mới…'), lambda: self.rail.select(1), 'Ctrl+N')
        act(m, tr('Mở dự án…'), self.open_dialog, 'Ctrl+O')
        act(m, tr('Mở thư mục dự án'), lambda: self.proj and QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.proj.root))))
        act(m, tr('Xoá dự án…'), lambda: self.delete_project())
        m.addSeparator()
        act(m, tr('Xuất ảnh'), lambda: self.rail.select(6), 'Ctrl+E')
        m.addSeparator()
        act(m, tr('Thoát'), self.close, 'Ctrl+Q' if MAC else 'Alt+F4').setMenuRole(QAction.MenuRole.QuitRole)
        m = mb.addMenu(tr('&Sửa'))
        act(m, tr('Hoàn tác'), self.undo, 'Ctrl+Z')
        act(m, tr('Làm lại'), self.redo, 'Ctrl+Shift+Z' if MAC else 'Ctrl+Y')
        act(m, tr('Về mặc định'), self._defaults)
        m = mb.addMenu(tr('&Xem'))
        self._step_acts = {i: act(m, STEPS[i], lambda _=False, i=i: self.rail.select(i)) for i in (0, 1, 3, 2, 5, 6)}
        act(m, tr('Bước tiếp theo'), self.go_next, 'Alt+Right')
        m.addSeparator()
        self._extra_acts = {i: act(m, STEPS[i].replace('&', '&&'), lambda _=False, i=i: self.rail.select(i)) for i in (2, 4)}
        m.addSeparator()
        act(m, tr('Vừa khung'), self.viewer.fit, 'Ctrl+0')
        act(m, tr('Xem 100%'), self.view_actual, 'Ctrl+1')
        act(m, tr('So sánh trước / sau'), lambda: self.b_split.toggle(), 'Ctrl+D')
        act(m, tr('Báo cháy / chết đen'), self.b_clip.toggle, 'J')
        act(m, tr('Soi loang màu'), self.b_blotch.toggle, 'L')
        act(m, tr('Cắt khung ảnh'), self.start_crop, 'C')
        act(m, tr('Cân theo chân trời'), self._start_level, 'G')
        act(m, tr('Thu gọn / mở rộng thanh bước'), self._toggle_rail_compact, 'Ctrl+B')
        act(m, tr('Ẩn/hiện bảng điều khiển'), lambda: self.side.setVisible(not self.side.isVisible()), 'Ctrl+I')
        act(m, tr('Ẩn/hiện nhật ký'), lambda: self.b_log.toggle(), 'Ctrl+L')
        m.addSeparator()
        lm = m.addMenu('Ngôn ngữ / &Language' if i18n.LANG == 'vi' else '&Language / Ngôn ngữ')     # both: readable for either reader
        self.lang_group = QActionGroup(self)
        for k, name in i18n.LANGS.items():
            a = act(lm, name, lambda _=False, k=k: self.set_language(k))
            a.setCheckable(True)
            a.setChecked(k == i18n.LANG)
            self.lang_group.addAction(a)
        m = mb.addMenu(tr('&Chạy'))
        act(m, tr('Chạy tất cả'), lambda: self.start_run(), 'F5')
        act(m, tr('Dừng'), self.stop_run, 'Shift+F5')
        act(m, tr('Lưu và xuất'), self.apply_finish, 'Ctrl+R')
        m = mb.addMenu(tr('Trợ &giúp'))
        act(m, tr('Kiểm tra công cụ (danh mục sao, FFmpeg…)'), self.check_tools)
        act(m, tr('Model AI tải thêm…'), self.models.show)
        m.addSeparator()
        act(m, tr('Kiểm tra bản mới…'), self.check_update)
        a = act(m, tr('Tự kiểm tra bản mới khi mở app'), lambda on: settings().setValue('auto_update', on))
        a.setCheckable(True)
        a.setChecked(wanted())
        m.addSeparator()
        if donate.enabled():
            act(m, tr('Ủng hộ tác giả…'), lambda: self.donate_card.open(pin=True))
        act(m, tr('Giới thiệu {APP_NAME}').format(APP_NAME=APP_NAME), self.about).setMenuRole(QAction.MenuRole.AboutRole)

    def set_language(self, lang):
        """Kept for the next start; the tables of sliders and steps are built once, so the change needs a restart."""
        i18n.save(lang)
        if lang == i18n.LANG:
            return
        if self.proc or self.stars.job or self.models.coming or getattr(self, '_stack_busy', False):         # never cut a run or a download short
            return self.say(tr('Đã lưu. Ngôn ngữ mới dùng từ lần mở app sau.', lang))
        m = QMessageBox(self)                    # in the language just chosen
        m.setWindowTitle(APP_NAME)
        m.setText(tr('Khởi động lại để đổi ngôn ngữ?', lang))
        m.setInformativeText(tr('App sẽ đóng và mở lại ngay, dự án đang mở vẫn giữ nguyên.', lang))
        now = m.addButton(tr('Khởi động lại', lang), QMessageBox.ButtonRole.AcceptRole)
        later = m.addButton(tr('Để sau', lang), QMessageBox.ButtonRole.RejectRole)
        m.setDefaultButton(now)
        m.setEscapeButton(later)
        m.exec()
        if m.clickedButton() is now:
            self.restart = self.close()
        else:
            self.say(tr('Đã lưu. Ngôn ngữ mới dùng từ lần mở app sau.', lang))

    def check_update(self):
        self.say(tr('Đang kiểm tra bản mới…'))
        self.updates.ask(loud=True)

    def _update_told(self, text, asked):
        """The box is on the project page: go there for someone who asked, only mention it to someone at work elsewhere."""
        if asked and self.updates.rel:
            self.rail.select(0)
        if asked or self.rail.current != 0:
            self.say(text)

    def install_update(self):
        """Close the app and let setup take over; main() starts it once this window is gone."""
        if self.proc or self.stars.job or self.models.coming or getattr(self, '_stack_busy', False):         # never cut a run or a download short
            return self.say(tr('App đang chạy dở việc khác. Xong rồi bấm lại để cài bản mới.'))
        cmd = self.updates.setup(self.proj.root if self.proj else None)
        if cmd and self.close():
            self.setup = cmd

    def donate(self):
        self.donate_card.toggle()

    def about(self):
        d = About(self)
        d.exec()
        if d.give:
            self.donate_card.open(pin=True)

    # ---------- step switching / viewer content
    def _on_step(self, i):
        # the import table needs more room; minimum widths keep the splitter from squeezing the step rail
        if self.stack.currentIndex() == 5 and i != 5:
            self.end_area(True)                          # strokes are work: they stay, and Ctrl+Z takes them back
            self._commit_finish()
        self._export_live = False
        self.stack.setMinimumWidth(440 if i == 1 else 300)
        self.stack.setCurrentIndex(i)
        QTimer.singleShot(0, self._fit_panel)
        if i != 1:
            self.i_land.leave()
        if i != 2:
            if self._wide is not None:
                self.end_crop(False)
            self._leave_photos()
            self._bar_shows()
            self.viewer.spot = None
            self.viewer.set_busy('')
            self.q_land.leave()
            self.viewer.set_turn(False)
        if i != 5:
            self.end_crop(False)
            self.end_dust(False)
            self.end_pick()
            self._tl_stop_play()
        self.b_crop.setVisible(i == 5)
        self.b_dust.setVisible(i == 5)
        self.b_split.setEnabled(i == 5)
        if i != 5:
            self.b_split.setChecked(False)
        self.refresh_step(i)
        self._refresh_tl_ui()
        self._show_next()

    def _has(self, stage):
        return bool(self.proj) and any(x['stage'] == stage for x in self.proj.data['pipeline'])

    def _is_pano(self):
        return self._has('pano') or self._has('pano_align')

    def _land(self):
        """the finish stage of this project when it develops sky and land apart, else None"""
        return next((k for k in LAND if self._has(k)), None)

    def _finish_stage(self):
        return self._land() or 'finish'

    def _export_stage(self):
        return 'timelapse_export' if self._has('timelapse_export') else 'export'

    # ---------- the way to the next step
    def _ready_to_edit(self):
        """every step before the sliders is done, so the pages after the run page have something to show"""
        rows = self.proj.status()
        try:
            rows = rows[:self.proj.index_of(self._finish_stage())]
        except KeyError:
            pass
        return all(r[1] == 'done' for r in rows)

    def _show_steps(self):
        """The rail lists only what this project needs; the other pages open from the View menu, or when there is a reason to."""
        pano = bool(self.proj) and self._is_pano()         # its framing is a choice only the user can make
        self.rail.set_order((0, 1, 3, 2, 5, 6) if pano else (0, 1, 3, 5, 6))
        for i, a in self._step_acts.items():
            k = self.rail.order.index(i) + 1 if i in self.rail.order else 0
            a.setText((f'{k}  ' if k else '') + STEPS[i].replace('&', '&&'))        # a single & would mark a shortcut letter
            a.setShortcut(QKeySequence(f'Ctrl+Alt+{k}' if k else ''))
        for i, a in self._extra_acts.items():
            a.setVisible(i not in self.rail.order)
            a.setEnabled(bool(self.proj) and (i != 4 or not (self._land() or self.rail.states[4] == 'off')))
        self._step_acts[2].setVisible(pano)

    def _next_step(self, ready):
        """index of the page after this one, or None"""
        i = self.rail.current
        if not self.proj or i in (1, 6):            # the import page ends with its own button: it makes the project
            return None
        if i not in self.rail.order:                # a page opened from the menu: back to where it belongs
            return 3
        if i == 0:
            return 3
        n = self.rail.order[self.rail.order.index(i) + 1]
        return 6 if n == 5 and self.rail.states[5] == 'off' else n

    def _show_next(self):
        ready = bool(self.proj) and self._ready_to_edit()
        n = self._next_step(ready)
        framing = bool(self.proj) and self.rail.current == 2 and self._has('pano_align')
        fin = bool(self.proj) and self.rail.current == 5 and self._has(self._finish_stage())
        self.n_bar.setVisible(n is not None or framing or fin)
        self.f_status.setVisible(fin)
        self.f_edit_bar.setVisible(fin)
        self.b_apply.setVisible(fin)
        self.w_info.setVisible(framing)
        self.w_foot.setVisible(framing)
        self.n_note.setVisible(not fin and not framing)
        self._n_stretch.setVisible(fin or framing)
        self.b_next.setVisible(n is not None)
        back = self.rail.current not in self.rail.order
        open_ = n is not None and (self.rail.current != 3 or (ready and self.proc is None))
        if n is not None:
            self.b_next.setText(tr('Về trang Chạy') if back else tr('Tiếp: {p0}').format(p0=STEPS[n]))
            self.b_next.setToolTip('' if back else tr('Chỉ sang trang Xuất ảnh (Alt+→). Muốn ghi các chỉnh sửa vào ảnh thì bấm "Lưu và xuất".')
                                   if fin else tr('Sang bước tiếp theo (Alt+→)'))
        self.b_next.setEnabled(open_)
        self.n_note.setText('' if open_ or n is None else tr('Đang chạy, xong thì sang được bước sau.') if self.proc else
                            tr('Chạy xong thì sang được bước sau.'))
        # at most one primary button per screen: the page's own active action wins, else Run all, else Next
        done = bool(self.proj) and self.proc is None and all(r[1] == 'done' for r in self.proj.status())
        cropping = self.viewer.crop is not None or self.viewer.line is not None or self.viewer.ink is not None
        w_main = framing and self.w_apply.isEnabled() and self.proc is None and not cropping
        dusting = self.viewer.dust is not None
        f_main = fin and self.b_apply.isEnabled() and self.proc is None and not cropping and not dusting
        e_can = bool(self.proj) and self.proc is None and bool(self._export_formats())
        e_main = self.rail.current == 6 and e_can
        _set_main(self.w_apply, w_main)
        _set_main(self.b_apply, f_main)
        self.b_export.setEnabled(e_can)
        _set_main(self.b_export, e_main)
        _set_main(self.b_crop_ok, self.viewer.crop is not None)
        _set_main(self.b_dust_ok, dusting)
        own = self.rail.current in (0, 1) or w_main or f_main or e_main or cropping or dusting
        _set_main(self.b_next, open_ and ready and done and not own and not back)
        for b in self._run_btns:
            _set_main(b, bool(self.proj) and self.proc is None and not done and not own)

    def go_next(self):
        n = self._next_step(bool(self.proj) and self._ready_to_edit())
        if n is not None and self.b_next.isEnabled():
            self.rail.select(n)

    def _fit_panel(self):
        """Widen the panel to what the page needs at this computer's font size; pages do not scroll sideways."""
        page = self.stack.currentWidget()
        page = self.q_scroll if self.stack.currentIndex() == 2 else page
        if self.stack.currentIndex() != 1 and isinstance(page, QScrollArea):
            need = page.widget().minimumSizeHint().width() + page.verticalScrollBar().sizeHint().width()
            self.stack.setMinimumWidth(min(max(300, need), 460))

    def refresh_step(self, i=None):
        i = self.rail.current if i is None else i
        if self.proj is None and i not in (0, 1):
            self._show(None, tr('Mở hoặc tạo dự án để xem ảnh'))
            return
        if i == 0:
            self._fill_recent()
            self.b_delete.setVisible(self.proj is not None)
            self.b_clean.setVisible(self.proj is not None)
            img = self._latest_preview() if self.proj else None
            self._show(img, self._preview_caption(tr('Ảnh mới nhất của dự án')) if img else
                       tr('Chưa có ảnh') if self.proj else tr('Kéo thư mục ảnh hoặc file ảnh vào đây để bắt đầu,\nhoặc mở một dự án ở bảng bên phải'))
            if self.proj:
                rows = self.proj.status()
                done = sum(r[1] == 'done' for r in rows)
                self.p_info.setText(tr('{p0} · {done}/{p2} bước xong').format(p0=self.proj.data["name"], done=done, p2=len(rows)))
                self.p_info.setToolTip(str(self.proj.root))
        elif i == 1:
            self.i_now.setText(tr('Đang mở dự án "{p0}". Phần dưới để tạo một dự án khác.').format(p0=self.proj.data["name"]) if self.proj else '')
            self.i_now.setVisible(self.proj is not None)
            v = self._import_view if self.scan_result else None
            if self._many():
                self._stack_selected()
            elif v:
                self._show(v[0], v[1], rgb=v[2])
            else:
                self._show(None, self._import_hint())
            self._enter_land_import()
        elif i == 2:
            self._fill_qc()
        elif i == 3:
            self._fill_run()
            img = self._latest_preview()
            self._show(img, self._preview_caption(tr('Chưa có bước nào xong')) if img else tr('Chưa có bước nào xong'))
        elif i == 4:
            self._fill_color()
        elif i == 5:
            self._enter_finish()
        elif i == 6:
            self._fill_export()

    def _show(self, img, caption='', rgb=None, before=None, hist=True, keep=False):
        if isinstance(img, QImage) or img is None:
            self.viewer.empty_text = caption if img is None else self.viewer.empty_text
            self.viewer.set_images(img, before, keep_view=keep)
        self._caption(caption)
        if not hist:
            self.hist.set_image(None)
        elif rgb is not None:
            self.hist.set_image(rgb)
        elif img is not None:
            self.hist.set_image(_qimage_rgb(img))
        else:
            self.hist.set_image(None)
        self._sync_view_bars()

    def _caption(self, text):
        self.v_caption.setText(text)
        self.v_caption.setToolTip(text)

    def _stage_dir(self, name):
        if not self.proj:
            return None
        try:
            return self.proj.root / 'cache' / self.proj.stage_id(self.proj.index_of(name))
        except KeyError:
            return None

    def _art(self, name, offset=0):
        try:
            i = self.proj.index_of(name) + offset
        except KeyError:
            return None
        rec = self.proj.data['state'].get(self.proj.stage_id(i), {})
        return rec.get('art') if rec.get('status') == 'done' else None

    def _latest_preview(self):
        self._preview_sid = None
        for sid, s, *_ in reversed(self.proj.status()):
            f = self.proj.root / 'cache' / sid / 'preview.jpg'
            if s == 'done' and f.exists():
                self._preview_sid = sid
                return load_qimage(f)
        for f in self._outputs():               # the step files are gone, the exported picture is still there
            if f.endswith('_preview.jpg'):
                self._preview_sid = 'out'
                return load_qimage(f)
        return None

    def _outputs(self):
        """exported files of the last run that still exist"""
        try:
            est = self._export_stage()
            rec = self.proj.data['state'].get(self.proj.stage_id(self.proj.index_of(est)), {})
        except KeyError:
            return []
        return [o for o in (rec.get('art') or {}).get('outputs') or [] if Path(o).exists()]

    def _preview_caption(self, fallback):
        sid = getattr(self, '_preview_sid', None)
        if sid == 'out':
            return tr('Ảnh đã xuất lần trước')
        return tr('Sau bước {p0}: {p1}').format(p0=int(sid[:2]) + 1, p1=STAGE_NAMES.get(sid[3:], sid[3:])) if sid else fallback

    def _gone_text(self):
        """why the sliders or steps are not available, and how long getting them back takes"""
        gone = self.proj.missing()
        secs = sum(float(r[2] or 0) for r in self.proj.status() if r[0] in gone and r[0][3:] not in ('export', 'timelapse_export'))
        kept = tr(' Ảnh đã xuất vẫn còn.') if self._outputs() else ''
        return (tr('Tệp trung gian của {p0} bước không còn trong thư mục dự án.{kept} Bấm "Chạy tất cả" để tạo lại').format(p0=len(gone), kept=kept)
                + (tr(', lần trước mất khoảng {p0}.').format(p0=_dur(secs)) if secs >= 1 else '.'))

    def update_rail(self, running_sid=None):
        if not self.proj:
            return
        self.proj = Project(self.proj.root)
        gone = self.proj.missing()
        rows = {sid: (s, sec, err) for sid, s, sec, err in self.proj.status()}
        stages = [s['stage'] for s in self.proj.data['pipeline']]

        def agg(names):
            sids = [self.proj.stage_id(i) for i, s in enumerate(stages) if s in names]
            if not sids:
                return 'off', ''
            if running_sid in sids:
                return 'running', tr('đang chạy · {p0}').format(p0=STAGE_NAMES.get(running_sid[3:], running_sid))
            st = [rows[x][0] for x in sids]
            if 'FAILED' in st:
                return 'failed', tr('lỗi, xem trang Chạy')
            if all(x == 'done' for x in st):
                secs = sum(float(rows[x][1] or 0) for x in sids)
                return 'done', _dur(secs) if secs >= 1 else tr('xong')
            if 'stale' in st:
                return 'stale', tr('mất tệp trung gian') if gone & set(sids) else tr('đã đổi, cần chạy lại')
            return 'todo', ''
        self.rail.set_state(0, 'done', self.proj.data['name'][:28])
        self.rail.set_state(1, 'done' if stages[0] in ('stack_dwarf', 'stack_camera', 'pano', 'pano_align', 'star_trails', 'timelapse_prep', 'load') else 'todo', tr('đã nhập'))
        self.rail.set_state(2, *agg({'stack_dwarf', 'combine', 'load', 'pano', 'pano_align', 'pano_view', 'mw_split', 'star_trails', 'timelapse_prep'}))
        allst = [r[0] for r in rows.values()]
        if running_sid:
            self.rail.set_state(3, 'running', tr('{p0}/{p1} bước').format(p0=self._run_done, p1=self._run_total))
        elif 'FAILED' in allst:
            self.rail.set_state(3, 'failed', tr('lỗi, bấm để xem'))
        elif all(x == 'done' for x in allst):
            self.rail.set_state(3, 'done', tr('tất cả đã xong'))
        else:
            n = sum(x == 'done' for x in allst)
            self.rail.set_state(3, 'todo', tr('{n}/{p1} bước xong').format(n=n, p1=len(allst)))
        self.rail.set_state(4, *agg({'bge', 'solve', 'spcc', 'flatten_bg'}))
        self.rail.set_state(5, *agg({'finish', *LAND}))
        self.rail.set_state(6, *agg({'export', 'timelapse_export'}))
        self._show_steps()
        self._show_next()

    def dragEnterEvent(self, e):
        if self.proc is None and e.mimeData().hasUrls() and e.mimeData().urls()[0].isLocalFile():
            e.acceptProposedAction()

    def dropEvent(self, e):
        paths = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        fits = [f for f in paths if Path(f).is_file() and Path(f).suffix.lower() in scan.FITS_EXT]
        if len(fits) > 1:
            self.rail.select(1)
            self._set_import_mode(0, rescan=False)
            self._open_many(fits)
        else:
            self.import_path(paths[0])
        e.acceptProposedAction()

    # ---------- misc
    def check_tools(self):
        from .. import tools
        cfg = tools.load()
        bad = []
        self.log.appendPlainText(tr('Kiểm tra công cụ:'))
        for k, v, ok, _ in tools.check(cfg):
            name = TOOL_NAMES.get(k, k)
            if not ok:
                bad.append(name)
            elif k == 'gaia_photo_catalog':
                n = len(list(Path(v).glob('*_xpsamp_*.dat')))
                name += tr(' (có {n}/48 vùng trời, vùng khác cân màu bằng PCC)').format(n=n)
            elif v is None:
                name += tr(' (không có, không bắt buộc)')
            self.log.appendPlainText(f"  {'✓' if ok else tr('✕ THIẾU')}  {name}" + (f'  —  {v}' if v else ''))
        if self.stars.missing:
            self.rail.select(0)                 # where the download is
        self.say(tr('Thiếu công cụ: ') + ', '.join(bad) if bad else tr('Đủ công cụ, sẵn sàng chạy'), error=bool(bad))
        if not self.b_log.isChecked():
            self.b_log.toggle()
        QTimer.singleShot(0, lambda: self.log.verticalScrollBar().setValue(self.log.verticalScrollBar().maximum()))

    def say(self, msg, error=False):
        self.h_status.setText(msg)
        self.log.appendPlainText(('!! ' if error else '') + msg)

    def _keep(self, w, writes=False):
        if getattr(self, '_closing', False):    # an answer that comes in while the window closes starts nothing new
            return
        if writes or (getattr(self, '_stack_busy', False) and isinstance(w, Worker)
                      and getattr(w.fn, '__name__', '') == 'export'):
            w.writes = True
        self._workers.append(w)
        w.finished.connect(lambda: self._workers.remove(w) if w in self._workers else None)
        w.start()

    def _wait_workers(self):
        """Wait for file-writing threads to finish intact; stop read-only threads and wait so Qt never aborts."""
        writing = [w for w in list(self._workers) if getattr(w, 'writes', False)]
        reading = [w for w in list(self._workers) if w not in writing]
        for w in reading:
            if hasattr(w, 'stop'):
                w.stop()
            w.requestInterruption()
        for w in writing:
            while w.isRunning():
                w.wait(50)
                QApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
            QApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
        for w in reading:
            if w.isRunning():
                w.wait()
        for w in list(self._workers):
            if not w.isRunning():
                self._workers.remove(w)

    def closeEvent(self, e):
        if self.proc:
            m = QMessageBox(self)
            m.setWindowTitle(APP_NAME)
            m.setText(tr('Dự án đang chạy. Dừng và đóng app?'))
            m.setInformativeText(tr('Bước đang chạy dở sẽ phải chạy lại từ đầu lần sau. Các bước đã xong vẫn giữ.'))
            stop = m.addButton(tr('Dừng và đóng'), QMessageBox.ButtonRole.DestructiveRole)
            keep = m.addButton(tr('Chạy tiếp'), QMessageBox.ButtonRole.RejectRole)
            m.setDefaultButton(keep)
            m.setEscapeButton(keep)
            m.exec()
            if m.clickedButton() is not stop:
                return e.ignore()
            if self.proc:                       # it may have finished while the question was open
                proc = self.proc
                self.stop_run()
                proc.waitForFinished(5000)
                self.proc = None
        self._commit_finish()
        self._tl_stop_play()
        self._stop_preview()
        self._release_pano_align()
        for d in (self.stars, self.updates):
            d.stop()
        self.models.close()
        for d in (self.stars, self.updates):    # at most 30 s, the network call; what was fetched stays
            if d.job:
                d.job.wait()
        self.models.wait()
        self._closing = True
        self._wait_workers()
        super().closeEvent(e)

    def _set_rail_compact(self, compact):
        self.rail.compact = bool(compact)
        w = 56 if self.rail.compact else 208
        self.rail.setMinimumWidth(w)
        self.rail.setMaximumWidth(56 if self.rail.compact else 16777215)
        sizes = self.split.sizes()
        if len(sizes) == 3:
            delta = w - sizes[0]
            sizes[0] = w
            sizes[1] = max(300, sizes[1] - delta)
            self.split.setSizes(sizes)
        self.rail.update()

    def _toggle_rail_compact(self):
        self._rail_pinned = not self.rail.compact
        self._set_rail_compact(self._rail_pinned)

    def showEvent(self, e):
        super().showEvent(e)
        if not getattr(self, '_sized', False):
            self._sized = True
            self._rail_pinned = None
            self.rail.compact = self.width() < 1100
            r = 56 if self.rail.compact else 208
            self.rail.setMinimumWidth(r)
            self.rail.setMaximumWidth(56 if self.rail.compact else 16777215)
            p = 460 if self.rail.current == 1 else 340
            self.split.setSizes([r, max(300, self.width() - r - p), p])

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if not getattr(self, '_sized', False):
            return
        if getattr(self, '_rail_pinned', None) is not None:
            return
        compact = self.width() < 1100
        if compact != self.rail.compact:
            self._set_rail_compact(compact)


def catch_errors(w):
    """Qt ends the whole app on an error in a button or slider handler, without a word. Note it in the log and go on."""
    import traceback

    def hook(kind, e, tb):
        sys.__excepthook__(kind, e, tb) if sys.stderr else None
        try:
            for line in ''.join(traceback.format_exception(kind, e, tb)).splitlines():
                w.log.appendPlainText(line)
            w.say(tr('App gặp lỗi ở thao tác vừa rồi ({p0}: {e}). Chi tiết nằm trong Nhật ký.').format(p0=kind.__name__, e=e))
        except Exception:  # noqa: BLE001
            pass
    sys.excepthook = hook


def _greet_version(w):
    """After an update: say that it worked, and drop the setup file."""
    s = settings()
    was = str(s.value('version', '') or '')
    if was == __version__:
        return
    s.setValue('version', __version__)
    try:
        newer = bool(was) and updates.number(was) < updates.number(__version__)
    except ValueError:
        newer = False
    if newer:
        updates.tidy()
        w.say(tr('Đã cập nhật lên bản {v}').format(v=__version__))


def main(argv=None, run=False):
    argv = sys.argv if argv is None else argv
    os.environ.setdefault('QT_ENABLE_HIGHDPI_SCALING', '1')
    screen.tell_mac()
    app = QApplication(argv)
    if MAC:                             # the title bar and the system's own windows dark, like the app
        app.styleHints().setColorScheme(Qt.ColorScheme.Dark)
    app.setApplicationName(APP_NAME)
    app.setWindowIcon(QIcon(ICON))
    if sys.platform == 'win32':         # its own taskbar button and icon instead of Python's
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('SkyRadar.AstroStudio')
    elif not MAC:                       # Linux finds the icon and the name of the window by this
        app.setDesktopFileName('vn.skyradar.astrostudio')
    theme.apply(app)
    w = MainWindow()
    catch_errors(w)
    if len(argv) > 1 and Path(argv[1], 'project.json').exists():
        w.open_project(argv[1])
        if run:
            QTimer.singleShot(800, lambda: (w.rail.select(3), w.start_run()))
    scr = app.primaryScreen().availableGeometry()
    if scr.width() < 1600 or scr.height() < 1000:
        w.showMaximized()
    else:
        w.resize(min(1600, int(scr.width() * 0.9)), min(1000, int(scr.height() * 0.9)))
        w.show()
    if updates.BUNDLE:                  # run from the source code: git brings the newer version
        updates.mark_open()
        _greet_version(w)
        if wanted():
            w.updates.ask()
    code = app.exec()
    if w.setup:
        try:
            updates.start(w.setup)
        except OSError as e:
            QMessageBox.critical(None, APP_NAME, tr('Windows không cho mở tệp cài ({e}). Mở lại app rồi thử lại, hoặc tải bộ cài ở {p0}').format(
                e=e, p0=updates.PAGE))
    elif w.restart:
        again = [str(w.proj.root)] if w.proj else []
        if MAC and updates.BUNDLE:                    # <name>.app/Contents/Resources: a bare Python would show itself in the Dock
            QProcess.startDetached('/usr/bin/open', ['-n', str(updates.BUNDLE.parent.parent), '--args', *again])
        elif os.environ.get('APPIMAGE'):              # one file, unpacked only while it runs: this process takes that away with it
            QProcess.startDetached(os.environ['APPIMAGE'], again)
        else:
            QProcess.startDetached(sys.executable, ['-s', '-m', 'astrostudio', 'gui', *again], str(PKG_ROOT))
    return code


if __name__ == '__main__':
    raise SystemExit(main())
