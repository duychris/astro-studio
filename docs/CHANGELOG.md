# Changelog

## 0.6.0 (Claude, dựng 2027-01-01, nhánh `feat/ban-0.6.0`, chưa phát hành)

Gồm mọi mục "0.6.0:" ngay dưới đây. Phần lớn chỉ áp cho dự án mới, dự án cũ giữ nguyên ảnh. Ngoại lệ: dự án tạo từ 29 tới 31/12/2026 có kéo thanh Ha thì bước hoàn thiện cần chạy lại.

## 0.6.0: sửa sau khi chạy bộ ảnh Sony A7 III mod (Claude, 2026-12-31, nhánh `fix/a73-mod`)

- **Hoàn thiện, deep-sky:** thanh "Vùng sáng" nay lấy lại được lõi tinh vân mà sao vẫn trắng; "Vùng tối" nâng phần mờ mà không nâng nền trời thành mù. Áp cho dự án mới, dự án cũ giữ nguyên ảnh (bấm "Về mặc định" để dùng cách mới).
- **Hoàn thiện, Ngân Hà:** "Vùng sáng" nay kéo được dải sáng xuống mà trời và sao giữ nguyên; "Vùng tối" nâng đất mà trời không mù. Chỉ dự án mới.
- **Ảnh Ngân Hà có tường hay cây che một bên không còn vành tím quanh mép.** App tưởng chỗ tối đó là tối góc của ống kính nên đẩy sáng cả vành ngoài. Dự án cũ không đổi ảnh.
- **Gỡ nền kiểu Tự động gỡ được quầng sáng ở góc ảnh** (đèn thành phố, ống kính). Trước đây app tưởng đó là tinh vân nên chừa lại một góc xanh. Tinh vân nằm sát góc vẫn giữ nguyên. Dự án cũ không đổi ảnh.
- **Gỡ nền kiểu Tự động gỡ được ánh đèn hắt lên trời cạnh mái nhà, bức tường.** Trước đây chỗ đó để lại một mảng xanh lớn. Mái nhà và tinh vân nằm trong quầng vẫn giữ nguyên. Dự án cũ không đổi ảnh.
- **Pano không còn bỏ tấm chụp vào vùng trời ít sao sáng** (gần thiên cực nam, nơi có hai đám mây Magellan). App dùng thêm sao mờ khi đã biết ống kính từ các tấm khác. Bộ 35 tấm chụp thử trước đây mất một tấm ở góc, nay đủ. Dự án cũ không đổi ảnh.
- **Soi từng tấm lúc nhập nhận ra mây kéo qua lâu.** Trước đây tấm bị mây chỉ được chỉ ra khi các tấm sát bên quang hơn, nên mây dày nửa tiếng thì sót tấm ở giữa. Mục tiêu lặn dần về chân trời không bị báo nhầm.
- **Tách sao không còn làm lem ảnh cạnh tường hay mái nhà bị đèn rọi.** Trước đây một ô trời sát tường có thể bị tô gần hết bằng màu của tường, và vài chục sao sáng gần đó bị tưởng là thiên hà nên sót lại. Dự án cũ không đổi ảnh.
- **Máy hết bộ nhớ (RAM) thì app nói rõ như vậy** và nhắc tắt bớt app khác rồi chạy tiếp, thay cho dòng lỗi kỹ thuật.
- **Sửa lời nhắc nền loang:** dự án đang gỡ nền kiểu Tự động không còn bị nhắc đổi sang Tự động.
- **Sửa bước san nền bị mất:** ảnh không có flat, thử "Giữ bụi" rồi quay lại cách gỡ nền khác thì ô "San nền" tự bật lại như lúc đầu.
- **Thanh mới "Khử mù"** (nhóm Ánh sáng) và **"Khử viền tím"** (lớp Sao). Cả hai có ở ảnh deep-sky, Ngân Hà và pano; Khử mù có thêm ở vệt sao. Ở 0 thì ảnh không đổi.
- **Gập được từng nhóm thanh** ở trang Hoàn thiện, app nhớ nhóm đã gập. Thanh bị mờ nói rõ phải kéo thanh nào trước.
- Sửa: ảnh ghép bị cắt mất phần rìa dù đủ tấm. App từng đoán chỗ thiếu tấm bằng độ nhiễu, góc tối của ống kính bị nhầm là thiếu tấm. Nay đếm số tấm phủ thật. Áp cho dự án mới.
- Sửa: tường, cây hay mái nhà bị đèn rọi lọt vào một góc khung làm mép ảnh ở phía bên kia sáng lên và lấm tấm. Áp cho dự án mới.
- Sửa: thư mục lẫn vài tấm của máy ảnh khác cỡ cảm biến thì bước ghép báo lỗi khó hiểu. Nay app để riêng các tấm đó khi nhập, lấy lại được ở Chi tiết; nếu vẫn chọn lẫn thì app nói rõ tên máy và tên file.
- Sửa: ảnh xem trước của bước ghép đen kịt, của bước gỡ nền và định vị xanh lè. Chỉ là ảnh xem trước, dữ liệu không đổi.
- Sửa: ảnh Ngân Hà và pano xem ở từng bước bị ngả tím, ngả đỏ dù file ghép và ảnh cuối đúng màu. Nay mọi bước hiện đúng màu và độ sáng của file ghép. Chỉ là ảnh xem trước, không phải chạy lại.
- Trang Hoàn thiện nhắc khi nền trời còn loang màu, có nút sang trang Màu & nền. Nhật ký báo khi flat chụp quá tối.
- Sửa nhập ảnh: thả cả thư mục mẹ thì mỗi buổi lấy đúng dark, flat, bias của buổi mình; vài tấm ngắm thử không còn biến bộ ảnh thành mosaic; ảnh sáng lẫn trong thư mục dark bị loại; tên thư mục có "7m3" không còn thành M3.

## 0.6.0: M31 hết ngả lục cả khi ảnh ghi tên máy (Claude, 2026-12-31, nhánh `fix/ria-luc-co-ten-may`)

- Sửa: ảnh có ghi tên máy (DWARF 3) thì rìa M31 và thiên hà nhỏ M110 vẫn ngả xanh lục, dù ảnh không ghi tên máy đã hết. Nay cả hai mang màu ấm của sao.
- Tinh vân đỏ và oxy giữ nguyên màu. Áp cho dự án mới; dự án cũ giữ nguyên ảnh.

## 0.6.0: kho mask Ha tự vẽ, thanh "Độ mạnh của mask" (Claude, gộp 2026-12-31, nhánh `feat/kho-mask-ha`)

- **Thanh "Độ mạnh của mask"** cho vùng Ngân Hà và vùng Ha, cả ảnh deep sky (ở nhóm Tách Ha). Kéo trái: bỏ dần từ phần mờ, cuối cùng còn chỗ sáng nhất. Kéo phải: nhận thêm dần phần mờ. Để ở 0 thì ảnh không đổi.
- **Gỡ hẳn bản đồ Hα của Finkbeiner.** Mask Ha dựa vào hình các tinh vân app tự vẽ, cho cả dự án mới lẫn dự án cũ.
- **Dự án tạo từ 29 tới 31/12/2026 đổi mask Ha khi mở lại.** Nếu có kéo thanh Ha thì bước hoàn thiện báo cần chạy lại, ảnh sẽ khác đôi chút; các bước trước không phải chạy lại. Thanh Ha ở 0 thì ảnh không đổi. Dự án cũ hơn chưa từng dùng bản đồ này nên giữ nguyên.
- **Mask Ha chỉ còn tinh vân, không lẫn dải Ngân Hà.** Cụm bụi quanh Antares, Rho Ophiuchi có riêng trong mask này.

## 0.6.0: rìa thiên hà lớn hết ngả lục (Claude, 2026-12-31, nhánh `fix/am-luc-ria-thien-ha`)

- Sửa: thiên hà phủ gần kín khung (M31) có lõi đúng màu nhưng rìa ngả xanh lục. Nay rìa mang màu ấm như phần trong, chỗ mờ nhất còn hơi lục nhẹ.
- Tinh vân đỏ và oxy xanh lam giữ nguyên màu. Áp cho dự án mới; dự án cũ giữ nguyên ảnh.

## 0.6.0: Hoàn thiện giữ quầng sao và dải bụi (Claude, 2026-12-31, nhánh `fix/hoan-thien-giu-quang-sao`)

- Sửa: ảnh deep-sky chụp qua kính soft filter mất quầng sao ở bước Hoàn thiện, còn lại một đĩa xanh có mép. Quầng nay liền mạch như sau bước San nền.
- Sửa: khung đầy Ngân Hà bị coi là trời trống nên dải bụi và mây sao bị san mất.
- Nền trời ảnh deep-sky mặc định sáng gần bằng ảnh sau bước San nền, không dìm tối nữa. Muốn tối thì kéo thanh Độ sáng nền sang trái.
- Sửa: ảnh deep-sky không chụp flat còn mảng xanh lá ở giữa khung. Bước San nền nay gỡ phần tối góc của ống kính theo từng màu trước khi san. Tự chạy ở dự án mới không có flat.
- Nút Tự động theo nền sáng này, không kéo tối lại.
- Áp cho dự án mới. Dự án cũ giữ nguyên ảnh; bấm "Về mặc định" ở trang Hoàn thiện để dùng cách mới, hoàn tác được.

## Trang studio.skyradar.vn: đếm lượt tải xong và hệ máy người bấm (Claude, 2026-12-31, nhánh `feat/dem-ky`, đã đưa lên)

- Kho đếm ghi thêm mỗi file có bao nhiêu lượt **tải tới hết**, và người bấm đang dùng Windows, Mac, Linux, Android hay iPhone. Trước đây chỉ biết lượt bắt đầu tải.
- Tải dở rồi tải tiếp chỉ tính một lượt xong. Vẫn không lưu IP, không cookie. Dòng số trên trang giữ nguyên; xem số mới bằng lệnh trong `setup/README.md`.

## 0.5.1 (Claude, phát hành 2026-12-31, nhánh `feat/ban-0.5.1`)

Gồm mọi mục "0.5.1:" ngay dưới đây. Trong đó có một lỗi người dùng báo: **file CR2 của Canon không hiện ảnh xem trước**, nên cũng không tô được đất.

## 0.5.1: vùng Ngân Hà ôm sát, xem và sửa được (Claude, gộp 2026-12-31, nhánh `feat/mask-ngan-ha`)

- **Vùng Ngân Hà ôm theo ánh sáng trong ảnh** như vùng Ha: lấy từng đám sao, chừa khe bụi, mây, cành cây, quầng đèn. Trước đây là một dải rộng phủ lên cả trời trống. Áp cho dự án Ngân Hà và pano mới đã định vị sao.
- **Dự án cũ giữ nguyên ảnh.** Dự án làm bằng 0.5.0 trở đi có thêm nút **Khoanh lại cho sát** ở vùng Ngân Hà và Nền, hoàn tác được.
- **"Làm tối các vùng khác" đổi thành "Xem vùng đã chọn"**: phủ đỏ đúng phần ảnh mà các thanh chỉnh tới, càng đỏ càng nhiều.
- **Sửa vùng…** (Ngân Hà, Ha, Nền): tô thêm bằng Cọ, bỏ bớt bằng Tẩy. Mép mềm app tự làm lại sau mỗi nét, nét to mép rộng, nét nhỏ mép hẹp. Có Hoàn tác, Về vùng app tìm. Sao và Đất chỉ xem.
- Bài kiểm mới: `gate/region_mask_synthetic.py`, `gate/gui_region_mask.py`.

## 0.5.1: mức đen của máy ảnh đời cũ, flat không có bias (Claude, 2026-12-31, nhánh `fix/muc-den-raw`)

- **Ảnh chụp bằng Canon đời cũ không còn ra đen.** App từng trừ mức đen 2048 cho mọi máy Canon, trong khi 5D, 20D, 30D chỉ có 128, 350D và 400D khoảng 256, 40D và 5D Mark II khoảng 1024. Không có dark hay bias thì ảnh Ngân Hà, pano, vệt sao, timelapse từ những máy này đen một phần hoặc đen hết.
  Pentax, Olympus, Sony DSLR, Fujifilm đời đầu, Panasonic compact, Nikon D7500 chụp RAW 12-bit cũng bị. App nay lấy mức đen của chính file RAW.
- **Có flat mà không có dark, không có bias: góc ảnh không còn bị nâng sáng quá tay.** App từng chia flat khi mức đen của máy còn trong ảnh, nên góc ảnh sáng gấp 3 đến 4 lần thật, máy hãng nào cũng vậy, cả ảnh Ngân Hà lẫn deep-sky. Nay flat chỉ bù phần ánh sáng.
- Chỉ áp cho dự án mới; dự án cũ giữ nguyên kết quả, muốn hết lỗi thì tạo lại.

## 0.5.1: ảnh xem trước của file RAW mọi hãng (Claude, 2026-12-31, nhánh `fix/xem-truoc-raw`)

Người dùng báo bản 0.5.0 không hiện ảnh xem trước của file CR2, nên không tô được "Giữ tiền cảnh". Đã tải RAW thật của các hãng về thử, sửa những chỗ sau:

- **CR2 của Canon hiện ảnh xem trước**, tô đất được. Bản 0.5.0 lấy nhầm dữ liệu RAW trong file làm ảnh xem trước.
- **Máy không có sẵn ảnh xem trước dùng được thì app dựng ảnh từ RAW**: file không có JPEG, JPEG quá nhỏ (nhiều máy đời cũ, DNG), hoặc JPEG bị máy cắt khác khung RAW (Canon G1 X Mark II, vài máy Sony). Trước đây trang Nhập ảnh trống, ảnh mờ, hoặc vùng đất tô bị lệch. Dòng chú thích dưới ảnh ghi "dựng từ RAW".
- **"Mở ảnh" một file RAW** dùng cùng ảnh đó. File RAF của Fujifilm vì vậy cũng dựng từ RAW, khớp với ảnh ghép.
- Nhận thêm đuôi file `.rwl` (Leica), `.fff` (Hasselblad), `.mrw` (Minolta), `.dcr`, `.kdc` (Kodak).
- Vẫn chưa được: `.x3f` của Sigma SD9; `.gpr` của GoPro và `.raw` của Panasonic, Leica đời đầu.

## 0.5.1: trang Dự án và Nhập ảnh mới (Claude, 2026-12-30, gộp 2026-12-31, nhánh `feat/nhap-anh-moi`)

- **Bảng dự án** liệt kê mọi dự án trong thư mục Astro Studio, cuộn là thấy. Bấm một lần là chọn, bên dưới có nút Mở và Xoá. Xoá có hai lựa chọn: xoá file tạm (giữ ảnh đã xuất, muốn chỉnh tiếp phải chạy lại từ ảnh gốc) hoặc xoá toàn bộ (vào Thùng rác). Ảnh gốc không bị đụng.
- **Nhập ảnh**: kéo ảnh vào hoặc chọn trước, app tự nhận loại rồi mới hỏi thêm vài ô. Sáu mục tiêu có hình minh hoạ.
- **Tự tách bộ ảnh trong thẻ nhớ.** Thư mục có nhiều lượt chụp thì app tách theo máy, ống kính, tiêu cự, giờ phơi, ISO, giờ chụp và lúc xoay máy, rồi hỏi dùng lượt nào thay vì ghép lẫn. Bộ từ 5 tấm trở lên đều hiện; ảnh lẻ để riêng. Pano được giữ nguyên một bộ. Deep-sky cùng một vật chụp nhiều đêm vẫn ghép chung được.
- **Tự nhận dark.** Ảnh chụp nắp đậy lẫn trong thư mục được soi từng tấm và đưa vào dark; mỗi lượt chỉ dùng dark cùng giờ phơi và ISO. Đổi loại Light / Dark được ngay ở màn chọn lượt.
- Chọn vài tấm thì chỉ dùng đúng các tấm đó. Chọn từng tấm trong thẻ nhớ lớn đọc nhanh hơn khoảng bốn lần.
- **Lưới ảnh ở giữa trang Nhập ảnh** (Deep-sky, Ngân Hà chụp bằng máy ảnh): thấy cả lượt chụp kèm giờ, tốc độ, ISO, khẩu, tiêu cự; tích hoặc bỏ từng tấm, bôi đen cả loạt rồi bấm phím cách, lấy số tấm tuỳ ý kể từ tấm đang chọn. Nút **Một ảnh** hiện ảnh to, cả lượt thành dải bên dưới.
- **App soi từng tấm và cảnh báo**: file hỏng, ánh sáng lạ, mây che bớt sao, mất nét, rung, khác thông số. App không tự bỏ tấm nào; có nút bỏ hết các tấm bị cảnh báo. 329 tấm soi khoảng một phút rưỡi, chạy nền, không phải chờ.
- **App báo khi máy bị lệch giữa lượt chụp** (đụng chân máy, chân bị lún) dù máy vẫn chụp đều: nói rõ từ tấm nào, kèm nút chỉ lấy phần dài hơn. Có ở Ngân Hà, Deep-sky, Vệt sao và Timelapse. Trước đây vệt sao ghép qua chỗ đó thì núi bị nhân đôi.
- **Xoá toàn bộ** không còn để sót mặt nạ đất trong thư mục dự án.
- **Mục Dark và flat** ngay trên trang Nhập ảnh: thấy app đang dùng dark nào, dark nào không dùng và vì sao; thêm từ thư mục khác, bỏ hoặc dùng lại. Dark lệch giờ phơi, ISO hay khác máy thì báo.
- **Ngân Hà lượt dài: chọn ghép 30 tấm liền nhau hay cả lượt.** Mặc định 30 tấm ở giữa lượt, kéo thanh để lấy đoạn khác. Lượt từ 45 tấm trở xuống vẫn ghép hết.
- **Hết ô trời cắt thẳng trong sương** ở ảnh Ngân Hà có thị trấn dưới sương: app từng đếm đèn trong sương thành sao nên lấy cả thung lũng làm trời (gặp ở bộ D4). Áp cho dự án mới.
- Việc đang chạy có vòng quay, phần trăm và số phút còn lại, thấy được ở mọi trang.
- **Bấm chạy là thấy ảnh ngay**: trang Chạy hiện một tấm ảnh gốc, xong bước nào thì đổi sang ảnh của bước đó.
- **Trước / sau so với tấm ảnh gốc đó**, ở cả trang Chạy, Hoàn thiện và Xuất ảnh. Hai ảnh khớp nhau từng ngôi sao, kể cả khi đã cắt viền hay xoay. Pano và timelapse vẫn so với ảnh chưa chỉnh như trước.

## 0.5.1: máy ảnh Fujifilm, sao ở góc tối (Claude, làm 2026-12-26, gộp 2026-12-30, nhánh `fix/fuji-raf`)

Thử lần đầu bằng file Fuji thật (X-T5, 272 RAF). Giải màu X-Trans đúng ngay, sáu chỗ sau thì sai và đã sửa:

- **Ảnh xem trước của file RAF**: trước đây app không lấy được, nên trang Nhập ảnh trống và không tô được đất.
- **Tô đất trên ảnh Fuji khớp với ảnh ghép**: JPEG trong RAF đã bị máy nắn méo ống kính, lệch RAW tới khoảng 60 điểm ảnh. App nay dựng ảnh để tô từ chính RAW.
- **Đất rất tối không còn bị báo nhầm là có đèn rọi** ở ảnh Ngân Hà (bộ X-T5: 41/45 tấm báo nhầm, nay 0). Đèn thật của bộ X9 vẫn bắt đủ như trước. Chỉ áp cho dự án mới.
- **Timelapse Fuji lúc bình minh không còn tối sập một bậc**: máy để DR tự động đổi sang DR200 thì RAW tối đi một nửa mà ISO, tốc độ vẫn ghi như cũ. App nay đọc được mục đó, thanh **Khử bước nhảy sáng** san được chỗ này. Dự án timelapse cũ phải tạo lại mới có.
- **Sao ở góc tối không còn bị kéo vệt** khi ghép Ngân Hà bằng ống góc rộng, máy hãng nào cũng vậy: app đo một độ méo ống kính chung cho mọi tấm thay vì đoán riêng từng tấm. Góc dưới trái của bộ X-T5 từng lệch tới 28 điểm ảnh, nay dưới 0,6. Chỉ áp cho dự án mới.
- **Hết vệt sáng giữa các vật che ở góc tối của ảnh, thanh gỗ và tường được rọi sáng không còn ngả xám, lẫn sao** ở ảnh Ngân Hà có tô đất: app bù tối góc trước khi đo chỗ nào là trời. Chỉ áp cho dự án mới.
- **Hết mảng nâu dán vào giữa trời cạnh ngọn cây** khi lõi Ngân Hà nằm sát cây: app từng tưởng chỗ trời sáng đó là đèn (gặp ở ảnh cây khô chụp bằng OPPO Find X9 Ultra). Chỉ áp cho dự án mới.

## 0.5.1: ảnh xem trước và định vị sao với RAW điện thoại (Claude, 2026-12-30, nhánh `claude/festive-robinson-448a6b`)

- **Ảnh xem trước đúng với DNG của điện thoại.** Trước đây trang Nhập ảnh, cọ tô đất và AI tìm trời nhận nhầm ảnh phụ dùng cho màn hình HDR (trời xám, đất nhiễu màu). Nay là ảnh chụp thật, đứng đúng chiều.
  Vài file Nikon hỏng ảnh xem trước cũng hết. Máy khác giữ nguyên.
- **Định vị sao khi không biết cỡ điểm ảnh** (Dải Ngân Hà, dự án mới): dò như cũ mà không ra thì dò thêm một lượt không bỏ sót góc nhìn nào. Lúc không định vị được thì chờ lâu hơn khoảng 2 đến 9 giây.
  Định vị được thì cây khô trước trời sao mới tách sạch. Dự án cũ giữ nguyên.

## 0.5.1: trang Xuất ảnh hiện đúng ảnh đang chỉnh (Claude, 2026-12-30, nhánh `fix/xem-thu-anh-xuat`)

- Kéo thanh ở Hoàn thiện rồi sang Xuất ảnh thì ảnh trở về như chưa chỉnh, vì trang này đọc ảnh nhỏ của lần chạy trước. Nay vẽ theo các thanh đang kéo, có cả khung cắt, xoá bụi, thanh thông tin và tên vật thể. Áp cho mọi loại ảnh và video timelapse.
  Tệp xuất ra trước đây không sai: app luôn chạy lại bước Hoàn thiện rồi mới xuất.
- Chỉ đổi khung cắt hoặc xoá bụi thì trang Xuất ảnh cũng hiện theo, trước đây vẫn hiện ảnh đã xuất lần trước.
- Bấm "100%" ở trang này khi có chỉnh sửa chưa xuất: giữ ảnh đang chỉnh (bản thu nhỏ), không nhảy về tệp cũ.
- Bài kiểm mới: `gate/gui_export_view.py`.

## 2026-12-30 (Claude, README tiếng Anh và GitHub Releases)

- `README.md` viết bằng tiếng Anh, bản tiếng Việt ở `README.vi.md`. Có mục nói máy nào đã thử, máy nào chưa, và AI được dùng ở đâu.
- Bản 0.5.0 có trên GitHub Releases, đủ file cho Windows, Mac, Linux. App không đổi.
- Đầu README có ảnh Ngân Hà trên cây khô và lều, 58 tấm từ điện thoại OPPO Find X9 Ultra, dựng bằng bản 0.5.0.

## 0.5.0: ngang bản điện thoại (Claude, phát hành 2026-12-30, nhánh `feat/ngang-mobile`)

- **Mặt nạ theo bản đồ trời.** Dự án Ngân Hà và pano mới đã định vị sao: vùng Ngân Hà lấy theo bản đồ trời cài sẵn (`skyplates.bin`), phủ cả khe bụi tối và phần dải mờ. Ảnh chưa định vị thì nhận theo độ sáng như trước.
  Ha: chỗ bản đồ có khí hydro và ảnh cũng có màu đỏ thì giữ được phần mờ hơn; chỗ chỉ có trên bản đồ thì không thêm gì. Deep-sky chỉ dùng khi đã kéo thanh Ha hoặc RGB; thiên hà không dùng.
  Dự án cũ giữ nguyên (cờ `plates` chỉ có ở dự án mới). Nguồn bản đồ ghi trong `THIRD_PARTY.md`.
- Biểu tượng app mới, giống bản điện thoại.
- **Gỡ nền "Giữ bụi"** (trang Màu & nền). Chỉ trừ độ dốc của trời và tối góc của ống kính, nên bụi mờ phủ rộng gần như còn nguyên: giữ 87 đến 88 % ở ảnh thử, mặt cong cũ giữ 63 %. Là lựa chọn thêm, không phải mặc định: ở ảnh có trời loang lổ nó để lại nhiều loang hơn.
  Ống kính làm tối mỗi màu một kiểu thì gỡ theo từng màu: M42 của Sony A7 không flat hết xanh lục ở giữa, hết tím ở rìa.
- **Mask vật thể nhận bụi mờ** (Hoàn thiện, lớp Nền): thanh "Nhận bụi mờ", "Độ mềm mép mask", nút "Xem mask". Để ở 0 thì ảnh như cũ.
- **Ghép deep-sky khi các tấm lệch hoặc xoay**: nền từng tấm được cân bằng nhau, mép tan dần nên bớt vệt nối. Dự án mới có sẵn, dự án cũ giữ nguyên.
- **Timelapse**: bỏ hoặc dùng lại từng khung, từ đầu tới đây, từ đây tới hết. "Bỏ đèn rọi vào cảnh" gỡ cả luồng đèn chiếu lên trời; dự án cũ đã bật thì tắt rồi bật lại mới có.
- **Xuất JPG có thanh thông tin và tên vật thể.** Thanh trắng, đen hoặc khung: tên ảnh, máy, tiêu cự, khẩu, số tấm, ISO, ngày, nơi chụp, người chụp, logo (logo app, logo của mình, hoặc không). Ảnh đã định vị thì ghi được tên thiên hà, tinh vân, cụm sao, sao sáng kèm vòng tròn đúng cỡ. Mặc định tắt; tắt thì tệp xuất ra giống trước từng byte, TIF không bao giờ có.
  Bảng thiên thể lấy từ OpenNGC (CC BY-SA 4.0), ghi nguồn trong `THIRD_PARTY.md` và cửa sổ Giới thiệu.

## 0.5.0: năm sửa đổi từ đợt soi ảnh thật (Claude, 2026-12-29, nhánh `feat/soi-anh-phan-tot`)

Chỉ áp dụng cho dự án tạo mới. Dự án cũ và ảnh đã duyệt giữ nguyên.

- Mở stack có sẵn: tự cắt viền ít ảnh chồng (dải bọt tím ở mép), toạ độ trời dời theo.
- Tách sao ở ảnh deep-sky: nhân của thiên hà nhỏ (M110) ít bị xoá thành đĩa phẳng hơn. Có ảnh vẫn chưa giữ được.
- Dải Ngân Hà và pano: làm nét không đụng mặt đất, sương có đèn bớt chấm rỗ.
- Dải Ngân Hà: không định vị được mà có vùng đất thì thử lại một lần chỉ với phần trời (đèn thị trấn sáng hơn sao).
- Nikon D4, D4S: biết cỡ điểm ảnh khi tệp RAW không ghi.

## 2026-12-26 (Gemini, trang studio.skyradar.vn: thiết kế Apple & mục Hệ sinh thái SkyRadar)

- Đổi giao diện sang phong cách Apple Dark Mode (nền đêm thiên văn `#0b0e14`, màu nhấn xanh `#409cff`, thanh điều hướng kính mờ, hệ chữ San Francisco).
- Bổ sung mục **Hệ sinh thái SkyRadar** (`#gioi-thieu` / `#ecosystem`) giới thiệu mối liên kết giữa `skyradar.vn` (dự báo săn ảnh, 54 điểm chụp) và `Astro Studio` (xử lý RAW offline).
- Viết lại toàn bộ nội dung tiếng Việt (`/`) và tiếng Anh (`/en/`) theo lối trực diện, súc tích; thêm tab chuyển xem nhanh hai màn hình chính trong app.


## 2026-12-26 (Claude, trang studio.skyradar.vn: tiếng Anh, bài hướng dẫn, SEO)

- **Trang tiếng Anh** ở `/en/`, có ảnh giao diện tiếng Anh chụp từ 0.4.0, nút đổi ngôn ngữ ở đầu trang.
- **Tám bài hướng dẫn, mỗi bài hai thứ tiếng** (`/huong-dan/`, `/en/`): stack Milky Way, star trail, deep-sky, timelapse, pano, Dwarf 3 và Seestar, chụp bằng điện thoại, Sequator cho Mac.
- Tiêu đề, mô tả, H1 theo cụm từ người ta tìm thật; hreflang, dữ liệu cấu trúc (app, bài viết, video), ảnh chia sẻ riêng, sitemap 18 trang.
- Lượt xem tính cả trang tiếng Anh và các bài hướng dẫn. `release.py` sửa số bản ở cả hai trang chủ.

## 2026-12-26 (Claude, trang studio.skyradar.vn đếm lượt xem và lượt tải, đã đưa lên)

- Dưới nút tải có một dòng cho mọi người xem: tổng lượt xem trang, tổng lượt tải, chia Windows và macOS, đếm từ ngày nào.
- Chỉ lưu tổng theo ngày: không cookie, không địa chỉ IP, không thông tin người xem. Bỏ qua robot; app tự tải bản mới được ghi riêng (`update`), không tính vào lượt tải.

## Sau 0.4.0: bản Linux và bản Mac chip Intel (Claude, 2026-12-26)

- **Bản Linux**: một file AppImage, tải về, cho phép chạy, bấm đúp là mở, không phải cài gì. Dành cho máy Intel hoặc AMD 64-bit.
- **Bản Mac chip Intel**: macOS 15 trở lên, tức là Mac đời khoảng 2018 đến 2020. Đã ký và Apple công chứng như bản chip Apple.
- Trang tải có bốn nút, phần cài đặt có ba cột. Bộ đếm lượt tải tính thêm Linux.
- Ảnh ra không đổi, bản Windows không đổi.

## Sau 0.4.0: bản Mac (Claude, 2026-12-26)

- App chạy được trên Mac chip Apple (macOS 15 trở lên), dựng thành `.dmg` trên máy Mac của GitHub. Bản Windows không đổi.
- Trang tải có hai nút Windows và macOS, phần cài đặt viết riêng cho từng hệ. Bản Mac 0.4.0 đã ký và được Apple công chứng; bản Windows chưa ký.
- Nút Dừng, thư mục cấu hình, phông chữ, phím tắt (⌘), lời nhắc bản mới theo từng hệ điều hành.

- **Sửa lỗi có ở cả bản Windows** (bộ cài Windows 0.4.0 chưa có, bản sau mới có): bước tách sao thỉnh thoảng làm cả ảnh đen, hoặc dừng vì lỗi, khi trong một ô ảnh chỉ còn vụn của sao sáng. App lấy nhầm các vụn đó làm hình dạng ngôi sao. Ảnh trước đây chạy được thì không đổi.

## 0.4.0, 2026-12-26

Gồm mọi mục bên dưới cho tới 0.3.9. Bộ cài cho Windows, tải ở [studio.skyradar.vn](https://studio.skyradar.vn); ghi chú phát hành ở `setup/release_notes.json`.

## 2026-12-25 (Claude, vệt sao kiểu mới và bỏ đèn rọi, có trong 0.4.0)

- **Vệt sao**: ba thanh mới. **Màu sao** trả màu thật cho vệt đã cháy trắng, **Đầu to** cho cuối vệt nở tròn (sao càng sáng càng to), **Thon vệt** làm chỗ mờ cũng nhỏ dần. Kiểu Sao chổi và Thon hai đầu dùng sẵn hai thanh sau.
- **Bỏ kiểu Xoáy**: vệt thật bị bẻ cong thì sao vỡ nát. Dự án cũ từng dùng thanh này thì mở lại sẽ thấy vệt thẳng như lúc chụp.
- **Vệt sao chạy tiếp sau cây khô**, cành không bị cắt vụn, tán cây không thành mảng trống. Chỉ áp cho dự án mới.
- **Đèn pin, đèn xe rọi vào cảnh** ở vài tấm không còn làm cỏ cây sáng bất thường: app tự tìm, chỉ bỏ đúng chỗ bị sáng ở đúng tấm đó, không bỏ cả tấm. Đèn rọi vào sương làm sáng cả trời thì app trừ lớp sáng đó, vệt sao không bị đứt. Mây trôi trên đèn thị trấn được để nguyên. Có ở vệt sao và phần đất của ảnh Ngân Hà chụp RAW, dự án mới.
- **Timelapse**: ô **Bỏ đèn rọi vào đất** (nhóm Nhấp, mặc định tắt). Chỗ đất bị rọi lấy lại từ khung gần nhất, vệt sao không dính đèn.
- **Ảnh Ngân Hà có cây**: hết đường gờ giữa trời dựng lại và trời ghép, hết mẩu mây sót ở mép ảnh. Chỉ áp cho dự án mới.
- **Sửa lỗi**: timelapse RAW chụp dọc dừng giữa chừng vì mặt nạ trời lệch cỡ với khung hình.
- **Xuất timelapse nhanh hơn khoảng 3 lần** khi có đuôi sao chổi (167 khung 1080p: 943 giây còn 290 giây), hình không đổi. Thanh tiến độ báo còn khoảng mấy phút.
- **Thư mục output không còn file video dở**: đang xuất thì file nằm trong cache, xong mới xuất hiện. Video cũ đang mở ở chương trình khác thì bản mới lưu cạnh nó, tên có `_v2`.
- **Ước tính dung lượng video** đúng hơn: trước đây báo khoảng 7 MB cho file 41 MB. Lần đầu app báo một khoảng, từ lần sau tính theo video đã xuất của chính dự án.

## 2026-12-25 (Claude, khoanh vùng bằng AI và sửa vùng đất, có trong 0.4.0)

- **Sửa lỗi**: timelapse và vệt sao vẽ sai đường chân trời khi có mái, thanh gỗ hay cành cây chìa từ trên xuống. App nay nhìn chỗ sao đi qua để biết đâu là trời. Có model AI thì AI lo phần mép đất. Chỉ áp cho dự án mới.
- **Sửa vùng đất…** ở trang Hoàn thiện của timelapse và vệt sao: tô thêm hoặc tẩy bớt ngay trên ảnh, không phải chạy lại. Dùng được cả cho dự án cũ.
- **Khoanh cả vật**: bấm một cái lên cây, lều, tinh vân là AI tô cả vật, có Nhỏ hơn, Lớn hơn để đổi cỡ. Có ở Giữ tiền cảnh, tô Bỏ/Giữ của pano và hai chỗ mới. Cần model AI đã tải; không có thì tô bằng cọ như trước.
- **Nhóm Ngân Hà** ở trang Hoàn thiện của timelapse: Làm nổi, Độ nổi chi tiết, Độ bão hoà chỉ tác động lên dải, trên mọi khung của video. Vùng này trôi theo trời, không chạm đất, tự nhẹ đi chỗ mây che. Bấm Xem › Ngân Hà để thấy vùng. Dùng được cho dự án cũ. Ảnh phải có giờ chụp và tiêu cự; không tìm được dải thì app nói lý do.
- **Lớp "Vật"** cho ảnh deep-sky: chọn tinh vân, thiên hà theo tên (ảnh đã định vị) hoặc tô tay, rồi chỉnh riêng độ sáng, màu, chi tiết. Sao và phần còn lại không đổi. Mọi thanh ở 0 thì ảnh y như cũ.

## 2026-12-25 (Claude, tách cây khỏi trời, có trong 0.4.0)

- **Hết mảng xám quanh tán cây** ở ảnh Dải Ngân Hà chụp từ RAW: kẽ lá là trời thật có sao tròn, cành vẫn nét. App tự biết máy đứng trên chân hay đặt trên tracker rồi chọn cách lấy đất.
- Chụp bằng tracker: đất và cây lấy từ tấm nét nhất, không còn bị nhoè do cộng nhiều tấm lệch nhau.
- Vùng đất vẫn do người dùng tô. App chỉ tính lại mép ở gần cây và sườn tối; núi mờ, biển mây giữ đúng vùng đã tô.
- Chỉ áp cho dự án tạo mới. **Dự án cũ giữ nguyên ảnh.** Thiếu ảnh gốc, giờ chụp, hoặc không định vị được sao thì app ghép như trước và ghi rõ lý do.

## 2026-12-25 (Claude, timelapse bám lõi Ngân Hà và nối nhiều đêm, có trong 0.4.0)

- **Bám lõi Ngân Hà** (trang Hoàn thiện của timelapse, nhóm Động): khung hình trôi theo lõi suốt video, xem trước được ngay. App tự tìm lõi bằng sao và giờ chụp, nên ảnh phải có giờ chụp và tiêu cự. Tìm không được thì ghi rõ lý do.
- **Khung dọc 9:16** cho video, chọn được ở trang Hoàn thiện và trang Xuất.
- **Nối nhiều đêm** (trang Xuất): thêm dự án timelapse khác, đổi thứ tự, chuyển cảnh mềm. Mỗi đêm giữ màu đã chỉnh ở dự án của nó; chuyển động và khung hình lấy theo dự án đang mở.
- **Bỏ khung sương trùm** (trang Hoàn thiện, nhóm Nhấp, mặc định tắt): bỏ những khung sương ập vào che kín trời rồi tan ngay, làm video nháy. App ghi rõ là khung nào trước khi bỏ. Mây ra vào dưới thung lũng, sương mới lấn một góc và đoạn sương dài vẫn giữ.
- Không bật các phần này thì video xuất ra như cũ.
- **Màu trong app khớp với Photos, Lightroom**: trên màn hình có hồ sơ màu riêng, app vẽ thẳng số sRGB nên ảnh trong app đậm và gắt hơn file xuất. Nay app đổi theo hồ sơ của màn hình lúc vẽ. File xuất không đổi. Dự án cũ không phải chạy lại.

## 2026-12-25 (Claude, sửa lỗi bản 0.3.9 và thêm Gỡ nền, có trong 0.4.0)

- **Sửa lỗi**: ảnh Ngân Hà đã kéo "Làm nổi Dải Ngân Hà" hay "Độ nổi chi tiết" thì nút **Tự động** của Cả ảnh và Nền trời báo "Không đo được ảnh". Nay chạy được.
- **Gỡ nền** cho ảnh Ngân Hà: ô tích ở vùng Nền, kèm thanh Mức gỡ nền. Trừ ánh đèn đô thị và mảng màu loang, giữ dải Ngân Hà, sao và đất đã tô. Mặc định tắt, ảnh cũ không đổi.
- **Tiến độ khi stack ảnh máy ảnh** hiện suốt quá trình kèm tên việc đang làm, không còn im vài phút. Kết quả ghép không đổi.
- **Trang Nhập ảnh**: ẩn ngay ô không cần khi chọn mục tiêu, nói lý do khi chưa tạo được dự án, hết nhắc bước San nền ở ảnh Ngân Hà.
- **Giao diện**: thanh bước thu gọn hiện lại số; trang Chạy còn một nút Chạy tất cả và có lối sang Màu & nền; trang Màu & nền ngắn lại, nút cuối không bị cắt; màn hình đầu gợi ý kéo thả ảnh.

## 0.3.9, 2026-12-25

App tự làm mọi bước, không cần Siril nữa (mục ngay bên dưới), cùng các mục ghi "chưa phát hành" phía dưới.

## 2026-12-25 (Claude, bỏ Siril khỏi app)

- **App không còn gọi Siril.** Đọc RAW, dark, flat, giải màu, căn sao, ghép ảnh, định vị, cân màu theo sao đều là code của Astro Studio. Bộ cài không kèm Siril nữa; file RAW đọc bằng LibRaw.
- Thử lại trên ảnh thật Nikon D4, D600, Z6 II và Dwarf 3 (Ngân Hà, deep-sky, star trails, timelapse, pano): kết quả ngang bản cũ. Chưa thử được trên file Fuji X-Trans và mosaic deep-sky nhiều ô.
- **Ảnh cũ giữ nguyên.** Dự án đã làm xong không đổi; chỉ bước nào chạy lại mới dùng cách mới.
- Danh mục sao Gaia đã tải vẫn dùng tiếp. Gỡ nền bằng GraXpert ở dự án rất cũ đổi sang cách của app khi chạy lại.
- **Sửa lỗi** (chỉ có ở bản chưa phát hành): ảnh Ngân Hà từ RAW mà không tô đất thì dừng ở bước tách trời và đất.
- **Cửa sổ Giới thiệu** kể rõ phần nào app tự viết, phần nào của người khác. Trang studio.skyradar.vn có thêm mục Bên trong.

## 2026-12-25 (Claude, chữ trong app khớp với cân màu mới, chưa phát hành)

- Trang Định vị & cân màu ghi đúng là ảnh Ngân Hà từ RAW đã cân màu theo sao (trước đó ghi "giữ đúng như máy chụp"). Hai dòng nhật ký stack có bản tiếng Anh.
- Đổi dự án Ngân Hà cũ làm từ TIF, JPG sang cách mới thì không còn thử đo sao trong file RAW không có; màu vốn vẫn giữ nguyên.

## 2026-12-25 (Claude, làm nổi dải mà không nhạt màu, chưa phát hành)

- **Thanh "Làm nổi Dải Ngân Hà"** giờ nâng ánh sáng của riêng dải. Trước đây nó nâng luôn lớp trời xám nằm trước dải, nên dải sáng lên mà trông bạc. Độ sáng khi kéo vẫn như cũ, chỉ màu của dải đậm lên;
  trời, đất và khe bụi giữ nguyên. Chỉ áp cho dự án tạo mới.

## 2026-12-25 (Claude, app tự ghép phần trời ảnh Ngân Hà, chưa phát hành)

- **Phần trời ghép theo sao giờ do app tự ghép**, không qua Siril. Màu trời là trung bình của cả bộ ảnh thay vì theo tấm đầu; mép cây, mép núi bớt hẳn đốm tím và lục; sao nét ngang Siril.
  Chỉ áp cho dự án Ngân Hà tạo mới từ 8 tấm RAW trở lên.
- **Bộ cài có sẵn numba**, người dùng không phải tải thêm gì.

## 2026-12-24 (Claude, cân màu trời theo sao, đất cân riêng, chưa phát hành)

- **Ảnh Ngân Hà từ RAW được cân màu**: bầu trời cân theo màu của sao trong ảnh, hết ngả lục lam; phần đất cân riêng, sương và núi hết ám lục mà cây vẫn xanh, đèn vẫn ấm. Độ sáng không đổi.
  Không cần tải danh mục sao. Chỉ áp cho dự án tạo mới từ RAW; ảnh TIF, JPG giữ màu có sẵn trong file.
- **Sửa lỗi**: tạo dự án Ngân Hà bằng dòng lệnh với cả thư mục RAW thì ảnh bị mất màu của máy, ra ngả lục.
- **Máy đã đổi kính lọc** (máy mod, dư đỏ): app tự nhận ra và cân cả đất theo màu ban ngày đo được từ sao, nên ảnh hết tím hồng.

## 2026-12-24 (Claude, đất tối hết hồng tím, chưa phát hành)

- **Màu đất tối** ở ảnh Ngân Hà có tiền cảnh giờ đúng như máy chụp. Trước đây rừng, núi tối bằng mức nhiễu bị dư đỏ và lam, thành hồng tím khi kéo sáng. Bản stack cũng bớt mảng lục ở góc trời. Chỉ áp cho dự án tạo mới.
- **Phần đất do app tự gộp**: xếp các tấm chồng lên nhau rồi lấy trung bình, không qua Siril nữa. Siril chỉ lo phần trời ghép theo sao.
- **Nút Tự động** ở ảnh có tiền cảnh khử màu nền trời bằng thanh bão hoà của nền, không nhuộm cả ảnh nữa nên đất giữ nguyên màu.
- **Thanh bão hoà nền trời** kéo trái thì lớp sáng nền phủ trước dải Ngân Hà cũng mất màu theo, dải giữ màu của chính nó. Dự án đã kéo thanh này sẽ đổi màu nhẹ ở vùng dải.

## 2026-12-24 (Claude, dải Ngân Hà mượt hơn và đúng màu hơn, chưa phát hành)

- **Thanh Dải Ngân Hà** nâng ánh sáng theo mảng lớn, hạt li ti giữ gần như cũ. **Thanh Chi tiết** có giới hạn, nên khe bụi không còn thành mảng có mép.
- **Khe bụi không còn ám xanh** khi kéo Độ bão hoà Ngân Hà. Chỗ tối không được thêm màu, lõi ngả kem cam. Mây sao xanh chỉ đậm lên khi kéo thanh màu lam, lam ngọc hoặc tím. Màu có trần, theo số đo 19 ảnh đoạt giải.
- Mask vùng Ngân Hà giữ trọn phần lõi hẹp, trước đây lõi chỉ được khoảng 40 % tác dụng của thanh. Dự án làm bằng bản cũ hơn sẽ báo "cần chạy lại" ở trang Hoàn thiện.

## 2026-12-24 (Claude, xoay pano bằng tay, đường cong, thanh màu, chưa phát hành, nhánh `feat/pano-curve`)

- **Pano, trang Kiểm tra khung:** kéo ngay trên ảnh để xoay, giữ Shift hoặc nút phải để nghiêng. Khung "Tự do" cho gõ góc nhìn rộng × cao bằng độ. Có nút Cân thẳng, Về giữa, Hoàn tác (Ctrl+Z).
  Xem được viền từng tấm kèm số tệp, bật tắt đường chân trời, và thanh "Xem sáng hơn" chỉ để nhìn. Xoay sang hướng khác thì chân trời đã cân vẫn thẳng.
- **Cắt khung pano ngay trên ảnh** (nút Cắt hoặc phím C ở trang Kiểm tra khung): hiện mọi chỗ đã chụp, kéo cạnh, góc hoặc giữa khung để chọn phần giữ lại. Có tỉ lệ khung, nút Không viền,
  số điểm ảnh sẽ xuất. Mở lại vẫn kéo rộng ra được. Bốn thanh cắt theo phần trăm chỉ còn hiện ở dự án cũ đã dùng chúng.
- **Đường cong** ở trang Hoàn thiện, có histogram phía sau, cho cả ba kênh hoặc từng kênh. Ngân Hà, pano, vệt sao, timelapse có thêm đường riêng cho trời và cho đất. Để thẳng thì ảnh không đổi một bit.
- **Chấm điểm trung tính:** bấm vào chỗ đáng ra phải xám, app đặt hai thanh Nhiệt độ màu và Cân lục – hồng.
- **Pano, ô "Cân màu giữa các tấm"** (mặc định tắt): trời đổi sáng trong lúc chụp làm pano loang màu, thấy vệt ghép; tích ô này thì hết, thấy ngay trên ảnh xem trước. Màu chung của cả pano giữ nguyên.
- **Pano, phóng tới 100 % ngay lúc canh khung:** app vẽ từ chính các ảnh gốc, không phải bản xem nhanh nữa. Nút 100 % cho một điểm ảnh của pano bằng một điểm ảnh màn hình.
- **Pano, cân theo chân trời** (nút "Cân theo chân trời…" hoặc phím G): bấm vài điểm dọc chân trời, pano tự thẳng lại.
- **Pano, bấm một chỗ để biết nó thuộc tấm nào**, chuyển qua lại giữa các tấm cùng chụp chỗ đó, mở riêng tấm đó ra xem, hoặc bỏ hẳn tấm đó.
- **Pano, tô Bỏ (đỏ) và Giữ (xanh) trên từng tấm:** xoá máy bay, đèn xe, người đi qua, hoặc chọn tấm đẹp hơn ở chỗ chồng nhau. Không làm thủng ảnh: chỗ không còn tấm nào khác thì vẫn lấy tấm cũ.
- **Pano, báo tấm bị mềm hoặc rung:** bảng khung có thêm cột Cỡ sao, tấm nào sao to hơn hẳn thì ghi tên ra. App không tự bỏ tấm nào.
- **Pano, xuất lớp cho Photoshop** ở trang Xuất ảnh (mặc định tắt): trời và tiền cảnh thành hai ảnh, từng tấm thành một lớp đã uốn đúng chỗ, chỗ trống trong suốt. Mọi tệp cùng cỡ, chồng khít lên nhau.
- **File xuất ghi rõ là màu sRGB** (TIF, JPG, ảnh web, khung JPG của timelapse), để Photoshop và Lightroom hiện đúng màu như trong app. Điểm ảnh không đổi.
- **Soi loang** (nút cạnh Báo cháy, phím L): phóng đại chênh lệch màu để tìm chỗ loang, vệt ghép, góc ám màu. Chỉ để nhìn.
- Ảnh phong cảnh có thêm thanh Vùng tối và Vùng trắng. Các thanh nhiệt độ màu và lục – hồng có vạch chuyển màu như các app chỉnh ảnh khác.

## 2026-12-24 (Claude, thanh Độ bão hoà Ngân Hà mạnh hơn, nút Tự động hết hồng, chưa phát hành)

- **Độ bão hoà của vùng Ngân Hà** (cả thanh chung và thanh từng màu): kéo hết cỡ giờ là 9 lần màu gốc, trước là 2,5 lần. Nửa đầu thanh vẫn nhẹ gần như cũ. Trời và đất không đổi.
  Dự án đã kéo thanh này sẽ báo "cần chạy lại" ở trang Hoàn thiện và ra đậm màu hơn.
- **Nút Tự động** không còn làm cả ảnh ngả hồng khi một góc trời ngả lục, hoặc khi có sương sáng đèn.

## 2026-12-24 (Claude, trang studio.skyradar.vn làm lại bằng 0.3.8)

- Ảnh Ngân Hà, star trails, Vùng Orion làm lại từ đầu trong app 0.3.8. Thêm mục Star trails với bảy kiểu vệt, mục Timelapse có video, và các tính năng mới của 0.3.8.
- Máy chủ trang trả video theo từng đoạn để Safari phát được.

## 2026-12-24 (Claude, núi đen ở ảnh xem trước, chưa phát hành)

- **Trang Chạy, ảnh có tiền cảnh:** ở bước Khử nhiễu và Làm nét, ảnh xem trước dùng nhầm kiểu kéo sáng của ảnh tinh vân nên núi đen kịt, trời ngả lục hơn. Nay giữ đúng kiểu của bước Tách trời và đất. Chỉ sai lúc hiển thị, file và ảnh cuối không đổi.

## 0.3.8, 2026-12-24

Hai mục ngay bên dưới: AI tô đất, nút Tự động, mask Ngân Hà mềm; kéo thanh là ảnh đổi theo.

## 2026-12-24 (Claude, AI tô đất, nút Tự động, mask Ngân Hà mềm)

- **AI tô sẵn đất:** tích "Giữ tiền cảnh" là app tìm bầu trời và tô phần còn lại, khoảng 6 giây, rồi sửa bằng Cọ hoặc Tẩy. Cần tải model SAM 2.1 tiny một lần (117 MB). Không tải thì tô tay như cũ.
- **Danh sách model AI** (menu Trợ giúp, hoặc nút cạnh cọ): tên, làm được gì, dung lượng, giấy phép; tải, dừng, tải tiếp, xoá. Model chạy trên máy, ảnh không gửi đi đâu.
- **Nút Tự động** cạnh tên mỗi nhóm thanh trượt ở trang Hoàn thiện: đo ảnh rồi đặt sáng tối, cân trắng, nền, nhiễu. Chỉ chạy khi bấm, Ctrl+Z trở lại được.
  Ảnh Ngân Hà, pano, vệt sao giờ cũng được cân trắng khi bấm, và không để nền ngả lục ở chân trời.
- **Mask Ngân Hà** vẽ theo ánh sáng thật của dải, mép tan dần rộng hơn nhiều so với trước; chỗ giáp đất vẫn sát mép. Dự án đang có sẽ báo "cần chạy lại" ở trang Hoàn thiện, chạy vài giây.

## 2026-12-24 (Claude, kéo thanh là ảnh đổi theo, nhánh `feat/keo-truc-tiep`)

- Trang Hoàn thiện: đang kéo thanh thì ảnh đổi theo tay, không phải nhả ra mới thấy. Lúc kéo ảnh hơi mềm, dừng tay hoặc nhả ra là nét lại. Áp cho Ngân Hà, pano, Deep-sky, vệt sao, timelapse
  (cả lúc kéo thanh thời gian).
- Trang Kiểm tra khung của pano: kéo Nghiêng, Xoay, Cắt cũng thấy ngay.
- Deep-sky: sau khi thả một thanh nặng (Độ sáng tinh vân…), bản nét ra nhanh hơn 2 đến 3 lần.
- Ảnh xuất ra không đổi.

## 0.3.7, 2026-12-24

Pano và Mosaic chung một mục trên trang Nhập ảnh (mục ngay bên dưới).

## 2026-12-24 (Claude, Pano và Mosaic chung một mục)

- Trang Nhập ảnh: mục "Pano" thành **Pano / Mosaic**, bên trong chọn **Pano Ngân Hà** hoặc **Mosaic deep-sky**. Ô tích "Ghép mosaic" ở Deep-sky bỏ đi.
- Bộ Deep-sky mà app thấy nhiều ô trời thì tự sang Mosaic deep-sky (trước đây là tự tích ô). Bấm lại Deep-sky thì giữ một ô, app có câu nhắc và không tự đổi nữa.
- Chọn Mosaic bằng tay thì tạo dự án được ngay, không phải chờ bước dò. Seestar và ảnh TIF cũng vào được mục này (chỉ có mosaic).
- Dự án tạo ra không đổi: `gate/gui_dot4_import.py` so 32 tình huống với trang Nhập cũ, thêm ba mục `import:` trong `gate/round3_synthetic.py`.

## 0.3.6, 2026-12-24

Nhận pano chụp ống tới 60 mm, hết kẹt nút "Tạo dự án" (mục ngay bên dưới).

## 2026-12-24 (Claude, pano ống 50 mm)

- App tự nhận bộ pano chụp bằng ống tới 60 mm. Trước đây chỉ xét tới 35 mm nên bộ 35 khung ống 50 mm bị coi là Deep-sky.
- Nút "Tạo dự án" chỉ còn chờ bước dò mosaic khi mục tiêu là Deep-sky. Chọn Pano, Ngân Hà, Vệt sao, Timelapse thì tạo được ngay; trước đây nút mờ tới khi dò xong (44 giây với bộ trên).
- Bộ được đoán là pano hoặc Ngân Hà mà đổi sang Deep-sky thì lúc đó app mới dò mosaic.

## 0.3.5, 2026-12-24

Ảnh gốc đúng như máy chụp, cùng stack ảnh TIF và sửa lỗi Làm nét của 0.3.4 (chưa phát hành riêng).

## 2026-12-24 (Claude, ảnh gốc đúng như máy chụp)

- Dự án mới (Ngân Hà, pano, vệt sao, timelapse): thanh trượt ở 0 thì ảnh đúng là bản stack. Màu chỉ gồm cân trắng lúc chụp và ma trận của hãng; không dìm tối đất, không đẩy sáng,
  không thêm tương phản. Gỡ tối góc, khử nhiễu, làm nét luôn bật và được kiểm là không đổi sáng, màu.
- Ô "Giữ tiền cảnh": tích thì tô vùng đất bằng cọ rồi mới chạy được; không tích thì cả ảnh ghép theo sao. App không tự đoán vùng đất nữa.
- Trang Nhập ảnh tách **Ngân Hà** (stack) và **Pano** (ghép khung) thành hai mục tiêu riêng.
- Ảnh phong cảnh không còn cân trắng theo sao (từng làm ảnh ngả lục). Muốn đổi màu thì kéo thanh Nhiệt độ màu và Cân lục – hồng.
- Ngân Hà từ RAW sáng đúng như tấm gốc (trước đó bộ D4 tối mất 35 %). Vệt sao hết ngả tím, đèn trong sương hết ngả hồng.
- Ngân Hà từ RAW trừ đúng mức đen của cảm biến: máy như Z6, Sony, Canon không chụp dark từng ra vùng tối tím và sáng gấp nhiều lần.
- Gỡ tối góc đo lại theo từng hàng: hết tối ở góc trên khi nửa dưới khung là đất, hết vòng cung nhạt ở góc khi trời sáng dần xuống chân trời.
- Pano mới bỏ ô "San nền trời". Trang Hoàn thiện của timelapse mở đúng khung đang chọn.

## 0.3.4, 2026-12-23

Stack ảnh TIF và sửa lỗi dừng ở bước Làm nét (hai mục ngay bên dưới).

## 2026-12-23 (Claude, stack ảnh TIF)

- Thư mục ảnh TIF (từ Lightroom, điện thoại…) tạo được dự án stack Deep-sky và Ngân Hà một hướng, không chỉ Timelapse. Cần ít nhất 3 ảnh; dark, flat, bias nếu có cũng phải là TIF.
- App bỏ đường cong màu của file theo hồ sơ màu trước khi stack, không debayer, không áp thêm ma trận màu máy ảnh. Vệt sao và ghép pano vẫn chỉ nhận RAW.

## 2026-12-23 (Claude, sửa lỗi Làm nét người dùng báo ở 0.3.3)

- Ảnh Dải Ngân Hà có tiền cảnh không còn dừng ở bước Làm nét với lỗi OpenCV `ksize.width > 0`. App đo cỡ sao theo từng ô; ô có đá sáng, đèn hoặc bóng đen có thể đo ra 0. Ô đó nay dùng cỡ sao đo trên cả ảnh; cả ảnh cũng không đo được thì giữ nguyên phần đó.
- Ảnh nào trước đây chạy được thì kết quả không đổi, nên không tăng `version` và dự án cũ không phải chạy lại.
- `gate/run_gate.py` thêm bốn mục `sharpen_land`.

## 0.3.3, 2026-12-23

Timelapse, tự báo và cài bản mới, sửa mây sáng sát đồi (ba mục ngay bên dưới).

- Bộ cài kèm FFmpeg 9.1 (bản GPL-3 của gyan.dev) để xuất video, máy người dùng không phải cài gì thêm.
- Áp "Công thức" trong dự án timelapse giữ nguyên các mốc màu và kiểu vệt sao; màu của công thức vào khung đang xem.

## 2026-12-23 (Claude, tự báo và cài bản mới)

- Bản cài đặt tự hỏi `studio.skyradar.vn` khi mở. Có bản mới thì trang Dự án hiện một khối nhỏ: có gì mới, nút tải, dừng, tải tiếp, rồi `Cài và mở lại`. App đóng, cài, mở lại đúng dự án đang làm. Không có cửa sổ bật lên.
- Menu Trợ giúp có `Kiểm tra bản mới…` và công tắc tự kiểm tra. Hộp Giới thiệu ghi số bản đang dùng.
- App chỉ nhận bản có chữ ký của tác giả và đúng SHA-256. `setup/release.py` ký, đẩy lên R2 và cập nhật trang tải.
- Trình cài không đụng tới tệp nào khi app còn mở.

## 2026-12-23 (Claude, mây sáng sát đồi)

- Ảnh Dải Ngân Hà có tiền cảnh: mây được đèn chiếu sáng, che hết sao và nằm ngay trên đồi không còn bị nhận nhầm là đất (ảnh ra có một cột màu lạ đứng trên đồi). Bước `mw_split` có tham số `cloud`, chỉ bật cho dự án tạo mới; dự án cũ giữ nguyên ảnh và cache, muốn sửa thì tạo lại dự án.
- `gate/run_gate.py` thêm hai mục `cloud_over_hill`: mây trên đồi là trời, sương dưới dãy núi vẫn là đất.

## 2026-12-23 (Claude, sửa timelapse)

- Xuất video không ghi đè MP4 mà dự án không tạo ra (tên mới thêm `_v2`). FFmpeg ghi vào `.part.mp4` rồi mới đổi tên, nên dừng giữa chừng thì video cũ còn nguyên; FFmpeg chết thì báo rõ.
- Xuất 1080p nhanh hơn: khung thu về cỡ video trước khi chỉnh màu, bộ D4 từ khoảng 19 giây còn 4,2 giây mỗi khung. `timelapse_export` lên version 2.
- Đã có mốc màu mà kéo thanh màu ở khung khác thì app tự thêm mốc ở khung đó. Tua khung không còn làm đổi thông số đã lưu. Vệt sao trong xem trước không mất khi vẽ lại cùng khung.
- Tách set: máy nghỉ quá 30 giây so với nhịp thường là sang set khác (trước là 45 giây).
- Bộ JPG: xếp theo số trong tên file khi ảnh không ghi giờ chụp; đường chân trời không còn coi biển mây sáng là trời.
- Vệt sao mọc dần và đuôi sao chổi có màu thật của sao (lam, trắng, cam), nền trời không ngả tím dần theo thời gian.
- Ước tính chỗ trống và thời gian theo số đo thật; bộ nhớ đệm xem trước giới hạn 768 MB; thư mục có FITS đã stack kèm JPG lại mở thành Ảnh đã stack.
- Thử trên ba set của máy D4 (404 tấm): đủ các loại timelapse và hai ảnh startrail, kết quả ở [HANDOFF.md](HANDOFF.md).

## 2026-12-23 (Claude, nút Tự động cho thanh trượt — nhánh `feat/nut-tu-dong`)

- Trang Hoàn thiện có nút **Tự động** cạnh tên nhóm thanh trượt: đo ảnh rồi đặt các thanh của nhóm đó. DSO: Ánh sáng, Màu, Nền trời. Dải Ngân Hà và pano (`mw_layers`): Cả ảnh, Nền trời,
  Mặt đất. Vệt sao: Cân trắng, Bầu trời, Mặt đất, Cả ảnh. Thanh thuộc về gu (độ bão hoà, Ha, sao, Làm nổi đối tượng, kiểu vệt) không có tự động.
- Chỉ chạy khi bấm, không tự chạy lúc mở ảnh. Một lần Ctrl+Z là về như cũ. Bấm hai lần ra đúng như bấm một lần. Kéo thanh trong lúc app đang đo thì giữ thanh theo tay người dùng.
- `autotune.py` (mới) chỉ tính số cho thanh trượt, không đụng điểm ảnh; không đổi mặc định hay `version` bước nào.
- Kiểm thử mới: `gate/autotune_synthetic.py` (nằm trong `run_gate.py`, `run_parallel.py`), `gate/gui_auto.py`.

## 2026-12-23 (Gemini, timelapse)

- Thêm mục tiêu thứ 5 **Timelapse** trên trang Nhập ảnh (nhận chuỗi RAW máy ảnh lẫn JPG/TIF) và nút **"Tạo Timelapse từ bộ ảnh này…"** trên dự án Vệt sao (tạo dự án song song dùng lại đúng ảnh gốc, không sao chép).
- Ba bước mới `timelapse_prep` → `timelapse_finish` → `timelapse_export` (`timelapse.py`, `stages_timelapse.py`, `video.py`), không đổi `version` bất kỳ bước cũ nào:
  - Proxy tuyến tính 16-bit nén căn bậc hai cho tua xem nhanh và xuất nhanh `720p`.
  - **Khử nhấp nháy (deflicker)** tuyến tính bền ngoại lai + **tự giữ dốc sáng bình minh/hoàng hôn** + ổn định cân trắng; **Holy Grail** tự bù bước nhảy EXIF phơi sáng/ISO và nội suy **keyframes PCHIP** mượt giữa nhiều mốc màu.
  - **Vệt sao mọc dần / đuôi sao chổi** hoạt hình chỉ trên nền trời (`sky_mask`), mặt đất và mây giữ nguyên sắc nét.
  - **Ken Burns** (lia / phóng sub-pixel mượt, có lọc chống moiré cho sao và giảm tốc hai đầu).
  - Xuất **MP4 (H.264 `yuv420p`, `faststart`)** qua FFmpeg (tuỳ chọn trong `tools.py`), chọn `720p` / `1080p` / `4K` / cỡ gốc, tỉ lệ `16:9` / gốc, `24–60 fps`, chất lượng, và tuỳ chọn giữ chuỗi ảnh JPG đã chỉnh.
- Trang Hoàn thiện có thanh timeline (`▶ Phát`, kéo khung, `+ Mốc` / `Xoá mốc`, `◀` / `▶`) và biểu đồ `DeflickerPlot` vẽ đường sáng gốc vs sau khử nhấp nháy cùng dấu mốc Holy Grail. Trang Xuất tự đổi sang **Xuất video** cho dự án Timelapse.
- Kiểm thử: `gate/timelapse_synthetic.py` (9/9), `gate/gui_timelapse.py` (vi/en), `gate/gui_dot4_import.py` (22/22 vi/en), `gate/i18n_check.py` (915 window / 228 engine), `gate/run_parallel.py` (226/226, M31 và Orion lệch 0/65535), và thử trên 20 tấm RAW Nikon D4 thật (`1080p` thường + `720p` sao chổi + Ken Burns).

## 2026-12-23 (Claude, trang studio.skyradar.vn theo bản 0.3.2)

- Ảnh trưng bày và ảnh màn hình làm lại bằng bản 0.3.2. Thêm nội dung: mở ảnh đơn, mosaic, panorama, các công cụ ở trang Hoàn thiện, chỗ trống cần khi chạy.

## 2026-12-23 (Claude, mở tải bản 0.3.2)

- Bộ cài nằm ở bucket R2 riêng `astro-studio-releases`, trang studio.skyradar.vn phát ở `/tai/<tên file>` và có nút tải.

## 0.3.2, 2026-12-23

Gồm mọi mục ghi ngày 2026-12-23 bên dưới, trừ mục 0.3.1.

## 2026-12-23 (Claude, thông tin để mở mã nguồn)

- `THIRD_PARTY.md`: đủ các phần đi kèm bộ cài, giấy phép và chỗ lấy mã nguồn; nguồn của danh mục sao Gaia. README: bảo hành, dữ liệu và mạng, tên và logo không theo GPL.
- Hộp Giới thiệu có link tới mã nguồn.

## 2026-12-23 (Claude, nút ủng hộ)

- Nút nhỏ "♡ Ủng hộ tác giả" ở đáy cột bước, mục cùng tên trong menu Trợ giúp và hộp Giới thiệu. Rê chuột vào nút thì hiện thẻ có mã VietQR và lời mời, rời chuột 5 giây thì tự đóng; bấm thì thẻ đứng yên, Esc hoặc bấm chỗ khác thì đóng. Mã vẽ ngay trong app, không cần mạng. Tài khoản, link nước ngoài: `gui/donate.py`.
- Hộp Giới thiệu ghi rõ app dùng Siril (GPL-3.0) và không phải sản phẩm của nhóm Siril.

## 2026-12-23 (Claude và Gemini, vòng 3)

- Thêm: Công thức chỉnh (lưu bộ thanh trượt, áp cho ảnh khác), Xoá bụi cảm biến (bấm lên đốm bụi, hoàn tác được), Báo cháy / chết đen (phím J).
- Sửa: vệt sao chụp dọc; chạy lại bước ghép vẫn dùng bản ghép cũ; một tệp RAW hỏng làm dừng cả lượt quét; xem trước hiện ảnh cũ sau khi chạy lại; lần xuất đầu ghi đè tệp có sẵn; đóng app hoặc xoá dự án khi đang ghi ảnh.
- Nhanh hơn, ảnh giống từng bit: khử nhiễu, làm nét, bước đọc ảnh của pano.

## 2026-12-23 (Claude và Gemini, giao diện đợt 3 và 4)

- Xuất ảnh: chọn thư mục, định dạng (TIF 16-bit, JPG gốc, JPG web), cỡ cạnh dài của JPG web; có ước tính dung lượng. Không đổi gì thì ra đúng ba tệp như cũ. Tệp có sẵn của người dùng ở thư mục khác không bị ghi đè (tên mới thêm `_v2`).
- Cắt ảnh: nút `Cắt` dưới ảnh ở trang Hoàn thiện, kéo khung với tám tay nắm, chọn tỉ lệ, hoàn tác được. Chỉ cắt lúc xuất, mở rộng lại lúc nào cũng được.
- Trang Dự án: danh sách Gần đây có ảnh nhỏ, loại dự án, dung lượng. Nút `Dọn tệp trung gian…` xoá ảnh của các bước giữa chừng (dự án DSO thử: 1,7 GB còn 0,7 GB), giữ bản stack và mọi tệp cần để chỉnh, xuất.
- Trang Nhập ảnh: bốn mục tiêu Deep-sky, Ngân Hà & Pano, Vệt sao, Ảnh đã stack, app tự đoán sau khi quét; chọn được nơi lưu dự án.
- Thanh bước thu gọn bằng Ctrl+B; Ngôn ngữ nằm trong menu Xem; dòng nhật ký rút gọn dễ đọc; trang Vệt sao chia nhóm thanh trượt; chú thích dưới ảnh có dấu … khi thiếu chỗ.
- Sửa: chạy lại từ một bước mà các bước sau vẫn giữ ảnh cũ; đóng app lúc còn việc chạy nền; đóng dự án pano mà tệp căn ảnh vẫn bị giữ mở.

## 2026-12-23 (Gemini, tách `gui/app.py` — giao diện đợt 2)

- Tách `astrostudio/gui/app.py` (4.295 dòng) thành `gui/common.py` (353 dòng), 7 mixin theo trang trong `gui/pages/` (`project.py`, `importing.py`, `framing.py`, `run.py`, `colour.py`, `finish.py`, `export.py`) và khung cửa sổ `gui/app.py` (824 dòng); mọi tệp đều dưới 1.000 dòng, không đổi hành vi hay giao diện.
- Giữ nguyên toàn bộ tên mà `gate/`, `cli.py`, `setup/` nhập từ `astrostudio.gui.app`, đồng thời đảm bảo các tên bị gate gán đè (`QSettings`, `QFile`, `remember_project`, `recent_projects`, `MainWindow.start_run`) có hiệu lực ở mọi trang sau khi tách.
- Cập nhật `gate/i18n_check.py` quét đệ quy thư mục `astrostudio/gui/` (`rglob('*.py')`) và thêm `gate/gui_dot2.py` kiểm cấu trúc, xuất tên, gán đè, đóng gói và đối chiếu từng pixel (28/28 ảnh trước/sau tách giống hệt 0 pixel lệch).

## 2026-12-23 (Gemini, nâng giao diện đợt 1)

- Gộp thanh đáy ở trang Hoàn thiện (DSO, Dải Ngân Hà, pano, vệt sao) và trang Kiểm tra khung (pano) còn một thanh duy nhất, vẫn giữ nút `Tiếp: …` sang bước sau; thêm nút `Làm lại` cạnh `Hoàn tác`.
- Mỗi màn tối đa một nút xanh: ở trang Hoàn thiện / Kiểm tra khung pano / Xuất ảnh khi nút hành động của trang đang bật thì `Chạy tất cả` trên thanh đầu về nút thường; ẩn cặp `Dừng / Chạy tất cả` khi chưa mở dự án.
- Hàng nút phân đoạn (`QPushButton#seg`): bo góc, nằm trong khung tối (`#segTrack`), nới khoảng để dấu chấm `•` không dính mép chữ hay viền (kể cả hàng 6 vùng của `mw_layers`).
- Histogram RGB giữ nguyên dưới ảnh, thêm công tắc `Log | Tuyến tính` (nhớ lựa chọn); ẩn thanh xem và histogram khi chưa có ảnh.
- Hiện `X, Y · R G B (xem trước 8 bit)` dưới con trỏ chuột ngay trên thanh dưới ảnh (đọc từ ảnh xem trước 8 bit, có hỗ trợ chia Trước/sau và phím `\`).

## 2026-12-23 (Claude và Gemini, sửa lỗi engine qua đêm)

- Sửa: thư mục dự án có dấu tiếng Việt làm mất ảnh xuất mà không báo; Dwarf 3 dừng khi thiếu ảnh hiệu chuẩn; san nền lật ngược ở ảnh có viền đen.
- Sửa: ảnh bình minh cùng thư mục không còn bị coi là flat; mặt đất không lấy tấm lệch khung; TIF stack màu thật mở lại không bị chỉnh màu hai lần.
- Trời không có sao, hai stack không chồng nhau: chạy tiếp hoặc báo rõ thay vì dừng với lỗi khó hiểu. Chi tiết ở HANDOFF.

## 0.3.1, 2026-12-23 (Claude, sửa lỗi người dùng báo ở 0.3.0)

- Sửa: sao bị khoanh tròn. Tách sao không còn nhầm sao to là thiên hà; làm nét không vẽ quầng lốm đốm quanh sao sáng, không làm rỗng lõi sao cháy.
- Ảnh ra trước khi chỉnh là trung tính. Ảnh mới của Dải Ngân Hà, vệt sao, pano có nền trời xám đều, không còn góc cyan và giữa đỏ. Nền ảnh tinh vân hết ngả lam, độ rực màu mặc định về 1,0 (trước 1,2).
- Sao hết một bên đỏ, một bên cyan do ống kính (Dải Ngân Hà, tinh vân, vệt sao).
- Ghép Dải Ngân Hà căn sao có bù méo ống kính rộng và bỏ qua đèn dưới đất, nên ít tấm bị loại và cạnh ảnh không bị kéo vệt thêm. Vệt do phơi lâu trong từng tấm thì vẫn còn.
- Dải Ngân Hà có thêm bước Khử nhiễu và Làm nét.
- Đèn và sao sáng không còn bị chặn trần; ảnh xem trước sau khi ghép không cắt đen vùng tối, không ám lục.

## 2026-12-22 (Gemini, sửa lỗi ghép pano nhiều ảnh mỗi hướng)

- Sửa lỗi `không thấy bước xoay nào giữa các tấm` khi ghép bộ pano chụp nhiều tấm liên tiếp ở mỗi hướng (pano + stack): `split_sweeps` nay tách lượt theo khoảng nghỉ của các bước xoay thật (>5°), định vị theo tấm bên cạnh ưu tiên khung cùng hướng chụp trước khi nội suy/ngoại suy, và `horizon_frame` có nhánh dự phòng khi cần.
- `scan.is_pano` nay lấy mẫu đều toàn bộ thư mục để tự nhận diện đúng bộ pano nhiều ảnh mỗi hướng.
- Đã kiểm trên bộ thật 72 tấm DNG `unstacked201417x30sx4nef` (72/72 tấm, `Dec -22.0°`, 40 MP) và qua toàn bộ `gate/run_gate.py`.

## 2026-12-22 (Claude, trang giới thiệu)

- Có trang giới thiệu app tại https://studio.skyradar.vn: ảnh mẫu, cách dùng, yêu cầu máy, hỏi đáp. Chưa có nút tải.

## 2026-12-22 (Claude, bỏ Cosmic Clarity và StarNet2)

- Khử nhiễu và làm nét nay do Astro Studio tự làm, không cần AI hay model ngoài: khoảng một phút mỗi bước với ảnh 24 MP. Tinh vân được làm nét sau khi tách sao.
- App không còn dùng Cosmic Clarity và StarNet2. Dự án cũ mở bình thường, kết quả đã có vẫn dùng; bước nào phải chạy lại thì làm bằng cách mới. Trang Chạy
  có nút "Đổi sang cách của Astro Studio".
- Trang Chạy bỏ lựa chọn Đẹp / Nhanh và cảnh báo thời gian, còn hai công tắc Khử nhiễu, Làm nét.
- Sửa: thỉnh thoảng app báo lỗi không đọc được dự án trong lúc đang chạy.

## 2026-12-22 (Claude, xoá dự án)

- Trang Dự án có nút "Xoá dự án…" cho dự án đang mở (cũng ở menu Tệp, và chuột phải trong danh sách Gần đây). App hỏi lại, rồi chuyển vào Thùng rác
  những gì app tạo ra; ảnh gốc và tệp lạ trong thư mục đó ở nguyên chỗ. Mặc định giữ lại ảnh đã xuất. Dự án đang chạy thì không xoá được.

## 2026-12-22 (Claude, thanh bước còn 5, nút sang bước tiếp theo)

- Thanh bước còn Dự án → Nhập ảnh → Chạy → Hoàn thiện → Xuất ảnh. Kiểm tra khung chỉ còn là một bước ở dự án pano, đứng sau Chạy. Ở dự án khác,
  Kiểm tra khung và Màu & nền mở từ menu Xem; có ảnh nghi dính ánh sáng lạ thì trang Chạy báo và có nút mở.
- Dưới bảng bên phải có nút "Tiếp: <tên bước>" (Alt+→). Ở trang Chạy, nút mở khi các bước trước Hoàn thiện đã xong; đang chạy thì khoá và nói lý do.
  Chạy xong hết thì nút này thành nút chính thay "Chạy tất cả".
- Ctrl+Alt+1..5 (pano: 1..6) theo số trên thanh bước. Bảng ở trang Chạy ghi "Stack ảnh máy ảnh" thay cho tên nội bộ.

## 2026-12-22 (Claude, ghép vệt sao)

- Stack → tích "Ghép vệt sao": nhiều ảnh RAW chụp liên tục, máy đứng yên, thành ảnh vệt sao. App tự tách các chuỗi chụp liên tục trong thư mục và chọn
  sẵn chuỗi dài nhất, xoá vệt máy bay và vệ tinh (tắt được), xoá điểm nóng, nối chỗ hở do máy nghỉ giữa hai tấm, tìm đường chân trời, giữ màu thật.
- Trang Hoàn thiện có bảy kiểu vệt (liền mạch, sao chổi, thon hai đầu, sao kéo đuôi, nét đứt, tối giản, xoáy) và thanh riêng cho vệt, bầu trời, mặt đất,
  kể cả "Giữ ánh đèn rọi" cho người hay cảnh chỉ được chiếu sáng trong vài tấm.
- Cân trắng riêng cho trời và đất: trời theo sao, đất theo màu máy ảnh đã ghi, mỗi phần có thanh nhiệt độ màu và lục – hồng. Vệt sao chỉ còn màu của sao
  thật (lam, trắng, vàng, cam), hết vệt lục và hồng.
- Dòng lệnh: `new <dự án> --trails <thư mục hoặc file RAW>`. Dự án cũ không đổi.

## 2026-12-22 (Claude, file setup)

- Có file setup `.exe`: tiếng Việt và tiếng Anh, không cần quyền quản trị, có gỡ cài đặt. Gỡ app thì dự án và danh mục sao vẫn giữ. Chưa ký số.

## 2026-12-22 (Claude, icon app)

- App có icon riêng: vòng vàng và ngôi sao của SkyRadar trên dải Ngân Hà, chủ dự án chọn trong ba hướng. Logo trong app giữ nguyên.
- Bản standalone mở bằng `SkyRadar Astro Studio.exe` thay file `.cmd`: có icon, không nháy cửa sổ đen.

## 2026-12-22 (Claude, giao diện tiếng Anh)

- Menu "Ngôn ngữ / Language": Tiếng Việt hoặc English. App hỏi rồi tự mở lại với ngôn ngữ mới, dự án đang mở vẫn giữ. Đang chạy hay đang tải thì
  chỉ lưu lựa chọn, dùng từ lần mở sau. Mặc định vẫn là tiếng Việt.
- Dịch cả nhật ký, lỗi và tiến trình lúc chạy. Engine và dự án đã lưu không đổi.

## 2026-12-22 (Claude, bản standalone, bước 2)

- Máy chưa có danh mục sao Gaia: app báo ngay ở trang Dự án và cho tải trong app (1,2 GB, một lần). Dừng, mất mạng hay đóng app thì lần sau tải tiếp.
- Ảnh đã chạy lúc chưa có danh mục: tải xong bấm "Định vị lại" ở trang Chạy để cân màu lại. Trước đây app báo nhầm là ảnh ít sao.

## 2026-12-22 (Claude, bản standalone, bước 1)

- Dựng được bản thư mục tự chạy: có sẵn Python, thư viện và Siril, không cần cài gì trước (`setup/build_portable.py`). Chưa có trình cài.
- Bản này chưa có làm nét và khử nhiễu AI (vướng giấy phép): hai bước đó tắt sẵn và trang Chạy ghi rõ. Chạy từ repo không đổi gì.

## 2026-12-22 (Claude, tìm ảnh bị ánh sáng lạ)

- App so nền trời của từng ảnh RAW với các ảnh giống nó nhất chụp gần đó, và nêu tên những ảnh có vạch sáng, vệt đèn hay mảng sáng lạ. Danh sách hiện
  ở trang Nhập ảnh ngay sau khi quét, và ở trang Kiểm tra khung sau khi stack. Bấm vào ảnh để xem chỗ nghi hỏng, tích để bỏ, rồi "Stack lại".
- App chỉ báo, không tự bỏ ảnh nào. Không chạy với ống từ 35 mm trở xuống, pano và ảnh có đất. Dự án cũ không đổi.
- Ghép mosaic: hết vạch dọc và mảng sáng ở chỗ nối các ô.

## 2026-12-22 (Claude, tách sao tự viết, bỏ StarNet2)

- Dự án mới tách sao bằng code của app (`starless.py`), không cần cài StarNet2. Đèn và nhà cửa ở tiền cảnh không bị đụng tới.
- Dự án cũ vẫn dùng StarNet2 nên ảnh không đổi. Trang Chạy có nút "Đổi sang cách của Astro Studio".
- Ảnh lớn mất vài phút (24 MP khoảng 5-6 phút lúc máy bận).

## 2026-12-22 (Claude, xuất ảnh ngay khi ghép xong)

- Stack hoặc pano ghép xong là app ghi ngay vào `output/`: FITS 32-bit, TIF 16-bit (đều chưa kéo sáng) và JPG xem nhanh, rồi mới chạy các bước
  sau. Tên `<dự án>_stack_…` hoặc `<dự án>_pano_…`. Tệp người dùng đã sửa thì giữ nguyên, bản mới thành `_v2`.
- Chọn được loại tệp (FITS 32-bit, TIF 16-bit, JPG nhỏ; bỏ hết là không xuất) và nơi lưu, kể cả khi đang chạy. Dự án mới lấy lựa chọn gần nhất.
- Trang Chạy có mục "Ảnh đã stack" / "Pano đã ghép": tên tệp, nút Mở thư mục, và nút xuất cho dự án cũ. Dòng lệnh: `export-stack <dự án>`.
- Ổ đĩa còn dưới khoảng 3 GB sau khi trừ các tệp này thì app không tự xuất (nhật ký có ghi), vẫn chạy tiếp; nút xuất vẫn dùng được.
- FITS này mở lại trong app thì không bị áp ma trận màu lần hai.

## 2026-12-22 (Claude, tự nhận diện mosaic)

- Trang Stack: quét xong, app so hình sao giữa các ảnh. Thấy nhiều ô trời cạnh nhau thì tự tích "Ghép mosaic" và báo số ô. Khi chạy, app chia
  ảnh theo ô, stack từng ô (chung dark, flat), rồi ghép thành một ảnh. Dither, khác đêm, lật máy qua kinh tuyến không bị tính là mosaic.
- Mở nhiều ảnh đã stack: "Kiểu ghép" có thêm "Tự động", là mặc định. Các ảnh cạnh nhau thì ghép mosaic, cùng vùng trời thì gộp như trước.
- Cách ghép mosaic mới (`mosaic.py`): chỉnh vị trí từng ô theo sao Gaia kể cả méo ống kính, cân nền mọi ô cùng lúc, mỗi lúc chỉ giữ một
  stack trong RAM. Mosaic trên 100 triệu điểm ảnh tự thu nhỏ để các bước sau chạy được.
- Dòng lệnh: `--mosaic` đi với `--camera`; `--frame auto|ref|mosaic` đi với `--stacks --align wcs`. Dự án cũ không đổi.

## 2026-12-22 (Claude, mở file 32-bit integer)

- TIFF và FITS lưu dạng 32-bit integer (DeepSkyStacker) mở đúng độ sáng. Trước đây app chia theo thang 16-bit nên ảnh sáng gấp khoảng
  65 nghìn lần. Dự án đã tạo từ file như vậy: tạo lại hoặc chạy lại từ bước đầu. File 32-bit số thực và 16-bit không đổi.

## 2026-12-22 (Claude, giữ đủ màu máy ảnh ghi được)

- Mọi dự án mới đều áp ma trận màu máy ảnh → sRGB (`colour.py`), cho RAW, FITS, TIFF, Dwarf, Seestar, máy ảnh thiên văn. Nguồn, theo thứ tự:
  file RAW, tên máy (cả hai tra libraw đi kèm Siril), đường cong cảm biến trong dữ liệu SPCC, rồi ma trận trung bình khi không rõ máy.
- TIFF có hồ sơ màu (ICC) thì bỏ qua, vì phần mềm khác đã chuyển màu.
- Pano và Dải Ngân Hà: đường kéo sáng giữ tỉ lệ ba kênh thay vì kéo riêng từng kênh. Đèn cháy vẫn trắng, màu quá đậm nhạt dần đúng sắc.
- Ảnh deep-sky: phần xanh lục vượt quá màu sao bị hạ xuống, nên thiên hà không ngả xanh. Vùng OIII và sao chổi giữ nguyên.
- Viền tím quanh sao sáng và đèn không bị đẩy thành lam gắt: màu lam dừng ở mức của sao nóng nhất.
- Trang Màu & nền có ô "Màu thật của máy ảnh". Dự án cũ giữ ảnh như trước, bật ô này thì mới đổi.
- Phần trăm ước tính của bước tách sao không còn sai sau khi máy ngủ giữa chừng.

## 2026-12-22 (Claude, Surface Blur cho ảnh DSO)

- Lớp Ảnh, nhóm Chi tiết có thêm "Độ mềm chi tiết" (`soft`, mặc định 0) và "Giữ nét mép" (`soft_edge`, mặc định 50). Làm mịn vân lấm tấm
  trên lớp đã tách sao; mép rõ, màu và sao giữ nguyên. Tính bằng guided filter trên từng kênh Lab (`finishing.surface_blur`).
- Đã thử Path Blur vẽ tay rồi bỏ theo ý chủ dự án.
## 2026-12-22 (Claude, Pano: chọn được khung hình và chỉnh theo vùng)

- Ghép pano tách làm hai bước. "Căn các tấm pano" nặng, chạy một lần. "Dựng khung hình" chạy lại được mà không phải căn lại.
- Trang Kiểm tra khung có bốn kiểu chiếu (Trải phẳng, Giữ hình dạng, Mắt cá mềm, Tròn cả bầu trời), hướng nhìn, độ cao tâm ảnh, nghiêng và
  cong chân trời, cắt kín hoặc giữ hết ảnh, cắt bốn cạnh, cỡ ảnh 12 đến 80 MP, san nền trời. Ảnh xem nhanh đổi theo thanh trượt. Để tự chọn: pano thấp
  dùng Trải phẳng, pano nhiều hàng dùng Giữ hình dạng.
- Trang Hoàn thiện của pano mới dùng thanh trượt riêng cho Ngân Hà, Ha, nền trời, sao, mặt đất như ảnh Dải Ngân Hà thường.
- Sửa ảnh bị xoay 90° khi các hàng của pano nhiều hàng cho trục xoay ngược chiều nhau. Đỉnh trời không còn bị cắt ở độ cao 80°.
- Sửa pano chụp máy dựng dọc bị lộn ngược: app dùng hướng cầm máy ghi trong RAW.
- Sửa mặt đất hiện hai lần dưới chân núi, và hố vuông trên đường chân trời ở chỗ có đèn.
- Bước tách sao hiện phần trăm ước tính theo tốc độ của máy. Trước đây bước này đứng im nhiều phút.
- Sửa vạch sáng và mép núi lặp ngay trên sống núi, ở chỗ bầu trời lúc chụp còn khuất sau núi.
- DNG xuất từ Lightroom: đọc được tiêu cự, ISO, giờ chụp (khối này nằm ở cuối tệp).
- Dự án pano cũ giữ nguyên ảnh; nút "Chuyển sang cách mới" căn lại từ RAW và xuất thành bản mới.

## 2026-12-22 (Claude, bỏ chọn Kiểu ảnh cho ảnh DSO)

- Trang Hoàn thiện không còn hàng "Kiểu ảnh". Trang Nhập ảnh không còn chọn nền sáng, thiên hà hay nền tối; "Loại ảnh" chỉ hiện khi phải
  chọn giữa "Tinh vân, thiên hà" và "Dải Ngân Hà có tiền cảnh". Mọi dự án DSO mới dùng kiểu `clean`.
- Dự án cũ lưu với hai kiểu kia giữ nguyên ảnh. Bấm "Về mặc định" thì chuyển sang `clean`, hoàn tác được.
- Dự án thiên hà mới vẫn tách Ha theo màu quanh nó (`ha_local`). Thêm `gate/gui_look.py`.

## 2026-12-22 (Claude, Hoàn thiện ảnh DSO: chọn lớp vẫn thấy cả ảnh)

- Bấm lớp Ha, RGB, Nền, Sao không còn làm mất ảnh tổng quan. Nút "Xem: Cả ảnh | Chỉ lớp này" thay ô tích cũ; mặc định Cả ảnh.
- Thêm `gate/gui_layers.py` kiểm việc này trên bản sao một dự án đã chạy xong.

## 2026-12-22 (Claude, Dải Ngân Hà: sửa lỗi ghép khi ổ đĩa gần đầy)

- Bộ có mặt đất mà phải chia mẻ (ổ ít chỗ trống) không còn hỏng ở bước ghép: đất được che khi canh sao ở mọi mẻ, như khi chạy một mẻ.
  App chạy một mẻ khi còn đủ chỗ. Thiếu ảnh canh được sao thì nhật ký báo, dưới 3 ảnh thì dừng với lời giải thích.
- Chạy tiếp sau khi hỏng không còn lấy nhầm bản ghép của một phần làm bản ghép của cả bộ. Thư mục tạm của lượt hỏng được dọn trước.
- Cột không tìm được đường chân trời lấy theo cột bên cạnh, nên đất ở đó cũng được che khi canh sao.

## 2026-12-22 (Claude, Dải Ngân Hà: thanh màu theo dải, sửa lỗi bộ D600)

- Ngân Hà, Nền trời và Mặt đất có thanh bão hoà theo dải màu, học từ Color Saturation của Siril: chọn tất cả hoặc một trong sáu dải màu.
  Thanh "Bảo vệ nền" chỉ tăng màu ở chỗ sáng hơn nền. Ranh giới dải màu và ngưỡng nền chuyển mềm, không cắt cứng như Siril.
- Ảnh có mặt đất rất tối không còn bị cắt mất phần dưới. Ảnh bị cắt vẫn định vị được theo sao.
- Lều hoặc nhà sáng dưới sống núi được tính là đất. Quầng đèn chân trời không còn bị tính là dải Ngân Hà.
- Vùng Ha nhận đúng tinh vân, bỏ qua mây sáng và ánh sao bị bụi làm đỏ.
- Kéo sáng mặt đất hoặc kéo tối nền trời không còn lộ viền dọc chân trời, kể cả khi đất bị nhoè do giá đỡ bám sao.
- Gate lên 86 mục.

## 2026-12-22 (Claude, Dải Ngân Hà: ảnh gốc trung tính, thanh trượt theo vùng)

- Dự án Dải Ngân Hà mới mở ra ảnh trung tính, giống file Sequator: một đường cong sáng chung cho trời và đất, không tô màu, không khử nhiễu.
- Trang Hoàn thiện chia theo vùng: Ngân Hà, Ha, Nền trời, Sao, Mặt đất, và Cả ảnh. Chọn vùng nào thì chỉ hiện thanh của vùng đó; dấu chấm
  báo vùng đã chỉnh. Có ô làm tối các vùng khác để nhìn rõ vùng đang sửa.
- Dự án cũ giữ nguyên bốn kiểu ảnh và ảnh của chúng.

## 2026-12-22 (Claude, Dải Ngân Hà: chạy được trọn chuỗi, ảnh cuối không còn đen góc)

- Sửa lỗi bước tách trời/đất (`mw_split`) không chạy được với mọi dự án Dải Ngân Hà, do commit cùng ngày.
- Kiểu "Màu thật" trên ảnh đã gỡ tối góc: không gỡ nền lần nữa, nên hết góc đen chết và viền đỏ. Đất đi chung đường cong sáng với
  trời, nên núi xa giữ các lớp và biển mây giữ màu; đèn cháy ra trắng.
- Thanh "Độ sáng bầu trời" có tác dụng thật trên các ảnh đó. Dự án cũ không đổi.
- Gate thêm 9 mục, trong đó có chạy thật bước `mw_split`.

## 2026-12-21 (Claude, Dải Ngân Hà: kiểu "Màu thật", sửa lỗi tạo dự án Stack)

- Sửa lỗi `KeyError: 'file'` khi bấm Tạo dự án ở chế độ Stack với loại Dải Ngân Hà có tiền cảnh. Trang Kiểm tra khung của dự án đó
  không còn lỗi khi chưa chạy.
- Kiểu mới "Màu thật" (`natural`), mặc định cho dự án Dải Ngân Hà mới: giữ màu máy ghi được (máy astro mod hiện tinh vân đỏ hồng),
  gỡ nền đo xa mặt phẳng Ngân Hà nên quầng quanh dải được giữ, kéo sáng mềm từng kênh, nền trời mờ về một màu tím than, tinh vân
  chỉ hồng ở đám sáng hơn xung quanh. Trời được vẽ lại ở cỡ đầy đủ khi xuất nên giữ chi tiết. Ba kiểu cũ giữ nguyên.
- Theo góp ý cùng ngày: kiểu "Màu thật" không nhuộm trời lạnh nữa (khử ám màu lan trên trời, giữ màu dải), không cắt đen
  (vùng tối nhất giữ chút sáng), bớt sao nhỏ đúng ở mọi cỡ ảnh, nền trời mịn hơn. Có thêm tham số tông trời (`skytone`).
- Còn dở: bộ D600 11 ảnh có quầng sáng chân trời mạnh thì kiểu này bị cháy trắng và lộ mép vùng stack; cần tự đo độ sáng theo ảnh.
- Gate thêm 2 mục cho kiểu này; `gate/gui_milkyway.py` tạo thử dự án Stack Dải Ngân Hà.

## 2026-12-21 (Claude, bộ D600 Dải Ngân Hà: cắt khung, ảnh dọc, chế độ Stack)

- Cắt khung: cây hay đất ở mép ảnh không còn bị coi là viền stack mỏng. Bộ D600 trước bị cắt còn 6034x1803, nay giữ nguyên khung.
  Ảnh tinh vân không đổi (bốn stack M31 cho bản đồ độ sâu giống hệt code cũ).
- Ảnh chụp dọc hay chụp ngược (EXIF Orientation 3, 6, 8) được xoay cho đứng đúng như lúc cầm máy: ở stack, ở RAW mở một file và ở
  ảnh xem trước trang Nhập ảnh. Chỉ áp cho dự án mới.
- Chế độ Stack có thêm loại "Dải Ngân Hà có tiền cảnh" (không tích Ghép pano). App tự chọn khi ống kính từ 35 mm trở xuống và không
  có tên đối tượng. Trước đây bộ này đi đường tinh vân nên ra trời nâu đỏ. Dòng lệnh: `new <dir> --camera <thư mục> --preset milkyway`.
- Gate thêm 5 mục: xoay ba hướng, cây ở mép không bị cắt, mẫu dự án.

## 2026-12-20 (Claude, loại ảnh mới: Dải Ngân Hà có tiền cảnh)

- Trang Nhập ảnh, "Mở ảnh", ô Loại ảnh có thêm "Dải Ngân Hà có tiền cảnh" cho một ảnh góc rộng có trời và đất. App tự chọn loại này khi
  file ghi tiêu cự từ 35 mm trở xuống và không có tên đối tượng. Dòng lệnh: `new <dir> --milkyway <file>`.
- Ba kiểu ảnh đổi bằng một nút ở trang Hoàn thiện: Xám đá, Xanh lam, Ấm. Thanh "Độ đậm màu trời" về 0 thì trời xám, không nhuộm.
- Trang Kiểm tra khung vẽ đường chân trời app tìm được. Không định vị được sao thì app tìm dải theo độ sáng và vẫn ra ảnh.
- Cây mọc cao hơn đường chân trời được giữ là đất. Đất quá tối được nâng sáng tới 4 lần; mây và đèn gần như không đổi.
- Gate thêm 6 mục kiểm trên cảnh giả; `gate/gui_milkyway.py` chụp và thử các trang mới.

## 2026-12-20 (Claude, thanh trượt gọn và đúng nghĩa hơn, viết lại câu chữ)

- Trang Hoàn thiện còn 31 thanh (trước 41). Bỏ các thanh trùng việc hoặc là thông số nội bộ: Độ sáng nền trời (trùng Độ tối nền), Khoảng
  điểm đen, Bão hoà vùng đối tượng, Trung hoà màu thiên hà, Khử nhiễu màu trong đối tượng, Làm mịn vùng mờ, Độ mềm và Độ cứng vùng đối
  tượng, Bán kính tương phản cục bộ, Chống quầng. Dự án cũ có chỉnh các giá trị này thì vẫn giữ.
- Một quy ước cho mọi thanh: kéo phải là sáng hơn hoặc nhiều hơn. "Độ tối nền" thành "Độ sáng nền", "Điểm đen" thành "Vùng đen".
- "Tông nền lạnh" thành "Màu nền": trái xanh lạnh, 0 xám trung tính, phải vàng ấm (mới). Trang pano cũng vậy.
- Số hiện từ -100 tới 100 như Lightroom, riêng phơi sáng là EV. Rê chuột thấy thêm tên tiếng Anh. Số lưu trong dự án không đổi.
- Kiểu Thiên hà ẩn "Kéo sáng vùng mờ": kiểu này giữ cố định độ sáng nền nên thanh đó làm thiên hà tối đi.
- Viết lại tên trang, nút và câu giải thích. Gate thêm mục kiểm "kéo phải là sáng hơn".

## 2026-12-20 (Claude, San nền không còn làm sáng góc ảnh)

- San nền: góc trời sáng bị coi là tinh vân, không được tính vào mặt nền, nên trừ xong còn hằn sáng hơn. Nay app thử coi góc đó là
  trời; nếu một mặt nền mềm hơn đi sát được tới mức nhiễu thì dùng mặt đó (bậc 7 thay vì 5). Tinh vân thật ở mép vẫn được chừa ra.
- Ảnh không có lỗi này cho kết quả giống hệt trước, nên không tăng version của bước. Gate thêm 2 mục kiểm trên trời giả.

## 2026-12-20 (Claude, rà soát giao diện: thanh trượt theo lớp)

- Trang Hoàn thiện: chọn lớp (Ảnh / Ha / RGB / Nền / Sao) thì ngay dưới chỉ còn các thanh của lớp đó, ảnh hiện riêng lớp đó.
  Bỏ tích "Chỉ hiện lớp này" để thấy cả ảnh trong lúc kéo. Lớp đã chỉnh có dấu chấm. Nút Hoàn tác, Về mặc định, Render luôn nằm ở đáy.
- Thanh trượt viết lại: bấm đâu tới đó, ảnh đổi theo ngay khi đang kéo, lăn chuột chỉ cuộn trang, thanh hai chiều tô màu từ giữa,
  giá trị đã đổi có màu nhấn, vạch mặc định và nhấp đúp về đúng giá trị của kiểu ảnh (trước đây 13 thanh về số nhỏ nhất).
- Touchpad: vuốt hai ngón sang ngang trên một thanh thì chỉnh thanh đó, vuốt lên xuống thì cuộn trang. Phóng ảnh bằng touchpad không còn
  nhảy quá nhanh.
- Bố cục đứng yên khi kéo: dòng chú thích dưới cùng luôn chừa đủ hai dòng (trước đây đổi 1 và 2 dòng làm cả menu rung).
- Hoàn tác / Làm lại (Ctrl+Z, Ctrl+Y). Rời trang hay xuất ảnh không còn mất chỉnh sửa; Ctrl+R từ trang khác không còn ghi đè kiểu ảnh.
- Lớp Ha và RGB phản hồi khoảng 0,2 giây (trước 2,4). Thanh chậm hiện bản nhanh khi đang kéo, dừng tay thì dựng bản nét.
- Thu nhỏ sao: nay thấy được ở bản xem trước, co theo cỡ ảnh, nên kết quả khác trước nếu đang dùng thanh này. Tương phản âm nhẹ tay
  hơn; màu nằm giữa hai dải màu tinh vân không còn bị bỏ sót; Kéo giãn đối tượng chỉ tới 0,6 (cao hơn làm hỏng hoặc sập bước).
- Mất tệp trung gian: app nói rõ, hiện ảnh đã xuất và khoá thanh trượt, thay vì để kéo mà ảnh không đổi.
- Lỗi lặt vặt trong giao diện không còn làm app tắt ngang: ghi vào Nhật ký rồi chạy tiếp. Đóng app khi đang chạy thì hỏi lại.
- Ảnh ở giá trị mặc định không đổi (M31, Orion lệch 0). Gate thêm 5 mục kiểm thanh trượt.

## 2026-12-20 (Claude, định vị sao chắc hơn; hỏng bước này app vẫn chạy tiếp)

- Không định vị được sao thì dự án không dừng nữa: app cân màu theo chính các sao trong ảnh (`starcolor.py`) rồi chạy tới ảnh
  hoàn thiện. Trang Chạy nhắc bằng ô màu vàng, có chỗ nhập tên đối tượng để định vị lại. SPCC và PCC cùng hỏng cũng đi lối này.
- Siril chịu thua dù app đã biết vị trí: app tự ghi toạ độ đo được. Siril đặt tâm lệch hẳn so với hình sao: bỏ kết quả đó.
- `blindsolve.py` viết lại: nhanh hơn khoảng 10 lần ở khung hẹp; nhận được sao mờ nét, sao kéo vệt, ảnh đã kéo sáng, ảnh lật gương,
  điểm nóng, viền đen; thử khung từ 0,5° tới 50°; dừng hẳn sau khoảng 2,5 phút.
- Một dự án chỉ chạy được ở một nơi tại một lúc (`run.lock`); trước đây hai nơi chạy chung thì ghi đè nhau và báo lỗi giả.
- Thêm `gate/bench_solve.py`: làm hỏng ảnh thật theo nhiều kiểu rồi đếm số lần định vị đúng.

## 2026-12-20 (Claude, định vị sao khi ảnh không ghi tiêu cự)

- TIFF từ DeepSkyStacker không ghi tiêu cự, kích thước pixel hay toạ độ nên bước định vị luôn lỗi, kể cả khi đã nhập tên đối
  tượng. Giờ app tự tìm cả vị trí lẫn tiêu cự theo hình sao: thử lần lượt các cỡ khung 1,25–50°. Có tên đối tượng thì tìm
  quanh đó trước. Tiêu cự nhập sai cũng được cứu.
- TIFF có điểm ảnh hỏng (NaN) làm Siril không thấy sao: app lấp bằng mức sáng xung quanh khi mở ảnh. Dự án đã tạo từ
  trước với ảnh như vậy: chạy lại từ bước đầu.
- Khung rộng trên 12° mà app tự dò: Siril dùng mô hình méo ống kính bậc 2, vì bậc 3 làm lệch 26 px ở khung 39°.

## 2026-12-19 (Claude, tự dò vị trí trên trời)

- Ảnh không ghi toạ độ và không nhập tên đối tượng: app tự dò vị trí theo các sao trong ảnh (`blindsolve.py`, dùng danh mục
  Gaia sẵn có của Siril) rồi để Siril định vị chính xác. Nhập sai tên đối tượng cũng được cứu bằng cách này. Trước đây báo
  "invalid input image".
- Mở ảnh FITS đã stack từ máy ảnh thường (file có ghi ISO): app tự bật **San nền**, trừ khi file ghi đã dùng flat.
- Nếu vẫn không dò ra: ô báo lỗi ở trang Chạy có chỗ nhập tên đối tượng và nút **Định vị lại**.
- Trang bên phải không còn bị cắt mép khi màn hình phóng chữ; báo lỗi Siril gọn hơn; hết dòng "Chạy bị ngắt" sai sau khi một bước lỗi.

## 2026-12-19 (Claude, tên mới và kiểu mặc định)

- App tên là **SkyRadar Astro Studio**, có logo SkyRadar và slogan "Đồng hành cùng nhiếp ảnh gia": màn hình mở đầu, thanh trên,
  biểu tượng cửa sổ, mục Trợ giúp → Giới thiệu. File mở app đổi tên thành `SkyRadar Astro Studio.cmd`.
  Thư mục dự án và nơi lưu thiết lập vẫn tên `AstroStudio`, để dự án và thiết lập cũ còn dùng được.
- Dự án tinh vân mới mặc định kiểu **Nền tối**; thiên hà có trong danh sách nhận diện vẫn dùng kiểu Thiên hà. Dự án đã tạo không đổi.
- Đổi sang kiểu Tinh vân trên dự án có bước San nền: dùng đúng bộ giá trị cho nền đã san (trước đây bị mất).

## 2026-12-19 (Claude, kiểu ảnh "Nền tối")

- Trang Hoàn thiện có thêm kiểu **Nền tối** (CLI `--preset clean`, code `cleanlook.py`): trời tối và mịn, màu đậm, sao lớn
  còn nguyên. Làm theo ảnh chủ dự án tự xử lý, vì kiểu cũ nâng nền sáng nên lộ nhiễu loang và tinh vân bị bợt.
  Kiểu Tinh vân, Thiên hà và các ảnh đã duyệt không đổi. Mặc định của dự án mới vẫn là Tinh vân.
- Gate kiểm thêm kiểu này trên ảnh giả lập.

## 2026-12-19 (Claude, sửa độ bền)

- App chạy Siril bằng tệp cấu hình riêng, tạo mới mỗi lần chạy. Cấu hình Siril của người dùng chỉ được đọc (lấy đường dẫn
  StarNet, GraXpert, danh mục sao), không bị ghi nữa. Đường dẫn đã tìm thấy được nhớ ở `%APPDATA%\AstroStudio\tools_seen.json`.
- Cân màu: vùng trời chưa có dữ liệu phổ sao (SPCC) thì tự chuyển sang màu sao (PCC), không dừng nữa. Nhật ký và trang
  Màu & nền ghi đúng cách đã dùng.
- Menu Kiểm tra công cụ chạy được, kết quả bằng tiếng Việt, có ghi số vùng trời đã có phổ sao.
- Trang Xuất không còn tràn ngang; danh sách tệp hiện tên, đường dẫn đầy đủ ở chú thích khi rê chuột.
- Ảnh xem trước về muộn không còn hiện nhầm sang dự án hay trang khác.

## 2026-12-19 (Claude, gộp tính năng 1 vào main)

- Pano Dải Ngân Hà từ ảnh RAW chụp trên chân máy cố định, xoay máy giữa các khung. Trang Nhập → Stack: app tự nhận bộ
  pano và tích sẵn "Ghép pano Dải Ngân Hà". Không cần GPS, dark, flat hay nhập đối tượng. CLI: `new <thư mục> --pano <RAW>`.
  App định vị sao từng khung, ghép trời theo vị trí sao, ghép đất theo giờ chụp, tự tìm đường chân trời, cân độ sáng
  và tối góc giữa các khung, cân trắng theo sao. Bộ có khung phơi dài riêng cho mặt đất cũng ghép được.
- Trang QC của dự án pano: bảng từng khung, hai thanh Xoay ngang và Cong chân trời, nút Ghép lại.
- Trang Hoàn thiện của dự án pano: thanh riêng cho bầu trời, mặt đất và toàn ảnh; xem được đường chân trời app dùng.
- Gate kiểm thêm pano giả lập (`gate/pano_synthetic.py`): định vị sao, trục xoay, ống kính lệch tâm, màu trời và đất.
  `gate/gui_pano.py` chụp màn hình các trang pano.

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
