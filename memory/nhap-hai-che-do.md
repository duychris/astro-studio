---
name: nhap-hai-che-do
description: Màn Nhập có hai chế độ Mở ảnh (FITS đã stack) và Stack (thư mục ảnh thô)
metadata:
  node_type: memory
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-18
  originSessionId: bee53b74-dd95-4edb-9066-982d737bd0c3
  modified: 2026-12-18T15:32:51.882Z
---

Chủ dự án yêu cầu (2026-12-18): màn Nhập có hai dạng, **Mở ảnh** (một file) và **Stack** (thư mục ảnh thô).
Mở ảnh nhận FITS, TIFF và một file RAW đơn. Bước `load` đổi RAW/TIFF sang FITS 32-bit: RAW qua Siril
(`load` → `save cfa` → `calibrate_single -debayer`, vì siril-cli không có lệnh `debayer`), TIFF đọc bằng Python
(Siril lưu TIFF 8-bit thành FITS 8-bit). TIFF và FITS 32-bit integer của DSS chia theo cả thang số nguyên, không phải 65535. RAW đơn tự bật San nền như máy ảnh không có flat.

**Why:** chủ dự án quét thư mục Downloads có `result (1).fit` (stack của Siril) mà app báo không thấy gì. Bộ quét Stack
cố ý bỏ file có tên chứa stack / master / result / final để ảnh kết quả không bị lẫn vào light.

**How to apply:** Mở ảnh dùng `scan.open_image` + mẫu `presets.template('linear')`, bắt đầu từ bước `load`, không san
nền tự động (xem [[san-nen-tu-dong]]). Ảnh đã stack nhận theo tên hoặc header (STACKCNT/NCOMBINE, hay 3 kênh màu: frame
thô chỉ có 1 kênh). Ảnh không ghi tiêu cự/toạ độ thì bước Định vị sao cần người dùng nhập đối tượng. Liên quan [[camera-first]].

Chọn từ hai FITS trở lên trong Mở ảnh (hoặc "Thêm ảnh để ghép…") thì ghép theo plate solve: mẫu
`presets.template('stacks', align='wcs')`. Không thêm chế độ thứ ba (gộp tính năng 3 vào main, 2026-12-18).
Xem [[ghep-stack-khac-may]].
