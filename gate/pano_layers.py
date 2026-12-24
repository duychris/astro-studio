"""A real panorama built small with one photo left out, exported with everything for Photoshop. The project is only read.
  python -s gate/pano_layers.py <pano project, aligned> <new folder> [megapixels, 3]"""
import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from astrostudio import imageio, mwlayers, nightscape, stages  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')
src, root = Path(sys.argv[1]), Path(sys.argv[2])
(root / 'view').mkdir(parents=True); (root / 'export').mkdir()
align = next(src.glob('cache/*pano_align'))
bad, t0 = [], time.time()


def check(what, ok, note=''):
    print('ok  ' if ok else 'FAIL', what, note, flush=True)
    bad.extend([] if ok else [what])


def read(f):
    a = cv2.imdecode(np.fromfile(str(f), np.uint8), cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
    return a[..., [2, 1, 0, *range(3, a.shape[2])]]


said = []
ctx = lambda d: SimpleNamespace(work=root / d, root=root, log=said.append, siril=None)  # noqa: E731
name = next(f['name'] for f in json.loads((align / 'align.json').read_text(encoding='utf-8'))['frames'] if f.get('sol'))
view = {'frame': 'all', 'mp': float(sys.argv[3]) if len(sys.argv) > 3 else 3., 'as_shot': True, 'skip': [name]}
base = {'pano': str(align / 'align.json')}
made = {**base, **stages.REGISTRY['pano_view'](ctx('view'), view, base)}
print(f'built in {time.time() - t0:.0f} s', flush=True)
(root / 'project.json').write_text(json.dumps({'pipeline': [{'stage': 'pano_view', 'params': view}], 'state': {'01_pano_view': {'art': made}}}), encoding='utf-8')
lin = imageio.load_fits_rgb(made['linear'])
how = json.loads(Path(made['sky_info']).read_text(encoding='utf-8'))
pic = mwlayers.srgb(np.clip(lin - nightscape.PEDESTAL, 0, 1) * how['unit'])
imageio.write_tif16(root / 'done.tif', pic)
art = {**made, 'image': str(root / 'done.tif')}
cut = [0, .1, .4, .2]                                  # off each side
t = time.time()
out = stages.REGISTRY['export'](ctx('export'), {'name': 'thu', 'layers': ['parts', 'photos', 'clear'], 'crop': cut, 'formats': ['tif', 'jpg']}, art)['outputs']
print(f'{len(out)} files in {time.time() - t:.0f} s, {sum(Path(f).stat().st_size for f in out) / 1e6:.0f} MB', flush=True)
main = read(root / 'output' / 'thu_16bit.tif')
sky, land = (read(root / 'output' / f'thu_{k}.tif') for k in ('troi', 'tien_canh'))
photos = sorted((root / 'output' / 'thu_layers').glob('*.tif'))
check('every file is as large as the picture', {read(f).shape for f in photos} | {sky.shape, land.shape} == {main.shape}, main.shape)
check('the empty corners are see-through', set(np.unique(main[..., 3])) == {0., 1.} and main[main[..., 3] == 0][:, :3].max() < .02)
low = lambda a: cv2.GaussianBlur(a[..., :3], (0, 0), 2)  # noqa: E731
m = cv2.erode((np.minimum(main[..., 3], sky[..., 3]) > .99).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
m &= np.arange(len(m))[:, None] < .5 * len(m)
off = np.abs(low(sky) - low(main)).max(-1)[m]
check('the sky lies exactly on the picture and has its colours', np.median(off) < .004 and np.percentile(off, 99) < .02, f'{np.median(off):.4f} {np.percentile(off, 99):.4f}')
star = lambda a: cv2.GaussianBlur(a[..., 1], (0, 0), 1) - cv2.GaussianBlur(a[..., 1], (0, 0), 4)  # noqa: E731
sharp = np.corrcoef(star(sky)[m], star(main)[m])[0, 1]
check('star for star', sharp > .95, f'{sharp:.3f}')
tot, wt = 0., 0.
for f in photos:
    a = read(f)
    tot, wt = tot + a[..., :3] * a[..., 3:], wt + a[..., 3:]
m &= wt[..., 0] >= 1
off = np.abs(low(tot / np.maximum(wt, 1e-6)) - low(main)).max(-1)[m]
check('the single photos together give the picture', np.median(off) < .02, f'{np.median(off):.4f}, {len(photos)} photos')
(root / 'output' / 'thu_layers' / 'mine.txt').write_text('x')
again = stages.REGISTRY['export'](ctx('export'), {'name': 'thu', 'layers': ['photos'], 'crop': [.3, .3, .3, .3], 'formats': ['jpg']}, art)['outputs']
check("somebody else's file in the folder: written beside it", all('thu_v2' in f for f in again) and (root / 'output' / 'thu_layers' / 'mine.txt').exists(), Path(again[0]).name)
one = stages.REGISTRY['export'](ctx('export'), {'name': 'thu_v2', 'layers': ['photos'], 'crop': [.45, .3, .5, .65], 'formats': ['jpg']}, art)['outputs']
left = {str(f) for f in (root / 'output' / 'thu_v2_layers').iterdir()}
check('layers of an earlier export that no longer belong are gone', left == {f for f in one if f.endswith('.tif')} and len(left) < len(again), f'{len(again) - 1} -> {len(left)}')
print('FAILED: ' + ', '.join(bad) if bad else 'ALL OK', f'{time.time() - t0:.0f} s')
sys.exit(bool(bad))
