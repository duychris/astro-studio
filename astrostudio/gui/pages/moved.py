"""A camera that was knocked while it went on shooting: from which frame on it points elsewhere, and one press to keep the longer part.
In a set shown in the grid the grid has looked at every frame already; the frames of star trails and of a film are looked at here."""
from pathlib import Path

from PyQt6.QtCore import QThread, Qt, pyqtSignal
from PyQt6.QtWidgets import QPushButton, QVBoxLayout, QWidget

from ..common import label
from ..i18n import tr

LEAST = 5                       # a shorter part is no star trail and no film


class Watcher(QThread):
    """a small picture of each frame, then: where did the camera move?"""
    step = pyqtSignal(int)                       # frames read
    found = pyqtSignal(object)                   # framecheck.moved()

    def __init__(self, files, known):
        super().__init__()
        self.files, self.known, self._stop = list(files), known, False

    def stop(self):
        self._stop = True

    def run(self):
        import os
        from concurrent.futures import ThreadPoolExecutor

        from ... import camera, framecheck

        def do(f):
            if self._stop or f in self.known:
                return
            try:
                self.known[f] = framecheck.glance(f), camera.read_exif(f) if Path(f).suffix.lower() in camera.RAW_EXT else {}
            except Exception:  # noqa: BLE001 - a broken file is told of elsewhere; it says nothing about the camera
                self.known[f] = None, {}
        with ThreadPoolExecutor(max(1, min(4, (os.cpu_count() or 2) - 2))) as pool:
            for i, _ in enumerate(pool.map(do, self.files), 1):
                if i % 5 == 0 and not self._stop:
                    self.step.emit(i)
        if self._stop:
            return
        out = framecheck.moved([(f, None, self.known[f][1]) for f in self.files], {f: {'small': self.known[f][0]} for f in self.files}, lambda: self._stop)
        if not self._stop:
            self.found.emit(out)


class MovedNote(QWidget):
    """what happened, and the way out of it"""

    def __init__(self):
        super().__init__()
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 4, 0, 0)
        v.setSpacing(4)
        self.text, self.b, self.keep, self.then = label('', 'warnNote', wrap=True), QPushButton(), [], None
        self.b.clicked.connect(lambda: self.then and self.then(self.keep))
        v.addWidget(self.text)
        v.addWidget(self.b, 0, Qt.AlignmentFlag.AlignLeft)
        self.hide()

    def tell(self, text, files, jumps, then, least=3):
        """files: in the order of shooting, text: with {name} for the frame where it happened -> did it?"""
        parts, at = [[]], []
        for f in files:
            if f in jumps and parts[-1]:
                parts.append([])
                at.append(Path(f).stem)
            parts[-1].append(f)
        self.setVisible(bool(at))
        if at:
            i = max(range(len(parts)), key=lambda i: len(parts[i]))
            self.keep, self.then = parts[i], then
            self.text.setText(text.format(name=', '.join(at)))
            self.b.setText((tr('Chỉ lấy {n} tấm trước đó') if not i else tr('Chỉ lấy {n} tấm sau đó') if i == len(at) else
                            tr('Chỉ lấy {n} tấm ở giữa')).format(n=len(parts[i])))
            self.b.setVisible(len(parts[i]) >= least)
        return bool(at)


class MovedMixin:
    def _part_moved(self):
        self._row = None                          # the frames of the star trail or film on the page, in the order of shooting
        self._watch, self._watched, self._watching, self._glances = None, {}, [], {}
        self.i_run_moved, self.i_run_seen = MovedNote(), label('', 'note', wrap=True)
        self.i_run_seen.hide()
        return self.i_run_seen, self.i_run_moved

    def _tell_moved(self):
        """under the choice of the run, for star trails and films"""
        row = tuple(self._row or ())
        if self._watch and self._watch.key != row:
            self._halt_watch()
        if not row or self.rail.current != 1:
            self.i_run_seen.hide()
            return self.i_run_moved.hide()
        if row not in self._watched and not self._watch:
            j = self._watch = Watcher(row, self._glances)
            j.key = row
            j.step.connect(lambda n: j is self._watch and self._say_watch(n, len(row)))
            j.found.connect(lambda out: self._watch_done(j, out))
            j.finished.connect(lambda: j in self._watching and self._watching.remove(j))
            self._watching.append(j)
            j.start(QThread.Priority.LowPriority)
            self._say_watch(0, len(row))
        if row in self._watched:
            self.i_run_seen.hide()
            self.i_run_moved.tell(tr('Máy bị lệch từ {name}. Video sẽ giật ở đó.') if self._timelapse_import() else
                                  tr('Máy bị lệch từ {name}. Vệt sao sẽ gãy ở đó.'), row, self._watched[row], self._take_part, LEAST)
        else:
            self.i_run_moved.hide()

    def _in_time(self, lights):
        """the frames of the chosen run in the order of shooting"""
        from ... import scan
        files = [f.replace('\\', '/') for f in self._run_files(lights)]
        return [f for f, _, _ in scan.by_time(files)] if len(files) == len(lights) else files

    def _forget_moved(self):
        self._halt_watch()
        self._row, self._watched, self._glances = None, {}, {}

    def _say_watch(self, n, all_):
        self.i_run_seen.setText(tr('Đang xem máy có bị lệch không: {n} / {m}…').format(n=n, m=all_))
        self.i_run_seen.show()

    def _watch_done(self, j, out):
        if j is self._watch:
            self._watched[j.key], self._watch = {f for f in out}, None
            self._tell_moved()

    def _halt_watch(self):
        if self._watch:
            self._watch.stop()
        self._watch = None

    def _wait_watch(self):
        """a thread must not outlive the window"""
        self._halt_watch()
        for j in list(self._watching):
            j.stop()
            j.wait(15000)

    def _take_part(self, files):
        """the longer part becomes a run of its own; the whole one stays in the list"""
        from ... import scan
        key, runs = self._runs
        i = self.i_run.currentIndex()
        at = next((k for k, r in enumerate(runs) if [f.replace('\\', '/') for f in r['files']] == files), None)
        if at is None:
            rows = scan._in_order(files)[0]
            was = runs[i] if self.i_run.count() and 0 <= i < len(runs) else {'exp': rows[0][3], 'focal': rows[0][4].get('focal'), 'start': None}
            runs = [{**was, 'files': list(files), 'start': rows[0][0] or was['start'], 'end': rows[-1][0] or was.get('end')}, *runs]
            self._runs, at = (key, [r for r in runs if len(r['files']) < len(key[1])]), 0
            self._fill_runs(len(key[1]))
        self.i_run.setCurrentIndex(at)
        self._update_estimate()
