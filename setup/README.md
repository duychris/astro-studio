# Cài máy mới (Windows)

Xin phép chủ dự án trước khi tải. Bản đang dùng:

1. **Siril 1.4.5**, cài vào `C:\Program Files\Siril`. Mở một lần để Siril tự tạo Python ở `%LOCALAPPDATA%\siril\venv`.
2. Gói Python trong venv đó: `PyQt6 6.12.1`, `numpy 2.5.5`, `astropy 8.0.3`, `opencv`, `scipy 1.18.1`,
   `numba 0.68.1` với `llvmlite 0.50.0` (bộ ghép ảnh của app; thiếu thì app ghép bằng Siril).
3. **GraXpert 4** và script `GraXpert-AI.py` của Siril: chỉ cần cho dự án cũ gỡ nền bằng GraXpert.
4. **FFmpeg** (bản GPL-3 có x264, để xuất video timelapse và đưa vào bộ cài): `winget install Gyan.FFmpeg`.
5. **Catalogue Gaia** để định vị và cân màu: `python -I setup/install_gaia.py "$env:LOCALAPPDATA\siril"`.
   Script chỉ tải các mảnh màu quanh Orion–Taurus và Andromeda; vùng trời khác phải thêm số mảnh vào danh sách trong file.

Xong thì chạy `python -s -m astrostudio tools`. Đường dẫn khác mặc định thì ghi vào `%APPDATA%\AstroStudio\tools.json`.

## Dựng bản standalone

```powershell
& "$env:LOCALAPPDATA\siril\venv\Scripts\python.exe" -s setup/build_portable.py
& "$env:LOCALAPPDATA\siril\venv\Scripts\python.exe" -s gate/portable.py
```

Lệnh đầu dựng `dist/SkyRadar Astro Studio/` (1022 MB, gồm FFmpeg 231 MB, Numba và LLVM khoảng 130 MB; khoảng 30 giây, không tải gì), lệnh sau kiểm bản đó. Mở app bằng `SkyRadar Astro Studio.exe` trong thư mục.
Đóng thành file setup: `python -s setup/build_installer.py` (cần Inno Setup 6: `winget install JRSoftware.InnoSetup`), mất vài phút tới 10 phút.
Icon do `setup/make_icon.py` vẽ ra `astrostudio/gui/icon.ico`; chỉ chạy lại khi muốn đổi hình.
Mỗi lần dựng thay hẳn bản cũ trong `dist/`; script không đụng thư mục nào không phải do nó tạo. Còn thiếu gì: [standalone.md](../docs/nghien-cuu/standalone.md).

## Gửi bản mới cho người dùng

Phải được chủ dự án đồng ý trước: lệnh cuối đưa bản mới lên mạng, và mọi app đang dùng (từ 0.3.3) sẽ báo có bản mới ở lần mở sau.

1. Tăng `__version__` trong `astrostudio/__init__.py`, viết vài dòng "có gì mới" (vi, en) trong `setup/release_notes.json`, commit.
2. Dựng: `build_portable.py`, `gate/portable.py`, `build_installer.py` như trên.
3. `python -s setup/release.py prepare`: ký, ghi `site/public/update.json`, sửa link, số bản, dung lượng, SHA-256 trong `site/public/index.html`. Xem lại rồi commit.
4. `python -s setup/release.py publish`: đẩy bộ cài lên R2, tải lại để so, rồi `wrangler deploy` cả trang lẫn `update.json`, cuối cùng hỏi trang đúng như app hỏi.

**Khoá ký.** Lần đầu chạy `python -s setup/release.py key`. Khoá riêng nằm ở `%USERPROFILE%\.astro-studio\release.pem`, không bao giờ vào repo; khoá công khai được
ghi vào `astrostudio/updates.py` (`KEY`). Phải chép khoá riêng ra chỗ an toàn: mất nó thì các bản đang dùng từ chối mọi bản sau, người dùng phải tự tải bộ cài ở trang web.

**Đừng làm:** ghi đè file cũ trên R2, đổi `AppId`, hay bỏ các tham số `/WAITPID`, `/REOPEN`, `/PROJECT` trong `astro-studio.iss`. Bản đang dùng gọi trình cài bằng các tham số đó.

Muốn rút lại một bản lỗi: phát hành bản cao hơn. App không bao giờ tự lùi về số bản thấp hơn.
