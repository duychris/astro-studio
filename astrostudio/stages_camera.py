"""stack_camera: DSLR / mirrorless RAW (or CFA FITS) with any mix of darks, flats, bias, dark-flats.

Masters are built first. Lights are converted, calibrated, registered and stacked; large sets run in
batches registered onto one shared reference frame (bounded disk use), then `combine` merges them.
Recipe follows the case matrix in the astro skill (references/stacking.md)."""
import shutil
from pathlib import Path

import numpy as np
from astropy.io import fits

from . import camera
from .stages import _chunk, _link_or_copy, stage

ROLE_KEYS = ('lights', 'darks', 'flats', 'bias', 'darkflats')


def _files(v):
    """files and/or folders -> sorted list of RAW / FITS paths"""
    if not v:
        return []
    out = []
    for x in ([v] if isinstance(v, str) else v):
        x = Path(x)
        if x.is_dir():
            out += sorted(f for f in x.iterdir() if f.suffix.lower() in camera.RAW_EXT + camera.FITS_EXT)
        elif x.exists():
            out.append(x)
    return out


def _put(files, d, start=1):
    """link (same disk) or copy the frames into d with ordered names; FITS frames become light_NNNNN.fits"""
    for i, f in enumerate(files, start):
        if f.suffix.lower() in camera.FITS_EXT:
            _link_or_copy(f, d / f'light_{i:05d}.fits')
        else:
            _link_or_copy(f, d / f'raw_{i:05d}{f.suffix.lower()}')


def _convert_cmds(files, start=1):
    if files[0].suffix.lower() in camera.FITS_EXT:
        return []
    return [f'convert light -start={start} -out=.']


def _clean(d, *patterns):
    for pat in patterns:
        for f in list(d.glob(pat)):
            f.unlink()


@stage('stack_camera', version=2)
def st_stack_camera(ctx, p, art):
    lights = _files(p['lights'])
    if p.get('max_frames'):
        lights = lights[:int(p['max_frames'])]
    if not lights:
        raise RuntimeError('không thấy ảnh light nào')
    cal = {k: _files(p.get(k)) for k in ROLE_KEYS[1:]}
    ex = camera.read_exif(lights[0]) if lights[0].suffix.lower() in camera.RAW_EXT else {}
    cam = p.get('camera') or ex.get('camera') or ''
    masters = ctx.work / 'masters'
    masters.mkdir(exist_ok=True)

    def master(kind, files, cal_args='', how='rej 3 3 -nonorm'):
        out = masters / f'{kind}_stacked.fits'
        if out.exists() or not files:
            return out if out.exists() else None
        d = ctx.work / f'in_{kind}'
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir()
        _put(files, d)
        seq = 'light'
        cmds = _convert_cmds(files)
        if cal_args:
            cmds.append(f'calibrate light {cal_args} -prefix=pp_')
            seq = 'pp_light'
        cmds.append(f'stack {seq} {how} -32b -out=../masters/{kind}_stacked')
        ctx.log(f'   master {kind}: {len(files)} frames')
        ctx.siril.run(d, cmds, bits=16, name=f'master_{kind}.ssf')
        shutil.rmtree(d, ignore_errors=True)
        if not out.exists():
            raise RuntimeError(f'không tạo được master {kind}')
        return out

    m_bias = master('bias', cal['bias'])
    m_dark = master('dark', cal['darks'])
    m_dflat = master('darkflat', cal['darkflats'])
    m_flat = None
    if cal['flats']:
        if m_dflat:
            fcal = '-bias=../masters/darkflat_stacked.fits'
        elif m_bias:
            fcal = '-bias=../masters/bias_stacked.fits'
        else:
            off = None
            if m_dark:
                med = float(np.median(fits.getdata(m_dark)))
                off = int(round(med * 65535 if med <= 1.0 else med))
                src = 'median of the master dark'
            else:
                off = camera.black_level(cam)
                src = f'black level of {cam or "unknown camera"}'
            if off is None:
                ctx.log('   ! flats without bias and unknown black level: flats used uncalibrated')
                fcal = ''
            else:
                ctx.log(f'   flats calibrated with synthetic offset {off} ({src})')
                fcal = f'"-bias=={off}"'
        m_flat = master('flat', cal['flats'], fcal, 'rej 3 3 -norm=mul')

    def cal_cmds():
        """calibration of light_ in the batch folder; returns (commands, resulting sequence name)"""
        a = []
        if m_dark:
            a += ['-dark=../masters/dark_stacked.fits', '-cc=dark 3 3']
        elif m_bias:
            a.append('-bias=../masters/bias_stacked.fits')
        if m_flat:
            a.append('-flat=../masters/flat_stacked.fits')
        if cam.lower().startswith('fujifilm') and (m_dark or m_bias):
            a.append('-fix_xtrans')
        cfa = ['-cfa', '-equalize_cfa'] if m_flat else ['-cfa']
        if m_dark:
            return [f'calibrate light {" ".join(a + cfa)} -debayer -prefix=pp_'], 'pp_light'
        # no darks: find hot/cold pixels on the CFA frames before debayering
        return [f'calibrate light {" ".join(a + cfa)} -prefix=c_',
                'seqfind_cosme_cfa c_light 3 3 -prefix=cc_',
                'calibrate cc_c_light -debayer -prefix=pp_'], 'pp_cc_c_light'

    if not m_dark:
        ctx.log('   no darks: hot pixels are removed by cosmetic correction instead')
    if not m_flat:
        ctx.log('   no flats: vignetting is left to background extraction; dust spots stay')

    n = len(lights)
    rej = 'med -norm=addscale' if n < 8 else ('rej w 3 3 -norm=addscale -weight=wfwhm' if n <= 60
                                              else 'rej g 0.3 0.05 -norm=addscale -weight=wfwhm')
    filt = p.get('stack_filter', '' if n < 15 else '-filter-wfwhm=90% -filter-round=90%')

    # batch size from free disk: a 16-bit debayered frame is ~5-6x the raw file
    est = lights[0].stat().st_size * (6 if lights[0].suffix.lower() in camera.RAW_EXT else 3)
    free = shutil.disk_usage(ctx.work).free
    size = int(p.get('batch_size') or max(15, int(free * 0.45 / (2.5 * est))))
    batches = _chunk(lights, size)
    ctx.log(f'   {cam or "camera"}: {n} lights, {len(batches)} batch(es) of up to {size}; '
            f'darks {len(cal["darks"])}, flats {len(cal["flats"])}, bias {len(cal["bias"])}, '
            f'dark-flats {len(cal["darkflats"])}')

    def prepare(d, files, start):
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir()
        _put(files, d, start)
        cmds, seq = cal_cmds()
        if _convert_cmds(files):
            ctx.siril.run(d, _convert_cmds(files, start), bits=16, name='convert.ssf')
        _clean(d, 'raw_*')
        ctx.siril.run(d, cmds, bits=16, name='calibrate.ssf')
        _clean(d, 'light_*', 'c_light_*', 'cc_c_light_*')
        return seq

    stacks, info = [], []
    if len(batches) == 1:
        out = ctx.work / 'stk_cam_01.fits'
        if not out.exists():
            d = ctx.work / 'b_cam_01'
            seq = prepare(d, lights, 1)
            ctx.siril.run(d, [f'register {seq} -2pass', f'seqapplyreg {seq} -interp=lanczos4 {filt}'.strip()],
                          bits=16, name='register.ssf')
            _clean(d, f'{seq}_*')
            ctx.siril.run(d, [f'stack r_{seq} {rej} -output_norm -32b -out=../stk_cam_01'], bits=16, name='stack.ssf')
            shutil.rmtree(d, ignore_errors=True)
        stacks.append(str(out))
        info.append({'file': str(out), 'filter': '', 'frames': n})
    else:
        ref = ctx.work / 'ref.fits'
        if not ref.exists():
            k = min(30, n)
            sample = [lights[int(i * (n - 1) / max(1, k - 1))] for i in range(k)]
            d = ctx.work / 'refpick'
            seq = prepare(d, sample, 1)
            ctx.siril.run(d, [f'register {seq} -2pass'], bits=16, name='register.ssf')
            line = next(l for l in (d / f'{seq}_.seq').read_text().splitlines() if l.startswith("S '"))
            idx = int(line.split()[6]) + 1
            shutil.copyfile(sorted(d.glob(f'{seq}_*.fits'))[idx - 1], ref)
            ctx.log(f'   reference: sample frame {idx} of {k} ({sample[idx - 1].name})')
            shutil.rmtree(d, ignore_errors=True)
        for j, files in enumerate(batches, 1):
            out = ctx.work / f'stk_cam_{j:02d}.fits'
            if not out.exists():
                ctx.log(f'   batch {j}/{len(batches)}: {len(files)} frames')
                d = ctx.work / f'b_cam_{j:02d}'
                seq = prepare(d, files, 2)                       # slot 1 = the shared reference
                shutil.copyfile(ref, d / f'{seq}_00001.fits')
                (d / f'{seq}_.seq').unlink(missing_ok=True)
                ctx.siril.run(d, [f'setref {seq} 1', f'register {seq} -interp=lanczos4'], bits=16, name='register.ssf')
                _clean(d, f'{seq}_*')
                ctx.siril.run(d, [f'unselect r_{seq} 1 1',
                                  f'stack r_{seq} {rej} -output_norm -32b -filter-included {filt}'
                                  f' -out=../stk_cam_{j:02d}'], bits=16, name='stack.ssf')
                shutil.rmtree(d, ignore_errors=True)
                if not out.exists():
                    raise RuntimeError(f'batch {j} was not stacked')
            stacks.append(str(out))
            info.append({'file': str(out), 'filter': '', 'frames': len(files)})

    for s in stacks:
        camera.upright_fits(s, p.get('orient'), ctx.log)
    meta = {'camera': cam, 'focal': p.get('focal') or ex.get('focal'),
            'pixelsize': p.get('pixelsize') or camera.pixel_size(cam), 'sensor': p.get('sensor') or camera.spcc_sensor(cam),
            'exposure': ex.get('exposure'), 'iso': ex.get('iso'), 'target': p.get('target')}
    if p.get('ra') is not None and p.get('dec') is not None:
        meta['ra'], meta['dec'] = float(p['ra']), float(p['dec'])
    elif p.get('target'):
        hit = camera.lookup(p['target'])
        if hit:
            meta['ra'], meta['dec'] = hit[0], hit[1]
            ctx.log(f'   target {p["target"]} -> {hit[2]} RA {hit[0]:.3f} Dec {hit[1]:.3f}')
        else:
            ctx.log(f'   ! target "{p["target"]}" not found in the Messier/NGC/IC catalogues')
    meta = {k: v for k, v in meta.items() if v not in (None, '')}
    return {'stacks': stacks, 'stacks_aligned': True, 'stacks_info': info, 'meta': {**art.get('meta', {}), **meta}}
