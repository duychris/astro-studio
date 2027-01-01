---
name: quang-sao-va-bui-khong-phai-nhieu
description: "Bước Hoàn thiện DSO từng xoá quầng sao (kính soft filter) và dải bụi vì đo nhầm cấu trúc thật thành nhiễu; khoá keep_light"
metadata:
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-31
---

Chủ dự án (2026-12-31, ảnh Deneb – Sadr, Sony A7 III 130 mm có kính soft): "vùng sao có soft star filter rất đẹp lại khử mất, nền tối đen mất hết chi tiết".
Quầng của kính soft là chủ ý của người chụp, không phải lỗi để dọn. Ba nguyên nhân, đều ở `cleanlook.py` và `finishing.post`:

1. Nhiễu đo bằng độ tản của cả ảnh. Khung đầy Ngân Hà thì độ tản đó là bụi và mây sao: đo ra lớn gần gấp 4 nhiễu thật, app chỉ nhận 0,3 % khung là đối tượng.
   Nay đo chênh lệch giữa hai điểm cách nhau 24 điểm ảnh (`_grain`).
2. Quầng nằm ở lớp sao, mà lớp sao dùng đường cong yếu hơn trời nhiều lần, lại bị thanh Sao nhỏ nhân 0,45 ngoài lõi: ra cái đĩa xanh có mép.
   Nay tách phần rộng hơn đĩa sao (`_halo`) và kéo sáng cùng đường cong với nền trời.
3. Phép san nền trong bước Hoàn thiện ăn dải bụi rộng 120 đến 330 điểm ảnh. Nay chỗ có cấu trúc thật thì không san.

Chủ dự án chọn luôn độ sáng nền (2026-12-31, bảng bốn phương án): "Sáng như bước 9", vẫn làm mờ bớt sao nhỏ. `keep_light` vì vậy không trừ mức trời, nền khoảng 56/255.

**Why:** các ảnh dùng để chỉnh kiểu Nền tối trước đây (M42, M31) đều có trời trống quanh vật, nên lỗi không lộ.

**How to apply:** thử kiểu ảnh DSO bằng cả một khung đầy Ngân Hà, không chỉ ảnh có trời trống. Đo tương phản theo từng cỡ cấu trúc, cũ và mới.
Nền sáng làm lộ màu dư của nền: M42 không flat, gỡ nền mặc định từng ra tâm xanh lá rõ (nay có `flatten_bg.lens`, xem [[go-nen-tu-viet]]). So M42 thì dùng `M42_A7_050_het_xanh` (bản đã duyệt), không dùng `M42_A7_050`.
Khoá `keep_light` chỉ dự án mới có, hoặc khi bấm "Về mặc định". Gate: `keeplight_synthetic`.
App điện thoại có bản riêng (`calm = 2`, `sky_shown` trong `Core/clean.cpp`, `Project.kept`), xem [[ngang-ban-dien-thoai]]. Liên quan [[vong-tron-quanh-sao]], [[gu-anh-cua-chu-du-an]], [[ket-qua-trung-tinh]].
