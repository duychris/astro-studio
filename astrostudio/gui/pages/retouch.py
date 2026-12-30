"""Finish page, the two tools that are not sliders: saved recipes and dust removal."""
import json
import math
import os

from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtWidgets import QHBoxLayout, QInputDialog, QMenu, QPushButton, QSlider, QWidget

from ... import cleanlook, curves, mwlayers, timelapse, tools
from ..common import label
from ..i18n import tr
from ..theme import C
from ..widgets import ElidedLabel, HueBands


def _recipes_file():
    return tools.CONFIG_DIR / 'recipes.json'


def load_recipes():
    """-> (by_stage dict, None) on success or missing file, else (None, error message). Never touches a corrupt file."""
    path = _recipes_file()
    if not path.exists():
        return {}, None
    try:
        raw = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(raw, dict) or not isinstance(raw.get('recipes'), dict):
            raise ValueError('invalid recipe file structure')
        out = {}
        for stage, items in raw['recipes'].items():
            if not isinstance(stage, str) or not isinstance(items, dict):
                raise ValueError('invalid recipe stage table')
            out[stage] = {k: v for k, v in items.items() if isinstance(k, str) and isinstance(v, dict)}
        return out, None
    except (OSError, ValueError, TypeError) as e:
        return None, str(e)


def save_recipes_file(by_stage):
    """Atomic write of recipes.json next to tools.json."""
    path = _recipes_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f'{path.name}.{os.getpid()}.tmp')
    try:
        tmp.write_text(json.dumps({'version': 1, 'recipes': by_stage}, indent=2, ensure_ascii=False), encoding='utf-8')
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


class RetouchMixin:
    # ---------- dust removal: [[x, y, r], ...] as fractions of the uncropped picture, kept as a parameter of 'export'
    def _saved_dust(self):
        try:
            d = self.proj.data['pipeline'][self.proj.index_of('export')].get('params', {}).get('dust')
        except (AttributeError, KeyError):
            return []
        if not isinstance(d, list):
            return []
        return [[float(s[0]), float(s[1]), float(s[2])] for s in d if isinstance(s, (list, tuple)) and len(s) >= 3]

    def _dust_tools(self):
        box = QWidget()
        h = QHBoxLayout(box)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(6)
        self.d_count = ElidedLabel('', 'caption')
        h.addWidget(self.d_count, 1)
        h.addWidget(label(tr('Cỡ:'), 'caption'))
        self.d_radius = QSlider(Qt.Orientation.Horizontal)
        self.d_radius.setRange(5, 150)
        self.d_radius.setValue(25)
        self.d_radius.setFixedWidth(80)
        self.d_radius.setAccessibleName(tr('Cỡ vòng xoá bụi'))
        self.d_radius.setToolTip(tr('Cỡ vòng xoá bụi'))
        self.d_radius.valueChanged.connect(self._dust_slider_changed)
        h.addWidget(self.d_radius)
        self.d_radius_lbl = label('', 'caption')
        self.d_radius_lbl.setMinimumWidth(36)
        h.addWidget(self.d_radius_lbl)
        self.b_dust_clear = QPushButton(tr('Xoá hết'))
        self.b_dust_clear.setToolTip(tr('Bỏ mọi vòng xoá bụi đang đặt'))
        self.b_dust_clear.clicked.connect(self.viewer.clear_dust)
        h.addWidget(self.b_dust_clear)
        b = QPushButton(tr('Huỷ'))
        b.setToolTip('Esc')
        b.clicked.connect(lambda: self.end_dust(False))
        h.addWidget(b)
        self.b_dust_ok = QPushButton(tr('Áp dụng'))
        self.b_dust_ok.setToolTip('Enter')
        self.b_dust_ok.setStyleSheet(f"background:{C['accent.fill']}")
        self.b_dust_ok.clicked.connect(lambda: self.end_dust(True))
        h.addWidget(self.b_dust_ok)
        self.viewer.dust_changed.connect(self._dust_changed)
        self.viewer.dust_radius_changed.connect(self._dust_wheel_changed)
        self.viewer.dust_done.connect(self.end_dust)
        return box

    def start_dust(self):
        if (self.rail.current != 5 or getattr(self, '_last_final', None) is None
                or self.viewer.dust is not None or self.viewer.crop is not None or self._area or not self._mine()):
            return
        self.end_pick()
        self.viewer.begin_dust(self.dust_spots, self.d_radius.value() / 1000.0)
        self._show_final(keep_view=not self.crop_cut)
        self._dust_sync_ui()
        self._dust_mode(True)

    def end_dust(self, keep):
        if getattr(self, 'viewer', None) is None or self.viewer.dust is None:
            return
        spots = [[round(min(max(float(x), 0.0), 1.0), 5), round(min(max(float(y), 0.0), 1.0), 5),
                  round(min(max(float(r), self.viewer.DUST_MIN), self.viewer.DUST_MAX), 5)]
                 for x, y, r in self.viewer.dust]
        self.viewer.end_dust()
        self._dust_mode(False)
        if keep and self._mine() and spots != self.dust_spots:
            self._settle.stop()
            self._before_edit('dust')
            self._settle.stop()
            self.dust_spots = spots
        if getattr(self, '_last_final', None) is not None and self.rail.current == 5:
            self._show_final(keep_view=not self.crop_cut)

    def _dust_mode(self, on):
        for w in self._view_tools:
            w.setVisible(not on)
        self.b_crop.setVisible(not on and self.rail.current == 5)
        self.b_dust.setVisible(not on and self.rail.current == 5)
        self.dust_bar.setVisible(on)
        self._show_next()

    def _dust_changed(self):
        self._dust_sync_ui()
        if getattr(self, '_last_final', None) is not None and self.rail.current == 5:
            self._show_final(keep_view=True)

    def _dust_slider_changed(self, val):
        self.viewer.set_dust_radius(val / 1000.0)
        self._dust_sync_ui()

    def _dust_wheel_changed(self, r):
        self.d_radius.blockSignals(True)
        self.d_radius.setValue(int(round(r * 1000)))
        self.d_radius.blockSignals(False)
        self._dust_sync_ui()

    def _dust_sync_ui(self):
        n = len(self.viewer.dust or ())
        self.d_count.setText(tr('{n} vết bụi · bấm lại vòng để bỏ').format(n=n) if n
                             else tr('Bấm lên vết bụi để xoá · lăn chuột để đổi cỡ'))
        self.b_dust_clear.setEnabled(n > 0)
        u = self.viewer.unit
        if getattr(self, '_last_final', None) is not None and u:
            px = max(1, round(self.viewer.dust_r * min(self._last_final.shape[:2]) / u))
            self.d_radius_lbl.setText(f'{px} px')
        else:
            self.d_radius_lbl.setText(f'{self.viewer.dust_r * 100:.1f}%')

    # ---------- recipes: slider presets stored in recipes.json beside tools.json, filtered by finish stage
    def _recipe_bounds(self, stage):
        from .finish import LAND, SLIDERS          # finish.py builds its page on this class
        if stage in LAND:
            return {row[0]: (float(row[2]), float(row[3])) for _, rows in LAND[stage][0] for row in rows}
        return {s[0]: (float(s[2]), float(s[3])) for s in SLIDERS if s[0] not in ('hsl_h', 'hsl_s', 'hsl_l')}

    def _capture_recipe(self):
        """Only slider values of the current finish stage; never crop, dust, filenames or per-image metadata."""
        stage = self._finish_stage()
        bounds = self._recipe_bounds(stage)
        out = {}
        for k, (lo, hi) in bounds.items():
            v = self.ui_vals.get(k)
            if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v):
                out[k] = round(min(max(float(v), lo), hi), 4)
        out.update({k: c for k in curves.KEYS if (c := curves.clean(self.ui_vals.get(k)))})
        if stage == 'finish':
            out['flatten'] = bool(self.ui_vals.get('flatten', True))
            valid_bands = {b[0] for b in HueBands.BANDS}
            hsl = {}
            for band, vals in (self.ui_vals.get('hsl') or {}).items():
                if band in valid_bands and isinstance(vals, (list, tuple)) and len(vals) == 3:
                    clean = [round(min(max(float(x), -1.0), 1.0), 4) for x in vals]
                    if any(clean):
                        hsl[band] = clean
            if hsl:
                out['hsl'] = hsl
        return out

    def _build_recipes_menu(self):
        menu = QMenu(self)
        data, err = load_recipes()
        if err is not None:
            self.say(tr('Tệp công thức bị hỏng, đã giữ nguyên tệp cũ ({p0}).').format(p0=err), error=True)
        stage = self._finish_stage() if self.proj else 'finish'
        names = list((data.get(stage) or {}).keys()) if data is not None else []
        menu.addAction(tr('Lưu công thức hiện tại…'), self._save_recipe_dialog)
        menu.addSeparator()
        if names:
            for name in names:
                menu.addAction(name.replace('&', '&&'), lambda _=False, n=name: self.apply_recipe(n))
        else:
            empty = menu.addAction(tr('Chưa có công thức nào'))
            empty.setEnabled(False)
        menu.addSeparator()
        del_menu = menu.addMenu(tr('Xoá công thức'))
        del_menu.setEnabled(bool(names))
        for name in names:
            del_menu.addAction(name.replace('&', '&&'), lambda _=False, n=name: self.delete_recipe(n))
        return menu

    def _show_recipes_menu(self):
        if not self._mine():
            return
        menu = self._build_recipes_menu()
        menu.exec(self.b_recipes.mapToGlobal(QPoint(0, self.b_recipes.height())))

    def _save_recipe_dialog(self):
        if not self._mine():
            return
        name, ok = QInputDialog.getText(self, tr('Lưu công thức'), tr('Tên công thức:'))
        if ok and name.strip():
            self.save_recipe(name.strip())

    def save_recipe(self, name):
        name = (name or '').strip()
        if not name or not self._mine():
            return False
        data, err = load_recipes()
        if err is not None:
            self.say(tr('Tệp công thức bị hỏng, đã giữ nguyên tệp cũ ({p0}).').format(p0=err), error=True)
            return False
        stage = self._finish_stage()
        data.setdefault(stage, {})[name] = self._capture_recipe()
        try:
            save_recipes_file(data)
        except OSError as e:
            self.say(tr('Không lưu được công thức: {p0}').format(p0=e), error=True)
            return False
        self.say(tr('Đã lưu công thức "{name}".').format(name=name))
        return True

    def apply_recipe(self, name, values=None):
        from .finish import LAND
        if not self._mine():
            return False
        stage = self._finish_stage()
        if values is None:
            data, err = load_recipes()
            if err is not None:
                self.say(tr('Tệp công thức bị hỏng, đã giữ nguyên tệp cũ ({p0}).').format(p0=err), error=True)
                return False
            values = (data.get(stage) or {}).get(name)
            if not isinstance(values, dict):
                self.say(tr('Không tìm thấy công thức "{name}".').format(name=name), error=True)
                return False
        bounds = self._recipe_bounds(stage)
        self._settle.stop()
        self._before_edit('recipe')
        self._settle.stop()
        if stage in LAND:
            new_vals = {**LAND[stage][1], **{k: self.ui_vals[k] for k in ('style', 'trail_mode', 'track_core', 'drop_fog', 'drop_lamps', 'land', *mwlayers.CHOICES) if k in self.ui_vals}}
            for k, v in values.items():
                if k in bounds and isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v):
                    lo, hi = bounds[k]
                    new_vals[k] = min(max(float(v), lo), hi)
            if stage == 'timelapse_finish' and self.ui_vals.get('keyframes'):
                self._tl_stop_play()             # keyframes stay: the recipe sets the frame under the cursor, as its sliders would
                kfs = self.ui_vals['keyframes']
                for k in timelapse.GRADE_KEYS:
                    kfs = timelapse.edit_keyframe({**self.ui_vals, 'keyframes': kfs}, self._tl_frame(), k, new_vals[k],
                                                  self.tl_slider.maximum() + 1)
                new_vals['keyframes'] = kfs
            if self.ui_vals.get('cut'):
                new_vals['cut'] = self.ui_vals['cut']            # which photos the film shows is no matter of looks
            self._set_land_ui({**new_vals, **{k: values.get(k) for k in curves.KEYS}})
        else:
            base = self._default_ui(self._preset)
            base['_rest'] = dict(self.ui_vals.get('_rest') or {})
            base['ha_local'], base['plates'] = self.ui_vals.get('ha_local', False), self.ui_vals.get('plates', False)
            base['look'], base['areas'] = self.ui_vals.get('look', ''), self._areas()
            base['hsl'], base['curve'] = {}, curves.clean(values.get('curve'))
            valid_bands = {b[0] for b in HueBands.BANDS}
            if base['look'] == 'clean':         # sliders this look has no row for: nobody could see or undo them
                values = {k: v for k, v in values.items() if k not in cleanlook.UNUSED}
            for k, v in values.items():
                if k in bounds and isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v):
                    lo, hi = bounds[k]
                    base[k] = min(max(float(v), lo), hi)
                elif k == 'flatten' and isinstance(v, bool):
                    base['flatten'] = v
                elif k == 'hsl' and isinstance(v, dict):
                    for band, vals in v.items():
                        if band in valid_bands and isinstance(vals, (list, tuple)) and len(vals) == 3:
                            if all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in vals):
                                clean = [min(max(float(x), -1.0), 1.0) for x in vals]
                                if any(clean):
                                    base['hsl'][band] = clean
            self._set_ui(base)
        self._finish_busy()
        self._debounce.start()
        return True

    def delete_recipe(self, name):
        data, err = load_recipes()
        if err is not None:
            self.say(tr('Tệp công thức bị hỏng, đã giữ nguyên tệp cũ ({p0}).').format(p0=err), error=True)
            return False
        stage = self._finish_stage() if self.proj else 'finish'
        bucket = data.get(stage)
        if not isinstance(bucket, dict) or name not in bucket:
            return False
        bucket.pop(name)
        if not bucket:
            data.pop(stage, None)
        try:
            save_recipes_file(data)
        except OSError as e:
            self.say(tr('Không lưu được công thức: {p0}').format(p0=e), error=True)
            return False
        self.say(tr('Đã xoá công thức "{name}".').format(name=name))
        return True
