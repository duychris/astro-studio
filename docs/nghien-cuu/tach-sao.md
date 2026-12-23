# Tự viết phần tách sao

2026-12-22, Claude. App dùng cho mọi dự án mới. Code: `astrostudio/starless.py`; phép đo: `gate/star_removal.py`.
Lý do: StarNet2 cấm gói kèm, xem [standalone.md](standalone.md).

## Trạng thái (2026-12-22, bản 4)

Trừ ánh sáng sao thay vì khoét rồi vá.
1. Sao sáng: đo độ sáng giảm dần của từng sao rồi trừ, quầng không được vượt quầng chung của các sao cùng ảnh.
   Độ sáng sao lấy ở mức thấp (20 %) của sườn sao, vì ánh sáng thiên hà hay tinh vân bên cạnh chỉ có thể cộng thêm.
2. Sao còn lại: chia ảnh thành ô khoảng 900 px, mỗi ô tự học hình sao, khớp từng sao rồi trừ, lặp 4 vòng.
   Học chung cả ảnh thì vùng giữa ảnh góc rộng bị lấm tấm, vì sao ở giữa nhỏ hơn sao ở góc nhiều.
3. Nơi dày sao: hạ các chấm cỡ sao nhô cao hơn hạt nhiễu (`calm`), đó là sao mờ dưới ngưỡng tìm.
4. Chỉ vá lõi sao và chỗ trừ xong còn lệch.

Chủ dự án quyết (2026-12-22): để yên quầng còn lại quanh sao cực sáng (Rigel, Betelgeuse), vì trả sao lại thì quầng
vẫn ở đúng chỗ. Đừng thêm lượt trừ quầng thứ hai.

Chỉnh và chấm bằng sao giả. Giấy phép StarNet2 cấm dùng kết quả của nó để phát triển hay kiểm phần mềm khác, nên ảnh
đặt cạnh StarNet2 chỉ để chủ dự án xem.

| Cảnh sao giả | Sót, bản 2 | Sót, bản 3 | Sót, bản 4 |
|---|---|---|---|
| 400 sao | 5 / 244 | 0 / 244 | 0 / 244 |
| 2500 sao | 26 / 1712 | 13 / 1712 | 11 / 1712 |
| 9000 sao | 609 / 7214 | 301 / 7214 | 255 / 7214 |
| 4000 sao méo ở góc | 152 / 3308 | 154 / 3308 | 151 / 3308 |
| riêng góc của cảnh méo | 89 / 806 | 109 / 806 | 114 / 806 |

Phép đo tổng: **ĐẠT** cả năm cảnh (bản 3 trượt cảnh méo góc: tâm thiên hà bị vá mất sáng vì sao sáng cách 15 px).

Ảnh thật cỡ đầy đủ: `Pictures/AstroStudio/thu-tach-sao-20261222_v4`. M31 49 giây, D4 238, Orion 385 (D4 và M31 chạy
cùng lúc với Orion).

Còn kém:
- Góc méo mạnh còn sót nhiều sao hơn bản 2 (114 so với 89).
- D4: tinh vân M8 trong ảnh tách sao mờ hơn, một phần bị tính là sao; ảnh hoàn thiện vẫn còn.
- M31: nền còn vài chấm rất mờ. Ảnh lớn còn chậm.

Chủ dự án xem ảnh rồi bảo gắn vào app và bỏ luôn StarNet2 (2026-12-22). Dự án cũ không có khoá `method` vẫn chạy StarNet2 để ảnh đã
duyệt không đổi; trang Chạy có nút đổi sang cách mới.
