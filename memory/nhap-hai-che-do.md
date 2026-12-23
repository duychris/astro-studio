---
name: nhap-hai-che-do
description: Màn Nhập có bốn mục tiêu (Deep-sky, Ngân Hà & Pano, Vệt sao, Ảnh đã stack); bên dưới vẫn là hai đường Stack và Mở ảnh
metadata:
  node_type: memory
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-23
  originSessionId: bee53b74-dd95-4edb-9066-982d737bd0c3
  modified: 2026-12-18T15:32:51.882Z
---

Từ 2026-12-23 (chủ dự án duyệt) màn Nhập hiện **bốn mục tiêu**: Deep-sky, Ngân Hà & Pano, Vệt sao, Ảnh đã stack. App tự đoán sau khi quét,
người dùng đổi được, và chọn được nơi lưu dự án. Đây chỉ là lớp vỏ: ba mục đầu đi đường **Stack**, mục cuối đi đường **Mở ảnh** dưới đây.
Phần tạo dự án không đổi, `gate/gui_dot4_import.py` so 22 tình huống.

Yêu cầu gốc (2026-12-18): màn Nhập có hai dạng, **Mở ảnh** (một file) và **Stack** (thư mục ảnh thô).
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
