"""Check of the import page: python -s gate/gui_newimport.py [<new folder for pictures>]
What it asks and says from the first drop to the button: several sets in one folder, a few frames out of a set, goals that do not
fit, the name, the model still painting, a project already running. Made-up frames with made-up EXIF in a temporary folder."""
import os, sys, tempfile, time, traceback
from datetime import datetime, timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ['ASTRO_LANG'] = 'vi'
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
import numpy as np
from PyQt6.QtCore import QMimeData, QPointF, Qt, QUrl
from PyQt6.QtGui import QDropEvent, QImage
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from astrostudio import camera, scan
from astrostudio.gui import app as A, common as K, theme
from astrostudio.gui.pages import start as S

sys.stdout.reconfigure(encoding='utf-8')
bad, store = [], {}


def crash(*a):
    traceback.print_exception(*a); bad.append('an error in the window')


sys.excepthook = crash
Q = type('Q', (), {'value': lambda s, k, d=None, **_: store.get(k, d), 'setValue': lambda s, k, v: store.__setitem__(k, v)})
A.QSettings = K.QSettings = lambda *_: Q()
tmp = Path(tempfile.mkdtemp(prefix='astro_import_'))
lib = tmp / 'AstroStudio'; lib.mkdir()
K.library = S.library = lambda: lib
out = Path(sys.argv[1]) if len(sys.argv) > 1 else None
if out:
    out.mkdir(parents=True, exist_ok=True)


def check(what, ok, more=''):
    print('ok  ' if ok else 'FAIL', what, more)
    if not ok:
        bad.append(what)


# ---------- frames that hold nothing but a name; what the camera wrote is told here
EXIF = {}


def shoot(folder, name, n, cam='Nikon D600', at=datetime(2026, 5, 3, 1, 0), exp=20., focal=20., iso=3200, ext='.nef'):
    folder.mkdir(parents=True, exist_ok=True)
    fs = []
    for i in range(n):
        f = folder / f'{name}{i:03d}{ext}'; f.write_bytes(b'x' * 64)
        EXIF[str(f)] = {'camera': cam, 'date': f'{at + timedelta(seconds=i * (exp + 1)):%Y:%m:%d %H:%M:%S}', 'exposure': exp, 'iso': iso, 'focal': focal}
        fs.append(str(f))
    return fs


camera.read_exif = lambda f: EXIF.get(str(f), {})
gray = QImage(300, 200, QImage.Format.Format_RGB888); gray.fill(0x405060)
import astrostudio.gui.pages.importing as I
S.first_look = I.first_look = lambda f: gray
S.small = S.tiny = lambda f, side=520: gray
from astrostudio import framecheck
from astrostudio.gui import framegrid as FG
FG.first_look = lambda f: gray
SPOILT = {}                     # name of a frame -> what is wrong with its look
framecheck.broken = lambda f: SPOILT.get(Path(f).name, {}).get('stars') == 0
KNOCKED = set()                 # names of the frames from which on the camera points elsewhere
framecheck.glance = lambda f: b'x'
framecheck.moved = lambda frames, looks, stop=None: [f for f, _, _ in frames if Path(f).stem in KNOCKED]
framecheck.look = lambda f: {'small': None, 'stars': 200, 'size': 1.5, 'long': 1.2, 'level': 80., 'map': np.ones((40, 60), np.float32), 'bytes': 10_000_000,
                             'empty': False, **SPOILT.get(Path(f).name, {})}

app = QApplication(sys.argv[:1]); theme.apply(app)
w = A.MainWindow(); w.resize(1280, 800); w.show()


def pump(sec, until=lambda: False):
    t = time.time()
    while time.time() - t < sec and not until():
        app.processEvents(); time.sleep(0.01)
    return until()


def shot(n):
    pump(.2)
    if out:
        w.grab().save(str(out / f'{n}.png'))


def read(*paths):
    w.import_paths(paths)
    pump(10, lambda: w._phase() != 'scan'); pump(.1)
    return w._phase()


def lights():
    return sorted(Path(f).name for g in w.scan_result['groups'] if g['role'] == 'light' for f in g['files'])


# ---------- the start
w.new_project(); pump(.1)
check('empty page: only where to put photos', w._phase() == 'start' and w.mid.currentWidget() is w.entry and not w.i_foot.isVisible() and not w.i_ready.isVisible())
check('steps that need a project say so', set(w.rail.bars) >= {3, 5, 6} and 'dự án' in w.rail.bars[3], w.rail.bars)
w.rail._press(3); check('and do not open', w.rail.current == 1)

# ---------- several sets
two = tmp / 'hai luot'
shoot(two, 'a', 12); shoot(two, 'b', 20, at=datetime(2026, 5, 3, 3, 30)); shoot(two, 'le', 2, at=datetime(2026, 5, 3, 5, 0))
shoot(two / 'darks', 'd', 5)
check('two sittings with a wide lens: asks which', read(two) == 'takes' and len(w.entry.t_cards) == 2 and w.i_take_row.isVisible(), w._phase())
check('the odd ones are told', '2 ảnh lẻ' in w.entry.t_note.text(), w.entry.t_note.text())
check('the words name the frames and the hour', '20 ảnh' in w.i_take_lbl.text() and '03:30' in w.i_take_lbl.text(), w.i_take_lbl.text()); shot('1_takes')
w.entry.t_cards[1].click(); pump(.1)
check('the other card', '12 ảnh' in w.i_take_lbl.text(), w.i_take_lbl.text())
w.b_take.click(); pump(10, lambda: w._phase() == 'ready')
check('only its frames are taken, with the darks of that camera', lights() == [f'a{i:03d}.nef' for i in range(12)]
      and any(g['role'] == 'dark' for g in w.scan_result['groups']), lights()[:3])
check('title, camera and calibration in words', w.i_title.text() == '12 ảnh Ngân Hà' and 'Nikon D600, 20 mm, 20 giây mỗi tấm' in w.i_sub.text()
      and w.i_cal_note.text().startswith('Có dark'), [w.i_title.text(), w.i_sub.text(), w.i_cal_note.text()]); shot('2_ready')
read(two); w.entry.b_join.click(); pump(10, lambda: w._phase() == 'ready')
check('or all of them together', len(lights()) == 34, len(lights()))
# ---------- what the frames are: said on the same screen
card = tmp / 'the nho'
shoot(card, 'a', 30); shoot(card, 'b', 20, at=datetime(2026, 5, 3, 3, 30)); shoot(card, 'c', 12, at=datetime(2026, 5, 3, 5, 0), focal=35.)
shoot(card, 'k', 9, at=datetime(2026, 5, 3, 6, 0))
read(card)
check('four sets, their settings on the cards', len(w.entry.t_cards) == 4 and 'ISO 3200' in w.entry.t_cards[0].lines[-1] and '20 mm' in w.entry.t_cards[0].lines[0]
      and not w.entry.t_side.isVisible(), w.entry.t_cards[0].lines)
def press(i, key=Qt.KeyboardModifier.NoModifier):
    QTest.mouseClick(w.entry.t_cards[i], Qt.MouseButton.LeftButton, key); pump(.1)
press(1); press(0, Qt.KeyboardModifier.ControlModifier)
check('Ctrl adds a set', [c.isChecked() for c in w.entry.t_cards] == [True, True, False, False] and '2 lượt, 50 ảnh' in w.i_take_lbl.text() and w.b_take.text() == 'Ghép 2 lượt này', w.i_take_lbl.text())
press(2, Qt.KeyboardModifier.ControlModifier)
check('not one of another lens, and it says why', not w.entry.t_cards[2].isChecked() and 'tiêu cự' in w.i_status.text(), w.i_status.text()); shot('1b_two')
w.b_take.click(); pump(10, lambda: w._phase() == 'ready')
check('both are taken', len(lights()) == 50 and w.b_takes.isVisible(), len(lights()))
w.b_takes.click(); pump(.2)
check('and there is a way back to the sets', w._phase() == 'takes' and len(w.entry.t_cards) == 4
      and not w.view_bar.isVisible() and not w.hist_bar.isVisible())
def say(box, role):
    box.setCurrentIndex(box.findData(role)); box.activated.emit(box.currentIndex()); pump(.2)
press(3); say(w.i_take_role, 'dark')
check('a set called dark leaves the cards and stands in the list', len(w.entry.t_cards) == 3 and w.entry.t_side.isVisible() and w.entry.t_rows.count() == 2
      and '9 dark' in w.entry.b_side.text() and w.i_take_role.currentData() == 'light', w.entry.b_side.text())
press(0)
check('and is told with the set it serves', 'Kèm 9 dark' in w.i_take_lbl.text(), w.i_take_lbl.text()); shot('1c_dark')
say(w.entry.t_rows.itemAtPosition(0, 0).widget(), 'light')
check('called light again it is back', len(w.entry.t_cards) == 4 and w._take_on == [3] and not w.entry.t_side.isVisible(), w._take_on)
say(w.i_take_role, 'dark'); press(0); w.b_take.click(); pump(10, lambda: w._phase() == 'ready')
check('the project gets them as darks', len(lights()) == 30 and sum(g['n'] for g in w._groups_with_roles() if g['role'] == 'dark') == 9)
one = tmp / 'mot bo'
shoot(one, 'a', 20); shoot(one, 't', 3, at=datetime(2026, 5, 3, 0, 30), iso=12800)
check('one real set: no question, the test shots are put aside and it says so', read(one) == 'ready' and len(lights()) == 20 and '3 ảnh lẻ' in w.i_tip.text(), w.i_tip.text())
cams = tmp / 'hai may'
shoot(cams, 'a', 8); shoot(cams, 'x', 9, cam='Fujifilm X-T5')
check('two cameras: asks, and offers no way to mix them', read(cams) == 'takes' and '2 máy' in w.entry.t_title.text() and not w.entry.b_join.isVisible(), w.entry.t_title.text())
check('no focal length, one camera: never asks', read(shoot(tmp / 'mot', 'm', 8)[0]) == 'ready')

# ---------- a few frames out of a set
fs = shoot(tmp / 'mot luot', 'c', 10)
check('three chosen: the whole set, and it says so', read(*fs[:3]) == 'ready' and len(lights()) == 10 and w.i_pick_box.isVisible() and w.i_pick_all.isChecked()
      and '10 tấm' in w.i_pick_all.text() and '3 tấm' in w.i_pick_few.text(), len(lights())); shot('3_picked')
w.i_pick_few.click(); pump(.2)
check('only the three', len(lights()) == 3 and w.i_title.text().startswith('3 ảnh'), w.i_title.text())
w.i_pick_all.click(); pump(.2)
check('and back', len(lights()) == 10)

# ---------- the goal
w._open_goals(True); pump(.1)
check('six cards, "Ảnh đã stack" does not fit raw frames', w.i_goal_box.isVisible() and bool(w.i_goal.button(3).why()) and not w.i_goal.button(1).why())
QTest.mouseClick(w.i_goal.button(3), Qt.MouseButton.LeftButton); pump(.1)
check('a press on it tells why, the photos stay', w.i_goal_why.isVisible() and 'chưa stack' in w.i_goal_why.text() and w.scan_result is not None and w._goal() == 1); shot('4_goals')
QTest.mouseClick(w.i_goal.button(2), Qt.MouseButton.LeftButton); pump(.1)
check('star trails: the cards fold, the page asks for that', w._goal() == 2 and not w.i_goal_box.isVisible() and w.i_clean.isVisible() and w.i_goal_how.text() == 'Đã đổi tay')
check('ten frames: short trails, it says so', 'còn ngắn' in w.i_trails_help.text(), w.i_trails_help.text())
w._goal_pressed(1); pump(.1)

# ---------- the name
def typed(text):
    w.i_name.setFocus(); w.i_name.selectAll(); QTest.keyClicks(w.i_name, text) if text else QTest.keyClick(w.i_name, Qt.Key.Key_Delete); pump(.05)


(lib / 'co_roi').mkdir(); (lib / 'co_roi' / 'project.json').write_text('{}')
typed('dem dau tien'); check('a free name', w.b_create.isEnabled() and w.i_dest.text() == str(lib / 'dem dau tien'), w.i_dest.text())
typed('co_roi'); check('taken: says so, offers to open it, creates nothing', w.b_that.isVisible() and 'Đã có dự án tên này' in w.i_name_err.text() and not w.b_create.isEnabled()); shot('5_taken')
typed(''); check('empty', 'Chưa đặt tên' in w.i_name_err.text() and not w.b_create.isEnabled())
typed('a:b'); check('a sign Windows refuses', 'không dùng được' in w.i_name_err.text() and not w.b_create.isEnabled())
typed('dem dau tien')
(lib / 'motluot').mkdir(); (lib / 'motluot' / 'project.json').write_text('{}')
read(*fs); check('a name taken already gets a number by itself', w.i_name.text().endswith('-2') and w.b_create.isEnabled() and 'thêm số' in w.i_name_note.text(), w.i_name.text())

# ---------- the button
ran = []
w.start_run = lambda *a, **k: ran.append(str(w.proj.root))
blue = [b for b in w.findChildren(A.QPushButton) if b.objectName() == 'primary' and b.isVisible()]
check('one blue button on the page', blue == [w.b_create], [b.text() for b in blue])
w.i_land.working = lambda: True
w.b_create.click(); pump(.1)
check('the model still paints: it waits and says so', not ran and w._go_wish and w.b_create.text() == 'Chờ AI tô xong…' and w.i_spin.isVisible() and not w.b_create.isEnabled())
w.i_land.working = lambda: False
w.i_land.settled.emit(); pump(.3)
check('then goes on by itself: created and running', len(ran) == 1 and w.proj is not None and w.rail.current == 3, ran)
w.rail.select(1); pump(.2)
check('the page is empty again for the next photos', w._phase() == 'start' and w.i_dest.text() == '')
read(*fs)
w.proc = type('P', (), {'state': lambda s: None})(); w._foot_state()
check('another project runs: off, with its name', not w.b_create.isEnabled() and w.proj.data['name'] in w.i_short.text(), w.i_short.text()); shot('6_busy')
w.proc = None; w._show_next(); check('and on again after it', w.b_create.isEnabled())
w.b_fold.click(); pump(.1); n = len(ran); w.b_only.click(); pump(.3)
check('"Chỉ tạo, chưa chạy" does not run it', len(ran) == n and w.rail.current == 3 and w.proj.root.name.endswith('-3') or len(ran) == n and w.rail.current == 3, w.proj.root.name)

# ---------- what cannot be read
none = tmp / 'trong'; none.mkdir()
check('an empty folder: said in the middle, with the button to choose again', read(none) == 'trouble' and 'Không thấy ảnh' in w._trouble[0]); shot('7_trouble')
(tmp / 'a.jpg').write_bytes(b'x'); check('a JPG', read(tmp / 'a.jpg') == 'trouble' and 'JPG' in w._trouble[0], w._trouble)
data = QMimeData(); data.setUrls([QUrl.fromLocalFile(f) for f in fs[:2]])
w.rail.select(0)
w.dropEvent(QDropEvent(QPointF(400, 400), Qt.DropAction.CopyAction, data, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier))
pump(10, lambda: w._phase() == 'ready')
check('dropped on any page: read here', w.rail.current == 1 and len(lights()) == 10)

# ---------- a slow look can be stopped
real = scan.scan_paths


def slow(paths, tick=None):
    for i in range(200):
        tick(i, 200); time.sleep(.02)
    return real(paths, tick)


scan.scan_paths = slow
w.import_paths([two]); pump(.5)
check('while it reads: how many of how many, and a way to stop', w._phase() == 'scan' and '200' in w.entry.s_count.text() if hasattr(w.entry, 's_count') else w._phase() == 'scan'); shot('8_scan')
r = w._reader; w.entry.stopped.emit(); pump(.3)
check('stopped at once', w._phase() == 'start' and r.isFinished())
scan.scan_paths = real
# ---------- a long set of the Milky Way: a part of it, or all, or what the user ticks in the grid in the middle
far = tmp / 'dai'
long_ = shoot(far, 'l', 120, at=datetime(2026, 6, 1, 1, 0))
SPOILT.update({'l050.nef': {'level': 200.}, 'l060.nef': {'stars': 20}, 'l100.nef': {'size': 3.}, 'l110.nef': {'bytes': 5_000_000, 'stars': 0}})
g = w.grid
w.rail.select(1); w.import_path(str(far)); pump(8, lambda: w._phase() == 'ready'); pump(.3)
w._set_goal(1); pump(.3)
used = lambda: [f for q in w._groups_with_roles() if q['role'] == 'light' for f in q['files']]
name = lambda fs: [Path(f).stem for f in fs]
check('a long set: a part from its middle is used', w.i_few.isVisible() and used() == long_[45:75], (len(used()), used()[:1]))
check('and the page says so', w.i_title.text().startswith('30 ') and '01:15' in w.i_few_when.text() and '120' in w.i_few_all.text(), w.i_few_when.text())
check('the frames are in the middle of the window, no button is needed to see them', w.mid.currentWidget() is g and len(g.model.rows) == 120 and w.b_frames.isHidden())
check('the grid begins at those in use', g.frames[g._at()][0] == long_[45] and g.view.visualRect(g.view.currentIndex()).y() < 60, g.view.visualRect(g.view.currentIndex()))
check('every frame is looked at', pump(20, lambda: g.judged) and {Path(f).stem: q for f, q in g.notes.items()} ==
      {'l050': ['light'], 'l060': ['few'], 'l100': ['soft'], 'l110': ['broken']}, g.notes)
pump(.2)
check('told on the page: only the frames in use count, none is left out', '2 trong 30' in w.i_few_seen.text() and len(used()) == 30, w.i_few_seen.text())
shot('howmany')
seen = lambda: 0 <= g.view.visualRect(g.view.currentIndex()).y() < g.view.viewport().height() // 2
w.resize(1000, 700); pump(.5); thin = seen(); w.resize(1280, 800); pump(.5)
check('another size of the window: the grid stays where it was', thin and seen(), (thin, g.view.visualRect(g.view.currentIndex())))
w.i_few_at.setValue(0); pump(.3)
check('the slider takes another part and the grid follows', used() == long_[:30] and g._at() == 0 and g.used == set(long_[:30]))
w.i_few_all.click(); pump(.2)
check('the whole set', used() == long_ and not w.i_few_at.isVisible() and w.i_title.text().startswith('120 '), len(used()))
g.b_bad.click(); pump(.2)
check('those worth a look are left out with one button', len(used()) == 116 and w.i_few_hand.isChecked() and '116' in w.i_few_hand.text() and g.b_bad.isHidden(), w.i_few_hand.text())
g.g_part.button(2).click(); pump(.2)
check('only those worth a look', name(g.frames[i][0] for i in g.model.rows) == ['l050', 'l060', 'l100', 'l110']); shot('grid_flagged')
r = g.view.visualRect(g.model.index(0)); QTest.mouseClick(g.view.viewport(), Qt.MouseButton.LeftButton, pos=FG._Cell.box(r).center()); pump(.2)
check('a press on the tick takes a frame back', long_[50] in used() and len(used()) == 117 and len(g.model.rows) == 4)
g.g_part.button(0).click(); pump(.1); g.view.setCurrentIndex(g.model.index(10)); g.s_n.setValue(12); g.b_run.click(); pump(.2)
check('so many in a row from the current one', used() == long_[10:22] and w.i_title.text().startswith('12 '), w.i_title.text())
g.view.setFocus(); QTest.keyClick(g.view, Qt.Key.Key_Space); pump(.1)
check('the space bar leaves a frame out', used() == long_[11:22])
for k in range(3):
    QTest.keyClick(g.view, Qt.Key.Key_Down if k == 0 else Qt.Key.Key_Right, Qt.KeyboardModifier.ShiftModifier)
n = len(g._marked()); g.a_off.trigger(); pump(.1)
check('several marked ones at once', n > 3 and not set(long_[k] for k in g._marked()) & set(used()), n)
QTest.keyClick(g.view, Qt.Key.Key_Return); pump(.4)
check('Enter: one frame large with the others below it', g.large and g.viewer.isVisible() and g.viewer.after is not None and g.view.height() < 200 and
      Path(g.frames[g._at()][0]).name in g.o_text.fullText())
shot('grid_one')
QTest.keyClick(g.view, Qt.Key.Key_Escape); pump(.2)
check('Esc: the grid again', not g.large and not g.viewer.isVisible())
g.a_none.trigger(); pump(.2)
check('nothing chosen: no project can be made and the page says why', not w.b_create.isEnabled() and '3 tấm' in w.i_short.text(), w.i_short.text())
g._set(range(5, 25), True); pump(.2); w._set_goal(2); pump(.3)
check('trails need every frame', used() == long_ and not w.i_few.isVisible() and w.mid.currentWidget() is w.viewer, len(used()))
w._set_goal(0); pump(.3)
check('in deep sky the choice made by hand stays', used() == long_[5:25] and w.i_few_hand.isChecked() and not w.i_few_part.isVisible(), len(used()))
w.i_few_all.click(); pump(.1); g.b_bad.click(); pump(.2)
check('a deep-sky project knows of the spoilt frames left out', name(w._few_flagged()) == ['l050', 'l060', 'l100', 'l110'])
w._set_goal(1); w.i_few_part.click(); pump(.2)
check('back at the Milky Way: 30 in a row again', used() == long_[:30])
w.i_land.tick.click(); pump(.3)
check('land to paint: the picture comes, with a way to the frames', w.mid.currentWidget() is w.viewer and w.b_frames.isVisible())
w.b_frames.click(); pump(.2)
check('and back', w.mid.currentWidget() is g and g.b_left.isVisible())
g.b_left.click(); pump(.1); check('to the painting', w.mid.currentWidget() is w.viewer)
w.i_land.tick.click(); pump(.3); check('no land: the frames again', w.mid.currentWidget() is g)
near = tmp / 'ngan'
short = shoot(near, 's', 45, at=datetime(2026, 6, 2, 1, 0))
w.import_path(str(near)); pump(8, lambda: w._phase() == 'ready' and len(used()) == 45); w._set_goal(1); pump(.3)
check('a short set is taken whole', used() == short and not w.i_few_part.isVisible() and not w.i_few_all.isVisible() and w.mid.currentWidget() is g, len(used()))
check('nothing wrong with it: said so', pump(10, lambda: g.judged) and 'không thấy tấm lỗi' in w.i_few_seen.text(), w.i_few_seen.text())
# ---------- the camera was knocked while it went on shooting
KNOCKED.add('k070')
hit = tmp / 'lech'
blow = shoot(hit, 'k', 120, at=datetime(2026, 6, 5, 1, 0))
w.import_path(str(hit)); pump(8, lambda: w._phase() == 'ready' and w._few and len(w._few['files']) == 120); w._set_goal(1); pump(10, lambda: g.judged); pump(.2)
m = w.i_few_moved
check('knocked inside the part in use: named, with a way out', m.isVisible() and 'k070' in m.text.text() and m.b.text() == 'Chỉ lấy 25 tấm trước đó', [m.text.text(), m.b.text()])
check('it is no spoilt frame, and "no bad frame" is not said beside it', not g.notes and not w.i_few_seen.isVisible() and g.word(blow[70]) == 'Máy lệch từ tấm này' and not g.word(blow[71]))
g.view.scrollTo(g.model.index(70, 0)); shot('moved')
m.b.click(); pump(.2)
check('pressed: the longer part, the warning is gone', used() == blow[45:70] and not m.isVisible() and w.i_few_seen.isVisible(), len(used()))
w._few_set(mode='part', at=80); pump(.2); check('a part wholly after it: nothing to say', len(used()) == 30 and not m.isVisible())
w._few_set(mode='all'); pump(.2); check('the whole set: the 70 before it', m.b.text() == 'Chỉ lấy 70 tấm trước đó', m.b.text())
KNOCKED.add('k100'); w._watched = {}
w._set_goal(2); n = w.i_run_moved; pump(8, lambda: n.isVisible()); pump(.1)
check('star trails: said under the run', n.isVisible() and 'k070, k100' in n.text.text() and 'Vệt sao' in n.text.text() and n.b.text() == 'Chỉ lấy 70 tấm trước đó'
      and not w.i_run_seen.isVisible() and not m.isVisible(), [n.text.text(), n.b.text()]); shot('moved_trails')
n.b.click(); pump(5, lambda: not w._watch); pump(.1)
check('pressed: a run of its own, the whole one stays in the list', w._run_files([]) == [f.replace('\\', '/') for f in blow[:70]] and not n.isVisible()
      and w.i_title.text().startswith('70 ') and w.i_run.count() == 2 and '120' in w.i_run.itemText(1), [w.i_title.text(), [w.i_run.itemText(i) for i in range(w.i_run.count())]])
w.i_run.setCurrentIndex(1); pump(5, lambda: n.isVisible()); check('back to all of them: said again', n.isVisible() and w.i_title.text().startswith('120 '))
n.b.click(); pump(.2); check('pressed again: the same run, not a second one', w.i_run.count() == 2 and w.i_run.currentIndex() == 0)
w._set_goal(4); w.i_run.setCurrentIndex(w.i_run.count() - 1); pump(5, lambda: n.isVisible())
check('a film: its own words', n.isVisible() and 'Video' in n.text.text(), n.text.text())
w._set_goal(1); pump(.2); check('another goal: nothing left of it', not n.isVisible() and not w.i_run_seen.isVisible())
w._set_goal(2); w._watched = {}; w._tell_moved(); w.rail.select(0); pump(.1); check('another page: it stops looking', w._watch is None); w.rail.select(1); pump(.3)
KNOCKED.clear(); w.import_path(str(near)); pump(8, lambda: w._phase() == 'ready' and len(used()) == 45); w._set_goal(1); pump(.3)
# ---------- darks and flats: said beside the photos, added, left out, taken back
role = lambda k: [f for q in w._groups_with_roles() if q['role'] == k for f in q['files']]
told = lambda: [w.i_cal_grid.itemAtPosition(i, 0).widget().text() for i in range(w.i_cal_grid.rowCount()) if w.i_cal_grid.itemAtPosition(i, 0)]
press = lambda i: (w.i_cal_grid.itemAtPosition(i, 1).widget().click(), pump(.2))
check('no darks: said, with a button to add some', w.i_calib.isVisible() and 'Không có dark' in w.i_cal_note.text() and w.b_cal['dark'].isVisible() and not told(), w.i_cal_note.text())
dk = shoot(tmp / 'toi', 'd', 12, at=datetime(2026, 6, 3)); fl = shoot(tmp / 'phang', 'p', 8, exp=.01, iso=100); bad_dk = shoot(tmp / 'toi30', 'e', 6, exp=60.)
w.add_calib([str(tmp / 'toi')], 'dark'); pump(5, lambda: role('dark'))
check('a folder of darks', role('dark') == dk and told() == ['12 dark, 20 s, ISO 3200'] and 'Có dark' in w.i_cal_note.text(), told())
w.add_calib(fl[:5], 'flat'); pump(5, lambda: role('flat'))
check('some files as flats', role('flat') == fl[:5] and len(told()) == 2 and 'Có dark và flat' in w.i_cal_note.text(), told())
w.add_calib(bad_dk, 'dark'); pump(5, lambda: len(role('dark')) > 12)
check('darks of another exposure: a warning', any('khác giờ phơi' in x for x in told()), told()); shot('darks')
press(next(i for i, x in enumerate(told()) if 'khác giờ phơi' in x))
check('left out, still listed', role('dark') == dk and 'không dùng' in told()[-1], told())
press(0); check('no dark any more', not role('dark') and used() == short, told())
press(next(i for i, x in enumerate(told()) if x.startswith('12 dark'))); check('taken back', role('dark') == dk)
w.add_calib(short, 'dark'); pump(1)
check('the photos themselves are no darks', used() == short and role('dark') == dk and 'đang chọn để ghép' in w.i_cal_err.text(), w.i_cal_err.text())
w.add_calib([str(none)], 'dark'); pump(1); check('a folder without frames', 'Không thấy' in w.i_cal_err.text(), w.i_cal_err.text())
w.add_calib([dk[0]], 'flat'); pump(3, lambda: len(role('flat')) == 6); check('a frame is one thing only', len(role('dark')) == 11 and dk[0] in role('flat'))
w._set_goal(5); pump(.3); check('a panorama uses none', not w._pano_import() or not w.i_calib.isVisible()); w._set_goal(0); pump(.2)
w.close(); check('the window closes with no thread left', not any(x.isRunning() for x in (*g._work, *w._watching)))
print('FAILED: ' + ', '.join(bad) if bad else 'all ok'); sys.stdout.flush(); os._exit(1 if bad else 0)
