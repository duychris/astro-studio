"""Import page: what the frames that were read mean, what is asked about them, and the project made of them. Reading them and the
parts of the page around it are in start.py."""
import re
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QComboBox, QFileDialog, QHeaderView, QTableWidgetItem

from ... import presets, scan
from ...project import Project
from ..common import Worker, _dur, _fits_thumb, _plain_error, _solve_state, load_qimage, settings
from ..i18n import engine_text, tr
from ..landbrush import first_look, from_readings
from ..widgets import to_qimage
from .finish import MW_NAME
from .importform import FPS, ImportFormMixin
from .start import each


class ImportPageMixin(ImportFormMixin):
    # ---------- the goal: six buttons that set the older switches (mode, pano, mosaic, star trails, timelapse, kind of picture) below them
    def _goal(self):
        if self._opening():
            return 3
        if self._timelapse_import():
            return 4
        if self._trails_import():
            return 2
        return 5 if self._pano_import() or self._mosaic_import() else 1 if self._mw_import() else 0

    def _join_kind(self):
        """of 'Pano / Mosaic', the place in JOINS: what the user chose for these frames, else what they look like"""
        r = self.scan_result or {}
        if r.get('kind') == 'seestar' or r.get('tif'):
            return 1                              # a panorama is made from the RAW frames of a camera
        if self._join is not None or r.get('pano'):
            return self._join or 0
        focal = [g.get('focal') or 0 for g in r.get('groups', []) if g['role'] == 'light']
        return int(bool(self._mosaic_seen and self._mosaic_seen['mosaic']) or min(focal, default=0) > scan.PANO_LONGEST)

    def _set_join(self, k):
        self._join = k
        self._set_goal(5)

    def _show_goal(self):
        kind = (self.scan_result or {}).get('kind')
        wish = self._goal_wish if self.scan_result is None else None
        g = wish if wish is not None else self._goal()
        self.i_goal.button(g).setChecked(True)
        tif = bool((self.scan_result or {}).get('tif'))             # star trails and panoramas are made from RAW only
        for i, why in self._goal_bars().items():
            self.i_goal.button(i).bar(why if i != g else '')
        for i in (0, 1, 2, 5):
            self.i_goal.button(i).setEnabled(kind != 'images' and (i == 0 or kind != 'dwarf') and (i in (0, 5) or kind != 'seestar') and not (i == 2 and tif))
        self.i_goal.button(4).setEnabled(kind not in ('dwarf', 'seestar'))
        k = self._join_kind() if self.scan_result is None else int(self._mosaic_import())
        self.i_join.button(k).setChecked(True)
        self.i_join_box.setVisible(g == 5 and kind != 'seestar' and not tif)       # those can only be a mosaic

    def _set_goal(self, g):
        p = Path(self.i_path.text().strip().strip('"') or '-')
        if (g == 3) != self._opening():
            self._goal_wish = g
            self._set_import_mode(0 if g == 3 else 1, rescan=p.is_file() if g == 3 else p.is_dir())
        elif self.scan_result is None or self._reading is not None:
            self._goal_wish = g
            self._stacks_ui()                     # what this goal does not need goes at once
        elif self.scan_result.get('kind') in ('camera', 'images', 'seestar'):
            self._apply_goal(g)
            if (g == 0 or self._mosaic_import()) and self._mosaic_for is not self.scan_result:      # guessed as something else at the scan
                self._look_for_mosaic(self.scan_result)
                self._stacks_ui()
        self._show_goal()

    def _apply_goal(self, g):
        """on a scanned set of camera RAW (or JPG/TIF, Seestar) frames"""
        if self.scan_result and self.scan_result.get('kind') == 'images':
            g = 4
        elif g == 2 and (self.scan_result or {}).get('tif'):
            g = 0
        mosaic = g == 5 and self._join_kind() == 1
        if mosaic:
            self._mosaic_moves = False            # from here on the goal is the user's
        self.i_timelapse.setChecked(g == 4)
        self.i_trails.setChecked(g == 2)
        self.i_pano.setChecked(g == 5 and not mosaic)
        self.i_mosaic.setChecked(mosaic)
        self._stacks_ui()
        if self.i_preset.count() > 1 and g != 4:
            self.i_preset.setCurrentIndex(1 if g == 1 else 0)
        self._stacks_ui()
        self._update_estimate()

    def _opening(self):
        return self.i_mode.checkedId() == 0

    def _set_import_mode(self, i, rescan=True):
        """'Mở ảnh' (0): one stacked FITS file, or several matched by plate solve. 'Stack' (1): a folder of raw frames."""
        settings().setValue('import_mode', i)
        self.i_mode.button(i).setChecked(True)
        self.i_table.hide()                     # nothing to list before a scan
        self._halt_reading()
        self.scan_result = self._takes = self._trouble = self._cost = None
        self._mosaic_busy = False               # an answer still on its way is for the old scan
        self.s_infos = []
        self._refresh_stacks()
        self._import_view = None
        self.i_table.setRowCount(0)
        self.i_status.setText('')
        self.i_est.setText('')
        self.i_failed.hide()
        self._can_create(False)
        self._stacks_ui()
        if self.rail.current == 1:
            self.refresh_step(1)
        if rescan and self.i_path.text().strip():
            self._scan()

    def _many(self):
        """'Mở ảnh' with two or more stacked images: they are combined by plate solve."""
        return self._opening() and len(self.s_infos) > 1

    def _stacks_ui(self):
        many, opening = self._many(), self._opening()
        self.i_stk.setVisible(many)
        f = ((self.scan_result or {}).get('file') or {}).get('file', '')
        self.b_more.setVisible(opening and not many and Path(f).suffix.lower() in scan.FITS_EXT)   # combine reads FITS
        self.i_status.setVisible(not many)
        r = self.scan_result or {}
        camera_set = not opening and r.get('kind') == 'camera'
        pano, trails_on, tl_on = self._pano_import(), self._trails_import(), self._timelapse_import()
        self._offer_mw((opening and not many and r.get('kind') == 'linear') or (camera_set and not pano and not trails_on and not tl_on))
        mw = self._mw_import()
        if r.get('status_mw'):
            self.i_status.quiet(r['status_pano' if (pano or trails_on or tl_on) and r.get('status_pano') else 'status_mw' if mw else 'status'])
        self._show_goal()
        self.i_pano_help.setVisible(pano or mw and camera_set and bool(r.get('pano')))
        if not pano:
            self.i_pano_help.setText(tr('Các khung chụp nhiều hướng. Muốn ảnh rộng thì chọn Pano / Mosaic.'))
        self.i_land.setVisible(mw)
        self._enter_land_import()
        self.i_trails_help.setVisible(trails_on)
        self.i_tl_help.setVisible(tl_on)
        self.i_clean.setVisible(trails_on)
        for x in (self.i_run_lbl, self.i_run):
            x.setVisible((trails_on or tl_on) and self.i_run.count() > 0)
        many_ok = not opening and r.get('kind') in ('camera', 'seestar') and not pano and not mw and not trails_on and not tl_on
        note = self._mosaic_note() if many_ok else ''
        self.i_mosaic_help.setText(note)
        self.i_mosaic_help.setVisible(bool(note))
        self.i_bad.setVisible(many_ok and self.i_bad.list.count() > 0)
        # a pano needs no object; pixel size and focal length are asked only when the frames do not tell
        early = not opening and self.scan_result is None      # nothing read yet: only the goal chosen tells what will be asked
        for x in (self.i_target_lbl, self.i_target, self.i_target_hint):
            x.setVisible(not pano and not mw and not trails_on and not tl_on and not (early and self._goal_wish not in (None, 0)))
        for x in (self.i_preset_lbl, self.i_preset):
            x.setVisible(opening and self.i_preset.count() > 1)      # for raw frames the goal says it
        no_focal = pano and not all(gr.get('focal') for gr in r['groups'])
        pix = not many and not early and not trails_on and not tl_on and not (pano and r.get('pixel_known'))   # each stack carries its own scale in the FITS header
        for x in (self.i_pix_label, self.i_pix, self.i_pix_row):
            x.setVisible(pix)
        (self.i_need if no_focal else self.i_spare).addWidget(self.i_focal_row)        # asked for where it is seen, else among the details
        for x in (self.i_focal_lbl, self.i_focal, self.i_focal_row):
            x.setVisible(opening and not many or no_focal)
        flat = opening and not many and r.get('kind') == 'linear' and not mw and scan.needs_flatten(r['file'])
        self.i_flat.setVisible(flat)
        self.i_flat_note.setVisible(flat)
        self._say_flat()
        self.b_fold.setVisible(not many)
        if many:
            self._fold(False)
        if self._mosaic_busy:                   # only Deep-sky needs the answer; every other goal can start now
            self._can_create(self._goal() != 0)
        self._tell_ready()

    def _offer_mw(self, on):
        """the second choice of 'Loại ảnh' is for one opened picture or one set of camera RAW frames (not a pano)"""
        box = self.i_preset
        if on == (box.count() > 1):
            return
        box.blockSignals(True)
        if on:
            box.addItem(MW_NAME)
        else:
            box.setCurrentIndex(0)
            box.removeItem(1)
        box.blockSignals(False)

    def _mw_import(self):
        return self.i_preset.currentIndex() == 1

    def _galaxy_ha(self, pipeline):
        """a galaxy: its Ha is told from the light around it, not from the star colour (yellow core)"""
        for s in pipeline:
            if self._galaxy and s['stage'] == 'finish':
                s['params']['ha_local'] = True

    def _look_for_bad(self, r):
        """after a scan, behind the mosaic check: frames spoilt by a lamp or a lit band. Creating the project need not wait:
        the stack step looks too and the frame check page shows it. The frames of a camera are looked at by the grid (howmany.py)"""
        from ... import badframes
        self.i_bad.fill([])
        if r.get('kind') != 'seestar':
            return
        lights = [g for g in r['groups'] if g['role'] == 'light']
        if any(0 < (g.get('focal') or 0) <= scan.PANO_FOCAL for g in lights):
            return
        w = Worker(badframes.check, [f for g in lights for f in g['files']])
        w.done.connect(lambda bad, r=r: self._bad_found(r, bad))
        w.failed.connect(lambda _e: None)                      # only advice: the import goes on without it
        self._keep(w)

    def _bad_found(self, r, bad):
        if r is self.scan_result:
            self.i_bad.fill(bad)
            self._stacks_ui()

    def _show_bad(self, bad):
        from ... import badframes
        try:
            rgb = badframes.picture(bad)
        except Exception:  # noqa: BLE001 - the file is gone or the disk is unplugged
            rgb = None
        name = Path(bad['file']).name
        self._show(to_qimage(rgb / 255.0) if rgb is not None else None,
                   tr('{name} (kéo sáng để xem{p1})').format(name=name, p1=tr(", khung cam là chỗ nghi hỏng") if bad.get("box") else "") if rgb is not None
                   else tr('{name}: không mở được').format(name=name), hist=False)

    def _look_for_mosaic(self, r):
        """do the lights show several fields? The answer turns Deep-sky into a mosaic; the goal stays the user's to change.
        The caller runs _stacks_ui after it"""
        self._mosaic_seen, self._mosaic_busy = None, False
        self.i_bad.fill([])
        if r.get('kind') not in ('camera', 'seestar') or self._goal() != 0 and not self._mosaic_import():
            return
        self._mosaic_busy, self._mosaic_for = True, r
        w = Worker(scan.find_mosaic, r['groups'], None, self.i_pix.value() or None)
        w.done.connect(lambda m, r=r: self._mosaic_found(r, m))
        w.failed.connect(lambda _e, r=r: self._mosaic_found(r, None))
        self._keep(w)

    def _mosaic_found(self, r, m):
        if r is not self.scan_result:
            return                                             # another folder was scanned meanwhile
        self._mosaic_busy, self._mosaic_seen = False, m
        self._can_create(True)
        if m and m['mosaic'] and self._mosaic_moves and self._goal() == 0:
            self._join = 1
            self._apply_goal(5)
        self._stacks_ui()
        self._look_for_bad(r)                                  # one after the other: both read every frame

    def _mosaic_note(self):
        """for Deep-sky and for a mosaic: what the look at the frames found"""
        if self._mosaic_busy:
            return tr('Đang tìm các ô trời…')
        m, on = self._mosaic_seen, self._mosaic_import()
        n = len(m['fields']) if m else 0
        t = ''
        if m and m['mosaic']:
            t = (tr('{n} ô trời cạnh nhau. Stack từng ô rồi ghép.') if on else
                 tr('{n} ô trời cạnh nhau, Deep-sky chỉ giữ một ô. Muốn ghép hết thì chọn Pano / Mosaic.')).format(n=n)
        elif m and m['unsure']:
            t = (tr('Chụp {n} hướng. Stack từng hướng rồi ghép những ô định vị được.') if on else
                 tr('Chụp {n} hướng, chưa định vị được. Nếu là các ô cạnh nhau thì chọn Pano / Mosaic.')).format(n=n)
        elif on:
            t = tr('Nếu mọi ảnh cùng một ô thì stack như thường.')
        if m and m['apart']:
            t += (' ' if t else '') + (tr('{p0} ảnh ở vùng trời khác, nên tách ra thư mục riêng.').format(p0=sum(len(g['files']) for g in m['apart'])))
        return t

    def _mosaic_import(self):
        """'Stack' as a mosaic: RAW frames of a camera or a Seestar, stacked field by field."""
        return (not self._opening() and (self.scan_result or {}).get('kind') in ('camera', 'seestar') and self.i_mosaic.isChecked()
                and not (self._pano_import() or self._trails_import() or self._timelapse_import() or self._mw_import()))

    def _pano_import(self):
        """'Stack' with the pano box ticked on a set of camera RAW frames."""
        return not self._opening() and (self.scan_result or {}).get('kind') == 'camera' and self.i_pano.isChecked()

    def _trails_import(self):
        """'Stack' with the star trail box ticked on a set of camera RAW frames."""
        return not self._opening() and (self.scan_result or {}).get('kind') == 'camera' and self.i_trails.isChecked()

    def _timelapse_import(self):
        """'Stack' with timelapse active on camera RAW or JPG/TIF sequence."""
        return not self._opening() and (self.scan_result or {}).get('kind') in ('camera', 'images') and self.i_timelapse.isChecked()

    def _find_runs(self, lights, mode='trails'):
        """the runs of the frames marked as Light, the longest chosen; no list when there is only one"""
        key = (mode, tuple(lights))
        if self._runs[0] == key:
            return
        runs = scan.timelapse_runs(lights) if mode == 'timelapse' else scan.trail_runs(lights)
        self._runs = (key, runs)
        self._fill_runs(len(lights))

    def _fill_runs(self, all_):
        runs = self._runs[1]
        self.i_run.blockSignals(True)
        self.i_run.clear()
        if runs and len(runs[0]['files']) < all_:
            for r in runs:
                text = tr('{n} ảnh · {a} đến {b} · {s:g} giây').format(n=len(r['files']), a=f"{r['start']:%d/%m %H:%M}", b=f"{r['end']:%H:%M}",
                                                                       s=r['exp']) if r['start'] else tr('{n} ảnh').format(n=len(r['files']))
                self.i_run.addItem(text + (f" · {r['focal']:g} mm" if r['focal'] else ''))
            self.i_run.addItem(tr('Tất cả {n} ảnh Light').format(n=all_))
        self.i_run.blockSignals(False)
        for x in (self.i_run_lbl, self.i_run):
            x.setVisible(self.i_run.count() > 0)

    def _run_files(self, lights):
        i = self.i_run.currentIndex()
        return [f.replace('\\', '/') for f in self._runs[1][i]['files']] if self.i_run.count() and 0 <= i < len(self._runs[1]) else lights

    def _timelapse_toggled(self, on):
        r = self.scan_result or {}
        if on:
            if not self.i_pano.isChecked() and not self.i_trails.isChecked():
                self._mw_before = self._mw_import()
            self.i_pano.blockSignals(True)
            self.i_pano.setChecked(False)
            self.i_pano.blockSignals(False)
            self.i_trails.blockSignals(True)
            self.i_trails.setChecked(False)
            self.i_trails.blockSignals(False)
        if r.get('kind') in ('camera', 'images') and r.get('status_pano'):
            self.i_status.quiet(r['status_pano' if on else 'status'])
        self._stacks_ui()
        self._update_estimate()

    def _trails_toggled(self, on):
        r = self.scan_result or {}
        if on:
            if not self.i_pano.isChecked() and not self.i_timelapse.isChecked():
                self._mw_before = self._mw_import()             # the kind of picture comes back when the box is cleared
            self.i_pano.setChecked(False)
            self.i_timelapse.blockSignals(True)
            self.i_timelapse.setChecked(False)
            self.i_timelapse.blockSignals(False)
        if r.get('kind') == 'camera':
            self.i_status.quiet(r['status_pano' if on else 'status'])
        self._stacks_ui()
        if not on and not self.i_timelapse.isChecked() and getattr(self, '_mw_before', False) and self.i_preset.count() > 1:
            self.i_preset.setCurrentIndex(1)
        self._update_estimate()

    def _pano_toggled(self, on):
        r = self.scan_result or {}
        if on:
            self.i_trails.setChecked(False)
            self.i_timelapse.blockSignals(True)
            self.i_timelapse.setChecked(False)
            self.i_timelapse.blockSignals(False)
        if r.get('kind') == 'camera':
            self.i_status.quiet(r['status_pano' if on else 'status'])      # dark / flat advice is for stacking only
        self._stacks_ui()
        if on:
            self.i_pano_help.setText(tr('Chỉ dùng nhóm Light, không cần dark, flat.'))
        self._update_estimate()

    @staticmethod
    def _open_job(path):
        r = scan.open_image(path)
        r['preview'] = scan.preview_rgb(r['file']['file'])
        return r

    # ---------- import: stacks from any camera / night
    def _open_many(self, files):
        self.i_path.setText(str(Path(files[0])))
        self.s_infos = []
        self.add_stack_files(files)

    def _add_stacks(self):
        have = [i['file'] for i in self.s_infos]
        r = self.scan_result or {}
        if not have and r.get('kind') == 'linear':
            have = [r['file']['file']]                     # the image already open is the first of the set
        start = str(Path(have[-1]).parent) if have else str(Path.home())
        files, _ = QFileDialog.getOpenFileNames(self, tr('Chọn ảnh đã stack để ghép'), start,
                                                tr('Ảnh FITS (*.fit *.fits *.fts *.FIT *.FITS *.FTS)'))
        if files:
            self.add_stack_files(([] if self.s_infos else have) + files)

    def add_stack_files(self, files):
        from ...stages_wcs import describe_stack
        have = {i['file'] for i in self.s_infos}
        bad = []
        for f in files:
            f = str(Path(f))
            if f in have:
                continue
            try:
                self.s_infos.append(describe_stack(f))
            except Exception as e:  # noqa: BLE001 - shown to the user
                bad.append(f'{Path(f).name} ({_plain_error(str(e))})')
        self._refresh_stacks()
        if bad:
            self.s_status.setText(tr('Không đọc được: ') + '; '.join(bad))
        if len(self.s_infos) < 2:                          # one readable image: open it on its own
            keep = self.s_infos[0]['file'] if self.s_infos else self.i_path.text()
            self.s_infos = []
            self.i_path.setText(keep)
            self._import_note = (tr('Không đọc được: ') + '; '.join(bad) + '. ') if bad else ''
            self._set_import_mode(0)
            return
        self.scan_result = None
        self._stacks_ui()
        if self.s_infos:
            if not self.i_target.text().strip():
                obj = next((i['object'] for i in self.s_infos if i['object']), '')
                if obj:
                    self.i_target.setText(obj)
            if not self.i_dest.text().strip() or Path(self.i_dest.text()).parent == self._home_dir():
                tgt = re.sub(r'[^\w\-]', '', self.i_target.text().replace(' ', ''))
                self._suggest((tgt or tr('Ghep')) + tr('_ghep'))
            self.s_table.selectRow(len(self.s_infos) - 1)
            self._can_create(True)
            self._show_phase()

    def _remove_stacks(self):
        rows = sorted({i.row() for i in self.s_table.selectedIndexes()}, reverse=True)
        for r in rows:
            self.s_infos.pop(r)
        if len(self.s_infos) < 2:                          # back to opening one image
            keep = self.s_infos[0]['file'] if self.s_infos else ''
            self.s_infos = []
            self.i_path.setText(keep)
            self._set_import_mode(0)
            return
        self._refresh_stacks()

    def _refresh_stacks(self):
        from ...stages_wcs import default_ref
        t = self.s_table
        t.setRowCount(0)
        has_target = bool(self.i_target.text().strip())
        for info in self.s_infos:
            r = t.rowCount()
            t.insertRow(r)
            name = Path(info['file']).name
            name = name if len(name) <= 34 else '…' + name[-33:]
            sub = f"{info['width']}×{info['height']}" + (tr(" · {p0} khung").format(p0=info['frames']) if info['frames'] else '')
            it = QTableWidgetItem(f'{name}\n{sub}')
            it.setToolTip(info['file'])
            t.setItem(r, 0, it)
            t.setItem(r, 1, QTableWidgetItem(info['camera'] or '—'))
            sc = info['scale']
            t.setItem(r, 2, QTableWidgetItem('—' if not sc else f'{"" if info["solved"] else "~"}{sc:.2f}″/px'))
            t.setItem(r, 3, QTableWidgetItem(_solve_state(info, has_target)))
            t.setRowHeight(r, 44)
        t.resizeColumnsToContents()
        t.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        keep = self.s_ref.currentIndex()
        self.s_ref.blockSignals(True)
        self.s_ref.clear()
        if self.s_infos:
            auto = Path(self.s_infos[default_ref(self.s_infos)]['file']).name
            self.s_ref.addItem(tr('Tự chọn: phủ rộng nhất ({auto})').format(auto=auto))
            for info in self.s_infos:
                self.s_ref.addItem(Path(info['file']).name)
            self.s_ref.setCurrentIndex(keep if 0 <= keep < self.s_ref.count() else 0)
        self.s_ref.blockSignals(False)
        n = len(self.s_infos)
        cams = sorted({i['camera'] for i in self.s_infos if i['camera']})
        todo = sum(not i['solved'] for i in self.s_infos)
        if not n:
            self.s_status.setText('')
        else:
            parts = [tr('{n} ảnh').format(n=n), tr('{p0} máy ({p1})').format(p0=len(cams), p1=", ".join(cams)) if cams else '']
            if todo:
                parts.append(tr('{todo} ảnh chưa định vị sao, mất vài giây mỗi ảnh').format(todo=todo))
            seen = ''
            if n > 1:
                from ...mosaic import layout_of_stacks
                lay = layout_of_stacks([i['file'] for i in self.s_infos])
                if todo:
                    seen = tr(' Định vị xong mới biết có phải mosaic không.')
                elif lay['mosaic']:
                    seen = tr(' {p0} ô trời cạnh nhau, sẽ ghép mosaic.').format(p0=lay['fields'])
                elif len(set(lay['field'])) == 1:
                    seen = tr(' Các ảnh cùng một vùng trời.')
                if lay['apart']:
                    seen += tr(' {p0} ảnh ở vùng trời khác, không ghép vào được.').format(p0=len(lay['apart']))
            self.s_status.setText(' · '.join(p for p in parts if p) + '.' + seen)
        self.b_stk_remove.setEnabled(n > 0)
        if self._many():
            self._can_create(True)

    def _stack_selected(self):
        rows = sorted({i.row() for i in self.s_table.selectedIndexes()})
        if not rows or rows[0] >= len(self.s_infos):
            self._show(None, self._import_hint())
            return
        f = self.s_infos[rows[0]]['file']
        self._show(None, tr('Đang mở {p0}…').format(p0=Path(f).name))
        w = Worker(_fits_thumb, f)
        w.done.connect(lambda rgb, f=f: self._show(to_qimage(rgb), tr('{p0} (tự kéo sáng)').format(p0=Path(f).name), rgb=rgb))
        w.failed.connect(lambda m, f=f: self._show(None, tr('{p0}: không mở được ({m})').format(p0=Path(f).name, m=m)))
        self._keep(w)

    @staticmethod
    def _no_flats(infos):
        """camera stacks made without flats: their dark corners would show as a grid in a mosaic"""
        try:
            return all(scan.needs_flatten(scan.fits_info(i['file'])) for i in infos)
        except Exception:  # noqa: BLE001 - only a refinement
            return False

    def _create_stacks_project(self):
        from ... import camera
        from ...stages_wcs import default_ref
        infos, dest = self.s_infos, self.i_dest.text().strip()
        if not infos:
            self.s_status.setText(tr('Chọn ít nhất hai ảnh để ghép.'))
            return
        if not dest:
            self.s_status.setText(tr('Chọn nơi lưu dự án.'))
            return
        if Path(dest, 'project.json').exists():
            self.s_status.setText(tr('Thư mục này đã có dự án. Mở dự án đó hoặc chọn thư mục khác.'))
            return
        target = self.i_target.text().strip()
        ri = self.s_ref.currentIndex() - 1
        ri = ri if 0 <= ri < len(infos) else default_ref(infos)
        cam = infos[ri]['camera']
        name = Path(dest).name
        pl = presets.template('stacks', stacks=[i['file'].replace('\\', '/') for i in infos],
                              meta={**({'target': target} if target else {}), **({'camera': cam} if cam else {})},
                              sensor=camera.spcc_sensor(cam) if cam else None,
                              align='wcs', frame=['auto', 'ref', 'mosaic'][max(0, self.s_frame.checkedId())], ref=ri,
                              level_sky=self._no_flats(infos) or None)
        self._galaxy_ha(pl)
        pl[-1]['params']['name'] = name
        try:
            Project.create(dest, name, pl)
        except Exception as e:  # noqa: BLE001
            self.s_status.setText(tr('Không tạo được dự án: {e}').format(e=engine_text(str(e))))
            return False
        return self._made(dest)

    def _made(self, dest):
        """the project is there: on to its run page. The import page starts anew when it is next opened"""
        self.open_project(dest)
        self.rail.select(3)
        self._used = True
        return True

    def _scan(self):
        """reads what i_path names"""
        path = self.i_path.text().strip().strip('"')
        if not path or not Path(path).exists():
            return self._say_trouble(tr('Không thấy ảnh ở đây'), tr('Không thấy file hay thư mục này.'))
        if self.s_infos:                                   # this one image again, on its own
            self.s_infos = []
            self._refresh_stacks()
            self._stacks_ui()
        self._read([Path(path)], opening=self._opening() and Path(path).is_file())

    def _role_box(self, role):
        from ... import camera
        cb = QComboBox()
        for k in camera.ROLES:
            cb.addItem(engine_text(camera.ROLE_VI[k]), k)
        cb.setCurrentIndex(camera.ROLES.index(role))
        cb.currentIndexChanged.connect(lambda *_: self._update_estimate())
        cb.setAccessibleName(tr('Loại khung'))
        self._wheel.protect(cb)
        return cb

    def _scan_done(self, r):
        if (r['kind'] == 'linear') != self._opening():
            return                       # the mode was switched while this ran
        if r['kind'] == 'none' and r.get('stacks'):
            # nothing to stack, but an already-stacked image is here: open that instead
            f = r['stacks'][0]
            self._import_note = tr('Không có ảnh thô nên mở ảnh đã stack. ')
            self.i_path.setText(f['file'])
            self._set_import_mode(0)
            return
        if r['kind'] == 'none':
            return self._say_trouble(tr('Không thấy ảnh trong {name}').format(name=Path(self.i_path.text()).name),
                                     tr('Không có ảnh RAW, FITS, TIF, Dwarf hay Seestar.'))
        near = scan.tidy(r['groups']) if r['kind'] == 'camera' else ()
        if near and len(near) < len(r['groups']):
            r = {**r, 'groups': near}
        self._takes = self._trouble = None
        self._goal_by_hand = False
        self._open_goals(False)
        self.i_flat.setChecked(False)
        self.scan_result = r
        self._mosaic_seen, self._mosaic_busy, self._mosaic_moves = None, False, True
        self.i_mosaic.setChecked(False)
        if self._goal_wish != 5:
            self._join = None                     # chosen for the frames before these
        t = self.i_table
        t.setVisible(r['kind'] in ('camera', 'seestar', 'dwarf', 'images'))
        t.blockSignals(True)
        t.clear()
        t.setRowCount(0)
        kind = r['kind']
        self.i_failed.setVisible(kind == 'dwarf')
        if kind in ('camera', 'seestar', 'images'):
            t.setColumnCount(3)
            t.setHorizontalHeaderLabels([tr('Loại'), tr('Nhóm'), tr('Số tấm')])
            self._fill_groups(r['groups'])
            t.blockSignals(True)
            cams = sorted({gr['camera'] for gr in r['groups'] if gr['camera'] and gr['role'] != 'skip'})
            roles = {}
            for gr in r['groups']:
                roles[gr['role']] = roles.get(gr['role'], 0) + gr['n']
            parts = [f"{n} {k}" for k, n in roles.items() if k != 'skip']
            if kind == 'images':
                msg = tr("Chuỗi ảnh JPG/TIF: {n} tấm.").format(n=sum(roles.values()))
                self.i_status.quiet(msg)
                r['status'] = r['status_pano'] = msg
            else:
                def told(no_flat):
                    return (f"{', '.join(cams) or tr('Máy ảnh')}: {', '.join(parts)}."
                                      + (tr(' Ảnh TIF đã có màu sẵn nên app stack thẳng.') if r.get('tif') else
                                         '' if 'dark' in roles else tr(' Không có dark: app tự xoá điểm nóng.'))
                                      + ('' if 'flat' in roles else no_flat)
                                      + (tr(" Bỏ qua {p0} ảnh đã stack ({p1}"
                                         "{p2}); muốn xử lý ảnh đó thì chọn Ảnh đã stack.").format(p0=len(r['stacks']), p1=', '.join(s['name'] for s in r['stacks'][:2]), p2=', …' if len(r['stacks']) > 2 else '')
                                         if r.get('stacks') else ''))
                r['status'] = told(tr(' Không có flat: tối góc được xử lý ở bước San nền, vết bụi vẫn còn.'))
                self.i_status.quiet(r['status'])
                if kind == 'camera':               # a landscape has no such step
                    r['status_mw'] = told(tr(' Không có flat: app tự bù tối góc khi tách trời và đất, vết bụi vẫn còn.'))
                r['status_pano'] = f"{', '.join(cams) or tr('Máy ảnh')}: {', '.join(parts)}."
            from ... import camera
            pix = camera.pixel_size(cams[0]) if cams else None
            self.i_pix.setValue(pix or (2.9 if kind == 'seestar' else 0))
            r['pixel_known'] = bool(pix)
            self.i_focal.setValue(0)
            self._mw_before = False
            self.i_trails.setChecked(False)
            self.i_timelapse.setChecked(kind == 'images')
            self.i_pano.setChecked(bool(r.get('pano')))
            self._pano_toggled(self.i_pano.isChecked())
            if kind == 'images':
                self.i_timelapse.setChecked(True)
                self._timelapse_toggled(True)
        elif kind == 'dwarf':
            t.setColumnCount(6)
            t.setHorizontalHeaderLabels([tr('Dùng'), tr('Phiên'), tr('Bộ lọc'), tr('Phơi / gain'), 'Frame', 'Dark · flat'])
            cal = tr('Có thư mục hiệu chuẩn CALI_FRAME.') if r['calib'] else tr('Không thấy CALI_FRAME, stack sẽ không có dark và flat.')
            self.i_status.quiet(tr("Dwarf 3: {p0} phiên. {cal}").format(p0=len(r['sessions']), cal=cal))
            for s in r['sessions']:
                row = t.rowCount()
                t.insertRow(row)
                chk = QTableWidgetItem()
                use = s['camera'] == 'tele' and s['ok'] + s['failed'] >= 10
                chk.setCheckState(Qt.CheckState.Checked if use else Qt.CheckState.Unchecked)
                t.setItem(row, 0, chk)
                txt = f"{s['target']} · {s['camera']}" + (f" · {s['temp'][0]}–{s['temp'][1]}°C" if s['temp'] else '')
                t.setItem(row, 1, QTableWidgetItem(txt))
                t.item(row, 1).setToolTip(s['folder'])
                t.setItem(row, 2, QTableWidgetItem(s['filter']))
                t.setItem(row, 3, QTableWidgetItem(f"{s['exp']:g}s · {s['gain']}"))
                t.setItem(row, 4, QTableWidgetItem(f"{s['ok']} + {s['failed']} failed"))
                t.setItem(row, 5, QTableWidgetItem((', '.join(s['darks']) + (f" · {s['flat']}" if s['flat'] else '')) or '—'))
            self.i_pix.setValue(2.0)
        elif kind == 'linear':
            from ... import camera
            f = r['file']
            size = f"{f['width']} × {f['height']}" if f['width'] else ''
            colour = tr('màu') if f['channels'] == 3 else tr('đơn sắc')
            if f['type'] == 'raw':
                exp = f"{f['exp']:g}s" if f['exp'] >= 1 or not f['exp'] else f"1/{round(1 / f['exp'])}s"
                facts = [f['camera'], exp, f"ISO {f['iso']}" if f['iso'] else '', tr('một khung RAW, chưa stack')]
            elif f['type'] == 'tiff':
                facts = [size, f"TIFF {f['bits']}-bit", colour]
            else:
                facts = [size, colour, tr("{p0} khung").format(p0=f['frames']) if f['frames'] > 1 else '', f['camera'], f['program']]
            note, self._import_note = self._import_note, ''
            r['facts'] = ', '.join(x for x in facts if x)
            r['status_mw'] = msg = head = f"{note}{f['name']}: {' · '.join(x for x in facts if x)}."
            if f['type'] == 'raw':
                msg += (tr(' Một tấm nên nhiều nhiễu hơn ảnh stack.'))
            elif f['type'] == 'tiff':
                msg += (tr(' Ảnh 8-bit dễ bị cháy. Nên dùng TIFF 16 hoặc 32-bit chưa kéo sáng.') if f['stretched'] else
                        tr(' Phải là TIFF chưa kéo sáng.'))
            elif f['cfa']:
                msg += tr(' File chưa debayer nên ra ảnh đen trắng. Nên stack lại từ ảnh thô.')
            elif f['type'] == 'fits' and not f['stacked']:
                msg += tr(' File không ghi số khung. Nếu chỉ là một khung thì chọn thư mục ảnh thô.')
            pix = f['pixelsize'] or (camera.pixel_size(f['camera']) if f['camera'] else None)
            if not (pix and f['focal']):
                msg += (tr(' File không ghi tiêu cự hoặc cỡ pixel. Điền ở Chi tiết thì định vị sao nhanh hơn.'))
            r['status'] = msg
            r['advice'] = note + msg[len(head):].strip()
            self.i_status.quiet(msg)
            self.i_pix.setValue(pix or 0)
            self.i_focal.setValue(f['focal'] or 0)
        t.resizeColumnsToContents()
        t.horizontalHeader().setSectionResizeMode(1 if t.columnCount() > 1 else 0, QHeaderView.ResizeMode.Stretch)
        t.blockSignals(False)
        t.setFixedHeight(min(300, t.horizontalHeader().sizeHint().height() + sum(t.rowHeight(i) for i in range(t.rowCount())) + 4))
        self._fold(kind == 'dwarf')               # which nights to take is a choice of the user
        self._show_import_preview(r)
        tgt = r.get('target') or ''
        self.i_target.setText(tgt)
        self._target_changed(tgt)
        src = Path(r['file']['file']) if kind == 'linear' else Path(self.i_path.text())
        if kind != 'linear' and src.is_file():                  # some frames were chosen: their folder has a name, they have numbers
            src = src.parent
        name = re.sub(r'[^\w\-]', '', (tgt or (src.stem if kind == 'linear' else src.name)).replace(' ', '')) or tr('Du_an')
        self._suggest(name)
        self._can_create(True)
        self._stacks_ui()
        if kind == 'linear' and not tgt and 0 < (r['file']['focal'] or 0) <= scan.PANO_FOCAL and r['file']['channels'] == 3:
            self.i_preset.setCurrentIndex(1)      # a wide lens and no object: most likely a landscape
        lights = [g for g in r.get('groups') or [] if g.get('role') == 'light']
        if kind == 'camera' and not tgt and not self._pano_import() and lights and \
                all(0 < (g.get('focal') or 0) <= scan.PANO_FOCAL for g in lights):
            self.i_preset.setCurrentIndex(1)
        wish, self._goal_wish = self._goal_wish, None
        if kind == 'camera' and wish in (0, 1, 2, 4, 5) or kind == 'seestar' and wish == 5:
            self._apply_goal(wish)
        self._look_for_mosaic(r)
        self._stacks_ui()
        self._update_estimate()
        self._show_phase()

    def _import_hint(self):
        return tr('Kéo ảnh vào đây')

    def _show_import_preview(self, r):
        """Centre view of the Import screen; kept so coming back to this step shows it again."""
        self._import_view = None
        if r and r.get('kind') == 'linear':
            f, pv = r['file'], r.get('preview')
            made = pv is not None and f['type'] == 'raw' and from_readings(f['file'])            # it was kept when the file was read
            how = {'raw': tr('dựng từ RAW') if made else tr('ảnh xem trước nhúng của máy'),
                   'tiff': tr('ảnh gốc') if f['stretched'] else None}.get(f['type'])
            self._import_view = (to_qimage(pv), tr("{p0} ({p1}, chưa xử lý)").format(p0=f['name'], p1=how or tr('xem nhanh, kéo sáng tự động')), pv) \
                if pv is not None else (None, tr("{p0}: không có ảnh xem trước").format(p0=f['name']), None)
        first = next((g['files'][0] for g in (r or {}).get('groups', []) if g['role'] == 'light'), None)
        if first and (r.get('kind') == 'images' or r.get('tif')):
            img = load_qimage(first)
            self._import_view = (img, tr('Ảnh đầu tiên: {p0}').format(p0=Path(first).name), None) \
                if img is not None else (None, tr('{p0}: không có ảnh xem trước').format(p0=Path(first).name), None)
        elif first and r.get('kind') != 'dwarf':
            img = r['look'] if 'look' in r else first_look(first)
            own = r['look_own'] if 'look' in r else from_readings(first)
            self._import_view = (img, (tr('Tấm đầu: {p0} (dựng từ RAW)') if own else
                                       tr('Tấm đầu: {p0} (ảnh xem trước của máy)')).format(p0=Path(first).name), None) \
                if img is not None else (None, tr('{p0}: không có ảnh xem trước').format(p0=Path(first).name), None)
        if self._import_view:
            self._show(self._import_view[0], self._import_view[1], rgb=self._import_view[2])
        else:
            self._show(None, self._import_hint())
        self.i_land.single = bool(r) and r.get('kind') == 'linear'
        self.i_land.reset(self._import_view[0] if self._import_view else None)

    def _land_or_grid(self):
        """ticking the land brings the picture to paint on, clearing it brings the frames back"""
        on = self.i_land.wanted()
        if on != self._land_was:
            self._land_was, self._grid_wish = on, not on
            self.grid.b_left.setVisible(on)
            self._sync_mid()

    def _enter_land_import(self):
        """the brush is on the picture only while this page, and a project that can use it, are on screen"""
        on = self.rail.current == 1 and self._mw_import() and not self._many() and bool(self.scan_result)
        if on and not self.i_land.on_screen():
            self.i_land.enter()
        elif not on:
            self.i_land.leave()

    def _land_import_changed(self):
        r = self.scan_result or {}
        self._land_or_grid()
        if self.i_land.ready() and r.get('status'):          # the reminder to paint has done its work
            self.i_status.quiet(r.get('status_mw') or r['status'])
        if self.i_land.wanted():
            return self._enter_land_import()
        if self.rail.current == 1 and self._import_view:
            self._show(self._import_view[0], self._import_view[1], rgb=self._import_view[2])

    def _target_changed(self, text):
        from ... import camera
        hit = camera.lookup(text.strip()) if text.strip() else None
        self._galaxy = False
        if hit:
            self.i_target_hint.setText(f'✓ {hit[2]} · RA {hit[0]:.2f}°, Dec {hit[1]:+.2f}°')
            self._galaxy = bool(re.match(r'^(M(31|33|51|63|64|65|66|74|77|81|82|83|101|104|106|108|109|110)|NGC\s?(891|253|4565|7331|2403))$',
                                         hit[2].replace(' ', ''), re.I))
            self.i_preset.setCurrentIndex(0)
        elif text.strip():
            self.i_target_hint.setText(tr('Không có trong danh mục Messier/NGC/IC. Vẫn chạy được.'))
        else:
            self.i_target_hint.setText(tr('Để trống cũng được.'))
        for r, info in enumerate(getattr(self, 's_infos', [])):
            it = self.s_table.item(r, 3)
            if it:
                it.setText(_solve_state(info, bool(text.strip())))

    def _groups_with_roles(self, whole=False):
        """what the page says will be stacked; whole: with the frames of a long set that are left out"""
        r = self.scan_result or {}
        out = []
        for i, gr in enumerate(r.get('groups', [])):
            cb = self.i_table.cellWidget(i, 0)
            out.append({**gr, 'role': cb.currentData() if cb else gr['role']})
        return out if whole else self._few_rows(out)

    def _chosen(self):
        r = self.scan_result or {}
        if r.get('kind') == 'dwarf':
            rows = [i for i in range(self.i_table.rowCount())
                    if self.i_table.item(i, 0) and self.i_table.item(i, 0).checkState() == Qt.CheckState.Checked]
            return [r['sessions'][i] for i in rows]
        return self._groups_with_roles()

    def _update_estimate(self):
        r = self.scan_result or {}
        kind, self._cost, self._row = r.get('kind'), None, None
        if kind == 'dwarf':
            ch = self._chosen()
            if not ch:
                self.i_est.setText(tr('Chọn ít nhất một phiên.'))
                return self._tell_ready()
            e = scan.estimate(ch)
            warn = tr(' Phiên khác bộ lọc được stack riêng rồi ghép.') if len({s['filter'] for s in ch}) > 1 else ''
        elif kind in ('camera', 'seestar', 'images'):
            gs = self._groups_with_roles()
            lights = [f for gr in gs if gr['role'] == 'light' for f in gr['files']]
            if self._timelapse_import():
                # include skipped short dawn/dusk frames in the same folder so Holy Grail sequences stay intact
                l_folders = {gr['folder'] for gr in gs if gr['role'] == 'light'}
                tl_all = [f for gr in gs if gr['role'] == 'light' or (gr['role'] == 'skip' and gr['folder'] in l_folders)
                          for f in gr['files']]
                if tl_all:
                    self._find_runs(tl_all, mode='timelapse')
                    e = scan.estimate_timelapse(self._run_files(tl_all))
                    self._row = self._in_time(tl_all)
                else:
                    e = None
            elif self._trails_import() and lights:
                self._find_runs(lights)
                e = scan.estimate_trails(self._run_files(lights))
                self._row = self._in_time(lights)
            else:
                e = scan.estimate_pano(lights) if self._pano_import() and lights else scan.estimate_camera(gs)
            if not e:
                self.i_est.setText(tr('Cần ít nhất một nhóm Light.'))
                return self._tell_ready()
            warn = ''
        else:
            self.i_est.setText('')
            return
        self.i_est.setText(tr('{p0} ảnh light · {p1:.1f} GB · cần trống ~{p2} GB · chạy {p3}.{warn}').format(p0=e['frames'], p1=e['input_gb'], p2=max(1, round(e['peak_gb'])), p3=_dur(e['minutes'] * 60), warn=warn))
        n, self._cost = e['frames'], (e['minutes'], e['peak_gb'])
        self.i_tl_help.setText(tr('{n} ảnh, video {s} giây.').format(n=n, s=f'{n / FPS:.1f}'.replace('.', tr(',')))
                               + (tr(' Hơi ngắn, nên chụp thêm.') if n < 5 * FPS else ''))
        self.i_trails_help.setText(tr('{n} ảnh thì vệt còn ngắn.').format(n=n) if n < 30 else
                                   tr('Nối {n} ảnh theo giờ chụp.').format(n=n))
        self._tell_ready()

    def _create_project(self):
        if self._many():
            return self._create_stacks_project()
        r = self.scan_result
        dest = self.i_dest.text().strip()
        if not r or not dest:
            return
        if Path(dest, 'project.json').exists():
            self.i_status.setText(tr('Thư mục này đã có dự án. Mở dự án đó hoặc chọn thư mục khác.'))
            return
        mw = self._mw_import()
        target = self.i_target.text().strip()
        if mw and not self.i_land.ready():
            self.i_status.setText(tr('Chưa tô xong vùng đất. Tô lên ảnh hoặc bỏ tích "Giữ tiền cảnh".'))
            return
        pix = self.i_pix.value() or None
        name = Path(dest).name
        if mw and r['kind'] == 'linear':
            f = r['file']
            if f['channels'] != 3 and f['type'] != 'raw':
                self.i_status.setText(tr('Ảnh đơn sắc không làm được "{MW_NAME}". Chọn loại khác.').format(MW_NAME=MW_NAME))
                return
            meta = {k: v for k, v in (('pixelsize', pix), ('focal', self.i_focal.value() or None), ('camera', f['camera'])) if v}
            pl = presets.template('milkyway', linear=f['file'].replace('\\', '/'), meta=meta)
        elif r['kind'] == 'linear':
            from ... import camera
            f = r['file']
            meta = {k: v for k, v in (('target', target), ('pixelsize', pix), ('focal', self.i_focal.value() or None),
                                      ('camera', f['camera'])) if v}
            pl = presets.template('linear', linear=f['file'].replace('\\', '/'), meta=meta,
                                  sensor=camera.spcc_sensor(f['camera']) if f['camera'] else None)
            if scan.needs_flatten(f) and not self.i_flat.isChecked():
                presets.set_flatten(pl, True)   # same rule as the Stack path: a camera picture without flats
        elif r['kind'] == 'dwarf':
            ch = self._chosen()
            if not ch:
                self.i_status.setText(tr('Chọn ít nhất một phiên.'))
                return
            pl = presets.template('dwarf', sessions=[s['folder'].replace('\\', '/') for s in ch],
                                  calib_dir=(r['calib'] or '').replace('\\', '/'))
            pl[0]['params']['include_failed'] = self.i_failed.isChecked()
            pl[0]['params']['ref_filter'] = 'Astro' if any('astro' in s['filter'].lower() for s in ch) else ch[0]['filter']
            if not r['calib']:
                pl[0]['params'].pop('calib_dir')
        else:
            by = {}
            for gr in self._groups_with_roles():
                by.setdefault(gr['role'], []).extend(f.replace('\\', '/') for f in gr['files'])
            if not by.get('light'):
                self.i_status.setText(tr('Cần ít nhất một nhóm Light.'))
                return
            if self._pano_import():
                if not self.i_focal.isHidden() and not self.i_focal.value():
                    self.i_status.setText(tr('Ảnh không ghi tiêu cự. Điền vào ô Tiêu cự.'))
                    return
                pl = presets.template('pano', lights=by['light'], pixelsize=None if r.get('pixel_known') else pix,
                                      focal=self.i_focal.value() if not self.i_focal.isHidden() else None)
            elif self._timelapse_import():
                l_folders = {gr['folder'] for gr in self._groups_with_roles() if gr['role'] == 'light'}
                tl_all = [f.replace('\\', '/') for gr in self._groups_with_roles()
                          if gr['role'] == 'light' or (gr['role'] == 'skip' and gr['folder'] in l_folders)
                          for f in gr['files']]
                picked = self._run_files(tl_all)
                if len(picked) < 5:
                    self.i_status.setText(tr('Timelapse cần ít nhất 5 ảnh liên tục.'))
                    return
                pl = presets.template('timelapse', lights=picked, darks=by.get('dark'), flats=by.get('flat'))
            elif self._trails_import():
                by['light'] = self._run_files(by['light'])
                if len(by['light']) < 5:
                    self.i_status.setText(tr('Vệt sao cần ít nhất 5 ảnh liên tục.'))
                    return
                pl = presets.template('trails', lights=by['light'], darks=by.get('dark'), flats=by.get('flat'),
                                      clean=self.i_clean.isChecked())
            else:
                out = [f.replace('\\', '/') for f in self._few_flagged()]
                pl = presets.template('camera', lights=by['light'] + out, darks=by.get('dark'), flats=by.get('flat'),
                                      bias=by.get('bias'), darkflats=by.get('darkflat'), target=None if mw else target,
                                      pixelsize=pix, preset='milkyway' if mw else presets.DEFAULT,
                                      flatten=False if r['kind'] == 'seestar' else None, mosaic=self._mosaic_import(),
                                      skip=out if self.i_bad.isHidden() else self.i_bad.ticked())
            if r['kind'] == 'seestar':
                pl[0]['params'].update({'camera': 'Seestar', 'focal': 250 if pix and pix < 2.5 else 150})
        self._galaxy_ha(pl)
        pl[-1]['params']['name'] = name
        if mw:
            presets.keep_land(pl, self.i_land.name())
        try:
            Project.create(dest, name, pl)
            if mw:
                self.i_land.save(Path(dest))
        except Exception as e:  # noqa: BLE001
            self.i_status.setText(tr('Không tạo được dự án: {e}').format(e=engine_text(str(e))))
            return False
        return self._made(dest)
