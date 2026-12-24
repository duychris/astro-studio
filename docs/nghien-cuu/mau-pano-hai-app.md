# Cách xử lý màu pano: Astro Pano và Astro Studio

Ngày 2026-12-24, Claude. Chủ dự án: "Nghiên cứu kỹ về cách xử lý màu của họ và của app mình hiện tại".
Cách làm: đọc mã nguồn Python đi kèm bản Windows của Astro Pano (không chạy app đó, không chép mã vì không thấy giấy phép),
rồi thử cách của họ và của mình trên cùng hai bộ ảnh thật.

## So từng bước

| Bước | Astro Pano | Astro Studio | Nhận xét |
| --- | --- | --- | --- |
| Mở RAW | cân trắng lúc chụp, ma trận màu của máy | như vậy, đọc từ chính file RAW | tương đương; mình giữ được vùng cháy tốt hơn |
| Cân màu giữa các tấm | luôn chạy, mỗi tấm một hệ số nhân và một phần cộng | chỉ chạy khi tích ô, chỉ nhân, có tối góc chung của ống kính | đo ở dưới: hai cách ngang nhau |
| Chỗ hai tấm chồng nhau | mỗi chỗ lấy một tấm, trộn mép theo đường ghép | trời lấy trung bình mọi tấm, đất mỗi chỗ một tấm | mình ít nhiễu hơn; họ sạch hơn khi có máy bay, đèn xe |
| Loại máy bay, đèn xe | tô vùng giữ, vùng bỏ trên từng tấm | nay đã có | xem trang Kiểm tra khung |
| Sau khi ghép | nhiệt độ màu, đường cong, bão hoà, vibrance, từng màu | đều có, trừ vibrance ở trang Ngân Hà và pano | mình chỉnh riêng được trời, đất, dải Ngân Hà |

## Đo phần cân màu giữa các tấm

Lấy những điểm mà nhiều tấm cùng chụp, bỏ riêng một phần không cho tính, rồi xem ở phần bỏ riêng đó các tấm còn lệch nhau bao nhiêu.
Số là mức lệch thường gặp (trung vị), phần trăm, theo đỏ / lục / lam.

| Cách | 35 tấm | 72 tấm |
| --- | --- | --- |
| Chưa cân | 1,58 / 1,10 / 0,79 | 1,99 / 2,07 / 2,53 |
| Của mình: chỉ nhân, độ dốc thẳng | 0,52 / 0,57 / 0,47 | 0,75 / 0,69 / 0,78 |
| Kiểu của họ: nhân và cộng, độ dốc thẳng | 0,52 / 0,55 / 0,45 | 0,75 / 0,68 / 0,78 |
| Nhân và cộng, độ dốc cong | 0,51 / 0,51 / 0,42 | 0,66 / 0,62 / 0,74 |
| Chỉ nhân, độ dốc cong | 0,50 / 0,53 / 0,43 | 0,67 / 0,63 / 0,72 |

## Kết luận

- Cộng thêm hay chỉ nhân không khác nhau trên ảnh thật. Giữ cách chỉ nhân, vì trừ nền làm đất tối mất chi tiết.
- Độ dốc cong chỉ bớt thêm 0,05 đến 0,1 điểm phần trăm, mắt không thấy. Chưa đáng thêm.
- Không bật sẵn cân màu như họ: luật của dự án là app không tự đổi màu khi chủ ảnh chưa bấm.
- Cái họ hơn mình là cho người dùng chọn tấm nào ở chỗ nào, và xem ảnh gốc ngay lúc canh khung. Hai việc đó đã làm trong đợt này.
