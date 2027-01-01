---
name: phat-hanh-bo-cai
description: "Đích là bộ cài kèm mọi công cụ cho ai cũng dùng được; build và test trên công cụ đã cài trước"
metadata:
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-24
---

Chốt 2026-12-18: bản phát hành là bộ cài kèm sẵn công cụ ("hướng 2"). Từ v0.1 đến v0.3 thì build và test bằng công cụ đã cài trên máy ("hướng 1").

**Why:** chủ dự án muốn ai cũng dùng được; đóng gói sớm thì làm chậm.

**How to apply:** đường dẫn công cụ chỉ nằm trong `tools.py`. Trước v1.0 phải kiểm giấy phép (`THIRD_PARTY.md`); dự phòng là tải từ nguồn chính thức ở lần chạy đầu.

**2026-12-22:** app bỏ hẳn StarNet2 và Cosmic Clarity ([[bo-cosmic-clarity-starnet]]), nên bộ cài chỉ còn phải kèm Siril (từ 0.3.9 thì bỏ luôn Siril, bộ cài có LibRaw và numba). Bước 1 (bản thư mục tự chạy) đã xong cùng ngày: `setup/build_portable.py`, kiểm bằng `gate/portable.py`. Kết quả thử và lộ trình: [docs/nghien-cuu/standalone.md](../docs/nghien-cuu/standalone.md).

**2026-12-22, danh mục màu:** chủ dự án bỏ ý tải phổ sao (SPCC) theo vùng trời, vì D4, D600, A7 không dùng được nó; app chỉ mời tải danh mục định vị Gaia (1,2 GB) khi máy chưa có. Đừng đề xuất lại.

**2026-12-23, FFmpeg:** chủ dự án chốt "Kèm luôn": bộ cài mang FFmpeg bản GPL-3 của gyan.dev (thư mục `ffmpeg/`, có LICENSE và README ghi chỗ lấy mã nguồn) vì timelapse cần nó để ra MP4. `build_portable.py` lấy bản đã cài trên máy dựng, từ chối bản `nonfree` hay thiếu x264.

**2026-12-23, gửi bản mới:** app (từ 0.3.3) tự hỏi trang studio.skyradar.vn và tự cài. Phát hành chỉ bằng `setup/release.py`, các bước ở `setup/README.md`; sửa tay `update.json` thì chữ ký hỏng và app bỏ qua. Bẫy:
- Khoá ký riêng nằm ngoài repo (`%USERPROFILE%\.astro-studio\release.pem`), mất là các bản đang dùng không nhận bản mới nữa.
- Cloudflare trả 403 cho Python không khai `User-Agent`.
- Trình cài xoá file cũ trước khi chép: app còn mở mà cài là hỏng, nên `.iss` phải chờ `/WAITPID` và mutex `OPEN_MARK`.
- Vừa deploy xong thì khoảng một phút đầu có máy chủ Cloudflare chưa có file mới: trang mới mà ảnh trả 404, hoặc trang cũ mà ảnh cũ đã mất. `site/public/_headers` cho `/img/*` nhớ một ngày, kể cả lỗi 404,
  nên trình duyệt nào mở trang đúng lúc đó thấy ảnh vỡ cả ngày (tải lại cứng thì hết). Cloudflare còn tự chèn đoạn đo lượt xem vào cuối `index.html`
  và phần của họ vào đầu `robots.txt`: hai file này lệch so với repo là bình thường. Kiểm trang phải hỏi nhiều lượt tới khi khớp hết, rồi mới mở trình duyệt.
- Mạng đứt giữa chừng khi `publish` thì trang vẫn là bản cũ, chạy lại lệnh là được. Đứt sau "Upload complete" thì đợi mạng khoẻ, tự tải file về so mã băm trước rồi mới chạy lại:
  script mà lại đứt lúc so thì tưởng kho chưa có file và tải lên lại 242 MB. Trang không cho tải nối (`Range` trả về 200), phải tải một lần từ đầu.

**2026-12-31, cài thử trên máy chủ dự án:** chạy trình cài trong tab Terminal, không chạy từ shell của agent: app Claude có bản sao riêng của HKCU nên sổ đăng ký sẽ lệch (đọc từ shell của agent vẫn thấy 0.5.0 sau khi đã lên 0.5.1).
Đừng dùng `Start-Process -Wait` cùng `/REOPEN=1`: nó chờ tới khi người dùng đóng app. Cài xong thì so tệp với `dist/SkyRadar Astro Studio`.

**2026-12-31, bản `.zip`:** chủ dự án bỏ ý tự cập nhật trong app cho bản `.zip` ("nhắc tải như cũ là ok"): app báo có bản mới và mở trang tải. Đừng đề xuất lại.

**2027-01-01, bài kiểm phải đạt trên mọi máy:** bài nào bắt cách cũ phải hỏng quá một mức thì chọn ảnh thử hỏng rõ hẳn. Số sát mức trên Windows làm Linux và Mac báo trượt dù app đúng. Nhật ký lượt trượt ở Mac đọc bằng `gh api --allow-escape-sequences repos/…/actions/jobs/<số>/logs`.

**2027-01-01, `release.py publish` báo "on the site is another file":** có thể chỉ là mạng đứt lúc nó tải về để so, `remote()` không đếm byte nên ra mã sai. Tự tải lại file và so SHA-256 trước, trùng thì chạy lại lệnh.
