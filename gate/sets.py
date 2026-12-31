"""Check of how the frames of a memory card are told apart: python -s gate/sets.py
Capped frames without a word in their names are darks, a dark sky is not; a set ends where the settings, the lens or the direction
change or the camera rested; a time-lapse into the dawn, a panorama and the nights of one object stay whole. Made-up frames."""
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
from astrostudio import camera, mosaic, raw, scan

sys.stdout.reconfigure(encoding='utf-8')
bad = []


def check(what, ok, more=''):
    print('ok  ' if ok else 'FAIL', what, '' if ok else more)
    if not ok:
        bad.append(what)


# ---------- what the camera wrote, where it pointed (a letter), and whether the cap was on
EXIF, VIEW, DARK, STARS = {}, {}, set(), set()
tmp = Path(tempfile.mkdtemp(prefix='astro_sets_'))
T0 = datetime(2026, 3, 2, 1, 0)


class Card:
    def __init__(self, name):
        self.home, self.t, self.k = tmp / name, T0, 0
        self.home.mkdir(parents=True)

    def shoot(self, n, exp=20., iso=2500, focal=14., view='a', rest=1., pause=0., cap=False, stars=False, cam='Nikon D4', sub=''):
        """n frames after a pause -> their names"""
        self.t += timedelta(seconds=pause)
        out = []
        for _ in range(n):
            home = self.home / sub
            home.mkdir(exist_ok=True)
            f = home / f'IMG_{self.k:04d}.NEF'
            f.write_bytes(b'x' * 32)
            self.k += 1
            EXIF[str(f)] = {'camera': cam, 'exposure': exp, 'iso': iso, 'focal': focal, 'date': f'{self.t:%Y:%m:%d %H:%M:%S}'}
            VIEW[str(f)] = view
            if cap:
                DARK.add(str(f))
            if stars:
                STARS.add(str(f))
            self.t += timedelta(seconds=exp + rest)
            out.append(f.name)
        return out


rng = np.random.default_rng(1)


def sky(stars):
    """readings of a small sensor: noise, hot pixels, and stars of some width"""
    a = 600 + rng.normal(0, 6, (400, 600))
    a[rng.integers(0, 400, 200), rng.integers(0, 600, 200)] = 9000
    if stars:
        y, x = np.mgrid[:400, :600]
        for cy, cx in rng.uniform((20, 20), (380, 580), (60, 2)):
            a += 300 * np.exp(-((y - cy) ** 2 + (x - cx) ** 2) / 18)
    return a.astype(np.uint16)


PICS = {c: rng.normal(0, 1, (60, 90)).astype(np.float32) for c in 'abcdefghijklmnopqrstuvwxyz'}
camera.read_exif = lambda f: EXIF.get(str(f), {})
camera.thumbnail = lambda f: np.full((60, 90), 1 if str(f) in DARK else 60, np.uint8)
raw.read = lambda f: (sky(str(f) in STARS), None)
scan._view = lambda f: (PICS[VIEW[str(f)]], 1.)
scan.guess_target = lambda *_: ''
mosaic._frame = lambda f: {'file': str(f), 'xy': np.zeros((0 if VIEW[str(f)] == 'z' else 30, 2)), 'shape': (60, 90)}
mosaic.match = lambda a, b, n=60: 1 if VIEW[a['file']] == VIEW[b['file']] else None


def names(files):
    return [Path(f).name for f in files]


def look(card):
    r = scan.scan(card.home)
    return r, [names(t['files']) for t in r['takes']]


def role(r, k):
    return sorted(n for g in r['groups'] if g['role'] == k for n in names(g['files']))


check('hot pixels are no stars', not camera.has_stars(sky(False)))
check('stars are', camera.has_stars(sky(True)))

# ---------- a card of two nights, as they come out of a camera
c = Card('the')
tests = c.shoot(2, iso=6400) + c.shoot(1, exp=15., iso=3200, pause=40)
gloom = c.shoot(1, cap=True, stars=True, pause=50)
one = c.shoot(40, pause=60)
two = c.shoot(30, view='b', pause=25)
dawn = c.shoot(6, exp=30., iso=800, view='b', pause=20)
caps = c.shoot(10, cap=True, pause=90)
slip = c.shoot(1, pause=20)
caps2 = c.shoot(8, cap=True, pause=20)
far = c.shoot(50, exp=15., iso=3200, focal=20., pause=80000)
odd = c.shoot(4, exp=8., iso=6400, cap=True, pause=90)
r, got = look(c)
check('five sets would be four: the test shots are none', got == [far, one, two, dawn], [len(x) for x in got])
check('capped frames are darks, one by one: not the picture between them, not the black frame with stars', role(r, 'dark') == sorted(caps + caps2 + odd), role(r, 'dark'))
check('the black frame with stars stays a light', gloom[0] in role(r, 'light') and slip[0] in role(r, 'light'))
t = {len(x['files']): x for x in r['takes']}
k = scan.only(r, t[40], c.home)
check('a set brings the darks of its exposure and ISO, no others', role(k, 'dark') == sorted(caps + caps2) and role(k, 'light') == one, role(k, 'dark'))
check('and its own focal length', {g['focal'] for g in k['groups'] if g['role'] == 'light'} == {14.})
check('a set without fitting darks: none are used', role(scan.only(r, t[50], c.home), 'dark') == [])
check('the list of darks beside the sets', [(g['role'], g['n']) for g in scan.beside(r['groups'])] == [('dark', 18), ('dark', 4)], scan.beside(r['groups']))

# ---------- the user says otherwise
q = scan.recast(r, t[30]['files'], 'dark')
check('a set called dark is no set any more', [x['n'] for x in q['takes']] == [50, 40, 6] and sorted(g['n'] for g in scan.beside(q['groups'])) == [4, 18, 30])
mine = next(g for g in scan.beside(q['groups']) if g['n'] == 30)
check('it can be taken back by itself', sorted(x['n'] for x in scan.recast(q, mine['files'], 'light')['takes']) == [6, 30, 40, 50])
check('it is used where nothing fits better', len(role(scan.only(scan.recast(r, t[6]['files'], 'dark'), t[50], c.home), 'dark')) == 6)
check('left out by the user: still in the list', [g['role'] for g in scan.beside(scan.recast(r, t[30]['files'], 'skip')['groups'])].count('skip') == 1)

# ---------- what must stay whole
c = Card('dawn')
all_ = [n for e, i in ((20., 3200), (20., 1600), (10., 800), (5., 400)) for n in c.shoot(12, exp=e, iso=i, rest=4.)]
r, got = look(c)
check('a time-lapse whose settings change without a stop is one set', got == [] and role(r, 'light') == sorted(all_), got)
c = Card('bracket')
all_ = [n for _ in range(8) for e in (30., 8., 2.) for n in c.shoot(1, exp=e, iso=800)]
r, got = look(c)
check('bracketing is one set', got == [] and role(r, 'light') == sorted(all_), got)
c = Card('slow')
all_ = c.shoot(20, rest=90.)
check('a slow time-lapse is one set', look(c)[1] == [] and role(look(c)[0], 'light') == sorted(all_))
c = Card('pano')
stars = c.shoot(40, view='z')
turn = [n for v in 'bcdefgh' for n in c.shoot(2, view=v, pause=12)]
r, got = look(c)
check('a panorama beside a set stays whole', got == [stars, turn], got)
c = Card('one')
some = c.shoot(3, iso=12800) + c.shoot(2, exp=5., pause=40)
real = c.shoot(30, pause=60)
r, got = look(c)
check('one real set: the test shots are put aside, not lost', got == [] and role(r, 'light') == real and role(r, 'skip') == sorted(some) and r['loose'] == 5, role(r, 'light'))
c = Card('two bodies')
slow = [c.shoot(k, exp=180., pause=240)[0:] for k in (3, 2, 8)]                  # the largest run is just half of the folder: no set of its own
other = c.shoot(3, exp=1.6, pause=600, cam='Nikon Z8')
real_shape, raw.shape = raw.shape, lambda f: (5504, 8256) if EXIF[str(f)]['camera'] == 'Nikon Z8' else (3280, 4928)
r, got = look(c)
check('a few frames of a second body with a larger sensor are put aside', got == [] and role(r, 'light') == sorted(sum(slow, [])) and role(r, 'skip') == sorted(other) and r['loose'] == 3, role(r, 'light'))
check('told by name when they are mixed all the same', list(scan.other_size([str(c.home / n) for n in slow[2] + other])) == ['Nikon Z8']
      and list(scan.other_size([str(c.home / n) for n in other], [str(c.home / n) for n in slow[2]])) == ['Nikon Z8'] and scan.other_size([str(c.home / n) for n in slow[2]]) == {})
raw.shape = lambda f: (3280, 4928)
check('a second body with the same sensor stays', role(look(c)[0], 'light') == sorted(sum(slow, []) + other))
raw.shape = real_shape
c = Card('black')
c.shoot(12, cap=True)
check('nothing but black frames: nothing is decided', role(look(c)[0], 'dark') == [])
c = Card('few')
c.shoot(20)
c.shoot(2, cap=True, pause=30)
r, _ = look(c)
check('two capped frames make no dark and are no lights', role(r, 'dark') == [] and len(role(r, 'light')) == 20)

# ---------- a longer lens: the sky decides
c = Card('sky')
a1 = c.shoot(20, exp=120., focal=400., view='m')
b1 = c.shoot(15, exp=120., focal=400., view='n', pause=300)
a2 = c.shoot(25, exp=60., focal=400., view='m', pause=80000)
cloud = c.shoot(6, exp=60., focal=400., view='z', pause=300)
r, got = look(c)
check('two nights and two exposures of one object are one set, the other object another', got == [a1 + a2 + cloud, b1], [len(x) for x in got])
c = Card('same')
c.shoot(20, exp=120., focal=0., view='m')
c.shoot(20, exp=120., focal=0., view='m', pause=4000)
check('one object, a long rest: nothing to ask', look(c)[1] == [] and len(role(look(c)[0], 'light')) == 40)
print('FAILED: ' + '; '.join(bad) if bad else 'all ok')
sys.exit(bool(bad))
