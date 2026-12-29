---
name: cham-anh-bang-gemini
description: Nhờ Gemini soi ảnh để tìm lỗi engine; nó thấy đúng triệu chứng nhưng hay sai nguyên nhân, phải đo lại
metadata:
  type: project
---

Vòng soi ngày 2026-12-23 trên bốn bộ ảnh thật (Orion A7, M31 Dwarf 3, M42 D600, Ngân Hà D4).

**Why:** Gemini nêu đúng: viền stack loang tím, hố trên sương, đất ám tím, sao hồng, định vị hỏng. Nó sai: nguyên nhân sao hồng, lõi M42 "do xử lý" (RAW đã bão hoà), "sao rỗng ruột" là do xử lý (có thật, khoảng 1 % số sao, nhưng đã có trong bản stack). Nó bỏ sót lõi M110 bị xoá ở vòng một; vòng chấm mù nó báo hai bản M110 giống nhau, nhờ vậy lộ ra bản sửa của Claude chỉ chạy trên mảnh cắt.

**How to apply:** đưa ảnh cắt 100 % kèm toạ độ và luật sản phẩm; mỗi lỗi nó nêu phải đo ở từng bước trước khi sửa. So hai bản thì chấm mù (không nói bản nào mới). Sửa xong phải đo ở ảnh cuối của cả ảnh trọn vẹn, mảnh cắt cho kết quả khác. Liên quan: [[ket-qua-trung-tinh]], [[vong-tron-quanh-sao]].
