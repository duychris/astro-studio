---
name: mask-ngan-ha
description: "Mask vùng Ngân Hà phải tan dần thật rộng, chủ dự án chê viền cứng hai lần; chỉ giáp đất mới sát mép"
metadata:
  type: feedback
  status: active
  agent: Claude
  last_verified: 2026-12-24
---

Chủ dự án (2026-12-24): "mask ngân hà app đang tự làm bị cứng viền - nếu AI ko làm tốt thì đẩy feather mạnh ở viền mask", xem bản đầu xong lại bảo "Tao muốn feather mạnh hơn, mềm hơn nữa".

**Why:** kéo thanh Ngân Hà mà thấy đường viền trên trời là ảnh trông giả.

**How to apply:**
- `mwlayers._feather`: độ mềm bằng 0,95 lần nửa bề dày dải, rồi chia cho mức quanh đó để lõi hẹp vẫn đủ 1 (không chia thì lõi D4 chỉ còn 0,37). Rộng hơn thì loang xuống chân trời, mây ở đó bị nhuộm màu. Chỗ giáp đất giữ sát mép.
- Mask cũ có quầng đỏ trên trời trống: làm mềm không chữa được, phải vẽ lại theo ánh sáng dư rồi mới làm mềm.
- Hai mask: `band` (mềm) cho thanh trượt, `where` (cứng) để đo. Dùng nhầm `band` để đo thì nền trời lẫn ánh Ngân Hà.
- AI (SAM) không khoanh được dải Ngân Hà. Xem [[ai-tai-them]].
