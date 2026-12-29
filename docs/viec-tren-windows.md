# Việc cần làm khi sang Windows (0.5.0)

Viết 2026-12-29 trên máy Mac (Claude). Câu nhắc cho Claude: **"Đọc docs/viec-tren-windows.md ở nhánh feat/ngang-mobile rồi làm tiếp."** Xong việc nào thì đánh dấu việc đó; xong hết thì xoá tệp này.

Đang ở đâu: mã 0.5.0 nằm ở nhánh `feat/ngang-mobile`, chưa gộp `main`. Trên Mac 758 mục kiểm đạt. Hai bản Mac dựng, ký, công chứng ở GitHub, lần chạy 52551241827.

- [x] **1. Lấy mã:** `git fetch`, rồi `git switch feat/ngang-mobile`, `git pull`.
- [x] **2. Kiểm trên Windows** (xong 2026-12-29: 796 mục đạt, M31 và Orion lệch 0; `gui_plaque`, `gui_dust`, `gui_timelapse` hai thứ tiếng, `gui_land`, `i18n_check` đạt)**:** `gate/run_parallel.py`. M31 và Orion ở đây phải khớp ảnh duyệt (trên Mac chúng lệch 134 và 122, `main` cũng vậy). Thêm `gate/gui_plaque.py`, `gate/gui_dust.py`, `gate/i18n_check.py`.
- [x] **3. Nhìn tận mắt thanh thông tin** (xong 2026-12-29: đúng Segoe UI, đủ dấu, cả ở bản đóng gói; chủ dự án bảo đổi dấu hiệu trên thanh thành logo app, đã đổi ở 4b03eb5)**:** xuất một ảnh có thanh và tên vật thể, xem chữ tiếng Việt có đủ dấu, đúng phông Segoe UI. Phần vẽ chữ này chưa từng chạy trên Windows.
- [ ] **4. Hai bản Mac:** mở studio.skyradar.vn. Nếu trang còn ghi Mac 0.4.0 thì đưa lên:
  - **2026-12-29: lần chạy 52551241827 không dùng được nữa.** GitHub hết máy nên không dựng được bản chip Apple, và mã của lần đó (f52c085) chưa có logo app trên thanh thông tin. Phải đẩy nhánh lên GitHub rồi `gh workflow run mac.yml --ref feat/ngang-mobile`, thay số lần chạy ở các dòng dưới.
  - Chờ cả lần chạy 52551241827 xanh, gồm phần kiểm cửa sổ và phần xử lý ảnh. GitHub giữ tệp tới 2027-01-12.
  - `gh run download 52551241827 --name mac-arm64 --dir dist/mac` và `--name mac-intel`.
  - Trong `site/`: `npx wrangler r2 object put "astro-studio-releases/<tên tệp>" --remote --file <đường dẫn>` cho từng tệp. Tải lại từ trang, so SHA-256. Không ghi đè tệp 0.4.0.
  - `python -s setup/mac_page.py 0.5.0 <arm64.dmg> <intel.dmg>`, xem lại hai trang, commit, `npx wrangler deploy`.
- [x] **5. Bộ cài Windows** (xong 2026-12-29, dựng từ 4b03eb5, `gate/portable.py` đạt; đã cài đè lên bản 0.4.0, bản đã cài cũng đạt; trang tải chưa sửa. Nếu sửa "Giữ bụi" cho M42 thì phải dựng lại, xem HANDOFF)**:** trong `dist/` của worktree `ngang-mobile`:
  - `SkyRadar-Astro-Studio-0.5.0-setup.exe`, 199.450.419 byte, SHA-256 `c48a8c121f58b374d5eba0b571e9fae909f3d73be3b4c82a0c8ca354452df40f`
  - `SkyRadar-Astro-Studio-0.5.0-windows.zip`, 286.701.732 byte, SHA-256 `c1a99a1ab480bccb80f1f80f4442e2cec9c40070e1e2dc391aa6650a7a3be02a`
  - Cách làm: `setup/build_portable.py`, `gate/portable.py`, `setup/build_installer.py`. Bản `.zip` nén từ `dist/SkyRadar Astro Studio/`; `release.py` không sửa dòng `.zip` trên trang, phải sửa tay (link, dung lượng, SHA-256, cả hai thứ tiếng).
- [ ] **6. Phát hành Windows:** chủ dự án gật đầu rồi mới làm. `setup/release.py prepare` (cần khoá `release.pem` trên máy Windows), xem lại, commit, `setup/release.py publish`. Làm sau việc 4: lệnh này đọc số bản Mac trên trang để báo cho người dùng Mac.
- [ ] **7. Bản Linux 0.5.0 (nếu muốn):** `gh workflow run linux.yml --ref feat/ngang-mobile`. Kiểm chữ của thanh thông tin.
- [ ] **8. Gộp vào `main`:** hỏi chủ dự án trước.

Còn thiếu so với bản điện thoại: xem [so-sanh-dien-thoai.md](so-sanh-dien-thoai.md).
