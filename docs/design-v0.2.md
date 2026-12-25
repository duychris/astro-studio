# Astro Studio v0.2 — design spec

Làm theo skill `apple-design` (HIG, chế độ cải thiện thiết kế), dịch sang Windows + PyQt6.
Trích dẫn dạng `trang.md › mục` là lời Apple; chỗ ghi **(đề xuất)** là lựa chọn của thiết kế này.

## Luận điểm

**Ảnh là nguồn sáng duy nhất trong phòng tối.** Màn hình có một việc: biến dữ liệu thô thành tấm ảnh
mày ưng. Giao diện xám trung tính, lùi về sau; chỉ ảnh có màu.

Lý do gốc từ chính sản phẩm: người dùng chấm màu nền trời (xanh lạnh, không đỏ) bằng mắt. UI nhuộm màu
sẽ làm lệch cảm nhận màu của ảnh, nên mọi bề mặt là xám **không ám màu** (R = G = B). HIG cho phép:
app xem media có thể dùng giao diện tối cố định (`dark-mode.md › Best practices`: "consider using only
a dark appearance"), nên app chỉ có giao diện tối, không có nút đổi sáng/tối.

**Dấu ấn duy nhất:** dải histogram RGB sống dưới ảnh, kèm công tắc `Log | Tuyến tính` và cập nhật khi kéo
thanh trượt. Dân chụp thiên văn đọc ảnh qua histogram, nên đây là thứ của riêng loại app này, không
phải trang trí. Khi chưa có ảnh thì ẩn cả thanh xem và histogram; thanh dưới ảnh hiện thêm `X, Y · R G B`
(ghi rõ là ảnh xem trước 8 bit) dưới con trỏ chuột. Mọi thứ còn lại im lặng.

## Màu (token)

| Token | Hex | Vai trò | Tương phản (tính toán) |
|---|---|---|---|
| `bg.window` | `#1F1F1F` | Nền cửa sổ, thanh bước | — |
| `bg.panel` | `#262626` | Bảng điều khiển, log | — |
| `bg.viewer` | `#181818` | Nền quanh ảnh (xám trung tính, không đen tuyền) | — |
| `bg.control` | `#323232` | Ô nhập, nút thường, rãnh slider | — |
| `bg.hover` | `#3A3A3A` | Hover / hàng chọn | — |
| `line` | `#3A3A3A` | Đường chia | — |
| `label` | `#F2F2F2` | Chữ chính | 13,5:1 trên panel |
| `label2` | `#B3B3B3` | Chữ phụ, giá trị, gợi ý trong ô | 7,2:1 panel; 6,1:1 control |
| `label3` | `#8F8F8F` | Chú thích nhỏ — **chỉ trên window/panel** | 4,7:1 panel (4,0:1 trên control: cấm) |
| `accent` | `#9AA8FF` | Nhấn: viền focus, phần đã kéo của slider, bước đang chạy | 6,8:1 panel |
| `accent.fill` | `#4A58C8` | Nền nút chính ("Chạy tất cả", "Xuất") | chữ trắng 6,0:1 |
| `ok` | `#6CD49A` | Bước xong | 8,3:1 panel |
| `warn` | `#E8B84A` | Cần chạy lại / cảnh báo | 8,2:1 panel |
| `err` | `#FF8A80` | Lỗi | 6,6:1 panel |

- Màu nhấn lấy từ tông nền trời xanh-tím mà người dùng đã duyệt (tint 1,04/0,97/1,18) **(đề xuất)**.
  Mỗi màu chỉ một nghĩa (`color.md › Best practices`: "Avoid using the same color to mean different
  things").
- Trạng thái luôn có **biểu tượng + chữ**, không chỉ màu (`feedback.md › Best practices`).
- Ngưỡng: chữ ≥ 4,5:1; chữ nhỏ tự chọn màu nhắm 7:1 (`dark-mode.md › Dark Mode colors`).

## Chữ

Font hệ thống: **Segoe UI Variable** (fallback Segoe UI), hỗ trợ dấu tiếng Việt tốt. Không nhúng font.
Thang chữ quy từ bảng macOS của HIG (`typography.md › macOS built-in text styles`, body 13 pt, tối thiểu
10 pt), đổi ra px cho Windows:

| Kiểu | Cỡ / đậm | Dùng cho |
|---|---|---|
| Title | 20 px semibold | Tiêu đề màn hình trong bảng điều khiển |
| Headline | 13 px semibold | Tên nhóm ("Ánh sáng", "Màu", "Sao") |
| Body | 13 px regular | Nhãn slider, nội dung |
| Callout | 12 px regular, số dạng bảng | Giá trị slider, thời gian |
| Caption | 11 px regular | Gợi ý, chú thích (tối thiểu) |
| Mono | 11 px Cascadia Mono / Consolas | Log |

Không dùng weight Light/Thin cho chữ nhỏ (`typography.md › Ensuring legibility`).

## Khoảng cách, kích thước, bo góc

- Lưới 4: 4 · 8 · 12 · 16 · 24 · 32 **(đề xuất — Apple không có thang)**.
- Control cao **28 px**, tối thiểu 20 px (`accessibility.md › Mobility`, macOS 28×28 mặc định).
- Bo góc theo Windows 11: control 4 px, panel/nhóm 8 px **(đề xuất, theo nền tảng Windows)**.
- Lề trong panel 16 px; khoảng cách giữa các slider 12 px; giữa các nhóm 24 px.

## Bố cục

```
┌ Tệp  Xem  Chạy  Trợ giúp ───────────────────────────────────────────────┐
│ M42 Dwarf 3 · ● Đang chạy: Stack (2/10) · 34 phút còn lại [Dừng] [Chạy tất cả]│
├──────────┬────────────────────────────────────────────┬────────────────┤
│ ① Dự án ✓│                                            │ Hoàn thiện     │
│ ② Nhập  ✓│        ẢNH (nền #181818)                   │ [Tinh vân|Thiên hà]
│ ③ QC   — │        ◀ trước │ sau ▶  (kéo vạch chia)     │ Ánh sáng       │
│ ④ Chạy  ◐│                                            │  Độ sáng đối tượng
│ ⑤ Màu   ○│                                            │  ───●──── 0,25 │
│ ⑥ Hoàn  ○│ ▁▂▅█▆▃▁ histogram RGB (56 px)  100% Vừa ⤢ │ …              │
│ ⑦ Xuất  ○│                                            │ [Tự động|Chi tiết]
├──────────┴────────────────────────────────────────────┴────────────────┤
│ ▸ Log: [13:12:59] downloading 259 frames…            (bấm để mở rộng)   │
└────────────────────────────────────────────────────────────────────────┘
   200 px                  co giãn                            320 px
```

- Thanh bước bên trái là sidebar 1 cấp (`sidebars.md › Best practices`: tối đa hai cấp, cho ẩn được,
  không để hành động quan trọng ở đáy). Thu gọn / mở rộng bằng menu Xem (Ctrl+B); lúc thu gọn, rê chuột thấy tên bước.
- Cửa sổ hẹp (< 1100 px): thanh bước thu còn 56 px, mỗi hàng là số bước và dấu trạng thái bên dưới; bảng phải thu được (Ctrl+I).
- Mọi lệnh có trong menu, có phím tắt: Ctrl+N dự án mới, Ctrl+O mở, F5 chạy tất cả, Shift+F5 dừng,
  Ctrl+E xuất, Ctrl+0 vừa khung, Ctrl+1 xem 100%, \\ giữ để xem "trước" (`designing-for-macos.md ›
  Best practices`: dùng menu và phím tắt cho mọi lệnh).

## Màn Nhập: máy ảnh trước

**Từ 2026-12-24:** đầu màn là sáu mục tiêu, hai hàng: **Deep-sky | Ngân Hà | Pano / Mosaic** và **Vệt sao | Timelapse | Ảnh đã stack** (`GOALS`, `GOAL_ORDER` trong
`gui/pages/importing.py`). Ngân Hà là stack một hướng, có ô "Giữ tiền cảnh"; Pano / Mosaic là ghép khung nhiều hướng. Chúng chỉ điều khiển các công tắc cũ (Mở ảnh / Stack, Ghép pano, Ghép mosaic, Ghép vệt sao, Loại ảnh), nên dự án tạo ra không đổi.
**Pano / Mosaic** có segmented control thứ hai ngay dưới: **Pano Ngân Hà | Mosaic deep-sky** (`JOINS`; `segmented-controls.md › Best practices`: các lựa chọn liên quan chặt với nhau). App chọn sẵn: bộ RAW xoay hướng là Pano, bộ Deep-sky
mà dò thấy nhiều ô trời thì tự sang Mosaic một lần, sau đó mục tiêu là của người dùng. Seestar và TIF chỉ ghép mosaic được nên không hiện hàng này. Đang ở Deep-sky mà bộ ảnh có nhiều ô trời thì dưới bảng có câu nhắc.
App tự đoán sau khi quét; mục tiêu bấm trước khi quét thì được giữ. Đoạn dưới mô tả hai chế độ nằm bên dưới.

**Khung cắt** (trang Hoàn thiện): lúc kéo khung, hàng nút dưới ảnh đổi thành cỡ ảnh · tỉ lệ · Toàn ảnh · Huỷ · Áp dụng (Esc, Enter), và Áp dụng là nút
xanh duy nhất. Lưu ở tham số `crop` của bước `export`: phần cắt mỗi cạnh [trái, trên, phải, dưới].

Đầu màn có segmented control **Mở ảnh | Stack** (`segmented-controls.md`: một lựa chọn, các ô rộng bằng nhau, nhớ lựa
chọn lần trước). Mở ảnh nhận một FITS đã stack: hiện kích thước, số frame, phần mềm tạo, ảnh xem nhanh kéo giãn tự động,
thêm ô Tiêu cự; dự án bắt đầu từ bước Mở ảnh. Chọn (hoặc kéo vào) từ hai FITS trở lên, hay bấm "Thêm ảnh để ghép…"
sau khi mở một ảnh, thì phần thông tin một ảnh nhường chỗ cho bảng ảnh (Ảnh · Máy · Tỉ lệ ″/px · Định vị sao), ô
Khung ảnh theo và Kiểu ghép (Theo ảnh mốc | Phủ hết); app ghép theo plate solve. Bỏ bớt còn một ảnh thì về lại Mở
ảnh thường. Không tách thành chế độ thứ ba vì với người dùng đây vẫn là "mở ảnh đã stack" (`segmented-controls.md`:
giữ ít ô). Stack là luồng dưới đây. Kéo file vào cửa sổ thì sang Mở ảnh, kéo thư mục thì sang Stack.

Luồng chính là máy ảnh RAW. Kéo một thư mục vào: app đọc EXIF, gom nhóm theo thư mục · máy · thời gian phơi · ISO
và đoán loại (light / dark / flat / bias / dark-flat) từ tên thư mục rồi từ thời gian phơi. Mỗi nhóm có một
menu Loại để sửa khi đoán sai (chọn thay vì gõ). Dwarf 3 và Seestar được nhận tự động, không cần chế độ riêng.
Ô Đối tượng tra offline (catalogue Messier/NGC/IC/Sh2 của Siril) và báo ngay ✓ toạ độ hoặc lý do; pixel tự điền
với máy phổ biến. Khung giữa hiện ảnh xem trước nhúng trong RAW của light đầu tiên.

## Hoàn thiện: thanh trượt quen thuộc

Không có chọn kiểu ảnh: mọi ảnh DSO mở ra cùng một kiểu (`clean`), người dùng tự chỉnh bằng thanh (chủ dự án bỏ 2026-12-22).
Chọn lớp là chọn thứ để chỉnh: hàng nút **Ảnh · Ha · RGB · Nền · Sao** đứng yên phía trên, bên dưới chỉ có thanh của lớp đó.
**Ảnh**: Ánh sáng (Phơi sáng, Tương phản, Vùng sáng, Vùng tối, Làm nổi đối tượng), Màu (Nhiệt độ màu, Cân lục – hồng, Độ tươi màu, Độ
bão hoà), Màu từng dải (8 ô màu chọn dải như Color Mixer, mỗi dải có Sắc màu / Độ bão hoà / Độ sáng; ô đang chọn có vòng + tên dải, ô đã
sửa có chấm, đổi dải bằng phím mũi tên), Chi tiết (Độ mềm chi tiết, Giữ nét mép) · **Ha**: Độ sáng, Sắc đỏ · **RGB**: Độ sáng, Độ bão hoà · **Nền**: Độ sáng, Màu, Khử
nhiễu · **Sao**: Thu nhỏ, Sao nhỏ, Độ sáng. Nút **Cơ bản / Nâng cao** ẩn hay hiện các thanh ít dùng. Lớp đã chỉnh có dấu chấm sau tên.

Quy ước cho mọi thanh: (1) kéo phải là sáng hơn hoặc nhiều hơn; (2) thanh hai chiều có 0 ở giữa là trung tính; (3) mỗi việc một thanh;
(4) tên nói cái nhìn thấy trên ảnh, không nói cách tính; (5) số -100..100 hoặc 0..100, riêng phơi sáng là EV; (6) tên tiếng Anh nằm ở
chú thích khi rê chuột. Thông số nội bộ không có thanh: để trong `presets.py`.
Mọi thanh mới mặc định 0 = không đổi gì, nên ảnh đã duyệt giữ nguyên từng pixel. Xem trước lưu đệm nửa đầu
(kéo giãn, mask, màu nền) nên các thanh này chỉ chạy lại nửa sau. Riêng các thanh Ha và RGB đổi ảnh tuyến tính
trước khi kéo giãn, nên chạy lại cả hai nửa (khoảng 1 s trên ảnh xem trước).

**Tự động** (chủ dự án chốt 2026-12-23): nút nhỏ bên phải tên nhóm, một nút cho cả nhóm, chỉ ở nhóm có thứ đo được (sáng tối, cân màu, nền,
nhiễu). Không tự chạy khi mở ảnh, vì kết quả mặc định phải trung tính. Bấm xong thanh trượt chạy tới số mới và vẫn kéo tiếp được; dòng trạng thái ghi
thanh nào vừa đổi, hoặc "đã vừa, không cần chỉnh thêm". Cả nhóm là một bước hoàn tác. Thanh đang ẩn (Nâng cao) không bị đổi. Chọn lớp Nền thì vẫn hiện
tên nhóm Nền trời để có chỗ cho nút.

**Xem: Cả ảnh | Chỉ lớp này** (không có ở lớp Ảnh). Mặc định Cả ảnh: bấm chọn lớp không làm mất ảnh tổng quan, để khi kéo còn biết điểm
dừng (chủ dự án yêu cầu 2026-12-22). Chọn Chỉ lớp này thì ảnh giữa hiện riêng lớp đang chỉnh, giữ nguyên khi đổi lớp: Ha và RGB hiện trên nền đen; Nền hiện
ảnh hoàn chỉnh với đối tượng bị làm tối 60 %; Sao là lớp sao. Một control chỉ chọn trạng thái, tối đa 5–7 ô
(`segmented-controls.md › Best practices`), nằm trong khung tối bo góc (`#segTrack`), nút đang chọn bo góc có viền nhấn và đủ khoảng cho dấu chấm `•`.
Hoàn tác đưa về đúng lớp có thay đổi. Thanh đáy duy nhất của bảng phải gộp dòng trạng thái, hàng nút `Hoàn tác · Làm lại · Về mặc định`, nút `Lưu và xuất` và nút `Tiếp: Xuất ảnh` (không chồng hai thanh đáy).

**Dự án pano** có 6 bước: Nhập (Stack) có ô tích "Ghép pano Dải Ngân Hà", app tự tích khi nhận ra
và ẩn Đối tượng / Kích thước pixel / Loại ảnh; Kiểm tra khung là bảng từng khung (lượt, số sao, sai số) cùng hai thanh Nghiêng chân trời,
Cong chân trời và nút Ghép lại; Màu & nền không dùng; Hoàn thiện có bảng thanh riêng **Bầu trời · Mặt đất · Cả ảnh**
và ô Xem (Ảnh · Đường chân trời). Màu bầu trời cùng nghĩa với Màu nền ở ảnh thường (-50 = tông đã duyệt).

## Thành phần và trạng thái

**Bước trong sidebar** (biểu tượng + chữ, không chỉ màu):

| Trạng thái | Ký hiệu | Màu | Chữ phụ |
|---|---|---|---|
| Chưa chạy | ○ | label3 | — |
| Đang chạy | ◐ (xoay) | accent | "đang chạy · 3 phút" |
| Xong | ✓ | ok | thời gian chạy |
| Cần chạy lại | ● | warn | "tham số đã đổi" |
| Lỗi | ✕ | err | "lỗi — xem log" |

**Slider** (`sliders.md`): nhãn ở trên (sentence case), ô số bên phải để gõ giá trị chính xác
("supplementing a slider with a corresponding text field"); trái = nhỏ, phải = lớn; một vạch nhỏ
đánh dấu giá trị mặc định của preset, nhấp đúp để về mặc định **(đề xuất)**; tooltip hiện giá trị;
phản hồi tức thì khi đang kéo (`sliders.md › Desktop`: "giving live feedback"). Bấm vào rãnh là tới đó;
lăn chuột và vuốt dọc chỉ cuộn trang, vuốt ngang hai ngón thì chỉnh thanh; chữ đổi khi kéo không được làm bố cục xê dịch; thanh có số 0 ở giữa thì tô từ 0; giá trị khác mặc định có màu nhấn.

**Tiến trình** (`progress-indicators.md`): thanh xác định khi biết số frame/batch, kèm mô tả cụ thể
("Đang tải 120/259 frame"), không dùng chữ chung chung như "Đang xử lý"; luôn có nút Dừng; dừng không
mất phần đã xong (cache) nên không cần hộp xác nhận.

**Ảnh đã stack / Pano đã ghép** (trang Chạy): app tự xuất ngay khi ghép xong, trước các bước chỉnh. Mục này có ba ô chọn loại
tệp, nơi lưu, tên tệp và nút Mở thư mục;
nút xuất chỉ hiện khi chưa có tệp hoặc tệp là bản cũ.

**Năm bước** (chủ dự án chốt 2026-12-22): Dự án · Nhập ảnh · Chạy · Hoàn thiện · Xuất ảnh; pano thêm Kiểm tra khung sau Chạy. Chỉ bước mà người dùng
phải làm gì đó mới có hàng trên thanh. Kiểm tra khung và Màu & nền của dự án khác nằm trong menu Xem, nút dưới là "Về trang Chạy".

**Sang bước tiếp theo và nút chính**: chỉ có một thanh đáy cố định dưới bảng phải, dùng chung cho nút "Tiếp: <tên bước>" và các nút thao tác của trang Hoàn thiện / Kiểm tra khung pano. Mỗi màn tối đa một nút xanh: trang có nút hành động đang bật (`Dự án mới…`, `Tạo dự án`, `Dựng ảnh`, `Lưu và xuất`, `Xuất ảnh`) giữ nút xanh và `Chạy tất cả` trên thanh đầu về nút thường; chưa chạy xong ở các trang khác là `Chạy tất cả`, xong hết là `Tiếp`. Khi chưa mở dự án thì ẩn cặp `Dừng / Chạy tất cả`. Nút bị khoá thì có câu nói lý do ngay cạnh.

**Lỗi** (`feedback.md`): hiện ngay tại bước lỗi trong sidebar + dải báo trong bảng phải, lời thường
kèm cách sửa ("Siril không đọc được light_00033 — file tải dở, bấm Chạy để tải lại"); không popup.

**Trước/sau**: vạch chia dọc kéo được trên ảnh; giữ phím \\ để xem nguyên bản "trước".

## Chữ trong giao diện

Tiếng Việt, viết hoa kiểu câu (chỉ chữ đầu). Nhãn nói rõ việc sẽ xảy ra: "Chạy tất cả", "Xuất ảnh",
"Lưu và xuất". Không dùng thuật ngữ nội bộ (stage, artifact) — dùng "bước", "ảnh".

## Tự phản biện

- Nếu đổi đề bài sang app khác, phương án này có còn y hệt? Không: màu nền trung tính là vì chấm màu
  ảnh thiên văn, màu nhấn lấy từ tông trời người dùng đã duyệt, dấu ấn là histogram — đều gắn với
  sản phẩm.
- Bỏ một thứ: bỏ đánh số ①–⑦ có ổn không? Không bỏ — đây đúng là chuỗi bước tuần tự (APP dùng tab
  đánh số), số có nghĩa thật.
- Đã bỏ: gradient/kính mờ (không có lớp nổi trên nội dung), bóng đổ, màu nhấn thứ hai.

## San nền (flatten_bg)
- Tự thêm sau `starnet` khi dự án máy ảnh không có flat (`presets.set_flatten`); dự án có flat, Dwarf, Seestar, FITS/stack nạp sẵn thì không.
- Bật/tắt: ô "San nền" ở trang Màu & nền, hoặc `astrostudio new ... --flatten / --no-flatten`.
- Khi bật, finish nhận thêm `FLAT_SKY_FINISH` (điểm đen xa hơn, mịn vùng mờ) để nền không loang đen.
- Góc trời sáng: mặt nền tự mềm hơn một nấc khi góc bị loại hoá ra là trời.
- Rủi ro: tinh vân phủ gần kín khung có thể bị ăn bớt phần mờ.
