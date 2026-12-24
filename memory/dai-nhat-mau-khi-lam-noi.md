---
name: dai-nhat-mau-khi-lam-noi
description: "Vì sao thanh Làm nổi Dải Ngân Hà từng làm dải nhạt màu (nhân sáng cả lớp trời xám trước dải) và cách đã sửa: khoá own_band"
metadata:
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-25
---

Chủ dự án hỏi (2026-12-24): "Bước làm nổi dải ngân hà khiến màu nhạt đi nhiều - vì sao?". Đo trên `Ngan_Ha_D600_thu`, code 14d36c4 và 0.3.8. ĐÃ SỬA ở nhánh `fix/mau-dai` (2026-12-25), chưa gộp.

- `mwlayers._maps` nhân cả điểm ảnh với độ sáng `G`, tức nhân luôn ánh sáng trời xám nằm trước dải. Trong lõi, trời chiếm khoảng 66 % ánh sáng.
- Độ bão hoà lõi vì vậy đứng yên (13,6 % còn 13,2 %) trong khi độ sáng L tăng từ 30 lên 44: sáng mà không đậm nên trông bạc. Màu riêng của dải đậm gấp đôi màu nhìn thấy (tuyến tính 53 % so với 27 %).
- Thử chỉ nâng phần ánh sáng của dải (ảnh trừ `model[0]`), cùng độ sáng: bão hoà lõi 23,2 %, không cần kéo thanh bão hoà.
- Dự án cũ (không có `unit`, đường arcsinh từng kênh) nhạt thật: 20,7 % còn 15,6 %.

**Cách sửa (2026-12-25):** khoá `own_band` của `mw_split`, chỉ dự án mới. Độ sáng `G` giữ nguyên, phần ánh sáng mà thanh thêm vào nhận màu riêng của dải (`mwlayers._raised_colour`), đi qua
cùng trần màu và luật khe bụi với thanh bão hoà. Kéo hết thanh, bão hoà lõi D600 14 thành 23 %, D4 14 thành 21 % và hết ngả lục; trời, đất, khe bụi không đổi; thanh bão hoà về -1 vẫn ra xám.

**How to apply:** đừng sửa bằng cách bù bão hoà cố định. Dự án mở từ trước không có khoá này nên giữ ảnh cũ; muốn màu mới thì tạo lại dự án. Liên quan [[ket-qua-trung-tinh]], [[mau-that-cua-may-anh]].
