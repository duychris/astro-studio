---
name: ket-qua-trung-tinh
description: "Mọi ảnh app đưa ra trước khi đụng thanh trượt phải trung tính: không ám màu, không tự đẩy sáng hay dìm tối"
metadata:
  type: feedback
  status: active
  agent: Claude
  last_verified: 2026-12-23
---

Chủ dự án (2026-12-23): "cần mọi result đều ở mức trung tính trước khi đụng vào slider, hạn chế ám bất cứ màu nào", "trung tính cả highlight
shadow luôn", "không cộng hưởng highlight shadow khi stack". Áp cho cả DSO, Milky Way, vệt sao, pano. Thay luật nền "xanh lạnh" trong
[[gu-anh-cua-chu-du-an]] cho dự án mới.

**Why:** ảnh sau stack bị ám cyan ở góc, đỏ ở giữa; chỉnh màu bằng thanh trượt không gỡ được ám màu thay đổi theo vùng.

**How to apply:**
- Đo, đừng nhìn: tỉ lệ đỏ/lục và lam/lục theo lưới vùng trời, ở mỗi bước. Ống kính làm góc mất đỏ khoảng 10 đến 15 %.
- Nền trời: `lens.even_sky` (tham số `even`). Pano 360° cần đo theo vùng (`near`), chừa dải Ngân Hà.
- Đèn, sao sáng: đừng chia ảnh rồi chặn trần ở 1 (tham số `whole` giữ nguyên). Ảnh xem trước sau stack không cắt đen.
- DSO: `FINISH['clean']` có `tint` 1,1,1 và `sat` 1,0. Đừng nâng lại để ảnh "đậm" hơn, đó là việc của thanh trượt.
- ĐÃ THỬ VÀ BỎ: cân màu mặt đất theo từng mức sáng. Sương vàng thành xám nhưng mảng đèn lam bị đậm lên, và chủ dự án không muốn đụng sáng tối.
- Màu thật giữ lại: tinh vân, dải Ngân Hà, sao, ánh đèn.
