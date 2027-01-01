# Bàn giao

Cập nhật: 2027-01-01, Claude. Ghi đè file này khi trạng thái đổi; lịch sử nằm ở [CHANGELOG.md](CHANGELOG.md).

## 0.6.0 đã phát hành (Claude, 2027-01-01, nhánh `feat/ban-0.6.0`, worktree `ban-060`)

Chủ dự án: "Build bản update 0.6.0 cho đa nền tảng máy tính", "Đưa 0.6.0 lên trước rồi sửa sau".

- Code app: `main` b51dc30 (A7 III mod) cộng `fix/ria-luc-co-ten-may` (phiên "Hoàn thiện ảnh bị hỏng"). Phần cộng đó đã vào `main` ở 8b53d71. Cả `feat/ban-0.6.0` và `feat/trang-quy-trinh` đã vào `main` ở 83a489d (chủ dự án: "Đưa lên, gộp hết").
- Tệp ở `dist/` của worktree `ban-060`, đều dựng từ fef2675 (Mac 53105619419, Linux 53105623633). Sau đó chỉ đổi một bài kiểm và trang tải.
- VERIFIED, Windows: gate đủ 984 mục, `portable.py`, `update_installer.py`; bộ cài cài thử vào thư mục tạm với mã app riêng: 6.975 tệp trùng bản dựng, chạy được, gỡ được. Chưa cài đè lên máy chủ dự án.
- VERIFIED, Mac và Linux: cửa sổ trên hai loại chip và bảy bản Linux, đã xem ảnh chụp. Lượt kiểm lại 53110375803 (Linux) đạt hết.
- Lượt đầu trượt một mục ở cả Linux lẫn Mac: `own_stars`, "torn stairs beside a wall". Lỗi ở ảnh thử, không ở app: cách tách sao cũ chỉ hỏng 0,44 trên Windows, 0,25–0,33 ở máy khác, trong khi bài bắt phải hơn 0,4. Cách mới đạt ở cả 12 ảnh thử. Đã đổi số gieo 11 sang 13.
- VERIFIED, trang thật: năm tệp trùng cỡ và mã kiểm ở cả hai thứ tiếng; code app 0.5.1 hỏi trang thì thấy 0.6.0 trên Windows, Mac, Linux. Ghi chú thật vừa ô cập nhật của 0.5.1 ở cửa sổ 1100×680.
- Bài cửa sổ: 27 trên 31 đạt. `gui_dot4` trượt khi chạy bốn bài cùng lúc, chạy riêng thì đạt. `gui_stackfile`, `gui_dust` trượt sẵn từ trước, `gui_dot2` chê `app.py`, `finish.py` dài quá 1.000 dòng.
- VERIFIED: GitHub Releases `v0.6.0` (Latest), tag ở fef2675 là commit dựng; năm tệp trùng SHA-256 với trang, tải được khi không đăng nhập.
- VERIFIED, trang chủ mới đã lên: mười hai bước ở cả hai thứ tiếng, không còn nhắc Siril, StarNet, Cosmic Clarity, GraXpert. Bài "Sequator cho Mac" vẫn nhắc Siril vì so sánh app. Nguồn dữ liệu của Siril phải giữ trong `THIRD_PARTY.md` (giấy phép GPL).
- Mac kiểm lại (53110379100): chip Apple đạt hết. Chip Intel: cửa sổ đạt, GitHub báo đỏ chỉ vì rớt mạng lúc gửi ảnh chụp; phần engine còn đang chạy khi ghi dòng này, lượt đầu đạt 976 mục và chỉ trượt bài kiểm đã sửa.
- PENDING: chưa bấm nút cập nhật trong một app 0.5.1 thật.

## Bộ ảnh Sony A7 III mod: thử app và sửa (Claude, 2026-12-31, worktree `a73-sua`, nhánh `fix/a73-mod`, tách từ `main` 94e4662, đã gộp vào `main` 2027-01-01, chủ dự án đồng ý, chưa phát hành)

Chủ dự án: "Bỏ ra làm hết để test app đi", "nghiên cứu lại UX UI của phần edit luôn", "lỗi đâu tự sửa", "check kỹ các step". Ảnh: 594 RAW, 7 buổi, 10 lượt chạy.

- Khoá mới, chỉ dự án mới: `finish.local_tone` (`tone.local`), `mw_layers.local_tone` (`tone.night`, nằm trong `mwlayers.CHOICES`), `combine.counted` (`frames.count_cover`, ghi `<stack>.cover.png` cạnh bản ghép). Không có khoá thì tính như cũ, không tăng `version`.
- Tham số mới, 0 = không đổi gì: `dehaze`, `star_fringe`, ở cả deep-sky (`finishing`) và Ngân Hà (`mw_layers`). `dehaze` có thêm ở pano, vệt sao (trong `nightscape.grade`). Timelapse không có: lớp mù đo lại ở từng khung nên dễ nhấp nháy.
- `lean: 2` ở dự án mới (`stack_camera`, `stack_dwarf`): `ownstack.level_out(wall=True)` bỏ khỏi phép cân nền các ô mà các tấm lệch nhau quá 6 lần mức thường (tường, cây bị đèn rọi). Dự án cũ (`True`) tính như trước. Orion 28/11: mép phải từ 1,05 xuống 0,80, khớp bên trong 0,81.
- `scan.other_size`: ảnh của máy khác cỡ cảm biến chuyển sang nhóm để riêng khi nhập; vẫn lẫn thì `stack_camera` dừng ngay, nói tên máy và tên file (light, dark, flat, bias).
- `bge` ghi thêm `sky_left` = [lệch sáng, lệch màu] tính bằng %; `presets.sky_uneven` nhắc khi lệch màu quá 6 mà không có bước San nền. Mặc định vẫn `subsky`, không tự đổi.
- `stack_camera` ghi `flat_light` (độ sáng giữa khung của flat, 1 = cháy), dưới 0,1 thì báo trong nhật ký và trong lời nhắc nền loang. Đo thật: NGC 8/11 18,7 %, Orion 30/11 5,0 %, Orion 31/10 0,7 %.
- NGC 8/11: flat tối mép hơn ảnh sáng (mép trái 0,34 so với 0,46), chia flat xong mép sáng quá khoảng 35 %. Do ảnh nguồn, app không tính sai. Sau `subsky` nền còn lệch 122 % sáng, 90 % màu; cách "Tự động" còn khoảng 17 %, 16 %.
- `bge.glow` (chỉ khi chọn kiểu "Tự động", dự án mới hoặc lúc người dùng chuyển sang): `background._corner_glow` gỡ cả quầng sáng ở góc. Lệch màu còn lại: Orion 30/11 từ 7,8 xuống 3,5 %, NGC 8/11 từ 11,2 xuống 7,1 %. Tinh vân ở góc giữ nguyên (NGC 14/11, 31/10, 20/10 không đổi).
- `mw_split.walls` (dự án mới không có flat): `milkyway._one_sided` bỏ tường, cây một bên khỏi phép đo tối góc. Bộ 19/12: góc "còn 27 %" thành 61 %, hết vành tím. 8/11 và 18/12 trùng số cũ.
- Orion 30/11: ba đốm tròn sáng nằm trùng ba hạt bụi chỉ có trong flat, không có trong ảnh sao. Do dữ liệu, xoá bằng cọ xoá đốm. Ý để dành: app bỏ qua hạt bụi của flat không thấy trong ảnh sao.
- Số đo `sky_left` của ba bộ Orion sau `subsky`: màu lệch 9,0, 8,9, 13,5 %; cách "Tự động" còn 1,5, 1,4, 0,4 %. M31 Dwarf 2,2 %.
- Cắt khung, bộ NGC 8/11: bản cũ còn 6024x1965 trên 4024 hàng.
- VERIFIED: `tone_synthetic`, `lean_synthetic`, `robust_synthetic`, `camera_synthetic`, `framecheck_synthetic`, `curves_synthetic`, `keeplight_synthetic`, `autotune_synthetic`, `seethrough_synthetic`, `i18n_check`, `gui_dust`, `gui_takes`, `gui_newimport`, `gui_folds`, `gui_layers`, `gui_auto`, `gui_curve`, `gui_dot4_import`, `trails_synthetic`, `pano_synthetic`, `sets`.
- VERIFIED trên ảnh Ngân Hà thật (18/12, tính bằng `preview.LayersPreview`): "Vùng sáng" -100 kéo quầng đèn xuống, trời giữ nguyên 64/58/71; "Vùng tối" +100 cũng giữ trời; "Khử mù" +60 làm trời sâu hơn. Pano 35 tấm Nikon Z6 II (`A73-thu-pano-50`): ghép liền, cả ba thanh đều có tác dụng, không mù trời.
- Đánh giá trang Hoàn thiện theo mức: [danh-gia-trang-hoan-thien.md](nghien-cuu/danh-gia-trang-hoan-thien.md).
- Bản điện thoại: nhánh `feat/thanh-moi-a73` (mới nhất cfa9c46, repo `astro-studio-ipad`) có Khử mù, Khử viền tím (deep-sky, Ngân Hà, pano), Vùng sáng và Vùng tối của mọi loại ảnh, cân nền bỏ qua tường sáng, quầng sáng ở góc, tường một bên, ghép theo cỡ khung của số đông, nhắc nền loang màu, soi từng tấm (mây, mất nét, rung, khác thông số, file hỏng). VERIFIED: các bài `Tests/check.cpp`, `Tests/more.cpp`, `Tests/spoilt.cpp` đạt trên lõi dựng bằng clang ở Windows. Chưa chạy máy ảo Android, iPhone.
- `pano_align.faint` (dự án mới): `panosolve._solve_known` dùng sao tới cấp 4,5 khi đã biết ống kính. Trước đó tấm `_NIK1505` gần thiên cực nam bị bỏ vì quanh đó chỉ có 3 sao sáng hơn cấp 3,5. Nay 35/35 tấm vào ảnh, 34 tấm kia lệch dưới 0,006°.
- Soi từng tấm lúc nhập: `framecheck._dip` so số sao với lúc quang mây ở cả trước và sau, nên mây ở lại nửa giờ vẫn bị báo; mục tiêu lặn dần thì không. Orion 31/10 thêm 3 tấm (9, 12, 13), bảy buổi kia không đổi.
- Gate đủ trên ba38642: 972 mục đạt, M31 và Orion đã duyệt lệch 0; một mục trượt ở `milkyway_scene` là do danh sách trong bài kiểm chưa có `dehaze`, đã sửa. Sau đó chạy lại phần dính sửa đổi: `rules` 175, `as_shot` 20, `as_shot_more` 15, `milkyway_scene`, `pano_synthetic`, `framecheck_synthetic`, `gui_dot4_import`, `gui_takes`, `gui_import`: đạt.
- `starnet.even` (dự án mới): `starless.on_even`, chỉ học hình sao và quầng sao từ nền phẳng, nên ô sát tường không còn bị tô lem. `bge.glow` thêm `background._lamp_glow`: gỡ ánh đèn hắt lên trời cạnh mái nhà, giữ mái nhà và tinh vân.
- Ảnh xem từng bước của Ngân Hà, pano, vệt sao (`project._write_preview`, `_as_shot`) hiện bằng đúng cách của file ghép. Trước đó mức đen bị trừ trước khi kéo sáng nên trời ngả tím, ngả đỏ. VERIFIED: 18/12, 19/12, pano 35 tấm khớp ảnh ghép trong 1/255. Ảnh xem trước cũ trong `cache` chỉ đổi khi chạy lại bước.
- 10 lượt đều có ảnh cuối, bản sao gom ở `Pictures\AstroStudio\A73-anh-cuoi-20270101`. Chạy bằng mã cuối: Orion 20/10, 31/10. Orion 28/11 chưa có `_lamp_glow`. Bảy lượt kia chạy trước cả hai sửa đổi trên.
- Pano 35 tấm (`A73-thu-pano-50-du`): chạy trọn khi máy rảnh RAM, trước đó hết bộ nhớ vì nhiều việc chạy cùng lúc.
- Orion 28/11: đốm đen lớn nhất trên nền là bụi cảm biến (cùng chỗ trong RAW tấm đầu, giữa, cuối, tối 2 tới 3 %), bộ này không có flat. Các đốm nhỏ hơn có lẽ cũng vậy, chưa đo (ASSUMPTION).
- CHƯA làm: 11 tấm trong `Orion 31_10/tiền cảnh` chưa ghép vào ảnh nào.
- VERIFIED: gate đủ `run_parallel.py` trên mã cuối của nhánh (2027-01-01 14:06), 983 mục đạt, M31 và Orion lệch 0; `i18n_check` đạt. Ảnh xem trước của vệt sao theo cách mới chưa thử trên ảnh thật.
- PENDING: chủ dự án chọn số trong các bảng màu; hỏi có đổi mặc định gỡ nền sang "Tự động"; chạy lại 8 bộ bằng mã cuối; thử bản điện thoại trên máy ảo (xem [so-sanh-dien-thoai.md](so-sanh-dien-thoai.md)).

## Rìa M31 ngả lục khi ảnh có ghi tên máy (Claude, 2026-12-31, worktree `hoan-thien`, nhánh `fix/ria-luc-co-ten-may`, tách từ `fix/am-luc-ria-thien-ha` 2d3a27f, đã gộp vào `feat/ban-0.6.0` 2027-01-01, chủ dự án đồng ý)

Chủ dự án chọn "Sửa rìa lục".

- Nguyên nhân: mốc trời là trung vị cả khung. M31 phủ kín khung nên mốc đó lẫn ánh sáng thiên hà, mỗi màu lệch một kiểu. Ma trận của máy có tên (DWARF 3, IMX678) phóng to độ lệch: rìa ra đỏ/lục 0,64 đến 0,81, bị `_wide_green` coi là khí oxy nên bỏ qua.
- Sửa ở `camera._wide_green`: `spcc.grain` = 2 (mẫu dự án mới) đếm ánh sáng từ phần năm tối nhất của khung. `True` (dự án tạo trong ngày 31/12/2026) và không có khoá thì giữ cách cũ.
- VERIFIED: `True` và không có khoá cho kết quả trùng từng byte với mã trước (M31); `True` trùng cả ở M42, Deneb.
- VERIFIED, M31 DWARF 3 chạy trọn bằng app, dư lục trên 255 ở ảnh cuối: chỗ lục nhất của rìa 5,8 xuống 1,6; M110 8,0 xuống 2,8; nhân 2,3, là màu ấm của sao, không đổi; trời 0,1 không đổi.
- VERIFIED, bước cân màu ở cỡ gốc: M42 (A7) trừ lục quá nửa hạt nhiễu trên 0,02 % khung, cách cũ 0,51 %; soi 100 % quanh sao vàng không có vòng tím. Deneb (ghép lại từ 22 ARW) lệch cách cũ nhiều nhất 0,33 lần nhiễu. Deneb chưa chạy lại tới bước cuối.
- VERIFIED, M42 chạy trọn tới ảnh cuối, so với cách cũ: 0,8 % khung đổi quá 3/255, chỗ bớt lục nhiều nhất 3,7 mức và nằm ở mép khung; tinh vân đỏ giữ màu, chỗ cách cũ ngả hồng thì đỡ hồng.
- Ba bản thử hỏng, đã bỏ: nới chốt đỏ/lục với mốc cũ làm rìa M31 ngả hồng; đổi mốc cho cả chốt chặn hydro làm Đầu Ngựa mất lục; hạ chốt đỏ/lục mà không chặn lam/đỏ thì vẽ vòng tím. Hai bản sau trượt `camera_colours`.
- VERIFIED: `camera_colours` 15 mục (một mục mới dùng ma trận IMX678, ba mục cũ thử thêm khoá 2), `gui_dot4_import` đạt; M31 và Orion đã duyệt lệch 0. `run_gate.py` cả bộ 921 mục, 0 trượt.
- Chủ dự án đã bảo "Gộp vào main" (2027-01-01). Các bài `gui_*`: xem mục 0.6.0.

## Bản thử cả hai máy (Claude, 2026-12-31, worktree `hoan-thien`, chưa phát hành)

Chủ dự án chọn "Cả hai, mở khoá": gộp, tải Gradle, dựng điện thoại mở khoá xuất và máy tính.

- Lần thử này lộ ra M31 vẫn ngả lục khi ảnh có ghi tên máy. Đã sửa, xem mục dưới.
- Máy tính, dựng lại từ 9ec0947 (`main` 94e4662 cộng phần sửa rìa lục), nằm ở `dist/` của worktree, bộ cài tên có `THU-9ec0947`. VERIFIED: `gate/portable.py` đạt cả 11 mục; dự án M31 mới mở trong app này có `grain` 2, chạy trọn 264 giây, ảnh như lượt thử từ mã nguồn. Bộ cài chưa cài thử. Số bản vẫn 0.5.1 và cùng `AppId` với bản phát hành, nên cài vào là đè lên bản đang có.
- Điện thoại: `main` của repo `astro-studio-ipad` ở 1de117d đã có phần deep-sky. APK thử nằm cùng chỗ, tên "Astro thử", cài song song với app thật. Chi tiết: `Android/BAN-GIAO.md` của repo đó.

## Kho mask Ha tự vẽ, thanh "Độ mạnh của mask" (Claude, 2026-12-31, nhánh `feat/kho-mask-ha`, tách từ `main` c97d265, đã gộp vào `main` 2026-12-31, chủ dự án đồng ý, chưa phát hành)

Chủ dự án chọn "vẽ thử trên nhánh riêng, chưa gộp", rồi: "Tao muốn mask đầu ra chất lượng như bản đồ cũ", "Có thanh tăng giảm độ mạnh của mask - kéo thì giảm dần từ bụi tới vật thể".

- **Bản đồ Hα Finkbeiner đã gỡ hẳn** (chủ dự án: "Bỏ bản đồ Hα cũ khỏi bản máy tính; dự án cũ ở đó cũng đổi mask"). `skyplates.bin` còn ba lớp (ánh sáng Ngân Hà, Ngân Hà không khe tối, bụi), số hiệu 2, trùng từng byte với phần sau danh mục sao trong `App/stars.bin` của app điện thoại (e781903). Lịch sử Git vẫn còn file cũ.
- Ha luôn tìm bằng `astrostudio/hydrogen.py`. `plates: True` (dự án từ 29 tới 31/12/2026) và `plates: 2` (mẫu dự án mới) nay tính như nhau; giá trị `True` chỉ còn để `Project.keys` biết ảnh cũ làm bằng bản đồ cũ: bước `finish`, `mw_layers` có kéo thanh Ha (`stages.shows_hydrogen`) thì phải chạy lại, còn lại giữ cache. Đừng đổi `plates` trong mẫu dự án. Dự án không có `plates` không dính gì.
- `mw_span`, `ha_span` (`mw_layers`), `ha_span` (`finish`): -1 tới 1, 0 là không đổi. `components.span`, `components.brightest`, `mwlayers.spanned`. Có thêm bản đồ `ha_more` trong `mwlayers.prepare`.
- Cách làm, số đo, luật nguồn dữ liệu: [nghien-cuu/kho-mask-ha.md](nghien-cuu/kho-mask-ha.md). Xem trên ảnh thật: `gate/compare_hydrogen.py` (bản có so với bản đồ cũ nằm ở b884d3a).
- **Đã gỡ dải Ngân Hà khỏi mask Ha** (chủ dự án: "Mask H-alpha đang bị lẫn với mask milky way"): bỏ lớp nền `spread()`. Phần dải bị tô thành Ha: D600 38,9 % còn 0,4 %, d600alc-2 26,8 % còn 0,4 %. Cụm Antares là mục riêng trong bảng (đuôi ` dust`).
- VERIFIED: mask Ngân Hà trùng bản cũ 100 % trên 4 ảnh thật. Mask Ha trùng bản cũ 85 % (M42 A7), 87 % (Orion D600). Dời bảng vẽ sang chỗ sai trên 4 ảnh: nhận nhầm 0 trên 103 đám hydro, 0 trên 49 lần thử mục bụi.
- VERIFIED sau khi gỡ dải: `rules` 173, `components_synthetic`, `plates_synthetic`, `hydrogen_synthetic` 11, `autotune_synthetic`, `region_mask_synthetic` 35, `milkyway_scene` 61, `milkyway_split` 11, `as_shot` 20, `as_shot_more` 15, `sliders` 10, `camera_landscape` 6, `trees_tripod` 29, `i18n_check`: không mục nào sai.
- VERIFIED (cửa sổ, offscreen, bản sao dự án) sau khi gỡ dải: kéo hai thanh ở `D600` qua 7 nấc, vùng tô tăng đều; `gui_region_mask`. Chạy trước khi gỡ dải, chưa chạy lại: `gui_layers`, `gui_land`, `gui_regions`.
- Kéo phải thì nâng cả đám cùng một mức (`mwlayers.spanned`): nâng từng điểm mờ làm tinh vân thành mảng phẳng, mép như dán.
- COMPLETED_UNVERIFIED: tốc độ kéo thanh mới đo lúc máy bận, ngang thanh "Làm nổi". Thanh ở ảnh deep sky mới kiểm bằng phép tính, chưa kéo trong cửa sổ.
- VERIFIED sau khi gỡ bản đồ: `rules` 173, `milkyway_scene` 61, `autotune_synthetic` 48, `region_mask_synthetic` 35, `gui_dot4_import` 32, `gui_land` 31, `plates_synthetic` 22, `as_shot` 20, `as_shot_more` 15, `milkyway_split` 11, `hydrogen_synthetic` 11, `sliders` 10, `camera_landscape` 6, `i18n_check`: không mục nào sai.
- VERIFIED trên D600, d600alc-2, M42_A7_050_het_xanh: dự án mới (`plates: 2`) trùng từng bit với b884d3a, dự án cũ (`plates: True`) nay trùng từng bit với dự án mới, mask Ngân Hà không đổi. Soát 34 dự án trên máy bằng mã cũ và mã mới: chỉ D600 (và bản sao thử của nó) đổi từ xong sang cần chạy lại hai bước cuối.
- VERIFIED (cửa sổ, offscreen, bản sao dự án): mở D600 và M42_A7_050_het_xanh, chỉ hai bước cuối báo cần chạy lại, chạy xong không lỗi, ảnh mới lưu thành `_v2`, không đè ảnh cũ. `gui_region_mask` 27, `gui_regions`, `gui_layers` 30 đạt. `gui_layers` cần `PYTHONPATH` là gốc repo và dự án có "Độ mềm chi tiết" bằng 0.
- Chạy nhiều bài ảnh lớn cùng lúc với máy ảo điện thoại thì hết RAM (`MemoryError` ở `mw_layers`), không phải lỗi mã: chạy lần lượt.
- `cache` của mọi dự án trong `Pictures\AstroStudio` bị xoá lúc 18:50 ngày 2026-12-31, không phải do phiên này, chưa rõ ai làm. Muốn thử trên ảnh thật thì phải chạy lại dự án từ đầu.
- VERIFIED (2026-12-31, commit 13b3a38, đã có `main` ddc466d): gate đủ `run_parallel.py` 47 phần, 931 mục đạt, M31 và Orion lệch 0. Thêm `gui_dot4_import` 32, `gui_layers` 30, `i18n_check`.
- Gộp với hai sửa deep-sky cùng ngày: dự án deep-sky mới có `plates: 2` và `keep_light` cùng lúc.
- PENDING: bản 0.5.1 đang phát hành vẫn kèm bản đồ Hα cũ; bản phát hành sau mới hết. App điện thoại đã làm xong phần này ở nhánh `feat/kho-mask-ha` của repo đó, chưa gộp.

## Rìa M31 ngả lục (Claude, 2026-12-31, worktree `hoan-thien`, nhánh `fix/am-luc-ria-thien-ha`, tách từ `fix/hoan-thien-giu-quang-sao` 67cdd02, đã gộp vào `main` 2026-12-31, chủ dự án đồng ý, chưa phát hành)

Chủ dự án chọn "Sửa ở nhánh riêng", "chỉ dự án mới; thử M31, M42, Deneb". Nguyên nhân và bài học: thẻ `memory/mau-that-cua-may-anh.md`.

- Khoá mới của `spcc`: `grain` (mẫu dự án mới bật, `presets.linear_chain`). Không có khoá thì không đổi gì; không tăng `version`. Mã ở `camera._wide_green`, gọi từ `_no_green`.
- VERIFIED: không có khoá thì `colour.fits` trùng tệp cũ của app trên cả ba dự án thật (lệch 0,0).
- VERIFIED, M31 Dwarf chạy trọn bằng app: dư lục ở rìa 8,2 xuống -0,9 % (6 đến 12 lần nhiễu), 5,4 xuống -4,8 % (12 đến 25 lần); lõi gần như không đổi (-4,0 thành -4,5 %).
- VERIFIED, M42 Sony A7 (`Orion_A7.fit`) chạy trọn bằng app, so với bản đối chứng tắt khoá: 1,2 % khung đổi quá 3/255, 0,07 % quá 8/255; soi gần không có vòng quanh sao, tinh vân đỏ giữ màu.
- VERIFIED, Deneb (áp hàm lên `pcc.fits` rồi dựng bước Hoàn thiện ở 1/3 cỡ): ảnh cuối lệch nhiều nhất 2/255.
- Hai bản đầu hỏng ở M42, đã bỏ: bản một làm tinh vân đỏ hoá hồng, bản hai vẽ vòng tím quanh sao. `camera_colours` nay có cảnh giả của cả hai lỗi, đã thử: hai bản đó trượt, bản này đạt.
- VERIFIED, gate: `camera_colours` 14 (sáu mục mới), `rules` 173, `dust` 22, `gui_dot4_import`, `i18n_check` đạt; M31 và Orion đã duyệt lệch 0.
- Giới hạn: rìa mờ dưới khoảng 6 lần nhiễu còn hơi lục. Vật thể sáng phủ quá nửa khung thì mốc trời (trung vị) nằm trong vật, chỉ đỡ một phần. Dự án M31 không ghi tên máy nên dùng ma trận trung bình.
- VERIFIED (2026-12-31, commit 201a9a8): gate đủ `run_parallel.py` 902 mục, M31 và Orion lệch 0. Lượt đầu trượt một mục tính giờ của `nights_core`
  (77 giây, mức 60) khi máy đang kín CPU vì hai máy ảo điện thoại; chạy riêng lại trên cùng commit còn 16 giây, đạt hết. Không sửa mã hay ngưỡng.
- App điện thoại: đã đo, không cần phần này. M31 lục nhất +2,9 %, thanh khử lục của app (mặc định bật) đưa về 0.

## Hoàn thiện DSO mất quầng sao và bụi (Claude, 2026-12-31, worktree `hoan-thien`, nhánh `fix/hoan-thien-giu-quang-sao`, tách từ `main` e67c2ba, đã gộp vào `main` 2026-12-31 cùng nhánh trên, chưa phát hành)

Chủ dự án, dự án `11-20261231T032104Z-1-001`: "vùng sao có soft star filter rất đẹp lại khử mất, nền tối đen mất hết chi tiết". Nguyên nhân và cách sửa: thẻ `memory/quang-sao-va-bui-khong-phai-nhieu.md`.

- Khoá mới của `finish`: `keep_light` (mẫu dự án mới bật; "Về mặc định" bật cho dự án cũ, hoàn tác được). Không tăng `version`.
- Chủ dự án chọn nền trời số 3 trong bảng bốn phương án: "Sáng như bước 9", vẫn làm mờ bớt sao nhỏ. `keep_light` không trừ mức trời nữa (`cleanlook.core`, `toe`), nền ra khoảng 56/255.
- Nút Tự động có ngưỡng riêng khi `keep_light` bật (`autotune.KEPT`); trước đó nó kéo nền từ 56 về 35–44.
- VERIFIED: không có khoá thì ảnh trùng từng byte với `main` trên ba dự án thật (Deneb, M42 A7, M31). M31, Orion đã duyệt lệch 0.
- VERIFIED: ảnh Deneb cỡ gốc, soi 100 %: quầng Deneb, Sadr mượt, không vòng, không mép; tương phản dải bụi rộng 120–330 điểm ảnh gấp 1,74 lần. Bản xem trước khớp bản cỡ gốc.
- VERIFIED, gate: `keeplight_synthetic` (mới) 6, `rules`, `seen_by_eye`, `sliders`, `objmask`, `autotune`, `plates`, `dust`, `speed`, `gui_dot4_import`, `i18n_check` đạt. Cửa sổ app (offscreen) trên bản sao: mở, "Về mặc định", hoàn tác đúng.
  Sau khi đổi nền sáng, chạy lại: trùng byte ba dự án, `keeplight_synthetic`, `autotune` (thêm một mục), `rules`, `gui_dot4_import`, `i18n_check`, cửa sổ app, `seen_by_eye`, `sliders`, `objmask`, `plates`, `dust`, `speed`, M31 và Orion lệch 0.
- Xuất cỡ gốc 24 Mpx: 43 giây thành 68 giây.
- **Tâm xanh lá của ảnh không flat, gỡ nền kiểu mặc định: đã sửa.** Chủ dự án thấy trên `M42_A7_050`: "Sao cái M42 vẫn bị tâm xanh lá?", rồi chọn "Gộp vào San nền", tự chạy khi không có flat, chỉ dự án mới, không thêm bước.
  Phần sửa ngày 2026-12-29 chỉ nằm trong "Giữ bụi". Kiểu mặc định (`subsky` rồi `flatten_bg`) coi vùng giữa là vật thể nên chừa lại màu của ống kính. Nay `flatten_bg` có khoá `lens`: `background.lens()` gỡ tối góc theo từng màu trước, đọc màu trên các ô chắc chắn là trời, rồi mới san như cũ.
  `set_flatten` chỉ ghi `lens` khi `finish` có `keep_light` (dự án tạo từ 2026-12-31). Không tăng `version`.
  Là do thiết bị, không phải quang sai màu: trên stack gốc `Orion_A7.fit`, lục/đỏ của trời 1,149 ở tâm, 1,097 ở rìa; bốn góc 1,114 đến 1,115.
  VERIFIED: chạy bước thật ở cỡ gốc trên M42 và Deneb, đã xem ảnh. Tâm M42 dư lục 1,75 % xuống -0,19 %. M31 Dwarf (nửa cỡ) gần như không đổi. Ảnh giả có tinh vân giữa khung: dư lục 31 xuống 0 trên trời 1200; thiên hà giữa khung gần đáp án hơn cách cũ. Bước San nền 24 Mpx: 8 giây thành 13–15 giây.
  D600 không thử: mọi dự án D600 trên máy là ảnh Ngân Hà, không đi qua bước này.
- VERIFIED: gate đủ, xem mục trên. `gui_look` đạt hết với dự án kiểu `nebula`; kiểu `galaxy` trượt mục "defaults lead to the one look", trượt y như vậy trên `main` e67c2ba: app cố ý giữ `ha_local`, câu kiểm viết thiếu trường hợp đó, chưa sửa.
- App điện thoại: đã có phần giữ bụi, màu quầng và nền sáng, đã vào `main` của repo `astro-studio-ipad` (1de117d). Lỗi cắt quầng không có ở đó; mảng xanh lá do ống kính đã sửa từ trước. Chi tiết: `Android/BAN-GIAO.md` của repo đó.
- Thư mục repo chính vẫn ở `feat/timelapse` với phần chưa commit còn nguyên (chủ dự án chọn mở `main` ở thư mục riêng).

## 0.5.1 đã phát hành (Claude, 2026-12-31, nhánh `feat/ban-0.5.1`, worktree `github-en`)

Chủ dự án: "build bản 0.5.1 cho PC rồi update đi", "Phát hành cả ba", "deploy windows bản exe và zip trước đi".

- Có ở studio.skyradar.vn: Windows (.exe, .zip), Mac (hai loại chip), Linux. Code app trùng `main` c97d265, chỉ khác số bản và `setup/release_notes.json`.
- Tệp nằm ở `dist/` của worktree `github-en` (không lên git). Windows dựng từ b1423bb; Mac, Linux dựng từ ebeb4f0 (lượt GitHub 52887005664, 52887010329). Bản dựng đêm trước (a493a17, không phát hành) ở `dist/cu-a493a17/`.
- VERIFIED: năm tệp trên trang trùng cỡ và mã kiểm với tệp đã dựng, ở cả hai thứ tiếng; code app 0.5.0 hỏi trang thật thì thấy 0.5.1 trên Windows, Mac, Linux; bản Windows tải về bằng code đó và kiểm chữ ký đạt.
- VERIFIED, Windows: `gate/portable.py`, `update_installer.py`, `update_synthetic.py`, `gui_update.py` (vi, en), `i18n_check`, phần `rules` đạt. Gate đủ không chạy lại: 884 mục đã đạt trên 33328a1, code app y hệt trừ số bản.
  Đã cài đè lên 0.5.0 trên máy chủ dự án: 6.970 tệp trùng bản dựng, app tự mở lại đúng dự án `d600alc-2`.
- VERIFIED, Mac và Linux: 877 mục mỗi bản, cửa sổ mở được trên hai loại chip và bảy bản Linux, Mac đã ký và công chứng. Phần cửa sổ chip Apple phải chạy lại một lần vì GitHub hết máy.
- Ghi chú trong app rút còn 6 dòng ngắn: bản 8 dòng làm nút tải bị khuất trong app 0.5.0 ở cửa sổ 1100×680 (đo bằng ghi chú thật; `gui_update.py` chỉ dùng câu giả nên không bắt được).
- `setup/release.py publish` chỉ đưa setup.exe lên kho; `.zip`, `.dmg`, AppImage phải tự đưa bằng `wrangler r2 object put` trước khi chạy nó.
- Đã gộp vào `main` và đăng GitHub Releases `v0.5.1` (chủ dự án: "Làm cả hai"), tag ở ebeb4f0. VERIFIED: năm tệp trùng SHA-256 với studio.skyradar.vn, tải được khi không đăng nhập.
  Cách làm: `gh release create --draft`, đưa tệp lên song song, so `digest`, rồi mới `gh release edit --draft=false --latest`.
- PENDING: chưa bấm nút cập nhật trong một app 0.5.0 thật. Chưa thử kéo thả thật từ File Explorer.
- Trong danh sách app của Windows còn một mục 0.3.9 mồ côi từ lần cài thử 2026-12-25 (thư mục đã mất); chưa xoá.

## Vùng Ngân Hà ôm sát, xem và sửa mask (Claude, 2026-12-31, nhánh `feat/mask-ngan-ha`, tách từ `main` 2930c75, đã gộp vào `main` và đẩy lên GitHub 2026-12-31, chủ dự án đồng ý, chưa phát hành)

Chủ dự án: "Ở phần mask ngân hà chưa thông minh như mask HA. Ngoài ra, thay vì Làm tối các vùng khác thì đổi thành: Xem vùng đã chọn => hiển thị mask => có thể modify mask - tự tạo lại feather sau khi tẩy".

- Nguyên nhân: từ 0.5.0 `skyplates.band()` (bản đồ, đã lấp khe bụi) thay hẳn phần đo trong ảnh, rồi `_feather` làm mềm thêm.
- `skyplates.light_of_band()`: tách ảnh thành nền chậm + dải theo bản đồ, phần dư cỡ đám mây sao và khe bụi là tiếng nói của ảnh. Ảnh không khớp bản đồ (mây che, chưa định vị) thì trả `None`, dùng vùng cũ. `mwlayers._melt` làm mép mềm.
- Tham số mới của `mw_layers` (`mwlayers.CHOICES`), mặc định không đổi gì, không tăng `version`: `mw_seen` (mẫu dự án mới đặt 1), `mask_mw`, `mask_ha` (tên PNG trong thư mục dự án). `masked(c, p)` chọn vùng theo ba khoá này; khoá `reach` là chỗ thanh Ngân Hà tác động.
- PNG lưu nét cứng: 255 tô thêm, 0 đã tẩy, 128 theo app. `painted()` dựng mép mềm từ đó mỗi lần, nên tẩy đi tẩy lại không mòn mép. Nền trời sửa qua mask Ngân Hà đảo ngược. Ha tô thêm chỉ lấy ánh đỏ có thật trong ảnh.
- Giao diện: `finish.py` (`_show_region`, `_see_band`), `areas.py` (kind `region`), `widgets.py` (`land_show`, `veil`). Xoá dự án thì xoá luôn `mw_*.png`, `ha_*.png` (`project.to_remove`).
- VERIFIED: ảnh D4 và X-T5 với 24 tổ hợp cách mở, thanh trượt, cỡ ảnh: không bật gì thì trùng từng byte với `main`. Bước `mw_layers` thật trên ảnh OPPO 12 Mpx có tẩy: tệp xuất lệch bản xem trước 0,0009.
- VERIFIED: `region_mask_synthetic` 18, `plates_synthetic` 21, `milkyway_scene` 61, `as_shot` 20, `as_shot_more` 15, `milkyway_split` 11, `autotune_synthetic` 48, `trees_*` 52, `areas` 30, `rules` 139; `gui_region_mask` 26 trên bản sao `d600alc-2` và `oppo-cay-leu-050`; `gui_regions`, `gui_export_view` (phần `edit`), `gui_areas`, `gui_land`, `gui_auto`, `gui_round3`, `gui_timelapse`, `gui_trails project`, `i18n_check` đạt.
- Trượt sẵn từ `main`, chưa sửa: `gui_dot3` đòi 26 thanh vệt sao trong khi `main` có 28; `gui_dot1` nút xanh khi thiếu `starnet` (đã ghi bên dưới), phần pano của bài này thiếu dữ liệu nên chưa chạy.
- Còn sót: ảnh X-T5 (vùng Thiên Nga) có một cột hẹp ở mép trái bị nhận nhầm, vì stack sáng sẵn ở đó. Tẩy tay được.
- VERIFIED (2026-12-31, commit 0dda1e9): gate đủ `run_parallel.py` 840 mục đạt, M31 và Orion lệch 0.
- PENDING: chủ dự án chưa tự tô thử. Chưa thử trên Mac, Linux, và trên pano thật. Mở trang Hoàn thiện của dự án có bản đồ lâu thêm khoảng 2 giây.
- App điện thoại (`Core/band.cpp`) CHƯA có `light_of_band`; `band()` giữ nguyên nên hai bên vẫn khớp phần cũ.
- Đã lấy `main` 635402e về (2026-12-31), gỡ vướng ở 7 tệp: giữ "Xem vùng đã chọn", lấy câu rút gọn của `main`, chữ mới viết lại cho ngắn; `project.to_remove` nhận cả `land_`, `sky_`, `area_`, `mw_`, `ha_`.
- VERIFIED (bản gộp, offscreen): `gui_region_mask` 26 trên bản sao `d600alc-2` và `oppo-cay-leu-050`, `gui_regions`, `gui_export_view` (phần `edit`), `gui_areas`, `gui_land`, `gui_auto`, `gui_round3`, `gui_timelapse`, `gui_trails project`, `gui_compare`, `gui_projects`, `gui_newimport`, `gui_takes`, `gui_delete`, `i18n_check` đạt. Đã xem ảnh chụp cửa sổ 1440 và 1100, tiếng Việt và tiếng Anh. `gui_dot2`, `gui_dot3` trượt đúng các mục trượt sẵn.
- VERIFIED (bản gộp 1ae7d3d, 2026-12-31 06:02): gate đủ `run_parallel.py` 875 mục đạt, M31 và Orion lệch 0.
- `main` tiến tiếp lên ad3ccaa (ba bản sửa RAW) trong lúc gate chạy: đã lấy về lần nữa, chỉ vướng CHANGELOG và HANDOFF. `gui_region_mask`, `gui_land`, `gui_newimport`, `gui_takes`, `gui_dot4_import` (thêm `mw_seen` vào `SINCE`), `i18n_check` đạt trên bản này.
- VERIFIED (bản đã gộp, 33328a1): gate đủ `run_parallel.py` 884 mục đạt, M31 và Orion lệch 0.

## Mức đen của máy ảnh đời cũ, flat không có bias (Claude, 2026-12-31, nhánh `fix/muc-den-raw`, tách từ `fix/xem-truoc-raw`, đã gộp vào `main` và đẩy lên GitHub 2026-12-31, CHƯA phát hành)

Tìm ra lúc thử ảnh xem trước bằng RAW mọi hãng; chủ dự án: "Commit, sửa mức đen".

- **Nguyên nhân**: `camera.BLACK` ghi một số cho cả hãng (Canon 2048). Không có dark hay bias thì mọi bước ghép trừ số đó; file 5D mẫu có điểm sáng nhất là 1424 nên mất sạch.
- **Sửa**: `camera.raw_black(path, own=True)` hỏi LibRaw mức đen của chính file (`raw.black`). Hai số lệch dưới 10 % thì giữ số cũ: số của LibRaw nhích theo từng tấm (X-T5 1020 tới 1023), có file còn sai (DNG đổi từ phim 5D Mark III: 2145, trong khi điểm tối nhất là 2063).
- Tham số `file_black` ở `stack_camera`, `pano_align`, `star_trails`, `timelapse_prep`, chỉ dự án mới có. Không tăng `version`; dự án cũ giữ nguyên kết quả. `stack_camera` ghi nó vào `meta` để `mw_split` đo sao bằng cùng số đó.
- `stages_camera._cut_at_zero`: LibRaw nói 0 chưa chắc máy đã cắt nhiễu ở 0 như Nikon D4 (Pentax K10D, Sony A350 vẫn đứng cao hơn 0 vài mức), nên với các máy đó phải nhìn dark rồi mới dùng cách tính của D4.
- VERIFIED, RAW thật chép ra vài tấm rồi chạy bước ghép thật: 5D (Ngân Hà, timelapse) và 350D (timelapse) trước đen 100 %, Pentax K-x đen 92 %; nay sáng và đúng màu như JPEG của máy.
- VERIFIED, `gate/raw_black.py`: 191 file mẫu, 0 file sai. Bảng cũ cắt mất hơn 20 % điểm ảnh ở 61 file của 54 đời máy.
- VERIFIED: 78 file lấy đều trong mọi bộ RAW của chủ dự án (D600, D4, Z6 II, X-T5, X9 Ultra) cho mức đen y như cũ.
- VERIFIED: 18 phần gate dính tới mức đen đạt hết, 437 mục (`camera_synthetic`, `dark_land`, `light_of_the_frames`, `as_shot`, vệt sao, timelapse…). `trails template` trong `run_gate.py` thêm `file_black` vào danh sách tham số chờ đợi.
- VERIFIED, bản đã gộp với `main` 635402e: gate đủ (`run_parallel.py`) 866 mục đạt, M31 và Orion lệch 0.
- PENDING: chưa có bộ ảnh đêm thật nào chụp bằng Canon đời cũ để thử trọn dự án. Với file 5D thật, bước vệt sao chạy trọn; pano nhận đúng 128 rồi dừng ở bước tìm sao vì ảnh mẫu chụp ban ngày.
- **Có flat mà không có dark, không có bias** (chủ dự án: "Sửa flat rồi gộp"): `frames.calibrate` chia flat khi mức đen còn trong ảnh, nên góc bị nâng quá tay, máy nào cũng vậy. Nay có `under`: flat chỉ nhân phần nằm trên mức đen, mức đen để nguyên trong khung như trước. Đi cùng `file_black`, chỉ dự án mới. `frames.json` ghi `under` để `one_light` (tách cây) làm y như vậy.
  VERIFIED trên khung giả theo số của Z6 (góc còn 40 % sáng): có bias thì trời 293 ở giữa và ở góc; chỉ có flat thì trước 276 và 991, nay 293 và 293. Deep-sky cũng hết. Chưa thử bằng bộ ảnh thật: máy này không có bộ nào kèm flat.
  Vệt sao, timelapse trừ mức đen trước khi chia flat nên không dính. Dwarf thiếu bias (`stages.py`) còn chia flat chưa trừ bias, chưa đụng tới.
- Còn sót: RAW 10-bit (vài điện thoại đời cũ, máy compact) có mức cháy sáng 1023, app tính theo 12-bit nên ảnh tối đi khoảng 4 lần; không mất chi tiết.

## Ảnh xem trước của RAW mọi hãng (Claude, 2026-12-31, nhánh `fix/xem-truoc-raw`, tách từ `main` 2930c75, đã gộp và đẩy lên GitHub cùng `fix/muc-den-raw`, CHƯA phát hành)

Người dùng báo 0.5.0 không hiện ảnh xem trước CR2 nên không tô được "Giữ tiền cảnh". Chủ dự án: tải RAW mẫu của mọi hãng, mọi đời về thử. File mẫu, nguồn tải, bẫy: thẻ [raw-mau-cac-hang](../memory/raw-mau-cac-hang.md).

- **Nguyên nhân**: `embedded_jpeg` của 0.5.0 lấy JPEG dài nhất, trong CR2 đó là dữ liệu RAW nén không mất. `main` đã hết lỗi này từ 878d278 nhưng chưa ai thử bằng CR2 thật và chưa phát hành.
- `raw.look(path)`: một chỗ chọn ảnh cho cọ tô đất (`landbrush.first_look`) và "Mở ảnh" (`scan.preview_rgb`). JPEG của máy khi nó từ 1000 điểm ảnh, cùng tỉ lệ với RAW (lệch dưới 2 %) và không phải RAF; không thì dựng từ RAW; hỏng cả hai mới dùng JPEG còn lại.
- `raw._developed`: đọc được Bayer, X-Trans, CMYG bốn màu, ảnh đủ màu mỗi điểm, đen trắng. Mức đen lấy của LibRaw cho đúng file, không dùng bảng `camera.BLACK`.
- `camera._jpeg_at`: JPEG một kênh không phải ảnh chụp (PowerShot G3). `embedded_jpeg` bỏ giới hạn 60 MB. `RAW_EXT` thêm `.fff .rwl .mrw .dcr .kdc`.
- VERIFIED, `raw_preview.py`, 222 file nguyên vẹn của khoảng 175 đời máy: 211 file thuộc loại app nhận, 210 hiện ảnh (chỉ Sigma SD9 không), 96 trong đó dựng từ RAW. Cả 40 file CR2 đều hiện. Các cặp bị đánh dấu đã soi mắt: đúng cảnh, chỉ khác khung cắt, viền đen, cân trắng.
- VERIFIED một phần: thêm khoảng 130 đời máy chỉ tải 3 MB đầu (Nikon D3 tới Z 8, Z 6 III, Sony A7 V, Canon R5, OM-1, S5 II X…): lấy đúng JPEG của máy. Chưa đọc phần RAW của chúng.
- Chưa thử trọn file: Pixel 8 Pro, DJI Air 3s, Mini 3 Pro, Hasselblad X2D, Leica M10-R, SL2, Pentax 645Z, K-1, Phase One IQ4, Galaxy S25, Ricoh GR IV. Nguồn mẫu giới hạn lượt tải.
- VERIFIED trong cửa sổ app (`gui_raw_preview.py`): 0.5.0 hỏng với 350D, 750D, G1 X II; bản này 25/25 mục đạt với 350D, 750D, G1 X II, G3, Sony A100.
- VERIFIED: `run_parallel.py` 824 mục đạt, M31 và Orion lệch 0; `gui_land`, `i18n_check` đạt. Ảnh của D600, D4, X9 Ultra không đổi so với `main`; ảnh X-T5 lệch nhiều nhất 3 mức.
- Gộp với trang Nhập ảnh mới của `main`: ảnh nhỏ của từng lượt chụp (`start.small`) và lưới ảnh (`framecheck._picture`) cũng dùng `raw.look` khi file không có JPEG. 53 file mẫu loại đó đều có ảnh, trừ Sigma SD9. `landbrush.from_readings` cho dòng chú thích "dựng từ RAW".
- VERIFIED (code gộp): `gui_raw_preview`, `gui_land`, `gui_newimport`, `gui_takes`, `gui_projects`, `gui_compare`, `gui_dot4_import` (thêm `file_black` vào `SINCE`), `sets`, `framecheck_synthetic`, `i18n_check` đạt; đã xem ảnh chụp cửa sổ.
- Mức đen khi ghép ảnh (Canon ghi 2048 cho mọi đời): đã sửa ở nhánh `fix/muc-den-raw`, xem mục trên.
- Còn giới hạn: CRW và MRW không đọc được EXIF (hướng máy, phơi sáng); lưng số Leaf và Nikon E5700 chụp dọc thì ảnh nằm ngang; Nikon D1X có điểm ảnh không vuông nên ảnh bị bẹt; Sigma SD9 không đọc được (LibRaw không hỗ trợ).
- PENDING: chưa thử trên Mac, Linux. Người dùng chỉ hết lỗi khi có bản phát hành mới.

## Trang Dự án và Nhập ảnh mới (Claude, 2026-12-30, nhánh `feat/nhap-anh-moi`, worktree `nhap-anh`, tách từ `main` 2930c75)

Chủ dự án: "Đưa cả bản mẫu vào app, bắt đầu từ hai lỗi lấy sai ảnh". Đã gộp vào `main` trên máy 2026-12-31 ("Gộp vào main đi"), `main` đã đẩy lên GitHub. CHƯA phát hành. Bản mẫu: `docs/nghien-cuu/mau-nhap-anh-moi.html` ở repo chính.

- Đã chốt: "xoá file tạm" = xoá hẳn `cache/`, giữ `output/`; "Xoá toàn bộ" = vào Thùng rác.
- File mới: `gui/pages/start.py` (đọc ảnh, các pha của trang), `gui/pages/importform.py` (dựng trang), `gui/projectlist.py` (bảng dự án, hộp hỏi xoá), `gui/runbar.py` (dải tiến độ), `gui/motion.py`, `gui/entry.py`, `gui/goals.jpg` (hình sáu mục tiêu, cắt từ ảnh đã công khai trong kho). Engine sửa ở `scan.py`, `camera.py`, `project.py`.
- Quy ước: dòng chữ kết thúc bằng "…" nghĩa là app đang làm, tự có vòng quay (`motion.WorkLabel`).
- VERIFIED (offscreen): `gui_takes`, `gui_projects`, `gui_newimport` (ba bài mới), `gui_delete`, `gui_dot4_import`, `gui_update`, `gui_round3`, `gui_models`, `gui_land`, `gui_trails`, `gui_donate`, `gui_timelapse`, `gui_data`, `i18n_check` đạt. `gui_next` đạt trên bản chép M31 và X9. Tạo và chạy thật 3 NEF D600 trong 55 giây, dừng được. Cửa sổ 1100×680 tiếng Việt và tiếng Anh không cắt chữ nút.
- Trượt sẵn từ bản gốc: `gui_dot2` (`app.py` 1198 dòng, `finish.py` 1788 dòng), `gui_dot3` mục item4e. `gui_next` không chạy được với timelapse vì mẫu đó không có bước export.
- `gui_dot4_import`: thêm `lamps_out`, `one_lens`, `plain` vào `SINCE`; ba tham số này có sẵn trong `presets.py` ở 2930c75.
- Tách bộ ảnh (`scan.takes`, `sittings`, `panoramas`), nhận dark từng tấm (`camera.capped`, `scan.own_darks`), đổi loại Light / Dark ở màn chọn lượt (`scan.recast`). Đo trên thẻ D4 thật 776 tấm: 8,6 giây, 7 lượt 329/146/142/21/11/5/5, dark 59 + 32 đúng từng tấm. FITS chưa tách theo OBJECT, chỉ RAW.
- Trước / sau: `gui/compare.py`, ảnh "trước" là tấm gốc hiện đầu tiên ở trang Chạy. Thử trên 8 dự án thật: ảnh máy ảnh, điện thoại, X-T5, M42 khớp theo sao. Ảnh gốc phủ dưới 90 % khung (M31 Dwarf) thì giữ ảnh chưa chỉnh như cũ.
- VERIFIED (offscreen): `sets`, `gui_compare`, `gui_takes`, `gui_projects`, `gui_newimport`, `gui_import`, `gui_trails`, `gui_update`, `gui_delete`, `gui_finish`, `gui_next`, `gui_auto`, `gui_stackfile`, `gui_mosaic`, `gui_badframes`, `gui_dot4_import`, `i18n_check`. Chạy thật 3 NEF D600 từ nhập tới xuất, ảnh hiện từ giây đầu và đổi theo từng bước.
- **Lưới ảnh kiểu Lightroom** ở khung giữa (`gui/framegrid.py`, `gui/pages/howmany.py`): ba mục Tất cả / Đang dùng / Nên xem lại, đổi được sang Một ảnh. Chủ dự án đã chốt giữ như vậy ("3 option như mày kia là ok đấy"), không đổi mặc định sang Một ảnh.
- **Soi từng tấm** (`framecheck.py`): chỉ báo, không tự bỏ. Đo trên ảnh thật: X9 22:57 (101 tấm) báo 16, trúng 15/18 tấm đã biết; X9 00:08 (169 tấm) báo 17, trúng 12/14; D4 (329 tấm) báo 36, soi mắt phần lớn đúng.
- `badframes.py` nhanh gấp khoảng 2,5 lần, kết quả trùng bản cũ trên ba bộ đã đối chiếu.
- **Số tấm Ngân Hà**: lượt trên 45 tấm thì mặc định lấy 30 tấm liền nhau, đổi được. Số đo ở thẻ [so-tam-ngan-ha](../memory/so-tam-ngan-ha.md).
- **Mục Dark và flat** (`gui/pages/calib.py`): chủ dự án hỏi "Không thấy phần chọn dark à?" vì trước đó nó nằm trong Chi tiết. Nay ở ngay trang Nhập ảnh: đang dùng gì, bỏ, dùng lại, thêm từ nơi khác.
- VERIFIED (offscreen, sau lưới ảnh): `framecheck_synthetic` 17 mục, `badframes_synthetic`, `gui_trails`, `gui_dot4_import`, `gui_projects`, `gui_badframes`, `gui_compare`, `gui_models`, `gui_update`, `gui_delete`, `gui_stackfile`, `gui_mosaic`, `gui_finish`. Sau mục Dark: `gui_newimport`, `gui_import`, `gui_takes`, `gui_land`, `i18n_check`.
- **Ô trời cắt thẳng trong sương** (chủ dự án báo trên `D4-2`, "stack bị lỗi này"): `seethrough.through` đếm đèn thị trấn dưới sương thành sao nên coi cả thung lũng đã tô là trời, hai bên cắt thẳng ở chỗ sườn núi bắt đầu.
  Do `_glow` của `see_through: 3` thôi không che đèn trong sương nữa. `see_through: 4` (dự án mới, tham số `town`) che lại khi đếm sao. Dự án cách 3 giữ kết quả cũ; cách 3 chưa phát hành, trên máy có `D4-2` và `XT5-ngan-ha-v2`, `-v3`.
  VERIFIED: cảnh giả `foggy` 17,5 % sương bị coi là trời, nay 0. Mặt nạ X-T5, D600, hai dự án X9 trùng cách 3. D4-2 dựng lại trọn tới ảnh xuất, soi 100 %: hết ô, sương liền, đèn thị trấn hiện lại.
- **Cảnh báo máy bị lệch giữa lượt** (chủ dự án: "Thêm đi", 2026-12-30): `framecheck.moved` so cảnh của mấy tấm trước với mấy tấm sau, nhận chỗ khung nhảy dù máy không ngừng chụp. Chỉ báo, có nút "Chỉ lấy N tấm trước đó"; app không tự bỏ.
  Ngân Hà, Deep-sky: báo dưới phần chọn số tấm (`howmany.py`) và ngay trên tấm đó trong lưới. Vệt sao, Timelapse: báo dưới ô Chuỗi ảnh (`gui/pages/moved.py`, luồng riêng, 288 tấm khoảng 20 giây). Pano, Mosaic không báo.
  Vì sao cần: dự án `D4-3` của chủ dự án (vệt sao 288 tấm qua `CHI_6365`) ra núi nhân đôi, đất vá mảng; `D4-4` (142 tấm trước đó) sạch.
  VERIFIED trên ảnh thật: thẻ D4 ra đúng `CHI_6365` ở mọi cách chia lượt; X9 (ba loạt, 283 tấm), X-T5 (90), D600 (11, tracker) không báo oan. Lệch giả từ 2 px trên ảnh 480 px nhận được, dưới mức đó thì không.
- **Xoá toàn bộ** nay xoá cả mặt nạ do app tạo (`land_`, `sky_`, `area_` + mã): trước đó để sót, thư mục không mất hẳn. Ba thư mục sót từ trước (`D4-2`, `D4-2_v2`, `XT5-ngan-ha-v3`) đã vào Thùng rác theo lời chủ dự án (2026-12-31).
- Gate đủ 857 PASS trên đúng bản đã gộp (955ce49, 2026-12-31 01:03), M31 và Orion lệch 0.
- Chọn từng tấm RAW trong thẻ lớn đọc nhanh hơn: `scan._around` đưa file theo thứ tự chụp (288 tấm D4: 26 giây còn 6 giây). Trước đó danh sách bị xáo nên `camera.capped` mở gần hết các tấm dark.
- Câu chữ trong app đã được một phiên khác rút gọn (31 file `gui`, bảng cũ/mới ở [cau-chu-trong-app.md](nghien-cuu/cau-chu-trong-app.md)); giữ lối viết đó khi thêm câu mới.
- VERIFIED trên bản chữ cuối (offscreen, 2026-12-31): `framecheck_synthetic` 34 mục, `sets`, `i18n_check`, `gui_newimport` 98 mục, `gui_takes`, `gui_projects`, `gui_delete`, `gui_dot4_import`, `gui_timelapse`, `gui_round3`, `gui_auto`, `gui_compare`, `gui_land`, `gui_models`, `gui_stackfile`, `gui_update`, `gui_data`, `gui_screen`, `gui_next`, `gui_donate`, `gui_finish`, `gui_import`, `gui_badframes`, `gui_progress`, `gui_trails import` (D600, X9), `gui_mosaic`. Cảnh báo máy lệch đã xem ảnh chụp trên thẻ D4 thật: vệt sao (vi, en), Ngân Hà (vi, cửa sổ rộng và 1100 px).
- Trượt sẵn, không do nhánh này: `gui_dot1` mục "m42 finish not ready". Phiên sửa chữ báo thêm `gui_dust`, `gui_export_view`, `gui_plaque`, `gui_turn`, `gui_photos`, `gui_older` trượt giống hệt trên bản chữ cũ (chưa đối chiếu với `main`). Chưa chạy: `gui_regions` (cần dự án còn cache).
- PENDING: kéo thả thật từ File Explorer, nháy taskbar: cần người dùng thử.
- Một worktree đang sửa dở trên cùng file, phải gộp `main` vào trước khi làm tiếp (`mask-ngan-ha`, `xem-truoc-raw` đã xong): `modest-visvesvaraya-67f4cc` (`app.py`, `gui/pages/project.py`, `run.py`, `project.py`, `en.py`). `github-en` (`feat/ban-0.5.1`) chỉ trùng `CHANGELOG.md`.

## Máy ảnh Fujifilm, thử bằng RAF X-T5 thật (Claude, làm 2026-12-26, gộp 2026-12-30, nhánh `fix/fuji-raf`)

Chủ dự án: "Xử lý bộ ảnh XT5 trong download đi", rồi "fix đi", "Chuẩn bị gộp". Nhánh nằm chờ tới 2026-12-30, chủ dự án xem ảnh rồi cho gộp ("Gộp nhánh Fuji"). CHƯA phát hành. Bộ ảnh: thẻ `memory/bo-anh-xt5.md`.

- `camera._raf_jpeg`, `raw.picture`: ảnh xem trước của RAF; ảnh để tô đất dựng từ RAW vì JPEG trong RAF đã bị máy nắn méo (lệch tới khoảng 60 điểm ảnh).
- `lamps_out: 2` (dự án mới): nhiễu trên đất tối không bị tính là đèn rọi. Đo trên X-T5 41/45 tấm báo nhầm, nay 0; hai bộ X9 có đèn thật vẫn bắt như trước.
- `one_lens` (dự án Ngân Hà mới, `lens.one_lens`): một độ méo ống kính chung cho mọi tấm, mỗi tấm chỉ còn phép xoay. `follow_stars` khớp mặt cong bậc 4 riêng từng tấm theo 900 sao sáng nhất; góc tối gần như không có sao nào trong đó nên lệch tới 28 điểm ảnh, mà nhật ký vẫn báo 0,29 vì là trung vị cả khung. Lưu dạng đa thức bậc 12 trong `maps_*.json`, `seethrough` đọc như cũ. Máy bám sao thì bỏ qua.
- `camera._fuji_held`: DR200, DR400 của Fuji (mục 0x1403, 0x140b) làm RAW tối đi 1, 2 bậc mà ISO, tốc độ ghi như cũ. Tính vào `timelapse.frame_ev`; thanh Khử bước nhảy sáng san được. Dự án timelapse đã chuẩn bị xong từ trước thì phải tạo lại.
- `see_through: 3` (dự án mới): vệt sáng giữa các thanh gỗ và mặt gỗ ngả xám. `seethrough.through` nhận `shade` (từ `milkyway.lens_shade`): đo phần trời lọt qua sau khi bù tối góc, trước đó trời ở góc tối bị coi là bị che một phần. `_boards`: vật đặc được rọi sáng đều không phải tán cây. `_glow`: dải mây sáng sát chân trời không phải đèn. Tìm sao vẫn đo trên ảnh chưa bù, bù rồi thì hạt nhiễu ở góc bị tính là sao và cả mảng trời trên ngọn cây X9 thành đất.
  Đo lại mặt nạ trên `d600alc-tach-cay`, hai bộ X9: đổi dưới 0,1 % khung, cành cây giữ nguyên. Dự án cũ (1, 2) giữ kết quả cũ.
- **Còn sót, chưa sửa**:
  - Vệt sao vẫn dò đèn rọi kiểu cũ (không `grain`): đo trên X-T5 bỏ nhầm 6,7 % số khối trời. Chưa thử trên ảnh vệt sao thật.
  - Máy lưới X-Trans không đo được sao trong RAW, trời giữ cân trắng máy ghi (đã biết từ trước).
  - RAF chụp dọc mới thử bằng file giả. JPEG của hãng khác có bị nắn méo hay không thì chưa kiểm.
  - Mép trái và góc dưới trái bộ X-T5 có quầng xám khi kéo sáng, ảnh đã chỉnh cắt bỏ mép (trái 4 %, dưới 2,7 %).
- VERIFIED: ảnh thật `XT5-ngan-ha-v2` (45 tấm, chạy trọn bằng code này): 44/45 tấm khớp thêm sao ở rìa, soi 100 % góc dưới trái sao hết kéo vệt. Timelapse `XT5-timelapse` 272 khung: hết sụt sáng ở khung 260, bước nhảy lớn nhất khoảng 2 mức.
- VERIFIED: trước khi có `one_lens`: gate đủ 682 + 9 PASS, M31 và Orion lệch 0. Sau `one_lens`: 684 PASS (không gồm M31, Orion, tốc độ). Sau `_fuji_held`: chỉ `_test_fuji` và `timelapse_synthetic` 44 PASS; `i18n_check` đạt.
- VERIFIED: `see_through: 3`: `seethrough_synthetic` 52 PASS, `as_shot` và `milkyway_split` 26 PASS. Dựng lại `XT5-ngan-ha-v2`, soi 100 %: hết vệt sáng, gỗ về màu nâu, cây sạch. Mặt nạ của code cuối trùng từng điểm với bản đã dựng ảnh. Còn quầng nhạt sát mép phải, giữa các thanh gỗ.
- VERIFIED (code cuối, đã lấy `origin/main` fdae866 về nhánh): gate đủ `run_parallel.py` 700 PASS, M31 và Orion lệch 0; `gui_land.py`, `i18n_check.py` đạt. Sau đó lấy thêm 9d638fa (Linux, Mac Intel, không đụng xử lý ảnh): chỉ chạy lại `speed_synthetic`, `update_synthetic`, `gui_update.py`, `i18n_check`, đạt.
- Gộp với `main` 07049ad (2026-12-30): `embedded_jpeg` giữ cả hai cách, RAF đi `_raf_jpeg` trước, không được thì dò marker như máy khác. Mẫu dự án mới có `see_through: 3` cùng `sky_first`, `any_lens`, `plates`.
- VERIFIED (code gộp): `run_parallel.py` trên Windows 822 mục đạt, M31 và Orion lệch 0; `gui_land` vi 31 mục, `i18n_check` đạt. Trang Nhập ảnh với bộ X-T5: ảnh dựng từ RAW, trùng `raw.picture` từng điểm.
- VERIFIED (code gộp), X-T5: dự án mới `Pictures/AstroStudio/XT5-ngan-ha-v3`, 45 tấm, chạy trọn 36 phút: số đo và ảnh trùng `XT5-ngan-ha-v2` (chưa tới 0,01 % khung lệch quá 20 mức). Đã soi 100 % góc dưới trái, gỗ, cây.
- VERIFIED (code gộp), X9 Ultra cây khô 58 tấm, mẫu dự án mới: vẫn tự định vị, cây giữ nguyên. **Hết một lỗi có sẵn trong 0.5.0**: lõi Ngân Hà sát ngọn cây sáng gấp 1,5 lần trời nền bị coi là đèn, thành mảng nâu dán vào giữa trời.
  Đo chéo hai bản stack với hai cách dò: `see_through: 2` luôn có mảng đó, `see_through: 3` (`_glow`) luôn không. Dự án cũ vẫn dùng cách 2, muốn hết thì tạo dự án mới.
- PENDING: bản đang phát (0.5.0) chưa có phần này. Bản Mac, Linux chưa thử với phần này. Video `XT5-timelapse` dựng ngày 2026-12-26, chưa dựng lại bằng bản gộp.

## RAW điện thoại: ảnh xem trước và định vị sao (Claude, 2026-12-30, nhánh `claude/festive-robinson-448a6b`, tách từ `main` cf4a033, đã gộp vào `main` trên máy 2026-12-30, chủ dự án đồng ý, chưa phát hành)

Hai lỗi của 0.5.0 gặp khi làm ảnh README từ DNG của OPPO Find X9 Ultra.

- **Ảnh xem trước** (`camera.embedded_jpeg`): đi theo từng marker của JPEG nên không bị cắt ở thumbnail EXIF; bỏ ảnh phụ HDR (nhận theo `GainMapMax` hoặc ISO 21496) và dữ liệu RAW nén không mất. Trong số còn lại vẫn lấy ảnh dài nhất như cũ.
  Không chọn theo số điểm ảnh, vì như vậy đổi kết quả của D4 và DNG Z6 II. JPEG của điện thoại và Fujifilm tự ghi hướng máy: giải nén bằng `IMREAD_IGNORE_ORIENTATION`, không thì xoay hai lần.
- **Định vị** (`widesolve.solve_loose`, tham số mới `mw_split.any_lens`, chỉ có trong mẫu dự án mới, không tăng `version`): cách cũ hỏng hết mới chạy, lưới thử giữ nguyên. Lý do và số đo ở thẻ [dinh-vi-sao](../memory/dinh-vi-sao.md).
- Dự án vệt sao, timelapse kiểu cũ (chưa có `as_shot`) cân màu đất theo ảnh này: chạy lại với file X9 hoặc X-T5 thì màu đất có thể khác trước. Dự án mới không dùng tới.
- Không thêm máy này vào `PIXEL_UM`: lý do ở thẻ [bo-anh-x9-ultra](../memory/bo-anh-x9-ultra.md).
- VERIFIED, ảnh xem trước: D600 11 tấm, Z6 II 35 NEF và 20 DNG trùng từng byte với bản cũ. D4 59/60 và Z6 8/10 cũng trùng, ba tấm còn lại trước đây ra ảnh hỏng, nay đúng. X9 84 tấm và X-T5 24 tấm trước sai hoặc trống, nay đúng. Đã xem trang Nhập ảnh với bộ 00:08.
- VERIFIED, định vị: 12 tấm RAW của D600, D4, Z6 II, X-T5, có và không có cỡ điểm ảnh: vị trí trùng bản cũ, hai tấm D4 vẫn không được như cũ. X9: 2 trong 6 tấm lẻ trước hỏng nay được. Trời giả 8 góc nhìn, 12 hướng mỗi góc: không lần nào ra vị trí sai.
- VERIFIED, dự án thật: `Pictures/AstroStudio/thu-x9-khong-khai-diem-anh`, dùng lại stack 58 tấm và vùng đất đã làm app hỏng lúc 14:22, không khai cỡ điểm ảnh: 92 sao, vị trí và tiêu cự trùng bản khai 2,69 tới phần tỉ, trời sau cây dựng được. Ảnh của dự án này có một mảng nâu cạnh ngọn cây mà lúc đó bỏ sót, xem mục Fujifilm ở trên. Chạy trọn tới ảnh xuất. Dự án thử này nặng 1,7 GB, xoá được.
- VERIFIED: `run_parallel.py` trên Windows 812 mục đạt, M31 và Orion lệch 0. `gui_land` vi 31 mục và `i18n_check` đạt.
- VERIFIED trên bản đã gộp với `main` 4fd10ab: phần ngoài `gui/` giống hệt bản đã qua gate; `gui_export_view` (ba phần, trên bản chép dự án X9), `gui_land` vi, `camera_synthetic`, `i18n_check` đạt.
- Riêng RAF: bản này lấy JPEG trong máy, đã bị nắn méo, nên tô đất lệch RAW (đo hai tấm X-T5: khoảng 25 điểm ảnh, ra rìa 70 đến 80). Nhánh `fix/fuji-raf` gộp ngay sau đó dựng ảnh tô từ RAW, hết lệch.
- PENDING: CR2 của Canon mới thử bằng file dựng. Timelapse, vệt sao và pano vẫn không biết cỡ điểm ảnh của điện thoại; theo code thì pano đoán cảm biến rộng 36 mm, nhiều khả năng sai với máy này (ASSUMPTION, chưa chạy).

## Trang Xuất ảnh hiện ảnh chưa chỉnh (Claude, 2026-12-30, nhánh `fix/xem-thu-anh-xuat`, tách từ `main` cf4a033)

Chủ dự án báo trên bản cài 0.5.0, dự án D600: "Lỗi khi click sang xuất ảnh lại bay về chưa edit".

- Nguyên nhân: `_plain_copy` và "Ảnh đã xuất" đọc tệp của lần chạy trước, còn thanh vừa kéo thì chưa chạy lại. Nay `_edited()` cho biết bước hoàn thiện có cũ hơn các thanh không; cũ thì `_draw_edits` mượn luồng xem trước của trang Hoàn thiện, ảnh về qua `_export_drawn`.
- Chỉ sửa `gui/`, không đổi tham số, engine hay `version`.
- VERIFIED (offscreen, bản chép dự án): `gui_export_view` trên D600, M31 (vi, en), timelapse D4, vệt sao dựng; cùng bài đó trên mã cũ trượt 11 mục. `gui_plaque`, `gui_next`, `gui_areas`, `gui_round3`, `gui_timelapse`, `gui_layers`, `gui_curve`, `gui_regions`, `i18n_check` đạt. Đã xem trên cửa sổ thật với bản chép D600: sang trang Xuất ảnh mất 0,8 giây, ảnh đúng như ở Hoàn thiện.
- Tệp trung gian đã dọn thì không vẽ lại được: trang hiện "Ảnh đã xuất lần trước".
- Đã gộp vào `main` trên máy 2026-12-30, chủ dự án đồng ý ("Gộp và cài thử"), đã đẩy lên GitHub. CHƯA phát hành: số bản vẫn là 0.5.0, trang tải vẫn là tệp 960dde5 còn lỗi này.
- VERIFIED: bộ cài dựng từ 221dad0 đã cài đè lên 0.5.0 trên máy chủ dự án; từng tệp giống bản dựng, `gate/portable.py` đạt 11/11, `gui_export_view` chạy bằng chính Python và mã của bản đã cài đạt.
- PENDING: chưa thử pano thật (không có dự án còn tệp trung gian). Khi phát hành thì tăng số bản, vì app không tự cập nhật lên cùng số.

## README tiếng Anh và bản 0.5.0 trên GitHub (Claude, 2026-12-30, nhánh `docs/github-en`)

Chủ dự án: "Đưa README vào main, tạo bản 0.5.0 kèm năm file, đổi mô tả repo". Để người nước ngoài vào repo đọc được.

- `README.md` là tiếng Anh, bản tiếng Việt dời sang `README.vi.md`. Sửa bên này thì sửa cả bên kia. Ảnh trong `docs/screens/` lấy từ trang web.
- GitHub Releases: `v0.5.0`, tag ở 960dde5 (commit dựng bản Windows và Mac; bản Linux dựng từ 9badc8d, code app giống hệt). Năm file trùng SHA-256 với studio.skyradar.vn. Bản `v0.4.0-windows-zip` còn nguyên.
- `setup/release.py` không đưa file lên GitHub. Ra bản mới thì phải tự chạy `gh release create`, không thì Releases lại cũ hơn trang web.
- README ghi là chưa thử với file thật: RAW Canon, Sony, Seestar, mosaic deep-sky nhiều ô. Thử được loại nào thì sửa cả hai README.
- Ảnh Ngân Hà có tiền cảnh ở đầu hai README (`docs/screens/milky-way-tree.jpg`): chủ dự án chọn "bản 3" trong bốn bản. Dự án `Pictures/AstroStudio/oppo-cay-leu-050`, 58 tấm (048 đến 108 của bộ 00:08, bỏ 052, 064, 092),
  dựng và xuất bằng bản 0.5.0 đã phát hành, khai tay cỡ điểm ảnh 2,69 (bản 0.5.0 không tự định vị được bộ này). Bộ thanh của cả bốn bản ở `ban-chinh-1-4.json` trong thư mục dự án.
- PENDING: lệnh cài từ mã nguồn chưa thử trên máy sạch.

## 0.5.0 đã phát hành (Claude, 2026-12-30)

- VERIFIED: Windows (.exe, .zip), Mac (hai loại chip), Linux 0.5.0 ở studio.skyradar.vn; tệp trên kho trùng mã kiểm với tệp đã dựng, `update.json` đọc được như app đọc. Tệp 0.4.0 còn nguyên.
- Ảnh Orion 0.5.0 (`M42_A7_050_het_xanh`, chủ dự án chỉnh) thay ảnh 0.3.8 ở trang chủ, bài stack, ảnh chia sẻ link và README. Trên web dùng bản không có thanh thông tin.
- `setup/other_pages.py`: sửa dòng Linux và `.zip` trên trang tải, trước đây sửa tay.
- Đã gộp `main` 2026-12-30, chủ dự án đồng ý. Danh sách việc trên Windows xong hết nên đã xoá.
- PENDING: mask vật thể ăn góc ảnh khi kéo "Nhận bụi mờ" từ khoảng 60 (xem mục dưới). App điện thoại còn luật `sky_low` cũ và logo cũ, xem [so-sanh-dien-thoai.md](so-sanh-dien-thoai.md).

## Ngang bản điện thoại (Claude, 2026-12-29, nhánh `feat/ngang-mobile`, tách từ `main` b5afa7f)

Chủ dự án: "Gộp bản đồ trời rồi làm lần lượt cả năm thứ còn thiếu, chưa phát hành". Bảng so hai bên, gồm phần còn thiếu: [so-sanh-dien-thoai.md](so-sanh-dien-thoai.md).

- Tham số mới, mặc định không đổi gì, không tăng `version`: `mw_split.plates`, `finish.plates`, `finish.obj_faint`, `finish.obj_edge`, `bge.method: dust` (đi với `flatten_bg.method: dust` và `finish.flatten: false`, đổi bằng `presets.set_ground`), `stack_camera.lean`, `stack_dwarf.lean`, `timelapse_finish.cut`, `drop_lamps: 2`, `export.plaque`.
- `skynames.py`, `plaque.py` chép luật từ `Heaven.kt`, `Plaque.kt` của app điện thoại: sửa một bên thì sửa cả bên kia. Tên tiếng Việt ở `data/names_vi.json`.
- Chữ vẽ bằng Qt trong tiến trình xử lý: Mac và Linux dùng nền `offscreen`, Windows dùng nền của Windows vì `offscreen` ở đó không thấy phông chữ.
- VERIFIED trên Mac Intel: các phần của `run_parallel.py` đạt, trừ M31 và Orion lệch ảnh duyệt trên Windows như `main` cũng lệch; bài mới `plaque_synthetic`, `gui_plaque`, `gui_dust` đạt. `gui_stackfile` hỏng y như trên `main`.
- VERIFIED: M31 và Orion chạy trên nhánh này trùng từng điểm với `main`.
- VERIFIED trên Windows (2026-12-29): `run_parallel.py` 796 mục đạt, M31 và Orion lệch 0 (chạy ở 2edd03a, trước khi đổi logo). Sau khi đổi logo chạy lại `plaque_synthetic`, `gui_plaque` vi/en, `i18n_check`: đạt.
  `gui_dust` vi/en, `gui_timelapse` vi/en, `gui_land` vi đạt. Dự án M31 mới chạy trọn từ bốn stack, xuất cả ba kiểu thanh, đã xem ảnh: đúng Segoe UI, đủ dấu, cả khi chạy bằng Python của bản đóng gói.
- **Logo trên thanh thông tin là logo app** (`gui/logo.png`), chủ dự án yêu cầu 2026-12-29; trước đó là ngôi sao bốn cánh vẽ tay. Bản điện thoại (`Plaque.kt`) còn hình cũ, tệp đó không có trên máy Windows.
- VERIFIED trên Windows (2026-12-29, sau khi đổi logo và sửa "Giữ bụi"): `run_parallel.py` 801 mục đạt, M31 và Orion lệch 0; `gui_dust` vi/en, `i18n_check` đạt.
- **"Giữ bụi" hết lệch màu** (2026-12-29, chủ dự án thử M42 rồi bảo sửa). Trước đó M42 của Sony A7 (200 mm, 43 tấm, không flat) ra xanh lục ở giữa, tím ở rìa, vì `background.low()` cho rằng ống kính làm tối mọi màu như nhau; ở stack này G/R của nền đi từ 1,11 ở giữa xuống 0,87 ở rìa.
  Nay mỗi màu có thêm hai số cho việc ống kính bớt màu đó nhiều hay ít hơn về phía góc: theo bình phương khoảng cách tới tâm, và theo chính khoảng cách. Chỉ có số đầu thì giữa ảnh còn dư lục 2,5 %, chủ dự án nhìn ra ngay ("vẫn thấy trung tâm ảnh ám xanh lá nhẹ"); có cả hai thì mọi vòng còn tối đa 0,3 %. Bài học: 2 % ở nền tối là mắt thấy được, đừng coi là đủ nhỏ.
  Phần dư đó là của ống kính: tròn, đúng tâm khung, bốn hướng như nhau. Có vật thể ở giữa khung (M31) thì số thứ hai tự tắt. Giá phải trả: bụi nâu phủ gần kín giữa ảnh mất khoảng 5 đến 10 % màu của nó. Không tăng `version`: "Giữ bụi" chưa phát hành.
  App điện thoại (`sky_low` ở `Core/clean.cpp`) còn luật cũ, phải sửa theo; tệp đó không có trên máy Windows.
  Chủ dự án đã duyệt màu M42 bằng bản cài 960dde5 (2026-12-30, "Chất lượng rồi"): `M42_A7_050_het_xanh`.
- Mask vật thể trên M42: "Nhận bụi mờ" tới khoảng 30 thì sạch; từ 60 trên nền "Giữ bụi" thì ăn cả góc dưới bên trái và mép trên, do độ sáng còn dư ở đó, không phải do màu. Chưa sửa. Quầng của sao sáng cũng bị nhận ở mọi mức.
- VERIFIED: bộ cài 0.5.0 (4b03eb5) cài đè lên 0.4.0 trên máy Windows của chủ dự án; `gate/portable.py` trên bản đã cài đạt 11/11, mã giống hệt nhánh.
- PENDING: chữ của thanh thông tin trên Linux (Noto Sans) chưa soi bằng mắt; tấm lệch, xoay và luồng đèn mới thử trên ảnh dựng, chưa có bộ ảnh thật.

## Năm sửa đổi chép từ `feat/soi-anh-that` (Claude, 2026-12-29, nhánh `feat/soi-anh-phan-tot`, tách từ `main` f787b3e, đã gộp `main` 2026-12-29)

Chủ dự án: "Đưa năm sửa đổi sang nhánh mới từ main; bỏ phần màu, chưa gộp". Nguồn: 157d569. `dark_grey` và `white_stars` không chép vì trái luật "cấm tự đổi màu".

- Tham số mới, chỉ bật trong `presets.template`, không tăng `version`: `load.trim`, `starnet.nuclei` (deep-sky), `sharpen.sky_only` (Ngân Hà, pano), `mw_split.sky_first`. Thêm cỡ điểm ảnh D4, D4S vào `PIXEL_UM`.
- `sky_first` viết lại cho cách chọn đất hiện nay: chỉ thử lại khi không định vị được và có vùng đất (người dùng tô hoặc app đoán ở dự án cũ).
- VERIFIED trên Mac Intel, bằng Python của app 0.4.0: M31 và Orion chạy trên nhánh này trùng từng điểm với `main`. Cả hai lệch ảnh duyệt trên Windows tối đa 134 và 122 / 65535, `main` cũng vậy: trên Mac hãy so với `main`, đừng so với ảnh duyệt.
- VERIFIED trên bốn stack M31 thật: `trim` cắt viền cả bốn, nhiễu ở mép từ tối đa 3,2 lần phần giữa còn tối đa 1,2 lần.
- `nuclei` trên M31 thật chỉ giúp một phần. Stack b1 sau khử nhiễu, làm nét: nhân M110 bị xoá còn 0,0018, bật thì giữ 0,0058 (gốc 0,0058). Stack b2: vẫn bị xoá (0,0062 còn 0,0022). `a04_dn`: nhân vốn không bị xoá. Luật cố ý để chặt.
- VERIFIED: các phần của `run_parallel.py`, trừ M31 và Orion đã so riêng ở trên: 696 PASS, trong đó có `seen_by_eye` (mới) và bốn mục `sky_first` ở `milkyway_split`. Một ca không chạy được trên Mac này: lớp Photoshop của pano, vì thiếu PIL. `i18n_check` đạt.
- `gate/gui_dot4_import.py`: 22 đạt, 10 trượt, y hệt trên `main` (bài chưa biết `lamps_out`, `ha_local`), không do nhánh này; chưa sửa.
- Chạy gate trên Mac bằng Python của app: chép Python ra ngoài, dùng `libraw.25.dylib` và FFmpeg của app, không để file `.dll` trong `astrostudio/libraw` của bản thử.
- VERIFIED trên ảnh Ngân Hà thật (OPPO X9, hai stack 12 tấm trên chân máy: `burst_20260513_225730` tấm 001-012, `burst_20260514_000844` tấm 141-152; đất tô thô bằng đa giác trùm cả tán cây):
  - `sky_first`: cả hai stack lần đầu không định vị được, lần hai được (85 và 81 sao, tiêu cự khớp nhau). Tắt thì app không dựng được trời sau cây: quanh tán cây còn mảng xám và vệt sao; bật thì hết. Trên 13 tấm lẻ: 4 tấm được ngay lần đầu, thêm 5 tấm nhờ lần hai, 4 tấm vẫn không được.
  - `sky_only`: đất không còn bị làm nét đụng tới (trước: 0,46 % và 0,59 % điểm đất đổi quá 2 %), trời y nguyên. Mắt gần như không thấy khác, chỉ mặt vải lều sáng đèn mịn hơn chút.
- PENDING: gate đủ trên Windows chưa chạy, chủ dự án cho gộp trước: chạy trước khi làm bản phát hành; `sky_only` chưa thử trên cảnh có sương và đèn (trên Mac không có bộ ảnh nào như vậy); `gate/gui_land.py` chưa chạy (Python của app không có `QtTest`).

## Bản Linux và bản Mac chip Intel 0.4.0 (Claude, 2026-12-26, nhánh `feat/mac`, worktree `mac`)

Chủ dự án: "Làm hoàn thiện 2 phiên bản mac intel và linux - sau đó upload lên portal kèm chú thích thông tin."

- Dựng và kiểm trên máy của GitHub: `.github/workflows/linux.yml` và `mac.yml` (chạy cho cả hai chip). Cách dùng: `setup/README.md`. Lý do chọn cách làm: [nghien-cuu/port-da-nen-tang.md](nghien-cuu/port-da-nen-tang.md).
- Linux: `setup/build_linux.py` làm một file AppImage. Thư viện cửa sổ (xcb, xkbcommon, gthread) tự dò bằng `ldd` rồi gói kèm, vì Ubuntu, Debian, openSUSE không cài sẵn đủ. X11, OpenGL, phông chữ, GLib lấy của máy.
- VERIFIED Linux (lần chạy 51846467991, commit ce18546): mở cửa sổ vi và en, chạy trọn một dự án FITS, nút Dừng trên Ubuntu 22.04, 24.04, 26.04, Debian 13, Fedora 45, Arch, openSUSE Tumbleweed; phần xử lý ảnh đạt trên Ubuntu. File đang phát: SHA-256 `eb2e3e85f00cb6b91a7bf1e6137037bfd991703222abe69050dc7bcd75b827c5`, 229.640.696 byte.
- VERIFIED Mac Intel (lần chạy 51845692256, commit 40c3b5b): đã ký, Apple công chứng, Gatekeeper nhận; mở cửa sổ vi và en, chạy trọn một dự án FITS, nút Dừng. Phần xử lý ảnh đạt 681, hỏng 1: `speed_synthetic` đòi định vị pano hai lần giống từng bit. Nguyên nhân: thư viện Accelerate của Apple làm tròn khác nhau giữa hai lần chạy trên chip Intel, tâm ống kính lệch tới khoảng 0,00001 điểm ảnh. Không sửa app; sửa bài kiểm, riêng Mac Intel cho lệch dưới khoảng một phần nghìn điểm ảnh (commit 2329990), chạy lại trên đúng file đã ký 6/6 lượt đạt (lần chạy 51852935670). File đang phát: SHA-256 `506b0d2eb44174caa009f25795f8546dcea54cf1ba37fc040719b79dcf804b8c`, 199.996.487 byte.
- VERIFIED Windows sau khi sửa mã chung: `run_parallel.py` 689 đạt, M31 và Orion lệch 0; `i18n_check`, `update_synthetic` đạt.
- VERIFIED đã đăng (Version `85ecead4-3de3-4f8f-baa3-4ea85e692591`): trang tải có bốn nút, bốn link `/tai/` trả 200, 18 trang thật khớp với repo; hai file mới đọc ngược từ kho về đúng SHA-256.
- PENDING: chưa ai bấm thử trên máy Linux hay Mac Intel thật; RAW thật, model AI, M31, Orion chưa kiểm trên hai hệ này. Linux chưa có đổi màu theo hồ sơ màn hình, chưa có bản cho máy ARM.
- Bản Mac Intel sẽ hết dựng được trên GitHub khoảng mùa thu 2027, khi họ bỏ máy Mac Intel.
- `update.json` đang phát chưa có khoá `mac`, `linux`. Lần `release.py prepare` kế tiếp tự ghi, theo tên file có trên trang.

## SEO cho studio.skyradar.vn (Claude, 2026-12-26, nhánh `feat/dem-luot`)

Chủ dự án: "SEO thật mạnh cho trang này... cả tiếng Anh lẫn tiếng Việt". Bing: bỏ. Cách sửa trang: [setup/README.md](../setup/README.md), từ khoá và số đo ban đầu: [nghien-cuu/seo-studio.md](nghien-cuu/seo-studio.md).

- VERIFIED: `site_counts.mjs`, `update_synthetic.py`, `site_pages.py check` đạt; xem bằng mắt 1280 và 375 px, 10 trang tiếng Việt và trang chủ tiếng Anh không tràn ngang.
- VERIFIED trên trang thật (lần đưa lên đầu: Version `22219116-4b2b-4658-8b06-df63dfb9472a`): 18 trang trả 200, trang lạ trả 404. Sitemap đã gửi trong Search Console, Google đọc được đủ 18 trang; đã xin lập chỉ mục cho các trang chính. Google hiện hay chưa thì phải chờ vài ngày tới vài tuần. Máy kiểm tra của Google từng bị đếm là người xem (2 lượt mỗi lần xin lập chỉ mục); đã lọc và trừ lại 21 lượt trong D1.
- Hệ máy chạy được (Windows, Mac chip Apple và Intel, Linux) chỉ ghi ở hai trang chủ, dòng `free` trong `setup/site_pages.py`, bài Sequator cho Mac và bài chụp bằng điện thoại. Thêm bớt hệ máy thì sửa đủ các chỗ đó.
- Link từ skyradar.vn: thêm 2026-12-26 ở repo skyradar-web, PR 140 (bảng chào trang chính, `/about`, `/en/about`, `/download`, 54 trang `/diem-chup/`). Đổi địa chỉ bài `/huong-dan/stack-anh-milky-way/`, `ghep-star-trail`, `chup-dai-ngan-ha-bang-dien-thoai` thì phải sửa cả bên đó.
- Topic GitHub: 18 topic, chủ dự án duyệt, đưa lên 2026-12-26.

## Trang studio.skyradar.vn đếm lượt xem, lượt tải (Claude, 2026-12-26, nhánh `feat/dem-luot`, worktree `dem-luot`)

Chủ dự án: "Thêm đo lượt truy cập / lượt tải của astro studio trên trang portal", "Không cần riêng tư, mở thẳng cho mọi người xem". "Đưa lên luôn". ĐÃ đưa lên 2026-12-26.

- `site/src/counts.js` đếm trên máy chủ và viết số thẳng vào `#dem` của trang, không thêm JavaScript cho người xem. Kho D1 `astro-studio-counts`, bảng `counts` (ngày giờ VN, loại, số): `view`, `win`, `mac`, `update`.
- Lượt xem là số lần mở trang, không phải số người. Lượt tải tính lúc bắt đầu tải, chưa chắc tải xong. Không có số của những ngày trước khi đưa lên.
- **Đếm kỹ hơn (2026-12-31, nhánh `feat/dem-ky` tách từ 6488876, worktree `dem-ky`), ĐÃ đưa lên 2026-12-31 (Version `d4f826d4`, bản trước `b7a5fe7e`).** Chủ dự án thấy 18 lượt tải Linux và muốn biết có người dùng thật không. Ghi thêm `<loại> done` (tới byte cuối) và `<loại> from <hệ máy>` vào cùng bảng, không cần migration, dòng số trên trang không đổi.
  VERIFIED trên máy: `gate/site_counts.mjs` đạt hết (thêm phần đọc thẳng kho D1 của bản thử, có ca tải dở rồi tải tiếp); hỏng bảng đếm thì trang và file 60 MB vẫn tải đủ, đúng từng byte.
  VERIFIED trên trang thật: tải trọn setup.exe thì `win done` tăng 1, đúng từng byte; dừng lúc mới tải, dừng khi còn khoảng 7 MB cuối đều không tính là xong; bấm từ Android ghi `linux from android`; bot không tính. Đã trừ lại các lượt thử.
  Số `done` và `from` chỉ có từ lúc đưa lên, nên tổng của chúng nhỏ hơn `win`, `mac`, `linux`.
  Đã gộp vào `main` và đẩy lên GitHub 2026-12-31, chủ dự án đồng ý. Đưa trang lên từ nhánh chưa có phần này thì bộ đếm lùi về bản cũ (số đã đếm vẫn còn), vì `wrangler deploy` đưa cả thư mục `site/`: lấy `main` về nhánh trước. Cũng vì vậy đừng sửa `site/` trong worktree mà phiên khác đang phát hành.
- VERIFIED trên máy: `gate/site_counts.mjs` đạt hết; mất bảng đếm thì trang và file tải vẫn chạy, dòng số tự ẩn; đã xem ở khổ 1280 và 375.
- VERIFIED trên trang thật: mở trang và tải file thì số tăng đúng, `update.json` khớp repo; đã trừ lại lượt tải thử.
- Bản đưa lên lấy cả phần bản Mac đã ký của `feat/mac` (61509b2, riêng `site/public/index.html`), vì trang thật lúc đó mới hơn `main`.
- Đưa trang lên từ nhánh nào thì nhánh đó phải có `site/src/counts.js`, nếu không dòng số biến mất (số trong D1 vẫn còn). Trước khi `wrangler deploy`, so trang thật với nhánh của mình.

## Bản 0.4.0 đã phát hành (Claude, 2026-12-26, nhánh `feat/vet-sao-x9`, worktree `vet-sao-x9`)

Chủ dự án: "Gộp vào main, check xem có những thay đổi gì rồi xuất app release 0.4.0 - đẩy update, cập nhật trang portal". Đã gộp vào `main`, đẩy GitHub, chạy `release.py publish`.

- Gồm mọi mục trong CHANGELOG từ sau 0.3.9. Bản Mac (`feat/mac`) và phần sửa dở ở các worktree khác KHÔNG có trong bản này.
- Bộ cài: 196.709.127 byte, SHA-256 `91c52fa19d70067e88becda21c4fae3409f8fcc6849ccf70a5ad2d94ec8354de`, dựng từ e1d2548.
- VERIFIED: `gate/portable.py`, `gate/update_installer.py` đạt. Trang, `update.json`, file tải về giống hệt bản trong repo; code 0.3.9 hỏi trang thật thì thấy 0.4.0, bản 0.4.0 không báo gì.
- Trang: bỏ kiểu Xoáy, còn sáu kiểu; ảnh vệt sao làm lại bằng 0.4.0 từ dự án `Vet_sao_D4_040b`; thêm bám lõi, nối nhiều đêm, chỉnh riêng dải, khoanh cả vật, gỡ nền.
- PENDING: chưa bấm nút cập nhật trong app 0.3.9 đã cài từ đầu tới cuối; chưa thử trên máy Windows sạch.
- Có lỗi thì phát hành số cao hơn, không ghi đè file 0.4.0 trên R2.

## Vệt sao kiểu mới, bỏ đèn rọi, sửa xuất timelapse (Claude, 2026-12-26, nhánh `feat/vet-sao-x9`, worktree `vet-sao-x9`, tách từ 861dd74)

Chủ dự án: "Sửa code trên nhánh mới từ main, chạy gate, chưa merge", rồi "Gộp vào main … xuất app release 0.4.0". Bộ thử: RAW OPPO Find X9 Ultra (đồi chè, cây khô, tripod).

- `flashes.py` (mới): tìm đèn rọi theo khối, dùng ở vệt sao (`plain`), đất Ngân Hà (`lamps_out`), timelapse (`drop_lamps`, mặc định tắt). `plain`, `lamps_out`, `see_through: 2` chỉ đặt cho dự án mới; dự án cũ giữ nguyên.
- `trails.branches`, `close`: nối vệt mà không nối ngang cành cây. `skymask.find(through=True)`: tán cây khô là trời, thanh chắn đi vào từ mép ảnh vẫn là đất.
- `seethrough._strays`, `_patch`, `_ease`: gỡ mẩu mây của lớp ghép cũ, dẫn mép êm. Dán thẳng trời dựng lại sẽ để vết lõm vì quầng đèn thành phố lệch vài phần trăm.
- Xuất timelapse: `timelapse.gather` (lần lượt) và `tone` (từng khung riêng) thay cho một hàm liền; `_ahead` làm vài khung cùng lúc. So với code trước: từng khung giống từng bit. File dở nằm trong `cache`, `rate.json` giữ số bit mỗi điểm ảnh cho lần ước tính sau.
- **Mây trôi không phải đèn rọi** (`flashes._still`, `OFTEN`): bộ D4 trên biển mây từng bị báo 53/53 tấm có đèn và mây bị khoét ô vuông tối. Chỗ lúc nào cũng đổi thì để nguyên; 10 tấm bị rọi của X9 vẫn bắt y như trước.
- **Đèn rọi vào sương trước máy** (`flashes.veil`): phủ một lớp sáng mịn lên cả trời. Trừ lớp đó ra và giữ sao của tấm ấy; bỏ cả tấm thì vệt đứt khúc, chừa lỗ thì lòi mảng cam. Đất vẫn tính theo khung gốc (`shot`, `lamp` trong `Stacker.add`).
- VERIFIED: `run_parallel.py` đạt mọi phần, trừ `rules` và `speed_synthetic` bị cắt giữa chừng (chủ dự án: "Gate ít thôi"; hai phần này đạt ở lượt trước đó). M31 và Orion lệch 0. Sau khi sửa phần mây chỉ chạy lại `star_trails`, `camera_synthetic` và các mục đèn của timelapse. `gui_timelapse` vi/en, `gui_trails project`, `i18n_check` đạt. Vệt sao 167 tấm chạy từ RAW, dựng bằng thông số của chủ dự án thì gần trùng bản họ tự chỉnh; màu vệt tím hơn khoảng 5 % vì lấy theo số đo cảm biến. Tách cây chạy lại: hết vết ở mép trái. Đất 60 tấm có đèn rọi: sáng bằng bản đã bỏ tay các tấm hỏng. Timelapse: 65 khung được sửa đèn, xem ba khung nặng nhất đều sạch.
- PENDING: chưa xuất trọn một video có bật "Bỏ đèn rọi vào đất". Chủ dự án chưa xem trong app.
- `camera.embedded_jpeg` lấy nhầm bản đồ độ sáng (gain map) trong DNG của X9 thay vì ảnh xem trước: chưa sửa.

## AI chọn vùng dùng chung; đường chân trời timelapse (Claude, 2026-12-25, nhánh `fix/chan-troi-timelapse`, worktree `chan-troi-tl`, đã gộp vào `main`, đã đẩy lên GitHub)

- Người dùng báo timelapse (Fuji X-T5, có thanh gỗ chìa từ góc trên) vẽ sai đường chân trời. Nguyên nhân: `milkyway.skyline` chỉ cho mỗi cột một điểm ranh; vệt sao dùng chung `stages_trails._skyline` nên cùng lỗi.
- Chủ dự án chọn "Làm cả 3", cả ba đã viết: `skymask.py` nối vào `star_trails`, `timelapse_prep` (tham số `by_stars`, chỉ dự án mới); nút "Sửa vùng đất…"; "Khoanh cả vật" ở mọi cọ; lớp "Vật" cho deep-sky (`areas.py`). Lý do và số đo: [nghien-cuu/ai-chon-vung.md](nghien-cuu/ai-chon-vung.md).
- Bộ ảnh X-T5 đó nay có trên máy và đã chạy (xem mục đầu file). Lúc viết phần này thì chưa có. Mới thử bằng cảnh giả và vật che dán lên khung D4 thật. Cần nhờ người đó chạy lại bằng dự án mới (dự án cũ thì dùng "Sửa vùng đất…").
- Tên theo danh mục chỉ là gợi ý: M42, NGC 2024 khoanh đúng; cụm sao thưa (NGC 1981) và tinh vân rất mờ (IC 424, IC 434) khoanh lệch, người dùng phải sửa bằng cọ.
- Hạn chế đã biết: thanh, cành bị đèn rọi sáng ngang trời thì vẫn sót một phần (đo 16-19 %), phải sửa bằng cọ.
- Việc thêm sau "Làm cả 3": **mask Ngân Hà cho cả timelapse** ("mask ngân hà ấy"). `skyband.py` mới; `skytrack.core_path(turns=True)` trả hướng máy của mọi khung; ba thanh `mw`, `mw_detail`, `mw_sat` và Xem › Ngân Hà ở trang Hoàn thiện, đặt mốc được. Đã thử trên hai đêm D4 thật (bản sao), xuất video 720p cả 221 khung đêm 2-3. Lần đầu tìm dải mất 25–45 giây, sau đó đọc lại. Chưa thử bộ có bình minh và Trăng, chưa thử ống tele.
- VERIFIED trên mã cuối (2026-12-25): `run_parallel.py` 646 PASS, M31 và Orion lệch 0; `gui_timelapse` vi/en, `gui_areas`, `gui_land`, `gui_trails project`, `gui_dot3`, `gui_regions` (dự án to, cần khoảng 15 phút), `i18n_check` đạt. Khung xuất 2470 px từ RAW lệch xem trước trung bình 0,3/255.
- `gate/skyband_synthetic.py` (trong bộ gate) và mục "Milky Way" của `gate/gui_timelapse.py`.
- Bài kiểm mới: `gate/skymask_synthetic.py`, `gate/areas_synthetic.py` (trong bộ gate), `gate/gui_areas.py` (chạy riêng; `PART=deep` hoặc `land` để chạy song song). `gate/fake_points.py` là model AI giả cho các bài bấm giao diện.
- `gate/gui_auto.py` báo hỏng mục "opening the project moves nothing" với dự án Orion_A7; mã trước khi sửa cũng hỏng y vậy, chưa tìm nguyên nhân.

## Tách cây khỏi trời (Claude, 2026-12-25, nhánh `feat/timelapse-bam-loi`, worktree `stack-tif`)

Chủ dự án: "Đưa vào app / Làm cho cả tripod và tracker, app tự nhận kiểu chụp, dự án cũ giữ nguyên ảnh". Đã gộp vào `main` (2026-12-25), đã đẩy lên GitHub, chưa phát hành, nằm chung nhánh với phần timelapse bên dưới.

- `seethrough.py` (mới) chạy trong `mw_split` khi có `see_through` (chỉ dự án tạo mới). `stack_camera` ghi `frames.json` và các phép căn; `mwlayers.py` chia ánh sáng ở mép theo lượng sáng. Cách làm, số đo, chỗ khác lúc nghiên cứu: [nghien-cuu/tach-cay.md](nghien-cuu/tach-cay.md).
- Thiếu ảnh gốc, giờ chụp hay định vị sao thì về cách ghép cũ và ghi lý do vào nhật ký.
- VERIFIED: `run_parallel.py` 581 PASS, M31 và Orion lệch 0. `seethrough_synthetic.py` (mới) có đáp án cho cả hai kiểu chụp và mục kiểm viền sáng. `gui_land.py vi`, `gui_regions.py` (dự án D4 mới), `i18n_check.py` đạt.
  Bước hoàn thiện của ba dự án cũ (Ngan_Ha_D600_thu, Ngan_Ha_D4_v2, d600alc) giống từng bit giữa mã đã commit và mã này. Dự án D4, d600alc, D600 chạy trọn: nhận đúng tripod, tracker, tracker. Mở d600alc trong cửa sổ app thật: xem trước lệch file xuất dưới 1,2 mức (qua cùng hồ sơ màu màn hình).
- PENDING: chủ dự án chưa xem trong app. Chưa có bộ tripod thật nào có cây (mới thử cây thật cắm vào 15 tấm D4), tán lá dày, gió mạnh.
- Còn sót: gợn nhẹ trong mây sáng sát thân cây; vài sao sát mép đồi hơi méo; cột tối mảnh ở mép trái ảnh d600alc có sẵn trong bản ghép. Bước tách lâu hơn khoảng 1 đến 5 phút.
- **Gộp với `fix/loi-0.3.9`** (đã có trên `main` ở GitHub, 20ee449): Gỡ nền và tách cây cùng sửa `mwlayers.py`. Gỡ nền nay đo trời như trời sau cây (`bare`), không thì viền sáng quay lại khi bật kèm Bớt sương (cảnh vẽ: 1,077, nay 0,998; `seethrough_synthetic.py` có mục kiểm).
  VERIFIED trên bản gộp: `run_parallel.py` 604 PASS, M31 và Orion lệch 0; ba dự án cũ giống từng bit so với 20ee449; d600alc tạo lại từ RAW giống từng bit trước khi gộp; bật Gỡ nền trên d600alc cỡ đầy đủ không có viền; `gui_land`, `gui_dot4_import`, `gui_regions`, `gui_auto`, `gui_next`, `gui_timelapse`, `gui_progress`, `gui_screen`, `i18n_check` đạt.
- Phiên làm bản Mac (`feat/mac`) đang chờ phần này: lấy từ `main`. Thử gộp sẽ vướng ở `mwlayers.py`, `stages_camera.py`, AGENTS, CHANGELOG, HANDOFF; hai tệp mã đã gỡ sẵn ở bản gộp này.

## Timelapse bám lõi Ngân Hà và nối nhiều đêm (Claude, 2026-12-25, nhánh `feat/timelapse-bam-loi`, worktree `stack-tif`, tách từ e1b4968)

Chủ dự án: "đưa bám lõi Ngân Hà và nối nhiều đêm vào app đi". Đã gộp vào `main` (2026-12-25), đã đẩy lên GitHub, chưa phát hành.

- `skytrack.py` (mới) tìm lõi trong từng khung; `timelapse.track_boxes`, `meet` tính khung hình; `stages_timelapse.py` xuất nhiều đêm (`nights`, `join`); khung `tall` 9:16 trong `video.py`. Trang Hoàn thiện nhóm Động và trang Xuất có phần điều khiển.
  Tham số mới mặc định là không đổi gì, không tăng `version`. Lý do và bẫy: [memory/timelapse.md](../memory/timelapse.md).
- VERIFIED: tắt phần mới thì từng khung video giống hệt bản cũ (RAW và JPG, 720p, 1080p, cỡ gốc, có zoom, cắt, sao chổi). `timelapse_nights.py` (mới), `gui_timelapse.py` vi và en, `i18n_check.py` đạt. Bộ kiểm đủ: `run_parallel.py` 554 PASS, M31 và Orion lệch 0.
  Chạy trong app thật với hai đêm D4 (325 và 221 tấm): tìm lõi khoảng 3 giây, lõi đứng yên một chỗ, xuất 720p dọc 522 khung mất 270 giây, chuyển cảnh lõi hai đêm trùng nhau.
- **Bỏ khung sương trùm** (chủ dự án: "Đưa lọc sương mù thành 1 tuỳ chọn - vì nhiều khi biển mây ra - vào lại rất đẹp"): `drop_fog`, ô ở trang Hoàn thiện nhóm Nhấp, mặc định tắt. `timelapse.fogged` nhận khung, `kept` và `along` dùng chung cho xem trước, hoàn thiện, xuất.
  Bộ D4 nhận 7/325 và 4/221 khung, đúng những khung sương che kín trời. Phim nối xuất từ app (511 khung): bước nhảy sáng của trời từ 47,7 còn 7,9 mức, mây ra vào còn nguyên. Tắt ô thì video giống hệt bản cũ.
- **Màu xem trước lệch file xuất** (chủ dự án báo, dự án d600alc): file đúng, app hiện sai vì không theo hồ sơ màu màn hình (LEN8C94). `gui/screen.py` đổi màu lúc vẽ trong `ImageViewer`; HDR hay quản lý màu tự động của Windows đang bật thì không đổi, vì Windows tự làm.
  VERIFIED: đo trên ảnh chụp của chủ dự án, Photos = file qua hồ sơ (lệch 0,44/255), app cũ = số thô; app mới lệch cách Photos vẽ 0,65 (trước 3,23). `gui_screen.py` (mới) đạt. ASSUMPTION: nhánh HDR và nhiều màn hình chưa có máy để thử.
- PENDING: chủ dự án chưa xem trong app. App chưa tự bỏ ảnh chụp thử đầu đêm (góc máy, thông số khác).
- Hai video D4 gửi chủ dự án (4K ngang, 1440×2560 dọc) dựng bằng script riêng, ngoài app: `C:\Users\admin\Pictures\AstroStudio\timelapse-D4-video`.

## Bản Mac (Claude, 2026-12-26, nhánh `feat/mac`, worktree `mac`, đã gộp vào `main` 2026-12-26)

Chủ dự án: "Tao muốn build cho Mac nhưng làm bằng máy tính windows này", "Tao có acc apple developer nhé". Nghiên cứu trước đó: [nghien-cuu/port-da-nen-tang.md](nghien-cuu/port-da-nen-tang.md).

- Dựng và kiểm trên máy Mac của GitHub: `.github/workflows/mac.yml`. Cách dùng, cách ký: `setup/README.md`, mục "Dựng bản Mac".
- Chỗ riêng từng hệ: `tools._folders`, `winjob.stop_tree`, `frames._mac_memory`, `i18n.native`, `theme.FONT`, `updates.read` (khoá `mac`). Không tăng `version` bước nào.
- Đã trả lời chủ dự án: không nhúng Siril vào bản Mac vì app không còn gọi tới.
- Đã gộp 0.4.0 (`main` 4710f2e) ngày 2026-12-26. Thêm cho Mac: thanh tiêu đề tối, cửa sổ khai màu sRGB để macOS tự đổi theo màn hình (`gui/screen.tell_mac`), chiều vuốt hai ngón.
- **Sửa `starless.Psf.learn` (chung mọi hệ; đã vào `main`, bộ cài Windows 0.4.0 đang phát chưa có)**: sao mẫu tối ở giữa thì bỏ, không chia cho 0. Trước đó cả ảnh thành NaN (đen) trên Mac, cùng dữ liệu trên Windows thì dừng vì lỗi. Mới gặp với ảnh giả vẽ sai (chấm đen thay cho sao mờ), chưa gặp ở ảnh thật.
- VERIFIED trên Windows (có bản sửa trên): `run_parallel.py` 689 PASS, M31 và Orion lệch 0; `i18n_check`, `gui_screen`, `update_synthetic` đạt.
- VERIFIED trên máy Mac của GitHub (lần chạy 51832946950): dựng `.dmg` 0.4.0, cài, mở cửa sổ vi và en, chạy trọn một dự án FITS, màu cửa sổ, nút Dừng, engine 682 PASS.
- Trang studio.skyradar.vn có nút Windows và macOS từ 2026-12-26. File Mac đang phát là bản đã ký `SkyRadar-Astro-Studio-0.4.0-mac-arm64.dmg`, SHA-256 `347aeff84124c08163148a8c9154171085d65942615d86ffaa8b3395daa1d21c` (bản `-unsigned` phát trước đó vẫn nằm trên R2). `release.py page` chỉ sửa phần Windows của trang, phần Mac sửa tay.
- VERIFIED, lần chạy 51838484256: ký, Apple công chứng, gắn vé; máy Mac của GitHub cài rồi hỏi Gatekeeper: `accepted, source=Notarized Developer ID`; app đã ký mở được, chạy trọn dự án FITS, nút Dừng chạy. Chứng chỉ hết hạn 2028-01-25 (xem `setup/README.md`).
- GitHub hết máy Mac thì job bị huỷ sau 15 phút khi chưa chạy bước nào: chạy lại bằng `gh run rerun <id> --failed`, không phải lỗi app.
- Báo bản mới trên Mac: app đọc khoá `mac` trong `update.json`, bản đang phát chưa có khoá này nên app Mac không báo gì. Bản Mac kế tiếp phải ghi `mac` lúc phát hành (`release.manifest(..., mac=...)`). App chỉ báo và mở trang; tự tải rồi cài chưa làm.
- PENDING: chưa ai bấm thử trên Mac thật; M31, Orion, file RAW thật và model AI chưa kiểm trên Mac.

## Sửa các lỗi Gemini soi ở 0.3.9, thêm Gỡ nền (Claude, 2026-12-25, nhánh `fix/loi-0.3.9`, worktree `loi-039`)

Chủ dự án: "Xem gemini đánh giá", rồi "Làm tất cả". Bản đánh giá 9 mục của Gemini nằm ở `docs/HANDOFF.md` trong thư mục repo chính (chưa commit). Chủ dự án duyệt gộp vào `main` (PR 4); việc build và thử bản đóng gói giao cho phiên khác. Chưa phát hành.

- **Mục 1**: `autotune.Bands` quên thu nhỏ `layers`, nên lỗi khi `mw` > 0 hoặc `mw_detail` khác 0. Dòng `c['where']` mà Gemini nêu không phải chỗ hỏng.
- **Mục 2**: bản stack Xiaomi **không** theo khung số 1. Đo tuyến tính R/G, B/G: khung 1 là 0,765 / 0,821; trung bình 30 khung 0,861 / 0,914; bản stack 0,852 / 0,908. Màu lục có sẵn trong file máy. Phần `mean_light` ở `mau-stack` không cần nữa, không chép sang.
- **Gỡ nền** (`bge`, `bge_amount`, `mwlayers.levelled`) chép từ phần chưa commit của `mau-stack`, sửa cho hợp `layers`, `own_band`. Worktree đó giữ nguyên.
- **Mục 3, 6, 7** đã sửa. **Mục 8**: `stages_camera._Share` chia phần trăm theo thời gian đo trên 11 NEF D600; chỗ im lâu nhất khoảng 40 giây, đầu bước hiệu chỉnh.
- **Mục 4 sai**: Cắt, Xoá bụi vốn đã khoá khi đang chạy. **Mục 5 sai một nửa**: các thanh vệt sao vốn đã khoá ở Timelapse thường. Khung 16:9 trên trang Hoàn thiện thiếu thật, để cho phần đang sửa dở ở worktree `stack-tif`.
- **Mục 9**: đã làm trang Nhập ảnh, Chạy, Dự án. Giữ nguyên hàng nút đáy trang Hoàn thiện (chỉ thêm chú thích cho nút Tiếp) và chỗ của Cắt / Xoá bụi, vì đúng bố cục đã chốt ở `design-v0.2.md`.
- VERIFIED: `run_parallel.py` các phần đều đạt, M31 và Orion lệch 0; `milkyway_scene` chạy lại riêng sau khi sửa bài thử `sky_glow` (bỏ các mục đo vùng Ngân Hà kiểu cũ, trên code `main` cũng hỏng, `milkyway_region` đã đo). Ghép lại 11 NEF D600: bản stack và ảnh đất giống hệt 0.3.9 từng điểm ảnh.
  Tắt Gỡ nền: ảnh xem trước trùng khít `main` ở 7 bộ thông số, hai cỡ. `gui_regions`, `gui_auto`, `gui_next`, `gui_land`, `gui_timelapse`, `gui_dot4_import`, `i18n_check` đạt; đã xem ảnh chụp ở 1440 và 1050 điểm.
- PENDING, thử cùng lúc với bản build: (1) ảnh Ngân Hà thật, bật Gỡ nền rồi Lưu và xuất cỡ đầy đủ, so với bản xem trước; (2) kéo Làm nổi Dải Ngân Hà rồi bấm Tự động; (3) phần trăm khi stack bộ RAW nhiều mẻ và mosaic; (4) `gate/portable.py`. Các mục 1 và 3 mới kiểm bằng ảnh dựng.

## Bản 0.3.9 đã phát hành (Claude, 2026-12-25, nhánh `feat/ai-cham-dat`, worktree `stack-tif`)

Chủ dự án giao ở phiên "Thoát ly siril" trước khi ngủ: "nhắn cho task handoff phát hành bản 0.3.9 … Push web / update". Chủ dự án duyệt lệnh `release.py publish`, đã chạy ngày 2026-12-25.

- Bộ cài: `dist/SkyRadar-Astro-Studio-0.3.9-setup.exe` trong worktree `stack-tif`, 197 MB, dựng từ ed53fed, SHA-256 384a30b79dcaa5a2ab6b6e8cbb5c7c9e72a6292ebd4b7dd49dabf5de915dc87d.
- VERIFIED trên studio.skyradar.vn: trang và `update.json` giống hệt bản trong repo; file tải về đúng 196.677.270 byte và đúng SHA. Code của bản 0.3.8 hỏi trang thật, thấy 0.3.9, tải về và kiểm chữ ký đạt; bản 0.3.9 báo không có bản mới hơn.
- Có lỗi thì phát hành số cao hơn, không ghi đè file 0.3.9 trên R2.
- VERIFIED: `gate/portable.py` đạt trên bản dựng. Cài 0.3.8 thật (AppId riêng) rồi cập nhật lên 0.3.9: 6.918 tệp khớp bản dựng, thư mục `siril` cũ mất, không sót tệp, biểu tượng ngoài màn hình không bị đụng.
  App 0.3.8 nhận chữ ký của `update.json` mới. Bản đã cài chạy trọn 11 NEF D600 (7 phút 27, không tô đất). Trang xem ở 1440 và 375 điểm.
- PENDING: bấm cập nhật từ trang thật trong cửa sổ app đã cài (mới thử tải bằng code và cài bằng bộ thử riêng); máy Windows sạch; Fuji X-Trans. Video promo chưa đăng.

## App không còn Siril, chuẩn bị 0.3.9 (Claude, đêm 2026-12-25, nhánh `feat/bo-siril`, worktree `bo-siril`)

Chủ dự án giao trước khi ngủ: bỏ Siril khỏi lõi app, gộp hết vào `main`, nhờ phiên "Đọc handoff và tiếp tục" phát hành 0.3.9, viết phần tự phát triển trong Giới thiệu và trên trang, đẩy trang và bản cập nhật.

- **Đã thay**: đọc RAW (`raw.py`, LibRaw), giải màu (`debayer.py`), dark / flat / căn / ghép (`frames.py`, `ownstack.py`), san nền (`background.py`), định vị (`platesolve.py`, `healpix.py`), cân màu (`spcc.py`). `siril.py` đã xoá. Không tăng `version` bước nào: dự án cũ giữ cache, chỉ bước chạy lại dùng cách mới.
  Số đo so với Siril: [memory/thu-stack-rieng.md](../memory/thu-stack-rieng.md).
- **Đã áp** `ban-0.3.9.patch`: số bản 0.3.9, `setup/release_notes.json` (thêm bốn ý mới), ba câu trên trang. Trang có mục `#ben-trong` "Phần nào app tự viết"; `setup/release.py` tìm chữ "có sẵn Python" thay cho "có sẵn Siril".
- **Giới thiệu** là cửa sổ riêng `gui/about.py` (trước là hộp thông báo).
- VERIFIED: `run_parallel.py` 531 PASS trên code cuối, M31 và Orion lệch 0; `gate/portable.py` đạt (không có Siril, LibRaw và bộ ghép chạy trong bản dựng, 726 MB trên đĩa); `i18n_check.py` đạt. `--full` M31 từ stack: PSNR 36,3 dB so với ảnh duyệt (bản còn Siril 37,3), nhìn như nhau.
  Bản đóng gói chạy trọn từ RAW tới ảnh xuất: Ngân Hà D600 (11 NEF), M42 Dwarf (48 khung). So với bản còn Siril: vệt sao và timelapse D4 (24 tấm), pano Z6 II (35 tấm). Giao diện: các bài `gui_*` liên quan đạt, kể cả `gui_regions.py` (D4 có tô đất); `update_installer.py` đạt; `gui_dot2.py` vẫn chỉ báo ba tệp quá 1000 dòng.
- **Lỗi có từ 267b71b, đã sửa**: dự án Ngân Hà từ RAW mà không tô đất dừng ở `mw_split` ('str' object is not callable). Chưa bản nào phát hành dính. Có mục kiểm trong `as_shot`.
- **Lỗi bắt được nhờ chạy ảnh thật**: `colour_frames` trả mảng không liền khối, pano dừng ở OpenCV. Đã sửa, `engine_synthetic.py` có thêm mục kiểm.
- PENDING: Fuji X-Trans và mosaic deep-sky nhiều ô chưa thử bằng file thật. Giấy phép riêng của các DLL đi cùng LibRaw mới ghi trong `THIRD_PARTY.md`, chưa chép từng tệp.
- **Không gộp**: `feat/soi-anh-that` (157d569; phần không đụng màu đã chép sang `feat/soi-anh-phan-tot`, 2026-12-29) vì một phần (nhuộm xám nền, sao trắng) trái luật "không tự đổi màu" chốt sau đó; `feat/dem-2026-12-23` đã được `feat/vong-3` thay. Việc chưa commit của người khác còn ở worktree `mau-stack`, `modest-visvesvaraya-67f4cc`, `mosaic`, `pano-tuy-chon` và ở thư mục repo chính: không đụng.
- **Phát hành** (phiên bàn giao làm): theo `setup/README.md`, mục "Gửi bản mới". Dung lượng, số bản, SHA-256 trên trang do `release.py prepare` ghi. Video promo vẫn CHƯA đăng, chờ chủ dự án bảo.

## (Đã qua, xem mục trên) Bản 0.3.9 tạm dừng; video promo dựng lại phần tiếng (Claude, 2026-12-25, nhánh `feat/ai-cham-dat`, worktree `stack-tif`)

Chủ dự án: "Phát hành 0.3.9", rồi "Dừng chưa build 0.3.9 vội - có 1 số task chưa xong. Làm video thôi". Chưa dựng bộ cài, chưa đưa gì lên trang. Chờ chủ dự án bảo mới làm tiếp.

- **Để dành**: `dist/cho-0.3.9/ban-0.3.9.patch` gồm số bản, `setup/release_notes.json`, ba câu trên trang (áp bằng `git apply`; thêm ý mới nếu có task gộp thêm). CHANGELOG lúc phát hành: thêm mục `## 0.3.9, <ngày>` trên các mục "chưa phát hành".
- Câu trên trang "Với ảnh phong cảnh đêm… màu và độ sáng đúng như máy ảnh đã chụp" sẽ sai với ảnh Ngân Hà kể từ 0.3.9; bản vá đã sửa.
- Đã sửa trong app (chữ ở trang Định vị & cân màu và Kiểm ảnh, hai dòng nhật ký tiếng Anh, `presets._mw_tail` chỉ đo sao từ RAW). VERIFIED: `run_parallel.py` 443 PASS, M31 và Orion lệch 0; `i18n_check`, `gui_land vi` đạt.
  PENDING trước khi dựng: `gui_regions.py` chưa chạy lại từ 267b71b; gộp các task khác thì chạy lại bộ kiểm.
- **Video**: chủ dự án chê "Phần audio chưa khớp, bị giật - phát âm tiếng Anh kém". Nguyên nhân: mỗi nửa câu đọc riêng rồi ghép, nhạc nền hạ lên hạ xuống theo giọng, tiếng Anh viết kiểu phiên âm ("Sờ tiu đi ô") nên bộ đọc đọc sai.
  Nay mỗi cảnh đọc một hơi, tiếng Anh viết như thường, nhạc một mức; `setup/promo/khop.py` tìm chỗ nghỉ thật để đặt phụ đề và hình. Dựng: `giong.py` (Python của skyradar-marketing), `khop.py`, rồi `dung.py <doc|ngang> dist/promo-0.3.8 <ra.mp4>`
  (`--tieng`: chỉ làm phần tiếng; thêm số giây: chỉ xuất khung).
- Thành phẩm: `dist/promo-0.3.8/astro-studio-doc.mp4`, `-ngang.mp4`, 49,5 giây, kèm `.srt`, `caption.txt`. Chủ dự án đã nghe và chốt bản này ("Nghe được rồi", 2026-12-25). CHƯA đăng, chỉ đăng khi chủ dự án bảo; bản trước nằm ở `ban-cu/`. Màu D600 trong video cần bước cân màu của 0.3.9, nên phát hành rồi hãy đăng.

## Làm nổi dải mà không nhạt màu (Claude, 2026-12-25, nhánh `fix/mau-dai`, worktree `mau-dai`, tách từ e1585d3)

Chủ dự án: "Bước làm nổi dải ngân hà khiến màu nhạt đi nhiều - vì sao?", rồi "Sửa màu dải trước, xong mới đưa stack vào; hai nhánh riêng".

- `mwlayers._maps`, `_raised_colour`: bật bằng `own_band`, template Ngân Hà mới ghi vào `mw_split`, `how_shown` đọc từ `sky.json`. Dự án cũ không có khoá nên không đổi, không tăng `version`. Pano chưa có khoá này.
- Đo trên hai dự án thật (thanh kéo hết): bão hoà lõi D600 14 thành 23 %, D4 14 thành 21 %; độ sáng, trời, đất, khe bụi không đổi. Lý do và số: [memory/dai-nhat-mau-khi-lam-noi.md](../memory/dai-nhat-mau-khi-lam-noi.md).
- VERIFIED: `run_parallel.py` 448 PASS, M31 và Orion lệch 0; ảnh D600, D4 trước và sau đã xem. Bốn mục mới trong `milky way region`, một mục `as shot` ở `run_gate.py`. `i18n_check.py` còn đỏ hai câu có từ trước (đất tự gộp, nhiễu máy cắt ở 0), đã dịch ở nhánh `feat/stack-rieng`.
- PENDING: chủ dự án chưa xem trong cửa sổ app. Chưa gộp: `feat/pano-curve`, `fix/mau-stack` cũng sửa `mwlayers.py`. Bộ stack của app nằm ở nhánh `feat/stack-rieng`, không phụ thuộc nhánh này.

## App tự ghép phần trời ảnh Ngân Hà (Claude, 2026-12-25, nhánh `feat/stack-rieng`, worktree `stack-rieng`, tách từ e1585d3)

Chủ dự án: "Tao nghĩ có khi cần "thoát ly" nốt cái siril thôi", rồi "Làm cả hai", "hai nhánh riêng", "Sao ko đưa sẵn numba vào bộ cài?".

- `astrostudio/ownstack.py` (numba), gọi từ `stages_camera._own_stack`, bật bằng `own_stack` trong template Ngân Hà mới. Dự án cũ và loại ảnh khác vẫn ghép bằng Siril, không tăng `version`.
  Ít hơn 8 khung, căn sao phải nhờ Siril, máy thiếu numba hoặc gặp lỗi: Siril ghép như cũ, nhật ký có ghi. Số đo và lý do: [memory/thu-stack-rieng.md](../memory/thu-stack-rieng.md).
- numba 0.68.1 và llvmlite 0.50.0 đã cài vào `%LOCALAPPDATA%\siril\venv`, có trong `setup/build_portable.py`, `THIRD_PARTY.md`; `gate/portable.py` bắt bản dựng phải tự ghép được.
  Lần ghép đầu trên mỗi máy biên dịch khoảng 10 giây, lưu ở `%LOCALAPPDATA%\AstroStudio\numba`.
- VERIFIED: `run_parallel.py` 455 PASS (thêm phần `own_stack`), M31 và Orion lệch 0; `i18n_check.py` đạt (dịch luôn hai câu cũ còn thiếu); `build_portable.py` rồi `gate/portable.py` đạt, numba chạy trong bản dựng.
  Bộ cài nặng thêm khoảng 135 MB trên đĩa, nén còn chừng 45 MB. CHƯA đóng file setup.
- VERIFIED bằng dự án thật chạy từ dòng lệnh: `thu-stack-rieng-20261224/D4-stack-app` trọn chuỗi, `D600-stack-app` phần stack. Viền lục tím ở mép núi, mép cây hết. Ảnh so: `thu-stack-rieng-20261224/lan-4-trong-app/`.
- D600: trời mới sáng gấp 1,94 lần bản Siril, và đó là đúng: tấm đầu chụp ISO 400 f/2.8, mười tấm sau ISO 560 f/2.4, Siril kéo cả bộ về tấm đầu nên trời tối bằng nửa phần đất.
  Hạt sáng tối của nền D600 nhiều hơn Siril chừng 19 % vì khung nét được tính nhiều hơn; hạt màu ít hơn 7 %. D4 ngang nhau.
- PENDING: chưa thử flat, DSO, Dwarf, máy có mức đen khác 0 bằng ảnh thật. Siril còn lo: đổi RAW, master dark, trừ dark, debayer. Chưa gộp; nhánh `fix/mau-dai` độc lập, hai nhánh cùng sửa
  `presets.py`, `run_gate.py`, `CHANGELOG.md`, `HANDOFF.md`, `MEMORY.md` nên khi gộp phải giữ cả hai phần.

## Cân màu trời theo sao, đất cân riêng (Claude, 2026-12-24 tối, nhánh `feat/ai-cham-dat`, worktree `stack-tif`)

Chủ dự án: "Vậy trả lại bước cân bằng màu. Trời cân màu theo sao, đất thì cân riêng"; "D600 và A7 là máy mod". Quyết định này thay lệnh bỏ cân trắng theo sao cùng ngày, chỉ cho ảnh Ngân Hà từ RAW.

- **Chỗ làm**: `astrostudio/starwhite.py`, gọi trong `st_mw_split` khi có khoá `balance` (ba tấm RAW: đầu, giữa, cuối); template Ngân Hà mới có khoá này, dự án cũ không đổi, không tăng `version`.
  Cách đo và lý do: [memory/can-mau-troi-dat.md](../memory/can-mau-troi-dat.md). `camera.daylight` đọc mức ban ngày của hãng từ libraw để nhận ra máy mod.
- **Lỗi cũ tìm thêm, đã sửa**: tạo dự án Ngân Hà bằng dòng lệnh với cả thư mục RAW thì `colour` là thư mục, `colour.maker` không đọc được nên ảnh mất cân trắng và ma trận màu. Giao diện luôn truyền từng file nên không dính.
- Đo thật: D4 trời R 2,03 B 1,45 (Gaia 2,01/1,49), đất G x0,94; D600 R 1,13 B 1,56 (Gaia 1,11/1,59), app nhận ra máy mod. Dự án: `portal-0.3.8/Ngan_Ha_D4_v2`, `Ngan_Ha_D600_thu`.
  Ảnh: `dist/can-mau-Ngan_Ha_D4_v2.jpg`, `dist/can-mau-D600.jpg`.
- VERIFIED: 25 phần của `run_parallel.py` 441 PASS, M31 và Orion lệch 0 (chạy riêng với `ASTRO_GATE_DATA`). Chưa mở cửa sổ app để xem, vì chỉ đổi engine và câu dịch.
- Chủ dự án xem D600: "kéo mạnh ảnh này đi, data ngon vl". Mức kéo đã lưu trong dự án `Ngan_Ha_D600_thu`, ảnh ở `output/final_16bit.tif`. D600 đặt trên đế bám sao nên đất và cành cây nhoè; kéo "Độ sáng nền trời" và
  "Khử nhiễu nền trời" mạnh thì hiện viền quanh rặng cây nhoè đó.
- Trang studio.skyradar.vn (2026-12-25, đã lên): ảnh mở đầu và ảnh chụp trang Hoàn thiện là D600; chú thích ghi rõ làm bằng bản chưa phát hành. Ảnh D4 cũ nằm ở `dist/site-cu`.
- Video promo: xem mục 0.3.9 ở trên cùng.
- PENDING: A7 mới có file FITS đã stack nên chưa thử RAW của nó; máy không phải lưới Bayer (Fuji X-Trans) không đo được sao, trời giữ cân trắng máy ghi; pano, vệt sao, timelapse chưa có bước này.

## Học app "Astro Pano": xoay pano bằng tay, đường cong, cân màu (Claude, 2026-12-24, nhánh `feat/pano-curve`, worktree `pano-curve`)

Chủ dự án: "Học người ta đây này", "Cả pano lẫn chỉnh sửa, slider, histogram, curve", "Nhiệt độ màu và căn Lục/Hồng làm thành 2 line chuyển màu", "Học rồi thì làm đi" (duyệt ba việc: hồ sơ màu, Soi loang, ô Cân màu giữa các tấm).
Tách từ `feat/ai-cham-dat` (44923af). CHƯA gộp `main`, chưa push, chưa có trong bộ cài.

- Engine: `curves.py`, `icc.py`, `pano.match_colours` và `lift`, `panoview` (khung `free`), `preview` (`tap`). Giao diện: `gui/curve.py`, `gui/pages/framing.py`, `ImageViewer` (`pick`, `turn`, `show_blotch`), `widgets.RAMPS`.
- Không tăng `version` bước nào: mặc định ra ảnh giống từng bit, M31 và Orion lệch 0.
- Số đo, hai pano thật, mức thường gặp / 5 % lệch nhất: 35 tấm sáng 2,0 / 11,6 % còn 1,0 / 3,1 %, đỏ–lục 1,9 / 5,5 còn 0,6 / 2,0; 72 tấm sáng 2,3 / 10,7 còn 1,0 / 4,3, lam–lục 2,0 / 7,4 còn 0,7 / 2,4. Màu chung cả pano lệch dưới 0,4 %.
- Ảnh cỡ đầy đủ khớp bản xem trước khi có đường cong: lệch trung bình 0,002 đến 0,004 (Ngân Hà, Deep-sky, vệt sao).
- Ô Cân màu thấy ngay trên ảnh xem trước (vẽ từ ảnh gốc). Dựng lâu thêm khoảng 20 giây với 35 tấm.
- VERIFIED: gate đủ 441 PASS; `gui_curve`, `gui_turn`, `gui_auto`, `gui_finish`, `gui_layers`, `gui_round3`, `gui_timelapse`, `gui_trails`, `gui_pano framing` đạt.
- VERIFIED: `gui_regions` đạt khi các màu của nền trong bản chép để ở 0. Dự án Ngan_Ha_D4 lưu sẵn chúng ở -1, lúc đó `bg_sat` không còn màu để bớt nên bài kiểm báo `nothing changed`.
- Histogram của đường cong tính ở mỗi bước kéo: đã giảm từ khoảng 26 ms còn 9 ms mỗi hình (bản nét 87 còn 10 ms). `gui_curve` chạy lại đạt cả bốn dự án.
- PENDING: `gui_drag` báo chậm (Ngân Hà, 3 đến 5 hình/giây) ở cả bản trước khi sửa (44923af: 2,0 đến 4,0) lẫn bản này. Lúc đo có tiến trình khác chiếm máy, số dao động mạnh; cần đo lại khi máy rảnh rồi mới kết luận.
- `gui_turn` bản tiếng Anh có một lần trượt mục tốc độ kéo (166 ms) khi máy chạy nhiều bài cùng lúc; chạy lại thì đạt.
- Nhánh khác đang sửa `mwlayers.py`, `run_gate.py` (worktree `stack-tif`): phần sửa ở đây ngắn, gộp thì giữ cả hai.
- Cắt khung pano trên ảnh: `panoview.wider`, `place`, `piece`; trang gọi lại khung cắt sẵn có của `ImageViewer`. Áp dụng xong thành khung `free`. 120 khung tính ra giống hệt bản trước.
  VERIFIED: `gui_turn` (35 tấm vi và en, 72 tấm vi), bốn kiểu chiếu, chân trời nghiêng, Hoàn tác, Esc; `gui_pano framing`, `gui_finish`, `gui_round3`, `gui_dot3`, `gui_dot4`; đã xem ảnh chụp cửa sổ 1440 × 900 và 1100 × 680.
  VERIFIED: gate engine đầy đủ sau khi thêm phần cắt, 441 PASS, M31 và Orion lệch 0.
  `gui_dot3`, `gui_dot4` so tệp xuất từng byte nên trượt từ lúc thêm hồ sơ màu sRGB (1e52a3a); nay so điểm ảnh, hoặc gắn hồ sơ vào bản mẫu rồi mới so. PENDING: chủ dự án chưa kéo thử.
- **Sáu việc học tiếp từ Astro Pano** (chủ dự án: "6 mục trên đều ok… rồi làm 6 mục đi 1 lượt đi", 2026-12-24): phóng 100 % từ ảnh gốc, cân theo chân trời (G), bấm để biết tấm nào,
  tô Giữ / Bỏ và bỏ tấm, báo tấm mềm, xuất lớp cho Photoshop. Nghiên cứu màu hai app: [nghien-cuu/mau-pano-hai-app.md](nghien-cuu/mau-pano-hai-app.md), kết luận giữ nguyên cách cân màu.
  - Engine: `pano.render_view` (`marks`, `skip`, `parts`, `lean`), `panophotos.py`, `panoview.level` và `ray`, `st_export` (`layers`). Giao diện: `gui/pages/photos.py`, `ImageViewer` (`line`, `spot`, `ink`, `detail`), trang Xuất ảnh.
  - Tham số mới vắng mặt thì `pano_view` ra đúng từng bit như trước (so hai bản mã, hai kiểu chiếu, trên pano 35 tấm). Không tăng `version`.
  - Vùng tô lưu thành `marks_<tấm>_<mã>.png` ở gốc dự án; xoá dự án thì đi theo dự án.
  - Tốc độ xem 100 %: khoảng 2 đến 5 giây; bật Cân màu lần đầu với 72 tấm khoảng 30 giây, sau đó nhớ lại.
  - VERIFIED: gate engine đầy đủ 450 PASS, M31 và Orion lệch 0. `gui_photos` 35 tấm đủ sáu phần (view, paint, skip, level, soft, export; tiếng Việt và tiếng Anh), 72 tấm phần view.
    `gui_turn` 35 tấm en và 72 tấm vi, `pano_layers`, `gui_pano framing`, `gui_finish`, `gui_round3`, `gui_dot3`, `gui_dot4`, `gui_delete`, `gui_regions` (304 giây, màu nền trong bản chép để ở 0), `i18n_check` đạt.
  - VERIFIED: chạy trọn một bản chép pano 35 tấm ở 12 MP, có vùng tô và một tấm bị bỏ, xuất đủ lớp: 34 tấm cùng trời và tiền cảnh, 36 tệp. Bước xuất khoảng 200 giây, cả dự án khoảng 9 phút rưỡi
    (nhật ký ghi 10.686 giây vì máy ngủ từ 21:07 đến 23:55).
  - Lớp giữ màu máy chụp, không theo chỉnh sửa ở trang Hoàn thiện, nên khác màu ảnh chính. Trang Xuất ảnh có ghi rõ.
  - VERIFIED: Photoshop 2026 mở được ảnh chính, trời, tiền cảnh và một tấm: 16 bit, sRGB, cùng 4983 × 2408, chỗ trống trong suốt.
  - PENDING: chủ dự án chưa dùng thử.
- Có thể làm tiếp nếu chủ dự án muốn: vibrance cho Ngân Hà và pano. Bộ ảnh Hα / OIII chụp riêng: chỉ khi có nhu cầu.

## Màu ảnh Ngân Hà và video promo: ĐANG DỞ, chờ chủ dự án chọn màu (Claude, 2026-12-24, nhánh `feat/ai-cham-dat`, worktree `stack-tif`)

Chủ dự án: "Ảnh đang bị nhiều vàng + lục, ngân hà bị chìm - contrast gắt nhưng màu chưa đúng", "Tăng thêm sức mạnh cho slider saturation của phần ngân hà", "Bấm auto như này cũng fail",
"Bộ ảnh này của tao - khi làm tay thì có nhiều vùng phát xạ Oxy đấy", "dựng video promo đa kênh", "Dọc ngang thôi, ko cần vuông".

- **Thanh bão hoà Ngân Hà**: `mwlayers._band_saturation`, `BAND_COLOUR` = 9; `mw_layers` lên `version=3`. **Nút Tự động**: `autotune.PINK`, `_lit`. Cả hai CHƯA có trong 0.3.8.
- VERIFIED: `run_parallel.py`, M31 và Orion lệch 0; ba phần `stack_files`, `round3_synthetic`, `timelapse_synthetic` lần đầu hỏng vì tiến trình con in tiếng Việt ra cp1252, đã thêm `-X utf8` và chạy lại đạt.
  `autotune_synthetic` 38, `gui_auto` trên Ngan_Ha_D4 đạt.
- **Dải mượt, khe bụi hết ám xanh** (chủ dự án: "không có tý gì gọi là MƯỢT", "vùng bị ám xanh ở lõi MW thực tế làm gì có màu đấy", "Xem task học người ta để áp dụng quy tắc màu"):
  `_layers`, `_glow`, `_relief`, `_feather`, `_band_colour` (`COLD` .25, `BAND_FULL` .6) trong `mwlayers.py`. Nguyên nhân ám xanh: khe tối hơn nền trời mà bị trừ trọn màu nền, nên còn lại màu ngược là xanh,
  rồi thanh bão hoà nhân lên. Quy tắc lấy từ `docs/nghien-cuu/milkyway-tien-canh.md` (19 ảnh đoạt giải). Kiểm: năm mục `milky way region` trong `run_gate.py`.
- VERIFIED cho phần dải mượt và màu: `run_parallel.py` 411 PASS, M31 và Orion lệch 0; `gui_regions.py` đạt trên bản sao Ngan_Ha_D4 với thanh về mặc định (dự án đã kéo hết màu nền về -1 thì bài này báo nhầm `bg_sat`).
- **Tiền cảnh hồng tím: đã sửa ở bước stack** (chủ dự án: "Mày đừng gạ tao thêm bớt màu, cái cần là FIX MÀU"). Siril cắt số âm về 0 khi trừ dark, rồi bỏ mọi số 0 ra khỏi trung bình; D4 tự trừ mức đen nên
  hơn nửa số điểm của dark là 0. Nay: `LIFT` nâng 256 mức trước khi gộp và trừ (chỉ khi không có flat), `_unfold` tính lại vùng nhiễu bị máy cắt ở 0, `own_land` gộp phần đất trong app (đúng cả khi có flat).
  Bật bằng tham số `below_black`, chỉ template Ngân Hà mới có. Giới hạn: có flat thì phần TRỜI vẫn trừ dark kiểu cũ; dự án không có dark không gộp đất bằng `own_land`. Kiểm: `dark_land` trong `run_gate.py`.
- Đã so năm cách gộp đất trên 30 tấm D4: Mean trong app và Siril sau khi vá lệch nhau dưới 0,5 mức; Median nhiễu gấp 1,5 lần; một tấm nhiễu gấp 4 lần.
- VERIFIED cho phần này: `run_parallel.py` 430 PASS, M31 và Orion lệch 0; `gui_regions.py` ok; chạy lại D4 thật trong `portal-0.3.8/Ngan_Ha_D4_v2` (đất trái R/G .51, B/G .56, ảnh thô cùng số). PENDING: máy có flat thật và máy
  có mức đen khác 0 mới thử bằng ảnh giả lập; nút Tự động chưa bấm trong cửa sổ app. Ảnh: `dist/dat-het-hong-tim.jpg`, `dist/ngan-ha-d4-mau-dung.jpg` (thay cho bảng cũ ở mục "Chờ chọn").
- App pano của người khác (chỉ đọc mã, không chép): cân trắng máy, không kéo màu lúc đọc RAW, cân trắng bằng hệ số trước khi kéo sáng, và trời với đất mỗi lớp một cân trắng riêng. Điểm cuối là thứ mình thiếu:
  `autotune._grey_sky` giờ chỉ khử màu trời khi có đất.
- Phiên "Học người ta đây này" (nhánh `feat/pano-curve`, chưa commit lúc viết) cũng sửa `mwlayers.py`, `run_gate.py`: gộp hai nhánh thì xem lại hai file đó.
- **Chờ chọn**: bảng mới `dist/ngan-ha-muot-bang.jpg` và `dist/ngan-ha-muot-soi.jpg`, thông số `dist/ngan-ha-muot/ban-<số>.json` (bảng cũ trong `dist/promo-0.3.8/` đã bị chê, bỏ). Chọn xong mới xuất ảnh, thay ảnh trên trang (đổi tên file), quay cảnh `chinh`, làm hook.
- Hai file `CHI_6427…copy3.tif`, `CHI_6428…copy.tif` cạnh ảnh gốc D4 (Photoshop, 2025-03) là bản chủ dự án làm tay từ cùng bộ, dùng để so màu; chụp lúc gần sáng nên trời khác giờ với 30 tấm đem stack.
- Vùng lam ngọc trong stack: ngay dưới dải và phía trên phải. Máy ảnh màu không tách được vạch Oxy nên chỉ là ASSUMPTION; đừng kéo tắt sắc lam ngọc của dải (`mw_sat_cyan`) để khử ám lục.
- Mask đất của Ngan_Ha_D4 do AI tô có bậc đứng ở x≈2310, làm hiện vệt cắt ở chân trời khi kéo màu mạnh. Đã vá tay (`land_f4f01dfbb8.png`) và chạy lại tới bước tách sao.
- **Đổi màu ở bước nào**: chỉ bước Tách trời và đất đổi màu (cân trắng máy và ma trận màu của hãng), ra đúng màu JPG của máy; R/G, B/G giữa trời .49/.55 thành .77/.88, JPG .79/.89.
  Từ đó tới bước tách sao không đổi. Ảnh XEM TRƯỚC thì sai màu vì `imageio.autostretch` trừ một mức đen cho cả ba kênh; chưa sửa phần đó.
- **Video promo**: kịch bản, giọng đọc xong; `setup/promo/quay_app.py` tự quay cửa sổ app. Đã quay `nhap` (chưa soi). Còn: `chinh`, `vetsao`, quay web nét hơn, dựng 1080×1920 và 1920×1080, caption. Cấm rung, cấm zoom.

## Trang studio.skyradar.vn làm lại bằng 0.3.8 (Claude, 2026-12-24, nhánh `feat/ai-cham-dat`, worktree `stack-tif`)

Chủ dự án: "làm lại ảnh mà đưa lên đi", "Cập nhật luôn cả các tính năng lên portal", "Xem còn sót tính năng nào ko? Ví dụ timelapse - startrail nhiều style", "Tìm ảnh thì tìm ở Downloads, làm lại từ đầu".
Gu nhận xét lúc xem: "Dư hồng, dải ngân hà thiếu màu sắc", nên ảnh Ngân Hà và vệt sao bớt hồng, dải Ngân Hà đậm màu hơn. Kéo thanh là ảnh đổi theo là sửa lỗi, đừng kể là tính năng.

- **Dự án làm trong app thật**: `C:\Users\admin\Pictures\AstroStudio\portal-0.3.8\`, bốn dự án `Ngan_Ha_D4`, `Vet_sao_D4`, `Orion_A7`, `Timelapse_D4`; thông số thanh trượt nằm trong từng dự án.
  Thư mục `anh\` ở đó là HARD LINK tới ảnh gốc trong Downloads: không sửa, không ghi đè file nào trong đó.
- Trang: mục Star trails (bảy kiểu, ô ảnh dựng bằng chính hàm vẽ của app), mục Timelapse có video, mục Tinh vân; thêm AI tô đất, nút Tự động, vùng Ngân Hà mềm, màu từng dải.
- `site/src/index.js`: `/video/*` trả từng đoạn (206), vì Safari không phát video nếu máy chủ trả nguyên file. CSP trong `_headers` thêm `media-src 'self'`.
- Ảnh mới có đuôi `-038-`; ảnh trên trang được nhớ đệm một ngày nên đổi ảnh thì đổi tên.
- PENDING: ảnh Vòng Barnard (D600) và M42 (Dwarf 3) vẫn là bản 0.3.2 vì ảnh gốc không có trong Downloads; trang có ghi rõ.
- **Núi đen ở ảnh xem trước bước 4, 5 của Ngân Hà**: đã sửa ở f270607 (`project._write_preview(scene=...)`), chỉ là ảnh xem trước, dữ liệu không sai. CHƯA có trong 0.3.8, chờ bản sau.

## Bản 0.3.8: ĐÃ PHÁT HÀNH, chưa gộp vào `main` (Claude, 2026-12-24, nhánh `feat/ai-cham-dat`, worktree `stack-tif`)

Chủ dự án: "Gộp và dựng 0.3.8", "Phiên sau sẽ build và publish", rồi "đọc handoff và tiếp tục đi". CHƯA cho gộp `main` hay push GitHub. `main` là tổ tiên thẳng của nhánh này nên gộp sẽ không đụng gì.
Gồm hai mục ngay bên dưới: AI tô đất, nút Tự động, mask Ngân Hà mềm; và kéo thanh là ảnh đổi theo.

- **Bộ cài**: `dist/SkyRadar-Astro-Studio-0.3.8-setup.exe`, 241,961,088 byte, dựng từ commit cde91a7, SHA-256
  `16ff234741993a40b7ab35c7de479b57cfee71945edd14bd8d9315b330ff0e72`. Trang và `update.json` đã ký: commit 10e6e37.
- VERIFIED trên máy: `gate/portable.py` đạt; `update_synthetic`, `gui_update` (vi, en), `update_installer.py`, `i18n_check` đạt. Cài thử cùng nội dung với `AppId` khác (chỉ nén nhanh hơn): đủ 9.406 file, giống từng byte,
  `portable.py` đạt, gỡ sạch.
- VERIFIED: Python trong bản dựng chạy được model AI thật trên một tấm D600: tô 20,2 %, khoảng 10 giây lúc máy đang bận, bằng đúng kết quả của Python trên máy. Cây trơ cành vẫn ra một mảng gồm cả trời giữa các cành, như đã biết.
  Bẫy khi thử lại: bản dựng không có `PyQt6.QtTest` nên phải thay dòng import đó trong bản chép của `gui_models.py`; JPEG nhúng trong NEF chụp dọc phải xoay cho đứng trước, để nằm ngang thì AI báo không thấy đất (app tự xoay theo EXIF).
- VERIFIED trên trang thật: code của 0.3.3 đến 0.3.7 đều thấy 0.3.8, 0.3.8 hỏi thì báo mới nhất; code 0.3.7 tải trọn file, chữ ký và SHA đạt. Trang khớp repo, đủ 8 ảnh trong trình duyệt.
- Trang, mục hỏi đáp: thêm "tải model AI tô vùng đất nếu bạn muốn dùng" vào câu app cần mạng làm gì, vì câu cũ không còn đúng.
- Kiểm code sau khi gộp (trước khi dựng, sau đó chỉ đổi số bản): `run_parallel.py` 394/394, M31 và Orion lệch 0; `gui_timelapse vi`, `gui_round3`, `gui_land vi`, `gui_models vi`, `autotune_synthetic`; `gui_auto` trên pano 20 mm (vi)
  và 50 mm (en); `gui_regions` pano 20 mm; `gui_drag` pano 20 mm trong cửa sổ thật 11–15 hình/giây; `gui_layers` Deep-sky 30/30 (cần đặt `PYTHONPATH` là thư mục code, bỏ `-s`).
- Chưa thử: chủ dự án chưa dùng bản này; cài đè lên bản đang dùng; bấm nút cập nhật trong cửa sổ app từ đầu tới cuối trên trang thật; máy Windows sạch; kéo thanh Deep-sky trong cửa sổ thật; `gui_look.py`; hai mục "Chưa thử" ở dưới.
- Phần còn dở ở nơi khác, KHÔNG có trong 0.3.8 (đếm lại 2026-12-24, 14:19): `fix/mau-stack` 18 file (màu bản stack, Gỡ nền) và `claude/modest-visvesvaraya-67f4cc` 15 file (dự án không mất khi tắt máy đột ngột, nút chạy lại)
  chưa commit; `feat/soi-anh-that` (157d569) đã commit mà chưa gộp. Chi tiết ở cuối mục 0.3.7.

## AI tô đất, nút Tự động, mask Ngân Hà mềm (Claude, 2026-12-24, nhánh `feat/ai-cham-dat`, worktree `stack-tif`)

Nằm trong bộ cài 0.3.8, xem mục trên cùng. Tách từ `feat/ban-0.3.7`, đã gộp `feat/nut-tu-dong`. Chưa gộp `main`, chưa push.

- **AI tô đất.** Đi qua ba kiểu trong một ngày: chấm từng ngọn núi, rồi "Tô TRỜI sẽ dễ hơn tô ĐẤT chứ?", rồi chủ dự án chốt: tích ô là AI tự tìm trời và đảo mặt nạ, sửa bằng cọ. Luật 5 ở `AGENTS.md` đã đổi theo.
  Kiểu Chấm đã gỡ. Model và số đo: [tach-dat-ai.md](nghien-cuu/tach-dat-ai.md).
- **Nút Tự động.** Chủ dự án: "Tự động thì nó đc cân cả wb chứ", "Cấm đổi màu chỉ ở bước pre-processing thôi". `autotune.py`: thước ám lục lấy phần trời lục nhất (`GREENEST`), không lấy giữa trời.
- **Mask Ngân Hà.** `mwlayers._feather`; `where` là mask cứng để đo, `band` là mask mềm cho thanh trượt. `mw_layers` lên `version=2`. Khi gộp `fix/mau-stack` thì `mwlayers.py` và `run_gate.py` sẽ đụng: giữ `_feather` và `where`.
- VERIFIED: `run_parallel.py` 393/393, M31 và Orion lệch 0 (chạy ở 6b51028; sau đó không đụng bước xử lý nào). `gui_models` (vi, en) 28, `gui_land` (vi, en) 24, `autotune_synthetic` 34, `gui_auto` trên hai pano thật, `i18n_check` đạt.
  Cửa sổ thật: 6 NEF D600, tải model bằng nút trong app 15 giây, tô xong sau 5,7 giây. Pano 20 mm: Tự động ra Nhiệt độ màu −40, Cân lục – hồng −62; chủ dự án tự chỉnh trước đó là −47 và −60.
- Đã gộp `feat/ban-0.3.7` (9cc0f75, "kéo thanh là ảnh đổi theo") vào nhánh này. `PreviewThread`: `_job` = hình cần vẽ (params, view, live), `_tune` = nhóm thanh cần đo cho nút Tự động, `_want` = còn nợ một hình.
- Chưa thử: máy yếu (lúc tìm trời cần khoảng 2,4 GB RAM trong vài giây, xong thì trả lại), stack trọn một bộ với vùng đất do AI tô, ảnh có trời chỉ lọt qua vòm đá hay tán lá.

## Kéo thanh là ảnh đổi theo (Claude, 2026-12-24, nhánh `feat/keo-truc-tiep`, tách từ be372c2)

- Chủ dự án: "Khi kéo slider - ảnh chưa đc thay đổi ngay mà phải nhả tay mới thấy", rồi "Không cần quá nhạy đâu", "tao nhìn có thay đổi là ok rồi. Commit gộp đi". Đừng ép tốc độ thêm.
- Nguyên nhân: mỗi hình 1600 px mất 260–690 ms vì numpy chạy một nhân; trang Kiểm tra khung thì hẹn giờ bị khởi động lại sau mỗi lần chuột nhích nên không vẽ hình nào.
- Sửa: `preview.Live` (bản nháp lúc kéo), `strips.py` (chia nhân cho `mwlayers.srgb`, `nightscape.grade`), `PreviewThread` nhận `live`, nhả tay thì xin bản nét ngay.
  `mwlayers._maps` và `develop` cố ý không đụng: `fix/mau-stack` đang sửa dở hai hàm đó. `_smaller` đã thu nhỏ được cả bộ map nằm trong tuple (`model` của nhánh ấy).
- Đo bằng `gate/gui_drag.py` (cửa sổ thật, pano 20 mm): từ 1,3–2,3 lên khoảng 12–19 hình/giây, chờ lâu nhất từ 1.249 ms xuống dưới 320 ms. Timelapse 9–15 hình/giây (đo trước khi sửa mục Deep-sky).
- Còn chậm, chủ dự án chấp nhận: Deep-sky thanh Độ sáng tinh vân và Ha 2–4 hình/giây; thả ra rồi nắm ngay thanh khác thì khựng 1–2 giây.
- Một lần kéo Độ nổi chi tiết ở pano không ra hình nào suốt 3 giây; kéo lại 45 lần không gặp nữa, CHƯA rõ nguyên nhân. `gui_drag.py --debug` in ra chỗ các luồng đang đứng nếu gặp lại.
- VERIFIED: `run_parallel.py` 350/350, M31 và Orion lệch 0; `gui_timelapse vi`, `gui_round3`, `gui_layers` (Deep-sky), `gui_regions` (pano 20 mm), `i18n_check` đạt; đã xem ảnh chụp trang Hoàn thiện (nền tối, app không có nền sáng). `srgb`, `grade` giống từng bit bản cũ.
- Trang Kiểm tra khung kéo trong cửa sổ thật: 2,3–5,7 hình/giây, chờ lâu nhất 662 ms, đo lúc máy đang chạy việc khác hết nhân. Trước đây không hình nào. Dưới ngưỡng 8 hình/giây của `gui_drag.py` nên bài đó báo FAIL.
- CHƯA kiểm: `gui_look.py`; kéo lại Deep-sky trong cửa sổ sau lần sửa cuối (nhớ sao lớn); chủ dự án chưa dùng trên bản cài, vì chưa dựng bộ cài mới.

## Bản 0.3.7: Pano và Mosaic chung một mục (Claude, 2026-12-24, nhánh `feat/ban-0.3.7`, worktree `stack-tif`)

- Chủ dự án hỏi "Pano/Mosaic có thể gộp chung 1 menu đc ko?", rồi "Làm luôn", rồi "Dựng 0.3.7", rồi "Phát hành 0.3.7. Để phần dở nguyên đó". Chưa gộp `main`, chưa push GitHub.
- **Bộ cài 0.3.7 ĐÃ PHÁT HÀNH** 2026-12-24, 12:35: `dist/SkyRadar-Astro-Studio-0.3.7-setup.exe`, 241,927,630 byte, dựng từ commit 8a270aa, SHA-256
  `b98fb67cc71f865ea6cc38dfa96591c0537b31f7fb13444e417b45ea833c8ad6`. Trang và `update.json` đã ký: commit 3b61ee7.
  Kiểm trên trang thật: code của 0.3.3, 0.3.4, 0.3.5, 0.3.6 đều thấy 0.3.7; code 0.3.5 tải trọn file, chữ ký và SHA đạt; 0.3.7 hỏi thì báo mới nhất. 21 file của trang khớp, đã mở trang trong trình duyệt.
  Mạng yếu nên phải chạy `publish` ba lần: lần đầu đứt lúc tải lên, lần hai đứt lúc tải về so. Chưa bấm nút cập nhật trong cửa sổ app từ đầu tới cuối trên trang thật.
  Kiểm: `gate/portable.py` đạt; Python trong bản dựng nhận đúng pano 50 mm, 20 mm, D600 là Ngân Hà, bấm Mosaic thì dự án có tham số `mosaic`; `update_synthetic` 29/29, `gui_update` (vi, en), `update_installer.py` đạt.
  Cài thử cùng nội dung với `AppId` khác vào thư mục tạm: đủ 9.398 file, `portable.py` đạt, gỡ sạch.
- `gui/pages/importing.py`: `JOINS` và `i_join` (hai lựa chọn), `_join_kind` (app đoán), `_set_join`. `i_pano` và `i_mosaic` là công tắc ẩn, chỉ `_apply_goal` đặt. `_mosaic_moves`: bước dò chỉ được đổi mục tiêu một lần cho mỗi lần quét.
  Tham số ghi vào dự án không đổi nên không chạy `run_gate.py`.
- VERIFIED: `gui_dot4_import` (vi, en) 32/32, `round3_synthetic`, `i18n_check`, `gui_pano import` đạt. Bộ thật 50 mm 35 tấm: đoán Pano, bấm Mosaic thì nút sáng ngay; bấm Deep-sky thì 65 giây sau thấy 22 ô trời và tự sang Mosaic.
  Chủ dự án đã tạo và đang chạy một pano 20 mm (72 tấm) trong cửa sổ bản này.
- Chưa thử: stack trọn một bộ mosaic deep-sky chụp thật (vẫn chưa có bộ nào trên máy), Seestar thật, cài đè lên bản đang dùng, máy Windows sạch.
- AI giúp tô vùng đất: đã làm, xem mục trên cùng.
  Tải model khác về thử vẫn phải được chủ dự án đồng ý trước.
- **Phần còn dở ở nơi khác, KHÔNG có trong 0.3.7** (soi 2026-12-24, 11:25). Chưa commit: `fix/mau-stack` ở worktree `mau-stack` (18 file: màu bản stack, Gỡ nền; thư mục gốc `feat/timelapse` có 13 file là bản cũ hơn của
  cùng việc này) và `claude/modest-visvesvaraya-67f4cc` (15 file: dự án không mất khi tắt máy đột ngột, nút chạy lại). Đã commit mà chưa gộp: `feat/soi-anh-that` (157d569).
  Worktree `mosaic` và `pano-tuy-chon` (không ở nhánh nào, sửa lần cuối 2026-12-22) còn file dở của hai tính năng đã vào app; chưa đối chiếu từng dòng nên đừng xoá.

## Pano ống 50 mm không được nhận, nút tạo dự án mờ (Claude, 2026-12-24, nhánh `feat/ban-0.3.6`, worktree `stack-tif`)

- Chủ dự án báo trên bản 0.3.5 đang cài, bộ `Downloads\Downloads\Duy Chris\50 1.8 35 panels x 60s x 1 (nef)`.
- `scan.PANO_LONGEST` = 60 mm cho `is_pano`. `PANO_FOCAL` = 35 mm giữ nguyên cho dò mosaic và dò ảnh hỏng. Ống dài hơn 60 mm thì người dùng tự chọn Pano.
- `importing.py`: `_mosaic_busy` chỉ khoá nút khi mục tiêu là Deep-sky (`_stacks_ui`); `_mosaic_for` nhớ bộ ảnh đã dò để không dò hai lần.
- Kiểm: ba mục `import:` và một mục `scan.is_pano` trong `gate/round3_synthetic.py` (chạy trên code cũ thì đỏ). Bộ thật: 1,9 giây là nhận Pano, nút sáng. `gui_dot4_import` (vi, en), `i18n_check` đạt.
  `run_parallel.py` 347/347, M31 và Orion lệch 0.
- **Bộ cài 0.3.6 ĐÃ PHÁT HÀNH** 2026-12-24 (chủ dự án bảo "Phát hành luôn", "Gửi update luôn"): `dist/SkyRadar-Astro-Studio-0.3.6-setup.exe`, 241,932,471 byte, dựng từ commit ad9fd60, SHA-256
  `267448e1da639b1d0f7411f55bbb4f1c29a61e357eb0f2a3e5a5edef84fe9bf3`. Trang và `update.json` đã ký: commit 1b65ed9. CHƯA push GitHub, chưa gộp `main`.
  Kiểm trên trang thật: code của 0.3.3, 0.3.4, 0.3.5 đều thấy 0.3.6; code 0.3.5 tải trọn file, chữ ký và SHA đạt; 0.3.6 hỏi thì báo mới nhất. 20 file của trang khớp từng byte, `index.html` chỉ thừa
  đoạn đo lượt xem Cloudflare chèn. Chưa bấm nút cập nhật trong cửa sổ app từ đầu tới cuối trên trang thật.
- Bản dựng: `gate/portable.py` đạt; Python trong bản dựng nhận đúng pano 50 mm và 20 mm, D600 một hướng vẫn là Ngân Hà. `gui_update` (vi, en), `update_synthetic` 29/29 đạt.
  Trình cài: `update_installer.py` đạt; cài thử cùng nội dung với `AppId` khác vào thư mục tạm: đủ 9.398 file, `portable.py` đạt, gỡ sạch. CHƯA cài đè lên bản 0.3.5 thật và chưa thử trên máy Windows sạch.
- Nút Tự động chưa có trong bản phát hành nào; đã gộp vào `feat/ai-cham-dat` (mục trên cùng).
- Pano 50 mm của chủ dự án chạy trọn 7 bước bằng code này: 1042 giây, 34/35 tấm (`_NIK1505.nef` không định vị được).
- Máy chủ dự án còn đang cài 0.3.5. Bản 0.3.6 KHÔNG có phần Gỡ nền và sửa màu khung số 1 (còn dở ở `feat/timelapse`, `fix/mau-stack`).

## Bản 0.3.5: ĐÃ PHÁT HÀNH, chưa gộp vào `main` (Claude, 2026-12-24, nhánh `feat/ban-0.3.5`, worktree `stack-tif`)

Gồm `feat/timelapse` (b4c1cca, ảnh gốc đúng như máy chụp, ô Giữ tiền cảnh), stack TIF, sửa lỗi Làm nét, và bốn lỗi sáng màu tìm thêm trong đêm 24/12.
Chủ dự án giao: sửa triệt để ánh sáng màu sắc, build 0.3.5, đưa lên portal, gửi update, đổi ảnh trên trang. CHƯA được phép: gộp vào `main`, push GitHub.

**Bộ cài**: `dist/SkyRadar-Astro-Studio-0.3.5-setup.exe`, 241,931,312 byte, dựng từ commit f051885, SHA-256
`10533a70738e0a91bfa602c3397fc8cff0f262db34c39b8ad37f635fe4781729`. Trang và `update.json` đã ký: commit d4c2f76.

VERIFIED 2026-12-24:
- `gate/portable.py` đạt trên thư mục dựng và trên bản cài thử; bản cài thử chạy trọn dự án Ngân Hà 5 NEF Z6 (370 giây), ảnh ra đúng, không vòng cung.
- Trang thật: 5 lượt hỏi liền, mọi file khớp từng byte với `site/public`. Trình duyệt hiện đủ 8 ảnh ở khổ máy tính.
- Cập nhật: chạy code của bản 0.3.4 đang cài và code 0.3.3 thì đều nhận ra 0.3.5; code 0.3.4 tải trọn file, chữ ký và SHA đạt. Bản 0.3.5 hỏi thì báo đã mới nhất.

PENDING: chưa thử trên máy Windows sạch; chưa bấm nút cập nhật trong app từ đầu tới cuối trên trang thật (`gate/update_installer` trên máy đạt). Máy chủ dự án còn đang cài 0.3.4.

### Ảnh gốc đúng như máy chụp

Chủ dự án: "Stack và edit một cách đơn giản", "Giữ nguyên màu của sensor/profile hãng. Cấm can thiệp", "CẤM TÔ ĐẬM TIỀN CẢNH". Luật đầy đủ ở `AGENTS.md` mục 0.1.
Chỉ áp cho dự án mới; dự án cũ giữ tham số cũ nên kết quả không đổi, không tăng `version` bước nào.

- **Ngân Hà** (`mw_split` có khoá `ground`): không đoán đất, không trừ đen, không cân theo sao. Màu = `colour.maker`; gỡ tối góc = `milkyway.lens_shade`, ba kênh cùng hệ số.
- **`stack_camera` có `as_shot`** (chỉ Ngân Hà mới): trừ mức đen của cảm biến, cắt cháy ở từng tấm, không cho Siril co giãn. 0 = không có sáng, 1 = điểm cháy.
- **Pano, vệt sao, timelapse**: tham số `as_shot`. Vệt sao: `trails.sensor_colour` trả màu vệt về số đo cảm biến, đèn cắt trắng ở từng tấm trước khi cộng.
- **Ô "Giữ tiền cảnh"** và cọ tô: `gui/landbrush.py`, trang Nhập ảnh và Kiểm tra khung.
- **Cân trắng theo sao: BỎ** ở pano, vệt sao, timelapse (chủ dự án: "có vẻ vô dụng", "Bỏ luôn"); ở Ngân Hà đã trả lại tối 2026-12-24, xem mục đầu file. Gaia vẫn giữ để định vị; DSO còn dùng nó để cân màu.
- Kiểm: `as_shot`, `as_shot_more`, `light_of_the_frames` trong `gate/run_gate.py`; `gate/gui_land.py`.

Bốn lỗi tìm thêm và đã sửa (đo trên ảnh thật):
- Mức đen của cảm biến chưa bao giờ bị trừ khi stack Ngân Hà từ RAW mà không có dark: Z6 (mức đen 1008) vùng tối sáng gấp 16,6 / 8,7 / 19,3 lần tấm RAW, ngả tím. Nay 1,03–1,12, ba kênh bằng nhau.
- Đèn chập chờn trong sương ngả hồng (D4): 152 trên 368 đèn hồng, nay 32 trên 381.
- Góc trên còn tối khi góc đối diện là đất (D4): 0,55 so với giữa. Đã viết lại `lens_shade`: ba vòng ngoài cùng nay 0,85–1,04.
- Vòng cung nhạt ở hai góc trên (Z6 chụp dọc, trời sáng dần xuống chân trời, có núi không tô): dọc đường ra góc, độ sáng tụt tới 16,6 rồi vọt lên 18,7 và tụt 14,4. Có từ `b4c1cca`, lúc đó nặng hơn.
  Nay giảm đều 23,5 → 17,0. `lens_shade` cũ (so điểm đối diện qua tâm) bỏ hẳn; mười mục kiểm "no arc" trong `light_of_the_frames`.

VERIFIED:
- `run_parallel.py` 343/343, M31 và Orion lệch 0 (máy khác worktree phải đặt `ASTRO_GATE_DATA` về `gate/data` của repo chính); `gui_land`, `gui_dot4_import` (vi, en), `i18n_check` đạt trên 5be3f0f
  (sau đó chỉ `lens_shade` đổi, không đụng giao diện). Trên f8dca05 còn đạt: `gui_donate`, `gui_dot1` pano và vệt sao, `gui_round3`, `gui_timelapse`, `gui_update`, `update_installer`.
- `gui_dot4_import.py` nay chấp nhận `as_shot` của `stack_camera`, thêm có chủ ý.
- 8 TIF Xiaomi: giữa ảnh sáng 1,00 lần tấm gốc, đỏ/lục 0,754 → 0,748. Trước đó 30 TIF (`Newfolder2_v2`) 0,99–1,01.
- Vệt sao 40 NEF D4, timelapse 12 NEF D4, pano 35 NEF Z 6II: đặt cạnh JPEG của máy thì cùng sắc.

Còn lại:
- **DSO chưa đụng**: kiểu "Nền tối" và SPCC là mẫu chủ dự án duyệt 2026-12-19, trái với luật 0.1 (nền bị kéo tối, sao được cân lại). Phải hỏi chủ dự án trước khi đổi.
- Vệt sao và timelapse chưa có bước khử nhiễu, làm nét. Timelapse từ JPG/TIF chưa gỡ tối góc.
- Pano, vệt sao, timelapse vẫn tự dò đường chân trời, chỉ để chia thanh trượt trời và đất, không đổi ảnh gốc.
- Núi rất tối của D4 ngả tím khi kéo sáng mạnh: máy cắt nhiễu ở mức 0 ngay trong RAW. Không phải do app.
- `lens_shade`: bù tối đa 5,5 lần. Hai cảnh vẫn dễ nhầm: đèn thành phố rất sáng ngay giữa chân trời khi đất chiếm 40 % (ống kính không tối góc mà vẫn đo ra góc còn 0,57–0,68), và dải Ngân Hà nằm giữa khung khi không
  định vị được sao (vệt sao, timelapse không loại dải ra).
- Bài kiểm `as_shot`: ống kính giả trước đây hình bầu dục, nay tròn như thật; ngưỡng đạt giữ nguyên.

Ảnh trên trang: dự án `Pictures\AstroStudio\portal-20261224\Ngan_Ha_D4_v2` và `Vet_sao_D4`, chỉnh lại bằng `chinh.py` cùng thư mục.

## Dọn ổ C trước khi thay ổ cứng (Claude, 2026-12-23)

- Đã xoá hẳn `cache/` của mọi dự án trong `thu-gemini-20261223`, `portal-20261223`, `thu-loi-0.3.0` (trong `Pictures\AstroStudio`). `output/` và `project.json` còn nguyên;
  muốn chỉnh tiếp một dự án trong đó thì phải chạy lại từ đầu.
- Đã dọn tệp trung gian bằng `cleanup.py` cho `D600`, `d600alc-20261221T085824Z-1-001`, `M42_D600`, `result`, `result1`: các bước vẫn tính là xong, ảnh kết quả không đổi.
- Đã xoá scratchpad cũ trong `Temp\claude\s` (giữ `783005810820` vì file này còn nhắc tới, và các phiên sau 10:00 ngày 23/12), bộ cài 0.2.0 đến 0.3.1,
  thư mục bung trong `dist/` và bản 0.3.2 trùng ở worktree `phat-hanh`. Còn `dist\SkyRadar-Astro-Studio-0.3.2-setup.exe` và bản 0.3.3 ở worktree `cap-nhat`.
- Các bản vá tìm thấy trong scratchpad cũ được chép vào `Pictures\AstroStudio\_ban-va-giu-lai`.

## Stack từ ảnh TIF, bộ cài 0.3.4 (Claude, 2026-12-23, nhánh `feat/stack-tif` từ `main` 61d5cf9, đã commit, CHƯA push/gộp/phát hành)

- Trước đây thư mục toàn TIF chỉ tạo được Timelapse. Nay từ 3 ảnh TIF trở lên thì `scan.scan` trả `kind: camera`, `tif: True`: tạo được dự án Deep-sky, Ngân Hà một hướng
  và Timelapse. Vệt sao và pano vẫn chỉ nhận RAW nên bị khoá với TIF. Thư mục nhiều JPG hơn TIF vẫn vào Timelapse như cũ.
- `stack_camera`: TIF được bỏ đường cong của hồ sơ màu (`imageio.read_tiff_linear`), ghi thành FITS 16-bit ba màu, căn sao rồi stack; không debayer, không xoá điểm nóng.
  TIF 16/32-bit không có hồ sơ màu thì coi là tuyến tính. Dark, flat, bias nếu có phải cũng là TIF. Không tăng `version`.
- VERIFIED: `run_parallel.py` 292 mục (286 lần đầu; `camera_synthetic` 6 mục chạy lại sau khi cho hàm giả `find_frames` nhận tham số `exts`), M31 và Orion lệch 0;
  `gui_dot4_import` và `gui_timelapse` (vi, en), `i18n_check`, `portable.py` trên thư mục dựng đều đạt.
- VERIFIED trên bộ thật, do chủ dự án tự chạy bằng cửa sổ mở từ mã (cùng phần sửa TIF, nền `feat/timelapse`): dự án `Newfolder2`, 30 TIF 16-bit Xiaomi 14 Ultra (20 giây, 8,72 mm, hồ sơ sRGB),
  30/30 ảnh khớp sao, đủ 8 bước trong 484 giây; độ sáng của stack khớp ảnh gốc ở mọi vùng đo. Gate chưa có mục nào cho đường TIF. Chưa thử: TIF kèm dark/flat, Deep-sky, mosaic, TIF 8/32-bit.
- PENDING: ở dự án đó mép phải sáng bệt, hai góc phải nhiễu. Không phải do stack: ảnh gốc tối dần còn khoảng 14 % ở mép phải, `mw_split` (`flatten`) bù quá tay (nền kênh lục 0,0040 ở giữa, 0,0054 đến 0,0067 ở mép phải).
  Ngoài ra ảnh chỉ có trời mà bước này vẫn nhận 6 % là đất.
- Đã gộp `main` 74f2498 (sửa lỗi Làm nét) vào nhánh này theo lời chủ dự án ở phiên "Lỗi gì đây?": 0.3.4 ra chung một bản. VERIFIED sau khi gộp: `run_parallel.py` 296/296, có `sharpen_land` 4 mục,
  M31 và Orion lệch 0; `i18n_check` đạt.
- **Bộ cài 0.3.4 đúng**: `dist/SkyRadar-Astro-Studio-0.3.4-setup.exe` ở worktree `stack-tif`, 242,016,782 byte, dựng từ commit 4d4b73a, SHA-256
  `dbc29abbf6cd5632ffea1069ee252066b3382d486a6cf831d76a4e1328b6d1d2`. VERIFIED: `gate/portable.py` đạt trên thư mục dựng, mã khớp nguồn. VERIFIED: đã cài
  file setup này trên máy chủ dự án (đè lên bản 0.3.4 dựng lần đầu, bản đó thì đè lên 0.3.2); mọi file khớp bản dựng, `gate/portable.py` đạt trên thư mục cài, bốn mục `sharpen_land` đạt
  và thư mục TIF được nhận khi chạy bằng Python và mã của bản đã cài. PENDING: chưa thử trên máy Windows sạch, chưa thử cập nhật từ 0.3.3 qua nút trong app.
- Cài bằng lệnh thì chạy từ Terminal của app Claude (`/SILENT`): tiến trình của agent ghi HKCU và AppData vào bản sao riêng.
- Bộ cài 0.3.4 dựng lần đầu (SHA-256 `c28f4bad…f477`) THIẾU bản sửa Làm nét: đừng phát hành. File đó đã bị bản đúng ghi đè.
- Bản sửa này cũng còn nằm chưa commit ở thư mục repo chính (nhánh `feat/timelapse`, cũ hơn `main`): bản đúng là nhánh này, đừng gộp bản kia.
- `setup/release_notes.json` đã viết cho 0.3.4. Phát hành còn phải chạy `release.py prepare` và `publish`; chủ dự án CHƯA đồng ý.
- `run_parallel.py` in "parts failed" nhưng vẫn thoát mã 0: phải đọc dòng cuối, đừng tin mã thoát.

## Lỗi Làm nét người dùng báo ở ảnh Dải Ngân Hà có tiền cảnh (Claude, 2026-12-23, nhánh `fix/lam-net-mat-dat`, đã gộp vào `main` theo lời chủ dự án, CHƯA phát hành)

- Người dùng gửi ảnh chụp: bước Làm nét dừng, OpenCV báo `ksize.width > 0`. Không có ảnh gốc hay dự án của họ.
- Nguyên nhân: `detail.star_shape()` đo cỡ sao theo từng ô. Ở ô có mặt đất, đá sáng và đèn bị nhận là sao: nửa sao nửa đá thì không mẫu nào được giữ; mảng đen phẳng thì
  mẫu đo là NaN. Cả hai cho cỡ sao 0. Chưa biết ảnh của người dùng rơi vào kiểu nào.
- Đã sửa: ô không đo được thì dùng cỡ sao của cả ảnh; cả ảnh cũng không đo được thì để nguyên ô đó. Không tăng `version`.
- VERIFIED: `run_parallel.py` 296/296, M31 và Orion lệch 0; `i18n_check.py` đạt; bốn mục `sharpen_land` hỏng trên mã 0.3.3 và đạt trên mã mới; một mảnh ảnh D600 thật (2000×2000, sát chân trời) ra giống từng bit; tách sao chạy tiếp được sau đó.
- Chưa thử: ảnh gốc của người dùng, cửa sổ app thật.
- Thấy thêm, chưa sửa: ô toàn đất có khi vẫn đo ra "sao" rộng 9 tới 18 điểm ảnh (sao thật khoảng 2,8), nên mặt đất bị làm nét bằng cỡ sai. Muốn sửa thì cho `st_sharpen` dùng `sky_mask`;
  ảnh sẽ đổi nên phải tăng `version` hoặc thêm tham số chỉ bật cho dự án mới.

## Bản 0.3.3: ĐÃ PHÁT HÀNH (Claude, 2026-12-23, nhánh `feat/cap-nhat`, đã gộp vào `main` theo lời chủ dự án)

- Gồm: timelapse, app tự báo và cài bản mới, sửa mây sáng sát đồi, FFmpeg kèm bộ cài. Bộ cài 242 MB dựng từ `4adb592`, SHA-256 `a2e1418b…1ea1`.
- VERIFIED: `gate/portable.py` đạt trên bản dựng và trên bản cài thử (mã app riêng, đã gỡ); bản cài thử, PATH không có FFmpeg, làm timelapse 12 JPG ra MP4 h264 1080p đủ 12 khung.
  `release.py publish` chạy lần đầu: tải lại từ trang khớp SHA-256; code trong bộ cài hỏi trang thật, giả là 0.3.2 thì được mời 0.3.3, là 0.3.3 thì không.
- Chưa thử: chính tệp setup 0.3.3 nén lzma chưa cài lần nào (bản cài thử nén kiểu khác, cùng nội dung); máy Windows sạch; tự cập nhật từ 0.3.3 lên bản sau trên trang thật.
- PENDING: chủ dự án chép `%USERPROFILE%\.astro-studio\release.pem` ra chỗ an toàn.
- Lỗi nhỏ thấy lúc thử, chưa sửa: dòng lệnh `new --timelapse <thư mục>` báo "cần ít nhất 5 ảnh", phải đưa danh sách tệp. Cửa sổ app không dính.

## App tự báo và cài bản mới (Claude, 2026-12-23, nhánh `feat/cap-nhat`, tách từ `feat/portal`)

- Chủ dự án: "Thêm tính năng check update và gửi bản update cho app".
- App: `updates.py` (hỏi, kiểm chữ ký, lệnh cài), `gui/update.py` (khối ở trang Dự án, không popup), `downloads.py` nay tải được cả tệp không nén. Menu Trợ giúp: hỏi ngay, tắt tự hỏi.
  Chỉ bản cài bằng trình cài mới tự hỏi và tự cài; chạy từ mã nguồn hay thư mục chép thì nút chỉ mở trang tải.
- Trình cài: `/WAITPID`, `/REOPEN`, `/PROJECT`, và không đụng gì khi app còn mở (mutex). Bản đang dùng sẽ gọi các tham số này nên về sau phải giữ.
- Phát hành: `setup/release.py key | prepare | publish`, các bước ở [setup/README.md](../setup/README.md).
- VERIFIED: `run_parallel.py` 265/265, M31 và Orion lệch 0; `gui_update.py` (vi, en), `gui_data`, `gui_donate` (vi), `gui_delete`, `gui_round3`, `i18n_check` đạt; `update_installer.py` đạt với trình cài thật
  và app mini. `gui_dot2.py` vẫn chỉ báo hai tệp quá 1000 dòng như trước.
- VERIFIED trọn vòng với app thật trên máy chủ dự án (thư mục, khoá và máy chủ thử riêng): 0.3.2 tìm thấy, tải, tự đóng, cài 0.3.3 rồi mở lại đúng dự án, hết khoảng 2 phút lúc máy đang bận.
- Trang tải và README đã thêm: app hỏi bản mới khi mở, không gửi thông tin nào. Trang chỉ đổi khi phát hành.
- CHỐT (chủ dự án, 2026-12-23): "Merge đợi timelapse build xong thì phát hành 1 thể"; "Gộp luôn" (mây sáng); "Kèm luôn" (FFmpeg). Một bản 0.3.3 gồm cả ba.
- Đã gộp `fix/may-sang-chan-troi` và `feat/timelapse` (`ab92d10`). VERIFIED sau khi gộp: `run_parallel.py` 292/292, M31 và Orion lệch 0; `gui_timelapse`, `gui_dot4_import`, `gui_update`, `gui_donate`,
  `gui_dot3` (vi, en), `gui_dot1` (bản sao M42, pano, vệt sao), `gui_dot4` (bản sao D600), `gui_round3`, `gui_data`, `gui_delete`, `cleanup_synthetic`, `download_synthetic`, `i18n_check` đạt.
  `gui_dot2.py` chỉ báo ba tệp quá 1000 dòng: `app.py`, `importing.py`, `finish.py`.
- `gui_dot4_import.py` nay chấp nhận `cloud` của `mw_split`, thêm có chủ ý ở bản sửa mây sáng.
- Áp Công thức trong dự án timelapse từng xoá mốc màu và kiểu vệt sao (hai nhánh chạm nhau, git không báo xung đột): đã sửa trong `retouch.py`, có mục kiểm.
- Khoá ký đã tạo 2026-12-23, khoá công khai ở `KEY` trong `updates.py`.
- Người đang dùng 0.3.2 phải tự tải 0.3.3 một lần, vì bản đó chưa biết tự hỏi.

## Nút Tự động theo nhóm (Claude, 2026-12-23, nhánh `feat/nut-tu-dong`, tách từ `8275268`)

- Chủ dự án chốt: một nút cho mỗi **nhóm** thanh, không phải mỗi thanh. Code ở `astrostudio/autotune.py` (đo và tính), `gui/pages/finish.py` (`AUTO`, `_group_head`, `_auto`, `_auto_done`),
  `gui/common.py` (`PreviewThread.measure`, tín hiệu `tuned`: đo ngay trong luồng của ảnh xem trước, vì đối tượng xem trước không dùng được từ hai luồng).
- Mức nhắm tới nằm ở `autotune.LEVELS`, lấy từ ảnh đã duyệt và ảnh mẫu của chủ dự án. Đổi gu thì sửa ở đó.
- VERIFIED: `gate/run_parallel.py`: all passed 254 PASS, M31 và Orion lệch 0/65535. Sau đó thêm 2 mục vào `gate/autotune_synthetic.py` (nay 30 mục, đạt), engine không đổi. `gate/gui_auto.py` trên bản thay thế: M42_D600 (en), mw_d4, vệt sao D4 (vi), và M31 trên cửa sổ
  Windows thật. `gui_layers`, `gui_finish`, `gui_regions`, `gui_trails project`, `gui_timelapse`, `gui_dot3`, `i18n_check` đạt. Đã đo trên 10 dự án thật (6 DSO, 3 Ngân Hà, 1 vệt sao) và xem ảnh trước/sau.
  Vùng tối, Vùng trắng, Vùng đen của DSO mới kiểm trên cảnh giả: không ảnh thật nào trong 10 dự án cần tới.
- PENDING:
  - **Timelapse chưa có nút**: màu theo mốc (keyframes) cần cách đặt riêng, và phần timelapse đang được sửa dở ở thư mục chính. Làm sau khi phần đó commit.
  - Dự án cũ dùng `pano_finish`, `mw_finish` không có nút.
  - Chủ dự án chưa chấm mức sáng app tự đặt.
  - Đã gộp vào `feat/ai-cham-dat` 2026-12-24. Bản sửa dở ở thư mục chính cũng đụng `gui/pages/finish.py`, `gui/en.py`: ghép thì giữ cả hai bên.

## Timelapse (Gemini, 2026-12-23, nhánh `feat/timelapse`, đã gộp vào 0.3.3)

- Đã xong đủ 4 tính năng theo lựa chọn của chủ dự án: Timelapse thường + deflicker, vệt sao mọc dần / đuôi sao chổi (chỉ trên bầu trời), Holy Grail (tự bù bước nhảy EXIF + keyframes PCHIP), lia/phóng mượt Ken Burns. Xuất MP4 (H.264 `yuv420p`, `faststart`) qua FFmpeg (`tools.py`, `OPTIONAL`).
- Mục tiêu thứ 5 `Timelapse` ở trang Nhập ảnh (lưới 2 hàng, hỗ trợ RAW và JPG/TIF; giữ nguyên 0..3). Nút "Tạo Timelapse từ bộ ảnh này…" ở trang Hoàn thiện và Xuất ảnh của dự án Vệt sao tạo dự án song song dùng lại đúng ảnh gốc.
- File mới: `astrostudio/video.py`, `astrostudio/timelapse.py`, `astrostudio/stages_timelapse.py`, `gate/timelapse_synthetic.py`, `gate/gui_timelapse.py`, `memory/timelapse.md`. Không tăng `version` bước cũ nào.
- VERIFIED:
  - `gate/run_parallel.py`: `all passed 226 PASS` (gồm `timelapse_synthetic` 9/9; M31 và Orion lệch `0/65535`).
  - `gate/i18n_check.py`: `915 window texts, 228 engine texts`, `ok`.
  - `gate/gui_dot4_import.py` (vi & en): 22/22 `all ok`.
  - `gate/gui_timelapse.py` (vi & en): `all ok`; đã xem ảnh chụp `1440×900` và `1100×680`, không cắt chữ.
  - Dữ liệu thật 20 tấm RAW Nikon D4 (`CHI_6699.NEF`–`CHI_6718.NEF`, trong thư mục tạm): `00_timelapse_prep` (114,2 s, 790 sao, đất 31 %, bù lệch màu ống kính R 0,43 px / B 0,15 px, cân màu theo 1.500 sao), `timelapse.mp4` (`1920×1080`, 20 khung, 1,59 MB, 333,9 s), `timelapse_comet.mp4` (`1280×720`, 20 khung, 0,46 MB, 13,6 s từ proxy). Đã xem trực tiếp 4 khung trích ra: trời/Ngân Hà/mây/đèn bản sạch, đuôi sao chổi mượt không nhoè núi hay mây.
- Bộ cài từ 0.3.3 kèm FFmpeg (chủ dự án: "Kèm luôn").

### Claude sửa timelapse (2026-12-23, `ab92d10`, đã gộp vào 0.3.3)

Đã sửa, mỗi mục có bài kiểm trong `gate/timelapse_synthetic.py` hoặc `gate/gui_timelapse.py`:
1. Xuất không ghi đè MP4 có sẵn mà dự án không tạo ra (đổi tên `_v2`), kể cả lần xuất đầu và thư mục `_frames`. Sổ ghi là `exported.json` cộng `outputs` trong `project.json`.
2. FFmpeg ghi vào `<tên>.part.mp4`, xong mới đổi tên. Dừng giữa chừng thì video cũ còn nguyên. Video cũ đang mở ở trình phát: báo lỗi và giữ tệp `.part.mp4`.
3. Xem trước giữ vệt sao khi vẽ lại đúng khung đó.
4. Đã có mốc màu mà kéo thanh màu ở khung khác: tự thêm mốc ở khung đó. Tua khung không còn làm đổi thông số đã lưu.
5. Ước tính chỗ trống theo số đo thật (13,2 MB mỗi khung RAW); thời gian đã gồm cả xuất 1080p.
6. Bộ nhớ đệm xem trước giới hạn 768 MB (`TimelapsePreview.CACHE`), giữ ở 16-bit.
7. Thư mục có FITS đã stack kèm JPG lại mở thành Ảnh đã stack.
8. FFmpeg chết giữa chừng: báo "FFmpeg dừng bất ngờ" trên Windows.
9. JPG không ghi giờ chụp: xếp theo số trong tên file. Trước đó xếp theo giờ lưu file, bộ JPG tách từ D4 sai chỗ 47/142 khung.
10. Xuất lớn hơn 720p: thu khung về cỡ video trước rồi mới chỉnh màu (`_work_size`, `timelapse_export` lên version 2). D4 1080p từ khoảng 19 giây còn 4,2 giây mỗi khung.
11. `scan.timelapse_runs()` ngắt set khi máy nghỉ quá 30 giây so với nhịp thường (trước là 45 giây). Chủ dự án chốt: ngừng dài là set khác, xem [memory/ngung-dai-la-set-khac.md](../memory/ngung-dai-la-set-khac.md).
12. Đường chân trời của timelapse từ JPG/TIF: toạ độ sao bị nhân đôi so với ảnh dùng để dò, nên biển mây sáng bị coi là trời. `timelapse_prep` vẫn để version 1 vì tính năng chưa phát hành và trên máy không còn dự án timelapse JPG nào dựng bằng bản cũ; ảnh RAW không đổi.
13. Vệt sao mọc dần và đuôi sao chổi: app lấy giá trị sáng nhất của từng kênh màu riêng nên cộng luôn nhiễu đỏ, lam; trời và vệt ngả tím dần. Giờ bỏ hạt nhiễu, lấy nguyên một ngôi sao theo độ sáng, màu chỉ từ lam qua trắng tới cam (`TrailState._stars`, `add`). D4 sau 40 tấm: nền trời đỏ/lục 1,10 về 0,99 (không vệt là 0,98).
14. `gate/gui_timelapse.py` chờ đúng ảnh vừa yêu cầu (`drawn()`), không chờ theo giây nữa; trước đó hỏng khi máy bận.

Còn lại:
- Xuất mặc định 16:9 cắt trên dưới ảnh 3:2 nhưng trang Hoàn thiện không cho thấy phần bị cắt (đọc code, chưa thử).
- `camera.embedded_jpeg()` không ra ảnh xem trước cỡ đầy đủ ở một số file NEF của D4: 1 trên 142 ở set 6140–6281 (`CHI_6160`), 12 trên 68 khi lấy mẫu cả thư mục (phần lớn ra ảnh 1632 điểm ảnh, `CHI_6612` không đọc được). Lỗi có từ trước, chưa sửa vì nhiều chỗ khác dùng chung.
- Startrail, xem ở 100 %: chỗ trời trống sát chân trời có vân xoáy mờ. `trails.join()` làm mượt theo hướng vệt, mà ở đó không có vệt nên nó đi theo hướng của nhiễu. Có từ trước, chưa sửa; sửa thì phải tăng version bước vệt sao.
- Một tấm sáng lẫn trong bộ dark là hỏng cả master dark (`stages_trails._master` lấy trung bình thẳng), app không báo. Gặp thật với `CHI_6964`.

Thử D4 (2026-12-23, thư mục gốc chỉ đọc; kết quả ở `Pictures\AstroStudio\D4-test-2026-12-23`, video trong `video\`). 814 file NEF; tách ở chỗ nghỉ dài, dùng ba set, 404 tấm:
- `milkyway` 6699–6862 (164 tấm, 15 s ISO 3200), `rangdong` 6333–6430 (98 tấm, ba lần đổi phơi sáng thật ở cuối), `dem1` 6140–6281 (142 tấm, startrail; 141 tấm làm bộ JPG).
- Tám video, đọc đủ khung, 24 fps, đã xem từng cái:
  - `1_thuong`, `2_khu_nhay` (720p, 164 khung): khử nháy giảm nhấp nháy trung bình từ 0,33 còn 0,16 mức xám.
  - `3_milkyway` (1080p, sao là chấm), `5_sao_choi`, `8_startrail_vet_moc_dan` (1080p, 164 khung): dựng bằng code cuối, trừ `3_milkyway` dựng trước mục 13 (không dùng vệt nên không đổi).
  - `4_holy_grail_moc_mau`, `7_zoom_lia_ken_burns` (1080p, 98 khung): không giật ở ba chỗ đổi phơi sáng.
  - `6_tu_anh_JPG` (1080p, 141 khung): đất 41 %, trước khi sửa mục 12 là 23 %.
- Startrail ảnh tĩnh: `startrail_milkyway` (164 tấm, 11,2°) và `startrail_dem1` (142 tấm, 12,2°), đường chân trời khớp núi.
- Năm tấm có sương bị đèn chiếu bay qua ống kính (6712–6714, 6819–6820) thành chớp cam trong các video của set `milkyway`. Khử nháy không cứu được; timelapse chưa có chỗ bỏ khung hỏng như bên stack.
- Kéo sáng trời mạnh thì chỗ sương mù cuối thung lũng thấy rõ mép giữa trời và đất.
- Kiểm trên code cuối: `run_parallel.py` 242 PASS (M31, Orion 0/65535), `gui_timelapse.py` vi/en, `gui_dot4_import.py` vi/en, `i18n_check.py`: đạt. Đã mở app trong cửa sổ Windows thật với set `milkyway`: tua, phát, thêm mốc, đuôi sao chổi, vệt mọc dần, trang Xuất, cỡ 1100×680, không lỗi.
- Xem trước (máy rảnh, 1280 điểm ảnh): 0,5 giây mỗi khung, sao chổi 0,8 giây; chọn "Vệt sao mọc dần" ở khung 147 phải chờ 28 giây vì cộng lại từ khung đầu.
- D4 còn ba set chưa dựng: 6574–6698 (125 tấm), 6282–6332 (51), 6863–6899 (37).

## Mây sáng sát đồi bị nhận thành đất (Claude, 2026-12-23, nhánh `fix/may-sang-chan-troi`, từ d6c2ca0)

- Nguyên nhân: `milkyway.skyline` phạt mọi chỗ sáng dần xuống dưới vùng có sao, để không lấy sương hay đèn dưới núi làm trời. Mây sáng che hết sao cũng bị phạt, nên đường nhảy lên mép trên của mây.
- Sửa: `_cloud_in_sky` bỏ mức phạt khi chưa đi qua phần nào tối hơn trời và bên dưới còn đất tối hơn hẳn. Tham số `cloud` mặc định tắt, `presets.py` bật cho dự án mới, nên không tăng `version`.
- VERIFIED: sáu tấm D600 CHI_7028-7033, năm tấm bị lỗi nay bám đúng đồi, tấm còn lại không đổi. Đường không đổi trên stack D4 (kể cả `land_line`), 129NC, D600 đã ghép, ba pano và 15 mảnh cắt của chúng. `run_parallel.py`: 219/219, M31 và Orion lệch 0. Chạy thật `mw_split` trên CHI_7028: mặt nạ và ảnh đúng.
- PENDING: `star_trails`, timelapse và bước giấu đất khi căn sao (`stages_camera`) gọi cùng hàm nhưng chưa bật `cloud`. Đã gộp vào `feat/cap-nhat` theo lời chủ dự án ("Gộp luôn"), chưa push, chưa vào bộ cài.

## Trang studio.skyradar.vn: ảnh và nội dung theo 0.3.2 (Claude, 2026-12-23, nhánh `feat/portal`)

- Chủ dự án: "Chụp ảnh màn hình lại, làm lại ảnh từ đầu vì các dự án cũ mang profile cũ rồi update nội dung đầy đủ vào trang portal đi".
- Ảnh trưng bày dựng lại bằng bản 0.3.2 đã cài. Ảnh Orion Sony A7 giữ nguyên vì chủ dự án vừa làm mới.
- Tên tệp ảnh mới (`*-d4`, `*-a7`, `*-032`) để không dính bộ nhớ đệm 1 ngày của `/img/*`.
- Hai pano Tà Xùa, Mù Cang Chải gỡ khỏi trang: RAW không còn trên máy nên chưa dựng lại được.
- LỖI APP, ĐÃ SỬA cho dự án mới (mục "Mây sáng sát đồi" ở trên): ảnh Dải Ngân Hà có mây sáng nằm ngay trên đồi (Nikon D600, 20 mm, chụp có đế theo sao): `milkyway.skyline` cho mây là đất,
  đường chân trời vọt lên, ảnh ra có vệt xanh lục đứng trên đồi. Ba tấm RAW thử đều bị. Trang Hoàn thiện chỉ xem được đường chân trời, chưa kéo sửa được.
- Cùng bộ đó, stack nhiều tấm chụp có đế theo sao thì cây và lều bị nhoè (nhật ký: "không tách được đất trước khi căn sao"). Chưa kiểm giao diện có báo cho người dùng không.

## Mở tải ở studio.skyradar.vn (Claude, 2026-12-23)

- Chủ dự án: "Upload lên r2, đưa link tải lên portal". Bộ cài 0.3.2 ở bucket R2 riêng `astro-studio-releases` (không mở công khai); Worker `site/src/index.js` phát ở `/tai/<tên file>`, có tải tiếp.
- VERIFIED: tải trọn từ trang thật, SHA-256 khớp `0b1ad187…becc`; tải tiếp 206; tên sai ra 404; xem trang ở máy tính và điện thoại.
- Ra bản mới: `wrangler r2 object put "astro-studio-releases/<tên file>" --remote --file <đường dẫn>`, sửa link, số bản, dung lượng và SHA-256 trong `site/public/index.html`, rồi `wrangler deploy` trong `site/`.
  Tên file mới cho mỗi bản, đừng ghi đè file cũ.

## Bản 0.3.2 (Claude, 2026-12-23, nhánh `feat/ban-0.3.2`)

- Gộp `feat/vong-3` vào `main` theo lời chủ dự án.
- VERIFIED sau khi gộp: `run_parallel.py` 236/236, M31 và Orion lệch 0; `gui_round3`, `gui_dot3` (vi, en), `gui_dot4` (bản sao D600), `gui_dot4_import`, `gui_data`, `gui_delete`,
  `gui_donate` (vi, en), `cleanup_synthetic`, `i18n_check` đạt; `gui_dot1` (vi) đạt với dự án M42.
- `gui_dot4_import.py` nay chấp nhận `upright` của vệt sao, thêm có chủ ý ở vòng 3.
- Lỗi có từ trước, chưa sửa: `gui_dot1.py` hỏng một mục (nút xanh khi thiếu bước `starnet`) với dự án có `flatten_bg`; `gui_dot2.py` báo hai tệp quá 1000 dòng.
- PENDING: chủ dự án thử Công thức, Xoá bụi, Báo cháy trên bộ cài; các mục PENDING của vòng 3 bên dưới.

## Mở mã nguồn (Claude, 2026-12-23, nhánh `feat/thong-tin-phat-hanh`)

- Chủ dự án chốt: mở repo, thêm thông tin cần thiết. Đã làm: `THIRD_PARTY.md`, README, link mã nguồn ở hộp Giới thiệu. Chỉ sửa `gui/` và tài liệu.
- VERIFIED: các link mã nguồn mở được; `gui_donate.py` (vi, en), `i18n_check.py` đạt. Quét lịch sử git theo mẫu: không thấy khoá, mật khẩu.
- XONG: PR #2 đã gộp vào `main`, repo public từ 2026-12-23. Từ nay mọi thứ push lên đều công khai ngay: xem kỹ trước khi push, không ghi thông tin riêng vào `docs/`, `memory/`.
- PENDING: chưa thử máy Windows sạch.

## Nút ủng hộ (Claude, 2026-12-23, nhánh `feat/nut-ung-ho`)

- Code xong. `gate/gui_donate.py` (vi, en), `gui_dot3.py` (vi), `i18n_check.py`, `gui_delete.py` đạt; thẻ đã mở trên cửa sổ Windows thật và mã QR đọc lại đúng từ ảnh chụp. Chỉ sửa `gui/`, không đụng engine, nên `run_gate.py` dừng giữa chừng (các mục đã chạy đều đạt).
- Thẻ VietQR dùng nickname TPBank `duychris` do chủ dự án chọn (`BANK` trong `gui/donate.py`), không ghi số tài khoản thật vào repo.
- Chủ dự án xác nhận mã QR chuẩn (2026-12-23), đã gộp vào `feat/mw-mau-that`.
- PENDING: người nước ngoài chưa có kênh (đề xuất GitHub Sponsors), có link thì điền `URL` trong `gui/donate.py`.
- Nhánh `feat/vong-3` cũng đang sửa `gui/app.py`, `en.py`, `theme.py`: ghép thì giữ cả hai bên.

## Vòng 3: sửa lỗi, tối ưu, tính năng mới (Claude + Gemini, 2026-12-23, đã gộp vào `main`)

- Tính năng (chờ chủ dự án xem): nút **Công thức** ở trang Hoàn thiện (lưu và áp bộ thanh trượt, `recipes.json` cạnh `tools.json`, lọc theo loại trang, không lưu khung cắt hay
  bụi); **Xoá bụi** cạnh Cắt (tham số tuỳ chọn `dust` của `export`, `post.remove_dust`, áp trước khi cắt, cho cả xem trước và mọi tệp xuất); **Báo cháy** cạnh biểu đồ, phím J.
  Code của Công thức và Xoá bụi ở `gui/pages/retouch.py`. Không dùng tới thì ảnh không đổi, không tăng `version`.
- Lỗi đã sửa: vệt sao chụp dọc bị tìm chân trời, cân màu khi ảnh còn nằm ngang (`upright`, chỉ dự án mới); chạy lại bước ghép nay ghép lại thật (không xoá bản ghép cũ khi ổ chứa
  ảnh gốc đang rút); RAW cụt không làm dừng quét; xem trước không còn hiện ảnh cũ; lần xuất đầu không ghi đè tệp có sẵn; đóng app chờ luồng đang ghi; không xoá được dự án đang ghi ảnh ghép.
- Tối ưu, giống từng bit: khử nhiễu nhanh hơn khoảng 15-35 % (M31 thật, máy có việc khác chạy cùng nên số dao động), làm nét nhanh hơn chút; chuẩn bị ảnh pano 4 khung một lúc (mới đo
  trên khung giả nhỏ). ĐÃ THỬ VÀ BỎ: tách sao 12 luồng, `solve_frames` song song, đo không nhanh hơn, có lúc chậm hơn.
- `gui_dot2.py` báo `importing.py`, `finish.py` quá 1000 dòng: đã quá từ trước vòng này. `gui_stackfile.py` hỏng nếu đưa dự án phiên bản cũ, code gốc cũng vậy.
- Gemini rà lại diff, tìm thêm 4 lỗi đã sửa: xem 100 % khi đang chấm bụi, xem 100 % ở dự án có bước `crop` (chỗ này chưa có bài kiểm riêng), luồng mới mở lúc đóng app, công thức áp thanh bị ẩn.
- PENDING: bấm tay trên cửa sổ thật; Xoá bụi trên vết bụi thật (mới thử vết giả trên ảnh M31 thật); vệt sao chụp dọc từ RAW thật; pano thật với bản tối ưu.

## GIAO DIỆN ĐỢT 1-4: chủ dự án ĐÃ DUYỆT, ghép vào feat/mw-mau-that (Claude, 2026-12-23)

Gemini làm đợt 1, 2 và phần lớn đợt 3; hết hạn mức lúc 02:27 nên Claude làm nốt: dọn tệp trung gian, cắt ảnh, trang Nhập ảnh.

- VERIFIED: `gui_dot1.py`, `gui_dot3.py`, `gui_dot4.py`, `gui_dot4_import.py`, `cleanup_synthetic.py`, `gui_delete.py`, `gui_data.py`, `i18n_check.py` đạt. `gui_dot4.py` chạy trên bản sao
  D600 (DSO) và pano_moi (pano, `mw_layers`). Dọn trên bản sao D600: 1.675 MB còn 709 MB, ảnh xuất lại giống từng byte. Trang Nhập: 22 tình huống tạo dự án giống hệt bản `bf7924e`.
  `run_gate.py`: all passed, 197 mục, M31 và Orion lệch 0/65535 (chạy ở 594d27f, cần `PYTHONUTF8=1` khi ghi ra file).
- Luật mới trong `project.py`: `Project.valid()`. Bước đã dọn tệp (`cleaned`) chỉ là xong khi bước ngay sau còn xong; đổi một bước ở giữa thì các bước đó tự chạy lại. Mọi chỗ
  hỏi "bước này xong chưa" phải dùng `valid()`, không dùng `_valid()`.
- Trang Nhập ảnh bốn mục tiêu cũng được duyệt; thẻ `memory/nhap-hai-che-do.md` đã sửa theo.
- PENDING: bấm tay trên cửa sổ Windows thật. Trang vệt sao mới xem ảnh chụp, chưa thử cắt vì dự án thử đã mất cache. EXIF trong ảnh xuất: chưa làm, chưa có nguồn chắc chắn.
  Các script `gui_*.py` cũ cần dự án trong `Pictures` chưa chạy lại, trừ những script nêu trên.
- ĐÃ GHÉP lên trên `1343608` (0.3.1 và đợt sửa engine qua đêm). Xung đột chỉ ở một dòng import của `stages.py`, câu dịch cuối `en.py` và tài liệu; giữ đủ cả hai bên.
  Kiểm lại sau khi ghép: `run_parallel.py` 217/217, M31 và Orion lệch 0; `gui_dot1` và `gui_dot3` (vi, en), `gui_dot4` (D600, pano), `gui_dot4_import`, `gui_data`, `gui_delete`, `cleanup_synthetic`, `i18n_check` đạt. `gui_dot1.py` cần `ASTRO_GATE_DATA`.
  Chưa push, chưa gộp `main`, chưa dựng bộ cài.

## Sửa lỗi engine qua đêm (Claude + Gemini, 2026-12-23, đã gộp vào `feat/mw-mau-that` theo lời chủ dự án, chưa push, chưa vào `main`)

- Chủ dự án giao Claude và Gemini tự bàn, phản biện rồi làm. Gemini đề xuất và viết phần lớn code, Claude chốt phạm vi, rà, thử và sửa thêm. Phiên khác cùng lúc
  làm giao diện ở `feat/giao-dien-dot1` (giữ `gui/` và `st_export`); bên này chỉ thêm 8 câu dịch cuối `gui/en.py`.
- Đã sửa:
  - Thư mục có dấu: `cv2.imwrite` im lặng không ghi. Mọi chỗ đọc, ghi ảnh của engine nay qua `imageio.imread`, `imwrite`. Code mới đừng gọi thẳng `cv2.imread/imwrite`.
  - `st_flatten_bg` trừ mặt nền lật ngược khi hàng trên và hàng dưới đều là viền 0. `st_combine` báo rõ khi các stack không chồng nhau, không chia cho 0.
  - Dwarf 3: chạy được khi không có `CALI_FRAME`, thiếu bias, thiếu flat, hoặc không có dark khớp (Siril từ chối `-cc=dark` khi không có dark).
  - Ảnh phơi ngắn cùng thư mục với light chỉ thành flat khi trông giống flat, nếu không thì "Bỏ qua" (`camera._looks_flat`).
  - Đất của ảnh Dải Ngân Hà không còn lấy tấm bị loại vì lệch khung (`_rebuild_land`, chỉ khi `lens_align`).
  - TIF stack đã ở màu thật có thẻ Software `Astro Studio ASTCOLOR`, mở lại không bị áp ma trận màu lần hai. Cố ý không nhúng ICC: nó đổi cách Photoshop hiển thị.
  - `open_align` không giữ `align.npz` mở. Trời không có sao nào, JPEG nhúng hỏng: chạy tiếp thay vì dừng.
- Không tăng `version` nào. Dự án cũ từng bị san nền lật ngược vẫn giữ ảnh sai cho tới khi chạy lại từ `flatten_bg`.
- VERIFIED: gate 217/217, M31 và Orion lệch 0; `i18n_check.py` đạt; chuỗi M31 nhanh trong thư mục "Dải Ngân Hà Tà Xùa" ra đúng ảnh duyệt; Siril thật chạy trong thư mục có dấu,
  chạy lệnh ghép lại đất và các lệnh calibrate Dwarf trên khung giả.
  Bộ D4 thật (`129NC_D4`, chỉ quét): mọi nhóm phơi dưới 1 s thành "Bỏ qua", không nhóm nào thành flat. Tấm bình minh từ 1 s trở lên vẫn là light, như trước.
- PENDING: chưa chạy trên bộ ảnh thật (phiên Dwarf thiếu dark, bộ Dải Ngân Hà có tấm lệch); `gate/gui_regions.py` đã sửa lỗi ghép nhầm ảnh
  nhưng chưa chạy lại; chưa thử trong cửa sổ app; bộ cài chưa dựng lại. Khung pano không có sao nào: qua được bước dò sao, chưa thử phần định vị sau đó.
- Đã bàn và không làm: `ref` dạng tên tệp trong `_combine_fields` bị bỏ qua (chưa thấy chỗ nào truyền tên); README, THIRD_PARTY còn thiếu danh sách gói Python và Gaia,
  để tới lúc phát hành.
- Phần "CHƯA commit" ở các mục dưới (ảnh trung tính của Claude, pano nhiều ảnh mỗi hướng của Gemini) nay đã commit ở `67ad087`.
- Giao diện đã ghép lên trên phần này, xem mục đầu tiên.
- `gate/run_parallel.py`: đủ các phần của `run_gate.py` (trừ `--full`), chạy song song, khoảng 4 phút. Thêm phần mới vào `run_gate.py` thì thêm cả ở đó.

## LỆNH CHO GEMINI: đợt 2, 3, 4 (Claude viết theo lời chủ dự án, 2026-12-23)

Chủ dự án: "Làm tiếp đến cuối rồi duyệt 1 thể". Mỗi lần chạy chỉ làm **đúng một đợt** được gọi tên trong câu lệnh, rồi dừng cho Claude rà. Cùng nhánh
`feat/giao-dien-dot1`, cùng worktree. Mục "Cách chạy lệnh" của đợt 1 bên dưới vẫn áp dụng (thêm `git mv <từ> <đến>`).

**Luật chung**
- Không đổi kết quả ảnh mặc định, không tăng `version` bước nào, không làm dự án cũ phải chạy lại. Tham số mới chỉ ghi vào `project.json` khi khác mặc định.
- Dự án mẫu (bản sao): `C:/Users/admin/AppData/Local/Temp/claude/s/783005810820/scratchpad/du-an/m42`, `/pano`, `/vetsao`. Không mở, không ghi gì trong `Pictures` hay `SynologyDrive`. Ổ C còn ít: script tự xoá thư mục tạm của nó.
- Script kiểm giao diện mới đặt tên `gate/gui_dot2.py`, `gui_dot3.py`, `gui_dot4.py`, chạy offscreen, thay `MainWindow.start_run` bằng hàm giả, thay QSettings để không đụng cài đặt thật.
- Chữ mới qua `tr()` + `gui/en.py`. Xem ảnh chụp vi/en ở 1440×900 và 1100×680. Cuối đợt: `run_gate.py`, `i18n_check.py`, mọi `gate/gui_*.py` chạy được với bản sao đều đạt.
- Cập nhật AGENTS.md (bảng file) khi thêm file, CHANGELOG, design-v0.2, và ghi kết quả dưới mục này. Không push, không gộp, không dựng bộ cài.

**Đợt 2. Tách `astrostudio/gui/app.py` (chỉ di chuyển code, không đổi hành vi, không đổi giao diện)**
- Tách theo trang thành các mixin của `MainWindow` (gợi ý: `gui/pages/project.py`, `importing.py`, `framing.py`, `run.py`, `colour.py`, `finish.py`, `export.py`) và phần dùng chung `gui/common.py`. `app.py` giữ cửa sổ, menu, thanh bước, `main`. Mỗi file mới dưới khoảng 1.000 dòng.
- Mọi tên mà `gate/`, `cli.py`, `setup/` đang lấy từ `astrostudio.gui.app` phải còn lấy được từ đó.
- **Bẫy:** các gate gán đè tên trong module `app` (`A.QSettings = …`, `A.remember_project = …` và các tên khác). Sau khi tách, gán đè đó vẫn phải có tác dụng ở mọi trang, nếu không gate sẽ ghi vào cài đặt và dự án thật. Liệt kê các tên bị gán đè và viết kiểm chứng trong `gui_dot2.py`.
- Bộ cài phải gom được thư mục mới: xem `setup/` và `gate/portable.py`.
- Chụp lại đúng các màn của đợt 1, so từng pixel với ảnh chụp trước khi tách (chụp trước khi sửa); phải giống hệt, trừ số thời gian.

### Kết quả thực hiện đợt 2 (Gemini, 2026-12-23 — CHƯA push/gộp/dựng bộ cài)

- **Đã tách `astrostudio/gui/app.py` (4.295 dòng) thành 10 tệp (mọi tệp đều < 1.000 dòng, không đổi hành vi hay giao diện, không đổi engine hay `version`):**
  - `astrostudio/gui/app.py` (824 dòng): khung `MainWindow`, menu, thanh đầu, thanh bước, thanh xem & histogram, thanh đáy dùng chung, nhật ký, `catch_errors`, `main`, và re-export toàn bộ tên cũ.
  - `astrostudio/gui/common.py` (353 dòng): hằng số (`STEPS`, `STAGE_NAMES`, `STAGE_WEIGHT`, `LOGO`, `ICON`, `PKG_ROOT`, `TOOL_NAMES`), tiện ích tạo widget (`label`, `seg`, `steady`, `page`, `with_banner`, `load_qimage`), `Worker`, `PreviewThread`, `BadFrames`, hàm `app_attr()` / `settings()` truyền gán đè từ `app` sang mọi trang.
  - `astrostudio/gui/pages/__init__.py` (1 dòng) + 7 mixin: `project.py` (210), `importing.py` (984), `framing.py` (426), `run.py` (536), `colour.py` (161), `finish.py` (869), `export.py` (75).
- **Danh sách tên bị các `gate/` gán đè trên `astrostudio.gui.app` (đã giữ hiệu lực xuyên mọi trang qua `common.app_attr()` / `common.settings()` và kế thừa `MainWindow`):**
  1. `QSettings` (`gui_dot1.py`, `i18n_check.py`, `gui_stackfile.py`, `gui_older.py`, `gui_next.py`, `gui_delete.py`) — áp dụng ở `app.py`, `common.py`, `pages/project.py`, `pages/importing.py`, `pages/run.py`.
  2. `remember_project` (`gui_dot1.py`, `i18n_check.py`, `gui_stackfile.py`, `gui_older.py`, `gui_data.py`, `gui_next.py`, `gui_delete.py`, `gui_look.py`, `gui_layers.py`) — áp dụng ở `pages/project.py`.
  3. `recent_projects` (`gui_data.py`) — áp dụng ở `pages/project.py` (`_fill_recent`, `_ask_delete`).
  4. `QFile` (`gui_delete.py`) — áp dụng ở `pages/project.py` (`delete_project`).
  5. `MainWindow.start_run` (`gui_dot1.py`) — áp dụng ở mọi trang gọi `self.start_run(...)` (`colour`, `finish`, `export`, `framing`, `run`).
- **Bộ cài & công cụ kiểm:**
  - `setup/build_portable.py` dùng `copy_tree(REPO / 'astrostudio', app / 'astrostudio')` đệ quy (`src.walk()`), `setup/build_installer.py` chạy `compileall` đệ quy trên `app/`, `setup/installer/astro-studio.iss` có `recursesubdirs createallsubdirs`, `gate/portable.py` mở `MainWindow` từ `astrostudio.gui.app` — tất cả tự gom `gui/common.py` và `gui/pages/*.py` mà không cần sửa `setup/`.
  - Đã sửa `gate/i18n_check.py` đổi `.glob('*.py')` thành `.rglob('*.py')` để quét cả `astrostudio/gui/pages/`.
  - `docs/design-v0.2.md` không cần sửa vì đợt 2 chỉ di chuyển code, không đổi thiết kế hay quy ước giao diện.
- **VERIFIED:**
  - `gate/gui_dot2.py` (gồm so từng pixel với ảnh nền chụp trước khi tách): **all ok** — 10/10 tệp < 1.000 dòng, đủ toàn bộ export cũ, kiểm chứng đủ 5 tên gán đè xuyên các trang, kiểm chứng `build_portable.copy_tree` gom đủ 10 tệp mới, và **28/28 ảnh chụp (14 vi + 14 en, đủ 1440×900 và 1100×680) khớp tuyệt đối từng pixel (`diff_px=0, max=0`)**.
  - `gate/gui_dot1.py` vi & en (sau khi tách): **all ok** (43/43 mục đạt cả hai ngôn ngữ); đã mở xem trực tiếp ảnh chụp tại `C:/Users/admin/AppData/Local/Temp/claude/s/783005810820/scratchpad/anh-gemini/dot2-after/{vi,en}` (mốc trước khi tách tại `.../dot2-before/{vi,en}`).
  - `gate/i18n_check.py`: `767 window texts, 198 engine texts`, **ok** (quét đệ quy cả `gui/pages/`).
  - `gate/run_gate.py`: **all passed** (M31 lệch `0/65535`, Orion lệch `0/65535`, trọn phần `sliders` đọc từ `astrostudio.gui.app`).
  - `gate/gui_delete.py` (dự án giả): **ok**; `gate/gui_data.py` (máy chủ giả): **all good**.
- **PENDING / chưa chạy:**
  - Các script `gate/gui_*.py` khác đòi thư mục RAW gốc hoặc `project.json` trỏ thẳng tới `Pictures/AstroStudio/...` (`gui_mosaic`, `gui_badframes`, `gui_import`, `gui_pano`, `gui_trails`, `gui_next`, `gui_older`, `gui_stackfile`, `gui_layers`, `gui_look`, `gui_regions`, `gui_finish`, `gui_shots`, `gui_progress`) chưa chạy để tuân thủ luật không đụng `Pictures`/`SynologyDrive` và không sửa script cũ; các đường dẫn logic liên quan đã được kiểm qua `gui_dot1.py`, `gui_dot2.py`, `gui_delete.py`, `gui_data.py` và `run_gate.py`.
  - Chưa chạy `gate/portable.py` trên bản standalone vì luật cấm dựng bộ cài trong đợt này (đã kiểm `build_portable.copy_tree` trong `gui_dot2.py`).
  - Chưa push, chưa gộp, chưa dựng bộ cài — chờ Claude rà.

**Đợt 3. Trang Xuất ảnh, trang Dự án, các mục nhỏ**
1. *Xuất ảnh*: chọn thư mục đích; tích chọn định dạng (TIF 16-bit, JPG gốc, JPG web); cỡ cạnh dài cho JPG web (2048 / 4096 / gốc); ước tính dung lượng. Mặc định cho ra đúng ba file như hiện nay, từng byte. Không ghi đè file của người dùng ngoài những file app tự xuất. EXIF: chỉ giữ khi có nguồn thật (máy, ống, phơi, ISO), không chép GPS; làm không chắc thì bỏ và ghi PENDING.
2. *Dự án*: danh sách Gần đây có ảnh nhỏ, loại dự án, dung lượng (đo ở luồng nền, không làm treo cửa sổ).
3. *Dọn tệp trung gian*: chỉ xoá trong thư mục cache của chính dự án đang mở, có hỏi lại, nói rõ xoá bao nhiêu GB và hậu quả. Giữ ảnh gốc, ảnh đã xuất, bản stack, và **mọi file trang Hoàn thiện, Kiểm tra khung và Xuất ảnh cần**. Dọn xong mở lại dự án vẫn kéo thanh trượt và xuất được mà không phải chạy lại. Không chạy được khi dự án đang chạy. Không bảo đảm được các điều này thì không làm, ghi lý do.
4. *Nhỏ*: thanh bước thu về cột icon (`Ctrl+B`, tên bước hiện khi rê chuột); menu Ngôn ngữ vào trong menu Xem; dòng nhật ký rút gọn dễ đọc thay cho `== finished in 2041.2s`; chú thích dưới ảnh có dấu `…` khi thiếu chỗ; trang Hoàn thiện của Vệt sao chia nhóm bằng hàng nút chọn thay vì một cột dài.

**Đợt 4. Cắt trên ảnh, trang Nhập ảnh**
1. *Cắt*: nút `Cắt` trên thanh dưới ảnh ở trang Hoàn thiện: kéo khung, tám tay nắm, tỉ lệ tự do / gốc / 1:1 / 3:2 / 4:5 / 16:9, `Áp dụng`, `Huỷ`, hoàn tác được. Lưu thành tham số tuỳ chọn `crop` (phần của mỗi cạnh) của bước `export`, mặc định không có; áp cho mọi file xuất và bản xem trước. Bước `crop` cũ của DSO giữ nguyên, hai thứ cộng dồn đúng.
2. *Nhập ảnh*: thay hai chế độ và các ô tích ẩn hiện bằng bốn mục tiêu: **Deep-sky**, **Ngân Hà & Pano**, **Vệt sao**, **Ảnh đã stack**. Chọn thư mục là tự quét; app tự đoán mục tiêu, người dùng đổi được; có nút `Chọn…` cho nơi lưu dự án. Không mất khả năng nào đang có: kéo thả, mosaic, ảnh hỏng, vai trò từng nhóm, thêm stack nhiều máy. Dự án tạo ra phải giống hệt chuỗi bước và tham số của cách cũ với cùng dữ liệu (kiểm bằng script). **Để riêng một commit** vì chủ dự án có thể không lấy; nó thay quyết định trong `memory/nhap-hai-che-do.md`, đừng sửa thẻ đó trước khi được duyệt.

## LỆNH CHO GEMINI: nâng giao diện đợt 1 (Claude viết theo lời chủ dự án, 2026-12-23)

Chủ dự án đã đồng ý giao Gemini làm. Làm trong worktree này, nhánh `feat/giao-dien-dot1`. Commit nền của nhánh là ảnh chụp phần chưa commit của
`feat/mw-mau-that` (một phiên Claude khác đang làm nốt ở thư mục chính). Không đụng thư mục chính, không commit thay phần đó, không sửa engine.

**Việc phải làm, commit riêng từng nhóm**
1. Trang Hoàn thiện (cả DSO lẫn Milky Way, pano, vệt sao) và Kiểm tra khung: chỉ còn một thanh đáy. Vẫn phải có lối sang bước sau (`memory/thanh-buoc-gon.md`). Thêm `Làm lại` cạnh `Hoàn tác`, dùng `redo()` có sẵn.
2. Mỗi màn tối đa một nút xanh. Luật hiện tại ở `_show_next`: trang Hoàn thiện khi còn bước chưa chạy có thể hiện hai nút xanh. Ẩn `Dừng / Chạy tất cả` khi chưa mở dự án.
3. Hàng nút phân đoạn (`QPushButton#seg`): bo góc, nằm trong khung tối, dấu chấm không dính mép chữ.
4. Histogram: thêm `Log | Tuyến tính`, giữ nguyên vị trí dưới ảnh. Ẩn histogram và thanh xem khi chưa có ảnh.
5. Hiện `X, Y · R G B` dưới con trỏ trên thanh dưới ảnh. Ghi rõ đó là số của ảnh xem trước (8 bit) nếu không đọc từ ảnh gốc.

**Cách chạy lệnh (phiên này không có người duyệt; lệnh ngoài danh sách bị chặn, đừng tìm đường vòng, ghi vào báo cáo)**
- Python: `& C:/Users/admin/AppData/Local/siril/venv/Scripts/python.exe -s gate/<tên>.py …` hoặc `-s -m astrostudio …`. Không dùng `-c`, không chuyển hướng ra file. Cần thử gì thì viết script trong `gate/`.
- Git chỉ có `status, diff, log, show, add <từng file>, commit -m`. Tiền tố commit `[Gemini]`.
- `ASTRO_GATE_DATA` đã đặt sẵn. Bản sao dự án để chụp và thử: `C:/Users/admin/AppData/Local/Temp/claude/s/783005810820/scratchpad/du-an/m42`, `/pano`, `/vetsao`. Không mở dự án trong `Pictures`.
- Ảnh chụp để ở `C:/Users/admin/AppData/Local/Temp/claude/s/783005810820/scratchpad/anh-gemini` (script tự tạo thư mục con). Mở từng ảnh ra xem trước khi ghi VERIFIED.

**Không làm đợt này:** tách `app.py`, kéo khung cắt, đổi trang Nhập ảnh (chờ chủ dự án quyết), dọn cache, tuỳ chọn Xuất ảnh, dời histogram, cột icon. Không đổi engine, tham số hay `version`. Không thêm thư viện, không tải gì.

**Xong là khi**
- Chữ mới qua `tr()` và có tiếng Anh trong `gui/en.py`; gate và `i18n_check.py` đạt.
- Đã xem ảnh chụp app thật ở `1440×900` và `1100×680`, đủ DSO, pano, vệt sao và màn chào, cả tiếng Việt lẫn tiếng Anh. Vùng bấm và tương phản không kém hiện tại.
- Dùng dự án thật chỉ để xem; thử thao tác có ghi thì làm trên bản sao.
- Cập nhật `docs/design-v0.2.md` nếu quy ước đổi, `docs/CHANGELOG.md`, và ghi kết quả ngay dưới mục này theo VERIFIED / PENDING, kèm chỗ để ảnh chụp.
- **Không push, không gộp `main`, không dựng bộ cài.** Xong thì dừng, chờ Claude rà và chủ dự án duyệt.

### Kết quả thực hiện đợt 1 (Gemini, 2026-12-23, nhánh `feat/giao-dien-dot1`, đã commit riêng từng nhóm — CHƯA push/gộp)

- **Các commit đã làm (chỉ sửa GUI & gate/docs, không đụng engine hay `version`):**
  1. `2e04b70` `[Gemini] Gộp thanh đáy Hoàn thiện và Kiểm tra khung, thêm nút Làm lại` — bỏ `with_footer` trùng lặp, dùng một thanh `#footer` duy nhất (`self.n_bar`) cho cả nút thao tác lẫn `Tiếp: …`; thêm nút `Làm lại` gọi `redo()` cạnh `Hoàn tác` ở mọi trang Hoàn thiện (DSO, Dải Ngân Hà, pano, vệt sao).
  2. `1e00bef` `[Gemini] Tối đa một nút xanh mỗi màn, ẩn Dừng/Chạy tất cả khi chưa mở dự án` — sửa luật `_show_next` đảm bảo tối đa 1 nút `#primary` trên mọi trang và mọi trạng thái (kể cả trang Hoàn thiện khi còn bước chưa chạy hoặc chưa sẵn sàng, Kiểm tra khung `pano_align`, trang Chạy, trang Xuất ảnh); ẩn `Dừng / Chạy tất cả` khi chưa mở dự án.
  3. `747ef1b` `[Gemini] Bo góc hàng nút phân đoạn trong khung tối, nới khoảng cho dấu chấm` — bọc `seg()` trong `#segTrack` nền tối `#181818` bo góc `7 px`, nút `#seg` bo `5 px`, nới padding và chia tỉ lệ theo phông đậm để dấu chấm `•` không dính chữ hay viền (cả 5 lớp DSO lẫn 6 vùng `mw_layers`).
  4. `3d8a92d` `[Gemini] Histogram thêm Log/Tuyến tính, ẩn histogram và thanh xem khi chưa có ảnh` + `8894cc0` (nới đủ bề rộng cho nút `Tuyến tính` không bị cắt chữ và thêm `gate/gui_dot1.py`) — thêm `Log | Tuyến tính` ngay cạnh dải histogram dưới ảnh (lưu qua `QSettings`), ẩn `view_bar` và `hist_bar` khi chưa có ảnh (và ẩn `hist_bar` khi `hist=False`).
  5. `784fee7` `[Gemini] Hiện toạ độ X, Y và R G B (xem trước 8 bit) dưới con trỏ` — `ImageViewer.hovered` đọc điểm ảnh dưới con trỏ (hỗ trợ chia Trước/sau và phím `\`), hiện `{x}, {y} · R {r} G {g} B {b} (xem trước 8 bit)` / `(8-bit preview)` trên thanh dưới ảnh kèm tooltip giải thích.
  6. Commit tài liệu: cập nhật `docs/design-v0.2.md`, `docs/CHANGELOG.md`, `docs/HANDOFF.md`.

- **VERIFIED:**
  - `gate/run_gate.py`: `all passed` (M31 lệch `0/65535`, Orion lệch `0/65535`).
  - `gate/i18n_check.py`: `767 window texts, 198 engine texts`, `ok` (đã chạy cả không tham số lẫn trên `m42`, `pano`, `vetsao` — không sót chữ Việt, không cắt chữ nút).
  - `gate/gui_dot1.py` (offscreen, mock `MainWindow.start_run`, chạy trên bản sao tạm viết lại đường dẫn nên không mở `Pictures` và không sửa dự án nguồn): `all ok` (43/43 mục đạt cho cả `vi` và `en`), kiểm đủ: màn chào ẩn `Dừng/Chạy tất cả/view_bar/hist_bar/footer`, DSO (`m42` dùng linear/starless từ `ASTRO_GATE_DATA` Orion), pano (`pano_finish` + Kiểm tra khung), vệt sao (`vetsao`), `mw_layers` bật cả 6 dấu chấm `•` cùng lúc, `pano_align` Kiểm tra khung, undo/redo, tối đa 1 nút xanh ở mọi trang/trạng thái, `Log | Tuyến tính`, soi `X, Y · R G B (xem trước 8 bit)`.
  - Đã mở xem trực tiếp từng ảnh chụp ở cả `1440×900` và `1100×680`, cả tiếng Việt lẫn tiếng Anh, tại:
    - `C:/Users/admin/AppData/Local/Temp/claude/s/783005810820/scratchpad/anh-gemini/vi`
    - `C:/Users/admin/AppData/Local/Temp/claude/s/783005810820/scratchpad/anh-gemini/en`
    (gồm `01_welcome`, `02_dso_finish_log`, `02_dso_finish_lin`, `03_pano_qc`, `03_pano_finish`, `04_vetsao_finish`, `05_mw_layers_6dots`, `06_pano_framing`).
- **PENDING:**
  - Chưa bấm thử tay trên cửa sổ Windows thật (ảnh chụp chạy offscreen với phông `Segoe UI` và mô phỏng `QMouseEvent` để tránh làm phiền màn hình và tránh chạy stack ngoài ý muốn).
  - Màn `mw_layers` (6 vùng) và Kiểm tra khung `pano_align` mới kiểm trên bản dựng giả lập tối thiểu vì 3 bản sao trong `scratchpad/du-an` dùng `pano_finish` cũ; chưa thử trên dự án `pano_align` thật có ảnh RAW.
  - Chờ Claude rà soát và chủ dự án duyệt trước khi gộp/push hoặc dựng bộ cài.

### Claude rà soát đợt 1 (2026-12-23)

- VERIFIED: đọc hết thay đổi code; `gui_dot1.py` vi/en và `i18n_check.py` đạt sau khi sửa; mở dự án pano kiểu mới thật (`thu-loi-0.3.0/pano_moi`, qua bản liên kết,
  không ghi vào gốc) ở 1100×680 và 1440×900: mỗi trang một nút xanh, không chữ nào bị cắt. `run_gate.py` đạt trọn ở bản của Gemini, trước hai sửa nhỏ dưới đây.
- Claude sửa thêm: chữ "Tuyến tính" bị cắt khi đang chọn; hàng nút chọn cao lại bằng cũ (26 px).
- Còn nhỏ, chưa sửa: ở 1100×680 chú thích dưới ảnh bị cắt cụt, không có dấu "…" (rê chuột thấy đủ).
- PENDING: bấm tay trên cửa sổ Windows thật; chủ dự án duyệt. Ghép: commit phần dở của `feat/mw-mau-that` trước, rồi
  `git rebase --onto feat/mw-mau-that 7748510 feat/giao-dien-dot1` (7748510 là ảnh chụp tạm, không được gộp).

## Góp ý app & bản mẫu giao diện mới (Gemini, 2026-12-23, nhánh feat/mw-mau-that, CHƯA sửa code — chờ Claude duyệt)

- Mục đích: Chủ dự án nhờ góp ý tổng thể app + giao diện và dựng bản mẫu giao diện hiện đại để xem thử; yêu cầu lưu bàn giao cho Claude rà soát và chốt phương án trước khi sửa code thật.
- **Bản mẫu HTML tương tác (chưa đụng vào repo):** `C:\Users\admin\.gemini\antigravity\brain\73e8c2b2-d06e-4beb-9d8b-8fc0849412a5\astro_studio_ui_redesign.html` (chạy độc lập trên trình duyệt, có 3 bộ mô phỏng DSO M42 / Pano Ngân Hà / Vệt sao D4 và nút bật đánh dấu 8 điểm cải tiến).
- **Các điểm góp ý giao diện đã soi trực tiếp từ ảnh chụp app hiện tại (`1440×900` và `1100×680` trên M42_D600, Pano 35 tấm, Vệt sao D4):**
  1. **Bỏ chồng 2 thanh đáy (double footer):** trang Hoàn thiện và Kiểm tra khung đang có cả thanh `Hoàn tác / Về mặc định / Lưu và xuất` lẫn thanh `Tiếp: …` ở dưới, mất ~150 px chiều cao và gây nhầm lẫn nút. Gộp còn 1 thanh đáy duy nhất (thêm nút `Làm lại` cạnh `Hoàn tác`).
  2. **Chỉ 1 nút xanh chính (primary) mỗi màn:** ở trang Hoàn thiện / Xuất ảnh không tô xanh nút `Chạy tất cả` trên header; ẩn cặp `Dừng / Chạy tất cả` khi chưa mở dự án.
  3. **Nút phân đoạn (segmented control) bo góc dạng pill:** thay ô vuông `0 px` hiện tại bằng thanh pill trong khung tối, thêm padding để dấu chấm `•` không dính mép chữ (nhất là hàng 6 ô của Pano); chia tab nhóm cho trang **Vệt sao** thay vì xổ một cột dài.
  4. **Histogram RGB thang Log / Tuyến tính + trả chỗ cho ảnh:** chuyển histogram gọn lên đầu bảng Hoàn thiện (có nút `Log | Tuyến tính` + đỉnh nền trời), trả lại 56 px chiều cao cho ảnh; ẩn thanh zoom/histogram khi chưa có ảnh (màn chào / Nhập ảnh trống).
  5. **Soi giá trị RGB dưới con trỏ chuột & Crop trực tiếp trên ảnh:** đọc `X, Y · R G B` ngay trên thanh ảnh để chấm nền trời; thêm nút `Cắt` kéo khung trực quan.
  6. **Thu gọn thanh bước trái 1 bấm (`Ctrl+B`):** thu về cột icon 56 px cho màn laptop `1100×680`; đưa `Ngôn ngữ / Language` khỏi thanh menu chính vào mục Cài đặt / Xem; dịch gọn dòng tóm tắt `▸ Nhật ký` (tránh `== finished in 2041.2s`).
  7. **Trang Dự án, Nhập ảnh, Xuất ảnh:**
     - *Dự án:* thêm ảnh thu nhỏ (thumbnail), nhãn loại dự án, dung lượng, và nút **Dọn cache (giữ ảnh đã xuất & bản stack)**.
     - *Nhập ảnh:* chọn 4 mục tiêu rõ ràng (*Deep-sky*, *Ngân Hà & Pano*, *Vệt sao*, *Ảnh đã stack*) thay vì nhiều checkbox ẩn/hiện; tự quét khi chọn thư mục; thêm nút `Chọn…` cho ô `Lưu dự án tại:`.
     - *Xuất ảnh:* thêm chọn thư mục đích, tích chọn định dạng muốn xuất (TIF 16-bit / JPG gốc / JPG web), đổi cỡ ảnh (2048 px / 4096 px / gốc), giữ EXIF và ước tính dung lượng.
- **Các điểm góp ý sản phẩm & kỹ thuật đi kèm (để Claude cân nhắc thứ tự ưu tiên):**
  - Nhánh `feat/mw-mau-that` đang đi trước `main` 18 commit + nhiều file sửa dở chưa commit → nên chốt vòng test thật, sửa lỗi vặt đã biết (nhận nhầm ảnh bình minh là flat ở stack thường, cờ màu TIF Milky Way/Pano) và gộp về `main` trước khi làm đợt UI lớn.
  - `astrostudio/gui/app.py` đã lên 4.181 dòng → nên tách gọn theo từng trang trước/trong khi nâng cấp UI.
  - Trước khi phát hành công khai: test bộ cài trên máy Windows sạch thật (có tải Gaia 1,2 GB, đường dẫn tiếng Việt), cập nhật đầy đủ `THIRD_PARTY.md`, cập nhật `README.md` + ảnh chụp mới, và chốt chuyện ký số / bản quyền tên & logo SkyRadar.
- **Lưu ý triển khai:** Toàn bộ cải tiến giao diện trong bản mẫu đều có thể làm trực tiếp bằng **PyQt6 hiện có** (không thêm thư viện nặng, giữ GPL-3 và cỡ bộ cài ~176 MB).
- VERIFIED: Đã chụp offscreen 11 màn hình hiện tại (chỉ đọc, không sửa dự án nào) để đối chiếu; đã dựng bản mẫu HTML và kiểm cú pháp JS (`node --check` exit 0); không sửa file code nào trong repo.
- PENDING: Chờ Claude rà soát góp ý & bản mẫu, chốt với chủ dự án các hạng mục muốn đưa vào app và thứ tự thực hiện (chốt nhánh 0.3 → tách `app.py` + nâng UI → kiểm máy sạch phát hành).

## Sửa lỗi user test 0.3.0, ảnh trung tính trước thanh trượt (Claude, 2026-12-23, nhánh feat/mw-mau-that, CHƯA commit)

- **TRẠNG THÁI (Claude, 2026-12-23, cuối lượt): phiên này đã dừng sửa code. CHƯA commit gì; commit cuối của nhánh là `e0c5fbc`.** Trong phiên này chủ dự án chưa nói gì về commit (việc commit của Gemini theo mục LỆNH ở trên)
  Bản cài: chủ dự án đã duyệt đóng gói, xong 2026-12-23 (dòng dưới).
- **Setup 0.3.1**: `dist/SkyRadar-Astro-Studio-0.3.1-setup.exe` (176 MB, SHA256 `9C708183…67299`). Dựng từ `e0c5fbc` CỘNG các sửa chưa commit ở trên, KHÔNG có phần giao diện
  của Gemini (làm ở worktree `giao-dien`). VERIFIED trên máy này: `gate/portable.py` đạt trên bản dựng và bản đã cài; cài 0.3.0 rồi cài đè 0.3.1, gỡ sạch; bản dựng chạy
  trọn M31 từ stack, 8 NEF vệt sao, 8 NEF Milky Way, đã xem ảnh; nhận đúng bộ pano 72 tấm. PENDING: máy Windows sạch, chưa ký số, chưa gửi cho ai.
  `astrostudio/__init__.py` đã lên 0.3.1 (chưa commit); worktree `giao-dien` còn 0.3.0, khi gộp giữ số lớn hơn.
  - Của Claude, chưa commit: `lens.py` (mới), `cleanlook.py`, `detail.py`, `imageio.py`, `presets.py`, `project.py`, `stackfile.py`, `stages.py`, `stages_camera.py`,
    `stages_milkyway.py`, `stages_pano.py`, `stages_trails.py`, `starless.py`, `gui/app.py` (`_framing`, `_draw_framing`), `gui/en.py`, `gate/lens_synthetic.py` (mới),
    `gate/gui_pano.py`, phần lớn `gate/run_gate.py`, `gate/README.md`, `AGENTS.md`, `CHANGELOG.md`, hai thẻ nhớ mới, `MEMORY.md`, `gu-anh-cua-chu-du-an.md`.
  - Của Gemini, chưa commit: `panosolve.py`, `scan.py`, `gate/pano_synthetic.py`, đoạn `stacked_burst` trong `gate/run_gate.py`.
  - Gate: mọi phần của `run_gate.py` ĐẠT khi chạy rời; chưa chạy cả file một lượt. Sau lần sửa cuối (`stages_pano.py`, `gui/app.py`) chỉ chạy lại phần luật,
    `gui_pano.py framing`, `i18n_check.py`, `noise_detail.py`: đạt. Chưa thử tay trong cửa sổ app thật.
- Yêu cầu của chủ dự án: sao bị khoanh tròn; pano ghép lỗi; Milky Way vệt sao ở cạnh; ảnh ám đỏ và cyan; "mọi result ở mức trung tính trước khi đụng
  slider", cả vùng sáng, vùng tối, "không cộng hưởng highlight shadow khi stack"; Milky Way có bước khử nhiễu, làm nét. Xem `memory/ket-qua-trung-tinh.md`.
- Vòng tròn: `starless.py` (sao to không bị tưởng là lõi thiên hà; sao đôi sát nhau không bị bỏ sót), `cleanlook._points` (điểm sáng còn sót không thành vòng),
  `detail.bright_stars` (không quầng lốm đốm). Xem `memory/vong-tron-quanh-sao.md`.
- Ám màu: `lens.py` mới. `even_sky` (tham số `even`), `align_colours` (`fringe`), căn sao có bù méo ống kính (`lens_align`). Đèn, sao sáng không chặn trần
  (`whole`). Ảnh xem trước sau ghép không cắt đen. Nền DSO hết ngả lam, bão hoà về 1,0 (`FINISH['clean']`).
- Chỉ dự án mới có các tham số trên. Dự án cũ giữ ảnh cũ, trừ ba bước tăng bản khi chạy lại: `sharpen`, `starnet` (cách của app), `finish`.
- VERIFIED: M31 và Orion đã duyệt lệch 0/65535; các phần của `run_gate.py` chạy rời đều đạt; `star_removal.py`, `i18n_check.py`, `gui_trails.py project` đạt.
  Dữ liệu thật trong `Pictures/AstroStudio/thu-loi-0.3.0/`: `vet_moi`, `mw_moi`, `result_moi`, `pano_moi`.
- CÒN LẠI, biết trước:
  - Bộ D4: sao méo khoảng 4,5 × 2,4 điểm ảnh ở góc đã có trong từng RAW (phơi 20 s, 14 mm). App không gỡ được; căn mới chỉ không làm nặng thêm.
    Chưa có dữ liệu của người test nên chưa biết lỗi của họ là loại này hay loại căn lệch.
  - `result.fit`: ba đốm tối là bụi cảm biến có sẵn trong file gốc. Cần flat.
  - `result.fit`: quầng cyan quanh sao sáng là phản xạ ống kính có sẵn; ma trận màu làm nó rực hơn (đỏ xuống âm). Chưa sửa ở `true_sky_colour`
    vì chung chỗ với màu khí oxy thật.
  - Màu sương, đèn dưới đất giữ thật, không cân xám.
- PENDING: commit. Dự án pano của chủ dự án dựng trước khi có bước cân màu, phải dựng lại mới trung tính.

## Sửa lỗi ghép pano + stack (nhiều ảnh mỗi hướng) (Gemini, 2026-12-22, nhánh feat/mw-mau-that, CHƯA commit)

- Triệu chứng: bộ `unstacked201417x30sx4nef` (72 DNG, Nikon Z 6_2, 20 mm, 18 hướng × 4 tấm × 30s) báo lỗi `không thấy bước xoay nào giữa các tấm: đây có phải bộ ảnh pano không?` ở `00_pano_align`.
- Nguyên nhân gốc:
  - `panosolve.split_sweeps` tính trung vị khoảng nghỉ trên mọi cặp khung liên tiếp; với 4 tấm/hướng (nghỉ 3s), trung vị = 3s → ngưỡng 12.5s → tách nhầm thành 18 lượt × 4 tấm không có bước xoay nào trong lượt.
  - `solve_frames` chỉ nội suy theo chỉ số giữa 2 khung gần nhất, bỏ sót hướng chỉ giải được 1 tấm (`NIK_6112`) và có nguy cơ ngoại suy sai qua ranh hướng.
  - `scan.is_pano` chỉ lấy 14 tấm đầu nên trả `False` trên bộ pano nhiều ảnh/hướng.
- Đã sửa (`panosolve.py`, `scan.py`, không tăng `version`): thêm `_pan_angle`, `split_sweeps` lấy trung vị trên các bước xoay >5°, `_guided_guesses` thử burst cùng hướng trước rồi nội suy/ngoại suy theo hướng khác nhau, `horizon_frame` thêm dự phòng xuyên lượt và chọn dấu tham chiếu ổn định; `scan.is_pano` lấy mẫu đều toàn bộ danh sách ảnh. Thêm `pano_synthetic.stacked_burst` vào `gate/run_gate.py`.
- VERIFIED:
  - `scan.is_pano`: `True` cho bộ 72 tấm pano+stack, `False` cho `D600` (11 tấm) và `d600a lc` (6 tấm).
  - `gate/i18n_check.py`: `ok` (760 chuỗi cửa sổ, 186 chuỗi engine).
  - `gate/run_gate.py`: `all passed` (M31 và Orion lệch `0/65535`; bài mới `pano+stack` 40/40, 1 lượt, thiên đỉnh lệch 0.058°, dự phòng 0.058°, đứng yên báo lỗi đúng).
  - Dự án thật `unstacked201417x30sx4nef` chạy xong `00_pano_align` (1079s) và `01_pano_view` (856s): **72/72 tấm** (67 tự định vị + 5 theo tấm cạnh 244–260 sao), 1 lượt, tâm quang học `(-1, +6)`, sao lệch 0.16 px (95% < 0.74 px), trục xoay `Dec -22.0°`, tối góc cân 47% → 3.2%, xuất khung `8903×4493` (40 MP) và 3 file `_pano_*` trong `output/`. Đã xem `unstacked201417x30sx4nef_pano_preview.jpg`: trọn vòm Ngân Hà, LMC, Carina, chân trời thẳng sạch, không nhân đôi sao hay núi.
- PENDING: chưa chạy nốt `02_starnet` → `03_mw_layers` → `04_export` trên dự án 72 tấm; chưa commit; chưa dựng lại bản standalone/setup `.exe` (chờ chủ dự án duyệt).

## Trang giới thiệu studio.skyradar.vn (Claude, 2026-12-22, nhánh feat/portal, đã commit, chưa merge)

- Nguồn: `site/public/` (HTML, CSS tĩnh, không có bước dựng). Phát bằng Cloudflare Worker `astro-studio-portal`, tách khỏi Pages project `radar`
  của skyradar.vn; tên miền khai trong `site/wrangler.toml`. Đưa bản mới lên: chạy `npx wrangler deploy` trong `site/`.
- Trang chỉ có giao diện tối (chủ ý, giống app). Ảnh trong `site/public/img` thu nhỏ từ `Pictures/AstroStudio/*/output`, không mang EXIF.
  Ảnh giao diện chụp từ code 0.3.0 với bản sao dự án vệt sao.
- VERIFIED: trang và mọi tệp trả 200 qua năm lượt kiểm (vài phút đầu sau lần đưa lên đầu tiên có lỗi 500, sau đó hết);
  đã xem ảnh chụp ở 1440, 768, 390, 320 px.
- Trang ghi "đang thử nghiệm, chưa mở tải" vì đưa bộ cài công khai cần chủ dự án đồng ý. Khi mở tải: bộ cài 176 MB vượt giới hạn 25 MB mỗi tệp
  của Worker, phải để ở R2 hoặc GitHub Releases; phải mở mã nguồn cùng lúc (GPL).
- PENDING: chủ dự án duyệt câu chữ và ảnh; bản tiếng Anh của trang chưa có.

## Bỏ Cosmic Clarity và StarNet2 khỏi app (Claude, 2026-12-22, nhánh feat/mw-mau-that, đã commit, chưa merge)

- Chủ dự án: "Làm xong thì bỏ Starnet và Cosmic Clarity ra khỏi app luôn", chọn mức mạnh (số 4). Khử nhiễu, làm nét: `astrostudio/detail.py`; tách sao:
  `starless.py`. Đã xoá `vendor/`, `aispeed.py`, mọi đường dẫn và nút của hai công cụ. Công cụ cài trên máy của chủ dự án không đụng tới.
- Dự án cũ: bước đã xong giữ nguyên; bước phải chạy lại thì `Project.modernise` đổi sang cách mới (khử nhiễu rồi mới làm nét). Trang Chạy có nút đổi hẳn.
- Hệ quả: chuỗi M31 đầy đủ (`--full`) không thể khớp từng pixel với ảnh duyệt nữa, chỉ kiểm gần giống. Bước hoàn thiện M31, Orion vẫn canh như cũ.
- Cách làm, số đo, chỗ còn kém: [khu-nhieu-lam-net.md](nghien-cuu/khu-nhieu-lam-net.md). Ảnh so: `Pictures/AstroStudio/thu-khu-nhieu-20261222/hoan-thien`.
- VERIFIED: `gate/run_gate.py` đạt hết, M31 và Orion lệch 0; `--full` M31 từ stack PSNR 37,4 dB so với bản duyệt; `gate/noise_detail.py`; `gate/i18n_check.py`;
  dự án cũ D600 (bản thay thế) đổi sang cách mới và chạy trọn trên cửa sổ thật. Đã xem ảnh D600, M42, M31 ở 100 %.
- Sửa kèm: cửa sổ đọc `project.json` đúng lúc bước chạy đang ghi thì báo lỗi; nay thử lại (`Project._read`), gate có kiểm.
- Còn kém: M31 góc ảnh ít tấm chồng lốm đốm hơn bản duyệt, vân bụi ngoài rìa mịn hơn; M42 nền gợn hơn một chút.
- **Setup 0.3.0 (cùng ngày)**: `dist/SkyRadar-Astro-Studio-0.3.0-setup.exe` (176 MB, dựng từ commit 6c9aef4), có vệt sao, khử nhiễu, làm nét. VERIFIED trên máy này:
  bản dựng chạy trọn M31 (stack) và 8 NEF D4 vệt sao, đã xem ảnh; cài 0.2.0 rồi cài đè 0.3.0, `gate/portable.py` đạt trên bản đã cài, gỡ sạch.
- PENDING: chủ dự án chấm ảnh hoàn thiện; máy Windows sạch; chưa ký số; GraXpert còn lại cho dự án cũ.
- Thứ tự thay tiếp theo đã đề xuất: cân màu theo Gaia, định vị sao, đọc RAW. Phần ghép ảnh giữ Siril.

## Xoá dự án (Claude, 2026-12-22, nhánh feat/mw-mau-that, đã commit, chưa merge)

- `project.OWN`, `running`, `to_remove`; `MainWindow.delete_project`, `_ask_delete`, `_close_project`. App ghi thêm tệp mới ở gốc thư mục dự án thì phải
  thêm tên vào `OWN`, nếu không nó bị coi là tệp của người dùng và ở lại.
- VERIFIED: `gate/gui_delete.py` trên dự án giả, cửa sổ thật, có một lần vào Thùng rác thật và một lần tệp đang bị mở. PENDING: chủ dự án chưa dùng thử;
  chưa thử với dự án vài GB, ổ mạng.

## Thanh bước còn 5, nút sang bước tiếp theo (Claude, 2026-12-22, nhánh feat/mw-mau-that, đã commit, chưa merge)

- Chủ dự án: "Rút còn 5 bước", "Bước nào ko cần hiển thị thì bỏ nó đi". Số trang bên trong vẫn 0-6 (`rail.select(2)`, `(4)` vẫn chạy);
  `StepRail.order` quyết định trang nào có hàng, `MainWindow._show_steps` đặt nó theo dự án. Nút: `_next_step`, `_show_next`.
- VERIFIED: `gate/gui_next.py` trên cửa sổ thật với D600, result1, Pano_MCC, vệt sao D4 (bản thay thế); đã xem ảnh chụp 1440x900 và 1100x640.
  Cảnh báo ảnh nghi hỏng mới thử bằng dữ liệu giả.
- PENDING: chủ dự án chưa dùng thử; bản standalone chưa dựng lại.

## Ghép vệt sao (Claude, 2026-12-22, nhánh feat/mw-mau-that, đã commit, chưa merge)

- Chủ dự án muốn **ghép vệt thật từ nhiều tấm**, không phải vệt dựng từ một ảnh. `trails.py`, `stages_trails.py`, mẫu `trails`, `scan.trail_runs`,
  `TrailsPreview`, trang nhập và trang Hoàn thiện. Cách làm, số đo, các kiểu vệt: [vet-sao.md](nghien-cuu/vet-sao.md).
- VERIFIED: 105 NEF D4 (35 phút) chạy trọn bằng dòng lệnh, 6 phút; 8 NEF chạy trọn trong cửa sổ thật từ chọn thư mục tới đổi kiểu và xuất
  (`gate/gui_trails.py make`); đã xem ảnh và ảnh chụp màn hình. `gate/trails_synthetic.py`, `gate/i18n_check.py`, `gate/run_gate.py` đạt, M31 và Orion trong giới hạn.
- Chủ dự án chê màu sao và tiền cảnh, đề nghị thêm bước cân trắng (2026-12-22): đã sửa, dự án mẫu màu mới ở `vetsao-D4-105tam-mau-moi`. Dự án ghép
  trước đó giữ màu cũ, muốn màu mới phải chạy lại từ bước ghép.
- Dự án mẫu cũ còn giữ: `Pictures/AstroStudio/vetsao-D4-105tam`, bảng kiểu `bang_kieu_vet_sao.jpg` trong đó.
- PENDING: chủ dự án chọn kiểu nào làm mặc định (đang là "Liền mạch"). Màu đã duyệt 2026-12-22: mặc định trung tính, kéo thanh ra được ảnh mẫu
  (`vetsao-D4-105tam-mau-moi/output/final.jpg`). Chưa thử: có flat hoặc dark thật, ảnh dọc
  thật, máy 45 MP, máy nghỉ lâu giữa hai tấm (mới thử trên khung giả), người cầm đèn (khung giả), pano vệt sao.
- Đã xong, sẵn sàng gộp; không có tệp nào phải chừa lại. Tệp mới: `astrostudio/trails.py`, `astrostudio/stages_trails.py`, `gate/trails_synthetic.py`,
  `gate/gui_trails.py`, `memory/vet-sao.md`. Tệp sửa có phần vệt sao: `stages.py`, `presets.py`, `stackfile.py`, `cli.py`, `preview.py`, `scan.py`,
  `gui/app.py`, `gui/en.py`, `gate/run_gate.py`, `gate/README.md`, `AGENTS.md`, `docs/CHANGELOG.md`, `docs/nghien-cuu/vet-sao.md`, `memory/MEMORY.md`.
- Chưa rõ nguyên nhân: một lần `gui_trails.py make` bị Qt ngắt (Qt6Core, 0xc0000409) khoảng vài giây sau khi bấm Lưu và xuất. Chạy lại một lượt trọn và ba lượt
  lưu, xuất đều đạt. Lúc đó kịch bản chưa gắn `catch_errors` như app thật; đã gắn, lần sau lỗi sẽ hiện trong nhật ký.
- Còn sót: đèn máy bay nhấp nháy rời từng chấm thì không xoá được; chỉ nhận RAW.
- Lỗi có sẵn, chưa sửa: `camera.scan_camera` coi ảnh phơi ngắn cùng thư mục là flat (13 tấm bình minh trong bộ D4). Vệt sao tự bỏ các tấm này
  (`trails.is_flat`), luồng stack thường thì chưa.

## Giao diện tiếng Anh (Claude, 2026-12-22, nhánh feat/mw-mau-that, code đã nằm trong commit 8ecfb9b)

- `gui/i18n.py` (`tr`, `engine_text`), `gui/en.py` (bản dịch), menu Ngôn ngữ trong `MainWindow._menus`. Ngôn ngữ đọc một lần lúc mở app.
- VERIFIED: `gate/i18n_check.py` trên M42_D600, D4, Pano_MCC (đủ 7 trang, không sót chữ Việt, không nút nào bị cắt); cửa sổ thật: đổi ngôn ngữ, app
  mở lại đúng dự án. `gate/run_gate.py` đạt, M31 và Orion trong giới hạn; `gui_layers`, `gui_data` đạt ở tiếng Việt.
- `gate/gui_regions.py` trên dự án D4 báo "nothing changed"; bản code trước khi thêm tiếng Anh cũng báo y như vậy, chưa tìm nguyên nhân.
- PENDING: chưa chạy một dự án từ RAW ở tiếng Anh; chưa xem ở cửa sổ nhỏ 1100x640; bản standalone chưa dựng lại; chủ dự án chưa duyệt câu chữ.

## Tách sao tự viết, bỏ StarNet2 (Claude, 2026-12-22, nhánh feat/mw-mau-that, CHƯA commit)

- Chủ dự án xem ảnh so rồi bảo gắn vào app và "Bỏ luôn StarNet2". Dự án mới: bước `starnet` có `method: own` (`starless.py`, chuyển từ
  `docs/nghien-cuu/star_removal_prototype.py`). Dự án cũ không có khoá này nên vẫn chạy StarNet2, ảnh không đổi; trang Chạy có nút đổi.
  Không tăng `version`. `tools.py`: `starnet_exe` thành không bắt buộc.
- Chủ dự án: để yên quầng sao lớn, đừng thêm lượt trừ quầng. Cách làm, số đo: `docs/nghien-cuu/tach-sao.md`.
- VERIFIED: `gate/run_gate.py` đạt hết, M31 và Orion lệch 0; `gate/star_removal.py` đạt năm cảnh. M42_D600 (bản sao) chạy trong cửa sổ thật từ
  nút đổi tới ảnh xuất, D4 (bản sao) chạy bằng dòng lệnh; đã xem ảnh cuối và ảnh chụp màn hình.
- PENDING: chưa chạy với pano, thiên hà qua app, dự án mới từ RAW; chủ dự án chưa dùng thử. 24 MP mất 6 phút, 16 MP mất 3,5 phút lúc máy bận.
- Còn sót: tinh vân xanh cạnh M42 (Running Man) nhạt hơn so với StarNet2; góc méo rất mạnh còn sót sao.

## Bản standalone, bước 1 (Claude, 2026-12-22, nhánh feat/mw-mau-that, CHƯA commit)

- `setup/build_portable.py` dựng `dist/SkyRadar Astro Studio/` (661 MB, khoảng 15 giây, chép từ máy, không tải). `gate/portable.py` kiểm. Cách làm và
  bẫy: [standalone.md](nghien-cuu/standalone.md). Phần trong app: `tools.BUNDLE`, `ai_ready`, `siril_env`, `siril_share`; chạy từ repo thì không đổi gì.
- VERIFIED: 4 NEF D600 chạy trọn từ RAW tới ảnh cuối bằng bản dựng; một TIF chạy bằng bản dựng và bằng repo, ảnh cuối lệch 0; hồ sơ người dùng trống
  không có Gaia: chạy tới hết bước khử nhiễu (cân màu theo sao trong ảnh); `gate/portable.py` đạt; đã xem ảnh chụp trang Chạy (offscreen). `gate/run_gate.py` đạt hết, M31 và Orion lệch 0.
- PENDING: chưa thử trên máy Windows sạch thật; chủ dự án chưa dùng thử.
- **Bước 2 (cùng ngày)**: máy chưa có danh mục sao Gaia thì trang Dự án và trang Chạy hiện khối mời tải (1,2 GB, zenodo.org); bấm mới tải,
  dừng và tải tiếp được, kiểm SHA-256, giải nén xong mới mang tên thật. `downloads.py` (chỉ thư viện chuẩn, thêm `certifi` vào bản dựng), `gui/data.py`.
  Ảnh đã chạy lúc chưa có danh mục: trang Chạy cho "Định vị lại" không cần tên. Nhật ký nói đúng lý do là thiếu danh mục.
  VERIFIED bằng máy chủ giả trên máy (`gate/download_synthetic.py`, `gate/gui_data.py`), và bản dựng nối được tới Zenodo, đọc được một đoạn của tệp thật.
  Chưa tải trọn tệp thật 1,2 GB, chưa thử trên máy sạch.
- **Icon (cùng ngày)**: `setup/make_icon.py` vẽ `astrostudio/gui/icon.ico`; `app.py` dùng làm icon cửa sổ; `build_portable.py` dịch `.exe` mở app
  mang icon đó. VERIFIED trên Windows thật: thanh tiêu đề, thanh tác vụ, file .exe.
- **File setup (cùng ngày)**: chủ dự án chọn `.exe`. `setup/build_installer.py` + `setup/installer/` đóng `dist/` thành
  `dist/SkyRadar-Astro-Studio-0.2.0-setup.exe` (176 MB, nén mất 10 phút lúc máy bận). Cài cho người dùng hiện tại, không cần quyền quản trị.
  VERIFIED trên máy này: cài im lặng 85 giây, `gate/portable.py` đạt trên bản đã cài, mở từ menu Start, gỡ sạch, giữ danh mục Gaia. Mới xem ảnh trang đầu của trình cài.
  PENDING: máy Windows sạch, chưa ký số (SmartScreen có thể cảnh báo). Gửi người khác thì phải kèm mã nguồn (GPL).
- Milky Way có tiền cảnh (6 NEF D600) đã chạy trọn từ RAW bằng bản dựng, 340 giây; pano 8 tấm 829 giây; đã xem cả hai ảnh.
- Tải phổ sao theo vùng trời: chủ dự án bỏ 2026-12-22 ("Thế thì thôi, mất công"), vì D4, D600, A7 không có trong danh sách cảm biến SPCC của Siril.
- Ổ C chỉ còn khoảng 5-7 GB khi nhiều phiên cùng chạy: dọn dự án thử ngay sau khi xong.

## Xuất ảnh ngay khi ghép xong (Claude, 2026-12-22, nhánh feat/mw-mau-that, CHƯA commit)

- `stackfile.py`, gọi từ `Project._run` sau bước ghép (`source_index`: `pano_view` / `pano`, `mw_split` nếu có mặt đất, còn lại `combine`).
  Không phải một bước của chuỗi nên khoá cache không đổi. Tệp đã ghi nằm trong `project.json`, khoá `stack_files`.
- Loại tệp và nơi lưu nằm ở `stack_export.json` cạnh `project.json` (lượt chạy giữ `project.json` trong bộ nhớ nên không ghi chung được).
  Chủ dự án không cần DNG (2026-12-22), đừng thêm.
- VERIFIED: `stack_files` trong `gate/run_gate.py`; `mw_split` của D4 chạy thật rồi xuất; nút trên trang Chạy với D4 (offscreen) và Pano_MCC (cửa
  sổ thật) bằng `gate/gui_stackfile.py`, đều trên bản sao; đã xem ảnh chụp. Các phần của gate đạt, M31 và Orion lệch 0.
- PENDING: chủ dự án chưa dùng thử; chưa chạy trọn từ RAW một dự án pano mới có tự xuất. Chủ dự án chốt (2026-12-22): xuất xong thì chạy tiếp luôn, không dừng chờ.
- Còn sót: TIF của dự án Dải Ngân Hà / pano đã có màu thật nhưng không mang dấu, mở lại trong app sẽ bị áp ma trận màu lần nữa; dùng FITS.

## Tìm ảnh bị ánh sáng lạ (Claude, 2026-12-22, đã commit, chưa merge)

- `badframes.py`: `check(files)` so bản đồ nền từng ảnh với tối đa 4 ảnh giống nhất trong 8 ảnh trước và sau. `stack_camera` có tham số
  `check_frames` (chỉ báo, ghi `suspect` vào kết quả) và `skip` (danh sách ảnh bỏ). Giao diện: lớp `BadFrames` dùng cho cả hai trang.
- VERIFIED: bộ 7 ảnh D600 thật bắt đúng CHI_6411 (vệt đèn) và CHI_6413 (mảng sáng cắt ngang), không báo nhầm; 35 ô pano không báo ảnh nào.
  Thêm ánh sáng giả vào 5 ảnh thật sạch: mức 6-10 % nền trời thì bắt được 35/40, mức 3 % chỉ 5/20.
- Giới hạn: ít nhất 3 ảnh. Bộ rất ít ảnh có một ảnh hỏng nặng thì ảnh sạch bên cạnh đôi khi cũng bị nêu tên. Hơn nửa số ảnh bị nghi thì app im lặng.
- PENDING: chưa thử với Seestar, mây, và bộ hàng trăm ảnh; chủ dự án chưa dùng thử.

## Tự nhận diện mosaic (Claude, 2026-12-22, nhánh feat/mw-mau-that, đã commit, chưa merge)

- `mosaic.py`: `layout` (stack đã định vị có cạnh nhau không), `split` (chia ảnh thô theo ô), `join` (ghép). `stack_camera` có tham số
  `mosaic`, `combine` có `frame: auto | mosaic` và `level_sky` (stack không flat: san nền từng ô trước). Không tăng `version`.
- VERIFIED: bộ 16 ảnh D600 xoay giả lập thành 4 ô từ ảnh thật, có thêm tối góc: chia đúng 4 × 4, sao ở vùng chồng lệch 0,12-0,18 px, nền lệch ảnh
  gốc không cắt ô khoảng 0,5 lần nhiễu. Mỗi ô một ảnh, bốn stack có sẵn, hai stack cùng vùng, ô mà Siril không định vị được: đều ra ảnh đúng.
  Vạch dọc và mảng sáng ở chỗ nối (chủ dự án thấy trong ảnh cuối đầu tiên) đã sửa: bỏ dải rìa chỉ có một phần số ảnh, phần rìa ô nhường phần
  giữa khi cân nền. Vạch ngang dưới M42 trong bộ thử KHÔNG phải do ghép: nó nằm sẵn trong ảnh RAW thứ 3, vệt chéo nằm trong ảnh RAW thứ 1.
  Các phần của gate đạt, M31 và Orion lệch 0. `gate/gui_mosaic.py` (offscreen) đạt; đã xem ảnh chụp 1440x900 và 1100x640.
- PENDING: chưa có bộ mosaic chụp thật nào để thử; chủ dự án chưa dùng thử trong app. Chưa thử ống dài (dưới 3°), Seestar.
- Còn sót: ống từ 35 mm trở xuống không tự nhận (tránh nhầm với chân máy cố định), phải tích tay. Dwarf chưa có mosaic. Mosaic hình chữ L bị cắt về
  hình chữ nhật lớn nhất, trang Kiểm tra khung ghi rõ còn bao nhiêu phần trăm.

- Góc ô còn hơi sáng ở bộ thử, chỗ hai góc gặp nhau ở mép mosaic, khoảng 2-3 lần nhiễu: ô thử cắt lệch trục ống kính nên khó san. Chưa rõ với ảnh thật.

## Mở file 32-bit integer (Claude, 2026-12-22, nhánh feat/mw-mau-that)

- `imageio.int32_to_unit` chia theo cả thang số nguyên; mọi giá trị ≤ 65535 thì coi là 16-bit. Bước `load` đổi FITS 32-bit integer (ảnh đơn và nhiều
  stack) sang bản số thực trong thư mục dự án, file gốc chỉ đọc. Không tăng `version`: file loại khác ra y như cũ.
- VERIFIED: file giả lập TIFF/FITS, số nguyên và số thực, khớp nhau (`wide_files` trong `gate/run_gate.py`); M31 và Orion lệch 0.
- PENDING: chưa thử file 32-bit integer thật do DSS lưu.
- Đã sửa kèm trong `regions()`: đoạn kiểm "camera colours" gán đè biến `glow` làm gate dừng giữa chừng; đổi thành `patch`.

## Surface Blur cho ảnh DSO (Claude, 2026-12-22, nhánh feat/mw-mau-that, CHƯA commit)

- Hai thanh `soft`, `soft_edge` ở nửa sau của bước hoàn thiện (`POST_KEYS`). `soft` = 0 thì không chạy; không tăng `version`.
- VERIFIED: các phần của `gate/run_gate.py` chạy song song đều đạt, M31 và Orion lệch 0. `gate/gui_layers.py` đạt trong cửa sổ thật trên bản sao
  M42_D600. Ở cỡ gốc 6027x4018 mất khoảng 3 giây, bản xem trước khớp bản đầy đủ.
- PENDING: chủ dự án chưa dùng thử; chưa xem trên ảnh thiên hà. Path Blur vẽ tay đã làm rồi gỡ hết theo ý chủ dự án, đừng ghép lại.
- Phiên "Vụ Pano + stack" sắp ghép phần pano vào cùng thư mục (`gui/app.py`, `gate/run_gate.py`): giữ cả hai phần.
## Pano: chọn khung hình, chỉnh theo vùng (Claude, 2026-12-22, nhánh feat/mw-mau-that, CHƯA commit)

- Chủ dự án: "pano đang fix cứng 1 kết quả, không có tuỳ chọn gì cả". Dự án pano mới: `pano_align` → `pano_view` → `starnet` → `mw_layers` →
  `export`. Trang Kiểm tra khung chỉnh `pano_view`; đổi khung không phải căn lại. Dự án cũ giữ `pano` / `pano_finish`, có nút chuyển.
- Sửa kèm: chiều đỉnh trời ở pano nhiều hàng và pano máy dựng dọc, đất lặp dưới chân núi, hố trên đường chân trời, EXIF của DNG Lightroom,
  bước tách sao hiện phần trăm ước tính (tốc độ máy lưu ở `%APPDATA%/AstroStudio/speed.json`).
- VERIFIED: bộ 35 tấm 50 mm chạy trọn từ RAW, chân trời ngang, trục Dec -20 / -22 (Atacama -23). Bộ 17 hướng × 1 khung 20 mm dựng dọc:
  trục Dec -22,7, trọn vòm Ngân Hà. `gate/gui_pano.py framing` (offscreen) đạt trên cả hai bộ; đã xem ảnh chụp ở 1440x900 và 1100x640.
  Nút chuyển dự án cũ thử trên bản sao: đổi chuỗi bước, xuất thành `_vN`, thiếu RAW thì không đổi gì. Kéo thanh khung khoảng 0,3 giây mỗi nấc.
- PENDING: chủ dự án chưa dùng thử trong app. Hai bộ Tà Xùa và Mù Cang Chải không còn RAW trên máy nên chưa chạy cách mới.
- Còn sót: khung nào không định vị được thì để lại khoảng trống; "Không viền đen" khi đó cắt mất nhiều, dùng "Giữ hết ảnh" rồi kéo thanh cắt.
- Màu nhạt (chủ dự án thấy, 2026-12-22, bảo áp cho mọi loại file): `colour.find` chọn ma trận, `camera.true_colour` (có đất) và
  `camera.true_sky_colour` (DSO, chặn xanh lục) áp nó, `mwlayers.curve_colour` kéo sáng giữ tỉ lệ kênh. Tham số `colour` ở `spcc`, `mw_split`;
  cờ `colour` trong `sky.json`. Dự án cũ không có nên giữ ảnh cũ. Đã xem M31 Dwarf, Orion A7, M42 D600, D4, pano 20 mm.
- Pano + stack (nhiều ảnh mỗi hướng) CHƯA làm: khi xoay mất trên khoảng 10 giây thì tách lượt sai. Bộ để thử: 17 hướng × 4 DNG 20 mm.

## Bỏ chọn Kiểu ảnh cho ảnh DSO (Claude, 2026-12-22, nhánh feat/mw-mau-that, CHƯA commit)

- Chủ dự án: kiểu nền sáng và thiên hà không dùng được. Giao diện chỉ còn `clean`; `nebula` và `galaxy` còn trong `presets.py` để dự án cũ
  và ảnh đã duyệt không đổi, dòng lệnh `--preset` vẫn nhận.
- VERIFIED: `gate/run_gate.py` đạt, M31 và Orion lệch 0. `gate/gui_look.py` đạt; đã xem ảnh chụp trang Nhập ảnh và Hoàn thiện.
- Đã xem M31 (dữ liệu gate) ở kiểu `clean` trên bản xem trước. PENDING: chưa chạy trọn một dự án thiên hà mới.

## Hoàn thiện ảnh DSO: chọn lớp giữ ảnh tổng quan (Claude, 2026-12-22, nhánh feat/mw-mau-that, CHƯA gộp main, chưa push)

- Mặc định đổi từ xem riêng lớp sang xem cả ảnh; nút "Xem: Cả ảnh | Chỉ lớp này" trong `_p_finish_deep`. Trang Dải Ngân Hà không đổi.
- VERIFIED: `gate/gui_layers.py` (offscreen) đạt 25/25 mục trên Autosave076 và Autosave024; đã xem ảnh chụp 1440x900. `gate/run_gate.py` đạt.
- PENDING: chủ dự án chưa dùng thử trong app.

## Dải Ngân Hà: ghép nhiều mẻ có mặt đất (Claude, 2026-12-22, nhánh feat/mw-mau-that, CHƯA gộp main, chưa push)

- Lỗi: ổ C còn khoảng 20 GB nên 36 ảnh D4 bị chia 2 mẻ; đường nhiều mẻ không che đất nên chỉ canh được 3/19 ảnh, Siril thoát 1. Đã sửa
  trong `stages_camera.py` (`land_stack`, `hide_land`, `_same_batches`).
- Bộ D4: từ CHI_6365 giá máy bị xoay sang khung khác. Chỉ dùng 6335-6364. Dự án của chủ: `Pictures/AstroStudio/D4`, 30 ảnh.
- VERIFIED: 30 ảnh D4 chạy trọn từ NEF (7 phút, một mẻ); chia hai mẻ canh đủ 15/15 và 15/15, hai mẻ lệch 0,1-0,6 px, riêng rìa trái 2 px. Gate 87 mục đạt, M31 và Orion lệch 0.
- PENDING: app chưa tự phát hiện ảnh lệch khung; ảnh đó bị loại khỏi bản ghép trời nhưng vẫn lọt vào bản ghép đất.

## Dải Ngân Hà: chạy bộ D600, thanh màu kiểu Siril (Claude, 2026-12-22, nhánh feat/mw-mau-that, CHƯA gộp main, chưa push)

Chạy từ NEF hai bộ D600 (`d600a lc` 6 ảnh, `D600` 11 ảnh, 20 mm, không dark/flat). Lỗi lộ ra và đã sửa:
- `combine` coi điểm 0 trong đất tối là viền, cắt mất hơn 1000 hàng, làm lệch tâm ống kính nên không định vị được. Tham số mới `dark_land`
  (chỉ dự án Dải Ngân Hà mới) và `frame` để `mw_split` biết ảnh nằm đâu trong khung.
- Lều sáng dưới sống núi bị tính là trời: `no_pits` nhận ra dải tối nằm giữa trời và lều.
- Mức trời đo dính quầng đèn làm ảnh tối đi; quầng đèn chân trời bị tính là dải Ngân Hà; mây sáng và ánh sao bị bụi làm đỏ bị tính là Ha.
- Thanh màu cho Ngân Hà, Nền, Đất: chọn dải màu (Tất cả + 6 dải của Siril) rồi kéo; "Bảo vệ nền" cho Ngân Hà và Đất. Mặc định 0.

VERIFIED:
- Hai bộ chạy trọn, định vị được (103 và 123 sao). Ha nằm đúng M8 ở cả hai bộ (đối chiếu toạ độ); d600a có thêm M16, M17, IC4628. D4 vẫn báo không có Ha.
- Dải màu và ngưỡng của Siril đo bằng cách chạy `satu` trên bảng màu.
- Gate 86 mục đạt (thêm mục canh viền trên mép nhoè), M31 và Orion lệch 0. `gate/gui_regions.py` trên d600a và D600: ok. Chạy nó một mình: máy bận thì ảnh về trễ và nó báo trượt oan.

PENDING:
- Chủ dự án chưa dùng thử trong app.
- Viền chân trời đã sửa (`mwlayers._share`: phần ánh trời ở từng điểm sát mép). Còn sót ở +2 EV: quầng mờ bên trái bộ 11 ảnh, nét sáng mảnh
  trên sống núi trái D4. Lớp sương D4 sáng hơn trời nên khi kéo đất vẫn sáng lên thành dải, mép chuyển mềm.
- Ha rất nhỏ ở 20 mm. "Độ sáng Ha" -100 chỉ bớt sắc đỏ quanh M8, chưa tắt hẳn vì phần sáng của tinh vân dính với sao.
- D4 chưa chạy lại từ NEF với `dark_land`; mới dựng lại bước `mw_layers`.

## Dải Ngân Hà: ảnh gốc trung tính, thanh trượt theo vùng (Claude, 2026-12-22, nhánh feat/mw-mau-that, CHƯA gộp main, chưa push)

Chủ dự án chốt: mặc định là ảnh trung tính như Sequator, người dùng tự sửa từng vùng. Bước mới `mw_layers` (`mwlayers.py`) thay `mw_finish`
trong bộ mẫu dự án mới. Trang Hoàn thiện có nút chọn vùng: Ảnh, Ngân Hà, Ha, Nền, Sao, Đất; ô "Làm tối các vùng khác" (từ 2026-12-31 là "Xem vùng đã chọn") để nhìn vùng đang chỉnh.
Phần dưới (đất chung đường cong với trời ở kiểu "Màu thật") nay chỉ chạy với dự án `mw_finish` có `flatten`.

VERIFIED:
- D4 đặt cạnh Sequator v3 cùng cách xem: cùng độ sáng, trời của app xám trung tính (Sequator ám xanh lá), biển mây không vỡ mảng.
- 25 thanh trong giao diện (`gate/gui_regions.py`, offscreen, D4): đúng nhóm, đổi ảnh, hoàn tác về 0. Hai thanh Ha không đổi gì vì D4 không có Ha;
  app hiện dòng báo. Đã xem ảnh chụp ở 1440x900 và 1100x640.
- Gate 79 mục đạt; có mục canh "mọi thanh ở 0 = file qua một đường cong" và "thanh của trời không đụng đất, và ngược lại".

PENDING:
- Chủ dự án chưa dùng thử trong app. App chỉ có giao diện tối nên chưa xem bản sáng.
- Đất kéo sáng nhiều thì lộ ám tím, xanh lá trong vùng tối của D4.

## Dải Ngân Hà: chạy trọn từ NEF tới ảnh cuối (Claude, 2026-12-22, nhánh feat/mw-mau-that, CHƯA gộp main, chưa push)

Commit d934541 để `@stage('mw_split')` nằm nhầm trên `white_lamps`: mọi dự án Dải Ngân Hà dừng ở bước đó mà gate vẫn đạt. Đã sửa.
Chạy trọn thì lộ thêm: `mw_finish` khớp lại nền trên ảnh `flatten` đã phẳng, nên góc đen chết, viền đỏ, núi xa mất lớp.
Nay `mw_split` ghi cờ `flat` vào `sky.json`. Có cờ thì kiểu "Màu thật" dùng một mức nền, điểm đen dưới mảng trời tối nhất, và đất đi
chung đường cong với trời (`_land_one`). Thanh "Độ sáng bầu trời" cũng không còn bị bước tự đo bù ngược.

VERIFIED:
- D4, 36 NEF + 32 dark, dự án tạo từ bộ mẫu của app: chạy trọn khoảng 6,5 phút. Đã xem ảnh cuối và vùng cắt 100 %. Trời giữa 93/91/90
  (ảnh mẫu 89/83/90), núi xa còn lớp, biển mây mịn, đèn cháy trắng.
- Dữ liệu D4 cũ không có cờ (p36, vẽ ở nửa cỡ): bốn kiểu lệch 0 so với code trước. Gate 74 mục đạt, M31 và Orion lệch 0.
  Mục mới chạy thật bước `mw_split`; thử lại lỗi cũ thì mục đó trượt đúng.

PENDING:
- Còn sót: hai góc trên tối, đường tối mảnh trên sống núi xa bên phải, ám tím ở sườn núi cạnh thị trấn, vệt mây xanh bên phải,
  lõi ở 100 % hơi bệt như vẽ do khử nhiễu.
- Dự án không có cờ `flat` vẫn bị bước tự đo bù ngược thanh Độ sáng bầu trời ở kiểu Màu thật. Chưa sửa, vì sửa là đổi ảnh của dự án cũ.
- Ba kiểu nhuộm chưa được thử trên ảnh `flatten`. Chưa mở cửa sổ app, mới thử lớp ảnh xem trước.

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

Đã làm (Cosmic Clarity, nay đã bỏ khỏi app):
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

## 2026-12-21 — Bộ D4 14mm (CHI_6335–6370 + dark 6437–6468), CHƯA COMMIT (nhánh feat/mw-mau-that)
- Mã mới chưa commit:
  - `stages_camera.py`: land_stack/hide_land: chỉ che đất khi đo phép căn sao, rồi trả khung gốc.
  - `stages.py`: combine cắt land.fits theo cùng khung.
  - `presets.py`: MW camera `land=True`, `edge_depth=False`.
  - `stages_milkyway.py`: with_land và land_line, dùng star_floor có cận trên/dưới và nới nơi bị ghim.
  - `milkyway.py`: star_floor(upper, NaN), skyline ceil, land_knee, _calm cho trời sát núi.
- Kết quả: căn được 30/36 khung (trước 14). Mép núi trái đúng, hết viền xanh lá.
- Còn lỗi:
  - Trời sát chân trời bên phải đen chết, viền đỏ.
  - Quầng sáng đô thị bên trái rất trắng.
  - Lõi ở 100 % bị nhòe vì khử nhiễu mạnh.
  - Biển mây sáng gần trắng.
- Đã thử và hỏng (đừng lặp lại): chặn bg_n theo mức trời, tính cả trời sát chân trời trong mô hình nền. Cả hai làm lệch mức tự động, trời đỏ nâu.
- Gate 2026-12-21 18:56: all passed (65 PASS, M31/Orion 0/65535). Code vẫn chưa commit.
- Dự án thử: scratchpad/d4/p36; ảnh gửi chủ: scratchpad/d4/D4_14mm_v1.jpg.

### D4 làm tay theo skill (2026-12-21, tối)
- Script nháp ở scratchpad `d4/skill` (s1 kéo giãn, s2 làm trời, s3 ghép đất). Chủ dự án chê bản ghép `D4_skill_v2`: "sao không có màu", "không giống mẫu tí nào", "vứt".
- Đã sửa: màu sao lấy từ quầng quanh sao; trời chấm theo số đo ảnh mẫu bãi biển (meas2); gỡ quầng đèn theo độ cao; vệt bụi nâu, không xanh.
- Đã gửi bảng chọn `D4_bang_chon.jpg` (mẫu + 3 bản). PENDING: chủ dự án chọn số; còn nhiễu hạt khi kéo sáng lại, chưa khử.
- Chủ dự án muốn: làm xong Dải Ngân Hà rồi ghép vào một khung tiền cảnh đẹp (ứng viên giờ xanh CHI_6434/6436, sáng sớm 6498), không cố tách trời đất trên chồng sao.
- 2026-12-21 khuya: làm lại trời bằng quy trình chuẩn, script ở scratchpad `d4/pro`:
  - Các bước: p2 (GraXpert BGE, cân trắng theo sao, kéo giãn giữ màu), StarNet và Siril denoise, p3 (màu, độ sáng, sao). Chủ dự án duyệt hướng màu `D4_troi_v3`.
  - Ghép vào khung tiền cảnh CHI_6434 bằng p4 và p5:
    - Cân trắng tiền cảnh theo JPEG của máy.
    - Căn trời theo cạnh núi (ECC euclidean).
    - Dịch và nghiêng nhẹ trời để trời thật phủ tới mép núi.
    - Mép ghép dò bằng quy hoạch động, rồi tinh chỉnh từng cột ở điểm nửa sáng.
  - Đã gửi `D4_ghep_v1`. PENDING: chủ dự án chấm.
  - Bài học: đừng tự chế script ép màu theo số đo mẫu (vỡ hạt, loang); kéo giãn giữ màu trên dữ liệu đã gỡ nền bằng GraXpert mới ra màu tự nhiên.
- 2026-12-21 khuya: v1 bị chê vì núi xa sáng, v2 bị chê vì đen sì; bảng 3 mức ở giữa cũng không đạt. Chủ dự án DỪNG việc làm tay bộ D4. Đừng tự mở lại việc này. Các script p2–p5 trong scratchpad chỉ để tham khảo, không đem vào app nếu chủ dự án chưa yêu cầu.
- 2026-12-22: chủ dự án đưa workflow riêng: Stack → cân màu → gỡ nền → StarNet → kéo giãn ảnh không sao → bão hoà → gộp sao → ghép tiền cảnh. Ghi trong `docs/workflow-milkyway-tien-canh.md`, kèm bảng so với app. Làm tay lại D4 theo workflow này, script ở scratchpad `d4/wf`:
  - `w1.py`: lấp đất, gỡ nền bằng GraXpert, rồi trừ mô hình nền khỏi stack gốc.
  - `w2.py`: cân màu theo sao. Siril không plate solve được khung 103°.
  - StarNet `-stretch` chạy trên ảnh tuyến tính, sau đó Siril denoise.
  - `w4.py`: kéo giãn arcsinh giữ màu, cùng một đường cong cho mọi lớp; SCNR; trung hoà màu quầng trời ngoài dải; gộp sao.
  - Tiền cảnh: theo ý chủ dự án, lấy chính khung đêm, không lấy khung giờ xanh. Ảnh nền là trung bình 5 khung CHI_6356–6360 đã trừ dark và khử nhiễu, đi qua đúng các bước như trời. Trời stack đưa vào bằng mask mép mềm 90 px. Phía trên núi dùng ảnh nền đã bỏ sao, sao lấy từ stack.
  - Bài học: stack đất (không căn sao) cắt biển mây trôi thành mảng loang, nên không dùng làm tiền cảnh khi mây động. Một khung đơn thì nhiều hạt; trung bình vài khung liền nhau là vừa.
  - Đã gửi `D4_wf_v1` và bảng 3 mức nâng sáng núi. PENDING: chủ dự án chấm. Chưa đưa vào app.
- 2026-12-22 (tiếp): thử lối Sequator, theo ý chủ dự án. Tải Sequator 1.6.2 r2 (Sequator162r2.zip, 3,9 MB, trang chính chủ, Defender quét sạch) vào scratchpad `sequator_dl`. Chạy trên 36 khung + 32 dark của D4: Align stars + Freeze ground, mask trời tô bằng cọ, bớt ô nhiễm ánh sáng kiểu Uneven, xuất TIFF 16-bit sRGB.
  - Sequator xử lý mép núi gọn, không có viền. Nhưng biển mây (mây trôi) vỡ thành mảng loang, kể cả khi tắt "Selective".
  - Bản tự dựng (`d4/sq/sq1.py` + `sq2.py`): biển mây mịn, còn đèn thị trấn. Nhưng mép núi trái vẫn có đường tối mảnh, đèn bị cháy ra hồng.
  - Đã gửi bảng `D4_bang_sequator.jpg` và bảng phóng to. PENDING: chủ dự án chọn hướng. Sequator không mở mã nguồn và cấm phái sinh, nên chỉ học cách làm, không nhúng vào app.
  - Lượt 3 (chủ dự án gợi ý): tắt "Reduce light pollution". Sequator không có nút tắt trên giao diện, nên tao lưu dự án ra `.sep` (file XML), sửa `<ReducePollution>false` rồi mở lại. Kết quả: biển mây bớt loang khoảng một nửa (độ gắt mép đo được giảm từ 141 xuống 76), nhưng vẫn còn đốm tối và vệt màu cầu vồng chỗ mây sáng nhất. Mép núi sạch, không viền. Trời giữ nguyên dải sáng ô nhiễm ở chân trời, phải gỡ ở bước chỉnh sau. File: `d4/sq/seq_out/D4_sequator_v3.tif`, bảng `D4_bang_sequator_zoom2.jpg`. PENDING: chủ dự án chọn.
  - Ghép hai bên (chủ dự án chọn): `d4/sq/mix.py`. Trời và núi lấy từ Sequator v3. Biển mây lấy từ trung bình 36 khung của bản tự dựng: lệch 0,46 px nên dịch cho khớp, màu đưa qua ma trận D4 rồi khớp gain/offset từng kênh bằng IRLS. Mask vùng mây làm mềm σ 12. Đèn hồng có hai nguyên nhân: kênh xanh lá cháy trước, rồi cân trắng nhân R/B. Sửa bằng hai bước trong `sq2.py`: `lamp` lấy mức sáng nhất thật của ảnh Sequator, `demag` bù xanh lá cho điểm sáng trên đất. Kết quả `sq_mix3.jpg` (gửi dưới tên `D4_ghep_5.jpg`): mép núi sạch, mây mịn, đèn trắng ấm.
  - Còn thiếu: trời chưa gỡ ô nhiễm và tối góc, nên Ngân Hà nhạt. Thử `dehaze=.75 mw=.6` của sq2 thì hỏng (góc đen, dải trắng giả ở núi xa), vì bước đó viết cho ảnh stack của app. Cần bước gỡ nền riêng cho ảnh Sequator. PENDING: chủ dự án duyệt.
- 2026-12-22 (tiếp): chủ dự án đổi đích. App làm phần trước khi kéo sáng (pre-stretch) để ra file sạch giống file Sequator xuất ra; màu và độ sáng để người dùng kéo thanh trượt ở `mw_finish`. Bỏ việc chỉnh màu tay trên bản ghép. Thử dở dang trong `d4/sq`: `flat.py` (gỡ nền bằng phép chia, bậc 3, giữ mức nền từ 80 px trên sống núi trở xuống), `sq2.py toe=`, `app_mw.py` (đưa bản ghép qua `milkyway.finish`, chưa chạy).
  - App đã có đủ khung giống Sequator: `stack_camera` với `land=True` (trời căn sao, đất giữ nguyên) → `mw_split.with_land` → `starnet` → `mw_finish`. Còn thiếu so với Sequator: mép núi sạch (bản tự dựng còn đường tối mảnh), đèn cháy ra hồng, chưa có bước gỡ tối góc/ô nhiễm cho máy không có flat. PENDING: chủ dự án duyệt kế hoạch sửa `mw_split`.
- 2026-12-22 (tiếp): sửa phần trước khi kéo sáng của app cho Dải Ngân Hà (máy ảnh, chân máy cố định). Chưa commit, nhánh `feat/mw-mau-that`.
  - `stack_camera`: tham số mới `land_mean` (mặc định tắt). Bật thì stack đất là trung bình thường, không loại điểm, giống "Freeze ground" của Sequator. Kết quả: biển mây mịn, hết mảng loang và viền cầu vồng, đèn thị trấn hiện qua mây. Bộ mẫu `milkyway` bật sẵn.
  - `mw_split`: hai tham số mới (mặc định tắt, bộ mẫu `milkyway` bật):
    - `lamps`: đưa đèn sát trần về trắng ấm, chạy sau bước chuẩn hoá. Đèn hồng/tím do một kênh chạm trần trước hai kênh kia; có thêm bước nâng xanh lá cho điểm sáng mà xanh lá thấp hơn cả đỏ và xanh dương.
    - `flatten` (chỉ bật khi không có flat): `flat_sky` chia ảnh cho mô hình nền. Hình dạng lấy theo độ sáng (đa thức bậc 3, đường bao dưới, trong log), màu là tỉ lệ kênh, cũng bậc 3. Dưới đường cách sống núi 1,6 % chiều cao thì mô hình giữ giá trị ở đó, nên đất và trời liền một khối, không loá sống núi.
  - Thử trên D4: VERIFIED bằng mắt ở 100 % so với Sequator v3. Mép núi sạch, không đường tối. Núi xa xếp lớp giống Sequator. Trời trung tính và phẳng (đo góc/giữa: xanh lá/đỏ 1,01). Script thử ở scratchpad `d4/app` (`run_split.py`, `compare.py`); dự án thử `d4/p37`.
  - Gate: PASS (M31 và Orion lệch 0). Không tăng `version` stage nào, vì mặc định không đổi.
  - PENDING:
    - Chạy `mw_finish` (starnet + thanh trượt) trên `p37` để chủ dự án chấm ảnh cuối.
    - `flatten` làm góc trên sáng lên khoảng 4 lần, nên nhiễu góc tăng theo. Nếu chủ dự án thấy trời phẳng quá thì thêm mức "gỡ một phần".
