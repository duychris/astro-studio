---
name: gate-va-cache
description: "Ảnh đã duyệt được canh từng pixel; cache theo tham số và version"
metadata:
  type: reference
  status: active
  agent: Claude
  last_verified: 2026-12-22
---

- Sửa engine xong chạy `gate/run_gate.py`. M31 phải lệch 0. Chỉ sửa giao diện, chữ, tài liệu thì không cần (chủ dự án chốt 2026-12-23, luật đầy đủ ở `AGENTS.md` mục 3).
- Khoá cache nối chuỗi: đổi tham số hoặc `version` của một bước thì mọi bước sau chạy lại.
- Thêm tham số **tuỳ chọn** với mặc định "không đổi gì" thì dự án cũ giữ nguyên cache. Tăng `version` thì dự án cũ phải chạy lại AI rất lâu.
- `gate/data/` chỉ có trên PC Windows của chủ dự án, không lên git.
- Nhiều phiên cùng sửa một thư mục: file đổi giữa lúc gate chạy là gate báo lỗi giả (gặp hai lần 2026-12-22). Muốn kết quả chắc và commit đúng
  phần mình: tạo worktree tạm ở HEAD, chỉ đưa các đoạn của mình vào, chạy gate ở đó với `ASTRO_GATE_DATA`, rồi mới commit.
