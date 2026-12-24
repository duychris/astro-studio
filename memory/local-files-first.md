---
name: local-files-first
description: "Ảnh của chủ dự án nằm ở C:\\Users\\admin\\Downloads, quét ở đó; app giả định file nằm trên ổ máy, NAS chỉ là trường hợp riêng"
metadata:
  type: feedback
  status: active
  agent: Claude
  last_verified: 2026-12-24
---

Phần lớn người dùng không có NAS, nên đừng tối ưu cho ổ mạng. Code thử lại khi đọc NAS vẫn giữ làm dự phòng.

**Why:** chủ dự án nói NAS "chỉ là với tao đang dùng thôi" (2026-12-18).

**How to apply:** cần ảnh để thử thì quét `C:\Users\admin\Downloads` (cả thư mục con), đừng hỏi. Chủ dự án (2026-12-24): "Ảnh sẽ nằm trong users/admin/downloads. Quét ở đấy là ra".
Chỉ đọc, không sửa hay xoá file gốc. Chỗ cũ là `C:\Users\admin\SynologyDrive\Pictures\...`. **Không** dùng ổ `Z:` (qua mạng công ty chỉ khoảng 0,4 MB/s).
File trong Synology Drive có thể mới là vỏ rỗng, đọc lần đầu sẽ tải về; kiểm dung lượng thật trước khi stack.
