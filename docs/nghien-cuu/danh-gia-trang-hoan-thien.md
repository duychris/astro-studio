# Đánh giá trang Hoàn thiện (chỉnh ảnh), bản máy tính

Claude, 01/01/2027, nhánh `fix/a73-mod`. Chủ dự án nhờ: xem lại các thanh có tác dụng thật không, "Highlights gần như không hoạt động", "Shadows nâng mạnh quá gây mù", thiếu Dehaze, và các vấn đề khác.

Cách làm: kéo từng thanh trên dự án thật (bộ Sony A7 III mod), đo số ảnh ra; chụp cửa sổ thật; đối chiếu Human Interface Guidelines của Apple (dẫn tên trang, câu chữ là diễn lại, chưa đối chiếu từng chữ với trang hiện hành).

**Kết luận:** bố cục theo lớp (Ảnh, Ha, RGB, Nền, Sao, Vật) là điểm mạnh, nên giữ. Vấn đề nặng nhất nằm ở tác dụng của thanh, sau đó là cột quá dài. Không có lỗi mức Critical.

## High

| Vấn đề | Đo được | Xử lý | Ở đâu |
|---|---|---|---|
| "Vùng sáng" gần như không chạy | Deep-sky: chỉ đụng từ mức 0,35 trở lên và làm sao xám đi. Ngân Hà: kéo −100, mức 102 vẫn 102, 128 còn 123 (thang 255) | ĐÃ SỬA. Tính theo ánh sáng xung quanh, bỏ sao ra. Ngân Hà nay 102 còn 88, 128 còn 95 | `astrostudio/tone.py` (`curve`, `night_curve`) |
| "Vùng tối" gây mù | Ngân Hà: kéo +100, nền trời 51 lên 94. Nền trời lên cùng vùng cần nâng | ĐÃ SỬA. Mức trời giữ nguyên (51), chỉ đất và phần mờ lên | như trên |
| Thiếu "Khử mù" | Không có thanh nào bỏ lớp sáng phủ đều | ĐÃ THÊM: deep-sky, Ngân Hà, pano, vệt sao. Timelapse không có, vì đo lại từng khung dễ nhấp nháy | `astrostudio/tone.py` (`dehaze`) |
| Cột chỉnh quá dài | Lớp Ảnh, Nâng cao: 1523 px, phải cuộn gần hai màn hình | ĐÃ SỬA: gập được từng nhóm, còn 578 px khi gập bốn nhóm. App nhớ nhóm đã gập, nhóm gập có chỉnh thì có dấu chấm. `disclosure-controls` | `astrostudio/gui/common.py:109`, `gui/pages/finish.py:1414` |

## Medium

| Vấn đề | Xử lý | Ở đâu |
|---|---|---|
| Thanh bị mờ mà không nói vì sao | ĐÃ SỬA: rê chuột vào thì nói phải kéo thanh nào trước. `feedback` | `gui/widgets.py:1196`, `gui/pages/finish.py:1346` |
| Nền còn loang màu mà trang này không nói, người dùng loay hoay với thanh màu | ĐÃ SỬA: một câu nhắc và nút sang trang Màu & nền | `gui/pages/finish.py:974` |
| Viền tím quanh sao không có cách bỏ | ĐÃ THÊM thanh "Khử viền tím" | `gui/pages/finish.py:78` |
| Đường của thanh trượt hơi chìm: #555555 trên #1F1F1F là 2,2:1, mốc cho phần không phải chữ là 3:1. Tay nắm trắng thì rõ | CHƯA SỬA, cần chủ dự án đồng ý vì đổi màu chung cả app. Đề xuất #6E6E6E (3,2:1) | `gui/theme.py`, khoá `track` |

## Low

| Vấn đề | Xử lý | Ở đâu |
|---|---|---|
| Hai câu cùng nói "bản thu nhỏ" ở hai chỗ | ĐÃ SỬA: còn một câu cạnh nút Lưu và xuất | `gui/pages/finish.py:1636` |
| Mỗi thanh cao khoảng 61 px vì tên và thanh nằm hai dòng | Để nguyên: tên tiếng Việt dài, xếp một dòng thì thanh chỉ còn nửa chiều rộng. Gập nhóm đã giải quyết phần dài | `gui/widgets.py:1111` |

## Nên giữ

- Bấm đâu trên thanh thì tay nắm nhảy tới đó và bám theo, gần mức gốc thì tự bắt.
- Số cạnh thanh gõ được; chữ phụ #8F8F8F trên nền đạt 5,1:1.
- Một màu nhấn duy nhất, chỉ dùng cho mục đang chọn và "Lưu và xuất".
- Thanh ở 0 là ảnh không đổi, nút Trước / sau ngay dưới ảnh.
