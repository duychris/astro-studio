"""Project page: recent list, opening, closing and deleting a project."""
import json
from pathlib import Path

from PyQt6.QtCore import QFile, Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import QCheckBox, QFileDialog, QHBoxLayout, QListWidget, QListWidgetItem, QMenu, QMessageBox, QPushButton

from ... import APP_NAME, stackfile
from ...project import OWN, Project, running, to_remove
from ..common import (LOGO, SLOGAN, STEPS, _short, _size, app_attr, label, page, recent_projects, remember_project,
                      settings)
from ..data import DataBox
from ..i18n import engine_text, tr


class ProjectPageMixin:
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
        items = app_attr('recent_projects', recent_projects)()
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
