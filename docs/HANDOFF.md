# Bàn giao

Cập nhật: 2026-12-18, Claude. Ghi đè file này khi trạng thái đổi; lịch sử nằm ở [CHANGELOG.md](CHANGELOG.md).

## Tăng tốc làm nét / khử nhiễu (Claude, 2026-12-18: xong, còn chờ chủ dự án quyết hai việc)

Đã làm (chi tiết xem [memory/ai-cpu-hay-card.md](../memory/ai-cpu-hay-card.md)):
- Tham số `device` cho `sharpen` và `denoise`. Không có khoá thì là `auto` (cũ: dùng card, tức Intel UHD qua DirectML).
  Giá trị `fastest` đo một ô trên card và trên CPU một lần mỗi máy, rồi dùng cách nhanh hơn; kết quả lưu ở
  `astrostudio_device.json` trong thư mục model. Dự án mới dùng `fastest`; dự án cũ và gate giữ `auto`.
  Đổi sang CPU thì M31 lệch tối đa 324/65535 ở vài điểm nhiễu nền (mắt không thấy), nên không đổi mặc định của dự án cũ.
- `lite: true` (nút Đẹp/Nhanh) dùng bản AI nhẹ. Model đơn sắc nhẹ được tự xuất sang ONNX ở lần chạy đầu.
  Chủ dự án chốt 2026-12-18: "dùng Nhanh là đủ", nên dự án mới mặc định `lite: true`. Dự án cũ không có khoá nên vẫn
  dùng bản đầy đủ; muốn đổi thì bấm Nhanh ở trang Chạy.
- `off: true` tắt hẳn bước AI: ảnh đi thẳng sang bước sau.
- Trang Chạy: ô bật/tắt "Làm nét AI" / "Khử nhiễu AI", cảnh báo thời gian dự kiến theo phần cứng
  (`astrostudio/aispeed.py`: đọc tên CPU/card, số luồng, thời gian đo một ô, cỡ ảnh lấy từ FITS của bước trước).
- Gate có 4 luật mới (`device` và `lite` của dự án mới, `auto` giữ như cũ, `off` cho ảnh đi qua). Patch vendor đã tạo
  lại và kiểm. Chuỗi trong gate lấy từ `gate/*.json` cố định, nên đổi mẫu dự án mới không đụng ảnh đã duyệt.

VERIFIED: gate nhanh PASS (M31 và Orion lệch 0); M31 chạy với card cho kết quả trùng ảnh đã duyệt (lệch 0);
ảnh chụp offscreen trang Chạy (bật, tắt, Nhanh) đúng; 4 luật gate mới PASS.

Số đo (i9-10880H, 16 luồng, Intel UHD):

| Bước | M42 Dwarf 8 MP: card → CPU | D600 24 MP: CPU |
|---|---|---|
| Làm nét | 231 → 187 giây | 546 giây |
| Khử nhiễu Đẹp | 636 → 437 giây | 1577 giây* |
| Khử nhiễu Nhanh (`lite`) | | 524 giây (app báo trước khoảng 9 phút) |
| Cả chuỗi D600 | | Đẹp 2467 giây; Nhanh 2467 − 1577 + 524 ≈ 1414 giây |

\* Hai phiên khác chạy việc nặng từ 18:15 đến 18:28 trong lúc đo, nên con số thật có thể nhỏ hơn.

D600 Đẹp và Nhanh (VERIFIED 2026-12-18): xem 100 % ở lõi M42, vùng tinh vân mờ và nền trời thì như nhau; lệch trung bình
0,4/255, 0,07 % số điểm lệch quá 5/255. Ảnh ở `M42_D600\output\final.jpg` và `final_nhanh.jpg`; dự án đã trả về bản Đẹp.

PENDING:
- Hỏi chủ dự án: có tải OpenVINO cho Intel không (cần tải, **hỏi trước**); có viết lại bằng Rust không
  (khuyên không: suy luận ONNX chiếm 99,5 % thời gian, phần Python chỉ khoảng 2 giây).

## Đang dở: gỡ nền tự viết thay GraXpert (Claude, phiên "Tự phát triển Pixinsight", commit 27340e4)

- Đã làm: `astrostudio/background.py` (mới; cách làm và bẫy ở [memory/go-nen-tu-viet.md](../memory/go-nen-tu-viet.md));
  `stages.py` chỉ phần `_bge_astro` và `st_bge` (method `astro`); `gui/app.py` chỉ ô chọn cách gỡ nền ở trang Màu & nền
  (`c_method`, `c_smooth`, `_bge_method_changed`, `_fill_color`, `_apply_bge`); `cli.py` thêm `--bge astro`.
  Mặc định vẫn là `subsky`, `version` của `bge` không đổi. Dòng GraXpert chỉ hiện ở dự án cũ đang dùng nó.
- VERIFIED:
  - Chạy thật bước `bge` cách `astro` trên M42 Dwarf: 7 giây, ra FITS 32-bit đúng. FITS 16-bit đơn sắc cũng chạy đúng.
  - So với GraXpert trên 4 ảnh (M42 Dwarf, M31, D600 và Orion A7 không flat): nền phẳng bằng hoặc hơn
    (độ lệch ô nền 0,18 so với 0,19; 0,08 so với 0,16; 0,70 so với 0,84; 0,52 so với 0,58).
    Ảnh thử có đáp án: còn sót 3 % gradient, giữ 95 % tinh vân lớn. Script so sánh ở scratchpad, không nằm trong repo.
  - Ảnh chụp offscreen trang Màu & nền đúng ở cả hai cách. `gate/run_gate.py` nhanh PASS.
- Lưu ý: ảnh Orion A7 còn một quầng mờ quanh M42 mà GraXpert xoá. Chưa rõ đó là bụi thật hay nền sót; nếu chủ dự án
  thấy là nền sót thì cần mặt nền theo sát hơn ở vùng vật thể lớn.
- Chủ dự án chốt: dự án mới giữ mặc định `subsky`, không đổi `presets.linear_chain`.
- PENDING: chủ dự án xem ảnh so sánh và nói quầng quanh M42 trên Orion A7 là bụi thật hay nền sót.

## Chưa kiểm

- Màn Nhập hai chế độ Mở ảnh / Stack (2026-12-18, commit 79912e0): VERIFIED bằng ảnh chụp offscreen và chạy load + bge trên
  `Downloads\result (1).fit` (ảnh Ngân Hà có tiền cảnh, Siril 1.2.4, 22 frame, không ghi máy ảnh/tiêu cự/toạ độ).
  Chưa kiểm: kéo thả thật từ Explorer (mới thử qua `import_path`), và chuỗi đầy đủ với ảnh này: bước Định vị sao sẽ báo
  lỗi nếu không nhập đối tượng, vì file không có toạ độ.
- Mở ảnh với RAW đơn và TIFF: VERIFIED màn hình (NEF D600, TIFF 8-bit) và chạy thật load → bge → solve trên một NEF
  (debayer 7 giây, định vị sao 7 giây). Chưa chạy cả chuỗi tới xuất ảnh; chưa thử TIFF 16/32-bit thật (chưa có file).
- Chạy trọn bộ RAW máy ảnh có bước `flatten_bg`: VERIFIED 2026-12-18. 7 file NEF (Nikon D600, M42) ở
  `C:\Users\admin\SynologyDrive\Pictures\drive-download-20261217T105230Z-1-001` chạy hết 11 bước, 2467 giây, ra
  `C:\Users\admin\Pictures\AstroStudio\M42_D600\output\final*`. Chủ dự án chưa xem ảnh.
- `gate/run_gate.py --full`: VERIFIED 2026-12-18 trên main 363d90e (cộng phần chưa commit lúc đó): m31_fast, Orion, m31_full đều lệch 0/65535.
- Chờ chủ dự án chấm ảnh: `M42_Astro_v2` và `Orion_A7_v2` trong `C:\Users\admin\Pictures\AstroStudio\<dự án>\output`.

## Đã xong (VERIFIED)

Engine + CLI, giao diện 7 bước, nhập RAW máy ảnh / Dwarf / FITS đã stack, thanh trượt kiểu Lightroom, xem trước từng bước,
% tiến trình thật, nút Dừng tắt hết tiến trình con, tự san nền khi máy ảnh không có flat.

## Sau đó

Theo [roadmap.md](roadmap.md). Bộ cài kèm mọi công cụ là đích của v1.0; trước đó phải kiểm giấy phép, xem [THIRD_PARTY.md](../THIRD_PARTY.md).

## Khớp pixel mọi máy, mọi đêm (tính năng 3, đã gộp vào main)

Làm trên nhánh `feature/khop-pixel-wcs`, đã gộp vào main 2026-12-18, chưa đẩy lên GitHub. Thứ tự chủ dự án chốt: 3 → 1 (pano), 2 sau.

Dùng: trang Nhập → Mở ảnh, chọn từ hai FITS trở lên (hoặc "Thêm ảnh để ghép…"), hoặc `new <dir> --stacks a.fits b.fits --align wcs [--frame union] [--ref N]`.
Bước `combine` với `align: wcs` (code ở `stages_wcs.py`, `wcsalign.py`). Không có `align` thì bước Ghép chạy y như cũ.

VERIFIED:
- Giả lập (hai máy khác tỉ lệ 2,3 lần, xoay 44°, lật, méo SIP): sao lệch dưới 0,02 px. Đã đưa vào phần luật của gate.
- Ảnh thật: stack Dwarf 3 M42 (2,76″/px) và Sony A7 Orion (6,33″/px), cả hai chưa solve. App tự plate solve (3 s và 6 s),
  sao lệch 0,09 px, cả bước Ghép mất 50–90 s. Không lộ đường nối ở cả chế độ "theo khung mốc" lẫn "gộp hết".
- Gain theo sao đo hai chiều khớp nhau khoảng 3 %. Ma trận màu 3×3 không tin được (vùng chồng ít màu), nên dùng một gain mỗi kênh.
- Gate nhanh đạt, M31 và Orion lệch 0/65535. Lúc đó chưa có các sửa cuối: gom `autostretch`, lật `coverage.png`, giao diện, CLI.
  Các sửa này không chạm đường pixel; sau đó chỉ chạy lại phần luật của gate, vẫn đạt.
- Giao diện: chụp màn hình trang Nhập (chế độ mới) và trang QC; tạo dự án từ giao diện ra đúng chuỗi bước.

- `gate/run_gate.py --full` trên commit 8b01657 (2026-12-18 22:09): tất cả đạt; m31_fast, orion, m31_full đều lệch
  0/65535; hai luật khớp theo plate solve đạt (95 % sao lệch dưới 0,02 px).

PENDING:
- Chạy trọn chuỗi (SPCC, AI, hoàn thiện) trên một dự án ghép hai máy, rồi cho chủ dự án xem.
- Chế độ `scale: finest` (ghép lõi nét vào trường rộng) chưa thử trên ảnh thật: khung 13.800 × 9.200 px, rất nặng.
- Chế độ mosaic giữ mọi stack trong RAM: đủ cho vài stack, chưa đủ cho pano nhiều tấm. Làm pano thì phải xử lý theo ô.
- Gộp vào main (2026-12-18): trang Nhập của nhánh ("Ảnh RAW | Ghép stack có sẵn") được nhập vào chế độ Mở ảnh của main:
  chọn từ hai FITS trở lên thì hiện bảng ghép. `gate/run_gate.py` giữ cả luật của phiên AI lẫn luật của hai tính năng.

Biết thêm: với cặp Dwarf và A7 này, sao của Dwarf có quầng to hơn và ít sao mờ hơn, nên ghép vào chưa chắc đẹp hơn. Đó là
chất lượng dữ liệu, không phải lỗi khớp. Có thể thêm thanh trọng số riêng cho từng stack.

## Tách Ha / RGB / nền để chỉnh riêng (tính năng 2, đã gộp vào main)

Làm trên nhánh `feature/tach-vung`, đã gộp vào main 2026-12-18, chưa đẩy lên GitHub. Chủ dự án đã xem ảnh tách lớp
M42 / M31 và chốt "đúng ý".

Dùng: trang Hoàn thiện → ô "Xem lớp" (Ảnh / Ha / RGB / Nền / Sao) và nhóm thanh "Ha và RGB". Code ở `components.py`,
gọi từ `finishing.finish_core` khi một thanh Ha/RGB khác 0; preview đo `ha_ref` trên ảnh cỡ thật lúc rảnh.

VERIFIED:
- Giả lập (`gate/components_synthetic.py`): tìm được 99,8 % Ha, không lấy tinh vân phản xạ, Ha = −1 còn 0,2 %,
  sao giữ nguyên, nền xê dịch 0,2 lần nhiễu. Đã đưa vào phần luật của gate.
- Ảnh thật: Orion D600 tách sạch (vòng Barnard, Đầu Ngựa vào Ha; lõi M42, M78 ở RGB); M42 Dwarf và M31 Dwarf
  (thiên hà dùng `ha_local`) đều ổn, kể cả khi kéo các thanh tới mức tối đa.
- Gate nhanh: M31 và Orion lệch 0/65535 sau mọi sửa.
- Giao diện: chụp màn hình offscreen đủ 5 kiểu xem và bảng chỉnh (không tràn ngang ở bề rộng 330 px).
- Render cỡ thật M42 Dwarf (3826×2160) với Ha +0,5 và Bão hoà RGB +0,5: 26 s, không lỗi. Chưa thử qua nút
  "Render đầy đủ" trong app (cùng hàm `finishing.finish`).

PENDING:
- Ảnh chụp kính lọc dual-band (Ha + OIII) chưa thử: khi đó nên tách thẳng theo kênh thay vì R − k·G.
- Có thể thêm: xuất từng lớp ra TIF riêng để chỉnh trong Photoshop.

## Nhánh `feature/pano`: pano Milky Way (tính năng 1, đang làm)

Làm ở worktree `.claude/worktrees/pano`. Chưa gộp, chưa đẩy. Bộ thử của chủ dự án:
`C:\Users\admin\Downloads\TX-20261218T111133Z-1-001\TX` (14 NEF, Nikon Z 8, 14 mm f/2.8, 20 s, ISO 6400, máy dựng dọc,
2 lượt × 7 tấm, bước xoay 15°, chụp 6,5 phút, hướng đông nam → nam, sống lưng núi và biển mây).

VERIFIED (ảnh nửa cỡ 4140 × 2760):
- Siril `platesolve` không giải được khung 14 mm (trường nhìn hơn 100°), kể cả khi đoán toạ độ. `widesolve.py` tự giải
  không cần toạ độ: 10/14 tấm trong khoảng 1,5 s mỗi tấm (90–120 sao, sai số 66–106″ trên pixel 128″, tiêu cự 14,40 mm,
  ảnh bị lật gương so với trời). 4 tấm có đèn bản làng sáng giải được khi đoán hướng theo hai tấm cạnh trong cùng lượt.
- `pano.py`: hai lượt tách theo khoảng nghỉ; trục xoay của từng lượt đo được (hai trục lệch nhau 16°, nên không phải đầu
  pano cân bằng). Ảnh ghép thử: bản căn theo sao có sao nét, sống núi bị nhân đôi; bản căn theo đất (bù 15,04°/giờ × hiệu
  giờ) có sống núi nét, sao thành vệt ngắn. Đúng như thiết kế trong thẻ nhớ pano-khong-dung-gps.

- Tách trời / đất tự động: ở chỗ các tấm chồng nhau, đo chúng lệch nhau bao nhiêu khi căn theo sao và khi căn theo đất
  (sao khớp khi căn theo sao, sống núi và đèn khớp khi căn theo đất). Một đường ranh chạy ngang cả pano, rồi bám vào mép
  trời sáng / núi tối, đèn bản làng luôn ở dưới đường. Ảnh 0,05°/điểm ảnh: sao tròn, sống núi nét, không chỉnh tay.

PENDING:
- Tiền cảnh rất gần (đất dưới chân) bị nhoè vì thị sai: máy không xoay quanh tâm ống kính. Cần nắn cục bộ hoặc chọn một tấm.
- Đỉnh vài ngọn núi xa còn hơi bóng đôi ở sát đường ranh.
- Trừ mức đen và cân màu, cân độ sáng giữa các tấm, cỡ thật, đường chân trời
  (trục trung bình mới là đoán đầu, cần thanh chỉnh tay).
- Bước pipeline và màn Nhập (nhận ra bộ pano: nhiều RAW ống rộng, phơi ngắn, khung xoay đều).
- Ảnh nửa cỡ đang ở thư mục tạm của phiên (`scratchpad/pano/b2`); làm lại bằng `convert -debayer` của Siril rồi thu nửa.

### Đưa pano vào app (chủ dự án chốt 2026-12-18, CHƯA LÀM: hết lượt dùng giữa chừng)

Kế hoạch đã chốt sau khi đọc code, phiên sau làm theo:
1. `pano.py` thành thư viện (bỏ `sys.argv`): giải từng tấm + giải theo tấm cạnh, tách lượt, trục xoay, lưới az/alt,
   lượt thô 0,1°/px (đường ranh trời/đất như hiện tại), lượt mịn từ FITS cỡ thật theo khối hàng, chỉ trong khung từng tấm.
2. `stages_pano.py`: bước `pano` (Siril `convert -debayer` với `bits=16`, giờ chụp lấy từ EXIF, tiêu cự từ EXIF +
   `camera.pixel_size`; tham số `res` = 0,6 độ phân giải gốc, `crop` = 'fill' hình chữ nhật phủ kín; ghi `pano.fits`,
   `sky_mask.fits`, `pano_info.json`; log `%% NN` cho thanh tiến trình; xoá FITS tạm khi xong). Thêm `sky_mask` vào
   `FILE_KEYS`. Bước `pano_finish` dùng module mới `nightscape.py` (cân trắng theo sao, nền trời trung tính, giảm quầng,
   sáng trời / sáng đất riêng, tông trời lạnh theo gu). Mẫu `presets.template('pano')` = pano → denoise (lite) → pano_finish → export.
3. Quét thư mục: `scan` đánh dấu bộ pano khi tiêu cự ≤ 35 mm và ảnh xem trước nhúng của các tấm liền nhau lệch nhau (> 8 % chiều ngang).
4. Màn Nhập (Stack): ô "Ghép pano" tự tích khi nhận ra; tích thì ẩn đối tượng / pixel / loại ảnh. `STAGE_NAMES`, `STAGE_WEIGHT`,
   thanh bước (QC = `pano`, Màu & nền tắt, Hoàn thiện = `pano_finish`).
5. Hoàn thiện: bảng thanh riêng cho pano (sáng trời, sáng đất, tương phản, điểm đen, nhiệt độ, sắc, bão hoà, tông lạnh,
   giảm quầng) + xem "Đường chân trời"; `PreviewThread` nhận `PanoPreview`. QC: bảng từng tấm (lượt, số sao, sai số).
6. Chạy thử 14 NEF trong app, gate, chụp màn hình thật, CHANGELOG, commit trên `feature/pano`.
