# Changelog

## 2026-12-18 (Claude)

- Chốt giấy phép: Astro Studio miễn phí, mở mã nguồn GPL-3.0-or-later; thêm `LICENSE`.
- Chuyển dự án sang repo riêng `astro-studio`; thêm AGENTS.md, memory, bàn giao, `gate/run_gate.py`, `Astro Studio.cmd`.
- Siril không còn bật cửa sổ đen khi mở app bằng `Astro Studio.cmd`.
- Tự san nền (`flatten_bg`) cho máy ảnh không có flat, có công tắc ở trang Màu & nền và cờ `--flatten / --no-flatten`.
- Thanh "Làm mịn vùng mờ" và "Khoảng điểm đen".
- % tiến trình thật khi làm nét / khử nhiễu; nút Dừng tắt cả Siril và AI.
- Ghép stack: viền ít frame không còn bị tính như đủ frame (`edge_depth`); ghép được khi chỉ có một stack.
- v0.2: giao diện PyQt6 7 bước, luồng máy ảnh RAW, thanh trượt ánh sáng / màu / nền / sao / màu tinh vân, xem trước từng bước.
- v0.1: engine + CLI, dựng lại đúng M31 và Orion đã duyệt.
