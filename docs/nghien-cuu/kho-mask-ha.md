# Kho mask Ha tự vẽ, thay bản đồ Hα của Finkbeiner

2026-12-31, Claude, nhánh `feat/kho-mask-ha`. Bản thử: dự án mới tạo trên nhánh này dùng mask mới (`plates: 2`), dự án cũ giữ nguyên. Chưa gộp.

## Vì sao

`skyplates.bin` có một lớp Hα thu nhỏ từ bản đồ Finkbeiner 2003, và tệp này đi kèm bộ cài. Bản đồ đó ghép từ WHAM, VTSS và SHASSA.
[SHASSA](https://amundsen.swarthmore.edu/ack.html) thuộc bản quyền Las Cumbres Observatory: khoa học và giáo dục được dùng tự do,
dùng thương mại phải xin phép. Bản điện thoại có bán, còn GPL cho người khác bán lại bản máy tính.

Mask cắt ra từ bản đồ đó vẫn là sản phẩm làm lại từ dữ liệu SHASSA. Muốn khỏi xin phép thì mask phải vẽ từ nguồn khác.
Lớp bụi (Schlegel, Finkbeiner & Davis 1998) không dùng SHASSA, trang NASA không ghi hạn chế nào; bản thử này không đụng tới nó.

## Luật khi sửa bảng

- Chỉ vẽ từ vị trí, kích thước trong danh mục tinh vân và từ ảnh của chủ dự án.
- **Không** nhìn, đồ lại hay đo từ bản đồ Hα nào: Finkbeiner, SHASSA, và cả Planck (kho của ESA là CC BY-NC 3.0 IGO, cấm thương mại).
- Bản đồ cũ chỉ dùng để so kết quả, không dùng để chỉnh hình. Ngoại lệ phải nói rõ: vài con số của lớp nền (`spread()`: 90, mũ 3, 12, và mức trần 300)
  được chọn bằng cách so mask cuối của ba ảnh thật với bản đồ cũ. Hình dạng lớp nền thì đến từ bụi và sao, không từ bản đồ đó.

## Cách làm

- `astrostudio/data/hydrogen.tsv`: 89 hình (đĩa, vòng, cung) cho các tinh vân lớn, là chữ nên đọc và sửa được. Kích thước là số làm tròn.
  Tên có đuôi `glow` là quầng mờ: vẽ theo ánh đỏ đo được trên ảnh Orion D600 của chủ dự án, chỉ dùng cho lớp nền.
- `astrostudio/hydrogen.py`, hai lớp gộp lại trong `guide()`:
  - `plate()`: lớp nền phủ cả bầu trời, thay chỗ bản đồ Hα trong `skyplates.guide()`. Gồm các hình đã vẽ cộng `spread()`, là phần Ha mỏng dọc Ngân Hà
    tính từ lớp bụi và lớp sao (khí phát sáng ở nơi có sao trẻ và bụi).
  - `find()`: kiểm **từng tinh vân** với vùng trời sát quanh nó. Được nhận khi ánh đỏ lấp đúng hình hơn hẳn lúc dời hình sang bên cạnh,
    và ánh đó ngả hồng (hydro có cả lam; ánh sao sau bụi thì hụt lam).
  - Không đám nào hiện ra thì lớp nền cũng không dùng: máy ảnh đó không thấy hydro, cái trùng với Ngân Hà chỉ là ánh sao.
- Chỗ chưa vẽ nghĩa là chưa biết, không phải là không có Ha: phần app tự tìm ở đó giữ nguyên.
- Bản đầu chỉ có `find()` thì mất gần hết phần Ha trong dải Ngân Hà. Chủ dự án: "phải giữ mask như bản đồ cũ chứ", nên thêm lớp nền.

## Thanh "Độ mạnh của mask"

Chủ dự án: "Có thanh tăng giảm độ mạnh của mask - kéo thì giảm dần từ bụi tới vật thể", "tăng giảm dần".

- `mw_span`, `ha_span` ở `mw_layers`; `ha_span` ở `finish`. Từ -1 tới 1, mặc định 0 = giữ nguyên từng điểm ảnh. Hàm: `components.span`, `components.brightest`, `mwlayers.spanned`.
- Kéo trái: phần mờ nhất rút trước, -100 chỉ còn chỗ sáng nhất. Kéo phải: thêm ánh sáng mờ dần. Mỗi nấc chia theo lượng ánh sáng đang có trong ảnh nên nấc nào cũng đổi gần bằng nhau.
- Mask Ha kéo phải ở ảnh Ngân Hà nhận thêm ánh ấm của bụi trong dải (`ha_more`); mây sát chân trời, mây bị đèn hắt thì không.
- "Tự động" và "Về mặc định" không tự kéo thanh này sang chỗ khác 0.

## Kết quả trên ảnh thật

Công cụ: `gate/compare_hydrogen.py`. "Dời chỗ" là đẩy cả bảng 7 và 13 độ dọc Ngân Hà rồi đếm số lần vẫn nhận.

Mask cuối app thật sự dùng, bản mới so với bản cũ ("trùng" là diện tích chung trên diện tích gộp, chỗ mask trên 30 %):

| Ảnh | Mask Ngân Hà | Ha, bản cũ phủ | Ha, bản mới phủ | Trùng | Giữ ánh sáng cũ | Thừa |
|---|---|---|---|---|---|---|
| D600, Ngân Hà 20 mm | y hệt | 11,6 % | 12,2 % | 79 % | 90 % | 20 % |
| d600alc-2, Ngân Hà | y hệt | 0,1 % | 7,6 % | 1 % | 100 % | bản cũ không nhận gì |
| Newfolder2; oppo-cay-leu-050 | y hệt | 0 | 0 | | | |
| M42, Sony A7 200 mm (không dùng để vẽ) | không có | 8,2 % | 7,5 % | 90 % | 90 % | 1 % |
| Orion, D600 (có dùng để vẽ quầng) | không có | 1,9 % | 1,6 % | 83 % | 75 % | 10 % |

Dời cả bảng 7, -7 và 13 độ dọc Ngân Hà: nhận nhầm 0 lần trên 93 (D600 26, d600alc-2 24, Newfolder2 30, Orion 13; ảnh M42 khung hẹp nên không dời thử được).
Orion là ảnh dùng để vẽ quầng nên số của nó không chứng minh gì cho phần quầng; ảnh M42 của Sony A7 thì có.

Cụm cạnh Antares, Rho Ophiuchi: đo trên hai ảnh D600 của chủ dự án (xích kinh 247, xích vĩ -26):
R +0,22, G +0,13, B +0,06 và R +0,20, G +0,11, B +0,04. Ngả vàng, tức bụi phản chiếu ánh sao Antares, không phải hydro.
Chủ dự án vẫn muốn có nó như bản cũ ("Mask result 1 hoàn toàn ko có ophiuchi và cụm liên quan"), nên bảng có thêm hai dòng `Antares glow`, vẽ theo số đo trên.

**Bản đồ cũ không phải chuẩn để chấm.** Ở ảnh D600, phần chỉ bản đồ cũ tô trong dải Ngân Hà có ánh sáng dư R +0,167, G +0,074, B +0,039:
hụt lam, tức là ánh sao bị bụi làm đỏ. Đĩa Zeta Ophiuchi thì R +0,017, G -0,008, B +0,006: đúng là hydro, và cả hai cách đều nhận.

## Chưa làm được

- Chưa có ảnh thật cho Thiên Nga, Tiên Hậu, Thiên Vương, Thuyền Để, Thuyền Phàm: các hình ở đó mới chỉ đối chiếu vị trí.
- Bản đồ Hα cũ còn nằm trong `skyplates.bin` vì dự án cũ vẫn đọc nó. Muốn khỏi vướng SHASSA thì phải bỏ hẳn lớp đó khỏi tệp.
- App điện thoại (`Core/guide.cpp`, `App/stars.bin`) chưa có gì.
- Trước khi gộp phải chạy gate đủ một lần.
