---
name: milkyway-pre-stretch
description: "Dải Ngân Hà: app chỉ dựng file sạch kiểu Sequator trước khi kéo sáng; nhìn và màu để thanh trượt"
metadata:
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-22
---

Chủ dự án chốt hướng ngày 2026-12-22: bước trước khi kéo sáng (`stack_camera` có `land`, rồi `mw_split`) phải ra một file tuyến tính sạch, giống file Sequator xuất ra. Người dùng tự kéo thanh trượt ở `mw_finish` để ra kiểu ảnh.

**Why:** Claude chỉnh màu tay (ảnh tối, tương phản gắt, thiếu màu) bị chê nhiều lần. Phần gu ảnh là của người dùng; app lo phần kỹ thuật cho sạch.

**How to apply:**
- Sửa thẩm mỹ Dải Ngân Hà thì sửa thanh trượt hoặc mặc định của `mw_finish`, đừng nhét kiểu ảnh vào `mw_split`.
- Đã thử trên D4: stack đất bằng trung bình thường (`land_mean`) thì mây trôi mịn. Loại điểm (`rej`) thì mây vỡ thành mảng loang, Sequator cũng bị y như vậy.
- Đèn hồng là do một kênh chạm trần trước. Sửa sau bước chuẩn hoá (`lamps`), đừng sửa trước bước cân trắng.
- Máy không có flat thì dùng `flatten`, chia cho mô hình nền. Màu nền là tỉ lệ kênh; đừng fit riêng từng kênh, vì sẽ ra ám màu. Mô hình phải đứng yên dưới sống núi.
- So với Sequator bằng `d4/app/compare.py` (cùng cách xem, không cân màu riêng từng kênh). Cách xem trừ mức đen theo từng kênh làm góc ám xanh giả.
- Ảnh đã `flatten` thì đừng khớp lại mặt nền ở `mw_finish`: đa thức chạy hoang ở góc, ra đen và đỏ. Cờ `flat` trong `sky.json` báo việc này.
- Thêm hàm vào `stages*.py` thì coi chừng chèn giữa `@stage(...)` và hàm của nó. Gate xanh không có nghĩa là chuỗi chạy được: chạy trọn một dự án thật.
- Liên quan: [[gu-anh-cua-chu-du-an]], [[go-nen-tu-viet]], [[gate-va-cache]].
