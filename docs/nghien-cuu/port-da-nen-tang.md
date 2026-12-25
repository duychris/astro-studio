# Port sang macOS, Linux, Android, iOS

Claude, 2026-12-25. Xét trên `main` (ed53fed, bản 0.3.9, đã bỏ Siril). Chưa sửa dòng code nào.

## Kết luận

| Nền tảng | Khả năng | Cách làm |
|---|---|---|
| Linux x86_64 | Cao | Giữ code, sửa ít chỗ, đóng AppImage |
| macOS chip Apple | Cao | Giữ code, sửa như Linux, thêm ký và công chứng của Apple |
| macOS chip Intel | Không nên | Numba không còn bản dựng cho Mac Intel từ 0.64 |
| Android | Phải viết lại phần lớn | Giao diện mới, engine C++ |
| iOS | Phải viết lại, còn vướng giấy phép | Như Android, thêm chuyện GPL với App Store |

## Đã kiểm

- VERIFIED: chạy trên Windows nhưng gỡ `winreg`, `msvcrt`, `ctypes.windll`, `ctypes.WinDLL`, `APPDATA`, `LOCALAPPDATA`: 84/84 module nạp được.
  Đây chỉ là nạp module, chưa phải chạy một dự án trên macOS hay Linux.
- VERIFIED (PyPI, 2026-12-25): numpy, scipy, astropy, opencv-python, PyQt6, numba, llvmlite đều có bản dựng cho macOS arm64 và Linux x86_64.
- VERIFIED: các bản mới nhất của numpy, scipy, opencv-python, astropy, numba, llvmlite, PyQt6 trên PyPI không có bản dựng nào cho Android hay iOS.
- PENDING: chưa có máy Mac, máy này chưa cài bản Linux nào trong WSL.

## Việc phải sửa cho macOS và Linux

| Chỗ | Vấn đề | Hướng sửa |
|---|---|---|
| `gui/pages/run.py:424` | Nút Dừng gọi `taskkill`, máy khác không có lệnh này | Chạy engine trong nhóm tiến trình riêng, dừng cả nhóm |
| `winjob.py` | Ngoài Windows không làm gì, FFmpeg có thể còn chạy khi app tắt đột ngột | Như trên |
| `updates.py` | Chỉ nhận `.exe`, gọi trình cài Inno, `DETACHED_PROCESS` | `update.json` có mục cho từng hệ; giai đoạn đầu chỉ báo có bản mới và mở trang tải |
| `tools.py:9`, `tools.py:13`, `compiled.py:5` | Thiếu `APPDATA` thì ghi thẳng vào thư mục nhà | `~/Library/Application Support`, `~/.config`, `~/.cache` |
| `tools.py:29` | Ghi cứng `ffmpeg.exe` | Chọn tên theo hệ |
| `frames.py:36` | macOS không cho biết RAM trống theo cách đang hỏi, app coi như có 4 GB nên chạy ít luồng | Hỏi `sysctl` / `vm_stat` |
| `libraw/` | Mới có DLL Windows; `raw.py` đã biết tìm `.so`, `.dylib` | Dựng LibRaw 0.22.1 cho từng hệ |
| `gui/theme.py:12` | Phông Segoe UI Variable, Cascadia Mono chỉ có trên Windows | Phông theo hệ, xem lại bố cục |
| `gui/app.py` | Chú thích ghi Ctrl; Qt tự đổi phím sang Cmd nhưng chữ trong chú thích thì không | Lấy chữ từ `QKeySequence` |
| `setup/build_portable.py`, `astro-studio.iss` | Chỉ đóng gói Windows | Kịch bản riêng: AppImage, `.app` trong `.dmg` |
| `gate/` | M31 phải khớp từng pixel; chip ARM có thể làm tròn khác (ASSUMPTION) | Đo trước, rồi chủ dự án chốt ngưỡng cho Mac |

## Giới hạn hệ điều hành

- Linux: PyQt6 6.12.1 cần glibc 2.34 (x86_64) hoặc 2.39 (ARM), tức Ubuntu 22.04 hoặc 24.04 trở lên.
- macOS: opencv-python 5.1.0.95 cần macOS 15; bản 5.0.0.93 cần macOS 13. PyQt6 6.12.1 cần macOS 14.
- Apple Developer Program 99 USD mỗi năm. Không ký thì từ macOS 15 người dùng phải vào System Settings, bấm Open Anyway và nhập mật khẩu quản trị.
- Numba biên dịch lúc chạy nên bản Mac đã ký phải xin quyền `allow-jit` (ASSUMPTION, chưa thử).
- **Flathub**: phải khai mã do AI viết; tệp manifest không được có phần do AI viết; AI không được mở hay viết yêu cầu gửi app. Vì vậy chọn AppImage tải từ trang.

## Vì sao điện thoại phải viết lại

- PyQt6 không có bản dựng cho Android, iOS. PySide6 có công cụ cho cả hai, nhưng tài liệu bản iOS nói gói Python ngoài chưa được hỗ trợ.
- Numba cần biên dịch lúc chạy. App Store cấm app tải hay chạy mã làm đổi tính năng (mục 2.5.2). 9 hàm Numba (`debayer.py`, `frames.py`, `ownstack.py`) phải viết lại bằng C++.
- scipy, astropy không có bản cho điện thoại; engine khoảng 20.000 dòng dùng chúng ở nhiều chỗ.
- Giao diện khoảng 12.800 dòng (gồm 2.000 dòng dịch) làm cho màn hình lớn và chuột.
- Ảnh 24 MP ba màu dạng float32 chiếm 288 MB mỗi bản. Thư mục cache của dự án thật trên máy này từ 1,3 tới 5,2 GB. Danh mục Gaia tải 1,2 GB.
- GPL: FSF cho rằng điều khoản App Store trái với mọi phiên bản GPL (bài viết từ 2010). Chủ dự án cho phép được với code của mình, nhưng không thay được cho PyQt6 (GPL), thuật toán RCD và dữ liệu Siril.

## Thứ tự đề xuất

1. Sửa các chỗ trong bảng trên; bản Windows không đổi kết quả.
2. Linux trước: chạy gate và một dự án RAW thật, đóng AppImage. Không tốn phí, lộ gần hết lỗi chung với Mac.
3. macOS chip Apple: cần một máy Mac để xem giao diện thật; có người dùng rồi hãy trả phí ký.
4. Điện thoại: không port. Nếu cần thì làm app kèm nhỏ (xem kết quả, theo dõi tiến độ), là dự án riêng.

## Nguồn

- <https://numba.readthedocs.io/en/stable/reference/support_tiers.html>
- <https://doc.qt.io/qtforpython-6/deployment/deployment-pyside6-ios-deploy.html>
- <https://doc.qt.io/qtforpython-6/deployment/deployment-pyside6-android-deploy.html>
- <https://docs.flathub.org/docs/for-app-authors/requirements>
- <https://www.fsf.org/blogs/licensing/more-about-the-app-store-gpl-enforcement>
- <https://developer.apple.com/app-store/review/guidelines/>
- <https://developer.apple.com/support/compare-memberships/>
- <https://eclecticlight.co/2024/08/10/gatekeeper-and-notarization-in-sequoia/>
