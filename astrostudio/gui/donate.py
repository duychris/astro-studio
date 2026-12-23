"""The donate card: a VietQR code and a few words, beside the button at the foot of the step column.

Hovering the button shows the card; it goes 5 s after the pointer left, time enough to reach for a phone. A click (or
Space, or the Help menu) keeps it open. The code is drawn here, offline.
Whatever stands in BANK is public: it is in the source and in every copy of the app."""
import cv2
import numpy as np
from PyQt6.QtCore import QEvent, Qt, QTimer, QUrl
from PyQt6.QtGui import QCursor, QDesktopServices, QImage, QPixmap
from PyQt6.QtWidgets import QApplication, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from . import i18n
from .i18n import tr

BANK = {'bin': '970423', 'bank': 'TPBank', 'account': 'duychris'}      # None = no QR code. No name here: the owner's wish
URL = ''                         # page for people outside Vietnam (GitHub Sponsors...); '' = no link
MEMO = 'UNG HO ASTRO STUDIO'     # goes into the transfer; plain capitals, every bank takes them


def enabled():
    return bool(BANK or URL)


def crc16(text):
    """CRC-16/CCITT-FALSE, the check at the end of an EMV code"""
    c = 0xFFFF
    for b in text.encode('ascii'):
        c ^= b << 8
        for _ in range(8):
            c = (c << 1 ^ 0x1021 if c & 0x8000 else c << 1) & 0xFFFF
    return f'{c:04X}'


def vietqr(bank_bin, account, memo=''):
    """VietQR transfer to an account; the giver types the amount"""
    def f(tag, v):
        return f'{tag}{len(v):02d}{v}'
    to = f('00', 'A000000727') + f('01', f('00', bank_bin) + f('01', account)) + f('02', 'QRIBFTTA')
    s = f('00', '01') + f('01', '11') + f('38', to) + f('53', '704') + f('58', 'VN') + (f('62', f('08', memo)) if memo else '') + '6304'
    return s + crc16(s)


def qr_pixmap(text, module=4):
    """module: size of one square in window pixels; drawn twice as fine for high-density screens"""
    par = cv2.QRCodeEncoder_Params()
    par.correction_level = cv2.QRCodeEncoder_CORRECT_LEVEL_M
    q = cv2.copyMakeBorder(cv2.QRCodeEncoder_create(par).encode(text), 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=255)
    q = np.ascontiguousarray(np.kron(q, np.ones((2 * module, 2 * module), np.uint8)))
    pm = QPixmap.fromImage(QImage(q.data, q.shape[1], q.shape[0], q.shape[1], QImage.Format.Format_Grayscale8).copy())
    pm.setDevicePixelRatio(2)
    return pm


class DonateCard(QFrame):
    WIDTH = 300

    def __init__(self, button, window):
        super().__init__(window)
        self.setObjectName('donateCard')
        self.setAccessibleName(tr('Ủng hộ tác giả'))
        self.button, self.pinned = button, False
        v = QVBoxLayout(self)
        v.setContentsMargins(16, 14, 16, 14)
        v.setSpacing(8)

        def text(s, name=''):
            w = QLabel(s)
            w.setObjectName(name)
            w.setWordWrap(True)
            v.addWidget(w)
            return w
        text(tr('Mời tác giả ly cà phê?'), 'donateTitle')
        text(tr('Astro Studio miễn phí và mở mã nguồn. Nếu app giúp bạn có thêm một tấm ảnh ưng ý, một ly cà phê sẽ '
                'giúp tác giả tỉnh táo làm tiếp vào những đêm mây mù.'))
        parts = [self._bank, self._link]
        for part in parts if i18n.LANG == 'vi' else parts[::-1]:         # what the reader can use comes first
            part(v, text)
        text(tr('Bao nhiêu cũng quý. Không ủng hộ cũng không sao, app vẫn đủ mọi tính năng.'), 'caption')
        self.setFixedWidth(self.WIDTH)
        self.hide()
        self._show_t, self._hide_t = QTimer(self), QTimer(self)
        for t, ms, do in ((self._show_t, 250, self.open), (self._hide_t, 5000, self._leave)):
            t.setSingleShot(True)
            t.setInterval(ms)
            t.timeout.connect(do)
        button.installEventFilter(self)

    def _bank(self, v, text):
        if not BANK:
            return
        qr = QLabel()
        pm = qr_pixmap(vietqr(BANK['bin'], BANK['account'], MEMO))
        qr.setPixmap(pm)
        qr.setFixedSize(pm.deviceIndependentSize().toSize())       # the white edge belongs to the code: phones need it
        qr.setAccessibleName(tr('Mã VietQR để chuyển khoản'))
        v.addWidget(qr, 0, Qt.AlignmentFlag.AlignHCenter)
        text(tr('Quét bằng app ngân hàng, số tiền tuỳ bạn.'), 'secondary').setAlignment(Qt.AlignmentFlag.AlignHCenter)
        row = QHBoxLayout()
        who = QLabel(f'{BANK["bank"]} · {BANK["account"]}')
        row.addWidget(who, 1)
        self.b_copy = QPushButton(tr('Chép'))
        self.b_copy.setToolTip(tr('Chép tài khoản nhận'))
        self.b_copy.clicked.connect(self._copy)
        row.addWidget(self.b_copy)
        self._copied = QTimer(self)
        self._copied.setSingleShot(True)
        self._copied.timeout.connect(lambda: self.b_copy.setText(tr('Chép')))
        v.addLayout(row)

    def _link(self, v, _text):
        if URL:
            self.b_link = QPushButton(tr('Ủng hộ từ nước ngoài…'))
            self.b_link.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(URL)))
            v.addWidget(self.b_link)

    def _copy(self):
        QApplication.clipboard().setText(BANK['account'])
        self.b_copy.setText(tr('Đã chép'))
        self._copied.start(1500)

    # ---------- showing: hover opens and closes it, a click keeps it
    def open(self, pin=False):
        self._show_t.stop()
        self._hide_t.stop()
        self.pinned = self.pinned or pin
        lay = self.layout()
        self.setFixedHeight(max(lay.heightForWidth(self.WIDTH), lay.minimumSize().height()))
        win, b = self.parentWidget(), self.button
        at = b.mapTo(win, b.rect().bottomRight())
        self.move(at.x() + 12, max(8, min(at.y(), win.height() - 8) - self.height()))
        if self.isHidden():
            QApplication.instance().installEventFilter(self)
        self.show()
        self.raise_()

    def close_card(self):
        self._show_t.stop()
        self._hide_t.stop()
        self.pinned = False
        QApplication.instance().removeEventFilter(self)
        self.button.installEventFilter(self)
        self.hide()

    def toggle(self):
        self.close_card() if self.pinned else self.open(pin=True)

    def _over(self, w):
        return w.isVisible() and w.rect().contains(w.mapFromGlobal(QCursor.pos()))

    def _leave(self):
        if not self.pinned and not self._over(self) and not self._over(self.button):
            self.close_card()

    def enterEvent(self, e):
        self._hide_t.stop()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hide_t.start()
        super().leaveEvent(e)

    def eventFilter(self, o, e):
        k = e.type()
        if o is self.button and k == QEvent.Type.Enter:
            self._hide_t.stop()
            self._show_t.start()
        elif o is self.button and k == QEvent.Type.Leave:
            self._show_t.stop()
            self._hide_t.start()
        elif self.isVisible() and k == QEvent.Type.KeyPress and e.key() == Qt.Key.Key_Escape:
            self.close_card()
            return True
        elif self.isVisible() and k == QEvent.Type.MouseButtonPress and hasattr(e, 'globalPosition'):
            p = e.globalPosition().toPoint()
            if not any(w.rect().contains(w.mapFromGlobal(p)) for w in (self, self.button)):
                self.close_card()                        # the click still does what it was meant to
        return False
