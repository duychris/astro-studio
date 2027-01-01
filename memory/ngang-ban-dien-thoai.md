---
name: ngang-ban-dien-thoai
description: "So bản máy tính với app điện thoại phải so hai chiều từng nút; các bẫy gặp khi chép tính năng qua"
metadata:
  type: project
---
# So với bản điện thoại

- So **hai chiều**, từng màn từng nút, rồi tra trong mã; chỉ so danh sách tính năng mới là sót. Bảng: `docs/so-sanh-dien-thoai.md`.
- Trừ nền bằng một đường cong riêng cho từng màu làm thiên hà phủ kín khung ngả màu. Tối góc ống kính: một đường cong chung cho ba màu, chỉ độ dốc được có màu (`background.low`).
- Bài thử màu phải có vật phủ kín khung; vật nhỏ giữa trời không lộ ra lỗi này.
- Sửa xong một lỗi ở bản này thì **đo** xem bản kia có lỗi đó không rồi mới chép. Đợt 2026-12-31, trong năm lỗi deep-sky của bản máy tính chỉ hai lỗi có trên điện thoại, vì đường cong kéo sáng và phép khử lục của hai bên khác nhau.
- Dựng lõi C++ trên Windows bằng clang của NDK lộ ra lỗi mà bản Android không thấy: hai số vừa gán vừa dùng trong cùng câu lệnh. Bài cần `fork` (`stacked`, `cut-*`) thì phải chạy trên máy ảo.
- `cv2.resize` kiểu cubic không giữ độ dốc: tính chỗ đứng của vật từ lưới hướng thì dùng lưới gốc, đừng kéo giãn (`skynames.of_art`).
