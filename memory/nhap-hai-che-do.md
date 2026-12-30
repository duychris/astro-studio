---
name: nhap-hai-che-do
description: Màn Nhập có sáu mục tiêu; Pano và Mosaic chung một mục, Ngân Hà là mục riêng; bên dưới vẫn là hai đường Stack và Mở ảnh
metadata:
  node_type: memory
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-30
  originSessionId: bee53b74-dd95-4edb-9066-982d737bd0c3
  modified: 2026-12-18T15:32:51.882Z
---

Màn Nhập hiện **sáu mục tiêu**: Deep-sky, Ngân Hà, Pano / Mosaic, Vệt sao, Timelapse, Ảnh đã stack. App tự đoán sau khi quét,
người dùng đổi được, và chọn được nơi lưu dự án. Đây chỉ là lớp vỏ: mục cuối đi đường **Mở ảnh**, các mục kia đi đường **Stack** dưới đây.

**Đừng gộp Ngân Hà với Pano** (chủ dự án, 2026-12-24): "Ngân hà là stack, pano là ghép khung". Ô "Giữ tiền cảnh" chỉ thuộc mục Ngân Hà.
**Pano và Mosaic chung một mục** (chủ dự án, 2026-12-24: "Pano/Mosaic có thể gộp chung 1 menu đc ko?", rồi "Làm luôn"): cả hai là ghép khung. Bên trong có hai lựa chọn Pano Ngân Hà và Mosaic deep-sky; cách xử lý vẫn riêng.
Phần tạo dự án không đổi, `gate/gui_dot4_import.py` so 32 tình huống với trang Nhập cũ.

**App phải tự tách bộ ảnh** (chủ dự án, 2026-12-30: "yêu cầu app phải detect đựa bộ ảnh (nhóm theo thông số, thời gian hoặc các điều kiện liên quan) để tránh 1 folder thẻ nhớ có nhiều files"). `scan.takes()` tách theo máy, tiêu cự, giờ phơi, ISO, giờ chụp, lúc xoay máy. Từ 5 tấm là một bộ. Pano không được xé; ống dài cùng một vùng trời nhiều đêm thì gộp.
**Dark lẫn trong thư mục:** app soi từng tấm (`camera.capped`), chỉ dùng dark cùng giờ phơi và ISO với lượt đang chọn. Ảnh đen mà có sao thì không phải dark (`CHI_6124`). Người dùng đổi loại được ở màn chọn lượt.

**Khung giữa là lưới ảnh kiểu Lightroom** (chủ dự án, 2026-12-30: "Hiện ở khung preview luôn cho rộng - giống lightroom ấy", rồi "3 option như mày kia là ok đấy"): Tất cả, Đang dùng, Nên xem lại. App chỉ báo tấm nghi lỗi, người dùng tự bỏ.
**Dark và flat phải thấy ngay trên trang**, đừng giấu trong Chi tiết (chủ dự án, 2026-12-30: "Không thấy phần chọn dark à?"). Nằm ở `gui/pages/calib.py`.

Yêu cầu gốc (2026-12-18): màn Nhập có hai dạng, **Mở ảnh** (một file) và **Stack** (thư mục ảnh thô).
Mở ảnh nhận FITS, TIFF và một file RAW đơn. Bước `load` đổi RAW/TIFF sang FITS 32-bit: RAW qua `raw.py` và `debayer.py`, TIFF đọc bằng Python. TIFF và FITS 32-bit integer của DSS chia theo cả thang số nguyên, không phải 65535. RAW đơn tự bật San nền như máy ảnh không có flat.

**Why:** chủ dự án quét thư mục Downloads có `result (1).fit` (stack của Siril) mà app báo không thấy gì. Bộ quét Stack
cố ý bỏ file có tên chứa stack / master / result / final để ảnh kết quả không bị lẫn vào light.

**How to apply:** Mở ảnh dùng `scan.open_image` + mẫu `presets.template('linear')`, bắt đầu từ bước `load`, không san
nền tự động (xem [[san-nen-tu-dong]]). Ảnh đã stack nhận theo tên hoặc header (STACKCNT/NCOMBINE, hay 3 kênh màu: frame
thô chỉ có 1 kênh). Ảnh không ghi tiêu cự/toạ độ thì bước Định vị sao cần người dùng nhập đối tượng. Liên quan [[camera-first]].

Chọn từ hai FITS trở lên trong Mở ảnh (hoặc "Thêm ảnh để ghép…") thì ghép theo plate solve: mẫu
`presets.template('stacks', align='wcs')`. Không thêm chế độ thứ ba (gộp tính năng 3 vào main, 2026-12-18).
Xem [[ghep-stack-khac-may]].
