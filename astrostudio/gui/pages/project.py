"""Project page: recent list (with thumbnails, type and background disk size), opening, closing and deleting a project."""
import json
import os
from pathlib import Path

from PyQt6.QtCore import QFile, QSize, Qt, QThread, pyqtSignal
from PyQt6.QtGui import QColor, QIcon, QImage, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import QCheckBox, QFileDialog, QHBoxLayout, QListWidget, QListWidgetItem, QMenu, QMessageBox, QPushButton

from ... import APP_NAME, cleanup, stackfile
from ...project import OWN, Project, running, to_remove
from ..common import (LOGO, SLOGAN, STEPS, _short, _size, app_attr, label, page, recent_projects, remember_project,
                      settings)
from ..data import DataBox
from ..i18n import engine_text, tr
from ..screen import profile_of, transform, translated
from ..theme import C
from ..update import UpdateBox

THUMB_SIZE = (56, 42)


def _project_kind(data):
    """Short human-readable project type from its pipeline."""
    pl = data.get('pipeline') or []
    if not pl:
        return ''
    stages = {s.get('stage') for s in pl}
    if 'pano_align' in stages or 'pano' in stages:
        return tr('Pano Ngân Hà')
    if 'star_trails' in stages:
        return tr('Vệt sao')
    if 'timelapse_prep' in stages:
        return 'Timelapse'
    if 'mw_split' in stages or 'mw_layers' in stages or 'mw_finish' in stages:
        return tr('Dải Ngân Hà')
    if any(s.get('stage') == 'stack_camera' and s.get('params', {}).get('mosaic') for s in pl):
        return 'Mosaic'
    return 'Deep-sky'


def _fmt_disk_size(n):
    if n >= 1e9:
        return f'{n / 1e9:.1f} GB'
    if n >= 1e6:
        return f'{n / 1e6:.0f} MB'
    return f'{max(n / 1e3, 1):.0f} KB'


def _find_thumb_path(root, data):
    """Best available preview JPG for a project, without loading FITS or RAW."""
    root = Path(root)
    state = data.get('state') or {}
    pl = data.get('pipeline') or []
    for i in range(len(pl) - 1, -1, -1):
        sid = f"{i:02d}_{pl[i].get('stage', '')}"
        rec = state.get(sid) or {}
        if pl[i].get('stage') in ('export', 'timelapse_export'):
            outs = (rec.get('art') or {}).get('outputs') or []
            for p in outs:
                if str(p).lower().endswith(('_preview.jpg', '.jpg')) and Path(p).is_file():
                    return Path(p)
        f = root / 'cache' / sid / 'preview.jpg'
        if f.is_file():
            return f
    out = root / 'output'
    if out.is_dir():
        for pat in ('*_preview.jpg', '*.jpg'):
            for f in sorted(out.glob(pat)):
                if f.is_file():
                    return f
    return None


def _make_thumb_qimage(path):
    """Load and center-crop a preview image to THUMB_SIZE (safe in a worker thread)."""
    if not path:
        return None
    im = QImage(str(path))
    if im.isNull():
        return None
    tw, th = THUMB_SIZE
    scaled = im.scaled(tw, th, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
    x = max(0, (scaled.width() - tw) // 2)
    y = max(0, (scaled.height() - th) // 2)
    return scaled.copy(x, y, tw, th)


def _measure_own_size(root, stop_flag):
    """Total bytes of app-owned files in a project folder (never scans user RAWs outside OWN)."""
    root = Path(root)
    total = 0
    for name in OWN:
        if stop_flag():
            return None
        sub = root / name
        try:
            if sub.is_file():
                total += sub.stat().st_size
            elif sub.is_dir():
                for dirpath, _, filenames in os.walk(sub):
                    if stop_flag():
                        return None
                    for fn in filenames:
                        try:
                            total += os.path.getsize(os.path.join(dirpath, fn))
                        except OSError:
                            pass
        except OSError:
            pass
    return total


class _RecentLoader(QThread):
    """Loads thumbnail and disk size for each recent project in the background so the window never freezes."""
    itemReady = pyqtSignal(int, str, object, object)     # generation, path, QImage|None, int|None

    def __init__(self, gen, entries):
        super().__init__()
        self.gen = gen
        self.entries = list(entries)      # [(path_str, data_dict), ...]
        self._stop = False

    def stop(self):
        self._stop = True

    def run(self):
        for p, data in self.entries:
            if self._stop:
                return
            thumb = _make_thumb_qimage(_find_thumb_path(p, data))
            if self._stop:
                return
            sz = _measure_own_size(p, lambda: self._stop)
            if self._stop:
                return
            self.itemReady.emit(self.gen, p, thumb, sz)


class ProjectPageMixin:
    def _p_project(self):
        sc, v = page(tr('Dự án'), tr('Mở dự án đã có, hoặc tạo dự án mới từ ảnh thô hay ảnh đã stack.'))
        self._recent_gen = 0
        self._recent_loader = None
        self._thumb_placeholder = None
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
        v.addWidget(UpdateBox(self.updates, self.install_update))      # hidden unless there is a newer version
        v.addWidget(DataBox(self.stars))            # first thing seen on a new computer; gone once the catalogue is here
        v.addWidget(label(tr('Gần đây'), 'headline'))
        self.recent = QListWidget()
        self.recent.setMinimumHeight(230)
        self.recent.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.recent.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.recent.setIconSize(QSize(*THUMB_SIZE))
        self.recent.itemClicked.connect(lambda it: self.open_project(it.data(Qt.ItemDataRole.UserRole)))
        v.addWidget(self.recent)
        self.p_info = label('', 'secondary', wrap=True)
        v.addWidget(self.p_info)
        self.recent.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.recent.customContextMenuRequested.connect(self._recent_menu)
        self.b_clean = QPushButton(tr('Dọn tệp trung gian…'))
        self.b_clean.setToolTip(tr('Xoá ảnh của các bước giữa chừng để ổ đĩa trống thêm. Vẫn chỉnh và xuất ảnh được như thường.'))
        self.b_clean.clicked.connect(self.clean_project)
        self.b_clean.hide()
        self.b_delete = QPushButton(tr('Xoá dự án…'))
        self.b_delete.setToolTip(tr('Chuyển dự án đang mở vào Thùng rác. Ảnh gốc không bị đụng tới.'))
        self.b_delete.clicked.connect(lambda: self.delete_project())
        self.b_delete.hide()
        row = QHBoxLayout()
        row.addWidget(self.b_clean)
        row.addWidget(self.b_delete)
        row.addStretch()
        v.addLayout(row)
        v.addStretch()
        self._fill_recent()
        return sc

    def _placeholder_icon(self):
        if self._thumb_placeholder is None:
            tw, th = THUMB_SIZE
            pix = QPixmap(tw, th)
            pix.fill(QColor(C['bg.viewer']))
            p = QPainter(pix)
            p.setPen(QPen(QColor(C['line']), 1))
            p.drawRect(0, 0, tw - 1, th - 1)
            p.end()
            self._thumb_placeholder = QIcon(pix)
        return self._thumb_placeholder

    def _recent_text(self, name, kind, size_bytes=None):
        parts = [x for x in (kind, _fmt_disk_size(size_bytes) if size_bytes is not None else tr('đang đo…')) if x]
        return f"{name}\n{' · '.join(parts)}"

    def _stack_writing(self, root=None):
        """True when 'Export combined image' is writing (to `root`, if given)."""
        if not getattr(self, '_stack_busy', False):
            return False
        target = getattr(self, '_stack_root', None)
        if root is None:
            return True
        root = Path(root).resolve()
        if target is not None:
            return Path(target).resolve() == root
        return bool(self.proj) and self.proj.root == root

    def _stop_recent_loader(self, wait=False):
        self._recent_gen = getattr(self, '_recent_gen', 0) + 1
        loaders = [w for w in list(getattr(self, '_workers', ())) if isinstance(w, _RecentLoader)]
        cur = getattr(self, '_recent_loader', None)
        if cur is not None and cur not in loaders:
            loaders.append(cur)
        self._recent_loader = None
        for loader in loaders:
            loader.stop()
        if wait:
            for loader in loaders:
                if hasattr(loader, 'isRunning') and loader.isRunning():
                    loader.wait(5000)

    def _fill_recent(self):
        self._stop_recent_loader(wait=False)
        self.recent.clear()
        self._recent_meta = {}
        items = app_attr('recent_projects', recent_projects)()
        if not items:
            it = QListWidgetItem(tr('Chưa có dự án nào. Bấm "Dự án mới…" để bắt đầu.'))
            it.setFlags(Qt.ItemFlag.NoItemFlags)
            self.recent.addItem(it)
            return
        jobs = []
        icon = self._placeholder_icon()
        for p in items:
            try:
                data = json.loads(Path(p, 'project.json').read_text(encoding='utf-8'))
                name = data['name']
            except Exception:  # noqa: BLE001
                data, name = {}, Path(p).name
            kind = _project_kind(data)
            self._recent_meta[p] = (name, kind)
            it = QListWidgetItem(icon, self._recent_text(name, kind))
            it.setToolTip(p)
            it.setData(Qt.ItemDataRole.UserRole, p)
            self.recent.addItem(it)
            jobs.append((p, data))
        loader = _RecentLoader(self._recent_gen, jobs)
        loader.itemReady.connect(self._on_recent_meta)
        self._recent_loader = loader
        self._keep(loader)

    def _on_recent_meta(self, gen, path, thumb, size_bytes):
        if gen != getattr(self, '_recent_gen', -1):
            return
        meta = getattr(self, '_recent_meta', {}).get(path)
        if not meta:
            return
        name, kind = meta
        for i in range(self.recent.count()):
            it = self.recent.item(i)
            if it and it.data(Qt.ItemDataRole.UserRole) == path:
                it.setText(self._recent_text(name, kind, size_bytes))
                if isinstance(thumb, QImage) and not thumb.isNull():
                    it.setIcon(QIcon(QPixmap.fromImage(translated(thumb, transform(profile_of(self))))))
                break

    def open_dialog(self):
        d = QFileDialog.getExistingDirectory(self, tr('Mở thư mục dự án'), str(Path.home() / 'Pictures' / 'AstroStudio'))
        if d:
            self.open_project(d)

    def open_project(self, root):
        if not root:
            return
        if self.proc or self._stack_writing():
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
                kinds, folder = json.loads(settings().value('stack_export', '') or 'null')
                app_attr('stackfile', stackfile).set_options(proj.root, kinds, folder if folder and Path(folder).is_dir() else '')
            except (TypeError, ValueError, OSError):
                pass
        self.ui_vals = {}
        self._reset_edits()
        self.h_status.setText('')
        self._last_final = self._before = None
        app_attr('remember_project', remember_project)(self.proj.root)
        self.viewer.brand = None
        self.setWindowTitle(f"{self.proj.data['name']} – {APP_NAME}")
        self._stop_preview()
        self._release_pano_align()
        self.h_name.setText(self.proj.data['name'])
        self.b_stop.show()
        self.b_runall.show()
        self.b_runall.setEnabled(self.proc is None)
        exp_name = self._export_stage()
        exp = next((s for s in self.proj.data['pipeline'] if s['stage'] == exp_name), None)
        self.e_name.setText((exp or {}).get('params', {}).get('name', 'timelapse' if exp_name == 'timelapse_export' else 'final'))
        runlog = self.proj.root / 'run.log'
        if runlog.exists():
            lines = runlog.read_text(encoding='utf-8', errors='replace').splitlines()[-300:]
            self.log.setPlainText('\n'.join(lines))
            self._set_log_last(lines[-1] if lines else '')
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
        users = [Path(p).name for p in app_attr('recent_projects', recent_projects)() if Path(p).resolve() != root and self._uses(p, root)]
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

    def _clean_plan(self):
        others = [p for p in app_attr('recent_projects', recent_projects)() if Path(p).resolve() != self.proj.root]
        text = ''
        for p in others:
            try:
                text += Path(p, 'project.json').read_text(encoding='utf-8')
            except (OSError, ValueError):
                pass
        return cleanup.plan(self.proj, text)

    def clean_project(self):
        if not self.proj:
            return
        busy = tr('Dự án này đang chạy. Dừng hoặc chờ xong rồi mới dọn được.')
        if self.proc or self._stack_writing(self.proj.root) or running(self.proj.root):
            return self.say(busy)
        if not cleanup.ready(self.proj):
            return self.say(tr('Còn bước chưa chạy xong. Chạy hết rồi mới dọn được.'))
        todo = self._clean_plan()
        if not todo:
            return self.say(tr('Không còn tệp trung gian nào dọn được: các tệp còn lại đều cần để chỉnh và xuất ảnh.'))
        if not self._ask_clean(cleanup.size(todo)):
            return
        if self.proc or self._stack_writing(self.proj.root) or running(self.proj.root):         # started while the question was open
            return self.say(busy)
        freed, left = cleanup.clean(self.proj, todo)
        self.refresh_step(0)
        self.say(tr('Đã dọn {p0}.').format(p0=_size(freed))
                 + (tr(' {n} tệp đang được chương trình khác mở nên vẫn còn.').format(n=len(left)) if left else ''))

    def _ask_clean(self, size):
        m = QMessageBox(self)
        m.setIcon(QMessageBox.Icon.Warning)
        m.setWindowTitle(APP_NAME)
        m.setText(tr('Xoá hẳn {p0} tệp trung gian của dự án này?').format(p0=_size(size)))
        m.setInformativeText(tr('Không lấy lại được từ Thùng rác.\n\nGiữ nguyên: ảnh gốc, ảnh đã ghép, ảnh đã xuất và mọi tệp cần để kéo thanh '
                                'trượt rồi xuất ảnh.\n\nNếu sau này đổi một bước ở giữa (san nền, khử nhiễu, tách sao…), các bước từ sau '
                                'khi ghép sẽ chạy lại. Không phải ghép lại từ ảnh thô.'))
        yes = m.addButton(tr('Dọn'), QMessageBox.ButtonRole.DestructiveRole)
        no = m.addButton(tr('Huỷ'), QMessageBox.ButtonRole.RejectRole)
        m.setDefaultButton(no)
        m.setEscapeButton(no)
        m.exec()
        return m.clickedButton() is yes

    @staticmethod
    def _uses(other, root):
        """the other project reads files that lie in this one, or joins it into its film"""
        try:
            text = json.dumps(json.loads(Path(other, 'project.json').read_text(encoding='utf-8'))['pipeline'], ensure_ascii=False)
        except (OSError, ValueError, KeyError):
            return False
        text = text.replace('\\\\', '/').lower()
        return any(root.as_posix().lower() + end in text for end in ('/', '"'))

    def delete_project(self, root=None):
        """To the recycle bin, and only what the app made: a project may lie in the folder of the raw frames."""
        root = Path(root).resolve() if root else self.proj.root if self.proj else None
        if root is None or not (root / 'project.json').exists():
            return
        mine = bool(self.proj) and self.proj.root == root
        busy = tr('Dự án này đang chạy. Dừng hoặc chờ xong rồi mới xoá được.')
        if (mine and self.proc) or self._stack_writing(root) or running(root):
            return self.say(busy)
        try:
            name = Project(root).data.get('name') or root.name
        except (OSError, ValueError):
            name = root.name
        keep = self._ask_delete(root, name)
        if keep is None:
            return
        if (mine and self.proc) or self._stack_writing(root) or running(root):      # started while the question was open
            return self.say(busy)
        if mine:
            self._close_project()                  # lets go of its files
        self._stop_recent_loader(wait=True)        # wait for background recent-list scanner before moving files to trash
        qfile = app_attr('QFile', QFile)
        for p in to_remove(root, keep):
            if not qfile.moveToTrash(str(p))[0]:
                self._fill_recent()
                return self.say(tr('Không chuyển được vào Thùng rác: {p0}. Có thể chương trình khác đang mở tệp, hoặc ổ này không có '
                                   'Thùng rác. Phần còn lại vẫn giữ nguyên.').format(p0=p), error=True)
        self._fill_recent()
        self.say(tr('Đã chuyển dự án "{name}" vào Thùng rác.').format(name=name)
                 + (tr(' Ảnh đã xuất còn ở {p0}').format(p0=root / 'output') if keep else ''))

    def _close_project(self):
        """back to the window as it was before a project was opened; unsaved slider moves go with it"""
        self._stop_preview()
        self._release_pano_align()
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
