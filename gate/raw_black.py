"""The black level the stacking steps take off (camera.raw_black, new projects) against the readings of real RAW files: too high a number cuts
the shadows off, a whole old Canon came out black (2026-12-31).

  python -I gate/raw_black.py [folder of RAW files] [--only canon] [--jobs 6]

The files are those of raw_preview.py (gate/data/raw-mau, or below ASTRO_GATE_DATA); without them there is nothing to check. Run it when
camera.BLACK, camera.raw_black or LibRaw is changed."""
import argparse
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
MOST = .2                       # of the readings may lie at or below black: noise in a dark scene. A real one had 15 % (5D Mark II, high ISO)


def look(path):
    """-> name of the camera, black level of new projects, of older ones, share of the readings each of them cuts off; None: not for stacking"""
    from astrostudio import camera, raw
    if path.suffix.lower() not in camera.RAW_EXT:
        return None
    try:
        a = raw.read(path)[0][::3, ::3]
    except (OSError, ValueError):
        return None
    if (a[:len(a) // 10, :a.shape[1] // 10] == 0).mean() > .4:          # SuperCCD and the like: half of the points hold nothing
        return None
    new, old = camera.raw_black(path, True), camera.raw_black(path)
    return path, camera.read_exif(path).get('camera') or '', new, old, *(float((a < (b or 0)).mean()) for b in (new, old))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder', nargs='?', default=str(Path(os.environ.get('ASTRO_GATE_DATA') or ROOT / 'gate' / 'data') / 'raw-mau'))
    ap.add_argument('--only', default='')
    ap.add_argument('--jobs', type=int, default=6)
    o = ap.parse_args()
    files = sorted(f for f in Path(o.folder).rglob('*') if f.is_file() and o.only.lower() in str(f.relative_to(o.folder)).lower())
    t = time.time()
    with ProcessPoolExecutor(o.jobs) as ex:
        rows = [r for r in ex.map(look, files) if r]
    if not rows:
        print(f'raw_black: no RAW samples in {o.folder}, nothing checked')
        return 0
    bad = [r for r in rows if r[2] is None or r[4] > MOST]
    for path, cam, new, old, cut, before in rows:
        if (new or 0) != (old or 0) or cut > MOST:
            print(f"  {'FAIL' if cut > MOST or new is None else 'ok':5}{(cam or path.stem)[:34]:35} black {new:g}, older projects {old or 0:g}; cut off {100 * cut:.1f} %, was {100 * before:.1f} %")
    print(f'raw_black: {len(rows)} files, {len(bad)} wrong; the table for makers cut off more than {100 * MOST:.0f} % of {sum(r[5] > MOST for r in rows)} of them. {time.time() - t:.0f} s')
    return int(bool(bad))


if __name__ == '__main__':
    sys.exit(main())
