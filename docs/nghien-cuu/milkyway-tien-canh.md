# Ảnh Milky Way có tiền cảnh (một khung hình, không phải pano)

Nghiên cứu 2026-12-20, Claude. Trạng thái: thử nghiệm ngoài app, CHƯA có trong app.

## Vì sao luồng hiện tại hỏng

Thử trên `result1` (22 khung, 20 mm, stack sẵn bằng Siril, canh theo sao):
- Gỡ nền, tách sao, kéo sáng đều coi cả khung là trời. Núi bị ép đen, mây cháy màu, trời tối loang.
- Dò vị trí kiểu ảnh thiên thể chạy 152 giây rồi thất bại. `widesolve.solve_frame` (viết cho pano) giải trong 0,1 giây: 86 sao, tiêu
  cự 19,7 mm, với điều kiện biết tiêu cự và cỡ điểm ảnh. Trong phép thử, cỡ điểm ảnh 7,3 µm là suy từ khung 4928 px của cảm biến full-frame.
- Làm nét và khử nhiễu AI mất 11 phút; bản thử không dùng hai bước này.

## Đã thử

1. **Tìm đường chân trời trên một ảnh** (`skyline_prototype.py`, khoảng 0,5 giây): sao nằm trên, đất tối hơn trời ngay trên nó, không có mây
   hay đèn sáng đột ngột phía trên đường; chỗ không có mép thì nối ngang. So với mặt nạ của hai bản pano, cắt thành 8 ảnh đơn:
   - Sườn núi rõ (MCC, 4 ảnh): lệch trung vị 0,1 tới 0,3 % chiều cao, xấu nhất 4 % (tán cây).
   - Sương lẫn biển mây và đèn (TX, 4 ảnh): hỏng từng đoạn, tới 17 %. Cần cho người dùng kéo sửa đường.
   - `result1`: nhìn bằng mắt thấy đúng, không có mặt nạ chuẩn để đo.
2. **Hoàn thiện trời và đất riêng**: dùng nguyên `nightscape.finish` của pano, khoảng 12 giây ở cỡ đầy đủ. Mép núi không viền, mây giữ màu.
   Mức đen là ước lượng từ chỗ tối nhất ảnh, vì file đã stack không ghi.

Còn xấu: trời sát chân trời hơi đỏ. Núi nhoè là do tệp gốc, không cứu được từ tệp đã stack.

## Màu quá đậm (chủ dự án phản ánh 2026-12-20)

`result1` dùng kiểu `galaxy`, có `sat` 3,2 (chỉnh cho M31) áp lên mọi thứ app coi là đối tượng, kể cả lõi Ngân Hà và biển mây. Độ bão hoà
(max - min) / max đo được: lõi từ 14 % trước bước hoàn thiện lên 35 %, mây bên phải từ 28 % lên 48 %.

Bản thử của `nightscape.develop` giữ lõi ở 18 %, nhưng sao xanh còn gắt (10 % sao đậm nhất: 54 %). Hạ `saturation` xuống -0,2 và thêm giới
hạn mềm (phần vượt 22 % chỉ giữ 35 %) thì còn 34 %, mây cũng dịu hơn. Đề xuất dùng mức này làm mặc định cho loại ảnh mới, chờ chủ dự án
chọn. Không đổi `galaxy`: M31 đã duyệt với kiểu đó. Không đổi mặc định của pano khi chưa hỏi.

## Nguồn tham khảo

- Siril (pixls.us, "Processing a nightscape in Siril"): stack hai lần, một lần canh sao, một lần không canh, rồi ghép bằng mặt nạ.
- Sequator ("Freeze ground"): cùng ý, stack riêng phần di chuyển và phần đứng yên; cần chân máy cố định, từ 4 khung.
- Mô hình AI tìm trời (xiongzhu666/Sky-Segmentation-and-Post-processing, trang GitHub ghi MIT): chưa tải, chưa thử trên ảnh đêm. Chỉ cần tới nếu
  đường tự tìm cộng kéo tay vẫn chưa đủ.

## Kế hoạch đưa vào app

1. **Mở ảnh đã stack hoặc ảnh đơn:** loại ảnh mới "Milky Way có tiền cảnh". Bước: mở ảnh → tìm chân trời → định vị góc rộng → cân màu theo sao →
   hoàn thiện trời/đất. Dùng lại bảng thanh trượt Bầu trời · Mặt đất · Cả ảnh. App tự gợi ý khi tiêu cự ngắn và thấy đất.
2. **Sửa đường chân trời bằng tay:** kéo vài điểm trên ảnh ở trang Kiểm tra khung.
3. **Stack từ RAW:** trời canh theo sao (che phần đất trước khi canh), đất không canh, ghép bằng mặt nạ. Đây là cách có núi nét.
   Cần một bộ RAW thật để thử; trên máy hiện không còn bộ nào.
