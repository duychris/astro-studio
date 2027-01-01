"""Shared constants, helpers, background threads and small widgets for the GUI pages."""
import json
import os
import re
import sys
import threading
from pathlib import Path

from PyQt6.QtCore import QSettings, Qt, QThread, pyqtSignal
from PyQt6.QtGui import QColor, QImage
from PyQt6.QtWidgets import (QButtonGroup, QFrame, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
                             QPushButton, QScrollArea, QVBoxLayout, QWidget)

from .. import SLOGAN as _RAW_SLOGAN
from .i18n import engine_text, tr
from .theme import C

SLOGAN = tr(_RAW_SLOGAN)
TOOL_NAMES = {'gaia_astro_catalog': tr('Danh mục sao Gaia (định vị, PCC)'), 'gaia_photo_catalog': tr('Phổ sao Gaia (SPCC)'),
              'ffmpeg': tr('FFmpeg (xuất video timelapse)')}
LOGO = str(Path(__file__).with_name('logo.png'))
ICON = str(Path(__file__).with_name('icon.ico'))      # drawn by setup/make_icon.py
STEPS = [tr('Dự án'), tr('Nhập ảnh'), tr('Kiểm tra khung'), tr('Chạy'), tr('Màu & nền'), tr('Hoàn thiện'), tr('Xuất ảnh')]
PKG_ROOT = Path(__file__).resolve().parents[2]       # folder that holds the astrostudio package
# typical relative duration of a step on a 24 MP image (first run, before real timings exist)
STAGE_WEIGHT = {'load': 0.2, 'stack_dwarf': 600, 'stack_camera': 300, 'combine': 30, 'bge': 10, 'solve': 20,
                'spcc': 40, 'sharpen': 30, 'denoise': 75, 'starnet': 300, 'finish': 20, 'crop': 5,
                'flatten_bg': 10, 'dustfix': 10, 'devignette': 10, 'export': 10, 'pano': 400, 'pano_finish': 40,
                'mw_split': 10, 'mw_finish': 40, 'mw_layers': 20, 'pano_align': 300, 'pano_view': 120,
                'star_trails': 300, 'trails_finish': 15,
                'timelapse_prep': 240, 'timelapse_finish': 5, 'timelapse_export': 180}
STAGE_NAMES = {'load': tr('Mở ảnh'), 'stack_dwarf': 'Stack Dwarf', 'stack_camera': tr('Stack ảnh máy ảnh'), 'combine': tr('Ghép các stack'), 'bge': tr('Gỡ nền sáng'),
               'solve': tr('Định vị sao'), 'spcc': tr('Cân màu theo sao'), 'sharpen': tr('Làm nét'), 'denoise': tr('Khử nhiễu'),
               'starnet': tr('Tách sao'), 'flatten_bg': tr('San nền'), 'finish': tr('Hoàn thiện'), 'crop': tr('Cắt viền'), 'dustfix': tr('Xoá bụi'),
               'devignette': tr('Khử tối góc'), 'export': tr('Xuất ảnh'), 'pano': tr('Ghép pano'), 'pano_finish': tr('Hoàn thiện'),
               'mw_split': tr('Tách trời và đất'), 'mw_finish': tr('Hoàn thiện'), 'mw_layers': tr('Hoàn thiện'),
               'pano_align': tr('Căn các tấm pano'), 'pano_view': tr('Dựng khung hình'),
               'star_trails': tr('Ghép vệt sao'), 'trails_finish': tr('Hoàn thiện'),
               'timelapse_prep': tr('Chuẩn bị timelapse'), 'timelapse_finish': tr('Hoàn thiện'),
               'timelapse_export': tr('Xuất video')}


def app_attr(name, default):
    """Look up a name on astrostudio.gui.app if loaded, so test monkeypatches on app.<name> apply across split pages."""
    mod = sys.modules.get('astrostudio.gui.app')
    return getattr(mod, name, default) if mod is not None else default


def settings():
    return app_attr('QSettings', QSettings)('AstroStudio', 'AstroStudio')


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


class FoldHead(QPushButton):
    """The name of a group of controls; a click folds the group away and opens it again. A dot: something in the closed group was adjusted."""

    def __init__(self, name):
        super().__init__()
        self.name, self.closed, self.dot, self.still = name, False, False, False
        self.setObjectName('fold')
        self.show_as()

    def show_as(self, closed=None, dot=None, still=None):
        """still: only a name, nothing to fold (the group is alone on its layer)"""
        self.closed = self.closed if closed is None else closed
        self.dot = self.dot if dot is None else dot
        self.still = self.still if still is None else still
        self.setText(self.name if self.still else ('▸  ' if self.closed else '▾  ') + self.name + (' •' if self.closed and self.dot else ''))
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, self.still)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus if self.still else Qt.FocusPolicy.StrongFocus)
        self.setToolTip('' if self.still else tr('Mở nhóm này') if self.closed else tr('Gập nhóm này lại'))
        self.setAccessibleName(tr('Nhóm {gname}').format(gname=self.name) + (tr(', đã gập') if self.closed and not self.still else '') +
                               (tr(', đã chỉnh') if self.closed and self.dot else ''))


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


def library():
    """where new projects go unless another place is chosen"""
    return Path.home() / 'Pictures' / 'AstroStudio'


def _projects_in(folder, depth=3):
    try:
        subs = [e.path for e in os.scandir(folder) if e.is_dir() and not e.name.startswith('.')]
    except OSError:
        return []
    out = []
    for p in subs:
        out += [p] if os.path.exists(os.path.join(p, 'project.json')) else _projects_in(p, depth - 1) if depth > 1 else []
    return out


def recent_projects():
    """every project of the library and those opened from elsewhere, the one changed last first"""
    was = settings().value('recent', []) or []
    seen = {}
    for p in [*([was] if isinstance(was, str) else was), *_projects_in(library())]:
        try:
            seen.setdefault(os.path.normcase(os.path.abspath(p)), (os.stat(os.path.join(p, 'project.json')).st_mtime, str(p)))
        except OSError:
            pass
    return [p for _t, p in sorted(seen.values(), reverse=True)]


def remember_project(root):
    s = settings()
    r = [str(root)] + [p for p in (s.value('recent', []) or []) if p != str(root)]
    s.setValue('recent', r[:60])


# ------------------------------------------------------------------ background helpers
def _file_stamps(paths):
    """(path, mtime_ns, size) for each file so a re-run earlier step invalidates the cached preview."""
    out = []
    for p in paths:
        try:
            st = Path(p).stat()
            out.append((str(p), st.st_mtime_ns, st.st_size))
        except OSError:
            out.append((str(p), None, None))
    return tuple(out)


class Worker(QThread):
    done = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, fn, *a, writes=None):
        super().__init__()
        self.fn, self.a = fn, a
        self.writes = bool(writes) if writes is not None else (
            getattr(fn, '__name__', '') == 'export' and 'stackfile' in getattr(fn, '__module__', ''))
        self._stop = False

    def stop(self):
        self._stop = True
        self.requestInterruption()

    def run(self):
        if self._stop:
            return
        try:
            res = self.fn(*self.a)
            if not self._stop:
                self.done.emit(res)
        except Exception as e:  # noqa: BLE001 - shown to the user
            if not self._stop:
                self.failed.emit(engine_text(f'{type(e).__name__}: {e}'))


class PreviewThread(QThread):
    """Loads FinishPreview once, then renders only the latest requested params. While a slider moves (live) it draws smaller copies,
    one after the other; the fine picture comes when the slider has rested for REST seconds, or at once when it is let go."""
    REST = 0.3
    ready = pyqtSignal(object, object, int)     # picture, which view it is, ms
    loaded = pyqtSignal(object)                  # before image
    failed = pyqtSignal(str)
    tuned = pyqtSignal(object, object, str)      # what was asked, {slider: value} or None, why not

    def __init__(self, paths, crops=(), stage='finish', stamp=None, root=None):
        super().__init__()
        self.root, self.drawn = root, {}         # project folder; values of the last fine picture
        self.paths = tuple(paths)                # what they are depends on the stage: see _enter_finish and LAND
        self.stamp = _file_stamps(self.paths) if stamp is None else stamp
        self.stage = stage
        self.crops = crops                       # crop steps that follow 'finish', so the preview shows the final frame
        self._params = self._job = None         # _job: params, view, live
        self._want, self._tune = False, None    # a picture is owed; a group of sliders to measure
        self._ev = threading.Event()
        self._stop = False
        self._ref = self.prev = None

    def request(self, params, view='final', live=False):
        self._params = dict(params)
        self._job = self._params, view, live
        self._want = True
        self._ev.set()

    def measure(self, token, group, params, defaults, keys, cut):
        """'Tự động' of a group (autotune.py), here because the preview it measures belongs to this thread. Answers with tuned"""
        self._tune = token, (group, dict(params), dict(defaults), tuple(keys), cut)
        self._ev.set()

    def _measure(self, token, job):
        from ..autotune import group
        try:
            self.tuned.emit(token, group(self.prev, self.stage, *job), '')
        except Exception as e:  # noqa: BLE001
            self.tuned.emit(token, None, engine_text(f'{type(e).__name__}: {e}'))

    def stop(self):
        self._stop = True
        self._ev.set()

    def _measure_ref(self):
        """idle: the Ha / RGB reference is measured now, not on first use"""
        try:
            self.prev.ensure_ref()
        except Exception as e:  # noqa: BLE001
            self.prev.ha_ref = {'k': 1.0, 'k_spread': [1.0, 1.0], 'stars': 0, 'b': [0.0, 0.0, 0.0], 'noise': [1e-4] * 3}
            if not self._stop:
                self.failed.emit(engine_text(f'{type(e).__name__}: {e}'))

    def run(self):
        from ..preview import FinishPreview, LayersPreview, MilkyWayPreview, PanoPreview, TimelapsePreview, TrailsPreview
        try:
            kind = {'pano_finish': PanoPreview, 'mw_finish': MilkyWayPreview, 'mw_layers': LayersPreview,
                    'trails_finish': TrailsPreview, 'timelapse_finish': TimelapsePreview}.get(self.stage, FinishPreview)
            prev = kind(*self.paths, crops=self.crops)
            if self.stage in ('finish', 'mw_layers'):
                prev.root = self.root
            self.prev = prev
            before = self.prev.linear_view()
            self.loaded.emit(before)
        except Exception as e:  # noqa: BLE001
            self.failed.emit(engine_text(f'{type(e).__name__}: {e}'))
            return
        while not self._stop:
            if not self._ev.wait(timeout=1.5):
                if self.stage == 'finish' and self.prev.ha_ref is None and not self._ref:
                    self._ref = threading.Thread(target=self._measure_ref, daemon=True)      # beside this one: a slider may move any moment
                    self._ref.start()
                continue
            self._ev.clear()
            if self._stop:
                break
            tune, self._tune = self._tune, None
            if tune:
                self._measure(*tune)
            if not self._want:
                continue
            self._want = False                       # before the values are read: a newer request must not get lost
            p, view, live = self._job
            try:
                if live or self.prev.slow(p, view):
                    final, fine = self.prev.draft(p, view)
                    self.drawn = p if fine else self.drawn
                    self.ready.emit(final, view, self.prev.last_ms)
                    if fine:
                        continue
                    if self._ev.wait(timeout=self.REST if live else 0.2):     # the slider is still moving: the fine one can wait
                        self._want = True
                        continue
                final = self.prev.fine(p, view)
                self.drawn = p
                self.ready.emit(final, view, self.prev.last_ms)
            except Exception as e:  # noqa: BLE001
                self.failed.emit(engine_text(f'{type(e).__name__}: {e}'))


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


def _log_summary(line):
    """Short, readable one-line summary for the collapsed log bar (replaces raw '== finished in 2041.2s' etc.)."""
    s = re.sub(r'^\[\d{2}:\d{2}:\d{2}\]\s*', '', (line or '').strip())
    if not s:
        return ''
    m = re.match(r'^==\s*finished in\s+([0-9.]+)s$', s)
    if m:
        return tr('Hoàn tất trong {p0}').format(p0=_dur(float(m.group(1))))
    m = re.match(r'^done in\s+([0-9.]+)s$', s)
    if m:
        return tr('Xong bước trong {p0}').format(p0=_dur(float(m.group(1))))
    m = re.match(r'^--\s*(\d\d_(\w+)):\s*cached,\s*skip$', s)
    if m:
        return tr('Bỏ qua (đã có): {p0}').format(p0=STAGE_NAMES.get(m.group(2), m.group(2)))
    m = re.match(r'^--\s*(\d\d_(\w+))\b', s)
    if m:
        return tr('Đang chạy: {name}').format(name=STAGE_NAMES.get(m.group(2), m.group(2)))
    m = re.match(r'^!!\s*(\d\d_(\w+))\s+failed:\s*(.*)$', s)
    if m:
        return tr('{p0} bị lỗi: {p1}').format(p0=STAGE_NAMES.get(m.group(2), m.group(2)), p1=_plain_error(m.group(3)))
    m = re.match(r'^==\s*(.+?):\s*stages\s+(\d+)\.\.(\d+)\s+of\s+(\d+)$', s)
    if m:
        n = int(m.group(3)) - int(m.group(2)) + 1
        return tr('Bắt đầu chạy {name} ({n} bước)').format(name=m.group(1), n=n)
    m = re.match(r'^%%\s*(\d+)\s*(.*)$', s)
    if m:
        rest = engine_text(m.group(2).strip())
        return f'{m.group(1)}% · {rest}' if rest else f'{m.group(1)}%'
    return engine_text(s)


def _qcolor(key):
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
    if e.startswith('MemoryError') or 'Insufficient memory' in e or 'Unable to allocate' in e:
        return tr('máy hết bộ nhớ (RAM). Tắt bớt app khác rồi bấm "Chạy tất cả": app làm tiếp từ bước này.')
    if 'Fitsio' in e or 'FITS' in e:
        return tr('không đọc được một tệp ảnh, có thể tải dở. ') + e[:160]
    if 'No such file' in e or 'FileNotFound' in e:
        return tr('thiếu tệp. ') + e[:160]
    return re.sub(r'^\w*(Error|Exception): ', '', e)[:240]
