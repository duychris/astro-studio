# Tự viết phần tách sao: bản thử

2026-12-22, Claude. Bản thử, app chưa dùng. Code: `star_removal_prototype.py`; phép đo: `star_removal_check.py`.
Lý do: StarNet2 cấm gói kèm, xem [standalone.md](standalone.md).

## Trạng thái (2026-12-22, bản 3)

Đã đổi cách: trừ ánh sáng sao thay vì khoét rồi vá. Phần "Cách làm" và số đo của bản 1–2 không còn đúng với code.
1. Sao sáng: đo độ sáng giảm dần của từng sao rồi trừ, quầng không được vượt quầng chung của các sao cùng ảnh.
2. Sao còn lại: học hình sao từ chính ảnh, khớp từng sao (vị trí, độ sáng, màu), trừ đi, lặp 4 vòng.
3. Chỉ vá lõi sao và chỗ trừ xong còn lệch: 2-7 % ảnh, bản 2 là 17-40 %.

Chỉnh và chấm bằng sao giả. Giấy phép StarNet2 cấm dùng kết quả của nó để phát triển hay kiểm phần mềm khác, nên ảnh
đặt cạnh StarNet2 chỉ để chủ dự án xem.

| Cảnh sao giả | Sót, bản 2 | Sót, bản 3 |
|---|---|---|
| 400 sao | 5 / 244 | 0 / 244 |
| 2500 sao | 26 / 1712 | 13 / 1712 |
| 9000 sao | 609 / 7214 | 301 / 7214 |
| 4000 sao méo ở góc | 152 / 3308, góc 89 / 806 | 154 / 3308, góc 109 / 806 |

Phép đo tổng: **TRƯỢT** ở cảnh méo góc. Nhân thiên hà lệch 7,5 lần hạt nhiễu (ngưỡng 3) vì có sao rất sáng cách 15 px.
Sau lần đo này còn sửa chỗ nhận nhầm cụm sao; mới đo lại cảnh 2500 sao và cảnh không sao, đều đạt.

Ảnh thật cỡ đầy đủ, `Pictures/AstroStudio/thu-tach-sao-20261222_v3`, máy đang bận: M31 76 giây, D4 307, Orion 458.
- Orion: Ngọn Lửa và tinh vân cạnh M42 giữ được chi tiết. Còn quầng Rigel, Betelgeuse.
- M31: nhân M31, M32, M110 nguyên. Nền còn chấm rất mờ.
- D4: góc hết sao rõ. **Vùng giữa còn lấm tấm và sót hai đốm sáng**, dù cắt riêng vùng đó ra chạy thì sạch.
  Nghi do tìm sao bằng một cỡ chung cả ảnh (2,8 px) trong khi sao ở giữa chỉ khoảng 2 px. Chưa kiểm chứng.

Việc tiếp: tìm sao theo cỡ từng vùng, bớt lấm tấm, tăng tốc. Chưa gắn vào app, chưa có trong gate, chủ dự án chưa duyệt.
