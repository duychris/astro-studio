# Bàn giao

Cập nhật: 2026-12-18, Claude. Ghi đè file này khi trạng thái đổi; lịch sử nằm ở [CHANGELOG.md](CHANGELOG.md).

## Đang dở: tăng tốc làm nét / khử nhiễu (Claude, đã commit 2026-12-18, còn vài việc đo)

Đã làm (chi tiết xem [memory/ai-cpu-hay-card.md](../memory/ai-cpu-hay-card.md)):
- Tham số `device` cho `sharpen` và `denoise`. Không có khoá thì là `auto` (cũ: dùng card, tức Intel UHD qua DirectML).
  Giá trị `fastest` đo một ô trên card và trên CPU một lần mỗi máy, rồi dùng cách nhanh hơn; kết quả lưu ở
  `astrostudio_device.json` trong thư mục model. Dự án mới dùng `fastest`; dự án cũ và gate giữ `auto`.
  Đổi sang CPU thì M31 lệch tối đa 324/65535 ở vài điểm nhiễu nền (mắt không thấy), nên không đổi mặc định của dự án cũ.
- `lite: true` (nút Đẹp/Nhanh) dùng bản AI nhẹ. Model đơn sắc nhẹ được tự xuất sang ONNX ở lần chạy đầu.
- `off: true` tắt hẳn bước AI: ảnh đi thẳng sang bước sau.
- Trang Chạy: ô bật/tắt "Làm nét AI" / "Khử nhiễu AI", cảnh báo thời gian dự kiến theo phần cứng
  (`astrostudio/aispeed.py`: đọc tên CPU/card, số luồng, thời gian đo một ô, cỡ ảnh lấy từ FITS của bước trước).
- Gate có 3 luật mới (`device` của dự án mới, `auto` giữ như cũ, `off` cho ảnh đi qua). Patch vendor đã tạo lại và kiểm.

VERIFIED: gate nhanh PASS (M31 và Orion lệch 0); M31 chạy với card cho kết quả trùng ảnh đã duyệt (lệch 0);
ảnh chụp offscreen trang Chạy (bật, tắt, Nhanh) đúng; 3 luật gate PASS sau khi thêm `off`.

Số đo (i9-10880H, 16 luồng, Intel UHD):

| Bước | M42 Dwarf 8 MP: card → CPU | D600 24 MP: CPU |
|---|---|---|
| Làm nét | 231 → 187 giây | 546 giây |
| Khử nhiễu | 636 → 437 giây (bản nhẹ: khoảng 2,5 lần nhanh hơn) | 1577 giây* |
| Cả chuỗi D600 | | 2467 giây, ra `M42_D600\output\final*` |

\* Hai phiên khác chạy việc nặng từ 18:15 đến 18:28 trong lúc đo, nên con số thật có thể nhỏ hơn.

PENDING:
- Đo chế độ Nhanh trên D600: đặt `lite: true` cho denoise và đổi tên xuất thành `final_nhanh` để không ghi đè, rồi chạy từ denoise.
- Chạy lại `gate/run_gate.py --full` với code cuối (dự kiến PASS vì gate dùng `auto`).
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
- `gate/run_gate.py --full` ở thư mục mới: chưa chạy. Bản nhanh: VERIFIED, M31 và Orion khớp 100 %.
- Chờ chủ dự án chấm ảnh: `M42_Astro_v2` và `Orion_A7_v2` trong `C:\Users\admin\Pictures\AstroStudio\<dự án>\output`.

## Đã xong (VERIFIED)

Engine + CLI, giao diện 7 bước, nhập RAW máy ảnh / Dwarf / FITS đã stack, thanh trượt kiểu Lightroom, xem trước từng bước,
% tiến trình thật, nút Dừng tắt hết tiến trình con, tự san nền khi máy ảnh không có flat.

## Sau đó

Theo [roadmap.md](roadmap.md). Bộ cài kèm mọi công cụ là đích của v1.0; trước đó phải kiểm giấy phép, xem [THIRD_PARTY.md](../THIRD_PARTY.md).
