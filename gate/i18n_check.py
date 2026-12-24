"""English of the window: python -s gate/i18n_check.py [project folder] [folder for pictures]
1. every Vietnamese text in astrostudio/gui goes through tr() and has English, with the same {names} in it
2. every message of the engine has English
3. with a project: every page is opened in English (offscreen) and searched for text that is still Vietnamese"""
import ast
import os
import json
import string
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ['ASTRO_LANG'] = 'en'
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
from astrostudio.gui import i18n  # noqa: E402
from astrostudio.gui.en import ENGINE, WINDOW  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')
VI = i18n._MARKED
DATA = {'đất', 'danh mục sao', 'Luis Sanz Rodríguez'}                       # values the engine stores, compared and never shown
NOT_SHOWN = {r'darks?\b|dark|toi\b|tối', r'lights?\b|light|sang\b|sáng'}
bad = []


def fields(s):
    return {(n, spec) for _, n, spec, _ in string.Formatter().parse(s) if n is not None}


def docstrings(tree):
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr):
            yield id(n.body[0].value)


for f in sorted((ROOT / 'astrostudio' / 'gui').rglob('*.py')):
    if f.name in ('en.py', 'i18n.py'):
        continue
    rel = f.relative_to(ROOT / 'astrostudio' / 'gui').as_posix()
    tree = ast.parse(f.read_text(encoding='utf-8'))
    skip = set(docstrings(tree))
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and getattr(n.func, 'id', '') == 'tr' and isinstance(n.args[0], ast.Constant):
            s = n.args[0].value
            skip.add(id(n.args[0]))
            if s not in WINDOW:
                bad.append(f'{rel}:{n.lineno} no English: {s!r}')
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in skip and VI.search(n.value) \
                and n.value not in DATA and 'Language' not in n.value:
            bad.append(f'{rel}:{n.lineno} not in tr(): {n.value!r}')

for f in sorted((ROOT / 'astrostudio').glob('*.py')):
    tree = ast.parse(f.read_text(encoding='utf-8'))
    skip = set(docstrings(tree))
    for n in ast.walk(tree):
        if isinstance(n, ast.JoinedStr):
            text = ''
            for i, c in enumerate(n.values):
                if isinstance(c, ast.Constant):
                    skip.add(id(c))
                    text += c.value
                else:
                    text += '7'                      # any value
            texts = [(n, text)]
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in skip and n.value not in NOT_SHOWN:
            texts = [(n, n.value)]
        else:
            continue
        for n, text in texts:
            if text not in DATA and VI.search(text) and VI.search(i18n.engine_text(text)) and text not in WINDOW:
                bad.append(f'{f.name}:{n.lineno} engine text without English: {text!r}')

for table in (WINDOW, ENGINE):
    for vi, en in table.items():
        if fields(vi) != fields(en):
            bad.append(f'other values in the English: {vi!r} -> {en!r}')
        if VI.search(en):
            bad.append(f'Vietnamese in the English: {en!r}')
print(f'{len(WINDOW)} window texts, {len(ENGINE)} engine texts')

if len(sys.argv) > 1:
    import time
    from PyQt6.QtWidgets import QApplication, QPushButton, QWidget
    from astrostudio.gui import app as A, theme
    A.QSettings = lambda *_: type('Q', (), {'value': lambda s, k, d=None, **_: d, 'setValue': lambda *_: None})()
    A.remember_project = lambda *_: None
    app = QApplication(sys.argv[:1])
    theme.font.__defaults__ = (*theme.font.__defaults__[:2], 'Segoe UI')      # offscreen has no 'Segoe UI Variable Text'
    theme.apply(app)
    w = A.MainWindow()
    w.resize(1440, 900)
    w.show()
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else None

    def pump(sec):
        t = time.time()
        while time.time() - t < sec:
            app.processEvents()
            time.sleep(0.02)

    own = (sys.argv[1], Path(sys.argv[1]).name)      # paths and names of the user's own may be Vietnamese

    def look(where):
        seen = set()
        for x in [w, *w.findChildren(QWidget)]:
            texts = [t for a in ('text', 'title', 'toolTip', 'placeholderText', 'accessibleName', 'accessibleDescription')
                     if callable(getattr(x, a, None)) and isinstance(t := getattr(x, a)(), str)]
            if hasattr(x, 'itemText'):
                texts += [x.itemText(i) for i in range(x.count())]
            if hasattr(x, 'horizontalHeaderItem'):
                texts += [i.text() for c in range(x.columnCount()) if (i := x.horizontalHeaderItem(c))]
                texts += [i.text() for r in range(x.rowCount()) for c in range(x.columnCount()) if (i := x.item(r, c))]
            for a in x.actions():
                texts.append(a.text())
            for s in texts:
                for o in own:
                    s = s.replace(o, '')
                if VI.search(s) and 'Language' not in s and s != 'Tiếng Việt' and s not in seen:
                    seen.add(s)
                    bad.append(f'{where}: {type(x).__name__} {s!r}')
            if isinstance(x, QPushButton) and x.isVisible() and \
                    x.fontMetrics().horizontalAdvance(x.text().replace('&', '')) > x.width() - 2:
                bad.append(f'{where}: cut off: {x.text()!r}')
        for s in (*w.rail.names, *w.rail.notes):
            if VI.search(s):
                bad.append(f'{where}: step list {s!r}')
    look('empty')
    if out:
        out.mkdir(parents=True, exist_ok=True)
        w.grab().save(str(out / 'empty.png'))
    stand_in = Path(tempfile.mkdtemp()) / 'project'          # points at the files of the given one, which stays untouched
    stand_in.mkdir()
    d = json.loads(Path(sys.argv[1], 'project.json').read_text(encoding='utf-8'))
    (stand_in / 'project.json').write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8')
    own += (d['name'],)
    w.open_project(str(stand_in))
    for i, name in enumerate(('project', 'import', 'frames', 'run', 'colour', 'finish', 'export')):
        w.rail.select(i)
        pump(1 if i != 5 else 25)
        look(name)
        if out:
            w.grab().save(str(out / f'{i}_{name}.png'))
    w._stop_preview()

for b in bad:
    print('  !', b)
print('ok' if not bad else f'FAILED: {len(bad)}')
sys.stdout.flush()
os._exit(1 if bad else 0)
