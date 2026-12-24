---
name: thu-stack-rieng
description: "Bộ stack tự viết (numba) thay Siril cho trời Ngân Hà: số đo so với Siril, cách đã đưa vào app (ownstack.py) và phần Siril còn giữ"
metadata:
  type: project
  status: active
  agent: Claude
  last_verified: 2026-12-25
---

Chủ dự án (2026-12-24) muốn "thoát ly" Siril: thử phần stack trước, rồi "Làm nhanh trước, tải numba đi", rồi thử bộ D4 theo quy trình mới (14d36c4). ĐÃ ĐƯA VÀO APP ở nhánh `feat/stack-rieng` (2026-12-25), chưa gộp.
So trên cùng các khung đã căn bằng `lens.py`, với đúng lệnh stack của app (`rej w 3 3 -norm=addscale -weight=noise`).

- Cỡ sao, nhiễu: lệch nhau khoảng 1 % ở cả hai bộ. Master dark D4 khớp.
- Màu: Siril `-norm=addscale` kéo cả bộ về khung 1. Xiaomi đỏ/lục 0,762 (trung bình các khung 0,880), D4 0,493 (0,505). Bản tự viết 0,878 và 0,505. Lỗi còn ở 0.3.8 và 14d36c4.
- Mép núi D4: Siril ra viền tím, dải lục; bản tự viết còn lốm đốm tím nhẹ, vì vẫn loại điểm riêng từng kênh màu. Nên thử loại chung cả ba kênh.
- Tốc độ, file đã nằm trong bộ nhớ đệm: D4 14 giây so với 15-16; Xiaomi 13 so với 19,5. numpy thuần 40-62 giây. Lượt đầu Siril chậm vì đọc ổ nguội, đừng tính.
- numba 0.68.1 + llvmlite 0.50 (BSD) chạy với numpy 2.5.5 của app; lần đầu biên dịch khoảng 8 giây.
- Trong lần chạy D4 190 giây, bước nắn khung (`lens_align` ghi từng khung một) mất khoảng 95 giây: chỗ đáng tăng tốc nhất.
- **D600 11 khung** (ISO và khẩu đổi giữa chừng) và **D4 80 khung** (0.3.8 dùng `rej g 0.3 0.05` khi trên 60 khung), 2026-12-24:
  tốc độ D600 10-14 giây so với 13-21, D4 52-72 so với 99-135. Tín hiệu trên nhiễu 25,3 / 24,9 và 21,3 / 21,5.
  Sao D600 ở giữa của Siril nhỏ hơn 3,5 % (4,55 so với 4,71 px), có thể vì Siril cân theo độ nét (`wfwhm`), bản tự viết chỉ cân theo nhiễu.
  Sao D4: đỏ/lục, lam/lục trung bình 0,648 / 0,695; Siril 0,609 / 0,741; tự viết 0,637 / 0,713.
- Khung đổi ISO hoặc khẩu phải cân ĐỘ SÁNG theo sao trước khi loại điểm (`facts` trong `nstack.py`); một hệ số chung cho ba kênh, lệch dưới 5 % thì để yên.
- Mép cây, mép núi (nơi đất quét qua): bản tự viết còn lốm đốm (D600 0,05 % ảnh), Siril ra mảng tím, lục lớn hơn.
- **Mép và độ nét (2026-12-25, bản chốt `nstack.py`):**
  - Loại điểm chung ba kênh, ngưỡng 3,6 (giữ 3 thì vứt oan 10 % điểm ở 11 khung). Đốm màu ở mép D600 còn 12 (Siril 67), D4 19 (Siril 43); nhiễu màu nền trời D600 12 (18), D4 7,6 (17,7).
  - Cân khung theo nhiễu x độ nét mũ 6: sao giữa D600 4,44 xuống 4,26 px (Siril 4,21). Khung nào sao bị núi che thì chỉ đo trên sao còn thấy, không thì chia cho 0.
  - Bản đồ trời cục bộ phải lấy theo trung vị và chặn ở 10 % mức trời, nếu không cây quét qua bị coi là trời và để lại vằn tối.
  - ĐÃ THỬ, BỎ: trộn trung bình thẳng vào vùng mép. Nó lôi đèn làng và vệt rộng trở lại.
  - Còn lại: hạt sáng tối ở mép, ngang Siril.
- CHƯA thử: flat, DSO, Dwarf. RAW, trừ dark, debayer vẫn do Siril làm; chỗ phụ thuộc khác: `own_land`, `sensor.both`, `camera._raw_colour` (nạp libraw của Siril).

- **Trong app (2026-12-25):** `astrostudio/ownstack.py`, bật bằng `own_stack` của `stack_camera`, chỉ template Ngân Hà mới, từ 8 khung, chỉ khi căn sao bằng `lens.py` được. Kết quả trùng từng điểm với bản thử trên D600.
  Chạy thật dự án D4: 30 khung ghép khoảng 15 giây, đỏ/lục trời 0,490 thành 0,506 (trung bình các khung 0,505), nhiễu màu giảm 17 %.
- D600 trong app: trời sáng gấp 1,94 lần bản Siril vì tấm đầu chụp thiếu sáng (ISO 400 f/2.8) mà Siril kéo cả bộ về nó; bản mới khớp độ sáng phần đất. Hạt sáng tối nền nhiều hơn 19 % (giá của cân theo độ nét), hạt màu ít hơn 7 %.
- Chủ dự án: "Sao ko đưa sẵn numba vào bộ cài?" nên numba nằm trong bộ cài (`setup/build_portable.py`). Thiếu numba hoặc lỗi thì tự quay về Siril, nhật ký có ghi.
- Bẫy: máy tắt giữa lúc pip cài thì `llvmlite` còn đủ tên file mà nội dung hỏng, `pip check` vẫn báo tốt. Soi bằng mã băm trong `RECORD`, cài lại với `--force-reinstall --no-deps`.

**How to apply:** muốn mở cho loại ảnh khác (flat, DSO, Dwarf, TIF) thì thử với ảnh thật trước rồi mới thêm `own_stack` vào template đó. Giữ màu: đưa từng khung về mức trung bình của mọi khung, không về khung 1.
Bản thử gốc: `Pictures\AstroStudio\thu-stack-rieng-20261224\code\nstack.py`. Liên quan [[bay-siril-va-ai]], [[ket-qua-trung-tinh]], [[phat-hanh-bo-cai]].
