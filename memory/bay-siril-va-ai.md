---
name: bay-siril-va-ai
description: "Bẫy khi gọi Siril, Cosmic Clarity, StarNet trên Windows"
metadata:
  type: reference
  status: active
  agent: Claude
  last_verified: 2026-12-18
---

- `siril-cli` giữ stdout tới khi xong nếu bị nối ống, nên % tiến trình phải đi qua file: biến `ASTROSTUDIO_PROGRESS`, Cosmic Clarity ghi, `siril.py` đọc mỗi 0,7 giây.
- Cosmic Clarity gốc in tiến trình bằng `\r` làm Siril treo. Dùng bản trong `vendor/`; nâng cấp thì áp lại `vendor/astrostudio.patch`.
- Lệnh `set16bits` của Siril được lưu vào cấu hình máy. Luôn ép 32-bit đầu script (`siril.py` đã làm), không thì StarNet xuất 16-bit và ảnh hỏng.
- Đường dẫn quá 260 ký tự làm công cụ lỗi. Đặt dự án ở thư mục ngắn.
- `python.exe` trong venv chỉ là vỏ, nó mở thêm `C:\Program Files\Siril\python\python.exe`. Muốn dừng sạch phải qua `winjob.py`.
- Ứng dụng Claude trên máy tự cập nhật có thể giết tiến trình con đang chạy dài. Chạy lại dự án là tiếp từ bước dở.
- Chỉ có một stack thì bỏ qua bước căn chỉnh, vì `register` của Siril báo lỗi.
- Siril không stack trực tiếp được khung bị xoay: phải `seqapplyreg` trước.
