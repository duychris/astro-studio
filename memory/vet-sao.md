---
name: vet-sao
description: "Làm vệt sao nghĩa là ghép vệt thật từ nhiều tấm chụp liên tục, không phải dựng giả từ một ảnh; muốn nhiều kiểu vệt"
metadata:
  type: project
---

Chủ dự án nói "làm vệt sao" là ghép nhiều tấm chụp liên tục thành vệt (2026-12-22), và muốn có nhiều kiểu vệt. Bản dựng giả từ một pano bị hỏi lại "fake à?".

**Why:** ảnh phải là thứ máy ghi được; hiệu ứng chỉ được làm trên dữ liệu thật.

**How to apply:**
- Tính năng ảnh đêm mới: hỏi trước hết "dữ liệu thật ở đâu", đừng làm bản giả lập thay thế.
- Màu (dự án mới, từ 2026-12-24): đúng màu của máy theo [[ket-qua-trung-tinh]], không ép sao về lam, trắng, cam, không cân riêng đất. So với JPEG của máy phải giống sắc.
- Vệt tím ở giữa ảnh KHÔNG phải màu cảm biến: bước giải màu của Siril thêm đỏ và lam vào sao nhỏ (D4: 1,21 và 1,26 so với lục, đo thẳng trên cảm biến là 0,94 và 1,07),
  mà vệt lại lấy lúc sáng nhất. `trails.sensor_colour` (số đo đọc bằng `sensor.py`) trả vệt về số đo của cảm biến theo từng vùng. Đổi kiểu giải màu không chữa được.
- Chủ dự án chê ngay vệt lục, hồng và sương cam, đèn tím.
  Soi ở 100 %: bản thu nhỏ giấu mất đèn hồng, sương xanh lơ. Luôn đặt ảnh cạnh JPEG của máy để so màu trước khi đưa xem.
- Gu màu đã duyệt (2026-12-22): trời xanh đêm dịu, sương xám ấm, đèn trắng vàng, sao có chấm sáng ở cuối. Mặc định thì **giữ trung tính, sạch ám**,
  làm nền để chủ dự án tự kéo ra; đừng nướng gu này vào mặc định. Bộ thanh mẫu nằm trong dự án `vetsao-D4-105tam-mau-moi`.
- Dáng vệt (2026-12-25): thích sao chổi, giọt nước, nhọn hai đầu. Đầu chỉ nhỉnh hơn vệt một chút, sao sáng mới to hơn; bản đầu to rõ bị chê "nhìn nó giả quá".
  Bỏ hẳn kiểu Xoáy: xoay vệt thật thì sao vỡ nát. Cần có thanh Màu sao. Ảnh vệt sao không cần tách tiền cảnh, cây không được nát.
- Sửa phần ghép vệt thì phải chạy lại bộ X9 Ultra dọc có cây khô rồi đặt cạnh bản đã duyệt: cảnh vẽ trong gate không lộ lỗi mặt nạ tán cây và nhiễu bị nhận là cành.
- Kiểu vệt mới thì tính từ lớp `when` trong `trails.py`, không ghép lại.
- Bộ thử: `Downloads/Downloads/D4/129NC_D4`, dài nhất 105 tấm CHI_6177 đến 6281.

Xem thêm [[mau-that-cua-may-anh]], [[pano-khong-dung-gps]], [[gu-anh-cua-chu-du-an]].

Tìm đèn rọi phải thử cả trên cảnh có mây trôi (D4, biển mây trên thị trấn), không chỉ cảnh đứng yên: so với tấm bên cạnh thì mây tấm nào cũng "lạ" (2026-12-26).
Thử vệt sao phải dựng đủ cả bộ D4 105 tấm (`CHI_6177` tới `6281`): tấm 6252, 6253 có đèn rọi vào sương, thử 53 tấm đầu thì không thấy lỗi.
