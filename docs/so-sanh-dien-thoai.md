# So bản máy tính với bản điện thoại

Rà 2026-12-29 (Claude) bằng cách đọc nút, thanh trượt của từng màn ở hai bên rồi tra trong mã. Bản điện thoại là Android và iPhone, chung một giao diện.
Luật của chủ dự án: một thay đổi thì Windows, Mac (Intel, ARM), Linux, Android, iOS đều nhận, trừ thứ không chuyển được. Sửa bên nào thì sửa bảng này.

## Vừa thêm vào bản máy tính (nhánh `feat/ngang-mobile`)

| Tính năng | Ở đâu |
|---|---|
| Mặt nạ Ngân Hà và Ha theo bản đồ trời | Tự chạy ở dự án mới |
| Gỡ nền "Giữ bụi" | Màu & nền |
| Mask vật thể nhận bụi mờ, độ mềm mép, "Xem mask" | Hoàn thiện, lớp Nền |
| Timelapse: bỏ khung bằng tay | Hoàn thiện |
| Timelapse: gỡ luồng đèn chiếu lên trời | Hoàn thiện, "Bỏ đèn rọi vào cảnh" |
| Ghép deep-sky khi các tấm lệch, xoay | Tự chạy ở dự án mới |
| Thanh thông tin, tên vật thể trên ảnh JPG | Xuất ảnh |
| Biểu tượng mới | Cả app |

## Điện thoại có, máy tính còn thiếu

| Tính năng | Ghi chú |
|---|---|
| Xoay, lật ảnh | Máy tính chỉ có cắt khung |
| Hiện tên vật thể ngay lúc chỉnh | Máy tính mới có ở trang Xuất ảnh |
| Sửa vùng Ngân Hà, vùng tinh vân bằng cọ | Máy tính chỉ sửa được vùng đất và từng vật |
| Thanh mức cho khử nhiễu, làm nét sao, làm nét tinh vân | Máy tính chạy một mức cố định |
| Xoá vết bằng cọ (vệt dài) | Máy tính xoá theo vòng tròn |
| Phim HEVC, 12 hình mỗi giây | Máy tính có H.264, 24 đến 60 hình |
| Đường cong mẫu: S nhẹ, vừa, mạnh | |
| Cắt đều các mép bằng một thanh | |
| Trời mẫu để dùng thử | |

## Máy tính có, điện thoại còn thiếu

| Tính năng | Ghi chú |
|---|---|
| Thanh "Khử mù" (2026-12-31) | `tone.dehaze`: bỏ lớp sáng phủ đều lên ảnh. Điện thoại: có ở nhánh `feat/thanh-moi-a73`, chưa thử trên máy |
| "Vùng sáng", "Vùng tối" theo ánh sáng quanh điểm, deep-sky (2026-12-31) | `tone.local`. Điện thoại: có ở nhánh `feat/thanh-moi-a73`, chưa thử trên máy |
| "Vùng sáng", "Vùng tối" theo ánh sáng quanh điểm, Ngân Hà và pano (2027-01-01) | `tone.night`. Điện thoại: có ở nhánh `feat/thanh-moi-a73` (179db43), chưa gộp, chưa chạy trên máy |
| Ghép khi có tường, cây bị đèn rọi lọt vào góc khung (2027-01-01) | `ownstack.level_out(wall=True)`. Điện thoại: có ở nhánh `feat/thanh-moi-a73`, chưa gộp |
| Để riêng ảnh của máy khác cỡ cảm biến khi nhập (2027-01-01) | `scan.other_size`. Điện thoại: lúc ghép lấy cỡ khung của số đông, bỏ qua tấm khác cỡ (nhánh `feat/thanh-moi-a73`, a92c703) |
| Gỡ nền Tự động nhận ra quầng sáng ở góc (2027-01-01) | `background._corner_glow`. Điện thoại: `corner_glow` trong `Core/clean.cpp`, nhánh `feat/thanh-moi-a73`, chưa chạy trên máy thật |
| Gỡ nền Tự động gỡ ánh đèn hắt cạnh mái nhà (2027-01-01) | `background._lamp_glow`. Điện thoại: `lamp_glow` trong `Core/clean.cpp`, nhánh `feat/thanh-moi-a73`, chưa chạy trên máy thật |
| Tường, cây che một bên không bị tính là tối góc (2027-01-01) | `milkyway._one_sided`, khoá `walls`. Điện thoại: `one_sided` trong `Core/clean.cpp`, nhánh `feat/thanh-moi-a73`, chưa chạy trên máy thật |
| Pano: định vị tấm chụp vào vùng ít sao sáng (2027-01-01) | `panosolve._solve_known`, khoá `faint`. Điện thoại không cần: ghép bằng cách so sao giữa các tấm với nhau (`solve_views` trong `Core/pano.cpp`), không tra danh mục sao sáng |
| Tách sao cạnh tường, mái nhà bị đèn rọi (2027-01-01) | `starless.on_even`, khoá `even`. Điện thoại không cần: mỗi sao tự đo bán kính, không học hình sao chung (`astro_starless` trong `Core/edit.cpp`). Đã cho lõi điện thoại chạy đúng ba ô ảnh Orion 28/11 hỏng trên máy tính: không lem, không sót sao |
| Báo hết bộ nhớ bằng lời thường (2027-01-01) | `gui/common._plain_error`. Điện thoại đã có sẵn (`App.kt`, `lastEnd`) |
| Thanh "Khử viền tím" cho sao (2026-12-31) | `tone.defringe`: bỏ phần đỏ và lam cùng cao hơn lục ở lớp sao. Điện thoại: có cho deep-sky, Ngân Hà và pano ở nhánh `feat/thanh-moi-a73`, chưa chạy trên máy ảo |
| Cắt rìa theo số tấm phủ thật (2026-12-31) | `frames.count_cover`. Điện thoại không cần: không cắt ảnh ghép của mình theo độ nhiễu nên không có lỗi mất nửa khung; ảnh ghép từ app khác thì cắt nhiều nhất 8 % mỗi cạnh (`froth`) |
| Nhắc khi nền còn loang màu (2026-12-31) | `background.uneven`, `presets.sky_uneven`. Điện thoại: `sky_left` trong `Core/clean.cpp`, nhắc ở nhóm Nền trời và bảng Xử lý, nhánh `feat/thanh-moi-a73`, chưa chạy trên máy thật |
| Gập nhóm thanh ở trang chỉnh (2026-12-31) | Điện thoại chia thanh theo thẻ nên có thể không cần |
| Logo app trên thanh thông tin | Chủ dự án đổi 2026-12-29: máy tính dùng `gui/logo.png`. Bản điện thoại (`Plaque.kt`) còn vẽ ngôi sao bốn cánh, phải đổi theo |
| "Giữ bụi" gỡ tối góc theo từng màu | Điện thoại đã có từ 2026-12-31 (`sky_low` ở `Core/clean.cpp`, đã vào `main`) |
| Deep-sky giữ bụi, màu quầng sao, nền sáng 56/255 (`keep_light`) | Điện thoại đã có từ 2026-12-31 (`main` của repo `astro-studio-ipad`). Khác bản máy tính: app chừa gấp 3 độ tản của trời thay vì 6, nên tương phản cao hơn; sao nhỏ không bị làm mờ |
| Tiếng Anh | Điện thoại chỉ có tiếng Việt |
| Dark, flat, bias | |
| Nhiều bộ lọc, máy đơn sắc | |
| Tên vật thể không hiện đè lên đất | Điện thoại có thể ghi tên vật nằm sau núi |
| Chất lượng JPG, cỡ JPG web tuỳ chọn | Điện thoại cố định chất lượng 95, hai cỡ |
| Lưu ảnh đã ghép chưa chỉnh (FITS, TIF) | |
| Lớp cho Photoshop của pano | |
| Phim: giữ chuỗi ảnh đã chỉnh | |
| Bốn kiểu ảnh Ngân Hà (Màu thật, Xám đá, Xanh lam, Ấm) | |
| Pano: chọn tấm cho từng chỗ, tô phần muốn giữ; cân màu giữa các tấm | |
| Bảng từng khung khi ghép: lệch, cỡ sao, trọng số | |
| Soi từng tấm lúc nhập: ít sao vì mây, mất nét, sao kéo vệt, file hỏng, chụp khác thông số (2027-01-01) | `framecheck.judge`. Điện thoại: `astro_weak` trong `Core/spoilt.cpp`, chỉ với deep-sky, nhánh `feat/thanh-moi-a73`, chưa chạy trên máy. Còn thiếu: ảnh nhỏ từng tấm để tự chọn |

## Cố ý khác

| Khác nhau | Lý do |
|---|---|
| Gói trọn đời chỉ có trên điện thoại | Chủ dự án chốt 2026-12-29: máy tính miễn phí |
| Thông báo khi chạy nền, nút Chia sẻ, thư viện ảnh | Chỉ hệ điện thoại có |
| Khoanh vật bằng AI (SAM) chỉ trên máy tính | Model 117 MB, cần nhiều bộ nhớ |
| Nhật ký, kiểm tra công cụ, tự cập nhật | Điện thoại cập nhật qua cửa hàng, không có công cụ ngoài |
| Giữ khung cỡ 4K khi làm timelapse | Để điện thoại đủ bộ nhớ; máy tính giữ cỡ gốc |
| Chọn mức đủ hay ít thanh (Cơ bản, Nâng cao) chỉ trên máy tính | Điện thoại chia thanh theo nhóm |
