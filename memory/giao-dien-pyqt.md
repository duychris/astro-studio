---
name: giao-dien-pyqt
description: "Thanh trượt theo lớp là ý chủ dự án; bẫy PyQt: lăn chuột, lỗi trong slot làm tắt app, chụp offscreen"
metadata:
  type: feedback
  status: active
  agent: Claude
  last_verified: 2026-12-30
---

- Chủ dự án muốn gọn: chọn lớp thì chỉ hiện thanh của lớp đó và kéo thấy ngay. Thêm thanh mới thì xếp vào một lớp trong `GROUPS`.
- **Why:** danh sách hơn 30 thanh làm chủ dự án thấy rối; thanh kéo mà ảnh không đổi bị coi là hỏng.
- **How to apply:** thanh mới phải làm đổi ảnh xem trước của lớp chứa nó. Bán kính nhỏ dưới 1 điểm ảnh ở bản thu nhỏ sẽ không thấy gì.
- Kéo thanh thì ảnh phải đổi theo tay, không đợi nhả ra (chủ dự án phàn nàn 2026-12-24; sau đó nói "không cần quá nhạy", khoảng 10 hình/giây là đủ).
  Hẹn giờ vẽ thì `if not timer.isActive(): start()`; gọi `start()` mỗi lần chuột nhích là nó không bao giờ chạy. Đo bằng `gate/gui_drag.py`.
- Chủ dự án chê tên kiểu "Tông nền lạnh" và câu dịch gượng (2026-12-20). Tên thanh phải nói cái thấy trên ảnh, kéo phải luôn là sáng
  hơn hoặc nhiều hơn, mỗi việc một thanh; quy ước đầy đủ ở docs/design-v0.2.md. Đổi cách hiện thì dùng cột (a, b), không đổi số lưu.
- PyQt6: lỗi Python trong hàm xử lý nút làm cả app tắt, không báo; `catch_errors` chặn việc đó. Slider, ô số, danh sách chọn ăn mất
  lăn chuột: ô mới tạo sau khi mở cửa sổ phải qua `WheelGuard.protect`.
- Chủ dự án dùng touchpad: vuốt ngang chỉnh thanh, vuốt dọc cuộn. Windows gửi phần ngang và dọc thành hai sự kiện riêng. Sự kiện cuộn tự
  tạo trong Qt không truyền lên widget cha; muốn thử thật thì gửi WM_MOUSEHWHEEL vào cửa sổ thật.
- Chữ trạng thái đổi trong lúc kéo phải nằm trong ô cao cố định, nếu không cả menu rung (chủ dự án đã phàn nàn).
- Chụp offscreen: phông "Segoe UI Variable Text" không nhận, thay bằng "Segoe UI" để ảnh chụp đúng. Xem thêm [[gate-va-cache]].
- Thanh Nhiệt độ màu và Lục – hồng phải có vạch chuyển màu "như mọi app edit khác" (chủ dự án, 2026-12-24). Khai trong `widgets.RAMPS` theo tên thanh; thanh màu mới cùng kiểu thì thêm vào đó.
- Cửa sổ chính ghép từ nhiều mixin nên thuộc tính của trang này đè được lên hàm của trang kia mà không báo: `self._view` đặt ở trang pano từng làm hỏng trang Deep-sky (`_view()`). Đặt tên mới thì tìm trong cả `gui/` trước.
- Lỗi trong slot khi chạy gate offscreen: tiến trình tắt với mã 127, không in gì. Đặt `sys.excepthook` ghi ra file là thấy.
- App hiện sai màu so với Photos (chủ dự án báo 2026-12-25): Qt vẽ thẳng số của ảnh, không theo hồ sơ màu màn hình. Vẽ ảnh ở chỗ mới thì đi qua `ImageViewer.on_screen` hoặc `screen.translated`, và chỉ đổi bản để vẽ. So màu bằng mắt trên app trước ngày này là so trên màu đậm hơn file.
- Kéo thanh xong, sang trang nào cũng phải thấy đúng ảnh đó (chủ dự án báo lỗi 2026-12-30: "sang xuất ảnh lại bay về chưa edit"). `preview.jpg` trong cache là ảnh của lần chạy trước: chỉ dùng khi `_edited()` trả về False.
- **Trước / sau so với ảnh hiển thị đầu tiên** (chủ dự án, 2026-12-30: "Từ giờ, so sánh trước / sau sẽ dùng ảnh hiển thị đầu tiên"): ảnh "trước" là tấm ảnh gốc trang Chạy hiện ra lúc vừa bấm chạy, không phải bản stack chưa chỉnh. Phải căn theo sao (`gui/compare.py`) vì ảnh stack đã xoay, cắt.
- Việc đang chạy phải có chuyển động cho người dùng để ý, và bấm chạy là phải thấy ảnh ngay, xong bước nào đổi ảnh bước đó (chủ dự án, 2026-12-30).
