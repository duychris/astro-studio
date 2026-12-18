---
name: ghep-stack-khac-may
description: "Ghép stack khác máy: gain theo sao, nền theo trời trống; hồi quy pixel và ma trận 3x3 đều hỏng"
metadata:
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-18
---

Ghép stack khác máy theo plate solve (`stages_wcs.py`, `wcsalign.py`): những gì đã thử trên Dwarf 3 M42 và Sony A7 Orion.

- **Gain mỗi kênh lấy từ sao chung** (đo sáng trong vòng tròn quanh sao). **Chênh lệch nền** khớp bằng đa thức trên vùng trời
  trống, rồi cho nhạt dần ra ngoài vùng chồng.
- **Đừng hồi quy theo pixel**: tinh vân (Ha, OIII) mỗi máy thấy một kiểu, sẽ kéo lệch gain; lõi M42 bị tối và nhạt đi.
- **Ma trận màu 3×3 không tin được**: vùng chồng ít màu, nên các hệ số chéo ra tới 2–30 lần hệ số chính. Code tự lùi về một gain mỗi kênh.
- Đa thức nền bậc 2 khớp trên vùng chồng nhỏ mà kéo ra cả khung sẽ vọt. Ở mosaic, bậc 0 cũng để lộ đường nối nếu stack chưa gỡ
  nền. Cách đúng là nhạt dần ra ngoài vùng chồng (`taper`).
- Đo độ lệch sao bằng tâm có cửa sổ Gauss theo FWHM. Tâm thô ra 0,36 px, trong khi lệch thật chỉ 0,09 px.

**Why:** mỗi ý trên là một lần làm sai rồi đo lại, 2026-12-18.

**How to apply:** khi sửa phần ghép, hoặc khi làm pano (tính năng 1), dùng lại `photometric_fit` và giữ thứ tự: sao trước,
nền sau. Xem [[pano-khong-dung-gps]].
