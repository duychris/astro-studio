---
name: can-mau-troi-dat
description: Bước cân màu ảnh Ngân Hà (starwhite.py): trời theo sao, đất cân riêng; số đo và lý do chọn cách này
metadata:
  type: project
---

Chủ dự án (2026-12-24): "Vậy trả lại bước cân bằng màu. Trời cân màu theo sao, đất thì cân riêng". Có ở dự án Ngân Hà mới từ RAW (`mw_split`, khoá `balance`: ba tấm RAW để đo).

- **Trời:** sao cỡ mặt trời thành trắng. Đo trên cảm biến trần, ba tấm đầu, giữa, cuối, mỗi tấm 750 đến 1.900 sao chưa cháy. Sao trung vị khoảng 6.050 K trên cả ba máy, nên không cần Gaia
  hay định vị: lệch với phép đo bằng nhiệt độ sao Gaia 1 đến 2,5 % (D4, D600, Z 6II).
- **Đất:** giữ cân trắng lúc chụp, chỉ gỡ phần lục (hoặc hồng) mà chín phần mười đất đều có; cây xanh và đèn vàng không tính là ám màu.
- **Máy mod:** đỏ theo sao dưới 0,68 mức ban ngày của hãng là máy đã đổi kính lọc (D4 0,83; D600 0,50; Z 6II 0,51), khi đó đất cũng lấy màu theo sao. Xem [[may-anh-mod]].
- Độ sáng từng phần giữ nguyên, đèn cháy vẫn trắng.

**Why:** cân theo sao trên ảnh đã giải màu làm cả ảnh ngả lục; áp màu của trời lên đất thì sương thành cam, đèn thành tím.

**How to apply:** trời sau bước này còn hơi vàng nâu ở ảnh D4 là ánh khí quyển và đèn thị trấn thật, nút Tự động gỡ (`bg_sat`); đừng kéo nền về xám ở bước này. Luật chung: [[ket-qua-trung-tinh]].
Danh mục Gaia trên Zenodo không ghi giấy phép: không đóng gói số liệu rút từ đó.
