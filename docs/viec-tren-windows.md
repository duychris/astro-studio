# Việc cần làm khi sang Windows (0.5.0)

Viết 2026-12-29 trên máy Mac (Claude). Câu nhắc cho Claude: **"Đọc docs/viec-tren-windows.md ở nhánh feat/ngang-mobile rồi làm tiếp."** Xong việc nào thì đánh dấu việc đó; xong hết thì xoá tệp này.

Đang ở đâu: mã 0.5.0 nằm ở nhánh `feat/ngang-mobile`, chưa gộp `main`. Trên Mac 758 mục kiểm đạt. Hai bản Mac dựng, ký, công chứng ở GitHub, lần chạy 52551241827.

- [x] **1. Lấy mã:** `git fetch`, rồi `git switch feat/ngang-mobile`, `git pull`.
- [x] **2. Kiểm trên Windows** (xong 2026-12-29: 801 mục đạt ở 960dde5, M31 và Orion lệch 0; `gui_plaque`, `gui_dust`, `gui_timelapse` hai thứ tiếng, `gui_land`, `i18n_check` đạt)**:** `gate/run_parallel.py`. M31 và Orion ở đây phải khớp ảnh duyệt (trên Mac chúng lệch 134 và 122, `main` cũng vậy). Thêm `gate/gui_plaque.py`, `gate/gui_dust.py`, `gate/i18n_check.py`.
- [x] **3. Nhìn tận mắt thanh thông tin** (xong 2026-12-29: đúng Segoe UI, đủ dấu, cả ở bản đóng gói; chủ dự án bảo đổi dấu hiệu trên thanh thành logo app, đã đổi ở 4b03eb5)**:** xuất một ảnh có thanh và tên vật thể, xem chữ tiếng Việt có đủ dấu, đúng phông Segoe UI. Phần vẽ chữ này chưa từng chạy trên Windows.
- [ ] **4. Hai bản Mac:** mở studio.skyradar.vn. Nếu trang còn ghi Mac 0.4.0 thì đưa lên:
  - **2026-12-29:** lần chạy đang dùng là 52567999834 (mã 960dde5, có logo app và "Giữ bụi" hết ám màu). Ba lần trước (52551241827, 52558811683, 52564334098) bỏ: mã cũ, và GitHub hết máy chip Apple nên tự huỷ sau 15 phút chờ. Lại bị thế thì `gh run rerun 52567999834 --failed`.
  - Chờ cả lần chạy 52567999834 xanh, gồm phần kiểm cửa sổ và phần xử lý ảnh. GitHub chỉ giữ tệp hai tuần.
  - Đã tải về `dist/mac/` của worktree `ngang-mobile` (2026-12-30), SHA-256 khớp nhật ký dựng:
    `mac-arm64/SkyRadar-Astro-Studio-0.5.0-mac-arm64.dmg`, 175.375.030 byte, `854c603dbe883e68a0ef2e934f9223dadf949f990e4feb55910c3c4fbfef2f6c`;
    `mac-intel/SkyRadar-Astro-Studio-0.5.0-mac-intel.dmg`, 200.105.203 byte, `336dad07d86ce93206d1c046c767ebbf5dd8764abd58b6ab5c36362a93ce32f7`.
  - Kiểm trên máy Mac của GitHub: Intel phần xử lý ảnh 794 mục đạt, Apple công chứng đạt. Ba lượt kia (Intel cửa sổ, chip Apple cửa sổ và xử lý ảnh) bị huỷ vì hết máy, đang chạy lại (PENDING). M31 và Orion không kiểm được ở đó, vì ảnh mẫu không nằm trên GitHub.
  - Trong `site/`: `npx wrangler r2 object put "astro-studio-releases/<tên tệp>" --remote --file <đường dẫn>` cho từng tệp. Tải lại từ trang, so SHA-256. Không ghi đè tệp 0.4.0.
  - `python -s setup/mac_page.py 0.5.0 <arm64.dmg> <intel.dmg>`, xem lại hai trang, commit, `npx wrangler deploy`.
- [x] **5. Bộ cài Windows** (xong 2026-12-29, dựng từ 960dde5, có logo app và "Giữ bụi" hết ám màu; `gate/portable.py` đạt; đã cài đè trên máy chủ dự án; trang tải chưa sửa)**:** trong `dist/` của worktree `ngang-mobile`:
  - `SkyRadar-Astro-Studio-0.5.0-setup.exe`, 199.434.101 byte, SHA-256 `1721938c1d353b7ec328a79265b21b1c82756500f982af61a518a6fa3a0b6b00`
  - `SkyRadar-Astro-Studio-0.5.0-windows.zip`, 286.702.072 byte, SHA-256 `38b784e433c7c8ecec6327e8b89477e03a672fd23ea03d22e9e0e3a3db7206fe`
  - Cách làm: `setup/build_portable.py`, `gate/portable.py`, `setup/build_installer.py`. Bản `.zip` nén từ `dist/SkyRadar Astro Studio/` **sau khi** làm bộ cài (bước đó biên dịch sẵn mã Python: 6.945 tệp, không phải 4.068); `release.py` không sửa dòng `.zip` trên trang, phải sửa tay (link, dung lượng, SHA-256, cả hai thứ tiếng).
- [ ] **6. Phát hành Windows:** chủ dự án gật đầu rồi mới làm. `setup/release.py prepare` (cần khoá `release.pem` trên máy Windows), xem lại, commit, `setup/release.py publish`. Làm sau việc 4: lệnh này đọc số bản Mac trên trang để báo cho người dùng Mac.
- [ ] **7. Bản Linux 0.5.0 (nếu muốn):** `gh workflow run linux.yml --ref feat/ngang-mobile`. Kiểm chữ của thanh thông tin.
- [ ] **8. Gộp vào `main`:** hỏi chủ dự án trước.

Còn thiếu so với bản điện thoại: xem [so-sanh-dien-thoai.md](so-sanh-dien-thoai.md).
