---
name: san-nen-tu-dong
description: "San nền (flatten_bg) tự bật cho dự án máy ảnh không có flat"
metadata:
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-18
---

Chủ dự án chọn "Tự bật" (2026-12-18). Dự án máy ảnh không có flat: tự bật. Có flat, Dwarf, Seestar, hoặc FITS nạp sẵn: tắt. Có công tắc ở trang Màu & nền.

**Why:** Orion chụp Sony A7 không có flat bị tối góc và loang nâu/xanh; gỡ nền bậc thấp không đủ.

**How to apply:** logic ở `presets.set_flatten`. Khi bật phải kèm `FLAT_SKY_FINISH`, vì nền đã phẳng có nhiễu rất nhỏ, điểm đen thường sẽ cắt thành mảng đen.
Bản đầu loại vùng giữa ảnh khỏi phép khớp nên để lại quầng sáng; nay chỉ loại tối đa 30 % số ô. Tinh vân phủ gần kín khung có thể bị ăn phần mờ.
