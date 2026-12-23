---
name: timelapse
description: "Timelapse xuất MP4 (H.264) qua FFmpeg tuỳ chọn; 3 bước prep/finish/export, proxy tuyến tính 16-bit, deflicker khử dốc tuyến tính, Holy Grail + PCHIP, vệt sao chổi chỉ trên nền trời"
metadata:
  node_type: memory
  type: project
  status: active
  agent: Gemini
  last_verified: 2026-12-23
---

Timelapse (2026-12-23, nhánh `feat/timelapse`) dùng kiến trúc 3 bước `timelapse_prep` → `timelapse_finish` → `timelapse_export`:
- `video.py`: gọi FFmpeg (`tools.py`, thuộc `OPTIONAL`) qua pipe `rawvideo rgb24` → H.264 `yuv420p` `+faststart`.
- `timelapse.py`: proxy tuyến tính 16-bit nén căn bậc hai (`write_proxy`/`read_proxy`) giúp tua nhanh và xuất `720p` rất nhanh (~0,7 s/khung trên D4).
- Deflicker (`_robust_smooth`): khử xu hướng tuyến tính trước khi làm mượt Gaussian bền ngoại lai rồi cộng lại, để giữ nguyên dốc sáng bình minh/hoàng hôn (giảm 99% dao động nhấp nháy).
- Bẫy đã gặp khi chạy D4 RAW thật: `lens.align_colours()` trả **list 2 phần tử** `[field_r, field_b]` (không phải dict) — lưu gọn dạng `fringe.npz` và đọc lại trong `with np.load(...)` để đóng handle ngay trên Windows.
- `GOALS` trên trang Nhập ảnh có 5 mục dạng lưới 2 hàng; chỉ số 0..3 giữ nguyên để `gate/gui_dot4_import.py` khớp tuyệt đối 22 tình huống cũ.

- Xuất lớn hơn `720p` thì thu khung về cỡ video trước rồi mới chỉnh (`_work_size`); chỉnh ở cỡ gốc chậm gấp hơn 4 lần mà video ra như nhau.
- JPG tách từ RAW thường mất giờ chụp: `timelapse.shot_times()` xếp theo số trong tên, đừng dùng giờ lưu file.
- `_prep_images` trả toạ độ sao theo ảnh cỡ gốc nhưng dò chân trời trên ảnh nửa cỡ: toạ độ sao phải chia 2. Cảnh giả một màu không lộ lỗi này, nên gate kiểm thẳng toạ độ.
- Vệt sao trong video: đừng lấy max từng kênh màu, nhiễu đỏ và lam cộng dồn làm trời ngả tím. Lấy nguyên màu của ngôi sao sáng hơn, bỏ hạt nhiễu (`TrailState._stars`).
- Kiểm xem trước trong gate: chờ đúng ảnh của lần yêu cầu cuối (`drawn()` trong `gate/gui_timelapse.py`), đừng chờ theo giây vì máy bận là hỏng.

Xem thêm [[vet-sao]], [[nhap-hai-che-do]], [[mau-that-cua-may-anh]], [[ngung-dai-la-set-khac]].
