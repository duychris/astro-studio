"""How long the AI steps (sharpen, denoise) will take on this computer, for the warning beside their switches.

Seconds per 512 px tile come from astrostudio_device.json, which the vendored Cosmic Clarity writes the first time a
step runs with device 'fastest' (it times one tile on the GPU and on the CPU). Before that there is only a rough
guess from the CPU's thread count. Tiles are counted the way Cosmic Clarity cuts the image."""
import json
import os
from pathlib import Path

TILE, OVERLAP, BORDER = 512, 64, 16
SLACK = 1.15           # edge tiles, stitching, start-up: whole runs took 0.9-1.15x the single-tile figure
# reference laptop (i9-10880H, 16 threads, CPU through ONNX Runtime): seconds per full tile, per pass
REF_THREADS = 16
REF_TILE_S = {'sharpen': 2.0, 'denoise-full': 5.3, 'denoise-lite': 2.0}
PASSES = 2             # sharpen: stellar + non-stellar; denoise: luminance + colour


def tile_units(w, h):
    """Tiles of one pass over a w x h image, in full-tile units (edge tiles count by their area)."""
    W, H = w + 2 * BORDER, h + 2 * BORDER
    step = TILE - OVERLAP
    cols = sum(min(TILE, W - j) for j in range(0, W, step))
    rows = sum(min(TILE, H - i) for i in range(0, H, step))
    return cols * rows / (TILE * TILE)


def hardware():
    """{'cpu': name, 'threads': n, 'gpus': [names]} from the Windows registry: no subprocess, instant."""
    hw = {'cpu': '', 'threads': os.cpu_count() or 1, 'gpus': []}
    if os.name != 'nt':
        return hw
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'HARDWARE\DESCRIPTION\System\CentralProcessor\0') as k:
            hw['cpu'] = ' '.join(str(winreg.QueryValueEx(k, 'ProcessorNameString')[0]).split())
    except OSError:
        pass
    cls = r'SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}'
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, cls) as k:
            for i in range(winreg.QueryInfoKey(k)[0]):
                try:
                    with winreg.OpenKey(k, winreg.EnumKey(k, i)) as sub:
                        name = str(winreg.QueryValueEx(sub, 'DriverDesc')[0])
                except OSError:
                    continue
                if name and name not in hw['gpus'] and 'Basic Display' not in name and 'Virtual' not in name:
                    hw['gpus'].append(name)
    except OSError:
        pass
    return hw


def timings(models_dir):
    """Latest measurement per kind ('sharpen', 'denoise-full', 'denoise-lite') from astrostudio_device.json."""
    try:
        data = json.loads((Path(models_dir) / 'astrostudio_device.json').read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError):
        return {}
    out = {}
    for key, rec in data.items():
        kind = key.split('|', 1)[0].replace('sharpen-both', 'sharpen')
        if isinstance(rec, dict) and 'cpu_s' in rec and rec.get('when', '') >= out.get(kind, {}).get('when', ''):
            out[kind] = rec
    return out


def estimate(step, w, h, lite=False, device='auto', models_dir=None, hw=None):
    """(seconds, how) for one AI step on a w x h image. `how` says what the figure rests on, in Vietnamese."""
    kind = 'sharpen' if step == 'sharpen' else ('denoise-lite' if lite else 'denoise-full')
    if lite:
        device = 'fastest'
    rec = timings(models_dir).get(kind) if models_dir else None
    hw = hw or hardware()
    if rec:
        if device == 'cpu':
            use_gpu = False
        elif device == 'auto':                  # Cosmic Clarity's own choice: the GPU when there is one
            use_gpu = rec.get('gpu_s') is not None
        else:
            use_gpu = bool(rec.get('use_gpu'))
        per = rec['gpu_s'] if use_gpu else rec['cpu_s']
        how = f"đã đo, chạy bằng {'card đồ hoạ' if use_gpu else 'CPU'}"
    else:
        per = REF_TILE_S[kind] * REF_THREADS / max(1, hw['threads'])
        how = 'ước tính thô theo số luồng CPU; lần chạy đầu sẽ đo thật'
    return per * PASSES * tile_units(w, h) * SLACK, how
