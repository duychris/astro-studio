# Thử RAW OPPO Find X9 Ultra và so với Sequator

Chép 2026-12-29 từ phần chưa commit của `docs/HANDOFF.md` ở `feat/timelapse`. Chữ bên dưới giữ như lúc viết (24 và 25/12), trước bản 0.4.0.
Đọc kèm các điểm đã đổi sau đó, theo `docs/HANDOFF.md` trên `main`:

- Đèn rọi vào đất, vệt sao nối ngang cành cây, bỏ kiểu Xoáy: đã làm ở 0.4.0 (mục "Vệt sao kiểu mới, bỏ đèn rọi").
- `camera.embedded_jpeg` lấy nhầm gain map: `main` ghi chưa sửa.
- "Bản stack lấy màu của khung số 1": **đã bị bác bỏ** ở mục "Sửa các lỗi Gemini soi ở 0.3.9". Đo tuyến tính thì bản stack khớp trung bình 30 khung, màu lục có sẵn trong file máy. Đừng sửa theo hướng ghi ở cuối file này.
- Các lỗi khác ghi PENDING bên dưới: chưa đối chiếu với `main`.

## Thử RAW điện thoại OPPO Find X9 Ultra (Claude, 2026-12-25)

Bộ ảnh: thẻ `memory/bo-anh-x9-ultra.md`. Code trong repo chưa sửa. Chạy bằng bản sao của `main` (7cedfc1), KHÔNG phải nhánh đang mở ở thư mục repo chính: nhánh `feat/timelapse` vẫn stack bằng Siril.
Dự án ở `Pictures\AstroStudio`: `thu-x9ultra-tripod-cay-sach` (83 tấm), `thu-x9ultra-main-92tam`, và loạt dọc 00:08 làm thành `x9ultra-doc-ngan-ha`, `x9ultra-doc-vet-sao`, `x9ultra-doc-vet-sao-dau-to`, `x9ultra-doc-timelapse`. Ba bản cũ `thu-x9ultra-tripod-cay` (97 tấm, lẫn đèn), `thu-x9ultra-main-16tam`, `thu-x9ultra-20261225` (Siril) đã vào Thùng rác 2026-12-25.

- **Tách cây trên tripod thật có cây (loạt 22:57), VERIFIED bằng mắt ở 100 %:** nhận đúng tripod, trời và sao nằm đúng giữa các cành, không mảng xám, không viền sáng quanh thân.
  Còn sót: đầu cành mảnh nhất mất (cả ở bản 83 tấm sạch, nên không phải do đèn), cành nhỏ mềm hơn một tấm đơn; cọc mảnh trên đồi mờ và có vệt dọc trên trời cạnh nó; vài sao sát đồi, trái thân cây, kéo đuôi ở bản 83 tấm.
  Đất tính ra trôi 14 và 7 điểm ảnh, đo trên ảnh gốc máy xê dịch khoảng 1: vẫn nhận đúng nhờ ngưỡng 10 % quãng sao đi, nhưng bộ ngắn có thể nhầm sang tracker (ASSUMPTION).
- **LỖI, PENDING: đèn pin ngấm vào đất.** Đất ghép bằng trung bình thẳng (`land_mean`), không loại tấm lạ; `badframes.worth_checking` bỏ qua ống từ 35 mm trở xuống nên không báo.
  Bản lẫn đèn so với bản sạch: thân cây sáng hơn khoảng 30 %, đất dưới cây khoảng 60 %, chạc cây xám mờ. Trung bình thẳng là chủ ý (mây trôi), nên sửa thì báo hoặc bỏ tấm bị rọi, đừng đổi cách ghép.
- **LỖI, PENDING: ảnh xem trước.** `camera.embedded_jpeg` (cả trên `main`) lấy nhầm bản đồ độ sáng (gain map) của JPEG Ultra HDR trong DNG, vì dừng ở điểm kết thúc của ảnh thu nhỏ trong EXIF.
  Ảnh xám bệt, đất tím; dùng cả ở cọ tô đất, nhận pano, nhận flat, mosaic. Khi sửa: JPEG chính có thẻ xoay riêng, mà `scan.preview_rgb` và `landbrush.first_look` tự xoay theo DNG, dễ xoay hai lần.
- **Sọc nhiễu hai mép, loạt 02:22, không có dark:** 92 tấm so với 16 tấm cùng engine thì sọc nhạt còn khoảng một nửa nhưng dài hơn, chưa hết.
- **Loạt dọc 00:08, xong cả ảnh Ngân Hà, vệt sao, hai video (có bản khử nhiễu), đã soi bằng mắt.** Chạy bằng bản thử, CHƯA đưa vào app, chưa chạy gate.
  Bản vá so với `main` 7cedfc1: `docs/nghien-cuu/x9-ultra-ban-thu.patch`. Có vùng toạ độ và số thứ tự tấm viết cứng cho riêng bộ này, phải thay bằng cách tự nhận trước khi đưa vào. Khử nhiễu video: `docs/nghien-cuu/x9-ultra-khu-nhieu-video.py`, cũng viết riêng cho bộ này.
- **Lỗi app tìm được, PENDING:** `trails.join` nối vệt làm nát cành cây; `trails.sensor_colour` loang màu; RAW dọc ở timelapse sai chiều; tripod bị nhận nhầm là tracker (đất trôi 120, sao 933 điểm ảnh, ngưỡng 10 % quá thấp); đường nối trên trời quanh cây; đất trung bình ngấm tấm bị đèn rọi.
- **Chủ dự án quyết 2026-12-25:** bỏ kiểu và thanh Xoáy; vệt sao chổi đầu to hơn vệt nhưng nhỏ thôi, to quá là "giả"; cần thanh Màu sao. Khi đưa vào app sửa cả `gate/gui_trails.py` và `gate/trails_synthetic.py` (còn nhắc swirl).
- CHƯA thử: tô đất bằng cọ hay AI trên bộ này (vùng đất do Claude tô bằng script).

## So với Sequator 1.6.2 (Claude, 2026-12-24)

- **So với Sequator 1.6.2** trên cùng 30 TIF Xiaomi. Ảnh và file: `Pictures\AstroStudio\so-sequator-20261224`; Sequator nằm ở `Downloads\Sequator\app`.

| | App (vừa stack xong) | Sequator, bù méo | Sequator, mặc định |
|---|---|---|---|
| Cỡ sao giữa / góc (px; một khung: 2,71 / 2,77) | 2,69 / 2,67 | 2,75 / 3,68 | 4,17 / 6,76 |
| Tín hiệu trên nhiễu của sao mờ (một khung: 5,6) | 16,9 | 13,9 | 7,4 |
| Điểm nóng | sạch | còn vệt màu | còn vệt màu |
| Đỏ/lục, lam/lục (trung bình 30 khung: 0,877 / 0,854) | **0,760 / 0,747** | 0,887 / 0,879 | 0,881 / 0,872 |

- **LỖI CHƯA SỬA, chờ chủ dự án: bản stack lấy màu của khung số 1.** `stack_camera` dùng `-norm=addscale`, Siril kéo mọi khung về khung mốc theo từng kênh. Khung 1 của bộ này xanh lục nhất
  (đỏ 0,865, lam 0,878 lần trung bình 30 khung); bản stack ra đúng 0,860 và 0,871. Trái luật 0.1.
  Dòng "File TIF của máy vốn ngả lục (đỏ 0,76…)" ở mục dưới là **sai**: lúc đó chỉ so với khung 1.
  Hướng sửa: stack xong thì đưa từng kênh về mức trung bình của các khung đã dùng. Đụng `stack_camera` nên phải tính `version` và chạy lại M31, Orion.
- Gỡ tối góc nâng góc khoảng 4 lần nên quầng sáng bên trái ảnh Xiaomi nổi lên. Sequator để nguyên góc tối. Muốn hết quầng thì bật Gỡ nền.

## Dọn `Pictures\AstroStudio` (Claude, 2026-12-25, chủ dự án đồng ý)

- Đã xoá hẳn `cache/` của 13 dự án: cả bảy trong `portal-0.3.8`, `501835panelsx60sx1nef`, `unstacked201417x30sx4nef`, `timelapse-D4-dem-2-3`, `timelapse-D4-dem-3-3`, `D4-stack-app` và `D600-stack-app` trong `thu-stack-rieng-20261224`.
  `output/`, `project.json`, vùng đất tô tay và `portal-0.3.8/anh` còn nguyên. Script `gate/gui_*.py` nào trỏ vào các dự án này phải chạy lại dự án trước. Bản sao trong scratchpad của phiên cũ có `cache` riêng hay không: chưa kiểm hết.
- Không đụng: `d600alc`, `d600alc-tach-cay`, `timelapse-D4-video`, các dự án `thu-x9ultra-*`.
