"""Check of "Xoá dự án": python -s gate/gui_delete.py <new folder> [window]
Only on small made-up projects in the new folder. The bin is a stand-in folder, except for one project with 'window',
which goes to the real Recycle Bin."""
import json, os, shutil, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ['ASTRO_LANG'] = 'vi'
WINDOW = 'window' in sys.argv
if not WINDOW:
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
from PyQt6.QtCore import QFile, QTimer
from PyQt6.QtWidgets import QApplication, QMessageBox
from astrostudio import project
from astrostudio.gui import app as A, theme

sys.stdout.reconfigure(encoding='utf-8')
out = Path(sys.argv[1]).resolve(); out.mkdir(parents=True)
binned = out / 'bin'; binned.mkdir()
recent, bad = [], []
A.QSettings = lambda *_: type('Q', (), {'value': lambda s, k, d=None, **_: list(recent) if k == 'recent' else d, 'setValue': lambda *_: None})()
A.remember_project = lambda *_: None


class Bin:
    @staticmethod
    def moveToTrash(p):
        try:
            shutil.move(p, binned / f'{len(list(binned.iterdir()))}_{Path(p).name}')
            return True, ''
        except OSError:
            return False, ''


A.QFile = Bin
app = QApplication(sys.argv[:1]); theme.apply(app)
w = A.MainWindow(); w.resize(1280, 800); w.show()


def check(what, ok):
    print('ok  ' if ok else 'FAIL', what)
    if not ok:
        bad.append(what)


def pump(sec):
    t = time.time()
    while time.time() - t < sec:
        app.processEvents(); time.sleep(0.02)


def make(name, light=None, raws=0, outs=0):
    r = out / name; (r / 'cache' / '00_load').mkdir(parents=True)
    for i in range(raws):
        (r / f'IMG_{i}.NEF').write_bytes(b'raw')
    (r / 'cache' / '00_load' / 'x.fits').write_bytes(b'0' * 3_000_000)
    for i in range(outs):
        (r / 'output').mkdir(exist_ok=True); (r / 'output' / f'final_{i}.jpg').write_bytes(b'j')
    (r / 'run.log').write_text('log', encoding='utf-8')
    pl = [{'stage': 'load', 'params': {'file': (light or r / 'IMG_0.NEF').as_posix()}}, {'stage': 'finish', 'params': {}},
          {'stage': 'export', 'params': {'name': name}}]
    (r / 'project.json').write_text(json.dumps({'name': name, 'pipeline': pl, 'state': {}}), encoding='utf-8')
    recent.append(str(r))
    return r


def delete(root, yes=True, keep=True, pic=None):
    """asks for it and answers the question -> its text"""
    seen = []

    def answer():
        m = app.activeModalWidget()
        if not isinstance(m, QMessageBox):
            return QTimer.singleShot(50, answer)
        seen.append(m.text() + '\n' + m.informativeText() + '\n' + (m.checkBox().text() if m.checkBox() else ''))
        check('the safe answer is the default', m.defaultButton().text() == 'Huỷ')
        if pic:
            pump(0.3); m.grab().save(str(out / pic))
        if m.checkBox():
            m.checkBox().setChecked(keep)
        next(b for b in m.buttons() if b.text() == ('Xoá dự án' if yes else 'Huỷ')).click()
    QTimer.singleShot(50, answer)
    w.delete_project(root)
    pump(0.1)
    return seen[0] if seen else ''


a = make('trong_thu_muc_RAW', raws=3, outs=2)
b = make('dung_anh_cua_a', light=a / 'output' / 'final_0.jpg')
w.open_project(str(a)); w.rail.select(0); pump(0.5); w.grab().save(str(out / '1_page.png'))
check('the button is there with a project open', w.b_delete.isVisibleTo(w))
t = delete(None, yes=False, pic='2_question.png'); print(t)
check('cancel changes nothing', len(list(a.iterdir())) == 7 and w.proj is not None)
check('the question names the project that uses it', 'dung_anh_cua_a' in t)
delete(None)
check('raw frames and exported pictures stay', sorted(p.name for p in a.iterdir()) == ['IMG_0.NEF', 'IMG_1.NEF', 'IMG_2.NEF', 'output'])
check('the window is empty again', w.proj is None and w.rail.current == 0 and not w.b_delete.isVisibleTo(w) and w.n_bar.isHidden())
check('no longer in the list', all(w.recent.item(i).toolTip() != str(a) for i in range(w.recent.count())))
pump(0.3); w.grab().save(str(out / '3_after.png'))
for i in (0, 1, 2, 3, 5, 6):
    w.rail.select(i)                         # no page may break without a project
c = make('ca_thu_muc', light=out / 'x.nef', outs=1)
w.open_project(str(b))
delete(c, keep=False)
check('all of it: the folder goes, the open project stays open', not c.exists() and w.proj.root == b)
d = make('dang_chay', light=out / 'x.nef')
with open(d / 'run.lock', 'a+') as fh:
    project._lock(fh); check('running elsewhere: refused, no question', delete(d) == '' and (d / 'project.json').exists())
    pump(0.2)
Bin.moveToTrash = staticmethod(lambda p: (False, ''))
delete(d); check('the bin refuses: still a project, and the reason is shown', (d / 'project.json').exists() and 'Thùng rác' in w.h_status.text())
if WINDOW:
    A.QFile = QFile
    with open(d / 'cache' / '00_load' / 'x.fits', 'rb'):
        delete(d); check('real bin, a file in use: nothing lost', (d / 'cache' / '00_load' / 'x.fits').exists() and (d / 'project.json').exists())
    delete(d); check('real bin: gone from the disk', not d.exists())
print('FAILED: ' + ', '.join(bad) if bad else 'ok'); sys.stdout.flush(); os._exit(1 if bad else 0)
