---
name: pano-khong-dung-gps
description: "Pano Milky Way không dùng GPS; ghép bằng plate solve và hiệu giờ chụp; các bẫy khi tìm chân trời và chỉnh màu"
metadata:
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-24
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
dựng để chỉnh khung không phải căn lại.

Pano + stack (nhiều ảnh chụp liên tục mỗi hướng, ví dụ 17–18 hướng × 4 tấm):
- `split_sweeps` phải tính khoảng nghỉ trung vị theo các cặp **có xoay thật (>5°)** giữa hai tấm cùng thời gian phơi; nếu tính trên mọi cặp thì khoảng nghỉ 3 giây trong cùng hướng chiếm đa số, tách nhầm mỗi hướng thành một lượt riêng khiến `horizon_frame` không thấy bước xoay nào.
- Định vị theo tấm bên cạnh (`_guided_guesses`) phải ưu tiên khung hàng xóm cùng hướng chụp trước, rồi mới nội suy/ngoại suy giữa các hướng khác nhau trong cùng lượt.
- `horizon_frame` dự phòng quét qua các cặp khác lượt khi cùng thời gian phơi nếu không có cặp xoay cùng lượt, và chọn vector tham chiếu dấu theo độ đồng thuận đa số thay vì `v[0]`.
- Pano không chỉ chụp ống rộng: bộ thật có ống 50 mm, 35 hướng, mỗi hướng một tấm. `scan.is_pano` xét tới 60 mm; phân biệt với mosaic DSO bằng tỉ lệ cặp khung lệch hướng (từ 60 %), không bằng tiêu cự.
- `scan.is_pano` phải lấy mẫu đều trên toàn bộ danh sách ảnh đã sắp theo thời gian, tránh chỉ xem 14 ảnh đầu bị kẹt trong vài hướng đầu.

Cân màu giữa các tấm (`pano.match_colours`, tham số `match`, mặc định tắt; chủ dự án duyệt 2026-12-24 sau khi xem app Astro Pano):
- Một hệ số chung cho mỗi tấm là không đủ: hai pano thật lệch tới 11 % sáng, 5 đến 7 % màu ở chỗ chồng nhau. Hệ số và độ dốc riêng từng kênh thì còn 3 đến 4 % và 2 %.
- Chỉ nhân, không trừ nền (app kia trừ): trừ thì đất tối bị mất chi tiết. Phần thay đổi chậm trên cả vùng trời (`_broad`) phải gỡ ra, nếu không màu cả pano trôi dần. Đèn cháy dùng một hệ số chung ba kênh, nếu không đèn có màu.
- Mã của app kia không ghi giấy phép: chỉ học cách làm, không chép.
- Đã đo lại kỹ (`docs/nghien-cuu/mau-pano-hai-app.md`): nhân và cộng như app kia không hơn chỉ nhân, độ dốc cong chỉ bớt thêm 0,1 điểm. Đừng thử lại.

Vùng Giữ / Bỏ và lớp Photoshop (2026-12-24):
- Bỏ một tấm hay tô Bỏ không bao giờ được làm thủng ảnh: tấm đó vẫn lấp chỗ không còn tấm nào khác (`pano.FAINT`).
- Lớp xuất phải vẽ từ ảnh cỡ đầy đủ như bản dựng (`fine=True`); vẽ từ ảnh thu nhỏ thì sao không trùng ảnh chính khi pano nhỏ.
- Độ nét chỉ báo, không tự bớt trọng số tấm mềm.

Luồng chính vẫn là máy ảnh, xem [[camera-first]]. Gu màu trời ở [[gu-anh-cua-chu-du-an]].
