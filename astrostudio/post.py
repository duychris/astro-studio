"""Post-finish fixes on the stretched RGB image (H x W x 3, [0, 1])."""
import numpy as np
import cv2


def crop_box(W, H, cut):
    """[left, top, right, bottom] parts of a picture to cut away -> x0, y0, x1, y1; at least one pixel stays"""
    l, t, r, b = (min(max(float(x), 0.0), 1.0) for x in cut)
    x0, y0 = min(round(W * l), W - 1), min(round(H * t), H - 1)
    return x0, y0, max(W - round(W * r), x0 + 1), max(H - round(H * b), y0 + 1)


def crop_frac(a, top=0.0, bottom=0.0, left=0.0, right=0.0):
    H, W = a.shape[:2]
    y0, y1 = int(H * top), H - int(H * bottom)
    x0, x1 = int(W * left), W - int(W * right)
    return a[y0:y1, x0:x1].copy()


def dustfix(a, cx, cy, R, log=print):
    """Lift a dust donut: centre is refined to the darkest point near (cx, cy)."""
    a = a.copy()
    L = a.mean(2)
    y0, x0 = cy - 3 * R, cx - 3 * R
    win = cv2.GaussianBlur(cv2.medianBlur((L[y0:y0 + 6 * R, x0:x0 + 6 * R] * 65535).astype(np.uint16), 5)
                           .astype(np.float32), (0, 0), R / 3)
    dy, dx = np.unravel_index(np.argmin(win), win.shape)
    cy, cx = y0 + dy, x0 + dx
    pad = 3 * R
    y1, x1 = cy - pad, cx - pad
    patch = a[y1:y1 + 2 * pad, x1:x1 + 2 * pad]
    lp = cv2.medianBlur((patch.mean(2) * 65535).astype(np.uint16), 5).astype(np.float32) / 65535
    bg = cv2.GaussianBlur(lp, (0, 0), R / 4)
    yy, xx = np.mgrid[:2 * pad, :2 * pad]
    r = np.hypot(yy - pad, xx - pad)
    ring = float(np.median(lp[(r > 1.6 * R) & (r < 2.6 * R)]))
    gain = np.clip(ring / np.maximum(bg, 1e-4), 1, 1.6)
    w = np.clip((1.8 * R - r) / (0.6 * R), 0, 1)
    gain = 1 + (gain - 1) * w
    log(f'   dust at ({cx}, {cy}), max gain {gain.max():.3f}')
    a[y1:y1 + 2 * pad, x1:x1 + 2 * pad] = np.clip(patch * gain[..., None], 0, 1)
    return a


def devignette(a, tile=120, log=print):
    """Tile-based sky flattening that skips red nebula tiles (works on the RGB image)."""
    a = a[..., ::-1].astype(np.float32)          # BGR, as in the original script
    H, W = a.shape[:2]
    gy, gx = H // tile, W // tile
    L = a.mean(2)
    rb = a[..., 2] - a[..., 0]
    nebthr = np.percentile(rb, 85)
    grid = np.zeros((gy, gx, 3), np.float32)
    valid = np.zeros((gy, gx), np.uint8)
    for j in range(gy):
        for i in range(gx):
            T = a[j * tile:(j + 1) * tile, i * tile:(i + 1) * tile].reshape(-1, 3)
            Lt = L[j * tile:(j + 1) * tile, i * tile:(i + 1) * tile].ravel()
            rt = rb[j * tile:(j + 1) * tile, i * tile:(i + 1) * tile].ravel()
            if (rt > nebthr).mean() > 0.35:
                continue
            sel = (Lt < np.percentile(Lt, 40)) & (rt <= nebthr)
            if sel.sum() < 200:
                continue
            grid[j, i] = np.median(T[sel], 0)
            valid[j, i] = 1
    gl = grid.mean(2)
    med = cv2.medianBlur((gl * 65535).astype(np.uint16), 5).astype(np.float32) / 65535
    valid &= ((gl - med) < 0.012).astype(np.uint8)
    log(f'   devignette: {int(valid.sum())} of {gy * gx} sky tiles')
    for c in range(3):
        g = (np.clip(grid[..., c], 0, 1) * 65535).astype(np.uint16)
        g = cv2.inpaint(g, (1 - valid).astype(np.uint8), 3, cv2.INPAINT_TELEA)
        grid[..., c] = g.astype(np.float32) / 65535
    grid = cv2.GaussianBlur(grid, (0, 0), 1.2)
    bgm = cv2.resize(grid, (W, H), interpolation=cv2.INTER_CUBIC)
    cen = grid[gy // 2 - 3:gy // 2 + 3, gx // 2 - 3:gx // 2 + 3].reshape(-1, 3)
    target = np.median(cen, 0)
    out = np.clip(a + (target - bgm), 0, 1)
    return out[..., ::-1].copy()
