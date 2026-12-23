---
name: vong-tron-quanh-sao
description: "Sao bị khoanh tròn: tách sao tưởng sao to là lõi thiên hà nên để sót, bước hoàn thiện vẽ vòng quanh"
metadata:
  type: project
---

Lỗi user test báo ở 0.3.0 có ba nguồn, tìm ra ngày 2026-12-23 trên `result.fit`:
1. `starless.py` nhận nhầm sao là "galaxy heart" (15 cái trong một ảnh, không cái nào là thiên hà). Sao còn trong lớp nền, bước `finish` làm mịn
   quanh nó thành vòng tròn mảnh, bán kính khoảng 15 điểm ảnh.
2. `detail.sharpen` vẽ quầng lốm đốm cách sao sáng 10 đến 14 điểm ảnh.
3. Sao đôi sát nhau, sao hơi bè bị `find_stars` loại mà không ai xử lý tiếp (5 sao). `cleanlook._points` nay chặn vòng cho mọi điểm còn sót.

**Why:** ngưỡng cũ so độ rộng với sao trung bình của cả ảnh; ống kính làm sao ở rìa to gấp ba.

**How to apply:** so với cỡ sao tại chỗ (`shape.at`). Log ghi "N galaxy hearts left alone": N lớn hơn số thiên hà thật là có lỗi. Luôn soi ảnh CUỐI ở 100 %,
đừng dừng ở bước vừa sửa. Gate: `lens_synthetic.circled()`, `ringed()`, `halo()`. Xem [[bo-cosmic-clarity-starnet]].
