# AGENTS.md — SkyRadar Astro Studio

> Nguồn sự thật cho mọi agent (Claude, Codex, Gemini). Đổi kiến trúc hay quy trình thì sửa file này luôn.
> Cập nhật: 2026-12-24.

## 0. Đây là gì

App Windows và macOS (Python + PyQt6) xử lý ảnh thiên văn từ RAW đến ảnh hoàn thiện. Mọi bước là code của app
(từ 0.3.9 không còn gọi Siril, GraXpert); đồ ngoài chỉ có LibRaw để đọc RAW và FFmpeg để xuất video. **Đừng đưa Siril trở lại lõi app.**
Người dùng cuối không cần biết các công cụ đó.

**Chủ dự án** chụp ảnh thiên văn, quyết định sản phẩm và gu ảnh; agent lo toàn bộ kỹ thuật.
- Trả lời bằng **tiếng Việt**, ngắn, dễ hiểu, không bắt đọc code.
- **Tự làm mọi bước, kể cả bấm GUI.** Chỉ nhờ chủ dự án khi cần đăng nhập.

## 0.1. TRIẾT LÝ APP: luật cao nhất, đọc trước khi đụng một dòng code nào về ảnh

> Chủ dự án, 2026-12-23: "Stack và edit một cách đơn giản. User cần file stack sạch sẽ, cung cấp các công cụ chỉnh sửa tích hợp sẵn
> vào slider để ra ảnh ưng ý. Tao KHÔNG YÊU CẦU mày ra ảnh mà mày cho là đẹp trước khi user can thiệp vào slider. GIỮ ĐÚNG NGUYÊN TẮC CỦA RAW."

Áp cho mọi loại ảnh ở dự án mới: Dải Ngân Hà, DSO, pano, vệt sao, timelapse. Mục này trái với thẻ nhớ, chú thích trong code hay ý của agent thì
**theo mục này**. Riêng ảnh Orion, M31 đã duyệt và dự án cũ giữ nguyên kết quả (luật 2, 3 ở mục 2).

1. **Ra file stack sạch, thế thôi.** Mọi thanh trượt ở 0 thì ảnh đúng là file stack: sáng như lúc chụp, xem bằng đường sRGB chuẩn. Đẹp là việc của người dùng.
2. **CẤM đổi màu ở phần xử lý trước** (từ lúc mở ảnh tới hết khử nhiễu, làm nét). Chủ dự án, 2026-12-24: "Cấm đổi màu chỉ ở bước pre-processing thôi". Ở trang Hoàn thiện thì người dùng đổi thoải mái, và nút **Tự động** được cân cả WB vì chính họ bấm. RAW: cân trắng máy ghi lúc chụp và ma trận màu của hãng (`colour.maker`), không thêm gì. TIF, JPG: giữ màu có sẵn trong file.
   Không kéo nền trời về xám, không sửa màu đèn, sương, sao, không tăng bão hoà.
   **Ngoại lệ duy nhất, ảnh Ngân Hà từ RAW** (chủ dự án, 2026-12-24, quyết định sau cùng, thay lệnh bỏ cân trắng theo sao cùng ngày): "Vậy trả lại bước cân bằng màu. Trời cân màu theo sao, đất thì cân riêng."
   Làm ở `starwhite.py`: đo sao trên cảm biến trần, không đo trên ảnh đã giải màu (sao nhỏ ở đó dư đỏ và lam, cân theo là cả ảnh ngả lục). Chỉ đổi màu, không đổi độ sáng.
   Pano, vệt sao, timelapse và file TIF, JPG vẫn giữ màu có sẵn.
3. **CẤM dìm tối, CẤM đẩy sáng, CẤM tự thêm tương phản.** Vùng tối là nơi stack có công nhất: không trừ mức đen, không ép bóng. Tiền cảnh không bao giờ tối hơn bản stack.
   Độ sáng tính theo mức cháy sáng của cảm biến, không theo điểm sáng nhất hay tối nhất trong bản stack: Siril (tới 0.3.8) co giãn theo hai điểm đó nên ảnh D4 từng tối mất 35 %.
   "Không trừ mức đen" là nói về bóng của ảnh. Mức đen của **cảm biến** (số máy ghi khi không có ánh sáng: Z6 1008, Sony 512, Canon 2048 nhưng 5D là 128, D4 0; dự án mới hỏi LibRaw cho đúng file, `camera.raw_black(own=True)`) thì phải trừ đúng bằng số đó trước khi cân trắng,
   như mọi phần mềm RAW; quên trừ thì vùng tối ra tím (`stages_camera._shot_light`, tham số `as_shot`).
4. **BẮT BUỘC có, và chỉ được làm sạch:** gỡ tối góc, khử nhiễu, làm nét. Ba bước này không được làm đổi ánh sáng và màu sắc:
   gỡ tối góc chỉ bù phần ống kính làm tối, ba kênh nhân cùng một hệ số, áp đều cả khung như hồ sơ ống kính (không chỗ nào tối đi, giữa ảnh giữ nguyên); khử nhiễu và làm nét phải giữ nguyên độ sáng và màu trung bình của từng vùng.
5. **Vùng đất: AI tô sẵn khi người dùng tích ô, người dùng sửa bằng cọ.** Chủ dự án, 2026-12-24: "Khi user tick chọn: Giữ mặt đất - AI tự bôi phần trời và đảo ngược mặt nạ để trên nguyên tắc
   vẫn là giữ mặt đất, user có thể modify bằng cọ". Máy chưa có model thì người dùng tô tay. Không tích thì cả ảnh ghép theo sao, không tách, không dán gì vào. Các bước xử lý không bao giờ tự đoán đất:
   chúng chỉ dùng vùng đã hiện trên màn hình cho người dùng thấy và sửa.
   Mở rộng 2026-12-25 (chủ dự án: "Làm cả 3"): ở timelapse và vệt sao app tự tìm vùng đất lúc chạy (AI nếu có, cộng vệt sao), người dùng xem và sửa bằng nút "Sửa vùng đất…"; và "Khoanh cả vật" chỉ chạy khi người dùng bấm vào một chỗ hay chọn một tên.
6. **Đơn giản trước.** Đừng thêm thuật toán hay AI để đoán thay người dùng. (Chỗ chủ dự án đã cho phép: tô đất ở luật 5, nút Tự động khi bấm.) Thiếu thứ gì để ra ảnh đẹp thì thêm thanh trượt, giá trị 0 = không đổi.
7. **Đo rồi mới nói.** Đụng vào màu, sáng, tối thì đo với bản stack trước và sau từng bước. Ba bài kiểm `as_shot`, `as_shot_more`, `light_of_the_frames` trong `gate/run_gate.py` canh các luật này:
   nó đỏ thì sửa code, không sửa bài kiểm.

## 1. Đọc gì trước

1. File này.
2. [docs/HANDOFF.md](docs/HANDOFF.md): việc đang dở, đã kiểm gì, chưa kiểm gì.
3. [memory/MEMORY.md](memory/MEMORY.md): mục lục quyết định, gu ảnh, bẫy đã gặp. Chỉ mở thẻ liên quan.
4. Khi sửa giao diện: [docs/design-v0.2.md](docs/design-v0.2.md). Khi bàn hướng đi: [docs/roadmap.md](docs/roadmap.md).

## 2. Luật cứng

1. **Không di chuyển, đổi tên hay ghi đè file ảnh gốc.** Xuất bản mới thì đặt tên `_v2`, `_v3`, giữ bản cũ.
2. **Ảnh đã duyệt không được đổi.** Có sửa engine thì phải qua gate đủ trước khi gộp vào `main` (mục 3). M31 phải khớp từng pixel.
   Tham số mới phải có mặc định = không đổi gì.
3. **Không tăng `version` của một bước nếu kết quả mặc định không đổi.** Tăng `version` làm mọi dự án cũ phải chạy
   lại từ bước đó, mất nhiều phút. Ngược lại, nếu kết quả đổi thì bắt buộc tăng.
4. **Xin phép trước khi tải bất cứ thứ gì**: nêu tên file, nguồn, dung lượng.
5. **Không ghi cứng đường dẫn công cụ.** Mọi đường dẫn đi qua `tools.py`, để sau này thay bằng bản đi kèm bộ cài.
6. **Chỉ dừng tiến trình do mình mở.** Agent khác có thể đang chạy Python trên cùng máy.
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
& $py -s gate/run_gate.py              # gate đủ: một lần, trước khi gộp nếu có sửa engine
& $py -s gate/run_gate.py --full       # thêm cả chuỗi M31 từ stack
```

Chạy từ thư mục gốc của repo. Phải có `-s` để không dính gói Python của người dùng.
Không có `gate/data/` (máy khác) thì gate chỉ chạy phần luật; xem [gate/README.md](gate/README.md).
**Chỉ chạy gate khi cần, vừa đủ với phần đã sửa** (chủ dự án chốt 2026-12-23, nhắc lại 2026-12-26):
- Sửa engine (mọi file trong `astrostudio/` ngoài `gui/`), hoặc nâng thư viện: trong lúc làm chỉ chạy bài kiểm dính tới phần vừa sửa. Gate đủ chạy **một lần**, ngay trước khi gộp vào `main` hay phát hành, không chạy lại sau mỗi lần sửa.
- Chỉ sửa `gui/` hoặc chữ trên giao diện: chạy `gui_*.py` của phần đó và `i18n_check.py`, xem ảnh chụp; không cần `run_gate.py`.
- Chỉ sửa tài liệu, thẻ nhớ: không cần chạy gì.
- `gui/` mà đổi tham số ghi vào dự án, giá trị mặc định hay chuỗi bước thì tính là sửa engine. Không chắc thì để gate đủ trước khi gộp lo.

Chạy gate từ một worktree thì đặt `$env:ASTRO_GATE_DATA` trỏ tới `gate\data` của thư mục repo chính.
Cài máy mới: [setup/README.md](setup/README.md).

## 4. Kiến trúc

Dòng chảy: GUI hoặc CLI → `Project` → từng bước trong `stages*.py`.

| File | Vai trò |
|---|---|
| `cli.py` | Lệnh `new`, `run`, `status`, `finish`, `gui`, `tools` |
| `project.py` | `project.json`, cache từng bước, chạy tiếp. Khoá cache = khoá bước trước + tên bước + tham số + `version` |
| `stages.py` | Các bước chung, gồm `combine`, `bge`, `solve`, `spcc`, `denoise`, `sharpen`, `starnet`, `flatten_bg`, `finish`, `export` |
| `stages_camera.py` | `stack_camera`: RAW máy ảnh + dark/flat/bias tuỳ có; ảnh TIF (đã có màu) thì đưa về tuyến tính theo hồ sơ màu rồi stack thẳng, không debayer |
| `raw.py`, `libraw/` | Đọc RAW: gọi LibRaw 0.22.1 qua ctypes, trả về điểm ảnh thô, lưới màu, ma trận màu, cân trắng. `look`: ảnh xem trước của mọi file RAW (JPEG của máy, không dùng được thì dựng từ RAW) |
| `debayer.py` | Giải màu: RCD cho lưới Bayer, cách riêng cho X-Trans (đã thử bằng RAF X-T5 thật, 2026-12-26) |
| `frames.py` | Mọi việc với một bộ ảnh: master dark/flat/bias, hiệu chuẩn, đo và căn sao, ghép deep-sky (`stack`), `colour_frames` đọc RAW có màu cho pano và vệt sao |
| `ownstack.py` | Lõi ghép ảnh (numba, bắt buộc): khung đưa về mức trung bình của cả bộ, loại điểm chung ba kênh, khung nét tính nhiều hơn. `SHARP` = 6 cho trời Ngân Hà, `DEEP` = 3 cho deep-sky |
| `compiled.py` | Chỗ numba lưu bản đã biên dịch |
| `stages_pano.py` | Pano Milky Way: `pano_align` (RAW → căn các tấm, nặng, chạy một lần) và `pano_view` (dựng ảnh theo kiểu chiếu, độ xoay, khung cắt, cỡ; chạy lại nhanh), sau đó là `starnet`, `mw_layers`. Bước cũ `pano` và `pano_finish` chỉ còn cho dự án cũ. Dự án mới có `as_shot`: chỉ màu của hãng, không san nền, không kéo nền về xám |
| `stages_trails.py`, `trails.py` | Vệt sao: `star_trails` (RAW chụp liên tục, máy đứng yên → lớp trời trung bình, vệt, ánh đèn, giờ của từng điểm vệt; nặng, chạy một lần) và `trails_finish` (thanh chỉnh, kiểu vệt). Dự án mới có `as_shot`: màu của hãng, gỡ tối góc bằng `milkyway.lens_shade`, vệt đúng màu cảm biến (`sensor_colour`); thanh ở 0 thì ảnh là bản stack. `plain`: vệt là khoảnh khắc sáng nhất nguyên như chụp, bỏ đèn rọi, sao chạy tiếp sau cây khô |
| `flashes.py` | Đèn rọi vào vài tấm của bộ chụp máy đứng yên: bản đồ khối 32 điểm ảnh, so với các tấm lân cận, chỉ bỏ khối bị sáng. Dùng cho vệt sao (`plain`), đất ảnh Ngân Hà (`lamps_out`), timelapse (`Steady`, ô `drop_lamps`) |
| `stages_timelapse.py`, `timelapse.py`, `video.py`, `skytrack.py` (tìm lõi Ngân Hà trong từng khung) | Timelapse: `timelapse_prep` (RAW hoặc JPG/TIF → proxy tuyến tính 16-bit, mặt nạ trời, EXIF), `timelapse_finish` (deflicker, bù Holy Grail + keyframes PCHIP, vệt sao mọc dần / sao chổi, Ken Burns), `timelapse_export` (xuất MP4 H.264 qua FFmpeg, tuỳ chọn giữ chuỗi ảnh). Dự án mới có `as_shot` như vệt sao |
| `panoview.py` | Khung hình của pano: bốn kiểu chiếu, tính khung cắt, khung tự do (`frame: 'free'`, cỡ và tâm tính trên mặt phẳng chiếu), viền từng tấm, bản xem nhanh cho trang Kiểm tra khung |
| `panophotos.py`, `gui/pages/photos.py` | Các tấm đã căn đằng sau pano: vẽ nét từ ảnh gốc cho trang Kiểm tra khung (`Lean`, lệch bản dựng dưới 0,3 mức trên 255), tấm nào nằm ở đâu, vùng Giữ / Bỏ (`masks`, `skip` của `pano_view`), độ nét từng tấm (`sharp.json`), xuất lớp cho Photoshop (`layers` của `export`) |
| `icc.py` | Hồ sơ màu sRGB gắn vào file xuất (TIF, JPG); chỉ thêm nhãn, không đụng điểm ảnh. File stack tuyến tính không gắn |
| `curves.py`, `gui/curve.py` | Đường cong cả ảnh, trời, đất (bước cuối của mọi trang Hoàn thiện trừ dự án cũ), histogram phía sau, tính cân trắng từ điểm người dùng chấm. `params['tap']` là chỗ bản xem trước lấy ảnh trước khi chỉnh |
| `widesolve.py`, `panosolve.py`, `pano.py` | Phần tính của pano: định vị sao khung rất rộng không cần toạ độ; tách lượt, trục xoay, lưới phương vị / độ cao; cân sáng, đường chân trời, ghép trời theo sao và đất theo hiệu giờ chụp |
| `stages_milkyway.py`, `milkyway.py` | Một ảnh Dải Ngân Hà có tiền cảnh: `mw_split` (tìm chân trời, định vị, cân màu) và `mw_finish` (ba kiểu ảnh; màu trời là màu nhuộm theo kiểu, không phải màu đo). Dự án mới có khoá `ground` (vùng đất người dùng tô, trống = không có đất): không đoán đất, không đổi màu hay độ sáng |
| `seethrough.py` | Tách cây khỏi trời trong `mw_split` (dự án mới, `see_through`): nhận máy đứng trên chân hay đặt trên tracker, bóng cây T, trời sạch dựng lại từ từng tấm. Cần `frames.json` do `stack_camera` ghi, định vị sao và giờ chụp; thiếu thì về `with_land` như cũ |
| `mwlayers.py` | Bước `mw_layers`, mặc định cho dự án Dải Ngân Hà mới: mọi thanh ở 0 thì ảnh chỉ qua một đường cong chung (trung tính như Sequator); thanh trượt riêng cho Ngân Hà, Ha, nền trời, sao, mặt đất. `mw_finish` (bốn kiểu ảnh) chỉ còn cho dự án cũ. Có `unit` (dự án mới) thì ảnh xem bằng đường sRGB chuẩn, đúng độ sáng bản stack. Vùng Ngân Hà của dự án mới đo trong ảnh (`skyplates.light_of_band`); vùng người dùng tô, tẩy: `CHOICES`, `painted`, `masked` |
| `autotune.py` | Nút Tự động cạnh tên nhóm thanh trượt: đo ảnh xem trước (nền trời, đối tượng, chỗ sáng nhất, ám màu, nhiễu) rồi trả về số cho các thanh của nhóm. Chỉ chạy khi bấm, không đụng điểm ảnh; mức nhắm tới ở `LEVELS` |
| `nightscape.py` | Hoàn thiện ảnh phong cảnh đêm (pano): chỉnh trời và đất riêng, sát chân trời thì hai phần chịu cùng một mức để không lộ ranh |
| `stages_wcs.py`, `wcsalign.py` | Bước `combine` với `align: wcs`: ghép stack từ mọi máy, mọi đêm theo plate solve. Chiếu lên một lưới pixel, độ sáng và màu cân theo sao, chênh lệch nền khớp trên vùng trời trống |
| `badframes.py` | Tìm ảnh light bị đèn, vạch sáng, mảng sáng lạ; chỉ báo, người dùng chọn bỏ (`skip` của `stack_camera`) |
| `mosaic.py` | Mosaic DSO: nhận ra các ô trời cạnh nhau (`layout` cho stack, `split` cho ảnh thô), ghép các ô (`join`, gọi từ `stages_wcs.py`) |
| `camera.py`, `scan.py` | Đọc EXIF, nhận loại frame, quét thư mục nhập |
| `sensor.py` | Số đo thô của cảm biến, đọc từ một tấm RAW: màu thật của vệt sao, mức cháy sáng nằm ở đâu trong bản stack |
| `colour.py` | Ma trận màu máy ảnh → sRGB cho mọi loại file; `camera.true_colour` và `true_sky_colour` áp nó; `maker` và `developer` cho dự án mới: cân trắng lúc chụp + ma trận của hãng, không gì khác |
| `starless.py` | Tách sao tự viết, bước `starnet` (tên giữ từ thời StarNet2 vì dự án đã lưu có tên này) |
| `lens.py` | Lỗi của ống kính: căn sao có bù méo (`one_lens`: một độ méo chung cho mọi tấm), điểm nóng, lệch màu đỏ/lam, ám màu nền trời |
| `detail.py` | Khử nhiễu, làm nét sao, làm nét tinh vân sau tách sao; không AI. Thay Cosmic Clarity. Dự án cũ: `Project.modernise` đổi bước sắp chạy lại, bước đã xong giữ nguyên |
| `background.py` | Gỡ nền tự viết, cách `astro` của bước `bge` (dự án cũ ghi GraXpert thì lúc chạy lại đổi sang cách này) |
| `finishing.py`, `post.py` | Kéo giãn, màu, nền, sao; cắt, xoá bụi, tối góc |
| `cleanlook.py` | Kiểu ảnh "Nền tối" (`look: clean`): thay nửa đầu của bước hoàn thiện, đo theo nhiễu nền nên dùng chung cho mọi máy |
| `blindsolve.py` | Tự dò ảnh chụp vùng trời nào khi thiếu toạ độ và tên; `stages.solve_image` gọi nó trước `platesolve.py` |
| `downloads.py`, `gui/data.py` | Tải danh mục sao Gaia cho máy chưa có: tải tiếp được, kiểm SHA-256; khối mời tải ở trang Dự án và trang Chạy |
| `updates.py`, `gui/update.py` | Bản mới của app: hỏi `studio.skyradar.vn/update.json`, kiểm chữ ký RSA, tải qua `downloads.py`, đóng app rồi để trình cài chạy và mở lại. Phát hành bằng `setup/release.py` (xem `setup/README.md`) |
| `components.py` | Tách ảnh không sao thành Ha (phần đỏ dư so với màu sao), RGB (phần còn lại của đối tượng) và nền, cho các thanh "Ha và RGB". Mọi thanh = 0 thì không chạy |
| `stackfile.py` | Xuất ảnh vừa ghép (stack, pano) ra `output/` trước các bước chỉnh; không phải một bước nên không đổi khoá cache |
| `presets.py` | Giá trị đã duyệt (`nebula`, `galaxy`), `clean` là mặc định (`DEFAULT`) và mẫu chuỗi bước |
| `preview.py` | Xem trước ảnh nhỏ cho thanh trượt, lưu đệm nửa đầu. Lớp `Live`: đang kéo thì vẽ bản nháp 1/2 đến 1/4 cỡ (tự chọn theo sức máy), dừng tay hoặc nhả ra thì vẽ bản nét. Loại xem trước mới phải có `render`, `slow`, `smaller` |
| `strips.py` | Chia ảnh thành dải cho nhiều nhân CPU, kết quả giống từng bit; chỉ dùng cho hàm tính từng điểm ảnh (không làm nhoè, không đo trung bình cả ảnh) |
| `cleanup.py` | Dọn tệp trung gian: bước đã dọn (`cleaned` trong `project.json`) chỉ tính là xong khi bước ngay sau còn xong, xem `Project.valid` |
| `platesolve.py`, `healpix.py` | Định vị chính xác theo danh mục Gaia trên máy, đo méo ống kính, ghi WCS có SIP |
| `spcc.py`, `data/` | Cân màu theo phổ sao (đường cong cảm biến ở `data/spcc`) hoặc theo nhiệt độ sao; danh mục thiên thể ở `data/catalogue` |
| `winjob.py` | Dừng engine cùng FFmpeg: Job của Windows, nhóm tiến trình trên Mac (`stop_tree`) |
| `setup/build_mac.py`, `setup/mac/`, `.github/workflows/mac.yml` | Bản Mac (chip Apple, Intel), dựng và kiểm trên máy Mac của GitHub |
| `setup/build_linux.py`, `gate/linux_window.py`, `.github/workflows/linux.yml` | Bản Linux (AppImage), dựng trên Ubuntu 22.04, mở thử trên bảy bản Linux |
| `gui/screen.py` | Đổi ảnh sang hồ sơ màu của màn hình lúc vẽ, để app hiện giống Photos, Lightroom. Chỉ phần vẽ: ảnh, histogram, số dưới con trỏ và file giữ nguyên |
| `gui/pages/start.py`, `gui/pages/importform.py`, `gui/entry.py` | Trang Nhập ảnh: `start.py` lo việc đọc ảnh và các pha của trang (trống, đang đọc, chọn lượt, sẵn sàng), `importform.py` dựng ô và nút, `entry.py` là phần giữa cửa sổ (chỗ thả ảnh, thẻ từng lượt chụp, ô đổi loại Light / Dark). Tách lượt và nhận dark nằm ở `scan.py` (`takes`, `sittings`, `panoramas`, `own_darks`, `recast`) và `camera.py` (`capped`) |
| `gui/projectlist.py`, `gui/runbar.py`, `gui/motion.py` | Bảng dự án và hộp hỏi xoá; dải tiến độ và ảnh ở trang Chạy; vòng quay cho việc đang chạy (dòng chữ kết thúc bằng "…" tự có) |
| `gui/framegrid.py`, `gui/pages/howmany.py`, `framecheck.py` | Lưới ảnh ở giữa trang Nhập ảnh (Deep-sky và Ngân Hà chụp bằng máy ảnh): tích từng tấm, xem một ảnh, đọc file ở luồng riêng; `howmany.py` giữ lựa chọn 30 tấm / cả lượt / tự chọn; `framecheck.py` soi từng tấm và chỉ cảnh báo, không tự bỏ |
| `gui/pages/moved.py` | Báo máy bị lệch giữa lượt (`framecheck.moved`) ở Vệt sao, Timelapse và nút chỉ lấy phần dài hơn; Ngân Hà, Deep-sky dùng chung ô báo này trong `howmany.py` |
| `gui/pages/calib.py` | Mục Dark và flat ở trang Nhập ảnh: đang dùng dark nào, thêm, bỏ, dùng lại; làm trên cùng các nhóm với bảng ở Chi tiết |
| `gui/compare.py` | Ảnh "trước" của nút Trước / sau: một tấm ảnh gốc, căn lên ảnh kết quả theo sao (`lay`). Không dùng được (pano, timelapse, mất file gốc) thì về ảnh stack chưa chỉnh |
| `gui/landbrush.py` | Ô "Giữ tiền cảnh" ở trang Nhập ảnh và Kiểm tra khung: tích thì AI tô sẵn đất (có model), cọ và tẩy để sửa; vùng tô lưu thành `land_*.png` trong dự án |
| `skymask.py` | Trời và đất của timelapse, vệt sao (dự án mới, `by_stars`): chỗ có sao đi qua là trời, AI lo mép đất. `corrected()` = kết quả của lượt chạy + chỗ người dùng tô (`land`, file `sky_*.png` ở gốc dự án) |
| `skyband.py` | Vùng Dải Ngân Hà của timelapse: đo một lần trên bản đồ trời (kinh vĩ độ Ngân Hà) từ các khung tối nhất, rồi đặt vào từng khung theo hướng máy (`skytrack.py`, `R`, `lens`). Dùng cho nhóm Ngân Hà ở trang Hoàn thiện (`mw`, `mw_detail`, `mw_sat`); lưu `sky_band.npz` cạnh `timelapse.json`. Thanh ở 0 thì không đọc, không đổi gì |
| `areas.py`, `gui/pages/areas.py`, `gui/pointing.py` | Vật deep-sky chỉnh riêng (lớp "Vật"; mask `area_*.png` ở gốc dự án), tên vật theo toạ độ; thanh tô ở trang Hoàn thiện; nút "Khoanh cả vật" dùng chung cho mọi cọ |
| `landai.py`, `gui/models.py` | Model AI người dùng tự tải: danh sách, tải, xoá, luồng chạy. `find_sky` hỏi SAM 2.1 từ 5 điểm ở nửa trên ảnh, phần còn lại là đất. Model nằm ở `%LOCALAPPDATA%\AstroStudio\models` |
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
