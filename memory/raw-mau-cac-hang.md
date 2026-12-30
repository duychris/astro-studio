---
name: raw-mau-cac-hang
description: "RAW mẫu của các hãng để thử ảnh xem trước: nằm ở đâu, tải từ đâu, chạy lại thế nào; bẫy của CR2 và máy đời cũ; mức đen thật khác bảng trong app"
metadata:
  type: reference
  status: active
  agent: Claude
  last_verified: 2026-12-31
---

Người dùng báo (2026-12-30) bản 0.5.0 không hiện ảnh xem trước của CR2, nên không tô được "Giữ tiền cảnh". Chủ dự án muốn thử bằng RAW thật của mọi hãng, mọi đời; không cần ảnh đêm.

- **File mẫu:** `gate/data/raw-mau/<hãng>/` trên PC Windows, ngoài git, xoá được.
- **Chạy lại:** `gate/raw_preview.py` (mọi file), `gate/gui_raw_preview.py` (trong cửa sổ app), `gate/raw_black.py` (mức đen). Chạy khi sửa `raw.look`, `camera.embedded_jpeg` hoặc thay LibRaw.
- **Nguồn:** `rawdb.dnglab.org` (đủ đời máy nhất, phần lớn CC0) giới hạn khoảng 5 file mỗi 3 phút, trả 429 kèm Retry-After: phải chờ đúng số giây đó. `rawsamples.ch` (Creative Commons, máy tới khoảng 2016) chậm nhưng không giới hạn.
  Chỉ cần thử JPEG của máy thì lấy 3 MB đầu rồi đệm số 0 cho đủ cỡ; Fujifilm, Pentax, DNG thì phải tải cả file.

**Bẫy đã gặp:**

- Trong CR2, dữ liệu RAW cũng là một JPEG (nén không mất) và dài hơn ảnh xem trước. Lấy "JPEG dài nhất" là lấy nhầm nó. CRW của PowerShot G3 cũng vậy, nhưng là JPEG thường một kênh.
- JPEG của máy có khi bị cắt khác tỉ lệ RAW (G1 X Mark II: 3:2 trên cảm biến 4:3) hoặc chỉ 640x480: vùng đất tô trên đó sẽ lệch hoặc thô. `raw.look` khi đó dựng ảnh từ RAW.
- PowerShot G1, Pro70 có bốn màu CMYG: mẫu 2x2 trông như Bayer, nhận ra bằng cột thứ tư của ma trận màu.
- SuperCCD (Fuji S2 Pro, S5 Pro, S5000) có điểm ảnh nằm chéo 45 độ: chỉ hiện được JPEG của máy.

**Mức đen:** mỗi đời máy một số, có khi mỗi ISO, mỗi cỡ bit một số. Canon: 5D, 20D, 30D là 128; 350D, 400D, 1000D khoảng 256; 40D, 1D III, 5D II khoảng 1024; đời mới 2048; nhiều PowerShot 31 đến 128.
`camera.BLACK` chỉ có một số cho cả hãng, trừ nhầm là ảnh ra đen hết (5D, 2026-12-31). Dự án mới hỏi LibRaw cho đúng file (`file_black`). Đừng tin LibRaw tuyệt đối: DNG đổi từ phim 5D Mark III nó nói 2145, dữ liệu là 2048; vì vậy hai số gần nhau thì giữ số trong bảng.
Mức đen 0 không có nghĩa là máy đã cắt nhiễu ở 0 như Nikon D4: Pentax K10D, Sony A350 vẫn đứng cao hơn 0 vài mức.

Xem thêm [[bo-anh-xt5]], [[bo-anh-x9-ultra]], [[local-files-first]], [[ket-qua-trung-tinh]].
