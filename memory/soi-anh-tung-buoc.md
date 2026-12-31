---
name: soi-anh-tung-buoc
description: "Thử app trên ảnh thật thì soi ảnh của mọi bước, ở mọi bộ, không chỉ ảnh cuối; thấy lỗi thì tự sửa rồi thử lại"
metadata:
  type: feedback
  status: active
  agent: Claude
  last_verified: 2027-01-01
---

Chủ dự án (2026-12-31), khi thấy ảnh xem trước của bước đang chạy xanh lè: "Thế nên tao mới yêu cầu làm tất cả ảnh - check kỹ các
step để biết app có lỗi ko? Nhìn là thấy lỗi rồi đấy", "Nhớ các bộ khác cũng theo dõi nhé", "lỗi đâu tự sửa", "Làm xong thì test lại".

**Why:** gate toàn ảnh giả đều đạt mà ảnh thật vẫn hỏng ngay ở giữa chuỗi: xem trước đen kịt, xanh lè, khung bị cắt mất nửa. Ảnh cuối trông tạm được nên nhìn mỗi ảnh cuối thì không thấy.

**How to apply:**
- Chạy xong một bộ thì ghép `preview.jpg` của mọi thư mục trong `cache/` thành một tờ rồi xem, đọc cả `run.log` (dòng `crop`, dòng có dấu `!`).
- So khung ảnh sau bước `combine` với khung bản ghép: mất quá vài phần trăm mỗi chiều là có chuyện.
- Người dùng nhìn thấy ảnh giữa chừng ở trang Chạy, nên ảnh xem trước xấu cũng tính là lỗi app.
- Được phép tự sửa lỗi tìm ra. Đổi mặc định về gu màu thì vẫn phải hỏi: [[ket-qua-trung-tinh]], [[gu-anh-cua-chu-du-an]].
- Liên quan [[bo-anh-a73-mod]], [[lam-gi-cung-mo-cho-xem]].
