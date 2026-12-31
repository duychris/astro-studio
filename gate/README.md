# Gate — kiểm ảnh đã duyệt không bị đổi

`run_gate.py` chạy lại bước hoàn thiện của M31 và Orion rồi so với bản đã duyệt. M31 phải khớp từng pixel, Orion lệch tối đa 2/65535.
`--full` chạy cả chuỗi M31 từ 4 stack. Ảnh duyệt làm bằng Cosmic Clarity và StarNet2, app đã bỏ (2026-12-22), nên chỉ đòi gần giống (PSNR trên 30 dB).

`gate/data/` (khoảng 1,2 GB) chỉ nằm trên PC Windows của chủ dự án, không lên git:

```
data/m31/      a04_dn.fits  starless_a04_dn.fits  stack_b1..b4.fits
data/orion/    s04_dn.fit   starless_s04_dn.fit
data/approved/ M31_16bit.tif  Orion_16bit.tif
data/raw-mau/  <hãng>/<file RAW mẫu>, tải từ mạng, xoá được: xem memory/raw-mau-cac-hang.md
```

Đừng xoá thư mục này: đó là bản chuẩn duy nhất. Không có nó thì gate chỉ kiểm phần luật.

| File | Dùng để |
|---|---|
| `m31_fast.json`, `orion.json`, `m31_full.json` | Chuỗi bước đã duyệt, `run_gate.py` dùng |
| `dwarf_smoke.json`, `m42_astro.json` | Thử stack Dwarf 3 từ frame gốc (cần file trong Synology Drive, phải tải về trước) |
| `components_synthetic.py` | Kiểm tách Ha / RGB trên ảnh giả lập: tìm đúng Ha, không lấy tinh vân phản xạ, giữ sao và nền. `run_gate.py` gọi trong phần luật |
| `wcs_synthetic.py` | Kiểm ghép theo plate solve trên hai "máy" giả lập (khác tỉ lệ, xoay, lật, méo). Không cần dữ liệu; `run_gate.py` gọi trong phần luật |
| `mosaic_synthetic.py` | Kiểm nhận diện và ghép mosaic trên trời giả lập. Không cần dữ liệu; `run_gate.py` gọi trong phần luật |
| `gui_mosaic.py` | Trang Nhập ảnh với một thư mục nhiều ô và các stack có sẵn: app tự nhận, chụp màn hình (offscreen) |
| `badframes_synthetic.py` | Kiểm bước tìm ảnh bị ánh sáng lạ trên nền trời giả lập. Không cần dữ liệu; `run_gate.py` gọi trong phần luật |
| `framecheck_synthetic.py` | Kiểm phép soi từng tấm trước khi ghép (mây, mất nét, rung, đèn, khác thông số, file cụt, sương trôi không bị báo oan) và phép nhận máy bị lệch giữa lượt (đất trôi trên tracker không bị báo oan) trên sao và đất giả lập. Không cần dữ liệu; `run_gate.py` gọi trong phần luật |
| `gui_badframes.py` | Ảnh nghi hỏng ở trang Nhập ảnh (ảnh máy ảnh: lưới ảnh; Seestar: danh sách trên trang) và Kiểm tra khung, chụp màn hình (offscreen) |
| `gui_stackfile.py <dự án> <thư mục mới>` | Nút xuất ảnh đã ghép ở trang Chạy, trên bản thay thế của dự án (thêm `window` để mở cửa sổ thật) |
| `star_removal.py` | Đo tách sao tự viết trên năm cảnh sao giả, khoảng 2 phút. Chạy khi sửa `starless.py` |
| `gui_older.py <dự án cũ> <thư mục mới>` | Dự án làm bằng Cosmic Clarity, StarNet2: lời báo và nút đổi sang cách của app, rồi chạy tới ảnh xuất (thêm `window` để mở cửa sổ thật, `look` để không chạy) |
| `run_parallel.py` | Như `run_gate.py` (không có `--full`) nhưng chạy các phần song song, khoảng 4 phút |
| `robust_synthetic.py` | Đường dẫn có dấu, san nền có viền 0, ghép stack lạ, Dwarf thiếu ảnh hiệu chuẩn, dấu màu của TIF. Gate gọi sẵn |
| `round3_synthetic.py` | Vệt sao chụp dọc, RAW cụt, chạy lại bước ghép, xoá dự án khi đang ghi, xuất lần đầu không ghi đè, xoá bụi. Gate gọi sẵn |
| `speed_synthetic.py` | Khử nhiễu, làm nét, chuẩn bị pano: ảnh ra giống từng bit. Đặt `ASTRO_OLD` là thư mục code cũ thì so với code đó, kèm thời gian. Gate gọi sẵn |
| `gui_round3.py <thư mục ra>` | Công thức chỉnh, Xoá bụi, Báo cháy trên dự án giả tự tạo, chụp màn hình (offscreen) |
| `camera_synthetic.py` | Ảnh bình minh không thành flat, ghép lại đất, `align.npz` không bị giữ, trời không có sao, ảnh xem trước trong RAW (thumbnail, ảnh phụ HDR, máy cầm dọc, JPEG quá nhỏ hoặc bị cắt), mức đen theo từng file, flat không có bias, định vị khi không biết cỡ điểm ảnh (`x9_stars.json`: sao thật của stack 58 tấm). Gate gọi sẵn |
| `raw_preview.py [thư mục] [--only canon] [--csv] [--sheet]` | Mọi file RAW mẫu trong `gate/data/raw-mau`: ảnh xem trước ở "Mở ảnh" và cọ tô đất, so với một ảnh khác của chính file đó (cảnh, chiều, màu), khoảng 2 phút rưỡi. Chạy khi sửa `raw.look`, `camera.embedded_jpeg` hoặc thay LibRaw |
| `raw_black.py [thư mục] [--only canon]` | Cũng các file đó: mức đen mà bước ghép trừ (`camera.raw_black`) có cắt mất vùng tối không, chưa tới 1 phút. Chạy khi sửa `camera.BLACK`, `raw_black` hoặc thay LibRaw |
| `gui_raw_preview.py [thư mục ảnh ra] [tên file …]` | Vài file mẫu đó trong cửa sổ app thật: quét thư mục, tích "Giữ tiền cảnh", tô, rồi "Mở ảnh" |
| `lens_synthetic.py` | Kiểm `lens.py`, vòng quanh sao, ám màu nền trên cảnh giả có đáp án. `run_gate.py` gọi trong phần luật |
| `noise_detail.py` | Đo khử nhiễu và làm nét trên ba cảnh trời giả có đáp án, chưa tới 1 phút. Chạy khi sửa `detail.py` |
| `gui_data.py <thư mục trống>` | Khối tải danh mục sao trong app: mời tải, tiến độ, dừng, tải tiếp, lỗi, xong rồi định vị lại (máy chủ giả, không ra mạng) |
| `update_synthetic.py` | Bản mới của app: chữ ký, so số bản, tệp tải hỏng hoặc bị đổi, trang tải (máy chủ giả, khoá tạo riêng cho bài kiểm). Gate gọi sẵn |
| `gui_update.py <vi\|en> <thư mục ra>` | Khối báo bản mới: tìm thấy, tải, dừng, tải tiếp, tệp hỏng, cài; mục trong menu Trợ giúp, số bản ở hộp Giới thiệu (offscreen, máy chủ giả) |
| `update_installer.py` | Trình cài Inno thật với một app mini: đợi app đóng, thay bản cũ, mở lại đúng dự án. Cần Inno Setup, khoảng nửa phút. Chạy khi sửa `astro-studio.iss` hoặc `updates.py` |
| `portable.py [thư mục] [--image ảnh]` | Kiểm bản standalone với hồ sơ người dùng trống: chỉ dùng file của nó, không có Siril, LibRaw đọc được, cửa sổ mở. `--image` chạy trọn một dự án |
| `trails_synthetic.py [ảnh ra]` | Vệt sao trên khung giả có đáp án (gate gọi sẵn): vệt liền, vệ tinh, điểm nóng, chân trời, kiểu vệt |
| `gui_land.py [thư mục ảnh ra] [vi\|en]` | Ô "Giữ tiền cảnh" và cọ tô ở trang Nhập ảnh, Kiểm tra khung: chưa tô thì không cho chạy, tô, tẩy, hoàn tác, lưu, mở lại |
| `gui_models.py <thư mục ảnh ra> [vi\|en] [model.zip ảnh]` | Danh sách model AI (tải, dừng, tải tiếp, xoá; máy chủ giả) và "Giữ tiền cảnh" tự tô: tích là chạy, sửa bằng cọ không bị ghi đè, rời trang, lỗi. Thêm zip và ảnh thì chạy model thật |
| `seethrough_synthetic.py` | Tách cây khỏi trời trên cảnh vẽ có đáp án, chụp kiểu tripod và tracker: nhận đúng kiểu chụp, kẽ lá là trời, cành và núi mờ là đất, trời xa cây không đổi một bit, thiếu định vị thì về cách cũ. Gate gọi sẵn |
| `curves_synthetic.py` | Đường cong, điểm trung tính, Vùng tối, Vùng trắng, hồ sơ màu của file xuất, Soi loang trên ảnh giả: để thẳng thì giống từng bit. Gate gọi sẵn |
| `gui_screen.py` | Màu ảnh trên màn hình theo hồ sơ của màn hình (hồ sơ giả Display P3, đáp án tự tính); ảnh và file không bị đụng. Mở cửa sổ vài giây |
| `gui_curve.py <vi\|en> <dự án> <thư mục mới>` | Đường cong, histogram, chấm điểm trung tính bằng chuột và phím thật (Deep-sky, Ngân Hà, vệt sao, timelapse); chỉ đọc file lớn của dự án |
| `gui_turn.py <vi\|en> <dự án pano đã căn> <thư mục mới>` | Kéo xoay pano: cảnh phải bám tay, chân trời giữ thẳng, góc nhìn, viền từng tấm, hoàn tác; không đụng dự án |
| `gui_trails.py import\|project\|make …` | Trang của chế độ vệt sao; `make` mở cửa sổ thật, chạy trọn từ RAW tới ảnh xuất |
| `i18n_check.py [dự án] [thư mục ra]` | Tìm chữ chưa có tiếng Anh trong code; thêm dự án thì mở đủ 7 trang ở tiếng Anh, tìm chữ Việt còn sót và nút bị cắt |
| `compare.py a b` | So hai ảnh bất kỳ, in PSNR |
| `gui_next.py <dự án đã xong> <thư mục mới>` | Nút "Tiếp" qua các trang, trên bản thay thế của dự án (thêm `window` để mở cửa sổ thật; thêm dự án khác để xem đường đi) |
| `gui_donate.py <vi\|en> <thư mục ra>` | Nút ủng hộ, thẻ VietQR (đọc lại mã từ ảnh chụp cửa sổ, tài khoản giả), menu Trợ giúp, hộp Giới thiệu; không mở trình duyệt |
| `gui_delete.py <thư mục mới>` | Nút "Xoá dự án" trên các dự án giả tự tạo (thêm `window` để mở cửa sổ thật và thử Thùng rác thật) |
| `sets.py` | Tách bộ ảnh trong một thư mục trên danh sách khung giả: theo máy, tiêu cự, giờ phơi, ISO, giờ chụp, xoay máy; nhận dark từng tấm; pano, chụp bù trừ sáng, timelapse, deep-sky nhiều đêm. Chạy khi sửa `scan.py`, `camera.py` |
| `gui_takes.py`, `gui_newimport.py` | Trang Nhập ảnh: màn chọn lượt chụp, đổi loại Light / Dark, kéo thả, chọn vài tấm, lưới ảnh và số tấm sẽ ghép, máy bị lệch giữa lượt, thêm và bỏ dark, sáu mục tiêu (offscreen, thư mục tạm) |
| `gui_projects.py` | Bảng dự án, chọn, mở, xoá hai kiểu; ảnh hiện ở trang Chạy, phần trăm không tụt, Trước / sau (offscreen, dự án giả) |
| `gui_compare.py` | Căn ảnh gốc lên ảnh kết quả cho nút Trước / sau: xoay, cắt, thu nhỏ, ảnh đã tách sao, pano (trời giả có đáp án) |
| `gui_shots.py <dự án> <thư mục ra>` | Mở app ẩn, chụp cả 7 trang |
| `gui_finish.py <dự án> <thư mục ra>` | Thử thanh trượt |
| `gui_drag.py <dự án> [thanh…] [--framing]` | Kéo thanh trong cửa sổ thật, đếm số hình đổi mỗi giây trước khi nhả tay. Chạy một mình, vì nó đo thời gian |
| `gui_import.py <thư mục RAW> <file.png>` | Thử trang Nhập |
| `gui_progress.py <dự án> <thư mục ra>` | Thử thanh tiến trình; bước khử nhiễu và làm nét của dự án sẽ chạy lại |

Các script `gui_*` cần `$env:PYTHONPATH='.'` và `$env:PYTHONIOENCODING='utf-8'`.
