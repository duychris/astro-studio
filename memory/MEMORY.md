# Mục lục trí nhớ — Astro Studio

Kho nhớ chính thức của dự án, dùng chung cho mọi agent. Mỗi thẻ một ý; thêm thẻ thì thêm một dòng ở đây.
Việc đang dở nằm ở [docs/HANDOFF.md](../docs/HANDOFF.md), không ghi ở đây.

- [Tự làm hết trừ đăng nhập](do-it-yourself-except-login.md) — kể cả bấm GUI
- [Làm gì cũng mở cho xem](lam-gi-cung-mo-cho-xem.md) — không chạy ẩn; tiến trình ở Terminal, ảnh và app mở ra màn hình
- [Gu ảnh của chủ dự án](gu-anh-cua-chu-du-an.md) — DSO một kiểu, nền mịn, từ 2026-12-31 sáng khoảng 56/255 (bỏ chọn kiểu 2026-12-22); ít sao nhỏ, SPCC; Milky Way màu thật, sáng, mép mượt (mẫu 2026-12-21)
- [Máy ảnh trước](camera-first.md) — Dwarf/Seestar chỉ là tuỳ chọn
- [File trên máy trước](local-files-first.md) — ảnh để thử nằm ở `C:\Users\admin\Downloads`, quét ở đó; không tối ưu cho NAS, không dùng ổ Z:
- [Bộ ảnh X9 Ultra](bo-anh-x9-ultra.md) — RAW điện thoại để thử app; hai loạt tripod có cây thật; danh sách tấm bị đèn rọi
- [Bộ ảnh X-T5](bo-anh-xt5.md) — RAF X-Trans để thử app; tấm nào dùng cho việc gì; JPEG trong RAF lệch RAW
- [RAW mẫu các hãng](raw-mau-cac-hang.md) — file mẫu, nguồn tải, cách thử ảnh xem trước; bẫy của CR2; mức đen mỗi đời máy một khác
- [Bộ cài kèm công cụ, gửi bản mới](phat-hanh-bo-cai.md) — đích phát hành; app tự cập nhật, phát hành chỉ bằng `setup/release.py`, giữ khoá ký
- [San nền tự bật](san-nen-tu-dong.md) — máy ảnh không có flat
- [Gate và cache](gate-va-cache.md) — chỉ gate khi cần, đúng phần vừa sửa; gate đủ một lần trước khi gộp; khi nào tăng version
- [Bẫy Siril](bay-siril-va-ai.md) — chỉ còn dùng khi so kết quả với Siril hoặc đọc dự án cũ
- [Pano không dùng GPS](pano-khong-dung-gps.md) — ghép bằng plate solve và hiệu giờ chụp; khung hình phải chỉnh được; bẫy mức đen, chân trời, trục xoay nhiều hàng
- [Ghép stack khác máy](ghep-stack-khac-may.md) — gain theo sao, nền theo trời trống
- [Mosaic DSO](mosaic-dso.md) — chỉnh vị trí theo Gaia trước, cân nền mọi ô cùng lúc; phân biệt với dither và trời trôi
- [Tách Ha và RGB](tach-ha-rgb.md) — Ha = đỏ dư so với màu sao; thiên hà so với màu quanh nó
- [Miễn phí, mở mã nguồn](mien-phi-ma-nguon-mo.md) — GPL-3.0-or-later, thư viện mới phải hợp GPL
- [Ủng hộ tác giả](ung-ho-tac-gia.md) — Astro Studio nhận donate VietQR; SkyRadar chỉ thu qua store
- [Nhập hai chế độ](nhap-hai-che-do.md) — sáu mục tiêu, Pano và Mosaic chung một mục, Ngân Hà tách riêng; bên dưới là Mở ảnh (FITS đã stack) và Stack (ảnh thô)
- [Bỏ Cosmic Clarity, StarNet2](bo-cosmic-clarity-starnet.md) — khử nhiễu, làm nét, tách sao tự viết; dự án cũ đổi lúc chạy lại
- [Gỡ nền tự viết](go-nen-tu-viet.md) — cách astro thay GraXpert; ngưỡng đo một lần, không lặp với mặt nền mềm
- [Gỡ nền Ngân Hà](go-nen-ngan-ha.md) — ô bật tắt, mặc định tắt; thêm khoá vào `prepare()` thì sửa cả ba chỗ thu nhỏ; kiểm màu stack với trung bình mọi khung
- [Định vị sao](dinh-vi-sao.md) — hỏng bước này app vẫn phải ra ảnh; đo bằng gate/bench_solve.py
- [Giao diện PyQt](giao-dien-pyqt.md) — thanh trượt theo lớp; bẫy lăn chuột, lỗi làm tắt app
- [Nút Tự động](nut-tu-dong.md) — một nút cho mỗi nhóm thanh, chỉ chạy khi bấm, không đụng phần thuộc về gu
- [Thanh bước gọn](thanh-buoc-gon.md) — chỉ hiện bước người dùng phải làm; xong bước nào có nút Tiếp
- [Dải Ngân Hà: file sạch trước kéo sáng](milkyway-pre-stretch.md) — app dựng file kiểu Sequator; gu ảnh để thanh trượt; land_mean, lamps, flatten
- [Cân màu trời và đất](can-mau-troi-dat.md) — trời theo sao đo trên cảm biến trần, đất gỡ ám riêng; không cần Gaia
- [Máy ảnh mod](may-anh-mod.md) — D600 và A7 dư đỏ, cân trắng máy ghi không dùng được
- [Màu thật của máy ảnh](mau-that-cua-may-anh.md) — ảnh nhạt là do thiếu ma trận màu, đừng bù bằng bão hoà
- [Vệt sao](vet-sao.md) — ghép vệt thật từ nhiều tấm, không dựng giả; kiểu vệt tính từ lớp `when`; sao chổi đầu chỉ nhỉnh hơn vệt, bỏ Xoáy; thử lại bằng bộ X9 có cây
- [CẤM tự đổi màu, dìm tối, đẩy sáng](ket-qua-trung-tinh.md) — màu của cảm biến/hồ sơ hãng, đất sáng đúng bản stack, chỉ áp cho phần xử lý trước, Hoàn thiện và nút Tự động được cân WB; đọc trước khi đụng màu hay độ sáng
- [Vòng tròn quanh sao](vong-tron-quanh-sao.md) — tách sao để sót sao; soi ảnh cuối ở 100 %
- [Quầng sao và bụi không phải nhiễu](quang-sao-va-bui-khong-phai-nhieu.md) — Hoàn thiện DSO từng xoá quầng kính soft và dải bụi; đo nhiễu bằng điểm gần nhau; thử cả khung đầy Ngân Hà
- [Chấm ảnh bằng Gemini](cham-anh-bang-gemini.md) — thấy đúng triệu chứng, hay sai nguyên nhân; đo lại từng bước
- [Timelapse](timelapse.md) — 3 bước prep/finish/export, FFmpeg tuỳ chọn, proxy 16-bit, deflicker giữ dốc sáng, Holy Grail + PCHIP, sao chổi trên nền trời, bám lõi Ngân Hà, nối nhiều đêm, ô bỏ khung sương trùm; file dở không để ở output
- [Ngừng dài là set khác](ngung-dai-la-set-khac.md) — không ghép qua chỗ ngừng dài, cũng không qua chỗ máy bị lệch; kiểm từng tấm dark
- [AI là phần tải thêm](ai-tai-them.md) — người dùng tự tải model; tích "Giữ tiền cảnh" là AI tìm trời, phần còn lại thành đất, sửa bằng cọ
- [Mask Ngân Hà](mask-ngan-ha.md) — ôm theo ánh sáng trong ảnh, mép mềm, giáp đất sát mép; nét tô, tẩy lưu cứng, app tự làm lại mép; AI không khoanh được dải
- [Tripod và tracker](tripod-va-tracker.md) — hai kiểu chụp, đất xử lý khác nhau; tách cây bằng trời sạch x bóng cây
- [Dải nhạt màu khi làm nổi](dai-nhat-mau-khi-lam-noi.md) — thanh từng nhân sáng cả lớp trời xám trước dải; nay ánh sáng thêm vào mang màu của dải (`own_band`, dự án mới)
- [Không còn Siril](thu-stack-rieng.md) — từ 0.3.9 mọi bước là code của app (raw, debayer, frames, ownstack, platesolve, spcc); số đo so với Siril, bẫy; đừng đưa Siril trở lại
- [Trang studio.skyradar.vn và SEO](trang-studio-seo.md) — hai thứ tiếng, tám cặp bài; sửa một bên thì sửa cả bên kia, đừng ghi điều chưa kiểm
- [So với bản điện thoại](ngang-ban-dien-thoai.md) — so hai chiều từng nút; tối góc một đường cong chung ba màu; lưới hướng đừng kéo giãn
- [Số tấm Ngân Hà](so-tam-ngan-ha.md) — ghép 30, 60, 100, 200 tấm: trời mịn hơn, chỗ giáp núi nhoè; lượt trên 45 tấm mặc định lấy 30
