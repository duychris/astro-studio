---
name: so-tam-ngan-ha
description: "Ghép 30, 60, 100 hay 200 tấm Ngân Hà trên tripod: trời mịn hơn nhưng chỗ giáp núi nhoè; mặc định 30 tấm cho lượt dài; dark hầu như không đổi trên D4"
metadata:
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-30
---

Lượt Ngân Hà dài trên 45 tấm thì app mặc định lấy 30 tấm liền nhau, người dùng kéo chọn đoạn khác hoặc lấy cả lượt.

**Why:** chủ dự án nói "Stack ảnh (nhất là milkyway thì thật ra 100 200 ảnh lại ko ngon bằng 30 lights 30 darks, cân nhắc chuyện này" (2026-12-30).
Đo trên bộ D4 (20 mm, 15 s, ISO 3200, tripod, 59 dark, cùng mốc giữa):

| Số tấm | Cỡ sao giữa (px) | Góc trái | Sát núi | Nhiễu hạt mịn | Nhiễu mảng lớn | Nhiễu màu |
|---|---|---|---|---|---|---|
| 30 | 2,55 | 3,58 | 2,67 | 75 | 35,1 | 89 |
| 60 | 2,53 | 3,52 | 2,72 | 58 | 32,1 | 64 |
| 100 | 2,53 | 3,51 | 2,68 | 49,5 | 31,8 | 52 |
| 200 | 2,54 | 3,55 | 2,71 | 41,5 | 31,2 | 40 |

- Sao không nhoè đi khi ghép nhiều. Nhiễu hạt và nhiễu màu giảm tiếp, nhiễu mảng lớn gần như đứng yên từ 60 tấm.
- Chỗ trời giáp núi thì nhoè dần vì trời xoay: 30 tấm còn thấy sườn núi, 200 tấm mất hẳn. Đây là phần ý chủ dự án đúng.
- **Dark hay không dark** (cùng bộ D4, 30 và 60 tấm): nhiễu hạt mịn 75,4 so với 76,4 và 57,9 so với 58,4; cỡ sao và nhiễu mảng lớn như nhau, soi mắt không phân biệt được.
  Số tấm quyết định, dark thì không. Chỉ đo phần trời, và D4 vốn ít điểm nóng: máy khác, đêm nóng, phơi dài chưa đo.
- Mới đo trên một bộ, máy đặt trên tripod. Máy trên tracker chưa đo.

**How to apply:** đừng nói "càng nhiều càng tốt" hay "30 là tốt nhất" trong app. Chữ đang dùng nói cả hai mặt: trời mịn hơn, chân trời nhoè đi.
Số tấm ở `gui/pages/howmany.py` (PART, LONG). Xem [[tripod-va-tracker]], [[nhap-hai-che-do]], [[ngung-dai-la-set-khac]].
