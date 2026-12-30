"""Import page: open stacked image(s) or scan a folder of camera/Dwarf/Seestar RAW frames."""
import re
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QButtonGroup, QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFrame, QGridLayout,
                             QHBoxLayout, QHeaderView, QLabel, QLineEdit, QPushButton, QSizePolicy, QTableWidget,
                             QTableWidgetItem, QVBoxLayout, QWidget)

from ... import presets, raw, scan
from ...project import Project
from ..common import (BadFrames, Worker, _dur, _fits_thumb, _plain_error, _solve_state, label, load_qimage, page, seg, settings)
from ..i18n import engine_text, tr
from ..landbrush import LandBrush, first_look
from ..widgets import to_qimage
from .finish import MW_NAME


# name, what it is for (tooltip), help under the buttons
GOALS = [('Deep-sky', tr('Tinh vân, thiên hà, cụm sao: nhiều ảnh thô chụp cùng một vùng trời'),
          tr('Thư mục ảnh RAW của máy ảnh. Thư mục con lights / darks / flats / bias được nhận tự động; app nhận sai '
             'thì đổi loại của nhóm đó. Dwarf 3, Seestar và ảnh TIF cũng dùng được.')),
         (tr('Ngân Hà'), tr('Nhiều ảnh góc rộng cùng một hướng, stack cho sạch nhiễu'),
          tr('Thư mục ảnh chụp Dải Ngân Hà bằng ống góc rộng, tất cả cùng một hướng. App stack theo sao để giảm nhiễu.')),
         (tr('Vệt sao'), tr('Nhiều ảnh chụp liên tục, máy đứng yên một hướng'),
          tr('Thư mục ảnh RAW chụp liên tục, máy đứng yên. App nối đường đi của các ngôi sao thành vệt dài.')),
         (tr('Ảnh đã stack'), tr('Mở một ảnh (FITS, TIFF, RAW) hoặc ghép nhiều FITS'),
          tr('Ảnh FITS hoặc TIFF đã stack sẵn (từ Siril, DSS, PixInsight…), hoặc một file RAW đơn của máy ảnh. App bỏ qua bước stack, '
             'bắt đầu từ gỡ nền. Chọn nhiều FITS, khác máy hay khác đêm cũng được, thì app ghép chúng theo vị trí sao. File gốc không bị sửa.')),
         ('Timelapse', tr('Chuỗi ảnh chụp liên tục ghép thành video MP4 mượt'),
          tr('Thư mục ảnh RAW (hoặc JPG/TIF) chụp liên tục. App tự khử nhấp nháy, hỗ trợ chuyển ngày/đêm (Holy Grail), '
             'vệt sao chổi và lia khung hình mượt ra video MP4.')),
         ('Pano / Mosaic', tr('Nhiều khung khác hướng ghép thành một ảnh rộng'), '')]       # its help is in JOINS
JOINS = [(tr('Pano Ngân Hà'), tr('Ống góc rộng, xoay máy sau mỗi tấm. Có mặt đất cũng được'),
          tr('Thư mục ảnh RAW chụp nhiều khung cạnh nhau, máy trên chân cố định và xoay dần. App ghép các khung thành một ảnh rộng.')),
         (tr('Mosaic deep-sky'), tr('Ống dài hoặc kính thiên văn, mỗi ô trời chụp nhiều tấm'),
          tr('Thư mục ảnh chụp nhiều ô trời cạnh nhau, mỗi ô nhiều tấm. App stack từng ô rồi ghép thành một ảnh lớn.'))]
GOAL_ORDER = (0, 1, 5, 2, 4, 3)          # as shown, three in a row; the number of a goal is its place in GOALS


class _Note(QLabel):
    """A line of text that takes no room while it says nothing"""

    def __init__(self, kind):
        super().__init__()
        self._on = True
        self.setIndent(0)
        self.setObjectName(kind)
        self.setWordWrap(True)
        self.setVisible(True)

    def setText(self, text):
        super().setText(text)
        self.setVisible(self._on)

    def setVisible(self, on):
        self._on = on
        super().setVisible(on and bool(self.text()))


class ImportPageMixin:
    def _p_import(self):
        sc, v = page(tr('Nhập ảnh'))
        mode = int(settings().value('import_mode', 1) or 0)
        self.i_mode_box, self.i_mode = seg([tr('Mở ảnh'), 'Stack'], checked=1 if mode != 0 else 0)
        for i, (b, tip) in enumerate(zip(self.i_mode.buttons(), (tr('Mở một ảnh (FITS, TIFF, RAW) hoặc ghép nhiều FITS'),
                                                                  tr('Stack thư mục ảnh thô')))):
            b.setToolTip(tip)
            b.setAccessibleName(tip)
            b.setMinimumHeight(32)
            self.i_mode_box.layout().setStretch(i, 1)          # equal-width segments across the panel
        self.i_mode.idClicked.connect(self._set_import_mode)
        self.i_mode_box.hide()                    # the goals below set it
        self._goal_wish = None                    # a goal chosen before there is anything to judge; the next scan follows it
        self.i_goal_box = QFrame()
        self.i_goal_box.setObjectName('segTrack')
        gg = QGridLayout(self.i_goal_box)
        gg.setContentsMargins(3, 3, 3, 3)
        gg.setHorizontalSpacing(2)
        gg.setVerticalSpacing(2)
        self.i_goal = QButtonGroup(self.i_goal_box)
        for at, i in enumerate(GOAL_ORDER):
            name, tip, _ = GOALS[i]
            b = QPushButton(name)
            b.setObjectName('seg')
            b.setCheckable(True)
            b.setChecked(i == 0)
            b.setToolTip(tip)
            b.setAccessibleName(name)
            b.setMinimumHeight(30)
            b.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            self.i_goal.addButton(b, i)
            gg.addWidget(b, at // 3, at % 3)
        for c in range(3):
            gg.setColumnStretch(c, 1)
        self.i_goal.idClicked.connect(self._set_goal)
        v.addWidget(self.i_goal_box)
        self.i_join_box, self.i_join = seg([j[0] for j in JOINS])        # the two kinds of 'Pano / Mosaic'
        for i, (b, j) in enumerate(zip(self.i_join.buttons(), JOINS)):
            b.setToolTip(j[1])
            b.setAccessibleName(j[0])
            b.setMinimumHeight(30)
        self.i_join.idClicked.connect(self._set_join)
        self.i_join_box.hide()
        v.addWidget(self.i_join_box)
        self._join = None                         # the kind chosen by hand for these frames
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
        self.b_scan = QPushButton(tr('Quét'))     # only for a path typed by hand: a chosen or dropped one is read at once
        self.b_scan.clicked.connect(self._scan)
        self.b_scan.hide()
        self.i_path.textEdited.connect(lambda t: self.b_scan.setVisible(bool(t.strip())))
        row.addWidget(self.b_scan)
        v.addLayout(row)
        self.i_status = _Note('secondary')
        v.addWidget(self.i_status)
        self.i_table = QTableWidget(0, 4)
        self.i_table.verticalHeader().hide()
        self.i_table.setMinimumHeight(180)
        self.i_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.i_table.itemChanged.connect(lambda *_: self._update_estimate())
        v.addWidget(self.i_table)
        self.i_est = _Note('caption')
        v.addWidget(self.i_est)
        self.i_pano = QCheckBox('Pano')           # never shown: the goal above sets it
        self.i_pano.toggled.connect(self._pano_toggled)
        self.i_pano.hide()
        v.addWidget(self.i_pano)
        self.i_pano_help = label('', 'caption', wrap=True)
        self.i_pano_help.hide()
        v.addWidget(self.i_pano_help)
        self.i_land = LandBrush(self.viewer, self.models)
        self.i_land.changed.connect(self._land_import_changed)
        self.i_land.hide()
        v.addWidget(self.i_land)
        self.i_trails = QCheckBox(tr('Ghép vệt sao'))
        self.i_trails.setToolTip(tr('Nhiều ảnh chụp liên tục, máy đứng yên một hướng. App nối đường đi của các ngôi sao thành vệt dài.'))
        self.i_trails.toggled.connect(self._trails_toggled)
        self.i_trails.hide()
        v.addWidget(self.i_trails)
        self.i_timelapse = QCheckBox('Timelapse')
        self.i_timelapse.toggled.connect(self._timelapse_toggled)
        self.i_timelapse.hide()
        v.addWidget(self.i_timelapse)
        self.i_trails_help = label(tr('Nối các ảnh Light theo giờ chụp, càng nhiều ảnh vệt càng dài. Dark và flat có thì dùng, không bắt buộc.'),
                                   'caption', wrap=True)
        self.i_trails_help.hide()
        v.addWidget(self.i_trails_help)
        self.i_tl_help = label(tr('Tự gom các ảnh chụp liên tục kể cả khi phơi sáng/ISO đổi dần (Holy Grail). Dark và flat có thì dùng, không bắt buộc.'),
                               'caption', wrap=True)
        self.i_tl_help.hide()
        v.addWidget(self.i_tl_help)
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
        self.i_mosaic = QCheckBox('Mosaic')       # never shown: 'Pano / Mosaic' above sets it
        self.i_mosaic.hide()
        v.addWidget(self.i_mosaic)
        self.i_mosaic_help = label('', 'caption', wrap=True)
        self.i_mosaic_help.hide()
        v.addWidget(self.i_mosaic_help)
        self._mosaic_seen = None
        self._mosaic_busy, self._mosaic_for = False, None
        self._mosaic_moves = True                 # several fields found: the goal changes by itself, once for each scan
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
        self.i_mw_hint = label('', 'caption', wrap=True)
        g.addWidget(self.i_mw_hint, 5, 1)
        g.addWidget(label(tr('Lưu dự án tại:')), 6, 0)
        row = QHBoxLayout()
        self.i_dest = QLineEdit()
        row.addWidget(self.i_dest, 1)
        b = QPushButton(tr('Chọn…'))
        b.setAccessibleName(tr('Chọn nơi lưu dự án'))
        b.setToolTip(tr('Chọn thư mục chứa dự án. App tạo một thư mục con mang tên dự án trong đó.'))
        b.clicked.connect(self._pick_dest)
        row.addWidget(b)
        g.addLayout(row, 6, 1)
        v.addLayout(g)
        self.b_create = QPushButton(tr('Tạo dự án'))
        self.b_create.setObjectName('primary')
        self.b_create.clicked.connect(self._create_project)
        row = QHBoxLayout()
        row.setSpacing(12)
        row.addWidget(self.b_create)
        self.i_why = label('', 'caption', wrap=True)
        row.addWidget(self.i_why, 1)
        v.addLayout(row)
        self._can_create(False)
        self.i_path.textChanged.connect(lambda _: self._can_create(self.b_create.isEnabled()))
        v.addStretch()
        self._set_import_mode(self.i_mode.checkedId(), rescan=False)
        return sc

    def _can_create(self, on):
        """the button, and beside it why it is off when nothing else on the page tells"""
        self.b_create.setEnabled(on)
        nothing = not on and self.scan_result is None and not self.i_path.text().strip()
        self.i_why.setText('' if not nothing else tr('Chọn file ảnh ở trên trước.') if self._opening() else tr('Chọn thư mục ảnh ở trên trước.'))

    # ---------- the goal: six buttons that set the older switches (mode, pano, mosaic, star trails, timelapse, kind of picture) below them
    def _goal(self):
        if self._opening():
            return 3
        if self._timelapse_import():
            return 4
        if self._trails_import():
            return 2
        return 5 if self._pano_import() or self._mosaic_import() else 1 if self._mw_import() else 0

    def _join_kind(self):
        """of 'Pano / Mosaic', the place in JOINS: what the user chose for these frames, else what they look like"""
        r = self.scan_result or {}
        if r.get('kind') == 'seestar' or r.get('tif'):
            return 1                              # a panorama is made from the RAW frames of a camera
        if self._join is not None or r.get('pano'):
            return self._join or 0
        focal = [g.get('focal') or 0 for g in r.get('groups', []) if g['role'] == 'light']
        return int(bool(self._mosaic_seen and self._mosaic_seen['mosaic']) or min(focal, default=0) > scan.PANO_LONGEST)

    def _set_join(self, k):
        self._join = k
        self._set_goal(5)

    def _show_goal(self):
        kind = (self.scan_result or {}).get('kind')
        wish = self._goal_wish if self.scan_result is None else None
        g = wish if wish is not None else self._goal()
        self.i_goal.button(g).setChecked(True)
        tif = bool((self.scan_result or {}).get('tif'))             # star trails and panoramas are made from RAW only
        for i in (0, 1, 2, 5):
            self.i_goal.button(i).setEnabled(kind != 'images' and (i == 0 or kind != 'dwarf') and (i in (0, 5) or kind != 'seestar') and not (i == 2 and tif))
        self.i_goal.button(4).setEnabled(kind not in ('dwarf', 'seestar'))
        k = self._join_kind() if self.scan_result is None else int(self._mosaic_import())
        self.i_join.button(k).setChecked(True)
        self.i_join_box.setVisible(g == 5 and kind != 'seestar' and not tif)       # those can only be a mosaic
        self.i_help.setText(JOINS[k][2] if g == 5 else GOALS[g][2])

    def _set_goal(self, g):
        p = Path(self.i_path.text().strip().strip('"') or '-')
        if (g == 3) != self._opening():
            self._goal_wish = g
            self._set_import_mode(0 if g == 3 else 1, rescan=p.is_file() if g == 3 else p.is_dir())
        elif self.scan_result is None or not self.b_scan.isEnabled():
            self._goal_wish = g
            self._stacks_ui()                     # what this goal does not need goes at once
        elif self.scan_result.get('kind') in ('camera', 'images', 'seestar'):
            self._apply_goal(g)
            if (g == 0 or self._mosaic_import()) and self._mosaic_for is not self.scan_result:      # guessed as something else at the scan
                self._look_for_mosaic(self.scan_result)
                self._stacks_ui()
        self._show_goal()

    def _apply_goal(self, g):
        """on a scanned set of camera RAW (or JPG/TIF, Seestar) frames"""
        if self.scan_result and self.scan_result.get('kind') == 'images':
            g = 4
        elif g == 2 and (self.scan_result or {}).get('tif'):
            g = 0
        mosaic = g == 5 and self._join_kind() == 1
        if mosaic:
            self._mosaic_moves = False            # from here on the goal is the user's
        self.i_timelapse.setChecked(g == 4)
        self.i_trails.setChecked(g == 2)
        self.i_pano.setChecked(g == 5 and not mosaic)
        self.i_mosaic.setChecked(mosaic)
        self._stacks_ui()
        if self.i_preset.count() > 1 and g != 4:
            self.i_preset.setCurrentIndex(1 if g == 1 else 0)
        self._stacks_ui()
        self._update_estimate()

    def _pick_dest(self):
        now = Path(self.i_dest.text().strip() or Path.home() / 'Pictures' / 'AstroStudio' / tr('Du_an'))
        up = next((x for x in now.parents if x.is_dir()), Path.home())
        d = QFileDialog.getExistingDirectory(self, tr('Chọn nơi lưu dự án'), str(up))
        if d:
            self.i_dest.setText(str(Path(d) / now.name))

    def _opening(self):
        return self.i_mode.checkedId() == 0

    def _set_import_mode(self, i, rescan=True):
        """'Mở ảnh' (0): one stacked FITS file, or several matched by plate solve. 'Stack' (1): a folder of raw frames."""
        settings().setValue('import_mode', i)
        self.i_mode.button(i).setChecked(True)
        opening = i == 0
        self.i_path.setPlaceholderText(tr('File ảnh: FITS, TIFF hoặc RAW…') if opening else tr('Thư mục ảnh…'))
        self.b_scan.setText(tr('Mở') if opening else tr('Quét'))
        self.i_table.hide()                     # nothing to list before a scan
        self.scan_result = None
        self._mosaic_busy = False               # an answer still on its way is for the old scan
        self.s_infos = []
        self._refresh_stacks()
        self._import_view = None
        self.i_table.setRowCount(0)
        self.i_status.setText('')
        self.i_est.setText('')
        self.i_failed.hide()
        self._can_create(False)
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
        pano, trails_on, tl_on = self._pano_import(), self._trails_import(), self._timelapse_import()
        self._offer_mw((opening and not many and r.get('kind') == 'linear') or (camera_set and not pano and not trails_on and not tl_on))
        mw = self._mw_import()
        self.i_mw_hint.setVisible(mw)
        self.i_mw_hint.setText(tr('Cho một ảnh góc rộng. Muốn chỉnh riêng mặt đất thì tích "Giữ tiền cảnh" rồi tô. '
                               'Không biết tiêu cự thì để trống.') if opening else
                               tr('Cho các ảnh chụp góc rộng, cùng một hướng. App stack theo sao. Có đất muốn giữ nét thì tích '
                               '"Giữ tiền cảnh".'))
        if r.get('status_mw'):
            self.i_status.setText(r['status_pano' if (pano or trails_on or tl_on) and r.get('status_pano') else 'status_mw' if mw else 'status'])
        self._show_goal()
        self.i_pano_help.setVisible(pano or mw and camera_set and bool(r.get('pano')))
        if not pano:
            self.i_pano_help.setText(tr('Các khung này chụp nhiều hướng. Muốn ghép chúng thành một ảnh rộng thì chọn Pano / Mosaic.'))
        self.i_land.setVisible(mw)
        self._enter_land_import()
        self.i_trails_help.setVisible(trails_on)
        self.i_tl_help.setVisible(tl_on)
        self.i_clean.setVisible(trails_on)
        for x in (self.i_run_lbl, self.i_run):
            x.setVisible((trails_on or tl_on) and self.i_run.count() > 0)
        many_ok = not opening and r.get('kind') in ('camera', 'seestar') and not pano and not mw and not trails_on and not tl_on
        note = self._mosaic_note() if many_ok else ''
        self.i_mosaic_help.setText(note)
        self.i_mosaic_help.setVisible(bool(note))
        self.i_bad.setVisible(many_ok and self.i_bad.list.count() > 0)
        # a pano needs no object; pixel size and focal length are asked only when the frames do not tell
        early = not opening and self.scan_result is None      # nothing read yet: only the goal chosen tells what will be asked
        for x in (self.i_target_lbl, self.i_target, self.i_target_hint):
            x.setVisible(not pano and not mw and not trails_on and not tl_on and not (early and self._goal_wish not in (None, 0)))
        for x in (self.i_preset_lbl, self.i_preset):
            x.setVisible(opening and self.i_preset.count() > 1)      # for raw frames the goal says it
        no_focal = pano and not all(gr.get('focal') for gr in r['groups'])
        pix = not many and not early and not trails_on and not tl_on and not (pano and r.get('pixel_known'))   # each stack carries its own scale in the FITS header
        self.i_pix_label.setVisible(pix)
        self.i_pix.setVisible(pix)
        self.i_focal_lbl.setVisible(opening and not many or no_focal)
        self.i_focal.setVisible(opening and not many or no_focal)
        if self._mosaic_busy:                   # only Deep-sky needs the answer; every other goal can start now
            self._can_create(self._goal() != 0)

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
        from ... import badframes
        self.i_bad.fill([])
        if r.get('kind') not in ('camera', 'seestar') or self._mw_import() or self._trails_import():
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
        from ... import badframes
        try:
            rgb = badframes.picture(bad)
        except Exception:  # noqa: BLE001 - the file is gone or the disk is unplugged
            rgb = None
        name = Path(bad['file']).name
        self._show(to_qimage(rgb / 255.0) if rgb is not None else None,
                   tr('{name} (kéo sáng để xem{p1})').format(name=name, p1=tr(", khung cam là chỗ nghi hỏng") if bad.get("box") else "") if rgb is not None
                   else tr('{name}: không mở được ảnh này').format(name=name), hist=False)

    def _look_for_mosaic(self, r):
        """do the lights show several fields? The answer turns Deep-sky into a mosaic; the goal stays the user's to change.
        The caller runs _stacks_ui after it"""
        self._mosaic_seen, self._mosaic_busy = None, False
        self.i_bad.fill([])
        if r.get('kind') not in ('camera', 'seestar') or self._goal() != 0 and not self._mosaic_import():
            return
        self._mosaic_busy, self._mosaic_for = True, r
        w = Worker(scan.find_mosaic, r['groups'], None, self.i_pix.value() or None)
        w.done.connect(lambda m, r=r: self._mosaic_found(r, m))
        w.failed.connect(lambda _e, r=r: self._mosaic_found(r, None))
        self._keep(w)

    def _mosaic_found(self, r, m):
        if r is not self.scan_result:
            return                                             # another folder was scanned meanwhile
        self._mosaic_busy, self._mosaic_seen = False, m
        self._can_create(True)
        if m and m['mosaic'] and self._mosaic_moves and self._goal() == 0:
            self._join = 1
            self._apply_goal(5)
        self._stacks_ui()
        self._look_for_bad(r)                                  # one after the other: both read every frame

    def _mosaic_note(self):
        """for Deep-sky and for a mosaic: what the look at the frames found"""
        if self._mosaic_busy:
            return tr('Đang xem ảnh chụp một hay nhiều ô trời…')
        m, on = self._mosaic_seen, self._mosaic_import()
        n = len(m['fields']) if m else 0
        t = ''
        if m and m['mosaic']:
            t = (tr('App thấy {n} ô trời cạnh nhau. Mỗi ô được stack riêng rồi ghép lại.') if on else
                 tr('App thấy {n} ô trời cạnh nhau, Deep-sky chỉ giữ một ô. Muốn ghép hết thì chọn Pano / Mosaic.')).format(n=n)
        elif m and m['unsure']:
            t = (tr('Ảnh chụp {n} hướng khác nhau. App stack từng hướng rồi ghép những ô định vị được.') if on else
                 tr('Ảnh chụp {n} hướng khác nhau nhưng app chưa định vị được. Nếu là các ô cạnh nhau thì chọn Pano / Mosaic.')).format(n=n)
        elif on:
            t = tr('App xem lại từng ảnh lúc stack. Nếu mọi ảnh chụp cùng một ô thì stack như thường.')
        if m and m['apart']:
            t += (' ' if t else '') + (tr("Có {p0} ảnh chụp vùng trời khác hẳn: "
                                       'nên tách ra thư mục riêng.').format(p0=sum(len(g['files']) for g in m['apart'])))
        return t

    def _mosaic_import(self):
        """'Stack' as a mosaic: RAW frames of a camera or a Seestar, stacked field by field."""
        return (not self._opening() and (self.scan_result or {}).get('kind') in ('camera', 'seestar') and self.i_mosaic.isChecked()
                and not (self._pano_import() or self._trails_import() or self._timelapse_import() or self._mw_import()))

    def _pano_import(self):
        """'Stack' with the pano box ticked on a set of camera RAW frames."""
        return not self._opening() and (self.scan_result or {}).get('kind') == 'camera' and self.i_pano.isChecked()

    def _trails_import(self):
        """'Stack' with the star trail box ticked on a set of camera RAW frames."""
        return not self._opening() and (self.scan_result or {}).get('kind') == 'camera' and self.i_trails.isChecked()

    def _timelapse_import(self):
        """'Stack' with timelapse active on camera RAW or JPG/TIF sequence."""
        return not self._opening() and (self.scan_result or {}).get('kind') in ('camera', 'images') and self.i_timelapse.isChecked()

    def _find_runs(self, lights, mode='trails'):
        """the runs of the frames marked as Light, the longest chosen; no list when there is only one"""
        key = (mode, tuple(lights))
        if self._runs[0] == key:
            return
        runs = scan.timelapse_runs(lights) if mode == 'timelapse' else scan.trail_runs(lights)
        self._runs = (key, runs)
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

    def _timelapse_toggled(self, on):
        r = self.scan_result or {}
        if on:
            if not self.i_pano.isChecked() and not self.i_trails.isChecked():
                self._mw_before = self._mw_import()
            self.i_pano.blockSignals(True)
            self.i_pano.setChecked(False)
            self.i_pano.blockSignals(False)
            self.i_trails.blockSignals(True)
            self.i_trails.setChecked(False)
            self.i_trails.blockSignals(False)
        if r.get('kind') in ('camera', 'images') and r.get('status_pano'):
            self.i_status.setText(r['status_pano' if on else 'status'])
        self._stacks_ui()
        self._update_estimate()

    def _trails_toggled(self, on):
        r = self.scan_result or {}
        if on:
            if not self.i_pano.isChecked() and not self.i_timelapse.isChecked():
                self._mw_before = self._mw_import()             # the kind of picture comes back when the box is cleared
            self.i_pano.setChecked(False)
            self.i_timelapse.blockSignals(True)
            self.i_timelapse.setChecked(False)
            self.i_timelapse.blockSignals(False)
        if r.get('kind') == 'camera':
            self.i_status.setText(r['status_pano' if on else 'status'])
        self._stacks_ui()
        if not on and not self.i_timelapse.isChecked() and getattr(self, '_mw_before', False) and self.i_preset.count() > 1:
            self.i_preset.setCurrentIndex(1)
        self._update_estimate()

    def _pano_toggled(self, on):
        r = self.scan_result or {}
        if on:
            self.i_trails.setChecked(False)
            self.i_timelapse.blockSignals(True)
            self.i_timelapse.setChecked(False)
            self.i_timelapse.blockSignals(False)
        if r.get('kind') == 'camera':
            self.i_status.setText(r['status_pano' if on else 'status'])      # dark / flat advice is for stacking only
        self._stacks_ui()
        if on:
            self.i_pano_help.setText(tr('Chỉ dùng các nhóm Light. Không cần dark, flat hay toạ độ GPS.'))
        self._update_estimate()

    def import_path(self, path):
        """A dropped (or given) path: a file opens as one stacked image, a folder is scanned for stacking."""
        p = Path(path)
        mode = 0 if p.is_file() and p.suffix.lower() in scan.OPEN_EXT else 1
        if self._goal_wish is not None and (self._goal_wish == 3) != (mode == 0):
            self._goal_wish = None
        self.rail.select(1)
        self.i_path.setText(str(p))
        self._set_import_mode(mode)

    def _pick_import(self):
        cur = Path(self.i_path.text().strip().strip('"') or Path.home())
        start = str(cur.parent if cur.is_file() else cur)
        if self._opening():
            from ... import camera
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
        from ...stages_wcs import describe_stack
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
        from ...stages_wcs import default_ref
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
                from ...mosaic import layout_of_stacks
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
            self._can_create(True)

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
        from ... import camera
        from ...stages_wcs import default_ref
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
        self.b_scan.hide()
        self.b_scan.setEnabled(False)
        w = Worker(self._open_job if opening else scan.scan, path)
        w.done.connect(self._scan_done)
        w.failed.connect(lambda m: (self.i_status.setText(m.split(': ', 1)[1] if m.startswith('ValueError: ')
                                                          else tr('Không đọc được: {m}').format(m=m)), self.b_scan.setEnabled(True)))
        self._keep(w)

    def _role_box(self, role):
        from ... import camera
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
            self._import_note = tr('Thư mục không có ảnh thô để stack nên app chuyển sang Ảnh đã stack. ')
            self.i_path.setText(f['file'])
            self._set_import_mode(0)
            return
        self.scan_result = r
        self._mosaic_seen, self._mosaic_busy, self._mosaic_moves = None, False, True
        self.i_mosaic.setChecked(False)
        if self._goal_wish != 5:
            self._join = None                     # chosen for the frames before these
        t = self.i_table
        t.setVisible(r['kind'] in ('camera', 'seestar', 'dwarf', 'images'))
        t.blockSignals(True)
        t.clear()
        t.setRowCount(0)
        kind = r['kind']
        self.i_failed.setVisible(kind == 'dwarf')
        if kind in ('camera', 'seestar', 'images'):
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
            if kind == 'images':
                msg = tr("Chuỗi ảnh JPG/TIF: {n} tấm.").format(n=sum(roles.values()))
                self.i_status.setText(msg)
                r['status'] = r['status_pano'] = msg
            else:
                def told(no_flat):
                    return (f"{', '.join(cams) or tr('Máy ảnh')}: {', '.join(parts)}."
                                      + (tr(' Ảnh TIF đã có màu sẵn nên app stack thẳng.') if r.get('tif') else
                                         '' if 'dark' in roles else tr(' Không có dark: app tự xoá điểm nóng.'))
                                      + ('' if 'flat' in roles else no_flat)
                                      + (tr(" Bỏ qua {p0} ảnh đã stack ({p1}"
                                         "{p2}); muốn xử lý ảnh đó thì chọn Ảnh đã stack.").format(p0=len(r['stacks']), p1=', '.join(s['name'] for s in r['stacks'][:2]), p2=', …' if len(r['stacks']) > 2 else '')
                                         if r.get('stacks') else ''))
                r['status'] = told(tr(' Không có flat: tối góc được xử lý ở bước San nền, vết bụi vẫn còn.'))
                self.i_status.setText(r['status'])
                if kind == 'camera':               # a landscape has no such step
                    r['status_mw'] = told(tr(' Không có flat: app tự bù tối góc khi tách trời và đất, vết bụi vẫn còn.'))
                r['status_pano'] = f"{', '.join(cams) or tr('Máy ảnh')}: {', '.join(parts)}."
            from ... import camera
            pix = camera.pixel_size(cams[0]) if cams else None
            self.i_pix.setValue(pix or (2.9 if kind == 'seestar' else 0))
            r['pixel_known'] = bool(pix)
            self.i_focal.setValue(0)
            self._mw_before = False
            self.i_trails.setChecked(False)
            self.i_timelapse.setChecked(kind == 'images')
            self.i_pano.setChecked(bool(r.get('pano')))
            self._pano_toggled(self.i_pano.isChecked())
            if kind == 'images':
                self.i_timelapse.setChecked(True)
                self._timelapse_toggled(True)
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
            from ... import camera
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
                msg += tr(' File không ghi số khung. Nếu đây chỉ là một khung thì nên chọn thư mục ảnh thô.')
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
            self.i_status.setText(tr('Không thấy ảnh RAW, FITS, TIF, Dwarf hay Seestar trong thư mục này.'))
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
        self._can_create(kind != 'none')
        self._stacks_ui()
        if kind == 'linear' and not tgt and 0 < (r['file']['focal'] or 0) <= scan.PANO_FOCAL and r['file']['channels'] == 3:
            self.i_preset.setCurrentIndex(1)      # a wide lens and no object: most likely a landscape
        lights = [g for g in r.get('groups') or [] if g.get('role') == 'light']
        if kind == 'camera' and not tgt and not self._pano_import() and lights and \
                all(0 < (g.get('focal') or 0) <= scan.PANO_FOCAL for g in lights):
            self.i_preset.setCurrentIndex(1)
        wish, self._goal_wish = self._goal_wish, None
        if kind == 'camera' and wish in (0, 1, 2, 4, 5) or kind == 'seestar' and wish == 5:
            self._apply_goal(wish)
        self._look_for_mosaic(r)
        self._stacks_ui()
        self._update_estimate()

    def _import_hint(self):
        return (tr('Kéo một file ảnh (FITS, TIFF, RAW), hoặc nhiều FITS để ghép, vào cửa sổ, hoặc bấm "Chọn…"') if self._opening()
                else tr('Kéo thư mục ảnh vào cửa sổ, hoặc bấm "Chọn…"'))

    def _show_import_preview(self, r):
        """Centre view of the Import screen; kept so coming back to this step shows it again."""
        self._import_view = None
        if r and r.get('kind') == 'linear':
            f, pv = r['file'], r.get('preview')
            made = pv is not None and f['type'] == 'raw' and raw.look(f['file'])[1]            # it was kept when the file was read
            how = {'raw': tr('dựng từ RAW') if made else tr('ảnh xem trước nhúng của máy'),
                   'tiff': tr('ảnh gốc') if f['stretched'] else None}.get(f['type'])
            self._import_view = (to_qimage(pv), tr("{p0} ({p1}, chưa xử lý)").format(p0=f['name'], p1=how or tr('xem nhanh, kéo sáng tự động')), pv) \
                if pv is not None else (None, tr("{p0}: không có ảnh xem trước").format(p0=f['name']), None)
        first = next((g['files'][0] for g in (r or {}).get('groups', []) if g['role'] == 'light'), None)
        if first and (r.get('kind') == 'images' or r.get('tif')):
            img = load_qimage(first)
            self._import_view = (img, tr('Ảnh đầu tiên: {p0}').format(p0=Path(first).name), None) \
                if img is not None else (None, tr('{p0}: không có ảnh xem trước').format(p0=Path(first).name), None)
        elif first and r.get('kind') != 'dwarf':
            img = first_look(first)
            own = img is not None and raw.look(first)[1]
            self._import_view = (img, (tr('Ảnh light đầu tiên: {p0} (dựng từ RAW, chưa xử lý)') if own else
                                       tr('Ảnh light đầu tiên: {p0} (ảnh xem trước của máy, chưa xử lý)')).format(p0=Path(first).name), None) \
                if img is not None else (None, tr('{p0}: không có ảnh xem trước').format(p0=Path(first).name), None)
        if self._import_view:
            self._show(self._import_view[0], self._import_view[1], rgb=self._import_view[2])
        else:
            self._show(None, self._import_hint())
        self.i_land.single = bool(r) and r.get('kind') == 'linear'
        self.i_land.reset(self._import_view[0] if self._import_view else None)

    def _enter_land_import(self):
        """the brush is on the picture only while this page, and a project that can use it, are on screen"""
        on = self.rail.current == 1 and self._mw_import() and not self._many() and bool(self.scan_result)
        if on and not self.i_land.on_screen():
            self.i_land.enter()
        elif not on:
            self.i_land.leave()

    def _land_import_changed(self):
        r = self.scan_result or {}
        if self.i_land.ready() and r.get('status'):          # the reminder to paint has done its work
            self.i_status.setText(r.get('status_mw') or r['status'])
        if self.i_land.wanted():
            return self._enter_land_import()
        if self.rail.current == 1 and self._import_view:
            self._show(self._import_view[0], self._import_view[1], rgb=self._import_view[2])

    def _target_changed(self, text):
        from ... import camera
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
        elif kind in ('camera', 'seestar', 'images'):
            gs = self._groups_with_roles()
            lights = [f for gr in gs if gr['role'] == 'light' for f in gr['files']]
            if self._timelapse_import():
                # include skipped short dawn/dusk frames in the same folder so Holy Grail sequences stay intact
                l_folders = {gr['folder'] for gr in gs if gr['role'] == 'light'}
                tl_all = [f for gr in gs if gr['role'] == 'light' or (gr['role'] == 'skip' and gr['folder'] in l_folders)
                          for f in gr['files']]
                if tl_all:
                    self._find_runs(tl_all, mode='timelapse')
                    e = scan.estimate_timelapse(self._run_files(tl_all))
                else:
                    e = None
            elif self._trails_import() and lights:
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
        if mw and not self.i_land.ready():
            self.i_status.setText(tr('Đã tích "Giữ tiền cảnh" nhưng chưa tô xong vùng đất. Tô lên ảnh, hoặc bỏ tích, rồi bấm lại.'))
            return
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
            from ... import camera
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
            elif self._timelapse_import():
                l_folders = {gr['folder'] for gr in self._groups_with_roles() if gr['role'] == 'light'}
                tl_all = [f.replace('\\', '/') for gr in self._groups_with_roles()
                          if gr['role'] == 'light' or (gr['role'] == 'skip' and gr['folder'] in l_folders)
                          for f in gr['files']]
                picked = self._run_files(tl_all)
                if len(picked) < 5:
                    self.i_status.setText(tr('Timelapse cần ít nhất 5 ảnh chụp liên tục.'))
                    return
                pl = presets.template('timelapse', lights=picked, darks=by.get('dark'), flats=by.get('flat'))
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
        if mw:
            presets.keep_land(pl, self.i_land.name())
        try:
            Project.create(dest, name, pl)
            if mw:
                self.i_land.save(Path(dest))
        except Exception as e:  # noqa: BLE001
            self.i_status.setText(tr('Không tạo được dự án: {e}').format(e=engine_text(str(e))))
            return
        self.open_project(dest)
        self.rail.select(3)
