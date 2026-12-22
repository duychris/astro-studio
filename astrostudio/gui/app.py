"""SkyRadar Astro Studio main window: step rail | image viewer + histogram | step panel, with a collapsible log.
Layout, colours and states follow docs/design-v0.2.md."""
import copy
import json
import math
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

from PyQt6.QtCore import QFile, QProcess, QProcessEnvironment, QSettings, Qt, QThread, QTimer, pyqtSignal
from PyQt6.QtGui import QAction, QActionGroup, QDesktopServices, QFont, QFontMetrics, QIcon, QImage, QKeySequence, QPixmap, QTransform
from PyQt6.QtCore import QUrl
from PyQt6.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFrame, QGridLayout,
                             QHBoxLayout, QHeaderView, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow, QMenu, QMessageBox,
                             QPlainTextEdit, QProgressBar, QPushButton, QScrollArea, QSizePolicy, QSpinBox, QSplitter,
                             QStackedWidget, QTableWidget, QTableWidgetItem, QToolButton, QVBoxLayout, QWidget)

from .. import APP_NAME, SLOGAN, cleanlook, milkyway, mwlayers, nightscape, presets, scan, stackfile, trails
from ..project import OWN, Project, running, to_remove
from . import theme
from .data import DataBox, StarData
from . import i18n
from .i18n import engine_text, tr
from .theme import C
from .widgets import HueBands, Histogram, ImageViewer, SliderRow, StepRail, WheelGuard, to_qimage

SLOGAN = tr(SLOGAN)
TOOL_NAMES = {'siril_cli': 'Siril', 'graxpert_script': tr('Script GraXpert (dự án cũ)'),
              'gaia_astro_catalog': tr('Danh mục sao Gaia (định vị, PCC)'), 'gaia_photo_catalog': tr('Phổ sao Gaia (SPCC)'),
              'graxpert_exe': tr('GraXpert (dự án cũ)'), 'siril_scripts': tr('Thư mục script của Siril')}
LOGO = str(Path(__file__).with_name('logo.png'))
ICON = str(Path(__file__).with_name('icon.ico'))      # drawn by setup/make_icon.py
STEPS = [tr('Dự án'), tr('Nhập ảnh'), tr('Kiểm tra khung'), tr('Chạy'), tr('Màu & nền'), tr('Hoàn thiện'), tr('Xuất ảnh')]
PKG_ROOT = Path(__file__).resolve().parents[2]       # folder that holds the astrostudio package
# typical relative duration of a step on a 24 MP image (first run, before real timings exist)
STAGE_WEIGHT = {'load': 0.2, 'stack_dwarf': 600, 'stack_camera': 300, 'combine': 30, 'bge': 10, 'solve': 20,
                'spcc': 40, 'sharpen': 30, 'denoise': 75, 'starnet': 300, 'finish': 20, 'crop': 5,
                'flatten_bg': 10, 'dustfix': 10, 'devignette': 10, 'export': 10, 'pano': 400, 'pano_finish': 40,
                'mw_split': 10, 'mw_finish': 40, 'mw_layers': 20, 'pano_align': 300, 'pano_view': 120,
                'star_trails': 300, 'trails_finish': 15}
STAGE_NAMES = {'load': tr('Mở ảnh'), 'stack_dwarf': 'Stack Dwarf', 'stack_camera': tr('Stack ảnh máy ảnh'), 'combine': tr('Ghép các stack'), 'bge': tr('Gỡ nền sáng'),
               'solve': tr('Định vị sao'), 'spcc': tr('Cân màu theo sao'), 'sharpen': tr('Làm nét'), 'denoise': tr('Khử nhiễu'),
               'starnet': tr('Tách sao'), 'flatten_bg': tr('San nền'), 'finish': tr('Hoàn thiện'), 'crop': tr('Cắt viền'), 'dustfix': tr('Xoá bụi'),
               'devignette': tr('Khử tối góc'), 'export': tr('Xuất ảnh'), 'pano': tr('Ghép pano'), 'pano_finish': tr('Hoàn thiện'),
               'mw_split': tr('Tách trời và đất'), 'mw_finish': tr('Hoàn thiện'), 'mw_layers': tr('Hoàn thiện'),
               'pano_align': tr('Căn các tấm pano'), 'pano_view': tr('Dựng khung hình'),
               'star_trails': tr('Ghép vệt sao'), 'trails_finish': tr('Hoàn thiện')}


def label(text, kind=None, wrap=False):
    w = QLabel(text)
    w.setIndent(0)                  # a style sheet would push styled labels 3 px to the right of plain ones
    if kind:
        w.setObjectName(kind)
    w.setWordWrap(wrap)
    return w


def seg(options, checked=0):
    """Segmented control: exclusive checkable buttons inside a dark rounded track. Returns (widget, QButtonGroup)."""
    box = QFrame()
    box.setObjectName('segTrack')
    h = QHBoxLayout(box)
    h.setContentsMargins(3, 3, 3, 3)
    h.setSpacing(2)
    g = QButtonGroup(box)
    for i, t in enumerate(options):
        b = QPushButton(t)
        b.setObjectName('seg')
        b.setCheckable(True)
        b.setChecked(i == checked)
        g.addButton(b, i)
        h.addWidget(b, 1)
    return box, g


def steady(sc, v):
    """Keep the rows in place when the scroll bar comes and goes: it takes its width from the right margin."""
    bar = sc.verticalScrollBar()
    m = v.contentsMargins()

    def fit(*_):
        w = bar.sizeHint().width() if bar.maximum() > 0 else 0
        v.setContentsMargins(m.left(), m.top(), max(0, m.right() - w), m.bottom())
    bar.rangeChanged.connect(fit)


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
    steady(sc, v)
    return sc, v


def with_banner(sc):
    """page + an optional mild banner at the top that stays in sight. Returns (widget, banner, its text)."""
    w = QWidget()
    w.setObjectName('pane')
    v = QVBoxLayout(w)
    v.setContentsMargins(0, 0, 0, 0)
    v.setSpacing(0)
    bx = QWidget()
    h = QVBoxLayout(bx)
    h.setContentsMargins(16, 12, 16, 0)
    box = QWidget()
    box.setObjectName('banner')
    bv = QVBoxLayout(box)
    bv.setContentsMargins(12, 8, 12, 8)
    text = label('', 'bannerText', wrap=True)
    bv.addWidget(text)
    _set_prop(box, 'mild', True)
    _set_prop(text, 'mild', True)
    h.addWidget(box)
    bx.hide()
    v.addWidget(bx)
    v.addWidget(sc, 1)
    return w, bx, text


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
            self.failed.emit(engine_text(f'{type(e).__name__}: {e}'))


class PreviewThread(QThread):
    """Loads FinishPreview once, then renders only the latest requested params."""
    ready = pyqtSignal(object, object, int)     # picture, which view it is, ms
    loaded = pyqtSignal(object)                  # before image
    failed = pyqtSignal(str)

    def __init__(self, paths, crops=(), stage='finish'):
        super().__init__()
        self.paths = tuple(paths)                # what they are depends on the stage: see _enter_finish and LAND
        self.stage = stage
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
        from ..preview import FinishPreview, LayersPreview, MilkyWayPreview, PanoPreview, TrailsPreview
        try:
            kind = {'pano_finish': PanoPreview, 'mw_finish': MilkyWayPreview, 'mw_layers': LayersPreview,
                    'trails_finish': TrailsPreview}.get(self.stage, FinishPreview)
            self.prev = kind(*self.paths, crops=self.crops)
            before = self.prev.linear_view()
            self.loaded.emit(before)
        except Exception as e:  # noqa: BLE001
            self.failed.emit(engine_text(f'{type(e).__name__}: {e}'))
            return
        while not self._stop:
            if not self._ev.wait(timeout=1.5):
                if self.stage == 'finish' and self.prev.ha_ref is None:          # idle: measure the Ha / RGB reference now, not on first use
                    try:
                        self.prev.ensure_ref()
                    except Exception as e:  # noqa: BLE001
                        self.failed.emit(engine_text(f'{type(e).__name__}: {e}'))
                        self.prev.ha_ref = {'k': 1.0, 'k_spread': [1.0, 1.0], 'stars': 0,
                                            'b': [0.0, 0.0, 0.0], 'noise': [1e-4] * 3}
                continue
            self._ev.clear()
            if self._stop:
                break
            p, view = self._params, getattr(self, '_view', 'final')
            try:
                if self.prev.slow(p, view):
                    final, _ = self.prev.quick(p, view)
                    self.ready.emit(final, view, self.prev.last_ms)
                    if self._ev.wait(timeout=0.2):           # the slider is still moving: the fine one can wait
                        continue
                final, _ = self.prev.render(p, view)
                self.ready.emit(final, view, self.prev.last_ms)
            except Exception as e:  # noqa: BLE001
                self.failed.emit(engine_text(f'{type(e).__name__}: {e}'))


# ------------------------------------------------------------------ finish slider model
# One rule for all of them: right is brighter or more, and 0 in the middle leaves the picture as it is. Values with no
# slider (how the object mask is drawn and the like) stay in the preset or the project, see ui_from_params().
#
# (key, label, lo, hi, decimals shown, advanced, hint, (a, b), English name)
# lo, hi: range of the value the engine reads; the number shown is a * value + b
EV, PCT, FLIP, COOL = (1, 0), (100, 0), (-100, 0), (-50, 0)
SLIDERS = [
    # Ánh sáng
    ('exposure', tr('Phơi sáng'), -2.0, 2.0, 2, False, tr('Sáng hoặc tối cả ảnh. Đơn vị EV: +1 là sáng gấp đôi'), EV, 'Exposure'),
    ('contrast', tr('Tương phản'), -1.0, 1.0, 0, False, tr('Kéo xa vùng sáng và vùng tối, lấy nền trời làm mốc'), PCT, 'Contrast'),
    ('highlights', tr('Vùng sáng'), -1.0, 1.0, 0, False, tr('Kéo trái để lấy lại chi tiết ở lõi quá sáng'), PCT, 'Highlights'),
    ('shadows', tr('Vùng tối'), -1.0, 1.0, 0, False, tr('Kéo phải để thấy phần mờ quanh tinh vân, thiên hà'), PCT, 'Shadows'),
    ('obj_lift', tr('Làm nổi đối tượng'), 0.0, 1.0, 0, False, tr('Chỉ làm sáng tinh vân, thiên hà. Nền trời giữ nguyên'), PCT, ''),
    ('whites', tr('Vùng trắng'), -1.0, 1.0, 0, True, tr('Chỗ sáng nhất của ảnh'), PCT, 'Whites'),
    ('blacks', tr('Vùng đen'), -1.0, 1.0, 0, True, tr('Chỗ tối nhất của ảnh. Kéo trái: đen sâu hơn'), FLIP, 'Blacks'),
    ('neb_k', tr('Kéo sáng vùng mờ'), 0.05, 0.6, 0, True, tr('Mức kéo sáng ảnh gốc, làm trước mọi thanh khác. Càng cao càng thấy '
     'nhiều phần mờ, nhiễu cũng rõ hơn'), PCT, 'Stretch'),
    # Màu
    ('temp', tr('Nhiệt độ màu'), -1.0, 1.0, 0, False, tr('Trái: xanh lạnh · Phải: vàng ấm'), PCT, 'Temperature'),
    ('tint_gm', tr('Cân lục – hồng'), -1.0, 1.0, 0, False, tr('Trái: ngả lục · Phải: ngả hồng'), PCT, 'Tint'),
    ('vibrance', tr('Độ tươi màu'), -1.0, 1.0, 0, False, tr('Tăng màu nhạt trước, màu đã đậm thì ít đổi'), PCT, 'Vibrance'),
    ('saturation', tr('Độ bão hoà'), -1.0, 1.0, 0, False, tr('Tăng hoặc giảm đều mọi màu. Trái hết: ảnh đen trắng'), PCT, 'Saturation'),
    # Màu từng dải (dải đang chọn)
    ('hsl_h', tr('Sắc màu'), -1.0, 1.0, 0, False, tr('Ngả dải màu đang chọn sang màu bên cạnh'), PCT, 'Hue'),
    ('hsl_s', tr('Độ bão hoà'), -1.0, 1.0, 0, False, tr('Chỉ dải màu đang chọn'), PCT, 'Saturation'),
    ('hsl_l', tr('Độ sáng'), -1.0, 1.0, 0, False, tr('Chỉ dải màu đang chọn'), PCT, 'Luminance'),
    # Chi tiết
    ('lc', tr('Độ nổi chi tiết'), 0.0, 2.0, 0, True, tr('Làm rõ dải bụi, nhánh xoắn bằng tương phản cục bộ'), PCT, 'Clarity'),
    ('hdr', tr('Giảm chói lõi'), 0.0, 1.0, 0, True, tr('Nén vùng lõi sáng để thấy chi tiết bên trong'), PCT, 'HDR'),
    ('soft', tr('Độ mềm chi tiết'), 0.0, 1.0, 0, False, tr('Làm mịn vân lấm tấm ở tinh vân, thiên hà và nền. Sao giữ nguyên'), PCT, 'Surface Blur'),
    ('soft_edge', tr('Giữ nét mép'), 0.0, 1.0, 0, False, tr('Thấp: mềm cả vân khí · Cao: chỉ mịn chỗ mờ, mép và vân vẫn rõ'), PCT, 'Edge'),
    # Ha và RGB (components.py)
    ('ha_gain', tr('Độ sáng Ha'), -1.0, 1.0, 0, False, tr('Ánh sáng đỏ của khí hydro. Trái hết: tắt hẳn · Phải hết: sáng gấp 3'), PCT, ''),
    ('ha_hue', tr('Sắc đỏ Ha'), -1.0, 1.0, 0, False, tr('Trái: đỏ cam · Phải: đỏ hồng'), PCT, ''),
    ('rgb_gain', tr('Độ sáng RGB'), -1.0, 1.0, 0, False, tr('Bụi, tinh vân phản xạ, thân thiên hà. Trái hết: tắt hẳn · Phải hết: sáng '
     'gấp đôi'), PCT, ''),
    ('rgb_sat', tr('Độ bão hoà RGB'), -1.0, 1.0, 0, False, tr('Màu của bụi, tinh vân phản xạ, thân thiên hà'), PCT, ''),
    ('ha_cut', tr('Ngưỡng tách Ha'), 0.8, 1.4, 0, True, tr('Kéo phải nếu bụi hoặc lõi thiên hà bị tính nhầm là Ha. Dùng chung cho '
     'lớp Ha và lớp RGB'), (100, -100), ''),
    # Nền trời
    ('bg_dark', tr('Độ sáng nền'), -1.0, 1.0, 0, False, tr('Chỉ nền trời. Trái: tối hơn · Phải: sáng hơn'), FLIP, ''),
    ('cool', tr('Màu nền'), -2.0, 2.0, 0, False, tr('Chỉ nền trời. Trái: xanh lạnh · 0: xám trung tính · Phải: vàng ấm'), COOL, ''),
    ('bg_smooth', tr('Khử nhiễu nền'), 0.0, 1.0, 0, False, tr('Làm mịn nền trời. Đối tượng giữ nguyên'), PCT, ''),
    ('bg_keep', tr('Độ bão hoà nền'), 0.0, 1.0, 0, True, tr('0: nền xám hẳn. Giảm khi nền loang màu'), PCT, ''),
    # Sao
    ('star_reduce', tr('Thu nhỏ sao'), 0.0, 1.0, 0, False, tr('Làm ngôi sao nhỏ lại'), PCT, 'Star reduction'),
    ('small_keep', tr('Sao nhỏ'), 0.0, 1.0, 0, False, tr('Độ sáng của các sao nhỏ. 0: bỏ hết · 100: giữ nguyên'), PCT, ''),
    ('star_scale', tr('Độ sáng sao'), 0.5, 1.2, 0, False, tr('Độ sáng của mọi ngôi sao. 100: giữ nguyên'), PCT, ''),
    ('star_color', tr('Độ bão hoà sao'), 0.0, 2.0, 0, True, tr('0: sao trắng · 100: đúng màu đã cân'), PCT, ''),
    ('star_k', tr('Kéo sáng sao mờ'), 0.0, 0.3, 0, True, tr('Càng cao càng thấy nhiều sao mờ'), PCT, ''),
]
# the layer buttons, and the sliders shown under each: picking a layer is picking what to adjust
LAYERS = [(tr('Ảnh'), 'final', [tr('Ánh sáng'), tr('Màu'), tr('Màu từng dải'), tr('Chi tiết')]),
          ('Ha', 'ha', ['Ha', tr('Tách Ha')]),
          ('RGB', 'rgb', ['RGB', tr('Tách Ha')]),
          (tr('Nền'), 'sky', [tr('Nền trời')]),
          (tr('Sao'), 'stars', [tr('Sao')])]
GROUPS = {tr('Ánh sáng'): ['exposure', 'contrast', 'highlights', 'shadows', 'obj_lift', 'whites', 'blacks', 'neb_k'],
          tr('Màu'): ['temp', 'tint_gm', 'vibrance', 'saturation'],
          tr('Màu từng dải'): ['hsl_h', 'hsl_s', 'hsl_l'],
          tr('Chi tiết'): ['soft', 'soft_edge', 'lc', 'hdr'],
          'Ha': ['ha_gain', 'ha_hue'],
          'RGB': ['rgb_gain', 'rgb_sat'],
          tr('Tách Ha'): ['ha_cut'],
          tr('Nền trời'): ['bg_dark', 'cool', 'bg_smooth', 'bg_keep'],
          tr('Sao'): ['star_reduce', 'small_keep', 'star_scale', 'star_color', 'star_k']}
# night landscape ('pano_finish'): keys and defaults of nightscape.py; the same columns without 'advanced'
PANO_SLIDERS = [
    (tr('Bầu trời'), [('sky_ev', tr('Độ sáng bầu trời'), -2.0, 2.0, 2, tr('Đơn vị EV: +1 là sáng gấp đôi'), EV, 'Exposure'),
                  ('mw', tr('Làm nổi Dải Ngân Hà'), 0.0, 1.5, 0, tr('Tăng tương phản giữa dải sáng và các đám bụi tối'), PCT, ''),
                  ('haze', tr('Giảm ô nhiễm ánh sáng'), 0.0, 1.0, 0, tr('Bớt ánh đèn đô thị và quầng sáng sát chân trời'), PCT, ''),
                  ('small_stars', tr('Sao nhỏ'), 0.0, 1.0, 0, tr('Độ sáng của các sao nhỏ. 0: bỏ hết · 100: giữ nguyên'), (-100, 100), ''),
                  ('cool', tr('Màu bầu trời'), -2.0, 2.0, 0, tr('Trái: xanh lạnh · 0: xám trung tính · Phải: vàng ấm'), COOL, '')]),
    (tr('Mặt đất'), [('ground_ev', tr('Độ sáng mặt đất'), -2.0, 2.0, 2, tr('Đơn vị EV: +1 là sáng gấp đôi, nhiễu cũng rõ hơn'), EV, 'Exposure')]),
    (tr('Cả ảnh'), [('contrast', tr('Tương phản'), -1.0, 1.0, 0, tr('Kéo xa vùng sáng và vùng tối'), PCT, 'Contrast'),
                ('highlights', tr('Vùng sáng'), -1.0, 1.0, 0, tr('Kéo trái để lấy lại chi tiết ở chỗ quá sáng'), PCT, 'Highlights'),
                ('blacks', tr('Vùng đen'), -1.0, 1.0, 0, tr('Chỗ tối nhất của ảnh. Kéo trái: đen sâu hơn'), FLIP, 'Blacks'),
                ('temp', tr('Nhiệt độ màu'), -1.0, 1.0, 0, tr('Trái: xanh lạnh · Phải: vàng ấm'), PCT, 'Temperature'),
                ('tint_gm', tr('Cân lục – hồng'), -1.0, 1.0, 0, tr('Trái: ngả lục · Phải: ngả hồng'), PCT, 'Tint'),
                ('saturation', tr('Độ bão hoà'), -1.0, 1.0, 0, tr('Tăng hoặc giảm đều mọi màu'), PCT, 'Saturation')])]
# one picture of the Milky Way with land in it ('mw_finish'): keys and defaults of milkyway.py
MW_SLIDERS = [
    (tr('Bầu trời'), [('sky_ev', tr('Độ sáng bầu trời'), -2.0, 2.0, 2, tr('Đơn vị EV: +1 là sáng gấp đôi'), EV, 'Exposure'),
                  ('mw', tr('Làm nổi Dải Ngân Hà'), 0.0, 2.0, 0, tr('100: như kiểu ảnh · Phải: dải sáng và rõ hơn'), PCT, ''),
                  ('tint', tr('Độ đậm màu trời'), 0.0, 1.0, 0, tr('0: trời xám, không nhuộm · 100: đủ màu của kiểu ảnh'), PCT, ''),
                  ('small_stars', tr('Sao nhỏ'), 0.0, 1.0, 0, tr('Độ sáng của các sao nhỏ. 0: bỏ hết · 100: như kiểu ảnh'), PCT, ''),
                  ('stars', tr('Độ sáng sao'), 0.0, 2.0, 0, tr('Độ sáng của mọi ngôi sao. 100: như kiểu ảnh'), PCT, '')]),
    *PANO_SLIDERS[1:]]
MW_STYLES = [('natural', tr('Màu thật'), tr('Màu máy ghi được, kéo sáng mềm: lõi kem, bụi nâu, tinh vân đỏ hồng nếu máy đã độ (astro mod).')),
             ('slate', tr('Xám đá'), tr('Trời tối xám xanh, dải màu kem, đất tối.')),
             ('blue', tr('Xanh lam'), tr('Trời xanh sáng, dải hồng tím, đất xám.')),
             ('warm', tr('Ấm'), tr('Đỉnh trời tối, chân trời ngả vàng và cam hồng, đất nâu.'))]
# the same picture edited region by region ('mw_layers'): keys and defaults of mwlayers.py. 0 (stars: 100) = the clean file
# Siril's Color Saturation, one for each region: which colours, how much, and how far above the background
HUE_BANDS = [('', tr('Tất cả màu'), ''), ('red', tr('Hồng – cam'), '#E5534B'), ('orange', tr('Cam – vàng'), '#E0A23C'),
             ('green', tr('Vàng – lục'), '#7FBF5A'), ('cyan', tr('Lam ngọc'), '#45C1C1'), ('blue', tr('Lam – tím'), '#5A8CF0'),
             ('purple', tr('Tím – hồng'), '#C065D8')]


def hue_rows(key, hint):
    return [(f'{key}_{k}' if k else key, tr('Độ bão hoà') + (f': {name}' if k else ''), -1.0, 1.0, 0,
             tr('Chỉ các màu {p0}. Trái hết: xám').format(p0=name.lower()) if k else hint, PCT, 'Saturation') for k, name, _ in HUE_BANDS]


GUARD = tr('Kéo phải: chỉ tăng màu ở chỗ sáng hơn nền, để nhiễu không bị nhuộm màu')
REGION_SLIDERS = [
    (tr('Cả ảnh'), [('exposure', tr('Phơi sáng'), -2.0, 4.0, 2, tr('Sáng hoặc tối cả ảnh. Đơn vị EV: +1 là sáng gấp đôi'), EV, 'Exposure'),
                *PANO_SLIDERS[2][1]]),
    (tr('Ngân Hà'), [('mw', tr('Làm nổi Dải Ngân Hà'), -1.0, 1.0, 0, tr('Phải: dải sáng nổi khỏi nền trời · Trái hết: chìm vào nền'), PCT, ''),
                 ('mw_detail', tr('Độ nổi chi tiết'), -1.0, 1.0, 0, tr('Phải: rõ dải bụi tối và đám sao · Trái: mềm hơn'), PCT, 'Clarity'),
                 *hue_rows('mw_sat', tr('Mọi màu của dải. Trái hết: xám')),
                 ('mw_guard', tr('Bảo vệ nền'), 0.0, 1.0, 0, GUARD, PCT, '')]),
    ('Ha', [('ha_gain', tr('Độ sáng Ha'), -1.0, 1.0, 0, tr('Ánh sáng đỏ của khí hydro. Trái hết: tắt hẳn · Phải hết: sáng gấp 6'), PCT, ''),
            ('ha_hue', tr('Sắc đỏ Ha'), -1.0, 1.0, 0, tr('Trái: đỏ cam · Phải: đỏ hồng'), PCT, '')]),
    (tr('Nền trời'), [('sky_ev', tr('Độ sáng nền trời'), -2.0, 2.0, 2, tr('Chỉ phần trời ngoài dải. Đơn vị EV: +1 là sáng gấp đôi'), EV, 'Exposure'),
                  ('cool', tr('Màu nền trời'), -2.0, 2.0, 0, tr('Trái: xanh lạnh · 0: như ảnh gốc · Phải: vàng ấm'), COOL, ''),
                  *hue_rows('bg_sat', tr('Mọi màu của nền. Kéo trái khi nền loang màu')),
                  ('haze', tr('Giảm ô nhiễm ánh sáng'), 0.0, 1.0, 0, tr('Bớt quầng sáng đô thị trên trời, nhất là sát chân trời'), PCT, ''),
                  ('bg_smooth', tr('Khử nhiễu nền trời'), 0.0, 1.0, 0, tr('Làm mịn nền trời. Dải Ngân Hà và sao giữ nguyên'), PCT, '')]),
    (tr('Sao'), [('stars', tr('Độ sáng sao'), 0.0, 2.0, 0, tr('Độ sáng của mọi ngôi sao. 100: giữ nguyên'), PCT, ''),
             ('small_stars', tr('Sao nhỏ'), 0.0, 1.0, 0, tr('Độ sáng của các sao nhỏ. 0: bỏ hết · 100: giữ nguyên'), PCT, ''),
             ('star_sat', tr('Độ bão hoà sao'), -1.0, 1.0, 0, tr('Trái hết: sao trắng'), PCT, 'Saturation')]),
    (tr('Mặt đất'), [('ground_ev', tr('Độ sáng mặt đất'), -2.0, 2.0, 2, tr('Đơn vị EV: +1 là sáng gấp đôi, nhiễu cũng rõ hơn'), EV, 'Exposure'),
                 ('ground_shadows', tr('Vùng tối'), -1.0, 1.0, 0, tr('Kéo phải để thấy chi tiết ở núi và cây'), PCT, 'Shadows'),
                 ('ground_highlights', tr('Vùng sáng'), -1.0, 1.0, 0, tr('Kéo trái để dịu đèn và mây sáng'), PCT, 'Highlights'),
                 ('ground_temp', tr('Nhiệt độ màu'), -1.0, 1.0, 0, tr('Chỉ mặt đất. Trái: xanh lạnh · Phải: vàng ấm'), PCT, 'Temperature'),
                 *hue_rows('ground_sat', tr('Mọi màu của mặt đất. Trái hết: xám')),
                 ('ground_guard', tr('Bảo vệ nền'), 0.0, 1.0, 0, GUARD, PCT, '')])]
# buttons over the sliders, in the order of REGION_SLIDERS: (name, what the preview draws for it alone)
REGION_VIEWS = [(tr('Ảnh'), 'final'), ('MW' if i18n.LANG == 'en' else tr('Ngân Hà'), 'mw'), ('Ha', 'ha'), (tr('Nền'), 'sky'), (tr('Sao'), 'stars'), (tr('Đất'), 'land')]
MW_NAME = tr('Dải Ngân Hà có tiền cảnh')
# finish stages with separate sky and land: (slider table, default values, files the preview opens)
# star trails ('trails_finish'): keys and defaults of trails.py
TRAIL_SLIDERS = [
    (tr('Vệt sao'), [('trail_ev', tr('Độ sáng vệt'), -2.0, 2.0, 2, tr('Đơn vị EV: +1 là sáng gấp đôi'), EV, 'Exposure'),
                     ('faint', tr('Vệt mờ'), 0.0, 1.0, 0, tr('Kéo trái: chỉ còn vệt của các sao sáng, trời thoáng hơn'), PCT, ''),
                     ('trail_sat', tr('Độ bão hoà vệt'), -1.0, 1.0, 0, tr('Màu thật của từng ngôi sao: lam, trắng, vàng, cam'), PCT, 'Saturation'),
                     ('comet', tr('Đuôi sao chổi'), -1.0, 1.0, 0, tr('Phải: vệt mờ ở đầu, sáng dần về cuối · Trái: ngược lại'), PCT, ''),
                     ('ends', tr('Thon hai đầu'), 0.0, 1.0, 0, tr('Vệt mờ dần ở cả hai đầu'), PCT, ''),
                     ('dash', tr('Nét đứt'), 0.0, 1.0, 0, tr('Chia mỗi vệt thành nhiều nét ngắn'), PCT, ''),
                     ('head', tr('Sao ở cuối vệt'), 0.0, 1.0, 0, tr('Ngôi sao sáng rõ ở cuối, vệt phía sau dịu đi'), PCT, ''),
                     ('swirl', tr('Xoáy'), -1.0, 1.0, 0, tr('Bẻ vệt thành đường xoắn ốc. Phải: toả ra ngoài · Trái: cuộn vào trong'), PCT, '')]),
    (tr('Cân trắng'), [('sky_temp', tr('Nhiệt độ màu trời'), -1.0, 1.0, 0, tr('Nền trời và vệt sao. Trái: xanh lạnh · Phải: vàng ấm'), PCT, 'Temperature'),
                       ('sky_tint', tr('Lục – hồng trời'), -1.0, 1.0, 0, tr('Nền trời và vệt sao. Trái: ngả lục · Phải: ngả hồng'), PCT, 'Tint'),
                       ('ground_temp', tr('Nhiệt độ màu đất'), -1.0, 1.0, 0, tr('Mức 0 là màu máy ảnh đã ghi. Trái: xanh lạnh · Phải: vàng ấm'), PCT, 'Temperature'),
                       ('ground_tint', tr('Lục – hồng đất'), -1.0, 1.0, 0, tr('Mức 0 là màu máy ảnh đã ghi. Trái: ngả lục · Phải: ngả hồng'), PCT, 'Tint')]),
    (tr('Bầu trời'), [('sky_ev', tr('Độ sáng bầu trời'), -2.0, 2.0, 2, tr('Chỉ nền trời phía sau, vệt sao giữ nguyên'), EV, 'Exposure'),
                      ('sky_sat', tr('Độ bão hoà nền trời'), -1.0, 1.0, 0, tr('Trái hết: nền trời xám'), PCT, 'Saturation')]),
    (tr('Mặt đất'), [('ground_ev', tr('Độ sáng mặt đất'), -2.0, 2.0, 2, tr('Đơn vị EV: +1 là sáng gấp đôi, nhiễu cũng rõ hơn'), EV, 'Exposure'),
                     ('ground_sat', tr('Độ bão hoà mặt đất'), -1.0, 1.0, 0, tr('Trái hết: mặt đất đen trắng'), PCT, 'Saturation'),
                     ('paint', tr('Giữ ánh đèn rọi'), 0.0, 1.0, 0, tr('Đèn, đèn xe hay người được rọi sáng chỉ có trong vài tấm. Kéo phải để giữ lại'), PCT, '')]),
    (tr('Cả ảnh'), [('exposure', tr('Phơi sáng'), -2.0, 2.0, 2, tr('Sáng hoặc tối cả ảnh. Đơn vị EV: +1 là sáng gấp đôi'), EV, 'Exposure'),
                    *PANO_SLIDERS[2][1]])]
TRAIL_STYLES = [('full', tr('Liền mạch'), tr('Vệt sáng đều từ đầu tới cuối.')),
                ('comet', tr('Sao chổi'), tr('Đuôi mờ, sáng dần về phía cuối vệt.')),
                ('ends', tr('Thon hai đầu'), tr('Sáng ở giữa, tan dần ở hai đầu.')),
                ('star', tr('Sao kéo đuôi'), tr('Ngôi sao rõ ở cuối, kéo theo một vệt dịu.')),
                ('dash', tr('Nét đứt'), tr('Mỗi vệt là một chuỗi nét ngắn.')),
                ('few', tr('Tối giản'), tr('Chỉ giữ vệt của các sao sáng.')),
                ('swirl', tr('Xoáy'), tr('Vệt cuộn thành xoắn ốc quanh tâm quay của trời. Đây là hiệu ứng, không phải đường đi thật của sao.'))]
LAND = {'pano_finish': (PANO_SLIDERS, nightscape.DEFAULTS, ('linear', 'sky_mask')),
        'mw_finish': (MW_SLIDERS, {'style': milkyway.DEFAULT_STYLE, **milkyway.DEFAULTS},
                      ('linear', 'starless', 'sky_mask', 'sky_info')),
        'mw_layers': (REGION_SLIDERS, mwlayers.DEFAULTS, ('linear', 'starless', 'sky_mask', 'sky_info')),
        'trails_finish': (TRAIL_SLIDERS, trails.DEFAULTS, ('linear', 'trail', 'light', 'when', 'sky_mask'))}
PRESETS = ('nebula', 'galaxy', 'clean')          # what a saved project may name; new ones always get presets.DEFAULT
UI_ONLY = ('cool', 'halo', 'flatten', 'hsl_h', 'hsl_s', 'hsl_l')


def ui_from_params(p):
    ui = {k: p.get(k) for k, *_ in SLIDERS if k in p}
    tint = p.get('tint', presets.COOL_SKY)
    ui['cool'] = round((tint[2] - 1.0) / (0.18 if tint[2] >= 1 else 0.14), 3)        # below 0: warm
    ui['halo'] = 0.0 if not p.get('lc_edge') else min(max((-2 - math.log10(p.get('lc_eps', 1e-3))) / 2, 0), 1)
    ui['flatten'] = bool(p.get('flatten', True))
    ui['hsl'] = {k: list(v) for k, v in (p.get('hsl') or {}).items()}
    ui['ha_local'] = bool(p.get('ha_local', False))     # not a slider: galaxies split Ha by the light around
    ui['look'] = p.get('look', '')
    made = params_from_ui(ui)
    ui['_rest'] = {k: v for k, v in p.items() if k not in made}     # values with no slider: carried along, never lost
    return ui


def params_from_ui(ui):
    p = {**ui.get('_rest', {}), **{k: v for k, v in ui.items() if k not in UI_ONLY and k != '_rest'}}
    v = ui.get('cool', 1.0)
    p['tint'] = ([round(1 + 0.04 * v, 4), round(1 - 0.03 * v, 4), round(1 + 0.18 * v, 4)] if v >= 0 else
                 [round(1 - 0.08 * v, 4), 1.0, round(1 + 0.14 * v, 4)])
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
        'ha_gain': 0.0, 'ha_hue': 0.0, 'rgb_gain': 0.0, 'rgb_sat': 0.0, 'ha_cut': 1.0, 'ha_local': False, 'look': '',
        'soft': 0.0, 'soft_edge': 0.5}


def preset_params(name):
    p = dict(BASE)
    p.update(presets.FINISH.get(name, {}))
    return p


# ------------------------------------------------------------------ main window
class BadFrames(QWidget):
    """Frames with light in them that is not sky, to look at and to leave out: a list with a tick box each."""
    looked = pyqtSignal(object)              # the entry clicked, for the centre view
    changed = pyqtSignal()
    WHY = {'band': tr('vạch sáng'), 'glow': tr('mảng sáng lạ'), 'skip': tr('đã bỏ')}

    def __init__(self):
        super().__init__()
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        self.title = label('', 'headline')
        v.addWidget(self.title)
        self.help = label('', 'caption', wrap=True)
        v.addWidget(self.help)
        self.list = QListWidget()
        self.list.setAccessibleName(tr('Ảnh nghi hỏng'))
        self.list.currentItemChanged.connect(lambda it, _old: it and self.looked.emit(it.data(Qt.ItemDataRole.UserRole)))
        self.list.itemClicked.connect(lambda it: self.looked.emit(it.data(Qt.ItemDataRole.UserRole)))
        self.list.itemChanged.connect(lambda _it: self.changed.emit())
        v.addWidget(self.list)
        self.hide()

    def fill(self, bad, ticked=()):
        self.list.blockSignals(True)
        self.list.clear()
        for b in bad:
            it = QListWidgetItem(f"{Path(b['file']).name}  ·  {self.WHY.get(b['why'], '')}")
            it.setData(Qt.ItemDataRole.UserRole, b)
            it.setToolTip(b['file'])
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked if b['file'] in ticked else Qt.CheckState.Unchecked)
            self.list.addItem(it)
        self.list.blockSignals(False)
        row = self.list.sizeHintForRow(0) if bad else 0
        self.list.setFixedHeight(min(len(bad), 6) * max(row, 28) + 10)
        self.title.setText(tr('{p0} ảnh nghi hỏng').format(p0=len(bad)))

    def entries(self):
        return [self.list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.list.count())]

    def ticked(self):
        return [self.list.item(i).data(Qt.ItemDataRole.UserRole)['file'] for i in range(self.list.count())
                if self.list.item(i).checkState() == Qt.CheckState.Checked]


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(1440, 900)
        self.setMinimumSize(960, 600)
        self.proj = None
        self.proc = None
        self.restart = False             # main() opens the app again after this window closed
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
        self.view_bar = self._view_bar()
        cv.addWidget(self.view_bar)
        self.hist_bar = self._hist_bar()
        cv.addWidget(self.hist_bar)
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
        eh.setSpacing(6)
        self.b_undo = QPushButton(tr('Hoàn tác'))
        self.b_undo.setToolTip(tr('Bỏ chỉnh sửa vừa rồi (Ctrl+Z)'))
        self.b_undo.clicked.connect(self.undo)
        self.b_redo = QPushButton(tr('Làm lại'))
        self.b_redo.setToolTip(tr('Khôi phục chỉnh sửa vừa hoàn tác (Ctrl+Y)'))
        self.b_redo.clicked.connect(self.redo)
        self.b_reset = QPushButton(tr('Về mặc định'))
        self.b_reset.setToolTip(tr('Trả mọi thanh về mặc định. Có thể hoàn tác.'))
        self.b_reset.clicked.connect(self._defaults)
        for b in (self.b_undo, self.b_redo, self.b_reset):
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
        self.w_reset.clicked.connect(lambda: (self._set_framing({}), self._framing_changed()))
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
        self.v_caption = label('', 'caption')
        self.v_caption.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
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
        b_fit = QPushButton(tr('Vừa khung'))
        b_fit.setToolTip('Ctrl+0')
        b_fit.clicked.connect(self.viewer.fit)
        h.addWidget(b_fit)
        b_100 = QPushButton('100%')
        b_100.setToolTip(tr('Ctrl+1. Ở trang Hoàn thiện: xem ảnh gốc của lần xuất gần nhất'))
        b_100.clicked.connect(self.view_actual)
        h.addWidget(b_100)
        return w

    def _hist_bar(self):
        w = QFrame()
        w.setObjectName('histBar')
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 8, 0)
        h.setSpacing(8)
        self.hist = Histogram()
        h.addWidget(self.hist, 1)
        v = QSettings('AstroStudio', 'AstroStudio').value('hist_log', False)
        log_on = v in (True, 'true', 'True', 1, '1')
        box, self.h_scale = seg(['Log', tr('Tuyến tính')], checked=0 if log_on else 1)
        fm = QFontMetrics(theme.font(13, QFont.Weight.DemiBold))
        for b, tip in zip(self.h_scale.buttons(), (tr('Thang logarit: dễ thấy vùng mờ và sao yếu'),
                                                   tr('Thang tuyến tính: đúng tỉ lệ số điểm ảnh'))):
            b.setToolTip(tip)
            b.setStyleSheet('padding: 0 10px;')
            w_btn = fm.horizontalAdvance(b.text()) + 24
            b.setMinimumWidth(w_btn)
            box.layout().setStretchFactor(b, w_btn)
        self.h_scale.idClicked.connect(self._set_hist_scale)
        self.hist.set_log(log_on)
        h.addWidget(box, 0, Qt.AlignmentFlag.AlignVCenter)
        return w

    def _set_hist_scale(self, i):
        on = i == 0
        self.hist.set_log(on)
        QSettings('AstroStudio', 'AstroStudio').setValue('hist_log', on)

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
        self.view_bar.setVisible(has_img)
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
        act(m, tr('Thoát'), self.close, 'Alt+F4')
        m = mb.addMenu(tr('&Sửa'))
        act(m, tr('Hoàn tác'), self.undo, 'Ctrl+Z')
        act(m, tr('Làm lại'), self.redo, 'Ctrl+Y')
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
        act(m, tr('Ẩn/hiện thanh bước'), lambda: self.rail.setVisible(not self.rail.isVisible()), 'Ctrl+B')
        act(m, tr('Ẩn/hiện bảng điều khiển'), lambda: self.side.setVisible(not self.side.isVisible()), 'Ctrl+I')
        act(m, tr('Ẩn/hiện nhật ký'), lambda: self.b_log.toggle(), 'Ctrl+L')
        m = mb.addMenu(tr('&Chạy'))
        act(m, tr('Chạy tất cả'), lambda: self.start_run(), 'F5')
        act(m, tr('Dừng'), self.stop_run, 'Shift+F5')
        act(m, tr('Lưu và xuất'), self.apply_finish, 'Ctrl+R')
        m = mb.addMenu(tr('Trợ &giúp'))
        act(m, tr('Kiểm tra công cụ (Siril, danh mục sao…)'), self.check_tools)
        m.addSeparator()
        act(m, tr('Giới thiệu {APP_NAME}').format(APP_NAME=APP_NAME), self.about)
        m = mb.addMenu('Ngôn ngữ / &Language' if i18n.LANG == 'vi' else '&Language / Ngôn ngữ')      # both: readable for either reader
        self.lang_group = QActionGroup(self)
        for k, name in i18n.LANGS.items():
            a = act(m, name, lambda _=False, k=k: self.set_language(k))
            a.setCheckable(True)
            a.setChecked(k == i18n.LANG)
            self.lang_group.addAction(a)

    def set_language(self, lang):
        """Kept for the next start; the tables of sliders and steps are built once, so the change needs a restart."""
        i18n.save(lang)
        if lang == i18n.LANG:
            return
        if self.proc or self.stars.job or getattr(self, '_stack_busy', False):         # never cut a run or a download short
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

    def about(self):
        m = QMessageBox(self)
        m.setWindowTitle(tr('Giới thiệu {APP_NAME}').format(APP_NAME=APP_NAME))
        m.setIconPixmap(QPixmap(LOGO).scaled(96, 96, Qt.AspectRatioMode.KeepAspectRatio,
                                             Qt.TransformationMode.SmoothTransformation))
        m.setText(f'<b>{APP_NAME}</b><br>{SLOGAN}')
        m.setInformativeText(tr('Phần mềm miễn phí, mã nguồn mở theo giấy phép GPL-3.0 trở lên.'))
        m.addButton(tr('Đóng'), QMessageBox.ButtonRole.AcceptRole)
        m.exec()

    # ---------- pages
    def _p_project(self):
        sc, v = page(tr('Dự án'), tr('Mở dự án đã có, hoặc tạo dự án mới từ ảnh thô hay ảnh đã stack.'))
        row = QHBoxLayout()
        b = QPushButton(tr('Dự án mới…'))
        b.setObjectName('primary')
        b.clicked.connect(lambda: self.rail.select(1))
        row.addWidget(b)
        b = QPushButton(tr('Mở dự án…'))
        b.clicked.connect(self.open_dialog)
        row.addWidget(b)
        row.addStretch()
        v.addLayout(row)
        v.addWidget(DataBox(self.stars))            # first thing seen on a new computer; gone once the catalogue is here
        v.addWidget(label(tr('Gần đây'), 'headline'))
        self.recent = QListWidget()
        self.recent.setMinimumHeight(360)
        self.recent.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.recent.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.recent.setUniformItemSizes(True)
        self.recent.itemClicked.connect(lambda it: self.open_project(it.data(Qt.ItemDataRole.UserRole)))
        v.addWidget(self.recent)
        self.p_info = label('', 'secondary', wrap=True)
        v.addWidget(self.p_info)
        self.recent.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.recent.customContextMenuRequested.connect(self._recent_menu)
        self.b_delete = QPushButton(tr('Xoá dự án…'))
        self.b_delete.setToolTip(tr('Chuyển dự án đang mở vào Thùng rác. Ảnh gốc không bị đụng tới.'))
        self.b_delete.clicked.connect(lambda: self.delete_project())
        self.b_delete.hide()
        v.addWidget(self.b_delete, 0, Qt.AlignmentFlag.AlignLeft)
        v.addStretch()
        self._fill_recent()
        return sc

    def _fill_recent(self):
        self.recent.clear()
        items = recent_projects()
        if not items:
            it = QListWidgetItem(tr('Chưa có dự án nào. Bấm "Dự án mới…" để bắt đầu.'))
            it.setFlags(Qt.ItemFlag.NoItemFlags)
            self.recent.addItem(it)
        for p in items:
            try:
                name = json.loads(Path(p, 'project.json').read_text(encoding='utf-8'))['name']
            except Exception:  # noqa: BLE001
                name = Path(p).name
            it = QListWidgetItem(f'{name}\n{_short(p)}')
            it.setToolTip(p)
            it.setData(Qt.ItemDataRole.UserRole, p)
            self.recent.addItem(it)

    IMPORT_HELP = (tr('Ảnh FITS hoặc TIFF đã stack sẵn (từ Siril, DSS, PixInsight…), hoặc một file RAW đơn của máy ảnh. App bỏ qua bước stack, bắt đầu từ gỡ nền. Chọn nhiều FITS, khác máy hay khác đêm cũng được, thì app ghép chúng theo vị trí sao. File gốc không bị sửa.'),
                   tr('Thư mục ảnh RAW của máy ảnh. Thư mục con lights / darks / flats / bias được nhận tự động; app nhận sai '
                   'thì đổi loại của nhóm đó. Dwarf 3 và Seestar cũng dùng được.'))

    def _p_import(self):
        sc, v = page(tr('Nhập ảnh'))
        mode = int(QSettings('AstroStudio', 'AstroStudio').value('import_mode', 1) or 0)
        self.i_mode_box, self.i_mode = seg([tr('Mở ảnh'), 'Stack'], checked=1 if mode != 0 else 0)
        for i, (b, tip) in enumerate(zip(self.i_mode.buttons(), (tr('Mở một ảnh (FITS, TIFF, RAW) hoặc ghép nhiều FITS'),
                                                                  tr('Stack thư mục ảnh thô')))):
            b.setToolTip(tip)
            b.setAccessibleName(tip)
            b.setMinimumHeight(32)
            self.i_mode_box.layout().setStretch(i, 1)          # equal-width segments across the panel
        self.i_mode.idClicked.connect(self._set_import_mode)
        v.addWidget(self.i_mode_box)
        self.i_now = label('', 'caption', wrap=True)
        v.insertWidget(1, self.i_now)
        self.i_help = label('', 'secondary', wrap=True)
        v.addWidget(self.i_help)
        row = QHBoxLayout()
        self.i_path = QLineEdit()
        self.i_path.setAcceptDrops(False)       # a dropped file or folder goes to the window's own handler
        self.i_path.returnPressed.connect(self._scan)
        row.addWidget(self.i_path, 1)
        b = QPushButton(tr('Chọn…'))
        b.clicked.connect(self._pick_import)
        row.addWidget(b)
        v.addLayout(row)
        self.b_scan = QPushButton(tr('Quét'))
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
        self.i_pano = QCheckBox(tr('Ghép pano Dải Ngân Hà'))
        self.i_pano.setToolTip(tr('Máy đặt trên chân cố định, xoay dần giữa các khung. App ghép trời theo vị trí sao, '
                               'ghép đất theo giờ chụp.'))
        self.i_pano.toggled.connect(self._pano_toggled)
        self.i_pano.hide()
        v.addWidget(self.i_pano)
        self.i_pano_help = label('', 'caption', wrap=True)
        self.i_pano_help.hide()
        v.addWidget(self.i_pano_help)
        self.i_trails = QCheckBox(tr('Ghép vệt sao'))
        self.i_trails.setToolTip(tr('Nhiều ảnh chụp liên tục, máy đứng yên một hướng. App nối đường đi của các ngôi sao thành vệt dài.'))
        self.i_trails.toggled.connect(self._trails_toggled)
        self.i_trails.hide()
        v.addWidget(self.i_trails)
        self.i_trails_help = label(tr('Nối các ảnh Light theo giờ chụp, càng nhiều ảnh vệt càng dài. Dark và flat có thì dùng, không bắt buộc.'),
                                   'caption', wrap=True)
        self.i_trails_help.hide()
        v.addWidget(self.i_trails_help)
        self.i_run_lbl = label(tr('Chuỗi ảnh'), 'secondary')
        self.i_run = QComboBox()
        self.i_run.setAccessibleName(tr('Chuỗi ảnh'))
        self.i_run.setToolTip(tr('App tách các đoạn chụp liên tục: giữa hai đoạn có thể máy đã xoay hướng khác, ghép chung sẽ hỏng.'))
        self.i_run.currentIndexChanged.connect(lambda _: self._update_estimate())
        for x in (self.i_run_lbl, self.i_run):
            x.hide()
            v.addWidget(x)
        self._runs = (None, [])
        self.i_clean = QCheckBox(tr('Xoá vệt vệ tinh, máy bay'))
        self.i_clean.setChecked(True)
        self.i_clean.hide()
        v.addWidget(self.i_clean)
        self.i_mosaic = QCheckBox(tr('Ghép mosaic'))
        self.i_mosaic.setToolTip(tr('Ảnh chụp nhiều ô trời cạnh nhau. App chia ảnh theo ô, stack từng ô rồi ghép thành một ảnh lớn.'))
        self.i_mosaic.clicked.connect(self._mosaic_clicked)
        self.i_mosaic.hide()
        v.addWidget(self.i_mosaic)
        self.i_mosaic_help = label('', 'caption', wrap=True)
        self.i_mosaic_help.hide()
        v.addWidget(self.i_mosaic_help)
        self._mosaic_seen = None
        self._mosaic_busy = False
        self.i_bad = BadFrames()
        self.i_bad.help.setText(tr('Có ánh sáng lạ mà các ảnh chụp cạnh nó không có, ví dụ đèn rọi vào ống kính. '
                                'Bấm vào một ảnh để xem, tích để bỏ khỏi stack.'))
        self.i_bad.looked.connect(self._show_bad)
        v.addWidget(self.i_bad)
        self.i_failed = QCheckBox(tr('Dùng cả khung Dwarf đánh dấu "failed" (app tự loại khung mờ)'))
        self.i_failed.setChecked(True)
        self.i_failed.hide()
        v.addWidget(self.i_failed)
        self.b_more = QPushButton(tr('Thêm ảnh để ghép…'))
        self.b_more.setToolTip(tr('Ghép thêm ảnh đã stack từ máy, ống kính hay đêm chụp khác'))
        self.b_more.clicked.connect(self._add_stacks)
        self.b_more.hide()
        v.addWidget(self.b_more, 0, Qt.AlignmentFlag.AlignLeft)
        # --- stacks from any camera / night, matched by plate solve
        self.i_stk = QWidget()
        sv = QVBoxLayout(self.i_stk)
        sv.setContentsMargins(0, 0, 0, 0)
        sv.setSpacing(12)
        sv.addWidget(label(tr('App định vị sao cho từng ảnh, đặt tất cả lên cùng một lưới pixel, rồi cân độ sáng và màu '
                           'theo các ngôi sao chung. Máy, ống kính hay đêm chụp khác nhau đều được.'), 'secondary',
                           wrap=True))
        row = QHBoxLayout()
        b = QPushButton(tr('Thêm ảnh…'))
        b.clicked.connect(self._add_stacks)
        row.addWidget(b)
        self.b_stk_remove = QPushButton(tr('Bỏ ảnh đang chọn'))
        self.b_stk_remove.clicked.connect(self._remove_stacks)
        row.addWidget(self.b_stk_remove)
        row.addStretch()
        sv.addLayout(row)
        self.s_table = QTableWidget(0, 4)
        self.s_table.setHorizontalHeaderLabels([tr('Ảnh'), tr('Máy'), tr('Tỉ lệ'), tr('Định vị sao')])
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
        sg.addWidget(label(tr('Khung ảnh theo:')), 0, 0)
        self.s_ref = QComboBox()
        self.s_ref.setAccessibleName(tr('Ảnh mốc'))
        sg.addWidget(self.s_ref, 0, 1)
        sg.addWidget(label(tr('Kiểu ghép:')), 1, 0)
        self.s_frame_box, self.s_frame = seg([tr('Tự động'), tr('Ảnh mốc'), 'Mosaic'])
        sg.addWidget(self.s_frame_box, 1, 1, Qt.AlignmentFlag.AlignLeft)
        sg.addWidget(label(tr('Tự động: các ảnh chụp những ô trời cạnh nhau thì ghép mosaic, chụp cùng một vùng thì '
                           'gộp theo ảnh mốc. Ảnh mốc: giữ đúng khung và độ phân giải của ảnh mốc. Mosaic: khung '
                           'mở rộng để chứa mọi ô. Độ sáng và màu luôn lấy theo ảnh mốc.'), 'caption', wrap=True), 2, 1)
        sg.setColumnStretch(1, 1)
        sv.addLayout(sg)
        self.i_stk.hide()
        v.addWidget(self.i_stk)
        self.s_infos = []
        # --- shared
        g = QGridLayout()
        g.setHorizontalSpacing(8)
        g.setVerticalSpacing(8)
        self.i_target_lbl = label(tr('Đối tượng:'))
        g.addWidget(self.i_target_lbl, 0, 0)
        self.i_target = QLineEdit()
        self.i_target.setPlaceholderText(tr('vd. M42, Andromeda, NGC 7000'))
        self.i_target.textChanged.connect(self._target_changed)
        g.addWidget(self.i_target, 0, 1)
        self.i_target_hint = label('', 'caption', wrap=True)
        g.addWidget(self.i_target_hint, 1, 1)
        self.i_pix_label = label(tr('Kích thước pixel:'))
        g.addWidget(self.i_pix_label, 2, 0)
        self.i_pix = QDoubleSpinBox()
        self.i_pix.setRange(0, 20)
        self.i_pix.setDecimals(2)
        self.i_pix.setSuffix(' µm')
        self.i_pix.setSpecialValueText(tr('chưa biết'))
        self.i_pix.setToolTip(tr('Dùng để định vị sao. App tự điền với máy ảnh phổ biến.'))
        g.addWidget(self.i_pix, 2, 1)
        self.i_focal_lbl = label(tr('Tiêu cự:'))
        g.addWidget(self.i_focal_lbl, 3, 0)
        self.i_focal = QDoubleSpinBox()
        self.i_focal.setRange(0, 5000)
        self.i_focal.setDecimals(0)
        self.i_focal.setSuffix(' mm')
        self.i_focal.setSpecialValueText(tr('chưa biết'))
        self.i_focal.setToolTip(tr('Tiêu cự ống kính hoặc kính thiên văn. Không biết thì để trống: app tìm theo hình sao (riêng ghép pano thì cần điền).'))
        g.addWidget(self.i_focal, 3, 1)
        self.i_preset_lbl = label(tr('Loại ảnh:'))
        g.addWidget(self.i_preset_lbl, 4, 0)
        self.i_preset = QComboBox()
        self.i_preset.addItem(tr('Tinh vân, thiên hà'))          # _offer_mw adds the other one; alone it is not shown
        self._galaxy = False
        self.i_preset.currentIndexChanged.connect(lambda *_: self._stacks_ui())
        g.addWidget(self.i_preset, 4, 1)
        self.i_mw_hint = label(tr('Cho một ảnh góc rộng có cả trời và đất. App tách trời và đất rồi chỉnh riêng từng phần. '
                               'Không biết tiêu cự thì để trống.'), 'caption', wrap=True)
        g.addWidget(self.i_mw_hint, 5, 1)
        g.addWidget(label(tr('Lưu dự án tại:')), 6, 0)
        self.i_dest = QLineEdit()
        g.addWidget(self.i_dest, 6, 1)
        v.addLayout(g)
        self.b_create = QPushButton(tr('Tạo dự án'))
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
        self.i_path.setPlaceholderText(tr('File ảnh: FITS, TIFF hoặc RAW…') if opening else tr('Thư mục ảnh…'))
        self.b_scan.setText(tr('Mở') if opening else tr('Quét'))
        self.i_table.hide()                     # nothing to list before a scan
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
        pano, trails_on = self._pano_import(), self._trails_import()
        self._offer_mw((opening and not many and r.get('kind') == 'linear') or (camera_set and not pano and not trails_on))
        mw = self._mw_import()
        self.i_mw_hint.setVisible(mw)
        self.i_mw_hint.setText(tr('Cho một ảnh góc rộng có cả trời và đất. App tách trời và đất rồi chỉnh riêng từng phần. '
                               'Không biết tiêu cự thì để trống.') if opening else
                               tr('Cho các ảnh RAW chụp góc rộng có cả trời và đất, chụp cùng một hướng. App stack theo sao, '
                               'tách trời và đất rồi chỉnh riêng từng phần. Nhiều hướng ghép lại thì tích Ghép pano.'))
        if r.get('status_mw'):
            self.i_status.setText(r['status_mw' if mw else 'status'])
        self.i_pano.setVisible(camera_set)
        self.i_pano_help.setVisible(pano)
        self.i_trails.setVisible(camera_set)
        self.i_trails_help.setVisible(trails_on)
        self.i_clean.setVisible(trails_on)
        for x in (self.i_run_lbl, self.i_run):
            x.setVisible(trails_on and self.i_run.count() > 0)
        many_ok = not opening and r.get('kind') in ('camera', 'seestar') and not pano and not mw and not trails_on
        self.i_mosaic.setVisible(many_ok)
        self.i_mosaic_help.setVisible(many_ok and bool(self.i_mosaic_help.text()))
        self.i_bad.setVisible(many_ok and self.i_bad.list.count() > 0)
        # a pano needs no object; pixel size and focal length are asked only when the frames do not tell
        for x in (self.i_target_lbl, self.i_target, self.i_target_hint):
            x.setVisible(not pano and not mw and not trails_on)
        for x in (self.i_preset_lbl, self.i_preset):
            x.setVisible(not pano and not trails_on and self.i_preset.count() > 1)
        no_focal = pano and not all(gr.get('focal') for gr in r['groups'])
        pix = not many and not trails_on and not (pano and r.get('pixel_known'))   # each stack carries its own scale in the FITS header
        self.i_pix_label.setVisible(pix)
        self.i_pix.setVisible(pix)
        self.i_focal_lbl.setVisible(opening and not many or no_focal)
        self.i_focal.setVisible(opening and not many or no_focal)

    def _offer_mw(self, on):
        """the second choice of 'Loại ảnh' is for one opened picture or one set of camera RAW frames (not a pano)"""
        box = self.i_preset
        if on == (box.count() > 1):
            return
        box.blockSignals(True)
        if on:
            box.addItem(MW_NAME)
        else:
            box.setCurrentIndex(0)
            box.removeItem(1)
        box.blockSignals(False)

    def _mw_import(self):
        return self.i_preset.currentIndex() == 1

    def _galaxy_ha(self, pipeline):
        """a galaxy: its Ha is told from the light around it, not from the star colour (yellow core)"""
        for s in pipeline:
            if self._galaxy and s['stage'] == 'finish':
                s['params']['ha_local'] = True

    def _look_for_bad(self, r):
        """after a scan, behind the mosaic check: frames spoilt by a lamp or a lit band. Creating the project need not wait:
        the stack step looks too and the frame check page shows it"""
        from .. import badframes
        self.i_bad.fill([])
        if r.get('kind') not in ('camera', 'seestar') or r.get('pano') or self._mw_import():
            return
        lights = [g for g in r['groups'] if g['role'] == 'light']
        if any(0 < (g.get('focal') or 0) <= scan.PANO_FOCAL for g in lights):
            return
        w = Worker(badframes.check, [f for g in lights for f in g['files']])
        w.done.connect(lambda bad, r=r: self._bad_found(r, bad))
        w.failed.connect(lambda _e: None)                      # only advice: the import goes on without it
        self._keep(w)

    def _bad_found(self, r, bad):
        if r is self.scan_result:
            self.i_bad.fill(bad)
            self._stacks_ui()

    def _show_bad(self, bad):
        from .. import badframes
        try:
            rgb = badframes.picture(bad)
        except Exception:  # noqa: BLE001 - the file is gone or the disk is unplugged
            rgb = None
        name = Path(bad['file']).name
        self._show(to_qimage(rgb / 255.0) if rgb is not None else None,
                   tr('{name} (kéo sáng để xem{p1})').format(name=name, p1=tr(", khung cam là chỗ nghi hỏng") if bad.get("box") else "") if rgb is not None
                   else tr('{name}: không mở được ảnh này').format(name=name), hist=False)

    def _look_for_mosaic(self, r):
        """after a scan: do the lights show several fields? The answer ticks the box; it stays the user's to change"""
        self._mosaic_seen, self._mosaic_busy = None, False
        self.i_mosaic.setChecked(False)
        self.i_mosaic_help.setText('')
        self.i_bad.fill([])
        if r.get('kind') not in ('camera', 'seestar') or r.get('pano') or self._mw_import():
            return
        self._mosaic_busy = True
        self.i_mosaic_help.setText(tr('Đang xem ảnh chụp một hay nhiều ô trời…'))
        self.b_create.setEnabled(False)
        w = Worker(scan.find_mosaic, r['groups'], None, self.i_pix.value() or None)
        w.done.connect(lambda m, r=r: self._mosaic_found(r, m))
        w.failed.connect(lambda _e, r=r: self._mosaic_found(r, None))
        self._keep(w)

    def _mosaic_found(self, r, m):
        if r is not self.scan_result:
            return                                             # another folder was scanned meanwhile
        self._mosaic_busy, self._mosaic_seen = False, m
        self.b_create.setEnabled(True)
        self.i_mosaic.setChecked(bool(m and m['mosaic']))
        self._mosaic_text()
        self._look_for_bad(r)                                  # one after the other: both read every frame

    def _mosaic_clicked(self, _on):
        self._mosaic_text()

    def _mosaic_text(self):
        m, on, n = self._mosaic_seen, self.i_mosaic.isChecked(), 0
        n = len(m['fields']) if m else 0
        t = ''
        if m and m['mosaic']:
            t = tr('App thấy {n} ô trời cạnh nhau').format(n=n) + (tr(' nên đã tự bật. Mỗi ô được stack riêng rồi ghép lại.') if on else
                                                    tr('. Không ghép mosaic thì chỉ còn vùng trời của một ô.'))
        elif m and m['unsure']:
            t = (tr('Ảnh chụp {n} hướng khác nhau nhưng app chưa định vị được nên không tự bật. '
                 'Nếu là các ô cạnh nhau thì tích vào đây.').format(n=n) if not on else
                 tr('Ảnh chụp {n} hướng khác nhau. App stack từng hướng rồi ghép những ô định vị được.').format(n=n))
        elif on:
            t = tr('App xem lại từng ảnh lúc stack. Nếu mọi ảnh chụp cùng một ô thì stack như thường.')
        if m and m['apart']:
            t += (' ' if t else '') + (tr("Có {p0} ảnh chụp vùng trời khác hẳn: "
                                       'nên tách ra thư mục riêng.').format(p0=sum(len(g['files']) for g in m['apart'])))
        self.i_mosaic_help.setText(t)
        self._stacks_ui()

    def _mosaic_import(self):
        return not self.i_mosaic.isHidden() and self.i_mosaic.isChecked()

    def _pano_import(self):
        """'Stack' with the pano box ticked on a set of camera RAW frames."""
        return not self._opening() and (self.scan_result or {}).get('kind') == 'camera' and self.i_pano.isChecked()

    def _trails_import(self):
        """'Stack' with the star trail box ticked on a set of camera RAW frames."""
        return not self._opening() and (self.scan_result or {}).get('kind') == 'camera' and self.i_trails.isChecked()

    def _find_runs(self, lights):
        """the runs of the frames marked as Light, the longest chosen; no list when there is only one"""
        if self._runs[0] == lights:
            return
        runs = scan.trail_runs(lights)
        self._runs = (list(lights), runs)
        self.i_run.blockSignals(True)
        self.i_run.clear()
        if runs and len(runs[0]['files']) < len(lights):
            for r in runs:
                text = tr('{n} ảnh · {a} đến {b} · {s:g} giây').format(n=len(r['files']), a=f"{r['start']:%d/%m %H:%M}", b=f"{r['end']:%H:%M}", s=r['exp'])
                self.i_run.addItem(text + (f" · {r['focal']:g} mm" if r['focal'] else ''))
            self.i_run.addItem(tr('Tất cả {n} ảnh Light').format(n=len(lights)))
        self.i_run.blockSignals(False)
        for x in (self.i_run_lbl, self.i_run):
            x.setVisible(self.i_run.count() > 0)

    def _run_files(self, lights):
        i = self.i_run.currentIndex()
        return [f.replace('\\', '/') for f in self._runs[1][i]['files']] if self.i_run.count() and 0 <= i < len(self._runs[1]) else lights

    def _trails_toggled(self, on):
        r = self.scan_result or {}
        if on:
            if not self.i_pano.isChecked():
                self._mw_before = self._mw_import()             # the kind of picture comes back when the box is cleared
            self.i_pano.setChecked(False)
        if r.get('kind') == 'camera':
            self.i_status.setText(r['status_pano' if on else 'status'])
        self._stacks_ui()
        if not on and getattr(self, '_mw_before', False) and self.i_preset.count() > 1:
            self.i_preset.setCurrentIndex(1)
        self._update_estimate()

    def _pano_toggled(self, on):
        r = self.scan_result or {}
        if on:
            self.i_trails.setChecked(False)
        if r.get('kind') == 'camera':
            self.i_status.setText(r['status_pano' if on else 'status'])      # dark / flat advice is for stacking only
        self.i_pano_help.setText((tr('App thấy các khung chụp nhiều hướng bằng ống góc rộng nên đã tự bật. ')
                                  if r.get('pano') else '') + tr('Chỉ dùng các nhóm Light. Không cần dark, flat hay toạ độ GPS.'))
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

    QC_HELP = (tr('Các stack và trọng số khi ghép. Stack có sao to, mờ (FWHM cao) thì trọng số thấp hơn.'),
               tr('Từng khung của pano: số sao dùng để định vị và sai số. Khung ít sao vẫn ghép được nhờ khung bên cạnh.'),
               tr('Vạch cam trên ảnh là ranh giới app dùng để tách trời và đất.'),
               tr('Thông tin của chuỗi ảnh. Vạch cam là ranh giới trời và đất: vệt sao chỉ nằm phía trên vạch.'))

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

    def _has(self, stage):
        return bool(self.proj) and any(x['stage'] == stage for x in self.proj.data['pipeline'])

    def _is_pano(self):
        return self._has('pano') or self._has('pano_align')

    def _land(self):
        """the finish stage of this project when it develops sky and land apart, else None"""
        return next((k for k in LAND if self._has(k)), None)

    def _finish_stage(self):
        return self._land() or 'finish'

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
        self._framing_timer.setInterval(40)
        self._framing_timer.timeout.connect(self._draw_framing)
        return box

    def _set_framing(self, p):
        from .. import panoview
        d = {**panoview.DEFAULTS, **p}
        self.w_proj.setCurrentIndex(max(0, self.w_proj.findData(d['proj'])))
        self._alt_auto = d['alt'] is None               # follows the picture until the slider is moved
        for k, w in self.w_rows.items():
            w.set_value(d[k] or 0.0)
        self.w_frame.button(int(d['frame'] == 'all')).setChecked(True)
        i = min(range(len(self.SIZES)), key=lambda j: abs(self.SIZES[j][0] - d['mp']))
        self.w_size.setCurrentIndex(i)
        self.w_flat.setChecked(bool(d.get('flatten', True)))

    def _framing(self):
        """what the controls say, as parameters of 'pano_view': only what differs from the defaults"""
        from .. import panoview
        p = {k: round(w.value(), 4) for k, w in self.w_rows.items()}
        if self._alt_auto or not self._uses_alt():
            p.pop('alt')
        p.update(proj=self.w_proj.currentData(), frame='all' if self.w_frame.checkedId() else 'fill', mp=self.w_size.currentData())
        out = {k: x for k, x in p.items() if x != panoview.DEFAULTS[k]}
        if self.proj:                                   # these have no control of their own
            had = self.proj.data['pipeline'][self.proj.index_of('pano_view')].get('params', {})
            out.update({k: had[k] for k in ('even', 'whole') if k in had})
        return out if self.w_flat.isChecked() else {**out, 'flatten': False}

    def _uses_alt(self):
        from .. import panoview
        a, p = self._pano_align[1], self.w_proj.currentData()
        return (panoview.choose(a.scene) if p == 'auto' and a else p) == 'stereo'

    def _framing_changed(self, key=None):
        if key == 'alt':
            self._alt_auto = False
        self._framing_timer.start()

    def _draw_framing(self):
        from .. import panoview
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
                from ..stages_pano import even_picture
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
            from ..stages_pano import open_align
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

    def _fill_qc_mw(self):
        self.q_table.hide()
        art = self._art('mw_split') or {}
        if not art.get('sky_mask'):
            self.q_note.setText(tr('Chưa tách trời và đất. Bấm "Chạy tất cả" trước.'))
            first = self._stage_dir('load') or self._stage_dir('combine')       # one opened picture, or a camera stack
            img = load_qimage(first / 'preview.jpg') if first else None
            return self._show(img, tr('Ảnh chưa chỉnh (kéo sáng tự động)') if img else tr('Chưa có ảnh: bấm "Chạy tất cả"'))
        self.q_note.setText(tr('App đã định vị được sao nên biết Dải Ngân Hà nằm ở đâu.') if art.get('meta', {}).get('solved') else
                            tr('App không định vị được sao nên tìm Dải Ngân Hà theo độ sáng. Ảnh vẫn chỉnh được bình thường.'))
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
        self.b_stack_dir.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(stackfile.current(self.proj)[0][0]).parent))))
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
        b = QPushButton(tr('Chạy tất cả'))
        b.clicked.connect(lambda: self.start_run())
        row.addWidget(b)
        b = self.b_from = QPushButton(tr('Chạy lại từ bước đã chọn'))
        b.setToolTip(tr('Chọn một dòng trong bảng trên trước'))
        b.setEnabled(False)
        b.clicked.connect(self._run_from_selected)
        self.r_list.itemSelectionChanged.connect(lambda: self.b_from.setEnabled(bool(self.r_list.selectedItems()) and self.proc is None))
        row.addWidget(b)
        row.addStretch()
        v.addLayout(row)
        v.addStretch()
        return sc

    def _p_color(self):
        sc, v = page(tr('Màu & nền'), tr('Ảnh giữa là phần nền sáng (ô nhiễm ánh sáng, gradient) đã được gỡ. Nếu thấy '
                     'hình tinh vân hay thiên hà trong đó thì là đã gỡ quá tay: tăng độ mượt, giảm bậc hoặc đổi cách gỡ.'))
        g = QGridLayout()
        g.setHorizontalSpacing(8)
        g.setVerticalSpacing(8)
        g.addWidget(label(tr('Cách gỡ nền:')), 0, 0)
        self.c_method = QComboBox()
        self.c_method.addItem(tr('Đa thức (Siril subsky)'), 'subsky')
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
        self._bge_method_changed()
        self.c_flat = QCheckBox(tr('San nền (ảnh chụp không có flat)'))
        v.addWidget(self.c_flat)
        v.addWidget(label(tr('Khử tối góc còn sót. App tự bật khi ảnh máy ảnh không có flat. Nên tắt nếu tinh vân '
                          'phủ gần kín khung, vì phần mờ có thể bị trừ theo.'), 'secondary', wrap=True))
        b = QPushButton(tr('Gỡ nền lại và chạy tiếp'))
        b.clicked.connect(self._apply_bge)
        v.addWidget(b, 0, Qt.AlignmentFlag.AlignLeft)
        v.addWidget(label(tr('Định vị & cân màu'), 'headline'))
        self.c_info = label('', 'secondary', wrap=True)
        v.addWidget(self.c_info)
        self.c_true = QCheckBox(tr('Màu thật của máy ảnh'))
        v.addWidget(self.c_true)
        v.addWidget(label(tr('Tách phần màu bị lẫn trong cảm biến, nên tinh vân và sao rực đúng màu. Tắt nếu ảnh đã được phần mềm khác '
                          'chuyển màu. Bật cho dự án cũ sẽ đổi màu ảnh; các ảnh đã xuất vẫn giữ.'), 'secondary', wrap=True))
        self.b_true = QPushButton(tr('Cân màu lại và chạy tiếp'))
        self.b_true.clicked.connect(self._apply_colour)
        v.addWidget(self.b_true, 0, Qt.AlignmentFlag.AlignLeft)
        v.addStretch()
        return sc

    def _p_finish(self):
        """Two panels on one step: deep-sky sliders, or sky / land sliders for a pano project."""
        self.f_pages = QStackedWidget()
        self.f_pages.addWidget(self._p_finish_deep())
        self.land = {k: self._p_finish_land(k) for k in LAND}
        for q in self.land.values():
            self.f_pages.addWidget(q.page)
        return self.f_pages

    def _p_finish_land(self, stage):
        """-> the page and the parts of it that change"""
        q = SimpleNamespace(rows={}, style=None, look=None)
        sc, v = page(tr('Hoàn thiện'))
        if stage == 'trails_finish':
            v.addWidget(label(tr('Kiểu vệt'), 'headline'))
            q.look = QComboBox()
            q.look.setAccessibleName(tr('Kiểu vệt'))
            for _, name, tip in TRAIL_STYLES:
                q.look.addItem(name)
                q.look.setItemData(q.look.count() - 1, tip, Qt.ItemDataRole.ToolTipRole)
            q.look.setPlaceholderText(tr('Tự chỉnh'))
            q.look.activated.connect(self._set_look)
            v.addWidget(q.look)
            q.look_hint = label('', 'caption', wrap=True)
            v.addWidget(q.look_hint)
        if stage == 'mw_finish':
            v.addWidget(label(tr('Kiểu ảnh'), 'headline'))
            box, q.style = seg([x[1] for x in MW_STYLES])
            q.style.idClicked.connect(self._set_style)
            v.addWidget(box)
            q.style_hint = label('', 'caption', wrap=True)
            q.style_hint.setMinimumHeight(48)                       # room for the longest text, so nothing jumps
            q.style_hint.setAlignment(Qt.AlignmentFlag.AlignTop)
            v.addWidget(q.style_hint)
        regions = stage == 'mw_layers'
        v.addWidget(label(tr('Vùng chỉnh') if regions else tr('Xem'), 'headline'))
        box, q.view = seg([x[0] for x in REGION_VIEWS] if regions else [tr('Ảnh'), tr('Đường chân trời')])
        q.solo, q.groups, q.hues = None, [], {}
        if regions:
            fm = QFontMetrics(theme.font(13, QFont.Weight.DemiBold))
            for b, (gname, _) in zip(q.view.buttons(), REGION_SLIDERS):
                b.setToolTip(tr('Các thanh của vùng: {gname}').format(gname=gname))
                b.setAccessibleName(tr('Vùng {gname}').format(gname=gname))
                b.setStyleSheet('padding: 0 5px;')
                b.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
                box.layout().setStretchFactor(b, fm.horizontalAdvance(b.text() + ' •') + 14)      # room for the name and its dot
        else:
            q.view.buttons()[1].setToolTip(tr('Vẽ ranh giới app dùng để tách trời và đất'))
        q.view.idClicked.connect(self._set_view)
        v.addWidget(box)
        if regions:
            q.solo = QCheckBox(tr('Làm tối các vùng khác'))
            q.solo.setToolTip(tr('Chỉ để nhìn vùng đang chỉnh. Ảnh xuất ra không bị ảnh hưởng.'))
            q.solo.toggled.connect(lambda _: self._set_view(q.view.checkedId()))
            v.addWidget(q.solo)
            q.note = label(tr('Ảnh này hầu như không có Ha. Máy ảnh chưa độ thường không ghi được.'), 'caption', wrap=True)
            v.addWidget(q.note)
        sliders, defaults, _ = LAND[stage]
        for gname, rows in sliders:
            head = label(gname, 'headline')
            v.addWidget(head)
            q.groups.append((head, [x[0] for x in rows]))
            for key, lab, lo, hi, dec, hint, show, en in rows:
                if regions and key in mwlayers.HUE_SLIDERS:
                    q.hues[key] = HueBands(HUE_BANDS)
                    q.hues[key].setAccessibleName(tr('Chọn màu để chỉnh: {gname}').format(gname=gname))
                    q.hues[key].bandChanged.connect(lambda _: self._show_region(q))
                    v.addWidget(q.hues[key])
                w = SliderRow(key, lab, lo, hi, defaults[key], decimals=dec, hint=hint, show=show, en=en)
                w.valueChanged.connect(self._slider_changed)
                q.rows[key] = w
                v.addWidget(w)
        v.addStretch()
        q.body = sc.widget()
        q.page, q.miss, q.miss_text = with_banner(sc)
        q.status = self.f_status
        if regions:
            self._show_region(q)
        return q

    def _show_region(self, q):
        """only the sliders of the chosen region; a dot on every region that has been adjusted"""
        i = max(0, q.view.checkedId())
        off = {f'{base}_{n}' if n else base for base, b in q.hues.items() for n, *_ in HUE_BANDS if n != b.current}
        for k, (head, keys) in enumerate(q.groups):
            head.setVisible(k == i)
            for key in keys:                     # set once: a row shown and hidden again squeezes the others for a moment
                q.rows[key].setVisible(k == i and key not in off)
            for base, b in q.hues.items():
                if base in keys:
                    b.setVisible(k == i)
                    b.set_edited(n for n, *_ in HUE_BANDS if not q.rows[f'{base}_{n}' if n else base].is_default())
        q.solo.setVisible(i > 0)
        prev = self.preview.prev if getattr(self, 'preview', None) else None
        q.note.setVisible(REGION_VIEWS[i][1] == 'ha' and not getattr(prev, 'has_ha', True))
        for b, (name, _), (_, keys) in zip(q.view.buttons(), REGION_VIEWS, q.groups):
            b.setText(f'{name} •' if any(not q.rows[x].is_default() for x in keys) else name)

    def _land_view(self):
        """what the preview of a landscape draws"""
        q = self.land[self._land()]
        i = max(0, q.view.checkedId())
        return (REGION_VIEWS[i][1] if q.solo.isChecked() else 'final') if q.solo else ('final', 'line')[i]

    def _set_land_ui(self, p):
        stage = self._land()
        q, defaults = self.land[stage], LAND[stage][1]
        self.ui_vals = {**defaults, **{k: x for k, x in p.items() if k in defaults}}
        for k, w in q.rows.items():
            w.set_value(self.ui_vals[k])
        if q.solo:
            self._show_region(q)
        if q.look:
            self._show_look(q)
        if q.style:
            i = [x[0] for x in MW_STYLES].index(milkyway.style_of(self.ui_vals))
            q.style.button(i).setChecked(True)
            q.style_hint.setText(MW_STYLES[i][2] + ('' if MW_STYLES[i][0] == 'natural' else
                                                   tr(' Màu trời là màu của kiểu ảnh, không phải màu máy ghi được.')))

    def _show_look(self, q):
        name = trails.style_of(self.ui_vals)
        i = next((k for k, x in enumerate(TRAIL_STYLES) if x[0] == name), -1)
        q.look.setCurrentIndex(i)
        q.look_hint.setText(TRAIL_STYLES[i][2] if i >= 0 else tr('Các thanh Vệt sao đang ở mức riêng của bạn.'))

    def _set_look(self, i):
        """a look sets the sliders that shape a trail; brightness and colour stay as they are"""
        if self._mine() and trails.style_of(self.ui_vals) != TRAIL_STYLES[i][0]:
            self._before_edit('look')
            self._set_land_ui({**self.ui_vals, **trails.style_values(TRAIL_STYLES[i][0])})
            self._finish_busy()
            self._debounce.start()

    def _set_style(self, i):
        if self._mine() and self.ui_vals.get('style') != MW_STYLES[i][0]:
            self._before_edit('style')
            self._set_land_ui({**self.ui_vals, 'style': MW_STYLES[i][0]})      # the sliders stay as they are
            self._finish_busy()
            self._debounce.start()

    def _enter_finish_land(self, stage):
        fi = self.proj.index_of(stage)
        if not self._mine():
            self._set_land_ui(self.proj.data['pipeline'][fi].get('params', {}))
            self._reset_edits(self.proj.root)
        rec = self.proj.data['state'].get(self.proj.stage_id(fi - 1), {})
        need = LAND[stage][2]
        if self._finish_ready(rec, need):
            self._start_preview(tuple(rec['art'][k] for k in need), stage)

    def _p_finish_deep(self):
        """On top, and always in sight: the layer. Under them only the sliders of that layer."""
        body = QWidget()
        bv = QVBoxLayout(body)
        bv.setContentsMargins(0, 0, 0, 0)
        bv.setSpacing(0)
        top = QWidget()
        v = QVBoxLayout(top)
        v.setContentsMargins(16, 16, 16, 12)
        v.setSpacing(8)
        bv.addWidget(top)

        def tight(group, tips, pad=6, dot=False):
            fm = QFontMetrics(theme.font(13, QFont.Weight.DemiBold))
            lay = group.parent().layout()
            for b, tip in zip(group.buttons(), tips):        # short labels share the panel width
                b.setToolTip(tip)
                b.setStyleSheet(f'padding: 0 {pad}px;')
                b.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)    # equal, with or without the dot
                if dot:
                    lay.setStretchFactor(b, fm.horizontalAdvance(b.text() + ' •') + 2 * pad + 6)

        row = QHBoxLayout()
        row.addWidget(label(tr('Hoàn thiện'), 'title'), 1)
        box, self.f_mode = seg([tr('Cơ bản'), tr('Nâng cao')])
        tight(self.f_mode, (tr('Chỉ các thanh hay dùng'), tr('Thêm các thanh ít dùng')), pad=6)
        for b, name in zip(self.f_mode.buttons(), (tr('Cơ bản: chỉ các thanh hay dùng'), tr('Nâng cao: mọi thanh'))):
            b.setAccessibleName(name)
        box.setFixedWidth(172)
        self.f_mode.idClicked.connect(self._set_mode)
        row.addWidget(box)
        v.addLayout(row)
        self._preset = presets.DEFAULT           # not a choice: an older project keeps the look it was saved with
        v.addWidget(label(tr('Lớp'), 'headline'))
        box, self.f_view = seg([x[0] for x in LAYERS])
        tight(self.f_view, self.VIEW_HINT, pad=6, dot=True)
        self.f_view.idClicked.connect(self._set_view)
        v.addWidget(box)

        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.Shape.NoFrame)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        inner = QWidget()
        sc.setWidget(inner)
        self.f_scroll = sc
        bv.addWidget(sc, 1)
        v = QVBoxLayout(inner)
        v.setContentsMargins(16, 0, 16, 16)
        v.setSpacing(8)
        steady(sc, v)
        self.f_show_box = QWidget()             # picking a layer keeps the whole picture: seeing it alone is asked for here
        row = QHBoxLayout(self.f_show_box)
        row.setContentsMargins(0, 0, 0, 0)
        name = label(tr('Xem'), 'headline')
        name.setStyleSheet('margin-top: 0px; padding-top: 0px;')     # beside its buttons, not above them
        row.addWidget(name)
        box, self.f_show = seg([tr('Cả ảnh'), tr('Chỉ lớp này')])
        tight(self.f_show, (tr('Vừa kéo vừa thấy cả ảnh'), tr('Chỉ hiện lớp đang chỉnh. Ảnh xuất ra không bị ảnh hưởng')))
        self.f_show.idClicked.connect(lambda _: self._set_view(self.f_view.checkedId()))
        row.addWidget(box, 1)
        v.addWidget(self.f_show_box)
        self.f_view_hint = label('', 'caption', wrap=True)
        v.addWidget(self.f_view_hint)
        self.f_rows, self.f_heads = {}, {}
        spec = {s[0]: s for s in SLIDERS}
        for gname, keys in GROUPS.items():
            heads = [label(gname, 'headline')]
            if gname == tr('Màu từng dải'):
                self.f_bands = HueBands()
                self.f_bands.bandChanged.connect(self._band_changed)
                self.f_band_name = label(tr('Đang chọn: Đỏ. Khí hydro (Ha)'), 'caption', wrap=True)
                self.f_band_name.setMinimumHeight(2 * QFontMetrics(theme.font(11)).lineSpacing() + 2)
                self.f_band_name.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
                heads += [self.f_bands, self.f_band_name]
            for w in heads:
                v.addWidget(w)
            self.f_heads[gname] = heads
            for k in keys:
                key, lab, lo, hi, dec, _, hint, show, en = spec[k]
                r = SliderRow(key, lab, lo, hi, 0.0 if lo < 0 else lo, decimals=dec, hint=hint, show=show, en=en)
                r.valueChanged.connect(self._slider_changed)
                self.f_rows[k] = r
                v.addWidget(r)
            if gname == tr('Nền trời'):
                self.f_flatten = QCheckBox(tr('Làm đều nền trời'))
                self.f_flatten.toggled.connect(lambda on: self._slider_changed('flatten', on))
                v.addWidget(self.f_flatten)
        v.addStretch()
        self._set_mode(0)
        self._debounce = QTimer(self)           # started once and left to run out, so the picture follows the drag
        self._debounce.setSingleShot(True)
        self._debounce.setInterval(40)
        self._debounce.timeout.connect(self._request_preview)
        self._busy = QTimer(self)
        self._busy.setSingleShot(True)
        self._busy.setInterval(700)
        self._busy.timeout.connect(lambda: self._finish_note(tr('Đang cập nhật…')))
        self._settle = QTimer(self)             # moves less than this apart are one step for undo
        self._settle.setSingleShot(True)
        self._settle.setInterval(700)
        self.f_body = body
        w, self.f_miss, self.f_miss_text = with_banner(body)
        return w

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

    # ---------- step switching / viewer content
    def _on_step(self, i):
        # the import table needs more room; minimum widths keep the splitter from squeezing the step rail
        if self.stack.currentIndex() == 5 and i != 5:
            self._commit_finish()
        self.stack.setMinimumWidth(440 if i == 1 else 300)
        self.stack.setCurrentIndex(i)
        QTimer.singleShot(0, self._fit_panel)
        self.b_split.setEnabled(i == 5)
        if i != 5:
            self.b_split.setChecked(False)
        self.refresh_step(i)
        self._show_next()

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
            self.b_next.setToolTip('' if back else tr('Sang bước tiếp theo (Alt+→)'))
        self.b_next.setEnabled(open_)
        self.n_note.setText('' if open_ or n is None else tr('Đang chạy, xong thì sang được bước sau.') if self.proc else
                            tr('Chạy xong thì sang được bước sau.'))
        # at most one primary button per screen: the page's own active action wins, else Run all, else Next
        done = bool(self.proj) and self.proc is None and all(r[1] == 'done' for r in self.proj.status())
        w_main = framing and self.w_apply.isEnabled() and self.proc is None
        f_main = fin and self.b_apply.isEnabled() and self.proc is None
        e_main = self.rail.current == 6 and bool(self.proj) and self.proc is None
        _set_main(self.w_apply, w_main)
        _set_main(self.b_apply, f_main)
        self.b_export.setEnabled(bool(self.proj) and self.proc is None)
        _set_main(self.b_export, e_main)
        own = self.rail.current in (0, 1) or w_main or f_main or e_main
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
            img = self._latest_preview() if self.proj else None
            self._show(img, self._preview_caption(tr('Ảnh mới nhất của dự án')) if img else
                       tr('Chưa có ảnh') if self.proj else tr('Mở hoặc tạo dự án để bắt đầu'))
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

    def _show(self, img, caption='', rgb=None, before=None, hist=True):
        if isinstance(img, QImage) or img is None:
            self.viewer.empty_text = caption if img is None else self.viewer.empty_text
            self.viewer.set_images(img, before, keep_view=False)
        self.v_caption.setText(caption)
        self.v_caption.setToolTip(caption)
        if not hist:
            self.hist.set_image(None)
        elif rgb is not None:
            self.hist.set_image(rgb)
        elif img is not None:
            self.hist.set_image(_qimage_rgb(img))
        else:
            self.hist.set_image(None)
        self._sync_view_bars()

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
            rec = self.proj.data['state'].get(self.proj.stage_id(self.proj.index_of('export')), {})
        except KeyError:
            return []
        return [o for o in (rec.get('art') or {}).get('outputs') or [] if Path(o).exists()]

    def _preview_caption(self, fallback):
        sid = getattr(self, '_preview_sid', None)
        if sid == 'out':
            return tr('Ảnh đã xuất lần trước')
        return tr('Sau bước {p0}: {p1}').format(p0=int(sid[:2]) + 1, p1=STAGE_NAMES.get(sid[3:], sid[3:])) if sid else fallback

    # ---------- project
    def open_dialog(self):
        d = QFileDialog.getExistingDirectory(self, tr('Mở thư mục dự án'), str(Path.home() / 'Pictures' / 'AstroStudio'))
        if d:
            self.open_project(d)

    def open_project(self, root):
        if not root:
            return
        if self.proc:
            return self.say(tr('Đang chạy dự án này. Bấm "Dừng" hoặc chờ xong rồi mở dự án khác.'))
        self._commit_finish()
        try:
            proj = Project(root)
        except Exception as e:  # noqa: BLE001
            self.say(tr('Không mở được dự án: {e}. Chọn thư mục có tệp project.json.').format(e=engine_text(str(e))), error=True)
            return
        self.proj = proj
        if not proj.data['state'] and not (proj.root / 'stack_export.json').exists():      # a new project: the last choice made
            try:
                kinds, folder = json.loads(QSettings('AstroStudio', 'AstroStudio').value('stack_export', '') or 'null')
                stackfile.set_options(proj.root, kinds, folder if folder and Path(folder).is_dir() else '')
            except (TypeError, ValueError, OSError):
                pass
        self.ui_vals = {}
        self._reset_edits()
        self.h_status.setText('')
        self._last_final = self._before = None
        remember_project(self.proj.root)
        self.viewer.brand = None
        self.setWindowTitle(f"{self.proj.data['name']} – {APP_NAME}")
        self._stop_preview()
        self.h_name.setText(self.proj.data['name'])
        self.b_stop.show()
        self.b_runall.show()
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

    # ---------- deleting a project
    def _recent_menu(self, pos):
        it = self.recent.itemAt(pos)
        root = it.data(Qt.ItemDataRole.UserRole) if it else None
        if root:
            m = QMenu(self)
            m.addAction(tr('Mở dự án'), lambda: self.open_project(root))
            m.addAction(tr('Xoá dự án…'), lambda: self.delete_project(root))
            m.exec(self.recent.viewport().mapToGlobal(pos))

    def _ask_delete(self, root, name):
        """-> None to leave it, else whether the exported pictures stay"""
        files = [f for f in root.rglob('*') if f.is_file()]
        outs = {f for f in files if f.relative_to(root).parts[0] == 'output'}
        size = sum(f.stat().st_size for f in files if f.relative_to(root).parts[0] in OWN and f not in outs)
        users = [Path(p).name for p in recent_projects() if Path(p).resolve() != root and self._uses(p, root)]
        m = QMessageBox(self)
        m.setIcon(QMessageBox.Icon.Warning)
        m.setWindowTitle(APP_NAME)
        m.setText(tr('Xoá dự án "{name}"?').format(name=name))
        text = tr('Các thiết lập, chỉnh sửa và tệp trung gian ({p0}) chuyển vào Thùng rác của Windows. Muốn lấy lại thì khôi phục từ đó; '
                  'dọn Thùng rác rồi ổ đĩa mới trống thêm.\n\nẢnh gốc đã nhập không bị đụng tới.').format(p0=_size(size))
        if users:
            text += '\n\n' + tr('Dự án khác đang dùng ảnh trong dự án này và có thể không chạy lại được: {p0}').format(p0=', '.join(users))
        m.setInformativeText(text + f'\n\n{root}')
        keep = QCheckBox(tr('Giữ lại ảnh đã xuất ({n} tệp)').format(n=len(outs)))
        keep.setChecked(True)
        if outs:
            m.setCheckBox(keep)
        yes = m.addButton(tr('Xoá dự án'), QMessageBox.ButtonRole.DestructiveRole)
        no = m.addButton(tr('Huỷ'), QMessageBox.ButtonRole.RejectRole)
        m.setDefaultButton(no)
        m.setEscapeButton(no)
        m.exec()
        return (bool(outs) and keep.isChecked()) if m.clickedButton() is yes else None

    @staticmethod
    def _uses(other, root):
        """the other project reads files that lie in this one"""
        try:
            text = json.dumps(json.loads(Path(other, 'project.json').read_text(encoding='utf-8'))['pipeline'], ensure_ascii=False)
        except (OSError, ValueError, KeyError):
            return False
        return (root.as_posix() + '/').lower() in text.replace('\\\\', '/').lower()

    def delete_project(self, root=None):
        """To the recycle bin, and only what the app made: a project may lie in the folder of the raw frames."""
        root = Path(root).resolve() if root else self.proj.root if self.proj else None
        if root is None or not (root / 'project.json').exists():
            return
        mine = bool(self.proj) and self.proj.root == root
        busy = tr('Dự án này đang chạy. Dừng hoặc chờ xong rồi mới xoá được.')
        if (mine and (self.proc or getattr(self, '_stack_busy', False))) or running(root):
            return self.say(busy)
        try:
            name = Project(root).data.get('name') or root.name
        except (OSError, ValueError):
            name = root.name
        keep = self._ask_delete(root, name)
        if keep is None:
            return
        if (mine and (self.proc or getattr(self, '_stack_busy', False))) or running(root):      # started while the question was open
            return self.say(busy)
        if mine:
            self._close_project()                  # lets go of its files
        for p in to_remove(root, keep):
            if not QFile.moveToTrash(str(p))[0]:
                self._fill_recent()
                return self.say(tr('Không chuyển được vào Thùng rác: {p0}. Có thể chương trình khác đang mở tệp, hoặc ổ này không có '
                                   'Thùng rác. Phần còn lại vẫn giữ nguyên.').format(p0=p), error=True)
        self._fill_recent()
        self.say(tr('Đã chuyển dự án "{name}" vào Thùng rác.').format(name=name)
                 + (tr(' Ảnh đã xuất còn ở {p0}').format(p0=root / 'output') if keep else ''))

    def _close_project(self):
        """back to the window as it was before a project was opened; unsaved slider moves go with it"""
        self._stop_preview()
        self.proj = None
        self.ui_vals = {}
        self._reset_edits()
        self._last_final = self._before = None
        self.log.clear()
        self.log_last.setText('')
        self.p_info.setText('')
        self.p_info.setToolTip('')
        self.setWindowTitle(APP_NAME)
        self.h_name.setText(tr('Chưa mở dự án'))
        self.h_status.setText('')
        self.b_runall.setEnabled(False)
        self.b_stop.hide()
        self.b_runall.hide()
        self.viewer.brand = (QPixmap(LOGO), APP_NAME, SLOGAN)
        for i in range(len(STEPS)):
            self.rail.set_state(i, 'off', tr('mở hoặc tạo dự án') if i == 0 else '')
        self._show_steps()
        self.rail.select(0)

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
        self.rail.set_state(1, 'done' if stages[0] in ('stack_dwarf', 'stack_camera', 'pano', 'pano_align', 'star_trails', 'load') else 'todo', tr('đã nhập'))
        self.rail.set_state(2, *agg({'stack_dwarf', 'combine', 'load', 'pano', 'pano_align', 'pano_view', 'mw_split', 'star_trails'}))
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
        self.rail.set_state(6, *agg({'export'}))
        self._show_steps()
        self._show_next()

    # ---------- import
    def _pick_import(self):
        cur = Path(self.i_path.text().strip().strip('"') or Path.home())
        start = str(cur.parent if cur.is_file() else cur)
        if self._opening():
            from .. import camera
            pat = lambda exts: ' '.join('*' + e for e in exts)  # noqa: E731
            files, _ = QFileDialog.getOpenFileNames(
                self, tr('Chọn một ảnh, hoặc nhiều FITS để ghép'), start,
                tr('Ảnh FITS, TIFF, RAW ({p0});;FITS ({p1});;TIFF ({p2});;'
                'RAW máy ảnh ({p3})').format(p0=pat(scan.OPEN_EXT), p1=pat(scan.FITS_EXT), p2=pat(scan.TIFF_EXT), p3=pat(camera.RAW_EXT)))
            fits_ = [f for f in files if Path(f).suffix.lower() in scan.FITS_EXT]
            if len(fits_) > 1:                         # several stacks: combined by plate solve
                self._open_many(fits_)
                return
            d = (fits_ or files or [''])[0]
        else:
            d = QFileDialog.getExistingDirectory(self, tr('Chọn thư mục ảnh'), start)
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
        files, _ = QFileDialog.getOpenFileNames(self, tr('Chọn ảnh đã stack để ghép'), start,
                                                tr('Ảnh FITS (*.fit *.fits *.fts *.FIT *.FITS *.FTS)'))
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
            self.s_status.setText(tr('Không đọc được: ') + '; '.join(bad))
        if len(self.s_infos) < 2:                          # one readable image: open it on its own
            keep = self.s_infos[0]['file'] if self.s_infos else self.i_path.text()
            self.s_infos = []
            self.i_path.setText(keep)
            self._import_note = (tr('Không đọc được: ') + '; '.join(bad) + '. ') if bad else ''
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
                self.i_dest.setText(str(Path.home() / 'Pictures' / 'AstroStudio' / ((tgt or tr('Ghep')) + tr('_ghep'))))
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
            sub = f"{info['width']}×{info['height']}" + (tr(" · {p0} khung").format(p0=info['frames']) if info['frames'] else '')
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
            self.s_ref.addItem(tr('Tự chọn: phủ rộng nhất ({auto})').format(auto=auto))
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
            parts = [tr('{n} ảnh').format(n=n), tr('{p0} máy ({p1})').format(p0=len(cams), p1=", ".join(cams)) if cams else '']
            if todo:
                parts.append(tr('{todo} ảnh chưa định vị sao: app tự định vị, vài giây mỗi ảnh').format(todo=todo))
            seen = ''
            if n > 1:
                from ..mosaic import layout_of_stacks
                lay = layout_of_stacks([i['file'] for i in self.s_infos])
                if todo:
                    seen = tr(' Định vị xong app mới biết các ảnh có phải mosaic không.')
                elif lay['mosaic']:
                    seen = tr(" Thấy {p0} ô trời cạnh nhau: app sẽ ghép mosaic.").format(p0=lay['fields'])
                elif len(set(lay['field'])) == 1:
                    seen = tr(' Các ảnh chụp cùng một vùng trời.')
                if lay['apart']:
                    seen += tr(" {p0} ảnh chụp vùng trời khác, không chạm các ảnh còn lại nên không ghép vào được.").format(p0=len(lay['apart']))
            self.s_status.setText(' · '.join(p for p in parts if p) + '.' + seen)
        self.b_stk_remove.setEnabled(n > 0)
        if self._many():
            self.b_create.setEnabled(True)

    def _stack_selected(self):
        rows = sorted({i.row() for i in self.s_table.selectedIndexes()})
        if not rows or rows[0] >= len(self.s_infos):
            self._show(None, self._import_hint())
            return
        f = self.s_infos[rows[0]]['file']
        self._show(None, tr('Đang mở {p0}…').format(p0=Path(f).name))
        w = Worker(_fits_thumb, f)
        w.done.connect(lambda rgb, f=f: self._show(to_qimage(rgb), tr('{p0} (kéo sáng tự động, chưa xử lý)').format(p0=Path(f).name), rgb=rgb))
        w.failed.connect(lambda m, f=f: self._show(None, tr('{p0}: không mở được ({m})').format(p0=Path(f).name, m=m)))
        self._keep(w)

    @staticmethod
    def _no_flats(infos):
        """camera stacks made without flats: their dark corners would show as a grid in a mosaic"""
        try:
            return all(scan.needs_flatten(scan.fits_info(i['file'])) for i in infos)
        except Exception:  # noqa: BLE001 - only a refinement
            return False

    def _create_stacks_project(self):
        from .. import camera
        from ..stages_wcs import default_ref
        infos, dest = self.s_infos, self.i_dest.text().strip()
        if not infos:
            self.s_status.setText(tr('Chọn ít nhất hai ảnh để ghép.'))
            return
        if not dest:
            self.s_status.setText(tr('Chọn nơi lưu dự án.'))
            return
        if Path(dest, 'project.json').exists():
            self.s_status.setText(tr('Thư mục này đã có dự án. Mở dự án đó, hoặc chọn thư mục khác.'))
            return
        target = self.i_target.text().strip()
        ri = self.s_ref.currentIndex() - 1
        ri = ri if 0 <= ri < len(infos) else default_ref(infos)
        cam = infos[ri]['camera']
        name = Path(dest).name
        pl = presets.template('stacks', stacks=[i['file'].replace('\\', '/') for i in infos],
                              meta={**({'target': target} if target else {}), **({'camera': cam} if cam else {})},
                              sensor=camera.spcc_sensor(cam) if cam else None,
                              align='wcs', frame=['auto', 'ref', 'mosaic'][max(0, self.s_frame.checkedId())], ref=ri,
                              level_sky=self._no_flats(infos) or None)
        self._galaxy_ha(pl)
        pl[-1]['params']['name'] = name
        try:
            Project.create(dest, name, pl)
        except Exception as e:  # noqa: BLE001
            self.s_status.setText(tr('Không tạo được dự án: {e}').format(e=engine_text(str(e))))
            return
        self.open_project(dest)
        self.rail.select(3)

    def _scan(self):
        path = self.i_path.text().strip().strip('"')
        if not path or not Path(path).exists():
            self.i_status.setText(tr('Không thấy file hay thư mục này. Kiểm tra lại đường dẫn.'))
            return
        opening = self._opening()
        if self.s_infos:                                   # 'Mở' opens this one image again, on its own
            self.s_infos = []
            self._refresh_stacks()
            self._stacks_ui()
        self.i_status.setText(tr('Đang đọc ảnh…') if opening else tr('Đang quét…'))
        self.b_scan.setEnabled(False)
        w = Worker(self._open_job if opening else scan.scan, path)
        w.done.connect(self._scan_done)
        w.failed.connect(lambda m: (self.i_status.setText(m.split(': ', 1)[1] if m.startswith('ValueError: ')
                                                          else tr('Không đọc được: {m}').format(m=m)), self.b_scan.setEnabled(True)))
        self._keep(w)

    def _role_box(self, role):
        from .. import camera
        cb = QComboBox()
        for k in camera.ROLES:
            cb.addItem(engine_text(camera.ROLE_VI[k]), k)
        cb.setCurrentIndex(camera.ROLES.index(role))
        cb.currentIndexChanged.connect(lambda *_: self._update_estimate())
        cb.setAccessibleName(tr('Loại khung'))
        self._wheel.protect(cb)
        return cb

    def _scan_done(self, r):
        self.b_scan.setEnabled(True)
        if (r['kind'] == 'linear') != self._opening():
            return                       # the mode was switched while this ran
        if r['kind'] == 'none' and r.get('stacks'):
            # nothing to stack, but an already-stacked image is here: open that instead
            f = r['stacks'][0]
            self._import_note = tr('Thư mục không có ảnh thô để stack nên app chuyển sang Mở ảnh. ')
            self.i_path.setText(f['file'])
            self._set_import_mode(0)
            return
        self.scan_result = r
        t = self.i_table
        t.setVisible(r['kind'] in ('camera', 'seestar', 'dwarf'))
        t.blockSignals(True)
        t.clear()
        t.setRowCount(0)
        kind = r['kind']
        self.i_failed.setVisible(kind == 'dwarf')
        if kind in ('camera', 'seestar'):
            t.setColumnCount(3)
            t.setHorizontalHeaderLabels([tr('Loại'), tr('Nhóm'), 'Frame'])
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
            self.i_status.setText(f"{', '.join(cams) or tr('Máy ảnh')}: {', '.join(parts)}."
                                  + ('' if 'dark' in roles else tr(' Không có dark: app tự xoá điểm nóng.'))
                                  + ('' if 'flat' in roles else tr(' Không có flat: tối góc được xử lý ở bước San nền, vết bụi vẫn còn.'))
                                  + (tr(" Bỏ qua {p0} ảnh đã stack ({p1}"
                                     "{p2}); muốn xử lý ảnh đó thì chọn Mở ảnh.").format(p0=len(r['stacks']), p1=', '.join(s['name'] for s in r['stacks'][:2]), p2=', …' if len(r['stacks']) > 2 else '')
                                     if r.get('stacks') else ''))
            r['status'] = self.i_status.text()
            r['status_pano'] = f"{', '.join(cams) or tr('Máy ảnh')}: {', '.join(parts)}."
            from .. import camera
            pix = camera.pixel_size(cams[0]) if cams else None
            self.i_pix.setValue(pix or (2.9 if kind == 'seestar' else 0))
            r['pixel_known'] = bool(pix)
            self.i_focal.setValue(0)
            self._mw_before = False
            self.i_trails.setChecked(False)
            self.i_pano.setChecked(bool(r.get('pano')))
            self._pano_toggled(self.i_pano.isChecked())
        elif kind == 'dwarf':
            t.setColumnCount(6)
            t.setHorizontalHeaderLabels([tr('Dùng'), tr('Phiên'), tr('Bộ lọc'), tr('Phơi / gain'), 'Frame', 'Dark · flat'])
            cal = tr('Có thư mục hiệu chuẩn CALI_FRAME.') if r['calib'] else tr('Không thấy CALI_FRAME nên stack không có dark và flat.')
            self.i_status.setText(tr("Dwarf 3: {p0} phiên. {cal}").format(p0=len(r['sessions']), cal=cal))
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
            colour = tr('màu') if f['channels'] == 3 else tr('đơn sắc')
            if f['type'] == 'raw':
                exp = f"{f['exp']:g}s" if f['exp'] >= 1 or not f['exp'] else f"1/{round(1 / f['exp'])}s"
                facts = [f['camera'], exp, f"ISO {f['iso']}" if f['iso'] else '', tr('một khung RAW, chưa stack')]
            elif f['type'] == 'tiff':
                facts = [size, f"TIFF {f['bits']}-bit", colour]
            else:
                facts = [size, colour, tr("{p0} khung").format(p0=f['frames']) if f['frames'] > 1 else '', f['camera'], f['program']]
            msg = f"{self._import_note}{f['name']}: {' · '.join(x for x in facts if x)}."
            r['status_mw'] = msg
            self._import_note = ''
            if f['type'] == 'raw':
                msg += (tr(' Chỉ có một khung nên nhiều nhiễu hơn ảnh stack. Không có flat nên tối góc được xử lý ở '
                        'bước San nền.'))
            elif f['type'] == 'tiff':
                msg += (tr(' Ảnh 8-bit thường là ảnh đã chỉnh xong: app còn kéo sáng thêm nên dễ cháy. Nên dùng TIFF '
                        '16 hoặc 32-bit chưa kéo sáng.') if f['stretched'] else
                        tr(' App coi file TIFF là ảnh tuyến tính (chưa kéo sáng).'))
            elif f['cfa']:
                msg += tr(' File còn ở dạng CFA (chưa debayer) nên ảnh sẽ ra đen trắng; nên stack lại từ ảnh thô.')
            elif f['type'] == 'fits' and not f['stacked']:
                msg += tr(' File không ghi số khung. Nếu đây chỉ là một khung thì nên dùng Stack.')
            elif scan.needs_flatten(f):
                msg += tr(' Ảnh stack từ máy ảnh: app tự bật San nền. Nếu lúc stack đã dùng flat thì tắt ở menu Xem → Màu & nền.')
            pix = f['pixelsize'] or (camera.pixel_size(f['camera']) if f['camera'] else None)
            if not (pix and f['focal']):
                msg += (tr(' File không ghi tiêu cự hoặc kích thước pixel: app tự tìm theo hình sao. Biết thì điền bên dưới '
                        'để bước định vị sao nhanh hơn.'))
            r['status'] = msg
            self.i_status.setText(msg)
            self.i_pix.setValue(pix or 0)
            self.i_focal.setValue(f['focal'] or 0)
        else:
            t.setColumnCount(1)
            t.setHorizontalHeaderLabels(['—'])
            self.i_status.setText(tr('Không thấy ảnh RAW, FITS, Dwarf hay Seestar trong thư mục này.'))
        t.resizeColumnsToContents()
        t.horizontalHeader().setSectionResizeMode(1 if t.columnCount() > 1 else 0, QHeaderView.ResizeMode.Stretch)
        t.blockSignals(False)
        self._show_import_preview(r)
        tgt = r.get('target') or ''
        self.i_target.setText(tgt)
        self._target_changed(tgt)
        src = Path(r['file']['file']) if kind == 'linear' else Path(self.i_path.text())
        name = re.sub(r'[^\w\-]', '', (tgt or (src.stem if kind == 'linear' else src.name)).replace(' ', '')) or tr('Du_an')
        self.i_dest.setText(str(Path.home() / 'Pictures' / 'AstroStudio' / name))
        self.b_create.setEnabled(kind != 'none')
        self._stacks_ui()
        if kind == 'linear' and not tgt and 0 < (r['file']['focal'] or 0) <= scan.PANO_FOCAL and r['file']['channels'] == 3:
            self.i_preset.setCurrentIndex(1)      # a wide lens and no object: most likely a landscape
        lights = [g for g in r.get('groups') or [] if g.get('role') == 'light']
        if kind == 'camera' and not tgt and not self._pano_import() and lights and \
                all(0 < (g.get('focal') or 0) <= scan.PANO_FOCAL for g in lights):
            self.i_preset.setCurrentIndex(1)
        self._look_for_mosaic(r)
        self._stacks_ui()
        self._update_estimate()

    def _import_hint(self):
        return (tr('Kéo một file ảnh (FITS, TIFF, RAW), hoặc nhiều FITS để ghép, vào cửa sổ, hoặc bấm "Chọn…"') if self._opening()
                else tr('Kéo thư mục ảnh vào cửa sổ, hoặc bấm "Chọn…"'))

    def _show_import_preview(self, r):
        """Centre view of the Import screen; kept so coming back to this step shows it again."""
        from .. import camera
        self._import_view = None
        if r and r.get('kind') == 'linear':
            f, pv = r['file'], r.get('preview')
            how = {'raw': tr('ảnh xem trước nhúng của máy'), 'tiff': tr('ảnh gốc') if f['stretched'] else None}.get(f['type'])
            self._import_view = (to_qimage(pv), tr("{p0} ({p1}, chưa xử lý)").format(p0=f['name'], p1=how or tr('xem nhanh, kéo sáng tự động')), pv) \
                if pv is not None else (None, tr("{p0}: không có ảnh xem trước").format(p0=f['name']), None)
        first = next((g['files'][0] for g in (r or {}).get('groups', []) if g['role'] == 'light'), None)
        if first and r.get('kind') != 'dwarf':
            jpg = camera.embedded_jpeg(first)
            img = QImage.fromData(jpg) if jpg else None
            turn = {3: 180, 6: 90, 8: 270}.get(camera.read_exif(first).get('orientation'))      # as the camera was held
            if turn and img is not None and not img.isNull():
                img = img.transformed(QTransform().rotate(turn))
            self._import_view = (img, tr('Ảnh light đầu tiên: {p0} (ảnh xem trước của máy, chưa xử lý)').format(p0=Path(first).name), None) \
                if img is not None and not img.isNull() else (None, tr('{p0}: không có ảnh xem trước nhúng').format(p0=Path(first).name), None)
        if self._import_view:
            self._show(self._import_view[0], self._import_view[1], rgb=self._import_view[2])
        else:
            self._show(None, self._import_hint())

    def _target_changed(self, text):
        from .. import camera
        hit = camera.lookup(text.strip()) if text.strip() else None
        self._galaxy = False
        if hit:
            self.i_target_hint.setText(f'✓ {hit[2]} · RA {hit[0]:.2f}°, Dec {hit[1]:+.2f}°')
            self._galaxy = bool(re.match(r'^(M(31|33|51|63|64|65|66|74|77|81|82|83|101|104|106|108|109|110)|NGC\s?(891|253|4565|7331|2403))$',
                                         hit[2].replace(' ', ''), re.I))
            self.i_preset.setCurrentIndex(0)
        elif text.strip():
            self.i_target_hint.setText(tr('Không có trong danh mục Messier/NGC/IC. Vẫn chạy được: app tự dò vị trí theo các sao '
                                       'trong ảnh.'))
        else:
            self.i_target_hint.setText(tr('Có thể để trống: app tự dò vị trí theo các sao trong ảnh.'))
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
                self.i_est.setText(tr('Chưa chọn phiên nào.'))
                return
            e = scan.estimate(ch)
            warn = tr(' Các phiên khác bộ lọc sẽ được stack riêng rồi ghép.') if len({s['filter'] for s in ch}) > 1 else ''
        elif kind in ('camera', 'seestar'):
            gs = self._groups_with_roles()
            lights = [f for gr in gs if gr['role'] == 'light' for f in gr['files']]
            if self._trails_import() and lights:
                self._find_runs(lights)
                e = scan.estimate_trails(self._run_files(lights))
            else:
                e = scan.estimate_pano(lights) if self._pano_import() and lights else scan.estimate_camera(gs)
            if not e:
                self.i_est.setText(tr('Chưa có nhóm nào là Light.'))
                return
            warn = ''
        else:
            self.i_est.setText('')
            return
        self.i_est.setText(tr("{p0} ảnh light · dữ liệu vào {p1:.1f} GB · cần trống tạm ~"
                           "{p2} GB · ước tính {p3}.{warn}").format(p0=e['frames'], p1=e['input_gb'], p2=max(1, round(e['peak_gb'])), p3=_dur(e['minutes'] * 60), warn=warn))

    def _create_project(self):
        if self._many():
            return self._create_stacks_project()
        r = self.scan_result
        dest = self.i_dest.text().strip()
        if not r or not dest:
            return
        if Path(dest, 'project.json').exists():
            self.i_status.setText(tr('Thư mục này đã có dự án. Mở dự án đó, hoặc chọn thư mục khác.'))
            return
        mw = self._mw_import()
        target = self.i_target.text().strip()
        pix = self.i_pix.value() or None
        name = Path(dest).name
        if mw and r['kind'] == 'linear':
            f = r['file']
            if f['channels'] != 3 and f['type'] != 'raw':
                self.i_status.setText(tr('Ảnh đơn sắc không dùng được loại "{MW_NAME}". Chọn loại ảnh khác.').format(MW_NAME=MW_NAME))
                return
            meta = {k: v for k, v in (('pixelsize', pix), ('focal', self.i_focal.value() or None), ('camera', f['camera'])) if v}
            pl = presets.template('milkyway', linear=f['file'].replace('\\', '/'), meta=meta)
        elif r['kind'] == 'linear':
            from .. import camera
            f = r['file']
            meta = {k: v for k, v in (('target', target), ('pixelsize', pix), ('focal', self.i_focal.value() or None),
                                      ('camera', f['camera'])) if v}
            pl = presets.template('linear', linear=f['file'].replace('\\', '/'), meta=meta,
                                  sensor=camera.spcc_sensor(f['camera']) if f['camera'] else None)
            if scan.needs_flatten(f):
                presets.set_flatten(pl, True)   # same rule as the Stack path: a camera picture without flats
        elif r['kind'] == 'dwarf':
            ch = self._chosen()
            if not ch:
                self.i_status.setText(tr('Chọn ít nhất một phiên.'))
                return
            pl = presets.template('dwarf', sessions=[s['folder'].replace('\\', '/') for s in ch],
                                  calib_dir=(r['calib'] or '').replace('\\', '/'))
            pl[0]['params']['include_failed'] = self.i_failed.isChecked()
            pl[0]['params']['ref_filter'] = 'Astro' if any('astro' in s['filter'].lower() for s in ch) else ch[0]['filter']
            if not r['calib']:
                pl[0]['params'].pop('calib_dir')
        else:
            by = {}
            for gr in self._groups_with_roles():
                by.setdefault(gr['role'], []).extend(f.replace('\\', '/') for f in gr['files'])
            if not by.get('light'):
                self.i_status.setText(tr('Cần ít nhất một nhóm là Light.'))
                return
            if self._pano_import():
                if not self.i_focal.isHidden() and not self.i_focal.value():
                    self.i_status.setText(tr('Ảnh không ghi tiêu cự. Điền tiêu cự ống kính ở ô bên dưới để app định vị sao.'))
                    return
                pl = presets.template('pano', lights=by['light'], pixelsize=None if r.get('pixel_known') else pix,
                                      focal=self.i_focal.value() if not self.i_focal.isHidden() else None)
            elif self._trails_import():
                by['light'] = self._run_files(by['light'])
                if len(by['light']) < 5:
                    self.i_status.setText(tr('Vệt sao cần ít nhất 5 ảnh chụp liên tục.'))
                    return
                pl = presets.template('trails', lights=by['light'], darks=by.get('dark'), flats=by.get('flat'),
                                      clean=self.i_clean.isChecked())
            else:
                pl = presets.template('camera', lights=by['light'], darks=by.get('dark'), flats=by.get('flat'),
                                      bias=by.get('bias'), darkflats=by.get('darkflat'), target=None if mw else target,
                                      pixelsize=pix, preset='milkyway' if mw else presets.DEFAULT,
                                      flatten=False if r['kind'] == 'seestar' else None, mosaic=self._mosaic_import(),
                                      skip=[] if self.i_bad.isHidden() else self.i_bad.ticked())
            if r['kind'] == 'seestar':
                pl[0]['params'].update({'camera': 'Seestar', 'focal': 250 if pix and pix < 2.5 else 150})
        self._galaxy_ha(pl)
        pl[-1]['params']['name'] = name
        try:
            Project.create(dest, name, pl)
        except Exception as e:  # noqa: BLE001
            self.i_status.setText(tr('Không tạo được dự án: {e}').format(e=engine_text(str(e))))
            return
        self.open_project(dest)
        self.rail.select(3)

    # ---------- qc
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
        i = stackfile.source_index(self.proj.data['pipeline'])
        self.r_stack.setVisible(i is not None)
        if i is None:
            return
        pano = self.proj.data['pipeline'][i]['stage'].startswith('pano')
        what = 'pano' if pano else tr('ảnh đã stack')
        files, fresh = stackfile.current(self.proj)
        ready = self.proj.status()[i][1] == 'done'
        busy = getattr(self, '_stack_busy', False)
        opt, folder = stackfile.options(self.proj.root), stackfile.folder_of(self.proj.root)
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
        self.b_stack.setVisible(ready and bool(opt['kinds']) and not stackfile.complete(self.proj))
        self.b_stack.setEnabled(self.proc is None and not busy)        # a run writes project.json itself
        self.b_stack_dir.setVisible(bool(files))

    def _set_stack_options(self, folder=None):
        """tick boxes and folder; kept for this project and as the start of the next new one"""
        if not self.proj:
            return
        kinds = [k for k, cb in self.r_stack_kinds.items() if cb.isChecked()]
        folder = stackfile.options(self.proj.root)['dir'] if folder is None else folder
        stackfile.set_options(self.proj.root, kinds, folder)
        QSettings('AstroStudio', 'AstroStudio').setValue('stack_export', json.dumps([kinds, folder]))
        self._fill_stack()

    def _pick_stack_dir(self):
        if self.proj:
            d = QFileDialog.getExistingDirectory(self, tr('Nơi lưu ảnh đã ghép'), str(stackfile.folder_of(self.proj.root)))
            if d:
                self._set_stack_options(str(Path(d)))

    def _export_stack(self):
        if not self.proj or self.proc or getattr(self, '_stack_busy', False):
            return
        proj, root = Project(self.proj.root), self.proj.root
        self._stack_busy = True

        def end(files=None, error=''):
            self._stack_busy = False
            if files:
                p = Project(root)                    # other settings may have been saved meanwhile
                p.data['stack_files'] = proj.data['stack_files']
                p.save()
            if self.proj and self.proj.root == root:
                if files:
                    self.proj.data['stack_files'] = proj.data['stack_files']
                self._fill_stack(tr('Không xuất được: {error}').format(error=error) if error else '')
                self.h_status.setText('' if error else tr('Đã xuất vào {p0}').format(p0=stackfile.folder_of(root)))
        w = Worker(stackfile.export, proj)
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
        from .. import camera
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
        self._commit_finish()
        args = ['-s', '-u', '-m', 'astrostudio', 'run', str(self.proj.root)]
        if start is not None:
            if force_from:
                # invalidate this stage so it re-runs; later stages follow from the key chain
                self.proj.data['state'].pop(start, None)
                self.proj.save()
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
            # kill the whole tree: the engine starts Siril / Python helpers
            subprocess.run(['taskkill', '/F', '/T', '/PID', str(pid)], capture_output=True,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            self.h_status.setText(tr('Đã dừng. Bước đang chạy dở sẽ chạy lại từ đầu lần sau.'))

    def _on_output(self):
        data = bytes(self.proc.readAllStandardOutput()).decode('utf-8', errors='replace')
        for line in data.splitlines():
            if not line.strip():
                continue
            line = engine_text(line)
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
        """Steps that report no % (Siril registration): estimate from the last run's duration."""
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

    # ---------- colour & background
    def _fill_color(self):
        names = [s['stage'] for s in self.proj.data['pipeline']]
        self.stack.widget(4).setEnabled('bge' in names)
        self.stack.widget(4).widget().setVisible(not self._land())       # nothing here applies to a landscape
        if self._has('mw_split'):
            self.c_info.setText('')
            return self._show(load_qimage(self._stage_dir('mw_split') / 'preview.jpg'),
                              tr('Ảnh này đã cân màu theo sao lúc tách trời và đất; màu chỉnh ở trang Hoàn thiện.'))
        if self._has('star_trails'):
            self.c_info.setText('')
            return self._show(None, tr('Dự án vệt sao đã cân màu theo sao lúc ghép; màu chỉnh ở trang Hoàn thiện.'))
        if self._is_pano():
            self.c_info.setText('')
            return self._show(None, tr('Dự án pano cân màu theo sao lúc ghép; quầng sáng chỉnh ở trang Hoàn thiện.'))
        self.c_flat.setChecked('flatten_bg' in names)
        self.c_flat.setEnabled('starnet' in names and 'finish' in names)
        self.c_true.setEnabled('spcc' in names)
        self.b_true.setEnabled('spcc' in names)
        self.c_true.setChecked('spcc' in names and bool(self.proj.data['pipeline'][names.index('spcc')].get('params', {}).get('colour')))
        d = self._stage_dir('bge')
        img = load_qimage(d / 'removed_model.png') if d else None
        self._show(img, tr('Phần nền đã gỡ: màu càng vàng là nền càng sáng (đã phóng đại)') if img else tr('Chưa chạy bước gỡ nền'),
                   hist=False)                  # false colours: their histogram says nothing about the picture
        try:
            p = self.proj.data['pipeline'][self.proj.index_of('bge')].get('params', {})
            m = p.get('method', 'subsky')
            gi = self.c_method.findData('graxpert')
            if m == 'graxpert' and gi < 0:          # older projects only: new ones are offered our own method
                self.c_method.addItem(tr('AI (GraXpert, dự án cũ)'), 'graxpert')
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
        self.c_method_help.setText({
            'astro': tr('Tự tìm vùng tinh vân, thiên hà rồi gỡ ánh sáng đô thị và tối góc quanh nó, kể cả nền cong. '
                     'Chạy vài giây, không cần công cụ ngoài. Tinh vân phủ gần kín khung: tăng độ mượt.'),
            'subsky': tr('Một mặt phẳng hoặc đa thức bậc thấp: an toàn khi vật thể phủ gần kín khung, '
                      'nhưng không gỡ được tối góc hay nền cong.'),
            'graxpert': tr('Dự án này đang dùng GraXpert. Chọn cách khác thì không cần GraXpert nữa.'),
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

    # ---------- finish
    def _enter_finish(self):
        if not self.proj:
            return
        stage = self._land()
        self.f_pages.setCurrentWidget(self.land[stage].page if stage else self.f_pages.widget(0))
        if stage:
            return self._enter_finish_land(stage)
        try:
            fi = self.proj.index_of('finish')
        except KeyError:
            self._show(None, tr('Dự án này không có bước hoàn thiện'))
            return
        self._load_saved_finish()
        rec = self.proj.data['state'].get(self.proj.stage_id(fi - 1), {})
        if self._finish_ready(rec, ('linear', 'starless')):
            self._start_preview((rec['art']['linear'], rec['art']['starless']), 'finish')

    # ---------- finish: what was edited, and for which project
    def _reset_edits(self, root=None):
        """root: the project whose values the sliders now show"""
        self._ui_root, self._dirty = root, False
        self._undo, self._redo = [], []
        if not hasattr(self, '_undo_btns'):
            self._undo_btns, self._redo_btns, self._reset_btns, self._apply_btns = [], [], [], []
        self._show_undo()

    def _mine(self):
        """the sliders hold this project's values"""
        return bool(self.proj) and self._ui_root == self.proj.root and bool(self.ui_vals)

    def _load_saved_finish(self):
        if self._mine():
            return                                  # back on the page: the sliders are as they were left
        st = self.proj.data['pipeline'][self.proj.index_of('finish')].get('params', {})
        preset = st.get('preset', 'nebula')
        self._preset = preset = preset if preset in PRESETS else PRESETS[0]
        self._set_defaults(preset)
        p = preset_params(preset)
        p.update({k: v for k, v in st.items() if k != 'preset'})
        self._set_ui(ui_from_params(p))
        self._reset_edits(self.proj.root)

    def _finish_params(self):
        """the slider values as they are stored in the project: only what differs from the preset"""
        if self._land():
            base = LAND[self._land()][1]
            return {**({'style': self.ui_vals['style']} if 'style' in base else {}),
                    **{k: round(x, 4) for k, x in self.ui_vals.items() if k != 'style' and abs(x - base[k]) > 1e-9}}
        preset = self._preset
        base = preset_params(preset)
        return {'preset': preset, **{k: v for k, v in params_from_ui(self.ui_vals).items() if base.get(k) != v}}

    def _commit_finish(self):
        """Store the sliders in the project. While a run has the project open they wait here: it would write over them."""
        if not self._dirty or not self._mine() or self.proc:
            return
        self._dirty = False
        self.proj = Project(self.proj.root)
        step = self.proj.data['pipeline'][self.proj.index_of(self._finish_stage())]
        new = self._finish_params()
        if step.get('params', {}) != new:
            step['params'] = new
            self.proj.save()
            self.update_rail()

    def _gone_text(self):
        """why the sliders or steps are not available, and how long getting them back takes"""
        gone = self.proj.missing()
        secs = sum(float(r[2] or 0) for r in self.proj.status() if r[0] in gone and r[0][3:] != 'export')
        kept = tr(' Ảnh đã xuất vẫn còn.') if self._outputs() else ''
        return (tr('Tệp trung gian của {p0} bước không còn trong thư mục dự án.{kept} Bấm "Chạy tất cả" để tạo lại').format(p0=len(gone), kept=kept)
                + (tr(', lần trước mất khoảng {p0}.').format(p0=_dur(secs)) if secs >= 1 else '.'))

    def _finish_ready(self, rec, need):
        """The files the sliders work on exist; otherwise say why and switch the sliders off."""
        art = rec.get('art') or {}
        done = rec.get('status') == 'done' and all(k in art for k in need)
        ok = done and all(Path(art[k]).exists() for k in need)
        q = self.land.get(self._land())
        (q.body if q else self.f_body).setEnabled(ok)
        self.f_edit_bar.setEnabled(ok)
        for b in self._apply_btns:
            b.setEnabled(ok and self.proc is None)
        for b in self._reset_btns:
            b.setEnabled(ok)
        self._show_next()
        (q.miss if q else self.f_miss).setVisible(not ok)
        if ok:
            return True
        self._stop_preview()
        text = self._gone_text() if done else tr('Chưa có ảnh để chỉnh. Bấm "Chạy tất cả" trước.')
        if self.proc:
            text = tr('App đang chạy các bước trước. Xong là chỉnh được.')
        (q.miss_text if q else self.f_miss_text).setText(text)
        self._finish_note('')
        img = self._latest_preview()
        self._show(img, self._preview_caption('') if img else tr('Chưa có ảnh để chỉnh'))
        return False

    # ---------- undo
    def _snap(self):
        return self._preset, copy.deepcopy(self.ui_vals), self.f_view.checkedId()

    def _before_edit(self, key):
        """called before a value changes; one drag is one step"""
        if not (self._settle.isActive() and key == getattr(self, '_last_key', None)):
            self._undo = (self._undo + [self._snap()])[-60:]
        self._last_key = key
        self._settle.start()
        self._redo = []
        self._dirty = True
        self._show_undo()

    def _show_undo(self):
        for b in self._undo_btns:
            b.setEnabled(bool(self._undo))
        for b in self._redo_btns:
            b.setEnabled(bool(self._redo))

    def _step_back(self, src, dst):
        if self.rail.current != 5 or not src or not self._mine():
            return
        dst.append(self._snap())
        preset, vals, view = src.pop()
        self._settle.stop()
        if self._land():
            self._set_land_ui(vals)
        else:
            self._preset = preset
            self._set_defaults(preset)
            self.f_view.button(view).setChecked(True)
            self._set_ui(vals)
        self._dirty = True
        self._show_undo()
        self._debounce.start()

    def undo(self):
        self._step_back(self._undo, self._redo)

    def redo(self):
        self._step_back(self._redo, self._undo)

    def _defaults(self):
        if self.rail.current != 5 or not self._mine():
            return
        if self._land():
            self._before_edit('defaults')
            self._set_land_ui({k: self.ui_vals[k] for k in ('style',) if k in self.ui_vals})
            self._debounce.start()
        else:
            self._load_defaults()

    def _finish_note(self, text):
        self._busy.stop()
        q = self.land.get(self._land())
        (q.status if q else self.f_status).setText(text)

    def _finish_busy(self):
        """say so only when it takes a while: a line that flickers at every step of a drag is noise"""
        if not self._busy.isActive():
            self._busy.start()

    def _start_preview(self, key, stage):
        if self.preview is None or self.preview.paths != key:
            self._stop_preview()
            self._finish_note(tr('Đang mở ảnh để xem trước…'))
            img = load_qimage(self._stage_dir(stage) / 'preview.jpg')
            self._show(img, tr('Đang mở bản xem trước…') if img else tr('Đang mở ảnh để xem trước…'))
            self.preview = PreviewThread(key, crops=[s.get('params', {}) for s in self.proj.data['pipeline']
                                                      if s['stage'] == 'crop'], stage=stage)
            self.preview.loaded.connect(self._preview_loaded)
            self.preview.ready.connect(self._preview_ready)
            self.preview.failed.connect(lambda m: self._finish_note(tr('Không tạo được ảnh xem trước: {p0}').format(p0=_plain_error(m))))
            self.preview.start()
        else:
            self._request_preview()

    def _preview_loaded(self, before):
        self._before = to_qimage(before)
        self._request_preview()

    def _set_ui(self, ui):
        self.ui_vals = dict(ui)
        self.ui_vals['hsl'] = {k: list(v) for k, v in (ui.get('hsl') or {}).items()}
        self.ui_vals['_rest'] = dict(ui.get('_rest') or {})
        for k, r in self.f_rows.items():
            if k in ui and ui[k] is not None:
                r.set_value(ui[k])
        self.f_bands.set_edited(self.ui_vals['hsl'].keys())
        self._band_changed(self.f_bands.current)
        self.f_flatten.blockSignals(True)
        self.f_flatten.setChecked(ui.get('flatten', True))
        self.f_flatten.blockSignals(False)
        self._show_rows()
        self._depends()

    def _default_ui(self, name):
        p = preset_params(name)
        if name != 'clean' and self.proj and any(s['stage'] == 'flatten_bg' for s in self.proj.data['pipeline']):
            p.update(presets.FLAT_SKY_FINISH)            # as set_flatten() does for a new project
        return ui_from_params(p)

    def _set_defaults(self, name):
        ui = self._default_ui(name)
        for k, r in self.f_rows.items():
            if ui.get(k) is not None:
                r.set_default(ui[k])

    def _load_defaults(self):
        """also the way out of the older looks, which can no longer be chosen"""
        self._before_edit('preset')
        self._preset = presets.DEFAULT
        self._set_defaults(self._preset)
        self._set_ui({**self._default_ui(self._preset), 'ha_local': self.ui_vals.get('ha_local', False)})
        self._finish_busy()
        self._debounce.start()

    def _depends(self):
        """a slider that has nothing to work on yet is greyed out instead of silently doing nothing"""
        u = self.ui_vals
        self.f_rows['ha_cut'].setEnabled(self._view() in ('ha', 'rgb')
                                         or any(u.get(k) for k in ('ha_gain', 'ha_hue', 'rgb_gain', 'rgb_sat')))
        self.f_rows['soft_edge'].setEnabled(bool(u.get('soft')))
        self._mark_layers()

    VIEWS = tuple(x[1] for x in LAYERS)
    VIEW_HINT = (tr('Chỉnh cả ảnh'),
                 tr('Ánh sáng đỏ của khí hydro trong tinh vân.'),
                 tr('Phần còn lại của đối tượng: bụi, tinh vân phản xạ, thân thiên hà.'),
                 tr('Chỉ chỉnh nền trời.'),
                 tr('Chỉ chỉnh các ngôi sao.'))

    def _alone(self):
        return self.f_show.checkedId() == 1

    def _view(self):
        """what the picture shows: the whole picture, or the chosen layer alone when asked for"""
        i = max(0, self.f_view.checkedId())
        return self.VIEWS[i if self._alone() else 0]

    def _set_view(self, idx):
        if self._land() == 'mw_layers':
            self._show_region(self.land['mw_layers'])
        if not self._land():
            self._show_rows()
            self.f_scroll.verticalScrollBar().setValue(0)
            self._depends()
        self._finish_busy()
        self._request_preview()

    def _set_mode(self, idx):
        self._show_rows()

    def _show_rows(self):
        """the rows of the chosen layer; the rarer ones only in 'Đủ', and never one the chosen look does not read"""
        i = max(0, self.f_view.checkedId())
        full, clean = self.f_mode.checkedId() == 1, self.ui_vals.get('look') == 'clean'
        # with the sky held at a fixed brightness a stronger stretch darkens the object: the opposite of what the name says
        pinned = bool((self.ui_vals.get('_rest') or {}).get('sky_target')) and self.f_rows['neb_k'].is_default()
        rare = {s[0] for s in SLIDERS if s[5]}
        groups = LAYERS[i][2]
        for g, keys in GROUPS.items():
            here = g in groups
            shown = [k for k in keys if here and (full or k not in rare) and not (clean and k in cleanlook.UNUSED)
                     and not (k == 'neb_k' and pinned)]
            for k in keys:
                self.f_rows[k].setVisible(k in shown)
            for w in self.f_heads[g]:                    # one group needs no name: the layer button above says it
                w.setVisible(bool(shown) and i == 0)
        self.f_flatten.setVisible(tr('Nền trời') in groups and full)
        self.f_show_box.setVisible(i > 0)
        dimmed = LAYERS[i][1] == 'sky' and self._alone()
        self.f_view_hint.setText(self.VIEW_HINT[i] + (tr(' Đối tượng được làm tối bớt để dễ nhìn nền.') if dimmed else ''))
        self.f_view_hint.setVisible(i > 0)

    def _mark_layers(self):
        """a dot on every layer that has been adjusted: its sliders are out of sight when another one is chosen"""
        for b, (name, _, groups) in zip(self.f_view.buttons(), LAYERS):
            on = any(not self.f_rows[k].is_default() for g in groups if g not in (tr('Màu từng dải'), tr('Tách Ha')) for k in GROUPS[g])
            on = on or (tr('Màu từng dải') in groups and bool(self.ui_vals.get('hsl')))
            b.setText(f'{name} •' if on else name)
            b.setAccessibleName(tr('Lớp {name}').format(name=name) + (tr(', đã chỉnh') if on else ''))

    BAND_HINT = {'red': tr('Khí hydro (Ha)'), 'orange': tr('Bụi, lõi thiên hà'), 'yellow': tr('Sao già, lõi thiên hà'),
                 'green': tr('Thường là nhiễu màu, nên giảm'), 'teal': tr('Khí oxy (OIII), tinh vân hành tinh'),
                 'blue': tr('Tinh vân phản xạ, nhánh xoắn'), 'purple': tr('Nền trời xanh lạnh'),
                 'magenta': tr('Chỗ Ha lẫn OIII')}

    def _band_changed(self, band):
        vals = (self.ui_vals.get('hsl') or {}).get(band, [0.0, 0.0, 0.0])
        for k, x in zip(('hsl_h', 'hsl_s', 'hsl_l'), vals):
            self.f_rows[k].set_value(x)
            self.f_rows[k].set_default(0.0)
        self.f_band_name.setText(tr('Đang chọn: {p0}. {p1}').format(p0=self.f_bands.name(band), p1=self.BAND_HINT[band]))

    def _slider_changed(self, key, val):
        if not self._mine():
            return
        self._before_edit((key, self.f_bands.current))
        if key in ('hsl_h', 'hsl_s', 'hsl_l'):
            band = self.f_bands.current
            hsl = self.ui_vals.setdefault('hsl', {})
            cur = hsl.setdefault(band, [0.0, 0.0, 0.0])
            cur[('hsl_h', 'hsl_s', 'hsl_l').index(key)] = val
            if not any(cur):
                hsl.pop(band)
            self.f_bands.set_edited(hsl.keys())
            val = None
        else:
            self.ui_vals[key] = val
        if not self._land():
            self._depends()
        elif self._land() == 'mw_layers':
            self._show_region(self.land['mw_layers'])
        elif self._land() == 'trails_finish':
            self._show_look(self.land['trails_finish'])
        self._finish_busy()
        if not self._debounce.isActive():
            self._debounce.start()

    def _request_preview(self):
        if self.preview and self.preview.prev is not None and self.preview.stage in LAND:
            self.preview.request(dict(self.ui_vals), self._land_view())
        elif self.preview and self.preview.prev is not None:
            self.preview.request(params_from_ui(self.ui_vals), self._view())

    def _preview_ready(self, final, shown, ms):
        self._last_final = final
        if self.rail.current != 5:                       # finished after the user moved on; step 6 asks again when opened
            return
        img = to_qimage(final)
        self.viewer.set_images(img, getattr(self, '_before', None), unit=self._preview_unit(final))
        self.viewer.set_split(self.b_split.isChecked())
        self.hist.set_image(final)
        self._sync_view_bars()
        q = self.land.get(self._land())
        view = q.view if q else self.f_view
        # what was drawn, not what is ticked now
        vi = ([x[1] for x in REGION_VIEWS] if q and q.solo else ('final', 'line') if q else self.VIEWS).index(shown)
        if q and q.solo:
            self._show_region(q)
        what = tr('Xem trước') if vi == 0 else tr('Vùng {p0}').format(p0=REGION_SLIDERS[vi][0]) if q and q.solo else view.button(vi).text() if q else tr('Lớp {p0}').format(p0=LAYERS[vi][0])
        self.v_caption.setText(tr('{what}, bản thu nhỏ').format(what=what))
        self._finish_note(tr('App đang chạy. Chờ xong mới xuất được.') if self.proc else
                          tr('Đây là bản xem trước thu nhỏ. Bấm "Lưu và xuất" để làm trên ảnh gốc.'))

    def _preview_unit(self, a):
        """size of this preview against the full picture, for the % under the picture"""
        prev = self.preview.prev if self.preview else None
        return prev.scale * a.shape[1] / prev._crop(prev.full).shape[1] if prev is not None else None

    def _stop_preview(self):
        t, self.preview = self.preview, None
        self._busy.stop()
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
        self.start_run()                            # stores the sliders first; from any other page the saved ones are used

    def view_actual(self):
        if self.rail.current in (5, 6) and self.proj:
            d = self._stage_dir(self._finish_stage())
            img, when = None, tr('lần xuất gần nhất')
            if self.rail.current == 5 and d and (d / 'finish.tif').exists():
                from ..imageio import read_tif16
                img = to_qimage(read_tif16(d / 'finish.tif'))
                crop = any(s['stage'] == 'crop' for s in self.proj.data['pipeline'])
                when += tr(', chưa cắt viền') if crop else ''
            else:
                img = next((load_qimage(f) for f in self._outputs() if f.endswith('.jpg') and not f.endswith('_preview.jpg')), None)
            if img is not None:
                self.b_split.setChecked(False)
                self.viewer.set_images(img, None, unit=1.0)
                self.v_caption.setText(tr('Ảnh đầy đủ {p0}×{p1} ({when})').format(p0=img.width(), p1=img.height(), when=when)
                                       + (tr(', chưa có các chỉnh sửa mới') if self.rail.current == 5 and self._dirty else ''))
                self._sync_view_bars()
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

    def _keep(self, w):
        self._workers.append(w)
        w.finished.connect(lambda: self._workers.remove(w) if w in self._workers else None)
        w.start()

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
        self._stop_preview()
        self.stars.stop(wait=True)              # what was fetched stays, the next start continues it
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
def _size(n):
    return f'{n / 1e9:.1f} GB' if n >= 1e9 else f'{max(n / 1e6, 1):.0f} MB'


def _short(path):
    """a folder under the user's own one without the long start of its path"""
    try:
        return str(Path(path).relative_to(Path.home()))
    except ValueError:
        return str(path)


def _solve_state(info, has_target):
    if info['solved']:
        return tr('Có sẵn')
    return tr('App sẽ định vị') if info['has_coords'] or has_target else tr('App tự dò')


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
        return tr('{sec:.0f} giây').format(sec=sec)
    if sec < 3600:
        return tr('{p0:.0f} phút').format(p0=sec / 60)
    return tr('{p0} giờ {p1} phút').format(p0=int(sec // 3600), p1=int(sec % 3600 // 60))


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


def _set_main(b, on):
    """the filled button of the view, or a plain one"""
    name = 'primary' if on else ''
    if b.objectName() != name:
        b.setObjectName(name)
        b.style().unpolish(b)
        b.style().polish(b)


def _plain_error(e):
    e = engine_text(str(e or ''))
    if 'Fitsio' in e or 'FITS' in e:
        return tr('không đọc được một tệp ảnh (có thể tải dở). ') + e[:160]
    if 'No such file' in e or 'FileNotFound' in e:
        return tr('thiếu tệp. ') + e[:160]
    if 'SirilError' in e:
        why = [x.split(':', 1)[-1].strip() for x in e.splitlines()[1:] if 'Script execution' not in x]
        return tr('Siril báo: ') + ('; '.join(why)[:200] or tr('không rõ nguyên nhân, xem Nhật ký'))
    return re.sub(r'^\w*(Error|Exception): ', '', e)[:240]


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


def main(argv=None, run=False):
    argv = sys.argv if argv is None else argv
    os.environ.setdefault('QT_ENABLE_HIGHDPI_SCALING', '1')
    app = QApplication(argv)
    app.setApplicationName(APP_NAME)
    app.setWindowIcon(QIcon(ICON))
    if sys.platform == 'win32':         # its own taskbar button and icon instead of Python's
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('SkyRadar.AstroStudio')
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
    code = app.exec()
    if w.restart:
        QProcess.startDetached(sys.executable, ['-s', '-m', 'astrostudio', 'gui', *([str(w.proj.root)] if w.proj else [])], str(PKG_ROOT))
    return code


if __name__ == '__main__':
    raise SystemExit(main())
