# Vệt sao (star trail)

## Phần 1: ghép vệt thật từ nhiều tấm (đã vào app, 2026-12-22)

Code: `astrostudio/trails.py`, `stages_trails.py`.

- "Lighten" (giữ điểm sáng nhất) giữ luôn nhiễu sáng nhất, đèn xe, mây. App tách từng khung thành nền và phần nhô lên trên nền: trung bình mọi khung
  là trời và đất sạch, chỉ phần nhô lên mới vào lớp vệt. Lưu riêng từng lớp nên đổi kiểu vệt không phải ghép lại.
- Lấy ba kênh màu ở **cùng một khung** (khung có độ sáng cao nhất). Lấy tối đa từng kênh rồi trừ nhiễu từng kênh làm vệt mờ ám hồng.
- `when` = khung nào làm sáng điểm đó. Mọi kiểu vệt đều tính từ lớp này.
- Sao thật tìm bằng chuyển động: trượt đều cùng sao bên cạnh. Lọc "có dịch chuyển" không đủ, đèn làng nhấp nháy qua lọt và kéo chân trời xuống thung lũng.
  Độ dịch đo thẳng từ ảnh vì máy lạ (D4) không có trong bảng cỡ điểm ảnh.
- Máy bay, vệ tinh: vệt mảnh, thẳng, dài, chỉ có ở một khung và sáng trên chính khung đó. Mép sương sáng rộng và mềm nên phải lọc bỏ nền rộng trước.
- Trời cân theo sao thì ngả lục (airglow, đèn): hạ kênh lục của nền về xám.
- **Màu sao** (`star_colour`): từng điểm ảnh lẫn nhiễu, viền ống kính và ám sáng, nên phía trên ngả lục, gần chân trời ngả hồng (đỏ gấp 1,8 lần lục).
  Lấy màu trung bình dọc theo vệt, bỏ trục lục – hồng (sao thật chỉ đi từ lam qua trắng tới cam), giảm 65 % phần đổi chậm trên cả trời.
- **Màu đất** (`ground_balance`): cân theo sao thì sương và đèn dưới ánh sáng phố ngả cam hoặc lục. Lấy hệ số từ JPEG của chính máy ảnh trong file RAW,
  lưu ở `ground_wb` (trails.json), áp lúc hoàn thiện. Đất dùng đường cong từng kênh để đèn, sương nhạt dần về trắng như máy ảnh.
- **Soi màu ở 100 %**, đừng tin bản thu nhỏ: chủ dự án vẫn thấy ám xanh lơ và đỏ sau lần sửa đầu. Đèn cháy sáng mất kênh lục nên hoá hồng, sương dưới
  đèn LED ngả xanh lơ (`lamp_light`); vệt được kéo sáng nhiều nên màu đậm theo, chỉ giữ 45 % (`TINT`); nền trời ngả nâu được đưa về xám (`grey`).
- Xoáy (`swirl`) đã bỏ (2026-12-25): bẻ vệt thật thì sao vỡ nát, chủ dự án chê hỏng.
- Dự án mới (`plain`): vệt = khoảnh khắc sáng nhất đúng như máy ghi, trừ trung bình. Trước đó vệt bị nhân với ngưỡng nhiễu nên cành cây trước trời nát vụn.
- `branches()` nhận cành cây bằng chỗ tối trong trung bình. Ngưỡng cố định 2 % nhận nhầm hạt nhiễu của trời tối thành cành ở 64 % trời phía trên (X9 Ultra), vệt ở đó
  không được nối và lấm tấm. Nay ngưỡng theo độ nhiễu của chính ảnh và cành phải dính với chỗ tối rõ: còn 0 %.
- Model AI coi cả tán cây khô là đất, vệt sao mất một mảng. `skymask.find(through=True)`: phía trên mặt đất, chỗ nào thấy sao giữa cành là trời.
- Cảnh vẽ trong gate không lộ ra hai lỗi trên; chỉ thấy khi chạy bộ ảnh thật có cây.
- `load_fits_rgb` coi FITS số thực có giá trị trên 2 là ảnh 16-bit rồi chia 65535: lớp ghi ra phải chặn dưới 2.
- Số đo: D4 16 MP, 105 tấm: 6 phút, khoảng 3 giây mỗi tấm. Máy nghỉ 1 giây ở 14 mm hở 0,2 px, 30 giây hở 7 px.

### Các kiểu vệt

| Kiểu | Ở đâu ra | Trong app |
| --- | --- | --- |
| Liền mạch | Kiểu gốc, "Lighten" | có, mặc định |
| Sao chổi | [StarStaX](https://markus-enzweiler.de/software/starstax/) có chế độ này | có, hai chiều |
| Thon hai đầu, sao kéo đuôi, nét đứt, tối giản | Không tìm được bài hướng dẫn riêng; tự dựng từ lớp `when` | có |
| Xoáy (vortex), đã bỏ | [Zoom dần khi chụp](https://www.lightstalking.com/creative-astrophotography-effects/), hoặc [thu nhỏ dần từng khung khi ghép](https://fstoppers.com/entry/258119) | không: sao vỡ nát |
| Mất nét cho vệt to và đậm màu | [PhotoPills](https://www.photopills.com/articles/definitive-guide-star-trails) có nhắc | phải làm lúc chụp; app có thanh bão hoà |

Đọc qua kết quả tìm kiếm, chưa mở đọc trọn các trang.

## Phần 2: dựng vệt từ một pano (chỉ là nghiên cứu)

2026-12-22, Claude. **Không gắn vào app**: chủ dự án cần ghép vệt thật (phần 1). Bản thử: [star_trail_prototype.py](star_trail_prototype.py).
Chủ dự án hỏi theo một ảnh mẫu: pano rất rộng, vệt sao nhiều màu quanh thiên cực, đất chụp riêng, có người cầm đèn.

## Kết luận

- Dựng được vệt sao từ **một pano Milky Way bình thường**, không cần chụp cả đêm. Đã chạy trên bộ MCC (Z 8 14 mm, 181°, có hướng bắc).
- Nên làm trong app theo hai nguồn, dùng chung phần chỉnh:
  1. **Dựng từ pano** (hoặc từ một ảnh đã định vị sao): làm trước, dữ liệu có sẵn.
  2. **Chụp vệt thật**: một hướng, nhiều tấm liên tục, giữ điểm sáng nhất. Dễ, nhưng hiện chưa có bộ ảnh nào để thử.
- Pano vệt thật (nhiều tấm ở mỗi hướng) để sau cùng: app chưa hỗ trợ pano nhiều ảnh mỗi hướng.
- Ảnh dựng phải được ghi rõ là vệt dựng từ một thời điểm, không phải vệt ghi thật.

## Người khác làm thế nào

- Cách phổ biến: chụp nhiều tấm liên tục rồi trộn kiểu "Lighten" (giữ điểm sáng nhất).
  [StarStaX](https://markus-enzweiler.de/software/starstax/) có thêm lấp khoảng hở và kiểu sao chổi (đuôi mờ dần).
  Theo [một bài đánh giá](https://shotkit.com/starstax-review/), nghỉ lâu giữa hai tấm thì lấp không nổi.
- Pano vệt sao: có người [ghép vệt ở từng hướng trước rồi mới ghép pano](https://www.360cities.net/it/image/milky-way-and-star-trails-over-bar-harbor-usa).
- Dựng từ một ảnh bằng Photoshop: xoay quanh một điểm trên ảnh phẳng.
  [Chỉ đúng khi tâm ảnh nằm ngay thiên cực](https://www.digitalfieldguide.com/?p=5960); ống góc rộng thì vệt thật không phải cung tròn.
  App không vướng chỗ này vì đã biết từng điểm ảnh nhìn vào đâu trên trời.
- Không tìm được bài nào của tác giả ảnh mẫu nói cách chụp. Mọi nhận xét về ảnh đó là suy đoán.

Các trang trên đọc qua kết quả tìm kiếm, chưa mở đọc trọn.

## Cách làm trong bản thử

1. Tách sao khỏi nền trời. Nền (ám sáng, Ngân Hà, mây) đứng yên, chỉ sao chạy. Không tách thì cả nền nhiễu cũng thành vệt.
2. Chọn N sao sáng nhất, lấy màu trung bình của cả ngôi sao, nén độ sáng.
3. Đổi sang lưới quanh thiên cực: cột là góc giờ, hàng là xích vĩ. Ở đó mọi vệt là đoạn ngang, nên "xoay rồi giữ điểm sáng nhất"
   thành cực đại trượt trên hàng. Đuôi sao chổi cũng chỉ cần log2(độ dài) lượt.
4. Đổi ngược về ảnh, đặt lên ảnh đã hoàn thiện; đất giữ nguyên.

Trời phía bắc quay ngược chiều kim đồng hồ, nên đầu sáng của đuôi sao chổi nằm ở phía góc giờ lớn hơn. Bản đầu làm ngược.

## Số đo (bộ MCC, 5547 × 2426)

| Việc | Kết quả |
|---|---|
| Định vị lại pano theo danh mục sao | 219 sao khớp, lệch giữa 0,13 điểm ảnh; thiên cực cao 20,91° |
| Vệt nằm đúng đường sao phải đi (dự đoán bằng công thức cầu riêng, sai số 2 điểm ảnh) | 96 % của 51 điểm |
| Thời gian | chuẩn bị khoảng 10 giây, mỗi kiểu 10-20 giây ở cỡ đầy đủ |

Phần vệt rơi vào chỗ trời chưa chụp (dưới chân trời hoặc ngoài khung), khi không bù:

| Độ dài | Tương đương | Phần thiếu trung bình |
|---|---|---|
| 15° | 1 giờ | 7 % |
| 30° | 2 giờ | 13 % |
| 45° | 3 giờ | 20 % |
| 90° | 6 giờ | 38 % |

Bảng mẫu bù chỗ thiếu bằng cách mượn sao cùng xích vĩ ở góc giờ khác: vệt đó có hình đúng nhưng **không phải ngôi sao thật ở chỗ ấy**.
Muốn đúng thật thì chụp thêm một lượt trời sau 1-2 giờ.

## Chụp vệt thật: nghỉ giữa hai tấm

Sao ở xích đạo trời chạy bao xa trong lúc máy nghỉ (cảm biến 4,35 µm như Z 8; gần thiên cực thì ít hơn):

| Tiêu cự | nghỉ 1 giây | nghỉ 2 giây | nghỉ 30 giây (máy tự khử nhiễu) |
|---|---|---|---|
| 14 mm | 0,2 điểm ảnh | 0,5 | 7 |
| 20 mm | 0,3 | 0,7 | 10 |
| 50 mm | 0,8 | 1,7 | 25 |

Nghỉ 1 giây thì vệt liền ở mọi ống trên. Bật khử nhiễu phơi sáng lâu trong máy thì vệt đứt thành gạch.

## Còn sót

- Mới thử một bộ. Chưa thử pano không có thiên cực trong khung (bộ TX nhìn về nam) và ảnh đơn.
- Sống núi còn một viền sáng mảnh khi soi 100 %.
- Góc trên bên phải của MCC ngả tím hồng khi tăng màu: có thể do ám màu ở rìa khung và dự án cũ chưa có ma trận màu máy. Chưa kiểm.
- Người hay đèn che trời: phải nằm trong mặt nạ đất, nếu không vệt sẽ vẽ đè lên.
- Màu và số sao là chuyện gu: chủ dự án chọn từ bảng đánh số, agent không tự chọn.

## Nếu làm vào app

- Bước mới sau `mw_layers`, mặc định tắt nên ảnh cũ không đổi. Bước `pano_view` đã có sẵn hướng nhìn của từng điểm ảnh (`View.dirs`) và trục trời
  (`H`), nên không phải định vị lại như bản thử, và vệt đúng ở cả bốn kiểu chiếu.
- Thanh trượt: độ dài, số sao, độ đậm màu, đuôi mờ, độ sáng nền; nút "bù chỗ trời chưa chụp".
- Kiểm: thêm vào `gate/pano_synthetic.py` một cảnh sao giả, vệt phải trùng vị trí sao sau khi xoay trời.
