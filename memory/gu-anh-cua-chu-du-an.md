---
name: gu-anh-cua-chu-du-an
description: "Gu ảnh đã duyệt: nền trời sáng, xanh lạnh ngả tím; ít sao nhỏ, giữ sao lớn; màu SPCC"
metadata:
  type: feedback
  status: active
  agent: Claude
  last_verified: 2026-12-20
---

- Nền trời **sáng**, tông **blue/magenta, xanh lạnh**. Không để nền đỏ hay nâu: chủ dự án thấy AI hay làm nền bị đỏ.
- Dọn bớt sao thừa nhỏ cho trời sạch, ưu tiên giữ sao lớn.
- Cân màu bằng SPCC.
- **Cập nhật 2026-12-19:** chủ dự án chê `M42_Astro_v2`, `Orion_A7_v2`, `M42_D600` "nát" hơn bản làm tay và gửi ảnh mẫu (M42 Dwarf HOORGB): nền **tối, mịn** (khoảng 16–34/255), màu tinh vân đậm, sao lớn còn nguyên quầng. Kiểu `clean` ("Nền tối") làm theo mẫu đó. Nền sáng vẫn đúng cho Orion và M31 đã duyệt; chủ dự án chốt Nền tối làm mặc định cho dự án tinh vân mới (2026-12-19).
- Nhiễu loang cỡ 8–16 điểm ảnh là thứ làm ảnh trông nát. Đo nó, và luôn đặt cạnh bản làm tay ở mức 100 % trước khi khen ảnh đẹp.
- Ảnh Milky Way: chủ dự án chê màu quá đậm và bảo học theo các nhiếp ảnh gia thiên văn (2026-12-20). Dải Ngân Hà phải nổi nhờ độ sáng,
  màu nhạt; số đo ở docs/nghien-cuu/milkyway-tien-canh.md. Đừng dùng kiểu `galaxy` cho Milky Way.
- Ảnh mẫu Milky Way chủ dự án tự chọn (2026-12-20): "Milky Way over Tatra mountains" của Lukasz Remkowicz. Trời tối xám xanh đá, sáng dần
  xuống chân trời; lõi kem vàng; sao li ti; đất tối trung tính. Đã chê: nền tím hay xanh nhuộm, dải loang mảng, mây vẽ cọ.
  Sau đó chủ dự án bảo thêm kiểu theo A7 (Jason Rice, trời xanh lam) và A8 (Evan McKay, chân trời ấm), bỏ A10 (Anastasia Gulova).
  Khi chủ dự án chỉ nói "chưa được", đừng đoán quá một lần: gửi bảng ảnh mẫu có số cho chọn.
- Viền xấu hay góc tối thì cắt đi, đừng cố cứu.

**Why:** chủ dự án nói từng ý khi chấm ảnh Orion và M31, rồi duyệt hai bản đó.

**How to apply:** giá trị nằm trong `presets.py` (`COOL_SKY`, `nebula`, `galaxy`). Đổi preset là đổi gu, phải hỏi. Bản đã duyệt do gate canh, xem [[gate-va-cache]].
