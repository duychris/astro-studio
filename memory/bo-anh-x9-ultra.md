---
name: bo-anh-x9-ultra
description: "Bộ RAW điện thoại OPPO Find X9 Ultra (13-14/05/2026) để thử app: nằm ở đâu, loạt nào dùng cho việc gì, tấm nào hỏng"
metadata:
  type: reference
  status: active
  agent: Claude
  last_verified: 2026-12-30
---

`C:\Users\admin\Downloads\X9 Ultra 2026-05\` (giải nén từ `Photos-1-001.zip`, zip vẫn còn). Chủ dự án tự chụp, đồi chè có cây khô và lều.
Camera chính 23 mm (7,73 mm thật), f/1.5, 30 s, DNG Bayer 4080 x 3064. Không có dark, flat.

| Thư mục | Số tấm | Kiểu chụp, dùng cho |
|---|---|---|
| `burst_20260513_225730` | 101, ISO 3200, ngang | **tripod, có cây khô**: bộ thử tách cây; vệt sao, timelapse |
| `burst_20260514_000844` | 169, ISO 5000, dọc | tripod, cùng cái cây, máy cầm dọc |
| `burst_20260514_022252` | 92, ISO 3200, ngang | gần như chỉ có trời; sao trôi dưới 1 điểm ảnh mỗi tấm (tripod phải khoảng 6), trông như có tracker |
| `dng_le`, `jpg`, `video` | 44, 51, 7 | hoàng hôn, trăng lưỡi liềm, tele 20,1 mm, ảnh hậu trường |

Tấm có ánh sáng lạ (chủ yếu đèn pin rọi), đo trên ảnh xem trước:
- 22:57: 014, 021, 023, 032, 035 đến 041, 049, 050, 052, 053, 055, 056, 099. Bỏ hết còn 83 tấm.
- 00:08: 028, 042, 052, 064, 092, 127, 138, 139, 140, 158, 159, 166, 167, 168.

Lọc theo dung lượng file chỉ ra 4 tấm, sót gần hết: phải so độ sáng từng vùng với các tấm lân cận.

DNG của máy này có hai JPEG: ảnh chụp thật (thumbnail nằm trong phần đầu, tự ghi hướng máy) và ảnh phụ HDR đứng ngay sau. Ở ống tele ảnh phụ còn dài hơn ảnh thật, nên không chọn theo độ dài được.
Cỡ điểm ảnh đo theo sao: 2,69 µm, chỉ đúng cho camera chính ở 4080 x 3064. **Đừng thêm vào `PIXEL_UM`**: bảng tra theo tên máy, mà tele 20,1 mm và RAW 8160 x 6120 cùng tên lại khác cỡ. EXIF ghi 23 mm tương đương cũng lệch 6 %.

Tô đất cho cái cây ở bộ 00:08 thì tô sát tán (dư khoảng 28 điểm ảnh ở cỡ gốc). Tô rộng tới gần lõi Ngân Hà thì `seethrough.through` tưởng một mảng trời là đất đặc, ảnh ra có mảng nhẵn không sao cạnh ngọn cây (2026-12-30).

**How to apply:** cần thử RAW điện thoại, bộ dài hoặc máy cầm dọc thì lấy ở đây, chỉ đọc. Máy ảnh vẫn là luồng chính: xem [[camera-first]], [[local-files-first]].
