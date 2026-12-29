# Việc cần làm khi sang Windows (0.5.0)

Viết 2026-12-29 trên máy Mac (Claude). Câu nhắc cho Claude: **"Đọc docs/viec-tren-windows.md ở nhánh feat/ngang-mobile rồi làm tiếp."** Xong việc nào thì đánh dấu việc đó; xong hết thì xoá tệp này.

Đang ở đâu: mã 0.5.0 nằm ở nhánh `feat/ngang-mobile`, chưa gộp `main`. Trên Mac 758 mục kiểm đạt. Hai bản Mac dựng, ký, công chứng ở GitHub, lần chạy 52551241827.

- [ ] **1. Lấy mã:** `git fetch`, rồi `git switch feat/ngang-mobile`, `git pull`.
- [ ] **2. Kiểm trên Windows:** `gate/run_parallel.py`. M31 và Orion ở đây phải khớp ảnh duyệt (trên Mac chúng lệch 134 và 122, `main` cũng vậy). Thêm `gate/gui_plaque.py`, `gate/gui_dust.py`, `gate/i18n_check.py`.
- [ ] **3. Nhìn tận mắt thanh thông tin:** xuất một ảnh có thanh và tên vật thể, xem chữ tiếng Việt có đủ dấu, đúng phông Segoe UI. Phần vẽ chữ này chưa từng chạy trên Windows.
- [ ] **4. Hai bản Mac:** mở studio.skyradar.vn. Nếu trang còn ghi Mac 0.4.0 thì đưa lên:
  - Chờ cả lần chạy 52551241827 xanh, gồm phần kiểm cửa sổ và phần xử lý ảnh. GitHub giữ tệp tới 2027-01-12.
  - `gh run download 52551241827 --name mac-arm64 --dir dist/mac` và `--name mac-intel`.
  - Trong `site/`: `npx wrangler r2 object put "astro-studio-releases/<tên tệp>" --remote --file <đường dẫn>` cho từng tệp. Tải lại từ trang, so SHA-256. Không ghi đè tệp 0.4.0.
  - `python -s setup/mac_page.py 0.5.0 <arm64.dmg> <intel.dmg>`, xem lại hai trang, commit, `npx wrangler deploy`.
- [ ] **5. Bộ cài Windows:** `setup/build_portable.py`, `gate/portable.py`, `setup/build_installer.py`. Bản `.zip` nén từ `dist/SkyRadar Astro Studio/`; `release.py` không sửa dòng `.zip` trên trang, phải sửa tay (link, dung lượng, SHA-256, cả hai thứ tiếng).
- [ ] **6. Phát hành Windows:** chủ dự án gật đầu rồi mới làm. `setup/release.py prepare` (cần khoá `release.pem` trên máy Windows), xem lại, commit, `setup/release.py publish`. Làm sau việc 4: lệnh này đọc số bản Mac trên trang để báo cho người dùng Mac.
- [ ] **7. Bản Linux 0.5.0 (nếu muốn):** `gh workflow run linux.yml --ref feat/ngang-mobile`. Kiểm chữ của thanh thông tin.
- [ ] **8. Gộp vào `main`:** hỏi chủ dự án trước.

Còn thiếu so với bản điện thoại: xem [so-sanh-dien-thoai.md](so-sanh-dien-thoai.md).
