# Model AI giúp tô vùng đất: ứng viên và giấy phép

Claude, 2026-12-24. Chủ dự án hỏi có nhúng được AI chạy trên máy không, rồi chọn việc "Tô sẵn vùng đất" với điều kiện **chưa tải, chưa gắn vào app**.
Mới đọc tài liệu và giấy phép ở trang gốc. Chưa chạy model nào, chưa có con số nào trên ảnh đêm của mình.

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
Trước đó tác giả còn viết không công bố bản chính xác cao vì dùng trong sản phẩm của họ. Muốn đóng vào bộ cài thì nên hỏi tác giả một câu.

## Không dùng được

| Model | Vì sao |
|---|---|
| MoGe-2 (Microsoft) | Code MIT nhưng trọng số CC BY-NC-SA 4.0, cấm thương mại. Vài trang đăng lại vẫn ghi MIT |
| SegFormer (NVIDIA) | Chỉ cho nghiên cứu và đánh giá |
| SkyWater-Seg | Trang ghi MIT, nhưng là SegFormer MiT-B2 dạy thêm: nhiều khả năng vướng điều khoản NVIDIA |
| Mask2Former (Meta) | Code MIT, trọng số trong MODEL_ZOO là CC BY-NC 4.0 |
| SAM 3 (Meta) | Giấy phép riêng, phải xin mới tải được, 3,4 GB. Chưa đọc điều khoản |

Bài học: trang GitHub ghi MIT là nói về **code**. Phải tìm dòng nói riêng về trọng số.

## Chưa biết

- Không tìm thấy model nào công bố trọng số mà học từ ảnh phong cảnh có sao. Bài arXiv 1712.09161 ghi nhận việc tìm trời kém đi ở ảnh đêm.
  Google có bài về tách trời ảnh thiếu sáng (arXiv 2006.10172); tìm chưa thấy trọng số.
- Khó nhất chắc là núi đen trên trời đen, sương sát chân trời, cây, bụi Ngân Hà. Nên đưa cho model bản đã làm sáng (`landbrush.brighter`) thay vì ảnh gốc.
- SAM thu ảnh về 1024 × 1024 nên mép thô so với ảnh 24 MP. Phải kéo mép về ảnh lớn, hoặc để người dùng sửa bằng cọ.

## Nếu gắn vào app

- Bộ cài hiện không có gì để chạy model. ONNX Runtime: MIT, file cài 16,7 MB. OpenCV đang kèm (5.1) có sẵn `cv2.dnn` đọc được ONNX, chưa thử với các model này.
- Bộ cài đang 242 MB, mỗi lần cập nhật là tải lại cả file. Đóng SAM vào thì thêm khoảng 130 MB **mỗi lần** cập nhật.
  Nên để tải riêng một lần khi người dùng bật lần đầu, như FFmpeg của Timelapse.
- Không có model thì cọ tay vẫn phải chạy như cũ. Ghi giấy phép vào `THIRD_PARTY.md`.

## Đề nghị

Thử SAM 2.1 tiny trước, ngoài app, trên vài ảnh đêm thật: chấm 1 đến 3 điểm vào đất rồi so với vùng tô tay. Mép núi sai nhiều thì bỏ, không gắn.
Đường không cần AI: cọ bám mép bằng `cv2.grabCut` có sẵn trong app, không tải gì, cũng chưa thử.

## Nguồn

- SAM 2: <https://github.com/facebookresearch/sam2>, bản ONNX: <https://huggingface.co/vietanhdev/segment-anything-2.1-onnx-models>
- skyseg: <https://github.com/xiongzhu666/Sky-Segmentation-and-Post-processing>, bản đăng lại: <https://huggingface.co/JianyuanWang/skyseg>
- Depth Anything 3: <https://github.com/ByteDance-Seed/Depth-Anything-3>
- MoGe: <https://github.com/microsoft/MoGe>, SegFormer: <https://github.com/NVlabs/SegFormer>, SkyWater-Seg: <https://huggingface.co/Realcat/skywater_seg>
- Mask2Former: <https://github.com/facebookresearch/Mask2Former/blob/main/MODEL_ZOO.md>, SAM 3: <https://huggingface.co/facebook/sam3>
- Tìm trời ở ảnh đêm: <https://arxiv.org/abs/1712.09161>, <https://arxiv.org/abs/2006.10172>
- ONNX Runtime: <https://github.com/microsoft/onnxruntime>
