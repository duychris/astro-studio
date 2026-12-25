"""AI models the user may fetch, and the one job they do so far: find the sky, so that the rest can be painted as land.

Nothing here comes with the app and nothing is fetched by itself: gui/models.py shows MODELS as a list, the user presses a
button. Without a model everything works as before. A model enters the list only after it did well on real night pictures;
which ones were looked at, their licences and the measurements: docs/nghien-cuu/tach-dat-ai.md.

The user ticks 'Giữ tiền cảnh', and that is when the model looks (the owner, 2026-12-24: "AI tự bôi phần trời và đảo ngược mặt nạ").
What it painted is shown on the picture and corrected with the brush. Asking for the land itself was tried first: a question per
hill, and bare trees, far ridges and lamps were left out; the sky is one piece."""
import zipfile
from dataclasses import dataclass

import cv2
import numpy as np

from . import tools
from .downloads import Item

FOLDER = tools._LOCAL / 'AstroStudio' / 'models'      # not inside the app's own folder: setup empties that with every new version
SIDE = 1024                                           # the picture is squeezed to this square, whatever its shape
MEAN, SPREAD = np.float32([.485, .456, .406]), np.float32([.229, .224, .225])
HOLE = .004                                           # of the picture: smaller gaps inside a piece are filled
POINTS = (.25, .06), (.75, .06), (.42, .18), (.08, .18), (.92, .18)        # where to ask: 0..1 of the width and height
BOTTOM = .3                                           # taken off the model's opinion (0..1) of a sky that covers the whole bottom row
EDGE = -1.                                            # its answer turns from no to yes at 0, which lies 2 to 3 thousandths of the picture above the ridge


@dataclass(frozen=True)
class Model:
    key: str
    name: str
    by: str
    licence: str
    page: str
    item: Item
    sell: bool = True                                 # False: the licence forbids pictures made for money


def models():
    """in the order shown"""
    hf = 'https://huggingface.co/vietanhdev/segment-anything-2.1-onnx-models'
    return [Model('sam2.1-tiny', 'SAM 2.1 tiny', 'Meta', 'Apache-2.0', hf,
                  Item(f'{hf}/resolve/6a3ac868340a3196a349050a6efae22a5acc0330/sam2.1_hiera_tiny_20260221.zip', 116507723, 0,
                       'c602cb3f6fd297312a415f885f0df3f0eef9fbb334b069c9d30e828f2ae7c69a', str(FOLDER), 'sam2.1_hiera_tiny_20260221.zip',
                       packed=False))]


class Sam:
    """SAM 2.1 in its two halves: look() once per picture (seconds), sky_at() per point (a tenth of a second).
    pieces_at(): whatever stands at a point the user pressed.
    Runs in OpenCV, which the app has anyway; the masks are the same, pixel for pixel, as from ONNX Runtime."""
    FEATURES = ['high_res_feats_0', 'high_res_feats_1', 'image_embed']

    def __init__(self, file):
        self.file, self.seen = file, None
        self.decoder = self._half('decoder')

    def _half(self, half):
        with zipfile.ZipFile(self.file) as z:
            return cv2.dnn.readNetFromONNX(np.frombuffer(z.read(next(n for n in z.namelist() if n.endswith(f'.{half}.onnx'))), np.uint8))

    def look(self, rgb):
        """rgb: uint8. The picture as it is: brightened first, the faint ridges behind a dark one get lost.
        The big half takes 2.4 GB while it works, so it is read for this and let go at once; the points do without it"""
        x = cv2.resize(rgb, (SIDE, SIDE), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        encoder = self._half('encoder')
        encoder.setInput(((x - MEAN) / SPREAD).transpose(2, 0, 1)[None])
        self.seen = [a.copy() for a in encoder.forward(self.FEATURES)]

    def sky_at(self, x, y, size):
        """x, y: 0..1 of the width and height; size: (w, h) wanted -> uint8 mask, 255 = the sky as seen from that point, or None.
        Only an answer that reaches the top of the picture will do (on the Milky Way the model may offer just its core), and one that
        also runs along the bottom counts for less: now and then it likes the whole picture best, land and all."""
        found = []
        for a, score in self._ask(x, y):              # three answers, and its own opinion of each
            m = piece(to_the_rim(cv2.resize(a, size, interpolation=cv2.INTER_CUBIC) > EDGE), x, y)
            if m is not None and m[0].mean() > 127:
                found.append((score - BOTTOM * m[-1].mean() / 255, m))
        return max(found, key=lambda f: f[0])[1] if found else None

    def pieces_at(self, x, y, size):
        """-> [(score, uint8 mask), ...], at most three, from small to large: a window, the house, the whole street"""
        found = []
        for a, score in self._ask(x, y):
            m = piece(to_the_rim(cv2.resize(a, size, interpolation=cv2.INTER_CUBIC) > 0), x, y)
            if m is not None and all(((m > 127) ^ (q > 127)).mean() > .1 * min((m > 127).mean(), (q > 127).mean()) for _, q in found):
                found.append((float(score), m))
        return sorted(found, key=lambda f: int((f[1] > 127).sum()))

    def _ask(self, x, y):
        for name, a in zip(self.FEATURES, self.seen):
            self.decoder.setInput(a, name)
        for name, a in (('point_coords', [[[x * SIDE, y * SIDE]]]), ('point_labels', [[1]]), ('has_mask_input', [0])):
            self.decoder.setInput(np.float32(a), name)
        self.decoder.setInput(np.zeros((1, 1, 256, 256), np.float32), 'mask_input')
        masks, scores = self.decoder.forward(['masks', 'iou_predictions'])
        return [(a.copy(), float(s)) for a, s in zip(masks[0], scores[0])]


def find_sky(file, rgb, size):
    """file: the model; rgb: uint8 (SIDE, SIDE, 3); size: (w, h) wanted -> uint8 mask, 255 = sky, or None.
    Asked from a few points; of the answers the one that agrees best with the others is taken (7 night pictures: as good as 30 points)"""
    sam = Sam(file)
    sam.look(rgb)
    seen = [m for m in (sam.sky_at(x, y, size) for x, y in POINTS) if m is not None]
    b = [m > 127 for m in seen]
    return max(zip([sum((i & j).sum() / (i | j).sum() for j in b) for i in b], range(len(b)), seen))[2] if seen else None


def to_the_rim(b):
    """the model stops a few pixels short of the sides of the picture; what it says just inside holds up to the side"""
    k = max(1, round(max(b.shape) * .008))
    return cv2.copyMakeBorder(b[k:-k, k:-k].astype(np.uint8), k, k, k, k, cv2.BORDER_REPLICATE) > 0


def piece(b, x, y):
    """What hangs together with the point, without holes and hairs -> uint8 mask, or None when the point is not in it"""
    h, w = b.shape
    i = cv2.connectedComponents(b.astype(np.uint8), connectivity=4)[1]
    i = i == (i[min(h - 1, int(y * h)), min(w - 1, int(x * w))] or -1)
    if not i.any():
        return None
    _, where, stats, _ = cv2.connectedComponentsWithStats((~i).astype(np.uint8), connectivity=4)
    small = stats[:, cv2.CC_STAT_AREA] < HOLE * b.size
    small[0] = False                                  # label 0 is the piece itself
    k = max(1, round(max(w, h) / 400)) | 1
    b = cv2.morphologyEx((i | small[where]).astype(np.uint8), cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
    return b * np.uint8(255) if b.any() else None
