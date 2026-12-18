# Changelog

## 2026-12-18 (Claude, gộp tính năng 3 và 2 vào main)

- Tách ảnh thành lớp Ha, RGB và nền trời để chỉnh riêng: nhóm thanh "Ha và RGB" (Độ mạnh Ha, Màu Ha, Độ sáng RGB,
  Bão hoà RGB, Ngưỡng tách Ha) và ô "Xem lớp" (Ảnh / Ha / RGB / Nền / Sao) ở trang Hoàn thiện. Nhóm "Tách nền" đổi
  tên thành "Nền trời" và nhận thêm thanh Tông nền lạnh.
- Gate kiểm thêm bài giả lập tách Ha / RGB (`gate/components_synthetic.py`).

- Ghép stack từ mọi máy, ống kính, đêm chụp theo plate solve: bước `combine` có `align: wcs`. Ở trang Nhập, chế độ
  **Mở ảnh** nhận một hay nhiều FITS (chọn nhiều, kéo nhiều vào cửa sổ, hoặc "Thêm ảnh để ghép…" sau khi mở một ảnh);
  từ hai ảnh trở lên thì app ghép theo vị trí sao. CLI có `--align wcs --frame --ref`. Sao khớp khoảng 0,1 px; độ sáng
  và màu cân theo sao chung.
- Gate kiểm thêm bài giả lập ghép theo plate solve; `ASTRO_GATE_DATA` để chạy gate từ worktree.
- Trang QC: cột tên không còn bị cắt; ảnh độ phủ đúng chiều như ảnh chụp.

## 2026-12-18 (Claude)

- Gỡ nền tự viết, không cần GraXpert: chọn **Tự động (Astro Studio)** ở trang Màu & nền (hoặc `--bge astro`).
  Khoảng 5–9 giây một ảnh. Gỡ được tối góc và nền cong của máy ảnh không có flat. Trên 4 ảnh thử, nền phẳng bằng
  hoặc hơn GraXpert và giữ được phần mờ của thiên hà, tinh vân. Mặc định vẫn là Đa thức (Siril subsky);
  dự án cũ dùng GraXpert vẫn chạy như trước.
- Làm nét và khử nhiễu AI: dự án mới chạy bằng CPU hay card, tuỳ cách nào nhanh hơn trên máy (đo một lần rồi nhớ).
  Trên laptop Intel UHD nhanh hơn 1,2 lần (làm nét) và 1,5 lần (khử nhiễu); dự án cũ giữ cách cũ. Trang Chạy có công tắc
  bật/tắt từng bước AI, nút Đẹp/Nhanh và cảnh báo thời gian dự kiến theo máy. Ảnh 24 MP (D600): khử nhiễu Nhanh
  524 giây so với 1577 giây của bản Đẹp, xem 100 % không thấy khác; vì vậy dự án mới mặc định Nhanh.
- Màn Nhập có hai chế độ: **Mở ảnh** (một FITS đã stack, bỏ qua bước stack, chạy từ gỡ nền) và **Stack** (thư mục ảnh thô
  như cũ). Kéo file FITS hay thư mục vào cửa sổ cũng được. Stack gặp thư mục chỉ có ảnh đã stack thì tự chuyển sang Mở ảnh.
  Trước đây file như `result (1).fit` bị bỏ qua vì tên có chữ "result". Thêm ô Tiêu cự cho ảnh không ghi sẵn.
  Mở ảnh nhận cả TIFF (8/16/32-bit, coi là ảnh tuyến tính; 8-bit có cảnh báo) và một file RAW đơn (Siril debayer,
  tự bật San nền như máy ảnh không có flat). Đoán đối tượng từ tên file không còn nhầm kiểu `weic2411c` thành IC 2411.
- Chốt giấy phép: Astro Studio miễn phí, mở mã nguồn GPL-3.0-or-later; thêm `LICENSE`.
- Chuyển dự án sang repo riêng `astro-studio`; thêm AGENTS.md, memory, bàn giao, `gate/run_gate.py`, `Astro Studio.cmd`.
- Siril không còn bật cửa sổ đen khi mở app bằng `Astro Studio.cmd`.
- Tự san nền (`flatten_bg`) cho máy ảnh không có flat, có công tắc ở trang Màu & nền và cờ `--flatten / --no-flatten`.
- Thanh "Làm mịn vùng mờ" và "Khoảng điểm đen".
- % tiến trình thật khi làm nét / khử nhiễu; nút Dừng tắt cả Siril và AI.
- Ghép stack: viền ít frame không còn bị tính như đủ frame (`edge_depth`); ghép được khi chỉ có một stack.
- v0.2: giao diện PyQt6 7 bước, luồng máy ảnh RAW, thanh trượt ánh sáng / màu / nền / sao / màu tinh vân, xem trước từng bước.
- v0.1: engine + CLI, dựng lại đúng M31 và Orion đã duyệt.
