---
name: mosaic-dso
description: "Mosaic DSO: chỉnh vị trí theo Gaia trước khi cân màu; cân nền mọi ô cùng lúc; phân biệt mosaic với dither và trời trôi"
metadata:
  type: project
---

Chủ dự án muốn app tự nhận ra mosaic như pano, cho cả stack có sẵn lẫn ảnh thô (2026-12-22).

- **Vị trí trước, màu sau.** Định vị của Siril ở ống rộng còn lệch 1-5 px. Sao lệch thì đo sáng sao sai, hệ số màu của một ô vọt lên gần 2 lần và
  lộ đường nối. `mosaic.refine` khớp đa thức bậc 3 theo sao Gaia, còn dưới 0,2 px.
- **Cân nền mọi ô cùng lúc** (`mosaic.level`), không nối lần lượt: nối lần lượt để lại vệt ở chỗ giao.
- **Không flat thì san nền từng ô trước** (`level_sky`), nếu không tối góc hiện thành lưới. Đo được: lệch 0,5 so với 1,3-1,6 lần nhiễu.
- **Dải rìa thiếu ảnh** (dither, xoay) có mức nền khác hẳn, lộ thành vạch thẳng ở chỗ ô kia bắt đầu: chỉ lấy vùng đủ ảnh (`_edge_depth` > 0,8).
- **Khi hai ô không khớp thì rìa ô nhường giữa ô** (`RIM`), nếu không góc hỏng của ô này kéo sáng cả ô bên.
- **Thấy vạch thì xem từng ảnh RAW trước khi đổ cho bước ghép.** Trừ nền mờ rồi kéo gắt từng ảnh; đã một lần vạch nằm sẵn trong một ảnh RAW.
- **Chân máy cố định, trời trôi** trông giống mosaic. Chỉ tính là mosaic khi có bước nhảy giữa hai ảnh liền nhau.

**Why:** mỗi ý là một lần làm sai rồi đo lại.

**How to apply:** khi tạo ảnh thử, phải xoay máy qua phép chiếu; cắt ô từ một khung rộng thì ô bị méo xiên và Siril không định vị được.
Xem [[ghep-stack-khac-may]], [[dinh-vi-sao]], [[pano-khong-dung-gps]].
