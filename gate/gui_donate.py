"""Donate button at the foot of the step column, its Help menu entry and the About box.
Usage: python -s gate/gui_donate.py <vi|en> <out dir>      (offscreen; opens no browser, no project)"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
lang, out = sys.argv[1], Path(sys.argv[2])
os.environ.update(ASTRO_LANG=lang, QT_QPA_PLATFORM='offscreen')
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
sys.stdout.reconfigure(encoding='utf-8')
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PyQt6.QtCore import QEvent, QPointF, Qt  # noqa: E402
from PyQt6.QtGui import QEnterEvent  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication, QLabel  # noqa: E402

from astrostudio.gui import app as A, donate as D, theme  # noqa: E402
from astrostudio.gui.i18n import tr  # noqa: E402

out.mkdir(parents=True, exist_ok=True)
A.QSettings = lambda *_: type('Q', (), {'value': lambda s, k, d=None, **_: d, 'setValue': lambda *_: None, 'sync': lambda *_: None})()
A.remember_project = lambda *_: None
about, bad = [], []
app = QApplication(sys.argv[:1])
theme.FONT = 'Segoe UI'
theme.font.__defaults__ = (*theme.font.__defaults__[:2], 'Segoe UI')
theme.apply(app)


def check(name, ok, note=''):
    print('ok  ' if ok else 'FAIL', name, note, flush=True)
    if not ok:
        bad.append(name)


def window(bank, url=''):
    D.BANK, D.URL = bank, url
    w = A.MainWindow()
    w.resize(1440, 900)
    w.show()
    QTest.qWait(300)
    return w


def in_menu(w):
    return [a for m in w.menuBar().actions() for a in m.menu().actions() if a.text() == tr('Ủng hộ tác giả…')]


def show_about(w, name):
    def grab(m):
        m.show()
        QTest.qWait(100)
        m.grab().save(str(out / f'{lang}_{name}.png'))
        about.append(' '.join(x.text() for x in m.findChildren(QLabel)))
        m.hide()
    from astrostudio.gui.about import About
    old, About.exec = About.exec, grab
    try:
        w.about()
    finally:
        About.exec = old
    return about[-1]


own = D.BANK
check('account in the app is complete', own is None or (len(own['bin']) == 6 and own['account'].isascii() and own['account'].isalnum() and len(own['account']) <= 19 and own['bank']))
w = window(None)
check('nothing set: no button, no menu entry', w.rail.donate is None and not in_menu(w))
check('nothing set: About thanks Siril', 'https://siril.org' in show_about(w, 'about_nothing_set'))
w.close()

check('CRC of the standard test text', D.crc16('123456789') == '29B1')
FAKE = {'bin': '970423', 'bank': 'TPBank', 'account': '0000000000'}
opened = []
D.QDesktopServices = type('S', (), {'openUrl': staticmethod(lambda u: opened.append(u.toString()) or True)})


def fields(s):
    d = {}
    while s:
        n = int(s[2:4])
        d[s[:2]], s = s[4:4 + n], s[4 + n:]
    return d


def read_code(w):
    """the code as a phone sees it: from a picture of the whole window"""
    f = out / f'{lang}_card.png'
    w.grab().save(str(f))
    return cv2.QRCodeDetector().detectAndDecode(cv2.imdecode(np.fromfile(f, np.uint8), 1))[0]


w = window(FAKE)
b, r, c = w.rail.donate, w.rail, w.donate_card
check('button at the foot, 44 px high, below every step', b.isVisible() and b.height() == 44 and r.height() - b.geometry().bottom() <= 10
      and b.y() > r._row(len(r.order) - 1).bottom())
check('text fits', b.fontMetrics().horizontalAdvance(b.text()) <= b.width() - 20, b.text())
check('card hidden at first', c.isHidden())
w.grab().save(str(out / f'{lang}_wide.png'))
step = r.current
QApplication.sendEvent(b, QEnterEvent(QPointF(5, 5), QPointF(5, 5), QPointF(5, 5)))
check('no flash when the mouse only passes', c.isHidden())
QTest.qWait(400)
check('hover shows the card inside the window', c.isVisible() and w.rect().contains(c.geometry()), str(c.geometry().getRect()))
q = next(x for x in c.findChildren(QLabel) if not x.pixmap().isNull())
check('QR code whole, white edge included', q.pixmap().deviceIndependentSize().toSize() == q.size() and q.width() == q.height(), str(q.size()))
cut = [x.text() for x in c.findChildren(QLabel) if x.text() and x.height() < x.heightForWidth(x.width())]
check('no text cut in the card', not cut, str(cut))
code = read_code(w)
d = fields(code)
to = fields(d.get('38', ''))
check('QR code reads back from the screen', code == D.vietqr(FAKE['bin'], FAKE['account'], D.MEMO), code)
check('QR code: bank, account, dong, note, CRC', fields(to['01']) == {'00': FAKE['bin'], '01': FAKE['account']} and to['02'] == 'QRIBFTTA'
      and d['53'] == '704' and '54' not in d and fields(d['62'])['08'] == D.MEMO and D.crc16(code[:-4]) == code[-4:])
c._over = lambda _w: False                       # the pointer of the person at this computer does not count
QApplication.sendEvent(b, QEvent(QEvent.Type.Leave))
QTest.qWait(3000)
check('still there 3 s after the pointer left', c.isVisible())
for _ in range(120):                              # gone at 5 s on a quiet computer
    if c.isHidden():
        break
    QTest.qWait(50)
check('leaving hides it', c.isHidden())
QTest.mouseClick(b, Qt.MouseButton.LeftButton)
QApplication.sendEvent(b, QEvent(QEvent.Type.Leave))
QTest.qWait(6500)
check('a click keeps it open and leaves the step', c.isVisible() and r.current == step)
QTest.mouseClick(c.b_copy, Qt.MouseButton.LeftButton)          # offscreen: a clipboard of its own
check('copy gives the account number', QApplication.clipboard().text() == FAKE['account'])
QTest.keyClick(w, Qt.Key.Key_Escape)
check('Esc closes', c.isHidden())
b.setFocus()
QTest.keyClick(b, Qt.Key.Key_Space)
check('keyboard opens', c.isVisible())
QTest.mouseClick(w.viewer, Qt.MouseButton.LeftButton)
check('a click elsewhere closes', c.isHidden())
in_menu(w)[0].trigger()
check('menu entry opens it', c.isVisible())
c.close_card()
show_about(w, 'about')
w._toggle_rail_compact()
QTest.qWait(100)
check('narrow column: heart only, named for screen readers', b.text() == '♡' and b.isVisible() and b.width() >= 40
      and b.accessibleName() == tr('Ủng hộ tác giả'))
c.open()
w.grab().save(str(out / f'{lang}_compact.png'))
c.close_card()
w._toggle_rail_compact()
w.resize(960, 600)
QTest.qWait(100)
for order in ((0, 1, 3, 5, 6), (0, 1, 3, 2, 5, 6)):
    r.set_order(order)
    check(f'smallest window, {len(order)} steps: never over a step', not b.isVisible() or b.y() >= r._row(len(order) - 1).bottom() + 8)
c.open()
check('smallest window: card fits', w.rect().contains(c.geometry()), str(c.geometry().getRect()))
w.grab().save(str(out / f'{lang}_small.png'))
c.close_card()
r.resize(r.width(), 340)
check('column too low: button gives way', not b.isVisible())
w.close()

w = window(FAKE, 'https://example.invalid/donate')
w.donate_card.open(pin=True)
QTest.qWait(100)
QTest.mouseClick(w.donate_card.b_link, Qt.MouseButton.LeftButton)
check('link for people abroad opens the page', opened == ['https://example.invalid/donate'])
check('card with both fits', w.rect().contains(w.donate_card.geometry()))
w.grab().save(str(out / f'{lang}_both.png'))
w.close()
print('FAILED: ' + ', '.join(bad) if bad else 'all passed')
sys.exit(bool(bad))
