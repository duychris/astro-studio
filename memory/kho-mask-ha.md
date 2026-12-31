---
name: kho-mask-ha
description: "Bản đồ Hα Finkbeiner vướng SHASSA (cấm thương mại) nên đã gỡ khỏi cả hai app; mask Ha tự vẽ, không lấy từ bản đồ nào"
metadata:
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-31
---

Chủ dự án 2026-12-31: "Mình có thể tạo thành kho mask sẵn mà?", rồi chọn vẽ thử các tinh vân lớn trên nhánh riêng, chưa gộp.
Xem bản đầu thì nói: "Mask ko chỉ H-alpha mà phải giữ mask như bản đồ cũ chứ", "Tao muốn mask đầu ra chất lượng như bản đồ cũ",
"Có thanh tăng giảm độ mạnh của mask - kéo thì giảm dần từ bụi tới vật thể".

Cùng ngày chủ dự án cho gỡ hẳn bản đồ cũ khỏi app điện thoại rồi bản máy tính: "dự án cũ ở đó cũng đổi mask". Lời này chỉ cho đổi phần Ha; luật "ảnh đã duyệt không được đổi" vẫn còn nguyên cho mọi thứ khác.

**Why:** lớp Hα từng nằm trong `skyplates.bin` (và `App/stars.bin` bản điện thoại) ghép từ SHASSA, bản quyền Las Cumbres Observatory, dùng thương mại phải xin phép.
Bản điện thoại có bán. Câu "không thấy giấy phép ghi rõ" trong `THIRD_PARTY.md` viết trước khi đọc trang của SHASSA.

**How to apply:**
- Đừng đưa bản đồ Hα nào trở lại. Bản đồ bụi (Schlegel, Finkbeiner & Davis 1998) là bản khác, vẫn dùng, phải ghi nguồn.
- Vẽ từ vị trí, kích thước trong danh mục và ảnh của chủ dự án. Không cắt, đồ hay đo từ bản đồ Hα nào; dữ liệu của ESA (Planck) là CC BY-NC nên cũng không dùng.
- Bản đồ cũ không phải chuẩn để chấm: ở ảnh D600 nó tô cả ánh sao bị bụi làm đỏ. Muốn biết đúng sai thì đo màu (hydro có lam, ánh sao sau bụi hụt lam), đo phần dải bị tô, và dời chỗ bảng vẽ.
- **Mask Ha không được lẫn dải Ngân Hà.** Mình từng thêm Ha mỏng tính từ bụi và sao cho phủ ngang bản cũ; xem trong app chủ dự án nói "Mask H-alpha đang bị lẫn với mask milky way". Yêu cầu "như bản đồ cũ" là về chất lượng và đủ tinh vân, không phải tô cả dải.
- Thanh độ mạnh phải đổi đều ở mọi nấc, cả hai chiều, mặc định không đổi gì.
- Cụm Rho Ophiuchi, Antares là bụi phản chiếu chứ không phải hydro, nhưng chủ dự án muốn có trong mask Ha như bản cũ: đừng gỡ.
- Cho xem mask thì tô đỏ như nút "Xem vùng đã chọn", mỗi vùng một hình. Tấm so tô Ngân Hà xanh, Ha đỏ đã làm chủ dự án tưởng mask khác nhau.
- Số đo và phần chưa làm: `docs/nghien-cuu/kho-mask-ha.md`.

Liên quan [[mien-phi-ma-nguon-mo]], [[tach-ha-rgb]], [[milkyway-pre-stretch]].
