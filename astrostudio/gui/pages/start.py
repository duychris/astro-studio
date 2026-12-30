"""The way into a new project: photos are dropped or chosen, read on a thread, and only then the page asks the few things it cannot
tell by itself. This part holds what the user sees of it (reading, which set, what is wrong, what was found, name, the button);
what the frames mean and how a project is made of them is in importing.py."""
import re
import shutil
from pathlib import Path

from PyQt6.QtCore import QRectF, QThread, QTimer, Qt, pyqtSignal
from PyQt6.QtGui import QImage, QPainter, QPixmap, QTransform
from PyQt6.QtWidgets import QFileDialog

from ... import camera, scan
from ..common import _dur, _set_main, library, settings
from ..entry import cover, goal_picture
from ..i18n import engine_text, tr
from ..landbrush import first_look, from_readings
from .importform import GOALS, PLACES

BAD_NAME = re.compile(r'[\\/:*?"<>|]')


class _Stopped(Exception):
    pass


class Reader(QThread):
    """fn(tick) on a thread of its own; tick(done, all) reports, and ends the work once stop() was called"""
    told = pyqtSignal(int, int)
    done = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, fn):
        super().__init__()
        self.fn, self._stop = fn, False

    def stop(self):
        self._stop = True

    def tick(self, done, all_):
        if self._stop:
            raise _Stopped
        self.told.emit(done, all_)

    def run(self):
        try:
            r = self.fn(self.tick)
        except _Stopped:
            return
        except Exception as e:  # noqa: BLE001 - shown to the user
            if not self._stop:
                self.failed.emit(engine_text(str(e)) if type(e) is ValueError else tr('Không đọc được: {m}').format(m=engine_text(f'{type(e).__name__}: {e}')))
            return
        if not self._stop:
            self.done.emit(r)


def small(file, side=520):
    """a quick look at a frame, from the picture the camera put into it; from the readings when it put none"""
    jpg = camera.embedded_jpeg(file) if str(file).lower().endswith(camera.RAW_EXT) else None
    if jpg:
        img = QImage.fromData(jpg)
        turn = {3: 180, 6: 90, 8: 270}.get(camera.read_exif(file).get('orientation'))
        img = img.transformed(QTransform().rotate(turn)) if turn and not img.isNull() else img
    else:
        img = first_look(file) if str(file).lower().endswith(scan.IMAGE_EXT + camera.RAW_EXT) else None
    if img is None or img.isNull():
        return None
    return img.scaled(side, side, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)


def tiny(file):
    """the thumbnail near the start of a camera file; the whole file is read only when there is none"""
    if str(file).lower().endswith(camera.RAW_EXT):
        with open(file, 'rb') as fh:
            head = fh.read(400_000)
        i = head.find(b'\xff\xd8\xff')
        while i >= 0:
            j = head.find(b'\xff\xd9', i + 1000)
            img = QImage.fromData(head[i:j + 2]) if j > 0 else QImage()
            if not img.isNull() and 100 <= max(img.width(), img.height()) <= 700:
                turn = {3: 180, 6: 90, 8: 270}.get(camera.read_exif(file).get('orientation'))
                return img.transformed(QTransform().rotate(turn)) if turn else img
            i = head.find(b'\xff\xd8\xff', i + 3)
    return small(file, 120)


def when(t):
    return tr('{d} lúc {t}').format(d=f'{t:%d/%m}', t=f'{t:%H:%M}') if t else ''


def _set(exp, iso):
    """exposure and ISO of a set, short"""
    return ', '.join(x for x in (each(exp), f'ISO {iso}' if iso else '') if x)


def each(lo, hi=None):
    """how long the frames were exposed, in words; '' when the files do not say"""
    hi = hi or lo
    if not lo or not hi:
        return ''
    mid = (lo + hi) / 2
    if mid < 1:
        return tr('1/{n} giây mỗi tấm').format(n=round(1 / mid))
    if mid < 100:
        return tr('{s:g} giây mỗi tấm').format(s=round(mid, 1)) if hi - lo < .05 * mid else tr('{a:g} đến {b:g} giây mỗi tấm').format(a=round(lo, 1), b=round(hi, 1))
    return tr('khoảng {m} phút mỗi tấm').format(m=max(2, round(mid / 60)))


class StartMixin:
    def _start_state(self):
        """what the page knows, before the window is built"""
        self._import_note = ''
        self._import_view = None        # (image, caption, rgb) shown in the centre
        self._reading = self._reader = None             # name of what is being read, and the thread that reads it
        self._read_no = 0               # number of the look whose answer counts
        self._takes, self._take_on = None, [0]          # answer of a look that found several sets, and the ones marked
        self._takes_were = None         # the same after one of them was taken: the way back
        self._trouble = None            # (title, text) of what was wrong with the last thing given
        self._pick = None               # a few frames were chosen out of a longer set
        self._from, self._scan_words = [], ('', '')
        self._used = self._go_wish = self._goal_by_hand = self._creatable = False
        self._cost = None               # (minutes, GB)
        self._name_bad = self._renamed = ''
        self._name_taken = False
        self._chosen_root = None        # the project marked on the project page

    # ---------- reading. One look at a time: a later one puts an earlier one aside for good
    def import_path(self, path):
        self.import_paths([path])

    def import_paths(self, paths):
        """dropped, chosen or given: files or folders"""
        paths = [Path(p) for p in paths]
        if not paths:
            return
        if self._goal_wish is not None and (self._goal_wish == 3) != (paths[0].suffix.lower() in scan.FITS_EXT + scan.TIFF_EXT and paths[0].is_file()):
            self._goal_wish = None
        self._used = False                             # these photos are what the page is about now
        self.rail.select(1)
        self._pick = self._takes_were = None
        self._read(paths)

    def _read(self, paths, opening=False):
        """opening: take the one file as a finished picture, also a RAW"""
        def job(tick):
            r = self._open_job(str(paths[0])) if opening else scan.scan_paths(paths, tick)
            return self._looks(r, tick)
        self._start_reading(job, paths[0].name or str(paths[0]), paths)

    def _start_reading(self, job, name, paths=None):
        was = self._reading
        self._halt_reading()
        if paths:
            self.i_path.setText(str(paths[0]))
            self._from = list(paths)
        self.scan_result = self._takes = self._trouble = self._import_view = None
        self.i_land.reset()
        self.i_status.setText('')
        self._mosaic_busy = False
        no = self._read_no
        self._reading = name
        w = self._reader = Reader(job)
        w.told.connect(lambda a, b: self._read_no == no and self.entry.tell_scan(a, b))
        w.done.connect(lambda r: self._read_no == no and self._read_done(r))
        w.failed.connect(lambda m: self._read_no == no and self._read_failed(m))
        self._scan_words = (name, was or '')
        self._show_phase()
        self._keep(w)

    def _halt_reading(self):
        """what is being read now is not wanted any more: its answer, and its complaint, are not listened to"""
        self._read_no += 1
        self._reading = None
        if self._reader is not None:
            self._reader.stop()
            self._reader = None

    def _looks(self, r, tick=None):
        """the pictures the page will show, made on the thread too"""
        if r['kind'] == 'none' and r.get('stacks'):      # nothing to stack, but a stacked image is here: open that instead
            r = self._open_job(r['stacks'][0]['file'])
            r['note'] = tr('Không có ảnh thô nên mở ảnh đã stack. ')
        if r['kind'] == 'linear' and 'preview' not in r:
            r['preview'] = scan.preview_rgb(r['file']['file'])
        if r.get('whole') == 1:                          # one RAW frame with nothing around it
            return self._open_job(r['picked'][0])
        for i, t in enumerate(r.get('takes') or []):
            t['look'] = small(t['files'][len(t['files']) // 2])
        light = next((g['files'][0] for g in r.get('groups') or [] if g['role'] == 'light'), None)
        if light and not r.get('takes') and r['kind'] != 'dwarf':
            r['look'] = first_look(light)
            r['look_own'] = from_readings(light)
        if light and not r.get('takes') and r['kind'] == 'camera' and 'shot' not in r:
            lights = [f for g in r['groups'] if g['role'] == 'light' for f in g['files']]
            r['shot'] = scan.by_time(lights)
        return r

    def _read_done(self, r):
        self._reading = self._reader = None
        if r['kind'] == 'stacks':
            self._set_import_mode(0, rescan=False)
            self._remember_place()
            return self._open_many(r['files'])
        if r['kind'] == 'none':
            name = Path(self.i_path.text()).name or self.i_path.text()
            return self._say_trouble(tr('Không thấy ảnh trong {name}').format(name=name),
                                     tr('Không có ảnh RAW, FITS, TIF, Dwarf hay Seestar.'))
        self._remember_place()
        if r.get('takes'):
            self._takes, self._take_on = r, [0]
            return self._show_phase()
        self._take_in(r)

    def _take_in(self, r):
        wish = self._goal_wish
        self._import_note = r.pop('note', '')
        self._set_import_mode(0 if r['kind'] == 'linear' else 1, rescan=False)
        self._goal_wish = wish
        if r.get('picked') and r['whole'] > len(r['picked']):
            self._pick = {'r': r, 'k': len(r['picked']), 'n': r['whole'], 'few': False}
        self._scan_done(r)

    def _read_failed(self, text):
        self._reading = self._reader = None
        jpg = '.jpg' in text.lower() and 'JPG' in text
        self._say_trouble(tr('Chưa đọc được JPG') if jpg else tr('Chưa đọc được ảnh này'), text)

    def _say_trouble(self, title, text):
        self._trouble = title, text
        self.i_status.setText(text)
        self._show_phase()

    def _stop_reading(self):
        self._halt_reading()
        self._show_phase()

    def _clear_import(self):
        """the page as it was before any photo came in"""
        self._halt_reading()
        self._takes = self._takes_were = self._trouble = self._pick = self._import_view = self._goal_wish = None
        self._used = self._go_wish = False
        self.i_path.setText('')
        self.i_target.setText('')
        self.i_dest.setText('')
        self.i_land.reset()
        self._few = None
        self.grid.close_set()
        self._forget_moved()
        self._set_import_mode(1, rescan=False)
        self._fold(False)
        self._show_phase()

    def new_project(self):
        self._clear_import()
        self.rail.select(1)

    # ---------- where photos come from
    def _pick_import(self):
        self._pick_files()

    def _pick_start(self):
        last = next(iter(self._places()), '')
        return str(self._from[0].parent if self._from else last or Path.home())

    def _pick_files(self):
        pat = lambda exts: ' '.join('*' + e for e in exts)  # noqa: E731
        files, _ = QFileDialog.getOpenFileNames(
            self, tr('Chọn ảnh'), self._pick_start(),
            tr('Ảnh đọc được ({p0});;RAW máy ảnh ({p3});;FITS ({p1});;TIFF ({p2})').format(
                p0=pat((*camera.RAW_EXT, *scan.FITS_EXT, *scan.TIFF_EXT)), p1=pat(scan.FITS_EXT), p2=pat(scan.TIFF_EXT), p3=pat(camera.RAW_EXT)))
        if files:
            self.import_paths(files)

    def _pick_folder(self):
        d = QFileDialog.getExistingDirectory(self, tr('Chọn thư mục ảnh'), self._pick_start())
        if d:
            self.import_paths([d])

    def _places(self):
        got = settings().value('import_places', []) or []
        return [got] if isinstance(got, str) else list(got)

    def _remember_place(self):
        p = Path(self.i_path.text())
        home = str(p.parent if p.suffix and not p.is_dir() else p)
        settings().setValue('import_places', [home, *(x for x in self._places() if x != home)][:PLACES])
        self._show_places()

    def _show_places(self):
        got = self._places()
        for b, p in zip(self.i_place_btns, got + [''] * PLACES):
            q = Path(p)
            b.setVisible(bool(p))
            b.setText(f'{q.parent.name} › {q.name}'.replace('&', '&&') if q.parent.name else p)
            b.setToolTip(p)
        self._any_place = bool(got)

    # ---------- which part of the page is on screen
    def _phase(self):
        if self._reading is not None:
            return 'scan'
        if self._takes is not None:
            return 'takes'
        if self._trouble is not None:
            return 'trouble'
        return 'ready' if self.scan_result is not None or self._many() else 'start'

    def _show_phase(self):
        """both halves of the import page, by what is known now"""
        p = self._phase()
        cams = {t['camera'] for t in (self._takes or {}).get('takes') or []}
        self.i_lead.setText('' if p != 'takes' else tr('Khác máy thì không ghép chung được, chọn một lượt.') if len(cams) > 1 else
                            tr('Chọn một lượt. Muốn ghép vài lượt thì giữ Ctrl.'))
        self.i_lead.setVisible(p == 'takes')
        self.i_place_box.setVisible(p in ('start', 'trouble') and self._any_place)
        self.i_ready.setVisible(p == 'ready')
        self.i_foot.setVisible(p in ('takes', 'ready'))
        self.i_take_row.setVisible(p == 'takes')
        self.i_go_row.setVisible(p == 'ready')
        if p == 'scan':
            self.entry.show_scan(*self._scan_words)
        elif p == 'takes':
            self._show_takes()
        elif p == 'trouble':
            self.entry.show_drop(*self._trouble)
        self._sync_mid()
        self._show_bars()
        self._tell_ready()

    def _sync_mid(self):
        """the middle of the window: the picture, or the place to put photos"""
        i = self.rail.current
        entry = i == 1 and self._phase() != 'ready' or i == 0 and self.proj is None and self._chosen_root is None
        if entry and (i == 0 or self._phase() == 'start'):
            self.entry.show_drop()
        self.mid.setCurrentWidget(self.entry if entry else self.grid if self._grid_on() else self.viewer)
        self.b_frames.setVisible(not self._grid_on())
        self._sync_view_bars()

    def _show_bars(self):
        """the steps that need a project say so instead of opening an empty page"""
        self.rail.set_bars({} if self.proj else {i: tr('Tạo dự án này trước') if self.rail.current == 1 and self._phase() == 'ready' else
                                                 tr('Mở hoặc tạo dự án trước') for i in (2, 3, 4, 5, 6)})

    def _enter_import(self):
        """the page comes on screen"""
        if self._used:
            self._clear_import()
        self._show_places()
        self._show_phase()
        v = self._import_view if self.scan_result else None
        if self._many():
            self._stack_selected()
        elif v:
            self._show(v[0], v[1], rgb=v[2])
        else:
            self._show(None, self._import_hint())
        self._enter_land_import()

    # ---------- several sets in one folder
    def _show_takes(self):
        r, ts = self._takes, self._takes['takes']
        cams = {t['camera'] for t in ts}
        cards = [(tr('{n} ảnh').format(n=t['n']), self._take_facts(t), t.get('look')) for t in ts]
        rest = sum(g['n'] for g in r['groups'] if g['role'] == 'light' or g['role'] == 'skip' and not g.get('hand')) - sum(t['n'] for t in ts)
        made = len(r.get('stacks') or [])
        note = (tr('Bỏ qua {n} ảnh lẻ, {m} ảnh đã stack.').format(n=rest, m=made) if rest > 0 and made else
                tr('Bỏ qua {n} ảnh lẻ.').format(n=rest) if rest > 0 else
                tr('Bỏ qua {m} ảnh đã stack.').format(m=made) if made else '')
        title = (tr('Không còn lượt Light nào') if not ts else tr('Thư mục này có ảnh của {n} máy').format(n=len(cams)) if len(cams) > 1 else
                 tr('Thư mục này có {n} lượt chụp').format(n=len(ts)))
        side = [(', '.join(x for x in (tr('{n} ảnh').format(n=g['n']), g.get('camera'), _set(g['exp'], g['iso']),
                                       tr('tự nhận vì ảnh đen') if g.get('seen') and not g.get('hand') else '') if x), g['role'], g['files'])
                for g in scan.beside(r['groups'])]
        self.entry.show_takes(title, cards, self._take_on, note, tr('Hoặc ghép chung cả {n} ảnh').format(n=sum(t['n'] for t in ts))
                              if len(ts) > 1 and self._alike(ts) else '', side)
        self._wheel.protect(self.entry)
        self._tell_take()

    @staticmethod
    def _take_facts(t):
        """what tells one set from another, in the lines of its card"""
        days = t['start'] and t['end'] and (t['end'] - t['start']).total_seconds() > 43200
        return [x for x in (', '.join(x for x in (t['camera'], f"{t['focal']:.0f} mm" if t['focal'] else '') if x),
                            tr('{a} đến {b}').format(a=when(t['start']), b=when(t['end'])) if days else when(t['start']),
                            _set(t['exp'], t['iso'])) if x]

    @staticmethod
    def _alike(ts):
        """one camera and one lens: could these be stacked together?"""
        focal = [t['focal'] or 0 for t in ts]
        return len({t['camera'] for t in ts}) == 1 and max(focal) <= 1.02 * min(focal)

    def _mark_take(self, i, more=False):
        ts, on = self._takes['takes'], self._take_on
        told = ''
        if not more:
            on = [i]
        elif i in on:
            on = [k for k in on if k != i] or on
        elif self._alike([ts[k] for k in (*on, i)]):
            on = sorted([*on, i])
        else:
            told = tr('Khác máy hoặc khác tiêu cự, không ghép chung được.')
        self._take_on = on
        self.i_status.setText(told)
        self.entry.mark(on)
        self._tell_take()

    def _tell_take(self):
        ts = [self._takes['takes'][i] for i in self._take_on if i < len(self._takes['takes'])]
        self.i_take_kind.setVisible(bool(ts))
        self.b_take.setEnabled(bool(ts))
        self.i_take_role.setCurrentIndex(camera.ROLES.index('light'))
        if not ts:
            return self.i_take_lbl.setText(tr('Đổi một nhóm bên dưới thành Light.'))
        n, cam = sum(t['n'] for t in ts), ts[0]['camera']
        text = (tr('Đang chọn {n} ảnh {cam}{at}.').format(n=n, cam=cam, at=', ' + when(ts[0]['start']) if ts[0]['start'] else '') if len(ts) == 1 else
                tr('Đang chọn {k} lượt, {n} ảnh {cam}.').format(k=len(ts), n=n, cam=cam))
        side = scan.beside(self._takes['groups'], scan.joined(ts))
        got = ', '.join(f"{sum(g['n'] for g in side if g['role'] == k)} {k}" for k in ('dark', 'flat', 'bias') if any(g['role'] == k for g in side))
        near = any(g['role'] == 'dark' and (g.get('camera') or cam) == cam for g in self._takes['groups'])
        text += ' ' + (tr('Kèm {what}.').format(what=got) if got else '')
        if near and not any(g['role'] == 'dark' for g in side):
            text += ' ' + tr('Dark trong thư mục khác giờ phơi hoặc ISO nên không dùng.')
        self.i_take_lbl.setText(' '.join(text.split()))
        self.b_take.setText(tr('Dùng lượt này') if len(ts) == 1 else tr('Ghép {k} lượt này').format(k=len(ts)))

    def _cast(self, files, role):
        """the user says what these frames are"""
        old = self._takes
        if role == 'light' and any(set(files) <= set(t['files']) for t in old['takes']):
            return
        kept = [old['takes'][i]['files'][0] for i in self._take_on if i < len(old['takes'])]
        r = self._takes = scan.recast(old, files, role)
        for t in r['takes']:
            if 'look' not in t:
                t['look'] = small(t['files'][len(t['files']) // 2])
        self._take_on = [len(r['takes']) - 1] if role == 'light' else [i for i, t in enumerate(r['takes']) if t['files'][0] in kept] or [0]
        self.i_status.setText('')
        QTimer.singleShot(0, self._show_phase)           # the box that was used is still at work

    def _other_take(self):
        """back to the sets, with what was said about them"""
        self._halt_reading()
        self._takes, self.scan_result = self._takes_were, None
        self.i_status.setText('')
        self._show_phase()

    def _use_take(self):
        if self._takes is None or not self._takes['takes']:
            return
        r, ts = self._takes, [self._takes['takes'][i] for i in self._take_on]
        take = ts[0] if len(ts) == 1 else scan.joined(ts)
        home = Path(self.i_path.text())
        self._takes_were = r
        self._start_reading(lambda tick: self._looks(scan.only(r, take, home), tick), home.name)

    def _use_all(self):
        self._takes_were = self._takes
        r = {**self._takes, 'takes': [], 'groups': scan.own_darks(self._takes['groups'])}
        self._start_reading(lambda tick: self._looks(r, tick), Path(self.i_path.text()).name)

    # ---------- a few frames were chosen: those, or the whole set they come from
    def _pick_toggled(self, few):
        q = self._pick
        if not q or q['few'] == few:
            return
        q['few'], r = few, q['r']
        if few and q['k'] == 1:
            return self._start_reading(lambda tick: self._looks(self._open_job(r['picked'][0]), tick), Path(r['picked'][0]).name)
        if few:
            keep = set(r['picked'])
            groups = [{**g, 'files': f, 'n': len(f)} for g in r['groups']
                      for f in [[x for x in g['files'] if x in keep] if g['role'] == 'light' else g['files']] if f and g['role'] != 'skip']
            r = {k: v for k, v in r.items() if k != 'look'} | {'groups': groups}
        self._set_import_mode(1, rescan=False)
        self._scan_done(r)

    # ---------- what was found, in words
    def _tell_ready(self):
        if not hasattr(self, 'i_title') or self._phase() != 'ready':
            return
        r, g = self.scan_result or {}, self._goal()
        kind, tip, words = r.get('kind'), '', ''
        if self._many():
            title, sub = tr('{n} ảnh đã stack').format(n=len(self.s_infos)), tr('Ghép theo vị trí sao.')
        elif kind == 'linear':
            f = r['file']
            n = f.get('frames') or 0
            title = tr('Ảnh đã stack từ {n} khung').format(n=n) if n > 1 else tr('Một tấm RAW') if f['type'] == 'raw' else tr('Ảnh đã stack')
            sub, tip = r.get('facts', ''), r.get('advice', '')
        elif kind == 'dwarf':
            n = sum(s['ok'] + (s['failed'] if self.i_failed.isChecked() else 0) for s in self._chosen())
            title, sub = tr('{n} ảnh {goal}').format(n=n, goal=GOALS[g][0]), tr('Dwarf 3, {n} phiên').format(n=len(r['sessions']))
            tip = '' if r['calib'] else tr('Không thấy CALI_FRAME, stack sẽ không có dark và flat.')
        else:
            rows = self._groups_with_roles()
            light = [x for x in rows if x['role'] == 'light']
            title = tr('{n} ảnh {goal}').format(n=len(self._row or ()) or sum(x['n'] for x in light), goal=GOALS[g][0])
            focal = sorted({round(x['focal']) for x in light if x.get('focal')})
            exps = [x['exp'] for x in light if x['exp']]
            sub = ', '.join(x for x in (' + '.join(sorted({x['camera'] for x in light if x['camera']})),
                                        '–'.join(str(x) for x in (focal if len(focal) < 3 else (focal[0], focal[-1]))) + ' mm' if focal else '',
                                        each(min(exps), max(exps)) if exps and max(exps) < 1.5 * min(exps) else '') if x)
            sub = sub or (tr('Ảnh TIF, đã có màu sẵn') if r.get('tif') else tr('Ảnh JPG hoặc TIF') if kind == 'images' else '')
            words = self._calib_words({x['role'] for x in rows}, g, bool(r.get('tif')))
            tip = '' if self._calib_asked() else words         # told beside the darks themselves
            if r.get('loose'):
                tip += (' ' if tip else '') + tr('Để riêng {n} ảnh lẻ, lấy lại ở Chi tiết.').format(n=r['loose'])
            if r.get('stacks'):
                tip += (' ' if tip else '') + tr('Bỏ qua {n} ảnh đã stack.').format(n=len(r['stacks']))
        self.i_title.setText(title)
        self.i_sub.setText(sub)
        self.i_tip.setText(tip)
        q = self._pick
        self.b_takes.setVisible(bool(self._takes_were))
        self.i_pick_box.setVisible(bool(q))
        if q:
            self.i_pick_all.setText(tr('Cả lượt, {n} tấm chụp liền nhau').format(n=q['n']))
            self.i_pick_few.setText(tr('Chỉ {n} tấm đã chọn').format(n=q['k']))
            (self.i_pick_few if q['few'] else self.i_pick_all).setChecked(True)
        self._tell_few(self._groups_with_roles(whole=True))
        self._tell_moved()
        self._tell_calib(words)
        self.i_goal_pic.setPixmap(self._goal_pix(g))
        self.i_goal_name.setText(GOALS[g][0])
        self.i_goal_how.setText(tr('Đã đổi tay') if self._goal_by_hand else tr('App tự nhận'))
        self._foot_state()

    @staticmethod
    def _calib_words(roles, goal, tif):
        """dark and flat: what is missing and what the app does about it. Only where the frames are stacked"""
        if goal in (2, 4, 5):
            return ''
        if tif:
            return '' if 'flat' in roles else tr('Không có flat, tối góc xử lý ở bước San nền.')
        dark, flat = 'dark' in roles, 'flat' in roles
        return (tr('Có dark và flat.') if dark and flat else
                tr('Có dark, không có flat. App tự bù tối góc.') if dark else
                tr('Có flat, không có dark. App tự xoá điểm nóng.') if flat else
                tr('Không có dark, flat. App tự xoá điểm nóng và bù tối góc.'))

    # ---------- the goal: one line, or six cards to choose from
    def _goal_pix(self, g, w=88, h=50):
        k = self.devicePixelRatioF()
        pix = QPixmap(round(w * k), round(h * k))
        pix.setDevicePixelRatio(k)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cover(p, QRectF(0, 0, w, h), goal_picture(g), 5)
        p.end()
        return pix

    def _open_goals(self, on):
        self.i_goal_box.setVisible(on)
        self.i_goal_now.setVisible(not on)
        self.i_goal_why.setText('')

    def _goal_pressed(self, g):
        self._goal_by_hand = self._goal_by_hand or g != self._goal()
        self._open_goals(False)
        self._set_goal(g)
        self._show_phase()

    def _goal_bars(self):
        """why a goal does not fit these photos; the photos stay when it is pressed"""
        r = self.scan_result or {}
        kind, tif = r.get('kind'), r.get('tif')
        out = dict.fromkeys(range(6), '')
        if self.scan_result is None:
            return out
        if kind == 'linear':
            for i in (0, 1, 2, 4, 5):
                out[i] = tr('Ảnh này đã stack. {goal} cần các tấm gốc.').format(goal=GOALS[i][0]) if r['file']['type'] != 'raw' else \
                    tr('{goal} cần nhiều tấm, đang chỉ có một.').format(goal=GOALS[i][0])
            return out
        out[3] = tr('Ảnh chưa stack. Mục này cần FITS hoặc TIF đã ghép.')
        if tif:
            out[2] = tr('Vệt sao cần ảnh RAW, bộ này là TIF.')
        elif kind == 'images':
            for i in (0, 1, 2, 5):
                out[i] = tr('{goal} cần RAW, FITS hoặc TIF. JPG chỉ làm được timelapse.').format(goal=GOALS[i][0])
        elif kind in ('dwarf', 'seestar'):
            for i in (1, 2, 4) + ((5,) if kind == 'dwarf' else ()):
                out[i] = tr('{goal} cần RAW của máy ảnh, bộ này chụp bằng {scope}.').format(goal=GOALS[i][0], scope='Dwarf' if kind == 'dwarf' else 'Seestar')
        return out

    # ---------- name and place. i_dest holds the whole path, i_name is the last part of it
    def _home_dir(self):
        got = settings().value('save_in', '') or ''
        return Path(got) if got and Path(got).is_dir() else library()

    def _suggest(self, name):
        """a name for the project; a number behind it when there is such a project already"""
        home, was, n = self._home_dir(), name, 2
        while (home / name).exists():
            name, n = f'{was}-{n}', n + 1
        self.i_dest.setText(str(home / name))
        self._renamed = was if name != was else ''
        self._check_name()

    def _dest_changed(self, text):
        p = Path(text.strip()) if text.strip() else None
        self._renamed = ''
        if not self.i_name.hasFocus() or self.i_name.text().strip() != (p.name if p else ''):
            self.i_name.blockSignals(True)
            self.i_name.setText(p.name if p else '')
            self.i_name.blockSignals(False)
        self._check_name()

    def _name_typed(self, text):
        home = Path(self.i_dest.text()).parent if self.i_dest.text().strip() else self._home_dir()
        name = text.strip()
        self._name_bad = tr('Chưa đặt tên dự án.') if not name else \
            tr('Tên không dùng được dấu {signs}').format(signs='\\ / : * ? " < > |') if BAD_NAME.search(name) or name.endswith('.') else ''
        if not self._name_bad:
            self.i_dest.blockSignals(True)
            self.i_dest.setText(str(home / name))
            self.i_dest.blockSignals(False)
            self._renamed = ''
        self._check_name(typed=True)

    def _check_name(self, typed=False):
        if not typed:
            self._name_bad = ''
        d = self.i_dest.text().strip()
        taken = bool(d) and not self._name_bad and Path(d, 'project.json').exists()
        self._name_taken = taken
        self.i_name_err.setText(self._name_bad or (tr('Đã có dự án tên này.') if taken else ''))
        self.b_that.setVisible(taken)
        self.i_name_note.setText(tr('Đã có {name}, app thêm số vào sau.').format(name=self._renamed) if self._renamed else '')
        bad = bool(self._name_bad or taken)
        if self.i_name.property('bad') != bad:
            self.i_name.setProperty('bad', bad)
            self.i_name.style().unpolish(self.i_name)
            self.i_name.style().polish(self.i_name)
        home = Path(d).parent if d else self._home_dir()
        try:
            home = home.relative_to(Path.home())
        except ValueError:
            pass
        self.i_where.setText(tr('Lưu trong {place}').format(place=home))
        self.i_where.setToolTip(str(Path(d).parent) if d else '')
        self._foot_state()

    def _pick_dest(self):
        now = Path(self.i_dest.text().strip() or self._home_dir() / tr('Du_an'))
        up = next((x for x in now.parents if x.is_dir()), Path.home())
        d = QFileDialog.getExistingDirectory(self, tr('Chọn nơi lưu dự án'), str(up))
        if d:
            settings().setValue('save_in', '' if Path(d) == library() else d)
            self.i_dest.setText(str(Path(d) / now.name))

    # ---------- the button at the bottom, and what stands beside it
    def _fold(self, on):
        self.b_fold.setChecked(on)
        self.b_fold.setText(('▾  ' if on else '▸  ') + tr('Chi tiết'))
        self.i_more.setVisible(on)

    def _other_run(self):
        """name of the project that runs now, '' = none"""
        return self.proj.data['name'] if self.proc is not None and self.proj else ''

    def _foot_state(self):
        if not hasattr(self, 'b_only') or self._phase() != 'ready':
            return
        busy, looking = self._other_run(), self._mosaic_busy and self._goal() == 0
        named = not self._name_bad and not self._name_taken and bool(self.i_dest.text().strip())
        can = self._creatable and named and not busy and not self._go_wish and self._few_enough()
        self.b_create.setEnabled(can)
        self.b_only.setEnabled(can and not self.i_land.working())
        self.b_create.setText(tr('Chờ AI tô xong…') if self._go_wish else tr('Tạo và chạy'))
        self.i_spin.setVisible(self._go_wish or looking)
        _set_main(self.b_create, True)
        text, short = '', False
        if busy:
            text = tr('Đang chạy {name}. Xong mới chạy tiếp được.').format(name=busy)
        elif looking:
            text = tr('Đang tìm các ô trời…')
        elif not self._few_enough():
            text = tr('Cần ít nhất {n} tấm để ghép.').format(n=3)
        elif self._cost:
            text = tr('Khoảng {t}\nCần trống {gb} GB').format(t=_dur(self._cost[0] * 60), gb=max(1, round(self._cost[1])))
            free = self._free_gb()
            if free is not None and free < self._cost[1]:
                text, short = tr('Ổ {disk} còn {free} GB, cần khoảng {gb} GB.').format(
                    disk=Path(self.i_dest.text()).anchor.rstrip('\\/') or '/', free=int(free), gb=max(1, round(self._cost[1]))), True
        elif self.scan_result is not None or self._many():
            text = tr('Không phải ghép lại') if self._opening() and not self._many() else ''
        self.i_short.setText(text)
        self.i_short.setObjectName('warnText' if short else 'secondary')
        self.i_short.style().unpolish(self.i_short)
        self.i_short.style().polish(self.i_short)

    def _free_gb(self):
        d = Path(self.i_dest.text().strip() or self._home_dir())
        up = next((x for x in (d, *d.parents) if x.is_dir()), None)
        try:
            return shutil.disk_usage(up).free / 1e9 if up else None
        except OSError:
            return None

    def _create_and_run(self):
        """the button. While the model still looks for the land the wish is kept and followed by itself"""
        if self.i_land.working():
            self._go_wish = True
            return self._foot_state()
        if self._create_project() and self.proc is None:
            self.start_run()

    def _land_settled(self):
        wish, self._go_wish = self._go_wish, False
        self._foot_state()
        if wish and self.rail.current == 1 and self._phase() == 'ready':
            self._create_and_run()

    def _create_only(self):
        self._create_project()

    # ---------- something is held over the window
    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls() and any(u.isLocalFile() for u in e.mimeData().urls()):
            self.drop_cover.cover(True)
            e.acceptProposedAction()

    def dragLeaveEvent(self, e):
        self.drop_cover.cover(False)
        super().dragLeaveEvent(e)

    def dropEvent(self, e):
        self.drop_cover.cover(False)
        paths = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        e.acceptProposedAction()
        if paths:
            self.import_paths(paths)
