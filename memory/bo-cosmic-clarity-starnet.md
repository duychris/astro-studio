---
name: bo-cosmic-clarity-starnet
description: "App không còn Cosmic Clarity và StarNet2: khử nhiễu, làm nét, tách sao là code tự viết; dự án cũ đổi lúc chạy lại"
metadata:
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-22
---

Chủ dự án 2026-12-22: "bỏ Starnet và Cosmic Clarity ra khỏi app luôn", và chọn mức khử nhiễu, làm nét mạnh (số 4). Code: `detail.py`, `starless.py`.

**Why:** model Cosmic Clarity chỉ được dùng trong SASpro, StarNet2 cấm gói kèm; bộ cài phải đủ đồ cho mọi người.

**How to apply:**
- Đừng thêm lại hai công cụ, kể cả làm "tuỳ chọn". Không dùng ảnh của chúng để chỉnh hay kiểm thuật toán.
- Tên bước `starnet` giữ nguyên vì nằm trong dự án đã lưu.
- Bước cũ không có `method: own`: đã xong thì giữ, phải chạy lại thì `Project.modernise` đổi. Đừng tăng `version`.

Liên quan [[gate-va-cache]], [[phat-hanh-bo-cai]].
