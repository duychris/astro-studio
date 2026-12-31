---
name: gu-anh-cua-chu-du-an
description: "Gu ảnh đã duyệt: nền trời sáng, xanh lạnh ngả tím; ít sao nhỏ, giữ sao lớn; màu SPCC; Milky Way màu thật, sáng, mép mượt"
metadata:
  type: feedback
  status: active
  agent: Claude
  last_verified: 2026-12-31
---

- **Từ 2026-12-23 mọi ảnh mặc định trung tính, xem [[ket-qua-trung-tinh]]; luật màu lạnh dưới đây chỉ còn cho bản Orion, M31 đã duyệt.**
- Nền trời **sáng**, tông **blue/magenta, xanh lạnh**. Không để nền đỏ hay nâu: chủ dự án thấy AI hay làm nền bị đỏ.
- Dọn bớt sao thừa nhỏ cho trời sạch, ưu tiên giữ sao lớn.
- Cân màu bằng SPCC.
- **Mẫu đã duyệt 2026-12-30 ("Chất lượng rồi"):** `C:\Users\admin\Pictures\AstroStudio\M42_A7_050_het_xanh\output\final.jpg`, M42 của Sony A7 200 mm, 43 tấm không flat, gỡ nền "Giữ bụi", chủ dự án tự chỉnh thanh trượt.
  Nền gần đen, không ám màu; bụi quanh M42 nâu đỏ, tinh vân Đầu Ngựa đỏ đậm, sao xanh rõ, có thanh thông tin với logo app.
- **Cập nhật 2026-12-19:** chủ dự án chê `M42_Astro_v2`, `Orion_A7_v2`, `M42_D600` "nát" hơn bản làm tay và gửi ảnh mẫu (M42 Dwarf HOORGB): nền **tối, mịn** (khoảng 16–34/255), màu tinh vân đậm, sao lớn còn nguyên quầng. Kiểu `clean` ("Nền tối") làm theo mẫu đó. Nền sáng vẫn đúng cho Orion và M31 đã duyệt; chủ dự án chốt Nền tối làm mặc định cho dự án tinh vân mới (2026-12-19).
- **Cập nhật 2026-12-31, thay mức nền tối 16–34/255 ở trên cho dự án mới:** chủ dự án chê ảnh Deneb "nền tối đen mất hết chi tiết", chọn nền "Sáng như bước 9" (khoảng 56/255), vẫn làm mờ bớt sao nhỏ. Xem [[quang-sao-va-bui-khong-phai-nhieu]].
- Nhiễu loang cỡ 8–16 điểm ảnh là thứ làm ảnh trông nát. Đo nó, và luôn đặt cạnh bản làm tay ở mức 100 % trước khi khen ảnh đẹp.
- Ảnh Milky Way: chủ dự án chê màu quá đậm và bảo học theo các nhiếp ảnh gia thiên văn (2026-12-20). Dải Ngân Hà phải nổi nhờ độ sáng,
  màu nhạt; số đo ở docs/nghien-cuu/milkyway-tien-canh.md. Đừng dùng kiểu `galaxy` cho Milky Way.
- Ảnh mẫu Milky Way chủ dự án tự chọn (2026-12-20): "Milky Way over Tatra mountains" của Lukasz Remkowicz. Trời tối xám xanh đá, sáng dần
  xuống chân trời; lõi kem vàng; sao li ti; đất tối trung tính. Đã chê: nền tím hay xanh nhuộm, dải loang mảng, mây vẽ cọ.
  Sau đó chủ dự án bảo thêm kiểu theo A7 (Jason Rice, trời xanh lam) và A8 (Evan McKay, chân trời ấm), bỏ A10 (Anastasia Gulova).
  Khi chủ dự án chỉ nói "chưa được", đừng đoán quá một lần: gửi bảng ảnh mẫu có số cho chọn.
- Viền xấu hay góc tối thì cắt đi, đừng cố cứu.
- **Milky Way, cập nhật 2026-12-21 (thay hướng ở trên cho máy astro mod):** chủ dự án gửi ảnh mẫu của các nhiếp ảnh gia Việt Nam
  (Fan Hải Sapa, Côn Đảo, bãi biển) và chê bản app "tối hù + xám xịt", "màu bất ổn". Muốn: tương phản thấp, mép dải tan mượt vào
  nền, giữ chi tiết, **giữ màu máy ghi được** (máy astro mod: tinh vân đỏ hồng phải hiện), lõi kem trắng ngả cam, bụi tối, sao xanh
  và cam rõ màu, trời xanh tím than. Mức tối thiểu chủ dự án chấp nhận là ảnh bãi biển; số đo của nó (0-255, nửa trên ảnh): trời
  tối 26/27/29, trời giữa 89/83/90, dải 198/152/144, lõi 251/218/198. Đo ảnh ra bằng đúng cách đó trước khi nói "giống mẫu".
  Kiểu `natural` ("Màu thật") trong `milkyway.py` làm theo hướng này; ba kiểu nhuộm (Xám đá, Xanh lam, Ấm) bị chê là tối và xám.
  Cùng ngày chủ dự án chê tiếp: "trời xanh tím quá, bỏ luật nền trời lạnh đi", "nhiều sao nhỏ gây rác", "giảm vùng black, nhiều
  vùng black chết dữ liệu". Vậy với Milky Way: **không nhuộm trời lạnh** (luật nền xanh lạnh ở trên chỉ cho ảnh deep-sky), khử ám màu
  lan rộng trên trời (`decast`), không cắt đen (`lift`), bớt sao nhỏ (`smin`), nền trời mịn (`quiet`). Đo 7 ảnh Milky Way trên APOD
  2024-2026: trời giữa luôn có G thấp nhất hoặc gần trung tính (R≈B), không ảnh nào trời xanh lam đậm. Nhuộm "màu đêm" theo trung vị
  vùng trời tối (`night`) dễ hỏng: nó lật ảnh sang hồng hoặc xanh ngọc, đừng bật lại. Bảng 3 tông trời (trung tính, hơi ấm, tím mận
  nhẹ): chủ dự án chọn **trung tính** (2026-12-21).

**Why:** chủ dự án nói từng ý khi chấm ảnh Orion và M31, rồi duyệt hai bản đó.

**How to apply:** giá trị nằm trong `presets.py` (`COOL_SKY`, `nebula`, `galaxy`). Đổi preset là đổi gu, phải hỏi. Bản đã duyệt do gate canh, xem [[gate-va-cache]].

**Ghép tiền cảnh vào trời đêm (2026-12-21):** chủ dự án chê bản ghép D4 vì núi xa sáng như ban ngày ("ban đêm mà núi sáng thế"). Chuyện này chỉ nói về bản ghép tay từ khung chụp giờ xanh. **Đừng suy ra app được làm tối đất: cấm, xem [[ket-qua-trung-tinh]] (2026-12-23).** Chủ dự án hỏi có nên tin Claude ở việc thẩm mỹ: Claude tự nhận mắt thẩm mỹ của mình chưa đáng tin, chủ dự án là người chấm.
Kết quả (2026-12-21): chủ dự án dừng việc làm tay D4, chê thẩm mỹ của Claude. Từ đó trở đi, với việc chỉnh màu và độ sáng ảnh, Claude chỉ làm phần kỹ thuật và đưa bảng đánh số để chủ dự án chọn ngay từ đầu, không tự chọn một bản rồi gửi.
- **Cập nhật 2026-12-22:** chủ dự án nói kiểu nền sáng và Thiên hà "có dùng đc đâu" và bảo bỏ chọn Kiểu ảnh. Giao diện chỉ còn Nền tối; đừng thêm lại nút chọn kiểu cho ảnh DSO.
- **2026-12-24, ghép thử giờ xanh D4 bằng script ngoài app:** chủ dự án chê "Quá gắt, quá gắt, không có tý gì gọi là MƯỢT", và hỏi "Việc này liên quan gì tới app?". Dải Ngân Hà phải mượt: đừng đẩy tương phản cục bộ, đừng để mây bụi thành mảng rời có mép.
- **2026-12-24, màu dải Ngân Hà:** chê vùng ám xanh ở khe bụi cạnh lõi, "thực tế làm gì có màu đấy". Chỗ tối không có màu riêng: khe bụi xám hoặc nâu, lõi kem cam, bão hoà lõi khoảng 21 % (trung vị 19 ảnh đoạt giải; ảnh làm tay D4 19 %). Dải nổi nhờ độ sáng, không nhờ bão hoà.
  Đừng làm ảnh bằng script riêng khi chủ dự án nói về app: việc phải nằm trong app, muốn thử ngoài app thì nói trước và hỏi.
