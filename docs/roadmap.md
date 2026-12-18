# Phần mềm xử lý ảnh astro: roadmap và UI/UX

Dec 18, 2026 · @Duy Chris

## Tóm tắt

Nên làm một app desktop Windows (Python + PyQt6) gói lại đúng quy trình đã làm cho Orion và M31. App chạy không cần agent, cho ra ảnh theo gu riêng: màu SPCC, nền trời sáng xanh lạnh, bớt sao nhỏ. Bản dùng được đầu tiên (v0.2) cần khoảng 3 tuần, bản v1.0 khoảng 6 tuần; đây là ước lượng.

- **Phạm vi bản đầu:** Dwarf 3 và DSLR, một mục tiêu, một hoặc nhiều đêm. Chưa làm mosaic, narrowband hay ảnh phong cảnh.
- **Lõi:** Siril 1.4 lo calibrate, register, stack, plate solve và SPCC. StarNet2, Cosmic Clarity và GraXpert lo các bước AI. Python (numpy/OpenCV) lo phần hoàn thiện ảnh.
- **Ghép nhiều đêm:** giữ cách ghép có trọng số bằng Python. Chế độ maximize của Siril để dành cho mosaic.
- **Gradient:** app tự chọn giữa subsky và GraXpert AI theo cỡ mục tiêu, và luôn cho xem phần nền đã bị trừ.
- **Tương phản cục bộ:** giữ bộ lọc Gaussian làm mặc định, thêm thanh trượt “Chống quầng” dùng guided filter.

**Cách phát hành: standalone dạng đóng gói.** Bản phát hành mang sẵn Siril portable, StarNet2 và các model AI trong một bộ cài, hoặc tự tải chúng từ nguồn chính thức ở lần chạy đầu, để ai cũng dùng được. Trong lúc build và test (v0.1–v0.3), app gọi các công cụ đã cài sẵn trên máy; đường dẫn công cụ nằm trong file cấu hình của adapter, nên lúc chuyển sang bộ cài không phải sửa pipeline. Giấy phép phân phối của StarNet2 và các model AI phải kiểm tra trước v1.0.

## Bài học từ Orion, M31 và 3 thử nghiệm

Cả 3 thử nghiệm đều chạy trên dữ liệu M31 Dwarf 3 (4 lô, 477 khung). Mỗi thử nghiệm chốt được một quyết định cho app.

| Thử nghiệm | Kết quả đo | Quyết định cho app |
| --- | --- | --- |
| Ghép 4 lô: Siril maximize + feather + overlap\_norm, so với Python có trọng số | Siril: chạy 9 s, khung 4170×4284 px nhưng chỉ 73% có dữ liệu, FWHM 4,31 px, tỉ lệ nhiễu/tín hiệu 0,024. Python: khung 2711×2160 px đầy dữ liệu, FWHM 3,71 px, nhiễu 0,017 (thấp hơn khoảng 30%) | Dùng Python có trọng số (n/FWHM²) cho một mục tiêu chụp nhiều đêm. Để Siril maximize cho mosaic (v1.x) |
| Tương phản cục bộ: Gaussian, so với guided filter | Gaussian: lằn bụi rõ nhất nhưng có quầng tối quanh M110. Guided eps 1e-3: quầng nhẹ hơn, nhưng lằn bụi mờ đi khoảng một nửa. Eps 1e-4: gần như mất hiệu ứng | Giữ Gaussian làm mặc định, thêm thanh “Chống quầng” để tự cân |
| Gradient: subsky bậc 1, so với GraXpert AI | Cả hai mất khoảng 12 s. Subsky chỉ trừ một mặt nghiêng. GraXpert trừ thêm một bướu sáng ở giữa phía trên, tức ăn mất một phần quầng ngoài của M31 | Mục tiêu to chiếm khung dùng subsky; mục tiêu nhỏ hoặc gradient phức tạp dùng GraXpert. Luôn cho xem bản đồ nền đã trừ |

Những chỗ phải sửa tay khi làm Orion và M31, app cần tự xử lý:

- Tệp trên SynologyDrive chỉ là placeholder nên phải đọc từ NAS, và lệnh copy cần tự thử lại khi mạng rớt.
- Mỗi khung 16-bit nặng khoảng 50 MB. Chạy lô 120–180 khung, xoá file trung gian ngay sau mỗi bước, giữ đỉnh dung lượng khoảng 20 GB.
- Siril không stack trực tiếp các khung bị xoay, nên phải chạy seqapplyreg trước.
- Cosmic Clarity bị treo vì dòng tiến trình `\r`, nên phải dùng bản đã vá.
- Lệnh set16bits được lưu vào cấu hình, nên StarNet xuất ra 16-bit và bước hoàn thiện đọc sai thang. App phải luôn ép 32-bit.
- Nền trời AI hay bị đỏ. Cách sửa: chỉ tăng chroma trong mask tinh vân, trung hoà màu theo từng dải sáng rồi phủ tông lạnh.
- Vignetting, vết bụi và mép stack được xử lý bằng tách nền theo ô, sửa bụi và crop tự động có giữ mục tiêu.
- M31 cần 5 vòng render mới ưng, nên app cần preset, thanh trượt và preview nhanh.

## Kiến trúc

*Diagram: Giao diện chỉ gọi engine; công cụ ngoài nằm sau adapter nên thay được (kiến trúc · 5 lớp)*

Mỗi công cụ ngoài nằm sau một adapter riêng. Khi Siril hay Cosmic Clarity đổi phiên bản thì chỉ phải sửa adapter đó. Mọi tệp trung gian nằm trong thư mục dự án, nên đóng app rồi mở lại vẫn chạy tiếp được.

## Pipeline tự động

*Diagram: Bạn chỉ cần có mặt ở bước cuối; các nhánh khác app tự chọn (pipeline · 3 chặng, 3 nhánh tự chọn)*

App chỉ dừng lại chờ bạn ở bước Hoàn thiện. Các nhánh còn lại được quyết theo metadata và số đo: nguồn dữ liệu, số lô, cỡ mục tiêu so với khung. Chỉ khi thiếu catalog Gaia, app mới hỏi trước khi tải. Trước khi chạy, bước Nhập cũng đo tốc độ đọc nguồn: lần thử M42, NAS qua Tailscale relay chỉ đạt dưới 1 MB/s rồi rớt hẳn.

## Roadmap

*Diagram: Dùng được sau 3 tuần, v1.0 sau khoảng 6 tuần; qua cổng mới đi tiếp (roadmap · 5 giai đoạn, 4 cổng)*

Mỗi cổng là một bài kiểm tra chạy trên dữ liệu thật đã xử lý; chưa qua cổng thì chưa sang giai đoạn sau. Thời gian là ước lượng, tính từ ngày bắt đầu build. v1.x chưa cam kết, thứ tự các mục trong đó do bạn chọn sau v1.0.

## Nguyên tắc UI/UX

Mặc định chỉ cần một chạm, nhưng mọi bước vẫn mở ra được. Phần mềm hiện có lệch hẳn về một phía: app của Seestar và Dwarf thì đơn giản nhưng ít quyền chỉnh, còn PixInsight và Siril thì đủ quyền chỉnh nhưng bị chê là khó học.

1. **Đi theo bước, nhưng có nút “Chạy tất cả”.** Astro Pixel Processor dùng các tab đánh số theo đúng thứ tự xử lý, và đa số thiết lập để nguyên là được. App này giữ thanh bước nhưng chạy thẳng tới màn Hoàn thiện.
2. **Hai chế độ: Tự động và Chi tiết.** Chế độ Tự động chỉ hiện preset và 5–6 thanh trượt. Chế độ Chi tiết mở hết tham số Siril và tham số hoàn thiện.
3. **Tự nhóm khung theo metadata,** giống tính năng grouping keywords của WBPP: theo đêm, phơi sáng, gain, filter. Người dùng chỉ cần xác nhận.
4. **Preview nhanh.** Chỉnh trên ảnh thu nhỏ khoảng 1500 px, mỗi thanh trượt cập nhật dưới 1 giây. Khi xuất mới render độ phân giải đầy đủ, và các tham số theo pixel được nhân tỉ lệ tương ứng.
5. **Luôn cho thấy cái bị lấy đi:** so sánh trước/sau, bản đồ nền đã trừ, mask tinh vân, các khung bị loại.
6. **Không phá ảnh gốc.** Mỗi bước lưu cache. Đổi thanh trượt ở bước Hoàn thiện không phải chạy lại stack hay AI. Lỗi ở bước nào thì chạy lại từ bước đó.
7. **Báo trước khi tốn tài nguyên:** dung lượng đĩa, thời gian ước tính, catalog Gaia còn thiếu (ghi rõ tên tệp, nguồn, dung lượng, và hỏi trước khi tải).
8. **Giao diện tiếng Việt, tông tối.** Lỗi viết bằng lời thường kèm cách sửa, ví dụ “NAS mất kết nối, đang thử lại 3/8”.

## Màn hình và luồng người dùng

Với thiết lập mặc định, một ảnh hoàn chỉnh chỉ cần khoảng 5 cú bấm: Dự án mới, kéo thư mục vào, Chạy tất cả, chỉnh vài thanh trượt, Xuất. Bố cục cố định gồm thanh bước bên trái, vùng xem ảnh ở giữa, bảng điều khiển bên phải và log thu gọn ở dưới.

| # | Màn hình | Người dùng làm gì | App tự làm |
| --- | --- | --- | --- |
| 1 | Dự án | Mở dự án cũ, hoặc kéo thư mục vào để tạo dự án mới | Hiện ảnh thu nhỏ của bản xuất cuối và trạng thái từng bước |
| 2 | Nhập & kiểm dữ liệu | Xác nhận nguồn dữ liệu và các nhóm khung | Nhận diện Dwarf (đọc shotsInfo.json) hoặc DSLR. Nhóm khung theo đêm. Tự chọn dark và flat (ir\_1 cho filter Astro). Ước tính dung lượng và thời gian |
| 3 | QC khung | Bật hoặc tắt từng khung | Vẽ lưới ảnh thu nhỏ và biểu đồ FWHM, số sao, độ sáng nền theo thời gian. Tự loại khung có mây, vệt sáng hay lỗi sọc |
| 4 | Chạy | Theo dõi, tạm dừng hoặc tiếp tục | Hiện tiến trình theo từng bước và thời gian còn lại. Chạy nền, có thể thu nhỏ xuống khay hệ thống |
| 5 | Màu & nền | Chọn subsky hay GraXpert nếu muốn đổi | Hiện kết quả plate solve, chất lượng SPCC (số sao, σ) và bản đồ nền đã trừ |
| 6 | Hoàn thiện | Chọn preset, kéo thanh trượt, so sánh trước/sau, phóng 100% | Render preview trong dưới 1 giây và lưu lịch sử chỉnh |
| 7 | Xuất | Chọn định dạng và tên tệp | Xuất TIF 16-bit, JPG và ảnh crop 100%, rồi mở thư mục chứa |

Các thanh trượt ở màn Hoàn thiện. Giá trị mặc định lấy từ bản cuối đã duyệt của Orion và M31:

| Thanh trượt | Preset Tinh vân | Preset Thiên hà | Chế độ |
| --- | --- | --- | --- |
| Độ sáng đối tượng | 0,25 | 0,32 | Tự động |
| Độ sáng nền trời | 0,17 | 0,17 | Tự động |
| Tông nền (R,G,B) | 1,04 / 0,97 / 1,18 | 1,04 / 0,97 / 1,18 | Tự động |
| Độ bão hoà trong mask | 1,9 | 3,2 | Tự động |
| Giữ sao nhỏ | 30% | 30% | Tự động |
| Co kích thước sao | 0,9 | 0,9 | Tự động |
| Tương phản cục bộ | 0 | 1,0 (σ 20) | Chi tiết |
| Nén lõi sáng (HDR) | 0 | 0,5 | Chi tiết |
| Chống quầng | 0 | 0 | Chi tiết |
| Trung hoà màu thiên hà | — | 0,7 | Chi tiết |
| Mask: độ mềm / độ cứng | mặc định | 30 / 2,5 | Chi tiết |
| Làm phẳng nền (vignetting) | bật | tắt | Chi tiết |

Phác thảo màn Hoàn thiện:

*Diagram: Màn Hoàn thiện: ảnh ở giữa, preset và 6 thanh trượt bên phải (wireframe · màn Hoàn thiện)*

Kéo đường chia dọc để so trước và sau. Mỗi lần kéo thanh trượt, app chỉ chạy lại phần hoàn thiện trên ảnh 1500 px; stack và AI đều lấy từ cache.

## Rủi ro và câu hỏi cần chốt

Rủi ro lớn nhất là phụ thuộc vào công cụ ngoài. Vì vậy mỗi công cụ được bọc trong một lớp adapter riêng để có thể thay thế.

| Rủi ro | Ảnh hưởng | Cách xử lý |
| --- | --- | --- |
| Cosmic Clarity bản độc lập có tin đã ngừng và gộp vào Seti Astro Suite Pro (nguồn thứ ba, chưa kiểm chứng) | Không có bản vá lỗi hay model mới | Dùng adapter, giữ bản đã vá. GraXpert deconv làm phương án dự phòng |
| Máy chỉ có iGPU Intel | Các bước AI mất khoảng 11 phút cho mỗi ảnh | Chạy nền, cache kết quả, chỉ chạy lại khi đổi tham số AI |
| Siril đổi cú pháp lệnh giữa các bản | Pipeline hỏng sau khi nâng cấp | Khoá phiên bản 1.4.x, có bộ test chạy lại Orion và M31 |
| Preview trên ảnh nhỏ lệch so với bản xuất đầy đủ | Chỉnh xong xuất ra khác ý | Nhân các tham số theo pixel bằng tỉ lệ thu nhỏ, có nút xem 100% một vùng |
| NAS hoặc ổ đĩa đầy giữa chừng | Mất công chạy | Kiểm dung lượng trước khi chạy, tự thử lại, chạy tiếp theo từng lô |
| Gu thẩm mỹ thay đổi | Preset cũ không còn hợp | Cho lưu preset riêng, lưu lịch sử chỉnh trong mỗi dự án |

Câu hỏi cần chốt trước khi build:

- [ ] Tên app là gì?
- [ ] Chỉ cần Windows, hay cần chạy được trên máy khác?
- [ ] Có cần xuất PSD nhiều lớp để chỉnh tiếp trong Photoshop không?
- [ ] Sau v1.0 ưu tiên cái nào trước: mosaic, drizzle cho DSLR, hay chế độ phong cảnh Milky Way?

## Tính năng chủ dự án yêu cầu thêm (2026-12-18)

Thứ tự đã chốt: **3 → 1**, còn 2 làm sau. Tính năng 3 là lõi chung, pano dùng lại nó.

| # | Tính năng | Hướng làm | Trạng thái |
| --- | --- | --- | --- |
| 3 | Khớp từng pixel mọi stack, từ mọi máy, mọi đêm, miễn plate solve được | Chiếu mọi stack lên một lưới theo WCS (có méo SIP). Độ sáng và màu cân theo sao chung, chênh lệch nền khớp trên vùng trời trống. Trọng số theo nhiễu và độ nét tính bằng giây cung | Đã gộp vào main (2026-12-18). Trang Nhập: Mở ảnh chọn nhiều FITS |
| 1 | Pano vòng cung Milky Way 2–3 tầng | Plate solve phần trời từng tấm. Lớp trời chiếu theo toạ độ sao, lớp mặt đất xoay theo hiệu giờ chụp, rồi hoà ở đường chân trời. **Không dùng GPS** | Đang làm trên nhánh `feature/pano`. Đã có bộ RAW thật (Z 8, 14 mm, 2 lượt × 7 tấm). Siril không giải được khung 14 mm nên tự viết bộ định vị góc rộng (`widesolve.py`): 14/14 tấm. Ghép thử chạy |
| 2 | Tách vùng Ha / RGB / nền trời để chỉnh riêng | Ha = phần đỏ dư so với màu sao trong chính ảnh (thiên hà: so với màu ánh sáng xung quanh). RGB = phần còn lại của đối tượng. Nền = phần còn lại. Mỗi lớp có thanh chỉnh và chế độ xem riêng | Đã gộp vào main (2026-12-18). Trang Hoàn thiện: Xem lớp và nhóm "Ha và RGB" |

## Nguồn

Nguồn dưới đây lấy từ kết quả tìm kiếm, chưa đọc toàn văn. Các số đo thử nghiệm là do chạy trực tiếp trên máy này.

- [Siril: tutorial mosaic](https://siril.org/tutorials/mosaics/)
- [Siril 1.4.0 release notes](https://siril.org/download/2025-12-05-siril-1-4-0/)
- [Gaia catalog cho Siril (Zenodo)](https://zenodo.org/records/18331672)
- [Seestar: Deep Sky Stack](https://www.seestar.com/blogs/tutorial/deep-sky-stack)
- [Seestar: AI Enhance](https://www.seestar.com/blogs/seestar-guide/seestar-ai-enhance)
- [Sky at Night: đánh giá Astro Pixel Processor](https://www.skyatnightmagazine.com/reviews/software/astro-pixel-processor-deep-sky-processing-program)
- [AstroBin: grouping keywords trong WBPP](https://app.astrobin.com/groups/12715/keyword-grouping-on-wbpp)
- [Sáu cải tiến của WBPP 2.0](https://astroworldcreations.squarespace.com/blog/six-most-important-improvements-in-wbpp-20)
- [Space.com: đánh giá Siril](https://www.space.com/stargazing/skywatching-kit/siril-astrophotography-software-review)
- [AstroBin: 20 năm PixInsight](https://app.astrobin.com/forum/topic/259318/pleiades-astrophoto-pixinsight/almost-20-years-of-pixinsight-what-is-there-to-celebrate)
