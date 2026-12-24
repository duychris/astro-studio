# Model AI giúp tô vùng đất: ứng viên và giấy phép

Claude, 2026-12-24. Chủ dự án hỏi có nhúng được AI chạy trên máy không, rồi chọn việc "Tô sẵn vùng đất" với điều kiện **chưa tải, chưa gắn vào app**.
**Chốt cùng ngày, lời chủ dự án:** "App miễn phí, open source. AI sẽ là tính năng tải thêm - người dùng tự tải model". Bộ cài không kèm model.
Giấy phép đọc ở trang gốc. **Đã gắn SAM 2.1 tiny vào app theo lối tìm trời**, xem "Chốt: hỏi TRỜI" gần cuối; các mục trước đó là lúc còn khảo sát.

## Vướng luật của dự án

`AGENTS.md` mục 0.1: luật 5 "Vùng đất do người dùng tô, app không đoán", luật 6 "Đừng thêm thuật toán hay AI để đoán thay người dùng".

- **Người dùng chấm, AI lan tới mép:** người dùng vẫn là người chỉ đâu là đất, AI chỉ đỡ phần tô tỉ mỉ. Hợp luật 5.
- **AI tự tìm trời, app tô nháp:** app đoán trước, người dùng sửa. Trái luật 5 và 6, chỉ làm khi chủ dự án đổi luật.

## Dùng được

| Model | Giấy phép trọng số | Cỡ | Cách dùng | Ghi chú |
|---|---|---|---|---|
| **SAM 2.1 tiny** (Meta) | Apache-2.0, README của Meta ghi rõ gồm cả checkpoint | ONNX: 109 MB + 17 MB, gói zip 117 MB | Chấm vài điểm, model tìm cả mảng | Bản ONNX do vietanhdev (tác giả AnyLabeling) xuất, cũng Apache-2.0 |
| **skyseg** (xiongzhu666, U²-Net) | MIT, xem lưu ý bên dưới | ONNX 176 MB | Tự tìm trời | Tác giả ghi: chi tiết của toà nhà hay bị nhận nhầm là trời |
| Depth Anything 3 Mono Large (ByteDance) | Apache-2.0 | 1.337 MB | Tự tìm trời, kèm độ sâu | Quá nặng. Bản Small (137 MB) không có phần tìm trời |

Lưu ý về skyseg: file LICENSE trong kho là MIT, nhưng bản 176 MB tác giả để ở Baidu chứ không để trong kho, và không nói học từ ảnh nào.
Trước đó tác giả còn viết không công bố bản chính xác cao vì dùng trong sản phẩm của họ.

## Người dùng tự tải thì giấy phép còn vướng gì

App không phát tán model nên không cần quyền đóng gói, cũng không phải lo model có hợp GPL không. Còn lại hai câu: người dùng có được dùng nó để làm ảnh không, và có tải được dễ dàng không.

| Model | Người dùng tự tải thì sao |
|---|---|
| MoGe-2 (Microsoft), Mask2Former (Meta) | Trọng số CC BY-NC(-SA) 4.0: chơi ảnh cho vui thì được, **bán ảnh hay chụp thuê thì không**. Dùng thì app phải nói rõ. Vài trang đăng lại MoGe-2 vẫn ghi nhầm là MIT |
| SAM 3 (Meta) | Giấy phép riêng, không cấm thương mại, cấm vài mục đích như quân sự. Phải có tài khoản Hugging Face và xin duyệt mới tải được, 3,4 GB: quá phiền |
| SegFormer (NVIDIA) | Vẫn loại: chỉ cho "nghiên cứu hoặc đánh giá", làm ảnh cá nhân không nằm trong đó |
| SkyWater-Seg | Vẫn loại: trang ghi MIT nhưng là SegFormer MiT-B2 dạy thêm, nhiều khả năng vướng điều khoản NVIDIA |

SAM 2.1 (Apache-2.0) và skyseg (MIT) không giới hạn việc bán ảnh, nên vẫn đứng đầu.
Bài học: trang GitHub ghi MIT là nói về **code**. Phải tìm dòng nói riêng về trọng số.

## Chưa biết

- Không tìm thấy model nào công bố trọng số mà học từ ảnh phong cảnh có sao. Bài arXiv 1712.09161 ghi nhận việc tìm trời kém đi ở ảnh đêm.
  Google có bài về tách trời ảnh thiếu sáng (arXiv 2006.10172); tìm chưa thấy trọng số.
- Khó nhất chắc là núi đen trên trời đen, sương sát chân trời, cây, bụi Ngân Hà. (Đã thử, xem dưới: SAM làm được trừ cây; làm sáng trước thì kém đi.)
- SAM thu ảnh về 1024 × 1024 nên mép thô so với ảnh 24 MP. Phải kéo mép về ảnh lớn, hoặc để người dùng sửa bằng cọ.

## Khi gắn vào app

**Màn hình, lời chủ dự án (2026-12-24):** "cho người dùng danh sách và tính năng của từng model kèm dung lượng. Bấm là tải thôi".

- Một hộp danh sách, mỗi model một dòng: tên, làm được gì (một câu, tiếng thường), dung lượng, nút **Tải**. Đang tải thì dòng đó hiện thanh tiến độ và nút Dừng; tải xong hiện "Đã có" và nút Xoá.
  Model nào cấm thương mại thì thêm đúng một dòng "Không dùng cho ảnh bán". Tác giả và giấy phép để ở chữ nhỏ có link, không bắt bấm đồng ý.
- Mở từ thanh menu, và từ một nút cạnh cọ ở ô "Giữ tiền cảnh" khi máy chưa có model nào làm việc đó.
- **Chỉ model đã chạy đạt trên ảnh đêm thật mới được vào danh sách.** Hiện mới có SAM 2.1 tiny.
- Trong code: mỗi model là một `downloads.Item` cộng tên và câu mô tả; dùng lại `gui/data.Download` (đã có dừng, tải tiếp, kiểm SHA-256). Gói `.zip` thì giữ nguyên và đọc thẳng bằng `zipfile`.
- Model phải nằm **ngoài thư mục cài**: trình cài xoá file cũ khi cập nhật, để trong đó là mỗi bản mới người dùng phải tải lại.
- Model tự đoán đất (skyseg) mà vào danh sách thì trái luật 5 ở trên: phải được chủ dự án đồng ý riêng.

- Theo lối của danh mục sao Gaia (`downloads.star_catalogue`, `gui/data.py`): app mời, người dùng bấm nút thì tải thẳng từ nguồn, ghim SHA-256, đứt mạng thì tải tiếp. Hiện tên model, tác giả, giấy phép và cỡ tệp trước nút tải.
- Không có model thì cọ tay chạy y như cũ, không nhắc đi nhắc lại.
- SAM 2.1 tiny có hai nguồn, đều Apache-2.0: `vietanhdev/segment-anything-2.1-onnx-models` (một gói 117 MB) và `onnx-community/sam2.1-hiera-tiny-ONNX`
  (tệp rời, bản int8 khoảng 61 MB, bản đủ khoảng 156 MB). Bản int8 nhẹ hơn nhưng chưa biết mép có kém đi không.
- Bộ cài hiện không có gì để chạy model. `cv2.dnn` của OpenCV 5.1 đang kèm chạy được SAM 2.1 tiny, nên chưa cần ONNX Runtime (MIT, 16,7 MB).
- Ghi model vào `THIRD_PARTY.md` là đồ người dùng tự tải.

## Đã thử: SAM 2.1 tiny trên ảnh đêm thật (2026-12-24)

Tải 116.507.723 byte từ `vietanhdev/segment-anything-2.1-onnx-models`, SHA-256 `c602cb3f6fd297312a415f885f0df3f0eef9fbb334b069c9d30e828f2ae7c69a` khớp. Chạy ngoài app, để ở thư mục tạm, không vào repo.
Bảy ảnh JPEG nhúng trong RAW, thu cạnh dài về 2048 (riêng ảnh pano 20 mm chỉ có 640): núi Z6, đồi chè có sương và đèn, cây trơ cành, lều sáng, hai ảnh D4 núi tối trên biển mây, chân trời phẳng có đèn.
Ảnh: `Pictures/AstroStudio/thu-ai-to-dat-20261224`.

- **Đạt:** mép núi bám tốt, kể cả núi tối trên trời tối và núi xa sau sương. Cả bảy ảnh, vùng tô không lem lên trời trống. 2 đến 4 lần chấm mỗi ảnh.
- **Không đạt: cây trơ cành.** Ra một cục gồm cả trời giữa các cành, hoặc chỉ được thân. Cây vẫn phải tô tay hoặc bỏ qua. Núi xa xếp nhiều lớp thì mỗi lớp cần một lần chấm.
- **Mỗi lần chấm hỏi model riêng một mảng, rồi cộng các mảng lại.** Dồn mọi điểm vào một lần hỏi thì model rối, có ảnh lem kín trời. Giữ mảng dính với điểm chấm, lấp lỗ nhỏ, còn khe hẹp giữa hai mảng thì phải khép.
- Đưa **ảnh gốc**, không làm sáng: làm sáng thì mất núi phụ ở ảnh D4. Không cần điểm "đây là trời".
- Lệch so với chỗ đổi sáng mạnh nhất gần đó: giữa 1 đến 4 điểm ảnh ở cỡ 2048, tức khoảng 3 đến 12 điểm ở ảnh 6000. Ở ảnh có cây và núi nhiều lớp thước này đo nhầm sang mép khác nên 90 % lên tới 34, đừng dùng làm chuẩn.
- **OpenCV 5.1 trong app chạy được luôn**, mask trùng từng điểm với ONNX Runtime: không cần thêm thư viện. Nạp ảnh 2,4 s một lần (ONNX Runtime 1,5 đến 1,8 s), mỗi lần chấm khoảng 0,1 s.
- **Chưa thử:** so với vùng người dùng tự tô (trên máy không còn file `land_*.png` nào), kéo mép về ảnh đủ cỡ, trên bản stack, RAM và tốc độ ở máy yếu, bản int8 và bản Small.

## Chốt: hỏi TRỜI, đừng hỏi đất (2026-12-24)

Chủ dự án hỏi "Tô TRỜI sẽ dễ hơn tô ĐẤT chứ?". Đo lại trên bảy ảnh thì đúng: trời là một mảng liền, một câu hỏi là xong, và lấy luôn cây trơ cành, núi xa, sương, đèn, tức mọi chỗ mà hỏi từng ngọn núi còn sót.
Sau đó chủ dự án chốt cho app tự hỏi ngay khi tích "Giữ tiền cảnh" (luật 5 trong `AGENTS.md`).

- 206 điểm hỏi rải trên phần trời của bảy ảnh: 200 điểm cho mask khớp đáp án của số đông trên 0,97. Sáu điểm lệch đều ở ảnh cây trơ cành sát mép.
- App hỏi từ 5 điểm ở nửa trên, lấy đáp án được bốn đáp án kia đồng ý nhất: khớp từ 0,996 trên cả bảy ảnh. Pano 20 mm (tỉ lệ 2:1) cũng đạt.
- Bẫy: model hay thích "cả tấm ảnh" nhất (trừ điểm đáp án phủ đáy ảnh, `BOTTOM`); chấm lên Ngân Hà thì có khi chỉ ra cái lõi (bắt đáp án phải chạm mép trên); chừa vệt vài điểm ảnh sát viền (`to_the_rim`).
- Ngưỡng 0 của model nằm cao hơn mép núi 2 đến 3 phần nghìn cạnh dài; lấy −1 thì sát hơn (`EDGE`).
- Cây trơ cành: lấy cả tán, gồm trời giữa các cành. Dùng được, không phải tô tay.
- RAM: nửa nặng của model cần khoảng 2,4 GB trong lúc xem ảnh. App nạp, dùng, thả ngay; sau đó còn đúng mức ban đầu.
- **SAM không khoanh được dải Ngân Hà**: chấm vào dải thì ra cả bầu trời, hoặc gần như không ra gì, kể cả khi bỏ sao và kéo tương phản. Mask Ngân Hà vẫn tính theo ánh sáng.

## Nguồn

- SAM 2: <https://github.com/facebookresearch/sam2>, bản ONNX: <https://huggingface.co/vietanhdev/segment-anything-2.1-onnx-models>
- skyseg: <https://github.com/xiongzhu666/Sky-Segmentation-and-Post-processing>, bản đăng lại: <https://huggingface.co/JianyuanWang/skyseg>
- Depth Anything 3: <https://github.com/ByteDance-Seed/Depth-Anything-3>
- MoGe: <https://github.com/microsoft/MoGe>, SegFormer: <https://github.com/NVlabs/SegFormer>, SkyWater-Seg: <https://huggingface.co/Realcat/skywater_seg>
- Mask2Former: <https://github.com/facebookresearch/Mask2Former/blob/main/MODEL_ZOO.md>, SAM 3: <https://huggingface.co/facebook/sam3>
- Tìm trời ở ảnh đêm: <https://arxiv.org/abs/1712.09161>, <https://arxiv.org/abs/2006.10172>
- ONNX Runtime: <https://github.com/microsoft/onnxruntime>
