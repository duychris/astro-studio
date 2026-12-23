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


def remove_dust(a, spots):
    """Heal circular dust shadows on a stretched RGB image [0, 1].
    spots: [[x, y, r], ...] as fractions of (W, H, min(W, H)) of the uncropped picture.
    Clamped to image edges, never touches pixels outside each circle (d >= R), leaves no ring."""
    if not spots:
        return a
    H, W = a.shape[:2]
    if H < 2 or W < 2:
        return a
    out = a.astype(np.float32, copy=True)
    short = float(min(H, W))
    for spot in spots:
        if len(spot) < 3:
            continue
        cx, cy, R = float(spot[0]) * W, float(spot[1]) * H, float(spot[2]) * short
        if not (np.isfinite(cx) and np.isfinite(cy) and np.isfinite(R)) or R < 1.0:
            continue
        if cx + R < 0 or cx - R >= W or cy + R < 0 or cy - R >= H:
            continue
        pad = max(int(np.ceil(2.2 * R)), 4)
        y0, y1 = max(0, int(np.floor(cy)) - pad), min(H, int(np.ceil(cy)) + pad + 1)
        x0, x1 = max(0, int(np.floor(cx)) - pad), min(W, int(np.ceil(cx)) + pad + 1)
        if y1 <= y0 or x1 <= x0:
            continue
        patch = out[y0:y1, x0:x1]
        yy, xx = np.mgrid[y0:y1, x0:x1]
        d = np.hypot(xx - cx, yy - cy).astype(np.float32)
        inside = d < R
        if not inside.any():
            continue
        r_in, r_out = max(1.1 * R, R + 1.0), max(2.0 * R, R + 3.0)
        ring = (d > r_in) & (d <= r_out)
        if ring.sum() < 12:
            ring = d >= R
        if not ring.any():
            continue
        u = ((xx - cx) / max(R, 1.0)).astype(np.float32)
        v = ((yy - cy) / max(R, 1.0)).astype(np.float32)
        A = np.stack([np.ones_like(u), u, v], -1)
        feather = max(0.25 * R, 1.0)
        t = np.clip((R - d) / feather, 0.0, 1.0)
        w = (t * t * (3.0 - 2.0 * t)).astype(np.float32)
        sigma = max(0.08 * R, 0.8)
        rim_r, rim_a = np.meshgrid(np.linspace(1.0, 1.2, 7) * R, np.arange(96) * 2 * np.pi / 96, indexing='ij')
        rho, th = np.minimum(d / R, 1.0), np.arctan2(yy - cy, xx - cx)
        for c in range(3):
            ch = patch[..., c]
            rv = ch[ring]
            med = float(np.median(rv))
            mad = 1.4826 * float(np.median(np.abs(rv - med))) + 1e-5
            keep = ring & (ch <= med + 2.5 * mad) & (ch >= med - 4.0 * mad)
            if (keep.sum() >= 12 and float(u[keep].min()) < -0.2 and float(u[keep].max()) > 0.2
                    and float(v[keep].min()) < -0.2 and float(v[keep].max()) > 0.2):
                coef = np.linalg.lstsq(A[keep], ch[keep], rcond=None)[0]
                ref = (A @ coef).astype(np.float32)
                lo_ref, hi_ref = float(np.percentile(ch[keep], 5)), float(np.percentile(ch[keep], 95))
                ref = np.clip(ref, lo_ref - mad, hi_ref + mad)
            else:
                ref = np.full_like(ch, med)
            # the ground is seldom flat: bend the reference so that it meets the picture all round the rim (harmonics of the
            # difference to the plane, fading inwards), or the edge of the circle shows on a galaxy or a nebula
            px, py = cx - x0 + rim_r * np.cos(rim_a), cy - y0 + rim_r * np.sin(rim_a)
            ok = (px >= 0) & (px <= x1 - x0 - 1) & (py >= 0) & (py <= y1 - y0 - 1)
            at = lambda im: cv2.remap(im, px.astype(np.float32), py.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)  # noqa: E731
            diff = np.where(ok.all(0), np.median(np.clip(at(ch.copy()) - at(ref), -6 * mad, 6 * mad), 0), 0.0)
            f = np.fft.rfft(diff) / len(diff)
            ref = ref + np.float32(f[0].real)
            for n in range(1, 7):
                ref += (2 * rho ** n * (f[n].real * np.cos(n * th) - f[n].imag * np.sin(n * th))).astype(np.float32)
            capped = np.minimum(ch, ref + 2.0 * mad)
            lo = cv2.GaussianBlur(capped, (0, 0), sigma, borderType=cv2.BORDER_REPLICATE)
            delta = np.maximum(ref - lo, 0.0)
            patch[..., c] = np.where(inside, np.clip(ch + delta * w, 0.0, 1.0), ch)
    return out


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
