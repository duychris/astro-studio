---
name: mau-that-cua-may-anh
description: "Ảnh nhạt màu là do app thiếu ma trận màu máy ảnh và kéo sáng từng kênh; ma trận lấy từ LibRaw"
metadata:
  type: project
---

Màu thô của cảm biến lẫn vào nhau, nhìn nhạt. Cân trắng (theo sao, SPCC, PCC) chỉ nhân từng kênh nên không chữa được; phải nhân ma trận
máy ảnh → sRGB. App thiếu bước này tới 2026-12-22. Chủ dự án là người nhận ra ("app làm mất khá nhiều màu") và muốn áp cho cả ảnh DSO.

**Why:** chỉnh thanh bão hoà trên màu còn lẫn không bao giờ ra đẹp; mất nhiều lượt chỉnh gu mà gốc là lỗi kỹ thuật.

**How to apply:**
- Ảnh nhạt, xám: đo độ rực và kiểm chuỗi màu trước, đừng tăng bão hoà.
- Chỉ dự án mới có tham số `colour`; dự án cũ không có nên giữ ảnh cũ. Đừng tăng `version`.
- Điểm cháy đã mất màu: ma trận phải tắt dần ở đó, nếu không đèn hoá hồng. Màu ngoài sRGB thì làm nhạt, đừng cắt kênh âm (xanh hoá tím).
- Ảnh deep-sky có mức đen là nền trời, phải trừ trung vị trước khi nhân.
- `colour.py`: RAW → tên máy (nhét tên vào một DNG tí hon rồi hỏi libraw) → đường cong cảm biến SPCC → `TYPICAL`. Cách tính từ đường cong
  lệch libraw khoảng 0,1 đến 0,3 trên 9 máy có cả hai nguồn.
- Ma trận phóng to cả lệch cân trắng vài %: M31 Dwarf từng ngả xanh lục dù sao cân đúng. `_no_green` hạ lục xuống đường màu của sao.
- Rìa M31 vẫn lục tới 2026-12-31: `_no_green` chỉ chạy ở chỗ sáng hơn nhiễu, mà nhiễu đo bằng độ tản cả khung, thiên hà phủ kín khung nên đo ra
  gấp 3,4 lần thật (cùng loại lỗi với [[quang-sao-va-bui-khong-phai-nhieu]]). Khoá `spcc.grain` đo bằng `_grain`, chỉ dự án mới.
  Thử màu phải dùng ảnh **có ghi tên máy**: không có tên thì app lấy ma trận trung bình, và M31 đạt trong khi FITS DWARF 3 thật vẫn còn lục.
- Trung vị cả khung không phải nền trời khi vật thể phủ kín khung, và mỗi màu lệch một kiểu: tỉ lệ màu của chỗ mờ tính từ đó là sai.
  Đếm từ phần năm tối nhất của khung thì rìa M31 ra đúng màu sao (`spcc.grain` = 2, 2026-12-31). Gặp chốt màu chặn nhầm thì xem lại mốc trước khi nới chốt.
  Nhưng chốt nhận hydro vẫn tính từ trung vị: ở nền trời lục của M42, tính từ góc tối thì Đầu Ngựa trùng màu rìa M31.
- Hạ lục ở chỗ mờ có hai bẫy, đều lộ ở M42 khi số đo M31 đã đẹp và bài kiểm đã đạt (`_wide_green`):
  tinh vân đỏ hoá hồng cánh sen, nên chỉ hạ ánh sáng mang màu sao già (đỏ/lục dưới khoảng 1,1, lam/đỏ dưới khoảng 0,9);
  ánh sao ấm loang ra bị nhận là thiên hà, thành vòng tím cách sao 12–18 điểm ảnh, nên phải bỏ sao trước rồi trừ một lượng mượt ([[vong-tron-quanh-sao]]).
- Sửa màu thì phải nhìn ảnh M42 và Deneb ở cả khung lẫn soi gần, không chỉ ảnh đang lỗi.
- Viền tím của ống kính bị ma trận đẩy thành lam điện: `_no_deep_blue` chặn ở mức sao nóng nhất (lam gấp 2,6 lần đỏ).
- TIFF có ICC đã được chuyển màu: không áp nữa.

Xem thêm [[gu-anh-cua-chu-du-an]], [[milkyway-pre-stretch]], [[gate-va-cache]].
