"""Combine stacks from any camera, lens or night by their sky coordinates (plate solve), not by star patterns.

The 'combine' step comes here when its params say align='wcs'; without that it is unchanged.

Params (all optional):
  frame    'ref' (default): the output grid is the reference stack's own grid, so the reference is copied
           without resampling. 'union': a grid around every stack (projects made before 2026-12-22).
           'mosaic': fields side by side joined into one picture (mosaic.py). 'auto': the plate solves tell which
           of 'mosaic' and 'ref' fits.
  level_sky  mosaic only: flatten each stack's sky first (stacks made without flats).
  ref      which stack sets the frame, the brightness and the colour: index (0-based) or file name.
           Default: the stack that covers the largest piece of sky.
  scale    output arcsec/px (number) or 'finest'; default the reference's scale.
  degree   order of the sky-difference fit, 0..2; default from how much each stack overlaps.
  feather  px over which a stack fades in at its edges; default 1 % of the frame (at least 6).
  edge_depth, crop (False keeps the full frame)."""
import json
import re
from pathlib import Path

import numpy as np
import cv2
from astropy.io import fits

from . import wcsalign
from .imageio import imwrite

_WCS_KEY = re.compile(r'^(CTYPE\d|CRVAL\d|CRPIX\d|CDELT\d|CUNIT\d|CROTA\d|CD\d_\d|PC\d_\d|PV\d_\d+|PS\d_\d+|'
                      r'A_ORDER|B_ORDER|AP_ORDER|BP_ORDER|A_\d_\d|B_\d_\d|AP_\d_\d|BP_\d_\d|A_DMAX|B_DMAX|'
                      r'LONPOLE|LATPOLE|RADESYS|RADECSYS|EQUINOX|EPOCH|WCSAXES|WCSNAME|MJDREF|DATEREF)$')


def _header_meta(h):
    out = {}
    for key, name in (('XPIXSZ', 'pixelsize'), ('FOCALLEN', 'focal'), ('INSTRUME', 'camera')):
        v = h.get(key)
        if v not in (None, ''):
            out[name] = str(v).strip() if name == 'camera' else float(v)
    return out


def describe_stack(path):
    """What the Import screen shows for one stacked FITS, from its header only (fast)."""
    h = fits.getheader(path)
    w = wcsalign.read_wcs(h)
    nx, ny = int(h.get('NAXIS1', 0)), int(h.get('NAXIS2', 0))
    meta = _header_meta(h)
    if w is not None:
        scale, solved = wcsalign.pixel_scale(w), True
    elif meta.get('focal') and meta.get('pixelsize'):
        scale, solved = 206.265 * meta['pixelsize'] / meta['focal'], False
    else:
        scale, solved = None, False
    return {'file': str(path), 'camera': meta.get('camera', ''), 'width': nx, 'height': ny, 'scale': scale,
            'solved': solved, 'frames': int(h.get('STACKCNT', 0) or 0), 'channels': int(h.get('NAXIS3', 1) or 1),
            'has_coords': w is not None or h.get('RA') is not None or h.get('OBJCTRA') is not None,
            'object': str(h.get('OBJECT', '') or '').strip()}


def default_ref(infos):
    """Index of the stack that covers the largest piece of sky (the default frame)."""
    return int(np.argmax([i['width'] * i['height'] * (i['scale'] or 1.0) ** 2 for i in infos])) if infos else 0


def _solve(ctx, i, path, h, art, p):
    """Plate solve one stack that has no WCS yet; returns the solved copy's path."""
    from .stages import solve_image
    meta = {**(art.get('meta') or {}), **_header_meta(h)}
    ctx.log(f'   {Path(path).name}: not plate solved yet, solving')
    return solve_image(ctx, path, {k: p[k] for k in ('catalog',) if k in p}, meta, f'ps_{i:02d}', exact=True)


def _full_rect(ok):
    """Largest box (found by peeling the worst edge) whose four borders lie inside `ok`."""
    H, W = ok.shape
    y0, y1, x0, x1 = 0, H, 0, W
    while y1 - y0 > 2 and x1 - x0 > 2:
        sub = ok[y0:y1, x0:x1]
        bad = {'t': 1 - sub[0].mean(), 'b': 1 - sub[-1].mean(), 'l': 1 - sub[:, 0].mean(), 'r': 1 - sub[:, -1].mean()}
        k, v = max(bad.items(), key=lambda kv: kv[1])
        if v == 0:
            break
        if k == 't':
            y0 += 1
        elif k == 'b':
            y1 -= 1
        elif k == 'l':
            x0 += 1
        else:
            x1 -= 1
    return y0, y1, x0, x1


def _pick_ref(p, items):
    r = p.get('ref')
    if isinstance(r, int) and 0 <= r < len(items):
        return r
    if isinstance(r, str):
        for i, it in enumerate(items):
            if Path(it['file']).name == Path(r).name or it['file'] == r:
                return i
    # default: the stack covering the largest piece of sky
    return int(np.argmax([it['shape'][0] * it['shape'][1] * it['scale'] ** 2 for it in items]))


def _combine_fields(ctx, p, art, stacks):
    """frame 'auto' or 'mosaic': plate solve every stack, look how they lie on the sky, then join them"""
    from . import mosaic
    d = ctx.work
    for f in d.glob('field_*.fits'):
        f.unlink()
    known = {i['file']: i for i in art.get('stacks_info') or []}
    items = []
    for i, s in enumerate(stacks, 1):
        h, src = fits.getheader(s), s
        rec = known.get(s, {})
        name = rec.get('name') or Path(s).stem
        if wcsalign.read_wcs(h) is None:
            from .stages import solve_image
            meta = {**(art.get('meta') or {}), **_header_meta(h), **{k: rec[k] for k in ('ra', 'dec') if rec.get(k) is not None}}
            ctx.log(f'   {name}: not plate solved yet, solving')
            try:
                src = solve_image(ctx, s, {k: p[k] for k in ('catalog',) if k in p}, meta, f'field_{i:02d}')
            except Exception as e:  # noqa: BLE001 - one field without a place must not cost the others
                ctx.log(f'   ! {name}: không định vị được nên không ghép vào ({str(e).splitlines()[0]})')
                continue
            h = fits.getheader(src)
        w = wcsalign.read_wcs(h)
        if w is None:
            ctx.log(f'   ! {name}: không có toạ độ sao nên không ghép vào')
            continue
        items.append({'file': s, 'src': src, 'header': h, 'wcs': w, 'shape': (h['NAXIS2'], h['NAXIS1']), 'name': name,
                      'scale': wcsalign.pixel_scale(w), 'frames': int(h.get('STACKCNT', 1) or 1), 'index': i - 1,
                      'camera': str(h.get('INSTRUME', '') or '').strip()})
    if not items:
        if not art.get('stacks_info'):
            raise RuntimeError('không định vị sao được cho ảnh nào: thiếu toạ độ, tiêu cự hoặc cỡ pixel')
        s = max(stacks, key=lambda f: int(fits.getheader(f).get('STACKCNT', 1) or 1))
        ctx.log('   ! không định vị được ô nào nên không ghép được mosaic: dùng ô có nhiều ảnh nhất')
        return {'linear': str(s), 'mosaic': {'fields': 1, 'of': len(stacks)}}
    lay = mosaic.layout([mosaic.corners(i['wcs'], i['shape']) for i in items])
    if not (lay['mosaic'] or p['frame'] == 'mosaic'):
        ctx.log('   các ảnh chụp cùng một vùng trời: gộp theo ảnh mốc')
        at = {it['index']: k for k, it in enumerate(items)}
        q = {**p, 'frame': 'ref', '_solved': {it['file']: it['src'] for it in items}}
        q['ref'] = at.get(p.get('ref'))
        return combine_wcs(ctx, q, art, [it['file'] for it in items])
    for k in lay['apart']:
        ctx.log(f"   ! {items[k]['name']}: vùng trời không chạm các ô còn lại nên không ghép vào")
    use = [it for k, it in enumerate(items) if k not in lay['apart']]
    ctx.log(f"   mosaic: {lay['fields']} ô từ {len(use)} ảnh stack")
    ref = next((k for k, it in enumerate(use) if it['index'] == p.get('ref')), None)
    res = mosaic.join(ctx, {**p, 'ref': ref}, use)
    r = use[res['ref']]
    h0 = r['header'].copy()
    for key in list(h0.keys()):
        if _WCS_KEY.match(key):
            h0.remove(key, ignore_missing=True, remove_all=True)
    h0.update(wcsalign.wcs_header(res['wcs']))
    h0['STACKCNT'] = sum(it['frames'] for it in use)
    meta = {**_header_meta(r['header']), **(art.get('meta') or {})}
    coarser = wcsalign.pixel_scale(res['wcs']) / r['scale']
    if meta.get('pixelsize') and abs(coarser - 1) > 0.01:         # bigger pixels: later steps look the scale up here
        meta['pixelsize'] = round(float(meta['pixelsize']) * coarser, 3)
        h0['XPIXSZ'] = h0['YPIXSZ'] = meta['pixelsize']
    dst = d / 'combined.fits'
    fits.writeto(dst, res['data'], h0, overwrite=True)
    c = res['cover'][::4, ::4]
    imwrite(d / 'coverage.png', (np.flipud(c / max(float(c.max()), 1e-30)) * 255).astype(np.uint8))
    (d / 'match.json').write_text(json.dumps(res['info'], indent=2, ensure_ascii=False), encoding='utf-8')
    for f in d.glob('field_*'):
        f.unlink()
    return {'linear': str(dst), 'combine_info': res['info'], 'meta': meta,
            'mosaic': {'fields': lay['fields'], 'of': len(stacks), 'used': len(res['info']), 'kept': round(res['kept'], 3)}}


def combine_wcs(ctx, p, art, stacks):
    from .stages import _edge_depth
    if p.get('frame') in ('auto', 'mosaic'):
        return _combine_fields(ctx, p, art, stacks)
    d = ctx.work
    for f in list(d.glob('ps_*.fits')):
        f.unlink()
    # ---- read every stack, plate solve the ones without WCS
    items = []
    for i, s in enumerate(stacks, 1):
        h = fits.getheader(s)
        w = wcsalign.read_wcs(h)
        src = s
        if w is None:
            src = (p.get('_solved') or {}).get(s) or _solve(ctx, i, s, h, art, p)
            h = fits.getheader(src)
            w = wcsalign.read_wcs(h)
            if w is None:
                raise RuntimeError(f'không định vị sao được cho {Path(s).name}: thiếu toạ độ, tiêu cự hoặc cỡ pixel')
        a = fits.getdata(src).astype(np.float32)
        if a.ndim == 2:
            ctx.log(f'   {Path(s).name}: mono stack, used as grey in all three channels')
            a = np.stack([a] * 3)
        items.append({'file': s, 'data': a, 'header': h, 'wcs': w, 'shape': a.shape[1:],
                      'scale': wcsalign.pixel_scale(w), 'frames': int(h.get('STACKCNT', 1) or 1),
                      'camera': str(h.get('INSTRUME', '') or '').strip()})
        ctx.log(f'   {Path(s).name}: {a.shape[2]}x{a.shape[1]} px, {items[-1]["scale"]:.2f}"/px, '
                f'{items[-1]["frames"]} frames {items[-1]["camera"]}')
    ri = _pick_ref(p, items)
    ref = items[ri]
    # ---- output grid
    scale = p.get('scale')
    if scale == 'finest':
        scale = min(it['scale'] for it in items)
    mode = p.get('frame', 'ref')
    others = [(it['wcs'], it['shape']) for j, it in enumerate(items) if j != ri]
    w_out, shape = wcsalign.make_frame(ref['wcs'], ref['shape'], others, mode=mode,
                                       scale=float(scale) if scale else None)
    H, W = shape
    identity = mode == 'ref' and (not scale or abs(float(scale) - ref['scale']) / ref['scale'] < 1e-6)
    if H * W > 400e6:
        raise RuntimeError(f'khung ghép quá lớn ({W}x{H} px): chọn tỉ lệ pixel thô hơn')
    ctx.log(f'   frame: {mode} on {Path(ref["file"]).name}, {W}x{H} px at {wcsalign.pixel_scale(w_out):.2f}"/px')
    feather = float(p.get('feather') or max(6.0, 0.01 * min(H, W)))
    # ---- each stack on the grid; the reference first, then by overlap with what is already there
    for j, it in enumerate(items):
        valid = np.all(it['data'] > 0, 0)
        depth = _edge_depth(it['data'], valid) if p.get('edge_depth') else None
        if j == ri and identity:
            it['grid'], it['ok'] = it['data'], valid                      # the reference itself: no resampling
            it['depth'] = depth
        else:
            chans = it['data'] if depth is None else np.concatenate([it['data'], depth[None]], 0)
            g, ok = wcsalign.reproject(chans, it['wcs'], w_out, shape, valid=valid)
            it['grid'], it['ok'] = g[:3], ok
            it['depth'] = g[3] if depth is not None else None
        it['noise'] = wcsalign.noise(it['data'], valid)
        lum = it['data'].mean(0)
        xs, ys = wcsalign.star_positions(np.where(valid, lum, 0), 300)
        it['fwhm'] = wcsalign.fwhm(lum, xs, ys) if len(xs) >= 5 else 3.0
    out = np.zeros((3, H, W), np.float32)
    wsum = np.zeros((H, W), np.float32)
    cover = np.zeros((H, W), np.float32)
    order = [ri] + [j for j in range(len(items)) if j != ri]
    done = []
    cinfo = []
    k9 = np.ones((9, 9), np.uint8)
    while order:
        if done:                                    # next: the stack that overlaps the result most
            covered = wsum > 0
            order.sort(key=lambda j: -(items[j]['ok'] & covered).sum())
        j = order.pop(0)
        it = items[j]
        g, ok = it['grid'], it['ok']
        if j == ri:
            gain = np.ones(3)
            fit = {'stars': 0, 'note': ''}
            mapped = g
            err = None
        else:
            covered = wsum > 0
            if not (ok & covered).any():
                ctx.log(f'   ! {Path(it["file"]).name} does not overlap the others: left out')
                continue
            # the sky-difference curve is fitted on the overlap and fades out beyond it, so its order depends on how
            # big the overlap is, not on how much of the stack it covers
            n_ov = int((ok & covered).sum())
            deg = int(p['degree']) if p.get('degree') is not None else (2 if n_ov >= 200_000 else 1 if n_ov >= 20_000 else 0)
            current = np.where(covered, out / np.maximum(wsum, 1e-12), 0).astype(np.float32)
            fit = wcsalign.photometric_fit(g, current, ok & covered, degree=deg)
            gain = np.diag(fit['M'])
            mapped = wcsalign.apply_photometry(g, fit, ok)
            err = wcsalign.match_error(current, mapped, valid=ok & covered)
            ctx.log(f'   {Path(it["file"]).name}: stars off by {err["median_px"]:.2f} px (median of {err["stars"]}), '
                    f'gains {np.round(gain, 3).tolist()} from {fit["stars"]} stars, sky fit order {deg}'
                    + (f' ({fit["note"]})' if fit['note'] else ''))
        # weight: inverse noise per unit of sky area, divided by the star size on the sky (both in arcsec)
        sig = float(np.mean(it['noise'] * gain)) * it['scale']
        fw_as = it['fwhm'] * it['scale']
        wgt = 1.0 / max(sig * sig * fw_as * fw_as, 1e-30)
        m = cv2.erode(ok.astype(np.uint8), k9).astype(np.float32)
        m = cv2.GaussianBlur(m, (0, 0), feather) * m
        if it['depth'] is not None:
            m = m * np.clip(it['depth'], 0, 1)
        out += mapped * (m * wgt)
        wsum += m * wgt
        cover += (m > 0.5)
        done.append(j)
        cinfo.append({'name': Path(it['file']).stem, 'frames': it['frames'], 'fwhm': float(it['fwhm']),
                      'fwhm_arcsec': float(fw_as), 'scale': float(it['scale']), 'camera': it['camera'],
                      'weight': float(wgt), 'gains': [float(x) for x in gain], 'stars_matched': int(fit['stars']),
                      'offset_px': None if err is None else float(err['median_px']), 'reference': j == ri})
    top = max(c['weight'] for c in cinfo)
    for c in cinfo:
        c['weight'] = c['weight'] / top                    # relative weight, the strongest stack = 1
        ctx.log(f'   {c["name"]}: weight {c["weight"]:.2f} (FWHM {c["fwhm_arcsec"]:.1f}")')
    good = wsum > 0
    out[:, good] /= wsum[good]
    out[:, ~good] = 0
    # ---- crop
    if p.get('crop', True) is False:
        y0, y1, x0, x1 = 0, H, 0, W
    elif mode == 'ref':
        y0, y1, x0, x1 = _full_rect(items[ri]['ok'] & good)
    else:
        y0, y1, x0, x1 = _full_rect(cover >= 1)
    ctx.log(f'   crop {x1 - x0} x {y1 - y0} at ({x0}, {y0})')
    h0 = ref['header'].copy()
    for key in list(h0.keys()):
        if _WCS_KEY.match(key):
            h0.remove(key, ignore_missing=True, remove_all=True)
    h0.update(wcsalign.wcs_header(wcsalign.crop_wcs(w_out, x0, y0)))
    h0['STACKCNT'] = sum(it['frames'] for it in items)
    dst = d / 'combined.fits'
    fits.writeto(dst, out[:, y0:y1, x0:x1].astype(np.float32), h0, overwrite=True)
    frac = wsum / max(float(wsum.max()), 1e-30)
    imwrite(d / 'coverage.png', (np.flipud(frac) * 255).astype(np.uint8)[::4, ::4])
    (d / 'match.json').write_text(json.dumps(cinfo, indent=2, ensure_ascii=False), encoding='utf-8')
    meta = {**_header_meta(ref['header']), **(art.get('meta') or {})}
    return {'linear': str(dst), 'combine_info': cinfo, 'meta': meta}
