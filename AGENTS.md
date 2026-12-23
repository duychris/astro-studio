# AGENTS.md — SkyRadar Astro Studio

> Nguồn sự thật cho mọi agent (Claude, Codex, Gemini). Đổi kiến trúc hay quy trình thì sửa file này luôn.
> Cập nhật: 2026-12-18.

## 0. Đây là gì

App Windows (Python + PyQt6) xử lý ảnh thiên văn từ RAW đến ảnh hoàn thiện. App tự gọi Siril
(GraXpert chỉ cho dự án cũ); khử nhiễu, làm nét, tách sao và phần hoàn thiện (kéo giãn, màu, nền trời, sao) là code Python riêng.
Người dùng cuối không cần biết các công cụ đó.

**Chủ dự án** chụp ảnh thiên văn, quyết định sản phẩm và gu ảnh; agent lo toàn bộ kỹ thuật.
- Trả lời bằng **tiếng Việt**, ngắn, dễ hiểu, không bắt đọc code.
- **Tự làm mọi bước, kể cả bấm GUI.** Chỉ nhờ chủ dự án khi cần đăng nhập.

## 1. Đọc gì trước

1. File này.
2. [docs/HANDOFF.md](docs/HANDOFF.md): việc đang dở, đã kiểm gì, chưa kiểm gì.
3. [memory/MEMORY.md](memory/MEMORY.md): mục lục quyết định, gu ảnh, bẫy đã gặp. Chỉ mở thẻ liên quan.
4. Khi sửa giao diện: [docs/design-v0.2.md](docs/design-v0.2.md). Khi bàn hướng đi: [docs/roadmap.md](docs/roadmap.md).

## 2. Luật cứng

1. **Không di chuyển, đổi tên hay ghi đè file ảnh gốc.** Xuất bản mới thì đặt tên `_v2`, `_v3`, giữ bản cũ.
2. **Ảnh đã duyệt không được đổi.** Sửa engine xong phải chạy `gate/run_gate.py`. M31 phải khớp từng pixel.
   Tham số mới phải có mặc định = không đổi gì.
3. **Không tăng `version` của một bước nếu kết quả mặc định không đổi.** Tăng `version` làm mọi dự án cũ phải chạy
   lại từ bước đó, mất nhiều phút. Ngược lại, nếu kết quả đổi thì bắt buộc tăng.
4. **Xin phép trước khi tải bất cứ thứ gì**: nêu tên file, nguồn, dung lượng.
5. **Không ghi cứng đường dẫn công cụ.** Mọi đường dẫn đi qua `tools.py`, để sau này thay bằng bản đi kèm bộ cài.
6. **Chỉ dừng tiến trình do mình mở.** Agent khác có thể đang chạy Python/Siril trên cùng máy.
7. **Không commit** ảnh, FITS, model AI, log, mật khẩu hay khoá. `git add` từng file; cấm `git add -A`, reset cứng, force-push.
8. Nói đúng trạng thái: VERIFIED (đã chạy và xem), COMPLETED_UNVERIFIED, PENDING, ASSUMPTION.
9. Giao diện: theo `docs/design-v0.2.md`, chữ tiếng Việt viết qua `tr()` và có bản tiếng Anh trong `gui/en.py`, và phải xem ảnh chụp màn hình thật trước khi báo xong.
   App chỉ có giao diện tối (chủ ý: nền xám trung tính để chấm màu ảnh), nên không kiểm bản sáng.
10. **Code theo GPL-3.0-or-later** (`LICENSE`). Thư viện mới phải hợp GPL-3 (MIT, BSD, Apache-2.0, LGPL, GPL);
    gặp giấy phép khác hoặc "cấm thương mại" thì hỏi trước. Ghi vào `THIRD_PARTY.md`.

## 3. Chạy

```powershell
$py = "$env:LOCALAPPDATA\siril\venv\Scripts\python.exe"
& $py -s -m astrostudio tools          # kiểm công cụ
& $py -s -m astrostudio gui            # mở app (hoặc nhấp đúp "SkyRadar Astro Studio.cmd")
& $py -s gate/run_gate.py              # kiểm trước khi commit nếu có sửa engine
& $py -s gate/run_gate.py --full       # thêm cả chuỗi M31 từ stack
```

Chạy từ thư mục gốc của repo. Phải có `-s` để không dính gói Python của người dùng.
Không có `gate/data/` (máy khác) thì gate chỉ chạy phần luật; xem [gate/README.md](gate/README.md).
**Kiểm vừa đủ với phần đã sửa** (chủ dự án chốt 2026-12-23):
- Sửa engine (mọi file trong `astrostudio/` ngoài `gui/`), hoặc nâng thư viện, Siril: chạy đủ gate.
- Chỉ sửa `gui/` hoặc chữ trên giao diện: chạy `gui_*.py` của phần đó và `i18n_check.py`, xem ảnh chụp; không cần `run_gate.py`.
- Chỉ sửa tài liệu, thẻ nhớ: không cần chạy gì.
- `gui/` mà đổi tham số ghi vào dự án, giá trị mặc định hay chuỗi bước thì tính là sửa engine. Không chắc thì chạy gate.

Chạy gate từ một worktree thì đặt `$env:ASTRO_GATE_DATA` trỏ tới `gate\data` của thư mục repo chính.
Cài máy mới: [setup/README.md](setup/README.md).

## 4. Kiến trúc

Dòng chảy: GUI hoặc CLI → `Project` → từng bước trong `stages*.py` → công cụ ngoài qua `siril.py`.

| File | Vai trò |
|---|---|
| `cli.py` | Lệnh `new`, `run`, `status`, `finish`, `gui`, `tools` |
| `project.py` | `project.json`, cache từng bước, chạy tiếp. Khoá cache = khoá bước trước + tên bước + tham số + `version` |
| `stages.py` | Các bước chung, gồm `combine`, `bge`, `solve`, `spcc`, `denoise`, `sharpen`, `starnet`, `flatten_bg`, `finish`, `export` |
| `stages_camera.py` | `stack_camera`: RAW máy ảnh + dark/flat/bias tuỳ có; ảnh TIF (đã có màu) thì đưa về tuyến tính theo hồ sơ màu rồi stack thẳng, không debayer |
| `stages_pano.py` | Pano Milky Way: `pano_align` (RAW → căn các tấm, nặng, chạy một lần) và `pano_view` (dựng ảnh theo kiểu chiếu, độ xoay, khung cắt, cỡ; chạy lại nhanh), sau đó là `starnet`, `mw_layers`. Bước cũ `pano` và `pano_finish` chỉ còn cho dự án cũ |
| `stages_trails.py`, `trails.py` | Vệt sao: `star_trails` (RAW chụp liên tục, máy đứng yên → lớp trời trung bình, vệt, ánh đèn, giờ của từng điểm vệt; nặng, chạy một lần) và `trails_finish` (thanh chỉnh, kiểu vệt) |
| `stages_timelapse.py`, `timelapse.py`, `video.py` | Timelapse: `timelapse_prep` (RAW hoặc JPG/TIF → proxy tuyến tính 16-bit, mặt nạ trời, EXIF), `timelapse_finish` (deflicker, bù Holy Grail + keyframes PCHIP, vệt sao mọc dần / sao chổi, Ken Burns), `timelapse_export` (xuất MP4 H.264 qua FFmpeg, tuỳ chọn giữ chuỗi ảnh) |
| `panoview.py` | Khung hình của pano: bốn kiểu chiếu, tính khung cắt, bản xem nhanh cho trang Kiểm tra khung |
| `widesolve.py`, `panosolve.py`, `pano.py` | Phần tính của pano: định vị sao khung rất rộng không cần toạ độ; tách lượt, trục xoay, lưới phương vị / độ cao; cân sáng, đường chân trời, ghép trời theo sao và đất theo hiệu giờ chụp |
| `stages_milkyway.py`, `milkyway.py` | Một ảnh Dải Ngân Hà có tiền cảnh: `mw_split` (tìm chân trời, định vị, cân màu) và `mw_finish` (ba kiểu ảnh; màu trời là màu nhuộm theo kiểu, không phải màu đo) |
| `mwlayers.py` | Bước `mw_layers`, mặc định cho dự án Dải Ngân Hà mới: mọi thanh ở 0 thì ảnh chỉ qua một đường cong chung (trung tính như Sequator); thanh trượt riêng cho Ngân Hà, Ha, nền trời, sao, mặt đất. `mw_finish` (bốn kiểu ảnh) chỉ còn cho dự án cũ |
| `nightscape.py` | Hoàn thiện ảnh phong cảnh đêm (pano): chỉnh trời và đất riêng, sát chân trời thì hai phần chịu cùng một mức để không lộ ranh |
| `stages_wcs.py`, `wcsalign.py` | Bước `combine` với `align: wcs`: ghép stack từ mọi máy, mọi đêm theo plate solve. Chiếu lên một lưới pixel, độ sáng và màu cân theo sao, chênh lệch nền khớp trên vùng trời trống |
| `badframes.py` | Tìm ảnh light bị đèn, vạch sáng, mảng sáng lạ; chỉ báo, người dùng chọn bỏ (`skip` của `stack_camera`) |
| `mosaic.py` | Mosaic DSO: nhận ra các ô trời cạnh nhau (`layout` cho stack, `split` cho ảnh thô), ghép các ô (`join`, gọi từ `stages_wcs.py`) |
| `camera.py`, `scan.py` | Đọc EXIF, nhận loại frame, quét thư mục nhập |
| `colour.py` | Ma trận màu máy ảnh → sRGB cho mọi loại file; `camera.true_colour` và `true_sky_colour` áp nó |
| `starless.py` | Tách sao tự viết, bước `starnet` (tên giữ từ thời StarNet2 vì dự án đã lưu có tên này) |
| `lens.py` | Lỗi của ống kính: căn sao có bù méo, điểm nóng, lệch màu đỏ/lam, ám màu nền trời |
| `detail.py` | Khử nhiễu, làm nét sao, làm nét tinh vân sau tách sao; không AI. Thay Cosmic Clarity. Dự án cũ: `Project.modernise` đổi bước sắp chạy lại, bước đã xong giữ nguyên |
| `background.py` | Gỡ nền tự viết, cách `astro` của bước `bge` (thay GraXpert; dự án cũ dùng GraXpert vẫn chạy) |
| `finishing.py`, `post.py` | Kéo giãn, màu, nền, sao; cắt, xoá bụi, tối góc |
| `cleanlook.py` | Kiểu ảnh "Nền tối" (`look: clean`): thay nửa đầu của bước hoàn thiện, đo theo nhiễu nền nên dùng chung cho mọi máy |
| `blindsolve.py` | Tự dò ảnh chụp vùng trời nào khi thiếu toạ độ và tên; `stages.solve_image` gọi nó trước Siril |
| `downloads.py`, `gui/data.py` | Tải danh mục sao Gaia cho máy chưa có: tải tiếp được, kiểm SHA-256; khối mời tải ở trang Dự án và trang Chạy |
| `updates.py`, `gui/update.py` | Bản mới của app: hỏi `studio.skyradar.vn/update.json`, kiểm chữ ký RSA, tải qua `downloads.py`, đóng app rồi để trình cài chạy và mở lại. Phát hành bằng `setup/release.py` (xem `setup/README.md`) |
| `components.py` | Tách ảnh không sao thành Ha (phần đỏ dư so với màu sao), RGB (phần còn lại của đối tượng) và nền, cho các thanh "Ha và RGB". Mọi thanh = 0 thì không chạy |
| `stackfile.py` | Xuất ảnh vừa ghép (stack, pano) ra `output/` trước các bước chỉnh; không phải một bước nên không đổi khoá cache |
| `presets.py` | Giá trị đã duyệt (`nebula`, `galaxy`), `clean` là mặc định (`DEFAULT`) và mẫu chuỗi bước |
| `preview.py` | Xem trước ảnh nhỏ cho thanh trượt, lưu đệm nửa đầu |
| `cleanup.py` | Dọn tệp trung gian: bước đã dọn (`cleaned` trong `project.json`) chỉ tính là xong khi bước ngay sau còn xong, xem `Project.valid` |
| `siril.py` | Chạy siril-cli bằng tệp cấu hình riêng (`-i siril.ini`) |
| `winjob.py` | Gắn tiến trình con vào Job của Windows: dừng app là Siril dừng theo |
| `gui/` | `app.py` (cửa sổ, menu, thanh bước, `main`), `common.py` (tiện ích, luồng nền, `BadFrames`), `pages/` (7 mixin theo trang: `project.py`, `importing.py`, `framing.py`, `run.py`, `colour.py`, `finish.py`, `export.py`), `widgets.py`, `theme.py` (màu, chữ), `i18n.py` và `en.py` (tiếng Anh) |

**Thêm một bước:** viết hàm có `@stage('ten')` trong `stages.py`, thêm vào mẫu ở `presets.py`, rồi vào
`STAGE_NAMES`, `STAGE_WEIGHT` trong `gui/common.py` và nhóm trạng thái trong `gui/app.py`.
**Thêm chữ trên giao diện:** `tr('Câu tiếng Việt')`, có số thì `tr('{n} ảnh').format(n=n)` (không dùng f-string), rồi thêm tiếng Anh vào
`gui/en.py`. Engine cứ viết tiếng Việt; câu mới của engine cũng cần một dòng trong `ENGINE`. Kiểm bằng `gate/i18n_check.py`.
**Thêm một thanh trượt:** thêm vào `finishing.DEFAULTS` (mặc định = không đổi gì), thêm `SliderRow` trong `gui/pages/finish.py`;
nếu chỉ ảnh hưởng nửa sau thì thêm cả vào `POST_KEYS` để xem trước nhanh.

## 5. Làm chung nhiều agent

- Commit có tiền tố `[Claude]`, `[Codex]` hoặc `[Gemini]`. Nhánh `main` phải luôn qua gate (kiểm theo mục 3); việc lớn làm nhánh riêng.
- `git pull` và xem `git status` trước khi sửa. Thấy thay đổi không phải của mình thì để yên và báo.
- Xong một đợt: cập nhật `docs/CHANGELOG.md` và `docs/HANDOFF.md`. Bài học dùng lại được thì ghi thẻ trong `memory/`
  kèm một dòng trong `memory/MEMORY.md`. Kho nhớ duy nhất của dự án là `memory/` trong repo này.
  Trên PC Windows của chủ dự án, bộ nhớ tự động của Claude đã nối (junction) vào đúng thư mục này; máy khác xem cách nối ở
  README của repo `skyradar-memory`. Không xoá hay dời thư mục repo khi đang nối.
- Đẩy code lên GitHub không phải phát hành. Làm bộ cài, đưa công khai hay đổi repo sang public đều cần chủ dự án đồng ý.
