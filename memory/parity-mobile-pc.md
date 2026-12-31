---
name: parity-mobile-pc
description: "Parity Mobile vs PC: hai bản phải ngang nhau về tính năng, thanh chỉnh và kết quả ảnh; sửa một bên thì làm bên kia hoặc ghi rõ còn thiếu"
metadata:
  type: feedback
  status: active
  agent: Claude
  last_verified: 2026-12-31
---

Chủ dự án 2026-12-31: "Lưu memory bền vững - vì tao phải nhắc mấy lần rồi: Parity Mobile vs PC", và xác nhận cách hiểu dưới đây: "Đúng thế, lưu đi".

**Luật:** bản mobile và bản PC phải ngang nhau về tính năng, thanh chỉnh và kết quả ảnh. Thêm hay sửa gì ở một bên thì phải làm ở bên kia, hoặc ghi rõ là bên kia còn thiếu.
Gồm mọi hệ: một thay đổi thì Windows, Mac (Intel, ARM), Linux, Android, iOS đều nhận, trừ thứ không chuyển được (luật đã ghi ở đầu bảng so sánh từ 2026-12-29).

**Why:** chủ dự án đã phải nhắc nhiều lần; mỗi phiên chỉ mở một repo nên hay quên bản còn lại.

**How to apply:**

- Bản PC là repo này. Bản mobile là repo `duychris/astro-studio-ipad` (trên máy Windows: `C:\Users\admin\Project\astro-studio-ipad`): Android và iPhone, giao diện Compose, lõi C++ ở `Core/`. Là app viết riêng nên phải chuyển từng việc sang, không chép mã Python được.
- Trước khi nói xong một việc về tính năng, thanh trượt, cách xử lý ảnh hay sửa lỗi: tự hỏi "bản kia có chỗ này không?". Có thì sửa luôn, chưa làm được trong phiên thì thêm một dòng vào bảng [so-sanh-dien-thoai.md](../docs/so-sanh-dien-thoai.md) (có trên `main`) và nói ra trong lời kết. Không đợi chủ dự án nhắc.
- Thanh cùng tên phải cùng khoảng, cùng nghĩa của số 0, cùng kết quả trên một ảnh. Đo bằng cùng một ảnh ở hai bên.
- Chỗ khác nhau có chủ ý, đừng "sửa cho giống": mobile chỉ ghép light, không có dark, flat, bias (chủ dự án 2026-12-27); app mobile là app đóng nên không được chứa mã GPL của người khác (xem `docs/bao-cao.md` ở repo mobile).

Mẹo khi chép tính năng qua lại: [[ngang-ban-dien-thoai]] (trên `main`). Liên quan: [[ket-qua-trung-tinh]], [[mien-phi-ma-nguon-mo]], [[commit-la-push]].
