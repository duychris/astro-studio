"""Every camera's RAW, one file each, through what the app shows of it before anything runs: 'Mở ảnh' (scan.preview_rgb), the first light
frame with the 'Giữ tiền cảnh' brush on it (gui.landbrush.first_look). No picture there = no land can be painted.

  python -I gate/raw_preview.py [folder of RAW files] [--only canon] [--csv out.csv] [--sheet out.jpg] [--jobs 6]

The files (rawdb.dnglab.org, CC0 for most) are in gate/data/raw-mau, or below ASTRO_GATE_DATA; without them there is nothing to run.
Each picture is held against another one of the same file: the camera's JPEG against the readings of the sensor, a picture made from the
readings against the largest JPEG inside, be it a thumbnail: same turn, same scene, same colours."""
import argparse
import csv
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

FIELDS = ('file', 'result', 'why', 'camera', 'look_w', 'look_h', 'raw_w', 'raw_h', 'like', 'colour', 'turned', 'own', 'open', 'ms')


def _grey(a, size):
    import cv2
    import numpy as np
    g = cv2.resize(a.astype(np.float32).mean(2), size, interpolation=cv2.INTER_AREA)
    g = np.log(g + 4)
    g = g - cv2.GaussianBlur(g, (0, 0), size[0] / 8)
    return g - g.mean()


def _like(a, b):
    import numpy as np
    n = float(np.sqrt((a * a).sum() * (b * b).sum()))
    return float((a * b).sum()) / n if n > 0 else 0.


def _inside(path):
    """the largest JPEG in the file, small ones too -> h x w x 3 or None"""
    import cv2
    import numpy as np

    from astrostudio import camera
    d, best = path.read_bytes(), None
    i = d.find(b'\xff\xd8\xff')
    while i >= 0:
        end, photo = camera._jpeg_at(d, i) or (i + 2, False)
        if photo and end - i > 1500 and (best is None or end - i > best[1] - best[0]):
            best = i, end
        i = d.find(b'\xff\xd8\xff', end)
    img = None if best is None else cv2.imdecode(np.frombuffer(d[best[0]:best[1]], np.uint8), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
    return None if img is None else img[..., ::-1]


def _cast(a):
    """middle colour of the picture: ln(R/G), ln(B/G)"""
    import numpy as np
    m = (a[::4, ::4].astype(np.float32) / 255).reshape(-1, 3).mean(0) ** 2.2 + 1e-4
    return np.log(m[[0, 2]] / m[1])


def look(path):
    """-> one row of the table; 'result' is ok, or what is wrong"""
    import cv2
    import numpy as np
    from PyQt6.QtGui import QImage

    from astrostudio import camera, raw, scan
    from astrostudio.gui.landbrush import first_look
    cv2.setNumThreads(1)
    row = dict.fromkeys(FIELDS, '')
    row['file'] = str(path)
    if path.suffix.lower() not in camera.RAW_EXT:
        return row | {'result': 'type', 'why': 'the app does not take this kind of file'}
    try:
        turn = camera.read_exif(path)
        row['camera'] = turn.get('camera', '')
        t = time.perf_counter()
        img = first_look(path)
        row['ms'] = round(1000 * (time.perf_counter() - t))
        shown = scan.preview_rgb(path)
        row['open'] = '' if shown is None else f'{shown.shape[1]}x{shown.shape[0]}'
    except Exception as e:  # noqa: BLE001 - a table of what goes wrong is the point
        return row | {'result': 'error', 'why': f'{type(e).__name__}: {e}'[:120]}
    if img is None or img.isNull():
        return row | {'result': 'none'}
    img = img.convertToFormat(QImage.Format.Format_RGB888)
    w, h = img.width(), img.height()
    a = np.frombuffer(img.constBits().asarray(img.bytesPerLine() * h), np.uint8).reshape(h, -1)[:, :3 * w].reshape(h, w, 3)
    own = raw.look(path)[1]
    row.update(look_w=w, look_h=h, own=int(own))
    try:
        hr, wr = raw.shape(path)
        other = _inside(path) if own else raw.picture(path)
        row['why'] = '' if other is not None else 'no JPEG inside to compare with'
    except Exception as e:  # noqa: BLE001
        hr = wr = 0
        other, row['why'] = None, f'LibRaw: {e}'[:120]
    k = {3: 2, 6: -1, 8: 1}.get(turn.get('orientation'), 0)
    if k in (1, -1):
        hr, wr = wr, hr
    row.update(raw_h=hr, raw_w=wr)
    off = abs(w / h / (wr / hr) - 1) if hr else 0
    bad = 'open' if shown is None else 'small' if max(w, h) < 1000 else 'frame' if off > .02 else 'ok'
    if other is None:
        return row | {'result': bad}
    if not own and hr and raw._developed(path)[2]:
        return row | {'result': 'diamond', 'why': 'SuperCCD: the readings lie at 45 degrees, only the JPEG can be shown'}
    other = np.ascontiguousarray(np.rot90(other, k))
    if abs(other.shape[1] / other.shape[0] / (w / h) - 1) > .02:            # thumbnails have black bars, some JPEGs are cut
        row['why'] = f'the two differ in shape: {other.shape[1]}x{other.shape[0]}'
        want = min(w / h, other.shape[1] / other.shape[0])
        a, other = (x[:, (x.shape[1] - round(x.shape[0] * want)) // 2:][:, :round(x.shape[0] * want)] for x in (a, other))
        tall = min(x.shape[0] / x.shape[1] for x in (a, other))
        a, other = (x[(x.shape[0] - round(x.shape[1] * tall)) // 2:][:round(x.shape[1] * tall)] for x in (a, other))
    size = (180, max(8, round(180 * a.shape[0] / a.shape[1])))
    s = _grey(other, size)
    row['like'], row['colour'] = round(_like(_grey(a, size), s), 3), round(float(np.abs(_cast(a) - _cast(other)).max()), 2)
    turned = {k: _like(_grey(np.rot90(a, k), size), s) for k in (1, 2, 3)}
    if max(turned.values()) > max(.4, row['like'] + .15):
        row['turned'] = 90 * max(turned, key=turned.get)
    if bad == 'ok':
        bad = 'turned' if row['turned'] else 'other' if row['like'] < .5 else 'colour' if row['colour'] > 1 else 'ok'
    return row | {'result': bad}


def sheet(rows, out, cell=(240, 176)):
    """contact sheet of what the user would see, worst first"""
    import cv2
    import numpy as np
    from PyQt6.QtGui import QImage

    from astrostudio.gui.landbrush import first_look
    n = max(1, min(8, len(rows)))
    page = np.full((-(-len(rows) // n) * cell[1], n * cell[0], 3), 34, np.uint8)
    for i, r in enumerate(rows):
        y, x = i // n * cell[1], i % n * cell[0]
        try:
            q = first_look(Path(r['file']))
        except Exception:  # noqa: BLE001
            q = None
        if q is not None:
            q = q.scaled(cell[0] - 8, cell[1] - 26, __import__('PyQt6.QtCore', fromlist=['Qt']).Qt.AspectRatioMode.KeepAspectRatio)
            q = q.convertToFormat(QImage.Format.Format_BGR888)
            a = np.frombuffer(q.constBits().asarray(q.bytesPerLine() * q.height()), np.uint8).reshape(q.height(), -1)[:, :3 * q.width()]
            page[y + 2:y + 2 + q.height(), x + 4:x + 4 + q.width()] = a.reshape(q.height(), q.width(), 3)
        cv2.putText(page, f"{r['result']} {Path(r['file']).stem[:26]}", (x + 4, y + cell[1] - 8), cv2.FONT_HERSHEY_SIMPLEX, .38,
                    (120, 230, 120) if r['result'] == 'ok' else (90, 120, 255), 1, cv2.LINE_AA)
    cv2.imencode('.jpg', page)[1].tofile(str(out))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder', nargs='?', default=str(Path(os.environ.get('ASTRO_GATE_DATA') or ROOT / 'gate' / 'data') / 'raw-mau'))
    ap.add_argument('--only', default='')
    ap.add_argument('--csv')
    ap.add_argument('--sheet')
    ap.add_argument('--jobs', type=int, default=6)
    o = ap.parse_args()
    skip = {'.part', '.txt', '.tsv', '.csv', '.jpg', '.md', '.json'}
    files = sorted(f for f in Path(o.folder).rglob('*') if f.is_file() and f.suffix.lower() not in skip and
                   o.only.lower() in str(f.relative_to(o.folder)).lower())
    if not files:
        print(f'raw_preview: no RAW samples in {o.folder}, nothing checked')
        return 0
    rows, t = [], time.time()
    with ProcessPoolExecutor(o.jobs) as ex:
        for job in as_completed([ex.submit(look, f) for f in files]):
            rows.append(job.result())
    rows.sort(key=lambda r: (r['result'] == 'ok', r['result'], r['file'].lower()))
    for r in rows:
        if r['result'] != 'ok':
            print(f"  {r['result']:7}{Path(r['file']).parent.name}/{Path(r['file']).name}  look {r['look_w']}x{r['look_h']}  raw "
                  f"{r['raw_w']}x{r['raw_h']}  like {r['like']}  colour {r['colour']}  own {r['own']}  {r['why']}")
    count = {}
    for r in rows:
        count[r['result']] = count.get(r['result'], 0) + 1
    print(f'raw_preview: {len(rows)} files, {count}, {time.time() - t:.0f} s')
    if o.csv:
        with open(o.csv, 'w', newline='', encoding='utf-8') as fh:
            w = csv.DictWriter(fh, FIELDS)
            w.writeheader()
            w.writerows(rows)
    if o.sheet:
        sheet(rows, o.sheet)
    return int(any(r['result'] in ('none', 'error', 'open', 'turned') for r in rows))


if __name__ == '__main__':
    sys.exit(main())
