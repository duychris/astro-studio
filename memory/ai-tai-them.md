---
name: ai-tai-them
description: "Tính năng AI là phần tải thêm: người dùng tự tải model, bộ cài không kèm model nào; không có model thì app vẫn đủ dùng"
metadata:
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-24
---

Chủ dự án (2026-12-24): "App miễn phí, open source. AI sẽ là tính năng tải thêm - người dùng tự tải model". Việc đầu tiên được chọn: tô sẵn vùng đất.

**Why:** bộ cài giữ nhẹ, không phát tán model của người khác nên không vướng quyền đóng gói và GPL.

**How to apply:**
- Màn hình: "cho người dùng danh sách và tính năng của từng model kèm dung lượng. Bấm là tải thôi". Model thử đạt trên ảnh đêm thật mới được vào danh sách; để model ngoài thư mục cài.
- Bộ cài và repo không kèm model. Dùng lối tải của danh mục sao Gaia (`downloads.py`, `gui/data.py`): app mời, người dùng bấm, tải từ nguồn gốc, kiểm SHA-256.
- Không có model thì mọi thứ chạy như cũ; AI không được là bước bắt buộc.
- Vẫn phải đọc giấy phép của **trọng số**, không phải của code: loại cấm thương mại thì người bán ảnh không dùng được, loại "chỉ nghiên cứu" thì bỏ.
- Luật "app không đoán vùng đất" ([[ket-qua-trung-tinh]]) chưa đổi: ưu tiên kiểu người dùng chấm, AI lan tới mép.
- Ứng viên và giấy phép: `docs/nghien-cuu/tach-dat-ai.md`. Xem thêm [[mien-phi-ma-nguon-mo]], [[bo-cosmic-clarity-starnet]].
