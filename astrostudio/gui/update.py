"""A newer version of the app, in the window: a box on the project page that says what is new, fetches the setup file when
asked, then closes the app and lets setup open it again. No pop-ups; the Help menu asks on demand and turns asking off."""
import sys
import threading

from PyQt6.QtCore import Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import QHBoxLayout, QProgressBar, QPushButton, QVBoxLayout, QWidget

from .. import __version__, updates
from . import i18n
from .common import label, settings
from .data import Download, _size
from .i18n import engine_text, tr


def wanted():
    """Ask at every start? The user's choice, yes unless turned off."""
    return settings().value('auto_update', True) in (True, 'true', 'True', 1, '1')


class Updates(Download):
    """What is known about a newer version. Asking runs in a plain daemon thread: closing the app never waits for it."""
    FROM = 'studio.skyradar.vn'
    answered = pyqtSignal(object, str)               # Release or None, what went wrong
    told = pyqtSignal(str, bool)                     # for the header: text, asked by the user. Unasked, only good news

    def __init__(self, parent=None):
        super().__init__(parent)
        self.rel, self.later = None, False
        self.asking = self.loud = False
        self.answered.connect(self._answer)

    @property
    def ready(self):
        return self.rel is not None and self.item.installed

    def ask(self, loud=False):
        self.loud = self.loud or loud
        if self.asking:
            return
        if self.job:                                 # already on its way: show that
            return self._answer(self.rel, '')
        self.asking = True
        threading.Thread(target=self._ask, daemon=True).start()

    def _ask(self):
        rel, why = None, ''
        try:
            rel = updates.check()
        except updates.UpdateError as e:
            why = engine_text(str(e))
        except Exception as e:  # noqa: BLE001 - shown to the user
            why = f'{type(e).__name__}: {e}'
        try:
            self.answered.emit(rel, why)
        except RuntimeError:                         # the window is gone
            pass

    def _answer(self, rel, why):
        loud, self.loud, self.asking = self.loud, False, False
        if not why and not self.job:
            self.rel, self.item, self.error = rel, rel and rel.item, ''
            updates.tidy(rel)
        if loud:
            self.later = False
        self.changed.emit()
        if loud or rel:
            self.told.emit(why or (tr('Có bản mới {v}, xem ở trang Dự án').format(v=rel.version) if rel else
                                   tr('Đang dùng bản mới nhất ({v})').format(v=__version__)), loud)

    def dismiss(self):
        self.later = True
        self.changed.emit()

    def setup(self, project=None):
        """The command that installs the fetched version; None (and the reason in the box) when the file is damaged."""
        try:
            updates.verify(self.rel)
        except updates.UpdateError as e:
            self.error = engine_text(str(e))
            self.changed.emit()
            return None
        return updates.command(self.rel, i18n.LANG, project)


class UpdateBox(QWidget):
    def __init__(self, data, install):
        super().__init__()
        self.data, self.install = data, install
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setObjectName('notice')
        v = QVBoxLayout(self)
        v.setContentsMargins(12, 8, 12, 12)
        v.setSpacing(8)
        self.title = label('', 'headline')
        self.news = label('', wrap=True)
        self.error = label('', 'noticeError', wrap=True)
        self.note = label('', 'secondary', wrap=True)
        for w in (self.title, self.news, self.error, self.note):
            w.setTextFormat(Qt.TextFormat.PlainText)
            w.setMinimumWidth(1)
            v.addWidget(w)
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(6)
        self.bar.setAccessibleName(tr('Tiến độ tải bản mới'))
        v.addWidget(self.bar)
        row = QHBoxLayout()
        self.go = QPushButton()
        self.go.clicked.connect(self._go)
        self.halt = QPushButton(tr('Dừng tải'))
        self.halt.clicked.connect(lambda: data.stop())
        self.wait = QPushButton(tr('Để sau'))
        self.wait.setToolTip(tr('Ẩn tới lần mở app sau. Vẫn tìm lại được trong menu Trợ giúp.'))
        self.wait.clicked.connect(data.dismiss)
        for b in (self.go, self.halt, self.wait):
            row.addWidget(b)
        row.addStretch()
        v.addLayout(row)
        data.changed.connect(self.refresh)
        self.refresh()

    def _go(self):
        if not updates.installed():
            QDesktopServices.openUrl(QUrl(updates.PAGE))
        elif self.data.ready:
            self.install()
        else:
            self.data.start()

    def refresh(self):
        d = self.data
        self.setVisible(d.rel is not None and not d.later)
        if d.rel is None:
            return
        busy, i, own = d.job is not None, d.item, updates.installed()
        self.title.setText(tr('Có bản mới {v}').format(v=d.rel.version))
        news = d.rel.notes.get(i18n.LANG) or d.rel.notes.get('vi') or []
        self.news.setText('\n'.join(f'• {x}' for x in news))
        self.news.setVisible(bool(news))
        self.error.setText(d.error)
        self.error.setVisible(bool(d.error))
        got = i.fetched
        if busy:
            self.note.setText(d.text)
        elif not own:
            self.note.setText(tr('Tải bản mới ở trang của app rồi chép đè vào thư mục Ứng dụng.') if sys.platform == 'darwin' else
                              tr('Tải tệp mới ở trang của app rồi dùng thay tệp cũ.') if sys.platform == 'linux' else
                              tr('App này chạy từ thư mục chép hoặc mã nguồn nên không tự cài được. Tải bộ cài ở trang của app.'))
        elif d.ready:
            self.note.setText(tr('Đã tải xong. App sẽ đóng, cài trong một đến hai phút rồi tự mở lại dự án đang làm.'))
        elif got:
            self.note.setText(tr('Đã tải {p0} / {p1}, phần này được giữ.').format(p0=_size(got), p1=_size(i.size)))
        else:
            self.note.setText(tr('Đang dùng bản {v}. Trong lúc tải vẫn làm việc bình thường.').format(v=__version__))
        self.bar.setVisible(busy)
        self.bar.setValue(int(d.part * 1000))
        self.go.setText(tr('Mở trang tải') if not own else tr('Cài và mở lại') if d.ready else tr('Tải tiếp') if got else
                        tr('Tải bản mới ({p0})').format(p0=_size(i.size)))
        self.go.setVisible(not busy)
        self.halt.setVisible(busy)
        self.halt.setEnabled(busy and not d.job._halt)
        self.wait.setVisible(not busy)
