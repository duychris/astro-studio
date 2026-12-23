"""The star catalogue in the window: a box that says it is missing and fetches it when asked. The project page and the
run page each hold one; both follow the same download."""
import time

from PyQt6.QtCore import QObject, Qt, QThread, pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QProgressBar, QPushButton, QVBoxLayout, QWidget

from .. import downloads
from .i18n import engine_text, number, tr

WHY = (tr('App chưa có danh mục sao Gaia. Cần nó để định vị ảnh, cân màu chuẩn theo sao, ghép pano, mosaic và ảnh từ nhiều máy. '
       'Chưa tải thì ảnh thường vẫn chạy được, app cân màu theo các sao trong ảnh.'))


def _size(n):
    return number(downloads.size_text(n))


class Fetch(QThread):
    moved = pyqtSignal(float, str)                   # 0..1, what is going on
    ended = pyqtSignal(str)                          # '' when all is well, 'stopped', else what went wrong

    def __init__(self, item):
        super().__init__()
        self.item, self._halt = item, False

    def stop(self):
        self._halt = True

    def run(self):
        last, t0, b0 = 0.0, time.time(), None

        def progress(done, total, what):
            nonlocal last, b0
            now = time.time()
            b0 = done if b0 is None else b0
            if what != 'retry' and now - last < 0.25 and done < total:
                return                               # the window needs a few updates a second, not hundreds
            last = now
            if what == 'retry':
                text = tr('Mất kết nối, đang thử lại…')
            elif what == 'unpack':
                text = tr('Đang kiểm tra và giải nén {p0}%').format(p0=done * 100 // total)
            elif what == 'check':
                text = tr('Đang kiểm tra {p0}%').format(p0=done * 100 // total)
            else:
                text = tr('Đã tải {p0} / {p1}').format(p0=_size(done), p1=_size(total))
                if now - t0 > 5 and done > b0:
                    left = (total - done) * (now - t0) / (done - b0)
                    text += tr(' · còn khoảng {p0} phút').format(p0=round(left / 60)) if left >= 90 else tr(' · sắp xong')
            self.moved.emit(done / total, text)
        try:
            downloads.fetch(self.item, progress, lambda: self._halt)
            self.ended.emit('')
        except downloads.Stopped:
            self.ended.emit('stopped')
        except downloads.DownloadError as e:
            self.ended.emit(engine_text(str(e)))
        except Exception as e:  # noqa: BLE001 - shown to the user
            self.ended.emit(tr('Tải không được: {e}').format(e=e))


class Download(QObject):
    """One file on its way, and the state the boxes in the window show."""
    changed = pyqtSignal()
    arrived = pyqtSignal()
    FROM = ''

    def __init__(self, parent=None, item=None):
        super().__init__(parent)
        self.item, self.job = item, None
        self.part, self.text, self.error = 0.0, '', ''

    @property
    def missing(self):
        return self.item is not None and not self.item.installed

    def start(self):
        if self.job or not self.missing:
            return self.changed.emit()
        self.part, self.text, self.error = self.item.fetched / self.item.size, tr('Đang nối tới {p0}…').format(p0=self.FROM), ''
        self.job = Fetch(self.item)
        self.job.moved.connect(self._moved)
        self.job.ended.connect(self._ended)
        self.job.start()
        self.changed.emit()

    def stop(self, wait=False):
        if self.job:
            self.job.stop()
            if wait:
                self.job.wait(35000)                 # the network call gives up after 30 s
            else:
                self.text = tr('Đang dừng…')
                self.changed.emit()

    def _moved(self, part, text):
        if self.job and not self.job._halt:
            self.part, self.text = part, text
            self.changed.emit()

    def _ended(self, why):
        self.job.wait()
        self.job, self.error = None, '' if why in ('', 'stopped') else why
        self.changed.emit()
        if not why:
            self.arrived.emit()


class StarData(Download):
    """The star catalogue, shared by the boxes on the project page and the run page."""
    FROM = 'zenodo.org'

    def __init__(self, parent=None):
        super().__init__(parent, downloads.star_catalogue())


class DataBox(QWidget):
    def __init__(self, data):
        super().__init__()
        self.data = data
        self.quiet = False                           # the page already says why the catalogue matters
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)      # or a subclass of QWidget draws no background
        self.setObjectName('banner')
        self.setProperty('mild', True)
        v = QVBoxLayout(self)
        v.setContentsMargins(12, 8, 12, 8)
        v.setSpacing(8)
        self.text = self._label('bannerText')
        self.text.setProperty('mild', True)
        v.addWidget(self.text)
        self.note = self._label('secondary')
        v.addWidget(self.note)
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(6)
        self.bar.setAccessibleName(tr('Tiến độ tải danh mục sao'))
        v.addWidget(self.bar)
        row = QHBoxLayout()
        self.go = QPushButton()
        self.go.clicked.connect(data.start)
        row.addWidget(self.go)
        self.halt = QPushButton(tr('Dừng tải'))
        self.halt.clicked.connect(lambda: data.stop())
        row.addWidget(self.halt)
        row.addStretch()
        v.addLayout(row)
        data.changed.connect(self.refresh)
        self.refresh()

    def _label(self, kind):
        w = QLabel()
        w.setIndent(0)
        w.setObjectName(kind)
        w.setWordWrap(True)
        w.setMinimumWidth(1)
        return w

    def refresh(self):
        d, i = self.data, self.data.item
        busy = d.job is not None
        self.setVisible(d.missing)
        self.text.setText(d.error or WHY)
        self.text.setVisible(bool(d.error) or not self.quiet)
        got = i.fetched
        if busy:
            self.note.setText(d.text)
        elif got:
            self.note.setText(tr('Đã tải {p0} / {p1}, phần này được giữ.').format(p0=_size(got), p1=_size(i.size)))
        else:
            self.note.setText(tr('Tải một lần, {p0}, từ zenodo.org (nhóm Siril, dữ liệu Gaia DR4). '
                              'Ổ đĩa cần trống {p1}.').format(p0=_size(i.size), p1=_size(downloads.need(i) + downloads.SPARE)))
        self.bar.setVisible(busy)
        self.bar.setValue(int(d.part * 1000))
        self.go.setText(tr('Tải tiếp') if got else tr('Tải danh mục sao ({p0})').format(p0=_size(i.size)))
        self.go.setVisible(not busy)
        self.halt.setVisible(busy)
        self.halt.setEnabled(busy and not d.job._halt)
