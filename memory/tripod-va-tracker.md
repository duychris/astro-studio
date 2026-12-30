---
name: tripod-va-tracker
description: "Ảnh Ngân Hà có hai kiểu chụp, tripod và tracker; phần đất phải xử lý khác nhau"
metadata:
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-25
---

Chủ dự án (2026-12-25): "Có 2 kiểu chụp là tripod và tracker nên hướng xử lý cần linh hoạt đấy". Bộ mẫu: tripod là D4, tracker là d600alc và `Downloads\D600`.

**Why:** tracker thì sao đứng, đất trôi giữa các tấm. Cộng thẳng để lấy đất như tripod là ra nhiều cái cây lệch nhau, thành mảng xám.

**How to apply:** đo độ trôi của sao so với giờ chụp để biết kiểu nào (D4 0,99; d600alc 0,13; D600 0,05). Trong app: `seethrough.py` (dự án mới, `see_through`), nhận kiểu theo độ trôi của đất. Vùng tô chỉ khớp một tấm khi chụp tracker. Đừng đoán đất theo độ sáng ở núi mờ và biển mây (D4): theo vùng tô. Đèn thị trấn dưới sương sáng dễ bị đếm thành sao, thế là thung lũng thành trời, có mép cắt thẳng (`D4-2`, 2026-12-30): `see_through: 4`. Thuật toán đụng tới đất phải thử trên cả hai kiểu. Thanh trượt ở mép cây chia theo lượng sáng, không theo diện tích, nếu không sẽ kẻ viền sáng quanh mọi cành. Số đo và cách tách cây: docs/nghien-cuu/tach-cay.md. Liên quan [[gate-va-cache]], [[ket-qua-trung-tinh]].
