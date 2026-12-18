---
name: pano-khong-dung-gps
description: "Pano Milky Way không dùng GPS; ghép bằng plate solve và hiệu giờ chụp; các bẫy khi tìm chân trời và chỉnh màu"
metadata:
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-19
---

Pano Milky Way không đọc GPS trong file RAW và không đòi nơi chụp. Không thêm ô nhập vĩ độ, kinh độ.

**Why:** chủ dự án nói "Cái vụ GPS ở file RAW bỏ qua đi" (2026-12-18), lúc xem kế hoạch pano ghép trời và mặt đất riêng.

**How to apply:**
- Lớp trời chiếu theo toạ độ sao. Lớp đất xoay ngược theo tốc độ sao × hiệu giờ chụp, nên đồng hồ máy lệch cũng không sao.
- Thiên đỉnh lấy từ trục xoay của từng lượt; dấu lấy từ vị trí các sao trong khung (chọn sai dấu thì canvas phủ 360°).

Bẫy đã gặp trên hai bộ thật (Z 8 và D810, đều 14 mm):
- Phải trừ mức đen của máy trước khi cân tối góc và cân trắng. Nikon ghi nó trong maker note (`camera.raw_black`).
- Bộ chụp hai lượt khác nhau (20 giây cho trời, hơn 120 giây cho đất) là bình thường: khung phơi dài chỉ dùng cho đất.
  Vì vậy quét thư mục theo thời gian phơi sẽ ra nhiều nhóm, và nhận diện pano phải nhìn cả bộ.
- Giải ống kính riêng từng khung thì sao ở góc lệch tới vài điểm ảnh và bị nhân đôi chỗ hai khung chồng nhau. Phải giải
  một ống kính chung cho cả bộ, có tâm quang học lệch khỏi giữa ảnh (Z 8 lệch 10 điểm ảnh ở nửa cỡ).
- Tìm chân trời cần ghép nhiều dấu hiệu: sao khớp hay đất khớp, đất tối hơn trời ngay trên nó, mép sắc, đèn luôn nằm dưới.
  Một dấu hiệu riêng lẻ đều hỏng ở mây hoặc ở sườn núi.
- Khi chỉnh màu: trừ quầng sáng chỉ ở trời thì núi và mây sáng hơn trời. Phải nhân đất ở sát chân trời với đúng tỉ lệ
  trước/sau của trời cạnh đó, và không để hình dạng mặt nạ hiện ra trong sương.

Luồng chính vẫn là máy ảnh, xem [[camera-first]]. Gu màu trời ở [[gu-anh-cua-chu-du-an]].
