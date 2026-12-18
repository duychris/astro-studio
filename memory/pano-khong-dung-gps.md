---
name: pano-khong-dung-gps
description: "Pano Milky Way không dùng GPS trong RAW; ghép bằng plate solve và hiệu giờ chụp giữa các tấm"
metadata:
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-18
---

Tính năng pano Milky Way 2–3 tầng (chưa làm) không đọc GPS trong file RAW và không đòi nơi chụp.

**Why:** chủ dự án nói "Cái vụ GPS ở file RAW bỏ qua đi" (2026-12-18), lúc xem kế hoạch pano ghép trời và mặt đất riêng.

**How to apply:**
- Lớp trời: chiếu mọi tấm theo toạ độ sao (WCS từ plate solve), nên sao tự khớp.
- Lớp mặt đất của mỗi tấm: lấy toạ độ trời của tấm đó, xoay quanh cực trời theo tốc độ sao 15,041°/giờ × (giờ chụp tấm đó − giờ mốc).
  Chỉ cần hiệu giờ giữa các tấm, nên đồng hồ máy có lệch giờ cũng không sao.
- Cho chân trời nằm ngang: ước thiên đỉnh từ chính các tấm (trục quay của đầu pano, phương đứng của ảnh), kèm thanh chỉnh tay.
- Không thêm ô nhập vĩ độ, kinh độ. Luồng chính vẫn là máy ảnh, xem [[camera-first]].
