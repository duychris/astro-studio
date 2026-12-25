"""Painting a region on the finish page: the land of a timelapse or star trails, and single deep-sky objects with sliders of their own.
  python -s gate/gui_areas.py <folder for pictures> [vi|en] [deep-sky project] [timelapse or trails project]
Without projects small made-up ones are used and a stand-in answers for the AI model. With them (finished projects, only read)
the model on this computer is asked, when there is one."""
import json, os, sys, tempfile, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'gate'), str(ROOT)]
os.environ['ASTRO_LANG'] = LANG = sys.argv[2] if len(sys.argv) > 2 else 'vi'
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
sys.stdout.reconfigure(encoding='utf-8')
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from astropy.io import fits  # noqa: E402
from PyQt6.QtCore import QPoint, Qt  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402
from astrostudio import areas, camera, landai, presets, skymask, stages  # noqa: E402,F401
from astrostudio.gui import app as A, theme  # noqa: E402
from astrostudio.imageio import write_fits_rgb  # noqa: E402
from astrostudio.project import Project  # noqa: E402

out, real = Path(sys.argv[1]), sys.argv[3:5]
out.mkdir(parents=True, exist_ok=True)
fails = []
A.QSettings = lambda *_: type('Q', (), {'value': lambda s, k, d=None, **_: d, 'setValue': lambda *_: None})()
A.remember_project, A.recent_projects = lambda *_: None, lambda: []
A.MainWindow.start_run = lambda *a, **k: None
app = QApplication([])
theme.FONT = 'Segoe UI'
theme.apply(app)


def check(name, ok, info=''):
    print('PASS' if ok else 'FAIL', name, info, flush=True)
    if not ok:
        fails.append(name)


def pump(sec, until=lambda: False):
    t = time.time()
    while time.time() - t < sec and not until():
        app.processEvents()
        time.sleep(.005)
    return until()


H, W = 600, 900


def deep(tmp):
    """a round nebula in the middle of a starry sky, placed so that it is M42"""
    rng = np.random.default_rng(1)
    yy, xx = np.mgrid[:H, :W].astype(np.float32)
    blob = np.exp(-((xx - W / 2) ** 2 + (yy - H / 2) ** 2) / (2 * 60 ** 2))[..., None]
    other = np.exp(-((xx - 150) ** 2 + (yy - 120) ** 2) / (2 * 30 ** 2))[..., None]
    sl = (.01 + (blob + .6 * other) * np.array([.06, .02, .03]) + rng.normal(0, 3e-4, (H, W, 3))).astype(np.float32)
    dots = np.zeros((H, W), np.float32)
    dots[rng.integers(5, H - 5, 200), rng.integers(5, W - 5, 200)] = 5
    full = sl + cv2.GaussianBlur(dots, (0, 0), 1.5)[..., None]
    ra, dec, _ = camera.lookup('M42')
    head = fits.Header()
    for k, v in (('CTYPE1', 'RA---TAN'), ('CTYPE2', 'DEC--TAN'), ('CRPIX1', W / 2 + .5), ('CRPIX2', H / 2 + .5), ('CRVAL1', ra), ('CRVAL2', dec),
                 ('CD1_1', -.008), ('CD1_2', 0.), ('CD2_1', 0.), ('CD2_2', .008)):
        head[k] = v
    write_fits_rgb(tmp / 'full.fits', full, head)
    write_fits_rgb(tmp / 'sl.fits', sl, fits.Header())
    p = Project.create(tmp / 'deep', 'deep', [{'stage': 'load', 'params': {'linear': str(tmp / 'full.fits'), 'starless': str(tmp / 'sl.fits')}},
                                              {'stage': 'finish', 'params': {'preset': 'clean'}}, {'stage': 'export', 'params': {'name': 'deep'}}])
    p.run()
    return p.root


def lapse(tmp):
    import timelapse_synthetic as TS
    (tmp / 'tl').mkdir()
    files = TS._make_scene_frames(tmp / 'tl', n=8)
    p = Project.create(tmp / 'lapse', 'lapse', presets.template('timelapse', lights=[str(f) for f in files]))
    p.run(until='timelapse_prep')
    return p.root


tmp = Path(tempfile.mkdtemp(prefix='gate_areas_', dir=Path(real[0]).parent if real else None))
model = landai.models()[0].item.path
if real:
    import shutil
    roots = [tmp / Path(x).name for x in real]           # the copies are written to: start from what they were each time
    for x, r in zip(real, roots):
        shutil.copytree(x, r, copy_function=os.link)     # links: the large files are only read
        f = r / 'project.json'
        t = f.read_text(encoding='utf-8').replace(json.dumps(str(Path(x)))[1:-1], json.dumps(str(r))[1:-1])
        f.unlink()
        f.write_text(t, encoding='utf-8')
else:
    import fake_points
    fake_points.install()
    roots = [deep(tmp), lapse(tmp)]
w = A.MainWindow()
w.resize(1366, 820)
w.show()
v = w.viewer


def shot(name):
    pump(.3)
    w.grab().save(str(out / f'{name}.png'))


def at(x, y):
    r, _ = v._geom()
    return QPoint(int(r.x() + x * r.width()), int(r.y() + y * r.height()))


def drag(a, c):
    N, L = Qt.KeyboardModifier.NoModifier, Qt.MouseButton.LeftButton
    QTest.mousePress(v, L, N, at(*a))
    for i in range(1, 9):
        QTest.mouseMove(v, at(*a) + (at(*c) - at(*a)) * i / 8)
    QTest.mouseRelease(v, L, N, at(*c))
    app.processEvents()


def press(x, y):
    QTest.mouseMove(v, at(x, y))
    QTest.mouseClick(v, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, at(x, y))
    app.processEvents()


def open_(root):
    w.open_project(str(root))
    pump(.3)
    w.rail.select(5)
    w._last_final = None
    assert pump(90, lambda: getattr(w, '_last_final', None) is not None and w.preview and w.preview.prev), 'no preview'
    settle()


def settle():
    """until the picture stands still"""
    pump(.05)
    want = lambda: {k: x for k, x in w.preview._params.items() if k not in ('anchor', 'tap')}  # noqa: E731
    pump(90, lambda: not w._debounce.isActive() and not w.preview._want and json.dumps(want(), default=str) == json.dumps(
        {k: x for k, x in w.preview.drawn.items() if k not in ('anchor', 'tap')}, default=str))
    pump(.4, lambda: False)
    return w._last_final.copy()


def part(a, m):
    return a[cv2.resize(m.astype(np.uint8), a.shape[1::-1], interpolation=cv2.INTER_NEAREST) > 0].mean()


def objects(root):
    open_(root)
    was = settle()
    w.f_view.button(5).click()
    pump(.4)
    check('object: its own page, nothing chosen yet', w.f_area.isVisible() and not w.a_box.isVisible() and not w.f_show_box.isVisible())
    shot('1_empty')
    w._fill_names()
    names = [q.text() for q in w.a_menu.actions()]
    check('object: names from the place in the sky', any(n.startswith('M42') for n in names), names[:8])
    spot = next((o for o in w._objects() or () if o['name'] == 'M42'), None) or (w._objects() or [None])[0]
    t = time.time()
    w.start_area(spot=spot)
    check('object: the bar is there, the other tools are not', w.area_bar.isVisible() and not w.view_bar.isVisible() and v.land is not None)
    pump(60, lambda: not w.a_point.busy)
    print('   answer after', round(time.time() - t, 1), 's;', w.a_said.fullText())
    check('object: outlined by its name', v.land_mask().mean() > 1, f'{100 * (v.land_mask() > 127).mean():.1f} % of the picture')
    shot('2_by_name')
    sizes = [(v.land_mask() > 127).sum()]
    for b, n in ((w.a_point.more, 2), (w.a_point.less, 2)):
        for _ in range(n):
            if b.isEnabled():
                b.click()
                sizes.append((v.land_mask() > 127).sum())
    check('object: smaller and larger change places', len(set(sizes)) > 1 or len(w.a_point._found) < 2, sizes)
    mask = v.land_mask() > 127
    w.a_ok.click()
    check('object: in the list, sliders in sight', w.a_list.count() == 1 and w.a_box.isVisible() and not w.area_bar.isVisible() and w.view_bar.isVisible())
    check('object: chosen but not adjusted changes nothing', np.array_equal(settle(), was))
    w.a_rows['area_ev'].set_value(1., emit=True)
    now = settle()
    check('object: brighter where painted', part(now, mask) > part(was, mask) * (1.0005 if real else 1.05), f'{part(was, mask):.3f} -> {part(now, mask):.3f}')
    w.a_rows['area_ev'].set_value(-1., emit=True)
    low = settle()
    check('object: darker too', part(low, mask) < part(was, mask) * .9, f'{part(low, mask):.3f}')
    w.a_rows['area_ev'].set_value(1., emit=True)
    now = settle()
    far = cv2.dilate(mask.astype(np.uint8), np.ones((3, 3)), iterations=mask.shape[1] // 25) == 0
    check('object: the rest stays', np.abs(now - was)[cv2.resize(far.astype(np.uint8), was.shape[1::-1], interpolation=cv2.INTER_NEAREST) > 0].max() < 2e-3)
    check('object: a dot on the layer', '•' in w.f_view.button(5).text())
    shot('3_brighter')
    for k, x in (('sat', 1.), ('temp', 1.), ('detail', 1.)):
        a = settle()
        w.a_rows[f'area_{k}'].set_value(x, emit=True)
        check(f'object: {k} does something', np.abs(settle() - a).max() > 5e-3)
        w.undo()
    w._commit_finish()
    saved = json.loads((root / 'project.json').read_text(encoding='utf-8'))
    kept = next(s for s in saved['pipeline'] if s['stage'] == 'finish')['params'].get('areas')
    check('object: stored with the project', bool(kept) and kept[0]['ev'] == 1. and (root / kept[0]['file']).is_file(), kept)
    if not real:
        p = Project(root)
        p.run()
        from astrostudio.imageio import read_tif16
        done = read_tif16(next((root / 'cache').glob('*_finish')) / 'finish.tif')
        check('object: the export is what the preview showed', np.abs(cv2.resize(done, now.shape[1::-1]) - now).mean() < .01, f'{np.abs(cv2.resize(done, now.shape[1::-1]) - now).mean():.4f}')
    w._defaults()
    check('object: "Về mặc định" keeps what was painted', w.a_list.count() == 1 and not areas.moved(w._areas()[0]))
    w.undo()
    settle()
    w.start_area()                                        # by hand
    drag((.1, .2), (.2, .2))
    w.a_undo.click()
    check('object: undo of a stroke', not v.land_mask().any())
    QTest.keyClick(v, Qt.Key.Key_Escape)
    check('object: Esc leaves everything', w._area is None and w.a_list.count() == 1)
    w.start_area()
    w.a_point.tap.click()
    press(spot['x'], spot['y'])
    pump(60, lambda: not w.a_point.busy)
    check('object: one press outlines it', (v.land_mask() > 127).any(), w.a_said.fullText())
    w.a_mode.button(1).click()
    press(spot['x'], spot['y'])
    pump(60, lambda: not w.a_point.busy)
    check('object: and wipes it with the eraser', not (v.land_mask() > 127).any())
    w.end_area(False)
    w.a_list.setCurrentRow(0)
    w._area_remove()
    check('object: gone from the list', w.a_list.count() == 0)
    w.undo()
    check('object: and back', w.a_list.count() == 1)


def land(root):
    open_(root)
    was = settle()
    q = w.land[w._land()]
    path = w.preview.paths[-1]
    run = skymask.corrected(path)
    shot('5_land_page')
    q.b_land.click()
    pump(30, lambda: w._area and w._area.open)
    check('land: what the app found is shown', v.land is not None and abs((v.land_mask() > 127).mean() - (run < .5).mean()) < .01, f'{100 * (run < .5).mean():.1f} %')
    shot('6_land')
    w.a_ok.click()
    check('land: nothing painted, nothing changed', not w.ui_vals.get('land') and not w._undo)
    q.b_land.click()
    pump(30, lambda: w._area and w._area.open)
    drag((.3, .15), (.6, .15))
    shot('7_painted')
    w.a_ok.click()
    name = w.ui_vals.get('land')
    new = skymask.corrected(path, name)
    check('land: the stroke is land', bool(name) and new[int(.15 * new.shape[0]), int(.45 * new.shape[1])] < .1 and q.land_note.isVisible())
    check('land: the rest is as the run left it', np.abs(new - run)[int(.4 * run.shape[0]):].max() < .02)
    key = 'ground_ev'
    q.rows[key].set_value(2., emit=True)
    now = settle()
    y, x = int(.15 * now.shape[0]), int(.45 * now.shape[1])
    check('land: its slider moves it', now[y - 3:y + 3, x - 3:x + 3].mean() > was[y - 3:y + 3, x - 3:x + 3].mean() * 1.2)
    shot('8_land_slider')
    w._defaults()
    check('land: "Về mặc định" keeps what was painted', w.ui_vals.get('land') == name)
    q.b_land.click()
    pump(30, lambda: w._area and w._area.open)
    w.a_clear.click()
    w.a_ok.click()
    check('land: back to what the app found', w.ui_vals.get('land') == '' and not q.land_note.isVisible())
    w.undo()
    w._commit_finish()
    saved = json.loads((root / 'project.json').read_text(encoding='utf-8'))
    check('land: stored with the project', any(s['params'].get('land') == name for s in saved['pipeline'] if s['stage'] == w._land()))


only = os.environ.get('PART')                         # 'deep' or 'land': the two halves can run side by side
if only != 'land':
    objects(roots[0])
if only != 'deep' and len(roots) > 1:
    land(roots[1])
w._dirty = False
print('FAILED: ' + ', '.join(fails) if fails else 'all ok')
sys.stdout.flush()
os._exit(bool(fails))
