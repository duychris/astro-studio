"""'Vùng sáng', 'Vùng tối' and 'Khử mù': sliders that look at the picture around a point, not at the point alone.

One curve for the whole picture (finishing.tone_lut, projects made before 2027) has fixed limits. 'Vùng sáng' began at 0.35, over most
nebulae, and turned the white stars grey; 'Vùng tối' lifted the empty sky more than the faint cloud in it, which is fog. Here the limits
come from the picture: the sky level is where 'Vùng tối' begins, the brightest part of the object where 'Vùng sáng' ends. Every
point gets the gain of its surroundings, so fine detail keeps its contrast. The curves only ever rise: nothing brighter ends darker."""
import cv2
import numpy as np

LUM = np.array([.2126, .7152, .0722], np.float32)


def _step(a, b, x):
    t = np.clip((x - a) / max(b - a, 1e-6), 0, 1)
    return t * t * (3 - 2 * t)


def guided(x, r, eps, guide=None):
    """x made smooth over r pixels, but not across the edges of guide (itself by default)"""
    g = x if guide is None else guide
    box = lambda a: cv2.blur(a, (2 * r + 1,) * 2, borderType=cv2.BORDER_REFLECT)
    mg, mx = box(g), box(x)
    a = (box(g * x) - mg * mx) / (np.clip(box(g * g) - mg * mg, 0, None) + eps)
    return box(a) * g + box(mx - a * mg)


def curve(sky, spread, top, highlights=0., shadows=0., n=4096):
    """light around a point before -> after. sky, spread: level and unevenness of the empty sky; top: the brightest part of the object"""
    x = np.linspace(0, 1, n)
    y = x.copy()
    if highlights:
        a = max(sky + .25 * (top - sky), sky + 4 * spread + .02)
        if highlights < 0:
            t = np.maximum(x - a, 0) / max(top - a, .05)
            y += np.where(x > a, a + max(top - a, .05) * t / (1 - 1.2 * highlights * t) - x, 0)
        else:
            t = np.clip((x - a) / max(1 - a, .05), 0, 1)
            y += (1 - a) * .95 * highlights * t ** 1.25 * (1 - t)
    if shadows > 0:                              # faint light just over the sky; the sky itself stays
        a = sky + 1.5 * spread
        e = min(max(top, a + .3), .95)
        t = np.clip((x - a) / max(e - a, .05), 0, 1)
        y += (e - a) * 1.8 * shadows * _step(0, .12, t) * t * (1 - t) ** 2
    elif shadows < 0:                            # a gain, so nothing is cut to black
        y *= 2. ** (.9 * shadows * (1 - _step(0, .45, x)))
    return np.maximum.accumulate(np.clip(y, 0, 1)).astype(np.float32)


SMALL = 1000                    # px; the light around a point has no fine detail: measured on a small copy, so a slider answers at once at any size


def _copy(x):
    f = SMALL / max(x.shape[:2])
    return cv2.resize(x, (max(8, round(x.shape[1] * f)), max(8, round(x.shape[0] * f))), interpolation=cv2.INTER_AREA) if f < 1 else x


def _back(x, shape):
    return x if x.shape[:2] == shape[:2] else cv2.resize(x, shape[1::-1], interpolation=cv2.INTER_LINEAR)


def local(neb, m, highlights=0., shadows=0.):
    """neb: the picture without its stars, as seen (0..1); m: mask of the object"""
    if not (highlights or shadows):
        return neb
    s, empty = np.clip(_copy(neb.astype(np.float32)), 0, 1), _copy(m.astype(np.float32)) < .1
    Y = s @ LUM
    base = np.clip(guided(Y, max(2, round(.006 * max(Y.shape))), 1.5e-3), 0, 1)
    seen = base[empty] if empty.mean() > .01 else base[base <= np.percentile(base, 20)]
    sky = float(np.median(seen))
    spread = float(1.4826 * np.median(np.abs(seen - sky)))
    lut = curve(sky, spread, float(np.percentile(base, 99.95)), highlights, shadows)
    gain = lut[(base * (lut.size - 1) + .5).astype(np.int32)] / np.maximum(base, 1e-4)
    out = neb * _back(gain, neb.shape)[..., None]
    if highlights < 0:                           # a burnt core has no colour of its own; grey in a red nebula it would look green
        burnt = _step(.84, .92, s.min(2))
        if burnt.any():
            r = .012 * max(Y.shape)
            free = (1 - cv2.dilate(burnt, np.ones((3, 3), np.uint8)))[..., None]
            near = cv2.GaussianBlur(s / np.maximum(Y, 1e-3)[..., None] * free, (0, 0), r) / np.maximum(cv2.GaussianBlur(free, (0, 0), r), 1e-3)[..., None]
            burnt = cv2.GaussianBlur(burnt, (0, 0), 1.5)[..., None] * min(-2 * highlights, 1)
            out = out * _back(1 + (near / np.maximum(near @ LUM, 1e-3)[..., None] - 1) * burnt, neb.shape)
    over = np.maximum(np.maximum(out[..., 0], out[..., 1]), out[..., 2])
    return np.clip(out / np.maximum(over, 1)[..., None], 0, 1).astype(np.float32)


def night_curve(low, sky, top, highlights=0., shadows=0., n=4096):
    """the same for a night sky over land. low, sky: the darkest and the usual sky; top: the brightest part of the Milky Way"""
    x = np.linspace(0, 1, n)
    y = x.copy()
    if highlights < 0:                           # the band gives way; lamps and clouds beyond it stay the brightest there is, and near white
        a = low + .3 * max(top - low, .05)
        d = max(top - a, .1)
        t = np.maximum(x - a, 0) / d
        far = _step(top, 1, x)
        y = np.where(x > a, (a + d * t / (1 - 1.2 * highlights * t)) * (1 - far) + x * (1 + .25 * highlights) * far, x)
    elif highlights > 0:
        a = low + .3 * max(top - low, .05)
        t = np.clip((x - a) / max(1 - a, .05), 0, 1)
        y += (1 - a) * .95 * highlights * t ** 1.25 * (1 - t)
    if shadows > 0:                              # what is darker than the sky, that is the land, and a little the faint light over the sky; the sky stays
        y *= 2. ** (1.5 * shadows * (1 - _step(0, max(low, .02), x)))
        e = min(max(top, sky + .3), .95)
        t = np.clip((x - sky) / (e - sky), 0, 1)
        y += (e - sky) * .9 * shadows * _step(0, .12, t) * t * (1 - t) ** 2
    elif shadows < 0:
        y *= 2. ** (.9 * shadows * (1 - _step(0, .45, x)))
    return np.maximum.accumulate(np.clip(y, 0, 1)).astype(np.float32)


def night(img, sky, highlights=0., shadows=0.):
    """local() for a picture of the Milky Way, with or without land. sky: mask, 1 = sky"""
    if not (highlights or shadows):
        return img
    s = np.clip(_copy(img.astype(np.float32)), 0, 1)
    Y = s @ LUM
    far = cv2.medianBlur((Y * 255 + .5).astype(np.uint8), max(5, round(.02 * max(Y.shape)) | 1)).astype(np.float32) / 255
    base = np.clip(np.minimum(guided(Y, max(2, round(.006 * max(Y.shape))), 1.5e-3), far + .04), 0, 1)      # a star is no bright region: it goes with the sky around it
    up = _copy(np.asarray(sky, np.float32).reshape(img.shape[:2])) > .99
    seen = far[up] if up.mean() > .02 else far
    low, mid, top = (float(v) for v in np.percentile(seen, (10, 35, 99.5)))
    lut = night_curve(low, mid, top, highlights, shadows)
    out = img * _back(lut[(base * (lut.size - 1) + .5).astype(np.int32)] / np.maximum(base, 1e-4), img.shape)[..., None]
    over = np.maximum(np.maximum(out[..., 0], out[..., 1]), out[..., 2])
    return np.clip(out / np.maximum(over, 1)[..., None], 0, 1).astype(np.float32)


def defringe(stars, amount):
    """The violet rim a lens leaves around bright stars, taken off the star layer. No star is violet: whatever its heat, its green lies
    between its red and its blue. What red and blue both have over green comes from the lens. 0 = as it was."""
    if not amount:
        return stars
    g = stars[..., 1]
    over = np.clip(np.minimum(stars[..., 0], stars[..., 2]) - g, 0, None) * np.float32(min(amount, 1.))
    out = stars.copy()
    out[..., 0] -= over
    out[..., 2] -= over
    return out


def dehaze(img, amount):
    """The veil is the wide light that lies over dark and bright parts alike: the darkest of each neighbourhood, following the edges of the
    picture. Taken off the way light was added, (x - v) / (1 - v), so colours come back as well. Never more than what lies over most
    of the picture: a nebula is no veil."""
    if amount <= 0:
        return img
    x = np.clip(img, 0, 1).astype(np.float32)
    dark = cv2.GaussianBlur(_copy(x), (0, 0), 1.2).min(2)
    k = max(5, round(.03 * max(dark.shape)) | 1)
    low = cv2.erode(cv2.GaussianBlur(dark, (0, 0), k / 6), np.ones((k, k), np.uint8))
    low = np.clip(guided(low, 2 * k, 1e-3, dark), 0, dark)
    veil = cv2.GaussianBlur(np.minimum(low, float(np.percentile(low, 60))), (0, 0), k / 4)
    v = (.85 * min(amount, 1.) * _back(veil, x.shape))[..., None]
    return np.clip((x - v) / (1 - v), 0, 1)
