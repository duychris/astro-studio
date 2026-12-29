---
name: timelapse
description: "Timelapse xuất MP4 (H.264) qua FFmpeg tuỳ chọn; 3 bước prep/finish/export, proxy tuyến tính 16-bit, deflicker khử dốc tuyến tính, Holy Grail + PCHIP, vệt sao chổi chỉ trên nền trời"
metadata:
  node_type: memory
  type: project
  status: active
  agent: Gemini
  last_verified: 2026-12-25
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

Bám lõi và nối đêm (2026-12-25, chủ dự án: "đưa bám lõi Ngân Hà và nối nhiều đêm vào app đi"):
- `skytrack.py` định vị 9 khung trên proxy (che đất), giữa hai khung thì quay lõi theo trái đất; lưu `core_path.json` cạnh `timelapse.json`. Chân máy bị đụng thì chia đôi tìm đúng khung đó (`cuts`).
- Cần tiêu cự đúng khoảng 3 %, không quét mò được: thiếu thì báo, đừng thử hết các tiêu cự. Khung không định vị được tốn 7–11 giây nên `solve_frame` có trần số lần thử (`most`), 3000 là quá thấp, đang để 8000.
- Nối đêm: `meet()` cho lõi hai đêm đứng cùng một chỗ lúc chuyển cảnh, không thì thấy hai dải Ngân Hà. Ống rộng hơn được phóng lên cho lõi bằng cỡ.
- Bỏ khung sương trùm (`drop_fog`, `timelapse.fogged`) là ô tuỳ chọn, mặc định tắt. Chủ dự án: "vì nhiều khi biển mây ra - vào lại rất đẹp".
  Nhận bằng độ sáng trời: vọt lên (hoặc tối đi) hơn 0,5 EV so với cả các khung trước lẫn sau. Đếm sao không tách rõ hơn mà phải đọc lại mọi khung (gần một phút). Tắt đi thì số khung và chỉ số khung không đổi; bật thì chỉ số vẫn là của cả bộ, `kept()` cho biết khung nào vào video.
- Ảnh chụp thử ở đầu mỗi đêm (góc máy, thông số khác) phải nhặt bỏ trước khi tạo dự án; app chưa tự bỏ.

Mask Ngân Hà cho cả timelapse (2026-12-25, chủ dự án: "apply mask cả timelapse", "mask ngân hà ấy"):
- `skyband.py`: đo ánh sáng riêng của dải trên bản đồ trời từ 14 khung tối nhất (lấy trung vị nên mây, máy bay rơi ra), rồi mỗi khung chỉ **cộng** ánh sáng đó. Đo từng khung rồi áp thì nháy; đo một lần thì không.
- `seen`: chỗ mây che thì ánh sáng cộng vào nhẹ đi, làm mượt qua các khung. Lưới thô nên mép mây nhỏ vẫn còn được cộng một ít.
- Hai đêm D4 đo riêng ra cùng một hình dải: cách kiểm nhanh xem thứ đo được là dải thật hay mây.
- "Mask" mà chủ dự án nói ở timelapse là vùng Ngân Hà, không phải vùng đất.

**Quy tắc của chủ dự án (2026-12-25): timelapse vệt sao luôn đóng băng khung cuối 5 giây**, để người xem ngắm ảnh vệt sao hoàn chỉnh.
- Chỉ áp dụng cho video vệt sao; timelapse Ngân Hà thường thì không đóng băng.
- Khung cuối vì thế phải đẹp: bỏ các tấm cuối bị đèn rọi hoặc bị đụng máy trước khi dựng.
- Bước xuất của app CHƯA có tuỳ chọn này (kiểm lại 2026-12-29, `main` f787b3e). Tới khi có, làm bằng FFmpeg sau khi xuất: `-vf tpad=stop_mode=clone:stop_duration=5`.

Xem thêm [[mask-ngan-ha]], [[vet-sao]], [[nhap-hai-che-do]], [[mau-that-cua-may-anh]], [[ngung-dai-la-set-khac]].

Xuất video và đèn rọi (2026-12-26):
- Chủ dự án báo "sai dung lượng, ko mở được, render rất lâu". File xong thì lành; trong lúc xuất, file dở nằm ngay ở `output`. Không để file dở ở chỗ người dùng tìm kết quả.
- Báo không mở được video thì thử trình phát với một mp4 khác trước: lần đó Windows Media Player treo ngầm, file nào cũng lỗi.
- Đừng chạy việc nặng khi chủ dự án đang xuất trong app: hai bên cùng chậm.
- Tìm đèn rọi trên proxy phải so với nhiễu của chính từng ô (`find(grain=True)`): đất tối của ảnh điện thoại làm khung nào cũng như bị rọi, cảnh vẽ không lộ ra.
