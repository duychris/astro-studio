---
name: tach-ha-rgb
description: "Tách Ha/RGB: Ha = đỏ dư so với màu sao; thiên hà so với màu quanh nó; màu Ha cố định, không đoán từ ảnh"
metadata:
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-18
---

Tính năng 2 (`components.py`, nhánh `feature/tach-vung`). Những gì đã thử trên M42 Dwarf, Orion D600, M31 Dwarf:

- **Ha = R − k·G trên ảnh không sao, tuyến tính, sau SPCC.** k = trung vị R/G của sao trong chính ảnh (lớp sao =
  ảnh đủ − ảnh không sao, cộng sáng theo từng sao). Sau SPCC k ≈ 0,93–1,04. Orion D600 tách rất sạch.
- **Thiên hà phải so với màu ánh sáng quanh nó** (`ha_local`, bật sẵn trong preset `galaxy`): lõi M31 vàng hơn sao
  trung bình, so với sao thì cả lõi bị tính là Ha.
- **Màu của Ha cố định (1; 0,05; 0,05)**. Đoán từ ảnh ra (1; 0,5; 0,6) vì tinh vân phát xạ luôn trộn Ha với OIII/Hβ,
  không pixel nào là Ha thuần.
- **Đừng chặn Ha bằng G/0,05 hay B/0,05**: nhân nhiễu lên 20 lần, Ha bị hụt 11 %.
- Lớp RGB và Ha cần trọng số mềm s²/(s² + (3σ)²) trên bản làm mờ, rồi làm mờ rộng (20 px). Ngưỡng cứng
  hay làm mờ hẹp đều làm mép thiên hà lởm chởm khi tăng RGB.
- **Bão hoà RGB phải làm sau kéo giãn** (Lab, nhân theo tỉ phần RGB). Làm trên ảnh tuyến tính thì nhiễu
  màu thành mảng nâu/xanh loang trên M31.

**Why:** mỗi ý là một lần thử sai có đo, 2026-12-18.

**How to apply:** sửa `components.py` thì chạy `gate/components_synthetic.py` (gate gọi sẵn). Ảnh dual-band
(Ha + OIII) chưa thử: lúc đó nên tách thẳng theo kênh. Xem [[gate-va-cache]], [[gu-anh-cua-chu-du-an]].
