# Tách cây khỏi trời: mảng xám quanh tán cây

Claude, 2026-12-25, theo ảnh d600alc của chủ dự án (D600, 20 mm, 6 tấm x 2 phút). Chủ dự án: "Có 2 kiểu chụp là tripod và tracker nên hướng xử lý cần linh hoạt đấy".
**Đã vào app ngày 2026-12-25: `astrostudio/seethrough.py`, bật bằng `see_through` ở bước `mw_split` của dự án mới.** Bài kiểm có đáp án: `gate/seethrough_synthetic.py`. Phần dưới là ghi chép lúc nghiên cứu; chỗ khác với app thì theo mục cuối.

(Chủ dự án: "Làm cho cả tripod và tracker, app tự nhận kiểu chụp, dự án cũ giữ nguyên ảnh".)

## Vì sao có mảng xám

1. **App tưởng máy đứng yên.** Bộ này chụp bằng tracker: sao tròn trong từng tấm, còn đất trôi giữa các tấm. `land_cam` cộng thẳng sáu tấm nên ra sáu cái cây lệch nhau, thành đám nhoè. Từng tấm riêng thì cành vẫn rõ.
2. **Cả vùng tô bị coi là đất.** Tán cây phần lớn là trời nhìn qua kẽ lá, nhưng nhận màu và thanh trượt của đất, nên thành mảng khác màu.
3. Sao trong vùng tô lấy từ bản không căn sao, nên thành vệt.

Viền trắng dọc sườn đồi cũng do nguyên nhân 1.

## Cách mới: ảnh = trời sạch x bóng cây

- **Bóng cây T** (0 đến 1): độ sáng ở điểm đó chia cho độ sáng trời quanh đó (bỏ sao, rồi lấy mức bao phía trên).
  Tripod: đo trên bản cộng không căn sao. Tracker: đo trên một tấm, chọn tấm nét nhất: 2 % chỗ T đổi gắt nhất trong vùng tìm. Tự chọn ra 7032 (d600alc, đúng tấm chọn bằng mắt) và 7692 (D600).
- **Trời sạch**: cây xê dịch so với sao, nên chỗ tấm này che thì tấm khác hở. Mỗi tấm chia cho T của nó, cân theo T bình phương, bỏ chỗ T dưới 0,35.
- **Mask trời** đưa cho cân màu và thanh trượt là T, không phải vùng tô. Vùng tô chỉ còn nói "tìm cây ở đây", nới thêm bằng quãng đất trôi: tracker làm cây xê dịch (bộ D600 hơn 200 điểm ảnh) nên vùng tô chỉ khớp một tấm. Phần nới đang đặt tay (90 và 260), trong app phải tính từ phép căn. Chỗ sáng không nối với trời (lều, đèn) vẫn là đất.
- Thân cây và mặt đất lấy thẳng từ tấm đó (tracker) hoặc bản cộng (tripod).

## Tự biết tripod hay tracker

Độ trôi của sao giữa tấm đầu và cuối, chia cho độ trôi lớn nhất nếu máy đứng yên (15,04 giây cung mỗi giây): D4 0,99; d600alc 0,13; D600 khoảng 0,05. Phép căn sao của app đã có sẵn số này.
Vùng trời gần cực sao trôi ít cả khi đứng yên: phải tính theo xích vĩ (có định vị sao), đừng dùng số lớn nhất. Chưa làm.

## Đo

| Bộ | Kết quả |
|---|---|
| Tripod: 15 tấm D4 thật, cắm bóng cây thật đứng yên, có đáp án | sai số ở vùng cây: app 5,1 % mức trời, cách mới 2,0 %; vệt sao giữa cành hết |
| Tracker: d600alc, chạy trọn các bước của app với thanh trượt của chủ dự án | cây rõ cành, mảng xám hết, viền trắng gần hết, lều và bãi chè nét hơn |
| Tracker: `Downloads\D600`, 11 tấm x 3 phút, tấm đầu ISO 400 các tấm sau 560 | app xoá gần mất cây, cỏ nhoè thành vệt xoay; cách mới giữ cây, bụi, núi xa; trời sau cây dựng lại trọn vẹn |

## Còn lại

- (Đã sửa, xem mục cuối) Viền sáng mảnh ở mép đồi và thân cây; trời giữa các cành dày còn hơi xám; một đốm tím nhỏ trên đỉnh đồi.
- Đất của tracker lấy từ một tấm nên nhiễu hơn. Có thể căn các tấm theo đất rồi cộng, trừ phần cành lay vì gió. Chưa thử.
- Chưa thử: tripod có cây thật (máy không có bộ nào), gió mạnh, cây lá dày, cây trước dải Ngân Hà sáng, mây trôi nhanh sau cây, bộ chỉ có một tấm.
- D600: cành hơi ngả đỏ, góc tối dưới bên trái có hạt tím (tấm 7692 thiếu sáng, thanh vùng tối của đất kéo 0,5), mép trái ảnh có vài cột bị kéo vệt vì phép nắn thiếu dữ liệu.
- Chọn tấm chỉ theo độ nét; chưa tính tới tấm đó thiếu sáng hay cây bị cắt khỏi khung.
- Bản d600alc đã gửi chủ dự án dùng mã cũ hơn; mã chung hiện nay mới dựng lại ảnh ghép, chưa chạy lại hết các bước của app. Tốn khoảng 90 giây cho 11 tấm, chưa tối ưu.
- Đưa vào app thì là tham số mới, dự án cũ giữ nguyên ảnh ([gate-va-cache](../../memory/gate-va-cache.md)).

## Trong app khác lúc nghiên cứu ở đâu

- **Nhận kiểu chụp** bằng độ trôi của đất trong khung (tính từ phép căn, định vị sao và giờ chụp), không bằng độ trôi của sao: đất trôi dưới 4 điểm ảnh hoặc dưới 10 % quãng sao đi là tripod. D4: đất 2, sao 80. d600alc: 87 và 100. D600: 385 và 397.
- **Vùng tô** được dời theo từng tấm bằng cùng phép tính, không nới tay.
- **Núi mờ, biển mây (D4)**: độ sáng không phân biệt được với trời, lần đầu app coi núi xa là trời và để lại ranh giới màu. Nay: dưới một sườn rộng hơn 8 % bề ngang thì mọi thứ trong vùng tô là đất; quanh đó không có gì tối hẳn thì theo đúng vùng tô.
- **Vùng tô lấn sang trời** (AI tô cả khoảng trời giữa thân cây và mép ảnh D600): sáng như trời và có mật độ sao như trời thì là trời. Đèn thành phố dưới mây không tính là sao.
- **Cành ngả đỏ ở D600** có sẵn trong ảnh gốc (JPEG của máy trong CHI_7698.NEF cũng đỏ, chỗ gần chạc cây): không sửa.
- **Góc tối ngả tím ở D600** không do tách cây: tấm đơn và trung bình 11 tấm cùng màu ở đó (289/349/203 và 290/348/207 trước cân màu).
- **Viền sáng mảnh dọc thân cây và mép đồi** do bước hoàn thiện (`mwlayers.py`), không phải do tách: điểm ảnh ở mép nửa cây nửa trời, thanh trượt chia ánh sáng theo diện tích nên phần trời trong đó được chỉnh khác trời bên cạnh. Nay chia theo lượng sáng, trời ở mép được đo như trời sau cây và nhận trọn mức chỉnh. Cảnh vẽ có đèn thành phố thấp: chỗ sáng nhất cạnh thân so với trời xa, thanh bớt sương 100: 1,571 trước, 1,002 sau.
- Chưa thử: bộ tripod thật có cây, tán lá dày, gió mạnh.
