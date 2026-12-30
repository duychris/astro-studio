"""What shows that a project is being worked on: the strip under the picture on the run page, and the chip at the top of every page.
The numbers come from pages/run.py; nothing here starts, stops or reads anything of the run itself."""
import time
from pathlib import Path

from PyQt6.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout

from . import motion
from .common import STAGE_NAMES, Worker, label
from .compare import one_frame
from .i18n import tr

STRIP = 20              # small pictures at most
STACKS = ('stack_camera', 'star_trails', 'timelapse_prep', 'pano_align', 'pano')        # steps that take in one frame after the other


class RunBarMixin:
    def _run_bar(self):
        w = self.run_bar = QFrame()
        w.setObjectName('runBar')
        v = QVBoxLayout(w)
        v.setContentsMargins(16, 10, 16, 10)
        v.setSpacing(8)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.rb_spin = motion.Spinner(18)
        row.addWidget(self.rb_spin)
        self.rb_tick = label('✓')
        self.rb_tick.setObjectName('okText')
        row.addWidget(self.rb_tick)
        self.rb_what = label('')
        self.rb_what.setStyleSheet('font-weight:600')
        row.addWidget(self.rb_what, 1)
        self.rb_left = label('', 'secondary')
        row.addWidget(self.rb_left)
        v.addLayout(row)
        self.rb_bar = motion.Bar(10)
        self.rb_bar.setAccessibleName(tr('Tiến độ dự án'))
        v.addWidget(self.rb_bar)
        self.rb_strip = motion.FrameStrip()
        self.rb_strip.hide()
        v.addWidget(self.rb_strip)
        w.hide()
        self._run_over = ''                     # said after a run that went through, until another page or project is opened
        self._run_from = 0.
        self._strip_of = None
        return w

    def _run_begins(self):
        self._run_over, self._run_from, self._part_shown = '', time.time(), 0.
        self._fill_strip()
        if self.rail.current == 3:
            self._show_run_picture()
        self._run_state()

    # ---------- the picture on the run page: one frame as it was shot, then what each step made of the set
    def _show_run_picture(self):
        img = self._latest_preview()
        if img is not None and not (self.proc is not None and self._preview_sid == 'out'):
            self._show(img, self._preview_caption(''))
            return self._compare_shown()
        of, one, name = self._single
        if of != str(self.proj.root):
            self._show(None, tr('Đang mở ảnh gốc…'))
            self._single = (str(self.proj.root), None, '')
            w = Worker(one_frame, dict(self.proj.data['pipeline'][0].get('params', {})))
            w.done.connect(lambda got, of=str(self.proj.root): self._single_read(of, *got))
            w.failed.connect(lambda _m, of=str(self.proj.root): self._single_read(of, None, ''))
            return self._keep(w)
        if one is None:
            return self._show(None, tr('Chưa có bước nào xong'))
        self._show(one, tr('Ảnh gốc: {f}').format(f=name))

    def _single_read(self, of, img, name):
        self._single = (of, img, name)
        if self.proj and str(self.proj.root) == of and self.rail.current == 3:
            self._show_run_picture()

    def _run_ends(self, ok, by_hand=False):
        """ok: every step went through; by_hand: the user stopped it and knows, so no call for attention"""
        self._run_over = tr('Xong cả {n} bước').format(n=len(self.proj.data['pipeline'])) if ok and self.proj else ''
        self.h_status.show()
        self._run_state()
        if not by_hand:
            motion.call(self)

    def _run_part(self):
        """how much of this run is done, 0..1"""
        cur = self._w.get(self._running_sid, 0.0) if self._running_sid else 0.0
        # never back: a step that starts to report its own % replaces a guess that may have been ahead
        self._part_shown = max(getattr(self, '_part_shown', 0.), min((self._w_done + self._sub * cur) / self._w_total, 1.0))
        return self._part_shown

    def _run_state(self):
        """both signs, by where the run is now"""
        if not hasattr(self, 'run_bar'):
            return
        on = self.proc is not None and self.proj is not None
        self.run_chip.setVisible(on)
        self.run_bar.setVisible(self.rail.current == 3 and (on or bool(self._run_over)))
        self.rb_spin.setVisible(on)
        self.rb_tick.setVisible(not on)
        if not on:
            self.rb_what.setText(self._run_over)
            self.rb_left.setText('')
            self.rb_bar.hide()
            self.rb_strip.hide()
            return
        part, sid = self._run_part(), self._running_sid
        self.h_status.hide()
        self.run_chip.tell(tr('Đang chạy {name}, {n} %').format(name=self.proj.data['name'], n=int(100 * part)), part)
        name = STAGE_NAMES.get(sid[3:], sid) if sid else ''
        got = getattr(self, '_sub_count', None)
        self.rb_what.setText(tr('Đang chuẩn bị…') if not sid else
                             tr('{step}: tấm {k} / {n}').format(step=name, k=min(got[0] + 1, got[1]), n=got[1]) if got else
                             tr('{step}: {what}').format(step=name, what=self._sub_label) if self._sub_label else
                             tr('Đang làm: {step}').format(step=name))
        gone, left = time.time() - self._run_from, ''
        if part > .04 and gone > 20:
            m = gone / part * (1 - part) / 60
            left = ', ' + (tr('còn khoảng {m} phút').format(m=round(m)) if m >= 1.5 else tr('còn chừng một phút'))
        self.rb_left.setText(tr('Bước {k} trên {n}').format(k=min(self._run_done + 1, self._run_total), n=self._run_total) + left)
        self.rb_bar.show()
        self.rb_bar.set(part)
        strip = bool(self.rb_strip.pics) and bool(sid) and sid[3:] in STACKS and self._strip_of == str(self.proj.root)
        self.rb_strip.setVisible(strip)
        self.rb_strip.tell(self._sub, strip)

    def _fill_strip(self):
        """small looks at some frames of the set, read on a thread; without them the bar alone tells"""
        self.rb_strip.fill([])
        self._strip_of = str(self.proj.root)
        lights = self.proj.data['pipeline'][0].get('params', {}).get('lights') or []
        if len(lights) < 3:
            return
        n = min(STRIP, len(lights))
        some = [lights[i * len(lights) // n] for i in range(n)]
        w = Worker(_looks, some)
        w.done.connect(lambda pics, of=self._strip_of: of == self._strip_of and (self.rb_strip.fill(pics), self._run_state()))
        w.failed.connect(lambda _m: None)
        self._keep(w)


def _looks(files):
    from .pages.start import tiny
    out = []
    for f in files:
        try:
            out.append(tiny(f) if Path(f).exists() else None)
        except Exception:  # noqa: BLE001 - only decoration
            out.append(None)
    return out
