# Dùng một AI cho mọi việc chọn vùng

Claude, 2026-12-25. Chủ dự án: "Cái nhận diện này có thể dùng chung với tính năng AI đang sử dụng", rồi "Nghiên cứu đặt con AI ấy vào mọi việc cần chọn vùng",
và "Có train cho nó bằng kho dữ liệu vật thể thiên văn đc ko?". Mới là nghiên cứu: **chưa gắn gì vào app**.

"Con AI ấy" là SAM 2.1 tiny (`landai.py`), model người dùng tự tải, đang dùng cho ô "Giữ tiền cảnh". Khảo sát model và giấy phép: [tach-dat-ai.md](tach-dat-ai.md).
Ảnh của các phép thử dưới đây: `Pictures/AstroStudio/thu-ai-chon-vung-20261225` (trên máy chủ dự án).

## Kết luận

1. **Nên dùng chung**, ở hai dạng: *AI tìm trời* (đã có) và *chạm một cái, AI khoanh cả vật* (chưa có, thử ra tốt nhất).
2. **Timelapse và vệt sao cần cả AI lẫn vệt sao.** AI bắt mép đất rất sát nhưng bỏ qua thanh gỗ, mái hiên chìa lên trời; vệt sao thì ngược lại.
3. **Không dùng AI** cho dải Ngân Hà, khung hỏng, tách sao.
4. **Chưa cần train.** App biết ảnh chụp chỗ nào trên trời nên tự chấm điểm được bằng danh mục có sẵn.

## Từng chỗ chọn vùng trong app

| Chỗ | Hiện nay | AI thử ra sao | Đề nghị |
|---|---|---|---|
| Ngân Hà, ảnh mở sẵn: "Giữ tiền cảnh" | AI tìm trời, sửa bằng cọ | 9 ảnh có đất đều đạt | Giữ. Thêm chạm để thêm hoặc bớt một vật |
| **Timelapse** | App tự đoán một đường ngang ảnh, người dùng không sửa được | Đạt ở hai bộ D4; bỏ sót vật chìa từ trên xuống | **Làm trước**: AI + vệt sao, rồi cho sửa bằng cọ |
| **Vệt sao** | Cùng hàm với timelapse nên cùng lỗi | Đạt trên ảnh đã ghép (1 bộ) | Làm cùng lượt với timelapse |
| **Pano**: tô "Bỏ", "Lấy" trên từng tấm | Tô tay toàn bộ | Chạm vào cây, lều, núi, đất: khoanh đúng | Thêm chạm một cái |
| Pano: đường chân trời | Tự tìm nhờ đất và trời lệch nhau giữa các tấm | Đạt trên 1 ảnh pano đã ghép | Để sau. Đường này cần trước khi có ảnh ghép, chưa thử ở khâu đó |
| **Deep-sky**: thiên hà, tinh vân | Mask theo độ sáng, không chọn riêng từng vật được | Khoanh đúng M31, M32, M110, M42, Ngọn Lửa, vòng Barnard, Hoa Hồng | Tính năng mới: chạm vào vật rồi chỉnh riêng vật đó |
| Deep-sky: gỡ nền | Đo ô nào sáng hơn nền | AI chỉ lấy phần sáng, bỏ quầng mờ của M31 | Không dùng: quầng mờ sẽ bị trừ mất |
| Vết bụi cảm biến | Bấm một điểm, kéo cỡ | Vết tối 10 % trở lên thì được, 5 % thì không | Lợi ít, để cuối |
| Dải Ngân Hà | Tính theo ánh sáng dư | Chạm vào dải: điểm 0,14, chỉ ra một mảng bụi | Không dùng (khớp kết luận 2026-12-24) |
| Khung hỏng, điểm nóng, tách sao | So các khung với nhau | Không thử: phép đo đã đúng việc | Không dùng |

## Số đo

**Cảnh giống ảnh người dùng gửi (Fuji X-T5, 272 tấm).** Không có bộ ảnh đó trên máy; dán thanh gỗ, cây, đồi giả lên các khung D4 thật để có đáp án. Phần trăm trời bị lấy nhầm / đất bị bỏ sót:

| Cảnh | Hiện nay | Chỉ vệt sao | Chỉ AI | AI + vệt sao |
|---|---|---|---|---|
| D4 đêm 3, 167 tấm | 1,7 / 27,3 | 0,8 / 2,6 | 0,0 / 47,2 | **0,4 / 0,9** |
| như trên, 20 tấm | 1,6 / 27,3 | 1,3 / 2,1 | 0,2 / 38,4 | **0,5 / 0,8** |
| như trên, 8 tấm | 1,6 / 27,3 | 0,6 / 2,7 | 0,2 / 36,3 | **0,4 / 0,9** |
| D4 đêm 2, 115 tấm | 1,3 / 28,2 | 1,2 / 2,4 | 0,0 / 46,3 | **0,7 / 1,0** |
| không có vật che | 0,0 / 3,5 | 0,0 / 3,5 | 0,1 / 0,7 | **0,1 / 0,2** |
| đất và gỗ **sáng hơn** trời | 19,0 / 25,3 | 7,4 / 15,1 | 0,1 / 46,8 | 7,1 / 20,3 |

- Ngưỡng của cách vệt sao được chỉnh trên chính các cảnh này, nên số thật ở ảnh lạ có thể kém hơn. Dòng cuối (gỗ được đèn chiếu sáng) vẫn hỏng: chỗ đó cần cọ.
- Hai bộ D4 thật không dán gì: hiện nay lấy biển mây sáng làm trời ở đêm 3 (đất 23 %); vệt sao và AI cùng ra 31 %. Đêm 2 cả ba cách đều 41 %.
- Cách dựa vào vệt sao: `astrostudio/skymask.py` (bản thử, chưa nối vào bước nào). Không cần model nên máy chưa tải AI vẫn hết lỗi.
- Cột "AI + vệt sao" ghép bằng script thử: lấy vùng trời của AI, trừ chỗ tối hơn trời quanh đó và chỗ vệt sao cho là vật che. Phần ghép này chưa có trong `skymask.py`.

**AI tìm trời, 14 ảnh JPEG trong RAW** (Z6, D600, D4, pano 20 mm): 9 ảnh có đất đều đúng, kể cả rạng sáng và biển mây. Ba tấm chỉ có trời: đất 0 %. Một tấm mất nét gần đen vẫn ra đường hợp lý.
Một tấm đen kịt: đất 0 %, vô hại. Không có đáp án vẽ tay nên "đúng" là do mắt nhìn.

**Chạm một cái:** hỏi model một điểm, lấy đáp án nó tự chấm cao nhất.
- Thanh gỗ 0,93–0,96; tán cây 0,95 và 0,88; lều 0,88; núi xa 0,98; biển mây 0,94–0,95; đĩa M31 0,96; vòng Barnard 0,80; Hoa Hồng 0,86. Mép khớp khi nhìn ảnh.
- Hỏng khi chạm vào nhân M31 (chỉ lấy cái nhân), vào vết bụi 5 %, vào dải Ngân Hà, vào thanh gỗ sát mép trên (ra cả bầu trời). Cho thấy phải để người dùng chạm lại, và nên cho chọn giữa ba cỡ vùng model trả về.
- M110 chỉ lấy đúng sau khi làm mờ sao: ở deep-sky nên đưa cho model bản không sao.

**Giá phải trả:** lần đầu xem ảnh 5 giây lúc máy đang bận khoảng 40 % (đo trước đây lúc rảnh: 2,4 giây) và khoảng 2,4 GB RAM trong lúc đó; mỗi lần chạm sau 0,1 giây. Giữ kết quả xem ảnh để chạm tiếp chỉ tốn 17 MB.
Model nhìn ảnh ở 1024 × 1024, nên mép trên ảnh 6000 điểm thô cỡ 6 điểm; phải kéo mép về ảnh lớn hoặc làm mềm.

## Khớp luật

- `AGENTS.md` 0.1, luật 5: các bước xử lý chỉ dùng vùng đã hiện trên màn hình cho người dùng sửa. Timelapse, vệt sao, pano đang **tự đoán mà không cho sửa**. Đưa về cùng một khối "AI tô sẵn, cọ sửa" là hết ngoại lệ này.
- Luật 6 (không thêm AI để đoán thay người dùng): *chạm một cái* hợp luật vì người dùng chỉ. AI tự tô ở timelapse, vệt sao là mở rộng chỗ đã cho phép ở luật 5, cần chủ dự án gật.
- Dự án cũ và ảnh đã duyệt không đổi: mọi thứ mới nằm sau tham số mới của dự án mới.

## Train thêm bằng kho ảnh thiên văn?

**Được về giấy phép, nhưng chưa nên.**

- SAM 2 công bố cả code train; model và code đều Apache-2.0 ([trang của Meta](https://github.com/facebookresearch/sam2), [PyPI](https://pypi.org/project/sam2/)). Hướng dẫn train mẫu của họ giả định card A100 80 GB.
  Máy của chủ dự án chỉ có Intel UHD: phải thuê máy. Chỉ dạy phần đầu nhẹ của bản tiny thì chắc cần ít hơn nhiều (ASSUMPTION, chưa thử).
- Cái khó là **đáp án**. Train cần ảnh kèm vùng khoanh; danh mục thiên văn chỉ có toạ độ và cỡ. Tìm nhanh không thấy kho nào có sẵn vùng khoanh tinh vân trên ảnh nghiệp dư.
  Gần nhất là [OpenNGC](https://github.com/mattiaverga/OpenNGC): có thư mục đường viền vẽ tay cho các tinh vân nổi bật, danh mục theo CC-BY-SA-4.0; chưa rõ riêng phần đường viền theo giấy phép nào.
- Người ta đã làm với SAM trong thiên văn: [đo cỡ thiên hà của Euclid](https://arxiv.org/pdf/2412.03642), [dạy thêm kiểu LoRA cho ảnh nhật hoa](https://eprints.whiterose.ac.uk/id/eprint/238780/1/Liu_2026_ApJS_283_29.pdf);
  [nhóm LSST](https://community.lsst.org/uploads/short-url/4mYyZtGUVVtjUilXfWT5mAyfHtj.pdf) thấy với nguồn sáng loang thì chỉ chấm điểm là chưa đủ và phải dạy thêm bằng một bộ nhỏ.

**Làm trước, không cần train: để danh mục chấm điểm hộ.** App đã định vị được ảnh và có sẵn Messier, NGC, IC, Sh2 kèm toạ độ (`astrostudio/data/catalogue`), phần lớn có đường kính.
Chiếu vật lên ảnh, hỏi model tại đó, bỏ đáp án nào lệch xa đường kính trong danh mục. Người dùng thấy danh sách "M31, M32, M110" và bấm chọn tên. ASSUMPTION: chưa thử; Sh2 và LDN không có đường kính.

Khi nào đáng train: sau khi có bộ vùng do người dùng tự sửa (họ đồng ý gửi), và chỉ cho việc model hiện làm kém: tinh vân mờ, quầng thiên hà, tinh vân tối. Dải Ngân Hà thì tính theo ánh sáng đã đủ.

## Đã làm (2026-12-25)

Chủ dự án chọn làm cả mục 1, 2, 3 bên dưới; trạng thái ở `docs/HANDOFF.md`. Mục danh mục chấm điểm hộ cũng đã thử trên ảnh Orion: 11 trong 14 vật có đáp án vừa cỡ, nhưng chỉ những vật sáng, có mép (M42, NGC 2024) là khoanh đúng; cụm sao thưa và tinh vân mờ thì không.

## Thứ tự đề nghị

1. **Timelapse và vệt sao**: nối `skymask.py`, có model thì AI lo mép đất, thêm cọ sửa ở trang Hoàn thiện. Hết lỗi người dùng báo.
2. **Chạm một cái** trong khối cọ dùng chung (Giữ tiền cảnh, pano Bỏ/Lấy, và chỗ mới ở mục 1).
3. **Chọn vật ở deep-sky**, có danh mục gọi tên. Cần thiết kế: vùng chọn dùng với thanh nào, viền mềm bao nhiêu.
4. Đường chân trời pano, vết bụi: chỉ làm nếu còn thấy cần.
