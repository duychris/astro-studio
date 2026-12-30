---
name: dinh-vi-sao
description: "Định vị sao hỏng thì app vẫn phải ra ảnh; cách dò và cách đo"
metadata:
  type: feedback
  status: active
  agent: Claude
  last_verified: 2026-12-30
---

Chủ dự án (2026-12-20): định vị sao lỗi lặp nhiều lần, "không định vị được sao là app chết hẳn".

**Why:** chỉ bước cân màu cần vị trí. Để một bước phụ chặn cả dự án là lỗi thiết kế, sửa từng ca không hết.

**How to apply:**
- Không bước nào được dừng dự án vì thiếu vị trí. Có đường lui: `platesolve.py` → toạ độ `blindsolve.py` đo được → cân màu theo sao trong ảnh.
- Sửa `blindsolve.py` thì chạy `gate/bench_solve.py` trên vài ảnh đã định vị, đừng chỉ thử ảnh đang lỗi. Hai lần một cách xếp hạng
  sao cứu được ảnh này lại làm hỏng ảnh khác; vì vậy có ba danh sách sao thử lần lượt (`KINDS`).
- Vùng cháy trắng sinh hàng nghìn đỉnh giả nếu tìm cực đại trên mặt phẳng; phải cộng thêm độ dốc nhẹ.
- Khung rộng (`widesolve.solve_frame`): cho sai tiêu cự quá khoảng 4 % là hỏng, dù chú thích ghi nhận tới 12 %. Lưới thử cách nhau 20 % nên máy lạ được hay không là do may.
  `solve_loose` lấy tiêu cự từ chính từng tam giác sao nên bắt được cả ±12 %; chỉ chạy khi cách cũ đã hỏng để máy đang chạy đúng không đổi.
- "Không tìm ra" chưa chắc là lỗi: mở khung ra xem trước, nhiều khung chỉ có mây.

Xem thêm [[bay-siril-va-ai]], [[gate-va-cache]].
