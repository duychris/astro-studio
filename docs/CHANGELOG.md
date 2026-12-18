# Changelog

## 2026-12-18 (Claude, nhánh `feature/tach-vung`)

- Tách ảnh thành lớp Ha, RGB và nền trời để chỉnh riêng: nhóm thanh "Ha và RGB" (Độ mạnh Ha, Màu Ha, Độ sáng RGB,
  Bão hoà RGB, Ngưỡng tách Ha) và ô "Xem lớp" (Ảnh / Ha / RGB / Nền / Sao) ở trang Hoàn thiện. Nhóm "Tách nền" đổi
  tên thành "Nền trời" và nhận thêm thanh Tông nền lạnh.
- Gate kiểm thêm bài giả lập tách Ha / RGB (`gate/components_synthetic.py`).

## 2026-12-18 (Claude, nhánh `feature/khop-pixel-wcs`)

- Ghép stack từ mọi máy, ống kính, đêm chụp theo plate solve: bước `combine` có `align: wcs`, trang Nhập có chế độ
  "Ghép stack có sẵn", CLI có `--align wcs --frame --ref`. Sao khớp khoảng 0,1 px; độ sáng và màu cân theo sao chung.
- Gate kiểm thêm bài giả lập ghép theo plate solve; `ASTRO_GATE_DATA` để chạy gate từ worktree.
- Trang QC: cột tên không còn bị cắt; ảnh độ phủ đúng chiều như ảnh chụp.

## 2026-12-18 (Claude)

- Chuyển dự án sang repo riêng `astro-studio`; thêm AGENTS.md, memory, bàn giao, `gate/run_gate.py`, `Astro Studio.cmd`.
- Siril không còn bật cửa sổ đen khi mở app bằng `Astro Studio.cmd`.
- Tự san nền (`flatten_bg`) cho máy ảnh không có flat, có công tắc ở trang Màu & nền và cờ `--flatten / --no-flatten`.
- Thanh "Làm mịn vùng mờ" và "Khoảng điểm đen".
- % tiến trình thật khi làm nét / khử nhiễu; nút Dừng tắt cả Siril và AI.
- Ghép stack: viền ít frame không còn bị tính như đủ frame (`edge_depth`); ghép được khi chỉ có một stack.
- v0.2: giao diện PyQt6 7 bước, luồng máy ảnh RAW, thanh trượt ánh sáng / màu / nền / sao / màu tinh vân, xem trước từng bước.
- v0.1: engine + CLI, dựng lại đúng M31 và Orion đã duyệt.
