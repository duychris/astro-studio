# Phần mềm và model của bên khác

| Thành phần | Cách dùng | Giấy phép | Lưu ý khi phát hành |
|---|---|---|---|
| `astrostudio/vendor/CosmicClarity_Native.py` | Chép trong repo, có sửa. Engine gốc © SetiAstro, bản Siril © Adrian Knagg-Baugh 2026, v1.3.0 | GPL-3.0-or-later (ghi trong file) | Giữ nguyên phần bản quyền; phát hành phải kèm mã nguồn và nói rõ chỗ sửa (`vendor/astrostudio.patch`) |
| PyQt6 | Thư viện giao diện | GPL-3.0 hoặc bản thương mại | App phát hành kèm PyQt6 phải hợp với GPL, hoặc mua giấy phép |
| Siril | Gọi qua `siril-cli` | GPL-3.0 | Kèm bộ cài được nếu theo GPL |
| StarNet2, GraXpert, model Cosmic Clarity | Cài riêng trên máy, không nằm trong repo | **Chưa kiểm** | Kiểm trước v1.0; phương án dự phòng: tải từ nguồn chính thức ở lần chạy đầu |

Chưa chọn giấy phép cho code Astro Studio. Phải chọn trước khi đưa công khai.
