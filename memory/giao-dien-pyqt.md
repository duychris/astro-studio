---
name: giao-dien-pyqt
description: "Thanh trượt theo lớp là ý chủ dự án; bẫy PyQt: lăn chuột, lỗi trong slot làm tắt app, chụp offscreen"
metadata:
  type: feedback
  status: active
  agent: Claude
  last_verified: 2026-12-20
---

- Chủ dự án muốn gọn: chọn lớp thì chỉ hiện thanh của lớp đó và kéo thấy ngay. Thêm thanh mới thì xếp vào một lớp trong `GROUPS`.
- **Why:** danh sách hơn 30 thanh làm chủ dự án thấy rối; thanh kéo mà ảnh không đổi bị coi là hỏng.
- **How to apply:** thanh mới phải làm đổi ảnh xem trước của lớp chứa nó. Bán kính nhỏ dưới 1 điểm ảnh ở bản thu nhỏ sẽ không thấy gì.
- PyQt6: lỗi Python trong hàm xử lý nút làm cả app tắt, không báo; `catch_errors` chặn việc đó. Slider, ô số, danh sách chọn ăn mất
  lăn chuột: ô mới tạo sau khi mở cửa sổ phải qua `WheelGuard.protect`.
- Chụp offscreen: phông "Segoe UI Variable Text" không nhận, thay bằng "Segoe UI" để ảnh chụp đúng. Xem thêm [[gate-va-cache]].
