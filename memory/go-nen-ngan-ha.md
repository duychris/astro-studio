---
name: go-nen-ngan-ha
description: "Gỡ nền Ngân Hà là ô bật tắt, mặc định tắt; vùng Ngân Hà theo ánh sáng dư, không theo hình học; đo màu stack phải so với trung bình mọi khung"
metadata:
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-25
---

Chủ dự án (2026-12-24): "Thêm gỡ nền, có tuỳ chọn bật tắt"; về vùng Ngân Hà cũ: "Mask ngân hà mà chơi vài đường thẳng cứng thì dở rồi".

**Why:** ảnh điện thoại, ảnh chụp gần phố có quầng đèn loang màu. Tăng bão hoà lúc đó là nhuộm cả nền.

**How to apply:**
- `mwlayers.levelled` hạ nền trời về mức của 1/5 trời sạch nhất. Lấy trung vị thì góc tối bị nâng thành màn đục.
- Chọn ô mẫu nền theo mật độ sao. Chọn theo độ sáng thì núi chưa tô đất bị coi là trời, trời hoá đen.
- Thứ tối hơn nền chỉ nhân tỉ lệ, đừng trừ thẳng: trừ là ra đen.
- Bản đồ của `prepare()` thêm khoá nào thì xem lại ba chỗ thu nhỏ nó: `autotune.Bands`, `preview._smaller`, `levelled`. Bản 0.3.9 thêm `layers` (một tuple) mà quên `autotune`, nút Tự động báo lỗi hễ đã kéo Làm nổi hay Độ nổi chi tiết.
- Kiểm màu bản stack thì so với **trung bình mọi khung**, trên số tuyến tính, đừng so với một khung hay với TIF còn gamma. Điện thoại cân trắng mỗi khung một khác; đã hai lần kết luận sai vì so với khung 1.
- Liên quan: [[milkyway-pre-stretch]], [[ket-qua-trung-tinh]], [[go-nen-tu-viet]], [[mask-ngan-ha]].
