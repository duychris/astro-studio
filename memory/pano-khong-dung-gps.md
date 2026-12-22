---
name: pano-khong-dung-gps
description: "Pano Milky Way không dùng GPS; ghép bằng plate solve và hiệu giờ chụp; các bẫy khi tìm chân trời và chỉnh màu"
metadata:
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-22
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
- Pano nhiều hàng: trục xoay của các hàng có thể ra ngược dấu nhau. Phải quay mọi trục về cùng phía rồi mới chọn dấu một lần cho cả
  bộ; chọn riêng từng lượt làm ảnh xoay 90°.
- Máy dựng dọc: phía trên của khung RAW không phải hướng trời. Lấy hướng cầm máy trong EXIF, sao chỉ là dự phòng; đoán theo sao từng
  làm bộ 20 mm lộn ngược.
- Dưới đường chân trời chỉ được lấy lớp đất. Lớp trời cũng chứa đất nhưng lệch chỗ, nên lấy nó để lấp thì núi hiện hai lần.
- Ngay trên sống núi có dải trời mà lúc chụp còn khuất sau núi (chụp càng lâu dải càng rộng). Chỗ đó lấy lớp đất, đừng lấy lớp trời.
- Đèn hoặc quầng sáng trên đất làm đường chân trời tụt thành hố có hai vách đứng (`pano.close_pits`).
- Khi chỉnh màu: trừ quầng sáng chỉ ở trời thì núi và mây sáng hơn trời. Phải nhân đất ở sát chân trời với đúng tỉ lệ
  trước/sau của trời cạnh đó, và không để hình dạng mặt nạ hiện ra trong sương.

Chủ dự án không muốn pano cố định một kết quả (2026-12-22): kiểu chiếu, khung cắt, cỡ và màu từng vùng phải chỉnh được. Bước căn tách khỏi bước
dựng để chỉnh khung không phải căn lại. Chưa hỗ trợ pano + stack (nhiều ảnh mỗi hướng).

Luồng chính vẫn là máy ảnh, xem [[camera-first]]. Gu màu trời ở [[gu-anh-cua-chu-du-an]].
