# Ký số bản Windows

Tra ngày 2026-12-31. Mục đích: Windows SmartScreen không doạ người lạ khi mở bộ cài.

## Chọn SignPath Foundation

Miễn phí cho mã nguồn mở, ký bằng chứng chỉ của họ. Điều kiện ([signpath.org/terms](https://signpath.org/terms)) và chỗ app đang đứng:

| Họ đòi | App |
|---|---|
| Giấy phép OSI cho mọi thành phần, không có phần đóng | GPL-3.0. **Cần hỏi họ:** bản đồ Hα và bụi trong `skyplates.bin` không thấy ghi giấy phép (xem `THIRD_PARTY.md`) |
| Dựng tự động, kiểm được từ mã nguồn | `.github/workflows/windows.yml` |
| Chỉ ký file dựng từ mã của mình; file của bên khác để nguyên | Ký `SkyRadar Astro Studio.exe` và bộ cài. Không ký Python, Qt, LibRaw, FFmpeg |
| Tên và số bản trong file được ký | Có ở bộ cài và ở file .exe mở app |
| Đã phát hành, có trang mô tả, đang được bảo trì | Có |
| Bật xác thực hai lớp ở GitHub và SignPath | Chủ dự án tự kiểm |
| Mục "Code signing policy" ở trang chủ và trang tải, ghi ai duyệt và app gửi dữ liệu gì | Chưa. Viết khi nộp đơn, đừng ghi "đã ký bởi SignPath" trước khi được nhận |
| Người duyệt bấm đồng ý cho từng bản | Chủ dự án |

Họ xét uy tín của dự án và có quyền từ chối.

## Khi được nhận

1. Chủ dự án thêm khoá API của SignPath vào Secrets của repo. Không ghi khoá vào repo.
2. Thêm bước ký vào `windows.yml`: ký file .exe trước khi đóng `.zip` và bộ cài, rồi ký bộ cài.
3. `setup/release.py` phát hành đúng file đã ký tải từ GitHub, không dựng lại trên máy, vì ký xong thì mã kiểm đổi.
4. Sửa chữ "Unsigned", "chưa ký" ở hai trang chủ và README. `release.py` tìm chữ "Unsigned" khi sửa trang nên phải sửa cả mẫu tìm đó.
