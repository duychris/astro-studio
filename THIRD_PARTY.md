# Phần mềm và model của bên khác

| Thành phần | Cách dùng | Giấy phép | Lưu ý khi phát hành |
|---|---|---|---|
| `astrostudio/vendor/CosmicClarity_Native.py` | Chép trong repo, có sửa. Engine gốc © SetiAstro, bản Siril © Adrian Knagg-Baugh 2026, v1.3.0 | GPL-3.0-or-later (ghi trong file) | Giữ nguyên phần bản quyền; phát hành phải kèm mã nguồn và nói rõ chỗ sửa (`vendor/astrostudio.patch`) |
| PyQt6 | Thư viện giao diện | GPL-3.0 hoặc bản thương mại | Đã hợp: Astro Studio theo GPL, không cần mua giấy phép |
| Siril | Gọi qua `siril-cli` | GPL-3.0 | Kèm bộ cài được nếu theo GPL |
| StarNet2, GraXpert, model Cosmic Clarity | Cài riêng trên máy, không nằm trong repo | **Chưa kiểm** | Kiểm trước v1.0; phương án dự phòng: tải từ nguồn chính thức ở lần chạy đầu. GraXpert chỉ còn cho dự án cũ: gỡ nền nay có cách tự viết (`background.py`), nên bộ cài không cần kèm GraXpert |

Code Astro Studio: **GPL-3.0-or-later** (file [LICENSE](LICENSE)). Chốt 2026-12-18: app miễn phí và mở mã nguồn.
Thư viện thêm vào sau phải hợp GPL-3 (MIT, BSD, Apache-2.0, LGPL, GPL đều được).
