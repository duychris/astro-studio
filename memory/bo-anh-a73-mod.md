---
name: bo-anh-a73-mod
description: "Bộ RAW Sony A7 III mod trong Downloads để thử app: 7 buổi, 10 lượt chạy, mỗi buổi thử được chuyện gì, bẫy trong thư mục"
metadata:
  type: reference
  status: active
  agent: Claude
  last_verified: 2027-01-01
---

`C:\Users\admin\Downloads\a73 mod-20261231T151208Z-1-008\a73 mod`, 594 file ARW, máy đã bỏ kính lọc hồng ngoại. Chỉ đọc, không đổi tên hay dời.

| Buổi | Ảnh sáng | Dùng để thử |
|---|---|---|
| ORION 30_11 | 72 | M42 gần, đủ dark, flat, bias; flat có hạt bụi mà ảnh sao không có nên ra vài đốm tròn sáng; lẫn một tấm 1/8000 trong DARK; sao có viền tím rõ |
| orion 20_10 | 30 | đường dẫn có "7m3" (từng bị hiểu là M3); góc tối nặng; góc trên trái có vật sáng che, 11 tấm có ánh sáng lạ |
| Orion 31_10 | 42 | khung rộng, nền cong: thử gỡ nền; tấm 5 đến 18 mây dày, từ khoảng tấm 33 mái nhà lấn góc: thử soi tấm lúc nhập (`framecheck._dip`); flat chỉ sáng 0,7 % |
| NGC/8_11 | 29 | Deneb, khung đầy tinh vân mờ; từng bị cắt mất nửa khung |
| NGC/14_11, NGC/10_11 | | có vài tấm ngắm thử, từng bị nhận nhầm là mosaic |
| ORION 28_11 | 15 | tường bị đèn rọi trôi dần vào mép trái: thử cân nền từng ảnh (`ownstack.level_out`); mép trái phải cắt bằng tay |
| MKW 8_11 | | Ngân Hà mùa hè, 24 mm, góc ảnh ám tím thật (kênh lục tụt nhiều ở góc, RAW cũng vậy) |
| 18_12 | | Ngân Hà mùa đông, quầng đèn thành phố góc dưới trái: thử "Vùng sáng", "Khử mù", "Gỡ nền" |
| 19_12 | 22 | tường đen bên phải, mép nhoè: thử phép đo tối góc (`milkyway._one_sided`), sai thì có vành tím quanh mép; dark nằm lẫn trong thư mục; có 4 tấm `_TUH` của máy A7R III khác cỡ cảm biến: thử để riêng ảnh khác máy |

- Thả cả thư mục mẹ vào app là bài thử khó nhất cho phần nhập: mỗi buổi phải nhận đúng dark, flat, bias của mình.
- App chưa có dữ liệu phổ sao (SPCC) cho vùng Deneb trên máy này nên cân màu bằng PCC.
- Pano để thử kèm: `C:\Users\admin\Downloads\Downloads\Duy Chris\50 1.8 35 panels x 60s x 1 (nef)`, 35 tấm Nikon Z6 II, trời nam. Tấm `_NIK1505` gần thiên cực nam, quanh đó ít sao sáng: thử định vị (`panosolve._solve_known`).
- Cách soi: [[soi-anh-tung-buoc]]. Các bộ khác: [[bo-anh-x9-ultra]], [[bo-anh-xt5]].
