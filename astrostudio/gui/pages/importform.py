"""Import page, how it is built: every widget on it from top to bottom. What the widgets do is in importing.py and start.py."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QButtonGroup, QCheckBox, QComboBox, QDoubleSpinBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
                             QMenu, QPushButton, QRadioButton, QSizePolicy, QTableWidget, QVBoxLayout, QWidget)

from .. import motion
from ..common import BadFrames, label, page, seg, settings
from ..entry import PicCard, goal_picture, role_box
from ..i18n import tr
from ..landbrush import LandBrush
from ..widgets import ElidedLabel

PLACES = 4                               # folders kept as "where photos came from lately"
# name, and what it makes
GOALS = [('Deep-sky', tr('Tinh vân, thiên hà, cụm sao')),
         (tr('Ngân Hà'), tr('Ghép nhiều tấm cùng hướng')),
         (tr('Vệt sao'), tr('Nối đường đi của sao thành vệt')),
         (tr('Ảnh đã stack'), tr('Bỏ qua bước ghép, chỉnh luôn')),
         ('Timelapse', tr('Ghép chuỗi ảnh thành video')),
         ('Pano / Mosaic', tr('Ghép nhiều hướng thành ảnh rộng'))]
JOINS = [(tr('Pano Ngân Hà'), tr('Ống góc rộng, xoay máy sau mỗi tấm')),
         (tr('Mosaic deep-sky'), tr('Ống dài, mỗi ô trời chụp nhiều tấm'))]
GOAL_ORDER = (0, 1, 5, 2, 4, 3)          # as shown, three in a row; the number of a goal is its place in GOALS
FPS = 30                                 # of a film, as the export page has it at first


class _Note(QLabel):
    """A line of text that takes no room while it says nothing. quiet(): kept to be read by the app, not shown"""

    def __init__(self, kind):
        super().__init__()
        self._on, self._hush = True, False
        self.setIndent(0)
        self.setObjectName(kind)
        self.setWordWrap(True)
        self.setVisible(True)

    def setText(self, text):
        self._hush = False
        super().setText(text)
        self.setVisible(self._on)

    def quiet(self, text):
        self._hush = True
        super().setText(text)
        self.setVisible(self._on)

    def setVisible(self, on):
        self._on = on
        super().setVisible(on and bool(self.text()) and not self._hush)


def _column(parent=None, space=12):
    v = QVBoxLayout(parent)
    v.setContentsMargins(0, 0, 0, 0)
    v.setSpacing(space)
    return v


def _bold(text):
    w = label(text)
    w.setStyleSheet('font-weight:600')
    return w


def _link(text, fn):
    b = QPushButton(text)
    b.setObjectName('link')
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.clicked.connect(fn)
    return b


class ImportFormMixin:
    def _p_import(self):
        whole = QWidget()
        whole.setObjectName('pane')
        wv = _column(whole, 0)
        sc, v = page(tr('Nhập ảnh'))
        wv.addWidget(sc, 1)
        self._unseen(whole)
        self.i_lead = label('', 'secondary', wrap=True)
        v.addWidget(self.i_lead)
        self.i_place_box = QWidget()
        pv = _column(self.i_place_box, 6)
        pv.addWidget(_bold(tr('Chỗ lấy ảnh gần đây')))
        self.i_place_btns, self._any_place = [], False
        for _ in range(PLACES):
            b = QPushButton()
            b.setStyleSheet('text-align:left')
            b.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            b.clicked.connect(lambda _=False, b=b: self.import_paths([b.toolTip()]))
            self.i_place_btns.append(b)
            pv.addWidget(b)
        v.addWidget(self.i_place_box)
        self.i_ready = QWidget()
        r = _column(self.i_ready, 14)
        for part in (self._part_found, self._part_goal, self._part_stacks, self._part_options, self._part_name, self._part_more):
            r.addWidget(part())
        v.addWidget(self.i_ready)
        v.addStretch()
        wv.addWidget(self._part_foot())
        self._set_import_mode(self.i_mode.checkedId(), rescan=False)
        return whole

    def _unseen(self, whole):
        """switches and fields the user no longer sees; the app still sets them and reads them"""
        box = QWidget(whole)
        box.hide()
        h = _column(box)
        mode = int(settings().value('import_mode', 1) or 0)
        self.i_mode_box, self.i_mode = seg([tr('Mở ảnh'), 'Stack'], checked=1 if mode != 0 else 0)
        self.i_mode.idClicked.connect(self._set_import_mode)
        self.i_path, self.i_dest = QLineEdit(), QLineEdit()
        self.i_dest.textChanged.connect(self._dest_changed)
        self.i_pano = QCheckBox('Pano')
        self.i_pano.toggled.connect(self._pano_toggled)
        self.i_trails = QCheckBox(tr('Vệt sao'))
        self.i_trails.toggled.connect(self._trails_toggled)
        self.i_timelapse = QCheckBox('Timelapse')
        self.i_timelapse.toggled.connect(self._timelapse_toggled)
        self.i_mosaic = QCheckBox('Mosaic')
        for w in (self.i_mode_box, self.i_path, self.i_dest, self.i_pano, self.i_trails, self.i_timelapse, self.i_mosaic):
            h.addWidget(w)
        self._goal_wish = None                    # a goal chosen before there is anything to judge; the next scan follows it
        self._join = None                         # the kind of 'Pano / Mosaic' chosen by hand for these frames
        self._runs = (None, [])
        self._mosaic_seen = None
        self._mosaic_busy, self._mosaic_for = False, None
        self._mosaic_moves = True                 # several fields found: the goal changes by itself, once for each scan
        self.s_infos = []

    # ---------- the page from top to bottom
    def _part_found(self):
        w = QWidget()
        v = _column(w, 6)
        row = QHBoxLayout()
        self.i_title = label('', 'headline2', wrap=True)
        self.i_title.setStyleSheet('font-size:17px;font-weight:600;padding:0')
        row.addWidget(self.i_title, 1)
        self.b_change = QPushButton(tr('Đổi ảnh…'))
        m = QMenu(self.b_change)
        m.addAction(tr('Chọn ảnh…'), self._pick_files)
        m.addAction(tr('Chọn cả thư mục…'), self._pick_folder)
        self.b_change.setMenu(m)
        row.addWidget(self.b_change, 0, Qt.AlignmentFlag.AlignTop)
        v.addLayout(row)
        self.i_sub, self.i_tip = _Note('secondary'), _Note('note')
        v.addWidget(self.i_sub)
        v.addWidget(self.i_tip)
        self.i_pick_box = QWidget()
        pv = _column(self.i_pick_box, 2)
        self.i_pick_all, self.i_pick_few = QRadioButton(), QRadioButton()
        self.i_pick_few.clicked.connect(lambda: self._pick_toggled(True))
        self.i_pick_all.clicked.connect(lambda: self._pick_toggled(False))
        pv.addWidget(self.i_pick_all)
        pv.addWidget(self.i_pick_few)
        self.i_pick_box.hide()
        v.addWidget(self.i_pick_box)
        self.b_takes = _link(tr('Chọn lượt khác'), self._other_take)
        self.b_takes.hide()
        v.addWidget(self.b_takes, 0, Qt.AlignmentFlag.AlignLeft)
        v.addSpacing(8)
        v.addWidget(self._part_howmany())
        v.addSpacing(8)
        v.addWidget(self._part_calib())
        return w

    def _part_goal(self):
        w = QWidget()
        v = _column(w, 8)
        v.addWidget(_bold(tr('Làm thành')))
        self.i_goal_now = QWidget()
        row = QHBoxLayout(self.i_goal_now)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(12)
        self.i_goal_pic = QLabel()
        row.addWidget(self.i_goal_pic)
        tv = _column(None, 2)
        self.i_goal_name, self.i_goal_how = _bold(''), label('', 'note')
        tv.addWidget(self.i_goal_name)
        tv.addWidget(self.i_goal_how)
        row.addLayout(tv, 1)
        b = QPushButton(tr('Đổi…'))
        b.setAccessibleName(tr('Đổi mục làm thành'))
        b.clicked.connect(lambda: self._open_goals(True))
        row.addWidget(b)
        v.addWidget(self.i_goal_now)
        self.i_goal_box = QWidget()
        gg = QGridLayout(self.i_goal_box)
        gg.setContentsMargins(0, 0, 0, 0)
        gg.setSpacing(8)
        self.i_goal = QButtonGroup(self.i_goal_box)
        self.i_goal_why = _Note('warnText')
        for at, i in enumerate(GOAL_ORDER):
            b = PicCard(GOALS[i][0], [GOALS[i][1]], goal_picture(i))
            b.setChecked(i == 0)
            b.refused.connect(self.i_goal_why.setText)
            self.i_goal.addButton(b, i)
            gg.addWidget(b, at // 3, at % 3, Qt.AlignmentFlag.AlignTop)
        for c in range(3):
            gg.setColumnStretch(c, 1)
        for at, i in enumerate(GOAL_ORDER):
            self.i_goal.button(i).peers = [self.i_goal.button(j) for j in GOAL_ORDER[at // 3 * 3:at // 3 * 3 + 3]]
        self.i_goal.idClicked.connect(self._goal_pressed)
        self.i_goal_box.hide()
        v.addWidget(self.i_goal_box)
        v.addWidget(self.i_goal_why)
        return w

    def _part_stacks(self):
        """stacks from any camera or night, matched by plate solve"""
        self.i_stk = QWidget()
        sv = _column(self.i_stk)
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
        for k in range(3):                               # as wide as its own words: shared out evenly the longest was cut
            self.s_frame_box.layout().setStretch(k, 0)
            self.s_frame.button(k).setStyleSheet('padding:0 12px')        # the pressed one is written bolder
        sg.addWidget(self.s_frame_box, 1, 1, Qt.AlignmentFlag.AlignLeft)
        sg.addWidget(label(tr('Mosaic mở rộng khung cho đủ mọi ô. Ảnh mốc giữ nguyên khung của ảnh đó. Độ sáng và màu luôn theo ảnh mốc.'), 'caption', wrap=True), 2, 1)
        sg.setColumnStretch(1, 1)
        sv.addLayout(sg)
        self.i_stk.hide()
        return self.i_stk

    def _part_options(self):
        """what this goal needs to know; everything else on it is hidden"""
        w = QWidget()
        v = _column(w, 8)
        self.i_join_box = QWidget()                      # the two kinds of 'Pano / Mosaic'
        jv = _column(self.i_join_box, 2)
        self.i_join = QButtonGroup(self.i_join_box)
        for i, (name, what) in enumerate(JOINS):
            b = QRadioButton(name)
            b.setAccessibleDescription(what)
            self.i_join.addButton(b, i)
            jv.addWidget(b)
            t = label(what, 'note', wrap=True)
            t.setContentsMargins(24, 0, 0, 4)
            jv.addWidget(t)
        self.i_join.idClicked.connect(self._set_join)
        self.i_join_box.hide()
        v.addWidget(self.i_join_box)
        self.i_pano_help = label('', 'note', wrap=True)
        v.addWidget(self.i_pano_help)
        self.i_land = LandBrush(self.viewer, self.models)
        self.i_land.changed.connect(self._land_import_changed)
        self.i_land.settled.connect(self._land_settled)
        v.addWidget(self.i_land)
        self.i_clean = QCheckBox(tr('Xoá vệt vệ tinh, máy bay'))
        self.i_clean.setChecked(True)
        v.addWidget(self.i_clean)
        self.i_trails_help, self.i_tl_help = label('', 'note', wrap=True), label('', 'note', wrap=True)
        v.addWidget(self.i_trails_help)
        v.addWidget(self.i_tl_help)
        self.i_run_lbl = _bold(tr('Chuỗi ảnh'))
        self.i_run = QComboBox()
        self.i_run.setAccessibleName(tr('Chuỗi ảnh'))
        self.i_run.setToolTip(tr('Tách ở chỗ ngừng chụp, vì máy có thể đã xoay hướng khác'))
        self.i_run.currentIndexChanged.connect(lambda _: self._update_estimate())
        v.addWidget(self.i_run_lbl)
        v.addWidget(self.i_run)
        for x in self._part_moved():
            v.addWidget(x)
        self.i_preset_lbl = _bold(tr('Loại ảnh'))
        self.i_preset = QComboBox()
        self.i_preset.setAccessibleName(tr('Loại ảnh'))
        self.i_preset.addItem(tr('Tinh vân, thiên hà'))          # _offer_mw adds the other one; alone it is not shown
        self._galaxy = False
        self.i_preset.currentIndexChanged.connect(lambda *_: self._stacks_ui())
        v.addWidget(self.i_preset_lbl)
        v.addWidget(self.i_preset)
        self.i_flat = motion.Switch(tr('Lúc stack đã dùng flat'))
        self.i_flat.toggled.connect(lambda _: self._say_flat())
        self.i_flat_note = label('', 'note', wrap=True)
        v.addWidget(self.i_flat)
        v.addWidget(self.i_flat_note)
        self.i_target_lbl = _bold(tr('Đang chụp gì?'))
        self.i_target = QLineEdit()
        self.i_target.setAccessibleName(tr('Đang chụp gì?'))
        self.i_target.setPlaceholderText(tr('vd. M42, Andromeda, NGC 7000'))
        self.i_target.textChanged.connect(self._target_changed)
        self.i_target_hint = label('', 'note', wrap=True)
        for x in (self.i_target_lbl, self.i_target, self.i_target_hint):
            v.addWidget(x)
        self.i_mosaic_help = label('', 'note', wrap=True)
        v.addWidget(self.i_mosaic_help)
        self.i_bad = BadFrames()
        self.i_bad.help.setText(tr('Có ánh sáng lạ, ví dụ đèn rọi vào ống kính. Tích tấm muốn bỏ.'))
        self.i_bad.looked.connect(self._show_bad)
        v.addWidget(self.i_bad)
        self.i_failed = QCheckBox(tr('Dùng cả khung Dwarf đánh dấu "failed"'))
        self.i_failed.setChecked(True)
        self.i_failed.toggled.connect(lambda _: self._tell_ready())
        v.addWidget(self.i_failed)
        self.i_need = _column()                          # the focal length comes up here when the app cannot do without
        v.addLayout(self.i_need)
        for x in (self.i_pano_help, self.i_land, self.i_clean, self.i_trails_help, self.i_tl_help, self.i_run_lbl, self.i_run, self.i_preset_lbl,
                  self.i_preset, self.i_flat, self.i_flat_note, self.i_mosaic_help, self.i_failed):
            x.hide()
        return w

    def _part_name(self):
        w = QWidget()
        v = _column(w, 6)
        lab = _bold(tr('Tên dự án'))
        self.i_name = QLineEdit()
        self.i_name.textEdited.connect(self._name_typed)
        lab.setBuddy(self.i_name)
        v.addWidget(lab)
        v.addWidget(self.i_name)
        row = QHBoxLayout()
        self.i_name_err = _Note('errText')
        row.addWidget(self.i_name_err, 1)
        self.b_that = QPushButton(tr('Mở dự án đó'))
        self.b_that.clicked.connect(lambda: self.open_project(self.i_dest.text().strip()))
        self.b_that.hide()
        row.addWidget(self.b_that)
        v.addLayout(row)
        self.i_name_note = _Note('note')
        v.addWidget(self.i_name_note)
        row = QHBoxLayout()
        self.i_where = ElidedLabel('', 'note')
        row.addWidget(self.i_where, 1)
        row.addWidget(_link(tr('Đổi nơi lưu…'), self._pick_dest))
        v.addLayout(row)
        return w

    def _part_more(self):
        w = QWidget()
        v = _column(w, 10)
        self.b_fold = QPushButton()
        self.b_fold.setObjectName('fold')
        self.b_fold.setCheckable(True)
        self.b_fold.setMinimumHeight(28)
        self.b_fold.clicked.connect(self._fold)
        v.addWidget(self.b_fold)
        self.i_more = QWidget()
        m = _column(self.i_more, 10)
        self.i_table = QTableWidget(0, 4)
        self.i_table.verticalHeader().hide()
        self.i_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.i_table.itemChanged.connect(lambda *_: self._update_estimate())
        m.addWidget(self.i_table)
        self.i_est = _Note('note')
        m.addWidget(self.i_est)

        def field(name, box, tip):
            row = QWidget()
            h = QHBoxLayout(row)
            h.setContentsMargins(0, 0, 0, 0)
            lab = label(name)
            lab.setBuddy(box)
            box.setSpecialValueText(tr('chưa biết'))
            box.setToolTip(tip)
            box.setAccessibleName(name)
            h.addWidget(lab, 1)
            h.addWidget(box, 1)
            return row, lab
        self.i_pix, self.i_focal = QDoubleSpinBox(), QDoubleSpinBox()
        self.i_pix.setRange(0, 20)
        self.i_pix.setDecimals(2)
        self.i_pix.setSuffix(' µm')
        self.i_focal.setRange(0, 5000)
        self.i_focal.setDecimals(0)
        self.i_focal.setSuffix(' mm')
        self.i_pix_row, self.i_pix_label = field(tr('Kích thước pixel'), self.i_pix, tr('Để định vị sao. Máy phổ biến thì tự điền'))
        self.i_focal_row, self.i_focal_lbl = field(tr('Tiêu cự'), self.i_focal, tr(
            'Không biết thì để trống, trừ khi ghép pano'))
        m.addWidget(self.i_pix_row)
        self.i_spare = _column()
        self.i_spare.addWidget(self.i_focal_row)
        m.addLayout(self.i_spare)
        self.b_more = QPushButton(tr('Thêm ảnh đã stack để ghép…'))
        self.b_more.setToolTip(tr('Ghép thêm ảnh từ máy, ống kính hay đêm khác'))
        self.b_more.clicked.connect(self._add_stacks)
        m.addWidget(self.b_more, 0, Qt.AlignmentFlag.AlignLeft)
        self.b_only = QPushButton(tr('Chỉ tạo, chưa chạy'))
        self.b_only.clicked.connect(self._create_only)
        m.addWidget(self.b_only, 0, Qt.AlignmentFlag.AlignLeft)
        v.addWidget(self.i_more)
        self._fold(False)
        return w

    def _part_foot(self):
        w = self.i_foot = QFrame()
        w.setObjectName('footer')
        v = QVBoxLayout(w)
        v.setContentsMargins(16, 10, 16, 12)
        v.setSpacing(8)
        self.i_status = _Note('warnText')
        v.addWidget(self.i_status)
        self.i_take_row = QWidget()
        t = _column(self.i_take_row, 8)
        self.i_take_lbl = label('', 'secondary', wrap=True)
        t.addWidget(self.i_take_lbl)
        self.i_take_kind = QWidget()
        k = QHBoxLayout(self.i_take_kind)
        k.setContentsMargins(0, 0, 0, 0)
        k.setSpacing(8)
        k.addWidget(label(tr('Đây là')))
        self.i_take_role = role_box('light', lambda role: self._cast([f for i in self._take_on for f in self._takes['takes'][i]['files']], role))
        k.addWidget(self.i_take_role)
        k.addStretch(1)
        t.addWidget(self.i_take_kind)
        self.b_take = QPushButton(tr('Dùng lượt này'))
        self.b_take.setObjectName('primary')
        self.b_take.setMinimumHeight(32)
        self.b_take.clicked.connect(self._use_take)
        t.addWidget(self.b_take, 0, Qt.AlignmentFlag.AlignLeft)
        v.addWidget(self.i_take_row)
        self.i_go_row = QWidget()
        h = QHBoxLayout(self.i_go_row)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(10)
        self.i_short = label('', 'secondary', wrap=True)
        self.i_short.ensurePolished()
        self.i_short.setMinimumHeight(2 * self.i_short.fontMetrics().lineSpacing() + 2)       # the bar must not move when it changes
        h.addWidget(self.i_short, 1)
        self.i_spin = motion.Spinner(18)
        self.i_spin.hide()
        h.addWidget(self.i_spin)
        self.b_create = QPushButton(tr('Tạo và chạy'))
        self.b_create.setObjectName('primary')
        self.b_create.setMinimumHeight(32)
        self.b_create.clicked.connect(self._create_and_run)
        h.addWidget(self.b_create)
        v.addWidget(self.i_go_row)
        self._can_create(False)
        return w

    def _say_flat(self):
        self.i_flat_note.setText(tr('Nền trời giữ nguyên.') if self.i_flat.isChecked() else
                                 tr('App tự san nền và bù tối góc.'))

    def _can_create(self, on):
        self._creatable = on
        self.b_create.setEnabled(on and self._phase() == 'ready')
        self._foot_state()
