---
name: ket-qua-trung-tinh
description: "CẤM app tự đổi màu, dìm tối hay đẩy sáng trước khi đụng thanh trượt: màu là của cảm biến và hồ sơ hãng, đất sáng đúng bằng bản stack"
metadata:
  type: feedback
  status: active
  agent: Claude
  last_verified: 2026-12-24
---

Chủ dự án (2026-12-23): "cần mọi result đều ở mức trung tính trước khi đụng vào slider, hạn chế ám bất cứ màu nào", "trung tính cả highlight
shadow luôn", "không cộng hưởng highlight shadow khi stack". Áp cho cả DSO, Milky Way, vệt sao, pano. Thay luật nền "xanh lạnh" trong
[[gu-anh-cua-chu-du-an]] cho dự án mới.

**Luật cấm (chủ dự án, 2026-12-23, cao hơn mọi dòng khác trong kho nhớ nói về màu và sáng; áp cho dự án mới, ảnh Orion và M31 đã duyệt giữ nguyên):**
- **Phạm vi (chủ dự án, 2026-12-24):** "Cấm đổi màu chỉ ở bước pre-processing thôi", "Tự động thì nó đc cân cả wb chứ". Luật dưới đây áp từ lúc mở ảnh tới hết khử nhiễu, làm nét. Trang Hoàn thiện và nút Tự động được đổi màu, vì người dùng bấm.
- **Cấm đổi màu.** "Giữ nguyên màu của sensor/profile hãng. Cấm can thiệp." RAW: cân trắng máy ghi lúc chụp và ma trận màu của hãng, hết. TIF/JPG: màu trong file là màu cuối.
  Không cân theo sao, không kéo nền về xám, không đổi màu đèn, sương, sao. Gỡ tối góc phải nhân ba kênh cùng một hệ số.
- **Cấm làm tối tiền cảnh và vùng tối.** "CẤM TÔ ĐẬM TIỀN CẢNH, vì nó đen sì mất chi tiết." Đất sáng đúng bằng bản stack; không trừ mức đen, không ngoại lệ (thanh "Vùng đen" để người dùng tự kéo).
  Stack là để vùng tối có thêm chi tiết mà kéo sáng; trừ đi là vứt chi tiết đó.
- **Vùng đất (đổi 2026-12-24):** ô "Giữ tiền cảnh": tích là "AI tự bôi phần trời và đảo ngược mặt nạ [...] user có thể modify bằng cọ"; chưa tải model thì người dùng tô; không tích thì cả ảnh ghép theo sao, không tách, không dán gì.
- **Bắt buộc có: gỡ tối góc, khử nhiễu, làm nét**, và "nguyên tắc là nó KHÔNG ẢNH HƯỞNG TỚI ÁNH SÁNG MÀU SẮC". Đừng hiểu máy móc "cấm can thiệp" thành tắt ba bước này.
- **Bỏ hẳn cân trắng theo sao ở ảnh phong cảnh.** Chủ dự án (2026-12-24): bước này làm ảnh "thiên về dark green nhiều, không còn neutral như gốc"; làm lại thành ô bật tắt đo đúng thì
  "có vẻ vô dụng", "Bỏ luôn". Đừng đề xuất lại. (Lý do ngả lục: sao nhỏ sau giải màu dư đỏ và lam, trừ theo nó là cả ảnh ngả lục.) Danh mục Gaia vẫn giữ: dùng để định vị ảnh.
- Bản đầy đủ nằm ở `AGENTS.md` mục 0.1, đó là bản gốc.
- "Người ta stack RAW để edit, không phải stack RAW để lấy cái màu theo cảm tính của 1 AI agent." Đẹp là việc của người dùng và thanh trượt.

**Why:** ảnh sau stack bị ám cyan ở góc, đỏ ở giữa; chỉnh màu bằng thanh trượt không gỡ được ám màu thay đổi theo vùng.

**How to apply:**
- Đo, đừng nhìn: tỉ lệ đỏ/lục và lam/lục theo lưới vùng trời, ở mỗi bước. Ống kính làm góc mất đỏ khoảng 10 đến 15 %.
- `lens.even_sky` (tham số `even`), cân trắng theo sao, `lamps`, `lamp_light`: chỉ còn cho dự án cũ, dự án mới không bật (luật cấm ở trên).
- Siril (`-output_norm`) co giãn bản stack cho điểm tối nhất bằng 0, sáng nhất bằng 1: đừng lấy hai điểm đó làm thước. Dự án phong cảnh mới bỏ cờ này, giữ số của cảm biến
  rồi trừ mức đen và chia cho mức cháy (`stages_camera`, `as_shot`). `sensor.burnt_level` chỉ còn cho dự án không có tham số đó.
- **Thử bằng máy có mức đen khác 0** (Z6, Sony, Canon), đừng chỉ thử D4: D4 mức đen 0 nên che mất lỗi quên trừ, trên Z6 vùng tối ra tím, lục gấp 9 lần, đỏ lam gấp 17 (2026-12-24).
- Gỡ tối góc (`milkyway.lens_shade`): đừng so điểm đối diện qua tâm. Trời sáng dần xuống chân trời che mất ống kính, tới chỗ đối diện là núi thì đường bù nhảy, thành vòng cung nhạt ở góc trên (Z6 dọc,
  2026-12-24). Nay giải chung: mỗi hàng một độ sáng, một độ nghiêng ngang, một đường chỉ giảm theo khoảng cách tới tâm. Trời sáng lệch hẳn một bên thì cong y như ống kính: trừ nửa bình phương độ nghiêng.
- Soi vòng cung bằng số: độ sáng góc trên theo khoảng cách tới tâm phải đổi một chiều, vọt lên rồi tụt là lỗi.
- Đèn nhấp nháy qua sương: cắt trắng ở từng tấm rồi mới cộng (vệt sao, và `stages_camera._cut_burnt` cho Ngân Hà); cộng trước cắt sau thì đèn hồng.
- Đèn, sao sáng: đừng chia ảnh rồi chặn trần ở 1 (tham số `whole` giữ nguyên). Ảnh xem trước sau stack không cắt đen.
- DSO: `FINISH['clean']` có `tint` 1,1,1 và `sat` 1,0. Đừng nâng lại để ảnh "đậm" hơn, đó là việc của thanh trượt.
- ĐÃ THỬ VÀ BỎ: cân màu mặt đất theo từng mức sáng. Sương vàng thành xám nhưng mảng đèn lam bị đậm lên, và chủ dự án không muốn đụng sáng tối.
- **Màu sai thì tìm bước làm sai mà sửa, đừng gợi ý kéo thanh bù:** "Mày đừng gạ tao thêm bớt màu, cái cần là FIX MÀU" (2026-12-24, đất hồng tím do Siril, xem [[bay-siril-va-ai]]).
- Trời lục thì khử màu của riêng trời (`bg_sat`), đừng kéo Lục/Hồng cả ảnh: đất và sương sẽ ngả hồng.
- Màu thật giữ lại: tinh vân, dải Ngân Hà, sao, ánh đèn.
- Đo đất thì so đúng điểm ảnh: bước tách có cắt viền stack (đọc dòng "cắt viền" trong nhật ký), lệch vài chục hàng là ra số sai.
