# Gate — kiểm ảnh đã duyệt không bị đổi

`run_gate.py` chạy lại bước hoàn thiện của M31 và Orion rồi so với bản đã duyệt. M31 phải khớp từng pixel, Orion lệch tối đa 2/65535.
`--full` chạy cả chuỗi M31 từ 4 stack (có AI). Trên máy khác, kết quả AI có thể lệch nhẹ vì khác phần cứng.

`gate/data/` (khoảng 1,2 GB) chỉ nằm trên PC Windows của chủ dự án, không lên git:

```
data/m31/      a04_dn.fits  starless_a04_dn.fits  stack_b1..b4.fits
data/orion/    s04_dn.fit   starless_s04_dn.fit
data/approved/ M31_16bit.tif  Orion_16bit.tif
```

Đừng xoá thư mục này: đó là bản chuẩn duy nhất. Không có nó thì gate chỉ kiểm phần luật.

| File | Dùng để |
|---|---|
| `m31_fast.json`, `orion.json`, `m31_full.json` | Chuỗi bước đã duyệt, `run_gate.py` dùng |
| `dwarf_smoke.json`, `m42_astro.json` | Thử stack Dwarf 3 từ frame gốc (cần file trong Synology Drive, phải tải về trước) |
| `components_synthetic.py` | Kiểm tách Ha / RGB trên ảnh giả lập: tìm đúng Ha, không lấy tinh vân phản xạ, giữ sao và nền. `run_gate.py` gọi trong phần luật |
| `wcs_synthetic.py` | Kiểm ghép theo plate solve trên hai "máy" giả lập (khác tỉ lệ, xoay, lật, méo). Không cần dữ liệu; `run_gate.py` gọi trong phần luật |
| `mosaic_synthetic.py` | Kiểm nhận diện và ghép mosaic trên trời giả lập. Không cần dữ liệu; `run_gate.py` gọi trong phần luật |
| `gui_mosaic.py` | Trang Nhập ảnh với một thư mục nhiều ô và các stack có sẵn: app tự nhận, chụp màn hình (offscreen) |
| `badframes_synthetic.py` | Kiểm bước tìm ảnh bị ánh sáng lạ trên nền trời giả lập. Không cần dữ liệu; `run_gate.py` gọi trong phần luật |
| `gui_badframes.py` | Danh sách ảnh nghi hỏng ở trang Nhập ảnh và Kiểm tra khung, chụp màn hình (offscreen) |
| `gui_stackfile.py <dự án> <thư mục mới>` | Nút xuất ảnh đã ghép ở trang Chạy, trên bản thay thế của dự án (thêm `window` để mở cửa sổ thật) |
| `star_removal.py` | Đo tách sao tự viết trên năm cảnh sao giả, khoảng 2 phút. Chạy khi sửa `starless.py` |
| `gui_starless.py <dự án cũ> <thư mục mới>` | Nút đổi từ StarNet2 sang cách của app, rồi chạy tới ảnh xuất (thêm `window` để mở cửa sổ thật, `look` để không chạy) |
| `gui_data.py <thư mục trống>` | Khối tải danh mục sao trong app: mời tải, tiến độ, dừng, tải tiếp, lỗi, xong rồi định vị lại (máy chủ giả, không ra mạng) |
| `portable.py [thư mục] [--image ảnh]` | Kiểm bản standalone với hồ sơ người dùng trống: chỉ dùng file của nó, Siril chạy, cửa sổ mở. `--image` chạy trọn một dự án |
| `compare.py a b` | So hai ảnh bất kỳ, in PSNR |
| `gui_next.py <dự án đã xong> <thư mục mới>` | Nút "Tiếp" qua các trang, trên bản thay thế của dự án (thêm `window` để mở cửa sổ thật; thêm dự án khác để xem đường đi) |
| `gui_delete.py <thư mục mới>` | Nút "Xoá dự án" trên các dự án giả tự tạo (thêm `window` để mở cửa sổ thật và thử Thùng rác thật) |
| `gui_shots.py <dự án> <thư mục ra>` | Mở app ẩn, chụp cả 7 trang |
| `gui_finish.py <dự án> <thư mục ra>` | Thử thanh trượt |
| `gui_import.py <thư mục RAW> <file.png>` | Thử trang Nhập |
| `gui_progress.py <dự án> <thư mục ra>` | Thử thanh tiến trình; dự án phải có `01_sharpen`, và bước đó sẽ chạy lại |

Các script `gui_*` cần `$env:PYTHONPATH='.'` và `$env:PYTHONIOENCODING='utf-8'`.
