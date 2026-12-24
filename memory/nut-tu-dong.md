---
name: nut-tu-dong
description: "Nút Tự động đặt theo nhóm thanh trượt, chỉ chạy khi bấm; chỉ đo thứ đo được, gu để người dùng"
metadata:
  type: feedback
  status: active
  agent: Claude
  last_verified: 2026-12-24
---

Chủ dự án (2026-12-23) hỏi làm nút auto cho thanh trượt, rồi chọn **"theo nhóm"**: một nút cạnh tên nhóm, không phải mỗi thanh một nút.

**Why:** bảng thanh phải gọn ([[giao-dien-pyqt]]), và ảnh mở ra phải trung tính ([[ket-qua-trung-tinh]]) nên app không được tự chỉnh khi chưa bấm.

**How to apply:**
- Chỉ tự động thứ đo được: sáng tối, ám màu, nền, nhiễu. Bão hoà, Ha, sao, kiểu vệt là gu, không có nút.
- Bẫy đã gặp: nhóm Cả ảnh cân màu chồng lên nhóm Bầu trời (trời thành xanh); nâng đất làm núi xa chìm vào trời; nâng sáng DSO làm lộ nhiễu nền;
  lõi tinh vân cháy kéo Phơi sáng xuống làm mất phần mờ. Mỗi bẫy có một mục trong `gate/autotune_synthetic.py`.
- Cân trắng là một phần của nút, cả ở ảnh Ngân Hà, pano, vệt sao: "Tự động thì nó đc cân cả wb chứ" (2026-12-24). Cân theo giữa trời thì chân trời ngả lục: đo phần trời lục nhất.
- Phần trời lục nhất có khi chỉ là một góc ống kính mất đỏ, hoặc sương sáng đèn: cân theo nó thì cả ảnh hồng ("Bấm auto như này cũng fail", 2026-12-24). Nay chặn bằng `autotune.PINK` so với giữa trời.
- Có đất trong ảnh thì nút khử màu trời bằng `bg_sat` (`autotune._grey_sky`), nhiệt độ màu và Lục/Hồng để 0; không có đất thì cân cả ảnh như trước.
- Pano 20 mm: nút ra −40 / −62, chủ dự án tự chỉnh −47 / −60. Dùng làm mốc khi sửa thước.
- Đo trong luồng của ảnh xem trước (`PreviewThread.measure`), không gọi `prev.render` từ luồng giao diện.
- Thêm thanh mới vào một nhóm: muốn tự động thì thêm vào `autotune.GROUPS` và viết luật, không thì thôi.
