---
name: ban-0-3-8-dung-va-phat-hanh
description: "Bản 0.3.8 đã gộp và kiểm, chưa dựng: chủ dự án giao phiên sau dựng và phát hành; làm ở worktree stack-tif, nhánh feat/ai-cham-dat"
metadata:
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-24
---

Chủ dự án, 2026-12-24: "Gộp và dựng 0.3.8", rồi đổi lại: "Chạy kiểm, lưu memory rồi dừng. Phiên sau sẽ build và publish".

**Why:** code của 0.3.8 không nằm ở `main` hay thư mục gốc; mở nhầm chỗ là dựng ra bản cũ.

**How to apply:**
- Làm trong `.claude/worktrees/stack-tif`, nhánh `feat/ai-cham-dat`. Đọc mục đầu `docs/HANDOFF.md` **của worktree đó** (bản ở thư mục gốc không có): các bước, kết quả kiểm, phần chưa thử.
- Lời trên cho dựng và phát hành 0.3.8. Chưa cho gộp `main` hay push GitHub.
- Phát hành theo [[phat-hanh-bo-cai]]. Xong thì xoá thẻ này và dòng của nó trong `MEMORY.md`, ở cả hai nơi.
