---
name: bay-siril-va-ai
description: "Bẫy khi gọi Siril, Cosmic Clarity, StarNet trên Windows"
metadata:
  type: reference
  status: active
  agent: Claude
  last_verified: 2026-12-20
---

- `siril-cli` giữ stdout tới khi xong nếu bị nối ống, nên % tiến trình phải đi qua file: biến `ASTROSTUDIO_PROGRESS`, Cosmic Clarity ghi, `siril.py` đọc mỗi 0,7 giây.
- Cosmic Clarity gốc in tiến trình bằng `\r` làm Siril treo. Dùng bản trong `vendor/`; nâng cấp thì áp lại `vendor/astrostudio.patch`.
- Mỗi lần chạy, `siril-cli` ghi lại tệp cấu hình của người dùng. Đêm 2026-12-18 tệp đó bị về mặc định (mất StarNet và danh mục sao), nguyên nhân chính xác chưa rõ. Vì vậy `siril.py` luôn truyền `-i siril.ini` riêng; đừng gọi `siril-cli` thẳng mà thiếu `-i`, kể cả khi thử.
- Phổ sao cho SPCC chia 48 vùng trời, máy thường chỉ có vài vùng; thiếu vùng thì Siril báo `Chunk file not found` và dừng. App chuyển sang PCC.
- Lệnh `set16bits` của Siril được lưu vào cấu hình máy. Luôn ép 32-bit đầu script (`siril.py` đã làm), không thì StarNet xuất 16-bit và ảnh hỏng.
- Đường dẫn quá 260 ký tự làm công cụ lỗi. Đặt dự án ở thư mục ngắn.
- `python.exe` trong venv chỉ là vỏ, nó mở thêm `C:\Program Files\Siril\python\python.exe`. Muốn dừng sạch phải qua `winjob.py`.
- Ứng dụng Claude trên máy tự cập nhật có thể giết tiến trình con đang chạy dài. Chạy lại dự án là tiếp từ bước dở.
- Chỉ có một stack thì bỏ qua bước căn chỉnh, vì `register` của Siril báo lỗi.
- Siril không stack trực tiếp được khung bị xoay: phải `seqapplyreg` trước.
- TIFF của DeepSkyStacker không ghi tiêu cự, pixel, toạ độ, và có thể chứa NaN. Chỉ vài nghìn điểm NaN là Siril báo "not enough stars picked". `imageio.fill_bad` lấp lúc mở ảnh.
- Siril chỉ cần tỉ lệ tiêu cự / pixel, nên thiếu cả hai thì đặt cảm biến rộng 36 mm rồi suy ra tiêu cự.
- `platesolve` bậc 3 (mặc định) báo thành công nhưng lệch 26 px ở khung 39°. Bậc 4–5 có lúc Siril bỏ hệ số mà header vẫn ghi SIP. Khung rộng dùng `-order=2`; muốn biết đúng hay không phải đo với sao có tên.
