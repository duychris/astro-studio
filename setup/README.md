# Cài máy mới (Windows)

Xin phép chủ dự án trước khi tải. Bản đang dùng:

1. **Python 3.12** trong một môi trường riêng. Máy chủ dự án dùng `%LOCALAPPDATA%\siril\venv` (tạo từ thời app còn chạy Siril; Python gốc ở `C:\Program Files\Siril\python`, nên đừng gỡ Siril trên máy này). App không gọi Siril.
2. Gói Python trong venv đó: `PyQt6 6.12.1`, `numpy 2.5.5`, `astropy 8.0.3`, `opencv`, `scipy 1.18.1`,
   `numba 0.68.1` với `llvmlite 0.50.0` (bộ ghép ảnh của app, bắt buộc).
3. **FFmpeg** (bản GPL-3 có x264, để xuất video timelapse và đưa vào bộ cài): `winget install Gyan.FFmpeg`.
4. **Catalogue Gaia** để định vị và cân màu: `python -I setup/install_gaia.py "$env:LOCALAPPDATA\siril"`.
   Script chỉ tải các mảnh màu quanh Orion–Taurus và Andromeda; vùng trời khác phải thêm số mảnh vào danh sách trong file.

Xong thì chạy `python -s -m astrostudio tools`. Đường dẫn khác mặc định thì ghi vào `%APPDATA%\AstroStudio\tools.json`.

## Dựng bản standalone

```powershell
& "$env:LOCALAPPDATA\siril\venv\Scripts\python.exe" -s setup/build_portable.py
& "$env:LOCALAPPDATA\siril\venv\Scripts\python.exe" -s gate/portable.py
```

Lệnh đầu dựng `dist/SkyRadar Astro Studio/` (726 MB, gồm FFmpeg 231 MB, Numba và LLVM khoảng 135 MB; khoảng 30 giây, không tải gì), lệnh sau kiểm bản đó. Mở app bằng `SkyRadar Astro Studio.exe` trong thư mục.
Đóng thành file setup: `python -s setup/build_installer.py` (cần Inno Setup 6: `winget install JRSoftware.InnoSetup`), mất vài phút tới 10 phút.
Icon do `setup/make_icon.py` vẽ ra `astrostudio/gui/icon.ico`; chỉ chạy lại khi muốn đổi hình.
Mỗi lần dựng thay hẳn bản cũ trong `dist/`; script không đụng thư mục nào không phải do nó tạo. Còn thiếu gì: [standalone.md](../docs/nghien-cuu/standalone.md).

## Dựng bản Mac (chip Apple và chip Intel, macOS 15 trở lên)

Máy chủ dự án là Windows nên bản Mac dựng trên máy Mac của GitHub: `.github/workflows/mac.yml`, tự chạy khi đẩy nhánh `feat/mac`. Lấy tệp về:

```powershell
gh run download --name mac-arm64 --dir dist/mac
```

```powershell
gh run download --name mac-intel --dir dist/mac
```

GitHub hay hết máy chip Apple: lượt chờ quá 15 phút tự huỷ, báo "not acquired by Runner". Không phải lỗi app, chạy lại phần đó bằng `gh run rerun <số> --failed`.

`setup/native.sh` dựng LibRaw và FFmpeg, `setup/build_mac.py` ghép app và đóng `.dmg`, `gate/portable.py` và `gate/mac_window.py` kiểm. M31 và Orion không kiểm được ở đó vì `gate/data/` không lên git.

Ký và công chứng: tự bật khi repo có đủ năm Secrets (Settings, Secrets and variables, Actions). Đã có từ 2026-12-26; chứng chỉ hết hạn 2028-01-25. Bản gốc của khoá nằm ở `~/.astro-studio/mac` trên máy chủ dự án, không bao giờ vào repo. Chủ dự án tự chạy `dua-len-github.cmd` ở đó để đưa lên:

| Secret | Là gì |
|---|---|
| `MAC_CERT_P12` | Chứng chỉ "Developer ID Application" kèm khoá riêng, tệp `.p12` đổi sang base64 |
| `MAC_CERT_PASSWORD` | Mật khẩu của tệp `.p12` |
| `NOTARY_KEY_P8` | Nội dung tệp `.p8` của khoá App Store Connect API |
| `NOTARY_KEY_ID`, `NOTARY_ISSUER` | Key ID và Issuer ID của khoá đó |

Bản Mac không tự cài bản mới, chỉ báo khi `update.json` có mục `"mac"` (`release.py prepare` tự ghi, xem mục Linux bên dưới).

## Dựng bản Linux (AppImage, x86-64)

Cũng trên máy của GitHub: `.github/workflows/linux.yml`, tự chạy khi đẩy nhánh `feat/mac`. Dựng trên Ubuntu 22.04 vì dựng ở bản nào thì chỉ chạy từ bản đó trở lên. Lấy tệp về:

```powershell
gh run download --name linux --dir dist/linux
```

`setup/native.sh` dựng LibRaw và FFmpeg (chung với Mac), `setup/build_linux.py` ghép app và đóng AppImage, `gate/portable.py` và `gate/linux_window.py` kiểm; cửa sổ được mở thử trên bảy bản Linux trong Docker.
Bản Linux cũng chỉ báo có bản mới, khi `update.json` có mục `"linux"`. `release.py prepare` tự ghi `mac` và `linux` theo số bản của các file mà `site/public/index.html` đang dẫn tới, nên sửa link Mac, Linux trong trang trước khi chạy lệnh đó.

## Gửi bản mới cho người dùng

Phải được chủ dự án đồng ý trước: lệnh cuối đưa bản mới lên mạng, và mọi app đang dùng (từ 0.3.3) sẽ báo có bản mới ở lần mở sau.

1. Tăng `__version__` trong `astrostudio/__init__.py`, viết vài dòng "có gì mới" (vi, en) trong `setup/release_notes.json`, commit.
2. Dựng: `build_portable.py`, `gate/portable.py`, `build_installer.py` như trên.
3. Có bản Mac, Linux, `.zip` mới thì sửa trang trước: `setup/mac_page.py` rồi `setup/other_pages.py` (cách gọi ghi ở đầu mỗi tệp).
   `python -s setup/release.py prepare`: ký, ghi `site/public/update.json`, sửa link, số bản, dung lượng, SHA-256 trong `site/public/index.html` và `site/public/en/index.html`. Xem lại rồi commit.
4. `python -s setup/release.py publish`: đẩy bộ cài lên R2, tải lại để so, rồi `wrangler deploy` cả trang lẫn `update.json`, cuối cùng hỏi trang đúng như app hỏi.

**Khoá ký.** Lần đầu chạy `python -s setup/release.py key`. Khoá riêng nằm ở `%USERPROFILE%\.astro-studio\release.pem`, không bao giờ vào repo; khoá công khai được
ghi vào `astrostudio/updates.py` (`KEY`). Phải chép khoá riêng ra chỗ an toàn: mất nó thì các bản đang dùng từ chối mọi bản sau, người dùng phải tự tải bộ cài ở trang web.

**Đừng làm:** ghi đè file cũ trên R2, đổi `AppId`, hay bỏ các tham số `/WAITPID`, `/REOPEN`, `/PROJECT` trong `astro-studio.iss`. Bản đang dùng gọi trình cài bằng các tham số đó.

Lượt xem trang và lượt tải hiện ở dưới nút tải (`site/src/counts.js`, kho D1 `astro-studio-counts`). Xem theo ngày, chạy trong `site/`:
`npx wrangler d1 execute astro-studio-counts --remote --command "SELECT * FROM counts ORDER BY day DESC, what"`. Sửa phần này thì chạy `gate/site_counts.mjs` với bản thử trên máy.
Trang chỉ hiện `view`, `win`, `mac`, `linux` (lượt bắt đầu tải). Trong kho còn có `linux done` (đã lấy tới byte cuối) và `linux from android` (máy của người bấm: `windows`, `mac`, `linux`, `android`, `ios`, `other`; iPad có thể tự nhận là Mac), `win` và `mac` cũng vậy; `update`, `update done` là app tự tải bản mới. Không lưu IP hay gì nhận ra được từng người.

**Trang hướng dẫn và tiếng Anh.** Trang chủ hai thứ tiếng viết tay: `site/public/index.html` và `site/public/en/index.html`; sửa bên này thì sửa cả bên kia.
Các bài hướng dẫn viết ở `site/pages/vi/` và `site/pages/en/`, mỗi bài có một bài cặp. `python setup/site_pages.py` dựng ra `site/public/huong-dan/`, `site/public/en/` và `sitemap.xml`; đừng sửa thẳng các tệp đó.
Sửa nội dung bài thì thêm dòng `updated: <ngày>` ở đầu bài. `python setup/site_pages.py check` báo link chết, ảnh thiếu, tiêu đề quá dài.

Muốn rút lại một bản lỗi: phát hành bản cao hơn. App không bao giờ tự lùi về số bản thấp hơn.
