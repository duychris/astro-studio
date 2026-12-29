"""The About window: what the app is, which of its parts are its own work, and whose work the rest is."""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import QDialog, QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from .. import APP_NAME, __version__
from . import donate, theme
from .common import LOGO, SLOGAN
from .i18n import tr

SOURCE = 'https://github.com/duychris/astro-studio'      # the GPL needs people to find the source from the app
SIRIL = 'https://siril.org'
OWN = (
    (tr('Ghép ảnh'), tr('Đo sao trong từng tấm, căn có bù méo ống kính, bỏ vệt máy bay, vệ tinh và số đo lạc. Tấm nào nét, ít nhiễu thì được tính nhiều hơn.')),
    (tr('Dark, flat và giải màu'), tr('Trừ dark, chia flat, vá điểm nóng, tính màu cho lưới Bayer và Fuji X-Trans.')),
    (tr('Định vị và cân màu'), tr('Nhận ra vùng trời từ hình sao dù ảnh không ghi toạ độ, đo độ méo ống kính, rồi cân màu theo sao Gaia.')),
    (tr('Gỡ nền, khử nhiễu, làm nét, tách sao'), tr('Tính từ chính ảnh của bạn, không dùng AI.')),
    (tr('Dải Ngân Hà'), tr('Trời ghép theo sao, đất ghép riêng. Vùng dải lấy theo ánh sáng thật nên mép tan dần.')),
    (tr('Pano và mosaic'), tr('Đặt từng tấm vào đúng chỗ trên bầu trời rồi mới nối, ghép xong vẫn đổi được kiểu chiếu.')),
    (tr('Star trails và timelapse'), tr('Bảy kiểu vệt vẽ lại từ một lần ghép, khử nhấp nháy, cân chỗ đổi tốc độ và ISO.')),
)
OTHERS = (
    (tr('Đọc file RAW'), 'LibRaw'),
    (tr('Thuật toán giải màu RCD'), 'Luis Sanz Rodríguez'),
    (tr('Tính toán và ảnh'), 'NumPy, SciPy, OpenCV, Astropy, Numba'),
    (tr('Giao diện và video'), 'Qt, PyQt6, FFmpeg'),
    (tr('Vị trí và màu của sao'), 'ESA Gaia'),
    (tr('Danh mục sao rút gọn, danh mục thiên thể, đường cong cảm biến'), tr('nhóm Siril')),
    (tr('Tên vật thể ghi lên ảnh'), tr('OpenNGC của Mattia Verga, CC BY-SA 4.0')),
    (tr('Model tô vùng đất, tải thêm nếu muốn'), 'SAM 2.1 (Meta)'),
)


def _text(s, name='', link=False):
    x = QLabel(s)
    x.setWordWrap(True)
    x.setObjectName(name)
    if link:
        x.setTextFormat(Qt.TextFormat.RichText)
        x.setOpenExternalLinks(True)
        x.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
    return x


class About(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr('Giới thiệu {APP_NAME}').format(APP_NAME=APP_NAME))
        self.give = False
        out = QVBoxLayout(self)
        out.setContentsMargins(0, 0, 0, 0)
        out.setSpacing(0)
        head = QHBoxLayout()
        head.setContentsMargins(24, 20, 24, 16)
        head.setSpacing(16)
        logo = QLabel()
        logo.setFixedSize(64, 64)
        r = self.devicePixelRatioF()
        pic = QPixmap(LOGO).scaled(round(64 * r), round(64 * r), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        pic.setDevicePixelRatio(r)
        logo.setPixmap(pic)
        head.addWidget(logo)
        names = QVBoxLayout()
        names.setSpacing(2)
        names.addStretch()
        names.addWidget(_text(APP_NAME, 'title'))
        names.addWidget(_text(tr('Phiên bản {v}').format(v=__version__) + ' · ' + SLOGAN, 'secondary'))
        names.addStretch()
        head.addLayout(names, 1)
        out.addLayout(head)

        page = QWidget()
        page.setObjectName('panel')
        v = QVBoxLayout(page)
        v.setContentsMargins(24, 16, 24, 20)
        v.setSpacing(4)

        def rows(title, pairs, lead=''):
            v.addWidget(_text(title, 'aboutHead'))
            if lead:
                v.addWidget(_text(lead))
            for a, b in pairs:
                v.addSpacing(8)
                v.addWidget(_text(a, 'headline2'))
                v.addWidget(_text(b, 'secondary'))
            v.addSpacing(24)

        def link(url, text):
            return f'<a style="color:{theme.C["accent"]}" href="{url}">{text}</a>'
        rows(tr('Phần Astro Studio tự viết'), OWN,
             tr('Từ bản 0.3.9 app tự làm mọi bước, từ file RAW tới ảnh cuối, không gọi phần mềm xử lý ảnh nào khác.'))
        rows(tr('Phần dùng của người khác'), OTHERS)
        v.addWidget(_text(tr('Giấy phép và lời cảm ơn'), 'aboutHead'))
        v.addWidget(_text(tr('Phần mềm miễn phí, mã nguồn mở theo giấy phép GPL-3.0 trở lên.')))
        v.addWidget(_text(tr('Mã nguồn và giấy phép của các phần đi kèm: {link}').format(
            link=link(SOURCE, 'github.com/duychris/astro-studio')), link=True))
        v.addSpacing(8)
        v.addWidget(_text(tr('Tới bản 0.3.8, phần ghép ảnh, định vị và cân màu chạy bằng {siril}. Cảm ơn nhóm Siril. Astro Studio là dự án độc lập, '
                             'không phải sản phẩm của nhóm Siril.').format(siril=link(SIRIL, 'Siril')), link=True))
        v.addStretch()
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        area.setWidget(page)
        out.addWidget(area, 1)

        foot = QHBoxLayout()
        foot.setContentsMargins(24, 12, 24, 16)
        if donate.enabled():
            b = QPushButton(tr('Ủng hộ tác giả'))
            b.setAutoDefault(False)
            b.clicked.connect(self._give)
            foot.addWidget(b)
        foot.addStretch()
        b = QPushButton(tr('Đóng'))
        b.setDefault(True)
        b.clicked.connect(self.accept)
        foot.addWidget(b)
        out.addLayout(foot)
        b.setFocus()
        high = parent.height() - 80 if parent else 640
        self.setFixedWidth(560)
        self.resize(560, max(360, min(640, high)))

    def _give(self):
        self.give = True
        self.accept()
