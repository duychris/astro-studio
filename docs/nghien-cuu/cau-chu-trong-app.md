# Câu chữ trong app: cũ và mới (2026-12-30)

Bản `feat/nhap-anh-moi`, chưa commit. Số giữ như danh sách trước. Muốn đổi câu nào thì ghi số: `45 sửa: câu mới`, `98 xoá`, `120 trả lại câu cũ`. Dấu … là chỗ app điền số hoặc tên.

## Phần 1. Câu nằm sẵn trên màn hình

### Dự án

| Số | Cũ | Mới |
|---|---|---|
| 1 | Bấm một dự án để chọn. | **bỏ** |
| 2 | Đã chọn …. | Đã chọn … |
| 3 | Đang chạy. Dừng trước rồi mới xoá được. | Đang chạy, xong mới xoá được. |
| 4 | Đang chạy …. Dừng hoặc chờ xong rồi mở dự án khác. | Đang chạy …. Xong mới mở được dự án khác. |
| 5 | Chưa có dự án nào. Kéo ảnh vào cửa sổ để bắt đầu. | Chưa có dự án. Kéo ảnh vào cửa sổ để bắt đầu. |
| 6 | Dự án này chưa có ảnh xem trước. | Chưa có ảnh xem trước. |
| 7 | Đang dùng bản …. Trong lúc tải vẫn làm việc bình thường. *(hộp có bản mới)* | Đang dùng bản …. |
| 8 | Đã tải xong. App sẽ đóng, cài trong một đến hai phút rồi tự mở lại dự án đang làm. *(hộp có bản mới)* | Tải xong. App sẽ đóng, cài 1–2 phút rồi tự mở lại. |
| 9 | App này chạy từ thư mục chép hoặc mã nguồn nên không tự cài được. Tải bộ cài ở trang của app. **/** Tải bản mới ở trang của app rồi chép đè vào thư mục Ứng dụng. **/** Tải tệp mới ở trang của app rồi dùng thay tệp cũ. *(hộp có bản mới)* | Bản này không tự cài được. Tải bộ cài ở trang của app. **/** Tải bản mới ở trang của app rồi chép đè vào thư mục Ứng dụng. **/** Tải tệp mới ở trang của app rồi thay tệp cũ. |
| 10 | App chưa có danh mục sao Gaia. Cần nó để định vị ảnh, cân màu chuẩn theo sao, ghép pano, mosaic và ảnh từ nhiều máy. Chưa tải thì ảnh thường vẫn chạy được, app cân màu theo các sao trong ảnh. *(máy chưa có danh mục sao)* | Chưa có danh mục sao Gaia. Cần nó để ghép pano, mosaic, ảnh nhiều máy và cân màu chuẩn. Ảnh thường vẫn chạy được. |
| 11 | Tải một lần, …, từ zenodo.org (nhóm Siril, dữ liệu Gaia DR4). Ổ đĩa cần trống …. *(máy chưa có danh mục sao)* | Tải một lần … từ zenodo.org (Gaia DR4). Ổ đĩa cần trống …. |
| 12 | Đã tải … / …, phần này được giữ. *(tải dở)* | Đã tải … / …, tải tiếp được. |
| 13 | Trống ngay …. Muốn chỉnh tiếp thì phải chạy lại từ ảnh gốc. *(hộp Xoá dự án)* | Trống ngay …. Muốn chỉnh tiếp phải chạy lại từ ảnh gốc. |
| 14 | Dự án này không còn file tạm. *(hộp Xoá dự án)* | Không còn file tạm. |
| 15 | … vào Thùng rác, kể cả ảnh đã xuất. Dọn Thùng rác thì ổ đĩa mới trống thêm. *(hộp Xoá dự án)* | … vào Thùng rác, kể cả ảnh đã xuất. Dọn Thùng rác thì ổ mới trống thêm. |
| 16 | Dự án khác đang dùng ảnh trong dự án này và có thể không chạy lại được: … *(hộp Xoá dự án)* | Dự án khác đang dùng ảnh trong này, xoá thì có thể không chạy lại được: … |
| 17 | Ảnh gốc không bị đụng tới. *(hộp Xoá dự án)* | Ảnh gốc vẫn giữ. |
| 18 | Không lấy lại được từ Thùng rác. / Giữ nguyên: ảnh gốc, ảnh đã ghép, ảnh đã xuất và mọi tệp cần để kéo thanh trượt rồi xuất ảnh. / Nếu sau này đổi một bước ở giữa (san nền, khử nhiễu, tách sao…), các bước từ sau khi ghép sẽ chạy lại. Không phải ghép lại từ ảnh thô. *(hộp Dọn tệp trung gian)* | Không lấy lại được từ Thùng rác. / Ảnh gốc, ảnh đã ghép và ảnh đã xuất vẫn giữ, vẫn kéo thanh trượt và xuất ảnh được. / Đổi một bước ở giữa (san nền, khử nhiễu, tách sao…) thì phải chạy lại từ sau bước ghép. |

### Nhập ảnh: lúc chưa có ảnh

| Số | Cũ | Mới |
|---|---|---|
| 19 | Một thư mục hay vài tấm đều được. Hoặc | hoặc |
| 20 | Đọc được RAW, FITS, TIF, Dwarf 3 và Seestar. Ảnh gốc không bị sửa. | RAW, FITS, TIF, Dwarf 3, Seestar |
| 21 | Đưa ảnh vào trước. App tự nhận loại ảnh rồi mới hỏi thêm vài ô. | **bỏ** |
| 22 | Kéo ảnh khác vào đây, hoặc | Kéo ảnh khác vào, hoặc |
| 23 | Đang xem ảnh chụp bằng máy nào, mấy lượt, loại gì. | **bỏ** |
| 24 | Đã bỏ lần đọc … trước đó. | Đã bỏ lần đọc …. |

### Nhập ảnh: chọn lượt chụp

| Số | Cũ | Mới |
|---|---|---|
| 25 | App tìm thấy … lượt chụp. Ảnh khác máy, khác đêm không ghép chung được, nên chọn một lượt trước. | Khác máy thì không ghép chung được, chọn một lượt. |
| 26 | App tách theo máy, ống kính, giờ phơi, ISO, giờ chụp và hướng máy. Mỗi lượt nên làm một dự án. Muốn ghép vài lượt thì giữ Ctrl rồi bấm. | Chọn một lượt. Muốn ghép vài lượt thì giữ Ctrl. |
| 27 | Còn … ảnh lẻ và … ảnh đã stack, app bỏ qua. **/** Còn … ảnh lẻ không thuộc các lượt này, app bỏ qua. **/** Còn … ảnh đã stack, app bỏ qua. | Bỏ qua … ảnh lẻ, … ảnh đã stack. **/** Bỏ qua … ảnh lẻ. **/** Bỏ qua … ảnh đã stack. |
| 28 | Có …, xem ở cuối trang | Có …, xem cuối trang |
| 29 | App tự dùng cho lượt cùng máy. Dark app tự nhận thì chỉ dùng khi cùng giờ phơi và ISO. | Dùng cho các lượt cùng máy. Dark app tự nhận thì phải cùng giờ phơi và ISO. |
| 30 | app nhận ra vì ảnh đen | tự nhận vì ảnh đen |
| 31 | Đang chọn … ảnh ……. **/** Đang chọn … lượt, … ảnh …. | *giữ nguyên* |
| 32 | Dùng kèm …. | Kèm …. |
| 33 | Dark trong thư mục khác giờ phơi hoặc ISO nên không dùng cho lượt này. | Dark trong thư mục khác giờ phơi hoặc ISO nên không dùng. |
| 34 | Đổi một nhóm bên dưới về Light để dùng. | Đổi một nhóm bên dưới thành Light. |
| 35 | Khác máy hoặc khác tiêu cự thì không ghép chung được. | Khác máy hoặc khác tiêu cự, không ghép chung được. |

### Nhập ảnh: đã có ảnh, từ trên xuống

| Số | Cũ | Mới |
|---|---|---|
| 36 | App ghép các ảnh này theo vị trí sao. | Ghép theo vị trí sao. |
| 37 | Không thấy CALI_FRAME nên stack không có dark và flat. *(Dwarf 3)* | Không thấy CALI_FRAME, stack sẽ không có dark và flat. |
| 38 | Để riêng … ảnh lẻ chụp lúc khác hoặc khác thông số, mở Chi tiết để lấy lại. | Để riêng … ảnh lẻ, lấy lại ở Chi tiết. |
| 39 | Bỏ qua … ảnh đã stack nằm cùng chỗ. | Bỏ qua … ảnh đã stack. |
| 40 | Chỉ có một khung nên nhiều nhiễu hơn ảnh stack. Không có flat nên tối góc được xử lý ở bước San nền. *(mở một tấm RAW)* | Một tấm nên nhiều nhiễu hơn ảnh stack. |
| 41 | Ảnh 8-bit thường là ảnh đã chỉnh xong: app còn kéo sáng thêm nên dễ cháy. Nên dùng TIFF 16 hoặc 32-bit chưa kéo sáng. *(mở TIFF 8-bit)* | Ảnh 8-bit dễ bị cháy. Nên dùng TIFF 16 hoặc 32-bit chưa kéo sáng. |
| 42 | App coi file TIFF là ảnh tuyến tính (chưa kéo sáng). *(mở TIFF)* | Phải là TIFF chưa kéo sáng. |
| 43 | File còn ở dạng CFA (chưa debayer) nên ảnh sẽ ra đen trắng; nên stack lại từ ảnh thô. *(mở FITS)* | File chưa debayer nên ra ảnh đen trắng. Nên stack lại từ ảnh thô. |
| 44 | File không ghi số khung. Nếu đây chỉ là một khung thì nên chọn thư mục ảnh thô. *(mở FITS)* | File không ghi số khung. Nếu chỉ là một khung thì chọn thư mục ảnh thô. |
| 45 | File không ghi tiêu cự hoặc kích thước pixel: app tự tìm theo hình sao. Biết thì điền ở Chi tiết để bước định vị sao nhanh hơn. *(mở FITS)* | File không ghi tiêu cự hoặc cỡ pixel. Điền ở Chi tiết thì định vị sao nhanh hơn. |
| 46 | Chụp từ … đến …. Kéo thanh để lấy đoạn khác. **/** Tấm … đến tấm …. Kéo thanh để lấy đoạn khác. *(Ghép bao nhiêu tấm)* | Chụp từ … đến … **/** Tấm … đến … |
| 47 | Ghép càng dài trời càng mịn, nhưng trời xoay dần nên chỗ trời giáp đất bị nhoè. *(Ghép bao nhiêu tấm)* | Càng nhiều tấm trời càng mịn, nhưng chỗ trời giáp đất càng nhoè. |
| 48 | Đang soi từng tấm tìm ảnh lỗi: … trên …… | Đang soi từng tấm: … / …… |
| 49 | … trong … tấm sẽ ghép nên xem lại. App không tự bỏ tấm nào. | … trong … tấm nên xem lại, app chưa bỏ tấm nào. |
| 50 | Đã soi từng tấm, chưa thấy tấm nào lỗi trong các tấm sẽ ghép. | Đã soi hết, không thấy tấm lỗi. |
| 51 | Có dark và flat. *(Dark và flat)* | *giữ nguyên* |
| 52 | Có dark. Không có flat, vẫn chạy được: app tự bù tối góc. *(Dark và flat)* | Có dark, không có flat. App tự bù tối góc. |
| 53 | Có flat. Không có dark, vẫn chạy được: app tự xoá điểm nóng. *(Dark và flat)* | Có flat, không có dark. App tự xoá điểm nóng. |
| 54 | Không có dark và flat, vẫn chạy được: app tự xoá điểm nóng và bù tối góc. *(Dark và flat)* | Không có dark, flat. App tự xoá điểm nóng và bù tối góc. |
| 55 | Không có flat: tối góc được xử lý ở bước San nền. *(ảnh TIF)* | Không có flat, tối góc xử lý ở bước San nền. |
| 56 | chụp bằng máy khác (…) *(Dark và flat)* | khác máy (…) |
| 57 | khác giờ phơi hoặc ISO với ảnh chụp *(Dark và flat)* | khác giờ phơi hoặc ISO |
| 58 | Tinh vân, thiên hà, cụm sao *(Làm thành: Deep-sky)* | *giữ nguyên* |
| 59 | Nhiều tấm một hướng, ghép cho sạch nhiễu *(Làm thành: Ngân Hà)* | Ghép nhiều tấm cùng hướng |
| 60 | Nhiều khung khác hướng, ghép thành ảnh rộng *(Làm thành: Pano / Mosaic)* | Ghép nhiều hướng thành ảnh rộng |
| 61 | Nối đường đi của sao thành vệt dài *(Làm thành: Vệt sao)* | Nối đường đi của sao thành vệt |
| 62 | Chuỗi ảnh ghép thành video *(Làm thành: Timelapse)* | Ghép chuỗi ảnh thành video |
| 63 | Bỏ qua bước ghép, vào chỉnh luôn *(Làm thành: Ảnh đã stack)* | Bỏ qua bước ghép, chỉnh luôn |
| 64 | Ảnh này đã stack rồi. … cần các tấm gốc chụp từ máy. *(bấm vào mục không làm được)* | Ảnh này đã stack. … cần các tấm gốc. |
| 65 | Đang chỉ lấy một tấm. … cần cả lượt chụp. *(bấm vào mục không làm được)* | … cần nhiều tấm, đang chỉ có một. |
| 66 | Các tấm này chưa stack. Chọn mục này khi có file FITS hoặc TIF đã ghép. *(bấm vào mục không làm được)* | Ảnh chưa stack. Mục này cần FITS hoặc TIF đã ghép. |
| 67 | Vệt sao cần ảnh RAW, bộ này là TIF. *(bấm vào mục không làm được)* | *giữ nguyên* |
| 68 | … cần ảnh RAW, FITS hoặc TIF. Ảnh JPG chỉ làm được timelapse. *(bấm vào mục không làm được)* | … cần RAW, FITS hoặc TIF. JPG chỉ làm được timelapse. |
| 69 | … cần ảnh RAW của máy ảnh, bộ này chụp bằng …. *(bấm vào mục không làm được)* | … cần RAW của máy ảnh, bộ này chụp bằng …. |
| 70 | Ống góc rộng, xoay máy sau mỗi tấm. Có mặt đất cũng được *(Pano Ngân Hà)* | Ống góc rộng, xoay máy sau mỗi tấm |
| 71 | Ống dài hoặc kính thiên văn, mỗi ô trời chụp nhiều tấm *(Mosaic deep-sky)* | Ống dài, mỗi ô trời chụp nhiều tấm |
| 72 | Tự động: các ảnh chụp những ô trời cạnh nhau thì ghép mosaic, chụp cùng một vùng thì gộp theo ảnh mốc. Ảnh mốc: giữ đúng khung và độ phân giải của ảnh mốc. Mosaic: khung mở rộng để chứa mọi ô. Độ sáng và màu luôn lấy theo ảnh mốc. *(ghép nhiều ảnh đã stack)* | Mosaic mở rộng khung cho đủ mọi ô. Ảnh mốc giữ nguyên khung của ảnh đó. Độ sáng và màu luôn theo ảnh mốc. |
| 73 | … ảnh chưa định vị sao: app tự định vị, vài giây mỗi ảnh *(ghép nhiều ảnh đã stack)* | … ảnh chưa định vị sao, mất vài giây mỗi ảnh |
| 74 | Định vị xong app mới biết các ảnh có phải mosaic không. *(ghép nhiều ảnh đã stack)* | Định vị xong mới biết có phải mosaic không. |
| 75 | Thấy … ô trời cạnh nhau: app sẽ ghép mosaic. *(ghép nhiều ảnh đã stack)* | … ô trời cạnh nhau, sẽ ghép mosaic. |
| 76 | Các ảnh chụp cùng một vùng trời. *(ghép nhiều ảnh đã stack)* | Các ảnh cùng một vùng trời. |
| 77 | … ảnh chụp vùng trời khác, không chạm các ảnh còn lại nên không ghép vào được. *(ghép nhiều ảnh đã stack)* | … ảnh ở vùng trời khác, không ghép vào được. |
| 78 | Các khung này chụp nhiều hướng. Muốn ghép chúng thành một ảnh rộng thì chọn Pano / Mosaic. | Các khung chụp nhiều hướng. Muốn ảnh rộng thì chọn Pano / Mosaic. |
| 79 | Chỉ dùng các nhóm Light. Không cần dark, flat hay toạ độ GPS. *(Pano)* | Chỉ dùng nhóm Light, không cần dark, flat. |
| 80 | Bật khi trong ảnh có cây, núi hay nhà. Không bật thì phần đất hơi nhoè. *(Giữ tiền cảnh)* | Bật khi ảnh có cây, núi, nhà. Tắt thì đất hơi nhoè. |
| 81 | Bật khi trong ảnh có cây, núi hay nhà. Không bật thì cả ảnh được chỉnh như bầu trời. *(Giữ tiền cảnh, ảnh đã stack)* | Bật khi ảnh có cây, núi, nhà. Tắt thì đất chỉnh chung với trời. |
| 82 | Có model AI thì app tô sẵn phần đất. Tải một lần, …. *(Giữ tiền cảnh)* | Model AI tô sẵn phần đất. Tải một lần, …. |
| 83 | Tô kín phần đất cần giữ lên ảnh. Lăn chuột để phóng to, giữ chuột phải để kéo ảnh. Tô xong mới chạy được. *(Giữ tiền cảnh)* | Tô kín phần đất cần giữ. Lăn chuột để phóng, giữ chuột phải để kéo ảnh. |
| 84 | Đã tô gần hết ảnh, không còn trời để ghép. Tẩy bớt phần trời. *(Giữ tiền cảnh)* | Tô gần kín ảnh, không còn trời để ghép. Tẩy bớt. |
| 85 | AI chỉ thấy … % là đất. Ảnh gần như toàn trời, tắt đi cũng được. *(Giữ tiền cảnh)* | AI chỉ thấy … % là đất. Tắt đi cũng được. |
| 86 | Đã tô … % ảnh là đất. *(Giữ tiền cảnh)* | Đã tô … % ảnh. |
| 87 | Đã tô … % ảnh. Phần này ghép riêng cho nét, phần còn lại ghép theo sao. *(Giữ tiền cảnh)* | Đã tô … % ảnh. |
| 88 | Đã tô … % ảnh. Phần này có thanh trượt riêng ở trang Hoàn thiện. *(Giữ tiền cảnh, ảnh đã stack)* | Đã tô … % ảnh. |
| 89 | Không có ảnh xem trước để tô. Tắt đi để chạy. *(Giữ tiền cảnh)* | *giữ nguyên* |
| 90 | AI tô phần không phải trời. Chỗ nào lem thì sửa bằng Cọ hoặc Tẩy. *(Giữ tiền cảnh)* | Chỗ nào lem thì sửa bằng Cọ hoặc Tẩy. |
| 91 | AI không thấy đất trong ảnh này. Có đất thì tô bằng Cọ. *(Giữ tiền cảnh)* | AI không thấy đất. Có đất thì tô bằng Cọ. |
| 92 | AI không tìm ra bầu trời trong ảnh này. Tô đất bằng Cọ. *(Giữ tiền cảnh)* | AI không tìm ra bầu trời. Tô đất bằng Cọ. |
| 93 | Càng nhiều ảnh vệt càng dài. … ảnh thì vệt còn ngắn. *(Vệt sao)* | … ảnh thì vệt còn ngắn. |
| 94 | App nối … ảnh theo giờ chụp. Dark và flat có thì dùng, không bắt buộc. *(Vệt sao)* | Nối … ảnh theo giờ chụp. |
| 95 | … ảnh thành video … giây. *(Timelapse)* | … ảnh, video … giây. |
| 96 | Ngắn quá, chụp thêm thì video mới dài ra. *(Timelapse)* | Hơi ngắn, nên chụp thêm. |
| 97 | App giữ nguyên nền trời như trong file. *(Lúc stack đã dùng flat: bật)* | Nền trời giữ nguyên. |
| 98 | Chưa dùng thì app tự làm phẳng nền trời, hết tối góc. *(Lúc stack đã dùng flat: tắt)* | App tự san nền và bù tối góc. |
| 99 | Để trống cũng được, app tự dò theo các ngôi sao. *(Đang chụp gì?)* | Để trống cũng được. |
| 100 | Không có trong danh mục Messier/NGC/IC. Vẫn chạy được: app tự dò vị trí theo các sao trong ảnh. *(Đang chụp gì?)* | Không có trong danh mục Messier/NGC/IC. Vẫn chạy được. |
| 101 | Đang xem ảnh chụp một hay nhiều ô trời… | Đang tìm các ô trời… |
| 102 | App thấy … ô trời cạnh nhau. Mỗi ô được stack riêng rồi ghép lại. *(Mosaic)* | … ô trời cạnh nhau. Stack từng ô rồi ghép. |
| 103 | App thấy … ô trời cạnh nhau, Deep-sky chỉ giữ một ô. Muốn ghép hết thì chọn Pano / Mosaic. *(Deep-sky)* | … ô trời cạnh nhau, Deep-sky chỉ giữ một ô. Muốn ghép hết thì chọn Pano / Mosaic. |
| 104 | Ảnh chụp … hướng khác nhau. App stack từng hướng rồi ghép những ô định vị được. *(Mosaic)* | Chụp … hướng. Stack từng hướng rồi ghép những ô định vị được. |
| 105 | Ảnh chụp … hướng khác nhau nhưng app chưa định vị được. Nếu là các ô cạnh nhau thì chọn Pano / Mosaic. *(Deep-sky)* | Chụp … hướng, chưa định vị được. Nếu là các ô cạnh nhau thì chọn Pano / Mosaic. |
| 106 | App xem lại từng ảnh lúc stack. Nếu mọi ảnh chụp cùng một ô thì stack như thường. *(Mosaic)* | Nếu mọi ảnh cùng một ô thì stack như thường. |
| 107 | Có … ảnh chụp vùng trời khác hẳn: nên tách ra thư mục riêng. | … ảnh ở vùng trời khác, nên tách ra thư mục riêng. |
| 108 | Có ánh sáng lạ mà các ảnh chụp cạnh nó không có, ví dụ đèn rọi vào ống kính. Bấm vào một ảnh để xem, tích để bỏ khỏi stack. *(Ảnh nghi hỏng)* | Có ánh sáng lạ, ví dụ đèn rọi vào ống kính. Tích tấm muốn bỏ. |
| 109 | Dùng cả khung Dwarf đánh dấu "failed" (app tự loại khung mờ) *(ô tích, Dwarf 3)* | Dùng cả khung Dwarf đánh dấu "failed" |
| 110 | Đã có dự án … nên app thêm số vào sau. *(Tên dự án)* | Đã có …, app thêm số vào sau. |
| 111 | … ảnh light · dữ liệu vào … GB · cần trống tạm ~… GB · ước tính ….… *(Chi tiết)* | … ảnh light · … GB · cần trống ~… GB · chạy ….… |
| 112 | Các phiên khác bộ lọc sẽ được stack riêng rồi ghép. *(Chi tiết, Dwarf 3, nối vào câu trên)* | Phiên khác bộ lọc được stack riêng rồi ghép. |
| 113 | Khoảng … / Cần trống … GB *(cạnh nút Tạo và chạy)* | *giữ nguyên* |
| 114 | Ổ … chỉ còn … GB, cần khoảng … GB. *(cạnh nút Tạo và chạy)* | Ổ … còn … GB, cần khoảng … GB. |
| 115 | Không phải ghép lại từ đầu *(cạnh nút Tạo và chạy)* | Không phải ghép lại |
| 116 | Đang chạy …. Chờ xong hoặc dừng rồi mới chạy tiếp được. *(cạnh nút Tạo và chạy)* | Đang chạy …. Xong mới chạy tiếp được. |
| 117 | Ảnh light đầu tiên: … (dựng từ RAW, chưa xử lý) **/** Ảnh light đầu tiên: … (ảnh xem trước của máy, chưa xử lý) *(dòng dưới ảnh)* | Tấm đầu: … (dựng từ RAW) **/** Tấm đầu: … (ảnh xem trước của máy) |
| 118 | … (kéo sáng tự động, chưa xử lý) **/** … (kéo sáng để xem…) *(dòng dưới ảnh)* | … (tự kéo sáng) **/** … (kéo sáng để xem…) |
| 119 | App đang soi từng tấm… **/** Chưa thấy tấm nào có vấn đề. **/** Chưa chọn tấm nào. **/** Tổng thời gian phơi … *(lưới xem từng tấm)* | App đang soi từng tấm… **/** Không thấy tấm lỗi. **/** Chưa chọn tấm nào. **/** Tổng phơi … |

### Chạy

| Số | Cũ | Mới |
|---|---|---|
| 120 | Bước đã xong được giữ lại. Đổi thiết lập của bước nào thì chỉ chạy lại từ bước đó. | Đổi bước nào chỉ phải chạy lại từ bước đó. |
| 121 | Một tấm ảnh gốc, chưa xử lý: …. Xong mỗi bước, ảnh ở đây sẽ đổi theo. *(dòng dưới ảnh)* | Ảnh gốc: … |
| 122 | Cứ làm việc khác. Xong thì biểu tượng app nháy lên báo. | **bỏ** |
| 123 | Đang chạy, xong thì sang được bước sau. / Chạy xong thì sang được bước sau. | **bỏ** |
| 124 | Sửa nguyên nhân rồi bấm "Chạy tất cả": các bước đã xong được giữ, app chạy tiếp từ bước lỗi. *(khi có bước lỗi)* | Sửa xong bấm "Chạy tất cả", app chạy tiếp từ bước lỗi. |
| 125 | Chưa định vị được sao trong ảnh này. App vẫn chạy tiếp và cân màu theo các sao trong ảnh. Muốn màu chuẩn hơn: nhập tên đối tượng rồi bấm "Định vị lại". | Không định vị được sao nên app cân màu theo sao trong ảnh. Muốn chuẩn hơn thì nhập tên đối tượng rồi bấm "Định vị lại". |
| 126 | Lần chạy trước chưa có danh mục sao nên app cân màu theo các sao trong ảnh. | Lần trước chưa có danh mục sao nên app cân màu theo sao trong ảnh. |
| 127 | Tải danh mục ở dưới rồi định vị lại để có màu chuẩn hơn. **/** Danh mục đã có: bấm "Định vị lại" để có màu chuẩn hơn. | Tải danh mục ở dưới rồi định vị lại. **/** Giờ có rồi, bấm "Định vị lại". |
| 128 | Tệp trung gian của … bước không còn trong thư mục dự án.… Bấm "Chạy tất cả" để tạo lại | Thiếu file tạm của … bước.… Bấm "Chạy tất cả" để tạo lại |
| 129 | Ảnh đã xuất vẫn còn. **/** , lần trước mất khoảng …. *(nối vào câu trên)* | Ảnh đã xuất vẫn còn. **/** , lần trước mất …. |
| 130 | … ảnh có ánh sáng lạ, có thể để lại vạch hay mảng sáng trong ảnh cuối. | … ảnh có ánh sáng lạ, dễ để lại vạch hay mảng sáng. |
| 131 | Ghép xong là app xuất ngay các tệp đã chọn, chưa chỉnh gì, rồi chạy tiếp. *(Ảnh đã stack)* | Ghép xong app tự xuất các tệp này. |
| 132 | Không chọn loại tệp nào: app không xuất ở bước này. | **bỏ** |
| 133 | FITS và TIF chưa kéo sáng nên mở ra nhìn tối. *(Ảnh đã stack)* | FITS và TIF chưa kéo sáng nên nhìn tối. |
| 134 | Đây là bản trước khi đổi thiết lập. *(Ảnh đã stack)* | Tệp có từ trước khi đổi thiết lập. |
| 135 | Mỗi bước mất khoảng một phút với ảnh 24 MP. Tắt bước nào thì app bỏ qua bước đó và chạy lại các bước sau. *(Khử nhiễu và làm nét)* | Mỗi bước khoảng một phút với ảnh 24 MP. |
| 136 | Dự án này khử nhiễu, làm nét hoặc tách sao bằng Cosmic Clarity, StarNet2. App không dùng hai công cụ đó nữa. Kết quả đã có vẫn dùng được; muốn làm lại bằng cách của Astro Studio thì bấm nút dưới, ảnh sẽ khác đi đôi chút. Ảnh đã xuất vẫn giữ. *(Dự án cũ)* | Dự án này dùng Cosmic Clarity, StarNet2, app không còn dùng nữa. Kết quả cũ vẫn giữ. Bấm nút dưới để làm lại bằng cách mới, ảnh sẽ khác đôi chút. |

### Kiểm tra khung

| Số | Cũ | Mới |
|---|---|---|
| 137 | Các stack và trọng số khi ghép. Stack có sao to, mờ (FWHM cao) thì trọng số thấp hơn. | Stack có sao to, mờ (FWHM cao) thì trọng số thấp hơn. |
| 138 | Từng khung của pano: số sao dùng để định vị và sai số. Khung ít sao vẫn ghép được nhờ khung bên cạnh. | Số sao và sai số của từng khung. |
| 139 | Chọn phần đất cần giữ nét khi ghép. *(Ngân Hà)* | Chọn phần đất cần giữ nét. |
| 140 | Thông tin của chuỗi ảnh. Vạch cam là ranh giới trời và đất: vệt sao chỉ nằm phía trên vạch. *(Vệt sao)* | Vạch cam là ranh giới trời và đất, vệt sao chỉ nằm phía trên. |
| 141 | Chọn cách trải pano lên ảnh. Ảnh giữa đổi theo ngay; các tấm không phải căn lại. *(Pano)* | Chọn cách trải pano, ảnh giữa đổi theo ngay. |
| 142 | App chọn theo phần trời đã chụp. *(Kiểu chiếu)* | Chọn theo phần trời đã chụp. |
| 143 | Chân trời thẳng. Hợp với pano rộng và thấp; gần đỉnh trời bị kéo ngang. *(Kiểu chiếu)* | Chân trời thẳng, hợp pano rộng và thấp. Gần đỉnh trời bị kéo ngang. |
| 144 | Chân trời thẳng, chòm sao và Dải Ngân Hà không bị bẹt. Phần trên cao to ra. *(Kiểu chiếu)* | Chân trời thẳng, Dải Ngân Hà không bị bẹt. Phần trên cao to ra. |
| 145 | Chân trời cong, trời cao tự nhiên hơn. Hợp với pano nhiều tầng. *(Kiểu chiếu)* | Chân trời cong, hợp pano nhiều tầng. |
| 146 | Đỉnh trời ở giữa, chân trời chạy vòng quanh. Hợp khi chụp gần kín bầu trời. *(Kiểu chiếu)* | Đỉnh trời ở giữa, chân trời vòng quanh. Hợp khi chụp gần kín trời. |
| 147 | Kéo ngay trên ảnh để xoay. Giữ Shift hoặc nút phải để nghiêng. Lăn chuột để phóng. Bấm một chỗ để biết nó thuộc tấm nào. *(Góc nhìn)* | Kéo ảnh để xoay, giữ Shift để nghiêng, lăn chuột để phóng. Bấm một chỗ để biết là tấm nào. |
| 148 | Ảnh xuất …×…, … MP. *(Pano, dưới cùng)* | *giữ nguyên* |
| 149 | Khung này chưa được dựng. **/** Đây là khung đang dùng. *(nối vào câu trên)* | Chưa dựng khung này. **/** Đang dùng khung này. |
| 150 | Không còn phần ảnh nào trong khung này. Giảm bớt mức nghiêng hoặc mức cắt. *(Pano, dưới cùng)* | Khung này không còn ảnh. Giảm nghiêng hoặc giảm cắt. |
| 151 | Các điểm bấm trên chân trời lệch nhau …°. *(Pano, dưới cùng)* | Các điểm trên chân trời lệch nhau …°. |
| 152 | Sai số tính bằng phút cung, càng nhỏ càng khớp. Cỡ sao tính bằng điểm ảnh của ảnh gốc, càng nhỏ càng nét. *(Pano, dưới bảng)* | Sai số tính bằng phút cung, cỡ sao tính bằng điểm ảnh. Càng nhỏ càng tốt. |
| 153 | Không định vị được nên bỏ: …. *(Pano, dưới bảng)* | Bỏ vì không định vị được: …. |
| 154 | Tấm bị mềm hoặc rung, sao to hơn hẳn: …. Bấm vào dòng đó để mở xem hoặc bỏ. *(Pano, dưới bảng)* | Sao to hơn hẳn, có thể mềm hoặc rung: …. Bấm vào dòng đó để xem. |
| 155 | Sai số tính bằng phút cung, càng nhỏ càng khớp. Vạch cam trên ảnh giữa là ranh giới app dùng để tách trời và đất. *(Pano cũ)* | Sai số tính bằng phút cung, càng nhỏ càng khớp. Vạch cam là ranh giới trời và đất. |
| 156 | Bấm vài điểm dọc chân trời, càng cách xa nhau càng chuẩn. Bấm lại điểm cũ để bỏ. *(Pano, cân chân trời)* | Bấm vài điểm dọc chân trời, càng xa nhau càng chuẩn. Bấm lại để bỏ. |
| 157 | Đã có … điểm. Bấm Áp dụng để cân. **/** Đã có … điểm. Cần ít nhất 2. *(Pano, cân chân trời)* | … điểm. Bấm Áp dụng để cân. **/** … điểm, cần ít nhất 2. |
| 158 | Các điểm này không nằm trên một chân trời. Chưa đổi gì. *(Pano, cân chân trời)* | Các điểm không cùng một chân trời, chưa cân được. |
| 159 | …: màu máy chụp, chưa chỉnh. Giữ chuột phải để kéo ảnh. *(dòng dưới ảnh)* | …, chưa chỉnh. Giữ chuột phải để kéo ảnh. |
| 160 | tấm … trong … tấm ở chỗ này **/** sao to gấp … lần tấm khác *(Pano, bấm vào một chỗ trên ảnh)* | tấm … / … ở đây **/** sao to gấp … lần tấm khác |
| 161 | Chỉ cần chỉnh khi chân trời bị nghiêng hoặc uốn cong. Ghép lại chạy từ đầu bước Ghép pano. *(Pano cũ)* | Chỉ cần khi chân trời nghiêng hoặc cong. Đổi xong phải ghép lại pano. |
| 162 | Dự án này ghép bằng cách cũ, chỉ có một kiểu trải ảnh. Cách mới cho chọn kiểu chiếu, khung hình, cỡ ảnh và chỉnh riêng từng vùng. App căn lại từ ảnh RAW; ảnh đã xuất vẫn giữ. *(Pano cũ)* | Dự án này ghép kiểu cũ. Ghép lại từ RAW thì chọn được kiểu chiếu, khung hình, cỡ ảnh và chỉnh từng vùng. Ảnh đã xuất vẫn giữ. |
| 163 | Có ánh sáng lạ mà các ảnh chụp cạnh nó không có, nên có thể để lại vạch hay mảng sáng trong ảnh cuối. Bấm vào một ảnh để xem, tích để bỏ. Stack lại chạy từ đầu. *(Ảnh nghi hỏng)* | Có ánh sáng lạ, dễ để lại vạch hay mảng sáng. Tích tấm muốn bỏ. Stack lại chạy từ đầu. |
| 164 | Dự án này làm theo cách cũ: app tự đoán vùng đất, tự cân màu và kéo sáng. Bấm nút dưới để ghép lại theo cách mới: chỉ giữ vùng bạn tô, độ sáng đúng như máy chụp. *(Ngân Hà cũ)* | Dự án này làm kiểu cũ, app tự đoán vùng đất và tự chỉnh màu. Bấm nút dưới để ghép lại, chỉ giữ vùng đã tô. |
| 165 | App đã định vị được sao nên biết Dải Ngân Hà nằm ở đâu. *(Ngân Hà)* | Đã tìm được Dải Ngân Hà theo sao. |
| 166 | App không định vị được sao nên tìm Dải Ngân Hà theo độ sáng. Ảnh vẫn chỉnh được bình thường. *(Ngân Hà)* | Không định vị được sao, Dải Ngân Hà tìm theo độ sáng. Vẫn chỉnh được. |
| 167 | … ảnh trong … phút: vệt dài khoảng …°. *(Vệt sao)* | … ảnh trong … phút, vệt dài khoảng …°. |
| 168 | Máy nghỉ khoảng … giây giữa hai ảnh. *(Vệt sao)* | Nghỉ khoảng … giây giữa hai ảnh. |
| 169 | Nghỉ lâu như vậy vệt có thể bị đứt: lần sau tắt khử nhiễu phơi sáng lâu trong máy. *(Vệt sao)* | Nghỉ lâu nên vệt dễ đứt. Lần sau tắt khử nhiễu phơi sáng lâu trong máy. |
| 170 | Có … chỗ máy ngừng chụp lâu hơn, vệt hở ở đó. *(Vệt sao)* | Vệt hở … chỗ do máy ngừng chụp. |
| 171 | Đã xoá … vệt vệ tinh, máy bay. *(Vệt sao)* | *giữ nguyên* |
| 172 | Dự án này mở từ một ảnh đã stack sẵn nên không có stack nào để kiểm tra. Ảnh giữa là ảnh đã mở. | Mở từ ảnh đã stack nên không có stack để kiểm tra. |
| 173 | Ghép theo toạ độ sao (plate solve): sau khi khớp, sao của các stack lệch nhau … px (trung vị). Trọng số tính theo nhiễu và độ nét đo bằng giây cung, nên so được giữa các máy. Ảnh giữa: độ phủ sau khi ghép. | Ghép theo toạ độ sao, lệch … px (trung vị). Ảnh giữa là độ phủ. |
| 174 | Mosaic … ô, giữ … % vùng trời đã chụp sau khi cắt viền trống. Sao của các ô lệch nhau nhiều nhất … px. Ảnh giữa: độ phủ sau khi ghép. | Mosaic … ô, giữ … % vùng trời đã chụp. Sao lệch nhiều nhất … px. Ảnh giữa là độ phủ. |
| 175 | … stack không ghép vào được, xem lý do ở nhật ký trang Chạy. | … stack không ghép được, lý do ở nhật ký trang Chạy. |
| 176 | Ảnh giữa: độ phủ sau khi ghép (càng sáng càng nhiều khung chồng lên). Viền được cắt ở vùng phủ dưới 45%. | Ảnh giữa là độ phủ, càng sáng càng nhiều khung. Viền phủ dưới 45% bị cắt. |
| 177 | Pano đã ghép, chưa chỉnh màu **/** Vệt sao đã ghép, chưa chỉnh màu **/** Ảnh đã mở, chưa chỉnh màu **/** Ảnh đã mở (kéo sáng tự động, chưa xử lý) **/** Ảnh đã ghép, chưa chỉnh gì **/** Ảnh chưa chỉnh (kéo sáng tự động) *(dòng dưới ảnh)* | Pano đã ghép, chưa chỉnh **/** Vệt sao đã ghép, chưa chỉnh **/** Ảnh đã mở, chưa chỉnh **/** Ảnh đã mở (tự kéo sáng) **/** Ảnh đã ghép, chưa chỉnh **/** Ảnh chưa chỉnh (tự kéo sáng) |
| 178 | … · hướng …° · nghiêng …° · cong …° · góc nhìn …° × …° *(dòng dưới ảnh, pano)* | *giữ nguyên* |
| 179 | Chưa ghép pano. Bấm "Chạy tất cả" trước. **/** Chưa ghép vệt sao. Bấm "Chạy tất cả" trước. **/** Chưa tách trời và đất. Bấm "Chạy tất cả" trước. **/** Chưa có stack nào. Bấm "Chạy tất cả" để stack trước. | Chưa ghép pano. Bấm "Chạy tất cả". **/** Chưa ghép vệt sao. Bấm "Chạy tất cả". **/** Chưa tách trời và đất. Bấm "Chạy tất cả". **/** Chưa có stack. Bấm "Chạy tất cả". |

### Màu & nền

| Số | Cũ | Mới |
|---|---|---|
| 180 | Ảnh giữa là phần nền sáng (ô nhiễm ánh sáng, gradient) đã được gỡ. Nếu thấy hình tinh vân hay thiên hà trong đó thì là đã gỡ quá tay: tăng độ mượt, giảm bậc hoặc đổi cách gỡ. | Ảnh giữa là phần nền đã gỡ. Nếu thấy hình tinh vân hay thiên hà trong đó thì đã gỡ quá tay, nên tăng độ mượt hoặc giảm bậc. |
| 181 | Chỉ gỡ độ dốc của nền trời và độ tối góc của ống kính, đo sau khi đã tách sao. Bụi mờ và tinh vân rộng được giữ lại. Nền loang phức tạp thì dùng cách khác. *(Giữ bụi)* | Chỉ gỡ dốc sáng và tối góc, giữ bụi mờ và tinh vân rộng. Nền loang phức tạp thì dùng cách khác. |
| 182 | Một mặt phẳng hoặc đa thức bậc thấp: an toàn khi vật thể phủ gần kín khung, nhưng không gỡ được tối góc hay nền cong. *(Đa thức)* | An toàn khi vật phủ gần kín khung, nhưng không gỡ được tối góc hay nền cong. |
| 183 | Tự tìm vùng tinh vân, thiên hà rồi gỡ ánh sáng đô thị và tối góc quanh nó, kể cả nền cong. Chạy vài giây, không cần công cụ ngoài. Tinh vân phủ gần kín khung: tăng độ mượt. *(Tự động)* | Chừa tinh vân, thiên hà ra rồi gỡ ánh đèn và tối góc. Tinh vân phủ gần kín khung thì tăng độ mượt. |
| 184 | Khử tối góc còn sót. Nên tắt nếu tinh vân phủ gần kín khung, vì phần mờ có thể bị trừ theo. *(San nền)* | Khử tối góc còn sót. Nên tắt khi tinh vân phủ gần kín khung. |
| 185 | Tắt nếu ảnh đã được phần mềm khác chuyển màu. Bật cho dự án cũ sẽ đổi màu ảnh; các ảnh đã xuất vẫn giữ. *(Màu thật của máy ảnh)* | Tắt nếu phần mềm khác đã chuyển màu ảnh. Bật cho dự án cũ thì màu ảnh sẽ đổi. |
| 186 | Màu giữ đúng như máy chụp hoặc như file gốc. Muốn đổi màu thì chỉnh ở trang Hoàn thiện. *(dòng dưới ảnh)* | Màu giữ như ảnh gốc, chỉnh ở Hoàn thiện. |
| 187 | Ảnh này đã cân màu theo sao lúc tách trời và đất; màu chỉnh ở trang Hoàn thiện. *(dòng dưới ảnh, dự án cũ)* | Đã cân màu lúc tách trời và đất, chỉnh tiếp ở Hoàn thiện. |
| 188 | Dự án vệt sao đã cân màu theo sao lúc ghép; màu chỉnh ở trang Hoàn thiện. *(dòng dưới ảnh, dự án cũ)* | Đã cân màu lúc ghép, chỉnh tiếp ở Hoàn thiện. |
| 189 | Dự án pano cân màu theo sao lúc ghép; quầng sáng chỉnh ở trang Hoàn thiện. *(dòng dưới ảnh, dự án cũ)* | Đã cân màu lúc ghép, chỉnh tiếp ở Hoàn thiện. |
| 190 | Phần nền đã gỡ: màu càng vàng là nền càng sáng (đã phóng đại) *(dòng dưới ảnh)* | Phần nền đã gỡ, phóng đại lên. Càng vàng là nền càng sáng |

### Hoàn thiện

| Số | Cũ | Mới |
|---|---|---|
| 191 | Đây là bản xem trước thu nhỏ. Bấm "Lưu và xuất" để làm trên ảnh gốc. *(trên nút Lưu và xuất)* | Đây là bản thu nhỏ. Bấm "Lưu và xuất" để làm trên ảnh gốc. |
| 192 | App đang chạy. Chờ xong mới xuất được. *(trên nút Lưu và xuất)* | Đang chạy, xong mới xuất được. |
| 193 | App đang chạy các bước trước. Xong là chỉnh được. | Đang chạy các bước trước, xong là chỉnh được. |
| 194 | Chưa có ảnh để chỉnh. Bấm "Chạy tất cả" trước. | Chưa có ảnh. Bấm "Chạy tất cả". |
| 195 | Ánh sáng đỏ của khí hydro trong tinh vân. *(lớp Ha)* | Ánh đỏ của khí hydro trong tinh vân. |
| 196 | Phần còn lại của đối tượng: bụi, tinh vân phản xạ, thân thiên hà. *(lớp RGB)* | Bụi, tinh vân phản xạ, thân thiên hà. |
| 197 | Chỉ chỉnh nền trời. *(lớp Nền)* | **bỏ** |
| 198 | Đối tượng được làm tối bớt để dễ nhìn nền. *(lớp Nền)* | Vật được làm tối cho dễ nhìn nền. |
| 199 | Chỉ chỉnh các ngôi sao. *(lớp Sao)* | **bỏ** |
| 200 | Chỉnh riêng từng tinh vân, thiên hà. Phần còn lại của ảnh giữ nguyên. *(lớp Vật)* | Chỉnh riêng từng tinh vân, thiên hà. |
| 201 | Đang chọn: Đỏ. Khí hydro (Ha) *(màu từng dải)* | *giữ nguyên* |
| 202 | Khí oxy (OIII), tinh vân hành tinh *(màu từng dải)* | *giữ nguyên* |
| 203 | Thường là nhiễu màu, nên giảm *(màu từng dải)* | *giữ nguyên* |
| 204 | Tinh vân phản xạ, nhánh xoắn *(màu từng dải)* | *giữ nguyên* |
| 205 | Bấm để thêm điểm, kéo để chỉnh, nhấp đúp để bỏ *(Đường cong)* | *giữ nguyên* |
| 206 | Bấm vào chỗ đáng ra phải xám hoặc trắng. Esc để thôi. *(chấm điểm cân màu)* | Bấm chỗ đáng ra màu xám hoặc trắng. Esc để thôi. |
| 207 | Đã cân theo điểm vừa chấm. Ctrl+Z để trở lại. *(chấm điểm cân màu)* | Đã cân. Ctrl+Z để trở lại. |
| 208 | Chỗ này quá tối, không có màu để cân. Chọn chỗ sáng hơn. *(chấm điểm cân màu)* | Chỗ này tối quá, chọn chỗ sáng hơn. |
| 209 | Chỗ này ám màu quá mạnh, hai thanh đã kéo hết mức. Thử chấm chỗ khác. *(chấm điểm cân màu)* | Chỗ này ám màu mạnh quá, chọn chỗ khác. |
| 210 | Tự động: …. Ctrl+Z để trở lại. *(nút Tự động)* | *giữ nguyên* |
| 211 | …: đã vừa, không cần chỉnh thêm. *(nút Tự động)* | …: đã vừa. |
| 212 | Bạn vừa kéo thanh trong lúc app đo. Bấm Tự động lần nữa. *(nút Tự động)* | Có thanh vừa bị kéo trong lúc đo. Bấm Tự động lần nữa. |
| 213 | Bấm lên vết bụi để xoá · lăn chuột để đổi cỡ **/** … vết bụi · bấm lại vòng để bỏ *(Xoá bụi)* | Bấm vết bụi để xoá · lăn chuột để đổi cỡ **/** … vết bụi · bấm lại để bỏ |
| 214 | Phần tô màu là đất. Cọ: thêm đất · Tẩy: trả lại cho trời · Giữ chuột phải để dời ảnh *(Sửa vùng đất)* | Phần tô màu là đất · Cọ thêm, Tẩy bớt · Giữ chuột phải để dời ảnh |
| 215 | Vùng đất đang theo chỗ bạn đã tô. *(Sửa vùng đất)* | Đang theo vùng đất đã tô tay. |
| 216 | Tô lên vật muốn chỉnh riêng · Giữ chuột phải để dời ảnh *(lớp Vật)* | *giữ nguyên* |
| 217 | Vòng tròn theo cỡ của … trong danh mục. Sửa bằng Cọ, Tẩy cho sát vật. *(lớp Vật)* | Khoanh theo cỡ … trong danh mục. Sửa bằng Cọ, Tẩy. |
| 218 | Bấm lên vật cần khoanh. Kéo để dời ảnh. *(AI khoanh vật)* | *giữ nguyên* |
| 219 | Chưa đúng cỡ thì bấm Nhỏ hơn hoặc Lớn hơn. Chỗ lem thì sửa bằng Cọ, Tẩy. **/** Chỗ nào lem thì sửa bằng Cọ, Tẩy. *(AI khoanh vật)* | Chưa đúng cỡ thì bấm Nhỏ hơn, Lớn hơn. Lem thì sửa bằng Cọ, Tẩy. **/** Lem thì sửa bằng Cọ, Tẩy. |
| 220 | AI không khoanh được vật ở đây. Tô bằng Cọ. *(AI khoanh vật)* | AI không khoanh được. Tô bằng Cọ. |
| 221 | Ảnh có quá ít trời trống nên không gỡ nền được. *(Ngân Hà: Gỡ nền)* | Ít trời trống quá, không gỡ nền được. |
| 222 | Ảnh này hầu như không có Ha. Máy ảnh chưa độ thường không ghi được. *(Ngân Hà: Ha)* | Ảnh gần như không có Ha. Máy chưa độ thường không ghi được. |
| 223 | Màu máy ghi được, kéo sáng mềm: lõi kem, bụi nâu, tinh vân đỏ hồng nếu máy đã độ (astro mod). *(Ngân Hà cũ: kiểu Màu thật)* | Màu máy ghi được, kéo sáng mềm. |
| 224 | Trời tối xám xanh, dải màu kem, đất tối. *(Ngân Hà cũ: kiểu Xám đá)* | *giữ nguyên* |
| 225 | Trời xanh sáng, dải hồng tím, đất xám. *(Ngân Hà cũ: kiểu Xanh lam)* | *giữ nguyên* |
| 226 | Đỉnh trời tối, chân trời ngả vàng và cam hồng, đất nâu. *(Ngân Hà cũ: kiểu Ấm)* | Đỉnh trời tối, chân trời vàng cam, đất nâu. |
| 227 | Màu trời là màu của kiểu ảnh, không phải màu máy ghi được. *(Ngân Hà cũ, nối vào ba câu trên)* | Màu trời là của kiểu ảnh, không phải màu máy ghi. |
| 228 | Vệt sáng đều từ đầu tới cuối. *(Vệt sao: Liền mạch)* | Sáng đều từ đầu tới cuối. |
| 229 | Đuôi mờ, sáng dần về phía cuối vệt. *(Vệt sao: Sao chổi)* | Mờ ở đầu, sáng dần về cuối vệt. |
| 230 | Sáng ở giữa, tan dần ở hai đầu. *(Vệt sao: Thon hai đầu)* | Sáng ở giữa, tan dần hai đầu. |
| 231 | Ngôi sao rõ ở cuối, kéo theo một vệt dịu. *(Vệt sao: Sao kéo đuôi)* | Sao rõ ở cuối, kéo theo vệt dịu. |
| 232 | Mỗi vệt là một chuỗi nét ngắn. *(Vệt sao: Nét đứt)* | Vệt là chuỗi nét ngắn. |
| 233 | Chỉ giữ vệt của các sao sáng. *(Vệt sao: Tối giản)* | Chỉ giữ vệt của sao sáng. |
| 234 | Các thanh Vệt sao đang ở mức riêng của bạn. *(Vệt sao: Tự chỉnh)* | Các thanh đang ở mức riêng. |
| 235 | Mỗi khung giữ nguyên sao thành điểm tròn, trôi mượt theo thời gian. *(Timelapse thường)* | Sao là điểm tròn, trôi theo thời gian. |
| 236 | Các ngôi sao vẽ thành vệt dài dần từ khung đầu tới khung cuối. Mặt đất giữ nguyên. *(Timelapse: Vệt sao mọc dần)* | Vệt sao dài dần từ đầu tới cuối video. |
| 237 | Mỗi ngôi sao kéo theo một vệt ngắn mờ dần phía sau. Mặt đất giữ nguyên. *(Timelapse: Đuôi sao chổi)* | Mỗi sao kéo một đuôi ngắn mờ dần. |
| 238 | Chưa bám được: …. *(Timelapse: Bám lõi Ngân Hà)* | *giữ nguyên* |
| 239 | Phát hiện bộ ảnh có thay đổi phơi sáng / ISO (Holy Grail). Kéo "Khử bước nhảy sáng" để cân mượt. *(Timelapse: Nhấp nháy)* | Phơi sáng hoặc ISO đổi giữa chừng (Holy Grail). Kéo "Khử bước nhảy sáng" để cân. |
| 240 | Có … khung bị sương trùm kín: …. **/** Đã bỏ … khung: …. **/** Bộ ảnh này không có khung nào bị sương trùm kín. *(Timelapse: Bỏ khung sương trùm)* | … khung bị sương trùm kín: …. **/** Đã bỏ … khung: …. **/** Không có khung nào bị sương trùm. |
| 241 | Đã bỏ tay … khung: …. *(Timelapse: bỏ khung bằng tay)* | *giữ nguyên* |
| 242 | Đã sửa … khung bị đèn rọi. **/** Bộ ảnh này không có khung nào bị đèn rọi vào cảnh. *(Timelapse: Bỏ đèn rọi vào cảnh)* | Đã sửa … khung bị đèn rọi. **/** Không có khung nào bị đèn rọi. |
| 243 | Chưa chỉnh riêng được: …. *(Timelapse: Ngân Hà)* | *giữ nguyên* |

### Xuất ảnh

| Số | Cũ | Mới |
|---|---|---|
| 244 | TIF 16-bit để chỉnh tiếp (Photoshop, Lightroom), JPG để chia sẻ. | TIF 16-bit để chỉnh tiếp, JPG để chia sẻ. |
| 245 | Xuất video MP4 (H.264) sẵn sàng chia sẻ, có thể giữ thêm chuỗi ảnh đã chỉnh. *(Timelapse)* | Xuất video MP4, có thể kèm chuỗi ảnh đã chỉnh. |
| 246 | Chưa ghi được tên vật thể: app chưa định vị được ảnh này trên bầu trời. *(Ghi lên ảnh JPG)* | Chưa ghi được tên vật thể vì ảnh chưa định vị được. |
| 247 | Các lớp giữ màu máy chụp, chưa có chỉnh sửa ở trang Hoàn thiện. *(Lớp cho Photoshop)* | Các lớp chưa có chỉnh sửa ở Hoàn thiện. |
| 248 | Mỗi đêm là một dự án timelapse đã chạy xong bước Hoàn thiện, giữ màu đã chỉnh ở dự án đó. Chuyển động và khung hình lấy theo dự án này. *(Nối nhiều đêm)* | Nối thêm dự án timelapse đã chạy xong. Màu theo từng đêm, chuyển động và khung hình theo dự án này. |
| 249 | Chưa tìm thấy FFmpeg trên máy: cần cài FFmpeg để xuất file MP4. *(Timelapse)* | Cần cài FFmpeg để xuất MP4. |
| 250 | Ước tính: khoảng … (… tệp) **/** …×… · … khung · khoảng … giây · ước tính … | Khoảng … (… tệp) **/** …×… · … khung · … giây · khoảng … |
| 251 | Ước tính dung lượng sẽ hiện sau khi hoàn thiện ảnh. **/** Ước tính dung lượng sẽ hiện sau khi chuẩn bị timelapse. | Hoàn thiện xong mới tính được dung lượng. **/** Chuẩn bị timelapse xong mới tính được dung lượng. |
| 252 | Chọn ít nhất một định dạng để xuất. | Chọn ít nhất một định dạng. |
| 253 | Xem thử ảnh xuất, bản thu nhỏ **/** Ảnh đầy đủ …×… (…) **/** , chưa có các chỉnh sửa mới *(dòng dưới ảnh)* | Xem thử, bản thu nhỏ **/** Ảnh đầy đủ …×… (…) **/** , chưa có chỉnh sửa mới |

### Hộp Model AI

| Số | Cũ | Mới |
|---|---|---|
| 254 | Model chạy ngay trên máy bạn, ảnh không gửi đi đâu. Không tải thì app vẫn đủ dùng. | Chạy ngay trên máy, ảnh không gửi đi đâu. Không tải vẫn dùng app được. |
| 255 | Tô sẵn vùng đất khi bạn tích "Giữ tiền cảnh": nó tìm bầu trời, phần còn lại là đất. Bạn sửa lại bằng Cọ hoặc Tẩy. Cây trơ cành thì nó lấy cả tán, gồm cả trời giữa các cành. Nút "Khoanh cả vật": bấm một cái là nó tô cả cây, cái lều hay tinh vân. Timelapse và vệt sao cũng nhờ nó tìm mép đất. | Tìm vùng đất cho "Giữ tiền cảnh", timelapse và vệt sao. Nút "Khoanh cả vật" tô cả cây, lều hay tinh vân bằng một lần bấm. Cây trơ cành thì lấy cả trời giữa các cành. |
| 256 | Không dùng được cho ảnh bán hay chụp thuê. | *giữ nguyên* |
| 257 | Của …, giấy phép …. … | *giữ nguyên* |
| 258 | Đã có trên máy, dùng được ngay. | Đã có trên máy. |

### Ủng hộ tác giả

| Số | Cũ | Mới |
|---|---|---|
| 259 | Mời tác giả ly cà phê? | *giữ nguyên* |
| 260 | Astro Studio miễn phí và mở mã nguồn. Nếu app giúp bạn có thêm một tấm ảnh ưng ý, một ly cà phê sẽ giúp tác giả tỉnh táo làm tiếp vào những đêm mây mù. | Astro Studio miễn phí và mở mã nguồn. |
| 261 | Quét bằng app ngân hàng, số tiền tuỳ bạn. | Quét bằng app ngân hàng, số tiền tuỳ ý. |
| 262 | Bao nhiêu cũng quý. Không ủng hộ cũng không sao, app vẫn đủ mọi tính năng. | Không ủng hộ vẫn dùng đủ mọi tính năng. |

### Giới thiệu

| Số | Cũ | Mới |
|---|---|---|
| 263 | Từ bản 0.3.9 app tự làm mọi bước, từ file RAW tới ảnh cuối, không gọi phần mềm xử lý ảnh nào khác. | Từ bản 0.3.9 app tự làm hết, từ RAW tới ảnh cuối. |
| 264 | Đo sao trong từng tấm, căn có bù méo ống kính, bỏ vệt máy bay, vệ tinh và số đo lạc. Tấm nào nét, ít nhiễu thì được tính nhiều hơn. *(Ghép ảnh)* | Căn sao có bù méo ống kính, bỏ vệt máy bay, vệ tinh. Tấm nét được tính nhiều hơn. |
| 265 | Trừ dark, chia flat, vá điểm nóng, tính màu cho lưới Bayer và Fuji X-Trans. *(Dark, flat và giải màu)* | Trừ dark, chia flat, vá điểm nóng, giải màu Bayer và X-Trans. |
| 266 | Nhận ra vùng trời từ hình sao dù ảnh không ghi toạ độ, đo độ méo ống kính, rồi cân màu theo sao Gaia. *(Định vị và cân màu)* | Tìm toạ độ theo hình sao, cân màu theo sao Gaia. |
| 267 | Tính từ chính ảnh của bạn, không dùng AI. *(Gỡ nền, khử nhiễu, làm nét, tách sao)* | Tính từ chính ảnh, không dùng AI. |
| 268 | Trời ghép theo sao, đất ghép riêng. Vùng dải lấy theo ánh sáng thật nên mép tan dần. *(Dải Ngân Hà)* | Trời ghép theo sao, đất ghép riêng. |
| 269 | Đặt từng tấm vào đúng chỗ trên bầu trời rồi mới nối, ghép xong vẫn đổi được kiểu chiếu. *(Pano và mosaic)* | Đặt từng tấm vào đúng chỗ trên trời rồi mới nối. Ghép xong vẫn đổi được kiểu chiếu. |
| 270 | Bảy kiểu vệt vẽ lại từ một lần ghép, khử nhấp nháy, cân chỗ đổi tốc độ và ISO. *(Star trails và timelapse)* | Bảy kiểu vệt từ một lần ghép, khử nhấp nháy, cân chỗ đổi tốc độ và ISO. |
| 271 | Phần mềm miễn phí, mã nguồn mở theo giấy phép GPL-3.0 trở lên. | Mã nguồn mở, giấy phép GPL-3.0 trở lên. |
| 272 | Mã nguồn và giấy phép của các phần đi kèm: … | *giữ nguyên* |
| 273 | Tới bản 0.3.8, phần ghép ảnh, định vị và cân màu chạy bằng …. Cảm ơn nhóm Siril. Astro Studio là dự án độc lập, không phải sản phẩm của nhóm Siril. | Tới bản 0.3.8, phần ghép ảnh, định vị và cân màu chạy bằng …. Cảm ơn nhóm Siril. Astro Studio là dự án độc lập. |

## Phần 2. Chữ hiện khi rê chuột

### Khung chung

| Số | Cũ | Mới |
|---|---|---|
| 274 | Dừng bước đang chạy (Shift+F5). Các bước đã xong vẫn giữ. *(Dừng)* | Dừng bước đang chạy (Shift+F5) |
| 275 | Chạy mọi bước chưa xong (F5) *(Chạy tất cả)* | *giữ nguyên* |
| 276 | Toạ độ và giá trị R G B (0–255) của ảnh xem trước 8 bit, không phải ảnh gốc. *(số màu dưới con trỏ)* | Toạ độ và màu R G B (0–255) trên ảnh xem trước |
| 277 | So sánh trước/sau (giữ phím \ để xem riêng ảnh trước) **/** So với một tấm ảnh gốc, chưa ghép và chưa chỉnh (giữ phím \ để xem riêng tấm đó) *(Trước / sau)* | So trước và sau. Giữ phím \ để chỉ xem ảnh trước **/** So với một tấm gốc. Giữ phím \ để chỉ xem tấm đó |
| 278 | Kéo khung để cắt ảnh khi xuất. Ảnh gốc không bị cắt, lúc nào cũng mở rộng lại được. *(Cắt)* | Kéo khung để cắt khi xuất |
| 279 | Đánh dấu vết bụi trên ảnh để xoá khi xuất. Ảnh gốc không bị sửa. *(Xoá bụi)* | Đánh dấu vết bụi để xoá khi xuất |
| 280 | Ctrl+1. Ở trang Hoàn thiện: xem ảnh gốc của lần xuất gần nhất *(100%)* | Ctrl+1. Ở Hoàn thiện thì xem ảnh xuất gần nhất, đủ cỡ |
| 281 | Phóng đại chênh lệch màu để tìm chỗ loang, vệt ghép, góc ám màu (phím L). Chỗ xám là đúng màu chung của ảnh. Không ảnh hưởng ảnh xuất. *(Soi loang)* | Phóng đại chênh lệch màu để tìm chỗ loang, vệt ghép (L) |
| 282 | Tô đỏ điểm cháy sáng (≥254) và tô lam điểm chết đen (≤1) trên ảnh xem trước (phím J). Không ảnh hưởng ảnh xuất. *(Báo cháy)* | Tô đỏ chỗ cháy sáng, tô lam chỗ đen kịt (J) |
| 283 | Thang logarit: dễ thấy vùng mờ và sao yếu *(Log)* | Dễ thấy vùng mờ và sao yếu |
| 284 | Thang tuyến tính: đúng tỉ lệ số điểm ảnh *(Tuyến tính)* | Đúng tỉ lệ số điểm ảnh |
| 285 | Sang bước tiếp theo (Alt+→) **/** Chỉ sang trang Xuất ảnh (Alt+→). Muốn ghi các chỉnh sửa vào ảnh thì bấm "Lưu và xuất". *(Tiếp)* | Sang bước tiếp (Alt+→) **/** Sang Xuất ảnh (Alt+→). Muốn ghi chỉnh sửa vào ảnh thì bấm "Lưu và xuất" |
| 286 | Ẩn tới lần mở app sau. Vẫn tìm lại được trong menu Trợ giúp. *(Để sau)* | Ẩn tới lần mở app sau, vẫn có trong menu Trợ giúp |

### Dự án và Nhập ảnh

| Số | Cũ | Mới |
|---|---|---|
| 287 | Mở một dự án nằm ngoài … *(Mở chỗ khác…)* | Mở dự án ngoài … |
| 288 | Đất lấy từ các ảnh ghép không theo sao nên giữ nét. Có model AI thì app tô sẵn vùng đất, bạn sửa lại bằng Cọ hoặc Tẩy. *(Giữ tiền cảnh)* | Đất ghép riêng nên giữ nét |
| 289 | Phím [ và ] cũng đổi cỡ cọ **/** Cỡ cọ. Phím [ và ] cũng đổi cỡ cọ *(Cỡ cọ)* | Phím [ và ] để đổi cỡ |
| 290 | Xoá mọi nét đã tô. Hoàn tác được. *(Xoá hết)* | Xoá mọi nét đã tô |
| 291 | Thay mọi nét đã tô. Hoàn tác được. *(AI tô lại)* | Thay mọi nét đã tô |
| 292 | Chỉ để nhìn rõ mép đất lúc tô. Ảnh của bạn không bị đổi. *(Xem sáng hơn)* | Để nhìn rõ lúc tô, ảnh không đổi |
| 293 | Bấm một cái lên cây, lều, tinh vân… là AI tô cả vật đó. Đang cầm Tẩy thì xoá cả vật. *(Khoanh cả vật)* | Bấm lên cây, lều, tinh vân… để tô cả vật. Cầm Tẩy thì xoá cả vật |
| 294 | AI khoanh rộng quá: lấy vật nhỏ hơn ở chỗ vừa bấm **/** AI khoanh hẹp quá: lấy vật lớn hơn ở chỗ vừa bấm *(Nhỏ hơn, Lớn hơn)* | Khi AI khoanh rộng quá **/** Khi AI khoanh hẹp quá |
| 295 | App tách các đoạn chụp liên tục: giữa hai đoạn có thể máy đã xoay hướng khác, ghép chung sẽ hỏng. *(Chuỗi ảnh)* | Tách ở chỗ ngừng chụp, vì máy có thể đã xoay hướng khác |
| 296 | Dùng để định vị sao. App tự điền với máy ảnh phổ biến. *(Kích thước pixel)* | Để định vị sao. Máy phổ biến thì tự điền |
| 297 | Tiêu cự ống kính hoặc kính thiên văn. Không biết thì để trống: app tìm theo hình sao (riêng ghép pano thì cần điền). *(Tiêu cự)* | Không biết thì để trống, trừ khi ghép pano |
| 298 | Ghép thêm ảnh đã stack từ máy, ống kính hay đêm chụp khác *(Thêm ảnh đã stack để ghép…)* | Ghép thêm ảnh từ máy, ống kính hay đêm khác |
| 299 | Chỉ dùng từng ấy tấm chụp liền nhau, bắt đầu từ tấm đang chọn *(Lấy từ tấm đang chọn)* | Lấy các tấm chụp liền nhau, từ tấm đang chọn |
| 300 | Sao to, có thể mất nét **/** Sao kéo dài, có thể bị rung *(dấu cảnh báo trên tấm ảnh)* | *giữ nguyên* |

### Chạy

| Số | Cũ | Mới |
|---|---|---|
| 301 | Đầy đủ dữ liệu nhất, cho Siril, PixInsight *(FITS 32-bit)* | Nhiều dữ liệu nhất, cho Siril, PixInsight |
| 302 | Đã kéo sáng, để xem nhanh *(JPG nhỏ)* | *giữ nguyên* |
| 303 | Lưu vào thư mục output của dự án *(Về mặc định)* | *giữ nguyên* |
| 304 | Lưu ảnh ngay sau khi ghép, chưa chỉnh gì *(Xuất ảnh đã stack)* | Ảnh ngay sau khi ghép, chưa chỉnh |
| 305 | Chọn một dòng trong bảng trên trước *(Chạy lại từ bước đã chọn)* | Chọn một bước trong bảng trên trước |
| 306 | Đổi cách gỡ nền, tắt San nền hoặc cân màu lại *(Màu & nền…)* | Đổi cách gỡ nền, San nền, cân màu |

### Kiểm tra khung

| Số | Cũ | Mới |
|---|---|---|
| 307 | Đơn vị độ. Kéo phải: nhìn sang phải *(Hướng nhìn)* | Tính bằng độ |
| 308 | Đơn vị độ. 0: chân trời ở giữa · 90: đỉnh trời ở giữa *(Độ cao tâm ảnh)* | 0: chân trời ở giữa · 90: đỉnh trời ở giữa |
| 309 | Đơn vị độ. Kéo phải: bên phải ảnh hạ xuống *(Nghiêng chân trời)* | Kéo phải: bên phải hạ xuống |
| 310 | Đơn vị độ. Kéo phải: giữa ảnh nhô lên, hai đầu hạ xuống *(Cong chân trời)* | Kéo phải: giữa nhô lên, hai đầu hạ xuống |
| 311 | Phần trăm bề ngang **/** Phần trăm chiều cao *(Cắt bốn phía)* | *giữ nguyên* |
| 312 | Bỏ mọi mức nghiêng và cong đã chỉnh tay *(Cân thẳng)* | Bỏ nghiêng và cong đã chỉnh tay |
| 313 | Nhìn lại vào giữa phần đã chụp *(Về giữa)* | *giữ nguyên* |
| 314 | Bấm vài điểm dọc chân trời trên ảnh, pano tự thẳng lại. Phím G *(Cân theo chân trời…)* | Bấm vài điểm dọc chân trời, pano tự thẳng lại (G) |
| 315 | Khung lớn nhất không có góc trống *(Không viền)* | *giữ nguyên* |
| 316 | Mọi chỗ đã chụp, góc trống để đen *(Giữ hết ảnh)* | Đủ mọi chỗ đã chụp, góc trống để đen |
| 317 | Khung bạn tự kéo và đặt cỡ, chỗ không có ảnh để đen *(Tự do)* | Tự kéo khung, chỗ không có ảnh để đen |
| 318 | Gõ số để đặt khung tự do *(Rộng × cao)* | *giữ nguyên* |
| 319 | Hiện mọi chỗ đã chụp, kéo cạnh, góc hoặc giữa khung để chọn phần giữ lại. Phím C *(Kéo khung cắt trên ảnh)* | Kéo cạnh, góc hoặc giữa khung (C) |
| 320 | Nét đứt cam: chỗ cao 0 độ *(Đường chân trời)* | Nét đứt cam ở độ cao 0 |
| 321 | Vẽ mép từng tấm và số cuối của tên tệp. Bấm một dòng trong bảng bên dưới để tô nổi tấm đó *(Viền từng tấm)* | Vẽ mép và số của từng tấm. Bấm một dòng trong bảng để tô nổi |
| 322 | Chỉ để dễ canh khung. Ảnh xuất ra không đổi. *(Xem sáng hơn)* | Để dễ canh khung, ảnh xuất không đổi |
| 323 | Bật khi pano loang màu hoặc thấy vệt ghép, vì trời đổi sáng trong lúc chụp. Màu chung của cả pano giữ nguyên. *(Cân màu giữa các tấm)* | Bật khi pano loang màu hoặc thấy vệt ghép |
| 324 | Bớt loang màu và chênh sáng giữa các vùng trời. Tắt để giữ đúng ánh trời máy ghi được. Ảnh xem nhanh ở trang này không thể hiện tuỳ chọn này. *(San nền trời)* | Bớt chênh sáng giữa các vùng trời. Ảnh xem nhanh này chưa có |
| 325 | Không phải căn lại các tấm: chạy từ bước Dựng khung hình *(Dựng ảnh)* | Dựng lại khung, không phải căn lại các tấm |
| 326 | Xem riêng tấm này, tô phần muốn giữ hoặc bỏ *(Mở tấm này)* | *giữ nguyên* |
| 327 | Không dùng tấm này, trừ chỗ không còn tấm nào khác. Bấm lại để dùng. *(Bỏ tấm này)* | Không dùng tấm này, trừ chỗ không có tấm khác. Bấm lại để dùng |
| 328 | Tô đỏ: chỗ này lấy từ tấm khác. Dùng cho máy bay, đèn xe, người đi qua *(Bỏ)* | Chỗ tô đỏ lấy từ tấm khác. Cho máy bay, đèn xe, người đi qua |
| 329 | Tô xanh: chỗ này chỉ lấy từ tấm này *(Giữ)* | Chỗ tô xanh chỉ lấy từ tấm này |

### Màu & nền

| Số | Cũ | Mới |
|---|---|---|
| 330 | App tự bật khi ảnh máy ảnh không có flat *(San nền)* | Tự bật khi không có flat |
| 331 | Tách phần màu bị lẫn trong cảm biến, nên tinh vân và sao rực đúng màu *(Màu thật của máy ảnh)* | Tách màu bị lẫn trong cảm biến, tinh vân và sao đúng màu hơn |

### Hoàn thiện: các nút

| Số | Cũ | Mới |
|---|---|---|
| 332 | Bỏ chỉnh sửa vừa rồi (Ctrl+Z) *(Hoàn tác)* | *giữ nguyên* |
| 333 | Khôi phục chỉnh sửa vừa hoàn tác (Ctrl+Y) *(Làm lại)* | Làm lại chỉnh sửa vừa bỏ (Ctrl+Y) |
| 334 | Trả mọi thanh về mặc định. Có thể hoàn tác. *(Về mặc định)* | Trả mọi thanh về mặc định |
| 335 | Lưu hoặc áp dụng công thức chỉnh thanh trượt *(Công thức)* | Lưu hoặc dùng lại một bộ thanh trượt |
| 336 | Chỉnh ảnh gốc đúng như bản xem trước rồi xuất tệp (Ctrl+R) *(Lưu và xuất)* | Chỉnh ảnh gốc theo bản xem trước rồi xuất (Ctrl+R) |
| 337 | Chỉ các thanh hay dùng **/** Thêm các thanh ít dùng *(Cơ bản, Nâng cao)* | Các thanh hay dùng **/** Thêm các thanh ít dùng |
| 338 | Vừa kéo vừa thấy cả ảnh **/** Chỉ hiện lớp đang chỉnh. Ảnh xuất ra không bị ảnh hưởng *(Cả ảnh, Chỉ lớp này)* | Xem cả ảnh trong lúc kéo **/** Chỉ hiện lớp đang chỉnh |
| 339 | Đo ảnh rồi đặt: …. / Các thanh khác giữ nguyên. Ctrl+Z để trở lại. *(Tự động)* | Đo ảnh rồi đặt … |
| 340 | Phủ đỏ lên vùng app coi là vật thể. Ảnh xuất ra không bị ảnh hưởng *(Xem mask)* | Phủ đỏ vùng app coi là vật thể |
| 341 | Bấm vào chỗ trong ảnh đáng ra phải xám hoặc trắng: đá, mây, tuyết. / App đặt hai thanh Nhiệt độ màu và Cân lục – hồng để chỗ đó hết ám màu *(chấm điểm cân màu)* | Bấm chỗ đáng ra màu xám hoặc trắng (đá, mây, tuyết) để hết ám màu |
| 342 | Bấm: thêm điểm · Kéo: chỉnh · Nhấp đúp: bỏ điểm / Trái là chỗ tối, phải là chỗ sáng. Kéo lên thì sáng hơn *(Đường cong)* | Bấm để thêm điểm, kéo để chỉnh, nhấp đúp để bỏ |
| 343 | Bỏ mọi điểm của đường đang chọn *(Về thẳng)* | Bỏ mọi điểm của đường này |
| 344 | Đường cong chỉ cho: … *(Đường cong)* | Đường cong của … |
| 345 | Chỉ kênh …. Kéo lên: thêm màu này **/** Cả ba kênh màu cùng lúc *(Đường cong)* | Chỉ kênh … **/** Cả ba kênh màu |
| 346 | Các thanh của vùng: … **/** Các thanh của nhóm: … *(nút vùng, nút nhóm)* | Thanh của vùng … **/** Thanh của nhóm … |
| 347 | Chỉ để nhìn vùng đang chỉnh. Ảnh xuất ra không bị ảnh hưởng. *(Làm tối các vùng khác)* | Để nhìn rõ vùng đang chỉnh, ảnh xuất không đổi |
| 348 | Vẽ ranh giới app dùng để tách trời và đất *(Đường chân trời)* | Ranh giới trời và đất |
| 349 | App lấy nhầm trời thành đất, hay sót mái nhà, cành cây? Tô lại ngay trên ảnh, không phải chạy lại. *(Sửa vùng đất…)* | Tô lại chỗ app lấy nhầm trời thành đất, hay sót mái nhà, cành cây |
| 350 | Bỏ mọi vòng xoá bụi đang đặt **/** Bỏ mọi chỗ bạn đã sửa. Hoàn tác được. *(Xoá hết)* | Bỏ mọi vết đã đánh dấu **/** Bỏ mọi chỗ đã sửa |
| 351 | Tên các tinh vân, thiên hà có trong ảnh, tra theo toạ độ. App khoanh sẵn, bạn sửa lại rồi bấm Áp dụng. *(Chọn theo tên)* | Tinh vân, thiên hà có trong ảnh. App khoanh sẵn để sửa lại |
| 352 | Tô vật bằng cọ, hoặc bấm một cái cho AI khoanh *(Tô trên ảnh…)* | Tô bằng cọ, hoặc bấm cho AI khoanh |
| 353 | Tô thêm hoặc tẩy bớt vùng của vật này *(Sửa vùng…)* | Tô thêm hoặc tẩy bớt |
| 354 | Không chỉnh riêng vật này nữa. Hoàn tác được. *(Bỏ)* | Không chỉnh riêng vật này nữa |
| 355 | Mặc định: …. Nhấp đúp vào thanh để trả về. *(mọi thanh trượt)* | Mặc định: …. Nhấp đúp để trả về |

### Hoàn thiện: thanh trượt deep-sky

| Số | Cũ | Mới |
|---|---|---|
| 356 | Sáng hoặc tối cả ảnh. Đơn vị EV: +1 là sáng gấp đôi *(Phơi sáng)* | +1 là sáng gấp đôi |
| 357 | Kéo xa vùng sáng và vùng tối, lấy nền trời làm mốc *(Tương phản)* | Lấy nền trời làm mốc |
| 358 | Kéo trái để lấy lại chi tiết ở lõi quá sáng *(Vùng sáng)* | *giữ nguyên* |
| 359 | Kéo phải để thấy phần mờ quanh tinh vân, thiên hà *(Vùng tối)* | Kéo phải để thấy phần mờ |
| 360 | Chỉ làm sáng tinh vân, thiên hà. Nền trời giữ nguyên *(Làm nổi đối tượng)* | Nền trời giữ nguyên |
| 361 | Chỗ sáng nhất của ảnh *(Vùng trắng)* | *giữ nguyên* |
| 362 | Chỗ tối nhất của ảnh. Kéo trái: đen sâu hơn *(Vùng đen)* | Chỗ tối nhất của ảnh |
| 363 | Mức kéo sáng ảnh gốc, làm trước mọi thanh khác. Càng cao càng thấy nhiều phần mờ, nhiễu cũng rõ hơn *(Kéo sáng vùng mờ)* | Càng cao càng thấy phần mờ, nhiễu cũng rõ hơn |
| 364 | Trái: xanh lạnh · Phải: vàng ấm *(Nhiệt độ màu)* | Trái: lạnh · Phải: ấm |
| 365 | Trái: ngả lục · Phải: ngả hồng *(Cân lục – hồng)* | Trái: lục · Phải: hồng |
| 366 | Tăng màu nhạt trước, màu đã đậm thì ít đổi *(Độ tươi màu)* | Tăng màu nhạt trước, màu đậm ít đổi |
| 367 | Tăng hoặc giảm đều mọi màu. Trái hết: ảnh đen trắng *(Độ bão hoà)* | Trái hết: đen trắng |
| 368 | Ngả dải màu đang chọn sang màu bên cạnh *(Sắc màu)* | Ngả sang màu bên cạnh |
| 369 | Chỉ dải màu đang chọn *(Độ bão hoà, Độ sáng của dải)* | **bỏ** |
| 370 | Làm mịn vân lấm tấm ở tinh vân, thiên hà và nền. Sao giữ nguyên *(Độ mềm chi tiết)* | Làm mịn vật và nền, sao giữ nguyên |
| 371 | Thấp: mềm cả vân khí · Cao: chỉ mịn chỗ mờ, mép và vân vẫn rõ *(Giữ nét mép)* | Thấp: mềm cả vân khí · Cao: chỉ mịn chỗ mờ |
| 372 | Làm rõ dải bụi, nhánh xoắn bằng tương phản cục bộ *(Độ nổi chi tiết)* | Rõ dải bụi, nhánh xoắn |
| 373 | Nén vùng lõi sáng để thấy chi tiết bên trong *(Giảm chói lõi)* | Để thấy chi tiết trong lõi |
| 374 | Ánh sáng đỏ của khí hydro. Trái hết: tắt hẳn · Phải hết: sáng gấp 3 **/** Ánh sáng đỏ của khí hydro. Trái hết: tắt hẳn · Phải hết: sáng gấp 6 *(Độ sáng Ha)* | Trái hết: tắt · Phải hết: sáng gấp 3 **/** Trái hết: tắt · Phải hết: sáng gấp 6 |
| 375 | Trái: đỏ cam · Phải: đỏ hồng *(Sắc đỏ Ha)* | *giữ nguyên* |
| 376 | Bụi, tinh vân phản xạ, thân thiên hà. Trái hết: tắt hẳn · Phải hết: sáng gấp đôi *(Độ sáng RGB)* | Trái hết: tắt · Phải hết: sáng gấp đôi |
| 377 | Màu của bụi, tinh vân phản xạ, thân thiên hà *(Độ bão hoà RGB)* | Bụi, tinh vân phản xạ, thân thiên hà |
| 378 | Kéo phải nếu bụi hoặc lõi thiên hà bị tính nhầm là Ha. Dùng chung cho lớp Ha và lớp RGB *(Ngưỡng tách Ha)* | Kéo phải nếu bụi hoặc lõi thiên hà bị tính nhầm là Ha |
| 379 | Chỉ nền trời. Trái: tối hơn · Phải: sáng hơn *(Độ sáng nền)* | **bỏ** |
| 380 | Chỉ nền trời. Trái: xanh lạnh · 0: xám trung tính · Phải: vàng ấm *(Màu nền)* | Trái: lạnh · 0: xám · Phải: ấm |
| 381 | Làm mịn nền trời. Đối tượng giữ nguyên *(Khử nhiễu nền)* | Vật giữ nguyên |
| 382 | 0: nền xám hẳn. Giảm khi nền loang màu *(Độ bão hoà nền)* | 0: nền xám. Giảm khi nền loang màu |
| 383 | Càng cao thì bụi càng mờ cũng được tính là vật thể: giữ màu, không bị làm tối theo nền *(Nhận bụi mờ)* | Càng cao thì bụi mờ càng được giữ, không bị tối theo nền |
| 384 | Mask là vùng app coi là vật thể. Kéo trái: mép gọn · Kéo phải: mép tan rộng *(Độ mềm mép mask)* | Trái: mép gọn · Phải: mép tan rộng |
| 385 | Làm ngôi sao nhỏ lại *(Thu nhỏ sao)* | **bỏ** |
| 386 | Độ sáng của các sao nhỏ. 0: bỏ hết · 100: giữ nguyên *(Sao nhỏ)* | 0: bỏ hết · 100: giữ nguyên |
| 387 | Độ sáng của mọi ngôi sao. 100: giữ nguyên *(Độ sáng sao)* | 100: giữ nguyên |
| 388 | 0: sao trắng · 100: đúng màu đã cân *(Độ bão hoà sao)* | 0: sao trắng · 100: đúng màu |
| 389 | Càng cao càng thấy nhiều sao mờ *(Kéo sáng sao mờ)* | *giữ nguyên* |
| 390 | Chỉ vật đang chọn. Đơn vị EV: +1 là sáng gấp đôi. Nền trời quanh vật và sao giữ nguyên *(Độ sáng vật)* | +1 là sáng gấp đôi |
| 391 | Trái hết: vật đen trắng *(Độ bão hoà vật)* | Trái hết: đen trắng |
| 392 | Phải: rõ vân khí, dải bụi, nhánh xoắn · Trái: mềm hơn *(Chi tiết vật)* | Trái: mềm · Phải: rõ vân khí, dải bụi |
| 393 | Phải: chỗ chỉnh tan dần ra xung quanh · Trái: sát mép vùng đã tô *(Mép mềm)* | Trái: sát mép đã tô · Phải: tan dần ra ngoài |

### Hoàn thiện: thanh trượt Ngân Hà và pano

| Số | Cũ | Mới |
|---|---|---|
| 394 | Phải: dải sáng nổi khỏi nền trời · Trái hết: chìm vào nền *(Làm nổi Dải Ngân Hà)* | Trái hết: chìm vào nền · Phải: nổi hơn |
| 395 | Phải: rõ dải bụi tối và đám sao · Trái: mềm hơn *(Độ nổi chi tiết)* | Trái: mềm · Phải: rõ dải bụi, đám sao |
| 396 | Mọi màu của dải. Trái hết: xám *(Độ bão hoà của dải)* | Trái hết: xám |
| 397 | Phải: đậm màu riêng của dải · Trái hết: xám *(Độ bão hoà của dải, timelapse)* | Trái hết: xám |
| 398 | Chỉ các màu …. Trái hết: xám *(Độ bão hoà từng màu)* | Chỉ các màu … |
| 399 | Kéo phải: chỉ tăng màu ở chỗ sáng hơn nền, để nhiễu không bị nhuộm màu *(Bảo vệ nền)* | Kéo phải để nhiễu ở nền không bị nhuộm màu |
| 400 | Trừ ánh đèn đô thị và mảng màu loang khỏi nền trời. Dải Ngân Hà, sao và vùng đất đã tô giữ nguyên *(Gỡ nền)* | Trừ ánh đèn đô thị và mảng loang. Dải, sao và đất giữ nguyên |
| 401 | 100: nền đều hẳn · Kéo trái: giữ lại một phần *(Mức gỡ nền)* | 100: nền đều hẳn |
| 402 | Chỉ phần trời ngoài dải. Đơn vị EV: +1 là sáng gấp đôi *(Độ sáng nền trời)* | +1 là sáng gấp đôi |
| 403 | Trái: xanh lạnh · 0: như ảnh gốc · Phải: vàng ấm *(Màu nền trời)* | Trái: lạnh · 0: như ảnh gốc · Phải: ấm |
| 404 | Mọi màu của nền. Kéo trái khi nền loang màu *(Độ bão hoà nền)* | Kéo trái khi nền loang màu |
| 405 | Bớt quầng sáng đô thị trên trời, nhất là sát chân trời *(Giảm ô nhiễm ánh sáng)* | Bớt quầng sáng đô thị, nhất là sát chân trời |
| 406 | Làm mịn nền trời. Dải Ngân Hà và sao giữ nguyên *(Khử nhiễu nền trời)* | Dải Ngân Hà và sao giữ nguyên |
| 407 | Trái hết: sao trắng *(Độ bão hoà sao)* | *giữ nguyên* |
| 408 | Đơn vị EV: +1 là sáng gấp đôi, nhiễu cũng rõ hơn *(Độ sáng mặt đất)* | +1 là sáng gấp đôi, nhiễu cũng rõ hơn |
| 409 | Kéo phải để thấy chi tiết ở núi và cây *(Vùng tối, mặt đất)* | Kéo phải để thấy chi tiết ở núi, cây |
| 410 | Kéo trái để dịu đèn và mây sáng *(Vùng sáng, mặt đất)* | *giữ nguyên* |
| 411 | Chỉ mặt đất. Trái: xanh lạnh · Phải: vàng ấm *(Nhiệt độ màu, mặt đất)* | Trái: lạnh · Phải: ấm |
| 412 | Mọi màu của mặt đất. Trái hết: xám *(Độ bão hoà mặt đất)* | Trái hết: xám |
| 413 | Đơn vị EV: +1 là sáng gấp đôi *(Độ sáng bầu trời)* | +1 là sáng gấp đôi |
| 414 | Kéo xa vùng sáng và vùng tối *(Tương phản)* | **bỏ** |
| 415 | Kéo trái để lấy lại chi tiết ở chỗ quá sáng *(Vùng sáng)* | Kéo trái để lấy lại chỗ quá sáng |
| 416 | Kéo phải để thấy chi tiết ở chỗ tối *(Vùng tối)* | Kéo phải để thấy chi tiết chỗ tối |
| 417 | Tăng hoặc giảm đều mọi màu *(Độ bão hoà)* | **bỏ** |
| 418 | Tăng tương phản giữa dải sáng và các đám bụi tối *(Làm nổi Dải Ngân Hà, pano cũ)* | Tách rõ dải sáng và các đám bụi tối |
| 419 | Bớt ánh đèn đô thị và quầng sáng sát chân trời *(Giảm ô nhiễm ánh sáng, pano cũ)* | Bớt quầng sáng đô thị, nhất là sát chân trời |
| 420 | Trái: xanh lạnh · 0: xám trung tính · Phải: vàng ấm *(Màu bầu trời, pano cũ)* | Trái: lạnh · 0: xám · Phải: ấm |
| 421 | 100: như kiểu ảnh · Phải: dải sáng và rõ hơn *(Làm nổi Dải Ngân Hà, dự án cũ)* | 100: như kiểu ảnh |
| 422 | 0: trời xám, không nhuộm · 100: đủ màu của kiểu ảnh *(Độ đậm màu trời, dự án cũ)* | 0: trời xám · 100: đủ màu của kiểu ảnh |
| 423 | Độ sáng của các sao nhỏ. 0: bỏ hết · 100: như kiểu ảnh *(Sao nhỏ, dự án cũ)* | 0: bỏ hết · 100: như kiểu ảnh |
| 424 | Độ sáng của mọi ngôi sao. 100: như kiểu ảnh *(Độ sáng sao, dự án cũ)* | 100: như kiểu ảnh |

### Hoàn thiện: thanh trượt vệt sao

| Số | Cũ | Mới |
|---|---|---|
| 425 | Kéo trái: chỉ còn vệt của các sao sáng, trời thoáng hơn *(Vệt mờ)* | Kéo trái: chỉ còn vệt của sao sáng |
| 426 | Màu thật của từng ngôi sao: lam, trắng, vàng, cam *(Độ bão hoà vệt)* | Màu thật của từng ngôi sao |
| 427 | Trả màu thật của từng ngôi sao cho những vệt đã cháy trắng *(Màu sao)* | Trả màu cho vệt đã cháy trắng |
| 428 | Phải: vệt mờ ở đầu, sáng dần về cuối · Trái: ngược lại *(Đuôi sao chổi)* | Trái: sáng ở đầu vệt · Phải: sáng ở cuối vệt |
| 429 | Cuối vệt nở tròn như giọt nước, sao càng sáng càng to *(Đầu to)* | Cuối vệt nở tròn, sao càng sáng càng to |
| 430 | Vệt mờ dần ở cả hai đầu *(Thon hai đầu)* | Mờ dần ở cả hai đầu |
| 431 | Chỗ vệt mờ đi thì cũng nhỏ dần. Dùng cùng Đuôi sao chổi hoặc Thon hai đầu *(Thon vệt)* | Vệt mờ tới đâu nhỏ tới đó. Dùng cùng Đuôi sao chổi hoặc Thon hai đầu |
| 432 | Chia mỗi vệt thành nhiều nét ngắn *(Nét đứt)* | Chia vệt thành nhiều nét ngắn |
| 433 | Ngôi sao sáng rõ ở cuối, vệt phía sau dịu đi *(Sao ở cuối vệt)* | Sao sáng rõ ở cuối, vệt phía sau dịu đi |
| 434 | Nền trời và vệt sao. Trái: xanh lạnh · Phải: vàng ấm **/** Nền trời và vệt sao. Trái: ngả lục · Phải: ngả hồng *(Nhiệt độ màu trời, Lục – hồng trời)* | Trái: lạnh · Phải: ấm **/** Trái: lục · Phải: hồng |
| 435 | Mức 0 là màu máy ảnh đã ghi. Trái: xanh lạnh · Phải: vàng ấm **/** Mức 0 là màu máy ảnh đã ghi. Trái: ngả lục · Phải: ngả hồng *(Nhiệt độ màu đất, Lục – hồng đất)* | Trái: lạnh · 0: màu máy ghi · Phải: ấm **/** Trái: lục · 0: màu máy ghi · Phải: hồng |
| 436 | Chỉ nền trời phía sau, vệt sao giữ nguyên *(Độ sáng bầu trời)* | Vệt sao giữ nguyên |
| 437 | Trái hết: nền trời xám **/** Trái hết: trời đen trắng *(Độ bão hoà trời)* | Trái hết: nền xám **/** Trái hết: đen trắng |
| 438 | Trái hết: mặt đất đen trắng *(Độ bão hoà mặt đất)* | Trái hết: đen trắng |
| 439 | Đèn, đèn xe hay người được rọi sáng chỉ có trong vài tấm. Kéo phải để giữ lại *(Giữ ánh đèn rọi)* | Đèn, xe hay người chỉ có trong vài tấm. Kéo phải để giữ lại |
| 440 | Tạo dự án timelapse mới dùng lại đúng bộ ảnh gốc của dự án vệt sao này. *(Tạo Timelapse từ bộ ảnh này…)* | Dùng lại bộ ảnh của dự án này |

### Hoàn thiện: timelapse

| Số | Cũ | Mới |
|---|---|---|
| 441 | Phát / tạm dừng xem trước chuỗi khung timelapse *(Phát)* | Phát hoặc tạm dừng |
| 442 | Lưu các thanh màu hiện tại làm mốc Holy Grail tại khung này. Đã có mốc thì kéo thanh màu ở khung khác sẽ tự thêm mốc ở khung đó. *(+ Mốc)* | Ghi màu ở khung này làm mốc. Sau đó kéo ở khung khác là tự thêm mốc |
| 443 | Mốc chỉnh màu trước **/** Mốc chỉnh màu tiếp theo *(◀ ▶)* | Mốc trước **/** Mốc tiếp theo |
| 444 | Chỗ sáng là vùng các thanh Ngân Hà chỉnh tới. Vùng này trôi theo trời ở từng khung. *(nút Ngân Hà)* | Chỗ sáng là vùng các thanh Ngân Hà chỉnh tới |
| 445 | App định vị vài khung theo sao rồi tính đường đi của lõi Ngân Hà, khung hình đi theo để lõi luôn ở giữa. *(Bám lõi Ngân Hà)* | Khung hình đi theo để lõi Ngân Hà luôn ở giữa |
| 446 | Càng gần thì khung hình càng có chỗ để đi theo lõi *(Phóng gần khi bám)* | Càng gần càng có chỗ để đi theo lõi |
| 447 | Số khung hình của đuôi sao chổi *(Độ dài đuôi sao)* | Tính bằng số khung hình |
| 448 | Chỉ cho kiểu mọc dần: kéo phải để vệt cũ phai bớt *(Mờ dần vệt cũ)* | Cho kiểu mọc dần. Kéo phải thì vệt cũ mờ bớt |
| 449 | Phải: phóng dần vào · Trái: thu dần ra *(Phóng to / thu nhỏ)* | Trái: thu dần ra · Phải: phóng dần vào |
| 450 | Phải: lia sang phải · Trái: lia sang trái **/** Phải: lia xuống · Trái: lia lên *(Lia ngang, Lia dọc)* | Trái: lia sang trái · Phải: lia sang phải **/** Trái: lia lên · Phải: lia xuống |
| 451 | 0: đều tay · 100: bắt đầu và kết thúc chậm dần *(Độ mượt tăng tốc)* | 0: đều tay · 100: chậm ở đầu và cuối |
| 452 | Làm phẳng dao động sáng giữa các khung liên tiếp *(Khử nhấp nháy)* | San đều độ sáng giữa các khung |
| 453 | Càng cao càng mượt, càng ít bám dao động nhanh *(Độ mượt đường sáng)* | Càng cao càng mượt |
| 454 | Tự cân các bước đổi phơi sáng / ISO (Holy Grail) *(Khử bước nhảy sáng)* | Cân chỗ đổi phơi sáng, ISO (Holy Grail) |
| 455 | Giảm nhấp nháy màu bầu trời giữa các khung *(Ổn định cân trắng)* | Bớt nháy màu trời giữa các khung |
| 456 | Bỏ những khung sương ập vào che kín trời rồi tan ngay, làm video nháy một cái. Mây ra vào dưới thung lũng và đoạn sương dài vẫn giữ. Khung sáng vọt lên vì chớp hay đèn pha cũng bị bỏ. *(Bỏ khung sương trùm)* | Bỏ khung bị sương, chớp hay đèn pha làm video nháy. Mây trôi và đoạn sương dài vẫn giữ |
| 457 | Khung đang xem không vào video. Bấm lần nữa để dùng lại. *(Bỏ khung)* | Bỏ khung đang xem khỏi video. Bấm lần nữa để dùng lại |
| 458 | Khi đang xem nửa đầu: bỏ từ khung đầu tới khung này. Nửa sau: bỏ từ khung này tới hết. *(Bỏ từ đầu tới đây)* | Ở nửa đầu: bỏ từ đầu tới đây · Ở nửa sau: bỏ từ đây tới hết |
| 459 | Đèn pin, đèn xe rọi vào cỏ cây vài khung làm video nháy. Chỗ bị sáng, cả luồng đèn hắt từ đất lên trời, được thay bằng chính chỗ đó ở khung gần nhất. Vệt sao không dính đèn. *(Bỏ đèn rọi vào cảnh)* | Thay chỗ bị đèn pin, đèn xe rọi bằng khung gần nhất |

### Xuất ảnh

| Số | Cũ | Mới |
|---|---|---|
| 460 | Cạnh dài tối đa của bản JPG web. Mặc định giữ đúng 1600 px như trước. *(Cỡ JPG web)* | Cạnh dài tối đa |
| 461 | Giữ đủ 16-bit màu để chỉnh tiếp trong Photoshop, Lightroom *(TIF 16-bit)* | Để chỉnh tiếp trong Photoshop, Lightroom |
| 462 | Độ phân giải đầy đủ, dùng chất lượng JPG ở trên *(JPG gốc)* | Đủ độ phân giải |
| 463 | Bản nhẹ để xem nhanh và chia sẻ, theo cỡ cạnh dài đã chọn *(JPG web)* | Bản nhẹ để chia sẻ |
| 464 | Thêm một thanh dưới ảnh: tên ảnh, máy chụp, tiêu cự, số tấm, ISO, ngày, nơi chụp, người chụp. Tệp TIF giữ nguyên. *(Thanh thông tin)* | Tên ảnh, máy, tiêu cự, số tấm, ISO, ngày, nơi chụp, người chụp. Không thêm vào TIF |
| 465 | Tên thiên hà, tinh vân, cụm sao và sao sáng, kèm vòng tròn đúng cỡ. Chỉ có khi app đã định vị được ảnh. *(Ghi tên vật thể lên ảnh)* | Thiên hà, tinh vân, cụm sao, sao sáng. Ảnh phải định vị được |
| 466 | Hai tệp TIF nằm khít lên ảnh chính. Trời ghép theo sao, tiền cảnh ghép theo mặt đất. *(Trời và tiền cảnh thành hai ảnh riêng)* | Hai tệp TIF khớp lên ảnh chính |
| 467 | Mỗi tấm gốc một tệp TIF, đã uốn vào đúng chỗ trong pano, phần còn lại trong suốt. *(Từng tấm thành lớp)* | Mỗi tấm một tệp TIF, nằm đúng chỗ trong pano |
| 468 | Góc không có ảnh thành trong suốt thay vì đen, ở tệp TIF 16-bit và hai ảnh riêng. *(Chỗ trống trong suốt)* | Góc không có ảnh thì trong suốt thay vì đen, ở tệp TIF |
| 469 | Lưu thêm từng khung hình JPG đã chỉnh trong thư mục con để dựng lại bằng phần mềm khác. *(Giữ chuỗi ảnh đã chỉnh)* | Lưu thêm từng khung JPG đã chỉnh |
| 470 | Phát đêm này sớm hơn **/** Phát đêm này muộn hơn **/** Bỏ đêm này khỏi video. Dự án của nó giữ nguyên. *(Lên, Xuống, Bỏ đêm)* | Phát sớm hơn **/** Phát muộn hơn **/** Bỏ khỏi video, dự án vẫn còn |
| 471 | Hai đêm hoà vào nhau trong chừng này khung. 0: cắt thẳng. Nhiều nhất một phần ba đêm ngắn nhất. *(Chuyển cảnh)* | Số khung để hai đêm hoà vào nhau. 0: cắt thẳng. Tối đa 1/3 đêm ngắn nhất |

## Phần 3. Thông báo: lỗi, nhắc, tiến độ

### Dự án

| Số | Cũ | Mới |
|---|---|---|
| 472 | "…" không phải dự án Astro Studio. Dự án là thư mục do app tạo ra, có trong bảng dưới đây. | "…" không phải dự án Astro Studio. Chọn trong bảng dưới đây. |
| 473 | Đang chạy dự án này. Bấm "Dừng" hoặc chờ xong rồi mở dự án khác. | Dự án này đang chạy. Dừng hoặc chờ xong rồi mở dự án khác. |
| 474 | Không mở được dự án: …. Chọn thư mục có tệp project.json. | *giữ nguyên* |
| 475 | Dự án này đang chạy. Dừng hoặc chờ xong rồi mới dọn được. **/** Dự án này đang chạy. Dừng hoặc chờ xong rồi mới xoá được. | Đang chạy, xong mới dọn được. **/** Đang chạy, xong mới xoá được. |
| 476 | Còn bước chưa chạy xong. Chạy hết rồi mới dọn được. | Còn bước chưa chạy, xong hết mới dọn được. |
| 477 | Không còn tệp trung gian nào dọn được: các tệp còn lại đều cần để chỉnh và xuất ảnh. | Không còn gì để dọn. |
| 478 | Xoá hẳn … tệp trung gian của dự án này? | *giữ nguyên* |
| 479 | Đã dọn …. **/** … tệp đang được chương trình khác mở nên vẫn còn. | Đã dọn …. **/** Còn … tệp đang mở ở chương trình khác. |
| 480 | Đang xoá file tạm của "…"… | *giữ nguyên* |
| 481 | Đã xoá file tạm của "…", ảnh đã xuất vẫn còn. **/** Đã xoá file tạm của "…". | *giữ nguyên* |
| 482 | Chưa xoá được file tạm của "…": chương trình khác đang mở tệp trong đó. Dự án vẫn nguyên. | Chưa xoá được file tạm của "…", chương trình khác đang mở. |
| 483 | Còn sót file tạm của "…": … | *giữ nguyên* |
| 484 | Đã chuyển dự án "…" vào Thùng rác. | Đã chuyển "…" vào Thùng rác. |
| 485 | Không chuyển được vào Thùng rác: …. Có thể chương trình khác đang mở tệp, hoặc ổ này không có Thùng rác. Phần còn lại vẫn giữ nguyên. | Không chuyển được vào Thùng rác: …. Tệp có thể đang mở ở chương trình khác, hoặc ổ này không có Thùng rác. |
| 486 | Mở hoặc tạo dự án để xem ảnh **/** Mở hoặc tạo dự án trước | *giữ nguyên* |

### Nhập ảnh

| Số | Cũ | Mới |
|---|---|---|
| 487 | Đã đọc … trên … ảnh **/** Đã đọc … ảnh, đang tách từng lượt chụp… | Đã đọc … / … ảnh **/** Đã đọc … ảnh, đang tách lượt chụp… |
| 488 | App chưa đọc được file JPG | Chưa đọc được JPG |
| 489 | Không thấy ảnh trong … | *giữ nguyên* |
| 490 | Thư mục này không có ảnh RAW, FITS, TIF, Dwarf hay Seestar. | Không có ảnh RAW, FITS, TIF, Dwarf hay Seestar. |
| 491 | Thư mục không có ảnh thô để stack nên app mở ảnh đã stack. | Không có ảnh thô nên mở ảnh đã stack. |
| 492 | Không thấy file hay thư mục này. Kiểm tra lại đường dẫn. | Không thấy file hay thư mục này. |
| 493 | …: không mở được ảnh này **/** …: không mở được (…) **/** …: không có ảnh xem trước **/** …: không có ảnh xem trước nhúng | …: không mở được **/** …: không mở được (…) **/** …: không có ảnh xem trước |
| 494 | Không thấy ảnh RAW hay FITS ở đó. | Không thấy ảnh RAW hay FITS. |
| 495 | Đó chính là các ảnh đang chọn để ghép, không dùng làm … được. | Đây là ảnh đang chọn để ghép, không dùng làm … được. |
| 496 | Đặt tên cho dự án đã. | Chưa đặt tên dự án. |
| 497 | Tên không dùng được các dấu … | Tên không dùng được dấu … |
| 498 | Đã có dự án tên này. | *giữ nguyên* |
| 499 | Thư mục này đã có dự án. Mở dự án đó, hoặc chọn thư mục khác. | Thư mục này đã có dự án. Mở dự án đó hoặc chọn thư mục khác. |
| 500 | Chọn nơi lưu dự án. | *giữ nguyên* |
| 501 | Chọn ít nhất hai ảnh để ghép. | *giữ nguyên* |
| 502 | Cần ít nhất … tấm để ghép. | *giữ nguyên* |
| 503 | Cần ít nhất một nhóm là Light. **/** Chưa có nhóm nào là Light. **/** Không còn lượt nào là Light | Cần ít nhất một nhóm Light. **/** Không còn lượt Light nào |
| 504 | Chọn ít nhất một phiên. **/** Chưa chọn phiên nào. | Chọn ít nhất một phiên. |
| 505 | Timelapse cần ít nhất 5 ảnh chụp liên tục. **/** Vệt sao cần ít nhất 5 ảnh chụp liên tục. | Timelapse cần ít nhất 5 ảnh liên tục. **/** Vệt sao cần ít nhất 5 ảnh liên tục. |
| 506 | Ảnh không ghi tiêu cự. Điền tiêu cự ống kính để app định vị sao. | Ảnh không ghi tiêu cự. Điền vào ô Tiêu cự. |
| 507 | Ảnh đơn sắc không dùng được loại "…". Chọn loại ảnh khác. | Ảnh đơn sắc không làm được "…". Chọn loại khác. |
| 508 | Đã tích "Giữ tiền cảnh" nhưng chưa tô xong vùng đất. Tô lên ảnh, hoặc bỏ tích, rồi bấm lại. | Chưa tô xong vùng đất. Tô lên ảnh hoặc bỏ tích "Giữ tiền cảnh". |
| 509 | Không tạo được dự án: … | *giữ nguyên* |
| 510 | AI đang khoanh vật, vài giây… | AI đang khoanh, vài giây… |
| 511 | Model AI chạy bị lỗi: … | AI bị lỗi: … |

### Chạy

| Số | Cũ | Mới |
|---|---|---|
| 512 | Đang chạy …, … % | *giữ nguyên* |
| 513 | …: tấm … trên … | …: tấm … / … |
| 514 | Đang mở một tấm ảnh gốc… | Đang mở ảnh gốc… |
| 515 | Đã xong tất cả các bước | Đã xong hết các bước |
| 516 | Đã dừng. Bước đang chạy dở sẽ chạy lại từ đầu lần sau. | Đã dừng. Lần sau chạy lại bước đang dở. |
| 517 | Có lỗi, xem trang Chạy **/** Có bước bị lỗi, xem trang Chạy | Có lỗi, xem trang Chạy |
| 518 | Chạy bị ngắt (mã …): … | *giữ nguyên* |
| 519 | không đọc được một tệp ảnh (có thể tải dở). | không đọc được một tệp ảnh, có thể tải dở. |
| 520 | Không có "…" trong danh mục Messier/NGC/IC. Thử tên khác, vd. M42 hay NGC 7000. | Không có "…" trong danh mục. Thử tên kiểu M42, NGC 7000. |
| 521 | Đang xuất ảnh đã ghép. Chờ xong rồi bấm chạy lại. | Đang xuất ảnh đã ghép, xong rồi bấm lại. |
| 522 | Chưa có tệp …. | *giữ nguyên* |
| 523 | Không xuất được: … | *giữ nguyên* |
| 524 | Đã có danh mục sao Gaia | *giữ nguyên* |
| 525 | Mất kết nối, đang thử lại… | Mất mạng, đang thử lại… |
| 526 | Đang kiểm tra và giải nén …% **/** · còn khoảng … phút | Đang giải nén …% **/** · còn khoảng … phút |

### Kiểm tra khung và Hoàn thiện

| Số | Cũ | Mới |
|---|---|---|
| 527 | Không tìm thấy ảnh RAW gốc của dự án này. Nối lại ổ đĩa hoặc trả thư mục ảnh về chỗ cũ rồi thử lại. | Không thấy ảnh RAW gốc. Nối lại ổ đĩa hoặc trả thư mục ảnh về chỗ cũ. |
| 528 | Tệp trung gian không còn. Bấm "Chạy tất cả" để tạo lại. | Thiếu file tạm. Bấm "Chạy tất cả" để tạo lại. |
| 529 | Đang mở ảnh để xem trước… **/** Đang mở bản xem trước… | Đang mở ảnh xem trước… |
| 530 | Không tạo được ảnh xem trước: … | *giữ nguyên* |
| 531 | Ảnh xem trước chưa mở xong. Chờ một chút rồi bấm lại. **/** Ảnh xem trước chưa mở xong | Ảnh xem trước chưa mở xong, chờ chút rồi bấm lại. **/** Ảnh xem trước chưa mở xong |
| 532 | Không đo được ảnh: … | *giữ nguyên* |
| 533 | Ảnh chưa định vị theo sao nên chưa tra được tên | Ảnh chưa định vị nên chưa tra được tên |
| 534 | Không có vật nào đủ lớn trong danh mục | Không có vật nào đủ lớn |
| 535 | Đang tìm Dải Ngân Hà theo sao, lần đầu mất khoảng nửa phút… | Đang tìm Dải Ngân Hà, lần đầu khoảng nửa phút… |
| 536 | Đang tìm lõi Ngân Hà theo sao, mất vài giây… | Đang tìm lõi Ngân Hà… |
| 537 | Đang tìm khung bị đèn rọi, mất vài giây… | Đang tìm khung bị đèn rọi… |
| 538 | Video cần ít nhất 2 khung: không bỏ thêm được. | Video cần ít nhất 2 khung. |
| 539 | bỏ bằng tay, không vào video **/** sương, không vào video *(dòng thời gian timelapse)* | đã bỏ bằng tay **/** đã bỏ vì sương |
| 540 | Dự án này không có bước hoàn thiện | *giữ nguyên* |
| 541 | Đã lưu công thức "…". **/** Đã xoá công thức "…". | *giữ nguyên* |
| 542 | Không lưu được công thức: … **/** Không tìm thấy công thức "…". | *giữ nguyên* |
| 543 | Tệp công thức bị hỏng, đã giữ nguyên tệp cũ (…). | Tệp công thức bị hỏng, tệp cũ vẫn giữ (…). |

### Xuất ảnh

| Số | Cũ | Mới |
|---|---|---|
| 544 | Đang dựng ảnh xem thử… | *giữ nguyên* |
| 545 | Không đọc được ảnh logo này. | Không đọc được logo này. |
| 546 | Đêm này đã có trong video. | *giữ nguyên* |

### Cả app

| Số | Cũ | Mới |
|---|---|---|
| 547 | Dự án đang chạy. Dừng và đóng app? | *giữ nguyên* |
| 548 | Bước đang chạy dở sẽ phải chạy lại từ đầu lần sau. Các bước đã xong vẫn giữ. | Bước đang dở sẽ phải chạy lại từ đầu. |
| 549 | Khởi động lại để đổi ngôn ngữ? | *giữ nguyên* |
| 550 | App sẽ đóng và mở lại ngay, dự án đang mở vẫn giữ nguyên. | Dự án đang mở vẫn giữ nguyên. |
| 551 | Đã lưu. Ngôn ngữ mới dùng từ lần mở app sau. | Đã lưu, đổi từ lần mở app sau. |
| 552 | Có bản mới …, xem ở trang Dự án **/** Đang dùng bản mới nhất (…) | *giữ nguyên* |
| 553 | App đang chạy dở việc khác. Xong rồi bấm lại để cài bản mới. | App đang bận. Xong rồi bấm lại để cài. |
| 554 | Windows không cho mở tệp cài (…). Mở lại app rồi thử lại, hoặc tải bộ cài ở … | Windows không cho mở tệp cài (…). Mở lại app rồi thử lại, hoặc tải ở … |
| 555 | App gặp lỗi ở thao tác vừa rồi (…: …). Chi tiết nằm trong Nhật ký. | Có lỗi ở thao tác vừa rồi (…: …). Chi tiết trong Nhật ký. |
| 556 | (có …/48 vùng trời, vùng khác cân màu bằng PCC) **/** (không có, không bắt buộc) *(Kiểm tra công cụ)* | *giữ nguyên* |
