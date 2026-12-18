---
name: gu-anh-cua-chu-du-an
description: "Gu ảnh đã duyệt: nền trời sáng, xanh lạnh ngả tím; ít sao nhỏ, giữ sao lớn; màu SPCC"
metadata:
  type: feedback
  status: active
  agent: Claude
  last_verified: 2026-12-18
---

- Nền trời **sáng**, tông **blue/magenta, xanh lạnh**. Không để nền đỏ hay nâu: chủ dự án thấy AI hay làm nền bị đỏ.
- Dọn bớt sao thừa nhỏ cho trời sạch, ưu tiên giữ sao lớn.
- Cân màu bằng SPCC.
- Viền xấu hay góc tối thì cắt đi, đừng cố cứu.

**Why:** chủ dự án nói từng ý khi chấm ảnh Orion và M31, rồi duyệt hai bản đó.

**How to apply:** giá trị nằm trong `presets.py` (`COOL_SKY`, `nebula`, `galaxy`). Đổi preset là đổi gu, phải hỏi. Bản đã duyệt do gate canh, xem [[gate-va-cache]].
