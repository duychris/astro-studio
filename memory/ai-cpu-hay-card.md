---
name: ai-cpu-hay-card
description: "Làm nét/khử nhiễu: CPU nhanh hơn card Intel UHD, nhưng đổi thiết bị là đổi ảnh cuối; cách đo cho đúng"
metadata:
  node_type: memory
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-18
  originSessionId: e4ee35c0-b453-4342-a527-249652f6b3c3
  modified: 2026-12-18T10:57:17.135Z
---

Trên laptop của chủ dự án (i9-10880H, Intel UHD), Cosmic Clarity chạy bằng CPU (ONNX Runtime) nhanh hơn DirectML trên card:
làm nét 1,2 lần, khử nhiễu 1,5 lần. Chạy CPU và card song song thì chậm hơn chỉ chạy CPU, vì hai bên chung nguồn và nhiệt.

**Đổi thiết bị là đổi ảnh cuối.** Ở bước AI hai cách chỉ lệch 6e-5, nhưng M31 hoàn thiện lệch tối đa 324/65535
(0,46 % số điểm lệch quá 2, mắt không thấy). Vì vậy tham số `device` của `sharpen`/`denoise` mặc định `auto` (card,
như ảnh đã duyệt); mẫu dự án mới ghi `fastest`. Bản nhẹ (`lite`) luôn `fastest`.

Lựa chọn của `fastest` được nhớ trong `%LOCALAPPDATA%\siril\cosmic_clarity\astrostudio_device.json`. Xoá file để đo lại.
File này cũng là nguồn số cho cảnh báo thời gian ở trang Chạy (`aispeed.estimate`: giây mỗi ô × 2 lượt × số ô × 1,15).
Bản nhẹ trên ảnh 24 MP (D600, CPU): 524 giây so với 1577 giây của bản đầy đủ, xem 100 % không khác; ước tính của app
(9 phút) khớp số đo. Chủ dự án chốt 2026-12-18 "dùng Nhanh là đủ": dự án mới mặc định `lite: true`, dự án cũ
giữ bản đầy đủ. `off: true` tắt hẳn bước AI. `off` và `lite` chỉ ghi khoá khi bật, nên bỏ đi thì cache cũ dùng lại được.

**Why:** gate `--full` chỉ cho lệch 2/65535, và luật là ảnh đã duyệt không đổi.
**How to apply:** muốn tăng tốc AI thì đo trên cả ảnh, chạy một mình. Số cũ 457/1098 giây của M42 bị đội gấp đôi vì
M42 và Orion chạy cùng lúc. Liên quan [[gate-va-cache]], [[bay-siril-va-ai]].
