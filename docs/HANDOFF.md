# Bàn giao

Cập nhật: 2026-12-18, Claude. Ghi đè file này khi trạng thái đổi; lịch sử nằm ở [CHANGELOG.md](CHANGELOG.md).

## Đang dở: làm nét và khử nhiễu quá chậm (PENDING, chưa sửa dòng nào)

Chủ dự án nói hai bước này quá tốn thời gian. Cần: nhanh hơn rõ mà mắt không thấy kém đi, đưa vào app, rồi đo trên bộ RAW thật.

Đã đo trên máy này (i9-10880H 8 nhân, Intel UHD, RAM 32 GB):

| Bước | 8 MP (Dwarf) | 24 MP (Sony A7) |
|---|---|---|
| Làm nét | 457 giây | 823 giây; 1694 giây khi máy chạy việc khác |
| Khử nhiễu | 1098 giây | 1812 giây |
| StarNet (để so) | 131–187 giây | |

Biết chắc: Cosmic Clarity đang tự chọn ONNX chạy DirectML trên Intel UHD (xem `step.ssf.log` của bước), ô 512 px, gối 64 px.
Cờ của script vendor có sẵn: `--cpu`, `--tile-size`, `--overlap`, `--lite` (bản khử nhiễu nhẹ).

Ý tưởng chưa thử, xếp theo thứ tự nên làm. Đo trên một vùng cắt nhỏ trước, đừng chạy cả ảnh:
1. So tốc độ một ô: ONNX trên CPU, torch trên CPU (8 luồng), DirectML. Ba cách phải ra ảnh gần như trùng nhau.
2. Bản `--lite` cho khử nhiễu. Model màu có ONNX, model đơn sắc chỉ có `.pth`.
3. Bỏ qua ô chỉ có nền trời khi làm nét; giảm phần gối.
4. Chế độ "Nhanh / Đẹp" trong app; chế độ nhanh có thể dùng khử nhiễu sẵn có của Siril.
5. OpenVINO cho Intel: phải tải thêm, **hỏi trước**.

Giữ cache cũ: thêm tham số mới tuỳ chọn, không tăng `version` nếu mặc định không đổi.

## Chưa kiểm

- Chạy trọn bộ RAW máy ảnh có bước `flatten_bg`: PENDING. Dữ liệu thử: 7 file NEF (Nikon D600, đối tượng M42) ở
  `C:\Users\admin\SynologyDrive\Pictures\drive-download-20261217T105230Z-1-001`. Từng bước riêng thì đã chạy được.
- `gate/run_gate.py --full` ở thư mục mới: chưa chạy. Bản nhanh: VERIFIED, M31 và Orion khớp 100 %.
- Chờ chủ dự án chấm ảnh: `M42_Astro_v2` và `Orion_A7_v2` trong `C:\Users\admin\Pictures\AstroStudio\<dự án>\output`.

## Đã xong (VERIFIED)

Engine + CLI, giao diện 7 bước, nhập RAW máy ảnh / Dwarf / FITS đã stack, thanh trượt kiểu Lightroom, xem trước từng bước,
% tiến trình thật, nút Dừng tắt hết tiến trình con, tự san nền khi máy ảnh không có flat.

## Sau đó

Theo [roadmap.md](roadmap.md). Bộ cài kèm mọi công cụ là đích của v1.0; trước đó phải kiểm giấy phép, xem [THIRD_PARTY.md](../THIRD_PARTY.md).

## Nhánh `feature/khop-pixel-wcs`: khớp pixel mọi máy, mọi đêm (tính năng 3)

Làm ở worktree `.claude/worktrees/khop-pixel`, chưa gộp vào main, chưa đẩy lên GitHub. Thứ tự chủ dự án chốt: 3 → 1 (pano), 2 sau.

Dùng: trang Nhập → "Ghép stack có sẵn", hoặc `new <dir> --stacks a.fits b.fits --align wcs [--frame union] [--ref N]`.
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
- Gộp vào main: `stages.py` và `gate/run_gate.py` cũng đang bị phiên tăng tốc AI sửa (khác hàm). Phải chạy gate sau khi gộp.

Biết thêm: với cặp Dwarf và A7 này, sao của Dwarf có quầng to hơn và ít sao mờ hơn, nên ghép vào chưa chắc đẹp hơn. Đó là
chất lượng dữ liệu, không phải lỗi khớp. Có thể thêm thanh trọng số riêng cho từng stack.

## Nhánh `feature/tach-vung`: tách Ha / RGB / nền để chỉnh riêng (tính năng 2)

Làm ở worktree `.claude/worktrees/tach-vung`, nối tiếp nhánh `feature/khop-pixel-wcs` (cần `ASTRO_GATE_DATA` của nhánh
đó để chạy gate từ worktree). Chưa gộp vào main, chưa đẩy lên GitHub.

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
- Chủ dự án chưa xem, chưa chấm gu.
- Ảnh chụp kính lọc dual-band (Ha + OIII) chưa thử: khi đó nên tách thẳng theo kênh thay vì R − k·G.
- Có thể thêm: xuất từng lớp ra TIF riêng để chỉnh trong Photoshop.
- Gộp: `main` đã có màn Nhập hai chế độ (commit 79912e0) đụng phần trang Nhập của nhánh tính năng 3. Gộp tính
  năng 3 trước, rồi tới nhánh này.
