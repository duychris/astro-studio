"""Finish page: deep-sky layer sliders, Milky Way / pano / star-trail sliders, undo/redo and live preview."""
import copy
import math
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from PyQt6.QtCore import QRectF, Qt, QTimer
from PyQt6.QtGui import QFont, QFontMetrics
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QFrame, QHBoxLayout, QPushButton,
                             QScrollArea, QSizePolicy, QStackedWidget, QVBoxLayout, QWidget)

from ... import areas, autotune, cleanlook, curves, milkyway, mwlayers, nightscape, presets, skyband, skytrack, timelapse, trails
from ...post import crop_box, crop_frac, remove_dust
from ...project import Project
from .. import i18n, theme
from ..common import FoldHead, PreviewThread, _file_stamps, _plain_error, label, load_qimage, page, seg, settings, steady, with_banner
from ..i18n import engine_text, tr
from ..theme import C
from .areas import AREA_LAYER, AreaMixin
from .retouch import RetouchMixin
from ..curve import CurveBox
from ..widgets import DeflickerPlot, HueBands, SliderRow, SwitchRow, to_qimage

# ------------------------------------------------------------------ finish slider model
# One rule for all of them: right is brighter or more, and 0 in the middle leaves the picture as it is. Values with no
# slider (how the object mask is drawn and the like) stay in the preset or the project, see ui_from_params().
#
# (key, label, lo, hi, decimals shown, advanced, hint, (a, b), English name)
# lo, hi: range of the value the engine reads; the number shown is a * value + b
EV, PCT, FLIP, COOL = (1, 0), (100, 0), (-100, 0), (-50, 0)
SPAN = tr('Kéo trái: bỏ dần từ bụi mờ, còn lại vật thể sáng · Kéo phải: nhận thêm phần mờ')
SLIDERS = [
    # Ánh sáng
    ('exposure', tr('Phơi sáng'), -2.0, 2.0, 2, False, tr('+1 là sáng gấp đôi'), EV, 'Exposure'),
    ('contrast', tr('Tương phản'), -1.0, 1.0, 0, False, tr('Lấy nền trời làm mốc'), PCT, 'Contrast'),
    ('highlights', tr('Vùng sáng'), -1.0, 1.0, 0, False, tr('Kéo trái để lấy lại chi tiết ở lõi quá sáng'), PCT, 'Highlights'),
    ('shadows', tr('Vùng tối'), -1.0, 1.0, 0, False, tr('Kéo phải để thấy phần mờ'), PCT, 'Shadows'),
    ('dehaze', tr('Khử mù'), 0.0, 1.0, 0, False, tr('Bỏ lớp sáng phủ đều lên ảnh, màu đậm lại'), PCT, 'Dehaze'),
    ('obj_lift', tr('Làm nổi đối tượng'), 0.0, 1.0, 0, False, tr('Nền trời giữ nguyên'), PCT, ''),
    ('whites', tr('Vùng trắng'), -1.0, 1.0, 0, True, tr('Chỗ sáng nhất của ảnh'), PCT, 'Whites'),
    ('blacks', tr('Vùng đen'), -1.0, 1.0, 0, True, tr('Chỗ tối nhất của ảnh'), FLIP, 'Blacks'),
    ('neb_k', tr('Kéo sáng vùng mờ'), 0.05, 0.6, 0, True, tr('Càng cao càng thấy phần mờ, nhiễu cũng rõ hơn'), PCT, 'Stretch'),
    # Màu
    ('temp', tr('Nhiệt độ màu'), -1.0, 1.0, 0, False, tr('Trái: lạnh · Phải: ấm'), PCT, 'Temperature'),
    ('tint_gm', tr('Cân lục – hồng'), -1.0, 1.0, 0, False, tr('Trái: lục · Phải: hồng'), PCT, 'Tint'),
    ('vibrance', tr('Độ tươi màu'), -1.0, 1.0, 0, False, tr('Tăng màu nhạt trước, màu đậm ít đổi'), PCT, 'Vibrance'),
    ('saturation', tr('Độ bão hoà'), -1.0, 1.0, 0, False, tr('Trái hết: đen trắng'), PCT, 'Saturation'),
    # Màu từng dải (dải đang chọn)
    ('hsl_h', tr('Sắc màu'), -1.0, 1.0, 0, False, tr('Ngả sang màu bên cạnh'), PCT, 'Hue'),
    ('hsl_s', tr('Độ bão hoà'), -1.0, 1.0, 0, False, '', PCT, 'Saturation'),
    ('hsl_l', tr('Độ sáng'), -1.0, 1.0, 0, False, '', PCT, 'Luminance'),
    # Chi tiết
    ('lc', tr('Độ nổi chi tiết'), 0.0, 2.0, 0, True, tr('Rõ dải bụi, nhánh xoắn'), PCT, 'Clarity'),
    ('hdr', tr('Giảm chói lõi'), 0.0, 1.0, 0, True, tr('Để thấy chi tiết trong lõi'), PCT, 'HDR'),
    ('soft', tr('Độ mềm chi tiết'), 0.0, 1.0, 0, False, tr('Làm mịn vật và nền, sao giữ nguyên'), PCT, 'Surface Blur'),
    ('soft_edge', tr('Giữ nét mép'), 0.0, 1.0, 0, False, tr('Thấp: mềm cả vân khí · Cao: chỉ mịn chỗ mờ'), PCT, 'Edge'),
    # Ha và RGB (components.py)
    ('ha_gain', tr('Độ sáng Ha'), -1.0, 1.0, 0, False, tr('Trái hết: tắt · Phải hết: sáng gấp 3'), PCT, ''),
    ('ha_hue', tr('Sắc đỏ Ha'), -1.0, 1.0, 0, False, tr('Trái: đỏ cam · Phải: đỏ hồng'), PCT, ''),
    ('rgb_gain', tr('Độ sáng RGB'), -1.0, 1.0, 0, False, tr('Trái hết: tắt · Phải hết: sáng gấp đôi'), PCT, ''),
    ('rgb_sat', tr('Độ bão hoà RGB'), -1.0, 1.0, 0, False, tr('Bụi, tinh vân phản xạ, thân thiên hà'), PCT, ''),
    ('ha_span', tr('Độ mạnh của mask'), -1.0, 1.0, 0, False, SPAN, PCT, 'Mask strength'),
    ('ha_cut', tr('Ngưỡng tách Ha'), 0.8, 1.4, 0, True, tr('Kéo phải nếu bụi hoặc lõi thiên hà bị tính nhầm là Ha'), (100, -100), ''),
    # Nền trời
    ('bg_dark', tr('Độ sáng nền'), -1.0, 1.0, 0, False, '', FLIP, ''),
    ('cool', tr('Màu nền'), -2.0, 2.0, 0, False, tr('Trái: lạnh · 0: xám · Phải: ấm'), COOL, ''),
    ('bg_smooth', tr('Khử nhiễu nền'), 0.0, 1.0, 0, False, tr('Vật giữ nguyên'), PCT, ''),
    ('bg_keep', tr('Độ bão hoà nền'), 0.0, 1.0, 0, True, tr('0: nền xám. Giảm khi nền loang màu'), PCT, ''),
    ('obj_faint', tr('Nhận bụi mờ'), 0.0, 1.0, 0, False, tr('Càng cao thì bụi mờ càng được giữ, không bị tối theo nền'), PCT, ''),
    ('obj_edge', tr('Độ mềm mép mask'), -1.0, 1.0, 0, True, tr('Trái: mép gọn · Phải: mép tan rộng'), PCT, 'Mask feather'),
    # Sao
    ('star_reduce', tr('Thu nhỏ sao'), 0.0, 1.0, 0, False, '', PCT, 'Star reduction'),
    ('small_keep', tr('Sao nhỏ'), 0.0, 1.0, 0, False, tr('0: bỏ hết · 100: giữ nguyên'), PCT, ''),
    ('star_scale', tr('Độ sáng sao'), 0.5, 1.2, 0, False, tr('100: giữ nguyên'), PCT, ''),
    ('star_color', tr('Độ bão hoà sao'), 0.0, 2.0, 0, True, tr('0: sao trắng · 100: đúng màu'), PCT, ''),
    ('star_fringe', tr('Khử viền tím'), 0.0, 1.0, 0, False, tr('Bỏ quầng tím của ống kính quanh sao sáng'), PCT, 'Defringe'),
    ('star_k', tr('Kéo sáng sao mờ'), 0.0, 0.3, 0, True, tr('Càng cao càng thấy nhiều sao mờ'), PCT, ''),
]
# the layer buttons, and the sliders shown under each: picking a layer is picking what to adjust
LAYERS = [(tr('Ảnh'), 'final', [tr('Ánh sáng'), tr('Màu'), tr('Màu từng dải'), tr('Chi tiết')]),
          ('Ha', 'ha', ['Ha', tr('Tách Ha')]),
          ('RGB', 'rgb', ['RGB', tr('Tách Ha')]),
          (tr('Nền'), 'sky', [tr('Nền trời')]),
          (tr('Sao'), 'stars', [tr('Sao')]),
          (tr('Vật'), 'area', [])]                    # sliders of its own: areas.py beside this file
GROUPS = {tr('Ánh sáng'): ['exposure', 'contrast', 'highlights', 'shadows', 'dehaze', 'obj_lift', 'whites', 'blacks', 'neb_k'],
          tr('Màu'): ['temp', 'tint_gm', 'vibrance', 'saturation'],
          tr('Màu từng dải'): ['hsl_h', 'hsl_s', 'hsl_l'],
          tr('Chi tiết'): ['soft', 'soft_edge', 'lc', 'hdr'],
          'Ha': ['ha_gain', 'ha_hue'],
          'RGB': ['rgb_gain', 'rgb_sat'],
          tr('Tách Ha'): ['ha_span', 'ha_cut'],
          tr('Nền trời'): ['bg_dark', 'cool', 'bg_smooth', 'bg_keep', 'obj_faint', 'obj_edge'],
          tr('Sao'): ['star_reduce', 'small_keep', 'star_scale', 'star_fringe', 'star_color', 'star_k']}
# night landscape ('pano_finish'): keys and defaults of nightscape.py; the same columns without 'advanced'
PANO_SLIDERS = [
    (tr('Bầu trời'), [('sky_ev', tr('Độ sáng bầu trời'), -2.0, 2.0, 2, tr('+1 là sáng gấp đôi'), EV, 'Exposure'),
                  ('mw', tr('Làm nổi Dải Ngân Hà'), 0.0, 1.5, 0, tr('Tách rõ dải sáng và các đám bụi tối'), PCT, ''),
                  ('haze', tr('Giảm ô nhiễm ánh sáng'), 0.0, 1.0, 0, tr('Bớt quầng sáng đô thị, nhất là sát chân trời'), PCT, ''),
                  ('small_stars', tr('Sao nhỏ'), 0.0, 1.0, 0, tr('0: bỏ hết · 100: giữ nguyên'), (-100, 100), ''),
                  ('cool', tr('Màu bầu trời'), -2.0, 2.0, 0, tr('Trái: lạnh · 0: xám · Phải: ấm'), COOL, '')]),
    (tr('Mặt đất'), [('ground_ev', tr('Độ sáng mặt đất'), -2.0, 2.0, 2, tr('+1 là sáng gấp đôi, nhiễu cũng rõ hơn'), EV, 'Exposure')]),
    (tr('Cả ảnh'), [('contrast', tr('Tương phản'), -1.0, 1.0, 0, '', PCT, 'Contrast'),
                ('highlights', tr('Vùng sáng'), -1.0, 1.0, 0, tr('Kéo trái để lấy lại chỗ quá sáng'), PCT, 'Highlights'),
                ('shadows', tr('Vùng tối'), -1.0, 1.0, 0, tr('Kéo phải để thấy chi tiết chỗ tối'), PCT, 'Shadows'),
                ('dehaze', tr('Khử mù'), 0.0, 1.0, 0, tr('Bỏ lớp sáng phủ đều lên ảnh, màu đậm lại'), PCT, 'Dehaze'),
                ('whites', tr('Vùng trắng'), -1.0, 1.0, 0, tr('Chỗ sáng nhất của ảnh'), PCT, 'Whites'),
                ('blacks', tr('Vùng đen'), -1.0, 1.0, 0, tr('Chỗ tối nhất của ảnh'), FLIP, 'Blacks'),
                ('temp', tr('Nhiệt độ màu'), -1.0, 1.0, 0, tr('Trái: lạnh · Phải: ấm'), PCT, 'Temperature'),
                ('tint_gm', tr('Cân lục – hồng'), -1.0, 1.0, 0, tr('Trái: lục · Phải: hồng'), PCT, 'Tint'),
                ('saturation', tr('Độ bão hoà'), -1.0, 1.0, 0, '', PCT, 'Saturation')])]
# one picture of the Milky Way with land in it ('mw_finish'): keys and defaults of milkyway.py
MW_SLIDERS = [
    (tr('Bầu trời'), [('sky_ev', tr('Độ sáng bầu trời'), -2.0, 2.0, 2, tr('+1 là sáng gấp đôi'), EV, 'Exposure'),
                  ('mw', tr('Làm nổi Dải Ngân Hà'), 0.0, 2.0, 0, tr('100: như kiểu ảnh'), PCT, ''),
                  ('tint', tr('Độ đậm màu trời'), 0.0, 1.0, 0, tr('0: trời xám · 100: đủ màu của kiểu ảnh'), PCT, ''),
                  ('small_stars', tr('Sao nhỏ'), 0.0, 1.0, 0, tr('0: bỏ hết · 100: như kiểu ảnh'), PCT, ''),
                  ('stars', tr('Độ sáng sao'), 0.0, 2.0, 0, tr('100: như kiểu ảnh'), PCT, '')]),
    *PANO_SLIDERS[1:]]
MW_STYLES = [('natural', tr('Màu thật'), tr('Màu máy ghi được, kéo sáng mềm.')),
             ('slate', tr('Xám đá'), tr('Trời tối xám xanh, dải màu kem, đất tối.')),
             ('blue', tr('Xanh lam'), tr('Trời xanh sáng, dải hồng tím, đất xám.')),
             ('warm', tr('Ấm'), tr('Đỉnh trời tối, chân trời vàng cam, đất nâu.'))]
# the same picture edited region by region ('mw_layers'): keys and defaults of mwlayers.py. 0 (stars: 100) = the clean file
# Siril's Color Saturation, one for each region: which colours, how much, and how far above the background
HUE_BANDS = [('', tr('Tất cả màu'), ''), ('red', tr('Hồng – cam'), '#E5534B'), ('orange', tr('Cam – vàng'), '#E0A23C'),
             ('green', tr('Vàng – lục'), '#7FBF5A'), ('cyan', tr('Lam ngọc'), '#45C1C1'), ('blue', tr('Lam – tím'), '#5A8CF0'),
             ('purple', tr('Tím – hồng'), '#C065D8')]


def hue_rows(key, hint):
    return [(f'{key}_{k}' if k else key, tr('Độ bão hoà') + (f': {name}' if k else ''), -1.0, 1.0, 0,
             tr('Chỉ các màu {p0}').format(p0=name.lower()) if k else hint, PCT, 'Saturation') for k, name, _ in HUE_BANDS]


GUARD = tr('Kéo phải để nhiễu ở nền không bị nhuộm màu')
REGION_SLIDERS = [
    (tr('Cả ảnh'), [('exposure', tr('Phơi sáng'), -2.0, 4.0, 2, tr('+1 là sáng gấp đôi'), EV, 'Exposure'),
                *PANO_SLIDERS[2][1]]),
    (tr('Ngân Hà'), [('mw_span', tr('Độ mạnh của mask'), -1.0, 1.0, 0, SPAN, PCT, 'Mask strength'),
                 ('mw', tr('Làm nổi Dải Ngân Hà'), -1.0, 1.0, 0, tr('Trái hết: chìm vào nền · Phải: nổi hơn'), PCT, ''),
                 ('mw_detail', tr('Độ nổi chi tiết'), -1.0, 1.0, 0, tr('Trái: mềm · Phải: rõ dải bụi, đám sao'), PCT, 'Clarity'),
                 *hue_rows('mw_sat', tr('Trái hết: xám')),
                 ('mw_guard', tr('Bảo vệ nền'), 0.0, 1.0, 0, GUARD, PCT, '')]),
    ('Ha', [('ha_span', tr('Độ mạnh của mask'), -1.0, 1.0, 0, SPAN, PCT, 'Mask strength'),
            ('ha_gain', tr('Độ sáng Ha'), -1.0, 1.0, 0, tr('Trái hết: tắt · Phải hết: sáng gấp 6'), PCT, ''),
            ('ha_hue', tr('Sắc đỏ Ha'), -1.0, 1.0, 0, tr('Trái: đỏ cam · Phải: đỏ hồng'), PCT, '')]),
    (tr('Nền trời'), [('bge', tr('Gỡ nền'), 0.0, 1.0, 0, tr('Trừ ánh đèn đô thị và mảng loang. Dải, sao và đất giữ nguyên'), PCT, ''),
                  ('bge_amount', tr('Mức gỡ nền'), 0.0, 1.0, 0, tr('100: nền đều hẳn'), PCT, ''),
                  ('sky_ev', tr('Độ sáng nền trời'), -2.0, 2.0, 2, tr('+1 là sáng gấp đôi'), EV, 'Exposure'),
                  ('cool', tr('Màu nền trời'), -2.0, 2.0, 0, tr('Trái: lạnh · 0: như ảnh gốc · Phải: ấm'), COOL, ''),
                  *hue_rows('bg_sat', tr('Kéo trái khi nền loang màu')),
                  ('haze', tr('Giảm ô nhiễm ánh sáng'), 0.0, 1.0, 0, tr('Bớt quầng sáng đô thị, nhất là sát chân trời'), PCT, ''),
                  ('bg_smooth', tr('Khử nhiễu nền trời'), 0.0, 1.0, 0, tr('Dải Ngân Hà và sao giữ nguyên'), PCT, '')]),
    (tr('Sao'), [('stars', tr('Độ sáng sao'), 0.0, 2.0, 0, tr('100: giữ nguyên'), PCT, ''),
             ('small_stars', tr('Sao nhỏ'), 0.0, 1.0, 0, tr('0: bỏ hết · 100: giữ nguyên'), PCT, ''),
             ('star_fringe', tr('Khử viền tím'), 0.0, 1.0, 0, tr('Bỏ quầng tím của ống kính quanh sao sáng'), PCT, 'Defringe'),
             ('star_sat', tr('Độ bão hoà sao'), -1.0, 1.0, 0, tr('Trái hết: sao trắng'), PCT, 'Saturation')]),
    (tr('Mặt đất'), [('ground_ev', tr('Độ sáng mặt đất'), -2.0, 2.0, 2, tr('+1 là sáng gấp đôi, nhiễu cũng rõ hơn'), EV, 'Exposure'),
                 ('ground_shadows', tr('Vùng tối'), -1.0, 1.0, 0, tr('Kéo phải để thấy chi tiết ở núi, cây'), PCT, 'Shadows'),
                 ('ground_highlights', tr('Vùng sáng'), -1.0, 1.0, 0, tr('Kéo trái để dịu đèn và mây sáng'), PCT, 'Highlights'),
                 ('ground_temp', tr('Nhiệt độ màu'), -1.0, 1.0, 0, tr('Trái: lạnh · Phải: ấm'), PCT, 'Temperature'),
                 *hue_rows('ground_sat', tr('Trái hết: xám')),
                 ('ground_guard', tr('Bảo vệ nền'), 0.0, 1.0, 0, GUARD, PCT, '')])]
SWITCHES = ('bge',)                               # drawn as a tick box: 0 or 1
# buttons over the sliders, in the order of REGION_SLIDERS: (name, what the preview draws for it alone)
REGION_VIEWS = [(tr('Ảnh'), 'final'), ('MW' if i18n.LANG == 'en' else tr('Ngân Hà'), 'mw'), ('Ha', 'ha'), (tr('Nền'), 'sky'), (tr('Sao'), 'stars'), (tr('Đất'), 'land')]
MW_NAME = tr('Dải Ngân Hà có tiền cảnh')
# finish stages with separate sky and land: (slider table, default values, files the preview opens)
# star trails ('trails_finish'): keys and defaults of trails.py
TRAIL_SLIDERS = [
    (tr('Vệt sao'), [('trail_ev', tr('Độ sáng vệt'), -2.0, 2.0, 2, tr('+1 là sáng gấp đôi'), EV, 'Exposure'),
                     ('faint', tr('Vệt mờ'), 0.0, 1.0, 0, tr('Kéo trái: chỉ còn vệt của sao sáng'), PCT, ''),
                     ('trail_sat', tr('Độ bão hoà vệt'), -1.0, 1.0, 0, tr('Màu thật của từng ngôi sao'), PCT, 'Saturation'),
                     ('star_tint', tr('Màu sao'), 0.0, 1.0, 0, tr('Trả màu cho vệt đã cháy trắng'), PCT, ''),
                     ('comet', tr('Đuôi sao chổi'), -1.0, 1.0, 0, tr('Trái: sáng ở đầu vệt · Phải: sáng ở cuối vệt'), PCT, ''),
                     ('big', tr('Đầu to'), 0.0, 1.0, 0, tr('Cuối vệt nở tròn, sao càng sáng càng to'), PCT, ''),
                     ('ends', tr('Thon hai đầu'), 0.0, 1.0, 0, tr('Mờ dần ở cả hai đầu'), PCT, ''),
                     ('taper', tr('Thon vệt'), 0.0, 1.0, 0, tr('Vệt mờ tới đâu nhỏ tới đó. Dùng cùng Đuôi sao chổi hoặc Thon hai đầu'), PCT, ''),
                     ('dash', tr('Nét đứt'), 0.0, 1.0, 0, tr('Chia vệt thành nhiều nét ngắn'), PCT, ''),
                     ('head', tr('Sao ở cuối vệt'), 0.0, 1.0, 0, tr('Sao sáng rõ ở cuối, vệt phía sau dịu đi'), PCT, '')]),
    (tr('Cân trắng'), [('sky_temp', tr('Nhiệt độ màu trời'), -1.0, 1.0, 0, tr('Trái: lạnh · Phải: ấm'), PCT, 'Temperature'),
                       ('sky_tint', tr('Lục – hồng trời'), -1.0, 1.0, 0, tr('Trái: lục · Phải: hồng'), PCT, 'Tint'),
                       ('ground_temp', tr('Nhiệt độ màu đất'), -1.0, 1.0, 0, tr('Trái: lạnh · 0: màu máy ghi · Phải: ấm'), PCT, 'Temperature'),
                       ('ground_tint', tr('Lục – hồng đất'), -1.0, 1.0, 0, tr('Trái: lục · 0: màu máy ghi · Phải: hồng'), PCT, 'Tint')]),
    (tr('Bầu trời'), [('sky_ev', tr('Độ sáng bầu trời'), -2.0, 2.0, 2, tr('Vệt sao giữ nguyên'), EV, 'Exposure'),
                      ('sky_sat', tr('Độ bão hoà nền trời'), -1.0, 1.0, 0, tr('Trái hết: nền xám'), PCT, 'Saturation')]),
    (tr('Mặt đất'), [('ground_ev', tr('Độ sáng mặt đất'), -2.0, 2.0, 2, tr('+1 là sáng gấp đôi, nhiễu cũng rõ hơn'), EV, 'Exposure'),
                     ('ground_sat', tr('Độ bão hoà mặt đất'), -1.0, 1.0, 0, tr('Trái hết: đen trắng'), PCT, 'Saturation'),
                     ('paint', tr('Giữ ánh đèn rọi'), 0.0, 1.0, 0, tr('Đèn, xe hay người chỉ có trong vài tấm. Kéo phải để giữ lại'), PCT, '')]),
    (tr('Cả ảnh'), [('exposure', tr('Phơi sáng'), -2.0, 2.0, 2, tr('+1 là sáng gấp đôi'), EV, 'Exposure'),
                    *PANO_SLIDERS[2][1]])]
TRAIL_GROUPS = [tr('Vệt sao'), tr('Màu'), tr('Trời'), tr('Đất'), tr('Ảnh')]
TRAIL_STYLES = [('full', tr('Liền mạch'), tr('Sáng đều từ đầu tới cuối.')),
                ('comet', tr('Sao chổi'), tr('Mờ ở đầu, sáng dần về cuối vệt.')),
                ('ends', tr('Thon hai đầu'), tr('Sáng ở giữa, tan dần hai đầu.')),
                ('star', tr('Sao kéo đuôi'), tr('Sao rõ ở cuối, kéo theo vệt dịu.')),
                ('dash', tr('Nét đứt'), tr('Vệt là chuỗi nét ngắn.')),
                ('few', tr('Tối giản'), tr('Chỉ giữ vệt của sao sáng.'))]
LAND = {'pano_finish': (PANO_SLIDERS, nightscape.DEFAULTS, ('linear', 'sky_mask')),
        'mw_finish': (MW_SLIDERS, {'style': milkyway.DEFAULT_STYLE, **milkyway.DEFAULTS},
                      ('linear', 'starless', 'sky_mask', 'sky_info')),
        'mw_layers': (REGION_SLIDERS, mwlayers.DEFAULTS, ('linear', 'starless', 'sky_mask', 'sky_info')),
        'trails_finish': (TRAIL_SLIDERS, trails.DEFAULTS, ('linear', 'trail', 'light', 'when', 'sky_mask'))}
# timelapse ('timelapse_finish'): keys and defaults of timelapse.py
TL_TRAIL_MODES = [('none', tr('Timelapse thường'), tr('Sao là điểm tròn, trôi theo thời gian.')),
                  ('grow', tr('Vệt sao mọc dần'), tr('Vệt sao dài dần từ đầu tới cuối video.')),
                  ('comet', tr('Đuôi sao chổi'), tr('Mỗi sao kéo một đuôi ngắn mờ dần.'))]
VID_ASPECT = [('fill', tr('16:9 (lấp đầy)')), ('tall', tr('9:16 (dọc)')), ('orig', tr('Giữ tỉ lệ ảnh gốc'))]
TIMELAPSE_SLIDERS = [
    (tr('Chuyển động'), [('track_zoom', tr('Phóng gần khi bám'), 0.0, 1.5, 0, tr('Càng gần càng có chỗ để đi theo lõi'), PCT, ''),
                         ('trail_len', tr('Độ dài đuôi sao'), 3.0, 120.0, 0, tr('Tính bằng số khung hình'), (1, 0), ''),
                         ('trail_ev', tr('Độ sáng vệt sao'), -2.0, 2.0, 2, tr('+1 là sáng gấp đôi'), EV, 'Exposure'),
                         ('trail_fade', tr('Mờ dần vệt cũ'), 0.0, 1.0, 0, tr('Cho kiểu mọc dần. Kéo phải thì vệt cũ mờ bớt'), PCT, ''),
                         ('kb_zoom', tr('Phóng to / thu nhỏ'), -0.5, 0.8, 0, tr('Trái: thu dần ra · Phải: phóng dần vào'), PCT, ''),
                         ('kb_pan_x', tr('Lia ngang'), -1.0, 1.0, 0, tr('Trái: lia sang trái · Phải: lia sang phải'), PCT, ''),
                         ('kb_pan_y', tr('Lia dọc'), -1.0, 1.0, 0, tr('Trái: lia lên · Phải: lia xuống'), PCT, ''),
                         ('kb_ease', tr('Độ mượt tăng tốc'), 0.0, 1.0, 0, tr('0: đều tay · 100: chậm ở đầu và cuối'), PCT, '')]),
    (tr('Nhấp nháy'), [('deflicker', tr('Khử nhấp nháy'), 0.0, 1.0, 0, tr('San đều độ sáng giữa các khung'), PCT, ''),
                       ('deflicker_smooth', tr('Độ mượt đường sáng'), 0.0, 1.0, 0, tr('Càng cao càng mượt'), PCT, ''),
                       ('holy_grail', tr('Khử bước nhảy sáng'), 0.0, 1.0, 0, tr('Cân chỗ đổi phơi sáng, ISO (Holy Grail)'), PCT, ''),
                       ('deflicker_wb', tr('Ổn định cân trắng'), 0.0, 1.0, 0, tr('Bớt nháy màu trời giữa các khung'), PCT, '')]),
    (tr('Ảnh'), [('exposure', tr('Phơi sáng'), -2.0, 2.0, 2, tr('+1 là sáng gấp đôi'), EV, 'Exposure'),
                 *(s for s in PANO_SLIDERS[2][1] if s[0] != 'dehaze')]),      # worked out anew for every frame it would flicker
    (tr('Trời'), [('sky_ev', tr('Độ sáng bầu trời'), -2.0, 2.0, 2, tr('+1 là sáng gấp đôi'), EV, 'Exposure'),
                  ('sky_sat', tr('Độ bão hoà bầu trời'), -1.0, 1.0, 0, tr('Trái hết: đen trắng'), PCT, 'Saturation'),
                  ('sky_temp', tr('Nhiệt độ màu trời'), -1.0, 1.0, 0, tr('Trái: lạnh · Phải: ấm'), PCT, 'Temperature'),
                  ('sky_tint', tr('Lục – hồng trời'), -1.0, 1.0, 0, tr('Trái: lục · Phải: hồng'), PCT, 'Tint')]),
    (tr('Đất'), [('ground_ev', tr('Độ sáng mặt đất'), -2.0, 2.0, 2, tr('+1 là sáng gấp đôi, nhiễu cũng rõ hơn'), EV, 'Exposure'),
                 ('ground_sat', tr('Độ bão hoà mặt đất'), -1.0, 1.0, 0, tr('Trái hết: đen trắng'), PCT, 'Saturation'),
                 ('ground_temp', tr('Nhiệt độ màu đất'), -1.0, 1.0, 0, tr('Trái: lạnh · 0: màu máy ghi · Phải: ấm'), PCT, 'Temperature'),
                 ('ground_tint', tr('Lục – hồng đất'), -1.0, 1.0, 0, tr('Trái: lục · 0: màu máy ghi · Phải: hồng'), PCT, 'Tint')]),
    (tr('Ngân Hà'), [('mw', tr('Làm nổi Dải Ngân Hà'), -1.0, 1.0, 0, tr('Trái hết: chìm vào nền · Phải: nổi hơn'), PCT, ''),
                     ('mw_detail', tr('Độ nổi chi tiết'), -1.0, 1.0, 0, tr('Trái: mềm · Phải: rõ dải bụi, đám sao'), PCT, 'Clarity'),
                     ('mw_sat', tr('Độ bão hoà của dải'), -1.0, 1.0, 0, tr('Trái hết: xám'), PCT, 'Saturation')])]
TIMELAPSE_GROUPS = [tr('Động'), tr('Nhấp'), tr('Ảnh'), tr('Trời'), tr('Đất'), 'MW' if i18n.LANG == 'en' else tr('Ngân Hà')]
LAND['timelapse_finish'] = (TIMELAPSE_SLIDERS, timelapse.DEFAULTS, ('timelapse_meta', 'sky_mask'))
# groups with a button 'Tự động' beside their name: name on the page -> name in autotune.GROUPS
AUTO = {'finish': {tr('Ánh sáng'): 'light', tr('Màu'): 'colour', tr('Nền trời'): 'sky'},
        'mw_layers': {tr('Cả ảnh'): 'whole', tr('Nền trời'): 'sky', tr('Mặt đất'): 'land'},
        'trails_finish': {tr('Cân trắng'): 'balance', tr('Bầu trời'): 'sky', tr('Mặt đất'): 'land', tr('Cả ảnh'): 'whole'}}
# finish stages with a curve, and the group it stands in; a landscape has one for the sky and one for the land too
CURVE = {'mw_layers': tr('Cả ảnh'), 'trails_finish': tr('Cả ảnh'), 'timelapse_finish': tr('Ảnh')}
PRESETS = ('nebula', 'galaxy', 'clean')          # what a saved project may name; new ones always get presets.DEFAULT
UI_ONLY = ('cool', 'halo', 'flatten', 'hsl_h', 'hsl_s', 'hsl_l')


def ui_from_params(p):
    ui = {k: p.get(k) for k, *_ in SLIDERS if k in p}
    tint = p.get('tint', presets.COOL_SKY)
    ui['cool'] = round((tint[2] - 1.0) / (0.18 if tint[2] >= 1 else 0.14), 3)        # below 0: warm
    ui['halo'] = 0.0 if not p.get('lc_edge') else min(max((-2 - math.log10(p.get('lc_eps', 1e-3))) / 2, 0), 1)
    ui['flatten'] = bool(p.get('flatten', True))
    ui['hsl'] = {k: list(v) for k, v in (p.get('hsl') or {}).items()}
    ui['ha_local'] = bool(p.get('ha_local', False))     # not a slider: galaxies split Ha by the light around
    ui['plates'] = p.get('plates') or False             # nor this: projects made since 2026-12-29 ask hydrogen.py
    ui['keep_light'] = bool(p.get('keep_light', False))  # nor this: projects made since 2026-12-31, see cleanlook.py
    ui['local_tone'] = bool(p.get('local_tone', False))  # nor this: the same, see tone.py
    ui['look'] = p.get('look', '')
    ui['curve'] = curves.clean(p.get('curve'))
    ui['areas'] = areas.clean(p.get('areas'))
    made = params_from_ui(ui)
    ui['_rest'] = {k: v for k, v in p.items() if k not in made}     # values with no slider: carried along, never lost
    return ui


def params_from_ui(ui):
    p = {**ui.get('_rest', {}), **{k: v for k, v in ui.items() if k not in UI_ONLY and k != '_rest'}}
    p['tint'] = autotune.sky_tint(ui.get('cool', 1.0))
    h = ui.get('halo', 0.0)
    p['lc_edge'] = h > 0
    p['lc_eps'] = 10 ** (-2 - 2 * h) if h > 0 else 1e-3
    p['flatten'] = ui.get('flatten', True)
    hsl = {k: [round(float(x), 3) for x in v] for k, v in (ui.get('hsl') or {}).items() if any(v)}
    p['hsl'] = hsl or None
    p['areas'] = areas.clean(ui.get('areas')) or None
    for k in ('lc_sigma', 'mask_blur'):
        if k in p:
            p[k] = int(round(p[k]))
    return p


BASE = {'neb_k': 0.25, 'sky_target': 0.0, 'sat': 1.6, 'small_keep': 1.0, 'star_scale': 0.85, 'star_k': 0.25,
        'bg_keep': 0.35, 'lc': 0.0, 'lc_sigma': 25, 'hdr': 0.0, 'gal_neutral': 0.0, 'chroma_in': 0.0,
        'mask_blur': 12, 'mask_pow': 1.0, 'tint': presets.COOL_SKY, 'flatten': True, 'lc_edge': False,
        'lc_eps': 1e-3, 'exposure': 0.0, 'contrast': 0.0, 'highlights': 0.0, 'shadows': 0.0, 'whites': 0.0,
        'blacks': 0.0, 'temp': 0.0, 'tint_gm': 0.0, 'vibrance': 0.0, 'saturation': 0.0, 'obj_lift': 0.0,
        'bg_dark': 0.0, 'bg_smooth': 0.0, 'faint_smooth': 0.0, 'black_sigma': 2.0, 'star_reduce': 0.0, 'star_color': 1.1, 'hsl': None,
        'ha_gain': 0.0, 'ha_hue': 0.0, 'rgb_gain': 0.0, 'rgb_sat': 0.0, 'ha_span': 0.0, 'ha_cut': 1.0, 'ha_local': False, 'plates': False, 'keep_light': False, 'local_tone': False, 'look': '',
        'obj_faint': 0.0, 'obj_edge': 0.0,
        'soft': 0.0, 'soft_edge': 0.5, 'areas': None, 'dehaze': 0.0, 'star_fringe': 0.0}


def preset_params(name):
    p = dict(BASE)
    p.update(presets.FINISH.get(name, {}))
    return p


CROP_RATIOS = [(tr('Tự do'), None), (tr('Tỉ lệ gốc'), 'same'), ('1:1', 1.0), ('3:2', 1.5), ('2:3', 1 / 1.5), ('4:5', 0.8), ('5:4', 1.25),
               ('16:9', 16 / 9), ('9:16', 9 / 16)]


class FinishPageMixin(AreaMixin, RetouchMixin):
    VIEWS = tuple(x[1] for x in LAYERS)
    VIEW_HINT = (tr('Chỉnh cả ảnh'),
                 tr('Ánh đỏ của khí hydro trong tinh vân.'),
                 tr('Bụi, tinh vân phản xạ, thân thiên hà.'),
                 '',
                 '',
                 tr('Chỉnh riêng từng tinh vân, thiên hà.'))
    BAND_HINT = {'red': tr('Khí hydro (Ha)'), 'orange': tr('Bụi, lõi thiên hà'), 'yellow': tr('Sao già, lõi thiên hà'),
                 'green': tr('Thường là nhiễu màu, nên giảm'), 'teal': tr('Khí oxy (OIII), tinh vân hành tinh'),
                 'blue': tr('Tinh vân phản xạ, nhánh xoắn'), 'purple': tr('Nền trời xanh lạnh'),
                 'magenta': tr('Chỗ Ha lẫn OIII')}

    def _p_finish(self):
        """Two panels on one step: deep-sky sliders, or sky / land sliders for a pano project."""
        self.f_pages = QStackedWidget()
        self.f_pages.addWidget(self._p_finish_deep())
        self.land = {k: self._p_finish_land(k) for k in LAND}
        for q in self.land.values():
            self.f_pages.addWidget(q.page)
        return self.f_pages

    def _p_finish_land(self, stage):
        """-> the page and the parts of it that change"""
        q = SimpleNamespace(rows={}, curve=None, pick=None, style=None, look=None, tl_mode=None, df_plot=None, hg_note=None, fog=None, fog_note=None, lamps=None, lamps_note=None, track=None, track_note=None, aspect=None)
        sc, v = page(tr('Hoàn thiện'))
        if stage == 'trails_finish':
            v.addWidget(label(tr('Kiểu vệt'), 'headline'))
            q.look = QComboBox()
            q.look.setAccessibleName(tr('Kiểu vệt'))
            for _, name, tip in TRAIL_STYLES:
                q.look.addItem(name)
                q.look.setItemData(q.look.count() - 1, tip, Qt.ItemDataRole.ToolTipRole)
            q.look.setPlaceholderText(tr('Tự chỉnh'))
            q.look.activated.connect(self._set_look)
            v.addWidget(q.look)
            q.look_hint = label('', 'caption', wrap=True)
            v.addWidget(q.look_hint)
            b_tl = QPushButton(tr('Tạo Timelapse từ bộ ảnh này…'))
            b_tl.setToolTip(tr('Dùng lại bộ ảnh của dự án này'))
            b_tl.clicked.connect(self.create_timelapse_from_trails)
            v.addWidget(b_tl, 0, Qt.AlignmentFlag.AlignLeft)
        if stage == 'timelapse_finish':
            v.addWidget(label(tr('Kiểu timelapse'), 'headline'))
            q.tl_mode = QComboBox()
            q.tl_mode.setAccessibleName(tr('Kiểu timelapse'))
            for val, name, tip in TL_TRAIL_MODES:
                q.tl_mode.addItem(name, val)
                q.tl_mode.setItemData(q.tl_mode.count() - 1, tip, Qt.ItemDataRole.ToolTipRole)
            q.tl_mode.activated.connect(self._set_tl_mode)
            v.addWidget(q.tl_mode)
            q.look_hint = label('', 'caption', wrap=True)
            v.addWidget(q.look_hint)
        if stage == 'mw_finish':
            v.addWidget(label(tr('Kiểu ảnh'), 'headline'))
            box, q.style = seg([x[1] for x in MW_STYLES])
            q.style.idClicked.connect(self._set_style)
            v.addWidget(box)
            q.style_hint = label('', 'caption', wrap=True)
            q.style_hint.setMinimumHeight(48)                       # room for the longest text, so nothing jumps
            q.style_hint.setAlignment(Qt.AlignmentFlag.AlignTop)
            v.addWidget(q.style_hint)
        regions = stage == 'mw_layers'
        trails_tabs = stage == 'trails_finish'
        tl_tabs = stage == 'timelapse_finish'
        v.addWidget(label(tr('Vùng chỉnh') if regions else tr('Xem'), 'headline'))
        box, q.view = seg([x[0] for x in REGION_VIEWS] if regions else [tr('Ảnh'), tr('Đường chân trời')] + ([REGION_VIEWS[1][0]] if tl_tabs else []))
        q.solo, q.group, q.groups, q.hues = None, None, [], {}
        if regions:
            fm = QFontMetrics(theme.font(13, QFont.Weight.DemiBold))
            for b, (gname, _) in zip(q.view.buttons(), REGION_SLIDERS):
                b.setToolTip(tr('Thanh của vùng {gname}').format(gname=gname))
                b.setAccessibleName(tr('Vùng {gname}').format(gname=gname))
                b.setStyleSheet('padding: 0 5px;')
                b.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
                box.layout().setStretchFactor(b, fm.horizontalAdvance(b.text() + ' •') + 14)      # room for the name and its dot
        else:
            q.view.buttons()[1].setToolTip(tr('Ranh giới trời và đất'))
            if tl_tabs:
                fm = QFontMetrics(theme.font(13, QFont.Weight.DemiBold))
                for b in q.view.buttons():                               # three names in a narrow column: room by length
                    b.setStyleSheet('padding: 0 2px;')
                    b.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
                    box.layout().setStretchFactor(b, fm.horizontalAdvance(b.text()) + 14)
                q.view.buttons()[2].setToolTip(tr('Chỗ sáng là vùng các thanh Ngân Hà chỉnh tới'))
        q.view.idClicked.connect(self._set_view)
        v.addWidget(box)
        if trails_tabs or tl_tabs:
            self._land_row(v, q)
        if trails_tabs or tl_tabs:
            tab_names = TIMELAPSE_GROUPS if tl_tabs else TRAIL_GROUPS
            tab_sliders = TIMELAPSE_SLIDERS if tl_tabs else TRAIL_SLIDERS
            v.addWidget(label(tr('Nhóm'), 'headline'))
            gbox, q.group = seg(tab_names)
            fm = QFontMetrics(theme.font(13, QFont.Weight.DemiBold))
            for b, (gname, _) in zip(q.group.buttons(), tab_sliders):
                b.setToolTip(tr('Thanh của nhóm {gname}').format(gname=gname))
                b.setAccessibleName(tr('Nhóm {gname}').format(gname=gname))
                b.setStyleSheet(f'padding: 0 {1 if tl_tabs else 5}px;')
                b.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
                gbox.layout().setStretchFactor(b, fm.horizontalAdvance(b.text() + ' •') + 14)
            q.group.idClicked.connect(lambda _: self._show_tl_group(q) if tl_tabs else self._show_trail_group(q))
            v.addWidget(gbox)
        if regions:
            q.solo = QCheckBox(tr('Xem vùng đã chọn'))
            q.solo.setToolTip(tr('Phủ đỏ chỗ các thanh chỉnh tới, ảnh xuất không đổi'))
            q.solo.toggled.connect(lambda _: self._set_view(q.view.checkedId()))
            v.addWidget(q.solo)
            q.tools = QWidget()
            h = QHBoxLayout(q.tools)
            h.setContentsMargins(0, 0, 0, 0)
            h.setSpacing(8)
            q.b_mask = QPushButton(tr('Sửa vùng…'))
            q.b_mask.setToolTip(tr('Tô thêm hoặc tẩy bớt, mép tự mềm lại'))
            q.b_mask.clicked.connect(lambda: self.start_region_edit(REGION_VIEWS[max(0, q.view.checkedId())][1]))
            h.addWidget(q.b_mask)
            q.b_seen = QPushButton(tr('Khoanh lại cho sát'))
            q.b_seen.setToolTip(tr('Ôm từng đám sao, chừa khe bụi và mây, thay cho dải rộng kiểu cũ'))
            q.b_seen.clicked.connect(self._see_band)
            h.addWidget(q.b_seen)
            h.addStretch()
            v.addWidget(q.tools)
            q.mask_note = label('', 'caption', wrap=True)
            v.addWidget(q.mask_note)
            q.note = label(tr('Ảnh gần như không có Ha. Máy chưa độ thường không ghi được.'), 'caption', wrap=True)
            v.addWidget(q.note)
        sliders, defaults, _ = LAND[stage]
        for gname, rows in sliders:
            head = self._group_head(stage, gname, {x[0]: x[1] for x in rows})
            v.addWidget(head)
            extra_w = []
            if tl_tabs and gname == tr('Nhấp nháy'):
                q.df_plot = DeflickerPlot()
                v.addWidget(q.df_plot)
                q.hg_note = label(tr('Phơi sáng hoặc ISO đổi giữa chừng (Holy Grail). Kéo "Khử bước nhảy sáng" để cân.'),
                                  'caption', wrap=True)
                q.hg_note.hide()
                v.addWidget(q.hg_note)
                q.fog = QCheckBox(tr('Bỏ khung sương trùm'))
                q.fog.setToolTip(tr('Bỏ khung bị sương, chớp hay đèn pha làm video nháy. Mây trôi và đoạn sương dài vẫn giữ'))
                q.fog.clicked.connect(self._set_fog)
                v.addWidget(q.fog)
                q.fog_note = label('', 'caption', wrap=True)
                v.addWidget(q.fog_note)
                q.cut = QWidget()                        # taken out by hand: a lamp, a car, the tripod being set up or taken down
                ch = QHBoxLayout(q.cut)
                ch.setContentsMargins(0, 0, 0, 0)
                q.cut_one, q.cut_run = QPushButton(), QPushButton()
                for b, act, tip in ((q.cut_one, self._cut_one, tr('Bỏ khung đang xem khỏi video. Bấm lần nữa để dùng lại')),
                                    (q.cut_run, self._cut_run, tr('Ở nửa đầu: bỏ từ đầu tới đây · Ở nửa sau: bỏ từ đây tới hết'))):
                    b.setToolTip(tip)
                    b.clicked.connect(act)
                    ch.addWidget(b, 1)
                v.addWidget(q.cut)
                q.cut_note = QWidget()
                ch = QHBoxLayout(q.cut_note)
                ch.setContentsMargins(0, 0, 0, 0)
                q.cut_text = label('', 'caption', wrap=True)
                ch.addWidget(q.cut_text, 1)
                q.cut_none = QPushButton(tr('Dùng lại hết'))
                q.cut_none.clicked.connect(lambda: self._set_cut(()))
                ch.addWidget(q.cut_none)
                q.cut_note.hide()
                v.addWidget(q.cut_note)
                q.lamps = QCheckBox(tr('Bỏ đèn rọi vào cảnh'))
                q.lamps.setToolTip(tr('Thay chỗ bị đèn pin, đèn xe rọi bằng khung gần nhất'))
                q.lamps.clicked.connect(self._set_lamps)
                v.addWidget(q.lamps)
                q.lamps_note = label('', 'caption', wrap=True)
                q.lamps_note.hide()
                v.addWidget(q.lamps_note)
                extra_w = [q.df_plot, q.hg_note, q.fog, q.fog_note, q.cut, q.cut_note, q.lamps, q.lamps_note]
            if tl_tabs and gname == tr('Chuyển động'):
                row = QWidget()
                rh = QHBoxLayout(row)
                rh.setContentsMargins(0, 0, 0, 0)
                rh.addWidget(label(tr('Khung video:')))
                q.aspect = QComboBox()
                q.aspect.setAccessibleName(tr('Tỉ lệ khung video'))
                for val, text in VID_ASPECT:
                    q.aspect.addItem(text, val)
                q.aspect.activated.connect(lambda _: self._set_vid_aspect(q.aspect.currentData()))
                rh.addWidget(q.aspect, 1)
                v.addWidget(row)
                q.track = QCheckBox(tr('Bám lõi Ngân Hà'))
                q.track.setToolTip(tr('Khung hình đi theo để lõi Ngân Hà luôn ở giữa'))
                q.track.clicked.connect(self._set_track)
                v.addWidget(q.track)
                q.track_note = label('', 'caption', wrap=True)
                q.track_note.hide()
                v.addWidget(q.track_note)
                extra_w = [row, q.track, q.track_note]
            if tl_tabs and gname == tr('Ngân Hà'):
                q.band_note = label('', 'caption', wrap=True)
                v.addWidget(q.band_note)
                extra_w = [q.band_note]
            q.groups.append((head, [x[0] for x in rows], extra_w))
            for key, lab, lo, hi, dec, hint, show, en in rows:
                if regions and key in mwlayers.HUE_SLIDERS:
                    q.hues[key] = HueBands(HUE_BANDS)
                    q.hues[key].setAccessibleName(tr('Chọn màu để chỉnh: {gname}').format(gname=gname))
                    q.hues[key].bandChanged.connect(lambda _: self._show_region(q))
                    v.addWidget(q.hues[key])
                if key == 'temp' and stage in CURVE:
                    q.pick = self._pick_button()
                    v.addWidget(q.pick, 0, Qt.AlignmentFlag.AlignLeft)
                    extra_w.append(q.pick)
                if key in SWITCHES:
                    w = SwitchRow(key, lab, defaults[key], hint)
                else:
                    w = SliderRow(key, lab, lo, hi, defaults[key], decimals=dec, hint=hint, show=show, en=en)
                    w.sl.sliderReleased.connect(self._slider_released)
                w.valueChanged.connect(self._slider_changed)
                q.rows[key] = w
                v.addWidget(w)
                if key == 'bge':
                    q.sky_note = label(tr('Ít trời trống quá, không gỡ nền được.'), 'caption', wrap=True)
                    v.addWidget(q.sky_note)
            if CURVE.get(stage) == gname:
                q.curve = self._curve_box(parts=True)
                v.addWidget(q.curve)
                extra_w.append(q.curve)
        v.addStretch()
        q.body = sc.widget()
        q.page, q.miss, q.miss_text = with_banner(sc)
        q.status = self.f_status
        if regions:
            self._show_region(q)
        elif trails_tabs:
            self._show_trail_group(q)
        elif tl_tabs:
            self._show_tl_group(q)
        return q

    def _show_tl_group(self, q):
        i = max(0, q.group.checkedId())
        for k, (head, keys, extra_w) in enumerate(q.groups):
            head.setVisible(k == i)
            for key in keys:
                q.rows[key].setVisible(k == i)
            for ew in extra_w:
                if ew is q.hg_note:
                    ew.setVisible(k == i and bool(getattr(self, '_tl_has_hg', False)))
                elif ew is q.cut_note:
                    ew.setVisible(k == i and bool(self.ui_vals.get('cut')))
                elif ew in (q.track_note, q.fog_note, q.lamps_note, q.band_note):
                    ew.setVisible(k == i and bool(ew.text()))
                else:
                    ew.setVisible(k == i)
        mode = self.ui_vals.get('trail_mode', 'none') if self._land() == 'timelapse_finish' else 'none'
        if 'trail_len' in q.rows:
            q.rows['trail_len'].setEnabled(mode == 'comet')
            q.rows['trail_ev'].setEnabled(mode != 'none')
            q.rows['trail_fade'].setEnabled(mode == 'grow')
        track = self._land() == 'timelapse_finish' and bool(self.ui_vals.get('track_core'))
        q.track.setChecked(track)
        q.fog.setChecked(self._land() == 'timelapse_finish' and bool(self.ui_vals.get('drop_fog')))
        q.lamps.setChecked(self._land() == 'timelapse_finish' and bool(self.ui_vals.get('drop_lamps')))
        q.rows['track_zoom'].setEnabled(track)
        for key in ('kb_pan_x', 'kb_pan_y'):     # the core says where the picture goes
            q.rows[key].setEnabled(not track)
        for b, name, (_, keys, _) in zip(q.group.buttons(), TIMELAPSE_GROUPS, q.groups):
            on = self._group_moved(q, keys)
            if name == TIMELAPSE_GROUPS[0] and (mode != 'none' or track):
                on = True
            if name == TIMELAPSE_GROUPS[1] and (q.fog.isChecked() or q.lamps.isChecked() or self._land() == 'timelapse_finish' and self.ui_vals.get('cut')):
                on = True
            b.setText(f'{name} •' if on else name)

    def _show_trail_group(self, q):
        """only the sliders of the chosen star-trail group; a dot on every group that has been adjusted"""
        i = max(0, q.group.checkedId())
        for k, (head, keys, extra_w) in enumerate(q.groups):
            for w in (head, *extra_w):
                w.setVisible(k == i)
            for key in keys:
                q.rows[key].setVisible(k == i)
        for b, name, (_, keys, _) in zip(q.group.buttons(), TRAIL_GROUPS, q.groups):
            b.setText(f'{name} •' if self._group_moved(q, keys) else name)

    @staticmethod
    def _group_moved(q, keys):
        """a slider of this group is away from its rest, or its curve is bent"""
        return any(not q.rows[x].is_default() for x in keys) or ('contrast' in keys and q.curve is not None and q.curve.edited())

    def _show_region(self, q):
        """only the sliders of the chosen region; a dot on every region that has been adjusted"""
        i = max(0, q.view.checkedId())
        off = {f'{base}_{n}' if n else base for base, b in q.hues.items() for n, *_ in HUE_BANDS if n != b.current}
        for k, (head, keys, extra_w) in enumerate(q.groups):
            for w in (head, *extra_w):
                w.setVisible(k == i)
            for key in keys:                     # set once: a row shown and hidden again squeezes the others for a moment
                q.rows[key].setVisible(k == i and key not in off)
            for base, b in q.hues.items():
                if base in keys:
                    b.setVisible(k == i)
                    b.set_edited(n for n, *_ in HUE_BANDS if not q.rows[f'{base}_{n}' if n else base].is_default())
        q.solo.setVisible(i > 0)
        prev = self.preview.prev if getattr(self, 'preview', None) else None
        name, vals = REGION_VIEWS[i][1], getattr(self, 'ui_vals', None) or {}
        band = name in ('mw', 'sky')                 # one is what the other leaves
        q.tools.setVisible(band or name == 'ha')
        q.b_seen.setVisible(band and bool(getattr(prev, 'can_see', False)) and not vals.get('mw_seen'))
        note = tr('Đang theo vùng đã tô tay.') if vals.get('mask_mw' if band else f'mask_{name}') else \
            tr('Sao và đất đã tách lúc ghép, chỉ xem được.') if name in ('stars', 'land') and q.solo.isChecked() else ''
        q.mask_note.setText(note)
        q.mask_note.setVisible(bool(note))
        q.view.button(5).setVisible(getattr(prev, 'has_land', True))
        on = bool(q.rows['bge'].value())
        q.rows['bge_amount'].setEnabled(on)
        q.sky_note.setVisible(REGION_VIEWS[i][1] == 'sky' and on and getattr(prev, 'no_sky', False))
        q.note.setVisible(REGION_VIEWS[i][1] == 'ha' and not getattr(prev, 'has_ha', True))
        for b, (name, _), (_, keys, _) in zip(q.view.buttons(), REGION_VIEWS, q.groups):
            b.setText(f'{name} •' if self._group_moved(q, keys) else name)

    def _see_band(self):
        """a project from before the band was measured point by point"""
        if not self._mine():
            return
        self._settle.stop()                          # a step of its own for undo
        self._before_edit('mw_seen')
        self._settle.stop()
        self.ui_vals['mw_seen'] = 1.0
        self._show_region(self.land['mw_layers'])
        self._finish_busy()
        self._debounce.start()

    def _land_view(self):
        """what the preview of a landscape draws"""
        q = self.land[self._land()]
        i = max(0, q.view.checkedId())
        return (REGION_VIEWS[i][1] if q.solo.isChecked() else 'final') if q.solo else ('final', 'line', 'mw')[i]

    def _set_land_ui(self, p):
        stage = self._land()
        q, defaults = self.land[stage], LAND[stage][1]
        self.ui_vals = {**defaults, **{k: x for k, x in p.items() if k in defaults}}
        if q.curve:
            self.ui_vals.update({k: c for k in curves.KEYS if (c := curves.clean(p.get(k)))})
            q.curve.set_values(self.ui_vals)
        if stage == 'timelapse_finish' and p.get('keyframes'):
            self.ui_vals['keyframes'] = timelapse.clean_keyframes(p.get('keyframes'))
        if stage == 'timelapse_finish' and p.get('cut'):
            self.ui_vals['cut'] = timelapse.clean_cut(p.get('cut'))
        for k, w in q.rows.items():
            w.set_value(self.ui_vals[k])
        if stage == 'timelapse_finish':
            self._tl_sync_rows()
        self._land_note()
        if q.solo:
            self._show_region(q)
        if q.group:
            if stage == 'timelapse_finish':
                self._show_tl_group(q)
            else:
                self._show_trail_group(q)
        if q.tl_mode:
            mode = self.ui_vals.get('trail_mode', 'none')
            idx = q.tl_mode.findData(mode)
            q.tl_mode.setCurrentIndex(idx if idx >= 0 else 0)
            q.look_hint.setText(TL_TRAIL_MODES[idx][2] if idx >= 0 else '')
            q.aspect.setCurrentIndex(max(0, q.aspect.findData(self.vid_aspect)))
        if q.look:
            self._show_look(q)
        if q.style:
            i = [x[0] for x in MW_STYLES].index(milkyway.style_of(self.ui_vals))
            q.style.button(i).setChecked(True)
            q.style_hint.setText(MW_STYLES[i][2] + ('' if MW_STYLES[i][0] == 'natural' else
                                                   tr(' Màu trời là của kiểu ảnh, không phải màu máy ghi.')))

    def _set_tl_mode(self, i):
        q = self.land['timelapse_finish']
        val = q.tl_mode.itemData(i) or 'none'
        if self._mine() and self.ui_vals.get('trail_mode', 'none') != val:
            self._before_edit('trail_mode')
            self.ui_vals['trail_mode'] = val
            q.look_hint.setText(TL_TRAIL_MODES[i][2])
            self._show_tl_group(q)
            self._finish_busy()
            self._debounce.start()

    def _set_track(self, on):
        if not self._mine():
            return
        self._before_edit('track_core')
        self.ui_vals['track_core'] = int(on)
        self._show_tl_group(self.land['timelapse_finish'])
        if on and self.preview and self.preview.prev is not None and self.preview.prev.core(False) is None:
            self._finish_note(tr('Đang tìm lõi Ngân Hà…'))
        else:
            self._finish_busy()
        self._debounce.start()

    def _set_fog(self, on):
        if not self._mine():
            return
        self._settle.stop()                              # a step of its own for undo
        self._before_edit('drop_fog')
        self._settle.stop()
        self.ui_vals['drop_fog'] = int(on)
        self._show_tl_group(self.land['timelapse_finish'])
        self._refresh_tl_ui()
        self._finish_busy()
        self._debounce.start()

    def _set_lamps(self, on):
        if not self._mine():
            return
        self._settle.stop()                              # a step of its own for undo
        self._before_edit('drop_lamps')
        self._settle.stop()
        self.ui_vals['drop_lamps'] = 2 * int(on)         # 1: older projects, the land alone
        self._show_tl_group(self.land['timelapse_finish'])
        if on and self.preview and self.preview.prev is not None and self.preview.prev.lamps(False) is None:
            self._finish_note(tr('Đang tìm khung bị đèn rọi…'))
        else:
            self._finish_busy()
        self._debounce.start()

    def _set_cut(self, frames):
        """the frames taken out by hand, all of them"""
        n = self.tl_slider.maximum() + 1
        cut = timelapse.clean_cut(frames, n)
        prev = self.preview.prev if self.preview else None
        if not self._mine() or not hasattr(prev, 'gone') or cut == (self.ui_vals.get('cut') or []):
            return
        if n - len(prev.gone({**self.ui_vals, 'cut': ()}) | set(cut)) < 2:
            self._finish_note(tr('Video cần ít nhất 2 khung.'))
            return
        self._settle.stop()                              # a step of its own for undo
        self._before_edit('cut')
        self._settle.stop()
        self.ui_vals['cut'] = cut
        self._show_tl_group(self.land['timelapse_finish'])
        self._refresh_tl_ui()
        self._finish_busy()
        self._debounce.start()

    def _cut_one(self):
        self._set_cut(set(self.ui_vals.get('cut') or ()) ^ {self._tl_frame()})

    def _cut_run(self):
        i, n = self._tl_frame(), self.tl_slider.maximum() + 1
        self._set_cut({*(self.ui_vals.get('cut') or ()), *(range(i + 1) if i < n // 2 else range(i, n))})

    @staticmethod
    def _spans(frames):
        """1, 4–9, 12 … of frames counted from 0"""
        runs = []
        for i in frames:
            if runs and i == runs[-1][1] + 1:
                runs[-1][1] = i
            else:
                runs.append([i, i])
        return ', '.join(str(a + 1) if a == b else f'{a + 1}–{b + 1}' for a, b in runs[:6]) + ('…' if len(runs) > 6 else '')

    def _tl_cut_note(self, n, cur):
        q, cut = self.land['timelapse_finish'], self.ui_vals.get('cut') or []
        q.cut_one.setText((tr('Dùng lại khung {i}') if cur in cut else tr('Bỏ khung {i}')).format(i=cur + 1))
        q.cut_run.setText(tr('Bỏ từ đầu tới đây') if cur < n // 2 else tr('Bỏ từ đây tới hết'))
        q.cut_run.setEnabled(not set(range(cur + 1) if cur < n // 2 else range(cur, n)) <= set(cut))
        q.cut_text.setText(tr('Đã bỏ tay {n} khung: {p0}.').format(n=len(cut), p0=self._spans(cut)))
        q.cut_note.setVisible(q.group.checkedId() == 1 and bool(cut))

    def _tl_fog_note(self, prev):
        """which frames it is about, before and after it is ticked"""
        q, gone = self.land['timelapse_finish'], prev.fogged()
        where = self._spans(gone)
        q.fog_note.setText(tr('Không có khung nào bị sương trùm.') if not gone else
                           tr('Đã bỏ {n} khung: {p0}.').format(n=len(gone), p0=where) if self.ui_vals.get('drop_fog') else
                           tr('{n} khung bị sương trùm kín: {p0}.').format(n=len(gone), p0=where))
        q.fog_note.setVisible(q.group.checkedId() == 1)
        lamps = prev.lamps(False) if self.ui_vals.get('drop_lamps') else None
        q.lamps_note.setText('' if lamps is None else tr('Đã sửa {n} khung bị đèn rọi.').format(n=len(lamps.lender)) if lamps.lender else
                             tr('Không có khung nào bị đèn rọi.'))
        q.lamps_note.setVisible(q.group.checkedId() == 1 and bool(q.lamps_note.text()))

    def _tl_track_note(self):
        """why the picture does not follow the core although it was asked to"""
        q, prev = self.land['timelapse_finish'], self.preview.prev if self.preview else None
        core = prev.core(False) if self.ui_vals.get('track_core') and prev is not None and hasattr(prev, 'core') else None
        q.track_note.setText(tr('Chưa bám được: {p0}.').format(p0=engine_text(skytrack.say(core))) if core and not core['ok'] else '')
        q.track_note.setVisible(q.group.checkedId() <= 0 and bool(q.track_note.text()))
        band = prev.band(False) if prev is not None and hasattr(prev, 'band') else None
        q.band_note.setText('' if band is None or band.ok else tr('Chưa chỉnh riêng được: {p0}.').format(p0=engine_text(skyband.say(band))))
        q.band_note.setVisible(q.group.checkedId() == len(TIMELAPSE_GROUPS) - 1 and bool(q.band_note.text()))
        for k in skyband.SLIDERS:
            q.rows[k].setEnabled(band is None or band.ok or not q.rows[k].is_default())      # one that was moved can go back

    def _saved_aspect(self):
        try:
            return self.proj.data['pipeline'][self.proj.index_of('timelapse_export')].get('params', {}).get('aspect', 'fill')
        except (AttributeError, KeyError):
            return 'fill'

    def _set_vid_aspect(self, val):
        """the shape of the video: a parameter of the export that this page shows too"""
        if not self._mine() or val == self.vid_aspect:
            return
        self._settle.stop()                              # a step of its own for undo
        self._before_edit('aspect')
        self._settle.stop()
        self.vid_aspect = val
        self._finish_busy()
        self._debounce.start()

    def _windowed(self):
        """the picture shown is the part of the frame the video shows, crop already taken"""
        prev = self.preview.prev if self.preview else None
        return getattr(prev, 'window', None) if self._land() == 'timelapse_finish' else None

    def _show_look(self, q):
        name = trails.style_of(self.ui_vals)
        i = next((k for k, x in enumerate(TRAIL_STYLES) if x[0] == name), -1)
        q.look.setCurrentIndex(i)
        q.look_hint.setText(TRAIL_STYLES[i][2] if i >= 0 else tr('Các thanh đang ở mức riêng.'))

    # ---------- 'Tự động' beside the name of a group (autotune.py)
    def _group_head(self, stage, gname, names):
        """the name of a group of sliders, with its button when the group has something to measure. names: {slider: its label}"""
        folds = stage == 'finish'
        head = FoldHead(gname) if folds else label(gname, 'headline')
        if folds:
            self.f_folds[gname] = head
            head.clicked.connect(lambda: self._fold_group(gname))
        group = AUTO.get(stage, {}).get(gname)
        if not group:
            return head
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 8, 0, 0)
        if not folds:
            head.setStyleSheet('padding-top: 0px;')
        h.addWidget(head, 1)
        b = QPushButton(tr('Tự động'))
        b.setObjectName('auto')
        b.setAccessibleName(tr('Tự động chỉnh nhóm {gname}').format(gname=gname))
        moved = [names[k] for k in autotune.GROUPS[stage][group] if k in names]
        b.setToolTip(tr('Đo ảnh rồi đặt {names}').format(names=', '.join(moved)))
        b.clicked.connect(lambda: self._auto(stage, gname))
        h.addWidget(b)
        w.auto = b
        return w

    def _auto(self, stage, gname):
        """measure in the thread of the preview; _auto_done moves the sliders"""
        t = self.preview
        if not self._mine() or getattr(self, '_auto_job', None):
            return
        if t is None or t.stage != stage or t.prev is None:
            self._finish_note(tr('Ảnh xem trước chưa mở xong, chờ chút rồi bấm lại.'))
            return
        group = AUTO[stage][gname]
        if self._land():
            params, rest, rows = dict(self.ui_vals), LAND[stage][1], self.land[stage].rows
        else:
            params, rest, rows = {**params_from_ui(self.ui_vals), 'cool': self.ui_vals.get('cool', 0.0)}, self._default_ui(self._preset), self.f_rows
        keys = [k for k in autotune.GROUPS[stage][group] if k in rows and not rows[k].isHidden()]      # one out of sight must not move
        self._auto_job = SimpleNamespace(root=self.proj.root, gname=gname, was=copy.deepcopy(self.ui_vals), rows=rows)
        self._finish_note(tr('Đang đo ảnh…'))
        t.measure(self._auto_job, group, params, {k: rest.get(k) or 0.0 for k in keys}, keys, self.crop_cut)

    def _auto_done(self, job, vals, why):
        if job is not getattr(self, '_auto_job', None):
            return
        self._auto_job = None
        if not self._mine() or self.proj.root != job.root or self.rail.current != 5:
            return
        if vals is None:
            self._finish_note(tr('Không đo được ảnh: {p0}').format(p0=_plain_error(why)))
            return
        if self.ui_vals != job.was:                      # somebody went on dragging: the sliders are theirs
            self._finish_note(tr('Có thanh vừa bị kéo trong lúc đo. Bấm Tự động lần nữa.'))
            return
        new = {k: x for k, x in vals.items() if abs(x - float(self.ui_vals.get(k) or 0.0)) > .005}
        if not new:
            self._finish_note(tr('{gname}: đã vừa.').format(gname=job.gname))
            return
        self._settle.stop()                              # a step of its own for undo
        self._before_edit('auto')
        self._settle.stop()
        self._auto_note = tr('Tự động: {names}. Ctrl+Z để trở lại.').format(
            names=', '.join([f'{job.rows[k].lab.text()} {job.rows[k].text_of(x)}' for k, x in new.items()][:3] + ['…'] * (len(new) > 3)))
        (self._set_land_ui if self._land() else self._set_ui)({**self.ui_vals, **new})
        self._finish_busy()
        self._debounce.start()

    def _set_look(self, i):
        """a look sets the sliders that shape a trail; brightness and colour stay as they are"""
        if self._mine() and trails.style_of(self.ui_vals) != TRAIL_STYLES[i][0]:
            self._before_edit('look')
            self._set_land_ui({**self.ui_vals, **trails.style_values(TRAIL_STYLES[i][0])})
            self._finish_busy()
            self._debounce.start()

    def _set_style(self, i):
        if self._mine() and self.ui_vals.get('style') != MW_STYLES[i][0]:
            self._before_edit('style')
            self._set_land_ui({**self.ui_vals, 'style': MW_STYLES[i][0]})      # the sliders stay as they are
            self._finish_busy()
            self._debounce.start()

    def _enter_finish_land(self, stage):
        fi = self.proj.index_of(stage)
        if not self._mine():
            self._set_land_ui(self.proj.data['pipeline'][fi].get('params', {}))
            self._reset_edits(self.proj.root)
        rec = self.proj.data['state'].get(self.proj.stage_id(fi - 1), {})
        need = LAND[stage][2]
        if self._finish_ready(rec, need):
            self._start_preview(tuple(rec['art'][k] for k in need), stage)

    def _p_finish_deep(self):
        """On top, and always in sight: the layer. Under them only the sliders of that layer."""
        body = QWidget()
        bv = QVBoxLayout(body)
        bv.setContentsMargins(0, 0, 0, 0)
        bv.setSpacing(0)
        top = QWidget()
        v = QVBoxLayout(top)
        v.setContentsMargins(16, 16, 16, 12)
        v.setSpacing(8)
        bv.addWidget(top)

        def tight(group, tips, pad=6, dot=False):
            fm = QFontMetrics(theme.font(13, QFont.Weight.DemiBold))
            lay = group.parent().layout()
            for b, tip in zip(group.buttons(), tips):        # short labels share the panel width
                b.setToolTip(tip)
                b.setStyleSheet(f'padding: 0 {pad}px;')
                b.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)    # equal, with or without the dot
                if dot:
                    lay.setStretchFactor(b, fm.horizontalAdvance(b.text() + ' •') + 2 * pad + 6)

        row = QHBoxLayout()
        row.addWidget(label(tr('Hoàn thiện'), 'title'), 1)
        box, self.f_mode = seg([tr('Cơ bản'), tr('Nâng cao')])
        tight(self.f_mode, (tr('Các thanh hay dùng'), tr('Thêm các thanh ít dùng')), pad=6)
        for b, name in zip(self.f_mode.buttons(), (tr('Cơ bản: chỉ các thanh hay dùng'), tr('Nâng cao: mọi thanh'))):
            b.setAccessibleName(name)
        box.setFixedWidth(172)
        self.f_mode.idClicked.connect(self._set_mode)
        row.addWidget(box)
        v.addLayout(row)
        self._preset = presets.DEFAULT           # not a choice: an older project keeps the look it was saved with
        v.addWidget(label(tr('Lớp'), 'headline'))
        box, self.f_view = seg([x[0] for x in LAYERS])
        tight(self.f_view, self.VIEW_HINT, pad=6, dot=True)
        self.f_view.idClicked.connect(self._set_view)
        v.addWidget(box)

        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.Shape.NoFrame)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        inner = QWidget()
        sc.setWidget(inner)
        self.f_scroll = sc
        bv.addWidget(sc, 1)
        v = QVBoxLayout(inner)
        v.setContentsMargins(16, 0, 16, 16)
        v.setSpacing(8)
        steady(sc, v)
        self.f_sky = QWidget()                  # the sky is still blue in one corner and green in another: no slider takes that off
        row = QVBoxLayout(self.f_sky)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        self.f_sky_text = label('', 'caption', wrap=True)
        row.addWidget(self.f_sky_text)
        b = QPushButton(tr('Màu & nền…').replace('&', '&&'))
        b.setToolTip(tr('Đổi cách gỡ nền'))
        b.clicked.connect(lambda: self.rail.select(4))
        row.addWidget(b, 0, Qt.AlignmentFlag.AlignLeft)
        self.f_sky.hide()
        v.addWidget(self.f_sky)
        self.f_show_box = QWidget()             # picking a layer keeps the whole picture: seeing it alone is asked for here
        row = QHBoxLayout(self.f_show_box)
        row.setContentsMargins(0, 0, 0, 0)
        name = label(tr('Xem'), 'headline')
        name.setStyleSheet('margin-top: 0px; padding-top: 0px;')     # beside its buttons, not above them
        row.addWidget(name)
        box, self.f_show = seg([tr('Cả ảnh'), tr('Chỉ lớp này')])
        tight(self.f_show, (tr('Xem cả ảnh trong lúc kéo'), tr('Chỉ hiện lớp đang chỉnh')))
        self.f_show.idClicked.connect(lambda _: self._set_view(self.f_view.checkedId()))
        row.addWidget(box, 1)
        v.addWidget(self.f_show_box)
        self.f_view_hint = label('', 'caption', wrap=True)
        v.addWidget(self.f_view_hint)
        self.f_rows, self.f_heads, self.f_folds = {}, {}, {}
        was = settings().value('finish_folded', []) or []
        self._folded = {was} if isinstance(was, str) else set(was)       # a list of one comes back as a word
        spec = {s[0]: s for s in SLIDERS}
        for gname, keys in GROUPS.items():
            heads = [self._group_head('finish', gname, {k: spec[k][1] for k in keys})]
            if gname == tr('Màu từng dải'):
                self.f_bands = HueBands()
                self.f_bands.bandChanged.connect(self._band_changed)
                self.f_band_name = label(tr('Đang chọn: Đỏ. Khí hydro (Ha)'), 'caption', wrap=True)
                self.f_band_name.setMinimumHeight(2 * QFontMetrics(theme.font(11)).lineSpacing() + 2)
                self.f_band_name.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
                heads += [self.f_bands, self.f_band_name]
            for w in heads:
                v.addWidget(w)
            self.f_heads[gname] = heads
            for k in keys:
                if k == 'temp':
                    self.f_pick = self._pick_button()
                    v.addWidget(self.f_pick, 0, Qt.AlignmentFlag.AlignLeft)
                key, lab, lo, hi, dec, _, hint, show, en = spec[k]
                r = SliderRow(key, lab, lo, hi, 0.0 if lo < 0 else lo, decimals=dec, hint=hint, show=show, en=en)
                r.valueChanged.connect(self._slider_changed)
                r.sl.sliderReleased.connect(self._slider_released)
                self.f_rows[k] = r
                v.addWidget(r)
            if gname == tr('Màu'):                       # light and colour both: it stands after them
                self.f_curve = self._curve_box(fold=True)
                self.f_folds['curve'] = self.f_curve.head
                self.f_curve.head.clicked.connect(lambda: self._fold_group('curve'))
                v.addWidget(self.f_curve)
            if gname == tr('Nền trời'):
                self.f_flatten = QCheckBox(tr('Làm đều nền trời'))
                self.f_flatten.toggled.connect(lambda on: self._slider_changed('flatten', on))
                v.addWidget(self.f_flatten)
                self.f_mask = QCheckBox(tr('Xem mask'))
                self.f_mask.setToolTip(tr('Phủ đỏ vùng app coi là vật thể'))
                self.f_mask.toggled.connect(lambda _: self._set_view(self.f_view.checkedId()))
                v.addWidget(self.f_mask)
        v.addWidget(self._area_panel())
        v.addStretch()
        self._set_mode(0)
        self._debounce = QTimer(self)           # started once and left to run out, so the picture follows the drag
        self._debounce.setSingleShot(True)
        self._debounce.setInterval(15)
        self._debounce.timeout.connect(self._debounced)
        self._moving = self._dragged = False    # the next picture is one of many; a slider was moved and is still held
        self._moved_at = 0.0
        self._busy = QTimer(self)
        self._busy.setSingleShot(True)
        self._busy.setInterval(700)
        self._busy.timeout.connect(lambda: self._finish_note(tr('Đang cập nhật…')))
        self._settle = QTimer(self)             # moves less than this apart are one step for undo
        self._settle.setSingleShot(True)
        self._settle.setInterval(700)
        self.f_body = body
        w, self.f_miss, self.f_miss_text = with_banner(body)
        return w

    def _enter_finish(self):
        if not self.proj:
            return
        stage = self._land()
        self.f_pages.setCurrentWidget(self.land[stage].page if stage else self.f_pages.widget(0))
        if stage:
            return self._enter_finish_land(stage)
        try:
            fi = self.proj.index_of('finish')
        except KeyError:
            self._show(None, tr('Dự án này không có bước hoàn thiện'))
            return
        self._load_saved_finish()
        rec = self.proj.data['state'].get(self.proj.stage_id(fi - 1), {})
        art = rec.get('art') or {}
        self.f_sky.setVisible(presets.sky_uneven(self.proj.data['pipeline'], art))
        self.f_sky_text.setText(tr('Nền trời còn loang màu, một phần vì flat chụp quá tối. Gỡ nền kiểu Tự động thường sạch hơn.') if art.get('flat_light', 1) < .1 else
                                tr('Nền trời còn loang màu. Gỡ nền kiểu Tự động thường sạch hơn.'))
        if self._finish_ready(rec, ('linear', 'starless')):
            self._start_preview((rec['art']['linear'], rec['art']['starless']), 'finish')

    # ---------- finish: what was edited, and for which project
    def _reset_edits(self, root=None):
        """root: the project whose values the sliders now show"""
        self._ui_root, self._dirty = root, False
        self.end_pick()
        self.crop_cut = self._saved_crop() if root else None
        self.dust_spots = self._saved_dust() if root else []
        self.vid_aspect = self._saved_aspect() if root else 'fill'
        self.end_crop(False)
        self.end_dust(False)
        self.end_area(False)
        self._undo, self._redo = [], []
        if not hasattr(self, '_undo_btns'):
            self._undo_btns, self._redo_btns, self._reset_btns, self._apply_btns = [], [], [], []
        self._show_undo()

    def _mine(self):
        """the sliders hold this project's values"""
        return bool(self.proj) and self._ui_root == self.proj.root and bool(self.ui_vals)

    def _load_saved_finish(self):
        if self._mine():
            return                                  # back on the page: the sliders are as they were left
        st = self.proj.data['pipeline'][self.proj.index_of('finish')].get('params', {})
        preset = st.get('preset', 'nebula')
        self._preset = preset = preset if preset in PRESETS else PRESETS[0]
        self._set_defaults(preset)
        p = preset_params(preset)
        p.update({k: v for k, v in st.items() if k != 'preset'})
        self._set_ui(ui_from_params(p))
        self._reset_edits(self.proj.root)

    def _edited(self):
        """the finish step has not run with the sliders as they are now: no file has this picture yet"""
        try:
            i = self.proj.index_of(self._finish_stage())
        except KeyError:
            return False
        return self._dirty and self._mine() or self.proj.status()[i][1] != 'done'

    def _finish_params(self):
        """the slider values as they are stored in the project: only what differs from the preset"""
        if self._land():
            base = LAND[self._land()][1]
            out = {}
            if 'style' in base:
                out['style'] = self.ui_vals['style']
            kfs = timelapse.clean_keyframes(self.ui_vals.get('keyframes')) if self._land() == 'timelapse_finish' else []
            # with keyframes the colour sliders show the frame under the cursor: moving along the video is not an edit
            shown = {k for k in timelapse.GRADE_KEYS if all(k in kf['vals'] for kf in kfs)} if kfs else set()
            for k, x in self.ui_vals.items():
                if k in ('style', '_frame', 'keyframes') or k in shown:
                    continue
                if k not in base:
                    continue
                if isinstance(base[k], str):
                    if x != base[k]:
                        out[k] = x
                elif abs(float(x) - float(base[k])) > 1e-9:
                    out[k] = round(float(x), 4)
            out.update({k: c for k in curves.KEYS if (c := curves.clean(self.ui_vals.get(k)))})
            if kfs:
                out['keyframes'] = kfs
            if self._land() == 'timelapse_finish' and self.ui_vals.get('cut'):
                out['cut'] = timelapse.clean_cut(self.ui_vals['cut'])
            return out
        preset = self._preset
        base = preset_params(preset)
        return {'preset': preset, **{k: v for k, v in params_from_ui(self.ui_vals).items() if base.get(k) != v}}

    def _commit_finish(self):
        """Store the sliders in the project. While a run has the project open they wait here: it would write over them."""
        self.end_area(True)
        if not self._dirty or not self._mine() or self.proc:
            return
        self._dirty = False
        self.proj = Project(self.proj.root)
        step = self.proj.data['pipeline'][self.proj.index_of(self._finish_stage())]
        new = self._finish_params()
        est = self._export_stage()
        out = self.proj.data['pipeline'][self.proj.index_of(est)].setdefault('params', {}) if self._has(est) else {}
        saved_dust = out.get('dust') or []
        if step.get('params', {}) != new or out.get('crop') != self.crop_cut or saved_dust != self.dust_spots \
                or est == 'timelapse_export' and out.get('aspect', 'fill') != self.vid_aspect:
            step['params'] = new
            if self.crop_cut:
                out['crop'] = self.crop_cut
            else:
                out.pop('crop', None)
            if self.dust_spots:
                out['dust'] = [list(s) for s in self.dust_spots]
            else:
                out.pop('dust', None)
            if est == 'timelapse_export' and (self.vid_aspect != 'fill' or 'aspect' in out):
                out['aspect'] = self.vid_aspect
            self.proj.save()
            self.update_rail()

    def _finish_ready(self, rec, need):
        """The files the sliders work on exist; otherwise say why and switch the sliders off."""
        art = rec.get('art') or {}
        done = rec.get('status') == 'done' and all(k in art for k in need)
        ok = done and all(Path(art[k]).exists() for k in need)
        q = self.land.get(self._land())
        (q.body if q else self.f_body).setEnabled(ok)
        self.f_edit_bar.setEnabled(ok)
        for b in self._apply_btns:
            b.setEnabled(ok and self.proc is None)
        for b in self._reset_btns:
            b.setEnabled(ok)
        self._show_next()
        (q.miss if q else self.f_miss).setVisible(not ok)
        if ok:
            return True
        self._stop_preview()
        self._last_final = None
        self.b_crop.setEnabled(False)
        self.b_dust.setEnabled(False)
        text = self._gone_text() if done else tr('Chưa có ảnh. Bấm "Chạy tất cả".')
        if self.proc:
            text = tr('Đang chạy các bước trước, xong là chỉnh được.')
        (q.miss_text if q else self.f_miss_text).setText(text)
        self._finish_note('')
        img = self._latest_preview()
        self._show(img, self._preview_caption('') if img else tr('Chưa có ảnh để chỉnh'))
        return False

    # ---------- undo
    def _snap(self):
        return self._preset, copy.deepcopy(self.ui_vals), self.f_view.checkedId(), self.crop_cut, copy.deepcopy(self.dust_spots), self.vid_aspect

    def _before_edit(self, key):
        """called before a value changes; one drag is one step"""
        if not (self._settle.isActive() and key == getattr(self, '_last_key', None)):
            self._undo = (self._undo + [self._snap()])[-60:]
        self._last_key = key
        self._settle.start()
        self._redo = []
        self._dirty = True
        self._show_undo()

    def _show_undo(self):
        for b in self._undo_btns:
            b.setEnabled(bool(self._undo))
        for b in self._redo_btns:
            b.setEnabled(bool(self._redo))

    def _step_back(self, src, dst):
        if self.rail.current != 5 or not src or not self._mine():
            return
        dst.append(self._snap())
        self.end_area(False)
        self.end_crop(False)
        self.end_dust(False)
        preset, vals, view, self.crop_cut, self.dust_spots, self.vid_aspect = src.pop()
        self._settle.stop()
        if (self.crop_cut != dst[-1][3] or self.dust_spots != dst[-1][4]) and getattr(self, '_last_final', None) is not None:
            self._show_final(keep_view=self.crop_cut == dst[-1][3])
        if self._land():
            self._set_land_ui(vals)
        else:
            self._preset = preset
            self._set_defaults(preset)
            self.f_view.button(view).setChecked(True)
            self._set_ui(vals)
        self._dirty = True
        self._show_undo()
        self._debounce.start()

    def undo(self):
        if self.viewer.land is not None:
            return self.viewer.land_undo()
        if self.rail.current == 2:
            return self._framing_step(self._fr_undo, self._fr_redo)
        self._step_back(self._undo, self._redo)

    def redo(self):
        if self.rail.current == 2 and self.viewer.land is None:
            return self._framing_step(self._fr_redo, self._fr_undo)
        if self.viewer.land is not None:             # strokes have no way forward again, and the sliders wait
            return
        self._step_back(self._redo, self._undo)

    def _defaults(self):
        if self.rail.current != 5 or not self._mine():
            return
        if self._land():
            self._before_edit('defaults')
            self._set_land_ui({k: self.ui_vals[k] for k in ('style', 'land', *mwlayers.CHOICES) if k in self.ui_vals})     # what was painted is no slider
            self._debounce.start()
        else:
            self._load_defaults()

    def _finish_note(self, text):
        self._busy.stop()
        q = self.land.get(self._land())
        (q.status if q else self.f_status).setText(text)

    def _finish_busy(self):
        """say so only when it takes a while: a line that flickers at every step of a drag is noise"""
        if not self._busy.isActive():
            self._busy.start()

    def _start_preview(self, key, stage):
        stamp = _file_stamps(key)
        if self.preview is None or self.preview.paths != key or self.preview.stage != stage or self.preview.stamp != stamp:
            self._stop_preview()
            self._finish_note(tr('Đang mở ảnh xem trước…'))
            self._last_final = None
            self.b_crop.setEnabled(False)
            self.b_dust.setEnabled(False)
            img = self._cut(load_qimage(self._stage_dir(stage) / 'preview.jpg'))
            self._show(img, tr('Đang mở ảnh xem trước…'))
            self.preview = PreviewThread(key, crops=[s.get('params', {}) for s in self.proj.data['pipeline']
                                                      if s['stage'] == 'crop'], stage=stage, stamp=stamp, root=self.proj.root)
            self.preview.loaded.connect(self._preview_loaded)
            self.preview.ready.connect(self._preview_ready)
            self.preview.failed.connect(lambda m: self._finish_note(tr('Không tạo được ảnh xem trước: {p0}').format(p0=_plain_error(m))))
            self.preview.failed.connect(lambda _: self._area and not self._area.open and self.end_area(False))
            self.preview.failed.connect(lambda m: self.rail.current == 6 and self._export_live and
                                        self._show(None, tr('Không tạo được ảnh xem trước: {p0}').format(p0=_plain_error(m))))
            self.preview.tuned.connect(self._auto_done)
            self.preview.start()
        else:
            self._request_preview()

    def _preview_loaded(self, before):
        self._compare_edits(to_qimage(before))
        self._request_preview()

    def _set_ui(self, ui):
        self.ui_vals = dict(ui)
        self.ui_vals['hsl'] = {k: list(v) for k, v in (ui.get('hsl') or {}).items()}
        self.ui_vals['_rest'] = dict(ui.get('_rest') or {})
        for k, r in self.f_rows.items():
            if k in ui and ui[k] is not None:
                r.set_value(ui[k])
        self.f_bands.set_edited(self.ui_vals['hsl'].keys())
        self._band_changed(self.f_bands.current)
        self.f_flatten.blockSignals(True)
        self.f_flatten.setChecked(ui.get('flatten', True))
        self.f_flatten.blockSignals(False)
        self.f_curve.set_values(self.ui_vals)
        self._area_list()
        self._show_rows()
        self._depends()

    def _default_ui(self, name):
        p = preset_params(name)
        if name != 'clean' and self.proj and any(s['stage'] == 'flatten_bg' for s in self.proj.data['pipeline']):
            p.update(presets.FLAT_SKY_FINISH)            # as set_flatten() does for a new project
        if self.proj and presets.keeps_dust(self.proj.data['pipeline']):
            p['flatten'] = False                         # as set_ground()
        return ui_from_params(p)

    def _set_defaults(self, name):
        ui = self._default_ui(name)
        for k, r in self.f_rows.items():
            if ui.get(k) is not None:
                r.set_default(ui[k])

    def _load_defaults(self):
        """also the way out of the older looks, which can no longer be chosen, and into keep_light for projects made before it"""
        self._before_edit('preset')
        self._preset = presets.DEFAULT
        self._set_defaults(self._preset)
        self._set_ui({**self._default_ui(self._preset), 'ha_local': self.ui_vals.get('ha_local', False), 'plates': self.ui_vals.get('plates', False), 'keep_light': True, 'local_tone': True,
                      'areas': [{'name': a['name'], 'file': a['file']} for a in self._areas()]})       # what was painted stays, untouched by any slider
        self._finish_busy()
        self._debounce.start()

    def _depends(self):
        """a slider that has nothing to work on yet is greyed out instead of silently doing nothing"""
        u = self.ui_vals
        for name in ('ha_span', 'ha_cut'):
            self.f_rows[name].setEnabled(self._view() in ('ha', 'rgb') or any(u.get(k) for k in ('ha_gain', 'ha_hue', 'rgb_gain', 'rgb_sat')))
        self.f_rows['soft_edge'].setEnabled(bool(u.get('soft')))
        for name, why in (('ha_span', tr('Kéo một thanh Ha hoặc RGB trước')), ('ha_cut', tr('Kéo một thanh Ha hoặc RGB trước')), ('soft_edge', tr('Kéo Độ mềm chi tiết trước'))):
            self.f_rows[name].set_why('' if self.f_rows[name].isEnabled() else why)
        self._mark_layers()

    def _alone(self):
        return self.f_show.checkedId() == 1

    def _view(self):
        """what the picture shows: the whole picture, or the chosen layer alone when asked for"""
        i = max(0, self.f_view.checkedId())
        if self.VIEWS[i] == 'sky' and self.f_mask.isChecked() and not self.f_mask.isHidden():
            return 'mask'
        return self.VIEWS[i if self._alone() and i != AREA_LAYER else 0]

    def _set_view(self, idx):
        if self._land() == 'mw_layers':
            self._show_region(self.land['mw_layers'])
        if not self._land():
            self._show_rows()
            self.f_scroll.verticalScrollBar().setValue(0)
            self._depends()
        self._finish_busy()
        self._request_preview()

    def _set_mode(self, idx):
        self._show_rows()

    def _show_rows(self):
        """the rows of the chosen layer; the rarer ones only in 'Đủ', and never one the chosen look does not read"""
        i = max(0, self.f_view.checkedId())
        full, clean = self.f_mode.checkedId() == 1, self.ui_vals.get('look') == 'clean'
        # with the sky held at a fixed brightness a stronger stretch darkens the object: the opposite of what the name says
        pinned = bool((self.ui_vals.get('_rest') or {}).get('sky_target')) and self.f_rows['neb_k'].is_default()
        rare = {s[0] for s in SLIDERS if s[5]}
        groups = LAYERS[i][2]
        for g, keys in GROUPS.items():
            here = g in groups
            shut = i == 0 and self._fold_key(g) in self._folded
            shown = [k for k in keys if here and (full or k not in rare) and not (clean and k in cleanlook.UNUSED)
                     and (clean or k not in ('obj_faint', 'obj_edge'))
                     and not (k == 'neb_k' and pinned)]
            for k in keys:
                self.f_rows[k].setVisible(k in shown and not shut)
            for n, w in enumerate(self.f_heads[g]):      # one group needs no name, the layer button above says it; its button does
                w.setVisible(bool(shown) and (i == 0 or g in AUTO['finish']) and not (shut and n))
        self._mark_folds()
        self.f_flatten.setVisible(tr('Nền trời') in groups and full)
        self.f_mask.setVisible(tr('Nền trời') in groups and clean)
        self.f_pick.setVisible(not self.f_rows['temp'].isHidden())
        self.f_curve.setVisible(i == 0)
        self.f_curve.body.setVisible('curve' not in self._folded)
        self.f_show_box.setVisible(0 < i != AREA_LAYER)
        self.f_area.setVisible(i == AREA_LAYER)
        dimmed = LAYERS[i][1] == 'sky' and self._alone() and not self.f_mask.isChecked()
        self.f_view_hint.setText(tr('Vật được làm tối cho dễ nhìn nền.') if dimmed else self.VIEW_HINT[i])
        self.f_view_hint.setVisible(i > 0 and bool(self.f_view_hint.text()))

    @staticmethod
    def _fold_key(g):
        """a group as it is remembered: by its first slider, whatever language its name is in"""
        return GROUPS[g][0] if g in GROUPS else g

    def _fold_group(self, g):
        self._folded ^= {self._fold_key(g)}
        settings().setValue('finish_folded', sorted(self._folded))
        self._show_rows()

    def _mark_folds(self):
        first = self.f_view.checkedId() <= 0
        for g, head in self.f_folds.items():
            moved = bool(self.ui_vals.get('curve')) if g == 'curve' else bool(self.ui_vals.get('hsl')) if g == tr('Màu từng dải') else \
                any(not self.f_rows[k].is_default() for k in GROUPS[g])
            head.show_as(self._fold_key(g) in self._folded, moved, not first)

    def _mark_layers(self):
        """a dot on every layer that has been adjusted: its sliders are out of sight when another one is chosen"""
        for b, (name, view, groups) in zip(self.f_view.buttons(), LAYERS):
            on = any(not self.f_rows[k].is_default() for g in groups if g not in (tr('Màu từng dải'), tr('Tách Ha')) for k in GROUPS[g])
            on = on or (tr('Màu từng dải') in groups and bool(self.ui_vals.get('hsl') or self.ui_vals.get('curve')))
            on = on or (view == 'area' and any(areas.moved(a) for a in self._areas()))
            b.setText(f'{name} •' if on else name)
            b.setAccessibleName(tr('Lớp {name}').format(name=name) + (tr(', đã chỉnh') if on else ''))
        self._mark_folds()

    def _band_changed(self, band):
        vals = (self.ui_vals.get('hsl') or {}).get(band, [0.0, 0.0, 0.0])
        for k, x in zip(('hsl_h', 'hsl_s', 'hsl_l'), vals):
            self.f_rows[k].set_value(x)
            self.f_rows[k].set_default(0.0)
        self.f_band_name.setText(tr('Đang chọn: {p0}. {p1}').format(p0=self.f_bands.name(band), p1=self.BAND_HINT[band]))

    def _slider_changed(self, key, val):
        if not self._mine():
            return
        moving = self._land() == 'timelapse_finish' and key in timelapse.GRADE_KEYS and bool(self.ui_vals.get('keyframes'))
        if moving:
            self._tl_stop_play()                 # one drag belongs to one frame
        self._before_edit((key, self._tl_frame() if moving else self.a_list.currentRow() if key.startswith('area_') else self.f_bands.current))
        if key in ('hsl_h', 'hsl_s', 'hsl_l'):
            band = self.f_bands.current
            hsl = self.ui_vals.setdefault('hsl', {})
            cur = hsl.setdefault(band, [0.0, 0.0, 0.0])
            cur[('hsl_h', 'hsl_s', 'hsl_l').index(key)] = val
            if not any(cur):
                hsl.pop(band)
            self.f_bands.set_edited(hsl.keys())
            val = None
        elif key.startswith('area_'):
            self._area_slid(key[5:], val)
        else:
            if moving:
                self.ui_vals['keyframes'] = timelapse.edit_keyframe(self.ui_vals, self._tl_frame(), key, val,
                                                                    self.tl_slider.maximum() + 1)
            self.ui_vals[key] = val
        if not self._land():
            self._depends()
        elif self._land() == 'mw_layers':
            self._show_region(self.land['mw_layers'])
        elif self._land() == 'trails_finish':
            self._show_look(self.land['trails_finish'])
            self._show_trail_group(self.land['trails_finish'])
        elif self._land() == 'timelapse_finish':
            if moving:
                self._tl_sync_rows()             # after playing, the other sliders still show the frame it started from
            self._show_tl_group(self.land['timelapse_finish'])
            self._refresh_tl_ui()
        self._finish_busy()
        row, now = (self.land[self._land()].rows if self._land() else {**self.f_rows, **self.a_rows}).get(key), time.monotonic()
        held = hasattr(row, 'sl') and row.sl.isSliderDown()
        self._dragged = self._dragged or held
        self._moving = held or now - self._moved_at < 0.3        # wheel and arrow keys: one move soon after another
        self._moved_at = now
        if not self._debounce.isActive():
            self._debounce.start()

    # ---------- the curve (gui/curve.py), and the picker of a neutral point
    def _curve_box(self, parts=False, fold=False):
        w = CurveBox(parts, fold)
        w.changed.connect(self._curve_changed)
        w.let_go.connect(self._slider_released)
        return w

    def _curve_changed(self, key, curve):
        if not self._mine():
            return
        self._before_edit(key)
        self.ui_vals[key] = curve
        q = self.land.get(self._land())
        if q is None:
            self._mark_layers()
        else:
            {'mw_layers': self._show_region, 'trails_finish': self._show_trail_group, 'timelapse_finish': self._show_tl_group}[self._land()](q)
        self._finish_busy()
        self._dragged = self._moving = True
        if not self._debounce.isActive():
            self._debounce.start()

    def _pick_button(self):
        b = QPushButton(tr('Chấm điểm trung tính'))
        b.setObjectName('small')
        b.setCheckable(True)
        b.setToolTip(tr('Bấm chỗ đáng ra màu xám hoặc trắng (đá, mây, tuyết) để hết ám màu'))
        b.clicked.connect(self._start_pick)
        return b

    def _pick_btn(self):
        q = self.land.get(self._land())
        return q.pick if q else self.f_pick

    def _start_pick(self, on):
        prev = self.preview.prev if self.preview else None
        ready = self._mine() and prev is not None and getattr(self, '_last_final', None) is not None
        if on and not ready:
            self._pick_btn().setChecked(False)
            return self._finish_note(tr('Ảnh xem trước chưa mở xong, chờ chút rồi bấm lại.'))
        if on:
            self.end_area(True)
            self.end_crop(False)
            self.end_dust(False)
            self._tl_stop_play()
        self.viewer.set_pick(on)
        self._finish_note(tr('Bấm chỗ đáng ra màu xám hoặc trắng. Esc để thôi.') if on else '')

    def end_pick(self):
        if getattr(self, 'viewer', None) is None:
            return
        if self.viewer.pick:
            self.viewer.set_pick(False)
        for b in (self.f_pick, *(q.pick for q in self.land.values() if q.pick)):
            b.setChecked(False)

    def _picked(self, at):
        """at: where on the picture shown, as fractions; None = Esc"""
        self.end_pick()
        prev = self.preview.prev if self.preview else None
        raw = (getattr(prev, 'tap', None) or {}).get('raw')
        if at is None or raw is None or not self._mine():
            return self._finish_note('')
        l, t, r, b = (0, 0, 0, 0) if self._windowed() else self.crop_cut or (0, 0, 0, 0)
        h, w = raw.shape[:2]
        x, y = int((l + at[0] * (1 - l - r)) * w), int((t + at[1] * (1 - t - b)) * h)
        k = max(1, round(5 * w / prev._crop(prev.full).shape[1])) if hasattr(prev, 'full') else 5
        rgb = np.median(raw[max(0, y - k):y + k + 1, max(0, x - k):x + k + 1].reshape(-1, 3), 0)
        got = curves.white_point(rgb, 'land' if self._land() else 'deep')
        if got is None:
            return self._finish_note(tr('Chỗ này tối quá, chọn chỗ sáng hơn.'))
        temp, tint, reached = got
        self._settle.stop()                              # a step of its own for undo
        self._before_edit('pick')
        self._settle.stop()
        new = {**self.ui_vals, 'temp': round(temp, 4), 'tint_gm': round(tint, 4)}
        if self._land() == 'timelapse_finish' and new.get('keyframes'):
            for key in ('temp', 'tint_gm'):
                new['keyframes'] = timelapse.edit_keyframe(new, self._tl_frame(), key, new[key], self.tl_slider.maximum() + 1)
        (self._set_land_ui if self._land() else self._set_ui)(new)
        self._auto_note = (tr('Đã cân. Ctrl+Z để trở lại.') if reached else
                           tr('Chỗ này ám màu mạnh quá, chọn chỗ khác.'))
        self._finish_busy()
        self._debounce.start()

    def _slider_released(self):
        """let go: the fine picture at once"""
        if self._dragged:
            self._dragged = self._moving = False
            self._debounce.stop()
            self._request_preview()

    def _debounced(self):
        live, self._moving = self._moving, False
        self._request_preview(live)

    def _request_preview(self, live=False):
        """live: a slider is moving, so a quick smaller picture first"""
        if not self.preview or self.preview.prev is None:
            return
        if self.preview.stage in LAND:
            req = dict(self.ui_vals)
            if self.preview.stage == 'timelapse_finish':
                req.update(_frame=self._tl_frame(), _aspect=self.vid_aspect, _crop=self.crop_cut)
                self._band_note()
            if self._area:
                req['_whole'] = True
            view = 'final' if self._area else self._land_view()
        else:
            req, view = params_from_ui(self.ui_vals), self._view()
        if self.rail.current == 6:                       # the whole picture, whatever is looked at on the finish page
            if not self._export_live:
                return
            view, live = 'final', False
            if self._last_final is not None and self._last_view == 'final':
                self._export_drawn()
                if self.preview.drawn == req:            # drawn there already: at once, a large one takes seconds
                    return
            else:
                self._show(None, tr('Đang dựng ảnh xem thử…'))
        self.preview.request(req, view, live)

    def _band_note(self):
        """the first picture that needs the Milky Way takes a while: say what for"""
        prev = self.preview.prev if self.preview else None
        if self._land() != 'timelapse_finish' or prev is None or prev.band(False) is not None:
            return False
        wanted = prev.wants_band(self.ui_vals) or not self._area and self._land_view() == 'mw'
        if wanted:
            self._finish_note(tr('Đang tìm Dải Ngân Hà, lần đầu khoảng nửa phút…'))
        return wanted

    def _preview_ready(self, final, shown, ms):
        self._last_final, self._last_view = final, shown
        if self.rail.current == 6 and shown == 'final':
            self._export_drawn()
        if self.rail.current != 5:                       # finished after the user moved on; step 6 asks again when opened
            return
        self._show_final()
        q = self.land.get(self._land())
        box = q.curve if q else self.f_curve
        if box is not None and self.preview and self.preview.prev is not None:
            box.set_hists((self.preview.prev.tap or {}).get('hist'))
        view = q.view if q else self.f_view
        # what was drawn, not what is ticked now
        vi = ([x[1] for x in REGION_VIEWS] if q and q.solo else ('final', 'line', 'mw') if q else self.VIEWS).index('sky' if shown == 'mask' else shown)
        if q and q.solo:
            self._show_region(q)
        what = tr('Xem trước') if vi == 0 else tr('Vùng {p0}').format(p0=REGION_SLIDERS[vi][0]) if q and q.solo else view.button(vi).text() if q else tr('Lớp {p0}').format(p0=LAYERS[vi][0])
        self.v_caption.setText(what)               # that it is a small one is said beside 'Lưu và xuất'
        note, self._auto_note = getattr(self, '_auto_note', ''), ''
        if note or not self._band_note():
            self._finish_note(note or (tr('Đang chạy, xong mới xuất được.') if self.proc else
                                       tr('Đây là bản thu nhỏ. Bấm "Lưu và xuất" để làm trên ảnh gốc.')))

    def _show_final(self, keep_view=True):
        """the last preview: dust removed before crop, or whole while cropping / placing dust circles"""
        final = self._last_final
        spots = self.viewer.dust if self.viewer.dust is not None else self.dust_spots
        if spots:
            final = remove_dust(final, spots)
        a = self._area
        editing = self.viewer.crop is not None or self.viewer.dust is not None or a is not None and (a.open or a.kind == 'object')
        part = self._windowed()
        cut = None if editing or part else self.crop_cut
        prev = self.preview.prev if self.preview else None
        draft = prev is not None and part is None and final.shape[1] < prev._crop(prev.full).shape[1]
        before = getattr(self, '_before', None)
        if part and before is not None:
            x, y, w, h = part
            before = self._cut(before, [x, y, 1 - x - w, 1 - y - h])
        self.viewer.set_images(self._area_picture(self._cut(to_qimage(final), cut)), self._cut(before, cut), keep_view,
                               unit=self._preview_unit(final), draft=draft)
        self.viewer.set_split(self.b_split.isChecked() and not editing)
        if cut:
            x0, y0, x1, y1 = crop_box(final.shape[1], final.shape[0], cut)
            final = final[y0:y1, x0:x1]
        self.hist.set_image(final)
        self.b_crop.setEnabled(self._has(self._export_stage()) and not part)
        self.b_dust.setEnabled(self._has('export'))
        self._sync_view_bars()
        if self._land() == 'timelapse_finish':
            self._tl_track_note()
            self._refresh_tl_ui()
        if a is not None and not a.open and (a.kind == 'object' or self.preview is not None and self.preview.drawn.get('_whole')):
            a.open = True                            # the whole photo has come: the brush goes on it
            self._show_final(keep_view=False)
            self._area_open()

    # ---------- crop: parts cut from each side [left, top, right, bottom], kept as a parameter of 'export'
    def _saved_crop(self):
        try:
            est = self._export_stage()
            c = self.proj.data['pipeline'][self.proj.index_of(est)].get('params', {}).get('crop')
        except (AttributeError, KeyError):
            return None
        return [float(x) for x in c] if c else None

    def _cut(self, img, cut=...):
        cut = self.crop_cut if cut is ... else cut
        if img is None or not cut:
            return img
        x0, y0, x1, y1 = crop_box(img.width(), img.height(), cut)
        return img.copy(x0, y0, x1 - x0, y1 - y0)

    def _crop_tools(self):
        box = QWidget()
        h = QHBoxLayout(box)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(8)
        self.c_size = label('', 'caption')
        h.addWidget(self.c_size, 1)
        self.c_ratio = QComboBox()
        self.c_ratio.setAccessibleName(tr('Tỉ lệ khung cắt'))
        for name, r in CROP_RATIOS:
            self.c_ratio.addItem(name, r)
        self.c_ratio.currentIndexChanged.connect(lambda _: self._crop_ratio_changed())
        h.addWidget(self.c_ratio)
        b = QPushButton(tr('Toàn ảnh'))
        b.setToolTip(tr('Bỏ cắt: khung trùm hết ảnh'))
        b.clicked.connect(self._crop_whole)
        h.addWidget(b)
        self.b_crop_fill = QPushButton(tr('Không viền'))
        self.b_crop_fill.setToolTip(tr('Khung lớn nhất không có góc trống'))
        self.b_crop_fill.clicked.connect(lambda: self._crop_filled())
        h.addWidget(self.b_crop_fill)
        b = QPushButton(tr('Huỷ'))
        b.setToolTip('Esc')
        b.clicked.connect(lambda: self.end_crop(False))
        h.addWidget(b)
        self.b_crop_ok = QPushButton(tr('Áp dụng'))
        self.b_crop_ok.setToolTip('Enter')
        self.b_crop_ok.setStyleSheet(f"background:{C['accent.fill']}")      # the bar around it paints its buttons its own colour
        self.b_crop_ok.clicked.connect(lambda: self.end_crop(True))
        h.addWidget(self.b_crop_ok)
        self.viewer.crop_changed.connect(self._crop_moved)
        self.viewer.crop_done.connect(self.end_crop)
        return box

    def start_crop(self):
        if self.viewer.crop is None and self._framing_shown():
            self.c_ratio.blockSignals(True)
            self.c_ratio.setCurrentIndex(0)
            self.c_ratio.blockSignals(False)
            if self._start_frame_crop():
                self._crop_moved()
                self._crop_mode(True)
            return
        if (self.rail.current != 5 or getattr(self, '_last_final', None) is None
                or self.viewer.crop is not None or self.viewer.dust is not None or self._area or not self._mine() or self._windowed()):
            return
        self.end_pick()
        l, t, r, b = self.crop_cut or (0, 0, 0, 0)
        self.c_ratio.blockSignals(True)
        self.c_ratio.setCurrentIndex(0)
        self.c_ratio.blockSignals(False)
        self.viewer.begin_crop(QRectF(l, t, 1 - l - r, 1 - t - b))
        self._show_final(keep_view=False)
        self._crop_moved()
        self._crop_mode(True)

    def end_crop(self, keep):
        if getattr(self, 'viewer', None) is None or self.viewer.crop is None:
            return
        if self._wide is not None:
            return self._end_frame_crop(keep)
        c = self.viewer.crop
        self.viewer.end_crop()
        self._crop_mode(False)
        if keep and self._mine():
            cut = [round(min(max(x, 0.0), 1.0), 5) for x in (c.left(), c.top(), 1 - c.right(), 1 - c.bottom())]
            cut = cut if any(x >= 0.0005 for x in cut) else None
            if cut != self.crop_cut:
                self._settle.stop()                  # a step of its own
                self._before_edit('crop')
                self._settle.stop()
                self.crop_cut = cut
        if getattr(self, '_last_final', None) is not None and self.rail.current == 5:
            self._show_final(keep_view=False)

    def _crop_mode(self, on):
        for w in self._view_tools:
            w.setVisible(not on)
        self.b_crop.setVisible(not on and (self.rail.current == 5 or self._framing_shown()))
        self.b_crop_fill.setVisible(self._wide is not None)
        self.b_dust.setVisible(not on and self.rail.current == 5)
        self.crop_bar.setVisible(on)
        self._show_next()

    def _crop_ratio_changed(self):
        r = self.c_ratio.currentData()
        img = self.viewer.after
        self.viewer.set_crop_ratio(img.width() / img.height() if r == 'same' and img is not None else r)

    def _crop_whole(self):
        self.viewer.set_crop(QRectF(0, 0, 1, 1))
        self._crop_ratio_changed()

    def _crop_moved(self):
        """the size in pixels of the exported picture"""
        img, c = self.viewer.after, self.viewer.crop
        if img is None or c is None:
            return
        if self._wide is not None:
            return self.c_size.setText(self._frame_crop_size(c))
        u = self.viewer.unit or 1.0
        self.c_size.setText(f'{round(c.width() * img.width() / u)} × {round(c.height() * img.height() / u)}')

    def _preview_unit(self, a):
        """size of this preview against the full picture, for the % under the picture"""
        prev = self.preview.prev if self.preview else None
        part = self._windowed()
        if part:
            return a.shape[1] / (part[2] * prev.full_shape[1])
        return prev.scale * a.shape[1] / prev._crop(prev.full).shape[1] if prev is not None else None

    def _stop_preview(self):
        t, self.preview = self.preview, None
        self._busy.stop()
        if t is None:
            return
        self._auto_job, self._auto_note = None, ''
        for sig in (t.loaded, t.ready, t.failed, t.tuned):        # a picture finished late must not land in the next project
            sig.disconnect()
        t.stop()
        if not t.wait(3000):                             # still rendering: keep the object until the thread has ended
            self._workers.append(t)
            t.finished.connect(lambda: self._workers.remove(t) if t in self._workers else None)

    def apply_finish(self):
        if not self.proj or self.proc:
            return
        self.end_area(True)
        self.end_crop(True)                         # what is seen is what is exported
        self.end_dust(True)
        self.start_run()                            # stores the sliders first; from any other page the saved ones are used

    def view_actual(self):
        if self.viewer.crop is not None or self.viewer.dust is not None or self._area:       # the frame and the circles belong to the picture shown
            return self.viewer.actual_size()
        if self.rail.current == 2 and self.viewer.unit and self._framing_shown():         # one pixel of the panorama for one on screen
            return self.viewer.look_closer(1 / self.viewer.unit)
        if self.rail.current == 6 and self._export_live:                     # no file has these edits yet: the small copy stays
            self._caption(tr('Xem thử, bản thu nhỏ'))
        elif self.rail.current in (5, 6) and self.proj:
            d = self._stage_dir(self._finish_stage())
            img, when = None, tr('lần xuất gần nhất')
            if self.rail.current == 5 and d and (d / 'finish.tif').exists():
                from ...imageio import read_tif16
                arr = read_tif16(d / 'finish.tif')
                crop = [s.get('params', {}) for s in self.proj.data['pipeline'] if s['stage'] == 'crop']
                if self.dust_spots:
                    for c in crop:                      # spots are placed on the picture these steps leave
                        arr = crop_frac(arr, **{k: c.get(k, 0) for k in ('top', 'bottom', 'left', 'right')})
                    arr, crop = remove_dust(arr, self.dust_spots), [] if not crop else None
                img = to_qimage(arr)
                img = self._cut(img) if crop == [] else img
                when += tr(', chưa cắt viền') if crop else ''
            else:
                img = next((load_qimage(f) for f in self._outputs() if f.endswith('.jpg') and not f.endswith('_preview.jpg')), None)
            if img is not None:
                self.b_split.setChecked(False)
                self.viewer.set_images(img, None, unit=1.0)
                self.v_caption.setText(tr('Ảnh đầy đủ {p0}×{p1} ({when})').format(p0=img.width(), p1=img.height(), when=when)
                                       + (tr(', chưa có chỉnh sửa mới') if self.rail.current == 5 and self._edited() else ''))
                self._sync_view_bars()
        self.viewer.actual_size()

    def create_timelapse_from_trails(self):
        """Create a sibling timelapse project pointing at the exact same source frames as this star trails project."""
        if not self.proj or not self._has('star_trails'):
            return
        from PyQt6.QtWidgets import QFileDialog
        src = next(s.get('params', {}) for s in self.proj.data['pipeline'] if s['stage'] == 'star_trails')
        default_dir = self.proj.root.parent / f'{self.proj.root.name}_timelapse'
        d = QFileDialog.getExistingDirectory(self, tr('Chọn nơi lưu dự án Timelapse'), str(self.proj.root.parent))
        if not d:
            return
        dest = Path(d)
        if dest == self.proj.root or dest == self.proj.root.parent:
            dest = default_dir
        v = 2
        while (dest / 'project.json').exists():
            dest = Path(f'{dest}_{v}') if v == 2 else Path(str(default_dir) + f'_{v}')
            v += 1
        pl = presets.template('timelapse', lights=src.get('lights', []), darks=src.get('darks'),
                              flats=src.get('flats'), skip=src.get('skip'))
        pl[-1]['params']['name'] = dest.name
        Project.create(dest, dest.name, pl)
        self.open_project(str(dest))
        self.rail.select(3)
