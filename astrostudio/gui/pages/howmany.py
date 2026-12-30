"""Which frames of a set are stacked: a short part of a long set of the Milky Way, the whole set, or the ones the user picked in the
grid in the middle of the window (gui/framegrid.py). A camera on a tripod sees the sky turn over the land: a longer set has less noise,
but the line where the sky meets the land is smeared more and more."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QButtonGroup, QPushButton, QRadioButton, QSlider, QWidget

from ..common import label
from ..i18n import tr
from .moved import MovedNote

PART = 30                       # frames of the short part
LONG = 45                       # a set up to this long is taken whole
LEAST = 4                       # fewer frames than this: nothing to choose from


class HowManyMixin:
    def _part_howmany(self):
        from .importform import _bold, _column
        self._few = None                          # {'key', 'frames', 'files', 'at', 'mode': part | all | hand, 'hand': set, 'long'}
        self._land_was = False
        self._grid_wish = True                    # the grid is what the middle of the window shows, unless land is painted there
        self.i_few = QWidget()
        v = _column(self.i_few, 4)
        self.i_few_lbl = _bold(tr('Ghép bao nhiêu tấm'))
        v.addWidget(self.i_few_lbl)
        self.i_few_part, self.i_few_all, self.i_few_hand = QRadioButton(), QRadioButton(), QRadioButton()
        group = QButtonGroup(self.i_few)          # apart from the other two of this page
        for b, how in ((self.i_few_part, 'part'), (self.i_few_all, 'all'), (self.i_few_hand, 'hand')):
            group.addButton(b)
            b.clicked.connect(lambda _=False, how=how: self._few_set(mode=how))
        self.i_few_at = QSlider(Qt.Orientation.Horizontal)
        self.i_few_at.setAccessibleName(tr('Lấy đoạn nào trong lượt chụp'))
        self.i_few_at.valueChanged.connect(lambda at: self._few_set(at=at))
        self.i_few_when, self.i_few_seen = label('', 'note', wrap=True), label('', 'note', wrap=True)
        self.b_frames = QPushButton(tr('Xem danh sách'))
        self.b_frames.clicked.connect(self._open_grid)
        for w in (self.i_few_part, self.i_few_at, self.i_few_when, self.i_few_all, self.i_few_hand, self.i_few_seen):
            v.addWidget(w)
        self.i_few_moved = MovedNote()
        v.addWidget(self.i_few_moved)
        v.addWidget(self.b_frames, 0, Qt.AlignmentFlag.AlignLeft)
        self.i_few.hide()
        self.grid.changed.connect(self._few_picked)
        self.grid.noted.connect(self._tell_seen)
        self.grid.left.connect(self._leave_grid)
        return self.i_few

    def _few_state(self, rows):
        """the choice for the frames on the page; None where there is nothing to choose"""
        r, goal = self.scan_result or {}, self._goal()
        if r.get('kind') != 'camera' or r.get('tif') or not (goal in (0, 1) or self._mosaic_import()):
            return None
        files = {f for g in rows if g['role'] == 'light' for f in g['files']}
        if len(files) < LEAST:
            return None
        key, q = (id(r), frozenset(files)), self._few
        if q is None or q['key'] != key:
            frames = [x for x in r.get('shot') or [] if x[0] in files]        # read with the frames, on the thread
            frames += [(f, None, {}) for f in sorted(files - {x[0] for x in frames})]
            q = self._few = {'key': key, 'frames': frames, 'files': [x[0] for x in frames], 'at': max(0, (len(files) - PART) // 2),
                             'mode': 'part', 'hand': None}
            self._grid_wish = not self.i_land.wanted()
        q['long'] = goal == 1 and len(files) > LONG
        if q['mode'] == 'hand' and q['hand'] is None or q['mode'] == 'part' and not q['long']:
            q['mode'], q['was'] = 'all', q['mode']
        elif q['long'] and q.pop('was', None) == 'part':                      # back at the Milky Way: as it was offered there
            q['mode'] = 'part'
        return q

    @staticmethod
    def _few_files(q):
        return set(q['files'][q['at']:q['at'] + PART]) if q['mode'] == 'part' else set(q['hand']) if q['mode'] == 'hand' else set(q['files'])

    def _few_rows(self, rows):
        """the groups of the page with only the frames that will be stacked"""
        q = self._few_state(rows)
        if not q or q['mode'] == 'all':
            return rows
        keep = self._few_files(q)
        cut = [{**g, 'files': [f for f in g['files'] if f in keep]} if g['role'] == 'light' else g for g in rows]
        return [{**g, 'n': len(g['files'])} for g in cut if g['files']]

    def _few_set(self, at=None, mode=None):
        q = self._few
        if not q:
            return
        q['at'], q['mode'] = q['at'] if at is None else at, mode or q['mode']
        q.pop('was', None)
        self._update_estimate()                   # tells the page too
        self.grid.go_used()

    def _few_picked(self, used):
        """ticks in the grid"""
        q = self._few
        if q:
            q['hand'], q['mode'] = set(used), 'hand' if used != set(q['files']) else 'all'
            q.pop('was', None)
            self._update_estimate()

    def _few_enough(self):
        """may a project be made of the frames in use?"""
        q = self._few_state(self._groups_with_roles(whole=True))
        return not q or len(self._few_files(q)) >= 3

    def _few_flagged(self):
        """frames with a warning that were left out: a deep-sky project keeps them in its list, to be taken back on its check page"""
        q = self._few_state(self._groups_with_roles(whole=True))
        return [f for f in q['files'] if f in self.grid.notes and f not in self._few_files(q)] if q and self._goal() != 1 else []

    def _tell_few(self, rows):
        q = self._few_state(rows)
        self.i_few.setVisible(bool(q))
        if not q:
            if self.grid.frames:
                self.grid.halt()
            return self._sync_mid()
        n = len(q['files'])
        self.i_few_lbl.setText(tr('Ghép bao nhiêu tấm') if q['long'] else tr('Các tấm sẽ ghép'))
        self.i_few_part.setText(tr('{n} tấm liền nhau').format(n=PART))
        self.i_few_all.setText(tr('Cả lượt, {n} tấm').format(n=n))
        self.i_few_part.setVisible(q['long'])
        self.i_few_hand.setText(tr('Tự chọn, {n} tấm').format(n=len(q['hand'] or ())))
        self.i_few_hand.setVisible(q['hand'] is not None and q['hand'] != set(q['files']))
        self.i_few_all.setVisible(q['long'] or not self.i_few_hand.isHidden())
        {'part': self.i_few_part, 'all': self.i_few_all, 'hand': self.i_few_hand}[q['mode']].setChecked(True)
        part = q['mode'] == 'part'
        self.i_few_at.setVisible(part)
        if part:
            self.i_few_at.blockSignals(True)
            self.i_few_at.setRange(0, n - PART)
            self.i_few_at.setPageStep(PART)
            self.i_few_at.setValue(q['at'])
            self.i_few_at.blockSignals(False)
            a, b = (q['frames'][i][1] for i in (q['at'], q['at'] + PART - 1))
            self.i_few_when.setText(tr('Chụp từ {a} đến {b}').format(a=f'{a:%H:%M}', b=f'{b:%H:%M}') if a and b else
                                    tr('Tấm {a} đến {b}').format(a=q['at'] + 1, b=q['at'] + PART))
        else:
            self.i_few_when.setText(tr('Càng nhiều tấm trời càng mịn, nhưng chỗ trời giáp đất càng nhoè.'))
        self.i_few_when.setVisible(q['long'])
        self.grid.open(q['frames'], self._few_files(q), PART)
        self._tell_seen()
        self._sync_mid()

    def _tell_seen(self):
        """how far the look at every frame is, and what it found"""
        q, g = self._few, self.grid
        if not q or self.i_few.isHidden():
            return
        done, all_ = g.progress()
        used = self._few_files(q)
        bad = sum(f in used for f in g.notes)
        if g.busy():
            text = tr('Đang soi từng tấm: {n} / {m}…').format(n=done, m=all_)
        elif bad:
            text = tr('{n} trong {m} tấm nên xem lại, app chưa bỏ tấm nào.').format(n=bad, m=len(used))
        else:
            text = tr('Đã soi hết, không thấy tấm lỗi.')
        jumps = set() if self._mosaic_import() else g.jumps          # there it is turned on purpose
        self.i_few_seen.setHidden(self.i_few_moved.tell(tr('Máy bị lệch từ {name}. Nên ghép riêng phần trước hoặc phần sau.'),
                                                        [f for f in q['files'] if f in used], jumps, self._few_picked) and not bad and not g.busy())
        self.i_few_seen.setText(text)
        self.i_few_seen.setObjectName('warnNote' if bad and not g.busy() else 'note')
        self.i_few_seen.style().unpolish(self.i_few_seen)
        self.i_few_seen.style().polish(self.i_few_seen)

    # ---------- the grid in the middle
    def _grid_on(self):
        return bool(self._few) and self.rail.current == 1 and self._phase() == 'ready' and not self.i_few.isHidden() and self._grid_wish

    def _open_grid(self):
        self._grid_wish = True
        self._sync_mid()
        self.grid.go_used()
        self.grid.view.setFocus()

    def _leave_grid(self):
        self._grid_wish = False
        self._sync_mid()
        self.viewer.setFocus()
