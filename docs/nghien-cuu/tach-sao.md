# Tự viết phần tách sao: bản thử

2026-12-22, Claude. Bản thử, app chưa dùng. Code: `star_removal_prototype.py`; phép đo: `star_removal_check.py`.
Lý do: StarNet2 cấm gói kèm, xem [standalone.md](standalone.md).

## Cách làm

Không dùng AI, không cần dữ liệu huấn luyện, chỉ cần numpy và OpenCV.
1. Tìm đỉnh sáng nhọn. Sao có mép dốc giống nhau; lõi tinh vân và nhân thiên hà thoải hơn nên được giữ lại.
   Cỡ và độ méo của sao đo riêng từng ô khoảng 400 px, vì ống kính góc rộng kéo dài sao ở góc.
2. Đo quầng từng sao, riêng từng màu với sao sáng (ống kính hay loe màu xanh), rồi khoanh vùng.
3. Vá vùng đó bằng mặt mượt nhất nối với viền, rồi rắc lại hạt nhiễu lấy ngay bên cạnh.
4. Hai lượt cuối làm mờ nhẹ để tìm sao chìm trong nhiễu. Chỗ tinh vân gợn nhiều thì nâng ngưỡng (`WAVE`).

Chỉnh và chấm bằng sao giả trên nền biết trước. Giấy phép StarNet2 cấm dùng kết quả của nó để phát triển hay kiểm
phần mềm khác, nên ảnh đặt cạnh StarNet2 chỉ để chủ dự án xem, không dùng làm chuẩn.

## Kết quả đo (sao giả, 900x900)

| Cảnh | Sao còn sót | Lệch chỗ có sao (trung vị / 95 %) | Lệch chỗ khác |
|---|---|---|---|
| 400 sao | 5 / 244 | 0,3 / 3,9 | 0,2 / 0,6 |
| 2500 sao | 26 / 1712 | 0,5 / 4,0 | 0,2 / 1,4 |
| 9000 sao (dày hơn mọi vùng ảnh thật đã thử) | 609 / 7214 | 1,4 / 7,3 | 0,6 / 4,5 |
| 4000 sao, méo dần ra góc | 152 / 3308, riêng góc 89 / 806 | 1,0 / 6,5 | 0,5 / 4,1 |
| Không có sao | - | - | 0,2 / 0,6 |

Bản đầu, chưa đo theo ô: cảnh méo sót 216 / 3308, riêng góc 132 / 806; cảnh 9000 sao sót 853.

Lệch tính bằng số lần hạt nhiễu. Mẫu số là các sao nổi hơn 12 lần hạt nhiễu.

## Ảnh thật, cỡ đầy đủ

Ảnh xem: `Pictures/AstroStudio/thu-tach-sao-20261222_v2` (bản đầu: `thu-tach-sao-20261222`). Đầu vào của M31 và Orion đã qua làm nét, khử nhiễu.

| Ảnh | Thời gian (chạy chung nhiều việc) | Nhận xét |
|---|---|---|
| M31, 5,9 MP | 44–83 giây | Nhân M31, M32, M110 và dải bụi còn nguyên |
| Milky Way D4, 15,6 MP | 157–219 giây | Cấu trúc bụi còn rõ, đất không bị đụng. Góc còn chấm rất mờ, hết sao rõ |
| Orion, 23,5 MP | 322–336 giây | M42, Đầu Ngựa, vòng Barnard còn nguyên. Ngọn Lửa mất bớt chi tiết. Còn quầng quanh Betelgeuse và Rigel |

## Còn thiếu

- Quầng sao rất sáng: còn vệt tròn mờ. Tia nhiễu xạ dài: còn nét mảnh.
- Tinh vân nằm ngay dưới sao sáng bị vá phẳng, vd. mảng xám cạnh tinh vân Ngọn Lửa (sao Alnitak).
- Lượt bắt sao mờ gặm vào nút sáng nhỏ trong tinh vân: Ngọn Lửa mềm hơn bản đầu. `WAVE` chỉ đỡ một phần.
- Sao kéo vệt chưa thử.
- Tốc độ: đang chạy một nhân, chia nhiều nhân được.
- Chưa gắn vào app, chưa có trong gate. Chủ dự án chưa duyệt ảnh.
