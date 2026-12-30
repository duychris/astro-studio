"""The 'before' side of every comparison: the one frame as it was shot that the run page shows first, laid on the picture it is
compared with, star on star. Where that cannot be (a panorama of many frames, a time-lapse, files that are gone) the page keeps
what it showed before: the picture as it was stacked, without the edits."""
from pathlib import Path

import cv2
import numpy as np
from PyQt6.QtGui import QImage

from .. import scan
from .common import Worker
from .i18n import tr
from .landbrush import first_look
from .widgets import to_qimage

MANY = ('pano_align', 'pano', 'timelapse_prep')         # one frame is not the whole picture, or not the moment that is shown
LONG = 1600                                             # px, where the stars are looked for


def one_frame(params):
    """the frame in the middle of the set a project starts from -> (QImage or None, name of the file)"""
    files = list(params.get('lights') or params.get('stacks') or [params.get('linear')])
    if params.get('sessions'):
        home = Path(str(params['sessions'][0]))
        files = sorted(str(f) for f in home.iterdir() if f.suffix.lower() in scan.FITS_EXT)
    files = [f for f in files if isinstance(f, str)]
    n = len(files)
    f = next((f for f in files[n // 2:n // 2 + 1] + files[:1] + files[-1:] if Path(f).is_file()), None)      # not all: a drive may be gone
    if f is None:
        return None, ''
    return (first_look(f) if Path(f).suffix.lower() not in scan.FITS_EXT + scan.TIFF_EXT else to_qimage(scan.preview_rgb(f))), Path(f).name


def pixels(img):
    """QImage -> h x w x 3 uint8, every pixel of it"""
    q = img.convertToFormat(QImage.Format.Format_RGB888)
    w, h, step = q.width(), q.height(), q.bytesPerLine()
    return np.frombuffer(q.constBits().asarray(step * h), np.uint8).reshape(h, step)[:, :3 * w].reshape(h, w, 3).copy()


def _stars(rgb):
    """stars of a picture brought to a fixed size -> {'xy', 'shape'}, that size / its own"""
    from ..blindsolve import detections
    k = min(1., LONG / max(rgb.shape[:2]))
    grey = rgb.astype(np.float32).mean(2)
    grey = cv2.resize(grey, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else grey
    return {'xy': detections(grey, 'points', 300)[:, :2], 'shape': grey.shape}, k


def fit(one, other):
    """The turn, shift and size (3 x 3) that lay the stars of picture one on those of the other, or None. Both h x w x 3 uint8."""
    from scipy.spatial import cKDTree

    from .. import mosaic
    (a, ka), (b, kb) = _stars(one), _stars(other)
    if min(len(a['xy']), len(b['xy'])) < 8:
        return None
    base = max(b['shape']) / max(a['shape'])
    M = None
    for k in (1., 1.05, .95, 1.1, 1.16, 1.22, 1.3, 1.4, 1.5, 1.62, 1.75, 1.9, 2.1, 2.3, .9, .85, .8, .75, .7, .66):  # cut at the borders, cropped, wider
        s = base * k
        M = mosaic.match({'xy': a['xy'] * s, 'shape': tuple(n * s for n in a['shape'])}, b)
        if M is not None:
            break
    if M is None:
        return None
    H = np.vstack([M, [0, 0, 1]]) @ np.diag([s, s, 1.])
    for near in (6, 3):                                 # a wide lens: the sky turns, but not like a sheet of paper
        p = cv2.perspectiveTransform(a['xy'][None].astype(np.float64), H)[0]
        d, j = cKDTree(b['xy']).query(p)
        ok = d < near
        if ok.sum() < 16:
            break
        G, _ = cv2.findHomography(a['xy'][ok], b['xy'][j[ok]], cv2.RANSAC, 2.)
        if G is None or abs(G[2, :2]).max() > 1e-3:
            break
        H = G
    return np.diag([1 / kb, 1 / kb, 1.]) @ H @ np.diag([ka, ka, 1.])


def lay(one, other, known=None, plain=True):
    """one (QImage) as large as the other picture (QImage) and lying on it -> (QImage, (transform in parts of the sizes, shape of the
    other)) or None.
    known: the transform found on an earlier step, for a picture of the same shape whose stars were taken out. plain: without stars, stretch it over the
    other when the shape is the same"""
    a, b = pixels(one), pixels(other)
    (h, w), (hb, wb) = a.shape[:2], b.shape[:2]
    H = fit(a, b)
    if H is None and known is not None and abs(known[1] / (wb / hb) - 1) < .003:
        H = np.diag([wb, hb, 1.]) @ known[0] @ np.diag([1 / w, 1 / h, 1.])
    if H is None:
        if not plain or abs((w / h) / (wb / hb) - 1) > .02:
            return None
        H = np.diag([wb / w, hb / h, 1.])
    size = float(np.sqrt(abs(np.linalg.det(H[:2, :2]))))
    if size < 1:                                        # made smaller first: a warp alone would skip pixels
        a = cv2.resize(a, None, fx=size, fy=size, interpolation=cv2.INTER_AREA)
    k = np.diag([w / a.shape[1], h / a.shape[0], 1.])
    seen = cv2.warpPerspective(np.full(a.shape[:2], 255, np.uint8), H @ k, (wb, hb))
    if (seen > 0).mean() < .9:                          # one of several fields: most of the other side would be empty
        return None
    out = np.ascontiguousarray(cv2.warpPerspective(a, H @ k, (wb, hb), flags=cv2.INTER_LINEAR))
    return QImage(out.data, wb, hb, 3 * wb, QImage.Format.Format_RGB888).copy(), (np.diag([1 / wb, 1 / hb, 1.]) @ H @ np.diag([w, h, 1.]), wb / hb)


def _job(params, single, other, known):
    img, name = single if single[0] is not None else one_frame(params)
    try:
        got = lay(img, other, known) if img is not None else None
    except Exception:  # noqa: BLE001 - only the side to compare with
        got = None
    return img, name, got


class CompareMixin:
    def _compare_state(self):
        self._single = ('', None, '')           # project, one frame of its set, the name of that file
        self._laid = ('', None)                 # project, how that frame lay on the last picture with stars
        self._first_side = False                # the other side is that frame, not the picture without the edits

    def _with_first(self, other, then):
        """lays the first frame on this picture, on a thread; then(QImage) when it is there, nothing when it cannot be"""
        if self.proj is None or other is None or self.proj.data['pipeline'][0]['stage'] in MANY:
            return
        root = str(self.proj.root)
        single = self._single[1:] if self._single[0] == root else (None, '')
        w = Worker(_job, dict(self.proj.data['pipeline'][0].get('params', {})), single, other, self._laid[1] if self._laid[0] == root else None)

        def done(got):
            if self.proj is None or str(self.proj.root) != root:
                return
            img, name, laid = got
            self._single = (root, img, name)
            if laid:
                self._laid = (root, laid[1])
                then(laid[0])
        w.done.connect(done)
        w.failed.connect(lambda _m: None)
        self._keep(w)

    def _compare_shown(self):
        """the picture in the middle, a result of the run or an export, gets the first frame for its other side"""
        img = self.viewer.after

        def then(before):
            if self.viewer.after is img and self.viewer.before is None:
                self.viewer.before, self._first_side = before, True
                self.viewer.set_split(self.b_split.isChecked())
                self._sync_split()
        self._with_first(img, then)

    def _compare_edits(self, plain):
        """the finishing page: its other side is the picture without the edits until the first frame lies on it"""
        self._before, self._first_side, of = plain, False, self.preview

        def then(before):
            if self.preview is of:
                self._before, self._first_side = before, True
                if self._last_final is not None and self.rail.current == 5:
                    self._show_final()
        self._with_first(plain, then)

    def _sync_split(self):
        """the button is there for the pages with something to compare, and says what with"""
        self.b_split.setEnabled(self.rail.current == 5 or self.viewer.before is not None)
        self.b_split.setToolTip(tr('So với một tấm gốc. Giữ phím \\ để chỉ xem tấm đó') if self._first_side else
                                tr('So trước và sau. Giữ phím \\ để chỉ xem ảnh trước'))
