---
name: trang-studio-seo
description: Trang studio.skyradar.vn hai thứ tiếng, bài hướng dẫn và SEO - sửa ở đâu, đừng ghi gì khi chưa kiểm
metadata:
  type: project
---

Từ 2026-12-26 trang có tiếng Việt (`/`), tiếng Anh (`/en/`) và tám cặp bài hướng dẫn. Cách sửa: [setup/README.md](../setup/README.md). Từ khoá và mốc ban đầu: [docs/nghien-cuu/seo-studio.md](../docs/nghien-cuu/seo-studio.md).

- Đổi tính năng, hệ máy, số bản thì sửa cả hai trang chủ và bài nào nhắc tới nó.
- Trang nói về phần mềm khác thì phải mở trang của họ ra xem trước. Không ghi lời khen, đánh giá sao, con số người dùng khi chưa có thật.
- Chủ dự án bỏ qua Bing (2026-12-26), chỉ làm Google.

**Why:** trang đứng tên chủ dự án; Google phạt dữ liệu cấu trúc bịa, người trong nghề đọc là biết chỗ nói sai.
**How to apply:** sửa bài xong chạy `python setup/site_pages.py` rồi `check`. Xin lập chỉ mục trong Search Console thì dán địa chỉ vào ô kiểm tra ở đầu trang, mở bằng link có sẵn địa chỉ thì báo 404. Máy kiểm tra của Google tự xưng `Google-InspectionTool`, không có chữ "bot".

Liên quan: [[phat-hanh-bo-cai]], [[mien-phi-ma-nguon-mo]], [[ung-ho-tac-gia]].
