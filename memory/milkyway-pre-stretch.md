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

Chủ dự án nhắc lại cùng ngày, khi Claude lại đi chỉnh cho đẹp rồi gửi bảng 4 mức bắt chọn: mặc định phải là **ảnh trung tính ở mọi vùng, giống Sequator**; người dùng sửa **từng vùng riêng** bằng thanh trượt (Ngân Hà, Ha nếu có, nền trời, mặt đất...), lai giữa trang DSO và trang pano. Bước `mw_layers` (`mwlayers.py`) làm việc này.

**Why:** Claude chỉnh màu tay (ảnh tối, tương phản gắt, thiếu màu) bị chê nhiều lần. Phần gu ảnh là của người dùng; app lo phần kỹ thuật cho sạch.

**How to apply:**
- Đừng đặt mặc định nào làm ảnh "đẹp" hơn, đừng gửi bảng mức sáng để chọn mặc định. Thiếu gì thì thêm thanh trượt, giá trị 0 = không đổi (gate canh).
- Chấm thanh trượt bằng: có đúng vùng không, có lộ mép không, có hỏng dữ liệu không. Đừng chấm bằng ảnh đẹp hay chưa.
- Đã thử trên D4: stack đất bằng trung bình thường (`land_mean`) thì mây trôi mịn. Loại điểm (`rej`) thì mây vỡ thành mảng loang, Sequator cũng bị y như vậy.
- Đèn hồng là do một kênh chạm trần trước. Sửa sau bước chuẩn hoá (`lamps`), đừng sửa trước bước cân trắng.
- Máy không có flat thì dùng `flatten`, chia cho mô hình nền. Màu nền là tỉ lệ kênh; đừng fit riêng từng kênh, vì sẽ ra ám màu. Mô hình phải đứng yên dưới sống núi.
- So với Sequator bằng `d4/app/compare.py` (cùng cách xem, không cân màu riêng từng kênh). Cách xem trừ mức đen theo từng kênh làm góc ám xanh giả.
- Ảnh đã `flatten` thì đừng khớp lại mặt nền ở `mw_finish`: đa thức chạy hoang ở góc, ra đen và đỏ. Cờ `flat` trong `sky.json` báo việc này.
- Thêm hàm vào `stages*.py` thì coi chừng chèn giữa `@stage(...)` và hàm của nó. Gate xanh không có nghĩa là chuỗi chạy được: chạy trọn một dự án thật.
- Chủ dự án muốn thanh màu học theo Color Saturation của Siril (2026-12-22). Số đo từ `satu`: dải 346-20, 20-60, 60-200, 170-200, 200-280, 280-346 độ; nhân (1 + amount); ngưỡng = hệ số x (trung vị + sigma); cả hai đều cắt cứng. App làm mềm.
- Ha thật có phần sáng dư ngả hồng (lam ≥ lục); ánh sao bị bụi làm đỏ thì hụt lam. Kiểm Ha bằng toạ độ tinh vân, đừng chỉ nhìn mặt nạ.
- Viền chân trời: đừng làm mềm mặt nạ, hãy tính phần ánh trời ở từng điểm (`_share`). Mức đất phải lấy sâu dưới vùng nhoè, không thì tính thiếu.
- Bộ D4: CHI_6365-6370 khác khung (giá máy bị xoay), chỉ dùng 6335-6364 với dark 6437-6468, 14 mm.
- Thử bước ghép thì thử cả một mẻ lẫn nhiều mẻ (`batch_size`): số mẻ tuỳ chỗ trống trên ổ đĩa, nên máy đầy ổ mới lộ lỗi.
- Liên quan: [[gu-anh-cua-chu-du-an]], [[go-nen-tu-viet]], [[gate-va-cache]].
