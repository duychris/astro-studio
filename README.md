# SkyRadar Astro Studio

*Đồng hành cùng nhiếp ảnh gia*

![Trang Hoàn thiện](docs/screens/hoan-thien.jpg)

App xử lý ảnh thiên văn cho **Windows, macOS và Linux**, giao diện tiếng Việt và tiếng Anh. Ghép ảnh RAW rồi hoàn thiện ảnh tinh vân,
thiên hà, Dải Ngân Hà có tiền cảnh, pano, vệt sao và timelapse. Làm trước hết cho ảnh chụp bằng máy ảnh, có hay không có dark, flat, bias đều chạy;
Dwarf 3 và Seestar cũng dùng được.

## Tải về

Bản thử nghiệm, miễn phí, ở **[studio.skyradar.vn](https://studio.skyradar.vn)**. Cách cài và mã SHA-256 cũng ở đó.

| | Máy cần có | File cài |
|---|---|---|
| **Windows** | Windows 10 (1809) trở lên, 64-bit | `.exe`, Unsigned |
| **macOS** | macOS 15 trở lên, chip Apple hoặc chip Intel (mỗi loại một file) | `.dmg`, Signed |
| **Linux** | x86-64, Ubuntu 22.04 trở lên hoặc tương đương | `.AppImage` |

Bản Mac và Linux mới ra lần đầu, chưa thử nhiều trên máy thật. Chưa có bản cho điện thoại và máy Linux chip ARM.

**Agent làm tiếp dự án:** đọc [AGENTS.md](AGENTS.md), rồi [docs/HANDOFF.md](docs/HANDOFF.md).

## Chạy từ mã nguồn

Trên Windows, nhấp đúp `SkyRadar Astro Studio.cmd`, hoặc dùng lệnh bên dưới. Máy mới: [setup/README.md](setup/README.md).
Bản Mac được dựng và kiểm trên máy Mac của GitHub ([mac.yml](.github/workflows/mac.yml)), bản Linux trên Ubuntu 22.04 của GitHub ([linux.yml](.github/workflows/linux.yml)); xem [setup/README.md](setup/README.md).

App không cần Siril. Môi trường Python để phát triển nằm ở `%LOCALAPPDATA%\siril\venv` vì lúc đầu mượn của Siril:

```powershell
$py = "$env:LOCALAPPDATA\siril\venv\Scripts\python.exe"
& $py -s -m astrostudio gui                        # giao diện
& $py -s -m astrostudio tools                      # kiểm tra đường dẫn công cụ
& $py -s -m astrostudio new D:\astro\M42 --camera D:\raw\M42\lights --darks D:\raw\M42\darks --flats D:\raw\M42\flats --target M42
& $py -s -m astrostudio run D:\astro\M42           # chạy; lỗi thì sửa rồi chạy lại, tự tiếp từ bước hỏng
& $py -s -m astrostudio status D:\astro\M42
& $py -s -m astrostudio finish D:\astro\M42 sat=2.2 sky_target=0.2   # chỉnh tham số hoàn thiện, chạy lại từ bước đó
```

Các kiểu dự án: `--camera <thư mục/tệp light>...` cùng `--darks --flats --bias --darkflats` tuỳ có
(luồng chính; `--target` là tên đối tượng như M42 / Andromeda / NGC 7000, tra offline trong `astrostudio/data/catalogue`),
`--dwarf <thư mục phiên>... --calib <CALI_FRAME>` (Dwarf 3), `--stacks <file stack>...`, `--linear <ảnh đã stack>`,
hoặc `--pipeline <file.json>` để tự viết chuỗi bước.

## Cấu trúc

| File | Vai trò |
|---|---|
| `tools.py` | Đường dẫn công cụ (danh mục Gaia, FFmpeg) trong `tools.json` (Windows: `%APPDATA%\AstroStudio`, Mac: `~/Library/Application Support/AstroStudio`, Linux: `~/.config/AstroStudio`), tự dò mặc định. Không bước nào ghi cứng đường dẫn. |
| `raw.py`, `debayer.py`, `frames.py`, `ownstack.py` | Đọc RAW bằng LibRaw, giải màu, dark / flat / điểm nóng, căn sao, ghép ảnh. |
| `blindsolve.py`, `platesolve.py`, `healpix.py`, `spcc.py` | Dò vùng trời, định vị chính xác theo Gaia có đo méo ống kính, cân màu theo phổ hoặc nhiệt độ sao. |
| `project.py` | `project.json` + `cache/<NN_bước>/` + `output/`. Khoá cache = bước trước + tên bước + tham số + phiên bản code, nên đổi một tham số chỉ chạy lại từ bước đó. |
| `camera.py` | Đọc EXIF RAW (NEF/ARW/CR2/CR3/RAF/DNG…), đoán light/dark/flat/bias, bảng pixel · black level · cảm biến SPCC, tra tên đối tượng, ảnh xem trước nhúng. |
| `stages_camera.py` | `stack_camera`: master bias/dark/dark-flat/flat → calibrate → register → stack; nhiều ảnh thì chia lô theo dung lượng trống, mọi lô về một ảnh tham chiếu chung. |
| `scan.py` | Quét thư mục cho màn Nhập: máy ảnh, Seestar, Dwarf 3. |
| `preview.py` | Xem trước bước hoàn thiện trên ảnh thu nhỏ (~1 s / lần kéo thanh trượt). |
| `gui/` | Giao diện PyQt6 5 bước (spec: `docs/design-v0.2.md`). |
| `stages.py` | Các bước: `load`, `stack_dwarf`, `combine`, `bge`, `solve`, `spcc`, `denoise`, `sharpen`, `starnet`, `flatten_bg` (san nền khi không có flat), `finish`, `crop`, `dustfix`, `devignette`, `export`. |
| `background.py` | Gỡ nền tự viết (`bge` cách `astro`): tự tìm vùng vật thể, khớp mặt nền cong kể cả tối góc, vài giây, không cần công cụ ngoài. |
| `stages_pano.py`, `panoview.py`, `panosolve.py`, `pano.py`, `widesolve.py` | Pano Milky Way từ RAW chụp trên chân cố định, chọn được kiểu chiếu, hướng nhìn, khung cắt và cỡ ảnh: `new <thư mục> --pano <thư mục RAW>`. |
| `nightscape.py` | Hoàn thiện pano của dự án cũ: chỉnh trời và đất riêng. Dự án mới dùng thanh trượt theo vùng (`mwlayers.py`). |
| `finishing.py` | Kéo giãn starless + sao riêng, màu, nền trời xanh lạnh, ghép screen. |
| `post.py` | Cắt viền, xoá vết bụi, làm phẳng tối góc. |
| `presets.py` | Preset `clean` ("Nền tối", mặc định cho dự án mới), `nebula` (Orion đã duyệt) và `galaxy` (M31 đã duyệt) chỉ còn cho dự án cũ; mẫu chuỗi bước. |
| `winjob.py` | Dừng app thì tiến trình con (FFmpeg) dừng theo. |
| `detail.py`, `starless.py` | Khử nhiễu, làm nét và tách sao tự viết, không cần AI hay công cụ ngoài. |

`stack_camera`: không có dark → tự tìm điểm nóng/lạnh trên ảnh CFA trước khi debayer; không có flat →
tối góc để bước gỡ nền xử lý (vết bụi còn); flat không có bias → offset giả lấy từ dark hoặc black level của máy.
Cân màu: theo phổ sao (SPCC) nếu `astrostudio/data/spcc` có đường cong cảm biến và máy có phổ của vùng trời đó, không thì theo nhiệt độ sao (PCC).

`stack_dwarf`: dark chọn theo từng frame (thời gian phơi, gain, nhiệt độ gần nhất), flat theo kính lọc
(Astro → ir_1, Duo-Band → ir_2, flat − bias), mọi frame (cả `failed_`) đăng ký về MỘT ảnh tham chiếu chung,
stack theo batch 160 frame; batch đã xong được giữ lại khi chạy tiếp; frame tải từ NAS cho bước chọn
tham chiếu được dùng lại.

## Kiểm trước khi commit

Có sửa engine thì chạy `& $py -s gate/run_gate.py`: dựng lại M31 và Orion đã duyệt rồi so từng pixel. Chỉ sửa giao diện thì chạy các bài `gui_*.py` liên quan, xem [AGENTS.md](AGENTS.md) mục 3. Chi tiết: [gate/README.md](gate/README.md).

## Dữ liệu và mạng

App xử lý ảnh ngay trên máy, không tải ảnh của bạn lên đâu. App chỉ dùng mạng cho ba việc:

- Tải danh mục sao Gaia từ Zenodo (1,2 GB), sau khi hỏi.
- Tải model AI tô vùng đất, nếu bạn muốn dùng.
- Lúc mở, bản cài đặt hỏi `studio.skyradar.vn` xem có bản mới không. Lời hỏi không kèm thông tin nào về bạn hay máy của bạn, và tắt được trong menu Trợ giúp. Trên Windows, app chỉ tải bản mới khi bạn bấm nút; trên Mac và Linux thì tải ở trang web.

## Giấy phép

- **Mã nguồn:** miễn phí và mở theo [GPL-3.0-or-later](LICENSE). Bản quyền © 2026 duychris.
- **Phần mềm và dữ liệu của bên khác:** [THIRD_PARTY.md](THIRD_PARTY.md), kèm chỗ lấy mã nguồn của từng phần.
- **Tên và logo:** GPL cho phép dùng, sửa và phân phối lại code, nhưng không cấp quyền dùng tên, nhãn hiệu "SkyRadar", "SkyRadar Astro Studio" và logo.
  Bản đã sửa mà phát hành lại thì đổi tên và logo, và thay thông tin nhận ủng hộ trong `astrostudio/gui/donate.py`.
- App được cung cấp nguyên trạng, không kèm bảo hành (GPL-3.0, mục 15 và 16). Nên giữ bản sao ảnh gốc.

*In English: SkyRadar Astro Studio stacks and finishes astrophotos on Windows, macOS and Linux; get it at
<https://studio.skyradar.vn>. The code is free software under GPL-3.0-or-later, without warranty. The licence does not grant rights to the "SkyRadar" and
"SkyRadar Astro Studio" names or logo; please rename modified versions. Your photos stay on your computer.*
