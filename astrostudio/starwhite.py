"""White balance of a landscape at night, in two parts (the owner, 2026-12-24: "Trời cân màu theo sao, đất thì cân riêng").

Sky: a star like the sun comes out white. The stars are read from the bare RAW frames: debayering gives small stars too much red and
blue, and a balance made from such stars turns the whole picture green (why an earlier version of this step was taken out).
Land: nothing in it has a known colour. It keeps the white balance as shot, or that of the stars when the camera was modified for
astronomy (its own numbers are then far too red), and only a green or pink cast that lies on all of it is taken off.

Colour changes, brightness does not: each part keeps the brightness of its middle tones, burnt lamps stay white."""
from pathlib import Path

import cv2
import numpy as np

from . import camera, sensor, widesolve

# green over red, green over blue of the median star against those of a star like the sun (5800 K). A frame gives 750 to 1900 stars and
# the median one has about 6050 K; checked 2026-12-24 with Gaia's temperatures: within 2.5 % on a Nikon D4, D600 and Z 6II
TYPICAL = (1.017, .986)
ENOUGH = 60                     # stars
FAR = 2.                        # times the balance as shot: not believed
MODIFIED = .68                  # red gain of the stars over the maker's daylight: D4 0.83, D600 and Z 6II without their red filter 0.50
LUM = np.array([.2126, .7152, .0722], np.float32)
MOST = .35                      # log units of green cast taken off the land at most


def stars(bare, sites, burnt, sky=None, n=2500):
    """One bare frame (sensor numbers, black level off) -> light in R, G, B of its stars: round, not burnt, clear of the noise.
    sky: 1 = sky, any size, the way the sensor lies"""
    h, w = (v // 2 for v in bare.shape)
    planes = [np.mean([bare[y::2, x::2][:h, :w] for y, x in s], 0, dtype=np.float32) for s in sites]
    tops = np.max([bare[y::2, x::2][:h, :w] for s in sites for y, x in s], 0)
    xy = widesolve.detect(planes[1], n)
    x, y = (np.round(xy[:, i]).astype(int) for i in (0, 1))
    ok = (x > 11) & (x < w - 12) & (y > 11) & (y < h - 12)
    if sky is not None:
        m = cv2.resize(sky.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA)
        ok[ok] = m[y[ok], x[ok]] > .99
    x, y = x[ok], y[ok]
    if not len(x):
        return np.zeros((0, 3))
    gy, gx = np.mgrid[-10:11, -10:11]
    r = np.hypot(gx, gy)
    star, ring = r <= 4, (r > 6) & (r <= 10)
    rows, cols = y[:, None, None] + gy, x[:, None, None] + gx
    out, sure = [], tops[rows, cols][:, star].max(1) < .7 * burnt
    for p in planes:
        box = p[rows, cols]
        back = box[:, ring]
        mid = np.median(back, 1)
        noise = 1.4826 * np.median(np.abs(back - mid[:, None]), 1) * np.sqrt(star.sum())
        f = (box[:, star] - mid[:, None]).sum(1)
        sure &= f > 5 * noise
        out.append(f)
    return np.stack(out, 1)[sure]


def some(files, n=3):
    """the frames to measure: first, middle and last of the set"""
    files = [g for f in files for g in (sorted(Path(f).iterdir()) if Path(f).is_dir() else [Path(f)])]
    files = [f for f in files if f.suffix.lower() in camera.RAW_EXT and f.is_file()]
    return [files[i] for i in sorted({round(k * (len(files) - 1) / max(n - 1, 1)) for k in range(n)})] if files else []


def by_stars(ctx, files, sky=None, own_black=False):
    """RAW frames of the set -> gains (R, G = 1, B) on the sensor's own colours that make a star like the sun white, or None.
    sky: function (width, height) -> sky mask of the whole upright frame; own_black: see camera.raw_black"""
    light = []
    for f in some(files):
        got, burnt = sensor.readings(f), camera.white_level(f)
        if got is None or not burnt:
            continue
        black = camera.raw_black(f, own_black) or 0
        m = None
        if sky is not None:
            turn = {3: 2, 6: -1, 8: 1}.get(camera.orientation([f]), 0)
            h, w = got[0].shape
            m = np.rot90(sky(*((h // 4, w // 4) if turn % 2 else (w // 4, h // 4))), -turn)
        light.append(stars(got[0] * 65535 - black, got[1], burnt - black, m))
    light = np.concatenate(light) if light else np.zeros((0, 3))
    if len(light) < ENOUGH:
        ctx.log(f'   ! chỉ đo được {len(light)} sao trong file RAW: trời giữ cân trắng máy ghi lúc chụp')
        return None
    r, b = (float(np.median(light[:, 1] / light[:, c])) / k for c, k in ((0, TYPICAL[0]), (2, TYPICAL[1])))
    ctx.log(f'   cân màu trời theo {len(light)} sao: R x{r:.2f}, B x{b:.2f}')
    return np.array([r, 1, b], np.float32)


def cast(a, land):
    """a: white balanced sensor colours; land: 1 = land -> what green has to be multiplied by. Green plants and yellow lamps are no
    cast: the land counts as green (or pink) only when nine tenths of it are, and only by as much"""
    k = max(1, min(a.shape[:2]) // 400)
    size = (a.shape[1] // k, a.shape[0] // k)
    s = cv2.resize(a, size, interpolation=cv2.INTER_AREA)[cv2.resize(land, size, interpolation=cv2.INTER_AREA) > .99]
    s = s[(s > 0).all(1)]
    if len(s) < 200:
        return 1.
    lum = s.mean(1)
    s = s[(lum >= np.percentile(lum, 5)) & (s.max(1) < .5)]
    if len(s) < 200:
        return 1.
    e = np.log(s[:, 1]) - (np.log(s[:, 0]) + np.log(s[:, 2])) / 2
    lo, hi = np.percentile(e, (10, 90))
    return float(np.exp(-np.clip(lo if lo > 0 else hi if hi < 0 else 0, -MOST, MOST)))


def develop(a, got, burnt, m, star, sun, log=print):
    """camera.maker_colour() with the two balances. a: linear, the sensor's colours; got: balance as shot, matrix; burnt: the light of a
    burnt pixel; m: 1 = sky; star: by_stars(); sun: the maker's daylight balance or None -> linear sRGB, 1 = burnt"""
    shot, matrix = np.asarray(got[0], np.float32), got[1]
    own = shot / shot[1]
    if star is not None and np.abs(np.log(star / own)).max() > np.log(FAR):
        log('   ! màu sao lệch quá xa cân trắng lúc chụp: trời giữ cân trắng máy ghi')
        star = None
    old = camera.maker_colour(a, shot, matrix, burnt) / np.float32(burnt)
    top = np.clip((a.max(2) / burnt - .6) / .3, 0, 1)
    changed = 1 - top * top * (3 - 2 * top)      # a burnt pixel lost its colour: white, as the balance as shot leaves it

    def part(gains, where):
        """the same brightness as before in the middle of this part"""
        on = where[::4, ::4] > .99
        mid = np.median(a[::4, ::4][on], 0) if on.any() else np.ones(3, np.float32)
        lum = [float((mid * g) @ np.asarray(matrix, np.float32).T @ LUM) for g in (shot, gains)]
        return camera.maker_colour(a, gains * (lum[0] / lum[1] if min(lum) > 0 else 1), matrix, burnt) / np.float32(burnt)
    land = 1 - m
    new = old if star is None else part(star * shot[1], m)
    if (land > .99).mean() > .002:
        ground = own
        if star is not None and sun is not None and star[0] / sun[0] < MODIFIED:
            ground = star
            log('   máy đã đổi kính lọc (dư đỏ): đất cũng lấy màu ban ngày đo theo sao, không theo cân trắng máy ghi')
        g = cast(a / burnt * ground, land)
        if abs(g - 1) < .01:
            log('   cân màu đất riêng: đất không ngả lục hay hồng')
        elif g < 1:
            log(f'   cân màu đất riêng: bớt ngả lục, G x{g:.2f}')
        else:
            log(f'   cân màu đất riêng: bớt ngả hồng, G x{g:.2f}')
        new = new * m[..., None] + part(ground * np.array([1, g, 1], np.float32) * shot[1], land) * land[..., None]
    return old + (new - old) * changed[..., None]
