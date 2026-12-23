"""Full-size trial pictures and comparison sheets for the owner. The projects are only read.

    python -s docs/nghien-cuu/denoise_sharpen_sheet.py <output folder> [name ...]"""
import sys
import time
from pathlib import Path

import cv2
import numpy as np
from astropy.io import fits

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent.parent)]
from astrostudio import detail as ds  # noqa: E402
from astrostudio.imageio import load_fits_rgb  # noqa: E402

HOME = Path.home() / 'Pictures/AstroStudio'
# name: before, after Cosmic Clarity (or None), places to show at 200 % (y, x as shares)
SETS = {'M42_D600': (HOME / 'M42_D600/cache/04_spcc/pcc.fits', HOME / 'M42_D600/cache/06_denoise/dn.fits', None),
        'D600': (HOME / 'D600/cache/04_spcc/pcc.fits', HOME / 'D600/cache/06_denoise/dn.fits', None),
        'D4': (HOME / 'result1/cache/03_spcc/stars.fits', HOME / 'result1/cache/05_denoise/dn.fits', None),
        'M31': (HERE.parent.parent / 'gate/data/m31/stack_b1.fits', None, None)}


def places(L, n=360, count=3):
    """The most structured nebula, a middling place and the quiet sky"""
    H, W = L.shape
    s = cv2.resize(ds.blur(L, 4), (W // 8, H // 8), interpolation=cv2.INTER_AREA)
    t = np.log(np.maximum(cv2.blur(np.abs(ds.blur(s, 1) - ds.blur(s, 6)), (n // 8, n // 8)), 1e-9))
    m = n // 8
    inner = t[m:-m, m:-m]
    out = []
    for q in (99.7, 85, 25)[:count]:
        d = np.abs(inner - np.percentile(inner, q))
        y, x = np.unravel_index(np.argmin(d), d.shape)
        out.append((int((y + m) * 8 - n // 2), int((x + m) * 8 - n // 2)))
    return out


def label(img, text):
    cv2.rectangle(img, (0, 0), (18 + 15 * len(text), 40), (0, 0, 0), -1)
    cv2.putText(img, text, (10, 28), cv2.FONT_HERSHEY_SIMPLEX, .8, (255, 255, 255), 2, cv2.LINE_AA)
    return img


def main(out, names):
    out.mkdir(parents=True, exist_ok=True)
    for i, name in enumerate(names, 1):
        t0 = time.time()
        src, cc, _ = SETS[name]
        print(f'[{i}/{len(names)}] {name}: đọc ảnh', flush=True)
        a = load_fits_rgb(src).astype(np.float32)
        print(f'   {a.shape[1]} x {a.shape[0]}', flush=True)
        soft = ds.run(a, luma=.6, colour=.8, keep=.45, target=.8, log=lambda s: print(s, flush=True))[1]
        full = ds.run(a, log=lambda s: print(s, flush=True))[1]
        med = np.median(a[::4, ::4], (0, 1))
        sg = 1.4826 * np.median(np.abs(a[::4, ::4] - med))
        view = lambda v: (np.clip(np.arcsinh((v - med) / sg / 1.5) / 6 + .16, 0, 1)[..., ::-1] * 255).astype(np.uint8)  # noqa: E731
        shots = [('1 GOC', view(a))]
        if cc:
            shots.append(('2 COSMIC CLARITY', view(load_fits_rgb(cc))))
        shots += [('3 MOI, NHE', view(soft)), ('4 MOI, MANH', view(full))]
        for k, (y, x) in enumerate(places(a.mean(2)), 1):
            row = [label(cv2.resize(v[y:y + 360, x:x + 360], None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST), t) for t, v in shots]
            if len(row) == 3:
                row.append(np.zeros_like(row[0]))
            cv2.imwrite(str(out / f'{name}_{k}_so-sanh.png'), np.vstack([np.hstack(row[:2]), np.hstack(row[2:])]))
        cv2.imwrite(str(out / f'{name}_ca-anh_4.jpg'), shots[-1][1], [cv2.IMWRITE_JPEG_QUALITY, 93])
        print(f'   xong sau {time.time() - t0:.0f} giây', flush=True)
    print('XONG HET', flush=True)


if __name__ == '__main__':
    main(Path(sys.argv[1]), sys.argv[2:] or list(SETS))
