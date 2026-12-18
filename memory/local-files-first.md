---
name: local-files-first
description: "App giả định file nằm trên ổ máy; NAS chỉ là trường hợp riêng của chủ dự án"
metadata:
  type: feedback
  status: active
  agent: Claude
  last_verified: 2026-12-18
---

Phần lớn người dùng không có NAS, nên đừng tối ưu cho ổ mạng. Code thử lại khi đọc NAS vẫn giữ làm dự phòng.

**Why:** chủ dự án nói NAS "chỉ là với tao đang dùng thôi" (2026-12-18).

**How to apply:** dữ liệu của chủ dự án đọc ở `C:\Users\admin\SynologyDrive\Pictures\...`, **không** dùng ổ `Z:` (qua mạng công ty chỉ khoảng 0,4 MB/s).
File trong Synology Drive có thể mới là vỏ rỗng, đọc lần đầu sẽ tải về; kiểm dung lượng thật trước khi stack.
