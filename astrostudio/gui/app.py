"""SkyRadar Astro Studio main window: step rail | image viewer + histogram | step panel, with a collapsible log.
Layout, colours and states follow docs/design-v0.2.md."""
import json
import math
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

from PyQt6.QtCore import QProcess, QProcessEnvironment, QSettings, Qt, QThread, QTimer, pyqtSignal
from PyQt6.QtGui import QAction, QDesktopServices, QIcon, QImage, QKeySequence, QPixmap
from PyQt6.QtCore import QUrl
from PyQt6.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFrame, QGridLayout,
                             QHBoxLayout, QHeaderView, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow, QMessageBox,
                             QPlainTextEdit, QProgressBar, QPushButton, QScrollArea, QSizePolicy, QSpinBox, QSplitter,
                             QStackedWidget, QTableWidget, QTableWidgetItem, QToolButton, QVBoxLayout, QWidget)

from .. import APP_NAME, SLOGAN, cleanlook, nightscape, presets, scan
from ..project import Project
from . import theme
from .theme import C
from .widgets import HueBands, Histogram, ImageViewer, SliderRow, StepRail, to_qimage

TOOL_NAMES = {'siril_cli': 'Siril', 'cosmic_clarity_script': 'Cosmic Clarity (làm nét, khử nhiễu)',
              'cosmic_clarity_models': 'Mô hình AI của Cosmic Clarity', 'graxpert_script': 'Script GraXpert (dự án cũ)',
              'gaia_astro_catalog': 'Danh mục sao Gaia (định vị, PCC)', 'gaia_photo_catalog': 'Phổ sao Gaia (SPCC)',
              'starnet_exe': 'StarNet2 (tách sao)', 'starnet_weights': 'Trọng số StarNet riêng',
              'graxpert_exe': 'GraXpert (dự án cũ)', 'siril_scripts': 'Thư mục script của Siril'}
LOGO = str(Path(__file__).with_name('logo.png'))
STEPS = ['Dự án', 'Nhập & kiểm dữ liệu', 'QC khung', 'Chạy', 'Màu & nền', 'Hoàn thiện', 'Xuất']
PKG_ROOT = Path(__file__).resolve().parents[2]       # folder that holds the astrostudio package
# typical relative duration of a step on a 24 MP image (first run, before real timings exist)
STAGE_WEIGHT = {'load': 0.2, 'stack_dwarf': 600, 'stack_camera': 300, 'combine': 30, 'bge': 10, 'solve': 20,
                'spcc': 40, 'sharpen': 800, 'denoise': 800, 'starnet': 300, 'finish': 20, 'crop': 5,
                'flatten_bg': 10, 'dustfix': 10, 'devignette': 10, 'export': 10, 'pano': 400, 'pano_finish': 40}
STAGE_NAMES = {'load': 'Nạp ảnh', 'stack_dwarf': 'Stack Dwarf', 'combine': 'Ghép các lô', 'bge': 'Gỡ nền sáng',
               'solve': 'Định vị sao', 'spcc': 'Cân màu theo sao', 'sharpen': 'Làm nét', 'denoise': 'Khử nhiễu',
               'starnet': 'Tách sao', 'flatten_bg': 'San nền', 'finish': 'Hoàn thiện', 'crop': 'Cắt viền', 'dustfix': 'Xoá bụi',
               'devignette': 'Khử tối góc', 'export': 'Xuất ảnh', 'pano': 'Ghép pano', 'pano_finish': 'Hoàn thiện'}


def label(text, kind=None, wrap=False):
    w = QLabel(text)
    if kind:
        w.setObjectName(kind)
    w.setWordWrap(wrap)
    return w


def seg(options, checked=0):
    """Segmented control: exclusive checkable buttons. Returns (widget, QButtonGroup)."""
    box = QWidget()
    h = QHBoxLayout(box)
    h.setContentsMargins(0, 0, 0, 0)
    h.setSpacing(0)
    g = QButtonGroup(box)
    for i, t in enumerate(options):
        b = QPushButton(t)
        b.setObjectName('seg')
        b.setCheckable(True)
        b.setChecked(i == checked)
        g.addButton(b, i)
        h.addWidget(b)
    return box, g


def page(title, subtitle=''):
    """Scrollable right-panel page with a title. Returns (scroll widget, body layout)."""
    body = QWidget()
    v = QVBoxLayout(body)
    v.setContentsMargins(16, 16, 16, 16)
    v.setSpacing(12)
    v.addWidget(label(title, 'title'))
    if subtitle:
        v.addWidget(label(subtitle, 'secondary', wrap=True))
    sc = QScrollArea()
    sc.setWidgetResizable(True)
    sc.setWidget(body)
    sc.setFrameShape(QFrame.Shape.NoFrame)
    sc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    return sc, v


def load_qimage(path):
    if path and Path(path).exists():
        im = QImage(str(path))
        return None if im.isNull() else im
    return None


def recent_projects():
    s = QSettings('AstroStudio', 'AstroStudio')
    return [p for p in (s.value('recent', []) or []) if Path(p, 'project.json').exists()]


def remember_project(root):
    s = QSettings('AstroStudio', 'AstroStudio')
    r = [str(root)] + [p for p in (s.value('recent', []) or []) if p != str(root)]
    s.setValue('recent', r[:10])


# ------------------------------------------------------------------ background helpers
class Worker(QThread):
    done = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, fn, *a):
        super().__init__()
        self.fn, self.a = fn, a

    def run(self):
        try:
            self.done.emit(self.fn(*self.a))
        except Exception as e:  # noqa: BLE001 - shown to the user
            self.failed.emit(f'{type(e).__name__}: {e}')


class PreviewThread(QThread):
    """Loads FinishPreview once, then renders only the latest requested params."""
    ready = pyqtSignal(object, object, int)     # picture, which view it is, ms
    loaded = pyqtSignal(object)                  # before image
    failed = pyqtSignal(str)

    def __init__(self, linear, starless, crops=(), pano=False):
        super().__init__()
        self.paths = (linear, starless)          # a pano has its sky mask in place of the starless image
        self.pano = pano
        self.crops = crops                       # crop steps that follow 'finish', so the preview shows the final frame
        self._params = None
        self._ev = threading.Event()
        self._stop = False
        self.prev = None

    def request(self, params, view='final'):
        self._params = dict(params)
        self._view = view
        self._ev.set()

    def stop(self):
        self._stop = True
        self._ev.set()

    def run(self):
        from ..preview import FinishPreview, PanoPreview
        try:
            self.prev = (PanoPreview if self.pano else FinishPreview)(*self.paths, crops=self.crops)
            before = self.prev.linear_view()
            self.loaded.emit(before)
        except Exception as e:  # noqa: BLE001
            self.failed.emit(f'{type(e).__name__}: {e}')
            return
        while not self._stop:
            if not self._ev.wait(timeout=1.5):
                if not self.pano and self.prev.ha_ref is None:          # idle: measure the Ha / RGB reference now, not on first use
                    try:
                        self.prev.ensure_ref()
                    except Exception as e:  # noqa: BLE001
                        self.failed.emit(f'{type(e).__name__}: {e}')
                        self.prev.ha_ref = {'k': 1.0, 'k_spread': [1.0, 1.0], 'stars': 0,
                                            'b': [0.0, 0.0, 0.0], 'noise': [1e-4] * 3}
                continue
            self._ev.clear()
            if self._stop:
                break
            p, view = self._params, getattr(self, '_view', 'final')
            try:
                final, _ = self.prev.render(p, view)
                self.ready.emit(final, view, self.prev.last_ms)
            except Exception as e:  # noqa: BLE001
                self.failed.emit(f'{type(e).__name__}: {e}')


# ------------------------------------------------------------------ finish slider model
# (key, label, lo, hi, decimals, detail-only, hint)
SLIDERS = [
    # Ánh sáng
    ('exposure', 'Phơi sáng', -2.0, 2.0, 2, False, 'EV: kéo phải sáng hơn'),
    ('contrast', 'Tương phản', -1.0, 1.0, 2, False, ''),
    ('highlights', 'Vùng sáng', -1.0, 1.0, 2, False, 'Kéo trái: cứu lõi cháy sáng'),
    ('shadows', 'Vùng tối', -1.0, 1.0, 2, False, 'Kéo phải: hiện vùng mờ ngoài rìa'),
    ('whites', 'Điểm trắng', -1.0, 1.0, 2, True, ''),
    ('blacks', 'Điểm đen', -1.0, 1.0, 2, True, 'Kéo phải: đen sâu hơn'),
    ('neb_k', 'Kéo giãn đối tượng', 0.05, 1.0, 2, True, 'Độ kéo giãn ảnh tuyến tính ban đầu'),
    ('black_sigma', 'Khoảng điểm đen', 1.0, 20.0, 1, True, 'Tăng để giữ đám bụi tối, tránh nền loang đen'),
    ('sky_target', 'Độ sáng nền trời', 0.0, 0.35, 2, True, '0 = giữ độ sáng tự nhiên'),
    # Màu
    ('temp', 'Nhiệt độ màu', -1.0, 1.0, 2, False, 'Trái: lạnh (lam) · Phải: ấm (vàng)'),
    ('tint_gm', 'Sắc', -1.0, 1.0, 2, False, 'Trái: lục · Phải: hồng tím'),
    ('vibrance', 'Rực màu', -1.0, 1.0, 2, False, 'Tăng màu nhạt nhiều hơn màu đã đậm'),
    ('saturation', 'Bão hoà', -1.0, 1.0, 2, False, ''),
    ('cool', 'Tông nền lạnh', 0.0, 2.0, 2, False, '1 = tông xanh-tím đã duyệt; 0 = trung tính'),
    ('sat', 'Bão hoà vùng đối tượng', 0.5, 4.0, 2, True, ''),
    ('gal_neutral', 'Trung hoà màu thiên hà', 0.0, 1.0, 2, True, ''),
    ('chroma_in', 'Khử nhiễu màu trong đối tượng', 0.0, 8.0, 1, True, ''),
    # Ha và RGB (components.py)
    ('ha_gain', 'Độ mạnh Ha', -1.0, 1.0, 2, False, 'Vùng phát xạ đỏ. Trái hết: bỏ hẳn Ha · Phải hết: gấp 3'),
    ('ha_hue', 'Màu Ha', -1.0, 1.0, 2, False, 'Trái: đỏ cam · Phải: hồng'),
    ('rgb_gain', 'Độ sáng RGB', -1.0, 1.0, 2, False, 'Bụi, tinh vân phản xạ, thân thiên hà. Trái hết: bỏ hẳn · Phải hết: gấp 2'),
    ('rgb_sat', 'Bão hoà RGB', -1.0, 1.0, 2, False, ''),
    ('ha_cut', 'Ngưỡng tách Ha', 0.8, 1.4, 2, True, 'Tăng nếu bụi hay lõi thiên hà bị tính vào Ha'),
    # Tách nền
    ('obj_lift', 'Làm nổi đối tượng', 0.0, 1.0, 2, False, 'Sáng đối tượng, giữ nguyên nền'),
    ('bg_dark', 'Độ tối nền', -1.0, 1.0, 2, False, 'Phải: nền đen hơn · Trái: nền sáng hơn'),
    ('bg_smooth', 'Làm mịn nền', 0.0, 1.0, 2, False, 'Mịn nhiễu ở nền, không chạm đối tượng'),
    ('faint_smooth', 'Làm mịn vùng mờ', 0.0, 1.0, 2, False, 'Xoá hạt lấm tấm ở rìa tinh vân, giữ nguyên vùng sáng'),
    ('bg_keep', 'Giữ màu nền', 0.0, 1.0, 2, True, ''),
    ('mask_blur', 'Độ mềm vùng đối tượng', 2, 60, 0, True, ''),
    ('mask_pow', 'Độ cứng vùng đối tượng', 0.5, 4.0, 2, True, ''),
    # Sao
    ('star_reduce', 'Thu nhỏ sao', 0.0, 1.0, 2, False, 'Co đường kính sao'),
    ('small_keep', 'Giữ sao nhỏ', 0.0, 1.0, 2, False, '0 = dọn sạch sao nhỏ, 1 = giữ nguyên'),
    ('star_scale', 'Độ sáng sao', 0.5, 1.2, 2, False, ''),
    ('star_color', 'Màu sao', 0.0, 2.0, 2, True, '0 = sao trắng'),
    ('star_k', 'Kéo giãn lớp sao', 0.0, 0.3, 3, True, ''),
    # Màu tinh vân (dải màu đang chọn)
    ('hsl_h', 'Sắc độ', -1.0, 1.0, 2, False, 'Xoay màu của dải đang chọn'),
    ('hsl_s', 'Bão hoà', -1.0, 1.0, 2, False, ''),
    ('hsl_l', 'Độ sáng', -1.0, 1.0, 2, False, ''),
    # Chi tiết
    ('lc', 'Tương phản cục bộ', 0.0, 2.0, 2, True, 'Làm nổi dải bụi, nhánh xoắn'),
    ('lc_sigma', 'Bán kính tương phản cục bộ', 5, 60, 0, True, ''),
    ('hdr', 'HDR lõi sáng', 0.0, 1.0, 2, True, 'Nén lõi cháy sáng'),
    ('halo', 'Chống quầng', 0.0, 1.0, 2, True, 'Giữ mép sắc, tránh viền sáng/tối quanh vật thể'),
]
GROUPS = [('Ánh sáng', ['exposure', 'contrast', 'highlights', 'shadows', 'whites', 'blacks', 'neb_k', 'black_sigma', 'sky_target']),
          ('Màu', ['temp', 'tint_gm', 'vibrance', 'saturation', 'sat', 'gal_neutral', 'chroma_in']),
          ('Ha và RGB', ['ha_gain', 'ha_hue', 'rgb_gain', 'rgb_sat', 'ha_cut']),
          ('Nền trời', ['obj_lift', 'bg_dark', 'bg_smooth', 'faint_smooth', 'cool', 'bg_keep', 'mask_blur', 'mask_pow']),
          ('Sao', ['star_reduce', 'small_keep', 'star_scale', 'star_color', 'star_k']),
          ('Màu tinh vân', ['hsl_h', 'hsl_s', 'hsl_l']),
          ('Chi tiết', ['lc', 'lc_sigma', 'hdr', 'halo'])]
# night landscape ('pano_finish'): keys and defaults of nightscape.py
PANO_SLIDERS = [
    ('Bầu trời', [('sky_ev', 'Độ sáng trời', -2.0, 2.0, 2, 'EV: kéo phải sáng hơn'),
                  ('mw', 'Làm nổi Dải Ngân Hà', 0.0, 1.5, 2, 'Tương phản của dải sáng và các đám bụi tối'),
                  ('haze', 'Giảm quầng sáng', 0.0, 1.0, 2, 'Bớt ánh đèn đô thị và lớp sáng sát chân trời'),
                  ('small_stars', 'Bớt sao nhỏ', 0.0, 1.0, 2, '0 = giữ mọi sao, 1 = chỉ còn sao sáng'),
                  ('cool', 'Tông trời lạnh', 0.0, 2.0, 2, '1 = tông xanh-tím đã duyệt; 0 = trung tính')]),
    ('Mặt đất', [('ground_ev', 'Độ sáng đất', -2.0, 2.0, 2, 'EV: kéo phải sáng hơn, nhiễu cũng rõ hơn')]),
    ('Toàn ảnh', [('contrast', 'Tương phản', -1.0, 1.0, 2, ''),
                  ('highlights', 'Vùng sáng', -1.0, 1.0, 2, ''),
                  ('blacks', 'Điểm đen', -1.0, 1.0, 2, 'Kéo phải: đen sâu hơn'),
                  ('temp', 'Nhiệt độ màu', -1.0, 1.0, 2, 'Trái: lạnh (lam) · Phải: ấm (vàng)'),
                  ('tint_gm', 'Sắc', -1.0, 1.0, 2, 'Trái: lục · Phải: hồng tím'),
                  ('saturation', 'Bão hoà', -1.0, 1.0, 2, '')])]
PRESETS = ('nebula', 'galaxy', 'clean')          # order of the buttons and of the list on the import page
UI_ONLY = ('cool', 'halo', 'flatten', 'hsl_h', 'hsl_s', 'hsl_l')


def ui_from_params(p):
    ui = {k: p.get(k) for k, *_ in SLIDERS if k in p}
    tint = p.get('tint', presets.COOL_SKY)
    ui['cool'] = round((tint[2] - 1.0) / 0.18, 3)
    ui['halo'] = 0.0 if not p.get('lc_edge') else min(max((-2 - math.log10(p.get('lc_eps', 1e-3))) / 2, 0), 1)
    ui['flatten'] = bool(p.get('flatten', True))
    ui['hsl'] = {k: list(v) for k, v in (p.get('hsl') or {}).items()}
    ui['ha_local'] = bool(p.get('ha_local', False))     # not a slider: galaxies split Ha by the light around
    ui['look'] = p.get('look', '')
    return ui


def params_from_ui(ui):
    p = {k: v for k, v in ui.items() if k not in UI_ONLY}
    v = ui.get('cool', 1.0)
    p['tint'] = [round(1 + 0.04 * v, 4), round(1 - 0.03 * v, 4), round(1 + 0.18 * v, 4)]
    h = ui.get('halo', 0.0)
    p['lc_edge'] = h > 0
    p['lc_eps'] = 10 ** (-2 - 2 * h) if h > 0 else 1e-3
    p['flatten'] = ui.get('flatten', True)
    hsl = {k: [round(float(x), 3) for x in v] for k, v in (ui.get('hsl') or {}).items() if any(v)}
    p['hsl'] = hsl or None
    for k in ('lc_sigma', 'mask_blur'):
        if k in p:
            p[k] = int(round(p[k]))
    return p


BASE = {'neb_k': 0.25, 'sky_target': 0.0, 'sat': 1.6, 'small_keep': 1.0, 'star_scale': 0.85, 'star_k': 0.25,
        'bg_keep': 0.35, 'lc': 0.0, 'lc_sigma': 25, 'hdr': 0.0, 'gal_neutral': 0.0, 'chroma_in': 0.0,
        'mask_blur': 12, 'mask_pow': 1.0, 'tint': presets.COOL_SKY, 'flatten': True, 'lc_edge': False,
        'lc_eps': 1e-3, 'exposure': 0.0, 'contrast': 0.0, 'highlights': 0.0, 'shadows': 0.0, 'whites': 0.0,
        'blacks': 0.0, 'temp': 0.0, 'tint_gm': 0.0, 'vibrance': 0.0, 'saturation': 0.0, 'obj_lift': 0.0,
        'bg_dark': 0.0, 'bg_smooth': 0.0, 'faint_smooth': 0.0, 'black_sigma': 2.0, 'star_reduce': 0.0, 'star_color': 1.1, 'hsl': None,
        'ha_gain': 0.0, 'ha_hue': 0.0, 'rgb_gain': 0.0, 'rgb_sat': 0.0, 'ha_cut': 1.0, 'ha_local': False, 'look': ''}


def preset_params(name):
    p = dict(BASE)
    p.update(presets.FINISH.get(name, {}))
    return p


# ------------------------------------------------------------------ main window
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(1440, 900)
        self.setMinimumSize(960, 600)
        self.proj = None
        self.proc = None
        self.preview = None
        self.ui_vals = {}
        self.scan_result = None
        self._import_note = ''
        self._import_view = None        # (image, caption, rgb) shown in the centre on the Import step
        self._workers = []
        self._run_total = 0
        self._build()
        self._menus()
        self.setAcceptDrops(True)       # drop a FITS file (Mở ảnh) or a folder (Stack) anywhere in the window
        for i in range(len(STEPS)):
            self.rail.set_state(i, 'off', 'mở hoặc tạo dự án' if i == 0 else '')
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
        self.split.addWidget(self.rail)

        center = QWidget()
        cv = QVBoxLayout(center)
        cv.setContentsMargins(0, 0, 0, 0)
        cv.setSpacing(0)
        self.viewer = ImageViewer()
        self.viewer.brand = (QPixmap(LOGO), APP_NAME, SLOGAN)
        self.viewer.setAccessibleDescription(f'{APP_NAME}. {SLOGAN}')
        cv.addWidget(self.viewer, 1)
        cv.addWidget(self._view_bar())
        self.hist = Histogram()
        cv.addWidget(self.hist)
        self.split.addWidget(center)

        self.stack = QStackedWidget()
        self.stack.setObjectName('panel')
        self.stack.setMinimumWidth(300)
        for build in (self._p_project, self._p_import, self._p_qc, self._p_run, self._p_color, self._p_finish,
                      self._p_export):
            self.stack.addWidget(build())
        self.split.addWidget(self.stack)
        self.split.setSizes([208, 900, 340])
        self.split.setStretchFactor(1, 1)
        self.split.setCollapsible(1, False)
        v.addWidget(self.split, 1)
        v.addWidget(self._log_panel())
        self.setCentralWidget(root)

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
        self.h_name = label('Chưa mở dự án', 'headline')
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
        self.h_pct.setAccessibleName('Tiến độ tổng')
        h.addWidget(self.h_pct)
        h.addStretch()
        self.b_stop = QPushButton('Dừng')
        self.b_stop.setToolTip('Dừng bước đang chạy (Shift+F5). Các bước đã xong vẫn giữ.')
        self.b_stop.clicked.connect(self.stop_run)
        self.b_stop.setEnabled(False)
        h.addWidget(self.b_stop)
        self.b_runall = QPushButton('Chạy tất cả')
        self.b_runall.setObjectName('primary')
        self.b_runall.setToolTip('Chạy mọi bước chưa xong (F5)')
        self.b_runall.clicked.connect(lambda: self.start_run())
        self.b_runall.setEnabled(False)
        h.addWidget(self.b_runall)
        return w

    def _view_bar(self):
        w = QWidget()
        w.setStyleSheet(f"background:{C['bg.viewer']}")
        h = QHBoxLayout(w)
        h.setContentsMargins(8, 4, 8, 4)
        h.setSpacing(8)
        self.v_caption = label('', 'caption')
        h.addWidget(self.v_caption)
        h.addStretch()
        self.b_split = QPushButton('Trước / sau')
        self.b_split.setCheckable(True)
        self.b_split.setToolTip('So sánh trước/sau (giữ phím \\ để xem riêng ảnh trước)')
        self.b_split.toggled.connect(self.viewer.set_split)
        h.addWidget(self.b_split)
        b_fit = QPushButton('Vừa khung')
        b_fit.setToolTip('Ctrl+0')
        b_fit.clicked.connect(self.viewer.fit)
        h.addWidget(b_fit)
        b_100 = QPushButton('100%')
        b_100.setToolTip('Ctrl+1 — ở màn Hoàn thiện: ảnh render đầy đủ gần nhất')
        b_100.clicked.connect(self.view_actual)
        h.addWidget(b_100)
        return w

    def _log_panel(self):
        w = QWidget()
        w.setObjectName('logPanel')
        v = QVBoxLayout(w)
        v.setContentsMargins(8, 4, 8, 4)
        v.setSpacing(4)
        top = QHBoxLayout()
        self.b_log = QToolButton()
        self.b_log.setText('▸ Nhật ký')
        self.b_log.setCheckable(True)
        self.b_log.setAccessibleName('Mở rộng nhật ký')
        self.b_log.setStyleSheet(f"QToolButton{{border:none;color:{C['label2']};padding:4px}}")
        self.b_log.toggled.connect(self._toggle_log)
        top.addWidget(self.b_log)
        self.log_last = label('', 'caption')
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

    def _toggle_log(self, on):
        self.log.setVisible(on)
        self.b_log.setText(('▾' if on else '▸') + ' Nhật ký')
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
        m = mb.addMenu('&Tệp')
        act(m, 'Dự án mới từ thư mục ảnh…', lambda: self.rail.select(1), 'Ctrl+N')
        act(m, 'Mở dự án…', self.open_dialog, 'Ctrl+O')
        act(m, 'Mở thư mục dự án', lambda: self.proj and QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.proj.root))))
        m.addSeparator()
        act(m, 'Xuất ảnh', lambda: self.rail.select(6), 'Ctrl+E')
        m.addSeparator()
        act(m, 'Thoát', self.close, 'Alt+F4')
        m = mb.addMenu('&Xem')
        for i, s in enumerate(STEPS):
            act(m, f'{i + 1}  {s}', lambda _=False, i=i: self.rail.select(i), f'Ctrl+Alt+{i + 1}')
        m.addSeparator()
        act(m, 'Vừa khung', self.viewer.fit, 'Ctrl+0')
        act(m, 'Xem 100%', self.view_actual, 'Ctrl+1')
        act(m, 'So sánh trước / sau', lambda: self.b_split.toggle(), 'Ctrl+D')
        act(m, 'Ẩn/hiện thanh bước', lambda: self.rail.setVisible(not self.rail.isVisible()), 'Ctrl+B')
        act(m, 'Ẩn/hiện bảng điều khiển', lambda: self.stack.setVisible(not self.stack.isVisible()), 'Ctrl+I')
        act(m, 'Ẩn/hiện nhật ký', lambda: self.b_log.toggle(), 'Ctrl+L')
        m = mb.addMenu('&Chạy')
        act(m, 'Chạy tất cả', lambda: self.start_run(), 'F5')
        act(m, 'Dừng', self.stop_run, 'Shift+F5')
        act(m, 'Render hoàn thiện đầy đủ', self.apply_finish, 'Ctrl+R')
        m = mb.addMenu('Trợ &giúp')
        act(m, 'Kiểm tra công cụ (Siril, StarNet, GraXpert…)', self.check_tools)
        m.addSeparator()
        act(m, f'Giới thiệu {APP_NAME}', self.about)

    def about(self):
        m = QMessageBox(self)
        m.setWindowTitle(f'Giới thiệu {APP_NAME}')
        m.setIconPixmap(QPixmap(LOGO).scaled(96, 96, Qt.AspectRatioMode.KeepAspectRatio,
                                             Qt.TransformationMode.SmoothTransformation))
        m.setText(f'<b>{APP_NAME}</b><br>{SLOGAN}')
        m.setInformativeText('Phần mềm miễn phí, mã nguồn mở theo giấy phép GPL-3.0 trở lên.')
        m.addButton('Đóng', QMessageBox.ButtonRole.AcceptRole)
        m.exec()

    # ---------- pages
    def _p_project(self):
        sc, v = page('Dự án', 'Mở một dự án đã có, hoặc tạo dự án mới từ thư mục ảnh thô hay ảnh đã stack.')
        row = QHBoxLayout()
        b = QPushButton('Dự án mới…')
        b.setObjectName('primary')
        b.clicked.connect(lambda: self.rail.select(1))
        row.addWidget(b)
        b = QPushButton('Mở dự án…')
        b.clicked.connect(self.open_dialog)
        row.addWidget(b)
        row.addStretch()
        v.addLayout(row)
        v.addWidget(label('Gần đây', 'headline'))
        self.recent = QListWidget()
        self.recent.setMinimumHeight(160)
        self.recent.itemActivated.connect(lambda it: self.open_project(it.data(Qt.ItemDataRole.UserRole)))
        self.recent.itemClicked.connect(lambda it: self.open_project(it.data(Qt.ItemDataRole.UserRole)))
        v.addWidget(self.recent)
        self.p_info = label('', 'secondary', wrap=True)
        v.addWidget(self.p_info)
        v.addStretch()
        self._fill_recent()
        return sc

    def _fill_recent(self):
        self.recent.clear()
        items = recent_projects()
        if not items:
            it = QListWidgetItem('Chưa có dự án nào — bấm "Dự án mới…" để bắt đầu.')
            it.setFlags(Qt.ItemFlag.NoItemFlags)
            self.recent.addItem(it)
        for p in items:
            try:
                name = json.loads(Path(p, 'project.json').read_text(encoding='utf-8'))['name']
            except Exception:  # noqa: BLE001
                name = Path(p).name
            it = QListWidgetItem(f'{name}\n{p}')
            it.setData(Qt.ItemDataRole.UserRole, p)
            self.recent.addItem(it)

    IMPORT_HELP = ('Ảnh FITS hoặc TIFF đã stack sẵn (từ Siril, DSS, PixInsight…), hoặc một file RAW đơn của máy ảnh. App bỏ qua bước stack và xử lý tiếp từ gỡ nền. Chọn nhiều FITS, khác máy hay khác đêm cũng được, thì app ghép chúng theo vị trí sao. File gốc không bị sửa.',
                   'Thư mục ảnh RAW của máy ảnh. Thư mục con lights / darks / flats / bias được tự nhận ra; đổi loại '
                   'từng nhóm nếu app đoán sai. Dwarf 3 và Seestar cũng dùng được.')

    def _p_import(self):
        sc, v = page('Nhập & kiểm dữ liệu')
        mode = int(QSettings('AstroStudio', 'AstroStudio').value('import_mode', 1) or 0)
        self.i_mode_box, self.i_mode = seg(['Mở ảnh', 'Stack'], checked=1 if mode != 0 else 0)
        for i, (b, tip) in enumerate(zip(self.i_mode.buttons(), ('Mở một ảnh (FITS, TIFF, RAW) hoặc ghép nhiều FITS',
                                                                  'Stack thư mục ảnh thô'))):
            b.setToolTip(tip)
            b.setAccessibleName(tip)
            b.setMinimumHeight(32)
            self.i_mode_box.layout().setStretch(i, 1)          # equal-width segments across the panel
        self.i_mode.idClicked.connect(self._set_import_mode)
        v.addWidget(self.i_mode_box)
        self.i_help = label('', 'secondary', wrap=True)
        v.addWidget(self.i_help)
        row = QHBoxLayout()
        self.i_path = QLineEdit()
        self.i_path.setAcceptDrops(False)       # a dropped file or folder goes to the window's own handler
        self.i_path.returnPressed.connect(self._scan)
        row.addWidget(self.i_path, 1)
        b = QPushButton('Chọn…')
        b.clicked.connect(self._pick_import)
        row.addWidget(b)
        v.addLayout(row)
        self.b_scan = QPushButton('Quét')
        self.b_scan.clicked.connect(self._scan)
        v.addWidget(self.b_scan, 0, Qt.AlignmentFlag.AlignLeft)
        self.i_status = label('', 'secondary', wrap=True)
        v.addWidget(self.i_status)
        self.i_table = QTableWidget(0, 4)
        self.i_table.verticalHeader().hide()
        self.i_table.setMinimumHeight(180)
        self.i_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.i_table.itemChanged.connect(lambda *_: self._update_estimate())
        v.addWidget(self.i_table)
        self.i_est = label('', 'caption', wrap=True)
        v.addWidget(self.i_est)
        self.i_pano = QCheckBox('Ghép pano Dải Ngân Hà')
        self.i_pano.setToolTip('Máy đặt trên chân cố định, xoay dần giữa các khung. App ghép trời theo vị trí sao, '
                               'ghép đất theo giờ chụp.')
        self.i_pano.toggled.connect(self._pano_toggled)
        self.i_pano.hide()
        v.addWidget(self.i_pano)
        self.i_pano_help = label('', 'caption', wrap=True)
        self.i_pano_help.hide()
        v.addWidget(self.i_pano_help)
        self.i_failed = QCheckBox('Dùng cả frame Dwarf đánh dấu "failed" (app tự lọc frame xấu theo độ nét)')
        self.i_failed.setChecked(True)
        self.i_failed.hide()
        v.addWidget(self.i_failed)
        self.b_more = QPushButton('Thêm ảnh để ghép…')
        self.b_more.setToolTip('Ghép thêm ảnh đã stack từ máy, ống kính hay đêm chụp khác')
        self.b_more.clicked.connect(self._add_stacks)
        self.b_more.hide()
        v.addWidget(self.b_more, 0, Qt.AlignmentFlag.AlignLeft)
        # --- stacks from any camera / night, matched by plate solve
        self.i_stk = QWidget()
        sv = QVBoxLayout(self.i_stk)
        sv.setContentsMargins(0, 0, 0, 0)
        sv.setSpacing(12)
        sv.addWidget(label('App định vị sao cho từng ảnh, đặt tất cả lên cùng một lưới pixel, rồi cân độ sáng và màu '
                           'theo các ngôi sao chung. Máy, ống kính hay đêm chụp khác nhau đều được.', 'secondary',
                           wrap=True))
        row = QHBoxLayout()
        b = QPushButton('Thêm ảnh…')
        b.clicked.connect(self._add_stacks)
        row.addWidget(b)
        self.b_stk_remove = QPushButton('Bỏ ảnh đang chọn')
        self.b_stk_remove.clicked.connect(self._remove_stacks)
        row.addWidget(self.b_stk_remove)
        row.addStretch()
        sv.addLayout(row)
        self.s_table = QTableWidget(0, 4)
        self.s_table.setHorizontalHeaderLabels(['Ảnh', 'Máy', 'Tỉ lệ', 'Định vị sao'])
        self.s_table.verticalHeader().hide()
        self.s_table.setMinimumHeight(180)
        self.s_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.s_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.s_table.itemSelectionChanged.connect(self._stack_selected)
        sv.addWidget(self.s_table)
        self.s_status = label('', 'caption', wrap=True)
        sv.addWidget(self.s_status)
        sg = QGridLayout()
        sg.setHorizontalSpacing(8)
        sg.setVerticalSpacing(8)
        sg.addWidget(label('Khung ảnh theo:'), 0, 0)
        self.s_ref = QComboBox()
        self.s_ref.setAccessibleName('Ảnh làm khung mốc')
        sg.addWidget(self.s_ref, 0, 1)
        sg.addWidget(label('Kiểu ghép:'), 1, 0)
        self.s_frame_box, self.s_frame = seg(['Theo khung mốc', 'Gộp hết (mosaic)'])
        sg.addWidget(self.s_frame_box, 1, 1, Qt.AlignmentFlag.AlignLeft)
        sg.addWidget(label('Theo khung mốc: giữ đúng khung và độ phân giải của ảnh mốc; độ sáng và màu cũng lấy '
                           'theo nó. Gộp hết: khung mở rộng để chứa mọi ảnh, dùng khi các ảnh chụp những vùng '
                           'trời cạnh nhau.', 'caption', wrap=True), 2, 1)
        sg.setColumnStretch(1, 1)
        sv.addLayout(sg)
        self.i_stk.hide()
        v.addWidget(self.i_stk)
        self.s_infos = []
        # --- shared
        g = QGridLayout()
        g.setHorizontalSpacing(8)
        g.setVerticalSpacing(8)
        self.i_target_lbl = label('Đối tượng:')
        g.addWidget(self.i_target_lbl, 0, 0)
        self.i_target = QLineEdit()
        self.i_target.setPlaceholderText('vd. M42, Andromeda, NGC 7000')
        self.i_target.textChanged.connect(self._target_changed)
        g.addWidget(self.i_target, 0, 1)
        self.i_target_hint = label('', 'caption', wrap=True)
        g.addWidget(self.i_target_hint, 1, 1)
        self.i_pix_label = label('Kích thước pixel:')
        g.addWidget(self.i_pix_label, 2, 0)
        self.i_pix = QDoubleSpinBox()
        self.i_pix.setRange(0, 20)
        self.i_pix.setDecimals(2)
        self.i_pix.setSuffix(' µm')
        self.i_pix.setSpecialValueText('chưa biết')
        self.i_pix.setToolTip('Dùng để định vị sao. App tự điền với máy ảnh phổ biến.')
        g.addWidget(self.i_pix, 2, 1)
        self.i_focal_lbl = label('Tiêu cự:')
        g.addWidget(self.i_focal_lbl, 3, 0)
        self.i_focal = QDoubleSpinBox()
        self.i_focal.setRange(0, 5000)
        self.i_focal.setDecimals(0)
        self.i_focal.setSuffix(' mm')
        self.i_focal.setSpecialValueText('chưa biết')
        self.i_focal.setToolTip('Tiêu cự ống kính hoặc kính thiên văn. Không biết thì để trống: app tìm theo hình sao (riêng ghép pano thì cần điền).')
        g.addWidget(self.i_focal, 3, 1)
        self.i_preset_lbl = label('Loại ảnh:')
        g.addWidget(self.i_preset_lbl, 4, 0)
        self.i_preset = QComboBox()
        self.i_preset.addItems(['Tinh vân, nền sáng', 'Thiên hà', 'Tinh vân, nền tối'])
        self.i_preset.setCurrentIndex(PRESETS.index(presets.DEFAULT))
        g.addWidget(self.i_preset, 4, 1)
        g.addWidget(label('Lưu dự án tại:'), 5, 0)
        self.i_dest = QLineEdit()
        g.addWidget(self.i_dest, 5, 1)
        v.addLayout(g)
        self.b_create = QPushButton('Tạo dự án')
        self.b_create.setObjectName('primary')
        self.b_create.setEnabled(False)
        self.b_create.clicked.connect(self._create_project)
        v.addWidget(self.b_create, 0, Qt.AlignmentFlag.AlignLeft)
        v.addStretch()
        self._set_import_mode(self.i_mode.checkedId(), rescan=False)
        return sc

    def _opening(self):
        return self.i_mode.checkedId() == 0

    def _set_import_mode(self, i, rescan=True):
        """'Mở ảnh' (0): one stacked FITS file, or several matched by plate solve. 'Stack' (1): a folder of raw frames."""
        QSettings('AstroStudio', 'AstroStudio').setValue('import_mode', i)
        self.i_mode.button(i).setChecked(True)
        opening = i == 0
        self.i_help.setText(self.IMPORT_HELP[i])
        self.i_path.setPlaceholderText('File ảnh: FITS, TIFF hoặc RAW…' if opening else 'Thư mục ảnh…')
        self.b_scan.setText('Mở' if opening else 'Quét')
        self.i_table.setVisible(not opening)
        self.scan_result = None
        self.s_infos = []
        self._refresh_stacks()
        self._import_view = None
        self.i_table.setRowCount(0)
        self.i_status.setText('')
        self.i_est.setText('')
        self.i_failed.hide()
        self.b_create.setEnabled(False)
        self._stacks_ui()
        if self.rail.current == 1:
            self.refresh_step(1)
        if rescan and self.i_path.text().strip():
            self._scan()

    def _many(self):
        """'Mở ảnh' with two or more stacked images: they are combined by plate solve."""
        return self._opening() and len(self.s_infos) > 1

    def _stacks_ui(self):
        many, opening = self._many(), self._opening()
        self.i_stk.setVisible(many)
        f = ((self.scan_result or {}).get('file') or {}).get('file', '')
        self.b_more.setVisible(opening and not many and Path(f).suffix.lower() in scan.FITS_EXT)   # combine reads FITS
        self.i_status.setVisible(not many)
        r = self.scan_result or {}
        camera_set = not opening and r.get('kind') == 'camera'
        pano = self._pano_import()
        self.i_pano.setVisible(camera_set)
        self.i_pano_help.setVisible(pano)
        # a pano needs no object; pixel size and focal length are asked only when the frames do not tell
        for x in (self.i_target_lbl, self.i_target, self.i_target_hint, self.i_preset_lbl, self.i_preset):
            x.setVisible(not pano)
        no_focal = pano and not all(gr.get('focal') for gr in r['groups'])
        pix = not many and not (pano and r.get('pixel_known'))   # each stack carries its own scale in the FITS header
        self.i_pix_label.setVisible(pix)
        self.i_pix.setVisible(pix)
        self.i_focal_lbl.setVisible(opening and not many or no_focal)
        self.i_focal.setVisible(opening and not many or no_focal)

    def _pano_import(self):
        """'Stack' with the pano box ticked on a set of camera RAW frames."""
        return not self._opening() and (self.scan_result or {}).get('kind') == 'camera' and self.i_pano.isChecked()

    def _pano_toggled(self, on):
        r = self.scan_result or {}
        if r.get('kind') == 'camera':
            self.i_status.setText(r['status_pano' if on else 'status'])      # dark / flat advice is for stacking only
        self.i_pano_help.setText(('App thấy các khung chụp những hướng khác nhau bằng ống góc rộng nên đã bật sẵn. '
                                  if r.get('pano') else '') + 'Chỉ dùng các nhóm Light. Không cần dark, flat hay toạ độ GPS.')
        self._stacks_ui()
        self._update_estimate()

    def import_path(self, path):
        """A dropped (or given) path: a file opens as one stacked image, a folder is scanned for stacking."""
        p = Path(path)
        self.rail.select(1)
        self.i_path.setText(str(p))
        self._set_import_mode(0 if p.is_file() and p.suffix.lower() in scan.OPEN_EXT else 1)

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

    QC_HELP = ('Các lô đã stack và trọng số khi ghép. Lô có FWHM cao (sao to, mờ) được ghép với trọng số thấp hơn.',
               'Từng khung của pano: số sao dùng để định vị và sai số còn lại. Khung có ít sao vẫn ghép được nhờ các '
               'khung bên cạnh.')

    def _p_qc(self):
        sc, v = page('QC khung')
        self.q_sub = label(self.QC_HELP[0], 'secondary', wrap=True)
        v.addWidget(self.q_sub)
        self.q_table = QTableWidget(0, 4)
        self.q_table.setHorizontalHeaderLabels(['Lô', 'Frame', 'FWHM', 'Trọng số'])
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
        self.q_pano = QWidget()
        pv = QVBoxLayout(self.q_pano)
        pv.setContentsMargins(0, 12, 0, 0)
        pv.setSpacing(12)
        pv.addWidget(label('Chân trời', 'headline'))
        self.q_roll = SliderRow('roll', 'Xoay ngang', -10.0, 10.0, 0.0, decimals=1,
                                hint='Độ. Kéo phải: bên phải ảnh hạ xuống')
        self.q_pitch = SliderRow('pitch', 'Cong chân trời', -10.0, 10.0, 0.0, decimals=1,
                                 hint='Độ. Kéo phải: giữa ảnh nhô lên, hai đầu hạ xuống')
        pv.addWidget(self.q_roll)
        pv.addWidget(self.q_pitch)
        pv.addWidget(label('Chỉ cần chỉnh khi chân trời bị nghiêng hoặc uốn cong. Ghép lại chạy từ đầu bước Ghép pano.',
                           'caption', wrap=True))
        b = QPushButton('Ghép lại')
        b.clicked.connect(self._apply_pano)
        pv.addWidget(b, 0, Qt.AlignmentFlag.AlignLeft)
        self.q_pano.hide()
        v.addWidget(self.q_pano)
        v.addStretch()
        return sc

    def _is_pano(self):
        return bool(self.proj) and any(x['stage'] == 'pano' for x in self.proj.data['pipeline'])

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
        self.q_table.setHorizontalHeaderLabels(['Khung', 'Lượt', 'Sao', 'Sai số'])
        p = self.proj.data['pipeline'][self.proj.index_of('pano')].get('params', {})
        self.q_roll.set_value(p.get('roll', 0))
        self.q_pitch.set_value(p.get('pitch', 0))
        art = self._art('pano') or {}
        rows = art.get('pano_info') or []
        for j, f in enumerate(rows):
            self.q_table.insertRow(j)
            name = f"{Path(f['name']).stem}\n{f['exp']:g}s · {'chỉ mặt đất' if f['layer'] == 'đất' else 'trời và đất'}"
            self.q_table.setRowHeight(j, 44)
            err = f.get('resid_arcsec')
            for c, x in enumerate((name, f['sweep'], f.get('stars', 'không rõ'), f'{err / 60:.1f}′' if err else '—')):
                self.q_table.setItem(j, c, QTableWidgetItem(str(x)))
        if not rows:
            self.q_note.setText('Chưa ghép pano. Bấm "Chạy tất cả" trước.')
            return self._show(None, 'Chưa có ảnh pano')
        self.q_note.setText('Sai số tính bằng phút cung, càng nhỏ càng khớp. Vạch cam trên ảnh giữa là ranh giới app '
                            'dùng để tách trời và đất.')
        f = self._stage_dir('pano') / 'preview.jpg'
        if f.exists():
            import cv2
            import numpy as np
            rgb = cv2.imdecode(np.fromfile(str(f), np.uint8), cv2.IMREAD_COLOR)[..., ::-1].astype(np.float32) / 255
            rgb = nightscape.draw_line(rgb, nightscape.load_mask(art['sky_mask']))
            return self._show(to_qimage(rgb), 'Pano đã ghép, chưa chỉnh màu', rgb=rgb)
        self._show(None, 'Không có ảnh xem nhanh')

    def _p_run(self):
        sc, v = page('Chạy', 'Bước đã xong được giữ trong cache: đổi tham số chỉ chạy lại từ bước đó trở đi.')
        self.r_list = QTableWidget(0, 3)
        self.r_list.setHorizontalHeaderLabels(['Bước', 'Trạng thái', 'Thời gian'])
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
        self.r_target.setPlaceholderText('Đối tượng, vd. M42')
        self.r_target.setAccessibleName('Tên đối tượng để định vị sao')
        self.r_target.returnPressed.connect(self._solve_again)
        rh.addWidget(self.r_target, 1)
        b = QPushButton('Định vị lại')
        b.clicked.connect(self._solve_again)
        rh.addWidget(b)
        eh.addWidget(self.r_fix)
        self.r_err.hide()
        v.addWidget(self.r_err)
        # AI steps: on/off switches, and while on a warning with the time they will take on this computer
        self.r_ai_head = label('Bước AI', 'headline')
        v.addWidget(self.r_ai_head)
        self.r_ai = {}
        for step, text in (('sharpen', 'Làm nét AI'), ('denoise', 'Khử nhiễu AI')):
            row = QHBoxLayout()
            cb = QCheckBox(text)
            cb.clicked.connect(lambda on, s=step: self._toggle_ai(s, on))
            row.addWidget(cb)
            if step == 'denoise':
                self.r_speed_box, self.r_speed = seg(['Đẹp', 'Nhanh'])
                self.r_speed.idClicked.connect(self._set_speed)
                row.addSpacing(12)
                row.addWidget(self.r_speed_box)
            row.addStretch()
            v.addLayout(row)
            note = label('', 'secondary', wrap=True)          # the warning: body size, warn colour
            detail = label('', 'caption', wrap=True)          # what the figure rests on
            v.addWidget(note)
            v.addWidget(detail)
            self.r_ai[step] = (cb, note, detail)
        self.r_ai_help = label('Tắt thì ảnh đi thẳng sang bước sau. Nhanh dùng bản AI nhẹ: nhanh khoảng 2,5 lần, xem 100 % '
                               'gần như không khác. Bật, tắt hay đổi kiểu thì bước đó và các bước sau chạy lại.',
                               'caption', wrap=True)
        v.addWidget(self.r_ai_help)
        row = QHBoxLayout()
        b = QPushButton('Chạy tất cả')
        b.setObjectName('primary')
        b.clicked.connect(lambda: self.start_run())
        row.addWidget(b)
        b = QPushButton('Chạy lại từ bước đã chọn')
        b.clicked.connect(self._run_from_selected)
        row.addWidget(b)
        row.addStretch()
        v.addLayout(row)
        v.addStretch()
        return sc

    def _p_color(self):
        sc, v = page('Màu & nền', 'Ảnh giữa là phần nền sáng (ô nhiễm ánh sáng, gradient) đã bị gỡ. Nếu thấy hình '
                     'tinh vân/thiên hà trong đó, nghĩa là gỡ quá tay — tăng độ mượt, giảm bậc hoặc đổi cách gỡ.')
        g = QGridLayout()
        g.setHorizontalSpacing(8)
        g.setVerticalSpacing(8)
        g.addWidget(label('Cách gỡ nền:'), 0, 0)
        self.c_method = QComboBox()
        self.c_method.addItem('Đa thức (Siril subsky)', 'subsky')
        self.c_method.addItem('Tự động (Astro Studio)', 'astro')
        g.addWidget(self.c_method, 0, 1)
        self.c_degree_lbl = label('Bậc đa thức:')
        g.addWidget(self.c_degree_lbl, 1, 0)
        self.c_degree = QSpinBox()
        self.c_degree.setRange(1, 4)
        self.c_degree.setValue(1)
        g.addWidget(self.c_degree, 1, 1)
        self.c_smooth_lbl = label('Độ mượt:')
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
        self._bge_method_changed()
        self.c_flat = QCheckBox('San nền (ảnh chụp không có flat)')
        v.addWidget(self.c_flat)
        v.addWidget(label('Khử tối góc còn sót. App tự bật khi dự án máy ảnh không có flat. Tắt đi nếu tinh vân '
                          'phủ gần kín khung, vì bước này có thể ăn bớt phần mờ.', 'secondary', wrap=True))
        b = QPushButton('Gỡ nền lại và chạy tiếp')
        b.clicked.connect(self._apply_bge)
        v.addWidget(b, 0, Qt.AlignmentFlag.AlignLeft)
        v.addWidget(label('Định vị & cân màu', 'headline'))
        self.c_info = label('', 'secondary', wrap=True)
        v.addWidget(self.c_info)
        v.addStretch()
        return sc

    def _p_finish(self):
        """Two panels on one step: deep-sky sliders, or sky / land sliders for a pano project."""
        self.f_pages = QStackedWidget()
        self.f_pages.addWidget(self._p_finish_deep())
        self.f_pages.addWidget(self._p_finish_pano())
        return self.f_pages

    def _p_finish_pano(self):
        sc, v = page('Hoàn thiện')
        v.addWidget(label('Xem', 'headline'))
        box, self.n_view = seg(['Ảnh', 'Đường chân trời'])
        self.n_view.buttons()[1].setToolTip('Vẽ ranh giới app dùng để tách trời và đất')
        self.n_view.idClicked.connect(self._set_view)
        v.addWidget(box)
        self.n_rows = {}
        for gname, rows in PANO_SLIDERS:
            v.addWidget(label(gname, 'headline'))
            for key, lab, lo, hi, dec, hint in rows:
                w = SliderRow(key, lab, lo, hi, nightscape.DEFAULTS[key], decimals=dec, hint=hint)
                w.valueChanged.connect(self._slider_changed)
                self.n_rows[key] = w
                v.addWidget(w)
        self.n_status = label('', 'caption', wrap=True)
        v.addWidget(self.n_status)
        row = QHBoxLayout()
        b = QPushButton('Về mặc định')
        b.clicked.connect(lambda: (self._set_pano_ui({}), self._debounce.start()))
        row.addWidget(b)
        b = QPushButton('Render đầy đủ')
        b.setObjectName('primary')
        b.setToolTip('Áp dụng lên ảnh gốc độ phân giải đầy đủ rồi xuất (Ctrl+R)')
        b.clicked.connect(self.apply_finish)
        row.addWidget(b)
        row.addStretch()
        v.addLayout(row)
        v.addStretch()
        return sc

    def _set_pano_ui(self, p):
        self.ui_vals = {**nightscape.DEFAULTS, **{k: x for k, x in p.items() if k in nightscape.DEFAULTS}}
        for k, w in self.n_rows.items():
            w.set_value(self.ui_vals[k])

    def _enter_finish_pano(self):
        fi = self.proj.index_of('pano_finish')
        self._set_pano_ui(self.proj.data['pipeline'][fi].get('params', {}))
        rec = self.proj.data['state'].get(self.proj.stage_id(fi - 1), {})
        if rec.get('status') != 'done' or 'sky_mask' not in rec.get('art', {}):
            self._show(None, 'Cần chạy xong các bước trước khi hoàn thiện')
            self.n_status.setText('Chưa có ảnh để chỉnh. Bấm "Chạy tất cả".')
            return
        self._start_preview((rec['art']['linear'], rec['art']['sky_mask']), 'pano_finish')

    def _p_finish_deep(self):
        sc, v = page('Hoàn thiện')
        v.addWidget(label('Kiểu ảnh', 'headline'))
        box, self.f_preset = seg(['Tinh vân', 'Thiên hà', 'Nền tối'])
        for b, tip in zip(self.f_preset.buttons(), ('Nền trời sáng, xanh lạnh', 'Nền trời sáng, nổi dải bụi và nhánh xoắn',
                                                    'Nền trời tối và mịn, màu đậm, sao lớn còn nguyên')):
            b.setToolTip(tip)
            b.setStyleSheet('min-width: 0px; padding: 0 4px;')
            b.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.f_preset.idClicked.connect(self._load_preset)
        v.addWidget(box)
        box, self.f_mode = seg(['Tự động', 'Chi tiết'])
        self.f_mode.idClicked.connect(self._set_mode)
        v.addWidget(box)
        v.addWidget(label('Xem lớp', 'headline'))
        box, self.f_view = seg(['Ảnh', 'Ha', 'RGB', 'Nền', 'Sao'])
        for b, tip in zip(self.f_view.buttons(), self.VIEW_HINT):
            b.setToolTip(tip)
            b.setAccessibleName(f'Xem lớp {b.text()}')
            b.setStyleSheet('min-width: 0px; padding: 0 4px;')     # five short labels share the panel width
            b.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.f_view.idClicked.connect(self._set_view)
        v.addWidget(box)
        self.f_view_hint = label('', 'caption', wrap=True)
        self.f_view_hint.hide()
        v.addWidget(self.f_view_hint)
        self.f_rows = {}
        self.f_detail = []
        self.f_unused = []                       # rows the 'Nền tối' look does not read
        spec = {s[0]: s for s in SLIDERS}
        for gname, keys in GROUPS:
            head = label(gname, 'headline')
            v.addWidget(head)
            if all(spec[k][5] for k in keys):
                self.f_detail.append(head)
                if all(k in cleanlook.UNUSED for k in keys):
                    self.f_unused.append(head)
            if gname == 'Ha và RGB':
                v.addWidget(label('Ha là phần đỏ của khí hydro phát sáng. RGB là phần còn lại của đối tượng: bụi, '
                                  'tinh vân phản xạ, thân thiên hà. Hai lớp tách theo màu sao trong chính ảnh.',
                                  'caption', wrap=True))
            if gname == 'Màu tinh vân':
                self.f_bands = HueBands()
                self.f_bands.bandChanged.connect(self._band_changed)
                v.addWidget(self.f_bands)
                self.f_band_name = label('Dải đang chọn: Đỏ · H-alpha, vùng phát xạ', 'caption')
                v.addWidget(self.f_band_name)
            for k in keys:
                key, lab, lo, hi, dec, det, hint = spec[k]
                r = SliderRow(key, lab, lo, hi, 0.0 if lo < 0 else lo, decimals=dec, hint=hint)
                r.valueChanged.connect(self._slider_changed)
                self.f_rows[k] = r
                v.addWidget(r)
                if det:
                    self.f_detail.append(r)
                if key in cleanlook.UNUSED:
                    self.f_unused.append(r)
            if gname == 'Nền trời':
                self.f_flatten = QCheckBox('Làm phẳng nền')
                self.f_flatten.toggled.connect(lambda on: self._slider_changed('flatten', on))
                v.addWidget(self.f_flatten)
                self.f_detail.append(self.f_flatten)
        self.f_status = label('', 'caption', wrap=True)
        v.addWidget(self.f_status)
        row = QHBoxLayout()
        b = QPushButton('Về mặc định')
        b.clicked.connect(lambda: self._load_preset(self.f_preset.checkedId()))
        row.addWidget(b)
        self.b_apply = QPushButton('Render đầy đủ')
        self.b_apply.setObjectName('primary')
        self.b_apply.setToolTip('Áp dụng lên ảnh gốc độ phân giải đầy đủ rồi xuất (Ctrl+R)')
        self.b_apply.clicked.connect(self.apply_finish)
        row.addWidget(self.b_apply)
        row.addStretch()
        v.addLayout(row)
        v.addStretch()
        self._set_mode(0)
        self._debounce = QTimer(self)
        self._debounce.setSingleShot(True)
        self._debounce.setInterval(120)
        self._debounce.timeout.connect(self._request_preview)
        return sc

    def _p_export(self):
        sc, v = page('Xuất', 'TIF 16-bit để chỉnh tiếp (Photoshop, Lightroom), JPG để chia sẻ.')
        g = QGridLayout()
        g.setHorizontalSpacing(8)
        g.setVerticalSpacing(8)
        g.addWidget(label('Tên tệp:'), 0, 0)
        self.e_name = QLineEdit()
        g.addWidget(self.e_name, 0, 1)
        g.addWidget(label('Chất lượng JPG:'), 1, 0)
        self.e_q = QSpinBox()
        self.e_q.setRange(60, 100)
        self.e_q.setValue(95)
        g.addWidget(self.e_q, 1, 1)
        v.addLayout(g)
        row = QHBoxLayout()
        b = QPushButton('Xuất ảnh')
        b.setObjectName('primary')
        b.clicked.connect(self._export)
        row.addWidget(b)
        b = QPushButton('Mở thư mục')
        b.clicked.connect(self._open_output)
        row.addWidget(b)
        row.addStretch()
        v.addLayout(row)
        v.addWidget(label('Tệp đã xuất', 'headline'))
        self.e_files = label('Chưa có.', 'secondary', wrap=True)
        self.e_files.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)   # a long name must not widen the page
        self.e_files.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        v.addWidget(self.e_files)
        v.addStretch()
        return sc

    # ---------- step switching / viewer content
    def _on_step(self, i):
        # the import table needs more room; minimum widths keep the splitter from squeezing the step rail
        self.stack.setMinimumWidth(440 if i == 1 else 300)
        self.stack.setCurrentIndex(i)
        QTimer.singleShot(0, self._fit_panel)
        self.b_split.setEnabled(i == 5)
        if i != 5:
            self.b_split.setChecked(False)
        self.refresh_step(i)

    def _fit_panel(self):
        """Widen the panel to what the page needs at this computer's font size; pages do not scroll sideways."""
        page = self.stack.currentWidget()
        if self.stack.currentIndex() != 1 and isinstance(page, QScrollArea):
            need = page.widget().minimumSizeHint().width() + page.verticalScrollBar().sizeHint().width()
            self.stack.setMinimumWidth(min(max(300, need), 460))

    def refresh_step(self, i=None):
        i = self.rail.current if i is None else i
        if self.proj is None and i not in (0, 1):
            self._show(None, 'Mở hoặc tạo dự án để xem ảnh')
            return
        if i == 0:
            self._fill_recent()
            img = self._latest_preview() if self.proj else None
            self._show(img, self._preview_caption('Ảnh mới nhất của dự án') if img else
                       'Chưa có ảnh' if self.proj else 'Mở hoặc tạo dự án để bắt đầu')
            if self.proj:
                rows = self.proj.status()
                done = sum(r[1] == 'done' for r in rows)
                self.p_info.setText(f'{self.proj.data["name"]} · {done}/{len(rows)} bước xong\n{self.proj.root}')
        elif i == 1:
            v = self._import_view if self.scan_result else None
            if self._many():
                self._stack_selected()
            elif v:
                self._show(v[0], v[1], rgb=v[2])
            else:
                self._show(None, self._import_hint())
        elif i == 2:
            self._fill_qc()
        elif i == 3:
            self._fill_run()
            img = self._latest_preview()
            self._show(img, self._preview_caption('Chưa có bước nào xong') if img else 'Chưa có bước nào xong')
        elif i == 4:
            self._fill_color()
        elif i == 5:
            self._enter_finish()
        elif i == 6:
            self._fill_export()

    def _show(self, img, caption='', rgb=None, before=None):
        if isinstance(img, QImage) or img is None:
            self.viewer.empty_text = caption if img is None else self.viewer.empty_text
            self.viewer.set_images(img, before, keep_view=False)
        self.v_caption.setText(caption)
        if rgb is not None:
            self.hist.set_image(rgb)
        elif img is not None:
            self.hist.set_image(_qimage_rgb(img))
        else:
            self.hist.set_image(None)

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
        return None

    def _preview_caption(self, fallback):
        sid = getattr(self, '_preview_sid', None)
        return f'Sau bước {int(sid[:2]) + 1}: {STAGE_NAMES.get(sid[3:], sid[3:])}' if sid else fallback

    # ---------- project
    def open_dialog(self):
        d = QFileDialog.getExistingDirectory(self, 'Mở thư mục dự án', str(Path.home() / 'Pictures' / 'AstroStudio'))
        if d:
            self.open_project(d)

    def open_project(self, root):
        if not root:
            return
        try:
            self.proj = Project(root)
        except Exception as e:  # noqa: BLE001
            self.say(f'Không mở được dự án: {e}. Chọn thư mục có tệp project.json.', error=True)
            return
        remember_project(self.proj.root)
        self.viewer.brand = None
        self.setWindowTitle(f"{self.proj.data['name']} – {APP_NAME}")
        self._stop_preview()
        self.h_name.setText(self.proj.data['name'])
        self.b_runall.setEnabled(self.proc is None)
        exp = next((s for s in self.proj.data['pipeline'] if s['stage'] == 'export'), None)
        self.e_name.setText((exp or {}).get('params', {}).get('name', 'final'))
        runlog = self.proj.root / 'run.log'
        if runlog.exists():
            lines = runlog.read_text(encoding='utf-8', errors='replace').splitlines()[-300:]
            self.log.setPlainText('\n'.join(lines))
            self.log_last.setText(lines[-1] if lines else '')
        self.update_rail()
        self.rail.select(3 if any(r[1] != 'done' for r in self.proj.status()) else 5)

    def update_rail(self, running_sid=None):
        if not self.proj:
            return
        self.proj = Project(self.proj.root)
        rows = {sid: (s, sec, err) for sid, s, sec, err in self.proj.status()}
        stages = [s['stage'] for s in self.proj.data['pipeline']]

        def agg(names):
            sids = [self.proj.stage_id(i) for i, s in enumerate(stages) if s in names]
            if not sids:
                return 'off', ''
            if running_sid in sids:
                return 'running', f'đang chạy · {STAGE_NAMES.get(running_sid[3:], running_sid)}'
            st = [rows[x][0] for x in sids]
            if 'FAILED' in st:
                return 'failed', 'lỗi — xem bước Chạy'
            if all(x == 'done' for x in st):
                secs = sum(float(rows[x][1] or 0) for x in sids)
                return 'done', _dur(secs) if secs >= 1 else 'xong'
            if 'stale' in st:
                return 'stale', 'tham số đã đổi'
            return 'todo', ''
        self.rail.set_state(0, 'done', self.proj.data['name'][:28])
        self.rail.set_state(1, 'done' if stages[0] in ('stack_dwarf', 'stack_camera', 'pano', 'load') else 'todo', 'đã nhập')
        self.rail.set_state(2, *agg({'stack_dwarf', 'combine', 'load', 'pano'}))
        allst = [r[0] for r in rows.values()]
        if running_sid:
            self.rail.set_state(3, 'running', f'{self._run_done}/{self._run_total} bước')
        elif 'FAILED' in allst:
            self.rail.set_state(3, 'failed', 'lỗi — bấm để xem')
        elif all(x == 'done' for x in allst):
            self.rail.set_state(3, 'done', 'tất cả đã xong')
        else:
            n = sum(x == 'done' for x in allst)
            self.rail.set_state(3, 'todo', f'{n}/{len(allst)} bước xong')
        self.rail.set_state(4, *agg({'bge', 'solve', 'spcc', 'flatten_bg'}))
        self.rail.set_state(5, *agg({'finish', 'pano_finish'}))
        self.rail.set_state(6, *agg({'export'}))

    # ---------- import
    def _pick_import(self):
        cur = Path(self.i_path.text().strip().strip('"') or Path.home())
        start = str(cur.parent if cur.is_file() else cur)
        if self._opening():
            from .. import camera
            pat = lambda exts: ' '.join('*' + e for e in exts)  # noqa: E731
            files, _ = QFileDialog.getOpenFileNames(
                self, 'Chọn một ảnh, hoặc nhiều FITS để ghép', start,
                f'Ảnh FITS, TIFF, RAW ({pat(scan.OPEN_EXT)});;FITS ({pat(scan.FITS_EXT)});;TIFF ({pat(scan.TIFF_EXT)});;'
                f'RAW máy ảnh ({pat(camera.RAW_EXT)})')
            fits_ = [f for f in files if Path(f).suffix.lower() in scan.FITS_EXT]
            if len(fits_) > 1:                         # several stacks: combined by plate solve
                self._open_many(fits_)
                return
            d = (fits_ or files or [''])[0]
        else:
            d = QFileDialog.getExistingDirectory(self, 'Chọn thư mục ảnh', start)
        if d:
            self.i_path.setText(str(Path(d)))
            self._scan()

    @staticmethod
    def _open_job(path):
        r = scan.open_image(path)
        r['preview'] = scan.preview_rgb(r['file']['file'])
        return r
    # ---------- import: stacks from any camera / night
    def _open_many(self, files):
        self.i_path.setText(str(Path(files[0])))
        self.s_infos = []
        self.add_stack_files(files)

    def _add_stacks(self):
        have = [i['file'] for i in self.s_infos]
        r = self.scan_result or {}
        if not have and r.get('kind') == 'linear':
            have = [r['file']['file']]                     # the image already open is the first of the set
        start = str(Path(have[-1]).parent) if have else str(Path.home())
        files, _ = QFileDialog.getOpenFileNames(self, 'Chọn ảnh đã stack để ghép', start,
                                                'Ảnh FITS (*.fit *.fits *.fts *.FIT *.FITS *.FTS)')
        if files:
            self.add_stack_files(([] if self.s_infos else have) + files)

    def add_stack_files(self, files):
        from ..stages_wcs import describe_stack
        have = {i['file'] for i in self.s_infos}
        bad = []
        for f in files:
            f = str(Path(f))
            if f in have:
                continue
            try:
                self.s_infos.append(describe_stack(f))
            except Exception as e:  # noqa: BLE001 - shown to the user
                bad.append(f'{Path(f).name} ({_plain_error(str(e))})')
        self._refresh_stacks()
        if bad:
            self.s_status.setText('Không đọc được: ' + '; '.join(bad))
        if len(self.s_infos) < 2:                          # one readable image: open it on its own
            keep = self.s_infos[0]['file'] if self.s_infos else self.i_path.text()
            self.s_infos = []
            self.i_path.setText(keep)
            self._import_note = ('Không đọc được: ' + '; '.join(bad) + '. ') if bad else ''
            self._set_import_mode(0)
            return
        self.scan_result = None
        self._stacks_ui()
        if self.s_infos:
            if not self.i_target.text().strip():
                obj = next((i['object'] for i in self.s_infos if i['object']), '')
                if obj:
                    self.i_target.setText(obj)
            if not self.i_dest.text().strip() or Path(self.i_dest.text()).parent == Path.home() / 'Pictures' / 'AstroStudio':
                tgt = re.sub(r'[^\w\-]', '', self.i_target.text().replace(' ', ''))
                self.i_dest.setText(str(Path.home() / 'Pictures' / 'AstroStudio' / ((tgt or 'Ghep') + '_ghep')))
            self.s_table.selectRow(len(self.s_infos) - 1)

    def _remove_stacks(self):
        rows = sorted({i.row() for i in self.s_table.selectedIndexes()}, reverse=True)
        for r in rows:
            self.s_infos.pop(r)
        if len(self.s_infos) < 2:                          # back to opening one image
            keep = self.s_infos[0]['file'] if self.s_infos else ''
            self.s_infos = []
            self.i_path.setText(keep)
            self._set_import_mode(0)
            return
        self._refresh_stacks()

    def _refresh_stacks(self):
        from ..stages_wcs import default_ref
        t = self.s_table
        t.setRowCount(0)
        has_target = bool(self.i_target.text().strip())
        for info in self.s_infos:
            r = t.rowCount()
            t.insertRow(r)
            name = Path(info['file']).name
            name = name if len(name) <= 34 else '…' + name[-33:]
            sub = f"{info['width']}×{info['height']}" + (f" · {info['frames']} frame" if info['frames'] else '')
            it = QTableWidgetItem(f'{name}\n{sub}')
            it.setToolTip(info['file'])
            t.setItem(r, 0, it)
            t.setItem(r, 1, QTableWidgetItem(info['camera'] or '—'))
            sc = info['scale']
            t.setItem(r, 2, QTableWidgetItem('—' if not sc else f'{"" if info["solved"] else "~"}{sc:.2f}″/px'))
            t.setItem(r, 3, QTableWidgetItem(_solve_state(info, has_target)))
            t.setRowHeight(r, 44)
        t.resizeColumnsToContents()
        t.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        keep = self.s_ref.currentIndex()
        self.s_ref.blockSignals(True)
        self.s_ref.clear()
        if self.s_infos:
            auto = Path(self.s_infos[default_ref(self.s_infos)]['file']).name
            self.s_ref.addItem(f'Tự chọn: phủ rộng nhất ({auto})')
            for info in self.s_infos:
                self.s_ref.addItem(Path(info['file']).name)
            self.s_ref.setCurrentIndex(keep if 0 <= keep < self.s_ref.count() else 0)
        self.s_ref.blockSignals(False)
        n = len(self.s_infos)
        cams = sorted({i['camera'] for i in self.s_infos if i['camera']})
        todo = sum(not i['solved'] for i in self.s_infos)
        if not n:
            self.s_status.setText('')
        else:
            parts = [f'{n} ảnh', f'{len(cams)} máy ({", ".join(cams)})' if cams else '']
            if todo:
                parts.append(f'{todo} ảnh chưa định vị sao: app tự định vị, vài giây mỗi ảnh')
            self.s_status.setText(' · '.join(p for p in parts if p) + '.')
        self.b_stk_remove.setEnabled(n > 0)
        if self._many():
            self.b_create.setEnabled(True)

    def _stack_selected(self):
        rows = sorted({i.row() for i in self.s_table.selectedIndexes()})
        if not rows or rows[0] >= len(self.s_infos):
            self._show(None, self._import_hint())
            return
        f = self.s_infos[rows[0]]['file']
        self._show(None, f'Đang mở {Path(f).name}…')
        w = Worker(_fits_thumb, f)
        w.done.connect(lambda rgb, f=f: self._show(to_qimage(rgb), f'{Path(f).name} (kéo giãn tự động, chưa xử lý)', rgb=rgb))
        w.failed.connect(lambda m, f=f: self._show(None, f'{Path(f).name}: không mở được ({m})'))
        self._keep(w)

    def _create_stacks_project(self):
        from .. import camera
        from ..stages_wcs import default_ref
        infos, dest = self.s_infos, self.i_dest.text().strip()
        if not infos:
            self.s_status.setText('Chọn ít nhất hai ảnh để ghép.')
            return
        if not dest:
            self.s_status.setText('Chọn nơi lưu dự án.')
            return
        if Path(dest, 'project.json').exists():
            self.s_status.setText('Thư mục này đã có dự án — mở dự án đó, hoặc chọn thư mục khác.')
            return
        target = self.i_target.text().strip()
        ri = self.s_ref.currentIndex() - 1
        ri = ri if 0 <= ri < len(infos) else default_ref(infos)
        cam = infos[ri]['camera']
        name = Path(dest).name
        pl = presets.template('stacks', stacks=[i['file'].replace('\\', '/') for i in infos],
                              meta={'target': target} if target else {},
                              sensor=camera.spcc_sensor(cam) if cam else None,
                              preset=PRESETS[self.i_preset.currentIndex()],
                              align='wcs', frame=['ref', 'union'][max(0, self.s_frame.checkedId())], ref=ri)
        pl[-1]['params']['name'] = name
        try:
            Project.create(dest, name, pl)
        except Exception as e:  # noqa: BLE001
            self.s_status.setText(f'Không tạo được dự án: {e}')
            return
        self.open_project(dest)
        self.rail.select(3)

    def _scan(self):
        path = self.i_path.text().strip().strip('"')
        if not path or not Path(path).exists():
            self.i_status.setText('Không thấy file hay thư mục này. Kiểm tra lại đường dẫn.')
            return
        opening = self._opening()
        if self.s_infos:                                   # 'Mở' opens this one image again, on its own
            self.s_infos = []
            self._refresh_stacks()
            self._stacks_ui()
        self.i_status.setText('Đang đọc ảnh…' if opening else 'Đang quét…')
        self.b_scan.setEnabled(False)
        w = Worker(self._open_job if opening else scan.scan, path)
        w.done.connect(self._scan_done)
        w.failed.connect(lambda m: (self.i_status.setText(m.split(': ', 1)[1] if m.startswith('ValueError: ')
                                                          else f'Không đọc được: {m}'), self.b_scan.setEnabled(True)))
        self._keep(w)

    def _role_box(self, role):
        from .. import camera
        cb = QComboBox()
        for k in camera.ROLES:
            cb.addItem(camera.ROLE_VI[k], k)
        cb.setCurrentIndex(camera.ROLES.index(role))
        cb.currentIndexChanged.connect(lambda *_: self._update_estimate())
        cb.setAccessibleName('Loại frame')
        return cb

    def _scan_done(self, r):
        self.b_scan.setEnabled(True)
        if (r['kind'] == 'linear') != self._opening():
            return                       # the mode was switched while this ran
        if r['kind'] == 'none' and r.get('stacks'):
            # nothing to stack, but an already-stacked image is here: open that instead
            f = r['stacks'][0]
            self._import_note = 'Thư mục không có ảnh thô để stack nên app chuyển sang Mở ảnh. '
            self.i_path.setText(f['file'])
            self._set_import_mode(0)
            return
        self.scan_result = r
        t = self.i_table
        t.blockSignals(True)
        t.clear()
        t.setRowCount(0)
        kind = r['kind']
        self.i_failed.setVisible(kind == 'dwarf')
        if kind in ('camera', 'seestar'):
            t.setColumnCount(3)
            t.setHorizontalHeaderLabels(['Loại', 'Nhóm', 'Frame'])
            for gr in r['groups']:
                row = t.rowCount()
                t.insertRow(row)
                t.setCellWidget(row, 0, self._role_box(gr['role']))
                exp = f"{gr['exp']:g}s" if gr['exp'] >= 1 or not gr['exp'] else f"1/{round(1 / gr['exp'])}s"
                info = ' · '.join(x for x in (gr['camera'], exp, f"ISO {gr['iso']}" if gr['iso'] else '') if x)
                fn = Path(gr['folder']).name
                fn = fn if len(fn) <= 30 else '…' + fn[-29:]
                it = QTableWidgetItem(f"{fn}\n{info}")
                it.setToolTip(gr['folder'])
                t.setItem(row, 1, it)
                t.setItem(row, 2, QTableWidgetItem(str(gr['n'])))
                t.setRowHeight(row, 44)
            cams = sorted({gr['camera'] for gr in r['groups'] if gr['camera']})
            roles = {}
            for gr in r['groups']:
                roles[gr['role']] = roles.get(gr['role'], 0) + gr['n']
            parts = [f"{n} {k}" for k, n in roles.items() if k != 'skip']
            self.i_status.setText(f"{', '.join(cams) or 'Máy ảnh'}: {', '.join(parts)}."
                                  + ('' if 'dark' in roles else ' Không có dark: app tự xoá điểm nóng.')
                                  + ('' if 'flat' in roles else ' Không có flat: tối góc được gỡ ở bước nền, vết bụi sẽ còn.')
                                  + (f" Bỏ qua {len(r['stacks'])} ảnh đã stack ({', '.join(s['name'] for s in r['stacks'][:2])}"
                                     f"{', …' if len(r['stacks']) > 2 else ''}); muốn xử lý ảnh đó thì chọn Mở ảnh."
                                     if r.get('stacks') else ''))
            r['status'] = self.i_status.text()
            r['status_pano'] = f"{', '.join(cams) or 'Máy ảnh'}: {', '.join(parts)}."
            from .. import camera
            pix = camera.pixel_size(cams[0]) if cams else None
            self.i_pix.setValue(pix or (2.9 if kind == 'seestar' else 0))
            r['pixel_known'] = bool(pix)
            self.i_focal.setValue(0)
            self.i_pano.setChecked(bool(r.get('pano')))
            self._pano_toggled(self.i_pano.isChecked())
        elif kind == 'dwarf':
            t.setColumnCount(6)
            t.setHorizontalHeaderLabels(['Dùng', 'Phiên', 'Bộ lọc', 'Phơi / gain', 'Frame', 'Dark · flat'])
            cal = 'Có thư mục hiệu chuẩn CALI_FRAME.' if r['calib'] else 'Không thấy CALI_FRAME — stack không có dark/flat.'
            self.i_status.setText(f"Dwarf 3: {len(r['sessions'])} phiên. {cal}")
            for s in r['sessions']:
                row = t.rowCount()
                t.insertRow(row)
                chk = QTableWidgetItem()
                use = s['camera'] == 'tele' and s['ok'] + s['failed'] >= 10
                chk.setCheckState(Qt.CheckState.Checked if use else Qt.CheckState.Unchecked)
                t.setItem(row, 0, chk)
                txt = f"{s['target']} · {s['camera']}" + (f" · {s['temp'][0]}–{s['temp'][1]}°C" if s['temp'] else '')
                t.setItem(row, 1, QTableWidgetItem(txt))
                t.item(row, 1).setToolTip(s['folder'])
                t.setItem(row, 2, QTableWidgetItem(s['filter']))
                t.setItem(row, 3, QTableWidgetItem(f"{s['exp']:g}s · {s['gain']}"))
                t.setItem(row, 4, QTableWidgetItem(f"{s['ok']} + {s['failed']} failed"))
                t.setItem(row, 5, QTableWidgetItem((', '.join(s['darks']) + (f" · {s['flat']}" if s['flat'] else '')) or '—'))
            self.i_pix.setValue(2.0)
        elif kind == 'linear':
            from .. import camera
            f = r['file']
            size = f"{f['width']} × {f['height']}" if f['width'] else ''
            colour = 'màu' if f['channels'] == 3 else 'đơn sắc'
            if f['type'] == 'raw':
                exp = f"{f['exp']:g}s" if f['exp'] >= 1 or not f['exp'] else f"1/{round(1 / f['exp'])}s"
                facts = [f['camera'], exp, f"ISO {f['iso']}" if f['iso'] else '', 'một frame RAW, chưa stack']
            elif f['type'] == 'tiff':
                facts = [size, f"TIFF {f['bits']}-bit", colour]
            else:
                facts = [size, colour, f"{f['frames']} frame" if f['frames'] > 1 else '', f['camera'], f['program']]
            msg = f"{self._import_note}{f['name']}: {' · '.join(x for x in facts if x)}."
            self._import_note = ''
            if f['type'] == 'raw':
                msg += (' Một frame đơn nên nhiễu nhiều hơn ảnh stack. App tự debayer, không có dark/flat nên tối góc '
                        'được gỡ ở bước San nền.')
            elif f['type'] == 'tiff':
                msg += (' Ảnh 8-bit thường là ảnh đã chỉnh xong: app sẽ kéo giãn thêm nên dễ cháy sáng. Nên dùng TIFF '
                        '16 hoặc 32-bit chưa kéo giãn.' if f['stretched'] else
                        ' App coi file TIFF là ảnh tuyến tính (chưa kéo giãn).')
            elif f['cfa']:
                msg += ' File còn ở dạng CFA (chưa debayer) nên ảnh sẽ ra đen trắng; nên stack lại từ ảnh thô.'
            elif f['type'] == 'fits' and not f['stacked']:
                msg += ' File không ghi số frame: nếu đây là một frame đơn thì nên dùng Stack.'
            elif scan.needs_flatten(f):
                msg += ' Ảnh stack từ máy ảnh: app tự bật San nền. Nếu lúc stack đã dùng flat thì tắt ở trang Màu & nền.'
            pix = f['pixelsize'] or (camera.pixel_size(f['camera']) if f['camera'] else None)
            if not (pix and f['focal']):
                msg += (' File không ghi tiêu cự hoặc kích thước pixel: app tự tìm theo hình sao. Biết thì điền bên dưới '
                        'để bước định vị sao nhanh hơn.')
            self.i_status.setText(msg)
            self.i_pix.setValue(pix or 0)
            self.i_focal.setValue(f['focal'] or 0)
        else:
            t.setColumnCount(1)
            t.setHorizontalHeaderLabels(['—'])
            self.i_status.setText('Không thấy ảnh RAW, FITS, Dwarf hay Seestar trong thư mục này.')
        t.resizeColumnsToContents()
        t.horizontalHeader().setSectionResizeMode(1 if t.columnCount() > 1 else 0, QHeaderView.ResizeMode.Stretch)
        t.blockSignals(False)
        self._show_import_preview(r)
        tgt = r.get('target') or ''
        self.i_target.setText(tgt)
        self._target_changed(tgt)
        src = Path(r['file']['file']) if kind == 'linear' else Path(self.i_path.text())
        name = re.sub(r'[^\w\-]', '', (tgt or (src.stem if kind == 'linear' else src.name)).replace(' ', '')) or 'Du_an'
        self.i_dest.setText(str(Path.home() / 'Pictures' / 'AstroStudio' / name))
        self.b_create.setEnabled(kind != 'none')
        self._stacks_ui()
        self._update_estimate()

    def _import_hint(self):
        return ('Kéo một file ảnh (FITS, TIFF, RAW), hoặc nhiều FITS để ghép, vào cửa sổ, hoặc bấm "Chọn…"' if self._opening()
                else 'Kéo thư mục ảnh vào cửa sổ, hoặc bấm "Chọn…"')

    def _show_import_preview(self, r):
        """Centre view of the Import screen; kept so coming back to this step shows it again."""
        from .. import camera
        self._import_view = None
        if r and r.get('kind') == 'linear':
            f, pv = r['file'], r.get('preview')
            how = {'raw': 'ảnh xem trước nhúng của máy', 'tiff': 'ảnh gốc' if f['stretched'] else None}.get(f['type'])
            self._import_view = (to_qimage(pv), f"{f['name']} ({how or 'xem nhanh, kéo giãn tự động'}, chưa xử lý)", pv) \
                if pv is not None else (None, f"{f['name']}: không có ảnh xem trước", None)
        first = next((g['files'][0] for g in (r or {}).get('groups', []) if g['role'] == 'light'), None)
        if first and r.get('kind') != 'dwarf':
            jpg = camera.embedded_jpeg(first)
            img = QImage.fromData(jpg) if jpg else None
            self._import_view = (img, f'Ảnh light đầu tiên: {Path(first).name} (ảnh xem trước của máy, chưa xử lý)', None) \
                if img is not None and not img.isNull() else (None, f'{Path(first).name}: không có ảnh xem trước nhúng', None)
        if self._import_view:
            self._show(self._import_view[0], self._import_view[1], rgb=self._import_view[2])
        else:
            self._show(None, self._import_hint())

    def _target_changed(self, text):
        from .. import camera
        hit = camera.lookup(text.strip()) if text.strip() else None
        if hit:
            self.i_target_hint.setText(f'✓ {hit[2]} · RA {hit[0]:.2f}°, Dec {hit[1]:+.2f}°')
            galaxy = re.match(r'^(M(31|33|51|63|64|65|66|74|77|81|82|83|101|104|106|108|109|110)|NGC\s?(891|253|4565|7331|2403))$',
                              hit[2].replace(' ', ''), re.I)
            self.i_preset.setCurrentIndex(PRESETS.index('galaxy' if galaxy else presets.DEFAULT))
        elif text.strip():
            self.i_target_hint.setText('Không có trong danh mục Messier/NGC/IC. Vẫn chạy được: app tự dò vị trí theo các sao '
                                       'trong ảnh.')
        else:
            self.i_target_hint.setText('Có thể để trống: app tự dò vị trí theo các sao trong ảnh.')
        for r, info in enumerate(getattr(self, 's_infos', [])):
            it = self.s_table.item(r, 3)
            if it:
                it.setText(_solve_state(info, bool(text.strip())))

    def _groups_with_roles(self):
        r = self.scan_result or {}
        out = []
        for i, gr in enumerate(r.get('groups', [])):
            cb = self.i_table.cellWidget(i, 0)
            out.append({**gr, 'role': cb.currentData() if cb else gr['role']})
        return out

    def _chosen(self):
        r = self.scan_result or {}
        if r.get('kind') == 'dwarf':
            rows = [i for i in range(self.i_table.rowCount())
                    if self.i_table.item(i, 0) and self.i_table.item(i, 0).checkState() == Qt.CheckState.Checked]
            return [r['sessions'][i] for i in rows]
        return self._groups_with_roles()

    def _update_estimate(self):
        r = self.scan_result or {}
        kind = r.get('kind')
        if kind == 'dwarf':
            ch = self._chosen()
            if not ch:
                self.i_est.setText('Chưa chọn phiên nào.')
                return
            e = scan.estimate(ch)
            warn = ' Các phiên khác bộ lọc sẽ được stack riêng rồi ghép.' if len({s['filter'] for s in ch}) > 1 else ''
        elif kind in ('camera', 'seestar'):
            gs = self._groups_with_roles()
            lights = [f for gr in gs if gr['role'] == 'light' for f in gr['files']]
            e = scan.estimate_pano(lights) if self._pano_import() and lights else scan.estimate_camera(gs)
            if not e:
                self.i_est.setText('Chưa có nhóm nào là Light.')
                return
            warn = ''
        else:
            self.i_est.setText('')
            return
        self.i_est.setText(f"{e['frames']} ảnh light · dữ liệu vào {e['input_gb']:.1f} GB · cần trống tạm ~"
                           f"{max(1, round(e['peak_gb']))} GB · ước tính {_dur(e['minutes'] * 60)}.{warn}")

    def _create_project(self):
        if self._many():
            return self._create_stacks_project()
        r = self.scan_result
        dest = self.i_dest.text().strip()
        if not r or not dest:
            return
        if Path(dest, 'project.json').exists():
            self.i_status.setText('Thư mục này đã có dự án — mở dự án đó, hoặc chọn thư mục khác.')
            return
        preset = PRESETS[self.i_preset.currentIndex()]
        target = self.i_target.text().strip()
        pix = self.i_pix.value() or None
        name = Path(dest).name
        if r['kind'] == 'linear':
            from .. import camera
            f = r['file']
            meta = {k: v for k, v in (('target', target), ('pixelsize', pix), ('focal', self.i_focal.value() or None),
                                      ('camera', f['camera'])) if v}
            pl = presets.template('linear', linear=f['file'].replace('\\', '/'), meta=meta, preset=preset,
                                  sensor=camera.spcc_sensor(f['camera']) if f['camera'] else None)
            if scan.needs_flatten(f):
                presets.set_flatten(pl, True)   # same rule as the Stack path: a camera picture without flats
        elif r['kind'] == 'dwarf':
            ch = self._chosen()
            if not ch:
                self.i_status.setText('Chọn ít nhất một phiên.')
                return
            pl = presets.template('dwarf', sessions=[s['folder'].replace('\\', '/') for s in ch],
                                  calib_dir=(r['calib'] or '').replace('\\', '/'), preset=preset)
            pl[0]['params']['include_failed'] = self.i_failed.isChecked()
            pl[0]['params']['ref_filter'] = 'Astro' if any('astro' in s['filter'].lower() for s in ch) else ch[0]['filter']
            if not r['calib']:
                pl[0]['params'].pop('calib_dir')
        else:
            by = {}
            for gr in self._groups_with_roles():
                by.setdefault(gr['role'], []).extend(f.replace('\\', '/') for f in gr['files'])
            if not by.get('light'):
                self.i_status.setText('Cần ít nhất một nhóm là Light.')
                return
            if self._pano_import():
                if not self.i_focal.isHidden() and not self.i_focal.value():
                    self.i_status.setText('Ảnh không ghi tiêu cự. Điền tiêu cự ống kính ở ô bên dưới để app định vị sao.')
                    return
                pl = presets.template('pano', lights=by['light'], pixelsize=None if r.get('pixel_known') else pix,
                                      focal=self.i_focal.value() if not self.i_focal.isHidden() else None)
            else:
                pl = presets.template('camera', lights=by['light'], darks=by.get('dark'), flats=by.get('flat'),
                                      bias=by.get('bias'), darkflats=by.get('darkflat'), target=target, pixelsize=pix,
                                      preset=preset, flatten=False if r['kind'] == 'seestar' else None)
            if r['kind'] == 'seestar':
                pl[0]['params'].update({'camera': 'Seestar', 'focal': 250 if pix and pix < 2.5 else 150})
        pl[-1]['params']['name'] = name
        try:
            Project.create(dest, name, pl)
        except Exception as e:  # noqa: BLE001
            self.i_status.setText(f'Không tạo được dự án: {e}')
            return
        self.open_project(dest)
        self.rail.select(3)

    # ---------- qc
    def _fill_qc(self):
        self.q_table.setRowCount(0)
        pano = self._is_pano()
        self.q_sub.setText(self.QC_HELP[pano])
        self.q_pano.setVisible(pano)
        if pano:
            return self._fill_qc_pano()
        self.q_table.setHorizontalHeaderLabels(['Lô', 'Frame', 'FWHM', 'Trọng số'])
        art = self._art('combine') or self._art('stack_dwarf') or {}
        info = art.get('combine_info') or art.get('stacks_info') or []
        for j, s in enumerate(info):
            r = self.q_table.rowCount()
            self.q_table.insertRow(r)
            name = s.get('name') or Path(s.get('file', f'lô {j + 1}')).stem.replace('stk_', '')
            if s.get('camera'):
                name = f"{name}{' (mốc)' if s.get('reference') else ''}\n{s['camera']}"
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
        if self.q_table.rowCount() == 0:
            self.q_note.setText('Chưa có lô nào — chạy bước Stack trước. (Xem từng frame sẽ có ở bản sau.)')
        elif offs:
            self.q_note.setText(f'Ghép theo toạ độ sao (plate solve): sau khi khớp, sao của các stack lệch nhau '
                                f'{max(offs):.2f} px (trung vị). Trọng số tính theo nhiễu và độ nét đo bằng giây cung, '
                                f'nên so được giữa các máy. Ảnh giữa: độ phủ sau khi ghép.')
        else:
            self.q_note.setText('Ảnh giữa: độ phủ sau khi ghép (sáng = nhiều frame chồng lên). Viền được cắt ở '
                                'vùng phủ dưới 45%.' if cov else '')
        self._show(cov, 'Độ phủ của ảnh ghép' if cov else 'Chưa có ảnh độ phủ')

    # ---------- run
    def _fill_run(self):
        rows = self.proj.status()
        self.r_list.setRowCount(0)
        self._run_row = None
        err, solve = '', False
        lost = (self._art('solve') or {}).get('meta', {}).get('solved') is False     # the run went on without the position
        for sid, s, sec, e in rows:
            r = self.r_list.rowCount()
            self.r_list.insertRow(r)
            self.r_list.setItem(r, 0, QTableWidgetItem(f'{sid[:2]}  {STAGE_NAMES.get(sid[3:], sid[3:])}'))
            word = {'done': '✓ xong', 'FAILED': '✕ lỗi', 'stale': '● cần chạy lại', 'todo': '○ chưa chạy'}[s]
            if s == 'done' and self.proj.data['pipeline'][r].get('params', {}).get('off'):
                word = '– đã tắt'
            if s == 'done' and lost and sid[3:] == 'solve':
                s, word = 'stale', '! bỏ qua'
            if self.proc and sid == getattr(self, '_running_sid', None):
                word = '◐ đang chạy'
                self._run_row = r
            it = QTableWidgetItem(word)
            it.setForeground(_qcolor({'done': 'ok', 'FAILED': 'err', 'stale': 'warn'}.get(s, 'label2')))
            self.r_list.setItem(r, 1, it)
            self.r_list.setItem(r, 2, QTableWidgetItem(_dur(float(sec)) if sec not in ('', None) else ''))
            if s == 'FAILED':
                solve = sid[3:] == 'solve'
                err = f'{STAGE_NAMES.get(sid[3:], sid)} bị lỗi: {_plain_error(e)}' + ('' if solve else
                      '\nSửa nguyên nhân rồi bấm "Chạy tất cả": các bước đã xong được giữ, app chạy tiếp từ bước lỗi.')
        _set_prop(self.r_err, 'mild', lost and not err)
        _set_prop(self.r_err_text, 'mild', lost and not err)
        if lost and not err:
            solve = True
            err = ('Chưa định vị được sao trong ảnh này. App vẫn chạy tiếp và cân màu theo các sao trong ảnh. '
                   'Muốn màu chuẩn hơn: nhập tên đối tượng rồi bấm "Định vị lại".')
        self.r_err_text.setText(err)
        self.r_fix.setVisible(solve)
        QTimer.singleShot(0, self._fit_panel)
        self.r_err.setVisible(bool(err))
        self._fill_ai()

    def _solve_again(self):
        from .. import camera
        name = self.r_target.text().strip()
        if not self.proj or self.proc or not name:
            return
        if not camera.lookup(name):
            self.r_err_text.setText(f'Không có "{name}" trong danh mục Messier/NGC/IC. Thử tên khác, vd. M42 hay NGC 7000.')
            return
        self.proj.data['pipeline'][self.proj.index_of('solve')].setdefault('params', {})['target'] = name
        self.proj.save()
        self.start_run()

    # ---------- AI steps: switches and time warning
    def _ai_params(self, step):
        """The step's params dict (live, in the project), or None when the pipeline has no such step."""
        try:
            return self.proj.data['pipeline'][self.proj.index_of(step)].setdefault('params', {})
        except KeyError:
            return None

    def _ai_size(self):
        """(w, h, known) of the image the AI steps get: read from the newest finished step before them."""
        st = self.proj.data['state']
        names = [s['stage'] for s in self.proj.data['pipeline']]
        first = min((names.index(n) for n in ('sharpen', 'denoise') if n in names), default=0)
        for j in range(first - 1, -1, -1):
            rec = st.get(self.proj.stage_id(j)) or {}
            art = rec.get('art') or {}
            f = art.get('linear') or (art.get('stacks') or [None])[0]
            if rec.get('status') == 'done' and f and Path(f).exists():
                if getattr(self, '_ai_size_for', (None,))[0] != f:
                    try:
                        from astropy.io import fits
                        h = fits.getheader(f)
                        self._ai_size_for = (f, (int(h['NAXIS1']), int(h['NAXIS2']), True))
                    except Exception:  # noqa: BLE001
                        continue
                return self._ai_size_for[1]
        return 6000, 4000, False            # not stacked yet: a typical 24 MP camera frame

    def _ai_note(self, step, p):
        from .. import aispeed, tools
        if not hasattr(self, '_hw'):
            self._hw = aispeed.hardware()
            self._cc_models = tools.load().get('cosmic_clarity_models')
        w, h, known = self._ai_size()
        sec, how = aispeed.estimate(step, w, h, lite=bool(p.get('lite')), device=p.get('device', 'auto'),
                                    models_dir=self._cc_models, hw=self._hw)
        cpu = re.sub(r'\((R|TM)\)|\s+CPU\s*@.*$|\s+\d+-Core Processor$', '', self._hw['cpu']).strip() or 'CPU'
        size = f'ảnh {w * h / 1e6:.0f} MP' if known else 'ảnh 24 MP (chưa stack nên lấy cỡ thường gặp)'
        return (f'⚠ Chậm: khoảng {_dur(sec)} cho {size}',
                f'{cpu}, {self._hw["threads"]} luồng · {how}')

    def _fill_ai(self):
        idle = self.proc is None
        ps = {s: self._ai_params(s) for s in self.r_ai}
        shown = any(p is not None for p in ps.values())
        self.r_ai_head.setVisible(shown)
        self.r_ai_help.setVisible(shown)
        for step, (cb, note, detail) in self.r_ai.items():
            p = ps[step]
            cb.setVisible(p is not None)
            if p is None:
                note.hide()
                detail.hide()
                continue
            on = not p.get('off')
            cb.setChecked(on)
            cb.setEnabled(idle)
            warn, why = self._ai_note(step, p) if on else ('Đã tắt: bước này được bỏ qua', '')
            note.setText(warn)
            note.setStyleSheet(f"color:{C['warn' if on else 'label2']}")
            note.show()
            detail.setText(why)
            detail.setVisible(bool(why))
        dn = ps.get('denoise')
        self.r_speed_box.setVisible(dn is not None)
        self.r_speed.button(1 if dn and dn.get('lite') else 0).setChecked(True)
        for b in self.r_speed.buttons():
            b.setEnabled(bool(dn is not None and idle and not dn.get('off')))

    def _toggle_ai(self, step, on):
        p = self._ai_params(step) if self.proj and not self.proc else None
        if p is None:
            return self._fill_run()
        if on:
            p.pop('off', None)              # on = no key at all, so the earlier cache key comes back
        else:
            p['off'] = True
        self.proj.save()
        self._fill_run()
        self.update_rail()

    def _set_speed(self, i):
        dn = self._ai_params('denoise') if self.proj and not self.proc else None
        if dn is None:
            return self._fill_run()
        if i == 1:
            dn['lite'] = True
        else:
            dn.pop('lite', None)            # "Đẹp" = no key at all, so the old cache key comes back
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
        args = ['-s', '-u', '-m', 'astrostudio', 'run', str(self.proj.root)]
        if start is not None:
            if force_from:
                # invalidate this stage so it re-runs; later stages follow from the key chain
                self.proj.data['state'].pop(start, None)
                self.proj.save()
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
        self.b_stop.setEnabled(True)
        self.h_prog.setRange(0, 1000)
        self.h_prog.setValue(0)
        self.h_prog.show()
        self.h_pct.setText('0%')
        self.h_pct.show()
        self.h_status.setText('Đang chuẩn bị…')
        self.update_rail(running_sid='')

    def stop_run(self):
        if self.proc and self.proc.state() != QProcess.ProcessState.NotRunning:
            pid = self.proc.processId()
            # kill the whole tree: the engine starts Siril / StarNet / Python helpers
            subprocess.run(['taskkill', '/F', '/T', '/PID', str(pid)], capture_output=True,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            self.h_status.setText('Đã dừng. Bước đang chạy dở sẽ chạy lại từ đầu lần sau.')

    def _on_output(self):
        data = bytes(self.proc.readAllStandardOutput()).decode('utf-8', errors='replace')
        for line in data.splitlines():
            if not line.strip():
                continue
            self.log.appendPlainText(line)
            self.log_last.setText(line[-160:])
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
                self.h_status.setText('Có lỗi — xem bước Chạy')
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
        """Steps that report no % (Siril registration, StarNet): estimate from the last run's duration."""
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
        parts = [f'Đang chạy: {name}']
        if self._sub > 0:
            parts[0] += f' {"" if self._real_pct else "~"}{int(self._sub * 100)}%'
        if self._sub_label:
            parts.append(self._sub_label)
        el = time.time() - getattr(self, '_real_t0', self._stage_t0)
        gained = self._sub - getattr(self, '_real_s0', 0.0)
        if self._real_pct and gained > 0.05 and self._sub < 1 and el > 15:
            left = el / gained * (1 - self._sub)
            parts.append(f'còn ~{max(1, round(left / 60))} phút' if left >= 60 else 'sắp xong')
        self.h_status.setText(' · '.join(parts) + f'  (bước {self._run_done + 1}/{self._run_total})')
        r = getattr(self, '_run_row', None)
        if r is not None and r < self.r_list.rowCount() and self._sub > 0:
            it = self.r_list.item(r, 1)
            if it is not None and it.text().startswith('◐'):
                it.setText(f'◐ đang chạy {"" if self._real_pct else "~"}{int(self._sub * 100)}%')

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
        rows = self.proj.status() if self.proj else []
        failed = any(r[1] == 'FAILED' for r in rows)
        if ok and not failed:
            self.h_status.setText('Đã xong tất cả các bước')
        elif failed:
            self.h_status.setText('Có bước bị lỗi — xem bước Chạy')
        else:
            last = self.log_last.text()
            self.h_status.setText(f'Chạy bị ngắt (mã {code}): {last[-120:]}' if last else f'Chạy bị ngắt (mã {code})')
        self.update_rail()
        self.refresh_step()

    # ---------- colour & background
    def _fill_color(self):
        names = [s['stage'] for s in self.proj.data['pipeline']]
        self.stack.widget(4).setEnabled('bge' in names)
        self.stack.widget(4).widget().setVisible(not self._is_pano())       # nothing here applies to a pano
        if self._is_pano():
            self.c_info.setText('')
            return self._show(None, 'Dự án pano cân màu theo sao lúc ghép; quầng sáng chỉnh ở trang Hoàn thiện.')
        self.c_flat.setChecked('flatten_bg' in names)
        self.c_flat.setEnabled('starnet' in names and 'finish' in names)
        d = self._stage_dir('bge')
        img = load_qimage(d / 'removed_model.png') if d else None
        self._show(img, 'Phần nền đã gỡ (phóng đại độ tương phản)' if img else 'Chưa chạy bước gỡ nền')
        try:
            p = self.proj.data['pipeline'][self.proj.index_of('bge')].get('params', {})
            m = p.get('method', 'subsky')
            gi = self.c_method.findData('graxpert')
            if m == 'graxpert' and gi < 0:          # older projects only: new ones are offered our own method
                self.c_method.addItem('AI (GraXpert, dự án cũ)', 'graxpert')
            elif m != 'graxpert' and gi >= 0:
                self.c_method.removeItem(gi)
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
            bits.append(f"Tâm ảnh RA {meta['ra']:.3f}°, Dec {meta['dec']:.3f}°")
        if meta.get('sensor'):
            bits.append(f"Cảm biến {meta['sensor']}, bộ lọc {meta.get('spcc_filter') or meta.get('filter') or '—'}")
        st = {sid[3:]: s for sid, s, *_ in self.proj.status()}
        lost = meta.get('solved') is False
        bits.append('Định vị sao: ' + {'done': '! không định vị được, đã bỏ qua' if lost else '✓ thành công', 'FAILED': '✕ lỗi'}.get(st.get('solve'), '○ chưa chạy'))
        how = meta.get('color_method', 'stars' if lost else 'spcc' if meta.get('sensor') else 'pcc')
        bits.append({'pcc': 'Cân màu theo màu sao (PCC): ', 'stars': 'Cân màu theo sao trong ảnh: ',
                     'sky': 'Cân màu theo nền trời: ', 'none': 'Ảnh đơn sắc, không cân màu: '}.get(
                         how, 'Cân màu theo phổ sao (SPCC): ') + {'done': '✓ đã áp dụng', 'FAILED': '✕ lỗi'}.get(st.get('spcc'), '○ chưa chạy'))
        self.c_info.setText('\n'.join(bits))

    def _bge_method_changed(self, _=None):
        m = self.c_method.currentData()
        for w in (self.c_degree_lbl, self.c_degree):
            w.setVisible(m == 'subsky')
        for w in (self.c_smooth_lbl, self.c_smooth):
            w.setVisible(m == 'astro')
        self.c_method_help.setText({
            'astro': 'Tự tìm vùng tinh vân, thiên hà rồi gỡ ánh sáng đô thị và tối góc quanh nó, kể cả nền cong. '
                     'Chạy vài giây, không cần công cụ ngoài. Tinh vân phủ gần kín khung: tăng độ mượt.',
            'subsky': 'Một mặt phẳng hoặc đa thức bậc thấp: an toàn khi vật thể phủ gần kín khung, '
                      'nhưng không gỡ được tối góc hay nền cong.',
            'graxpert': 'Dự án này đang dùng GraXpert. Chọn cách khác thì không cần GraXpert nữa.',
        }.get(m, ''))

    def _apply_bge(self):
        if not self.proj or self.proc:
            return
        i = self.proj.index_of('bge')
        p = self.proj.data['pipeline'][i].setdefault('params', {})
        old = p.get('method', 'subsky')
        p['method'] = self.c_method.currentData() or 'subsky'
        if p['method'] == 'subsky':
            p['degree'] = self.c_degree.value()
        elif p['method'] == 'astro':
            # 'degree' and 'smoothing' mean other things to subsky and GraXpert: never carry them over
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

    # ---------- finish
    def _enter_finish(self):
        if not self.proj:
            return
        pano = self._is_pano()
        self.f_pages.setCurrentIndex(int(pano))
        if pano:
            return self._enter_finish_pano()
        try:
            fi = self.proj.index_of('finish')
        except KeyError:
            self._show(None, 'Dự án này không có bước hoàn thiện')
            return
        st = self.proj.data['pipeline'][fi].get('params', {})
        preset = st.get('preset', 'nebula')
        self.f_preset.button(PRESETS.index(preset) if preset in PRESETS else 0).setChecked(True)
        p = preset_params(preset)
        p.update({k: v for k, v in st.items() if k != 'preset'})
        self._set_ui(ui_from_params(p))
        art = self.proj.data['state'].get(self.proj.stage_id(fi - 1), {})
        ok = art.get('status') == 'done' and 'starless' in art.get('art', {})
        if not ok:
            self._show(None, 'Cần chạy tới bước Tách sao trước khi hoàn thiện')
            self.f_status.setText('Chưa có ảnh tách sao. Bấm "Chạy tất cả".')
            return
        a = art['art']
        self._start_preview((a['linear'], a['starless']), 'finish')

    def _finish_note(self, text):
        (self.n_status if self._is_pano() else self.f_status).setText(text)

    def _start_preview(self, key, stage):
        if self.preview is None or self.preview.paths != key:
            self._stop_preview()
            self._finish_note('Đang nạp ảnh để xem trước…')
            img = load_qimage(self._stage_dir(stage) / 'preview.jpg')
            self._show(img, 'Đang nạp bản xem trước…')
            self.preview = PreviewThread(*key, crops=[s.get('params', {}) for s in self.proj.data['pipeline']
                                                      if s['stage'] == 'crop'], pano=stage == 'pano_finish')
            self.preview.loaded.connect(self._preview_loaded)
            self.preview.ready.connect(self._preview_ready)
            self.preview.failed.connect(lambda m: self._finish_note(f'Xem trước lỗi: {m}'))
            self.preview.start()
        else:
            self._request_preview()

    def _preview_loaded(self, before):
        self._before = to_qimage(before)
        self._request_preview()

    def _set_ui(self, ui):
        self.ui_vals = dict(ui)
        self.ui_vals['hsl'] = {k: list(v) for k, v in (ui.get('hsl') or {}).items()}
        for k, r in self.f_rows.items():
            if k in ui and ui[k] is not None:
                r.set_value(ui[k])
        self.f_bands.set_edited(self.ui_vals['hsl'].keys())
        self._band_changed(self.f_bands.current)
        self.f_flatten.blockSignals(True)
        self.f_flatten.setChecked(ui.get('flatten', True))
        self.f_flatten.blockSignals(False)
        self._show_rows()

    def _load_preset(self, idx):
        name = PRESETS[idx]
        p = preset_params(name)
        if name != 'clean' and self.proj and any(s['stage'] == 'flatten_bg' for s in self.proj.data['pipeline']):
            p.update(presets.FLAT_SKY_FINISH)            # as set_flatten() does for a new project
        ui = ui_from_params(p)
        for k, r in self.f_rows.items():
            if k in ui:
                r.set_default(ui[k])
        self._set_ui(ui)
        self._debounce.start()

    VIEWS = ('final', 'ha', 'rgb', 'sky', 'stars')
    VIEW_HINT = ('Ảnh hoàn chỉnh',
                 'Lớp Ha: phần đỏ dư sau khi trừ ánh sáng cùng màu với sao. Đã áp thanh Ha.',
                 'Lớp RGB: bụi, tinh vân phản xạ, OIII, thân thiên hà. Đã áp thanh RGB.',
                 'Nền trời: vùng các thanh Nền trời chỉnh. Đối tượng được làm tối đi để dễ thấy nền.',
                 'Lớp sao, sau các thanh Sao.')

    def _set_view(self, idx):
        if not self._is_pano():
            self.f_view_hint.setText(self.VIEW_HINT[idx])
            self.f_view_hint.setVisible(idx > 0)
        self._finish_note('Đang cập nhật…')
        self._request_preview()

    def _set_mode(self, idx):
        self._show_rows()

    def _show_rows(self):
        """detail rows only in 'Chi tiết'; rows the chosen look does not read, never"""
        detail, clean = self.f_mode.checkedId() == 1, self.ui_vals.get('look') == 'clean'
        for w in {*self.f_detail, *self.f_unused}:
            w.setVisible((detail or w not in self.f_detail) and not (clean and w in self.f_unused))

    BAND_HINT = {'red': 'H-alpha, vùng phát xạ', 'orange': 'lõi thiên hà, bụi ấm', 'yellow': 'lõi thiên hà, sao già',
                 'green': 'thường là nhiễu màu, nên giảm', 'teal': 'OIII, lõi tinh vân hành tinh',
                 'blue': 'OIII, tinh vân phản xạ, nhánh xoắn', 'purple': 'nền trời tông lạnh',
                 'magenta': 'Ha + OIII trộn, nền tông hồng'}

    def _band_changed(self, band):
        vals = (self.ui_vals.get('hsl') or {}).get(band, [0.0, 0.0, 0.0])
        for k, x in zip(('hsl_h', 'hsl_s', 'hsl_l'), vals):
            self.f_rows[k].set_value(x)
            self.f_rows[k].set_default(0.0)
        self.f_band_name.setText(f'Dải đang chọn: {self.f_bands.name(band)} · {self.BAND_HINT[band]}')

    def _slider_changed(self, key, val):
        if key in ('hsl_h', 'hsl_s', 'hsl_l'):
            band = self.f_bands.current
            hsl = self.ui_vals.setdefault('hsl', {})
            cur = hsl.setdefault(band, [0.0, 0.0, 0.0])
            cur[('hsl_h', 'hsl_s', 'hsl_l').index(key)] = val
            if not any(cur):
                hsl.pop(band)
            self.f_bands.set_edited(hsl.keys())
            self.f_status.setText('Đang cập nhật…')
            self._debounce.start()
            return
        self.ui_vals[key] = val
        self._finish_note('Đang cập nhật…')
        self._debounce.start()

    def _request_preview(self):
        if self.preview and self.preview.prev is not None and self.preview.pano:
            self.preview.request(self.ui_vals, ('final', 'line')[max(0, self.n_view.checkedId())])
        elif self.preview and self.preview.prev is not None:
            self.preview.request(params_from_ui(self.ui_vals), self.VIEWS[max(0, self.f_view.checkedId())])

    def _preview_ready(self, final, shown, ms):
        self._last_final = final
        if self.rail.current != 5:                       # finished after the user moved on; step 6 asks again when opened
            return
        img = to_qimage(final)
        self.viewer.set_images(img, getattr(self, '_before', None))
        self.viewer.set_split(self.b_split.isChecked())
        self.hist.set_image(final)
        view = self.n_view if self._is_pano() else self.f_view
        vi = (('final', 'line') if self._is_pano() else self.VIEWS).index(shown)       # what was drawn, not what is ticked now
        what = 'Xem trước' if vi == 0 else view.button(vi).text() if self._is_pano() else f"Lớp {view.button(vi).text()}"
        self.v_caption.setText(f'{what} {img.width()}×{img.height()} · {ms} ms')
        self._finish_note('Bản xem trước thu nhỏ. Bấm "Render đầy đủ" để áp dụng lên ảnh gốc.')

    def _stop_preview(self):
        t, self.preview = self.preview, None
        if t is None:
            return
        for sig in (t.loaded, t.ready, t.failed):        # a picture finished late must not land in the next project
            sig.disconnect()
        t.stop()
        if not t.wait(3000):                             # still rendering: keep the object until the thread has ended
            self._workers.append(t)
            t.finished.connect(lambda: self._workers.remove(t) if t in self._workers else None)

    def apply_finish(self):
        if not self.proj or self.proc:
            return
        if self._is_pano():
            self.proj.data['pipeline'][self.proj.index_of('pano_finish')]['params'] = {
                k: round(x, 4) for k, x in self.ui_vals.items() if abs(x - nightscape.DEFAULTS[k]) > 1e-9}
            self.proj.save()
            return self.start_run()
        fi = self.proj.index_of('finish')
        preset = PRESETS[self.f_preset.checkedId()]
        base = preset_params(preset)
        p = params_from_ui(self.ui_vals) if self.ui_vals else {}
        diff = {k: v for k, v in p.items() if base.get(k) != v}
        self.proj.data['pipeline'][fi]['params'] = {'preset': preset, **diff}
        self.proj.save()
        self.start_run()

    def view_actual(self):
        if self.rail.current == 5 and self.proj:
            d = self._stage_dir('pano_finish' if self._is_pano() else 'finish')
            if d and (d / 'finish.tif').exists():
                from ..imageio import read_tif16
                a = read_tif16(d / 'finish.tif')
                self.viewer.set_images(to_qimage(a), None)
                self.b_split.setChecked(False)
                self.v_caption.setText(f'Render đầy đủ {a.shape[1]}×{a.shape[0]} (lần gần nhất)')
        self.viewer.actual_size()

    # ---------- export
    def _fill_export(self):
        try:
            ei = self.proj.index_of('export')
        except KeyError:
            return
        rec = self.proj.data['state'].get(self.proj.stage_id(ei), {})
        outs = (rec.get('art') or {}).get('outputs') or []
        ok = rec.get('status') == 'done'
        self.e_files.setText('\n'.join(Path(o).name for o in outs) if ok and outs else 'Chưa có.')
        self.e_files.setToolTip('\n'.join(outs) if ok else '')
        prev = next((o for o in outs if o.endswith('_preview.jpg')), None)
        img = load_qimage(prev) if ok else None
        self._show(img, 'Ảnh đã xuất' if img else 'Chưa xuất ảnh')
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

    # ---------- misc
    def check_tools(self):
        from .. import tools
        cfg = tools.load()
        bad = []
        self.log.appendPlainText('Kiểm tra công cụ:')
        for k, v, ok, _ in tools.check(cfg):
            name = TOOL_NAMES.get(k, k)
            if not ok:
                bad.append(name)
            elif k == 'gaia_photo_catalog':
                n = len(list(Path(v).glob('*_xpsamp_*.dat')))
                name += f' (có {n}/48 vùng trời, vùng khác cân màu bằng PCC)'
            elif v is None:
                name += ' (không có, không bắt buộc)'
            self.log.appendPlainText(f"  {'✓' if ok else '✕ THIẾU'}  {name}" + (f'  —  {v}' if v else ''))
        self.say('Thiếu công cụ: ' + ', '.join(bad) if bad else 'Đủ công cụ, sẵn sàng chạy', error=bool(bad))
        if not self.b_log.isChecked():
            self.b_log.toggle()
        QTimer.singleShot(0, lambda: self.log.verticalScrollBar().setValue(self.log.verticalScrollBar().maximum()))

    def say(self, msg, error=False):
        self.h_status.setText(msg)
        self.log.appendPlainText(('!! ' if error else '') + msg)

    def _keep(self, w):
        self._workers.append(w)
        w.finished.connect(lambda: self._workers.remove(w) if w in self._workers else None)
        w.start()

    def closeEvent(self, e):
        self._stop_preview()
        if self.proc:
            self.stop_run()
        super().closeEvent(e)

    def showEvent(self, e):
        super().showEvent(e)
        if not getattr(self, '_sized', False):
            self._sized = True
            self.rail.compact = self.width() < 1100
            r = 56 if self.rail.compact else 208
            self.rail.setMinimumWidth(r)
            p = 460 if self.rail.current == 1 else 340
            self.split.setSizes([r, max(300, self.width() - r - p), p])

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if not getattr(self, '_sized', False):
            return
        compact = self.width() < 1100
        if compact != self.rail.compact:
            self.rail.compact = compact
            sizes = self.split.sizes()
            sizes[0] = 56 if compact else 208
            self.rail.setMinimumWidth(sizes[0])
            self.rail.setMaximumWidth(56 if compact else 16777215)
            self.split.setSizes(sizes)


# ------------------------------------------------------------------ small utils
def _solve_state(info, has_target):
    if info['solved']:
        return 'Có sẵn'
    return 'App sẽ định vị' if info['has_coords'] or has_target else 'App tự dò'


def _fits_thumb(path, width=1600):
    """Auto-stretched preview of a linear FITS stack (runs in a worker thread)."""
    import cv2
    import numpy as np
    from ..imageio import autostretch, load_fits_rgb
    a = load_fits_rgb(path)
    h, w = a.shape[:2]
    step = max(1, w // width)
    a = cv2.resize(a, (w // step, h // step), interpolation=cv2.INTER_AREA).astype(np.float32)
    return np.clip(autostretch(a), 0, 1)


def _dur(sec):
    sec = float(sec)
    if sec < 60:
        return f'{sec:.0f} giây'
    if sec < 3600:
        return f'{sec / 60:.0f} phút'
    return f'{int(sec // 3600)} giờ {int(sec % 3600 // 60)} phút'


def _qcolor(key):
    from PyQt6.QtGui import QColor
    return QColor(C[key])


def _qimage_rgb(img):
    import numpy as np
    im = img.convertToFormat(QImage.Format.Format_RGB888)
    if im.width() > 800:
        im = im.scaledToWidth(800)
    ptr = im.constBits()
    ptr.setsize(im.sizeInBytes())
    a = np.frombuffer(ptr, np.uint8).reshape(im.height(), im.bytesPerLine())[:, :im.width() * 3]
    return a.reshape(im.height(), im.width(), 3).astype(np.float32) / 255


def _set_prop(w, name, value):
    """A property the stylesheet looks at; Qt re-reads the style only when told to"""
    w.setProperty(name, bool(value))
    w.style().unpolish(w)
    w.style().polish(w)


def _plain_error(e):
    e = str(e or '')
    if 'Fitsio' in e or 'FITS' in e:
        return 'không đọc được một tệp ảnh (có thể tải dở). ' + e[:160]
    if 'No such file' in e or 'FileNotFound' in e:
        return 'thiếu tệp. ' + e[:160]
    if 'SirilError' in e:
        why = [x.split(':', 1)[-1].strip() for x in e.splitlines()[1:] if 'Script execution' not in x]
        return 'Siril báo: ' + ('; '.join(why)[:200] or 'không rõ nguyên nhân, xem Nhật ký')
    return re.sub(r'^\w*(Error|Exception): ', '', e)[:240]


def main(argv=None, run=False):
    argv = sys.argv if argv is None else argv
    os.environ.setdefault('QT_ENABLE_HIGHDPI_SCALING', '1')
    app = QApplication(argv)
    app.setApplicationName(APP_NAME)
    app.setWindowIcon(QIcon(LOGO))
    if sys.platform == 'win32':         # its own taskbar button and icon instead of Python's
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('SkyRadar.AstroStudio')
    theme.apply(app)
    w = MainWindow()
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
    return app.exec()


if __name__ == '__main__':
    raise SystemExit(main())
