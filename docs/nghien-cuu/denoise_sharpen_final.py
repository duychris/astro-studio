"""The trial taken to finished pictures: Cosmic Clarity's and our noise reduction, each through star removal, sky flattening and
the project's own finish settings. The projects are only read; the middle steps go to a work folder and are reused.

    python -s docs/nghien-cuu/denoise_sharpen_final.py <work folder> <output folder> <project> <cc|new> [nebula amount]"""
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent.parent)]
from astrostudio import detail as ds  # noqa: E402
from astrostudio import finishing, stages, starless  # noqa: E402
from astrostudio.imageio import load_fits_rgb, write_jpg  # noqa: E402
from astrostudio.presets import FINISH  # noqa: E402

HOME = Path.home() / 'Pictures/AstroStudio'


def main(work, out, name, way, amount):
    t0 = time.time()

    def log(s):
        print(f'[{name} {way} {time.time() - t0:4.0f}s] {str(s).strip()}', flush=True)
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    f, g = work / f'{name}_{way}_full.npy', work / f'{name}_{way}_starless.npy'
    if not g.exists():
        cache = HOME / name / 'cache'
        if way == 'cc':
            full = load_fits_rgb(cache / '06_denoise/dn.fits').astype(np.float32)
        else:
            full = ds.run(load_fits_rgb(cache / '04_spcc/pcc.fits').astype(np.float32), log=log)[1]
        last = [-10]

        def progress(p):
            if p >= last[0] + 10:
                last[0] = p
                log(f'tách sao {p} %')
        empty = full.max(2) <= 0
        sl, _ = starless.remove_stars(full, log=log, keep=empty if empty.any() else None, progress=progress)
        np.save(f, full)
        np.save(g, sl)
    full, sl = np.load(f), np.load(g)
    if way == 'new' and amount:
        full, sl = ds.sharpen_nebula(full, sl, amount, log)
    model, _ = stages.fit_background(sl)
    model -= float(np.median(model))
    full, sl = np.maximum(full - model, 0), np.maximum(sl - model, 0)
    st = json.loads((HOME / name / 'project.json').read_text(encoding='utf-8'))['pipeline']
    p = dict(next(s for s in st if s['stage'] == 'finish')['params'])
    par = {**FINISH.get(p.pop('preset', 'clean')), **p}
    final, neb = finishing.finish(full, sl, par, log=log)
    tag = f'{name}_{"2_cosmic-clarity" if way == "cc" else "4_moi"}' + (f'_net{amount:g}' if way == 'new' else '')
    np.save(work / f'{tag}.npy', (np.clip(final, 0, 1) * 255).round().astype(np.uint8))
    write_jpg(out / f'{tag}.jpg', final, 95)
    log(f'XONG: {tag}.jpg')


if __name__ == '__main__':
    a = sys.argv
    main(Path(a[1]), Path(a[2]), a[3], a[4], float(a[5]) if len(a) > 5 else .8)
