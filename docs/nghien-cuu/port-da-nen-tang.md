# Port sang macOS, Linux, Android, iOS

Claude, 2026-12-25. Xét trên `main` (ed53fed, bản 0.3.9, đã bỏ Siril). Lúc viết chưa sửa dòng code nào.
Cập nhật 2026-12-26: Mac chip Apple, Mac chip Intel và Linux x86_64 đã làm, mục "Đã làm" ở dưới. Các bảng khác giữ như lúc nghiên cứu.

## Kết luận

| Nền tảng | Khả năng | Cách làm |
|---|---|---|
| Linux x86_64 | Cao | Giữ code, sửa ít chỗ, đóng AppImage |
| macOS chip Apple | Cao | Giữ code, sửa như Linux, thêm ký và công chứng của Apple |
| macOS chip Intel | Được, hạn ngắn | PyPI không còn Numba cho Mac Intel từ 0.63 nhưng conda-forge vẫn dựng đúng bản app dùng (kết luận đầu là "không nên", đã sửa) |
| Android | Phải viết lại phần lớn | Giao diện mới, engine C++ |
| iOS, iPadOS | Phải viết lại, còn vướng giấy phép | Như Android, thêm chuyện GPL với App Store. iPad chung nền với iPhone nên không dùng lại được app Mac, nhưng màn hình lớn, máy chip M có 8 GB RAM trở lên: làm di động thì nên bắt đầu từ iPad |

## Đã làm (2026-12-26)

- **Linux**: một file AppImage, dựng trên Ubuntu 22.04 (`setup/build_linux.py`). Có sẵn libxcb-cursor và các thư viện xcb phụ, vì nhiều bản Linux không cài sẵn; driver đồ hoạ, phông và X11 lấy của máy.
  Trên Linux dùng `opencv-python-headless`: bản `opencv-python` đòi thêm libxcb của máy, thiếu là engine không chạy (thấy ở lượt thử trên sáu bản Linux).
- **Mac Intel**: `.dmg` riêng, cùng kịch bản với chip Apple (`setup/build_mac.py`). Numba 0.68.1, llvmlite 0.50.0 và zstd lấy từ conda-forge, khoá bằng SHA-256.
- Hạn của Mac Intel: opencv cần macOS 15, tức máy đời khoảng 2018 tới 2020; macOS 26 là bản cuối cho chip Intel; máy `macos-15-intel` của GitHub dự kiến ngừng khoảng mùa thu 2027.
- Chưa làm cho Linux: đổi màu theo hồ sơ màn hình (Windows và Mac có), máy chip ARM.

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

Chủ dự án chốt 2026-12-26: iPad trước, iPhone sau, app viết mới ở dự án riêng, không dùng mã GPL của người khác. Không làm Android.

## Nguồn

- <https://numba.readthedocs.io/en/stable/reference/support_tiers.html>
- <https://doc.qt.io/qtforpython-6/deployment/deployment-pyside6-ios-deploy.html>
- <https://doc.qt.io/qtforpython-6/deployment/deployment-pyside6-android-deploy.html>
- <https://docs.flathub.org/docs/for-app-authors/requirements>
- <https://www.fsf.org/blogs/licensing/more-about-the-app-store-gpl-enforcement>
- <https://developer.apple.com/app-store/review/guidelines/>
- <https://developer.apple.com/support/compare-memberships/>
- <https://eclecticlight.co/2024/08/10/gatekeeper-and-notarization-in-sequoia/>
