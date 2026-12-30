"""Language of the window. The source text is Vietnamese; en.py holds the English for each piece of it.

  tr('Mở ảnh')                       text of the window itself: looked up as it is written in the code
  tr('{n} ảnh').format(n=3)          a sentence with values in it: never an f-string, that could not be looked up
  engine_text(line)                  text made by the engine (log lines, errors, progress). The engine always writes
                                     Vietnamese, also into project.json; it is translated here, when it is shown

The language is read once, when the app starts: tables such as SLIDERS are built on import. Changing it restarts the app.
gate/i18n_check.py finds text that has no English yet."""
import os
import re
import string
import sys
from functools import lru_cache

from PyQt6.QtCore import QLocale, QSettings

LANGS = {'vi': 'Tiếng Việt', 'en': 'English'}
_MARKED = re.compile('[à-öø-ỹÀ-ÖØ-Ỹ]')              # letters with Vietnamese marks; × lies between them and is not one


def of_system(system=None):
    """the language of the first start: Vietnamese on a computer set to Vietnamese (its texts or its region), else English"""
    system = system or QLocale.system()
    return 'vi' if any(x.lower().split('-')[0] == 'vi' for x in (system.name().replace('_', '-'), *system.uiLanguages())) else 'en'


def saved():
    s = QSettings('AstroStudio', 'AstroStudio')
    v = s.value('language')
    if v in LANGS:
        return v
    # nothing chosen: a copy already in use was Vietnamese until 0.5.0 and stays so; a new one asks the system, once
    v = 'vi' if s.contains('version') or s.contains('recent') else of_system()
    save(v)
    return v


def save(lang):
    s = QSettings('AstroStudio', 'AstroStudio')
    s.setValue('language', lang)
    s.sync()                                         # the restarted app reads it at once


LANG = os.environ.get('ASTRO_LANG') or saved()       # the variable is for the checks in gate/: it wins and is not stored
if LANG not in LANGS:
    LANG = 'vi'


_MAC = (('Ctrl+Alt+', '⌥⌘'), ('Ctrl+Y', '⇧⌘Z'), ('Ctrl+', '⌘'), ('Alt+', '⌥'), ('Thùng rác của Windows', 'Thùng rác'), ('the Windows Recycle Bin', 'the Trash'))


def native(text, mac=sys.platform == 'darwin'):
    """Keys and places by the names they have on this system"""
    for a, b in _MAC if mac else ():
        text = text.replace(a, b)
    return text


def tr(text, lang=None):
    if (lang or LANG) == 'vi':
        return native(text)
    from .en import WINDOW
    return native(WINDOW.get(text, text))


def number(text):
    """a number the engine wrote the Vietnamese way (1,5 GB)"""
    return text if LANG == 'vi' else re.sub(r'(?<=\d),(?=\d)', '.', text)


@lru_cache(1)
def _patterns():
    """[(regex, English)] for the engine's sentences, the most specific first"""
    from .en import ENGINE
    out = []
    for vi, en in ENGINE.items():
        parts = list(string.Formatter().parse(vi.strip()))
        rx, seen = '', set()
        for i, (lit, name, _spec, _conv) in enumerate(parts):
            rx += re.escape(lit)
            if name in seen:
                rx += f'(?P={name})'
            elif name is not None:
                seen.add(name)
                rx += f'(?P<{name}>.+)' if i == len(parts) - 1 else f'(?P<{name}>.+?)'       # at the end: all that is left
        en = re.sub(r'\{(\w+)[^}]*\}', r'{\1}', en.strip())                       # the values are formatted already
        out.append((sum(len(p[0]) for p in parts), re.compile(rx + r'(?P<_tail>.*)$'), en))
    return [x[1:] for x in sorted(out, key=lambda x: -x[0])]


def _sentence(s):
    if not _MARKED.search(s):
        return s
    body = s.lstrip()
    lead = s[:len(s) - len(body)]
    for rx, en in _patterns():
        m = rx.match(body)
        if m:
            got = {k: _sentence(v) for k, v in m.groupdict().items()}
            return lead + en.format(**got) + got['_tail']
    head, sep, rest = body.partition(': ')           # 'RuntimeError: ...', '!! 03_solve failed: ...'
    return lead + head + sep + _sentence(rest) if sep else s


def engine_text(text):
    if LANG == 'vi' or not text or not _MARKED.search(text):
        return text
    out = []
    for line in str(text).split('\n'):
        stamp = re.match(r'(\[\d\d:\d\d:\d\d\] )?(\s*%% \d+ )?', line).group()
        out.append(stamp + _sentence(line[len(stamp):]))
    return '\n'.join(out)
