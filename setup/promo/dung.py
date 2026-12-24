"""Dựng video promo từ cảnh đã quay, ảnh thật và giọng đọc.
  python -s setup/promo/dung.py <doc | ngang> <thư mục nguyên liệu> <ra.mp4> [giây: chỉ xuất khung ở các giây đó ra JPG]
Không phóng, không lia: cảnh chỉ cắt hoặc mờ chồng 6 khung."""
import json
import subprocess
import sys
import wave
from functools import lru_cache
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
kind, D, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
stills = [float(x) for x in sys.argv[4:] if x != '--tieng']
V = kind == 'doc'
W, H, FPS = (1080, 1920, 30) if V else (1920, 1080, 30)
FONTS = Path('C:/Users/admin/Project/sky_radar/assets/fonts')
MUSIC = Path('C:/Users/admin/Project/skyradar-marketing/marketing/local-studio/assets/music/soft-gold-sky.mp3')   # CC0
ICON = Path('C:/Users/admin/Project/sky_radar/branding/icon.png')
GOLD, DARK = (240, 190, 84), (20, 20, 22)
CAP_Y = 1545 if V else 985                    # giữa phụ đề


def font(n, w='Bold'):
    return ImageFont.truetype(str(FONTS / f'BeVietnamPro-{w}.ttf'), n)


# ---- lời và mốc ----
LINES = {c['id']: c['noi'] for c in json.loads((HERE / 'kich-ban.json').read_text('utf-8'))}
READ = json.loads((D / 'giong2/khop.json').read_text('utf-8'))     # khop.py: mỗi cảnh một file giọng, giờ thật của từng câu
LEAST = {'hook': 4.4, 'nhieu': 3.6, 'nhap': 7.2, 'chinh': 8.4, 'vetsao': 5.4, 'timelapse': 3.6, 'skyradar': 6.8, 'ket': 9.8}
t, SCENES, SAY, VOICE = 0., [], [], []
for name, lines in LINES.items():
    got = READ[name]['lines']
    lead = .25 - got[0][0]                                    # tiếng đầu tiên vang lên 0,25 giây sau khi vào cảnh
    VOICE.append((t + lead, D / 'giong2' / READ[name]['file']))
    st = [(p + lead, q + lead) for p, q in got]
    SAY += [(t + p, t + q, s) for (p, q), s in zip(st, lines)]
    end = max(t + LEAST[name], t + st[-1][1] + .45)
    SCENES.append((name, t, end, st))
    t = end
TOTAL = t


# ---- hình ----
class Clip:
    """khung thứ i của một video, đọc xuôi"""
    def __init__(self, f, fps):                  # OpenCV báo nhịp trung bình, hay lệch: ghi thẳng
        self.c = cv2.VideoCapture(str(f))
        self.n, self.fps, self.i, self.img = int(self.c.get(7)), fps, -1, None

    def at(self, sec):
        k = min(self.n - 1, max(0, round(sec * self.fps)))
        if k < self.i:
            self.c.set(1, k)
            self.i = k - 1
        while self.i < k:
            if self.i < k - 1:
                self.c.grab()
            else:
                ok, f = self.c.read()
                if ok:
                    self.img = f[..., ::-1]
            self.i += 1
        return self.img


def fit(a, w, h):
    """phủ kín w × h, cắt đều hai bên"""
    s = max(w / a.shape[1], h / a.shape[0])
    a = cv2.resize(a, (max(w, round(a.shape[1] * s)), max(h, round(a.shape[0] * s))), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    y, x = (a.shape[0] - h) // 2, (a.shape[1] - w) // 2
    return a[y:y + h, x:x + w]


def cut(a, x0, y0, x1, y1):
    return a[y0:y1, x0:x1]


goc, cuoi = (np.asarray(Image.open(D / f'{n}.jpg').convert('RGB')) for n in ('goc', 'cuoi'))
fh, fw = cuoi.shape[:2]
if V:
    cw = .56 * fh * 9 / 16 / fw
    x0, y0, cw, ch = .155, .0, cw, .56
else:
    x0, y0, cw, ch = .04, .245, .72, .72 * fw * 9 / 16 / fh
PART = [round(x0 * fw), round(y0 * fh), round((x0 + cw) * fw), round((y0 + ch) * fh)]
G, C = fit(cut(goc, *PART), W, H), fit(cut(cuoi, *PART), W, H)
BACK = (cv2.GaussianBlur(cv2.resize(C, None, fx=.1, fy=.1), (0, 0), 6))
BACK = (cv2.resize(BACK, (W, H), interpolation=cv2.INTER_CUBIC) * .3).astype(np.uint8)


@lru_cache(None)
def words(text, size, weight='Bold', color=(255, 255, 255), plate=0, width=None, gap=1.28, align='center'):
    """chữ thành ảnh RGBA; plate: độ đậm của nền tối phía sau"""
    f = font(size, weight)
    width = width or W - 120
    rows, row = [], ''
    for para in text.split('\n'):
        row = ''
        for w in para.split():
            if f.getlength((row + ' ' + w).strip()) > width and row:
                rows.append(row)
                row = w
            else:
                row = (row + ' ' + w).strip()
        rows.append(row)
    if len(rows) == 2 and '\n' not in text:                 # hai dòng dài gần bằng nhau
        w = text.split()
        k = min(range(1, len(w)), key=lambda k: abs(f.getlength(' '.join(w[:k])) - f.getlength(' '.join(w[k:]))))
        rows = [' '.join(w[:k]), ' '.join(w[k:])]
    lh, px, py = round(size * gap), 34, 20
    ww = round(max(f.getlength(r) for r in rows)) + 2 * px
    im = Image.new('RGBA', (ww, lh * len(rows) + 2 * py), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if plate:
        d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], 22, fill=(12, 12, 14, plate))
    for i, r in enumerate(rows):
        x = {'center': (ww - f.getlength(r)) / 2, 'left': px}[align]
        d.text((x, py + i * lh + lh / 2), r, font=f, fill=color + (255,), anchor='lm')
    return np.asarray(im).astype(np.float32)


def put(a, im, cx, cy, alpha=1., left=False):
    h, w = im.shape[:2]
    x, y = round(cx if left else cx - w / 2), round(cy - h / 2)
    x, y = max(0, min(W - w, x)), max(0, min(H - h, y))
    p = a[y:y + h, x:x + w]
    k = im[..., 3:] / 255 * alpha
    p[:] = p * (1 - k) + im[..., :3] * k


def paste(a, b, x, y):
    a[y:y + b.shape[0], x:x + b.shape[1]] = b


def tag(a, text, cx, cy):
    put(a, words(text, 38 if V else 34, 'SemiBold', plate=205), cx, cy)


def ease(x):
    x = min(1., max(0., x))
    return x * x * (3 - 2 * x)


nhap, chinh, vetsao = (Clip(D / 'quay' / f'{n}.mp4', 30) for n in ('nhap', 'chinh', 'vetsao'))
lapse = Clip(D / 'quay' / f'timelapse-{kind}.mp4', 25)
web = sorted((D / 'quay/web').glob('0*.jpg'))
web_t = np.array(json.loads((D / 'quay/web/marks.json').read_text()))
web_t = web_t - web_t[0]
PH, PY, QY, QH = 760, 90, 870, 590            # dọc: ảnh ở trên, bảng thanh trượt ở dưới


def app(f, photo, panel):
    """một khung cửa sổ app: bản ngang gần như cả cửa sổ, bản dọc tách ảnh và bảng điều khiển"""
    if not V:
        return fit(cut(f, 528, 60, 3840, 1923), W, H).copy()
    a = BACK.copy()
    paste(a, fit(cut(f, *photo), W, PH), 0, PY)
    p = cut(f, *panel)
    s = min(W / p.shape[1], QH / p.shape[0])
    p = cv2.resize(p, (round(p.shape[1] * s), round(p.shape[0] * s)), interpolation=cv2.INTER_AREA)
    paste(a, p, (W - p.shape[1]) // 2, QY)
    return a


def s_hook(u, n, st):
    a = C.copy()
    k = round(W * .5 * (1 - ease((u - st[1][0] - .1) / 1.4)))
    if k > 5:
        a[:, :k] = G[:, :k]
        a[:, max(0, k - 3):k + 3] = 255
    y = 200 if V else 90
    if k > W * .3:
        tag(a, 'File gốc', k / 2, y)
    tag(a, 'Chỉnh xong trong app' if k < W * .3 else 'Ảnh cuối', W * .5 if k < W * .3 else (W + k) / 2, y)
    return a


def s_nhieu(u, n, st):
    if u < st[1][0] - .06:
        a = G.copy()
    else:                                      # cắt sang chỗ dải, cỡ gần 100 %
        h = 1500 if V else 1080
        w = round(h * W / H)
        cx, cy = .44, .39
        a = fit(cut(goc, round(cx * fw - w / 2), round(cy * fh - h / 2), round(cx * fw + w / 2), round(cy * fh + h / 2)), W, H).copy()
    tag(a, 'Nikon D600 mod, một tấm 3 phút', W / 2, 200 if V else 90)
    return a


def s_nhap(u, n, st):
    if u < st[2][0] - .06:
        p, q = st[1]                           # "Chọn thư mục ảnh, AI tô sẵn phần đất": tích đúng lúc nói AI
        d = q - p
        s = np.interp(u, [0, p - .5, p + .1, p + .3 * d, p + .42 * d, p + .55 * d, q], [0, .3, 1.1, 2.0, 2.66, 3.15, 3.6])
        if s < 1.4:
            return app(nhap.at(s), (1140, 610, 2120, 1300), (2740, 180, 3840, 780))
        return app(nhap.at(s), (1140, 900, 2120, 1590), (2740, 1330, 3840, 1930))
    a = np.zeros((H, W, 3), np.uint8)
    x, y = 1200, 1780                          # cùng một mảnh trời, trước và sau khi ghép
    if V:
        for i, b in enumerate((goc, cuoi)):
            paste(a, fit(b[y:y + 640, x:x + 720], W, H // 2), 0, i * H // 2)
        a[H // 2 - 3:H // 2 + 3] = 255
        tag(a, '1 tấm', W / 2, 200)
        tag(a, '11 tấm, ghép và chỉnh xong', W / 2, H / 2 + 80)
    else:
        for i, b in enumerate((goc, cuoi)):
            paste(a, fit(b[y:y + 810, x:x + 720], W // 2, H), i * W // 2, 0)
        a[:, W // 2 - 3:W // 2 + 3] = 255
        tag(a, '1 tấm', W / 4, 90)
        tag(a, '11 tấm, ghép và chỉnh xong', W * .75, 90)
    return a


def s_chinh(u, n, st):
    # nói tới vùng nào thì mở nhóm thanh của vùng đó: 3,3 Ngân Hà - 6,6 nền - 10 sao - 11 đất - 12 cả ảnh
    s = np.interp(u, [0, st[0][0] + .7, st[1][0], st[2][0], st[2][1] + .1, st[3][1], n], [0, 1., 1.95, 3.3, 11.9, 15.6, 17.1])
    return app(chinh.at(s), (760, 165, 2870, 1650), (2990, 300, 3840, 1200))


STYLES = [(20, 84), (108, 141), (166, 202), (228, 261), (288, 319), (347, 376), (400, 640)]


def s_vetsao(u, n, st):
    k = min(6, int(u / (n / 7)))
    return app(vetsao.at(STYLES[k][0] / 30 + min(.9, u - k * n / 7)), (655, 175, 2857, 1645), (2990, 200, 3840, 800))


def s_timelapse(u, n, st):
    return fit(lapse.at(u), W, H).copy()


_web = {}


def s_skyradar(u, n, st):
    s = np.interp(u, [0, st[0][0] + .55 * (st[0][1] - st[0][0]), st[1][0] - .1, st[1][0] + .35, n], [0, 7.05, 7.9, 10.2, 13.3])
    i = int(np.searchsorted(web_t, s, 'right')) - 1
    if i not in _web:
        _web.clear()
        _web[i] = np.asarray(Image.open(web[i]).convert('RGB'))
    f = _web[i]
    if V:
        return fit(f[round(.06 * len(f)):round(.94 * len(f))], W, H).copy()
    a = BACK.copy()
    k, w = round(.175 * len(f)), f.shape[1]
    paste(a, fit(f[k:k + round(w * 1.08)], 1000, H), W - 1000, 0)
    put(a, icon(150), 460, 330)
    put(a, words('SkyRadar', 84, 'ExtraBold'), 460, 480)
    put(a, words('Chỗ nào đủ tối, đêm nào trời trong', 40, 'Medium', width=620), 460, 580)
    return a


@lru_cache(None)
def icon(n):
    im = Image.open(ICON).convert('RGBA').resize((n, n), Image.LANCZOS)
    m = Image.new('L', (4 * n, 4 * n), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, 4 * n - 1, 4 * n - 1], .9 * n, fill=255)
    im.putalpha(m.resize((n, n), Image.LANCZOS))
    return np.asarray(im).astype(np.float32)


def s_ket(u, n, st):
    ask = u > st[2][0] - .1
    a = (C * (.32 if ask else .5)).astype(np.uint8)
    y = 420 if V else 190
    put(a, icon(230 if V else 180), W / 2, y)
    if ask:
        put(a, words('Trong máy bạn đang có bộ ảnh sao nào' + (' ' if V else '\n') + 'chụp xong rồi để đó chưa xử lý?', 78 if V else 70, 'ExtraBold', width=880 if V else 1700), W / 2, 830 if V else 470)
        put(a, words('studio.skyradar.vn', 50 if V else 44, 'Bold', GOLD), W / 2, 1130 if V else 720)
        put(a, words('SkyRadar - Đồng hành cùng nhiếp ảnh gia', 36, 'Medium'), W / 2, 1220 if V else 800)
    else:
        put(a, words('Astro Studio', 104 if V else 100, 'ExtraBold'), W / 2, 660 if V else 380)
        put(a, words('Miễn phí, chạy trên Windows', 50 if V else 46, 'Medium'), W / 2, 790 if V else 500)
        put(a, words('studio.skyradar.vn', 74 if V else 70, 'Bold', GOLD, 170), W / 2, 950 if V else 640)
    return a


DRAW = {k[2:]: v for k, v in list(globals().items()) if k.startswith('s_')}


def frame(t):
    i = next((i for i, s in enumerate(SCENES) if t < s[2]), len(SCENES) - 1)
    name, a, b, st = SCENES[i]
    im = DRAW[name](t - a, b - a, st)
    for p, q, text in SAY:
        if name != 'ket' and p - .06 <= t < q + .12:           # cảnh cuối đã có chữ to
            side = name == 'skyradar' and not V                # bản đồ ở bên phải, đừng che
            put(im, words(text, 52 if V else 46, 'Bold', plate=190, width=900 if V else 760 if side else 1500), 460 if side else W / 2, CAP_Y - 30 * side)
            break
    return im


def srt():
    f = lambda s: f'{int(s // 3600):02}:{int(s // 60 % 60):02}:{int(s % 60):02},{round(s % 1 * 1000) % 1000:03}'
    return '\n'.join(f'{i}\n{f(p)} --> {f(q + .1)}\n{s}\n' for i, (p, q, s) in enumerate(SAY, 1))


if stills:
    for s in stills:
        Image.fromarray(frame(s)).save(out.with_name(f'{out.stem}-{s:05.1f}.jpg'), quality=90)
    print(round(TOTAL, 2), [(n, round(a, 2)) for n, a, *_ in SCENES])
    sys.exit()

SR = 48000


def sound(f, sec=None):
    a = subprocess.run(['ffmpeg', '-v', 'error', *(['-stream_loop', '-1'] if sec else []), '-i', str(f), *(['-t', f'{sec:.3f}'] if sec else []), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                       capture_output=True, check=True).stdout
    return np.frombuffer(a, np.float32).reshape(-1, 2).copy()


def level(a):
    """độ to của phần có tiếng, dB"""
    e = np.sqrt((a[:len(a) // 960 * 960].reshape(-1, 960, 2) ** 2).mean((1, 2)))
    return 20 * np.log10(np.sqrt(np.mean(e[e > .1 * np.percentile(e, 95)] ** 2)))


def mix():
    """giọng to đều nhau, nhạc nền một mức từ đầu tới cuối (không hạ xuống nâng lên theo giọng)"""
    n = round(TOTAL * SR)
    bed = sound(MUSIC, TOTAL)[:n]
    bed *= 10 ** ((-37 - level(bed)) / 20)
    edge = np.minimum(np.arange(n) / (.8 * SR), (n - np.arange(n)) / (2. * SR)).clip(0, 1)
    out = bed * edge[:, None]
    for at, f in VOICE:
        a = sound(f)
        a *= 10 ** ((-17 - level(a)) / 20)
        k = round(.015 * SR)
        a[:k] *= np.linspace(0, 1, k)[:, None]
        a[-k:] *= np.linspace(1, 0, k)[:, None]
        i = round(at * SR)
        j = max(0, -i)
        m = min(len(a), n - i)
        out[i + j:i + m] += a[j:m]
    return out / 2                             # chừa chỗ cho đỉnh tiếng; độ to chỉnh lại lúc ghi video


raw = out.with_suffix('.wav')
with wave.open(str(raw), 'wb') as w:
    w.setparams((2, 2, SR, 0, 'NONE', ''))
    w.writeframes((mix().clip(-1, 1) * 32767).astype('<i2').tobytes())
said = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(raw), '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True, encoding='utf-8', errors='replace').stderr
gain = -14 - float([x for x in said.splitlines() if ' I: ' in x][-1].split('I:')[1].split('LUFS')[0])
if '--tieng' in sys.argv:                      # chỉ làm phần tiếng để kiểm
    print(raw, round(TOTAL, 2), 'giây, nâng', round(gain, 1), 'dB')
    sys.exit()
cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', str(raw), '-map', '0:v', '-map', '1:a',
       '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-maxrate', '16M', '-bufsize', '24M', '-pix_fmt', 'yuv420p',
       '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv',
       '-af', f'volume={gain:.2f}dB,alimiter=limit=0.84:attack=3:release=60:level=0', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-t', f'{TOTAL:.2f}', str(out)]
pipe = subprocess.Popen(cmd, stdin=subprocess.PIPE)
cuts, last, left = {round(s[1] * FPS) for s in SCENES[1:]}, None, 0
for i in range(round(TOTAL * FPS)):
    im = frame(i / FPS)
    if i in cuts:
        old, left = last, 6
    if left:                                   # mờ chồng 6 khung giữa hai cảnh
        k = left / 7
        im = (im * (1 - k) + old * k).astype(np.uint8)
        left -= 1
    last = im
    pipe.stdin.write(im.tobytes())
pipe.stdin.close()
if pipe.wait():
    sys.exit('ffmpeg hỏng')
raw.unlink()
out.with_suffix('.srt').write_text(srt(), 'utf-8')
print(out, round(TOTAL, 2), 'giây')
