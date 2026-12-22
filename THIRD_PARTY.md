# Phần mềm và model của bên khác

| Thành phần | Cách dùng | Giấy phép | Lưu ý khi phát hành |
|---|---|---|---|
| `astrostudio/vendor/CosmicClarity_Native.py` | Chép trong repo, có sửa. Engine gốc © SetiAstro, bản Siril © Adrian Knagg-Baugh 2026, v1.3.0 | GPL-3.0-or-later (ghi trong file) | Giữ nguyên phần bản quyền; phát hành phải kèm mã nguồn và nói rõ chỗ sửa (`vendor/astrostudio.patch`) |
| PyQt6 | Thư viện giao diện | GPL-3.0 hoặc bản thương mại | Đã hợp: Astro Studio theo GPL, không cần mua giấy phép |
| Siril | Gọi qua `siril-cli` | GPL-3.0 | Kèm bộ cài được nếu theo GPL |
| StarNet2 | Cài riêng, app gọi qua Siril | Riêng của tác giả (bản 2026-09-07) | **Cấm gói kèm.** App được tải giúp từ trang chính thức sau khi người dùng đọc và đồng ý điều khoản |
| Model Cosmic Clarity AI4 | Cài riêng trên máy | Độc quyền; README của SASpro ghi chỉ được dùng trong SASpro | **Chưa được dùng trong bản phát hành** khi chưa có đồng ý bằng văn bản. Chi tiết: [docs/nghien-cuu/standalone.md](docs/nghien-cuu/standalone.md) |
| GraXpert | Cài riêng, chỉ cho dự án cũ | Phần mềm GPL-3.0; model chưa kiểm | Bộ cài không cần kèm: gỡ nền nay có cách tự viết (`background.py`) |

Code Astro Studio: **GPL-3.0-or-later** (file [LICENSE](LICENSE)). Chốt 2026-12-18: app miễn phí và mở mã nguồn.
Thư viện thêm vào sau phải hợp GPL-3 (MIT, BSD, Apache-2.0, LGPL, GPL đều được).
