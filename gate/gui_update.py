"""A newer version in the window: found, fetched, stopped, continued, installed; and what is said when there is none.
The site is a small server on this computer, the key one made for the test; setup itself is not started.
Usage: python -s gate/gui_update.py <vi|en> <out dir>      (offscreen; opens no browser, no project)"""
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / 'gate')]
lang, out = sys.argv[1], Path(sys.argv[2])
os.environ.update(ASTRO_LANG=lang, QT_QPA_PLATFORM='offscreen')
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
sys.stdout.reconfigure(encoding='utf-8')
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication, QLabel, QMessageBox  # noqa: E402

import update_synthetic as S  # noqa: E402
from astrostudio import __version__, updates as U  # noqa: E402
from astrostudio.gui import app as A, theme, update as G  # noqa: E402
from astrostudio.gui.i18n import tr  # noqa: E402

out.mkdir(parents=True, exist_ok=True)
STORE, bad, opened = {}, [], []
A.QSettings = lambda *_: type('Q', (), {'value': lambda s, k, d=None, **_: STORE.get(k, d), 'setValue': lambda s, k, v: STORE.update({k: v}), 'sync': lambda *_: None})()
A.remember_project = lambda *_: None
A.recent_projects = lambda: []
G.QDesktopServices = type('D', (), {'openUrl': staticmethod(lambda u: opened.append(u.toString()) or True)})
app = QApplication(sys.argv[:1])
app.setQuitOnLastWindowClosed(False)
theme.FONT = 'Segoe UI'
theme.font.__defaults__ = (*theme.font.__defaults__[:2], 'Segoe UI')
theme.apply(app)


def check(name, ok, note=''):
    print('ok  ' if ok else 'FAIL', name, '' if ok else note, flush=True)
    if not ok:
        bad.append(name)


def pump(until, sec=10):
    t = time.time()
    while time.time() - t < sec:
        app.processEvents()
        if until():
            return True
        time.sleep(0.01)
    return False


def window(size=(1440, 900)):
    w = A.MainWindow()
    w.resize(*size)
    w.show()
    QTest.qWait(200)
    return w, w.stack.widget(0).findChild(G.UpdateBox)


def shot(w, name):
    QTest.qWait(80)
    w.grab().save(str(out / f'{lang}_{name}.png'))


def cut(box):
    """texts and buttons with less room than they need"""
    QTest.qWait(80)                                   # Qt lays the box out a moment after its texts changed
    labels = [x.text()[:40] for x in box.findChildren(QLabel) if x.isVisible() and x.height() < x.heightForWidth(x.width())]
    return labels + [b.text() for b in (box.go, box.halt, box.wait) if b.isVisible() and b.width() < b.sizeHint().width()]


def entry(w, text):
    return next(a for m in w.menuBar().actions() for a in m.menu().actions() if a.text() == text)


with tempfile.TemporaryDirectory(prefix='gate_gui_up_', ignore_cleanup_errors=True) as tmp, S.Site(tmp).used_by_app() as site:
    setup = Path(tmp) / 'installed'
    setup.mkdir()
    (setup / 'unins000.exe').write_bytes(b'')
    U.BUNDLE = setup
    w, box = window()
    check('opening a window asks nobody', not site.seen and box.isHidden())
    w.updates.ask()
    pump(lambda: not w.updates.asking)
    check('asked at the start without an answer: silence', box.isHidden() and not w.h_status.text(), w.h_status.text())
    entry(w, tr('Kiểm tra bản mới…')).trigger()
    pump(lambda: not w.updates.asking)
    check('asked from the menu without an answer: said', 'studio.skyradar.vn' in w.h_status.text(), w.h_status.text())
    site.offer(__version__)
    entry(w, tr('Kiểm tra bản mới…')).trigger()
    pump(lambda: not w.updates.asking)
    check('newest already: said, with the version', __version__ in w.h_status.text() and box.isHidden(), w.h_status.text())
    shot(w, '1_newest')

    site.setup, site.slow = S.SETUP * 4, 0.02
    site.offer(S.NEXT)
    w.updates.ask()
    pump(lambda: box.isVisible())
    check('a newer version: box with number, news, size', box.isVisible() and S.NEXT in box.title.text() and all(x in box.news.text() for x in S.NOTES[lang])
          and 'MB' in box.go.text() and not U.FOLDER.exists(), box.go.text())
    check('nothing cut', not cut(box), cut(box))
    shot(w, '2_offer')
    check('on the project page the box is enough', S.NEXT not in w.h_status.text(), w.h_status.text())
    w.rail.select(1)
    w.updates.ask()
    pump(lambda: not w.updates.asking)
    check('at work on another page: one line in the header, the page stays', S.NEXT in w.h_status.text() and w.rail.current == 1, w.h_status.text())
    shot(w, '2_other_page')
    w.rail.select(0)
    box.wait.click()
    check('later: hidden', box.isHidden())
    w.rail.select(1)
    entry(w, tr('Kiểm tra bản mới…')).trigger()
    pump(lambda: box.isVisible())
    check('the menu brings it back and goes to it', box.isVisible() and w.rail.current == 0)

    box.go.click()
    pump(lambda: w.updates.part > 0.3)
    check('fetching: bar, amount, stop', box.bar.isVisible() and box.halt.isVisible() and not box.go.isVisible() and box.bar.value() > 200 and not cut(box))
    shot(w, '3_fetching')
    box.halt.click()
    pump(lambda: w.updates.job is None)
    kept = w.updates.item.fetched
    check('stopped: what came is kept', kept > 0 and box.go.text() == tr('Tải tiếp'), box.go.text())
    site.slow = 0
    box.go.click()
    pump(lambda: w.updates.ready and w.updates.job is None)
    check('continued to the end', box.go.text() == tr('Cài và mở lại') and not cut(box), box.go.text())
    shot(w, '4_ready')
    w.stars.job = object()
    box.go.click()
    check('never while something else is running', w.setup is None and w.isVisible() and w.h_status.text() == tr('App đang chạy dở việc khác. Xong rồi bấm lại để cài bản mới.'))
    w.stars.job = None
    path, whole = w.updates.item.path, w.updates.item.path.read_bytes()
    path.write_bytes(bytes(len(whole)))
    box.go.click()
    check('a damaged file: said, offered again, app stays open', w.setup is None and w.isVisible() and box.error.isVisible() and not path.exists()
          and box.go.text().startswith(tr('Tải bản mới ({p0})').split('(')[0]) and not cut(box), f'{box.error.text()} {cut(box)}')
    shot(w, '5_damaged')
    path.write_bytes(whole)
    w.updates.changed.emit()
    box.go.click()
    check('install: the app closes and hands over to setup', w.setup and w.setup[0] == str(path) and f'/LANG={lang}' in w.setup and not w.isVisible(), w.setup)

    w, box = window((960, 600))
    w.updates.ask()
    pump(lambda: box.isVisible())
    check('next start: the fetched file is still there, ready', w.updates.ready and not cut(box), cut(box))
    shot(w, '6_small')
    U.BUNDLE = None
    w.updates.changed.emit()
    box.go.click()
    check('a copied folder or the source: only the download page', opened == [U.PAGE] and w.isVisible() and not cut(box), opened)
    shot(w, '7_source')
    w.close()

    # main(): the switch in the menu, and the word after an update
    a = entry(w, tr('Tự kiểm tra bản mới khi mở app'))
    check('asking at the start is on unless turned off', a.isChecked() and G.wanted())
    a.trigger()
    check('turned off and kept', not G.wanted() and STORE['auto_update'] is False)
    STORE['auto_update'] = 'false'                    # the way Windows gives it back
    check('still off after a restart', not G.wanted())
    for was, said in (('', False), ('0.0.1', True), (__version__, False), ('99.0', False)):
        STORE['version'] = was
        w.h_status.setText('')
        A._greet_version(w)
        check(f'version before {was or "unknown"}: {"said" if said else "nothing said"}', bool(w.h_status.text()) == said and STORE['version'] == __version__)
    check('the setup file is gone after an update', not path.exists())
    texts = []
    from PyQt6.QtWidgets import QLabel
    from astrostudio.gui.about import About
    old, About.exec = About.exec, lambda d: texts.append(' '.join(x.text() for x in d.findChildren(QLabel)))
    w.about()
    About.exec = old
    check('About shows the version', __version__ in texts[0], texts)
print('FAILED: ' + ', '.join(bad) if bad else 'all passed')
sys.stdout.flush()
os._exit(bool(bad))
