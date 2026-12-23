# Phần mềm và model của bên khác

| Thành phần | Cách dùng | Giấy phép | Lưu ý khi phát hành |
|---|---|---|---|
| PyQt6 | Thư viện giao diện | GPL-3.0 hoặc bản thương mại | Đã hợp: Astro Studio theo GPL, không cần mua giấy phép |
| Siril | Gọi qua `siril-cli` | GPL-3.0 | Kèm bộ cài được nếu theo GPL |
| GraXpert | Cài riêng, chỉ cho dự án cũ | Phần mềm GPL-3.0; model chưa kiểm | Bộ cài không cần kèm: gỡ nền nay có cách tự viết (`background.py`) |
| FFmpeg | Tuỳ chọn, gọi qua `ffmpeg` (`video.py`) | LGPL-2.1+ hoặc GPL-3.0+ (bản có `libx264`) | Xuất video timelapse MP4; bộ cài sau này kèm bản GPL-3 hoặc dùng bản có sẵn trên máy |

Code Astro Studio: **GPL-3.0-or-later** (file [LICENSE](LICENSE)). Chốt 2026-12-18: app miễn phí và mở mã nguồn.
Thư viện thêm vào sau phải hợp GPL-3 (MIT, BSD, Apache-2.0, LGPL, GPL đều được).
