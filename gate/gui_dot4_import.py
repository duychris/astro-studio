"""Check of the goals on the import page: python -s gate/gui_dot4_import.py [folder for pictures] [vi|en]
The page before the goals (commit bf7924e, taken out of git) and the page now get the same made-up scans; every project
they create must have the same steps and parameters (but for the changes of the rule of 2026-12-23, AGENTS.md 0.1, which are written out below). No picture is read, nothing outside a temp folder is written."""
import io, json, os, subprocess, sys, tarfile, tempfile, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
OLD = 'bf7924e'
sys.stdout.reconfigure(encoding='utf-8')


def groups(cam, focal, exp=60, dark=True):
    g = [{'role': 'light', 'exp': exp, 'n': 12, 'focal': focal}] + ([{'role': 'dark', 'exp': exp, 'n': 5, 'focal': focal}] if dark else [])
    return [{**x, 'camera': cam, 'iso': 1600, 'temp': None} for x in g]


base = {'groups': [], 'sessions': [], 'calib': None, 'target': '', 'stacks': [], 'pano': False}
deep = {**base, 'kind': 'camera', 'groups': groups('Nikon D600', 600), 'target': 'M42'}
wide = {**base, 'kind': 'camera', 'groups': groups('Nikon D600', 14)}
pano = {**wide, 'pano': True}
see = {**base, 'kind': 'seestar', 'groups': groups('Seestar', 250, 10, False), 'target': 'M31'}
dwarf = {**base, 'kind': 'dwarf', 'calib': 'C:/x/CALI_FRAME', 'target': 'M42', 'sessions': [
    {'folder': 'C:/x/s1', 'target': 'M42', 'camera': 'tele', 'ok': 90, 'failed': 3, 'temp': None, 'filter': 'Astro', 'exp': 15, 'gain': 60,
     'darks': [], 'flat': ''}]}
info = {'name': 'a.fit', 'type': 'fits', 'width': 600, 'height': 400, 'channels': 3, 'frames': 20, 'camera': 'Nikon D600', 'program': 'Siril', 'cfa': False,
        'stacked': True, 'pixelsize': 5.9, 'focal': 600, 'iso': 800, 'bits': 32, 'exp': 60, 'stretched': False, 'object': ''}
one = {**base, 'kind': 'linear', 'target': 'M42', 'file': info}
land = {**base, 'kind': 'linear', 'file': {**info, 'focal': 14}}
TWO = {'mosaic': True, 'unsure': False, 'apart': [], 'fields': [1, 2]}
# name, scan, mosaic answer, old clicks, new clicks after the scan, goal shown at the end (None: whatever it is)
CASES = [
    ('deep-sky', deep, None, '', '', 0), ('deep-sky mosaic', deep, TWO, '', '', 5), ('wide, guessed', wide, None, '', '', 1),
    ('pano, guessed', pano, None, '', '', 5), ('deep-sky set as Milky Way', deep, None, 'mw', 'goal1', 1),
    ('wide set as deep-sky', wide, None, 'dso', 'goal0', 0), ('wide as pano', wide, None, 'pano', 'goal5', 5),
    ('pano as one direction', pano, None, 'pano mw', 'goal1', 1), ('wide as trails', wide, None, 'trails', 'goal2', 2),
    ('pano as trails', pano, None, 'trails', 'goal2', 2), ('trails and back to deep-sky', deep, None, 'trails trails', 'goal2 goal0', 0),
    ('pano, trails, pano', pano, None, 'trails pano', 'goal2 goal5', 5), ('seestar', see, None, '', '', 0), ('seestar mosaic', see, TWO, '', '', 5),
    ('dwarf', dwarf, None, '', '', 0), ('opened stack', one, None, '', '', 3), ('opened landscape', land, None, '', '', 3),
    ('opened stack as landscape', one, None, 'mw', 'mw', 3), ('several stacks', 'many', None, '', '', 3),
    ('trails chosen first', wide, None, 'trails', 'first2', 2), ('deep-sky chosen first', wide, None, 'dso', 'first0', 0),
    ('Milky Way chosen first', deep, None, 'mw', 'first1', 1),
    # 2026-12-24: 'Ghép mosaic' left Deep-sky for 'Pano / Mosaic'
    ('several fields, one kept', deep, TWO, 'mosaic', 'goal0', 0), ('mosaic by hand', deep, None, 'mosaic', 'goal5', 5),
    ('seestar mosaic by hand', see, None, 'mosaic', 'goal5', 5), ('wide as mosaic', wide, None, 'dso mosaic', 'goal5 join1', 5),
    ('pano as mosaic', pano, None, 'pano dso mosaic', 'join1', 5), ('mosaic as pano', deep, TWO, 'pano', 'join0', 5),
    ('mosaic, trails, mosaic', deep, TWO, 'trails trails', 'goal2 goal5', 5), ('mosaic, pano, deep-sky', deep, TWO, 'mosaic', 'join0 goal0', 0),
    ('mosaic chosen first', deep, None, 'mosaic', 'first5', 5), ('pano chosen first', wide, None, 'pano', 'first5', 5)]


def child(tree, new, tmp, shots):
    sys.path.insert(0, tree)
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
    from PyQt6.QtWidgets import QApplication, QPushButton
    from astrostudio import badframes, scan
    from astrostudio.gui import app as A, theme
    assert Path(A.__file__).is_relative_to(tree), A.__file__
    A.QSettings = lambda *_: type('Q', (), {'value': lambda s, k, d=None, **_: d, 'setValue': lambda *_: None})()
    A.remember_project, A.recent_projects = lambda *_: None, lambda: []
    A.MainWindow.start_run = lambda *a, **k: None
    A.MainWindow.open_project = lambda self, p: None
    badframes.check = lambda *_a, **_k: []
    now = {}
    scan.scan = lambda *_a, **_k: now['r']
    scan.open_image = lambda *_a, **_k: now['r']
    scan.preview_rgb = lambda *_a, **_k: None
    scan.find_mosaic = lambda *_a, **_k: now['m']
    app = QApplication([]); theme.apply(app)
    raw = tmp / 'raw'; raw.mkdir(exist_ok=True)
    (raw / 'a.fit').write_bytes(b'x')

    def filled(r):
        r = json.loads(json.dumps(r))
        for g in r['groups']:
            g['folder'], g['files'] = str(raw), []
            for i in range(g['n']):
                f = raw / f"{g['role']}_{i:02d}.NEF"; f.write_bytes(b'x' * 100); g['files'].append(str(f))
        if r['kind'] == 'linear':
            r['file']['file'] = str(raw / 'a.fit')
        return r
    out = {}
    for k, (name, r, m, old, clicks, goal) in enumerate(CASES):
        w = A.MainWindow(); w.resize(1100, 680); w.show(); w.rail.select(1)

        def pump(until, sec=8):
            end = time.time() + sec
            while time.time() < end and not until():
                app.processEvents(); time.sleep(.005)
            app.processEvents()
        many = r == 'many'
        now.update(r=None if many else filled(r), m=m)
        acts = (clicks if new else old).split()
        if acts and acts[0].startswith('first'):
            w.i_goal.button(int(acts.pop(0)[-1])).click()
        if many:
            w._set_import_mode(0, rescan=False)
            w.s_infos = [{'file': str(raw / f'{x}.fit'), 'camera': 'Nikon D600', 'width': 600, 'height': 400, 'scale': 2., 'solved': True, 'frames': 9,
                          'channels': 3, 'has_coords': True, 'object': ''} for x in 'ab']
            w._refresh_stacks(); w._stacks_ui()
        else:
            w.import_path(str(raw / 'a.fit' if now['r']['kind'] == 'linear' else raw))
            pump(lambda: w.scan_result is not None and not w._mosaic_busy)
        for a in acts:
            if a.startswith('goal'):
                w.i_goal.button(int(a[-1])).click()
            elif a.startswith('join'):
                w.i_join.button(int(a[-1])).click()
            elif a in ('mw', 'dso'):
                w.i_preset.setCurrentIndex(a == 'mw')
            else:
                {'pano': w.i_pano, 'trails': w.i_trails, 'mosaic': w.i_mosaic}[a].click()
            app.processEvents()
        dest = tmp / ('new' if new else 'old') / f'{k:02d}' / 'P'
        w.i_dest.setText(str(dest))
        if shots and k in (0, 1, 3, 8, 15, 22):
            w.grab().save(str(Path(shots) / f'nhap_{k:02d}.png'))
        w._create_project()
        f = dest / 'project.json'
        cut = [b.text() for b in w.i_goal.buttons() + ([] if w.i_join_box.isHidden() else w.i_join.buttons()) if b.fontMetrics().horizontalAdvance(b.text().replace('&&', '&')) > b.width() - 6] if new else []
        out[name] = {'pipeline': json.loads(f.read_text(encoding='utf-8'))['pipeline'] if f.exists() else None, 'note': w.i_status.text(),
                     'goal': w.i_goal.checkedId() if new else None, 'cut': cut,
                     'odd': [str(w.i_goal.button(i).isEnabled()) for i in range(6)] if new else []}
        w.close()
    (tmp / ('new.json' if new else 'old.json')).write_text(json.dumps(out, ensure_ascii=False), encoding='utf-8')


if '--child' in sys.argv:
    i = sys.argv.index('--child')
    child(sys.argv[i + 1], sys.argv[i + 2] == 'new', Path(sys.argv[i + 3]), sys.argv[i + 4] if len(sys.argv) > i + 4 else '')
    sys.exit()
env = {**os.environ, 'ASTRO_LANG': 'en' if 'en' in sys.argv else 'vi', 'PYTHONUTF8': '1'}
shots = next((a for a in sys.argv[1:] if a not in ('vi', 'en')), '')
if shots:
    Path(shots).mkdir(parents=True, exist_ok=True)
bad = 0
with tempfile.TemporaryDirectory(prefix='astro_goal_', ignore_cleanup_errors=True) as t:
    t = Path(t); was = t / 'tree'
    tar = subprocess.run(['git', 'archive', OLD, 'astrostudio'], cwd=ROOT, capture_output=True, check=True).stdout
    tarfile.open(fileobj=io.BytesIO(tar)).extractall(was, filter='data')
    ps = [subprocess.Popen([sys.executable, '-s', __file__, '--child', str(tree), kind, str(t), pics], env=env)
          for tree, kind, pics in ((was, 'old', ''), (ROOT, 'new', shots))]
    if any([p.wait() for p in ps]):
        sys.exit('FAILED: a window crashed')
    a, b = (json.loads((t / f'{k}.json').read_text(encoding='utf-8')) for k in ('old', 'new'))
sys.path.insert(0, str(ROOT))
from astrostudio import presets  # noqa: E402


def _differs(old, new):
    return [(p['stage'], q['stage'], {k: (p['params'].get(k), q['params'].get(k)) for k in {*p['params'], *q['params']}
                                      if p['params'].get(k) != q['params'].get(k)}) for p, q in zip(old or [], new or []) if p != q]


# engine cures that new projects switch on since 2026-12-29; the page has no say in them
SINCE = {'stack_camera': {'lean', 'lamps_out', 'one_lens', 'file_black'}, 'star_trails': {'plain', 'file_black'}, 'pano_align': {'file_black', 'faint'}, 'timelapse_prep': {'file_black'}, 'stack_dwarf': {'lean'}, 'starnet': {'nuclei', 'even'}, 'load': {'trim'}, 'sharpen': {'sky_only'}, 'finish': {'plates', 'keep_light', 'local_tone'}, 'combine': {'counted'}, 'flatten_bg': {'lens'}, 'spcc': {'grain'}, 'pano_view': {'plates'}, 'mw_layers': {'mw_seen', 'local_tone'}}


def _before(pipeline):
    return pipeline and [{**s, 'params': {k: v for k, v in s['params'].items() if k not in SINCE.get(s['stage'], ())}} for s in pipeline]


for name, _r, _m, _o, _n, goal in CASES:
    x, y = a[name], b[name]
    if any(s['stage'] == 'mw_split' for s in x['pipeline'] or []):
        presets.keep_land(x['pipeline'], '')
        if x['pipeline'][0]['stage'] == 'stack_camera':          # 2026-12-24: the stack keeps the light of the sensor
            x['pipeline'][0]['params']['as_shot'] = True
            x['pipeline'][0]['params']['below_black'] = True     # 2026-12-24: dark land keeps the readings under the black level
            shots_ = x['pipeline'][0]['params']['lights']        # 2026-12-24: the sky is balanced on the stars of three frames
            next(s for s in x['pipeline'] if s['stage'] == 'mw_split')['params']['balance'] = presets._few(shots_)
    first = (x['pipeline'] or [{'stage': ''}])[0]
    if first['stage'] in ('star_trails', 'timelapse_prep'):     # 2026-12-24: the maker's colours, nothing evened out
        first['params'].pop('even', None)
        first['params']['as_shot'] = first['params']['by_stars'] = True     # 2026-12-25: a beam above the horizon is land too
        if first['stage'] == 'star_trails':                     # portrait frames are turned first
            first['params']['upright'] = True
    elif first['stage'] == 'pano_align':                        # the same, and noise reduction and sharpening are always there
        first['params']['as_shot'] = True
        assert x['pipeline'][1] == {'stage': 'pano_view', 'params': {'even': True, 'whole': True}}
        x['pipeline'][1]['params'] = {'as_shot': True}
        x['pipeline'][2:2] = [s for s in presets.MW_TAIL if s['stage'] in ('denoise', 'sharpen')]
    x['pipeline'], y['pipeline'] = _before(x['pipeline']), _before(y['pipeline'])
    ok = x['pipeline'] is not None and x['pipeline'] == y['pipeline'] and y['goal'] == goal and not y['cut']
    kind = name.split()[0]                                      # a Seestar can make a mosaic, a Dwarf set neither
    ok = ok and [y['odd'][i] for i in (1, 2, 5)] == [str(kind not in ('seestar', 'dwarf'))] * 2 + [str(kind != 'dwarf')]
    bad += not ok
    print('ok  ' if ok else 'FAIL', name, '' if ok else f"goal {y['goal']} (want {goal}) cut {y['cut']} {y['odd']}\n   old {x['note']} {_differs(x['pipeline'], y['pipeline'])}\n   new {y['note']}")
print(f'FAILED: {bad}' if bad else 'all ok')
sys.exit(bool(bad))
