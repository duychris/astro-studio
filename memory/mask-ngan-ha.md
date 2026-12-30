---
name: mask-ngan-ha
description: "Mask Ngân Hà phải ôm theo ánh sáng trong ảnh như mask Ha mà mép vẫn mềm; người dùng xem, tô, tẩy được, app tự làm lại mép"
metadata:
  type: feedback
  status: active
  agent: Claude
  last_verified: 2026-12-31
---

Chủ dự án (2026-12-24): "mask ngân hà app đang tự làm bị cứng viền - nếu AI ko làm tốt thì đẩy feather mạnh ở viền mask", xem bản đầu xong lại bảo "Tao muốn feather mạnh hơn, mềm hơn nữa".

2026-12-31, sau khi vùng này lấy theo bản đồ trời: "mask ngân hà chưa thông minh như mask HA", và muốn "hiển thị mask => có thể modify mask - tự tạo lại feather sau khi tẩy".

**Why:** kéo thanh Ngân Hà mà thấy đường viền trên trời là ảnh trông giả.

**How to apply:**
- `mwlayers._feather`: độ mềm bằng 0,95 lần nửa bề dày dải, rồi chia cho mức quanh đó để lõi hẹp vẫn đủ 1 (không chia thì lõi D4 chỉ còn 0,37). Rộng hơn thì loang xuống chân trời, mây ở đó bị nhuộm màu. Chỗ giáp đất giữ sát mép.
- Mask cũ có quầng đỏ trên trời trống: làm mềm không chữa được, phải vẽ lại theo ánh sáng dư rồi mới làm mềm.
- Hai mask: `band` (mềm) cho thanh trượt, `where` (cứng) để đo. Dùng nhầm `band` để đo thì nền trời lẫn ánh Ngân Hà.
- Mềm mà không loang: mask phải đo trong từng ảnh (`skyplates.light_of_band`), bản đồ chỉ cho biết dải nằm đâu. Chỉ dùng bản đồ thì thành một mảng ôm nửa trời.
- Ảnh chỉ được nói về hình cỡ đám mây sao, khe bụi. Phần dư rộng hơn cỡ đó là quầng đèn, sương; cho vào là quầng bị nhận làm Ngân Hà. Sát cành cây và rìa stack cũng không tin số đo.
- Nét người dùng sửa lưu cứng (thêm, bỏ, để nguyên), mép mềm dựng lại từ nét mỗi lần. Lưu mask đã làm mềm thì sửa vài lần là mép nhoè dần.
- AI (SAM) không khoanh được dải Ngân Hà. Xem [[ai-tai-them]].
