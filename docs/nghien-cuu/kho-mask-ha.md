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
- Bản đồ cũ chỉ dùng để so kết quả, không dùng để chỉnh hình. Mức trần 300 trong `plate()` được chọn bằng cách so mask cuối với bản đồ cũ.

## Cách làm

- `astrostudio/data/hydrogen.tsv`: 89 hình (đĩa, vòng, cung) cho các tinh vân lớn, là chữ nên đọc và sửa được. Kích thước là số làm tròn.
  Tên có đuôi `glow` là quầng mờ: vẽ theo ánh đỏ đo được trên ảnh Orion D600 của chủ dự án, chỉ dùng cho lớp nền.
- `astrostudio/hydrogen.py`:
  - `find()`: kiểm **từng tinh vân** với vùng trời sát quanh nó. Được nhận khi ánh đỏ lấp đúng hình hơn hẳn lúc dời hình sang bên cạnh,
    và ánh đó ngả hồng (hydro có cả lam; ánh sao sau bụi thì hụt lam). Tên có đuôi ` dust` thì được phép vàng (cụm Antares), và không tính là bằng chứng máy ảnh thấy hydro.
  - `plate()`: các hình đã vẽ và quầng của chúng, thay chỗ bản đồ Hα trong `skyplates.guide()`. **Không có gì ở giữa các hình.**
  - Không đám hydro nào hiện ra thì `plate()` cũng không dùng.
- Chỗ chưa vẽ nghĩa là chưa biết, không phải là không có Ha: phần app tự tìm ở đó giữ nguyên.

### Mask Ha từng bị lẫn dải Ngân Hà

Bản giữa có thêm `spread()`: Ha mỏng dọc Ngân Hà, tính từ lớp bụi và lớp sao, để phủ ngang bản đồ cũ. Thực chất đó là dải Ngân Hà vẽ lại.
Chủ dự án xem trong app: "Mask H-alpha đang bị lẫn với mask milky way". Đã bỏ. Đo ở mask cuối, bề ngang 1200:

| Ảnh | Phần dải Ngân Hà bị tô thành Ha, trước | Sau, thanh ở 0 | Sau, thanh ở +100 |
|---|---|---|---|
| D600 | 38,9 % | 0,4 % | 0,5 % |
| d600alc-2 | 26,8 % | 0,4 % | 0,6 % |

Bản đồ cũ cũng tô lẫn kiểu đó ở ảnh D600, nên đừng lấy "trùng bản cũ" làm đích trong dải Ngân Hà. Bài chặn: `hydrogen_synthetic`, mục "the Milky Way itself is not in it".

## Thanh "Độ mạnh của mask"

Chủ dự án: "Có thanh tăng giảm độ mạnh của mask - kéo thì giảm dần từ bụi tới vật thể", "tăng giảm dần".

- `mw_span`, `ha_span` ở `mw_layers`; `ha_span` ở `finish`. Từ -1 tới 1, mặc định 0 = giữ nguyên từng điểm ảnh. Hàm: `components.span`, `components.brightest`, `mwlayers.spanned`.
- Kéo trái: phần mờ nhất rút trước, -100 chỉ còn chỗ sáng nhất. Kéo phải: thêm ánh sáng mờ dần. Mỗi nấc chia theo lượng ánh sáng đang có trong ảnh nên nấc nào cũng đổi gần bằng nhau.
- Mask Ha kéo phải ở ảnh Ngân Hà: tinh vân mờ đậm dần (cả đám cùng một mức, để mép và vân giữ nguyên) và nhận thêm rìa của chính nó (`ha_more`, `ha_drawn`), không nhận ánh ấm của dải.
  Bớt Ha thì không trừ quá ánh đỏ có thật (`ha_lit`), nếu không sẽ ra lỗ xanh.
- "Tự động" và "Về mặc định" không tự kéo thanh này sang chỗ khác 0.

## Kết quả trên ảnh thật

Công cụ: `gate/compare_hydrogen.py`. "Dời chỗ" là đẩy cả bảng 7 và 13 độ dọc Ngân Hà rồi đếm số lần vẫn nhận.

Mask cuối app thật sự dùng, bản mới so với bản cũ ("trùng" là diện tích chung trên diện tích gộp, chỗ mask trên 30 %):

| Ảnh | Mask Ngân Hà | Ha, bản cũ phủ | Ha, bản mới phủ | Trùng | Giữ ánh sáng cũ | Thừa |
|---|---|---|---|---|---|---|
| D600, Ngân Hà 20 mm | y hệt | 11,6 %, phần lớn là dải | 0,9 % | không so | | |
| d600alc-2, Ngân Hà | y hệt | 0,1 % | 0,5 % | không so | | |
| oppo-cay-leu-050 | y hệt | 0 | 0,2 %, chỉ cụm Antares | | | |
| Newfolder2 | y hệt | 0 | 0 | | | |
| M42, Sony A7 200 mm (không dùng để vẽ) | không có | 8,2 % | 7,1 % | 85 % | 80 % | 1 % |
| Orion, D600 (có dùng để vẽ quầng) | không có | 1,9 % | 1,7 % | 87 % | 82 % | 12 % |

Dời cả bảng 7, -7 và 13 độ dọc Ngân Hà: nhận nhầm 0 lần trên 103 đám (D600 23, d600alc-2 21, Newfolder2 27, oppo-cay-leu-050 32). Riêng mục bụi Antares dời 7 chỗ tới 27 độ: 0 trên 49 (Orion: 0 trên 13, đo trước đó; ảnh M42 khung hẹp nên không dời thử được).
Orion là ảnh dùng để vẽ quầng nên số của nó không chứng minh gì cho phần quầng; ảnh M42 của Sony A7 thì có.

Cụm cạnh Antares, Rho Ophiuchi: đo trên hai ảnh D600 của chủ dự án (xích kinh 247, xích vĩ -26):
R +0,22, G +0,13, B +0,06 và R +0,20, G +0,11, B +0,04. Ngả vàng, tức bụi phản chiếu ánh sao Antares, không phải hydro.
Chủ dự án vẫn muốn có nó như bản cũ ("Mask result 1 hoàn toàn ko có ophiuchi và cụm liên quan"), nên bảng có thêm hai dòng `Antares dust`, vẽ theo số đo trên.

**Bản đồ cũ không phải chuẩn để chấm.** Ở ảnh D600, phần chỉ bản đồ cũ tô trong dải Ngân Hà có ánh sáng dư R +0,167, G +0,074, B +0,039:
hụt lam, tức là ánh sao bị bụi làm đỏ. Đĩa Zeta Ophiuchi thì R +0,017, G -0,008, B +0,006: đúng là hydro, và cả hai cách đều nhận.

## Chưa làm được

- Chưa có ảnh thật cho Thiên Nga, Tiên Hậu, Thiên Vương, Thuyền Để, Thuyền Phàm: các hình ở đó mới chỉ đối chiếu vị trí.
- Bản đồ Hα cũ còn nằm trong `skyplates.bin` vì dự án cũ vẫn đọc nó. Muốn khỏi vướng SHASSA thì phải bỏ hẳn lớp đó khỏi tệp.
- App điện thoại (`Core/guide.cpp`, `App/stars.bin`) chưa có gì.
- Trước khi gộp phải chạy gate đủ một lần.
