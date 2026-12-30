"""Project page: every project with its picture, kind, state and size; opening, closing and deleting one."""
import json
import os
import shutil
from pathlib import Path

from PyQt6.QtCore import QFile, Qt, QThread, pyqtSignal
from PyQt6.QtGui import QColor, QIcon, QImage, QKeySequence, QPainter, QPen, QPixmap, QShortcut
from PyQt6.QtWidgets import QFileDialog, QFrame, QHBoxLayout, QListWidgetItem, QMenu, QMessageBox, QPushButton, QVBoxLayout, QWidget

from ... import APP_NAME, cleanup, stackfile
from ...project import OWN, Project, drop_cache, running, to_remove
from ..common import (LOGO, SLOGAN, STEPS, Worker, _set_main, _size, app_attr, label, library, load_qimage, page, recent_projects,
                      remember_project, settings)
from ..data import DataBox
from ..i18n import engine_text, tr
from ..projectlist import INFO, THUMB as THUMB_SIZE, AskDelete, ProjectList, state_of, when_of
from ..screen import profile_of, transform, translated
from ..theme import C
from ..update import UpdateBox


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
    itemReady = pyqtSignal(int, str, object, object)     # generation, path, QImage|None, dict of what is told of it

    def __init__(self, gen, entries):
        super().__init__()
        self.gen = gen
        self.entries = list(entries)      # paths
        self._stop = False

    def stop(self):
        self._stop = True

    def run(self):
        for p in self.entries:
            if self._stop:
                return
            try:
                data = json.loads(Path(p, 'project.json').read_text(encoding='utf-8'))
                name = data['name']
            except Exception:  # noqa: BLE001 - it stays in the list under the name of its folder
                data, name = {}, Path(p).name
            info = {'name': name, 'kind': _project_kind(data), 'state': state_of(p, data) if data else tr('không đọc được'), 'when': when_of(p)}
            thumb = _make_thumb_qimage(_find_thumb_path(p, data))
            if self._stop:
                return
            sz = _measure_own_size(p, lambda: self._stop)
            if self._stop:
                return
            self.itemReady.emit(self.gen, p, thumb, {**info, 'disk': _fmt_disk_size(sz)})


class ProjectPageMixin:
    def _p_project(self):
        whole = QWidget()
        whole.setObjectName('pane')
        wv = QVBoxLayout(whole)
        wv.setContentsMargins(0, 0, 0, 0)
        wv.setSpacing(0)
        sc, v = page(tr('Dự án'))
        wv.addWidget(sc, 1)
        self._recent_gen, self._recent_loader, self._thumb_placeholder = 0, None, None
        self._rows_known = {}                             # path -> (info, picture): shown at once when the page comes back
        row = QHBoxLayout()
        b = QPushButton(tr('Dự án mới…'))
        b.clicked.connect(self.new_project)
        row.addWidget(b)
        b = QPushButton(tr('Mở chỗ khác…'))
        b.setToolTip(tr('Mở dự án ngoài {place}').format(place=library()))
        b.clicked.connect(self.open_dialog)
        row.addWidget(b)
        row.addStretch()
        v.addLayout(row)
        self.p_wrong = label('', 'errText', wrap=True)
        self.p_wrong.hide()
        v.addWidget(self.p_wrong)
        v.addWidget(UpdateBox(self.updates, self.install_update))      # hidden unless there is a newer version
        v.addWidget(DataBox(self.stars))            # first thing seen on a new computer; gone once the catalogue is here
        row = QHBoxLayout()
        row.addWidget(label(tr('Tất cả dự án'), 'headline'), 1)
        self.p_count = label('', 'note')
        row.addWidget(self.p_count, 0, Qt.AlignmentFlag.AlignBottom)
        v.addLayout(row)
        self.recent = ProjectList()
        self.recent.itemSelectionChanged.connect(self._recent_marked)
        self.recent.itemPressed.connect(lambda _it: self.p_wrong.hide())
        self.recent.itemActivated.connect(lambda _it: self._open_marked())         # two presses, or Enter
        self.recent.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.recent.customContextMenuRequested.connect(self._recent_menu)
        QShortcut(QKeySequence(Qt.Key.Key_Delete), self.recent, self._delete_marked, context=Qt.ShortcutContext.WidgetShortcut)
        v.addWidget(self.recent, 1)
        foot = QFrame()
        foot.setObjectName('footer')
        fv = QVBoxLayout(foot)
        fv.setContentsMargins(16, 10, 16, 12)
        fv.setSpacing(8)
        row = QHBoxLayout()
        self.b_open = QPushButton(tr('Mở'))
        self.b_open.setMinimumSize(88, 32)
        self.b_open.clicked.connect(self._open_marked)
        self.b_delete = QPushButton(tr('Xoá…'))
        self.b_delete.setMinimumSize(88, 32)
        self.b_delete.clicked.connect(self._delete_marked)
        row.addWidget(self.b_open)
        row.addWidget(self.b_delete)
        row.addStretch()
        fv.addLayout(row)
        self.p_info = label('', 'note', wrap=True)
        self.p_info.setMinimumHeight(2 * self.p_info.fontMetrics().lineSpacing() + 2)       # the bar must not move when it changes
        self.p_info.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        fv.addWidget(self.p_info)
        wv.addWidget(foot)
        self._fill_recent()
        return whole

    # ---------- the project marked in the list
    def _enter_projects(self):
        """the page comes on screen"""
        if self._chosen_root is None and self.proj:
            self._chosen_root = str(self.proj.root)
        self._fill_recent()
        self._show_marked()

    def _recent_marked(self):
        it = next(iter(self.recent.selectedItems()), None)
        root = it.data(Qt.ItemDataRole.UserRole) if it else None
        if root == self._chosen_root:
            return
        self._chosen_root = root
        self.p_wrong.hide()
        self._show_marked()

    def _show_marked(self):
        """its picture in the middle, and what can be done with it"""
        if self.rail.current == 0:
            root, img = self._chosen_root, None
            if root:
                try:
                    f = _find_thumb_path(root, json.loads(Path(root, 'project.json').read_text(encoding='utf-8')))
                    img = load_qimage(f) if f else None
                except (OSError, ValueError):
                    pass
            name = self._marked_name()
            self._show(img, name if img is not None else tr('Chưa có ảnh xem trước.') if root else '')
        self._sync_mid()
        self._mark_state()

    def _marked_name(self):
        root = self._chosen_root
        return '' if not root else self._rows_known[root][0]['name'] if root in self._rows_known else Path(root).name

    def _mark_state(self):
        """the two buttons under the list, and why one is off"""
        root, name = self._chosen_root, self._marked_name()
        here = str(self.proj.root) if self.proj and self.proc is not None else None
        same = bool(root and here) and os.path.normcase(root) == os.path.normcase(here)
        self.recent.set_running(next((p for p in self._rows_known if here and os.path.normcase(p) == os.path.normcase(here)), None))
        self.b_open.setEnabled(bool(root) and (here is None or same))
        self.b_delete.setEnabled(bool(root) and not same)
        _set_main(self.b_open, bool(root))
        self.p_info.setText('' if not root else
                            tr('Đang chạy, xong mới xoá được.') if same else
                            tr('Đang chạy {name}. Xong mới mở được dự án khác.').format(name=self.proj.data['name']) if here else
                            tr('Đã chọn {name}').format(name=name))
        self.p_info.setToolTip(root or '')

    def _open_marked(self):
        root = self._chosen_root
        if not root or not self.b_open.isEnabled():
            return
        if self.proc is not None:                    # the one that runs is open already
            return self.rail.select(3)
        self.open_project(root)

    def _delete_marked(self):
        if self._chosen_root and self.b_delete.isEnabled():
            self.delete_project(self._chosen_root)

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
        at = self.recent.verticalScrollBar().value()
        self.recent.blockSignals(True)
        self.recent.clear()
        items = app_attr('recent_projects', recent_projects)()
        self.p_count.setText(str(len(items)) if items else '')
        if self._chosen_root not in items:
            same = next((p for p in items if self._chosen_root and os.path.normcase(p) == os.path.normcase(self._chosen_root)), None)
            self._chosen_root = same
        if not items:
            it = QListWidgetItem(tr('Chưa có dự án. Kéo ảnh vào cửa sổ để bắt đầu.'))
            it.setFlags(Qt.ItemFlag.NoItemFlags)
            self.recent.addItem(it)
            self.recent.blockSignals(False)
            return self._mark_state()
        icon = self._placeholder_icon()
        for p in items:
            info, pic = self._rows_known.get(p, ({'name': Path(p).name, 'kind': '', 'state': '', 'when': when_of(p), 'disk': tr('đang đo…')}, None))
            it = QListWidgetItem(pic or icon, '')
            it.setToolTip(p)
            it.setData(Qt.ItemDataRole.UserRole, p)
            self._tell_row(it, info)
            self.recent.addItem(it)
            if p == self._chosen_root:
                it.setSelected(True)
                self.recent.setCurrentItem(it)
        self.recent.verticalScrollBar().setValue(at)
        self.recent.blockSignals(False)
        self._mark_state()
        loader = _RecentLoader(self._recent_gen, items)
        loader.itemReady.connect(self._on_recent_meta)
        self._recent_loader = loader
        self._keep(loader)

    @staticmethod
    def _tell_row(it, info):
        it.setData(INFO, info)
        it.setText('\n'.join(', '.join(x for x in line if x) for line in ((info['name'],), (info['kind'], info['state']), (info['when'], info['disk']))))

    def _on_recent_meta(self, gen, path, thumb, info):
        if gen != getattr(self, '_recent_gen', -1):
            return
        pic = QIcon(QPixmap.fromImage(translated(thumb, transform(profile_of(self))))) if isinstance(thumb, QImage) and not thumb.isNull() else None
        self._rows_known[path] = info, pic
        it = self.recent.at(path)
        if it is not None:
            self._tell_row(it, info)
            it.setIcon(pic or self._placeholder_icon())
            if path == self._chosen_root:
                self._mark_state()

    def open_dialog(self):
        d = QFileDialog.getExistingDirectory(self, tr('Mở thư mục dự án'), str(library()))
        if not d:
            return
        wrong = '' if Path(d, 'project.json').exists() else \
            tr('"{name}" không phải dự án Astro Studio. Chọn trong bảng dưới đây.').format(name=Path(d).name)
        self.p_wrong.setText(wrong)
        self.p_wrong.setVisible(bool(wrong))
        if wrong:
            return self.rail.select(0)
        self.open_project(d)

    def open_project(self, root):
        if not root:
            return
        if self.proc or self._stack_writing():
            return self.say(tr('Dự án này đang chạy. Dừng hoặc chờ xong rồi mở dự án khác.'))
        self._commit_finish()
        try:
            proj = Project(root)
        except Exception as e:  # noqa: BLE001
            self.say(tr('Không mở được dự án: {e}. Chọn thư mục có tệp project.json.').format(e=engine_text(str(e))), error=True)
            return
        self.proj, self._chosen_root, self._run_over = proj, str(proj.root), ''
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
            m.addAction(tr('Mở'), self._open_marked).setEnabled(self.b_open.isEnabled())
            if self.proj and str(self.proj.root) == str(Path(root).resolve()):
                m.addAction(tr('Dọn tệp trung gian…'), self.clean_project)
            m.addAction(tr('Xoá…'), self._delete_marked).setEnabled(self.b_delete.isEnabled())
            m.exec(self.recent.viewport().mapToGlobal(pos))

    def _ask_delete(self, root, name):
        """-> None: leave it. True: only the files of the steps go, the exported pictures stay. False: all of it goes"""
        def of(p):
            return p.stat().st_size if p.is_file() else sum(f.stat().st_size for f in p.rglob('*') if f.is_file()) if p.is_dir() else 0
        temp = of(root / 'cache') + of(root / 'cache.old')
        users = [Path(p).name for p in app_attr('recent_projects', recent_projects)() if Path(p).resolve() != root and self._uses(p, root)]
        m = AskDelete(self, name, temp, sum(of(root / n) for n in OWN), users)
        m.exec()
        return m.answer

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
        busy = tr('Đang chạy, xong mới dọn được.')
        if self.proc or self._stack_writing(self.proj.root) or running(self.proj.root):
            return self.say(busy)
        if not cleanup.ready(self.proj):
            return self.say(tr('Còn bước chưa chạy, xong hết mới dọn được.'))
        todo = self._clean_plan()
        if not todo:
            return self.say(tr('Không còn gì để dọn.'))
        if not self._ask_clean(cleanup.size(todo)):
            return
        if self.proc or self._stack_writing(self.proj.root) or running(self.proj.root):         # started while the question was open
            return self.say(busy)
        freed, left = cleanup.clean(self.proj, todo)
        self.refresh_step(0)
        self.say(tr('Đã dọn {p0}.').format(p0=_size(freed))
                 + (tr(' Còn {n} tệp đang mở ở chương trình khác.').format(n=len(left)) if left else ''))

    def _ask_clean(self, size):
        m = QMessageBox(self)
        m.setIcon(QMessageBox.Icon.Warning)
        m.setWindowTitle(APP_NAME)
        m.setText(tr('Xoá hẳn {p0} tệp trung gian của dự án này?').format(p0=_size(size)))
        m.setInformativeText(tr('Không lấy lại được từ Thùng rác.\n\nẢnh gốc, ảnh đã ghép và ảnh đã xuất vẫn giữ, vẫn kéo thanh trượt và xuất ảnh được.\n\nĐổi một bước ở giữa (san nền, khử nhiễu, tách sao…) thì phải chạy lại từ sau bước ghép.'))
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
        busy = tr('Đang chạy, xong mới xoá được.')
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
        if keep:
            return self._drop_temp(root, name, mine)
        if mine:
            self._close_project()                  # lets go of its files
        self._stop_recent_loader(wait=True)        # wait for background recent-list scanner before moving files to trash
        qfile = app_attr('QFile', QFile)
        for p in to_remove(root, False):
            if not qfile.moveToTrash(str(p))[0]:
                self._fill_recent()
                return self.say(tr('Không chuyển được vào Thùng rác: {p0}. Tệp có thể đang mở ở chương trình khác, hoặc ổ này không có Thùng rác.').format(p0=p), error=True)
        self._rows_known.pop(str(root), None)
        self._chosen_root = None
        self._fill_recent()
        self._show_marked()
        self.say(tr('Đã chuyển "{name}" vào Thùng rác.').format(name=name))

    def _drop_temp(self, root, name, mine):
        """the files of the steps go for good, at once; the project, its settings and the exported pictures stay"""
        if mine:                                   # nothing in this window may hold them
            self._commit_finish()
            self._stop_preview()
            self._release_pano_align()
        self._stop_recent_loader(wait=True)
        try:
            old = drop_cache(root)
        except OSError:
            self._fill_recent()
            return self.say(tr('Chưa xoá được file tạm của "{name}", chương trình khác đang mở.').format(name=name), error=True)
        if mine:
            self.update_rail()
        self._rows_known.pop(str(root), None)
        self._fill_recent()
        self._show_marked()
        if old is None:
            return
        self.say(tr('Đang xoá file tạm của "{name}"…').format(name=name))
        w = Worker(shutil.rmtree, old)
        kept = any(Path(root, 'output').glob('*'))
        over = (tr('Đã xoá file tạm của "{name}", ảnh đã xuất vẫn còn.') if kept else tr('Đã xoá file tạm của "{name}".')).format(name=name)
        w.done.connect(lambda _r: (self.say(over), self._fill_recent()))
        w.failed.connect(lambda m: self.say(tr('Còn sót file tạm của "{name}": {m}').format(name=name, m=m), error=True))
        self._keep(w, writes=True)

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
        self._run_over = ''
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
