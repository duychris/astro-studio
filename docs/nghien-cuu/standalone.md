# Bản standalone

2026-12-22, Claude. Bước 1 của lộ trình đã làm: `setup/build_portable.py` dựng bản thư mục tự chạy (661 MB; từ 0.3.3 kèm FFmpeg nên 893 MB), `gate/portable.py` kiểm. Chưa có trình cài.

## Bản thư mục (bước 1)

- `dist/SkyRadar Astro Studio/`: `python/` (355 MB), `siril/` (305 MB), `app/`, `bundle.json`, `SkyRadar Astro Studio.exe` để mở (app nhỏ, dịch bằng `csc.exe` có sẵn trong Windows, mang icon). Có `bundle.json` thì `tools.BUNDLE` khác None.
- `python312._pth` khoá đường tìm thư viện: Python của người dùng, `PYTHONPATH`, thư mục hiện hành đều không lọt vào.
- Siril đi kèm giữ dữ liệu ở `%LOCALAPPDATA%\AstroStudio\siril` (qua `XDG_*`), không đụng Siril người dùng đã cài. Phải mang theo `siril-spcc-database`:
  thiếu nó thì Siril không biết cảm biến nào.
- **Bẫy:** Siril thấy bất kỳ Python nào trên máy là tự dựng venv và gọi pip ở lần chạy đầu, chậm hơn một phút. Đặt `MSYSTEM` thì nó bỏ qua phần Python.
- Khử nhiễu, làm nét, tách sao là code của app (2026-12-22), nên bản standalone có đủ; bản dựng trước ngày này còn tắt hai bước đầu.
- Bỏ khỏi bản dựng: phần Qt không dùng, ffmpeg của OpenCV, bản dịch của Siril. Giấy phép từng gói: `app/PACKAGES.txt`.

## Kết luận

Phần lõi (app + Siril + Python) gói được vào một thư mục, khoảng 1 GB trước khi nén. Cái chặn là giấy phép của hai công cụ AI:

- **StarNet2**: cấm gói kèm. Được để app tải giúp từ trang chính thức, nếu người dùng đọc và bấm đồng ý điều khoản trước.
- **Model Cosmic Clarity**: tác giả ghi chỉ được dùng trong SASpro. App chưa có quyền dùng model này trong bản phát hành.

Hướng đề xuất: bộ cài chỉ mang phần lõi. Lần mở đầu, app tải thêm thứ được phép tải. Làm nét và khử nhiễu AI tắt sẵn cho tới khi có
văn bản đồng ý của SetiAstro hoặc có cách thay thế.

## Đã thử (VERIFIED, máy chủ dự án, hồ sơ người dùng trống)

| Thử | Kết quả |
|---|---|
| Chép Siril 1.4.5 sang thư mục khác, chạy `siril-cli` (đọc ảnh, tìm sao, lưu) | Chạy. Không đụng cấu hình Siril của người dùng |
| Thư mục làm việc `Nguyễn Văn A` (có dấu, có khoảng trắng) | Chạy. Mới thử thư mục ảnh, chưa thử cài app vào đường dẫn như vậy |
| Mở app bằng Python đi kèm Siril + thư viện chép riêng, không dùng venv của Siril | Mở được (offscreen, 9,6 s lần đầu). Không cần torch, onnx, sirilpy để mở giao diện |
| Nút kiểm tra công cụ khi máy trống | Báo đúng 4 món thiếu, không sập |
| `pyscript` của Siril, hồ sơ trống, không có mạng cho pip | **Hỏng**: Siril phải tải gói từ mạng để dựng venv |

Chưa thử: máy Windows thật sự sạch; bản nén và trình cài.

## Từng thành phần

| Thành phần | Cỡ | Giấy phép | Cách đưa tới người dùng |
|---|---|---|---|
| Siril | bin 264 MB, share 97 MB | GPL-3.0 | Gói kèm, kèm nguồn |
| Python (của Siril, 3.12.9) | 50 MB | PSF | Gói kèm |
| PyQt6, numpy, scipy, OpenCV, astropy, sep… | 574 MB | GPL / BSD / Apache… (chưa rà từng gói) | Gói kèm; PyQt6 211 MB, có thể bỏ bớt phần không dùng |
| StarNet2 2.6.2 CLI | khoảng 350 MB | Riêng, bản 2026-09-07 | Tải từ trang chính thức sau khi người dùng đồng ý |
| Model Cosmic Clarity AI4 | tải 2,55 GB | Độc quyền | **Chưa được dùng** khi chưa có đồng ý bằng văn bản |
| Gaia định vị | tải 1,15 GB, giải nén 1,45 GB | Chưa thấy ghi trên Zenodo | Tải lần đầu từ Zenodo |
| Gaia SPCC, đủ mọi vùng | tải 9,8 GB | CC BY 4.0 | Không tải trong app (bỏ 2026-12-22); thiếu thì dùng PCC |

## Giấy phép: chi tiết

**StarNet2** (`LICENSE.txt` đi kèm bản 2.6.2, mục 2 và 5):
- Cấm gói kèm, làm mirror, hay dùng thẳng file trọng số. Muốn khác phải có văn bản của tác giả.
- App được gọi `starnet2.exe` như tiến trình riêng và được giúp tải từ nguồn chính thức. Phải nêu tên StarNet2, cho xem đủ điều khoản và
  lấy đồng ý rõ ràng trước khi dùng.
- Cấm dùng kết quả StarNet2 để phát triển hoặc kiểm thử phần mềm khác, trừ việc tích hợp nói trên. Gate của ta có chạy StarNet rồi so
  với ảnh chuẩn: vùng xám, nên hỏi tác giả trong cùng lá thư.
- 2026-12-22: app bỏ hẳn StarNet2 (`starless.py`, xem [tach-sao.md](tach-sao.md)) và Cosmic Clarity (`detail.py`, xem [khu-nhieu-lam-net.md](khu-nhieu-lam-net.md)). Phần giấy phép dưới đây chỉ để tra lại.

**Cosmic Clarity**: hai nguồn nói khác nhau.
- README của SASpro: model là độc quyền, chỉ cấp phép dùng trong SASpro, muốn dùng ngoài phải có văn bản đồng ý.
- Script bản Siril mà ta đang dùng: "the AI4 models are free", và tự tải model từ một mirror trên Hugging Face. Mirror đó không có file giấy phép.
- Theo bản chặt hơn, của chính tác giả model. Script thì GPL, dùng được. File `COSMIC_CLARITY_LICENSE.txt` chưa đọc được: không có trong thư
  mục model trên máy.

Đây là cách Claude đọc điều khoản, không phải tư vấn pháp lý.

## Cách đóng gói

Chọn **thư mục Python đi kèm + trình cài Inno Setup**, chưa chọn PyInstaller:
- Phép thử trên cho thấy cách này chạy, và GPL dễ hơn vì mã nguồn nằm ngay trong bản cài.
- File exe của PyInstaller hay bị phần mềm diệt virus báo nhầm (nhiều báo cáo trên diễn đàn).
- App chạy các bước bằng `sys.executable` (`gui/app.py`). Cách này giữ nguyên được, PyInstaller thì phải sửa.

Bộ cài chưa ký số thì Windows SmartScreen có thể cảnh báo. Với nhóm test nhỏ thì hướng dẫn cách mở; ký số tính sau.

## Lộ trình

1. **Bản thư mục chạy được trên máy chủ dự án. (Đã làm 2026-12-22.)** Script dựng `dist/`: Siril + Python + thư viện + app. `tools.py` ưu tiên công cụ cạnh app.
   Đạt khi chạy trọn một dự án mà không đụng Siril đã cài.
2. **Màn hình lần đầu mở app.** Liệt kê món thiếu, cỡ tải, nguồn; tải tiếp được khi rớt mạng, kiểm checksum. StarNet2 có trang điều khoản và
   nút đồng ý. Không có model thì hai bước AI tự tắt và app nói rõ.
   - ĐÃ LÀM: khối mời tải danh mục định vị (`downloads.py`, `gui/data.py`).
   - Phổ sao SPCC theo vùng trời: chủ dự án bỏ 2026-12-22. Chỉ máy có cảm biến trong danh sách của Siril mới dùng được; D4, D600, A7 dùng PCC.
   - Chuỗi Milky Way có tiền cảnh và pano chưa có bước cân màu theo danh mục. Phải thêm cho dự án mới rồi đưa chủ dự án xem màu trước.
   - ĐÃ SỬA: thiếu danh mục định vị thì nhật ký nói đúng lý do, không còn đổ cho ảnh ít sao.
3. **Bỏ `pyscript`.** Chạy Cosmic Clarity (hoặc thứ thay nó) bằng Python của app thay vì venv của Siril, vì venv đó cần mạng và torch.
   Phải khớp gate M31. Chỉ làm khi đã có quyền dùng model.
4. **Thử trên Windows sạch** (Windows Sandbox cần bản Pro, máy này là Home, nên cần máy khác hoặc máy ảo), rồi gửi 2–3 người.
5. **Trình cài (đã làm 2026-12-22: `setup/build_installer.py`), tự cập nhật (2026-12-23: `updates.py`, `setup/release.py`), ký số của Windows, trang tải.** Mở repo hoặc gửi kèm mã nguồn trước khi đưa app cho bất kỳ ai (GPL).

Bước 1 và 2 không phụ thuộc câu trả lời về giấy phép.

## Phương án nếu SetiAstro không đồng ý

- Để người dùng tự làm nét, khử nhiễu ở phần mềm khác, app nhận ảnh đã xử lý.
- Khử nhiễu bằng lệnh có sẵn của Siril hoặc GraXpert (phần mềm GPL-3.0; giấy phép model của nó chưa kiểm). Ảnh sẽ khác, phải để chủ dự án duyệt gu.
- Thay StarNet2: đã có bản tự viết chạy thử tốt, xem [tach-sao.md](tach-sao.md). Trên mạng mới thấy `code2k13/starreduction` (MIT, đã ngừng từ 2023), chưa thử chất lượng.

## Nguồn

- StarNet2: `LICENSE.txt` trong bản 2.6.2 trên máy; <https://starnetastro.com/cli-tools/starnet/>
- SASpro README, mục License: <https://github.com/setiastro/setiastrosuitepro>
- Mirror model: <https://huggingface.co/ajekb78/cc_models_mirror>
- Siril portable: <https://siril.readthedocs.io/en/latest/installation/windows.html>, <https://siril.org/download/>
- Gaia: <https://zenodo.org/records/14738271> (SPCC), <https://zenodo.org/records/24910089> (định vị)
- PyInstaller và diệt virus: <https://discuss.python.org/t/pyinstaller-false-positive/43171>
