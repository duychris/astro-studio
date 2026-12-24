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

## Học từ ảnh của các nhiếp ảnh gia (2026-12-20)

Đo 19 ảnh của Milky Way Photographer of the Year 2026 đăng trên Popular Science, ngay trong trình duyệt, không lưu ảnh nào về. Xem bằng mắt
thêm 16 ảnh ở bài PhotoPills (15 nhiếp ảnh gia) và lưới công khai của Giulio Cobianchi trên Instagram. Instagram đòi đăng nhập nên chỉ xem
được vài ảnh. Cách đo: thu về rộng 300 px, làm mờ nhẹ; nền = phần trời từ 35 tới 50 % độ sáng, lõi = từ 97,5 tới 99,5 %.

| Trung vị, thang 0-255 | Ảnh đoạt giải | Mức màu "Thử 2" | Bản B |
|---|---|---|---|
| Nền trời | 58 | 58 | 61 |
| Lõi Ngân Hà | 166 | 93 | 151 |
| Lõi gấp nền | 2,8 | 1,6 | 2,5 |
| Độ bão hoà lõi | 21 % | 17 % | 18 % |
| Độ bão hoà nền | 16 % | 15 % | 12 % |

Bài học:
1. Dải Ngân Hà nổi nhờ **độ sáng**, không nhờ bão hoà. Lõi ngả trắng ấm, nền gần như xám.
2. Nâng cả dải theo vùng rộng rồi tăng tương phản bên trong để khe bụi tối. Nâng theo từng điểm thì ra hình bông dán (đã thử, hỏng).
3. Sao nhỏ bị ép mạnh, nên phải tách sao (StarNet, 115 giây) rồi dựng lại riêng.
4. Đất tối hơn lõi (đa số 20 tới 60) để mắt đi vào dải Ngân Hà.

Các ảnh trên phần lớn là pano hoặc ghép nhiều khung, nhiều tấm chụp bằng máy theo sao, nên `result1` (67 giây tổng cộng theo header) không thể
đạt cùng độ chi tiết. Bản B bị chủ dự án chê "Chưa được"; xem bản D ở dưới.

## Bản D: dựng lại từ dữ liệu tuyến tính (2026-12-20, chủ dự án chê "Vẫn chưa được")

Bản B hỏng vì nâng sáng theo vùng sau khi đã kéo sáng: dải phát quang như sương, khe bụi bị lấp, nền loang nâu. Số đo trung vị gần ảnh đoạt
giải vẫn có thể xấu, nên phải soi bằng mắt ở cỡ thật. Cách mới, làm ở bề ngang 2400 px:
1. Trừ ánh sáng nền **cộng thêm** khi ảnh còn tuyến tính: mặt cong mượt đi qua các ô tối nhất, riêng từng kênh. Trời ở `result1` sáng 0,22 còn
   lõi chỉ hơn nền 0,04 tới 0,13, nên đây là bước quyết định: trừ xong khe bụi hiện ra ngay.
2. Khử lệch màu diện rộng theo phần trời xa mặt phẳng Ngân Hà, rồi kéo sáng bằng một đường asinh.
3. Tăng tương phản ba cỡ chi tiết (3, 9, 28 px) chỉ ở chỗ có tín hiệu. Màu làm mượt riêng; nền nhuộm xanh lạnh.
4. Đất: bỏ gần hết màu riêng, nhuộm xanh lạnh. Vệt nhoè trên sống núi tính là đất. Núi xa hoà vào sương.

Nền trời 50/51/68, lõi 156/133/126, lõi gấp nền 2,5 lần. Mã của bản D nằm ở commit 20c25c6.
Còn nợ: đường mặt phẳng Ngân Hà đang vạch tay (vào app phải lấy từ định vị sao); mới thử một ảnh; mới dựng ở 2400 px.

## Ba hướng giữ bụi sao (2026-12-20, chủ dự án: "Không hướng nào")

Chủ dự án không nói bản D hỏng ở đâu. Claude tự soi ở cỡ thật và cho rằng (ASSUMPTION): lọc sao và khử nhiễu quá tay làm dải Ngân Hà mất
hạt sao li ti, trông như mây vẽ bằng cọ. Cách sửa, vẫn trừ ánh sáng nền như bản D:
- Khử nhiễu độ sáng nhẹ, chỉ làm mượt thêm ở chỗ ít tín hiệu và sát chân trời.
- Sao cộng lại thành ánh sáng: sao nhỏ trong dải còn khoảng một nửa, ngoài dải ép mạnh hơn, sao lớn để nguyên.
- Tương phản chi tiết chỉ ở cỡ lớn (12 và 45 px), bỏ cỡ 3 px.

Ba bộ tham số (mã ở commit 75e5a29): 1 tự nhiên (nền xám trung tính), 2 xanh lạnh, 3 ấm và tương phản mạnh.

## Bản theo mẫu A13 (2026-12-20, đã vào app: kiểu "Xám đá")

Chủ dự án chọn ảnh mẫu: "Milky Way over Tatra mountains" của Lukasz Remkowicz (Popular Science, ảnh 13 trong bảng đo), và chê cả bốn thứ ở ba
hướng trước: màu, dải Ngân Hà, sao, đất. Số đo trung vị R/G/B:

| Vùng | Ảnh mẫu | result1 |
|---|---|---|
| Đỉnh trời | 12/16/21 | 15/19/24 |
| Sát chân trời | 55/60/64 | 42/46/49 |
| Chỗ sáng nhất của lõi | 247/214/168 | 239/229/209 |
| Mặt sông / biển mây | 86/92/102 | 81/86/94 |

Cách làm:
1. Nền trời là một dải chuyển mượt, tối ở đỉnh, sáng dần xuống chân trời, tông xám xanh đá. Không nhuộm tím.
2. Dải Ngân Hà cộng lên nền đó bằng **một đường cong liên tục cho cả ba kênh**, chỉ nén ở vùng sáng. Màu tự đi từ xám lạnh sang kem. Bật
   giữa hai tông lạnh và nóng như các bản trước thì ra mảng.
3. Tín hiệu yếu bị ép theo độ sáng vùng rộng, không theo từng điểm, nên nền sạch mà dải vẫn liền.
4. Khe bụi chỉ tối hơn nền trời một chút, không đen.
5. Bỏ quầng xanh lục và đỏ ở tín hiệu yếu, sát chân trời và góc có đèn.
6. Sao thu nhỏ, gần trắng, chỉ sao lớn giữ màu và quầng. Đất trung tính, tối; biển mây có khối.

Tham số: `STYLES['A13']` trong `milkyway_look_prototype.py`. Không đạt được như mẫu: tinh vân đỏ và độ chi tiết của dải và tiền cảnh.
Còn nợ như bản D: mặt phẳng Ngân Hà vạch tay, góc đèn bên phải chọn theo vị trí, mới thử một ảnh ở 2400 px.

## Thêm ba kiểu theo A7, A8, A10 (2026-12-20; A7 "Xanh lam" và A8 "Ấm" đã vào app, A10 bị bỏ)

Chủ dự án nhắn "thêm 7 8 10 đi". Claude hiểu là bảng A, mỗi tấm một kiểu riêng (ASSUMPTION). Cùng một cách dựng với A13, chỉ khác bảng số
trong `STYLES`: màu nền trời ở đỉnh, giữa và chân trời; hệ số màu và độ sáng của dải; màu và độ sáng của đất.

| Kiểu | Ảnh mẫu | Trời, đỉnh tới chân trời | Dải | Đất |
|---|---|---|---|---|
| A7 | "Fireball in Paradise", Jason Rice | xanh lam 42/56/81 tới xám tím 106/103/120 | hồng tím | xám, nâng sáng |
| A8 | "Galactic Gandalf", Evan McKay | xám đá 29/33/38 tới ô liu, bên phải cam hồng | hồng cam | nâu đỏ |
| A10 | "Galaxy on the Rise", Anastasia Gulova | xanh tím 64/66/85 tới be 135/125/118 | kem vàng | gần đen, ngả ấm |

Màu nền trời ở bốn kiểu là **màu nhuộm theo mẫu**, không phải màu đo từ ảnh gốc; A8 là kiểu nhuộm nhiều nhất. Khi vào app phải là kiểu màu
người dùng tự chọn, không phải mặc định âm thầm. Sửa thêm: khe bụi chỉ làm tối ở trước dải, vì chỗ khác trũng xuống là nền trừ chưa phẳng và
thành vệt bẩn khi trời sáng; đường chân trời ở đoạn sương được làm mượt để hết răng cưa.

## Khi đưa vào app (2026-12-20)

- Mức sáng trời, dải và sao của mỗi ảnh được quy về mức của result1 trước, nên bảng số của kiểu dùng chung. result1 ra hệ số 1,01 / 1,00 / 0,98.
- Hướng dải lấy từ định vị sao; đường vẽ tay trong bản thử lệch khoảng 5 độ. Nghiệm đúng có từ 20 sao khớp, nghiệm sai dừng ở 6.
- Đường chân trời so với mặt nạ của hai pano (10 vị trí cắt 3:2): Mù Cang Chải lệch quá 1,5 % chiều cao ở 0-11 % bề ngang, Tà Xùa ở
  22-32 % (biển mây, đèn). Thử 16 bộ trọng số, bộ cũ tốt nhất.
- Lỗi tìm ra nhờ ảnh khác result1: mặt nền trời bị khớp trúng cây nên dải chìm hẳn; độ cao tính theo từng cột làm vệt dọc trên chỗ núi gãy.
- Ba ảnh thử này cắt từ pano, không phải ảnh chụp đơn thật.

## Nguồn tham khảo

- Siril (pixls.us, "Processing a nightscape in Siril"): stack hai lần, một lần canh sao, một lần không canh, rồi ghép bằng mặt nạ.
- Sequator ("Freeze ground"): cùng ý, stack riêng phần di chuyển và phần đứng yên; cần chân máy cố định, từ 4 khung.
- Popular Science, "19 breathtaking images from the Milky Way Photographer of the Year 2026 awards"; PhotoPills, "15 Stunning Milky Way
  photographers you need to follow". Hướng dẫn chỉnh màu: NatureTTL (nhiệt độ màu 4500-5000 K cho trời tối không trăng, bão hoà chỉ tăng nhẹ),
  Lonely Speck (giữ Saturation và Vibrance dưới +50).
- Mô hình AI tìm trời (xiongzhu666/Sky-Segmentation-and-Post-processing, trang GitHub ghi MIT): chưa tải, chưa thử trên ảnh đêm. So với các model khác: [tach-dat-ai.md](tach-dat-ai.md). Chỉ cần tới nếu
  đường tự tìm cộng kéo tay vẫn chưa đủ.

## Kế hoạch đưa vào app

1. (ĐÃ LÀM) **Mở ảnh đã stack hoặc ảnh đơn:** loại ảnh mới "Milky Way có tiền cảnh". Bước: mở ảnh → tìm chân trời → định vị góc rộng → cân màu theo sao →
   hoàn thiện trời/đất. Dùng lại bảng thanh trượt Bầu trời · Mặt đất · Cả ảnh. App tự gợi ý khi tiêu cự ngắn và thấy đất.
2. **Sửa đường chân trời bằng tay:** kéo vài điểm trên ảnh ở trang Kiểm tra khung.
3. **Stack từ RAW:** trời canh theo sao (che phần đất trước khi canh), đất không canh, ghép bằng mặt nạ. Đây là cách có núi nét.
   Cần một bộ RAW thật để thử; trên máy hiện không còn bộ nào.
