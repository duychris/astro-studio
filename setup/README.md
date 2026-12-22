# Cài máy mới (Windows)

Xin phép chủ dự án trước khi tải. Bản đang dùng:

1. **Siril 1.4.5**, cài vào `C:\Program Files\Siril`. Mở một lần để Siril tự tạo Python ở `%LOCALAPPDATA%\siril\venv`.
2. Gói Python trong venv đó: `PyQt6 6.12.1`, `numpy 2.5.5`, `astropy 8.0.3`, `opencv`, `scipy 1.18.1`, `torch` (CPU), `onnxruntime-directml 1.24.4`.
3. **StarNet2 2.6.2** (bản CLI): chỉ cần cho dự án cũ. Trỏ đường dẫn trong cài đặt Siril. Máy chủ dự án: `C:\Starnet\`.
4. **Model Cosmic Clarity AI4** ở `%LOCALAPPDATA%\siril\cosmic_clarity` (2,5 GB), tải bằng script Cosmic Clarity trong Siril.
5. **GraXpert 4** và script `GraXpert-AI.py` của Siril: chỉ cần khi chọn gỡ nền bằng GraXpert.
6. **Catalogue Gaia** để định vị và cân màu: `python -I setup/install_gaia.py "$env:LOCALAPPDATA\siril"`.
   Script chỉ tải các mảnh màu quanh Orion–Taurus và Andromeda; vùng trời khác phải thêm số mảnh vào danh sách trong file.

Xong thì chạy `python -s -m astrostudio tools`. Đường dẫn khác mặc định thì ghi vào `%APPDATA%\AstroStudio\tools.json`.

## Dựng bản standalone

```powershell
& "$env:LOCALAPPDATA\siril\venv\Scripts\python.exe" -s setup/build_portable.py
& "$env:LOCALAPPDATA\siril\venv\Scripts\python.exe" -s gate/portable.py
```

Lệnh đầu dựng `dist/SkyRadar Astro Studio/` (661 MB, khoảng 15 giây, không tải gì), lệnh sau kiểm bản đó. Mở app bằng `SkyRadar Astro Studio.exe` trong thư mục.
Đóng thành file setup: `python -s setup/build_installer.py` (cần Inno Setup 6: `winget install JRSoftware.InnoSetup`), mất vài phút tới 10 phút.
Icon do `setup/make_icon.py` vẽ ra `astrostudio/gui/icon.ico`; chỉ chạy lại khi muốn đổi hình.
Mỗi lần dựng thay hẳn bản cũ trong `dist/`; script không đụng thư mục nào không phải do nó tạo. Còn thiếu gì: [standalone.md](../docs/nghien-cuu/standalone.md).
