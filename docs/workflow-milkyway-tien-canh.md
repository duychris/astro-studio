# Workflow chuẩn: Dải Ngân Hà ghép tiền cảnh

Tổng hợp từ các hướng dẫn của dân chụp phong cảnh đêm (2026-12-22). Nguồn ghi ở cuối. Đây là cách người ta làm bằng tay trong Lightroom/Photoshop. App phải làm theo cùng thứ tự và cùng nguyên tắc.

## Chụp (để biết dữ liệu nào có)

- **Trời:** f/2.8, ISO cao (6400–12800), 8–15 s, chụp 20–40 khung để xếp chồng.
- **Tiền cảnh:** chụp ở giờ xanh (khoảng 40 phút trước bình minh hoặc sau hoàng hôn), ISO thấp, khép khẩu, ít nhiễu. Nên chụp vài mức sáng (bracket) để lúc ghép chọn mức hợp với trời nhất.

## Thứ tự xử lý

### 1. Trời

1. Xếp chồng (Sequator, Starry Landscape Stacker, Siril).
2. Cân trắng trên ảnh thô, khoảng 3900–4500 K. Chỉnh tint để nền trời trung tính. Mẹo: tạm đẩy Vibrance và Saturation lên +100 để thấy rõ ám màu, chỉnh xong thì trả về 0.
3. Phơi sáng ở mức "trung tính". Hạ Highlights, nâng Shadows. Nâng điểm đen nhẹ, rồi một đường cong chữ S nhẹ.
4. Clarity, Vibrance, Saturation đều giữ dưới +50. Quá tay là ảnh "nấu chín", giả, có viền sáng quanh vùng tương phản.
5. Khử nhiễu màu nhẹ, vì khử màu mạnh làm mất màu sao.
6. Không đổi cân màu theo độ sáng. Cảnh báo từ diễn đàn: mép Dải Ngân Hà ngả xanh, hay trời ngả xanh tím dần lên cao, là dấu vết của xử lý, không phải màu thật.

### 2. Tiền cảnh giờ xanh → trông như đêm

1. **Khớp nhiệt màu với trời trước tiên**, ngay lúc chỉnh ảnh thô.
2. **Hạ Exposure để tối đi, đồng thời nâng Shadows để giữ chi tiết vùng tối.** Mục tiêu: tối, nhưng vẫn "thấy một chút chi tiết". Không ép tối kiểu gamma làm đen kịt vùng tối.
3. **Giảm saturation một chút**, vì màu ban đêm nhạt hơn nhiều.
4. Cách khác (Breitung): phủ Curves hạ tiền cảnh gần như đen hẳn, rồi dùng cọ mềm độ mờ thấp **vẽ trả lại chi tiết từng vùng** trên mask. Làm từ từ, đừng trả quá tay. Vùng có đèn thật (biển mây sáng đèn) được trả nhiều, sườn núi xa ít.
5. Chấm ảnh trong phòng hơi tối, như lúc người ta xem ảnh đêm.
6. Không có con số chuẩn cho độ tối. Người ta chỉnh bằng mắt hoặc chọn trong các bản bracket, cho đến khi tiền cảnh và trời trông như một cảnh.

### 3. Ghép

1. Chọn vùng trời chính xác: dùng kênh màu có tương phản trời/đất lớn nhất, hoặc luminosity mask, rồi tăng tương phản bằng Levels. Gradient đơn giản hỏng với núi răng cưa và cây.
2. Đặt trời dưới, tiền cảnh có mask ở trên. Lần ghép đầu thường có mép chân trời gắt: phải sửa mép, không để quầng sáng hay viền tối.
3. Nhòe nhẹ mép mask, dọn sót bằng cọ mềm khoảng 20 %.

### 4. Thống nhất cả ảnh

1. Theo Alpha Universe, việc quan trọng nhất là sửa **chênh lệch màu nhỏ giữa tiền cảnh và trời**.
2. Dodge & burn, chỉnh màu chung, rồi một lớp chỉnh cuối cho toàn ảnh.
3. Khử nhiễu tiền cảnh theo tần số. Không làm nhòe mép, vì nhòe mép là lộ.

## So với cách Claude làm bộ D4 (2026-12-21), những chỗ sai

| Chuẩn | D4 đã làm | Hậu quả |
|---|---|---|
| Tiền cảnh: hạ Exposure, nâng Shadows | v2 dùng gamma 1.7, ép vùng tối | Đen sì, mất hết chi tiết núi |
| Khớp nhiệt màu tiền cảnh với trời trước tiên | Tiền cảnh giữ xanh tím giờ xanh, trời vàng ấm | Hai nửa ảnh như hai cảnh khác nhau |
| Trả sáng từng vùng bằng mask | Chỉnh đều toàn bộ đất (v1 giữ nguyên, v2 hạ đều) | v1 núi xa sáng như ngày, v2 tối đều |
| Bracket vài mức tiền cảnh, chọn mức hợp nhất | Tự chọn một mức rồi gửi | Hai lần gửi đều trượt |
| Trời: cân trắng theo Kelvin, saturation dưới +50, không đổi màu theo độ sáng | Pha màu theo số đo ảnh mẫu, màu đổi theo độ sáng và theo vùng | Loang, vỡ hạt, vàng nâu sát chân trời |

## Áp vào app

- **Bước tiền cảnh gồm ba nút chỉnh:** "Độ tối đêm" (hạ Exposure đi kèm nâng Shadows, không dùng gamma ép tối), "Bớt màu" và "Khớp nhiệt màu với trời" (tự đo, có thể chỉnh).
- **Lưới chọn mức:** app dựng sẵn 3–5 mức độ tối tiền cảnh trên ảnh ghép để người dùng chọn, không tự chốt một mức.
- **Mask trả sáng từng vùng:** vùng có đèn thật được giữ sáng.
- **Mép ghép:** dò theo kênh có tương phản lớn nhất; soi viền ở 100 % trước khi xuất.

## Nguồn

- [Fstoppers: Michael Breitung, cách chỉnh ảnh đêm có tiền cảnh giờ xanh](https://fstoppers.com/photoshop/best-way-edit-night-photos-664114) (2024)
- [Lonely Speck: chỉnh Milky Way trong Lightroom](https://www.lonelyspeck.com/?p=29502) (ảnh đơn, 3900 K)
- [Alpha Universe: chụp và ghép Milky Way với tiền cảnh](https://alphauniverse.com/stories/how-to-shoot-and-composite-milky-way-landscapes/) (2020)
- [Sky at Night Magazine: ghép trời đêm với tiền cảnh](https://www.skyatnightmagazine.com/astrophotography/astrophoto-tips/night-sky-foreground-landscape-blend)
- [PetaPixel: ghép hai ảnh phong cảnh bằng luminosity mask](https://petapixel.com/2019/08/14/how-to-blend-together-any-two-landscape-photos/)
- [Photography Life: chỉnh Milky Way trong Lightroom](https://photographylife.com/how-to-edit-milky-way-lightroom)
- [DPReview forum: màu xanh tím ở mép Dải Ngân Hà là do xử lý](https://www.dpreview.com/forums/thread/4159755)

## Workflow của chủ dự án (2026-12-22) và nhận xét

Chủ dự án làm theo 8 bước: Stack → Color calibration → Background extraction → StarNet → Stretch starless → Color saturation → StarNet star recompose → Ghép lại tiền cảnh.

**Kết luận:** phần trời đúng hướng chuẩn của dân astro (Siril/PixInsight). Có ba chỗ nên chỉnh và một chỗ còn thiếu chi tiết.

1. **Nên đổi bước 2 và 3:** gỡ nền trước, cân màu sau.
   - Đa số hướng dẫn và sách xử lý PixInsight khuyên làm như vậy.
   - Lý do: ánh đèn và quầng sáng làm lệch phép đo màu sao của SPCC.
   - Ảnh 14 mm có vòm sáng đô thị sát chân trời thì càng nên đổi.
   - Có người cân màu trước (dùng phần trung hoà nền có sẵn trong SPCC) và thấy vẫn ổn. Muốn chắc thì thử cả hai thứ tự trên cùng một ảnh.
2. **Gỡ nền phải loại đất ra.** Điểm lấy mẫu không được nằm trên núi, trên quầng sáng sát chân trời hay trong dải Ngân Hà, vì ở 14 mm dải Ngân Hà rộng, dễ bị coi là nền rồi bị gỡ mất.
3. **Thiếu bước khử nhiễu.** Stack chụp cố định chân máy ở 14 mm vẫn nhiều nhiễu. Khử nhiễu lúc ảnh còn tuyến tính, hoặc khử trên ảnh không sao sau StarNet (Siril denoise, GraXpert, Cosmic Clarity).
4. **Bước 4 đến 7 đúng tài liệu Siril**, thêm vài lưu ý:
   - StarNet chạy trên ảnh tuyến tính, bật "Pre-stretch linear image".
   - Ở bước recompose, ảnh sao được kéo giãn riêng và nhẹ hơn ảnh không sao. Đây cũng là chỗ bớt sao nhỏ.
   - Bước 5 nên dùng kéo giãn giữ màu (arcsinh hoặc GHS có bảo vệ màu), để màu không bị bạc.
   - Bước 6 kèm khử ám xanh lá (SCNR), đẩy vừa phải.
   - Siril 1.6 bỏ giao diện StarNet có sẵn, chuyển sang script Python.
5. **Bước 8 cần tách nhỏ.** Đây là chỗ D4 hỏng:
   - Chỉnh tiền cảnh riêng: khớp nhiệt màu với trời; hạ Exposure nhưng nâng Shadows; giảm saturation; trả sáng từng vùng.
   - Làm mask và sửa mép.
   - **Thêm bước 9:** chỉnh chung cả ảnh sau khi ghép (màu, tương phản, dodge & burn) để trời và đất thành một cảnh.

Nguồn thêm:
- [Siril: Background Extraction](https://siril.readthedocs.io/en/latest/processing/background.html)
- [Siril: StarNet](https://siril.readthedocs.io/en/1.2/processing/stars/starnet.html) và [Star Recomposition](https://siril.readthedocs.io/en/1.2/processing/stars/star-recomp.html)
- [Siril: tích hợp StarNet++](https://siril.org/tutorials/integrated-starnet/)
- [AstroBin: DBE trước hay sau](https://ssr.app.astrobin.com/forum/topic/28120/dbe-before-or-after-bn)
- [AstroBin: SPCC thoughts](https://ssr.app.astrobin.com/forum/topic/65015/spcc-thoughts-and-questions)
- [Springer: Linear Color Processing](https://rd.springer.com/chapter/10.1007/978-3-319-97689-1_12)
- [pixls.us: hỏi đáp thứ tự xử lý trong Siril](https://discuss.pixls.us/t/image-processing-questions/20325)

## App hiện tại so với workflow (2026-12-22)

Chuỗi bước Dải Ngân Hà của app: `stack_camera` → `combine` → `mw_split` → `starnet` → `mw_finish` → `export`.

| Bước của workflow | App đang làm | Thiếu hoặc sai |
|---|---|---|
| 1. Stack | `stack_camera` có dark; máy đứng yên thì stack thêm một bản không căn sao cho đất | Đủ |
| 2. Gỡ nền | Không có bước riêng. Ánh trời bị trừ trong `mw_finish`, tức là sau cân màu và sau StarNet | **Sai thứ tự** |
| 3. Cân màu | Trời cân theo sao, đất cân riêng, trong `mw_split` (`starwhite.py`) | Cân trên nền chưa gỡ quầng đèn |
| Khử nhiễu | Tự viết (NL-means trên độ sáng, làm nhoè màu) bên trong `mw_finish`. Cosmic Clarity đã bị bỏ vì làm đám sao trông như vẽ | Thiếu bước khử nhiễu thật trên ảnh không sao |
| 4. StarNet | `starnet -stretch` | Đủ |
| 5. Kéo giãn không sao | Kiểu "Màu thật": mỗi kênh một đường cong riêng. Các kiểu khác nhuộm màu trời theo ảnh mẫu | **Không giữ màu**: màu trôi theo độ sáng |
| 6. Bão hoà | Có thanh bão hoà, có bớt ám màu (`decast`) | Thiếu SCNR khử xanh lá |
| 7. Gộp sao | Sao làm riêng, có thanh "sao nhỏ" | Đủ |
| 8. Ghép tiền cảnh | Đất lấy từ chính bộ ảnh đêm (`_land`) | **Thiếu nhập khung tiền cảnh riêng** (giờ xanh), căn khớp với trời, hạ về mức đêm, khớp nhiệt màu |
| 9. Chỉnh chung | Có các thanh tương phản, đen, sáng, nhiệt màu, bão hoà | Đủ ở mức cơ bản |

**Công cụ:** máy đã có đủ Siril 1.4.5, StarNet2, GraXpert (gỡ nền AI) và Cosmic Clarity. Không cần cài thêm gì.
- Kho màu Gaia cho SPCC mới có 8/48 vùng trời. Với ống 14 mm, cân trắng theo sao vẫn đủ dùng; muốn SPCC phủ khắp trời thì phải tải thêm, cần xin phép.
- GraXpert không nhận mặt nạ đất, nên phải lấp đất bằng màu trời xung quanh trước khi gỡ nền.
