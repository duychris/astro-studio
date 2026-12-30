---
name: ngung-dai-la-set-khac
description: "Chuỗi ảnh có chỗ ngừng dài thì ngắt thành set riêng, không ghép qua chỗ ngừng (timelapse, startrail, test)"
metadata:
  type: feedback
  status: active
  agent: Claude
  last_verified: 2026-12-31
---

Chỗ máy ngừng chụp lâu là ranh giới giữa hai set. Không ghép hai bên thành một video hay một ảnh startrail, kể cả khi test.

**Why:** chủ dự án nói "Cái đoạn ngừng dài thì ngắt - vì nó là của 1 set khác" (2026-12-23), lúc agent gộp 329 tấm D4 qua các chỗ nghỉ 51 và 66 giây.
Đo trên bộ D4: máy bị đổi khung sau chỗ nghỉ 27 giây (trước `CHI_6431`) và 33 giây (trước `CHI_6574`), nhưng đứng yên qua chỗ nghỉ 44 giây
(trước `CHI_6333`). Khung đổi thì đèn dưới thung lũng bị coi là sao đang chạy, đường chân trời sai theo.

**How to apply:**
- `scan.timelapse_runs()` ngắt khi nghỉ quá 30 giây so với nhịp thường. `scan.trail_runs()` ngắt sớm hơn, quá 8 giây, vì vệt sao bị hở.
- Test bằng folder nhiều đêm: lấy danh sách set từ hai hàm này, đừng tự chọn dải số file.
- Dark lẫn trong folder: kiểm từng tấm. `CHI_6964` là ảnh cảnh nằm giữa 59 tấm dark, gộp vào là in bóng lên cả bộ.

- Trang Nhập ảnh dùng `scan.sittings()`: lấy nhịp chụp ngay quanh chỗ nghỉ, và cắt khi máy bị xoay dù nghỉ ngắn. Xem [[nhap-hai-che-do]].

**Máy cũng có thể lệch mà không ngừng chụp.** Từ `CHI_6365` khung nhảy gần một phần mười bề rộng, nhịp vẫn đều 21 giây. Vệt sao 288 tấm ghép qua chỗ đó
thì núi nhân đôi, đất vá mảng (dự án `D4-3` của chủ dự án, 2026-12-30). Chủ dự án duyệt cách làm: app báo từ tấm nào và có nút chỉ lấy phần dài hơn, không tự bỏ.
`framecheck.moved()` nhận chỗ này. Bẫy: đất trôi đều trên tracker và tấm dark toàn nhiễu đều từng bị nhận nhầm, đã có bài kiểm.

Xem thêm [[timelapse]], [[vet-sao]].
