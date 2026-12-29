# Phần mềm và dữ liệu của bên khác / Third-party software and data

SkyRadar Astro Studio là dự án độc lập, không phải sản phẩm của nhóm Siril, Riverbank, Qt hay ESA, và không được các bên đó bảo trợ.
Code của app theo **GPL-3.0-or-later** ([LICENSE](LICENSE)). Mã nguồn: <https://github.com/duychris/astro-studio>.
Mỗi bản dựng ghi commit của nó trong `bundle.json` và phiên bản từng gói trong `app/PACKAGES.txt`.

*SkyRadar Astro Studio is an independent project. Its own code is GPL-3.0-or-later; the source is at the address above.*

## Đi kèm bộ cài / Bundled with the installer

| Thành phần | Dùng để | Giấy phép | Mã nguồn |
|---|---|---|---|
| LibRaw 0.22.1 (`astrostudio/libraw/libraw-25.dll`) | Đọc file RAW; gọi qua giao diện C | LGPL-2.1 hoặc CDDL-1.0 | <https://github.com/LibRaw/LibRaw/tree/0.22.1>; gói MSYS2: <https://packages.msys2.org/base/mingw-w64-libraw> |
| Thư viện LibRaw cần, cùng thư mục: Little CMS 2, libjpeg-turbo, zlib, winpthreads, libgcc, libstdc++, libgomp | Đi cùng LibRaw, giữ nguyên | MIT; IJG và BSD-3-Clause; Zlib; MIT; ba thư viện GCC: GPL-3.0 với GCC Runtime Library Exception | Các gói MSYS2: <https://packages.msys2.org/> |
| Dữ liệu cảm biến SPCC của Siril (`astrostudio/data/spcc`) | Cân màu theo cảm biến | GPL-3.0 | <https://gitlab.com/free-astro/siril-spcc-database> |
| Bản đồ khí hydro (Hα) của Finkbeiner 2003, ghép từ WHAM, VTSS, SHASSA; đã thu nhỏ (`astrostudio/skyplates.bin`) | Tìm chỗ có Ha trong ảnh đã định vị | Không thấy giấy phép ghi rõ; chủ dự án đã hỏi và chốt 2026-12-29: được dùng, phải ghi nguồn | Finkbeiner 2003, ApJS 146, 407; lấy qua NASA LAMBDA: <https://lambda.gsfc.nasa.gov> |
| Bản đồ bụi của Schlegel, Finkbeiner & Davis 1998; đã thu nhỏ, cùng tệp | Hình dạng dải Ngân Hà và các khe bụi | Như trên | Schlegel, Finkbeiner & Davis 1998, ApJ 500, 525; lấy qua NASA LAMBDA |
| Danh mục sao sáng và thiên thể của Siril 1.4.5 (`astrostudio/data/catalogue`: Messier, NGC, IC, LDN, Sh2, sao có tên) | Tra tên đối tượng, định vị khung rộng | GPL-3.0-or-later | <https://gitlab.com/free-astro/siril/-/tree/1.4.5> |
| Bảng thiên thể OpenNGC của Mattia Verga và cộng sự (`astrostudio/data/objects.tsv`); đã chọn lọc, rút gọn, xếp hạng. Bảng này giữ nguyên giấy phép CC BY-SA 4.0 | Ghi tên vật thể lên ảnh xuất | CC BY-SA 4.0: <https://creativecommons.org/licenses/by-sa/4.0/> | <https://github.com/mattiaverga/OpenNGC> |
| FFmpeg 9.1, bản Windows của gyan.dev (`release-full`, gồm x264) | Xuất video timelapse MP4; gọi qua `ffmpeg.exe` | GPL-3.0 | <https://github.com/FFmpeg/FFmpeg/commit/74e4393595>; bản dựng và các thư viện bên trong: <https://www.gyan.dev/ffmpeg/builds/> |
| Python 3.12.9 | Chạy app | PSF-2.0 | <https://www.python.org/downloads/release/python-3129/> |
| PyQt6 6.12.1 (Riverbank) | Giao diện | GPL-3.0-only | <https://pypi.org/project/PyQt6/6.12.1/> |
| Qt 6.12.1 (gói PyQt6-Qt6) | Giao diện | LGPL-3.0 | <https://download.qt.io/official_releases/qt/6.12/6.12.1/single/> |
| PyQt6-sip 13.13.1 | Giao diện | BSD-2-Clause | <https://pypi.org/project/PyQt6-sip/> |
| NumPy 2.5.5 | Tính toán | BSD-3-Clause và các giấy phép đi kèm | <https://pypi.org/project/numpy/2.5.5/> |
| SciPy 1.18.1 | Tính toán | BSD-3-Clause | <https://pypi.org/project/scipy/1.18.1/> |
| OpenCV (opencv-python 5.1.0.95) | Xử lý ảnh | Apache-2.0 | <https://pypi.org/project/opencv-python/5.1.0.95/> |
| Astropy 8.0.3, astropy-iers-data, PyERFA 2.0.1.5 | Toạ độ, FITS | BSD-3-Clause | <https://pypi.org/project/astropy/8.0.3/> |
| Numba 0.68.1 | Biên dịch phần ghép ảnh, giải màu, căn sao của app | BSD-2-Clause | <https://pypi.org/project/numba/0.68.1/> |
| llvmlite 0.50.0 (gồm LLVM) | Numba cần | BSD-2-Clause; LLVM: Apache-2.0 với ngoại lệ LLVM | <https://pypi.org/project/llvmlite/0.50.0/> |
| certifi 2026.11.20 | Chứng chỉ khi tải dữ liệu | MPL-2.0 | <https://pypi.org/project/certifi/2026.11.20/> |
| PyYAML 6.0.5, packaging 26.4 | Astropy cần | MIT; Apache-2.0 hoặc BSD-2-Clause | <https://pypi.org/project/PyYAML/6.0.5/>, <https://pypi.org/project/packaging/26.4/> |

Bản cho Mac và Linux dùng cùng phiên bản, trừ: Python 3.12.16 của [python-build-standalone](https://github.com/astral-sh/python-build-standalone/releases/tag/20261215);
LibRaw 0.22.1 (kèm libjpeg-turbo 3.2.2, không có Little CMS và các thư viện GCC) và FFmpeg 9.1 với x264 dựng từ mã nguồn gốc bằng `setup/native.sh`,
commit từng phần ghi trong tệp đó. Bản cho Mac Intel lấy Numba, llvmlite từ [conda-forge](https://conda-forge.org), kèm Zstandard 1.5.7 (BSD-3-Clause).
Bản cho Linux dùng `opencv-python-headless` 5.1.0.95, kèm các thư viện xcb-util và libxkbcommon của Ubuntu 22.04 (MIT/X11, giấy phép trong `PyQt6/Qt6/lib/licences`)
và phần mở đầu của AppImage ([type2-runtime 20251108](https://github.com/AppImage/type2-runtime/releases/tag/20251108), MIT).

Các phần trên không bị sửa mã. Bản dựng chỉ bỏ bớt tệp không dùng (xem `setup/build_portable.py`). Văn bản giấy phép nằm trong
`python/Lib/site-packages/*.dist-info`, `python/LICENSE.txt`, `ffmpeg/LICENSE`, `astrostudio/libraw/LICENSE.LGPL` và `astrostudio/data/spcc/LICENSE.md`.

Phần giải màu Bayer (`astrostudio/debayer.py`) viết lại theo thuật toán RCD của Luis Sanz Rodríguez (GPL-3.0, <https://github.com/LuisSR/RCD-Demosaicing>).
Tới bản 0.3.8 app đi kèm và gọi Siril; từ 0.3.9 thì không.

## Không đi kèm / Not bundled

| Thành phần | Cách dùng | Giấy phép |
|---|---|---|
| Danh mục sao Gaia DR4 rút gọn cho Siril ([10.5281/zenodo.24910089](https://doi.org/10.5281/zenodo.24910089)) | App hỏi rồi tải từ Zenodo (1,2 GB) để định vị sao | Trang Zenodo không ghi giấy phép (kiểm 2026-12-23), nên app không phân phối lại |
| Danh mục phổ sao Gaia DR3 cho Siril ([10.5281/zenodo.14738271](https://doi.org/10.5281/zenodo.14738271)) | Không bắt buộc, tự cài bằng `setup/install_gaia.py` | CC BY 4.0 |
| Model SAM 2.1 tiny của Meta, bản ONNX do vietanhdev xuất ([Hugging Face](https://huggingface.co/vietanhdev/segment-anything-2.1-onnx-models)) | Không bắt buộc. Người dùng bấm tải trong app (117 MB) để app tô sẵn vùng đất | Apache-2.0 |

Danh mục Gaia trên Zenodo do Ian Cass, Adrian Knagg-Baugh, Cécile Melis, Cyril Richard và Vincent Hourdin (bản DR4) soạn từ dữ liệu của ESA Gaia.
Dữ liệu gốc: ESA, sứ mệnh Gaia (<https://www.cosmos.esa.int/gaia>), xử lý bởi Gaia DPAC.

Thư viện thêm vào sau phải hợp GPL-3 (MIT, BSD, Apache-2.0, LGPL, GPL đều được) và phải thêm một dòng ở đây.
