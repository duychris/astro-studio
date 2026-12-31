---
name: go-nen-tu-viet
description: "Gỡ nền tự viết (bge cách astro) thay GraXpert: cách tìm vật thể và các bẫy đã gặp khi chỉnh"
metadata:
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-31
---

Chủ dự án bảo (2026-12-18): "Làm gỡ nền tự viết thay GraXpert". Code ở `astrostudio/background.py`, gọi qua `bge` với
`method: astro`. Chủ dự án chốt (2026-12-18): dự án mới **giữ mặc định `subsky`**; `astro` chỉ là lựa chọn ở trang
Màu & nền. Không tự đổi mặc định khi chưa hỏi lại.

**Why:** bớt một công cụ ngoài (GraXpert chưa kiểm giấy phép để đóng vào bộ cài), chạy vài giây thay vì vài phút,
và gỡ được tối góc + nền cong mà `subsky` bậc 1 bỏ sót (ảnh máy ảnh không có flat).

**How to apply** (bẫy đã gặp khi chỉnh, đừng làm lại):
- Ngưỡng "vật thể" phải đo độ nhiễu **một lần** rồi giữ. Đo lại mỗi vòng từ tập ô nền đang co dần thì ngưỡng nhỏ dần,
  vùng vật thể loang tới 70 % khung.
- Không lặp với mặt nền mềm: lặp thì mặt nền trượt dưới gradient ánh sáng đô thị, nửa khung thành "vật thể". Lặp với mặt
  nền cứng (sigma gấp đôi), rồi kiểm một lần với mặt nền mềm.
- Không loại ô tối hơn mặt nền: đó là góc tối do ống kính.
- Dải mờ chạy hết bề ngang/dọc khung, không có kết cấu, nổi dưới 3 × ngưỡng = ánh sáng trời, vẫn gỡ (D600 có dải này).
  Thiên hà/tinh vân thật nổi mạnh hơn nhiều (M31 khoảng 42, M42 khoảng 216 lần độ nhiễu, dải D600 khoảng 4,5).
- Mặt nền có thêm số hạng r⁴, r⁶ quanh tâm khung cho tối góc; phần hiệu chỉnh khớp tuyến tính cục bộ để không lệch ở mép.
- Đa thức bậc 3 (mặc định) hơn bậc 2 trên cả 4 ảnh; ở ảnh thử có đáp án, bậc 2 còn sót 36 % gradient, bậc 3 còn 3 %.
  Ảnh thử có đáp án và script so với GraXpert nằm ở scratchpad của phiên, không trong repo: muốn chỉnh tiếp thì dựng lại.
- "Giữ bụi" (`background.low`): ống kính không làm tối mọi màu như nhau (Sony A7 200 mm không flat: lục hơn đỏ 11 % ở giữa, kém 13 % ở rìa). Đo lệch màu theo từng vòng quanh tâm, cả ở ảnh xuất ra:
  nền tối mà ba màu lệch 2 % là chủ dự án thấy ngay ("vẫn thấy trung tâm ảnh ám xanh lá nhẹ", 2026-12-29). Ám tròn, đúng tâm khung, bốn hướng như nhau là của ống kính; còn lại là bụi thật, giữ.
- "Giữ bụi" không thay được mặc định: khung đầy Ngân Hà (Deneb, Sony A7 III 130 mm) thì giữa ảnh ra mảng nâu, tinh vân nhạt đi (2026-12-31, thử nhanh). Ngược lại mặc định từng để sót màu ống kính trong vùng nó coi là vật thể: M42 A7 ra tâm xanh lá.
  Chủ dự án chọn gộp phần gỡ màu ống kính vào San nền (2026-12-31, khoá `flatten_bg.lens`, chỉ dự án mới). Chỉ gỡ màu mà không gỡ sáng thì còn mảng xám. Đo màu bằng ô trời trống, không tắt phép đo khi giữa khung có vật thể.
- Hồ sơ ống kính Adobe (`.lcp`) không gỡ được tâm xanh: cả 3.436 hồ sơ trên máy chủ dự án chỉ có một đường tối góc chung cho mọi màu, số riêng từng màu chỉ dành cho viền màu (đếm thẻ, 2026-12-31).
- Thử trên 4 ảnh: M42 Dwarf, M31 (`gate/data/m31/stack_b1.fits`), D600 và Orion A7 (không flat). Liên quan [[san-nen-tu-dong]], [[gate-va-cache]].
