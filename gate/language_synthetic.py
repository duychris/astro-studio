"""Language of the first start: python -s gate/language_synthetic.py
A new copy follows the system, a copy already in use keeps Vietnamese, a choice made in the menu always wins. Touches no settings."""
import os
import sys
from pathlib import Path

os.environ['ASTRO_LANG'] = 'en'                     # importing i18n must not read or write the real settings
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from astrostudio.gui import i18n  # noqa: E402


class System:
    def __init__(self, name, *ui):
        self.name, self.uiLanguages = lambda: name, lambda: list(ui)


def first(store, system):
    class Store:
        def __init__(self, *_): pass
        def value(self, k, d=None): return store.get(k, d)
        def contains(self, k): return k in store
        def setValue(self, k, v): store[k] = v
        def sync(self): pass
    old = i18n.QSettings, i18n.QLocale
    i18n.QSettings, i18n.QLocale = Store, type('L', (), {'system': staticmethod(lambda: system)})
    try:
        return i18n.saved()
    finally:
        i18n.QSettings, i18n.QLocale = old


US, VN, DE = System('en_US', 'en-US'), System('vi_VN', 'vi-VN'), System('de_DE', 'de-DE')
MIXED = System('vi_VN', 'en-US')                    # English Windows, region Vietnam
new = {}
rows = [
    ('new copy, English system', first(new, US), 'en'),
    ('the same copy, second start', first(new | {'version': '0.5.1'}, US), 'en'),
    ('new copy, German system', first({}, DE), 'en'),
    ('new copy, Vietnamese system', first({}, VN), 'vi'),
    ('new copy, English system in Vietnam', first({}, MIXED), 'vi'),
    ('copy in use since 0.5.0, English system', first({'version': '0.5.0'}, US), 'vi'),
    ('older copy with projects, English system', first({'recent': ['a']}, US), 'vi'),
    ('Vietnamese chosen, English system', first({'language': 'vi'}, US), 'vi'),
    ('English chosen, Vietnamese system', first({'language': 'en'}, VN), 'en'),
]
bad = [r for r in rows if r[1] != r[2]]
for what, got, want in rows:
    print('PASS' if got == want else 'FAIL', what, got)
sys.exit(1 if bad else 0)
