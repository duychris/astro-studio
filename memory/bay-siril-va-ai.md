---
name: bay-siril-va-ai
description: "Bẫy khi gọi Siril trên Windows; app bỏ Siril từ 0.3.9, thẻ này chỉ còn để hiểu dự án cũ và khi so với Siril"
metadata:
  type: reference
  status: active
  agent: Claude
  last_verified: 2026-12-25
---

**Từ 0.3.9 app không gọi Siril nữa** ([[thu-stack-rieng]]). Giữ thẻ này cho lúc cần so kết quả với Siril.

- `siril-cli` giữ stdout tới khi xong nếu bị nối ống, nên không lấy được % của nó lúc đang chạy.
- Mỗi lần chạy, `siril-cli` ghi lại tệp cấu hình của người dùng. Đêm 2026-12-18 tệp đó bị về mặc định (mất StarNet và danh mục sao), nguyên nhân chính xác chưa rõ. Vì vậy `siril.py` luôn truyền `-i siril.ini` riêng; đừng gọi `siril-cli` thẳng mà thiếu `-i`, kể cả khi thử.
- Phổ sao cho SPCC chia 48 vùng trời, máy thường chỉ có vài vùng; thiếu vùng thì Siril báo `Chunk file not found` và dừng. App chuyển sang PCC.
- Lệnh `set16bits` của Siril được lưu vào cấu hình máy. Luôn ép 32-bit đầu script (`siril.py` đã làm), không thì StarNet xuất 16-bit và ảnh hỏng.
- Đường dẫn quá 260 ký tự làm công cụ lỗi. Đặt dự án ở thư mục ngắn.
- `python.exe` trong venv chỉ là vỏ, nó mở thêm `C:\Program Files\Siril\python\python.exe`. Muốn dừng sạch phải qua `winjob.py`.
- Ứng dụng Claude trên máy tự cập nhật có thể giết tiến trình con đang chạy dài. Chạy lại dự án là tiếp từ bước dở.
- **Siril bỏ số 0 ra khỏi trung bình** và cắt số âm về 0 khi trừ dark ở 16-bit. Đất tối bằng mức nhiễu vì thế ra hồng tím. `rej 3 3` mặc định còn loại luôn nhiễu thật nếu hơn nửa số điểm bằng nhau
  (dark của Nikon D4). Phần đất đứng yên thì app tự gộp (`stages_camera.own_land`), Siril chỉ lo ghép theo sao. Kiểm bằng ảnh thô trừ dark, đo từng màu ở chỗ tối nhất.
- Đừng hạ dark xuống dưới 0 để chừa chỗ: `-cc=dark` coi mọi điểm là điểm lạnh và làm nhoè ảnh. Nâng ảnh chụp lên.
- Siril chia flat theo trung bình phần ba giữa khung, mỗi màu tính riêng.
- Chỉ có một stack thì bỏ qua bước căn chỉnh, vì `register` của Siril báo lỗi.
- Siril không stack trực tiếp được khung bị xoay: phải `seqapplyreg` trước.
- TIFF của DeepSkyStacker không ghi tiêu cự, pixel, toạ độ, và có thể chứa NaN. Chỉ vài nghìn điểm NaN là Siril báo "not enough stars picked". `imageio.fill_bad` lấp lúc mở ảnh.
- Siril chỉ cần tỉ lệ tiêu cự / pixel, nên thiếu cả hai thì đặt cảm biến rộng 36 mm rồi suy ra tiêu cự.
- `platesolve` bậc 3 (mặc định) báo thành công nhưng lệch 26 px ở khung 39°. Bậc 4–5 có lúc Siril bỏ hệ số mà header vẫn ghi SIP. Khung rộng dùng `-order=2`; muốn biết đúng hay không phải đo với sao có tên.
