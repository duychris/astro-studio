---
name: ai-tai-them
description: "Tính năng AI là phần tải thêm: người dùng tự tải model, bộ cài không kèm model nào; không có model thì app vẫn đủ dùng"
metadata:
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-25
---

Chủ dự án (2026-12-24): "App miễn phí, open source. AI sẽ là tính năng tải thêm - người dùng tự tải model". Việc đầu tiên được chọn: tô sẵn vùng đất.

**Why:** bộ cài giữ nhẹ, không phát tán model của người khác nên không vướng quyền đóng gói và GPL.

**How to apply:**
- Màn hình: "cho người dùng danh sách và tính năng của từng model kèm dung lượng. Bấm là tải thôi". Model thử đạt trên ảnh đêm thật mới được vào danh sách; để model ngoài thư mục cài.
- Bộ cài và repo không kèm model. Dùng lối tải của danh mục sao Gaia (`downloads.py`, `gui/data.py`): app mời, người dùng bấm, tải từ nguồn gốc, kiểm SHA-256.
- Không có model thì mọi thứ chạy như cũ; AI không được là bước bắt buộc.
- Vẫn phải đọc giấy phép của **trọng số**, không phải của code: loại cấm thương mại thì người bán ảnh không dùng được, loại "chỉ nghiên cứu" thì bỏ.
- **Tô đất: AI tự làm khi tích ô** (chủ dự án, 2026-12-24): "AI tự bôi phần trời và đảo ngược mặt nạ để trên nguyên tắc vẫn là giữ mặt đất, user có thể modify bằng cọ". Hỏi model tìm TRỜI, đừng hỏi từng ngọn núi.
- SAM không khoanh được dải Ngân Hà, đừng thử lại: xem [[mask-ngan-ha]].
- **Dùng chung cho mọi việc chọn vùng** (chủ dự án yêu cầu nghiên cứu, 2026-12-25): chạm một điểm là khoanh được cây, lều, núi, M31, tinh vân; tìm trời thì bỏ sót vật chìa từ trên xuống nên timelapse phải ghép thêm vệt sao. Chưa cần train. Chủ dự án duyệt "Làm cả 3" (2026-12-25): AI được tự tìm đất ở timelapse, vệt sao; vùng luôn sửa được bằng cọ. Số đo: `docs/nghien-cuu/ai-chon-vung.md`.
- AI đặt thanh trượt: chủ dự án có hỏi, chưa chốt. Nút Tự động hiện là phép đo, không phải AI ([[nut-tu-dong]]).
- Ứng viên và giấy phép: `docs/nghien-cuu/tach-dat-ai.md`. Xem thêm [[mien-phi-ma-nguon-mo]], [[bo-cosmic-clarity-starnet]].
