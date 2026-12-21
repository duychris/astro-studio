# Bàn giao

Cập nhật: 2026-12-21, Claude. Ghi đè file này khi trạng thái đổi; lịch sử nằm ở [CHANGELOG.md](CHANGELOG.md).

## Dải Ngân Hà kiểu "Màu thật" (Claude, 2026-12-21, nhánh feat/mw-mau-that, CHƯA gộp main)

Chủ dự án chê màu Milky Way ("tối hù + xám xịt", rồi "trời xanh tím quá, bỏ luật nền trời lạnh", "nhiều sao nhỏ gây rác",
"nhiều vùng black chết dữ liệu"). Thêm kiểu `natural` trong `milkyway.py`, mặc định cho dự án Dải Ngân Hà mới. Sửa lỗi KeyError 'file'
khi tạo dự án Stack + Dải Ngân Hà (`gui/app.py`). Số đo ảnh mẫu và luật mới: thẻ nhớ `memory/gu-anh-cua-chu-du-an.md`.

VERIFIED:
- Gate đạt 65 mục. Trên bộ d600a lc (6 NEF): trời trung tính, không đen chết, sao nhỏ còn khoảng 14 điểm sáng trên 1000 px
  (ảnh mẫu 10). Đã xem ảnh.

PENDING:
- Chủ dự án đã chọn tông trời 1 trung tính (`skytone=(1,1,1)`, mặc định) trong bảng 3 tông, 2026-12-21. Dải còn tối hơn mẫu (182 so với 213).
- Bộ D600 11 ảnh cũ: kiểu này cháy trắng (quầng sáng chân trời mạnh), lộ mép vùng stack bên phải, bóng cây xám bên trái. Cần tự
  đo độ sáng (`bright`) theo ảnh và che vùng ngoài dữ liệu như các kiểu cũ.
- Thử Cosmic Clarity sau bước tách trời đất (bản sao `lc_cc` trong scratch) đã chạy xong, chưa so.

## Bộ D600 Dải Ngân Hà: cắt khung, ảnh dọc, chế độ Stack (Claude, 2026-12-21, nhánh fix/d600-milkyway, đã gộp vào main 2026-12-21)

Chủ dự án thử 11 NEF Nikon D600 (20 mm, chụp dọc, có bám sao) bằng chế độ Stack: ảnh bị cắt hỏng và sai màu. Ba nguyên nhân:
`stages._edge_depth` coi thân cây là viền stack mỏng nên cắt còn một dải; app bỏ qua EXIF Orientation; chế độ Stack không có loại
Dải Ngân Hà nên ảnh đi đường tinh vân (kiểu "clean") và trời nâu đỏ.

VERIFIED:
- Bản sao dự án chạy trọn từ NEF tới ảnh xuất 4028x6020 (đứng), ở ba kiểu: đất ở dưới, không bị cắt, trời không đỏ. Đã xem ảnh.
- Bốn stack M31 của gate: bản đồ độ sâu giống hệt code cũ. Gate đạt (63 mục). Trang Nhập ảnh chụp offscreen: tự chọn đúng loại,
  ảnh xem trước đứng đúng chiều.

PENDING:
- Chủ dự án chưa xem. Dự án D600 của chủ dự án làm trước bản sửa nên vẫn hỏng: phải tạo lại dự án.
- Máy bám sao nên cây và cỏ nhoè thành bóng mờ (11 khung x 3 phút). Kiểu Xám đá làm vùng bóng cây bên trái sáng lên. Muốn đất nét
  thì cần stack đất riêng, không căn theo sao, rồi ghép theo đường chân trời.

## Milky Way có tiền cảnh (Claude, 2026-12-20, nhánh feature/milkyway-tien-canh, đã gộp vào main 2026-12-20)

Đã vào app với ba kiểu A13, A7, A8. Chủ dự án nhắn "bỏ cái cuối đi"; Claude hiểu là bỏ A10 (ASSUMPTION). Cách làm, số đo và chỗ hỏng:
[nghien-cuu/milkyway-tien-canh.md](nghien-cuu/milkyway-tien-canh.md).

VERIFIED:
- result1 chạy trọn từ file gốc tới ảnh xuất 4871x3236 ở ba kiểu: khớp bản chủ dự án đã xem (lệch trung bình khoảng 1/255, 99 % dưới 6/255).
- Ba ảnh cắt từ pano Tà Xùa và Mù Cang Chải, không định vị được sao: vẫn ra ảnh. Mù Cang Chải đẹp, giữ được cây và ruộng bậc thang.
- Mọi thanh trượt làm đổi ảnh, hoàn tác và đổi kiểu đúng (`gate/gui_milkyway.py`, offscreen). Trang và ảnh pano giống hệt trước. Gate đạt.

PENDING:
- Chủ dự án chưa dùng thử trong app.
- Đường chân trời sai khi có biển mây hoặc đèn sát núi (cắt Tà Xùa TX2: núi bị gãy bậc). Cần cho kéo điểm bằng tay.
- Chưa thử: RAW đơn, TIFF, ảnh dọc, ảnh không có đất.
- Cần một bộ RAW chụp chân máy cố định để làm phần stack trời và đất riêng.

## Thanh trượt đúng nghĩa, câu chữ (Claude, 2026-12-20, nhánh fix/thanh-truot-cau-chu, đã gộp vào main 2026-12-20)

Chủ dự án: thanh trượt chưa khoa học và đơn giản, vd. "Tông nền lạnh", và dịch kém. Bảng `SLIDERS` trong `gui/app.py` có thêm cột
(a, b): số hiện ra = a * giá trị engine + b; `SliderRow` tự đổi, engine và `project.json` không biết gì. Giá trị không có thanh nằm ở `_rest`.

VERIFIED:
- 13 lần lưu bước hoàn thiện trong các dự án thật và 300 bộ số ngẫu nhiên: bản cũ và mới gửi cùng tham số tới engine.
- Đo hai đầu của mọi thanh ở cả ba kiểu trên 006: đúng chiều như tên gọi. Đã xem ảnh chụp mọi trang, pano và cửa sổ 1100x640. Gate đạt.

PENDING:
- Chủ dự án chưa xem tên mới. Nửa phải của "Màu nền" (vàng ấm) là phần mới, chưa ai duyệt về gu.

## San nền làm sáng góc (Claude, 2026-12-20, nhánh fix/san-nen-goc, đã gộp vào main 2026-12-20)

`stages.fit_background` gọi `_fit_surface`; khi một vùng bị loại ở mép hoá ra là trời thì khớp lại với bậc cao hơn 2.

VERIFIED:
- 006 ép bật San nền, ảnh hoàn thiện kiểu Nền tối: góc so với giữa ảnh từ 17974 và 15489 còn 812 và 839 (đơn vị 1e-5; tắt San nền là
  714 và 570). Đã xem ảnh.
- M42_D600, Orion_A7, M42, 024, 076 và dữ liệu gate M31, Orion: mặt nền giống hệt code cũ từng điểm. Gate nhanh đạt; code cũ trượt
  mục kiểm góc mới.

PENDING:
- Còn sót: góc sáng dính liền với tinh vân ở mép thì app không nhận ra, kết quả như cũ. Tinh vân mờ nằm đúng góc sáng có thể bị trừ bớt.
- Ở 006, khoảng 60 px ngoài cùng của bốn chóp góc hơi tối.
- Chưa chạy qua giao diện app và chưa thử trên ảnh 009.

## Rà soát giao diện, thanh trượt theo lớp (Claude, 2026-12-20, nhánh fix/ra-soat-giao-dien, đã gộp vào main 2026-12-20)

Chủ dự án yêu cầu: gộp thanh trượt vào phần xem lớp cho gọn. Bảng lớp ở `gui/app.py`: `LAYERS`, `GROUPS`.

VERIFIED:
- Cửa sổ thật vẽ offscreen, giả lập chuột: bấm, kéo, lăn, nhấp đúp, hoàn tác, đổi trang, đổi dự án, Ctrl+R. Mọi thanh đều làm đổi
  ảnh của lớp chứa nó, ở cả ba kiểu. Đã xem ảnh chụp mọi trang, cả pano, cửa sổ 1100x640 và dự án mất tệp trung gian.
- Touchpad: gửi đúng thông điệp cuộn ngang và dọc của Windows vào cửa sổ thật. Kéo trong lúc theo dõi vị trí mọi thành phần: không gì
  xê dịch, ở 1536x816, 1100x640 và trang pano. Chưa thử bằng ngón tay thật (quán tính của touchpad sau khi nhấc tay: ASSUMPTION là ổn).
- Code cũ và mới ra cùng ảnh từng điểm trên ảnh 006 ở ba kiểu, kể cả khi kéo Ha, RGB, nhiệt độ màu. Gate nhanh đạt.

PENDING:
- Chủ dự án chưa dùng thử bản mới.

## Định vị sao (Claude, 2026-12-20, nhánh fix/dinh-vi-chac, đã gộp vào main 2026-12-20)

Nguyên tắc chủ dự án chốt: bước này hỏng thì app vẫn phải ra ảnh. `st_solve` không bao giờ làm dừng dự án (chỉ thiếu file đầu
vào mới là lỗi); `meta.solved = False` báo cho bước cân màu dùng `starcolor.py` và cho trang Chạy hiện ô nhắc màu vàng.

VERIFIED:
- Bốn TIFF DeepSkyStacker của chủ dự án (006, 009, 024, 076), từ file gốc, không nhập gì: định vị 10–16 giây, cân màu PCC chạy.
  076 với tên, tiêu cự và cỡ pixel đều sai vẫn ra đúng (81 giây).
- 41 khung và stack Dwarf thật (có cả khung máy đã loại, hai khung nhìn 3° và 45°): 32 đúng, mỗi khung 10–18 giây; 9 khung còn
  lại không có trời sao để dò (mây, mái nhà, trời cháy trắng; đã mở cả 9 ra xem), app trả lời "không tìm ra".
- `gate/bench_solve.py`, ảnh thật bị làm hỏng: 6 ảnh, 102/102 đúng (mất nét, kéo vệt, nhiễu, lật gương, kéo sáng, điểm nóng,
  viền đen, đèn phố, cắt còn 5° tới 1°; sao ngẫu nhiên không lần nào "tìm ra"). Khung từ 2° trở lên 6–36 giây, khung 1–1,5° 44–88 giây.
- Không có vị trí: cân màu theo sao trong ảnh 006 ra R 0,49 G 0,90 B 1 (theo danh mục: 0,47 0,87 1). Ảnh giả không định vị được chạy
  tới bước xuất; đã xem trang Chạy và Màu & nền. Siril bị ép lỗi: app tự ghi toạ độ, PCC của Siril nhận.
- Gate nhanh đạt, có mục kiểm "không có vị trí thì dự án vẫn đi tiếp".

PENDING:
- Màu mốc `starcolor.REF` lấy từ 7 stack; có thể lệch khoảng 10–15 % so với danh mục ở vùng nhiều bụi.
- Khung hẹp dưới 1° khi không biết gì: có thử trong code nhưng chưa có ảnh thật để kiểm. Máy không có danh mục Gaia của Siril
  thì không tự dò được, đi thẳng sang cân màu theo sao trong ảnh.
- Siril báo cân màu của 024 và 009 "imprecise"; chưa chấm màu trên ảnh hoàn thiện.

## Sửa độ bền, kiểu "Nền tối", tên SkyRadar Astro Studio (Claude, 2026-12-19, đã gộp vào main từ fix/do-ben)

VERIFIED:
- Siril chạy bằng cấu hình riêng: `gate/run_gate.py --full` đạt (m31_full lệch 0); stack lại 7 RAW D600 và cân màu M42 Dwarf
  trùng từng điểm ảnh với bản cũ; tệp cấu hình của người dùng không đổi sau khi chạy.
- Thiếu phổ sao (thử toạ độ NGC 7000, M8 trên ảnh M42): chuyển sang PCC. Đây là thử đường chạy, chưa chấm màu trên ảnh thật.
- Kiểm tra công cụ, trang Xuất, trang Màu & nền, ảnh xem trước về muộn: đã chạy và xem ảnh chụp offscreen.
- Kiểu Nền tối: so ba cặp cùng dữ liệu với bản làm tay (`dwarf_m42_hoorgb_work`, `result_edit_work`, `orion70_edit_work`
  trong SynologyDrive/Pictures). Lốm đốm 8 điểm ảnh ở nền Dwarf: 0,89 (bản cũ) → 0,24; làm tay 0,31. Xem trước lệch ảnh thật 0,003.
  Gate nhanh đạt sau thay đổi này. Ảnh: `M42_Astro_v3`, `Orion_A7_v3`, `M42_D600_v2`; tham số cũ ở `project_truoc_nen_toi.json`.

PENDING:
- Chủ dự án chấm ba ảnh mới. (Nền tối đã là mặc định cho dự án tinh vân mới, chủ dự án chốt 2026-12-19: `presets.DEFAULT`.)
- Tên SkyRadar Astro Studio, logo, slogan: đã gắn và xem ảnh chụp. Logo lấy từ `sky_radar/branding/icon.png` (repo khác, chỉ đọc).
  Trước khi phát hành: hỏi chủ dự án logo và tên SkyRadar có theo GPL như code không.
- Chưa thử Nền tối trên thiên hà. Bản làm tay của Dwarf pha thêm Ha/OIII từ khung dual-band nên màu đậm hơn; app chưa có bước đó.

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

Làm trên nhánh `feature/khop-pixel-wcs`, đã gộp vào main 2026-12-18, đã đẩy lên GitHub 2026-12-19. Thứ tự chủ dự án chốt: 3 → 1 (pano), 2 sau.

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

Làm trên nhánh `feature/tach-vung`, đã gộp vào main 2026-12-18, đã đẩy lên GitHub 2026-12-19. Chủ dự án đã xem ảnh tách lớp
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

## Pano Dải Ngân Hà (tính năng 1, đã gộp vào main)

Làm trên nhánh `feature/pano`, đã gộp vào main 2026-12-19 theo lời chủ dự án, đã đẩy lên GitHub 2026-12-19.

Dùng: trang Nhập → Stack → chọn thư mục RAW; ô "Ghép pano Dải Ngân Hà" tự tích. Chuỗi bước: `pano` → `denoise` (Nhanh) →
`pano_finish` → `export`. Vai trò từng file ở bảng trong AGENTS.md; bẫy ở
[memory/pano-khong-dung-gps.md](../memory/pano-khong-dung-gps.md).

Hai bộ thử của chủ dự án (dự án đã chạy ở `C:\Users\admin\Pictures\AstroStudio`):

| | Bộ 1 `Pano_TX_20261219` | Bộ 2 `Pano_MCC_20261219` |
|---|---|---|
| Ảnh | 14 NEF, Nikon Z 8, 14 mm, 20 s, 2 lượt × 7 | 12 NEF, Nikon D810, 14 mm: 7 × 20 s cho trời, 5 × ~122 s cho đất |
| Định vị sao | 14/14 (4 khung nhờ khung bên cạnh) | 12/12 |
| Sao còn lệch (điểm ảnh, ảnh nửa cỡ) | 0,21 trung vị, 95 % dưới 0,83 | 0,16 trung vị, 95 % dưới 0,88 |
| Ảnh ra | 17 MP, 170° × 84° | 13 MP, 181° × 79° |
| Thời gian (i9-10880H) | khoảng 10 phút | khoảng 7 phút |

VERIFIED:
- Gate PASS ngày 2026-12-19 (M31 và Orion lệch 0/65535), gồm 9 luật pano mới.
- Cả hai bộ chạy trọn bốn bước; đã xem ảnh cuối và vùng cắt 100 %: sao tròn, không nhân đôi kể cả ở hai mép; rặng núi sắc.
  Đỉnh núi phẳng có bậc ở mép phải bộ 1 là thật (đã đối chiếu NEF gốc), không phải lỗi ghép.
- Ảnh chụp offscreen các trang Nhập, QC, Chạy, Màu & nền, Hoàn thiện (`gate/gui_pano.py`). Tạo dự án từ trang Nhập cho
  đúng chuỗi bước đã chạy. Chiều của Xoay ngang và Cong chân trời kiểm bằng số.
- Bản xem trước lệch ảnh thật 0,0015 (thang 0..1) trên bộ 2; thanh trượt phản hồi khoảng 1 giây.
- Nút Render đầy đủ và Ghép lại chạy đúng trong app (thử trên bản sao bộ 2, tắt khử nhiễu: 15 giây và 172 giây).

PENDING:
- Chủ dự án chưa chấm độ sáng trời và màu đất của hai ảnh; nếu có ý kiến thì chỉnh mặc định trong `nightscape.py`.
- Chưa thử trên máy Canon, Sony hay ống kính không ghi tiêu cự (khi đó màn Nhập hỏi tiêu cự). Chưa thử tiêu cự trên 14 mm.
- Trục xoay hai lượt của bộ 1 lệch nhau 16° (đầu máy không cân bằng), nên chân trời là ước lượng từ trung bình hai trục.
- Đường chân trời ở chỗ mây hoà vào trời có bậc đứng (bộ 1, bên trái). Trong ảnh không thấy vì phần này được hoà mềm.
- Khử nhiễu làm đất tối ở tiền cảnh hơi bệt. Có thể thêm độ mạnh khử nhiễu riêng cho đất.
- Kéo thanh Giảm quầng sáng phải tính lại từ đầu, chậm hơn các thanh khác (vài giây).
