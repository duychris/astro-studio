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

- Màn Nhập hai chế độ Mở ảnh / Stack (2026-12-18, commit 79912e0): VERIFIED bằng ảnh chụp offscreen và chạy load + bge trên
  `Downloads\result (1).fit` (ảnh Ngân Hà có tiền cảnh, Siril 1.2.4, 22 frame, không ghi máy ảnh/tiêu cự/toạ độ).
  Chưa kiểm: kéo thả thật từ Explorer (mới thử qua `import_path`), và chuỗi đầy đủ với ảnh này: bước Định vị sao sẽ báo
  lỗi nếu không nhập đối tượng, vì file không có toạ độ.
- Chạy trọn bộ RAW máy ảnh có bước `flatten_bg`: PENDING. Dữ liệu thử: 7 file NEF (Nikon D600, đối tượng M42) ở
  `C:\Users\admin\SynologyDrive\Pictures\drive-download-20261217T105230Z-1-001`. Từng bước riêng thì đã chạy được.
- `gate/run_gate.py --full` ở thư mục mới: chưa chạy. Bản nhanh: VERIFIED, M31 và Orion khớp 100 %.
- Chờ chủ dự án chấm ảnh: `M42_Astro_v2` và `Orion_A7_v2` trong `C:\Users\admin\Pictures\AstroStudio\<dự án>\output`.

## Đã xong (VERIFIED)

Engine + CLI, giao diện 7 bước, nhập RAW máy ảnh / Dwarf / FITS đã stack, thanh trượt kiểu Lightroom, xem trước từng bước,
% tiến trình thật, nút Dừng tắt hết tiến trình con, tự san nền khi máy ảnh không có flat.

## Sau đó

Theo [roadmap.md](roadmap.md). Bộ cài kèm mọi công cụ là đích của v1.0; trước đó phải kiểm giấy phép, xem [THIRD_PARTY.md](../THIRD_PARTY.md).
