"""Bản thử vệt sao dựng từ một pano (chưa phải một phần của app). Xem vet-sao.md.

Ý chính: đổi lớp trời sang toạ độ quanh thiên cực (cột = góc giờ, hàng = xích vĩ). Ở đó mọi vệt sao là một đoạn ngang, nên
"xoay trời N độ rồi giữ điểm sáng nhất" chỉ còn là phép lấy cực đại trượt trên từng hàng: độ dài nào cũng nhanh như nhau.

    python star_trail_prototype.py <dự án pano kiểu cũ> <thư mục ra> <vĩ độ gần đúng, là Dec của trục xoay trong run.log>

Chỉ đọc dự án. Dự án phải có cache/00_pano (lưới phương vị / độ cao)."""
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from astrostudio.imageio import load_fits_rgb  # noqa: E402
from astrostudio.widesolve import catalogue, detect  # noqa: E402

rad, deg = np.radians, np.degrees


def horizon(az, alt):
    """north, west, zenith: như panosolve.Grid"""
    return np.stack([np.cos(alt) * np.cos(az), -np.cos(alt) * np.sin(az), np.sin(alt)], -1)


def polar(d, lat):
    """hướng trong hệ chân trời -> (góc giờ, xích vĩ); góc giờ tăng theo chiều sao chạy"""
    c, s = np.cos(lat), np.sin(lat)
    x, y, z = d[..., 0], d[..., 1], d[..., 2]
    up = c * z - s * x                              # vuông góc với trục, về phía thiên đỉnh
    return np.arctan2(y, up), np.arcsin(np.clip(s * z + c * x, -1, 1))


def from_polar(h, dec, lat):
    c, s = np.cos(lat), np.sin(lat)
    p, u, y = np.sin(dec), np.cos(dec) * np.cos(h), np.cos(dec) * np.sin(h)
    return np.stack([c * p - s * u, y, s * p + c * u], -1)


def locate(lum, step, az_guess, lat_guess):
    """Dự án cũ không ghi góc của lưới: tìm lại (az của cột 0, độ cao của hàng 0, vĩ độ, giờ sao) bằng danh sách sao sáng"""
    xy = detect(lum, 250)[:, :2]
    v, mag, _ = catalogue()
    ra, dec = np.arctan2(v[:, 1], v[:, 0]), np.arcsin(v[:, 2])

    def hd(p, q):
        return polar(horizon(p[0] + q[:, 0] * step, p[1] - q[:, 1] * step), p[2])

    def unit(h, d):
        return np.stack([np.cos(d) * np.cos(h), np.cos(d) * np.sin(h), np.sin(d)], -1)
    tree = cKDTree(v[mag < 4.2])
    few, best = xy[:70], (0, None)
    turn = rad(np.arange(0, 360, .5))
    for az in rad(np.arange(az_guess - 16, az_guess + 17, 1.)):
        for alt in rad(np.arange(30, 81, 1.)):
            h, d = hd((az, alt, lat_guess), few)
            # góc giờ = giờ sao - xích kinh
            u = unit((turn[:, None] - h[None]).ravel(), np.tile(d, len(turn)))
            n = (tree.query(u, distance_upper_bound=rad(.9), workers=-1)[0] < 1).reshape(len(turn), -1).sum(1)
            k = int(n.argmax())
            if n[k] > best[0]:
                best = int(n[k]), [az, alt, lat_guess, turn[k]]
    p, full = np.array(best[1]), cKDTree(v[mag < 5.8])
    for lim in (1.2, .6, .3, .15, .1, .1):
        h, d = hd(p, xy)
        dist, i = full.query(unit(p[3] - h, d))
        ok = dist < rad(lim)

        def miss(q):
            h, d = hd(q, xy[ok])
            return (unit(q[3] - h, d) - full.data[i[ok]]).ravel()
        p = least_squares(miss, p, loss='soft_l1', f_scale=rad(.03)).x
    r = np.linalg.norm(miss(p).reshape(-1, 3), axis=1)
    return p, int(ok.sum()), float(np.median(r) / step), best[0], (ra, dec, mag)


def slide(x, n):
    """cực đại trượt n cột, về cả hai phía (vòng tròn)"""
    n = max(1, int(n)) | 1
    pad = n // 2
    y = np.concatenate([x[:, -pad:], x, x[:, :pad]], 1) if pad else x
    y = cv2.dilate(y, np.ones((1, n), np.uint8))
    return y[:, pad:pad + x.shape[1]] if pad else y


def comet(x, n):
    """đuôi mờ dần: sao chạy về phía góc giờ tăng nên đuôi nằm ở các cột nhỏ hơn. y[i] = max(x[i], y[i+1] * mờ), log2(n) lượt"""
    y, k = x.copy(), 1
    # nhân đôi khoảng xét mỗi lượt; hệ số mờ đi theo luỹ thừa nên các lượt nối nhau đúng
    fade = .03 ** (1 / max(n, 1))
    while k < n:
        y = np.maximum(y, np.roll(y, -k, 1) * np.float32(fade ** k))
        k *= 2
    return y


class Trails:
    def __init__(self, rgb, sky, step, az0, alt1, lat):
        self.H, self.W = sky.shape
        t = time.time()
        # sao = trời trừ nền mịn. Nền (ám sáng, Ngân Hà, mây) đứng yên theo đất, chỉ sao chạy
        small = cv2.resize(rgb, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
        self.back = cv2.resize(cv2.GaussianBlur(np.dstack([cv2.medianBlur(small[..., i], 5) for i in range(3)]), (0, 0), 3),
                               (self.W, self.H), interpolation=cv2.INTER_LINEAR)
        safe = cv2.erode((sky > .98).astype(np.uint8), np.ones((9, 9), np.uint8))       # mép núi không phải sao
        star = np.maximum(rgb - self.back, 0) * safe[..., None]
        lum = star.max(2)
        sd = 1.4826 * np.median(lum[safe > 0]) + 1e-9
        self.sm = cv2.GaussianBlur(lum, (0, 0), 1)
        self.star = star * np.clip((self.sm - 3 * sd) / (3 * sd), 0, 1)[..., None]
        peak = (self.sm == cv2.dilate(self.sm, np.ones((9, 9), np.uint8))) & (self.sm > 5 * sd)
        self.peaks = np.argwhere(peak)[np.argsort(-self.sm[peak])]
        # lưới quanh thiên cực, mịn bằng ảnh
        self.pw = int(2 * np.pi / step)
        az, alt = az0 + np.arange(self.W) * step, alt1 - np.arange(self.H) * step
        h, d = polar(horizon(*np.broadcast_arrays(az[None], alt[:, None])), lat)
        self.d1, dmin = np.pi / 2, d[sky > .5].min()
        self.ph = int((self.d1 - dmin) / step) + 1
        hh = (np.arange(self.pw) * step - np.pi)[None]
        dd = (self.d1 - np.arange(self.ph) * step)[:, None]
        v = from_polar(*np.broadcast_arrays(hh, dd), lat)
        c = ((np.arctan2(-v[..., 1], v[..., 0]) - az0) % (2 * np.pi)) / step
        r = (alt1 - np.arcsin(np.clip(v[..., 2], -1, 1))) / step
        c, r = c.astype(np.float32), r.astype(np.float32)
        self.map = c, r
        self.pol = cv2.remap(self.star, c, r, cv2.INTER_LINEAR, borderValue=0)
        self.seen = cv2.remap(safe, c, r, cv2.INTER_NEAREST, borderValue=0)
        self.mx, self.my = ((h + np.pi) / step).astype(np.float32), ((self.d1 - d) / step).astype(np.float32)
        self.step, self.sky, self.h, self.dec = step, sky, h, d
        self.prep = time.time() - t

    def choose(self, n, colour):
        """chỉ giữ n sao sáng nhất. Màu lấy trung bình cả ngôi sao (từng điểm ảnh thì nhiễu, vệt thành cầu vồng), độ sáng nén
        lại để sao rất sáng không lấn hết"""
        p = self.peaks[:n]
        m = np.zeros((self.H, self.W), np.uint8)
        m[p[:, 0], p[:, 1]] = 1
        m = cv2.GaussianBlur(cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))).astype(np.float32), (0, 0), 1)
        tone = cv2.GaussianBlur(self.star, (0, 0), 2.5)
        g = tone.mean(2, keepdims=True)
        tone = np.maximum(1 + (tone / np.maximum(g, 1e-9) - 1) * colour, 0)
        tone /= np.maximum(tone.max(2, keepdims=True), 1)
        k = float(np.median(self.sm[p[:, 0], p[:, 1]]))
        lum = self.star.mean(2) * m
        self.pol = cv2.remap((lum / (lum + k))[..., None] * tone, *self.map, cv2.INTER_LINEAR, borderValue=0)

    def back_to_picture(self, y):
        y = np.concatenate([y, y[:, :2]], 1)
        # remap chỉ nhận cỡ ảnh nguồn dưới 32767, lưới ở đây nhỏ hơn
        return cv2.remap(y, self.mx, self.my, cv2.INTER_LINEAR, borderValue=0)

    def make(self, length, tail=False, fill=False):
        """length: độ. fill: chỗ trời chưa chụp thì mượn sao cùng xích vĩ ở góc giờ khác. -> lớp vệt sao tuyến tính"""
        n = rad(length) / self.step
        src = self.borrowed() if fill else self.pol
        y = np.dstack([(comet if tail else slide)(src[..., i], n) for i in range(3)])
        return self.back_to_picture(y) * self.sky[..., None]

    def borrowed(self):
        y, have = self.pol.copy(), self.seen > 0
        for turn in (.21, -.21, .37, -.37, .5):                  # phần của vòng tròn
            k = int(turn * self.pw)
            use = ~have & (np.roll(self.seen, k, 1) > 0)
            y[use] = np.roll(self.pol, k, 1)[use]
            have |= use
        self.filled = have
        return y

    def missing(self, length):
        """phần của vệt (trung bình trên toàn bộ trời trong khung) rơi vào chỗ chưa chụp"""
        n = max(1, int(rad(length) / self.step)) | 1
        k = cv2.blur(np.concatenate([self.seen] * 3, 1).astype(np.float32), (n, 1))[:, self.pw:2 * self.pw]
        return 1 - self.back_to_picture(k)


def save(path, a, width=None):
    if width:
        a = cv2.resize(a, (width, round(a.shape[0] * width / a.shape[1])), interpolation=cv2.INTER_AREA)
    cv2.imencode('.jpg', a[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])[1].tofile(str(path))


# số thứ tự: dài (độ), số sao, độ đậm màu, đuôi mờ
SHEET = [(45, 400, 1.3, False), (45, 1200, 1.3, False), (45, 3500, 1.3, False),
         (45, 1200, 4.0, False), (90, 1200, 4.0, False), (45, 1200, 4.0, True)]


def over(final, trail, sky, dim=.75):
    """đặt vệt lên ảnh đã hoàn thiện: đất giữ nguyên, trời bỏ sao điểm rồi cộng vệt kiểu 'screen'"""
    small = cv2.resize(final, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
    # chỉ lấy trung bình trong phần trời, để màu núi không loang lên thành viền
    m = (cv2.resize(sky, small.shape[1::-1], interpolation=cv2.INTER_AREA) > .99).astype(np.uint8)
    m = cv2.erode(m, np.ones((5, 5), np.uint8)).astype(np.float32)
    small = np.dstack([cv2.medianBlur(small[..., i], 5) for i in range(3)])
    back, w = 0, 0
    for r in (4, 12, 40):                           # gần trời thì mịn vừa, chỗ sát núi mượn từ xa hơn
        k = cv2.GaussianBlur(m, (0, 0), r) * (1 if r == 4 else 1e-2 if r == 12 else 1e-4)
        back, w = back + cv2.GaussianBlur(small * m[..., None], (0, 0), r) * (1 if r == 4 else 1e-2 if r == 12 else 1e-4), w + k
    back = cv2.resize(back / np.maximum(w, 1e-9)[..., None], final.shape[1::-1]) * dim
    x = 1 - (1 - back) * (1 - np.clip(trail, 0, 1))
    return (np.clip(final * (1 - sky[..., None]) + x * sky[..., None], 0, 1) * 255).astype(np.uint8)


def main():
    root, out = Path(sys.argv[1]), Path(sys.argv[2])
    src = root / 'cache' / '00_pano'
    out.mkdir(parents=True, exist_ok=True)
    info = json.loads((src / 'pano_info.json').read_text(encoding='utf-8'))
    step = rad(info['deg_per_px'])
    rgb = load_fits_rgb(src / 'pano.fits').astype(np.float32)
    sky = cv2.imdecode(np.fromfile(src / 'sky_mask.png', np.uint8), cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
    final = cv2.imdecode(np.fromfile(next((root / 'output').glob('*_16bit.tif')), np.uint8), cv2.IMREAD_UNCHANGED)
    final = final[..., 2::-1].astype(np.float32) / 65535
    if final.shape != rgb.shape:
        final = cv2.resize(final, rgb.shape[1::-1])
    print(f'anh {rgb.shape[1]}x{rgb.shape[0]}, {deg(step) * 60:.1f} phut goc moi diem anh', flush=True)
    t, known = time.time(), out / 'dinh_vi.json'
    if known.exists():
        p = np.array(json.loads(known.read_text()))
        v, mag, _ = catalogue()
        cat = np.arctan2(v[:, 1], v[:, 0]), np.arcsin(v[:, 2]), mag
    else:
        az = [f['az'] for f in info['frames'] if f.get('az') is not None]
        lum = (rgb.mean(2) * (cv2.erode((sky > .98).astype(np.uint8), np.ones((15, 15))) > 0)).astype(np.float32)
        lum[lum == 0] = np.median(lum[lum > 0])
        p, n, miss, votes, cat = locate(lum * 65535, step, min(az) - 48 + 8, rad(float(sys.argv[3])))
        known.write_text(json.dumps([float(x) for x in p]))
        print(f'{n} sao khop, lech {miss:.2f} diem anh ({votes}/70 phieu, {time.time() - t:.0f} s)', flush=True)
    print(f'cot 0 = az {deg(p[0]):.2f}, hang 0 = cao {deg(p[1]):.2f}, thien cuc cao {deg(p[2]):.2f}', flush=True)
    tr = Trails(rgb, sky, step, p[0], p[1], p[2])
    print(f'chuan bi {tr.prep:.1f} s, luoi {tr.pw}x{tr.ph}, tim thay {len(tr.peaks)} sao', flush=True)
    check(tr, p, step, cat)
    for le in (15, 30, 45, 90):
        m = tr.missing(le)[sky > .9]
        print(f'dai {le} do: trung binh {100 * m.mean():.0f} % vet roi vao cho chua chup', flush=True)
    small = []
    for i, (le, n, colour, tail) in enumerate(SHEET, 1):
        t = time.time()
        tr.choose(n, colour)
        im = over(final, tr.make(le, tail, True), sky)
        save(out / f'mau_{i}.jpg', im)
        s = cv2.resize(im, (1000, round(im.shape[0] * 1000 / im.shape[1])), interpolation=cv2.INTER_AREA)
        cv2.putText(s, str(i), (16, 56), cv2.FONT_HERSHEY_SIMPLEX, 1.8, (255, 255, 255), 5)
        small.append(s)
        print(f'mau {i}/{len(SHEET)}: {le} do, {n} sao, mau {colour}, duoi mo {tail}: {time.time() - t:.0f} s', flush=True)
    save(out / 'bang_mau.jpg', np.vstack([np.hstack(small[k:k + 2]) for k in range(0, len(small), 2)]))


def check(tr, p, step, cat):
    """Vệt có nằm đúng đường sao thật sẽ đi không? Lấy sao sáng trong danh mục, xoay 7 độ bằng công thức cầu (không qua lưới
    quanh thiên cực), rồi so độ sáng tại đó với hai bên."""
    a = tr.make(20).max(2)
    ra, dec, mag = cat
    on, off = [], []
    for turn in (0, rad(7), -rad(7)):
        k = mag < 3.2
        h0, d0 = p[3] - ra[k], dec[k]

        def pix(h):
            v = from_polar(h, d0, p[2])
            return ((np.arctan2(-v[:, 1], v[:, 0]) - p[0]) % (2 * np.pi)) / step, (p[1] - np.arcsin(v[:, 2])) / step
        ok = np.ones(k.sum(), bool)
        for c, r in (pix(h0), pix(h0 + turn)):
            ok &= (c > 30) & (c < tr.W - 30) & (r > 30) & (r < tr.H - 30)
            j = np.clip(r, 0, tr.H - 1).astype(int), np.clip(c, 0, tr.W - 1).astype(int)
            ok &= tr.sky[j] > .99
        c, r = pix(h0 + turn)
        best = cv2.dilate(a, np.ones((5, 5), np.uint8))
        for cc, rr in zip(c[ok], r[ok]):
            on.append(best[int(round(rr)), int(round(cc))])
            off.append(np.median(a[int(rr) - 25:int(rr) + 26, int(cc) - 25:int(cc) + 26]))
    on, off = np.array(on), np.array(off)
    print(f'kiem hinh hoc: {len(on)} diem, {100 * (on > 4 * off + 1e-6).mean():.0f} % co vet sang dung cho du doan (sai so 2 diem anh)', flush=True)


if __name__ == '__main__':
    main()
