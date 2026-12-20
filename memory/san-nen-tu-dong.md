---
name: san-nen-tu-dong
description: "San nền (flatten_bg) tự bật cho dự án máy ảnh không có flat"
metadata:
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-20
---

Chủ dự án chọn "Tự bật" (2026-12-18). Dự án máy ảnh không có flat: tự bật. Có flat, Dwarf, Seestar: tắt. Ảnh FITS đã stack mở vào: tự bật nếu chụp bằng máy ảnh (file có ISO) và không ghi đã dùng flat (chủ dự án chốt 2026-12-19, `scan.needs_flatten`). Ghép nhiều stack: vẫn tắt. Có công tắc ở trang Màu & nền.

**Why:** Orion chụp Sony A7 không có flat bị tối góc và loang nâu/xanh; gỡ nền bậc thấp không đủ.

**How to apply:** logic ở `presets.set_flatten`. Khi bật phải kèm `FLAT_SKY_FINISH`, vì nền đã phẳng có nhiễu rất nhỏ, điểm đen thường sẽ cắt thành mảng đen.
Bản đầu loại vùng giữa ảnh khỏi phép khớp nên để lại quầng sáng; nay chỉ loại tối đa 30 % số ô. Tinh vân phủ gần kín khung có thể bị ăn phần mờ.
Góc trời sáng từng bị loại như tinh vân nên hằn sáng thêm. Đừng ép từng góc vào mặt bậc 5: được góc này mất góc kia; phải cho mặt nền mềm hơn (2026-12-20).
