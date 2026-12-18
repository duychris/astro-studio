---
name: mien-phi-ma-nguon-mo
description: "Astro Studio miễn phí và mở mã nguồn, GPL-3.0-or-later; thư viện mới phải hợp GPL-3"
metadata:
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-18
---

Chốt 2026-12-18, lời chủ dự án: "Free thì open source đơn giản". Code Astro Studio theo **GPL-3.0-or-later**, file `LICENSE` ở gốc repo.

**Why:** app dựa trên đồ GPL (Siril, Cosmic Clarity có sửa trong `vendor/`, PyQt6). Đã miễn phí thì theo GPL luôn là đơn giản nhất: không phải mua PyQt bản thương mại, không phải tách Cosmic Clarity ra.

**How to apply:**
- Thư viện mới phải hợp GPL-3 (MIT, BSD, Apache-2.0, LGPL, GPL). Giấy phép khác hoặc "cấm thương mại" thì hỏi trước, rồi ghi vào `THIRD_PARTY.md`.
- Mở mã không có nghĩa là được tự đổi repo sang public: vẫn phải hỏi chủ dự án.
- StarNet2, GraXpert và các model AI vẫn phải kiểm giấy phép trước khi đóng vào bộ cài, xem [[phat-hanh-bo-cai]].
