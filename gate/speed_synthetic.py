"""Bit-exactness and optimization checks for starless, detail, panosolve and stages_pano on synthetic data.

    python -s gate/speed_synthetic.py                    # checks determinism + optimization invariants
    ASTRO_OLD=<old_repo> python -s gate/speed_synthetic.py   # compares SHA-256 and timing against old code
"""
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
from astropy.io import fits

ROOT = Path(__file__).resolve().parents[1]
if '--worker' not in sys.argv and str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _feed(h, val):
    """Feed nested Python/NumPy values into a SHA-256 hash, ignoring wall-clock 'seconds' metadata."""
    if isinstance(val, dict):
        for k in sorted(val):
            if k == 'seconds':
                continue
            h.update(k.encode('utf-8'))
            _feed(h, val[k])
    elif isinstance(val, (list, tuple)):
        h.update(f'[{len(val)}]'.encode('ascii'))
        for item in val:
            _feed(h, item)
    elif isinstance(val, bool):
        h.update(b'T' if val else b'F')
    elif isinstance(val, (int, np.integer)):
        h.update(np.int64(val).tobytes())
    elif isinstance(val, (float, np.floating)):
        h.update(np.float64(val).tobytes())
    elif isinstance(val, np.ndarray):
        h.update(f'{val.shape}:{val.dtype}'.encode('ascii'))
        h.update(np.ascontiguousarray(val).tobytes())
    elif val is None:
        h.update(b'N')
    else:
        h.update(str(val).encode('utf-8'))


def _numbers(val, name=''):
    """Every number of a nested value with its name, in a fixed order, without the wall-clock 'seconds'."""
    if isinstance(val, dict):
        return [x for k in sorted(val) if k != 'seconds' for x in _numbers(val[k], k)]
    if isinstance(val, (list, tuple, np.ndarray)):
        return [x for v in val for x in _numbers(v, name)]
    return [[name, float(val)]] if isinstance(val, (int, float, np.number)) else []


def _apart(one, two):
    """How far two runs are apart, in shares of what is allowed, about a thousandth of a pixel for each: 0.001 for the lens centre
    (pixels), 0.01 for a residual (arc seconds), a millionth of the value plus 1e-6 for the rest (directions, focal length)."""
    if [k for k, _ in one] != [k for k, _ in two]:
        return np.inf, 'not the same numbers'
    far = [(abs(a - b) / ({'cx': 1e-3, 'cy': 1e-3, 'resid_arcsec': 0.01}.get(k, 1e-6 + 1e-6 * abs(a))), f'{k} {a!r} {b!r}') for (k, a), (_, b) in zip(one, two)]
    return max(far)


def _sha256(*vals):
    h = hashlib.sha256()
    for v in vals:
        _feed(h, v)
    return h.hexdigest()


def _make_sky(h=900, w=1400, n_stars=320, seed=11):
    """Synthetic starry sky with smooth nebula, blotchy grain, and bright + faint Moffat-like stars."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    neb = np.exp(-((xx - w * 0.45) ** 2 + (yy - h * 0.5) ** 2) / (2 * 180.0 ** 2))
    img = (0.015 + 0.04 * neb[..., None] * np.array([1.0, 0.45, 0.55], np.float32)).astype(np.float32)
    dots = np.zeros((h, w, 3), np.float32)
    ys = rng.integers(14, h - 14, n_stars)
    xs = rng.integers(14, w - 14, n_stars)
    amp = np.minimum(0.08 * rng.pareto(1.2, n_stars) + 0.04, 8.0).astype(np.float32)
    tint = (1.0 + rng.uniform(-0.2, 0.2, (n_stars, 1)) * np.array([1.0, 0.0, -1.0])).astype(np.float32)
    dots[ys, xs] = amp[:, None] * tint
    stars = np.dstack([cv2.GaussianBlur(dots[..., c], (0, 0), s) for c, s in enumerate((1.3, 1.3, 1.45))])
    grain = cv2.GaussianBlur(rng.normal(0.0, 0.0008, (h, w, 3)).astype(np.float32), (0, 0), 0.7)
    return np.clip(img + stars + grain, 0.0, 1.0).astype(np.float32)


def _make_pano_fits(folder, n=6, h=480, w=640, seed=17):
    """Create n synthetic 16-bit debayered FITS frames with stars, fixed hot pixels, and one trailed frame."""
    rng = np.random.default_rng(seed)
    src_dir, raw_dir = folder / 'fits_src', folder / 'raws'
    src_dir.mkdir(parents=True, exist_ok=True)
    raw_dir.mkdir(parents=True, exist_ok=True)
    hot_y = rng.integers(10, h - 10, 24)
    hot_x = rng.integers(10, w - 10, 24)
    exif, files = [], []
    for i in range(n):
        base = 700.0 + rng.normal(0.0, 14.0, (h, w, 3)).astype(np.float32)
        stars = np.zeros((h, w), np.float32)
        if i < n - 1:
            sy = rng.integers(16, h - 16, 120)
            sx = rng.integers(16, w - 16, 120)
            stars[sy, sx] = rng.uniform(4000.0, 28000.0, 120).astype(np.float32)
            stars = cv2.GaussianBlur(stars, (0, 0), 1.4)
        else:
            for _ in range(40):
                y0, x0 = int(rng.integers(24, h - 24)), int(rng.integers(24, w - 36))
                cv2.line(stars, (x0, y0), (x0 + 14, y0 + 4), float(rng.uniform(3000.0, 12000.0)), 1, cv2.LINE_AA)
            stars = cv2.GaussianBlur(stars, (0, 0), 1.0)
        img = np.clip(base + stars[..., None], 0.0, 65535.0).astype(np.uint16)
        img[hot_y, hot_x] = np.minimum(img[hot_y, hot_x].astype(np.int32) + 4000, 65535).astype(np.uint16)
        fits.writeto(src_dir / f'src_{i:02d}.fits', np.flipud(img).transpose(2, 0, 1), overwrite=True)
        raw = raw_dir / f'IMG_{i:04d}.nef'
        raw.write_bytes(str(i).encode('ascii'))
        files.append(str(raw))
        expo = 15.0 if i < n - 1 else 30.0
        exif.append({
            'camera': 'Nikon Z 8', 'exposure': expo, 'iso': 1600, 'fnumber': 2.8,
            'focal': 35.0, 'orientation': 1, 'date': f'2026:01:01 00:{i:02d}:00',
        })
    (folder / 'pano_meta.json').write_text(json.dumps({'files': files, 'exif': exif}), encoding='utf-8')


def _make_pano_solve(folder):
    """Build 7 synthetic wide-field pano frames (frame 3 blinded by town lights)."""
    from astrostudio import panosolve, widesolve
    cat, mag, _ = widesolve.catalogue()
    rng = np.random.default_rng(3)
    ra, dec = panosolve.rad(265.0), panosolve.rad(22.0)
    zen = np.array([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)])
    north = np.array([0.0, 0.0, 1.0]) - zen[2] * zen
    north /= np.linalg.norm(north)
    east = np.cross(north, zen)
    w, h, f = 4140, 2760, 1610.0
    arrays, meta = {}, []
    for i in range(7):
        az, alt, t = panosolve.rad(100.0 + 28.0 * i), panosolve.rad(24.0), 40.0 * i
        hor = np.cos(az) * north + np.sin(az) * east
        fwd, up = np.cos(alt) * hor + np.sin(alt) * zen, np.cos(alt) * zen - np.sin(alt) * hor
        R = panosolve.Rz(panosolve.SID * t) @ np.stack([np.cross(up, fwd), up, fwd], 1)
        ground_up = cat @ (panosolve.Rz(panosolve.SID * t) @ zen)
        v = cat @ R
        k = (v[:, 2] > 0.2) & (ground_up > 0.03) & (mag < 5.6)
        xy = widesolve.vec2pix(v[k], w, h, f, k1=-0.02, parity=-1, cx=6.0, cy=-12.0)
        m = mag[k]
        inside = (xy > 5).all(1) & (xy[:, 0] < w - 5) & (xy[:, 1] < h - 5)
        xy, m = xy[inside] + rng.normal(0.0, 0.3, (int(inside.sum()), 2)), m[inside]
        xy = xy[np.argsort(m + rng.normal(0.0, 0.2, len(m)))]
        if i == 3:
            xy = np.concatenate([np.c_[rng.uniform(800, 3000, 25), rng.uniform(2000, 2600, 25)], xy])
        arrays[f'xy_{i}'] = xy.astype(np.float64)
        meta.append({'name': f'f{i}', 't': t, 'w': w, 'h': h, 'exp': 20.0})
    np.savez(folder / 'pano_solve.npz', **arrays)
    (folder / 'pano_solve.json').write_text(json.dumps({'f0': f * 1.04, 'frames': meta}), encoding='utf-8')
    return True


def _opened(files, *_):
    """The debayered frame that stands behind each made-up RAW file, in the numbers of the sensor"""
    from astrostudio.imageio import load_fits_rgb
    for f in files:
        yield load_fits_rgb(Path(f).parent.parent / 'fits_src' / f'src_{int(Path(f).read_bytes()):02d}.fits') * np.float32(65535)


def _worker_main(repo_path, data_dir):
    """Run all synthetic workloads against `repo_path` in an isolated process and print JSON {sha256, sec}."""
    repo = Path(repo_path).resolve()
    data = Path(data_dir).resolve()
    sys.path.insert(0, str(repo))
    import astrostudio
    from astrostudio import detail, panosolve, stages_pano, starless

    loaded = Path(astrostudio.__file__).resolve()
    if loaded.parent.parent != repo:
        raise RuntimeError(f'loaded astrostudio from {loaded}, expected inside {repo}')

    quiet = lambda *_: None  # noqa: E731
    stages_pano.colour_frames = _opened
    out = {}
    sky = np.load(data / 'sky.npy')

    # 1. starless (900x1400 -> 2 blocks)
    t0 = time.perf_counter()
    sl, hole = starless.remove_stars(sky, log=quiet)
    out['starless'] = {'sha256': _sha256(sl, hole), 'sec': round(time.perf_counter() - t0, 3)}

    # 2. detail.denoise
    t0 = time.perf_counter()
    dn, sig = detail.denoise(sky, log=quiet)
    out['denoise'] = {'sha256': _sha256(dn, sig), 'sec': round(time.perf_counter() - t0, 3)}

    # 3. detail.sharpen (block=400 on 900x1400 -> 8 overlapping blocks)
    t0 = time.perf_counter()
    sh = detail.sharpen(dn, sig, block=400, log=quiet)
    out['sharpen'] = {'sha256': _sha256(sh), 'sec': round(time.perf_counter() - t0, 3)}

    # 4. stages_pano._prepare (6 frames: 4 + 2 batches)
    meta = json.loads((data / 'pano_meta.json').read_text(encoding='utf-8'))
    with tempfile.TemporaryDirectory(prefix='spd_prep_') as wd:
        ctx = SimpleNamespace(work=Path(wd), log=quiet)
        files = [Path(p) for p in meta['files']]
        t0 = time.perf_counter()
        frames, size, hot, sat, focal = stages_pano._prepare(ctx, files, meta['exif'], 600.0, 0.5, lambda *_: None)
        dt = time.perf_counter() - t0
        packed = [
            size, sat, focal, hot,
            [(fr.name, fr.t, fr.w, fr.h, fr.exp, fr.level, fr.short, fr.weight, fr.held, fr.xy, np.load(fr.file))
             for fr in frames],
        ]
        out['pano_prepare'] = {'sha256': _sha256(packed), 'sec': round(dt, 3)}

    # 5. panosolve.solve_frames (when catalogue data was prepared)
    solve_json = data / 'pano_solve.json'
    if solve_json.exists():
        sm = json.loads(solve_json.read_text(encoding='utf-8'))
        with np.load(data / 'pano_solve.npz') as z:
            frames = []
            for i, r in enumerate(sm['frames']):
                fr = panosolve.Frame(r['name'], r['t'], z[f'xy_{i}'].copy(), r['w'], r['h'])
                fr.exp = r['exp']
                frames.append(fr)
        t0 = time.perf_counter()
        lens, t_ref = panosolve.solve_frames(frames, sm['f0'], log=quiet)
        dt = time.perf_counter() - t0
        packed = [lens, t_ref, [(fr.name, fr.sweep, fr.sol) for fr in frames]]
        out['pano_solve'] = {'sha256': _sha256(packed), 'sec': round(dt, 3), 'numbers': _numbers(packed)}

    print(json.dumps(out))


def _run_worker(repo_path, data_dir):
    cmd = [sys.executable, '-s', str(Path(__file__).resolve()), '--worker', str(repo_path), str(data_dir)]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(f'worker failed ({repo_path}):\n{res.stderr.strip() or res.stdout.strip()}')
    return json.loads(res.stdout.strip().splitlines()[-1])


def _check_invariants(check, tmp):
    """Deterministic checks verifying each optimization and safety guard (fail on unoptimized code)."""
    from astrostudio import detail, panosolve, stages_pano, starless

    quiet = lambda *_: None  # noqa: E731
    cpus = os.cpu_count() or 1
    cap = min(12, cpus)

    # 3. detail: denoise calls star_places(..., 8) once; sharpen hoists cv2.flip out of loop
    rng = np.random.default_rng(5)
    grid = np.full((200, 200, 3), 0.02, np.float32)
    pts = np.zeros((200, 200), np.float32)
    for y in (30, 70, 110, 150):
        for x in (30, 70, 110, 150):
            pts[y, x] = 1.5
    pts[175, 175] = 8.0                                  # bright anchor so the 16 stars stay under 0.5 * L.max()
    grid = np.clip(grid + cv2.GaussianBlur(pts, (0, 0), 1.4)[..., None] + rng.normal(0.0, 0.0005, grid.shape),
                   0.0, 1.0).astype(np.float32)

    leads = []
    orig_sp = detail.star_places

    def _spy_sp(det, sig, ratio, lead=0):
        leads.append(lead)
        return orig_sp(det, sig, ratio, lead)

    detail.star_places = _spy_sp
    try:
        dn, sig = detail.denoise(grid, log=quiet)
    finally:
        detail.star_places = orig_sp

    flips = [0]
    orig_flip = cv2.flip

    def _spy_flip(*a, **kw):
        flips[0] += 1
        return orig_flip(*a, **kw)

    cv2.flip = _spy_flip
    try:
        detail.sharpen(dn, sig, rounds=6, block=200, log=quiet)
    finally:
        cv2.flip = orig_flip
    check('detail: denoise shares star_places(8) and sharpen hoists cv2.flip',
          sorted(leads) == [0, 8] and 1 <= flips[0] <= 2,
          f'star_places_leads={leads}, cv2_flips={flips[0]}')

    # 4. stages_pano: parallel frame execution when > 1 CPU
    if cpus > 1:
        prep_dir = tmp / 'par_prep'
        _make_pano_fits(prep_dir, n=2, h=160, w=240, seed=21)
        pmeta = json.loads((prep_dir / 'pano_meta.json').read_text(encoding='utf-8'))
        b2 = threading.Barrier(2, timeout=0.6)
        met_prep = [True]
        orig_detect = stages_pano.detect
        orig_trails = stages_pano.detect_trails

        def _par_detect(*a, **kw):
            try:
                b2.wait()
            except threading.BrokenBarrierError:
                met_prep[0] = False
            return orig_detect(*a, **kw)

        def _par_trails(*a, **kw):
            try:
                b2.wait()
            except threading.BrokenBarrierError:
                met_prep[0] = False
            return orig_trails(*a, **kw)

        keep_open, stages_pano.colour_frames = stages_pano.colour_frames, _opened
        stages_pano.detect, stages_pano.detect_trails = _par_detect, _par_trails
        work = prep_dir / 'work'
        work.mkdir()
        try:
            ctx = SimpleNamespace(work=work, log=quiet)
            stages_pano._prepare(ctx, [Path(p) for p in pmeta['files']], pmeta['exif'], 600.0, 0.5, lambda *_: None)
        finally:
            stages_pano.detect, stages_pano.detect_trails = orig_detect, orig_trails
            stages_pano.colour_frames = keep_open

        check('stages_pano: frames run concurrently across threads',
              met_prep[0], f'stages_pano={met_prep[0]}')


def run(check):
    with tempfile.TemporaryDirectory(prefix='gate_speed_', ignore_cleanup_errors=True) as d:
        tmp = Path(d)
        np.save(tmp / 'sky.npy', _make_sky())
        _make_pano_fits(tmp)
        _make_pano_solve(tmp)

        old_repo = os.environ.get('ASTRO_OLD')
        if old_repo:
            ref = _run_worker(old_repo, tmp)
            cur = _run_worker(ROOT, tmp)
            for name in cur:
                same = name in ref and cur[name]['sha256'] == ref[name]['sha256']
                note = (f"old {ref[name]['sec']:.2f}s -> new {cur[name]['sec']:.2f}s, "
                        f"sha256={cur[name]['sha256'][:12]}") if name in ref else 'missing in ASTRO_OLD'
                check(f'speed bit-exact ({name}): new matches ASTRO_OLD', same, note)
        else:
            r1 = _run_worker(ROOT, tmp)
            r2 = _run_worker(ROOT, tmp)
            for name in r1:
                same = r1[name]['sha256'] == r2[name]['sha256']
                note = f"run1 {r1[name]['sec']:.2f}s, run2 {r2[name]['sec']:.2f}s, sha256={r1[name]['sha256'][:12]}"
                how = 'bit-for-bit'
                if 'numbers' in r1[name] and (sys.platform, platform.machine()) == ('darwin', 'x86_64'):
                    # Apple's Accelerate rounds the last digits differently from run to run on an Intel chip (measured 2026-12-26)
                    share, what = _apart(r1[name]['numbers'], r2[name]['numbers'])
                    same, how = share <= 1, 'to a thousandth of a pixel'
                    note += f', {share:.3f} of what is allowed: {what}'
                check(f'speed determinism ({name}): two runs match {how}', same, note)

        _check_invariants(check, tmp)


if __name__ == '__main__':
    if len(sys.argv) >= 4 and sys.argv[1] == '--worker':
        _worker_main(sys.argv[2], sys.argv[3])
        sys.exit(0)
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    fails = []

    def _check(name, ok, note=''):
        print(f"{'PASS' if ok else 'FAIL'}  {name}  {note}", flush=True)
        if not ok:
            fails.append(name)

    run(_check)
    sys.exit(1 if fails else 0)
