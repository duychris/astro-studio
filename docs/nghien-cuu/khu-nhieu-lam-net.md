# Tự viết phần khử nhiễu và làm nét

2026-12-22, Claude. **App đã dùng, thay Cosmic Clarity.** Lý do: model Cosmic Clarity chỉ được cấp phép trong SASpro, xem [standalone.md](standalone.md).

- `../../astrostudio/detail.py`: phần tính, chỉ dùng numpy và OpenCV, không AI.
- `../../gate/noise_detail.py`: đo trên trời giả, biết trước ảnh sạch.
- `denoise_sharpen_sheet.py`: chạy ảnh thật cỡ đầy đủ, xuất bảng so sánh. Kết quả ở `Pictures/AstroStudio/thu-khu-nhieu-20261222`.

Không chỉnh theo ảnh Cosmic Clarity; ảnh của nó chỉ đặt cạnh để chủ dự án xem.

## Cách làm

1. Tách ảnh thành độ sáng và hai kênh màu, mỗi kênh thành sáu lớp theo cỡ chi tiết.
2. Đo nhiễu của từng lớp ngay trong ảnh. Phần nào nổi hơn nhiễu bao nhiêu thì giữ bấy nhiêu; lượt hai dùng kết quả lượt một để xét lại.
3. Làm nét: đo hình sao theo ô khoảng 1000 px, gỡ độ nhoè về ngôi sao tròn hẹp hơn (Richardson-Lucy), chạy trên ảnh đã khử nhiễu.

## Bẫy đã gặp

- Trời dày sao bị tưởng là nhiễu. Sao có mặt ở cả ba màu, nhiễu thì không: lấy mức nhiễu của kênh màu làm trần cho kênh độ sáng.
- Giữ lớp mịn mà bỏ lớp thô của một ngôi sao thì sinh viền tối. Phải giữ sao ở mọi lớp nó chạm tới (`star_places`).
- Làm nét cả sao mờ thì sao li ti nổi lên, trái gu chủ dự án. `soft` chặn việc này.
- Sao cháy không có hình như sao thường nên bị viền mảnh: không cho tối quá 45 % ánh sáng cũ.
- Lõi sao chỉ được nhận phần ánh sáng mà rìa sao nhả ra, nếu không sao sáng thêm tới 18 %.

## Số đo (trời giả, mức mạnh)

| Cảnh | Nhiễu nền (lần) | Nhiễu loang 8-16 px | Chi tiết tinh vân còn | Cỡ sao | Ánh sáng sao giữ |
|---|---|---|---|---|---|
| ít sao, ít nhiễu | 0,63 → 0,23 | 0,101 → 0,057 | 100 % | 2,78 → 2,33 px | 92 % |
| ít sao, nhiều nhiễu | 0,64 → 0,20 | 0,101 → 0,045 | 80 % | 2,87 → 2,45 px | 93 % |
| dày sao | 0,65 → 0,23 | 0,108 → 0,070 | 77 % | 2,73 → 2,13 px | 91 % |

Ảnh 24 MP (M42_D600): khử nhiễu 53-74 giây, làm nét 19-21 giây, lúc máy có việc khác chạy cùng.

## Lượt hai (cùng ngày): chủ dự án chọn mức mạnh (số 4)

- Hạt dạng "giun" gần chân trời ở D4: hết. Nguyên nhân: một tỉ lệ nhiễu cho cả ảnh, đo ở đất tối, quá thấp cho trời sáng. Nay đo theo từng mức sáng.
- Làm nét tinh vân chuyển ra sau bước tách sao (`sharpen_nebula`): cộng cùng một phần sáng vào ảnh đủ sao và ảnh không sao, nên sao không đổi.
- Bẫy: làm nét đẩy lõi sao cháy lên 1,07 (quá mức trắng của ảnh), bước tách sao nhận sao cháy theo mức đó nên bỏ sót, ảnh cuối có vòng quanh sao.
  Nay chặn ở mức trắng của ảnh vào.
- `denoise_sharpen_final.py` chạy tới ảnh hoàn thiện bằng đúng thông số của dự án; ảnh ở `thu-khu-nhieu-20261222/hoan-thien`.

- Bẫy: sát M42 các lớp thô bị lõm, sinh mảng tối ngoài mép tinh vân. Nay không chỗ nào tối hơn chỗ tối nhất gần đó (`M42_D600_4_moi_v2.jpg`).
- Cùng ngày chủ dự án bảo bỏ StarNet2 và Cosmic Clarity khỏi app: bản này thành `astrostudio/detail.py`. Thứ tự trong app: khử nhiễu, làm nét, tách sao,
  làm nét tinh vân. Viền trống (mosaic) được lấp bằng mức trời lúc tính rồi trả về 0; ảnh xám không dùng phép so nhiễu màu.

## Còn kém, chưa làm

- Nền trời M42 gợn hơn Cosmic Clarity một chút, kéo sáng 1,6 lần mới thấy.

- Nhiều sao li ti hơn Cosmic Clarity một chút ở vùng dày sao, vài sao mờ ngả xanh ngọc.
- D600: một sao nhoè (bên phải đám sao, cạnh vùng bụi nhỏ) bị coi là tinh vân nên còn quầng mờ.
- M31 (`M31_so-sanh.jpg`): góc ảnh ít tấm chồng lốm đốm hơn bản đã duyệt, vân bụi ngoài rìa mịn hơn, sao và lõi ngang nhau.
- Bước tách sao chạy lâu hơn với ảnh mới (D600: 151-172 giây so với 111 giây, đo lúc máy chạy nhiều việc).
