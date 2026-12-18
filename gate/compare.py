"""Compare engine outputs with the approved files. usage: compare.py a b [a b ...]"""
import sys
import numpy as np
import cv2
from astropy.io import fits


def load(p):
    if p.lower().endswith(('.tif', '.tiff')):
        return cv2.imread(p, cv2.IMREAD_UNCHANGED).astype(np.float64) / 65535
    a = fits.getdata(p).astype(np.float64)
    return a / 65535 if a.max() > 2 else a


args = sys.argv[1:]
for a, b in zip(args[::2], args[1::2]):
    x, y = load(a), load(b)
    name = a.replace('\\', '/').split('/')[-1] + ' vs ' + b.replace('\\', '/').split('/')[-1]
    if x.shape != y.shape:
        print(f'{name}: SHAPE {x.shape} vs {y.shape}  FAIL')
        continue
    d = np.abs(x - y)
    rng = max(float(np.percentile(y, 99.9) - np.percentile(y, 0.1)), 1e-9)
    psnr = 10 * np.log10(rng ** 2 / max(float((d ** 2).mean()), 1e-30))
    exact = int((d == 0).mean() * 1000) / 10
    print(f'{name}: shape {x.shape}  mean|d| {d.mean() / rng:.2e}  max|d| {d.max() / rng:.2e} (of range)  '
          f'identical {exact}%  PSNR {psnr:.1f} dB  {"PASS" if psnr > 50 else "CHECK" if psnr > 35 else "FAIL"}')
