---
name: gate-va-cache
description: "Chỉ chạy gate khi cần thiết, đúng phần vừa sửa; gate đủ một lần trước khi gộp vào main; cache theo tham số và version"
metadata:
  type: reference
  status: active
  agent: Claude
  last_verified: 2026-12-26
---

- **Chỉ chạy gate khi cần thiết** (chủ dự án chốt 2026-12-26: "Giảm tần suất gate đi", "chỉ gate khi cần thiết"). Đang làm thì chỉ chạy bài kiểm dính tới phần vừa sửa.
  Gate đủ chạy một lần, ngay trước khi gộp vào `main` hay phát hành; M31 phải lệch 0. Luật đầy đủ ở `AGENTS.md` mục 3.
  **Why:** gate đủ mất 15 đến 30 phút và chiếm máy, làm chậm cả việc xử lý ảnh đang chạy.
  **How to apply:** đừng chạy lại gate đủ sau mỗi lần sửa thêm; gom các sửa đổi rồi chạy một lượt. Đang xử lý ảnh thật thì hoãn gate.
- `gate/run_parallel.py` không nhận tham số nào: gõ `--help` là nó chạy luôn cả bộ.
- Khoá cache nối chuỗi: đổi tham số hoặc `version` của một bước thì mọi bước sau chạy lại.
- Thêm tham số **tuỳ chọn** với mặc định "không đổi gì" thì dự án cũ giữ nguyên cache. Tăng `version` thì dự án cũ phải chạy lại AI rất lâu.
- `gate/data/` chỉ có trên PC Windows của chủ dự án, không lên git.
- Nhiều phiên cùng sửa một thư mục: file đổi giữa lúc gate chạy là gate báo lỗi giả (gặp hai lần 2026-12-22). Muốn kết quả chắc và commit đúng
  phần mình: tạo worktree tạm ở HEAD, chỉ đưa các đoạn của mình vào, chạy gate ở đó với `ASTRO_GATE_DATA`, rồi mới commit.
- Đang sửa mã mà chạy lại dự án thử thì dùng `run --from <bước> --force`. Chạy tiếp không `--force` sẽ lấy file của bản mã trước ở các bước sau (`cached, skip`), ảnh cuối trộn hai bản mã: M42 hiện mảng hồng giả ngày 2026-12-31.
