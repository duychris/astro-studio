"""Quay app thật cho video promo: cửa sổ mở trên màn hình, app tự làm từng bước, mỗi khung hình chụp khi app đã vẽ xong.
  python -s setup/promo/quay_app.py <cảnh: nhap | chinh | vetsao> <dự án hoặc thư mục ảnh> <ra.mp4> [thông số.json]
Dự án chỉ được chép phần nhỏ sang thư mục tạm, bản gốc không bị ghi. Thời gian chờ app tính toán được bỏ khỏi video."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
os.environ['ASTRO_LANG'] = 'vi'
sys.stdout.reconfigure(encoding='utf-8')
from PyQt6.QtCore import QPoint, QPointF, Qt  # noqa: E402
from PyQt6.QtGui import QColor, QImage, QPainter, QPen, QPolygonF  # noqa: E402
from PyQt6.QtWidgets import QApplication, QScrollArea  # noqa: E402
from astrostudio.gui import app as A, theme  # noqa: E402

scene, src, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
want = json.loads(Path(sys.argv[4]).read_text('utf-8')) if len(sys.argv) > 4 else {}
look = want.pop('_view', None)                         # [tâm x, tâm y, phần bề ngang ảnh] cần phóng vào
A.QSettings = lambda *_: type('Q', (), {'value': lambda s, k, d=None, **_: d, 'setValue': lambda *_: None})()
A.remember_project, A.recent_projects = lambda *_: None, lambda: []
ffmpeg = shutil.which('ffmpeg') or str(next(Path(os.environ['LOCALAPPDATA'], 'Microsoft/WinGet/Packages').rglob('ffmpeg.exe')))
app = QApplication(sys.argv[:1])
theme.apply(app)
w = A.MainWindow()
w.showMaximized()
tmp = tempfile.TemporaryDirectory(prefix='promo_', ignore_cleanup_errors=True)
FPS, shots, pipe, mouse, marks = 30, 0, None, [900., 600.], []


def pump(sec, until=lambda: False):
    t = time.time()
    while time.time() - t < sec and not until():
        app.processEvents()
        time.sleep(.004)
    return until()


def frame(n=1):
    """the window as it is now, with the pointer, n frames long"""
    global pipe, shots
    app.processEvents()
    img = w.grab().toImage()
    k = img.devicePixelRatio()
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    x, y = mouse
    p.setPen(QPen(QColor('#101014'), 1.2))
    p.setBrush(QColor('white'))
    p.drawPolygon(QPolygonF([QPointF(x + 1.3 * a, y + 1.3 * b) for a, b in ((0, 0), (0, 17), (4, 13.4), (6.8, 19.6), (9.5, 18.4), (6.8, 12.4), (12, 12))]))
    p.end()
    img.setDevicePixelRatio(1)
    img = img.convertToFormat(QImage.Format.Format_RGB32)
    W, H = img.width() // 2 * 2, img.height() // 2 * 2
    img = img.copy(0, 0, W, H)
    if pipe is None:
        print('khung', W, H, 'tỉ lệ', k, flush=True)
        pipe = subprocess.Popen([ffmpeg, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                                 '-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '12', str(out)], stdin=subprocess.PIPE)
    data = img.constBits().asstring(img.sizeInBytes())
    for _ in range(n):
        pipe.stdin.write(data)
    shots += n


def mark(name):
    marks.append((name, round(shots / FPS, 3)))


def spot(widget, x=None, y=None):
    p = widget.mapTo(w, QPoint(int(widget.width() / 2 if x is None else x), int(widget.height() / 2 if y is None else y)))
    return float(p.x()), float(p.y())


def go(to, n=12):
    x0, y0 = mouse
    for i in range(1, n + 1):
        t = i / n
        t = t * t * (3 - 2 * t)
        mouse[:] = x0 + (to[0] - x0) * t, y0 + (to[1] - y0) * t
        frame()


def in_sight(widget):
    p = widget.parent()
    while p is not None and not isinstance(p, QScrollArea):
        p = p.parent()
    if p is not None:
        p.ensureWidgetVisible(widget, 0, 60)
    pump(.15)


drawn = []


def picture():
    drawn.clear()
    w._debounce.stop()
    w._request_preview()
    pump(20, lambda: bool(drawn))


def drag(row, value, n=16, every=3):
    """hold the handle and pull it to value; the app draws the picture on the way"""
    in_sight(row)
    a = row.value()
    if abs(a - value) < .005:
        return
    go(spot(row.sl, row.sl._x(row.sl.value())), 9)
    for i in range(1, n + 1):
        t = i / n
        t = t * t * (3 - 2 * t)
        row.set_value(a + (value - a) * t, emit=True)
        mouse[:] = spot(row.sl, row.sl._x(row.sl.value()))
        if i % every == 0 or i == n:
            picture()
        frame()
    frame(4)


def open_copy():
    root = Path(tmp.name) / src.name
    (root / 'cache').mkdir(parents=True)
    shutil.copy(src / 'project.json', root)
    for f in [*src.glob('cache/*/*.jpg'), *src.glob('cache/*/*.png')]:
        (root / 'cache' / f.parent.name).mkdir(exist_ok=True)
        shutil.copy(f, root / 'cache' / f.parent.name)
    w.open_project(str(root))
    w.rail.select(5)
    assert pump(90, lambda: w.preview is not None and w.preview.prev is not None and getattr(w, '_last_final', None) is not None), 'không mở được bản xem trước'
    w.preview.ready.connect(lambda *_: drawn.append(1))
    if look:
        v, img = w.viewer, w.viewer.after
        x, y, part = look
        v.zoom = z = v.width() / (img.width() * part)
        v.offset = QPointF((.5 - x) * img.width() * z, (.5 - y) * img.height() * z)
        v.update()
    return w.land[w._land()]


def chinh():
    q = open_copy()
    w._defaults()
    pump(.5)
    q.view.button(0).click()
    picture()
    pump(.4)
    head = q.groups[0][0]
    mouse[:] = spot(w.viewer)
    mark('đầu')
    frame(12)
    go(spot(head.auto), 18)
    head.auto.click()
    mark('tự động')
    frame(3)
    pump(60, lambda: w._auto_job is None)
    picture()
    pump(.3)
    frame(26)
    mark('kéo tay')
    done = set()
    for tab, keys in ((0, ('exposure', 'temp', 'tint_gm', 'saturation')), (1, ('mw', 'mw_detail', 'mw_sat')), (3, ('cool', 'sky_ev')),
                      (1, tuple(k for k in want if k.startswith('mw_sat_'))), (3, tuple(k for k in want if k.startswith('bg_sat'))),
                      (2, ('ha_gain',)), (4, ('small_stars',)), (5, ('ground_sat', 'ground_shadows')), (0, ('contrast', 'highlights', 'blacks'))):
        b = q.view.button(tab)
        go(spot(b), 8)
        b.click()
        pump(.2)
        frame(3)
        for k in keys:
            if k not in want:
                continue
            base = '_'.join(k.split('_')[:2])
            if base in q.hues and k != base:
                h = q.hues[base]
                h.current = k.rsplit('_', 1)[1]
                h.update()
                w._show_region(q)
                pump(.1)
            quick = k in done or tab in (4, 5) or '_sat_' in k
            drag(q.rows[k], want[k], 6 if quick else 16, 3 if quick else 2)
            done.add(k)
        mark(f'xong nhóm {tab}')
    left = set(want) - done
    assert not left, left
    go(spot(w.viewer), 14)
    pump(.5)
    frame(45)


def vetsao():
    q = open_copy()
    from astrostudio.gui.pages.finish import TRAIL_STYLES
    q.look.setCurrentIndex(0)
    w._set_look(0)
    picture()
    pump(.4)
    in_sight(q.look)
    mouse[:] = spot(q.look, q.look.width() - 18)
    for i, (key, name, _) in enumerate(TRAIL_STYLES):
        q.look.setCurrentIndex(i)
        w._set_look(i)
        picture()
        pump(.3)
        mark(name)
        frame(30)


def nhap():
    w.rail.select(1)
    w._set_import_mode(1, rescan=False)
    w._goal_wish = 1
    w._show_goal()
    pump(.5)
    mouse[:] = spot(w.viewer)
    mark('đầu')
    frame(10)
    go(spot(w.i_path), 14)
    s = str(src).replace('/', '\\')
    w.i_path.setText(s)
    pump(.2)
    frame(10)
    w._scan()
    mark('quét')
    frame(6)
    assert pump(90, lambda: w.scan_result is not None and w.b_scan.isEnabled()), w.i_status.text()
    pump(4)
    if w._goal() != 1:
        w._set_goal(1)
        pump(1)
    frame(24)
    b = w.i_land
    in_sight(b.tick)
    go(spot(b.tick, 10), 16)
    b.tick.click()
    pump(.3)
    mark('tích giữ tiền cảnh')
    frame(14)
    assert pump(90, lambda: not b._key and b.share() > 0), b.hint.text()
    pump(.5)
    mark('AI tô xong')
    frame(60)
    print('phần đất', round(b.share(), 3), b.hint.text())


code = 0
try:
    pump(1)
    {'chinh': chinh, 'vetsao': vetsao, 'nhap': nhap}[scene]()
except Exception:
    import traceback
    traceback.print_exc()
    code = 1
if pipe:
    pipe.stdin.close()
    pipe.wait()
    out.with_suffix('.json').write_text(json.dumps(marks, ensure_ascii=False), 'utf-8')
print(scene, shots, 'khung', marks, flush=True)
w.close()
pump(.5)
sys.stdout.flush()
os._exit(code)
